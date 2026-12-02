from __future__ import annotations

import os
from contextvars import ContextVar
from decimal import Decimal
from hmac import compare_digest
from pathlib import Path
from typing import Literal, Optional
import pymysql

from pydantic import BaseModel
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse

from matching_engine.application.models import (
    MatchingApplicationCreateRequest,
    MatchingApplicationStatus,
)

from matching_engine.application.application_service import (
    MatchingApplicationService,
    MatchingApplicationServiceError,
)

from matching_engine.application.business_inputs import (
    BusinessMatchingInputCreateRequest,
)

from matching_engine.application.business_input_service import (
    BusinessMatchingInputService,
    BusinessMatchingInputServiceError,
)

from infrastructure.repositories.matching_application_repository import (
    MatchingApplicationRepository,
)

from infrastructure.repositories.investor_matching_application_context_repository import (
    InvestorMatchingApplicationContextRepository,
)

from infrastructure.repositories.business_matching_input_repository import (
    BusinessMatchingInputRepository,
)


from infrastructure.repositories.business_source_repository import (
    BusinessSourceRepository,
)

from infrastructure.repositories.investor_source_repository import (
    InvestorSourceRepository,
)

from infrastructure.repositories.reference_data_repository import (
    ReferenceDataRepository,
)

from matching_engine.integration.reference_resolution import (
    BusinessReferenceResolver,
    InvestorReferenceResolver,
)

from matching_engine.application.investor_inputs import (
    InvestorMatchingInputSaveRequest,
)

from matching_engine.application.investor_input_service import (
    InvestorMatchingInputService,
    InvestorMatchingInputServiceError,
)

from matching_engine.access import (
    ActiveRole,
    InvestorSubtype,
    MatchingAction,
)


from matching_engine.config import (
    DEFAULT_CONFIGURATION_REGISTRY,
)

from matching_engine.domain import (
    MatchingJob,
    ExecutionPath,
)

from matching_engine.integration.compatibility_runtime import (
    CompatibilityFeatureRuntime,
    build_compatibility_feature_policy,
)

from matching_engine.inference.compatibility.compatibility import (
    DEFAULT_COMPATIBILITY_CALCULATOR,
)

from matching_engine.integration.path_a_runtime import (
    execute_live_path_a,
)

from matching_engine.integration.population_runtime import (
    PopulationMatchingEvaluatorError,
    PopulationMatchingInputError,
    PopulationMatchingRuntimeError,
    execute_population_path_a,
)

from matching_engine.integration.application_route_runtime import (
    DEFAULT_LIVE_APPLICATION_ROUTE_RUNTIME,
    LiveApplicationNotFoundError,
    LiveApplicationStateError,
    UnsupportedLiveApplicationRouteError,
)

from matching_engine.application.founder_inputs import (
    FounderMatchingInputCreateRequest,
)

from matching_engine.application.founder_input_service import (
    FounderMatchingInputService,
    FounderMatchingInputServiceError,
)
# ------------------------------------------------------------------
# Environment
# ------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
UI_FILE = BASE_DIR / "ui" / "matching.html"
ENV_FILE = BASE_DIR / "matching_engine.env"

load_dotenv(
    ENV_FILE,
    override=False,
)


# Project imports come after environment loading so anything that
# reads environment state during import receives the correct values.

from infrastructure.db.connection import get_connection

from matching_engine.access.access_service import (
    MatchingAccessService,
)

from matching_engine.access.account_profile_resolver import (
    AccountProfileResolver,
    AccountProfileResolutionError,
    UserProfileNotFoundError,
)



# ------------------------------------------------------------------
# FastAPI application
# ------------------------------------------------------------------

app = FastAPI(
    title="Raymoch Matching API",
    version="0.2.0",
)

_laravel_user_id: ContextVar[int | None] = ContextVar(
    "laravel_user_id", default=None
)


@app.middleware("http")
async def authenticate_laravel_request(request: Request, call_next):
    shared_token = os.getenv("MATCHING_LARAVEL_TOKEN")
    if not shared_token or not request.url.path.startswith("/api/matching/"):
        return await call_next(request)

    supplied_token = request.headers.get("X-Matching-Token", "")
    if not compare_digest(shared_token.encode(), supplied_token.encode()):
        return JSONResponse({"detail": "Unauthorized gateway."}, status_code=401)

    supplied_user_id = request.headers.get("X-Matching-User-Id", "")
    user_id = int(supplied_user_id) if supplied_user_id.isascii() and supplied_user_id.isdecimal() and len(supplied_user_id) <= 20 else None
    token = _laravel_user_id.set(user_id)
    try:
        return await call_next(request)
    finally:
        _laravel_user_id.reset(token)



# ==================================================================
# Authentication boundary
# ==================================================================
#
# DEVELOPMENT ONLY.
#
# The browser does NOT submit or select its own user_id.
#
# The authenticated identity is resolved server-side.
#
# Later:
#
#     MATCHING_DEV_USER_ID
#
# will be replaced by the authenticated Raymoch session / token
# identity.
# ==================================================================

def _get_development_user_id(role_variable: str) -> int:
    """Resolve a development identity until real authentication is wired in."""

    if os.getenv("MATCHING_LARAVEL_TOKEN"):
        user_id = _laravel_user_id.get()
        if user_id is None or user_id <= 0:
            raise HTTPException(status_code=401, detail="Sign in to Raymoch to continue.")
        return user_id

    raw = os.getenv(role_variable) or os.getenv("MATCHING_DEV_USER_ID")

    if raw is None:
        raise HTTPException(
            status_code=401,
            detail=(
                f"Neither {role_variable} nor MATCHING_DEV_USER_ID "
                "is configured."
            ),
        )

    try:
        user_id = int(raw)
    except ValueError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"{role_variable} must be an integer.",
        ) from exc

    if user_id <= 0:
        raise HTTPException(
            status_code=500,
            detail=f"{role_variable} must be positive.",
        )

    return user_id


def get_authenticated_user_id() -> int:
    return _get_development_user_id("MATCHING_DEV_BUSINESS_USER_ID")


def get_authenticated_investor_user_id() -> int:
    return _get_development_user_id("MATCHING_DEV_INVESTOR_USER_ID")




def get_dev_investor_profile_id() -> int:
    """
    Development-only Investor Profile selector.

    This value refers to investors.id.

    It is NOT the authenticated user_id and does not change
    account ownership, authentication, or Investor eligibility.
    """

    raw = os.getenv(
        "MATCHING_DEV_INVESTOR_PROFILE_ID"
    )

    if raw is None:
        raise HTTPException(
            status_code=500,
            detail=(
                "MATCHING_DEV_INVESTOR_PROFILE_ID "
                "is not configured."
            ),
        )

    try:
        investor_id = int(raw)

    except ValueError as exc:
        raise HTTPException(
            status_code=500,
            detail=(
                "MATCHING_DEV_INVESTOR_PROFILE_ID "
                "must be an integer."
            ),
        ) from exc

    if investor_id <= 0:
        raise HTTPException(
            status_code=500,
            detail=(
                "MATCHING_DEV_INVESTOR_PROFILE_ID "
                "must be positive."
            ),
        )

    return investor_id



def get_authenticated_founder_user_id() -> int:
    return _get_development_user_id("MATCHING_DEV_FOUNDER_USER_ID")


class FounderMatchingApplicationPayload(BaseModel):
    """
    Browser payload for one Founder / Entrepreneur
    Matching application.

    Authentication identity and Founder Profile are
    resolved server-side.
    """

    founder_profile_id: Optional[int] = None

    matching_action: Literal[
        "seek_investment",
        "find_investor",
    ]

    amount_mode: Literal[
        "specific",
        "range",
    ] = "specific"

    capital_requested: Optional[Decimal] = None
    capital_min: Optional[Decimal] = None
    capital_max: Optional[Decimal] = None

    currency_id: Optional[int] = None
    venture_stage_id: Optional[int] = None

    venture_name: Optional[str] = None
    venture_summary: Optional[str] = None

    funding_purpose: Optional[str] = None
    use_of_funds: Optional[str] = None
    project_objective: Optional[str] = None
    target_market: Optional[str] = None

    sector_ids: tuple[int, ...] = ()
    industry_ids: tuple[int, ...] = ()
    target_country_ids: tuple[int, ...] = ()

    funding_instrument_ids: tuple[int, ...] = ()
    funding_objective_ids: tuple[int, ...] = ()





# def get_authenticated_founder_user_id() -> int:
#     raw = os.getenv(
#         "MATCHING_DEV_FOUNDER_USER_ID"
#     )

#     if raw is None:
#         raise HTTPException(
#             status_code=401,
#             detail=(
#                 "No authenticated development Founder user "
#                 "is configured."
#             ),
#         )

#     try:
#         user_id = int(raw)

#     except ValueError as exc:
#         raise HTTPException(
#             status_code=500,
#             detail=(
#                 "MATCHING_DEV_FOUNDER_USER_ID "
#                 "must be an integer."
#             ),
#         ) from exc

#     if user_id <= 0:
#         raise HTTPException(
#             status_code=500,
#             detail=(
#                 "MATCHING_DEV_FOUNDER_USER_ID "
#                 "must be positive."
#             ),
#         )

#     return user_id

# ==================================================================
# Shared helpers
# ==================================================================

def database_unavailable(
    exc: Exception,
) -> HTTPException:
    """
    Convert infrastructure-level MySQL connection failures into
    an API-level service-unavailable response.

    This prevents the UI from receiving an opaque Internal Server
    Error when the SSH tunnel or MySQL service is unavailable.
    """

    error_code = (
        exc.args[0]
        if isinstance(exc, pymysql.MySQLError) and exc.args
        else None
    )

    if error_code == 1045:
        detail = (
            "Database authentication failed. Verify MYSQL_USER and "
            "MYSQL_PASSWORD in matching_engine.env."
        )
    else:
        detail = (
            "Raymoch database is currently unavailable. "
            "Verify the MySQL connection or SSH tunnel."
        )

    return HTTPException(
        status_code=503,
        detail=detail,
    )


def _is_numeric_identifier(
    value,
) -> bool:
    """
    Return True when a legacy source field appears to contain
    a database identifier rather than a human-readable label.
    """

    if value is None:
        return False

    text = str(value).strip()

    return text.isdigit()


def _safe_text(
    value,
) -> Optional[str]:
    if value is None:
        return None

    text = str(value).strip()

    return text or None





class MatchingEvaluateRequest(BaseModel):
    application_id: int
    candidate_id: int

class BusinessMatchingApplicationPayload(BaseModel):
    """
    Browser payload for one Business seek-investment application.

    Authentication identity, active role, and Matching action are
    deliberately not supplied by the browser.
    """

    business_profile_id: Optional[int] = None

    amount_mode: Literal[
        "specific",
        "range",
    ] = "specific"

    capital_requested: Optional[Decimal] = None
    capital_min: Optional[Decimal] = None
    capital_max: Optional[Decimal] = None

    currency_id: Optional[int] = None

    funding_purpose: Optional[str] = None
    use_of_funds: Optional[str] = None
    project_objective: Optional[str] = None
    target_market: Optional[str] = None

    target_country_ids: tuple[int, ...] = ()
    funding_instrument_ids: tuple[int, ...] = ()
    funding_objective_ids: tuple[int, ...] = ()



class InvestorMatchingApplicationPayload(BaseModel):
    """
    Browser payload for one Investor Matching application.

    Authentication identity and active role are server-resolved.

    The browser supplies only the Investor Matching goal/action
    and matching-relevant preference state.
    """

    investor_profile_id: Optional[int] = None

    declared_investor_type: Optional[
        Literal[
            "personal_investor",
            "angel_investor",
            "corporate_investor",
            "venture_capital",
            "private_equity",
            "investment_fund",
            "bank_financial_institution",
            "family_office",
            "investment_syndicate",
            "crowdfunding_crowdsourcing",
            "development_finance_institution",
            "government_sovereign_investor",
            "accelerator_incubator",
            "other_institutional_investor",
        ]
    ] = None

    matching_action: Literal[
        "find_business",
        "find_founder",
        "find_opportunity",
    ]

    ticket_min: Optional[Decimal] = None
    ticket_max: Optional[Decimal] = None
    ticket_currency_id: Optional[int] = None

    investment_objective: Optional[str] = None
    investment_mandate: Optional[str] = None
    investment_restrictions: Optional[str] = None

    verified_companies_only: bool = False

    sector_ids: tuple[int, ...] = ()
    target_country_ids: tuple[int, ...] = ()
    target_industry_ids: tuple[int, ...] = ()
    target_stage_ids: tuple[int, ...] = ()
    funding_instrument_ids: tuple[int, ...] = ()
    supported_objective_ids: tuple[int, ...] = ()


# ==================================================================
# Business Matching draft persistence
# ==================================================================

@app.post("/api/matching/applications/business/draft")
def save_business_matching_draft(
    payload: BusinessMatchingApplicationPayload,
):
    """
    Create or update the authenticated user's active Business
    seek-investment draft.

    First save:
        - create one DRAFT Matching application;
        - create its Business Matching input.

    Later saves:
        - reuse the same DRAFT application;
        - update the same Business Matching input.

    This endpoint does NOT submit the application.

    It does NOT:
        - calculate Matching features;
        - perform currency conversion;
        - invoke E1 / E2;
        - calculate a Match Score.
    """

    user_id = get_authenticated_user_id()

    application_service = (
        MatchingApplicationService()
    )

    business_input_service = (
        BusinessMatchingInputService()
    )

    application_repository = (
        MatchingApplicationRepository()
    )

    try:
        # ----------------------------------------------------------
        # 1. Resolve authenticated Business context
        # ----------------------------------------------------------

        access_result = MatchingAccessService().resolve(
            user_id,
            business_profile_id=payload.business_profile_id,
        )

        business_profile_id = (
            access_result
            .access_context
            .business_profile_id
        )

        if business_profile_id is None:
            raise HTTPException(
                status_code=409,
                detail=(
                    "An active Business Profile is required "
                    "to save a Business Matching draft."
                ),
            )

        # ----------------------------------------------------------
        # 2. Reuse existing DRAFT when available
        # ----------------------------------------------------------

        application = (
            application_repository
            .get_latest_business_draft(
                user_id=user_id,
                business_profile_id=(
                    business_profile_id
                ),
                matching_action=(
                    MatchingAction.SEEK_INVESTMENT
                ),
            )
        )

        application_created = False

        # ----------------------------------------------------------
        # 3. Otherwise create one authorized DRAFT parent
        # ----------------------------------------------------------

        if application is None:
            application_result = (
                application_service.create(
                    MatchingApplicationCreateRequest(
                        user_id=user_id,
                        active_role=(
                            ActiveRole.BUSINESS
                        ),
                        matching_action=(
                            MatchingAction.SEEK_INVESTMENT
                        ),
                        business_profile_id=(
                            business_profile_id
                        ),
                    )
                )
            )

            application = (
                application_result.application
            )

            application_created = True

        # ----------------------------------------------------------
        # 4. Normalize optional browser text
        # ----------------------------------------------------------

        def optional_text(
            value: Optional[str],
        ) -> Optional[str]:
            if value is None:
                return None

            value = value.strip()

            return value or None

        # ----------------------------------------------------------
        # 5. Create or update Business input state
        # ----------------------------------------------------------

        save_result = (
            business_input_service.save_draft(
                user_id=user_id,
                request=(
                    BusinessMatchingInputCreateRequest(
                        application_id=(
                            application.application_id
                        ),

                        amount_mode=(
                            payload.amount_mode
                        ),

                        capital_requested=(
                            payload.capital_requested
                        ),

                        capital_min=(
                            payload.capital_min
                        ),

                        capital_max=(
                            payload.capital_max
                        ),

                        currency_id=(
                            payload.currency_id
                        ),

                        funding_purpose=optional_text(
                            payload.funding_purpose
                        ),

                        use_of_funds=optional_text(
                            payload.use_of_funds
                        ),

                        project_objective=optional_text(
                            payload.project_objective
                        ),

                        target_market=optional_text(
                            payload.target_market
                        ),

                        target_country_ids=(
                            payload.target_country_ids
                        ),

                        funding_instrument_ids=(
                            payload.funding_instrument_ids
                        ),

                        funding_objective_ids=(
                            payload.funding_objective_ids
                        ),
                    )
                ),
            )
        )

        business_input = (
            save_result.business_input
        )

        # ----------------------------------------------------------
        # 6. Return persisted DRAFT state
        # ----------------------------------------------------------

        return {
            "status": "saved",

            "application_created": (
                application_created
            ),

            "business_input_created": (
                save_result.created
            ),

            "application": {
                "application_id": (
                    application.application_id
                ),

                "user_id": (
                    application.user_id
                ),

                "business_profile_id": (
                    application.business_profile_id
                ),

                "active_role": (
                    application.active_role.value
                ),

                "matching_action": (
                    application.matching_action.value
                ),

                "application_status": (
                    application.status.value
                ),
            },

            "business_input": {
                "business_input_id": (
                    business_input.input_id
                ),

                "amount_mode": (
                    business_input.amount_mode
                ),

                "capital_requested": (
                    business_input.capital_requested
                ),

                "capital_min": (
                    business_input.capital_min
                ),

                "capital_max": (
                    business_input.capital_max
                ),

                "currency_id": (
                    business_input.currency_id
                ),

                "funding_purpose": (
                    business_input.funding_purpose
                ),

                "use_of_funds": (
                    business_input.use_of_funds
                ),

                "project_objective": (
                    business_input.project_objective
                ),

                "target_market": (
                    business_input.target_market
                ),

                "target_country_ids": list(
                    business_input.target_country_ids
                ),

                "funding_instrument_ids": list(
                    business_input
                    .funding_instrument_ids
                ),

                "funding_objective_ids": list(
                    business_input
                    .funding_objective_ids
                ),
            },
        }

    except UserProfileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except AccountProfileResolutionError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except MatchingApplicationServiceError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except BusinessMatchingInputServiceError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except pymysql.MySQLError as exc:
        raise database_unavailable(
            exc
        ) from exc








# ==================================================================
# UI routes
# ==================================================================

@app.get("/")
def root():
    return RedirectResponse(
        url="/matching"
    )


@app.get("/matching")
def matching_ui():
    if not UI_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail="Matching UI file could not be found.",
        )

    return FileResponse(
        UI_FILE,
        media_type="text/html",
    )


# ==================================================================
# Health routes
# ==================================================================

@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": "raymoch-matching",
    }


@app.get("/api/matching/health")
def matching_health():
    return {
        "status": "ok",
        "service": "matching-api",
        "version": "0.2.0",
    }



# ==================================================================
# Investor -> Business Match evaluation
# ==================================================================

@app.post("/api/matching/evaluate")
def evaluate_matching_candidate(
    request: MatchingEvaluateRequest,
):
    """
    Execute one supported live Matching application pair.

    The browser supplies only:

        application_id
        candidate_id

    MatchingJob and ExecutionPath are derived server-side from
    persisted application state.

    Currently attached live routes:

        A
            Individual Investor -> Business

        B
            Professional / Institutional Investor -> Business

        C-I
            Business -> Individual Investor

        C-IP
            Business -> Professional / Institutional Investor

    D1 / D2 Opportunity live-source routing remains intentionally
    deferred.
    """

    # ----------------------------------------------------------
    # 0. Validate request identifiers
    # ----------------------------------------------------------

    if request.application_id <= 0:
        raise HTTPException(
            status_code=422,
            detail="application_id must be positive.",
        )

    if request.candidate_id <= 0:
        raise HTTPException(
            status_code=422,
            detail="candidate_id must be positive.",
        )

    try:
        application_repository = (
            MatchingApplicationRepository()
        )

        # ------------------------------------------------------
        # 1. Load evaluator application first
        #
        # Authentication context is selected from persisted
        # evaluator role, never from a browser-selected path.
        # ------------------------------------------------------

        evaluator_application = (
            application_repository.get_by_id(
                request.application_id
            )
        )

        if evaluator_application is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    "Evaluator Matching application "
                    f"{request.application_id} was not found."
                ),
            )

        # ------------------------------------------------------
        # 2. Resolve authenticated user for evaluator role
        # ------------------------------------------------------

        if (
            evaluator_application.active_role
            is ActiveRole.BUSINESS
        ):
            authenticated_user_id = (
                get_authenticated_user_id()
            )

        elif (
            evaluator_application.active_role
            in {
                ActiveRole.INDIVIDUAL_INVESTOR,
                ActiveRole.PROFESSIONAL_INSTITUTIONAL_INVESTOR,
            }
        ):
            authenticated_user_id = (
                get_authenticated_investor_user_id()
            )

        else:
            raise HTTPException(
                status_code=409,
                detail=(
                    "The evaluator application does not use "
                    "a currently supported live Matching role."
                ),
            )

        # ------------------------------------------------------
        # 3. Verify evaluator ownership
        # ------------------------------------------------------

        if (
            evaluator_application.user_id
            != authenticated_user_id
        ):
            raise HTTPException(
                status_code=403,
                detail=(
                    "The selected evaluator application does "
                    "not belong to the authenticated user."
                ),
            )

        # ------------------------------------------------------
        # 4. Resolve route from persisted application state
        # ------------------------------------------------------

        selection = (
            DEFAULT_LIVE_APPLICATION_ROUTE_RUNTIME
            .resolve(
                evaluator_application_id=(
                    request.application_id
                ),
                candidate_application_id=(
                    request.candidate_id
                ),
            )
        )

        # ------------------------------------------------------
        # 5. Execute already-proven live runtime
        # ------------------------------------------------------

        execution = (
            DEFAULT_LIVE_APPLICATION_ROUTE_RUNTIME
            .execute(
                selection
            )
        )

        runtime = execution.runtime

        result = runtime.trace.result

        band = result.match_band

        # ------------------------------------------------------
        # 6. Return API-safe MatchResult
        # ------------------------------------------------------

        return {
            "result_id": str(
                result.result_id
            ),

            "application_id": (
                request.application_id
            ),

            "candidate_id": (
                request.candidate_id
            ),

            "evaluator": {
                "entity_id": (
                    result.evaluator_id
                ),
                "role": (
                    result.evaluator_role
                ),
            },

            "candidate": {
                "entity_id": (
                    result.candidate_id
                ),
                "role": (
                    result.candidate_role
                ),
            },

            "matching_goal": (
                result.matching_goal
            ),

            "matching_job": (
                result.matching_job
            ),

            "execution_path": (
                result.execution_path
            ),

            "score": (
                result.directional_score
            ),

            "band": {
                "band_id": (
                    band.band_id
                ),
                "label": (
                    band.label
                ),
                "lower_bound": (
                    band.lower_bound
                ),
                "upper_bound": (
                    band.upper_bound
                ),
            },

            "confidence": (
                result.match_confidence
            ),

            "qualified": (
                result
                .directional_treatment_qualified
            ),

            "reasons": list(
                result.reasons
            ),

            "route": {
                "matching_job": (
                    selection
                    .matching_job
                    .value
                ),
                "execution_path": (
                    selection
                    .execution_path
                    .value
                ),
                "investor_profile_id": (
                    selection.investor_id
                ),
            },

            "traceability": {
                "configuration_id": (
                    result.configuration_id
                ),

                "configuration_version": (
                    result.configuration_version
                ),

                "snapshot_id": (
                    result.snapshot_id
                ),

                "calculated_at": (
                    result
                    .directional_calculated_at
                    .isoformat()
                    if result
                    .directional_calculated_at
                    else None
                ),

                "result_created_at": (
                    result
                    .result_created_at
                    .isoformat()
                    if result
                    .result_created_at
                    else None
                ),
            },
        }

    except LiveApplicationNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except (
        LiveApplicationStateError,
        UnsupportedLiveApplicationRouteError,
    ) as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except pymysql.MySQLError as exc:
        raise database_unavailable(
            exc
        ) from exc



# ==================================================================
# Investor -> Business population matching
# ==================================================================
#
# Purpose:
#     Execute the already-proven live Path A runtime across the
#     current population of fully scoreable Business candidates.
#
# This API layer does NOT:
#     - calculate Compatibility;
#     - calculate Trust / CTI;
#     - calculate Adaptive Evidence;
#     - calculate Match Scores;
#     - modify Match Scores;
#     - create Business Matching applications;
#     - invent missing candidate source data;
#     - replace the existing pairwise /api/matching/evaluate route.
#
# Population execution is delegated to:
#
#     matching_engine.integration.population_runtime
#
# which in turn repeatedly invokes:
#
#     execute_live_path_a(...)
#
# Ranking therefore remains downstream of the existing Matching
# Engine and uses the authoritative directional Match Score.
#
# Current recommendation surfaces:
#
#     Top Matches       -> qualified ranks 1-5
#     Suggested Matches -> qualified ranks 6-10
#
# Successfully scored but S14-unqualified candidates remain visible
# in diagnostics but are not promoted into recommendation slots.
# ==================================================================


@app.get(
    "/api/matching/applications/{application_id}/matches"
)
def get_population_matches(
    application_id: int,
    candidate_limit: int = 10_000,
):
    """
    Execute population-level Individual Investor -> Business
    matching for one submitted FIND_BUSINESS application.

    The endpoint:

        1. validates the authenticated Investor application;
        2. verifies application ownership;
        3. verifies the current Path A evaluator contract;
        4. delegates candidate discovery and repeated pairwise
           execution to PopulationMatchingRuntime;
        5. returns Top Matches, Suggested Matches, the complete
           qualified ranking, scored diagnostics, and failures.

    Important:
        A successfully scored candidate is not automatically a
        recommendation.

        S14 directional treatment qualification remains authoritative.
    """

    # ----------------------------------------------------------
    # 0. Validate request identifiers
    # ----------------------------------------------------------

    if application_id <= 0:
        raise HTTPException(
            status_code=422,
            detail="application_id must be positive.",
        )

    if candidate_limit <= 0:
        raise HTTPException(
            status_code=422,
            detail="candidate_limit must be positive.",
        )

    if candidate_limit > 10_000:
        raise HTTPException(
            status_code=422,
            detail=(
                "candidate_limit cannot exceed 10000."
            ),
        )

    # ----------------------------------------------------------
    # 1. Resolve authenticated Investor identity
    # ----------------------------------------------------------

    user_id = (
        get_authenticated_investor_user_id()
    )

    try:
        application_repository = (
            MatchingApplicationRepository()
        )

        # ------------------------------------------------------
        # 2. Load evaluator application
        # ------------------------------------------------------

        evaluator_application = (
            application_repository.get_by_id(
                application_id
            )
        )

        if evaluator_application is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    "Evaluator Matching application "
                    f"{application_id} was not found."
                ),
            )

        # ------------------------------------------------------
        # 3. Verify authenticated Investor ownership
        # ------------------------------------------------------

        if evaluator_application.user_id != user_id:
            raise HTTPException(
                status_code=403,
                detail=(
                    "The selected evaluator application "
                    "does not belong to the authenticated "
                    "Investor user."
                ),
            )

        # ------------------------------------------------------
        # 4. Verify Path A evaluator contract
        # ------------------------------------------------------

        if (
            evaluator_application.active_role
            != ActiveRole.INDIVIDUAL_INVESTOR
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "Population Path A requires an "
                    "Individual Investor evaluator "
                    "application."
                ),
            )

        if (
            evaluator_application.matching_action
            != MatchingAction.FIND_BUSINESS
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "Evaluator application must be a "
                    "FIND_BUSINESS request."
                ),
            )

        if (
            evaluator_application.status
            != MatchingApplicationStatus.SUBMITTED
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "Evaluator application must be submitted."
                ),
            )

        if (
            evaluator_application.investor_profile_id
            is None
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "Evaluator application does not contain "
                    "an Investor Profile."
                ),
            )

        # ------------------------------------------------------
        # 5. Execute population runtime
        # ------------------------------------------------------
        #
        # No Matching mathematics are performed in app.py.
        #
        # population_runtime:
        #
        #     candidate discovery
        #         ->
        #     execute_live_path_a(...) x N
        #         ->
        #     successful MatchResult collection
        #         ->
        #     S14 qualification preservation
        #         ->
        #     directional_score DESC
        #         ->
        #     Top 5 / Suggested 5 / ranked output
        # ------------------------------------------------------

        population = (
            execute_population_path_a(
                evaluator_application_id=(
                    application_id
                ),
                candidate_limit=(
                    candidate_limit
                ),
                fail_fast=False,
                suppress_pairwise_stdout=True,
            )
        )

        # ------------------------------------------------------
        # 6. API serialization helper
        # ------------------------------------------------------
        #
        # This preserves the same public MatchResult vocabulary
        # used by /api/matching/evaluate.
        # ------------------------------------------------------

        def serialize_match(
            *,
            candidate_application_id: int,
            business_profile_id: int,
            result,
            rank: int | None = None,
        ) -> dict:

            band = result.match_band

            payload = {
                "candidate_id": (
                    candidate_application_id
                ),

                "business_profile_id": (
                    business_profile_id
                ),

                "result_id": str(
                    result.result_id
                ),

                "candidate": {
                    "entity_id": (
                        result.candidate_id
                    ),
                    "role": (
                        result.candidate_role
                    ),
                },

                "matching_goal": (
                    result.matching_goal
                ),

                "matching_job": (
                    result.matching_job
                ),

                "execution_path": (
                    result.execution_path
                ),

                "score": (
                    result.directional_score
                ),

                "band": {
                    "band_id": (
                        band.band_id
                    ),
                    "label": (
                        band.label
                    ),
                    "lower_bound": (
                        band.lower_bound
                    ),
                    "upper_bound": (
                        band.upper_bound
                    ),
                },

                "confidence": (
                    result.match_confidence
                ),

                "qualified": (
                    result
                    .directional_treatment_qualified
                ),

                "reasons": list(
                    result.reasons
                ),

                "traceability": {
                    "configuration_id": (
                        result.configuration_id
                    ),
                    "configuration_version": (
                        result.configuration_version
                    ),
                    "snapshot_id": (
                        result.snapshot_id
                    ),
                    "calculated_at": (
                        result
                        .directional_calculated_at
                        .isoformat()
                        if result
                        .directional_calculated_at
                        else None
                    ),
                    "result_created_at": (
                        result
                        .result_created_at
                        .isoformat()
                        if result
                        .result_created_at
                        else None
                    ),
                },
            }

            if rank is not None:
                payload["rank"] = rank

            return payload

        # ------------------------------------------------------
        # 7. Top Matches
        # ------------------------------------------------------

        top_matches = [
            serialize_match(
                rank=match.rank,
                candidate_application_id=(
                    match.candidate_application_id
                ),
                business_profile_id=(
                    match.business_profile_id
                ),
                result=(
                    match.match_result
                ),
            )
            for match
            in population.top_matches
        ]

        # ------------------------------------------------------
        # 8. Suggested Matches
        # ------------------------------------------------------

        suggested_matches = [
            serialize_match(
                rank=match.rank,
                candidate_application_id=(
                    match.candidate_application_id
                ),
                business_profile_id=(
                    match.business_profile_id
                ),
                result=(
                    match.match_result
                ),
            )
            for match
            in population.suggested_matches
        ]

        # ------------------------------------------------------
        # 9. Full qualified ranked list
        # ------------------------------------------------------

        ranked_matches = [
            serialize_match(
                rank=match.rank,
                candidate_application_id=(
                    match.candidate_application_id
                ),
                business_profile_id=(
                    match.business_profile_id
                ),
                result=(
                    match.match_result
                ),
            )
            for match
            in population.ranked_matches
        ]

        # ------------------------------------------------------
        # 10. Successfully scored population diagnostics
        # ------------------------------------------------------
        #
        # Includes S14-unqualified candidates.
        #
        # These records are useful for testing, calibration,
        # observability, and future administrative diagnostics.
        # ------------------------------------------------------

        scored_candidates = [
            serialize_match(
                candidate_application_id=(
                    candidate
                    .candidate_application_id
                ),
                business_profile_id=(
                    candidate
                    .business_profile_id
                ),
                result=(
                    candidate.match_result
                ),
            )
            for candidate
            in population.scored_candidates
        ]

        # ------------------------------------------------------
        # 11. Candidate execution failures
        # ------------------------------------------------------
        #
        # A failed candidate receives no synthetic Match Score.
        # ------------------------------------------------------

        failures = [
            {
                "candidate_id": (
                    failure
                    .candidate_application_id
                ),
                "business_profile_id": (
                    failure
                    .business_profile_id
                ),
                "error_type": (
                    failure.error_type
                ),
                "error_message": (
                    failure.error_message
                ),
            }
            for failure
            in population.failures
        ]

        # ------------------------------------------------------
        # 12. Return API-safe population result
        # ------------------------------------------------------

        return {
            "application_id": (
                population
                .evaluator_application_id
            ),

            "investor_profile_id": (
                population.investor_id
            ),

            "candidate_limit": (
                population.candidate_limit
            ),

            "counts": {
                "discovered": (
                    population
                    .discovered_candidate_count
                ),
                "scored": (
                    population
                    .scored_candidate_count
                ),
                "qualified": (
                    population
                    .qualified_candidate_count
                ),
                "unqualified": (
                    population
                    .unqualified_candidate_count
                ),
                "failed": (
                    population
                    .failed_candidate_count
                ),
                "top_matches": len(
                    population.top_matches
                ),
                "suggested_matches": len(
                    population.suggested_matches
                ),
                "recommendations": (
                    population
                    .recommendation_count
                ),
            },

            "top_matches": (
                top_matches
            ),

            "suggested_matches": (
                suggested_matches
            ),

            "ranked_matches": (
                ranked_matches
            ),

            "scored_candidates": (
                scored_candidates
            ),

            "failures": (
                failures
            ),

            "calculated_at": (
                population
                .calculated_at
                .isoformat()
            ),
        }

    # ----------------------------------------------------------
    # Population runtime contract errors
    # ----------------------------------------------------------

    except PopulationMatchingInputError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except PopulationMatchingEvaluatorError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except PopulationMatchingRuntimeError as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc

    # ----------------------------------------------------------
    # Database infrastructure failure
    # ----------------------------------------------------------

    except pymysql.MySQLError as exc:
        raise database_unavailable(
            exc
        ) from exc





# ==================================================================
# Investor -> Business candidate retrieval
# ==================================================================

@app.get(
    "/api/matching/applications/{application_id}/candidates"
)
def get_matching_candidates(
    application_id: int,
):
    """
    Return lightweight Business candidates for one submitted
    Investor FIND_BUSINESS Matching application.

    Candidate retrieval only.

    This endpoint does NOT:
        - calculate Compatibility;
        - calculate or expose Trust;
        - invoke inference;
        - invoke E1 / E2;
        - execute the Matching Engine;
        - calculate a Match Score.

    Full Match evaluation occurs only after the user explicitly
    selects a candidate.
    """

    # ----------------------------------------------------------
    # 0. Validate request identifier
    # ----------------------------------------------------------

    if application_id <= 0:
        raise HTTPException(
            status_code=422,
            detail=(
                "application_id must be positive."
            ),
        )

    # Investor-side development identity.
    # Do NOT use get_authenticated_user_id(), which currently
    # routes through MATCHING_DEV_BUSINESS_USER_ID.
    user_id = get_authenticated_investor_user_id()

    try:
        # ----------------------------------------------------------
        # 1. Load originating Investor Matching application
        # ----------------------------------------------------------

        application_repository = (
            MatchingApplicationRepository()
        )

        application = (
            application_repository.get_by_id(
                application_id
            )
        )

        if application is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    "Matching application "
                    f"{application_id} was not found."
                ),
            )

        # ----------------------------------------------------------
        # 2. Verify authenticated ownership
        # ----------------------------------------------------------

        if application.user_id != user_id:
            raise HTTPException(
                status_code=403,
                detail=(
                    "The selected Matching application "
                    "does not belong to the authenticated "
                    "Investor user."
                ),
            )

        # ----------------------------------------------------------
        # 3. Verify Investor -> Business request identity
        # ----------------------------------------------------------

        if application.active_role not in {
            ActiveRole.INDIVIDUAL_INVESTOR,
            ActiveRole.PROFESSIONAL_INSTITUTIONAL_INVESTOR,
        }:
            raise HTTPException(
                status_code=409,
                detail=(
                    "The selected Matching application "
                    "is not an Investor Matching request."
                ),
            )

        if (
            application.matching_action
            != MatchingAction.FIND_BUSINESS
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "The selected Matching application "
                    "is not a FIND_BUSINESS request."
                ),
            )

        if (
            application.status
            != MatchingApplicationStatus.SUBMITTED
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "Candidates may be retrieved only for "
                    "a submitted Matching application."
                ),
            )

        if application.investor_profile_id is None:
            raise HTTPException(
                status_code=409,
                detail=(
                    "The submitted Investor Matching "
                    "application does not contain an "
                    "Investor Profile."
                ),
            )

        # ----------------------------------------------------------
        # 4. Retrieve one current submitted application
        #    per Business candidate
        # ----------------------------------------------------------

        candidate_applications = (
            application_repository
            .list_latest_submitted_business_candidates()
        )

        # ----------------------------------------------------------
        # 5. Attach authoritative Business display state
        # ----------------------------------------------------------

        business_repository = (
            BusinessSourceRepository()
        )

        reference_repository = (
            ReferenceDataRepository()
        )

        candidates = []

        for candidate_application in candidate_applications:

            business_profile_id = (
                candidate_application.business_profile_id
            )

            if business_profile_id is None:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Candidate Business application "
                        f"{candidate_application.application_id} "
                        "does not contain a Business Profile."
                    ),
                )

            business = (
                business_repository.get_by_company_id(
                    business_profile_id
                )
            )

            if business is None:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Candidate Business source state "
                        "could not be resolved for "
                        f"Business {business_profile_id}."
                    ),
                )
            
            

            # ------------------------------------------------------
            # Resolve UI-safe reference labels.
            #
            # BusinessSourceRepository deliberately preserves raw
            # source values. Candidate display resolves only the
            # reference IDs for which an authoritative repository
            # contract currently exists.
            # ------------------------------------------------------

            sector_display = None
            country_display = None
            stage_display = None

            raw_sector = business.sector
            raw_country = business.country
            raw_stage = business.stage


            # Sector
            if raw_sector is not None:
                raw_sector_text = str(raw_sector).strip()

                if raw_sector_text.isdigit():
                    sector_record = (
                        reference_repository.get_sector_by_id(
                            int(raw_sector_text)
                        )
                    )

                    if sector_record is not None:
                        sector_display = sector_record.title

                elif raw_sector_text:
                    sector_display = raw_sector_text


            # Country
            if raw_country is not None:
                raw_country_text = str(raw_country).strip()

                if raw_country_text.isdigit():
                    country_record = (
                        reference_repository.get_country_by_id(
                            int(raw_country_text)
                        )
                    )

                    if country_record is not None:
                        country_display = country_record.name

                elif raw_country_text:
                    country_display = raw_country_text


            # Stage
            if raw_stage is not None:
                raw_stage_text = str(raw_stage).strip()

                if raw_stage_text.isdigit():
                    stage_record = (
                        reference_repository.get_stage_by_id(
                            int(raw_stage_text)
                        )
                    )

                    if stage_record is not None:
                        stage_display = stage_record.name

                elif raw_stage_text:
                    stage_display = raw_stage_text


            # Region / City currently have no canonical by-ID lookup
            # contract in ReferenceDataRepository.
            #
            # Preserve readable text, but do not expose unresolved
            # numeric identifiers as UI labels.

            region_display = None

            if business.region is not None:
                region_text = str(business.region).strip()

                if region_text and not region_text.isdigit():
                    region_display = region_text


            city_display = None

            if business.city is not None:
                city_text = str(business.city).strip()

                if city_text and not city_text.isdigit():
                    city_display = city_text




            # ------------------------------------------------------
            # Existing frontend expects:
            #
            #   x.id
            #   x.name
            #   x.meta
            #   x.amount
            #   x.reasons
            #   x.verified
            #
            # Match-related values are deliberately NOT fabricated.
            # ------------------------------------------------------

            location_parts = [
                city_display,
                region_display,
                country_display,
            ]

            location = ", ".join(
                value
                for value in location_parts
                if value
            )

            meta_parts = [
                sector_display,
                location or None,
                stage_display,
            ]

            meta = " · ".join(
                str(value)
                for value in meta_parts
                if value
            )

            candidates.append(
                {
                    # Candidate Matching application identity.
                    # The Evaluate Match endpoint will use this.
                    "id": (
                        candidate_application.application_id
                    ),

                    "candidate_application_id": (
                        candidate_application.application_id
                    ),

                    "business_profile_id": (
                        business_profile_id
                    ),

                    # Existing UI contract.
                    "name": (
                        business.company_name
                        or f"Business {business_profile_id}"
                    ),

                    "meta": meta,

                    # We are not manufacturing ticket/relevance
                    # information at this boundary.
                    "amount": "",

                    "reasons": [],

                    # Verification status is not inferred merely
                    # from the existence of a Business record.
                    "verified": False,

                    # UI-safe resolved display fields.
                    "company_name": business.company_name,
                    "sector": sector_display,
                    "country": country_display,
                    "region": region_display,
                    "city": city_display,
                    "stage": stage_display,
                }
            )

        return candidates

        

    except pymysql.MySQLError as exc:
        raise database_unavailable(
            exc
        ) from exc

# ==================================================================
# Business profile display resolution
# ==================================================================

def load_business_display_profile(
    company_id: int,
) -> dict:
    """
    Retrieve profile-owned Business information for the Matching UI.

    This is SOURCE / DISPLAY resolution only.

    It does NOT calculate:

        Sector Fit
        Geographic Fit
        Stage Fit
        Compatibility
        Trust
        Adaptive Evidence
        Match Score

    Preferred normalized sources:

        organization_industries
            -> sectors

        organization_operating_countries_all
            -> countries_all

    Legacy company fields are used only as carefully resolved
    fallbacks where normalized relationships are unavailable.
    """

    conn = None
    try:
        conn = get_connection()

        with conn.cursor() as cursor:

            # ------------------------------------------------------
            # Core Business record
            # ------------------------------------------------------

            cursor.execute(
                """
                SELECT
                    id,
                    CompanyName,
                    Sector,
                    industry_id,
                    Country,
                    Region,
                    City,
                    Stage,
                    created_at,
                    updated_at
                FROM companies
                WHERE id = %s
                LIMIT 1
                """,
                (company_id,),
            )

            company = cursor.fetchone()

            if company is None:
                raise HTTPException(
                    status_code=404,
                    detail=(
                        f"Business profile {company_id} "
                        "could not be found."
                    ),
                )

            # ------------------------------------------------------
            # Normalized Business sectors
            # ------------------------------------------------------

            cursor.execute(
                """
                SELECT
                    s.id,
                    s.title,
                    oi.is_primary
                FROM organization_industries AS oi
                INNER JOIN sectors AS s
                    ON s.id = oi.sector_id
                WHERE oi.company_id = %s
                ORDER BY
                    oi.is_primary DESC,
                    s.title ASC
                """,
                (company_id,),
            )

            sector_rows = cursor.fetchall()

            # ------------------------------------------------------
            # Fallback through company.industry_id
            # ------------------------------------------------------

            industry_row = None

            if (
                not sector_rows
                and company["industry_id"] is not None
            ):
                cursor.execute(
                    """
                    SELECT
                        i.id AS industry_id,
                        i.name AS industry_name,
                        i.code AS industry_code,
                        s.id AS sector_id,
                        s.title AS sector_title
                    FROM industries AS i
                    LEFT JOIN sectors AS s
                        ON s.id = i.sector_id
                    WHERE i.id = %s
                    LIMIT 1
                    """,
                    (company["industry_id"],),
                )

                industry_row = cursor.fetchone()

            # ------------------------------------------------------
            # Legacy Sector fallback
            #
            # Some older company records appear to store a sector
            # identifier directly in companies.Sector.
            # ------------------------------------------------------

            legacy_sector_row = None

            if (
                not sector_rows
                and industry_row is None
                and _is_numeric_identifier(
                    company["Sector"]
                )
            ):
                cursor.execute(
                    """
                    SELECT
                        id,
                        title
                    FROM sectors
                    WHERE id = %s
                    LIMIT 1
                    """,
                    (int(company["Sector"]),),
                )

                legacy_sector_row = cursor.fetchone()

            # ------------------------------------------------------
            # Normalized operating countries
            # ------------------------------------------------------

            cursor.execute(
                """
                SELECT
                    c.id,
                    c.name,
                    c.iso2,
                    c.iso3,
                    c.region,
                    c.subregion,
                    ooc.market_role
                FROM organization_operating_countries_all AS ooc
                INNER JOIN countries_all AS c
                    ON c.id = ooc.country_id
                WHERE ooc.company_id = %s
                ORDER BY
                    c.name ASC,
                    ooc.market_role ASC
                """,
                (company_id,),
            )

            country_rows = cursor.fetchall()

            # ------------------------------------------------------
            # Legacy country fallback
            # ------------------------------------------------------

            legacy_country_row = None

            if (
                not country_rows
                and _is_numeric_identifier(
                    company["Country"]
                )
            ):
                cursor.execute(
                    """
                    SELECT
                        id,
                        name,
                        iso2,
                        iso3,
                        region,
                        subregion
                    FROM countries_all
                    WHERE id = %s
                    LIMIT 1
                    """,
                    (int(company["Country"]),),
                )

                legacy_country_row = cursor.fetchone()

            # ------------------------------------------------------
            # Legacy region fallback
            # ------------------------------------------------------

            legacy_region_row = None

            if _is_numeric_identifier(
                company["Region"]
            ):
                cursor.execute(
                    """
                    SELECT
                        id,
                        name,
                        code
                    FROM regions
                    WHERE id = %s
                    LIMIT 1
                    """,
                    (int(company["Region"]),),
                )

                legacy_region_row = cursor.fetchone()

    except pymysql.MySQLError as exc:
        raise database_unavailable(exc) from exc

    finally:
        if conn is not None:
            conn.close()

    # ==============================================================
    # Sector display resolution
    # ==============================================================

    normalized_sectors = [
        {
            "id": int(row["id"]),
            "title": row["title"],
            "is_primary": bool(
                row["is_primary"]
            ),
        }
        for row in sector_rows
    ]

    if normalized_sectors:

        sector_display = ", ".join(
            row["title"]
            for row in normalized_sectors
            if row["title"]
        )

    elif industry_row is not None:

        sector_display = (
            industry_row["sector_title"]
            or industry_row["industry_name"]
        )

    elif legacy_sector_row is not None:

        sector_display = (
            legacy_sector_row["title"]
        )

    elif (
        company["Sector"] is not None
        and not _is_numeric_identifier(
            company["Sector"]
        )
    ):

        sector_display = _safe_text(
            company["Sector"]
        )

    else:
        sector_display = None

    # ==============================================================
    # Geography display resolution
    # ==============================================================

    normalized_countries = [
        {
            "id": int(row["id"]),
            "name": row["name"],
            "iso2": row["iso2"],
            "iso3": row["iso3"],
            "region": row["region"],
            "subregion": row["subregion"],
            "market_role": row["market_role"],
        }
        for row in country_rows
    ]

    geography_parts: list[str] = []

    # Prefer normalized operating-country relationships.
    if normalized_countries:
        geography_parts.extend(
            row["name"]
            for row in normalized_countries
            if row["name"]
        )

    # Otherwise use legacy country lookup.
    elif legacy_country_row is not None:
        if legacy_country_row["name"]:
            geography_parts.append(
                legacy_country_row["name"]
            )

    # Otherwise retain a readable legacy Country string,
    # but never expose an unresolved numeric ID.
    elif (
        company["Country"] is not None
        and not _is_numeric_identifier(
            company["Country"]
        )
    ):
        geography_parts.append(
            str(company["Country"]).strip()
        )

    # Add region only when it contributes additional readable
    # context and does not duplicate an existing value.
    region_display = None

    if legacy_region_row is not None:
        region_display = legacy_region_row["name"]

    elif (
        company["Region"] is not None
        and not _is_numeric_identifier(
            company["Region"]
        )
    ):
        region_display = _safe_text(
            company["Region"]
        )

    if (
        region_display
        and region_display not in geography_parts
    ):
        geography_parts.append(
            region_display
        )

    # City is included only when already human-readable.
    if (
        company["City"] is not None
        and not _is_numeric_identifier(
            company["City"]
        )
    ):
        city_display = _safe_text(
            company["City"]
        )

        if (
            city_display
            and city_display not in geography_parts
        ):
            geography_parts.insert(
                0,
                city_display,
            )

    geography_display = (
        ", ".join(geography_parts)
        if geography_parts
        else None
    )

    # ==============================================================
    # Canonical UI-facing profile
    # ==============================================================

    profile = {
        "company_name": company["CompanyName"],

        "sector": sector_display,

        "geography": geography_display,

        "stage": _safe_text(
            company["Stage"]
        ),

        "sectors": normalized_sectors,

        "operating_countries": (
            normalized_countries
        ),

        "source": {
            "company_id": company_id,
            "profile_source": "companies",
            "sector_source": (
                "organization_industries"
                if normalized_sectors
                else (
                    "industries"
                    if industry_row is not None
                    else (
                        "companies.Sector"
                        if sector_display
                        else None
                    )
                )
            ),
            "geography_source": (
                "organization_operating_countries_all"
                if normalized_countries
                else (
                    "companies.Country"
                    if geography_display
                    else None
                )
            ),
        },
    }

    if industry_row is not None:
        profile["industry"] = {
            "id": int(
                industry_row["industry_id"]
            ),
            "name": industry_row[
                "industry_name"
            ],
            "code": industry_row[
                "industry_code"
            ],
        }

    else:
        profile["industry"] = None

    return profile


# ==================================================================
# Matching selectable profile discovery
# ==================================================================

@app.get("/api/matching/profile-options")
def matching_profile_options():
    """
    Return the authenticated user's selectable Matching profiles.

    This endpoint performs profile discovery only.

    It deliberately does NOT:

        - choose an active profile;
        - resolve an ActiveRole;
        - determine allowed Matching actions;
        - calculate eligibility;
        - calculate Matching features;
        - execute the Matching Engine.

    The UI uses this response to choose one owned profile.

    The selected profile ID is then supplied to:

        /api/matching/access

    where authoritative access / role / action resolution occurs.
    """

    user_id = get_authenticated_user_id()

    try:
        resolution = (
            AccountProfileResolver()
            .resolve(user_id)
        )

        active_investors = tuple(
            profile
            for profile
            in resolution.investor_profiles
            if profile.status.lower() == "active"
        )

        active_founders = tuple(
            profile
            for profile
            in resolution.founder_profiles
            if profile.status.lower() == "active"
        )

        business_profiles = tuple(
            resolution.business_profile_ids
        )

        return {
            "user_id": user_id,

            "primary_account_class": (
                resolution
                .primary_account_class
                .value
            ),

            "available_account_classes": [
                value.value
                for value in sorted(
                    resolution
                    .available_account_classes,
                    key=lambda item: item.value,
                )
            ],

            "available_profiles": {
                "business": [
                    {
                        "profile_id": profile_id,
                    }
                    for profile_id
                    in business_profiles
                ],

                "investor": [
                    {
                        "profile_id": (
                            profile.investor_id
                        ),
                        "investor_class": (
                            profile.investor_class
                        ),
                        "investor_subtype": (
                            profile.investor_subtype
                        ),
                        "status": profile.status,
                    }
                    for profile
                    in active_investors
                ],

                "founder": [
                    {
                        "profile_id": (
                            profile.founder_id
                        ),
                        "status": profile.status,
                    }
                    for profile
                    in active_founders
                ],
            },

            "selection_required": {
                "business": (
                    len(business_profiles) > 1
                ),
                "investor": (
                    len(active_investors) > 1
                ),
                "founder": (
                    len(active_founders) > 1
                ),
            },
        }

    except UserProfileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except AccountProfileResolutionError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except pymysql.MySQLError as exc:
        raise database_unavailable(
            exc
        ) from exc


# ==================================================================
# Matching access
# ==================================================================

@app.get("/api/matching/access")
def matching_access(
    business_profile_id: Optional[int] = None,
    investor_profile_id: Optional[int] = None,
    founder_profile_id: Optional[int] = None,
):
    """
    Resolve the authenticated user's Matching UI access state.

    Optional profile IDs are accepted only for cases where the
    authenticated user owns multiple eligible profiles and the
    active profile must be selected explicitly.

    Ownership validation remains inside AccountProfileResolver.
    """

    user_id = get_authenticated_user_id()

    service = MatchingAccessService()

    try:
        result = service.resolve(
            user_id,
            business_profile_id=(
                business_profile_id
            ),
            investor_profile_id=(
                investor_profile_id
            ),
            founder_profile_id=(
                founder_profile_id
            ),
        )

    except UserProfileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except AccountProfileResolutionError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except pymysql.MySQLError as exc:
        raise database_unavailable(
            exc
        ) from exc

    context = result.access_context
    resolution = result.profile_resolution

    profile = {
        "user_id": user_id,

        "business_profile_id": (
            context.business_profile_id
        ),

        "investor_profile_id": (
            context.investor_profile_id
        ),

        "founder_profile_id": (
            context.founder_profile_id
        ),

        "company_name": None,
        "sector": None,
        "geography": None,
        "stage": None,

        "sectors": [],
        "operating_countries": [],
        "industry": None,
        "source": None,
    }
    
    

    # --------------------------------------------------------------
    # Business UI display context
    # --------------------------------------------------------------

    if context.business_profile_id is not None:

        business_profile = (
            load_business_display_profile(
                context.business_profile_id
            )
        )

        profile.update(
            business_profile
        )
    




    # --------------------------------------------------------------
    # Selectable profile context
    # --------------------------------------------------------------
    #
    # Expose only profiles the authenticated user may select.
    #
    # Relationship provenance such as direct_user_access and
    # account_links remains backend-internal.
    # --------------------------------------------------------------

    available_profiles = {
        "business": [
            {
                "profile_id": profile_id,
            }
            for profile_id
            in resolution.business_profile_ids
        ],

        "investor": [
            {
                "profile_id": profile.investor_id,
                "investor_class": profile.investor_class,
                "investor_subtype": profile.investor_subtype,
                "status": profile.status,
            }
            for profile
            in resolution.investor_profiles
            if profile.status.lower() == "active"
        ],

        "founder": [
            {
                "profile_id": profile.founder_id,
                "status": profile.status,
            }
            for profile
            in resolution.founder_profiles
            if profile.status.lower() == "active"
        ],
    }
    # --------------------------------------------------------------
    # Canonical access response
    # --------------------------------------------------------------

    return {
        "user_id": user_id,

        "primary_account_class": (
            resolution.primary_account_class.value
        ),

        "available_account_classes": [
            value.value
            for value in sorted(
                resolution.available_account_classes,
                key=lambda item: item.value,
            )
        ],

        "available_profiles": available_profiles,

        "available_roles": [
            role.value
            for role in sorted(
                result.available_roles,
                key=lambda item: item.value,
            )
        ],

        "allowed_actions": [
            action.value
            for action in sorted(
                result.allowed_actions,
                key=lambda item: item.value,
            )
        ],

        "blocked_actions": [
            action.value
            for action in sorted(
                result.blocked_actions,
                key=lambda item: item.value,
            )
        ],

        "investor_profile_required": (
            result.investor_profile_required
        ),

        "profile": profile,
    }



# ==================================================================
# Business Matching draft readback
# ==================================================================

@app.get("/api/matching/applications/business/draft")
def get_business_matching_draft(
    business_profile_id: Optional[int] = None,
):
    """
    Return the authenticated user's latest Business
    seek-investment draft and its persisted Business inputs.

    This endpoint performs persisted-state readback only.

    It does NOT:
        - calculate inference features;
        - perform currency conversion;
        - invoke E1 / E2;
        - calculate a Match Score.
    """

    user_id = get_authenticated_user_id()

    try:
        # ----------------------------------------------------------
        # 1. Resolve current Business profile context
        # ----------------------------------------------------------

        access_result = MatchingAccessService().resolve(
            user_id,
            business_profile_id=business_profile_id,
        )

        business_profile_id = (
            access_result
            .access_context
            .business_profile_id
        )

        if business_profile_id is None:
            return {
                "status": "none",
                "application": None,
            }

        # ----------------------------------------------------------
        # 2. Locate latest persisted Business draft
        # ----------------------------------------------------------

        application_repository = (
            MatchingApplicationRepository()
        )

        application = (
            application_repository
            .get_latest_business_draft(
                user_id=user_id,
                business_profile_id=(
                    business_profile_id
                ),
                matching_action=(
                    MatchingAction.SEEK_INVESTMENT
                ),
            )
        )

        if application is None:
            return {
                "status": "none",
                "application": None,
            }

        # ----------------------------------------------------------
        # 3. Load application-owned Business inputs
        # ----------------------------------------------------------

        business_input_repository = (
            BusinessMatchingInputRepository()
        )

        business_input = (
            business_input_repository
            .get_by_application_id(
                application.application_id
            )
        )

        if business_input is None:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Business draft exists but its "
                    "Business Matching input is missing."
                ),
            )

        # ----------------------------------------------------------
        # 4. Return persisted draft state
        # ----------------------------------------------------------

        return {
            "status": "found",

            "application": {
                "application_id": (
                    application.application_id
                ),

                "user_id": application.user_id,

                "business_profile_id": (
                    application.business_profile_id
                ),

                "active_role": (
                    application.active_role.value
                ),

                "matching_action": (
                    application.matching_action.value
                ),

                "application_status": (
                    application.status.value
                ),

                "created_at": (
                    application.created_at
                ),

                "updated_at": (
                    application.updated_at
                ),
            },

            "business_input": {
                "business_input_id": (
                    business_input.input_id
                ),

                "amount_mode": (
                    business_input.amount_mode
                ),

                "capital_requested": (
                    business_input.capital_requested
                ),

                "capital_min": (
                    business_input.capital_min
                ),

                "capital_max": (
                    business_input.capital_max
                ),

                "currency_id": (
                    business_input.currency_id
                ),

                "funding_purpose": (
                    business_input.funding_purpose
                ),

                "use_of_funds": (
                    business_input.use_of_funds
                ),

                "project_objective": (
                    business_input.project_objective
                ),

                "target_market": (
                    business_input.target_market
                ),

                "target_country_ids": list(
                    business_input.target_country_ids
                ),

                "funding_instrument_ids": list(
                    business_input
                    .funding_instrument_ids
                ),

                "funding_objective_ids": list(
                    business_input
                    .funding_objective_ids
                ),
            },
        }

    except UserProfileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except AccountProfileResolutionError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except pymysql.MySQLError as exc:
        raise database_unavailable(
            exc
        ) from exc


# ==================================================================
# Current Business Matching application readback
# ==================================================================

@app.get("/api/matching/applications/business/current")
def get_current_business_matching_application():
    """
    Return the authenticated user's latest current Business
    seek-investment application and its persisted Business inputs.

    Current means:

        - DRAFT
        - SUBMITTED

    CANCELLED applications are excluded.

    This endpoint performs persisted-state readback only.

    It does NOT:
        - calculate inference features;
        - perform currency conversion;
        - invoke E1 / E2;
        - calculate a Match Score.
    """

    user_id = get_authenticated_user_id()

    try:
        # ----------------------------------------------------------
        # 1. Resolve current Business profile context
        # ----------------------------------------------------------

        access_result = MatchingAccessService().resolve(
            user_id
        )

        business_profile_id = (
            access_result
            .access_context
            .business_profile_id
        )

        if business_profile_id is None:
            return {
                "status": "none",
                "application": None,
            }

        # ----------------------------------------------------------
        # 2. Locate latest current Business application
        # ----------------------------------------------------------

        application_repository = (
            MatchingApplicationRepository()
        )

        application = (
            application_repository
            .get_latest_business_application(
                user_id=user_id,
                business_profile_id=business_profile_id,
                matching_action=(
                    MatchingAction.SEEK_INVESTMENT
                ),
            )
        )

        if application is None:
            return {
                "status": "none",
                "application": None,
            }

        # ----------------------------------------------------------
        # 3. Load persisted Business inputs
        # ----------------------------------------------------------

        business_input_repository = (
            BusinessMatchingInputRepository()
        )

        business_input = (
            business_input_repository
            .get_by_application_id(
                application.application_id
            )
        )

        if business_input is None:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Current Business application exists "
                    "but its Business Matching input is missing."
                ),
            )

        # ----------------------------------------------------------
        # 4. Return persisted current application state
        # ----------------------------------------------------------

        return {
            "status": "found",

            "application": {
                "application_id": (
                    application.application_id
                ),
                "user_id": application.user_id,
                "business_profile_id": (
                    application.business_profile_id
                ),
                "active_role": (
                    application.active_role.value
                ),
                "matching_action": (
                    application.matching_action.value
                ),
                "application_status": (
                    application.status.value
                ),
                "created_at": application.created_at,
                "updated_at": application.updated_at,
            },

            "business_input": {
                "business_input_id": (
                    business_input.input_id
                ),
                "amount_mode": (
                    business_input.amount_mode
                ),
                "capital_requested": (
                    business_input.capital_requested
                ),
                "capital_min": (
                    business_input.capital_min
                ),
                "capital_max": (
                    business_input.capital_max
                ),
                "currency_id": (
                    business_input.currency_id
                ),
                "funding_purpose": (
                    business_input.funding_purpose
                ),
                "use_of_funds": (
                    business_input.use_of_funds
                ),
                "project_objective": (
                    business_input.project_objective
                ),
                "target_market": (
                    business_input.target_market
                ),
                "target_country_ids": list(
                    business_input.target_country_ids
                ),
                
                "funding_instrument_ids": list(
                    business_input
                    .funding_instrument_ids
                ),

                "funding_objective_ids": list(
                    business_input
                    .funding_objective_ids
                ),
            },
        }

    except UserProfileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except AccountProfileResolutionError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except pymysql.MySQLError as exc:
        raise database_unavailable(
            exc
        ) from exc
    
# ==================================================================
# Business Matching application persistence
# ==================================================================

@app.post("/api/matching/applications/business")
def create_business_matching_application(
    payload: BusinessMatchingApplicationPayload,
):
    """
    Create one Business seek-investment Matching application and
    persist its Business-specific application inputs.

    Runtime flow:

        authenticated user
            -> MatchingApplicationService
            -> matching_applications
            -> BusinessMatchingInputService
            -> business_matching_inputs
            -> business_matching_target_countries
            -> business_matching_funding_instruments

    This endpoint does NOT:
        - calculate Matching features;
        - perform currency conversion;
        - calculate Compatibility;
        - invoke E1 / E2;
        - calculate a Match Score.
    """

    user_id = get_authenticated_user_id()

    application_service = (
        MatchingApplicationService()
    )

    business_input_service = (
        BusinessMatchingInputService()
    )

    application_repository = (
        MatchingApplicationRepository()
    )

    try:
            # ----------------------------------------------------------
            # 1. Resolve authenticated Business profile context
            # ----------------------------------------------------------

            access_result = MatchingAccessService().resolve(
                user_id,
                business_profile_id=payload.business_profile_id,
            )

            business_profile_id = (
                access_result
                .access_context
                .business_profile_id
            )

            if business_profile_id is None:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "An active Business Profile is required "
                        "to submit a Business Matching application."
                    ),
                )

            # ----------------------------------------------------------
            # 2. Reuse the active DRAFT when one exists
            # ----------------------------------------------------------

            application = (
                application_repository
                .get_latest_business_draft(
                    user_id=user_id,
                    business_profile_id=(
                        business_profile_id
                    ),
                    matching_action=(
                        MatchingAction.SEEK_INVESTMENT
                    ),
                )
            )

            # ----------------------------------------------------------
            # 3. If no DRAFT exists, create one
            # ----------------------------------------------------------

            if application is None:
                application_result = (
                    application_service.create(
                        MatchingApplicationCreateRequest(
                            user_id=user_id,
                            active_role=(
                                ActiveRole.BUSINESS
                            ),
                            matching_action=(
                                MatchingAction.SEEK_INVESTMENT
                            ),
                            business_profile_id=(
                                business_profile_id
                            ),
                        )
                    )
                )

                application = (
                    application_result.application
                )

            # ----------------------------------------------------------
            # 4. Persist complete final Business input state
            # ----------------------------------------------------------

            business_input_result = (
                business_input_service
                .save_for_submission(
                    user_id=user_id,
                    request=(
                        BusinessMatchingInputCreateRequest(
                            application_id=(
                                application.application_id
                            ),

                            amount_mode=(
                                payload.amount_mode
                            ),

                            capital_requested=(
                                payload.capital_requested
                            ),

                            capital_min=(
                                payload.capital_min
                            ),

                            capital_max=(
                                payload.capital_max
                            ),

                            currency_id=(
                                payload.currency_id
                            ),

                            funding_purpose=(
                                payload.funding_purpose
                            ),

                            use_of_funds=(
                                payload.use_of_funds
                            ),

                            project_objective=(
                                payload.project_objective
                            ),

                            target_market=(
                                payload.target_market
                            ),

                            target_country_ids=(
                                payload.target_country_ids
                            ),

                            funding_instrument_ids=(
                                payload.funding_instrument_ids
                            ),

                            funding_objective_ids=(
                                payload.funding_objective_ids
                            ),
                        )
                    ),
                )
            )

            business_input = (
                business_input_result.business_input
            )
            # ----------------------------------------------------------
            # 5. Submit that SAME application
            # ----------------------------------------------------------

            application = (
                application_service.submit(
                    application_id=(
                        application.application_id
                    ),
                    user_id=user_id,
                )
            )

            return {
                "status": "submitted",
                "application_id": (
                    application.application_id
                ),
                "business_input_id": (
                    business_input.input_id
                ),
            }

        



    except UserProfileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except AccountProfileResolutionError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except MatchingApplicationServiceError as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc

    except BusinessMatchingInputServiceError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except pymysql.MySQLError as exc:
        raise database_unavailable(
            exc
        ) from exc
    



# ==================================================================
# Business FIND_INVESTOR Matching application persistence
# ==================================================================

@app.post(
    "/api/matching/applications/business/find-investor"
)
def create_business_find_investor_application(
    payload: BusinessMatchingApplicationPayload,
):
    """
    Create and submit one Business FIND_INVESTOR Matching application.

    The authenticated Business profile is resolved server-side.

    This application represents the Business acting in its
    Business capacity to search/evaluate eligible Investor
    candidates.

    It does NOT make the Business an Investor.

    This endpoint does NOT:

        - calculate Compatibility;
        - calculate Business Trust / CTI;
        - invoke E1 / E2;
        - calculate a Match Score;
        - select Path C-I or C-IP.

    C-I versus C-IP is determined later from the selected
    Investor candidate's authoritative active_role.
    """

    user_id = get_authenticated_user_id()

    application_service = (
        MatchingApplicationService()
    )

    business_input_service = (
        BusinessMatchingInputService()
    )

    application_repository = (
        MatchingApplicationRepository()
    )

    try:
        # ----------------------------------------------------------
        # 1. Resolve authenticated Business context
        # ----------------------------------------------------------

        access_result = (
            MatchingAccessService().resolve(
                user_id,
                business_profile_id=payload.business_profile_id,
            )
        )

        business_profile_id = (
            access_result
            .access_context
            .business_profile_id
        )

        if business_profile_id is None:
            raise HTTPException(
                status_code=409,
                detail=(
                    "An active Business Profile is required "
                    "to create a FIND_INVESTOR Matching "
                    "application."
                ),
            )

        # ----------------------------------------------------------
        # 2. Reuse existing FIND_INVESTOR draft when available
        # ----------------------------------------------------------

        application = (
            application_repository
            .get_latest_business_draft(
                user_id=user_id,
                business_profile_id=(
                    business_profile_id
                ),
                matching_action=(
                    MatchingAction.FIND_INVESTOR
                ),
            )
        )

        # ----------------------------------------------------------
        # 3. Otherwise create one authorized FIND_INVESTOR draft
        # ----------------------------------------------------------

        if application is None:
            application_result = (
                application_service.create(
                    MatchingApplicationCreateRequest(
                        user_id=user_id,

                        active_role=(
                            ActiveRole.BUSINESS
                        ),

                        matching_action=(
                            MatchingAction.FIND_INVESTOR
                        ),

                        business_profile_id=(
                            business_profile_id
                        ),
                    )
                )
            )

            application = (
                application_result.application
            )

        # ----------------------------------------------------------
        # 4. Persist Business matching inputs
        # ----------------------------------------------------------

        business_input_result = (
            business_input_service
            .save_for_submission(
                user_id=user_id,

                request=(
                    BusinessMatchingInputCreateRequest(
                        application_id=(
                            application.application_id
                        ),

                        amount_mode=(
                            payload.amount_mode
                        ),

                        capital_requested=(
                            payload.capital_requested
                        ),

                        capital_min=(
                            payload.capital_min
                        ),

                        capital_max=(
                            payload.capital_max
                        ),

                        currency_id=(
                            payload.currency_id
                        ),

                        funding_purpose=(
                            payload.funding_purpose
                        ),

                        use_of_funds=(
                            payload.use_of_funds
                        ),

                        project_objective=(
                            payload.project_objective
                        ),

                        target_market=(
                            payload.target_market
                        ),

                        target_country_ids=(
                            payload.target_country_ids
                        ),

                        funding_instrument_ids=(
                            payload.funding_instrument_ids
                        ),

                        funding_objective_ids=(
                            payload.funding_objective_ids
                        ),
                    )
                ),
            )
        )

        business_input = (
            business_input_result.business_input
        )

        # ----------------------------------------------------------
        # 5. Submit that SAME FIND_INVESTOR application
        # ----------------------------------------------------------

        application = (
            application_service.submit(
                application_id=(
                    application.application_id
                ),
                user_id=user_id,
            )
        )

        # ----------------------------------------------------------
        # 6. Return persisted application identity
        # ----------------------------------------------------------

        return {
            "status": "submitted",

            "application_id": (
                application.application_id
            ),

            "business_profile_id": (
                business_profile_id
            ),

            "business_input_id": (
                business_input.input_id
            ),

            "active_role": (
                application.active_role.value
            ),

            "matching_action": (
                application.matching_action.value
            ),

            "application_status": (
                application.status.value
            ),
        }

    except UserProfileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except AccountProfileResolutionError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except MatchingApplicationServiceError as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc

    except BusinessMatchingInputServiceError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except pymysql.MySQLError as exc:
        raise database_unavailable(
            exc
        ) from exc

# ==================================================================
# Investor Matching application persistence
# ==================================================================

@app.post("/api/matching/applications/investor")
def create_investor_matching_application(
    payload: InvestorMatchingApplicationPayload,
):
    """
    Create and submit one Investor Matching application.

    The authenticated Investor Profile is resolved server-side.
    The browser supplies Matching intent/preferences only.

    This endpoint does NOT:
        - calculate Matching features;
        - perform currency conversion;
        - calculate Compatibility;
        - invoke E1 / E2;
        - calculate a Match Score.
    """

    user_id = get_authenticated_investor_user_id()

    application_service = (
        MatchingApplicationService()
    )

    investor_input_service = (
        InvestorMatchingInputService()
    )

    application_repository = (
        MatchingApplicationRepository()
    )

    investor_context_repository = (
        InvestorMatchingApplicationContextRepository()
    )

    try:
        # ----------------------------------------------------------
        # 1. Resolve authenticated Investor context
        # ----------------------------------------------------------

        access_result = MatchingAccessService().resolve(
                user_id,
                investor_profile_id=payload.investor_profile_id,
            )

        investor_profile_id = (
            access_result
            .access_context
            .investor_profile_id
        )

        if investor_profile_id is None:
            raise HTTPException(
                status_code=409,
                detail=(
                    "An active Investor Profile is required "
                    "to submit an Investor Matching application."
                ),
            )
        
        investor_subtype = (
            access_result
            .access_context
            .investor_subtype
        )

        if (
            investor_subtype
            == InvestorSubtype.INDIVIDUAL_PERSONAL
        ):
            investor_active_role = (
                ActiveRole.INDIVIDUAL_INVESTOR
            )

        elif (
            investor_subtype
            == InvestorSubtype.PROFESSIONAL_INSTITUTIONAL
        ):
            investor_active_role = (
                ActiveRole.PROFESSIONAL_INSTITUTIONAL_INVESTOR
            )

        else:
            raise HTTPException(
                status_code=409,
                detail=(
                    "A supported Investor subtype is required "
                    "to submit an Investor Matching application."
                ),
            )   
        # ----------------------------------------------------------
        # 2. Resolve canonical Matching action
        # ----------------------------------------------------------

        matching_action = MatchingAction(
            payload.matching_action
        )

        # ----------------------------------------------------------
        # 3. Reuse matching DRAFT when available
        # ----------------------------------------------------------

        application = (
            application_repository
            .get_latest_investor_draft(
                user_id=user_id,
                investor_profile_id=(
                    investor_profile_id
                ),
                matching_action=(
                    matching_action
                ),
                active_role=investor_active_role,
            )
        )

        # ----------------------------------------------------------
        # 4. Otherwise create one authorized DRAFT
        # ----------------------------------------------------------

        if application is None:
            application_result = (
                application_service.create(
                    MatchingApplicationCreateRequest(
                        user_id=user_id,
                        active_role= investor_active_role,
                        matching_action=(
                            matching_action
                        ),
                        investor_profile_id=(
                            investor_profile_id
                        ),
                    )
                )
            )

            application = (
                application_result.application
            )

        # ----------------------------------------------------------
        # Persist application-level Investor type context
        # ----------------------------------------------------------
        #
        # This is historical/descriptive Matching data only.
        # It does NOT determine ActiveRole or execution path.
        # ----------------------------------------------------------

        if payload.declared_investor_type is not None:
            investor_context_repository.save(
                application_id=(
                    application.application_id
                ),
                investor_profile_id=(
                    investor_profile_id
                ),
                declared_investor_type=(
                    payload.declared_investor_type
                ),
            )

        # ----------------------------------------------------------
        # 5. Persist complete Investor Matching state
        # ----------------------------------------------------------

        investor_input_service.save_for_submission(
            user_id=user_id,
            request=(
                InvestorMatchingInputSaveRequest(
                    application_id=(
                        application.application_id
                    ),

                    investor_id=(
                        investor_profile_id
                    ),

                    ticket_min=(
                        payload.ticket_min
                    ),

                    ticket_max=(
                        payload.ticket_max
                    ),

                    ticket_currency_id=(
                        payload.ticket_currency_id
                    ),

                    investment_objective=_safe_text(
                        payload.investment_objective
                    ),

                    investment_mandate=_safe_text(
                        payload.investment_mandate
                    ),

                    investment_restrictions=_safe_text(
                        payload.investment_restrictions
                    ),

                    verified_companies_only=(
                        payload.verified_companies_only
                    ),

                    sector_ids=(
                        payload.sector_ids
                    ),

                    target_country_ids=(
                        payload.target_country_ids
                    ),

                    target_industry_ids=(
                        payload.target_industry_ids
                    ),

                    target_stage_ids=(
                        payload.target_stage_ids
                    ),

                    funding_instrument_ids=(
                        payload.funding_instrument_ids
                    ),

                    supported_objective_ids=(
                        payload.supported_objective_ids
                    ),
                )
            ),
        )

        # ----------------------------------------------------------
        # 6. Submit that SAME application
        # ----------------------------------------------------------

        application = (
            application_service.submit(
                application_id=(
                    application.application_id
                ),
                user_id=user_id,
            )
        )

        # ----------------------------------------------------------
        # 7. Return submission identity
        # ----------------------------------------------------------

        return {
            "application_id": (
                application.application_id
            ),
            "investor_profile_id": (
                application.investor_profile_id
            ),
            "active_role": (
                application.active_role.value
            ),
            "matching_action": (
                application.matching_action.value
            ),
            "status": (
                application.status.value
            ),
        }

    except UserProfileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except AccountProfileResolutionError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except MatchingApplicationServiceError as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc

    except InvestorMatchingInputServiceError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except pymysql.MySQLError as exc:
        raise database_unavailable(
            exc
        ) from exc



# ==================================================================
# Founder / Entrepreneur Matching application persistence
# ==================================================================

@app.post("/api/matching/applications/founder")
def create_founder_matching_application(
    payload: FounderMatchingApplicationPayload,
):
    """
    Create and submit one Founder / Entrepreneur Matching
    application.

    Supported Founder actions:

        SEEK_INVESTMENT
            Founder is available as a funding target for Path E.

        FIND_INVESTOR
            Founder is evaluating potential capital sources for
            Path F.

    Founder identity is resolved server-side.

    This endpoint does NOT:
        - calculate Compatibility;
        - calculate Trust;
        - calculate Adaptive Evidence;
        - invoke E1 / E2;
        - calculate a Match Score.
    """

    user_id = (
        get_authenticated_founder_user_id()
    )

    application_service = (
        MatchingApplicationService()
    )

    founder_input_service = (
        FounderMatchingInputService()
    )

    application_repository = (
        MatchingApplicationRepository()
    )

    try:
        # ----------------------------------------------------------
        # 1. Resolve authenticated Founder context
        # ----------------------------------------------------------

        access_result = (
            MatchingAccessService().resolve(
                user_id,
                founder_profile_id=payload.founder_profile_id,
            )
        )

        founder_profile_id = (
            access_result
            .access_context
            .founder_profile_id
        )

        if founder_profile_id is None:
            raise HTTPException(
                status_code=409,
                detail=(
                    "An active Founder / Entrepreneur "
                    "Profile is required to submit a "
                    "Founder Matching application."
                ),
            )

        # ----------------------------------------------------------
        # 2. Resolve canonical Founder action
        # ----------------------------------------------------------

        matching_action = MatchingAction(
            payload.matching_action
        )

        if matching_action not in {
            MatchingAction.SEEK_INVESTMENT,
            MatchingAction.FIND_INVESTOR,
        }:
            raise HTTPException(
                status_code=422,
                detail=(
                    "Founder Matching action must be "
                    "'seek_investment' or "
                    "'find_investor'."
                ),
            )

        # ----------------------------------------------------------
        # 3. Reuse matching DRAFT when one exists
        # ----------------------------------------------------------

        application = (
            application_repository
            .get_latest_founder_draft(
                user_id=user_id,
                founder_profile_id=(
                    founder_profile_id
                ),
                matching_action=(
                    matching_action
                ),
            )
        )

        # ----------------------------------------------------------
        # 4. Otherwise create authorized DRAFT parent
        # ----------------------------------------------------------

        if application is None:

            application_result = (
                application_service.create(
                    MatchingApplicationCreateRequest(
                        user_id=user_id,

                        active_role=(
                            ActiveRole
                            .FOUNDER_ENTREPRENEUR
                        ),

                        matching_action=(
                            matching_action
                        ),

                        founder_profile_id=(
                            founder_profile_id
                        ),
                    )
                )
            )

            application = (
                application_result.application
            )

        # ----------------------------------------------------------
        # 5. Persist complete Founder source state
        # ----------------------------------------------------------

        save_result = (
            founder_input_service
            .save_for_submission(
                user_id=user_id,

                request=(
                    FounderMatchingInputCreateRequest(
                        application_id=(
                            application
                            .application_id
                        ),

                        amount_mode=(
                            payload.amount_mode
                        ),

                        capital_requested=(
                            payload
                            .capital_requested
                        ),

                        capital_min=(
                            payload.capital_min
                        ),

                        capital_max=(
                            payload.capital_max
                        ),

                        currency_id=(
                            payload.currency_id
                        ),

                        venture_stage_id=(
                            payload
                            .venture_stage_id
                        ),

                        venture_name=_safe_text(
                            payload.venture_name
                        ),

                        venture_summary=_safe_text(
                            payload.venture_summary
                        ),

                        funding_purpose=_safe_text(
                            payload.funding_purpose
                        ),

                        use_of_funds=_safe_text(
                            payload.use_of_funds
                        ),

                        project_objective=_safe_text(
                            payload
                            .project_objective
                        ),

                        target_market=_safe_text(
                            payload.target_market
                        ),

                        sector_ids=(
                            payload.sector_ids
                        ),

                        industry_ids=(
                            payload.industry_ids
                        ),

                        target_country_ids=(
                            payload
                            .target_country_ids
                        ),

                        funding_instrument_ids=(
                            payload
                            .funding_instrument_ids
                        ),

                        funding_objective_ids=(
                            payload
                            .funding_objective_ids
                        ),
                    )
                ),
            )
        )

        founder_input = (
            save_result.founder_input
        )

        # ----------------------------------------------------------
        # 6. Submit SAME parent application
        # ----------------------------------------------------------

        application = (
            application_service.submit(
                application_id=(
                    application.application_id
                ),
                user_id=user_id,
            )
        )

        # ----------------------------------------------------------
        # 7. Return persisted state
        # ----------------------------------------------------------

        return {
            "status": "submitted",

            "application_id": (
                application.application_id
            ),

            "founder_input_id": (
                founder_input.input_id
            ),

            "user_id": (
                application.user_id
            ),

            "founder_profile_id": (
                application
                .founder_profile_id
            ),

            "active_role": (
                application.active_role.value
            ),

            "matching_action": (
                application
                .matching_action.value
            ),

            "application_status": (
                application.status.value
            ),

            "founder_input": {
                "amount_mode": (
                    founder_input.amount_mode
                ),

                "capital_requested": (
                    founder_input
                    .capital_requested
                ),

                "capital_min": (
                    founder_input.capital_min
                ),

                "capital_max": (
                    founder_input.capital_max
                ),

                "currency_id": (
                    founder_input.currency_id
                ),

                "venture_stage_id": (
                    founder_input
                    .venture_stage_id
                ),

                "venture_name": (
                    founder_input.venture_name
                ),

                "venture_summary": (
                    founder_input
                    .venture_summary
                ),

                "use_of_funds": (
                    founder_input.use_of_funds
                ),

                "project_objective": (
                    founder_input
                    .project_objective
                ),

                "target_market": (
                    founder_input.target_market
                ),

                "sector_ids": list(
                    founder_input.sector_ids
                ),

                "industry_ids": list(
                    founder_input.industry_ids
                ),

                "target_country_ids": list(
                    founder_input
                    .target_country_ids
                ),

                "funding_instrument_ids": list(
                    founder_input
                    .funding_instrument_ids
                ),

                "funding_objective_ids": list(
                    founder_input
                    .funding_objective_ids
                ),
            },
        }

    except UserProfileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except AccountProfileResolutionError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except MatchingApplicationServiceError as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc

    except FounderMatchingInputServiceError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except pymysql.MySQLError as exc:
        raise database_unavailable(
            exc
        ) from exc

# # ==================================================================
# # Development Compatibility runtime probe
# # ==================================================================

@app.get(
    "/api/matching/dev/compatibility/{application_id}"
)
def dev_matching_compatibility(
    application_id: int,
):
    """
    Development-only DB -> inference probe.

    Reads:

        Business Matching application
            -> Business source state
            -> BusinessReferenceResolver

        Investor Profile
            -> investors
            -> normalized Investor child tables
            -> InvestorSourceRepository
            -> InvestorReferenceResolver

    Then executes:

        CompatibilityFeatureRuntime
            -> six deterministic StandardizedValue results

    This endpoint does NOT:
        - change authentication;
        - establish Investor eligibility;
        - write source data;
        - invoke E1 / E2;
        - execute the Matching Engine;
        - calculate a final Match Score.
    """

    if application_id <= 0:
        raise HTTPException(
            status_code=422,
            detail=(
                "application_id must be positive."
            ),
        )

    investor_id = (
        get_dev_investor_profile_id()
    )

    try:
        # ----------------------------------------------------------
        # 1. Load parent Matching application
        # ----------------------------------------------------------

        application = (
            MatchingApplicationRepository()
            .get_by_id(
                application_id
            )
        )

        if application is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    f"Matching application "
                    f"{application_id} was not found."
                ),
            )

        company_id = (
            application.business_profile_id
        )

        if company_id is None:
            raise HTTPException(
                status_code=409,
                detail=(
                    "The selected Matching application "
                    "does not contain a Business Profile."
                ),
            )

        # ----------------------------------------------------------
        # 2. Load Business application-owned input state
        # ----------------------------------------------------------

        business_input = (
            BusinessMatchingInputRepository()
            .get_by_application_id(
                application_id
            )
        )

        if business_input is None:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Business Matching input is missing "
                    f"for application {application_id}."
                ),
            )

        # ----------------------------------------------------------
        # 3. Load Business authoritative source state
        # ----------------------------------------------------------

        business_source = (
            BusinessSourceRepository()
            .get_by_company_id(
                company_id
            )
        )

        if business_source is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    "Business source state was not found "
                    f"for company {company_id}."
                ),
            )

        # ----------------------------------------------------------
        # 4. Load Investor authoritative source state
        #
        # This is the Investor -> DB read connection.
        # ----------------------------------------------------------

        investor_source = (
            InvestorSourceRepository()
            .get_by_investor_id(
                investor_id
            )
        )

        if investor_source is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    "Investor source state was not found "
                    f"for investor {investor_id}."
                ),
            )

        # ----------------------------------------------------------
        # 5. Resolve canonical reference state
        # ----------------------------------------------------------

        reference_repository = (
            ReferenceDataRepository()
        )

        business_resolver = (
            BusinessReferenceResolver(
                reference_reader=(
                    reference_repository
                )
            )
        )

        investor_resolver = (
            InvestorReferenceResolver(
                reference_reader=(
                    reference_repository
                )
            )
        )

        resolved_business = (
            business_resolver.resolve(
                profile=business_source,
                matching_input=business_input,
            )
        )

        resolved_investor = (
            investor_resolver.resolve(
                source=investor_source
            )
        )

        # ----------------------------------------------------------
        # 6. Run the existing six-feature runtime
        # ----------------------------------------------------------

        result = (
            CompatibilityFeatureRuntime()
            .calculate(
                business=resolved_business,
                investor=resolved_investor,
            )
        )


        # ----------------------------------------------------------
        # 6A. Resolve active Compatibility configuration
        # ----------------------------------------------------------

        configuration = (
            DEFAULT_CONFIGURATION_REGISTRY.get(
                job=(
                    MatchingJob
                    .INDIVIDUAL_INVESTOR_TO_BUSINESS
                ),
                path=ExecutionPath.A,
            )
        )

        compatibility_policy = (
            build_compatibility_feature_policy(
                configuration=configuration
            )
        )

        # ----------------------------------------------------------
        # 6B. Aggregate six fit features -> Compatibility C
        # ----------------------------------------------------------

        compatibility_score = (
            DEFAULT_COMPATIBILITY_CALCULATOR
            .calculate(
                feature_values=(
                    result.as_mapping()
                ),
                policy=(
                    compatibility_policy
                ),
                metadata={
                    "application_id": application_id,
                    "company_id": company_id,
                    "investor_id": investor_id,
                },
            )
        )
        # ----------------------------------------------------------
        # 7. Observable development response
        # ----------------------------------------------------------

        return {
            "status": "ok",

            "application_id": (
                result.application_id
            ),

            "company_id": (
                result.company_id
            ),

            "investor_id": (
                result.investor_id
            ),

            "resolution_debug": {
                "business": {
                    "canonical_funding_objectives": list(
                        resolved_business
                        .canonical_funding_objectives
                    ),

                    "unresolved_project_objective_text": (
                        resolved_business
                        .unresolved_project_objective_text
                    ),

                    "current_stage": (
                        resolved_business.current_stage
                    ),

                    "unresolved_stage_value": (
                        resolved_business
                        .unresolved_stage_value
                    ),
                },

                "investor": {
                    "supported_objectives": list(
                        resolved_investor
                        .supported_objectives
                    ),

                    "unresolved_objective_ids": list(
                        resolved_investor
                        .unresolved_objective_ids
                    ),

                    "target_stages": list(
                        resolved_investor
                        .target_stages
                    ),

                    "unresolved_stage_ids": list(
                        resolved_investor
                        .unresolved_stage_ids
                    ),
                },
            },

            "features": [
                {
                    "variable": (
                        feature.variable.value
                    ),

                    "state": (
                        feature.state.value
                    ),

                    "value": (
                        feature.value
                    ),

                    "metadata": dict(
                        feature.metadata
                    ),
                }
                for feature in result.values
            ],
        }

    except pymysql.MySQLError as exc:
        raise database_unavailable(
            exc
        ) from exc
    

# ==================================================================
# Matching reference data
# ==================================================================
@app.get("/api/matching/reference-data")
def matching_reference_data():
    """
    Return live canonical reference data used by the Matching UI.

    All dropdowns and multi-select controls should consume these
    database-backed values rather than hard-coded HTML options.

    This endpoint returns reference/source data only.

    It does NOT:
        - calculate Matching features;
        - calculate Compatibility;
        - perform currency conversion;
        - calculate Ticket Fit;
        - calculate a Match Score.
    """

    conn = None
    try:
        conn = get_connection()

        with conn.cursor() as cursor:

            # ======================================================
            # Sectors
            # ======================================================

            cursor.execute(
                """
                SELECT
                    id,
                    title,
                    description
                FROM sectors
                ORDER BY
                    title ASC,
                    id ASC
                """
            )

            sector_rows = cursor.fetchall()


            # ======================================================
            # Industries
            # ======================================================

            cursor.execute(
                """
                SELECT
                    id,
                    sector_id,
                    name,
                    code,
                    description
                FROM industries
                ORDER BY
                    name ASC,
                    id ASC
                """
            )

            industry_rows = cursor.fetchall()


            # ======================================================
            # All countries
            # ======================================================

            cursor.execute(
                """
                SELECT
                    id,
                    name,
                    iso2,
                    iso3,
                    country_code,
                    region,
                    subregion,
                    currency,
                    currency_symbol
                FROM countries_all
                WHERE status = 1
                ORDER BY
                    name ASC,
                    id ASC
                """
            )

            country_rows = cursor.fetchall()


            # ======================================================
            # African countries
            # ======================================================

            cursor.execute(
                """
                SELECT
                    ca.id,
                    ca.country_code,
                    ca.country_name,
                    ca.region_id,
                    ca.flag_icon,
                    ca.countries_all_id
                FROM countries_africans AS ca
                ORDER BY
                    ca.country_name ASC,
                    ca.id ASC
                """
            )

            african_country_rows = cursor.fetchall()


            # ======================================================
            # Regions
            # ======================================================

            cursor.execute(
                """
                SELECT
                    id,
                    name,
                    code,
                    description
                FROM regions
                ORDER BY
                    name ASC,
                    id ASC
                """
            )

            region_rows = cursor.fetchall()


            # ======================================================
            # Business stages
            # ======================================================

            cursor.execute(
                """
                SELECT
                    id,
                    name,
                    code,
                    description
                FROM stages
                ORDER BY
                    name ASC,
                    id ASC
                """
            )

            stage_rows = cursor.fetchall()


            # ======================================================
            # Ticket currencies
            # ======================================================

            cursor.execute(
                """
                SELECT
                    id,
                    name,
                    country_name,
                    code,
                    description
                FROM ticket_currency
                WHERE code IS NOT NULL
                  AND TRIM(code) <> ''
                ORDER BY
                    code ASC,
                    name ASC,
                    id ASC
                """
            )

            currency_rows = cursor.fetchall()


            # ======================================================
            # Funding instruments
            # ======================================================

            cursor.execute(
                """
                SELECT
                    id,
                    code,
                    name,
                    description
                FROM funding_instruments
                WHERE is_active = 1
                ORDER BY
                    name ASC,
                    id ASC
                """
            )

            instrument_rows = cursor.fetchall()

            # ======================================================
            # Funding objectives
            # ======================================================

            cursor.execute(
                """
                SELECT
                    id,
                    code,
                    name,
                    description,
                    taxonomy_version
                FROM funding_objectives
                WHERE is_active = 1
                ORDER BY
                    name ASC,
                    id ASC
                """
            )

            objective_rows = cursor.fetchall()

    except pymysql.MySQLError as exc:
        raise database_unavailable(exc) from exc

    finally:
        if conn is not None:
            conn.close()


    # ==============================================================
    # API response
    # ==============================================================

    return {

        "sectors": [
            {
                "id": int(row["id"]),
                "title": row["title"],
                "name": row["title"],
                "description": row["description"],
            }
            for row in sector_rows
        ],


        "industries": [
            {
                "id": int(row["id"]),
                "sector_id": (
                    int(row["sector_id"])
                    if row["sector_id"] is not None
                    else None
                ),
                "name": row["name"],
                "code": row["code"],
                "description": row["description"],
            }
            for row in industry_rows
        ],


        "countries": [
            {
                "id": int(row["id"]),
                "name": row["name"],
                "iso2": row["iso2"],
                "iso3": row["iso3"],
                "country_code": row["country_code"],
                "region": row["region"],
                "subregion": row["subregion"],
                "currency": row["currency"],
                "currency_symbol": row[
                    "currency_symbol"
                ],
            }
            for row in country_rows
        ],


        "african_countries": [
            {
                "id": int(row["id"]),
                "country_code": row["country_code"],
                "name": row["country_name"],
                "country_name": row["country_name"],

                "region_id": (
                    int(row["region_id"])
                    if row["region_id"] is not None
                    else None
                ),

                "flag_icon": row["flag_icon"],

                "countries_all_id": (
                    int(row["countries_all_id"])
                    if row["countries_all_id"] is not None
                    else None
                ),
            }
            for row in african_country_rows
        ],


        "regions": [
            {
                "id": int(row["id"]),
                "name": row["name"],
                "code": row["code"],
                "description": row["description"],
            }
            for row in region_rows
        ],


        "stages": [
            {
                "id": int(row["id"]),
                "name": row["name"],
                "code": row["code"],
                "description": row["description"],
            }
            for row in stage_rows
        ],


        "currencies": [
            {
                "id": int(row["id"]),
                "name": row["name"],
                "country_name": row["country_name"],
                "code": row["code"],
                "description": row["description"],
            }
            for row in currency_rows
        ],


        "funding_instruments": [
            {
                "id": int(row["id"]),
                "code": row["code"],
                "name": row["name"],
                "label": row["name"],
                "description": row["description"],
            }
            for row in instrument_rows
        ],


        "funding_objectives": [
            {
                "id": int(row["id"]),
                "code": row["code"],
                "name": row["name"],
                "label": row["name"],
                "description": row["description"],
                "taxonomy_version": (
                    row["taxonomy_version"]
                ),
            }
            for row in objective_rows
        ],


        # Useful for debugging and UI initialization.
        "counts": {
            "sectors": len(sector_rows),
            "industries": len(industry_rows),
            "countries": len(country_rows),
            "african_countries": len(
                african_country_rows
            ),
            "regions": len(region_rows),
            "stages": len(stage_rows),
            "currencies": len(currency_rows),
            "funding_instruments": len(
                instrument_rows
            ),
            "funding_objectives": len(
                objective_rows
            ),
        },
    }


# ==================================================================
# Founder / Investor population matching
# ==================================================================
#
# Supported persisted evaluator directions:
#
#     Path E
#         Investor FIND_FOUNDER
#             ->
#         Founder SEEK_INVESTMENT population
#
#     Path F
#         Founder FIND_INVESTOR
#             ->
#         Investor FIND_FOUNDER population
#
# The browser does NOT select E or F.
#
# Direction is derived from the persisted evaluator application.
#
# This API layer does NOT calculate Matching mathematics.
# ==================================================================


@app.get(
    "/api/matching/applications/{application_id}/founder-matches"
)
def get_founder_population_matches(
    application_id: int,
    candidate_limit: int = 10_000,
):
    """
    Execute Founder / Investor population Matching.

    Persisted evaluator state determines the route:

        Investor FIND_FOUNDER
            -> Path E

        Founder FIND_INVESTOR
            -> Path F
    """

    from matching_engine.integration.founder_population_runtime import (
        FounderPopulationEvaluatorError,
        FounderPopulationInputError,
        FounderPopulationRuntimeError,
        execute_population_path_e,
        execute_population_path_f,
    )

    # ----------------------------------------------------------
    # 0. Validate request
    # ----------------------------------------------------------

    if application_id <= 0:
        raise HTTPException(
            status_code=422,
            detail=(
                "application_id must be positive."
            ),
        )

    if candidate_limit <= 0:
        raise HTTPException(
            status_code=422,
            detail=(
                "candidate_limit must be positive."
            ),
        )

    if candidate_limit > 10_000:
        raise HTTPException(
            status_code=422,
            detail=(
                "candidate_limit cannot exceed 10000."
            ),
        )

    try:

        application_repository = (
            MatchingApplicationRepository()
        )

        # ------------------------------------------------------
        # 1. Load persisted evaluator
        # ------------------------------------------------------

        evaluator = (
            application_repository.get_by_id(
                application_id
            )
        )

        if evaluator is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    "Evaluator Matching application "
                    f"{application_id} was not found."
                ),
            )

        # ------------------------------------------------------
        # 2. Derive route + authenticated identity
        # ------------------------------------------------------

        if (
            evaluator.active_role
            in {
                ActiveRole.INDIVIDUAL_INVESTOR,
                ActiveRole.PROFESSIONAL_INSTITUTIONAL_INVESTOR,
            }
            and evaluator.matching_action
            == MatchingAction.FIND_FOUNDER
        ):

            execution_path = "E"

            authenticated_user_id = (
                get_authenticated_investor_user_id()
            )

        elif (
            evaluator.active_role
            == ActiveRole.FOUNDER_ENTREPRENEUR
            and evaluator.matching_action
            == MatchingAction.FIND_INVESTOR
        ):

            execution_path = "F"

            authenticated_user_id = (
                get_authenticated_founder_user_id()
            )

        else:
            raise HTTPException(
                status_code=409,
                detail=(
                    "The selected Matching application "
                    "does not represent a supported "
                    "Founder / Investor population route."
                ),
            )

        # ------------------------------------------------------
        # 3. Ownership
        # ------------------------------------------------------

        if (
            evaluator.user_id
            != authenticated_user_id
        ):
            raise HTTPException(
                status_code=403,
                detail=(
                    "The selected evaluator application "
                    "does not belong to the authenticated "
                    "user."
                ),
            )

        # ------------------------------------------------------
        # 4. Submitted state
        # ------------------------------------------------------

        if (
            evaluator.status
            != MatchingApplicationStatus.SUBMITTED
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "Population Matching requires a "
                    "submitted evaluator application."
                ),
            )

        # ------------------------------------------------------
        # 5. Execute authoritative population runtime
        # ------------------------------------------------------

        if execution_path == "E":

            population = (
                execute_population_path_e(
                    evaluator_application_id=(
                        application_id
                    ),
                    candidate_limit=(
                        candidate_limit
                    ),
                    fail_fast=False,
                    suppress_pairwise_stdout=True,
                )
            )

        else:

            population = (
                execute_population_path_f(
                    evaluator_application_id=(
                        application_id
                    ),
                    candidate_limit=(
                        candidate_limit
                    ),
                    fail_fast=False,
                    suppress_pairwise_stdout=True,
                )
            )

        # ------------------------------------------------------
        # 6. Match serialization
        # ------------------------------------------------------

        def serialize_match(
            *,
            candidate_application_id: int,
            candidate_profile_id: int,
            candidate_profile_kind: str,
            result,
            rank: int | None = None,
        ) -> dict:

            band = result.match_band

            payload = {
                "candidate_id": (
                    candidate_application_id
                ),

                "candidate_profile": {
                    "kind": (
                        candidate_profile_kind
                    ),
                    "profile_id": (
                        candidate_profile_id
                    ),
                },

                "result_id": str(
                    result.result_id
                ),

                "candidate": {
                    "entity_id": (
                        result.candidate_id
                    ),
                    "role": (
                        result.candidate_role
                    ),
                },

                "matching_goal": (
                    result.matching_goal
                ),

                "matching_job": (
                    result.matching_job
                ),

                "execution_path": (
                    result.execution_path
                ),

                "score": (
                    result.directional_score
                ),

                "band": {
                    "band_id": (
                        band.band_id
                    ),
                    "label": (
                        band.label
                    ),
                    "lower_bound": (
                        band.lower_bound
                    ),
                    "upper_bound": (
                        band.upper_bound
                    ),
                },

                "confidence": (
                    result.match_confidence
                ),

                "qualified": (
                    result
                    .directional_treatment_qualified
                ),

                "reasons": list(
                    result.reasons
                ),

                "traceability": {
                    "configuration_id": (
                        result.configuration_id
                    ),
                    "configuration_version": (
                        result.configuration_version
                    ),
                    "snapshot_id": (
                        result.snapshot_id
                    ),
                    "calculated_at": (
                        result
                        .directional_calculated_at
                        .isoformat()
                        if result
                        .directional_calculated_at
                        else None
                    ),
                    "result_created_at": (
                        result
                        .result_created_at
                        .isoformat()
                        if result
                        .result_created_at
                        else None
                    ),
                },
            }

            if rank is not None:
                payload["rank"] = rank

            return payload

        # ------------------------------------------------------
        # 7. Recommendation surfaces
        # ------------------------------------------------------

        top_matches = [
            serialize_match(
                rank=match.rank,
                candidate_application_id=(
                    match.candidate_application_id
                ),
                candidate_profile_id=(
                    match.candidate_profile_id
                ),
                candidate_profile_kind=(
                    match.candidate_profile_kind
                ),
                result=(
                    match.match_result
                ),
            )
            for match
            in population.top_matches
        ]

        suggested_matches = [
            serialize_match(
                rank=match.rank,
                candidate_application_id=(
                    match.candidate_application_id
                ),
                candidate_profile_id=(
                    match.candidate_profile_id
                ),
                candidate_profile_kind=(
                    match.candidate_profile_kind
                ),
                result=(
                    match.match_result
                ),
            )
            for match
            in population.suggested_matches
        ]

        ranked_matches = [
            serialize_match(
                rank=match.rank,
                candidate_application_id=(
                    match.candidate_application_id
                ),
                candidate_profile_id=(
                    match.candidate_profile_id
                ),
                candidate_profile_kind=(
                    match.candidate_profile_kind
                ),
                result=(
                    match.match_result
                ),
            )
            for match
            in population.ranked_matches
        ]

        scored_candidates = [
            serialize_match(
                candidate_application_id=(
                    candidate
                    .candidate_application_id
                ),
                candidate_profile_id=(
                    candidate
                    .candidate_profile_id
                ),
                candidate_profile_kind=(
                    candidate
                    .candidate_profile_kind
                ),
                result=(
                    candidate.match_result
                ),
            )
            for candidate
            in population.scored_candidates
        ]

        failures = [
            {
                "candidate_id": (
                    failure
                    .candidate_application_id
                ),
                "candidate_profile": {
                    "kind": (
                        failure
                        .candidate_profile_kind
                    ),
                    "profile_id": (
                        failure
                        .candidate_profile_id
                    ),
                },
                "error_type": (
                    failure.error_type
                ),
                "error_message": (
                    failure.error_message
                ),
            }
            for failure
            in population.failures
        ]

        # ------------------------------------------------------
        # 8. API response
        # ------------------------------------------------------

        return {
            "application_id": (
                population
                .evaluator_application_id
            ),

            "execution_path": (
                population.execution_path
            ),

            "evaluator_profile": {
                "kind": (
                    population
                    .evaluator_profile_kind
                ),
                "profile_id": (
                    population
                    .evaluator_profile_id
                ),
            },

            "candidate_limit": (
                population.candidate_limit
            ),

            "counts": {
                "discovered": (
                    population
                    .discovered_candidate_count
                ),
                "scored": (
                    population
                    .scored_candidate_count
                ),
                "qualified": (
                    population
                    .qualified_candidate_count
                ),
                "unqualified": (
                    population
                    .unqualified_candidate_count
                ),
                "failed": (
                    population
                    .failed_candidate_count
                ),
                "top_matches": len(
                    population.top_matches
                ),
                "suggested_matches": len(
                    population.suggested_matches
                ),
                "recommendations": (
                    population
                    .recommendation_count
                ),
            },

            "top_matches": (
                top_matches
            ),

            "suggested_matches": (
                suggested_matches
            ),

            "ranked_matches": (
                ranked_matches
            ),

            "scored_candidates": (
                scored_candidates
            ),

            "failures": (
                failures
            ),

            "calculated_at": (
                population
                .calculated_at
                .isoformat()
            ),
        }

    except FounderPopulationInputError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except FounderPopulationEvaluatorError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except FounderPopulationRuntimeError as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc

    except pymysql.MySQLError as exc:
        raise database_unavailable(
            exc
        ) from exc



# ==================================================================
# Professional Investor -> Business population matching
# Path B
# ==================================================================

@app.get(
    "/api/matching/applications/"
    "{application_id}/professional-business-matches"
)
def get_path_b_population_matches(
    application_id: int,
    candidate_limit: int = 10_000,
):
    """
    Execute population-level Professional / Institutional
    Investor -> Business Path B matching.
    """

    from matching_engine.integration.path_b_population_runtime import (
        PathBPopulationEvaluatorError,
        PathBPopulationInputError,
        PathBPopulationRuntimeError,
        execute_population_path_b,
    )

    if application_id <= 0:
        raise HTTPException(
            status_code=422,
            detail="application_id must be positive.",
        )

    if candidate_limit <= 0:
        raise HTTPException(
            status_code=422,
            detail="candidate_limit must be positive.",
        )

    if candidate_limit > 10_000:
        raise HTTPException(
            status_code=422,
            detail="candidate_limit cannot exceed 10000.",
        )

    user_id = (
        get_authenticated_investor_user_id()
    )

    try:

        repository = (
            MatchingApplicationRepository()
        )

        evaluator = (
            repository.get_by_id(
                application_id
            )
        )

        if evaluator is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    "Evaluator Matching application "
                    f"{application_id} was not found."
                ),
            )

        if evaluator.user_id != user_id:
            raise HTTPException(
                status_code=403,
                detail=(
                    "The selected evaluator application "
                    "does not belong to the authenticated "
                    "Investor user."
                ),
            )

        if (
            evaluator.active_role
            != ActiveRole
            .PROFESSIONAL_INSTITUTIONAL_INVESTOR
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "Path B requires a Professional / "
                    "Institutional Investor evaluator."
                ),
            )

        if (
            evaluator.matching_action
            != MatchingAction.FIND_BUSINESS
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "Path B evaluator must use "
                    "FIND_BUSINESS."
                ),
            )

        if (
            evaluator.status
            != MatchingApplicationStatus.SUBMITTED
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "Path B evaluator must be submitted."
                ),
            )

        population = (
            execute_population_path_b(
                evaluator_application_id=(
                    application_id
                ),
                candidate_limit=(
                    candidate_limit
                ),
                fail_fast=False,
                suppress_pairwise_stdout=True,
            )
        )

        def serialize_match(
            match,
        ):
            result = match.match_result
            band = result.match_band

            return {
                "rank": match.rank,
                "candidate_id": (
                    match.candidate_application_id
                ),
                "business_profile_id": (
                    match.business_profile_id
                ),
                "matching_job": (
                    result.matching_job
                ),
                "execution_path": (
                    result.execution_path
                ),
                "score": (
                    result.directional_score
                ),
                "band": {
                    "band_id": band.band_id,
                    "label": band.label,
                    "lower_bound": band.lower_bound,
                    "upper_bound": band.upper_bound,
                },
                "qualified": (
                    result
                    .directional_treatment_qualified
                ),
                "confidence": (
                    result.match_confidence
                ),
                "reasons": list(
                    result.reasons
                ),
            }

        return {
            "application_id": (
                population
                .evaluator_application_id
            ),
            "investor_profile_id": (
                population.investor_id
            ),
            "execution_path": "B",
            "counts": {
                "discovered": (
                    population
                    .discovered_candidate_count
                ),
                "scored": (
                    population
                    .scored_candidate_count
                ),
                "qualified": (
                    population
                    .qualified_candidate_count
                ),
                "unqualified": (
                    population
                    .unqualified_candidate_count
                ),
                "failed": (
                    population
                    .failed_candidate_count
                ),
                "top_matches": len(
                    population.top_matches
                ),
                "suggested_matches": len(
                    population.suggested_matches
                ),
                "recommendations": (
                    population
                    .recommendation_count
                ),
            },
            "top_matches": [
                serialize_match(match)
                for match
                in population.top_matches
            ],
            "suggested_matches": [
                serialize_match(match)
                for match
                in population.suggested_matches
            ],
            "ranked_matches": [
                serialize_match(match)
                for match
                in population.ranked_matches
            ],
            "failures": [
                {
                    "candidate_id": (
                        failure
                        .candidate_application_id
                    ),
                    "business_profile_id": (
                        failure
                        .business_profile_id
                    ),
                    "error_type": (
                        failure.error_type
                    ),
                    "error_message": (
                        failure.error_message
                    ),
                }
                for failure
                in population.failures
            ],
            "calculated_at": (
                population
                .calculated_at
                .isoformat()
            ),
        }

    except PathBPopulationInputError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except PathBPopulationEvaluatorError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except PathBPopulationRuntimeError as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc

    except pymysql.MySQLError as exc:
        raise database_unavailable(
            exc
        ) from exc


# ==================================================================
# Business -> Investor population matching
# Paths C-I / C-IP
# ==================================================================

@app.get(
    "/api/matching/applications/"
    "{application_id}/investor-matches"
)
def get_business_investor_population_matches(
    application_id: int,
    candidate_limit: int = 10_000,
):
    """
    Execute one Business FIND_INVESTOR population.

    Candidate route is derived server-side:

        Individual Investor
            -> C-I

        Professional / Institutional Investor
            -> C-IP
    """

    from matching_engine.integration.business_investor_population_runtime import (
        BusinessInvestorPopulationEvaluatorError,
        BusinessInvestorPopulationInputError,
        BusinessInvestorPopulationRuntimeError,
        execute_business_investor_population,
    )

    if application_id <= 0:
        raise HTTPException(
            status_code=422,
            detail="application_id must be positive.",
        )

    if candidate_limit <= 0:
        raise HTTPException(
            status_code=422,
            detail="candidate_limit must be positive.",
        )

    if candidate_limit > 10_000:
        raise HTTPException(
            status_code=422,
            detail="candidate_limit cannot exceed 10000.",
        )

    user_id = (
        get_authenticated_user_id()
    )

    try:

        repository = (
            MatchingApplicationRepository()
        )

        evaluator = (
            repository.get_by_id(
                application_id
            )
        )

        if evaluator is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    "Evaluator Matching application "
                    f"{application_id} was not found."
                ),
            )

        if evaluator.user_id != user_id:
            raise HTTPException(
                status_code=403,
                detail=(
                    "The selected evaluator application "
                    "does not belong to the authenticated "
                    "Business user."
                ),
            )

        if (
            evaluator.active_role
            != ActiveRole.BUSINESS
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "Business -> Investor population "
                    "requires a Business evaluator."
                ),
            )

        if (
            evaluator.matching_action
            != MatchingAction.FIND_INVESTOR
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "Business evaluator must use "
                    "FIND_INVESTOR."
                ),
            )

        if (
            evaluator.status
            != MatchingApplicationStatus.SUBMITTED
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "Business evaluator must be submitted."
                ),
            )

        population = (
            execute_business_investor_population(
                evaluator_application_id=(
                    application_id
                ),
                candidate_limit=(
                    candidate_limit
                ),
                fail_fast=False,
                suppress_pairwise_stdout=True,
            )
        )

        def serialize_match(
            match,
        ):
            result = match.match_result
            band = result.match_band

            return {
                "rank": match.rank,
                "candidate_id": (
                    match.candidate_application_id
                ),
                "investor_profile_id": (
                    match.investor_profile_id
                ),
                "investor_role": (
                    match.investor_role
                ),
                "execution_path": (
                    match.execution_path
                ),
                "matching_job": (
                    result.matching_job
                ),
                "score": (
                    result.directional_score
                ),
                "band": {
                    "band_id": band.band_id,
                    "label": band.label,
                    "lower_bound": band.lower_bound,
                    "upper_bound": band.upper_bound,
                },
                "qualified": (
                    result
                    .directional_treatment_qualified
                ),
                "confidence": (
                    result.match_confidence
                ),
                "reasons": list(
                    result.reasons
                ),
            }

        return {
            "application_id": (
                population
                .evaluator_application_id
            ),
            "business_profile_id": (
                population.business_profile_id
            ),
            "counts": {
                "discovered": (
                    population
                    .discovered_candidate_count
                ),
                "scored": (
                    population
                    .scored_candidate_count
                ),
                "qualified": (
                    population
                    .qualified_candidate_count
                ),
                "unqualified": (
                    population
                    .unqualified_candidate_count
                ),
                "failed": (
                    population
                    .failed_candidate_count
                ),
                "c_i": (
                    population.path_c_i_count
                ),
                "c_ip": (
                    population.path_c_ip_count
                ),
                "top_matches": len(
                    population.top_matches
                ),
                "suggested_matches": len(
                    population.suggested_matches
                ),
                "recommendations": (
                    population
                    .recommendation_count
                ),
            },
            "top_matches": [
                serialize_match(match)
                for match
                in population.top_matches
            ],
            "suggested_matches": [
                serialize_match(match)
                for match
                in population.suggested_matches
            ],
            "ranked_matches": [
                serialize_match(match)
                for match
                in population.ranked_matches
            ],
            "failures": [
                {
                    "candidate_id": (
                        failure
                        .candidate_application_id
                    ),
                    "investor_profile_id": (
                        failure
                        .investor_profile_id
                    ),
                    "investor_role": (
                        failure.investor_role
                    ),
                    "error_type": (
                        failure.error_type
                    ),
                    "error_message": (
                        failure.error_message
                    ),
                }
                for failure
                in population.failures
            ],
            "calculated_at": (
                population
                .calculated_at
                .isoformat()
            ),
        }

    except BusinessInvestorPopulationInputError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except BusinessInvestorPopulationEvaluatorError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except BusinessInvestorPopulationRuntimeError as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc

    except pymysql.MySQLError as exc:
        raise database_unavailable(
            exc
        ) from exc
