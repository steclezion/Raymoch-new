"""
Business -> Investor Population Runtime
=======================================

Direction
---------
Business -> Investor

Candidate routing
-----------------
Individual / Personal Investor
    -> Path C-I

Professional / Institutional Investor
    -> Path C-IP

This module contains NO Matching mathematics.

It only:

    - validates the Business FIND_INVESTOR evaluator;
    - discovers latest submitted Investor FIND_BUSINESS candidates;
    - selects C-I or C-IP from persisted candidate active_role;
    - executes the existing live pairwise runtime;
    - preserves failures;
    - ranks successful MatchResult objects;
    - exposes recommendation surfaces containing only
      S14-qualified results.
"""

from __future__ import annotations

from contextlib import redirect_stdout
from dataclasses import dataclass
from datetime import datetime, timezone
from io import StringIO
from typing import Callable


from infrastructure.repositories.matching_application_repository import (
    MatchingApplicationRepository,
)

from matching_engine.access import (
    ActiveRole,
    MatchingAction,
)

from matching_engine.application.models import (
    MatchingApplicationRecord,
    MatchingApplicationStatus,
)

from matching_engine.integration.execution_runtime import (
    DirectionalRuntimeResult,
)

from matching_engine.integration.path_c_i_runtime import (
    execute_live_path_c_i,
)

from matching_engine.integration.path_c_ip_runtime import (
    execute_live_path_c_ip,
)

from matching_engine.output import (
    MatchResult,
)


# ============================================================
# CONSTANTS
# ============================================================

TOP_MATCH_LIMIT = 5

SUGGESTED_MATCH_LIMIT = 5


RELATED_MATCH_LIMIT = 5


RELATED_COMPATIBILITY_FLOOR = 50.0

DEFAULT_CANDIDATE_LIMIT = 10_000


# ============================================================
# ERRORS
# ============================================================

class BusinessInvestorPopulationRuntimeError(
    RuntimeError
):
    pass


class BusinessInvestorPopulationInputError(
    BusinessInvestorPopulationRuntimeError
):
    pass


class BusinessInvestorPopulationEvaluatorError(
    BusinessInvestorPopulationRuntimeError
):
    pass


class BusinessInvestorCandidateRouteError(
    BusinessInvestorPopulationRuntimeError
):
    pass


# ============================================================
# FAILURE
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class BusinessInvestorCandidateFailure:

    candidate_application_id: int

    investor_profile_id: int | None

    investor_role: str | None

    error_type: str

    error_message: str


# ============================================================
# SCORED CANDIDATE
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class BusinessInvestorScoredCandidate:

    candidate_application_id: int

    investor_profile_id: int

    investor_role: str

    execution_path: str
    compatibility_score: float


    match_result: MatchResult

    @property
    def directional_score(
        self,
    ) -> float:

        return float(
            self.match_result.directional_score
        )

    @property
    def treatment_qualified(
        self,
    ) -> bool:

        return bool(
            self.match_result
            .directional_treatment_qualified
        )


# ============================================================
# RANKED MATCH
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class BusinessInvestorRankedMatch:

    rank: int

    candidate_application_id: int

    investor_profile_id: int

    investor_role: str

    execution_path: str
    compatibility_score: float


    match_result: MatchResult

    @property
    def directional_score(
        self,
    ) -> float:

        return float(
            self.match_result.directional_score
        )

    @property
    def match_band_label(
        self,
    ) -> str:

        return (
            self.match_result
            .match_band
            .label
        )


# ============================================================
# RESULT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class BusinessInvestorRelatedMatch:
    """
    One S14-unqualified Investor candidate surfaced through
    the Business-to-Investor Related-Match fallback.

    The candidate retains its authoritative C-I or C-IP
    execution-path identity.

    Related rank is independent of authoritative Match-Score
    population rank.

    No Compatibility value, Match Score, Match Band,
    execution path, Investor role, or S14 state is modified.
    """

    related_rank: int

    population_rank: int

    candidate_application_id: int

    investor_profile_id: int

    investor_role: str

    execution_path: str

    compatibility_score: float

    match_result: MatchResult

    @property
    def directional_score(
        self,
    ) -> float:

        return float(
            self.match_result.directional_score
        )

    @property
    def match_band_label(
        self,
    ) -> str:

        return (
            self.match_result
            .match_band
            .label
        )

    @property
    def treatment_qualified(
        self,
    ) -> bool:

        return bool(
            self.match_result
            .directional_treatment_qualified
        )


@dataclass(
    frozen=True,
    slots=True,
)
class BusinessInvestorPopulationResult:

    evaluator_application_id: int

    business_profile_id: int

    candidate_limit: int

    discovered_candidate_count: int

    scored_candidate_count: int

    qualified_candidate_count: int

    unqualified_candidate_count: int

    failed_candidate_count: int

    path_c_i_count: int

    path_c_ip_count: int

    scored_candidates: tuple[
        BusinessInvestorScoredCandidate,
        ...,
    ]

    ranked_matches: tuple[
        BusinessInvestorRankedMatch,
        ...,
    ]

    top_matches: tuple[
        BusinessInvestorRankedMatch,
        ...,
    ]

    suggested_matches: tuple[
        BusinessInvestorRankedMatch,
        ...,
    ]


    related_matches: tuple[
        BusinessInvestorRelatedMatch,
        ...,
    ]

    failures: tuple[
        BusinessInvestorCandidateFailure,
        ...,
    ]

    calculated_at: datetime

    @property
    def has_related_matches(
        self,
    ) -> bool:

        return bool(
            self.related_matches
        )



    @property
    def recommendation_count(
        self,
    ) -> int:

        return (
            len(self.top_matches)
            + len(self.suggested_matches)
        )


# ============================================================
# RUNTIME
# ============================================================

class BusinessInvestorPopulationRuntime:

    def __init__(
        self,
        *,
        application_repository: (
            MatchingApplicationRepository | None
        ) = None,

        path_c_i_executor: Callable[
            ...,
            DirectionalRuntimeResult,
        ] = execute_live_path_c_i,

        path_c_ip_executor: Callable[
            ...,
            DirectionalRuntimeResult,
        ] = execute_live_path_c_ip,
    ) -> None:

        self._application_repository = (
            application_repository
            if application_repository is not None
            else MatchingApplicationRepository()
        )

        self._path_c_i_executor = (
            path_c_i_executor
        )

        self._path_c_ip_executor = (
            path_c_ip_executor
        )

    # ========================================================
    # PUBLIC EXECUTION
    # ========================================================

    def execute(
        self,
        *,
        evaluator_application_id: int,
        candidate_limit: int = (
            DEFAULT_CANDIDATE_LIMIT
        ),
        fail_fast: bool = False,
        suppress_pairwise_stdout: bool = True,
    ) -> BusinessInvestorPopulationResult:

        self._validate_positive_integer(
            name="evaluator_application_id",
            value=evaluator_application_id,
        )

        self._validate_positive_integer(
            name="candidate_limit",
            value=candidate_limit,
        )

        evaluator = (
            self._load_and_validate_evaluator(
                evaluator_application_id
            )
        )

        business_profile_id = (
            evaluator.business_profile_id
        )

        if business_profile_id is None:
            raise BusinessInvestorPopulationEvaluatorError(
                "Business evaluator contains no "
                "Business Profile."
            )

        candidates = (
            self._application_repository
            .list_latest_submitted_investor_candidates(
                limit=candidate_limit,
            )
        )

        scored: list[
            BusinessInvestorScoredCandidate
        ] = []

        failures: list[
            BusinessInvestorCandidateFailure
        ] = []

        for candidate in candidates:

            candidate_application_id = (
                candidate.application_id
            )

            investor_id = (
                candidate.investor_profile_id
            )

            candidate_role = (
                candidate.active_role
            )

            if investor_id is None:

                failure = (
                    BusinessInvestorCandidateFailure(
                        candidate_application_id=(
                            candidate_application_id
                        ),
                        investor_profile_id=None,
                        investor_role=(
                            candidate_role.value
                            if candidate_role
                            else None
                        ),
                        error_type=(
                            "CandidateIdentityError"
                        ),
                        error_message=(
                            "Investor candidate contains no "
                            "Investor Profile."
                        ),
                    )
                )

                if fail_fast:
                    raise BusinessInvestorPopulationRuntimeError(
                        failure.error_message
                    )

                failures.append(
                    failure
                )

                continue

            try:

                (
                    execution_path,
                    runtime,
                ) = self._execute_candidate(
                    evaluator_application_id=(
                        evaluator_application_id
                    ),
                    candidate_application_id=(
                        candidate_application_id
                    ),
                    investor_id=(
                        investor_id
                    ),
                    candidate_role=(
                        candidate_role
                    ),
                    suppress_stdout=(
                        suppress_pairwise_stdout
                    ),
                )

                compatibility = (
                    runtime
                    .execution_request
                    .components
                    .compatibility
                )

                if (
                    compatibility is None
                    or compatibility.value is None
                ):
                    raise RuntimeError(
                        "Successful C-I/C-IP execution did not "
                        "preserve an available Compatibility "
                        "value."
                    )

                compatibility_score = float(
                    compatibility.value
                )


                scored.append(
                    BusinessInvestorScoredCandidate(
                        candidate_application_id=(
                            candidate_application_id
                        ),
                        investor_profile_id=(
                            investor_id
                        ),
                        investor_role=(
                            candidate_role.value
                        ),
                        execution_path=(
                            execution_path
                        ),

                        compatibility_score=(
                            compatibility_score
                        ),
                        match_result=(
                            runtime.trace.result
                        ),
                    )
                )

            except Exception as exc:

                if fail_fast:
                    raise

                failures.append(
                    BusinessInvestorCandidateFailure(
                        candidate_application_id=(
                            candidate_application_id
                        ),
                        investor_profile_id=(
                            investor_id
                        ),
                        investor_role=(
                            candidate_role.value
                            if candidate_role
                            else None
                        ),
                        error_type=(
                            type(exc).__name__
                        ),
                        error_message=str(
                            exc
                        ),
                    )
                )

        return self._build_result(
            evaluator_application_id=(
                evaluator_application_id
            ),
            business_profile_id=(
                business_profile_id
            ),
            candidate_limit=(
                candidate_limit
            ),
            discovered_candidate_count=(
                len(candidates)
            ),
            scored=scored,
            failures=failures,
        )

    # ========================================================
    # EVALUATOR
    # ========================================================

    def _load_and_validate_evaluator(
        self,
        evaluator_application_id: int,
    ) -> MatchingApplicationRecord:

        evaluator = (
            self._application_repository
            .get_by_id(
                evaluator_application_id
            )
        )

        if evaluator is None:
            raise BusinessInvestorPopulationEvaluatorError(
                "Business evaluator application "
                f"{evaluator_application_id} "
                "does not exist."
            )

        if (
            evaluator.active_role
            != ActiveRole.BUSINESS
        ):
            raise BusinessInvestorPopulationEvaluatorError(
                "Business -> Investor population requires "
                "a Business evaluator."
            )

        if (
            evaluator.matching_action
            != MatchingAction.FIND_INVESTOR
        ):
            raise BusinessInvestorPopulationEvaluatorError(
                "Business evaluator must use "
                "FIND_INVESTOR."
            )

        if (
            evaluator.status
            != MatchingApplicationStatus.SUBMITTED
        ):
            raise BusinessInvestorPopulationEvaluatorError(
                "Business evaluator must be SUBMITTED."
            )

        if evaluator.business_profile_id is None:
            raise BusinessInvestorPopulationEvaluatorError(
                "Business evaluator contains no "
                "Business Profile."
            )

        return evaluator

    # ========================================================
    # ROUTE EACH INVESTOR CANDIDATE
    # ========================================================

    def _execute_candidate(
        self,
        *,
        evaluator_application_id: int,
        candidate_application_id: int,
        investor_id: int,
        candidate_role: ActiveRole,
        suppress_stdout: bool,
    ) -> tuple[
        str,
        DirectionalRuntimeResult,
    ]:

        if (
            candidate_role
            is ActiveRole.INDIVIDUAL_INVESTOR
        ):

            executor = (
                self._path_c_i_executor
            )

            execution_path = "C-I"

        elif (
            candidate_role
            is ActiveRole
            .PROFESSIONAL_INSTITUTIONAL_INVESTOR
        ):

            executor = (
                self._path_c_ip_executor
            )

            execution_path = "C-IP"

        else:

            raise BusinessInvestorCandidateRouteError(
                "Unsupported Investor candidate role "
                f"{candidate_role.value!r}."
            )

        if not suppress_stdout:

            runtime = executor(
                evaluator_application_id=(
                    evaluator_application_id
                ),
                candidate_application_id=(
                    candidate_application_id
                ),
                investor_id=(
                    investor_id
                ),
            )

        else:

            with redirect_stdout(
                StringIO()
            ):

                runtime = executor(
                    evaluator_application_id=(
                        evaluator_application_id
                    ),
                    candidate_application_id=(
                        candidate_application_id
                    ),
                    investor_id=(
                        investor_id
                    ),
                )

        return (
            execution_path,
            runtime,
        )

    # ========================================================
    # RESULT / RANKING
    # ========================================================

    @staticmethod
    def _build_result(
        *,
        evaluator_application_id: int,
        business_profile_id: int,
        candidate_limit: int,
        discovered_candidate_count: int,
        scored: list[
            BusinessInvestorScoredCandidate
        ],
        failures: list[
            BusinessInvestorCandidateFailure
        ],
    ) -> BusinessInvestorPopulationResult:

        ordered = tuple(
            sorted(
                scored,
                key=lambda item: (
                    -item.directional_score,
                    item.candidate_application_id,
                ),
            )
        )

        ranked = tuple(
            BusinessInvestorRankedMatch(
                rank=index,
                candidate_application_id=(
                    candidate
                    .candidate_application_id
                ),
                investor_profile_id=(
                    candidate
                    .investor_profile_id
                ),
                investor_role=(
                    candidate.investor_role
                ),
                execution_path=(
                    candidate.execution_path
                ),

                compatibility_score=(
                    candidate.compatibility_score
                ),
                match_result=(
                    candidate.match_result
                ),
            )
            for index, candidate
            in enumerate(
                ordered,
                start=1,
            )
        )

        qualified_ranked = tuple(
            match
            for match in ranked
            if (
                match.match_result
                .directional_treatment_qualified
            )
        )

        top_matches = (
            qualified_ranked[
                :TOP_MATCH_LIMIT
            ]
        )

        suggested_matches = (
            qualified_ranked[
                TOP_MATCH_LIMIT:
                TOP_MATCH_LIMIT
                + SUGGESTED_MATCH_LIMIT
            ]
        )

        # ----------------------------------------------------
        # Related Matches
        # ----------------------------------------------------
        #
        # Fallback only:
        #
        #   activate when zero S14-qualified matches exist;
        #   admit only Compatibility >= 50;
        #   rank by Compatibility DESC;
        #   Match Score DESC as first tie-break;
        #   application ID ASC as deterministic tie-break;
        #   cap at five.
        #
        # C-I / C-IP identity remains untouched.
        #
        # No score, band, Compatibility, execution path,
        # Investor role, or S14 state is modified.
        # ----------------------------------------------------

        if qualified_ranked:

            related_matches = ()

        else:

            related_candidates = tuple(
                sorted(
                    (
                        match
                        for match
                        in ranked
                        if (
                            not (
                                match.match_result
                                .directional_treatment_qualified
                            )
                            and (
                                match.compatibility_score
                                >= RELATED_COMPATIBILITY_FLOOR
                            )
                        )
                    ),
                    key=lambda match: (
                        -match.compatibility_score,
                        -match.directional_score,
                        match.candidate_application_id,
                    ),
                )
            )

            related_matches = tuple(
                BusinessInvestorRelatedMatch(
                    related_rank=index,
                    population_rank=(
                        match.rank
                    ),
                    candidate_application_id=(
                        match.candidate_application_id
                    ),
                    investor_profile_id=(
                        match.investor_profile_id
                    ),
                    investor_role=(
                        match.investor_role
                    ),
                    execution_path=(
                        match.execution_path
                    ),
                    compatibility_score=(
                        match.compatibility_score
                    ),
                    match_result=(
                        match.match_result
                    ),
                )
                for index, match
                in enumerate(
                    related_candidates[
                        :RELATED_MATCH_LIMIT
                    ],
                    start=1,
                )
            )


        scored_count = len(
            ordered
        )

        qualified_count = len(
            qualified_ranked
        )

        path_c_i_count = sum(
            1
            for candidate in ordered
            if candidate.execution_path
            == "C-I"
        )

        path_c_ip_count = sum(
            1
            for candidate in ordered
            if candidate.execution_path
            == "C-IP"
        )

        return (
            BusinessInvestorPopulationResult(
                evaluator_application_id=(
                    evaluator_application_id
                ),
                business_profile_id=(
                    business_profile_id
                ),
                candidate_limit=(
                    candidate_limit
                ),
                discovered_candidate_count=(
                    discovered_candidate_count
                ),
                scored_candidate_count=(
                    scored_count
                ),
                qualified_candidate_count=(
                    qualified_count
                ),
                unqualified_candidate_count=(
                    scored_count
                    - qualified_count
                ),
                failed_candidate_count=(
                    len(failures)
                ),
                path_c_i_count=(
                    path_c_i_count
                ),
                path_c_ip_count=(
                    path_c_ip_count
                ),
                scored_candidates=(
                    ordered
                ),
                ranked_matches=(
                    ranked
                ),
                top_matches=(
                    top_matches
                ),
                suggested_matches=(
                    suggested_matches
                ),


                related_matches=(

                    related_matches

                ),
                failures=tuple(
                    failures
                ),
                calculated_at=(
                    datetime.now(
                        timezone.utc
                    )
                ),
            )
        )

    # ========================================================
    # VALIDATION
    # ========================================================

    @staticmethod
    def _validate_positive_integer(
        *,
        name: str,
        value: int,
    ) -> None:

        if (
            isinstance(value, bool)
            or not isinstance(value, int)
            or value <= 0
        ):
            raise BusinessInvestorPopulationInputError(
                f"{name} must be a positive integer."
            )


# ============================================================
# DEFAULT
# ============================================================

DEFAULT_BUSINESS_INVESTOR_POPULATION_RUNTIME = (
    BusinessInvestorPopulationRuntime()
)


def execute_business_investor_population(
    *,
    evaluator_application_id: int,
    candidate_limit: int = (
        DEFAULT_CANDIDATE_LIMIT
    ),
    fail_fast: bool = False,
    suppress_pairwise_stdout: bool = True,
) -> BusinessInvestorPopulationResult:

    return (
        DEFAULT_BUSINESS_INVESTOR_POPULATION_RUNTIME
        .execute(
            evaluator_application_id=(
                evaluator_application_id
            ),
            candidate_limit=(
                candidate_limit
            ),
            fail_fast=(
                fail_fast
            ),
            suppress_pairwise_stdout=(
                suppress_pairwise_stdout
            ),
        )
    )


__all__ = [
    "TOP_MATCH_LIMIT",
    "SUGGESTED_MATCH_LIMIT",
    "DEFAULT_CANDIDATE_LIMIT",
    "BusinessInvestorPopulationRuntimeError",
    "BusinessInvestorPopulationInputError",
    "BusinessInvestorPopulationEvaluatorError",
    "BusinessInvestorCandidateRouteError",
    "BusinessInvestorCandidateFailure",
    "BusinessInvestorScoredCandidate",
    "BusinessInvestorRankedMatch",
    "BusinessInvestorPopulationResult",
    "BusinessInvestorPopulationRuntime",
    "DEFAULT_BUSINESS_INVESTOR_POPULATION_RUNTIME",
    "execute_business_investor_population",
]
