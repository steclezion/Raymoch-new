"""
Raymoch Matching Engine
=======================

Module:
    matching_engine.integration.eligibility_runtime

Purpose:
    Resolve the externally established platform-level eligibility
    state required by E2 / S03.

Important:
    This runtime determines Matching execution eligibility from
    existing application and access state.

    It does NOT determine:
        - securities-law eligibility;
        - jurisdiction-specific investor accreditation;
        - regulatory approval;
        - legal investment suitability.

Those may later become additional upstream eligibility sources.

S03 remains an enforcement stage. It does not calculate eligibility.
"""

from __future__ import annotations

from infrastructure.repositories.matching_application_repository import (
    MatchingApplicationRepository,
)

from matching_engine.access import (
    ActiveRole,
    MatchingAction,
)

from matching_engine.access.access_service import (
    MatchingAccessService,
)

from matching_engine.application.models import (
    MatchingApplicationStatus,
)

from matching_engine.domain import (
    EligibilitySnapshot,
)

from infrastructure.repositories.trust_score_repository import (
    TrustScoreRepository,
)

# ============================================================
# POLICY
# ============================================================

ELIGIBILITY_POLICY_VERSION = (
    "matching-execution-eligibility-v1"
)


# ============================================================
# ERRORS
# ============================================================

class EligibilityRuntimeError(
    RuntimeError
):
    """Base eligibility runtime error."""


class EligibilityResolutionError(
    EligibilityRuntimeError
):
    """
    Raised when eligibility cannot be resolved reliably.

    Resolution failure is NOT the same thing as ineligible.
    """


# ============================================================
# RUNTIME
# ============================================================

class EligibilityRuntime:
    """
    Resolve platform-level Matching execution eligibility.

    Current Path A requirements:

        Evaluator:
            Individual Investor
            FIND_BUSINESS
            SUBMITTED
            active Investor Profile

        Candidate:
            Business
            SEEK_INVESTMENT
            SUBMITTED
            active Business Profile

    Current access state is re-resolved before producing the
    EligibilitySnapshot.
    """

    def __init__(
        self,
        *,
        application_repository: (
            MatchingApplicationRepository | None
        ) = None,
        access_service: (
            MatchingAccessService | None
        ) = None,
        trust_repository: (
            TrustScoreRepository | None
        ) = None,
    ) -> None:

        self._application_repository = (
            application_repository
            if application_repository is not None
            else MatchingApplicationRepository()
        )

        self._access_service = (
            access_service
            if access_service is not None
            else MatchingAccessService()
        )

        self._trust_repository = (
            trust_repository
            if trust_repository is not None
            else TrustScoreRepository()
        )

    # ========================================================
    # PATH A
    # ========================================================

    def resolve_path_a(
        self,
        *,
        evaluator_application_id: int,
        candidate_application_id: int,
        investor_id: int,
        business_id: int,
    ) -> EligibilitySnapshot:

        # ----------------------------------------------------
        # APPLICATION STATE
        # ----------------------------------------------------

        evaluator = (
            self._application_repository.get_by_id(
                evaluator_application_id
            )
        )

        if evaluator is None:
            raise EligibilityResolutionError(
                "Evaluator Matching application "
                f"{evaluator_application_id} does not exist."
            )

        candidate = (
            self._application_repository.get_by_id(
                candidate_application_id
            )
        )

        if candidate is None:
            raise EligibilityResolutionError(
                "Candidate Matching application "
                f"{candidate_application_id} does not exist."
            )

        reason_codes: list[str] = []

        # ----------------------------------------------------
        # EVALUATOR IDENTITY
        # ----------------------------------------------------

        if (
            evaluator.active_role
            is not ActiveRole.INDIVIDUAL_INVESTOR
        ):
            reason_codes.append(
                "EVALUATOR_ROLE_NOT_INDIVIDUAL_INVESTOR"
            )

        if (
            evaluator.matching_action
            is not MatchingAction.FIND_BUSINESS
        ):
            reason_codes.append(
                "EVALUATOR_ACTION_NOT_FIND_BUSINESS"
            )

        if (
            evaluator.status
            is not MatchingApplicationStatus.SUBMITTED
        ):
            reason_codes.append(
                "EVALUATOR_APPLICATION_NOT_SUBMITTED"
            )

        if evaluator.investor_profile_id != investor_id:
            reason_codes.append(
                "EVALUATOR_INVESTOR_PROFILE_MISMATCH"
            )

        # ----------------------------------------------------
        # CANDIDATE IDENTITY
        # ----------------------------------------------------

        if (
            candidate.active_role
            is not ActiveRole.BUSINESS
        ):
            reason_codes.append(
                "CANDIDATE_ROLE_NOT_BUSINESS"
            )

        if (
            candidate.matching_action
            is not MatchingAction.SEEK_INVESTMENT
        ):
            reason_codes.append(
                "CANDIDATE_ACTION_NOT_SEEK_INVESTMENT"
            )

        if (
            candidate.status
            is not MatchingApplicationStatus.SUBMITTED
        ):
            reason_codes.append(
                "CANDIDATE_APPLICATION_NOT_SUBMITTED"
            )

        if candidate.business_profile_id != business_id:
            reason_codes.append(
                "CANDIDATE_BUSINESS_PROFILE_MISMATCH"
            )

        # ----------------------------------------------------
        # CURRENT EVALUATOR ACCESS
        # ----------------------------------------------------

        try:

            evaluator_access = (
                self._access_service.resolve(
                    evaluator.user_id,
                    investor_profile_id=investor_id,
                )
            )

        except Exception as exc:

            raise EligibilityResolutionError(
                "Could not resolve current evaluator "
                "Matching access state."
            ) from exc

        if (
            ActiveRole.INDIVIDUAL_INVESTOR
            not in evaluator_access.available_roles
        ):
            reason_codes.append(
                "EVALUATOR_ROLE_NOT_CURRENTLY_AVAILABLE"
            )

        if (
            MatchingAction.FIND_BUSINESS
            not in evaluator_access.allowed_actions
        ):
            reason_codes.append(
                "EVALUATOR_ACTION_NOT_CURRENTLY_ALLOWED"
            )

        # ----------------------------------------------------
        # CURRENT CANDIDATE ACCESS
        # ----------------------------------------------------

        try:

            candidate_access = (
                self._access_service.resolve(
                    candidate.user_id,
                    business_profile_id=business_id,
                )
            )

        except Exception as exc:

            raise EligibilityResolutionError(
                "Could not resolve current candidate "
                "Matching access state."
            ) from exc

        if (
            ActiveRole.BUSINESS
            not in candidate_access.available_roles
        ):
            reason_codes.append(
                "CANDIDATE_BUSINESS_ROLE_NOT_CURRENTLY_AVAILABLE"
            )

        if (
            MatchingAction.SEEK_INVESTMENT
            not in candidate_access.allowed_actions
        ):
            reason_codes.append(
                "CANDIDATE_SEEK_INVESTMENT_NOT_CURRENTLY_ALLOWED"
            )
        


        # ----------------------------------------------------
        # UPSTREAM CTI VERIFICATION STATE
        # ----------------------------------------------------
        #
        # A persisted CTI result is the authoritative
        # indication that this company has completed the CTI
        # verification route.
        #
        # Matching does not calculate CTI, infer verification
        # from score magnitude, or calculate the CTI tier.
        # ----------------------------------------------------

        try:

            cti_record = (
                self._trust_repository
                .get_latest_cti_score(
                    business_id
                )
            )

        except Exception as exc:

            raise EligibilityResolutionError(
                "Could not resolve current candidate "
                "CTI verification state."
            ) from exc

        if cti_record is None:

            trust_verified = False
            trust_route = None
            trust_score = None
            trust_tier = None
            trust_source_record_id = None
            trust_source_version = None

        else:

            trust_verified = True
            trust_route = "CTI"

            trust_score = float(
                cti_record.score
            )

            trust_tier = (
                cti_record.tier
            )

            trust_source_record_id = (
                cti_record.id
            )

            trust_source_version = (
                cti_record.calculation_version
            )
        

        # ----------------------------------------------------
        # ELIGIBILITY SNAPSHOT
        # ----------------------------------------------------

        eligible = not reason_codes

        return EligibilitySnapshot(
            eligible=eligible,
            reason_codes=reason_codes,
            details={
                "eligibility_scope": (
                    "platform_matching_execution"
                ),
                "policy_version": (
                    ELIGIBILITY_POLICY_VERSION
                ),
                "evaluator_application_id": (
                    evaluator_application_id
                ),
                "candidate_application_id": (
                    candidate_application_id
                ),
                "evaluator_user_id": (
                    evaluator.user_id
                ),
                "candidate_user_id": (
                    candidate.user_id
                ),
                "investor_profile_id": investor_id,
                "business_profile_id": business_id,
                "evaluator_status": (
                    evaluator.status.value
                ),
                "candidate_status": (
                    candidate.status.value
                ),
                "evaluator_action": (
                    evaluator.matching_action.value
                ),
                "candidate_action": (
                    candidate.matching_action.value
                ),

                # --------------------------------------------
                # Upstream Trust / CTI state
                # --------------------------------------------

                "trust_verified": trust_verified,
                "trust_route": trust_route,
                "trust_score": trust_score,
                "trust_tier": trust_tier,
                "trust_source_record_id": (trust_source_record_id),
                "trust_source_version": (trust_source_version),

                # --------------------------------------------
                # Explicitly unresolved external eligibility
                # domains
                # --------------------------------------------

                "regulatory_eligibility_checked": False,
                "legal_eligibility_checked": False,
            },
            source=None,
        )


    # ========================================================
    # PATH B
    # ========================================================

    def resolve_path_b(
        self,
        *,
        evaluator_application_id: int,
        candidate_application_id: int,
        investor_id: int,
        business_id: int,
    ) -> EligibilitySnapshot:
        """
        Resolve platform Matching execution eligibility for:

            Professional / Institutional Investor
                ->
            Business

        Path B uses the same upstream CTI Trust boundary as
        Path A.

        This method does NOT calculate CTI, Compatibility,
        Adaptive Evidence, or a Match Score.
        """

        # ----------------------------------------------------
        # APPLICATION STATE
        # ----------------------------------------------------

        evaluator = (
            self._application_repository.get_by_id(
                evaluator_application_id
            )
        )

        if evaluator is None:
            raise EligibilityResolutionError(
                "Evaluator Matching application "
                f"{evaluator_application_id} does not exist."
            )

        candidate = (
            self._application_repository.get_by_id(
                candidate_application_id
            )
        )

        if candidate is None:
            raise EligibilityResolutionError(
                "Candidate Matching application "
                f"{candidate_application_id} does not exist."
            )

        reason_codes: list[str] = []

        # ----------------------------------------------------
        # EVALUATOR IDENTITY
        # ----------------------------------------------------

        if (
            evaluator.active_role
            is not
            ActiveRole.PROFESSIONAL_INSTITUTIONAL_INVESTOR
        ):
            reason_codes.append(
                "EVALUATOR_ROLE_NOT_PROFESSIONAL_"
                "INSTITUTIONAL_INVESTOR"
            )

        if (
            evaluator.matching_action
            is not MatchingAction.FIND_BUSINESS
        ):
            reason_codes.append(
                "EVALUATOR_ACTION_NOT_FIND_BUSINESS"
            )

        if (
            evaluator.status
            is not MatchingApplicationStatus.SUBMITTED
        ):
            reason_codes.append(
                "EVALUATOR_APPLICATION_NOT_SUBMITTED"
            )

        if evaluator.investor_profile_id != investor_id:
            reason_codes.append(
                "EVALUATOR_INVESTOR_PROFILE_MISMATCH"
            )

        # ----------------------------------------------------
        # CANDIDATE IDENTITY
        # ----------------------------------------------------

        if (
            candidate.active_role
            is not ActiveRole.BUSINESS
        ):
            reason_codes.append(
                "CANDIDATE_ROLE_NOT_BUSINESS"
            )

        if (
            candidate.matching_action
            is not MatchingAction.SEEK_INVESTMENT
        ):
            reason_codes.append(
                "CANDIDATE_ACTION_NOT_SEEK_INVESTMENT"
            )

        if (
            candidate.status
            is not MatchingApplicationStatus.SUBMITTED
        ):
            reason_codes.append(
                "CANDIDATE_APPLICATION_NOT_SUBMITTED"
            )

        if candidate.business_profile_id != business_id:
            reason_codes.append(
                "CANDIDATE_BUSINESS_PROFILE_MISMATCH"
            )

        # ----------------------------------------------------
        # CURRENT EVALUATOR ACCESS
        # ----------------------------------------------------

        try:

            evaluator_access = (
                self._access_service.resolve(
                    evaluator.user_id,
                    investor_profile_id=investor_id,
                )
            )

        except Exception as exc:

            raise EligibilityResolutionError(
                "Could not resolve current evaluator "
                "Matching access state."
            ) from exc

        if (
            ActiveRole.PROFESSIONAL_INSTITUTIONAL_INVESTOR
            not in evaluator_access.available_roles
        ):
            reason_codes.append(
                "EVALUATOR_ROLE_NOT_CURRENTLY_AVAILABLE"
            )

        if (
            MatchingAction.FIND_BUSINESS
            not in evaluator_access.allowed_actions
        ):
            reason_codes.append(
                "EVALUATOR_ACTION_NOT_CURRENTLY_ALLOWED"
            )

        # ----------------------------------------------------
        # CURRENT CANDIDATE ACCESS
        # ----------------------------------------------------

        try:

            candidate_access = (
                self._access_service.resolve(
                    candidate.user_id,
                    business_profile_id=business_id,
                )
            )

        except Exception as exc:

            raise EligibilityResolutionError(
                "Could not resolve current candidate "
                "Matching access state."
            ) from exc

        if (
            ActiveRole.BUSINESS
            not in candidate_access.available_roles
        ):
            reason_codes.append(
                "CANDIDATE_BUSINESS_ROLE_NOT_CURRENTLY_AVAILABLE"
            )

        if (
            MatchingAction.SEEK_INVESTMENT
            not in candidate_access.allowed_actions
        ):
            reason_codes.append(
                "CANDIDATE_SEEK_INVESTMENT_NOT_CURRENTLY_ALLOWED"
            )

        # ----------------------------------------------------
        # UPSTREAM CTI VERIFICATION STATE
        # ----------------------------------------------------
        #
        # Path B consumes the same authoritative Business CTI
        # source as Path A.
        #
        # Matching does NOT calculate CTI, infer verification
        # from score magnitude, or substitute ATS.
        # ----------------------------------------------------

        try:

            cti_record = (
                self._trust_repository
                .get_latest_cti_score(
                    business_id
                )
            )

        except Exception as exc:

            raise EligibilityResolutionError(
                "Could not resolve current candidate "
                "CTI verification state."
            ) from exc

        if cti_record is None:

            trust_verified = False
            trust_route = None
            trust_score = None
            trust_tier = None
            trust_source_record_id = None
            trust_source_version = None

        else:

            trust_verified = True
            trust_route = "CTI"

            trust_score = float(
                cti_record.score
            )

            trust_tier = (
                cti_record.tier
            )

            trust_source_record_id = (
                cti_record.id
            )

            trust_source_version = (
                cti_record.calculation_version
            )

        # ----------------------------------------------------
        # ELIGIBILITY SNAPSHOT
        # ----------------------------------------------------

        eligible = not reason_codes

        return EligibilitySnapshot(
            eligible=eligible,
            reason_codes=reason_codes,
            details={
                "eligibility_scope": (
                    "platform_matching_execution"
                ),
                "policy_version": (
                    ELIGIBILITY_POLICY_VERSION
                ),
                "execution_path": "B",
                "matching_job": (
                    "professional_investor_to_business"
                ),
                "evaluator_application_id": (
                    evaluator_application_id
                ),
                "candidate_application_id": (
                    candidate_application_id
                ),
                "evaluator_user_id": (
                    evaluator.user_id
                ),
                "candidate_user_id": (
                    candidate.user_id
                ),
                "investor_profile_id": investor_id,
                "business_profile_id": business_id,
                "evaluator_status": (
                    evaluator.status.value
                ),
                "candidate_status": (
                    candidate.status.value
                ),
                "evaluator_action": (
                    evaluator.matching_action.value
                ),
                "candidate_action": (
                    candidate.matching_action.value
                ),

                # --------------------------------------------
                # Upstream Trust / CTI state
                # --------------------------------------------

                "trust_verified": trust_verified,
                "trust_route": trust_route,
                "trust_score": trust_score,
                "trust_tier": trust_tier,
                "trust_source_record_id": (
                    trust_source_record_id
                ),
                "trust_source_version": (
                    trust_source_version
                ),

                # --------------------------------------------
                # Explicitly unresolved external eligibility
                # domains
                # --------------------------------------------

                "regulatory_eligibility_checked": False,
                "legal_eligibility_checked": False,
            },
            source=None,
        )
    

    # ========================================================
    # PATH C-I
    # BUSINESS -> INDIVIDUAL / PERSONAL INVESTOR
    # ========================================================

    def resolve_path_c_i(
        self,
        *,
        evaluator_application_id: int,
        candidate_application_id: int,
        investor_id: int,
        business_id: int,
    ) -> EligibilitySnapshot:

        # ----------------------------------------------------
        # APPLICATION STATE
        # ----------------------------------------------------

        evaluator = (
            self._application_repository.get_by_id(
                evaluator_application_id
            )
        )

        if evaluator is None:
            raise EligibilityResolutionError(
                "Evaluator Matching application "
                f"{evaluator_application_id} does not exist."
            )

        candidate = (
            self._application_repository.get_by_id(
                candidate_application_id
            )
        )

        if candidate is None:
            raise EligibilityResolutionError(
                "Candidate Matching application "
                f"{candidate_application_id} does not exist."
            )

        reason_codes: list[str] = []

        # ----------------------------------------------------
        # EVALUATOR IDENTITY
        # ----------------------------------------------------

        if (
            evaluator.active_role
            is not ActiveRole.BUSINESS
        ):
            reason_codes.append(
                "EVALUATOR_ROLE_NOT_BUSINESS"
            )

        if (
            evaluator.matching_action
            is not MatchingAction.FIND_INVESTOR
        ):
            reason_codes.append(
                "EVALUATOR_ACTION_NOT_FIND_INVESTOR"
            )

        if (
            evaluator.status
            is not MatchingApplicationStatus.SUBMITTED
        ):
            reason_codes.append(
                "EVALUATOR_APPLICATION_NOT_SUBMITTED"
            )

        if (
            evaluator.business_profile_id
            != business_id
        ):
            reason_codes.append(
                "EVALUATOR_BUSINESS_PROFILE_MISMATCH"
            )

        # ----------------------------------------------------
        # CANDIDATE IDENTITY
        # ----------------------------------------------------

        if (
            candidate.active_role
            is not ActiveRole.INDIVIDUAL_INVESTOR
        ):
            reason_codes.append(
                "CANDIDATE_ROLE_NOT_INDIVIDUAL_INVESTOR"
            )

        if (
            candidate.matching_action
            is not MatchingAction.FIND_BUSINESS
        ):
            reason_codes.append(
                "CANDIDATE_ACTION_NOT_FIND_BUSINESS"
            )

        if (
            candidate.status
            is not MatchingApplicationStatus.SUBMITTED
        ):
            reason_codes.append(
                "CANDIDATE_APPLICATION_NOT_SUBMITTED"
            )

        if (
            candidate.investor_profile_id
            != investor_id
        ):
            reason_codes.append(
                "CANDIDATE_INVESTOR_PROFILE_MISMATCH"
            )

        # ----------------------------------------------------
        # CURRENT EVALUATOR ACCESS
        # ----------------------------------------------------

        try:

            evaluator_access = (
                self._access_service.resolve(
                    evaluator.user_id,
                    business_profile_id=business_id,
                )
            )

        except Exception as exc:

            raise EligibilityResolutionError(
                "Could not resolve current evaluator "
                "Matching access state."
            ) from exc

        if (
            ActiveRole.BUSINESS
            not in evaluator_access.available_roles
        ):
            reason_codes.append(
                "EVALUATOR_BUSINESS_ROLE_NOT_CURRENTLY_AVAILABLE"
            )

        if (
            MatchingAction.FIND_INVESTOR
            not in evaluator_access.allowed_actions
        ):
            reason_codes.append(
                "EVALUATOR_FIND_INVESTOR_NOT_CURRENTLY_ALLOWED"
            )

        # ----------------------------------------------------
        # CURRENT CANDIDATE ACCESS
        # ----------------------------------------------------

        try:

            candidate_access = (
                self._access_service.resolve(
                    candidate.user_id,
                    investor_profile_id=investor_id,
                )
            )

        except Exception as exc:

            raise EligibilityResolutionError(
                "Could not resolve current candidate "
                "Matching access state."
            ) from exc

        if (
            ActiveRole.INDIVIDUAL_INVESTOR
            not in candidate_access.available_roles
        ):
            reason_codes.append(
                "CANDIDATE_INDIVIDUAL_INVESTOR_ROLE_"
                "NOT_CURRENTLY_AVAILABLE"
            )

        if (
            MatchingAction.FIND_BUSINESS
            not in candidate_access.allowed_actions
        ):
            reason_codes.append(
                "CANDIDATE_FIND_BUSINESS_NOT_CURRENTLY_ALLOWED"
            )

        # ----------------------------------------------------
        # TRUST APPLICABILITY
        # ----------------------------------------------------
        #
        # Path C-I evaluates an Individual / Personal Investor
        # as the candidate.
        #
        # CTI is a Business Trust classification and therefore
        # does not apply to this candidate.
        #
        # Do not query the Trust Engine here.
        # Do not represent N/A Trust as zero.
        # ----------------------------------------------------

        # ----------------------------------------------------
        # ELIGIBILITY SNAPSHOT
        # ----------------------------------------------------

        eligible = not reason_codes

        return EligibilitySnapshot(
            eligible=eligible,
            reason_codes=reason_codes,
            details={
                "eligibility_scope": (
                    "platform_matching_execution"
                ),
                "policy_version": (
                    ELIGIBILITY_POLICY_VERSION
                ),
                "evaluator_application_id": (
                    evaluator_application_id
                ),
                "candidate_application_id": (
                    candidate_application_id
                ),
                "evaluator_user_id": (
                    evaluator.user_id
                ),
                "candidate_user_id": (
                    candidate.user_id
                ),
                "investor_profile_id": investor_id,
                "business_profile_id": business_id,
                "evaluator_status": (
                    evaluator.status.value
                ),
                "candidate_status": (
                    candidate.status.value
                ),
                "evaluator_action": (
                    evaluator.matching_action.value
                ),
                "candidate_action": (
                    candidate.matching_action.value
                ),

                # --------------------------------------------
                # Trust is explicitly not applicable
                # --------------------------------------------

                "trust_applicable": False,
                "trust_verified": None,
                "trust_route": None,
                "trust_score": None,
                "trust_tier": None,
                "trust_source_record_id": None,
                "trust_source_version": None,

                # --------------------------------------------
                # Explicitly unresolved external eligibility
                # domains
                # --------------------------------------------

                "regulatory_eligibility_checked": False,
                "legal_eligibility_checked": False,
            },
            source=None,
        )
    

    # ========================================================
    # PATH C-IP
    # BUSINESS -> PROFESSIONAL / INSTITUTIONAL INVESTOR
    # ========================================================

    def resolve_path_c_ip(
        self,
        *,
        evaluator_application_id: int,
        candidate_application_id: int,
        investor_id: int,
        business_id: int,
    ) -> EligibilitySnapshot:

        # ----------------------------------------------------
        # APPLICATION STATE
        # ----------------------------------------------------

        evaluator = (
            self._application_repository.get_by_id(
                evaluator_application_id
            )
        )

        if evaluator is None:
            raise EligibilityResolutionError(
                "Evaluator Matching application "
                f"{evaluator_application_id} does not exist."
            )

        candidate = (
            self._application_repository.get_by_id(
                candidate_application_id
            )
        )

        if candidate is None:
            raise EligibilityResolutionError(
                "Candidate Matching application "
                f"{candidate_application_id} does not exist."
            )

        reason_codes: list[str] = []

        # ----------------------------------------------------
        # EVALUATOR IDENTITY
        # ----------------------------------------------------

        if (
            evaluator.active_role
            is not ActiveRole.BUSINESS
        ):
            reason_codes.append(
                "EVALUATOR_ROLE_NOT_BUSINESS"
            )

        if (
            evaluator.matching_action
            is not MatchingAction.FIND_INVESTOR
        ):
            reason_codes.append(
                "EVALUATOR_ACTION_NOT_FIND_INVESTOR"
            )

        if (
            evaluator.status
            is not MatchingApplicationStatus.SUBMITTED
        ):
            reason_codes.append(
                "EVALUATOR_APPLICATION_NOT_SUBMITTED"
            )

        if (
            evaluator.business_profile_id
            != business_id
        ):
            reason_codes.append(
                "EVALUATOR_BUSINESS_PROFILE_MISMATCH"
            )

        # ----------------------------------------------------
        # CANDIDATE IDENTITY
        # ----------------------------------------------------

        if (
            candidate.active_role
            is not ActiveRole.PROFESSIONAL_INSTITUTIONAL_INVESTOR
        ):
            reason_codes.append(
                "CANDIDATE_ROLE_NOT_PROFESSIONAL_"
                "INSTITUTIONAL_INVESTOR"
            )

        if (
            candidate.matching_action
            is not MatchingAction.FIND_BUSINESS
        ):
            reason_codes.append(
                "CANDIDATE_ACTION_NOT_FIND_BUSINESS"
            )

        if (
            candidate.status
            is not MatchingApplicationStatus.SUBMITTED
        ):
            reason_codes.append(
                "CANDIDATE_APPLICATION_NOT_SUBMITTED"
            )

        if (
            candidate.investor_profile_id
            != investor_id
        ):
            reason_codes.append(
                "CANDIDATE_INVESTOR_PROFILE_MISMATCH"
            )

        # ----------------------------------------------------
        # CURRENT EVALUATOR ACCESS
        # ----------------------------------------------------

        try:

            evaluator_access = (
                self._access_service.resolve(
                    evaluator.user_id,
                    business_profile_id=business_id,
                )
            )

        except Exception as exc:

            raise EligibilityResolutionError(
                "Could not resolve current evaluator "
                "Matching access state."
            ) from exc

        if (
            ActiveRole.BUSINESS
            not in evaluator_access.available_roles
        ):
            reason_codes.append(
                "EVALUATOR_BUSINESS_ROLE_NOT_CURRENTLY_AVAILABLE"
            )

        if (
            MatchingAction.FIND_INVESTOR
            not in evaluator_access.allowed_actions
        ):
            reason_codes.append(
                "EVALUATOR_FIND_INVESTOR_NOT_CURRENTLY_ALLOWED"
            )

        # ----------------------------------------------------
        # CURRENT CANDIDATE ACCESS
        # ----------------------------------------------------

        try:

            candidate_access = (
                self._access_service.resolve(
                    candidate.user_id,
                    investor_profile_id=investor_id,
                )
            )

        except Exception as exc:

            raise EligibilityResolutionError(
                "Could not resolve current candidate "
                "Matching access state."
            ) from exc

        if (
            ActiveRole.PROFESSIONAL_INSTITUTIONAL_INVESTOR
            not in candidate_access.available_roles
        ):
            reason_codes.append(
                "CANDIDATE_PROFESSIONAL_INSTITUTIONAL_"
                "INVESTOR_ROLE_NOT_CURRENTLY_AVAILABLE"
            )

        if (
            MatchingAction.FIND_BUSINESS
            not in candidate_access.allowed_actions
        ):
            reason_codes.append(
                "CANDIDATE_FIND_BUSINESS_NOT_CURRENTLY_ALLOWED"
            )

        # ----------------------------------------------------
        # TRUST APPLICABILITY
        # ----------------------------------------------------
        #
        # Path C-IP evaluates a Professional / Institutional
        # Investor as the candidate.
        #
        # CTI is a Business Trust classification and therefore
        # does not apply to this candidate.
        #
        # No Trust Engine query occurs here.
        # ----------------------------------------------------

        # ----------------------------------------------------
        # ELIGIBILITY SNAPSHOT
        # ----------------------------------------------------

        eligible = not reason_codes

        return EligibilitySnapshot(
            eligible=eligible,
            reason_codes=reason_codes,
            details={
                "eligibility_scope": (
                    "platform_matching_execution"
                ),
                "policy_version": (
                    ELIGIBILITY_POLICY_VERSION
                ),
                "evaluator_application_id": (
                    evaluator_application_id
                ),
                "candidate_application_id": (
                    candidate_application_id
                ),
                "evaluator_user_id": (
                    evaluator.user_id
                ),
                "candidate_user_id": (
                    candidate.user_id
                ),
                "investor_profile_id": investor_id,
                "business_profile_id": business_id,
                "evaluator_status": (
                    evaluator.status.value
                ),
                "candidate_status": (
                    candidate.status.value
                ),
                "evaluator_action": (
                    evaluator.matching_action.value
                ),
                "candidate_action": (
                    candidate.matching_action.value
                ),

                "trust_applicable": False,
                "trust_verified": None,
                "trust_route": None,
                "trust_score": None,
                "trust_tier": None,
                "trust_source_record_id": None,
                "trust_source_version": None,

                "regulatory_eligibility_checked": False,
                "legal_eligibility_checked": False,
            },
            source=None,
        )

# ============================================================
# DEFAULT
# ============================================================

DEFAULT_ELIGIBILITY_RUNTIME = (
    EligibilityRuntime()
)




