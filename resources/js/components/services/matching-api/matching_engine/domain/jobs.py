"""
Raymoch Investment Matching Engine
===================================

Implementation Block: DOM-003
Module: matching_engine.domain.jobs

Purpose:
    Resolves the active directional Matching Job and persistent
    execution Path from a MatchingInputSnapshot.

Architecture Mapping:
    S02 - Active Role, Direction, and Job Resolution

Applicable Paths:
    A, B, C-I, C-IP, D1, D2, E, F

Responsibilities:
    - validate role/object consistency relevant to matching;
    - determine the active directional Matching Job;
    - determine the persistent execution Path;
    - determine whether reciprocity is meaningful;
    - identify the corresponding reverse Job and Path where applicable.

Architectural Boundary:
    This module does NOT:
        - retrieve source data;
        - establish authentication or eligibility;
        - calculate CTI or ATS;
        - apply hard constraints;
        - construct relational features;
        - calculate C, T, or D;
        - calculate Match Scores;
        - calculate Match Confidence;
        - calculate Mutual Fit.

Important:
    A -> B and B -> A are separate directional jobs.

    Reverse relationships are identified here only as structurally
    meaningful relationships. Their scores are calculated independently
    later in the Matching Engine.
"""

from __future__ import annotations

from dataclasses import dataclass

from .enums import (
    EconomicRole,
    ExecutionPath,
    MatchingJob,
    MatchingObjectType,
    ReciprocityMode,
)

from .snapshot import (
    MatchingEntityRef,
    MatchingInputSnapshot,
)


# ============================================================
# JOB RESOLUTION ERROR
# ============================================================

class JobResolutionError(ValueError):
    """
    Raised when the supplied participant/object relationship cannot
    be mapped to a supported Raymoch investment-matching job.
    """


# ============================================================
# RESOLVED MATCHING JOB
# ============================================================

@dataclass(frozen=True, slots=True)
class ResolvedMatchingJob:
    """
    Immutable result of S02 Job and Direction Resolution.

    This becomes the structural identity used by downstream
    configuration and scoring stages.
    """

    job: MatchingJob

    path: ExecutionPath

    matching_goal: str

    evaluator_role: EconomicRole

    candidate_role: EconomicRole | None

    evaluator_object_type: MatchingObjectType

    candidate_object_type: MatchingObjectType

    reciprocity_mode: ReciprocityMode

    reverse_job: MatchingJob | None = None

    reverse_path: ExecutionPath | None = None

    @property
    def is_reciprocal(self) -> bool:
        """
        Return True when the relationship supports an independently
        meaningful reverse-direction evaluation.
        """

        return (
            self.reciprocity_mode
            == ReciprocityMode.RECIPROCAL
        )

    @property
    def direction_label(self) -> str:
        """
        Human-readable directional identifier for logging,
        explanation, and traceability.
        """

        return (
            f"{self.evaluator_role.value}"
            f" -> "
            f"{self.candidate_object_type.value}"
        )


# ============================================================
# JOB RESOLVER
# ============================================================

class JobResolver:
    """
    Resolves S02 from a MatchingInputSnapshot.

    Resolution is based on active economic roles and matching-object
    types rather than account labels.
    """

    INVESTOR_ROLES = {
        EconomicRole.INDIVIDUAL_INVESTOR,
        EconomicRole.PROFESSIONAL_INVESTOR,
    }

    # --------------------------------------------------------
    # PUBLIC RESOLUTION METHOD
    # --------------------------------------------------------

    @classmethod
    def resolve(
        cls,
        snapshot: MatchingInputSnapshot,
    ) -> ResolvedMatchingJob:
        """
        Resolve the snapshot into one supported directional job.

        Raises:
            JobResolutionError:
                If the role/object combination is inconsistent,
                unsupported, or insufficient to determine a path.
        """

        evaluator = snapshot.evaluator
        candidate = snapshot.candidate

        cls._validate_entity_consistency(
            evaluator,
            label="evaluator",
        )

        cls._validate_entity_consistency(
            candidate,
            label="candidate",
            allow_roleless_opportunity=True,
        )

        evaluator_role = evaluator.economic_role
        candidate_role = candidate.economic_role

        if evaluator_role is None:
            raise JobResolutionError(
                "The evaluator must have an active EconomicRole."
            )

        # ====================================================
        # PATH A
        # Individual / Personal Investor -> Business
        # ====================================================

        if (
            evaluator_role
            == EconomicRole.INDIVIDUAL_INVESTOR
            and candidate_role
            == EconomicRole.BUSINESS
        ):
            return ResolvedMatchingJob(
                job=(
                    MatchingJob
                    .INDIVIDUAL_INVESTOR_TO_BUSINESS
                ),
                path=ExecutionPath.A,
                matching_goal=snapshot.matching_goal,
                evaluator_role=evaluator_role,
                candidate_role=candidate_role,
                evaluator_object_type=evaluator.object_type,
                candidate_object_type=candidate.object_type,
                reciprocity_mode=ReciprocityMode.RECIPROCAL,
                reverse_job=(
                    MatchingJob
                    .BUSINESS_TO_INDIVIDUAL_INVESTOR
                ),
                reverse_path=ExecutionPath.C_I,
            )

        # ====================================================
        # PATH B
        # Professional / Institutional Investor -> Business
        # ====================================================

        if (
            evaluator_role
            == EconomicRole.PROFESSIONAL_INVESTOR
            and candidate_role
            == EconomicRole.BUSINESS
        ):
            return ResolvedMatchingJob(
                job=(
                    MatchingJob
                    .PROFESSIONAL_INVESTOR_TO_BUSINESS
                ),
                path=ExecutionPath.B,
                matching_goal=snapshot.matching_goal,
                evaluator_role=evaluator_role,
                candidate_role=candidate_role,
                evaluator_object_type=evaluator.object_type,
                candidate_object_type=candidate.object_type,
                reciprocity_mode=ReciprocityMode.RECIPROCAL,
                reverse_job=(
                    MatchingJob
                    .BUSINESS_TO_PROFESSIONAL_INVESTOR
                ),
                reverse_path=ExecutionPath.C_IP,
            )

        # ====================================================
        # PATH C-I
        # Business -> Individual / Personal Investor
        # ====================================================

        if (
            evaluator_role
            == EconomicRole.BUSINESS
            and candidate_role
            == EconomicRole.INDIVIDUAL_INVESTOR
        ):
            return ResolvedMatchingJob(
                job=(
                    MatchingJob
                    .BUSINESS_TO_INDIVIDUAL_INVESTOR
                ),
                path=ExecutionPath.C_I,
                matching_goal=snapshot.matching_goal,
                evaluator_role=evaluator_role,
                candidate_role=candidate_role,
                evaluator_object_type=evaluator.object_type,
                candidate_object_type=candidate.object_type,
                reciprocity_mode=ReciprocityMode.RECIPROCAL,
                reverse_job=(
                    MatchingJob
                    .INDIVIDUAL_INVESTOR_TO_BUSINESS
                ),
                reverse_path=ExecutionPath.A,
            )

        # ====================================================
        # PATH C-IP
        # Business -> Professional / Institutional Investor
        # ====================================================

        if (
            evaluator_role
            == EconomicRole.BUSINESS
            and candidate_role
            == EconomicRole.PROFESSIONAL_INVESTOR
        ):
            return ResolvedMatchingJob(
                job=(
                    MatchingJob
                    .BUSINESS_TO_PROFESSIONAL_INVESTOR
                ),
                path=ExecutionPath.C_IP,
                matching_goal=snapshot.matching_goal,
                evaluator_role=evaluator_role,
                candidate_role=candidate_role,
                evaluator_object_type=evaluator.object_type,
                candidate_object_type=candidate.object_type,
                reciprocity_mode=ReciprocityMode.RECIPROCAL,
                reverse_job=(
                    MatchingJob
                    .PROFESSIONAL_INVESTOR_TO_BUSINESS
                ),
                reverse_path=ExecutionPath.B,
            )

        # ====================================================
        # PATH D1 / D2
        # Investor -> Investment Opportunity
        # ====================================================

        if (
            evaluator_role in cls.INVESTOR_ROLES
            and candidate.object_type
            == MatchingObjectType.INVESTMENT_OPPORTUNITY
        ):
            return cls._resolve_investor_to_opportunity(
                snapshot=snapshot,
                evaluator_role=evaluator_role,
            )

        # ====================================================
        # PATH E
        # Investor -> Founder / Entrepreneur
        # ====================================================

        if (
            evaluator_role in cls.INVESTOR_ROLES
            and candidate_role
            == EconomicRole.FOUNDER_ENTREPRENEUR
        ):
            return ResolvedMatchingJob(
                job=MatchingJob.INVESTOR_TO_FOUNDER,
                path=ExecutionPath.E,
                matching_goal=snapshot.matching_goal,
                evaluator_role=evaluator_role,
                candidate_role=candidate_role,
                evaluator_object_type=evaluator.object_type,
                candidate_object_type=candidate.object_type,
                reciprocity_mode=ReciprocityMode.RECIPROCAL,
                reverse_job=MatchingJob.FOUNDER_TO_INVESTOR,
                reverse_path=ExecutionPath.F,
            )

        # ====================================================
        # PATH F
        # Founder / Entrepreneur -> Investor
        # ====================================================

        if (
            evaluator_role
            == EconomicRole.FOUNDER_ENTREPRENEUR
            and candidate_role in cls.INVESTOR_ROLES
        ):
            return ResolvedMatchingJob(
                job=MatchingJob.FOUNDER_TO_INVESTOR,
                path=ExecutionPath.F,
                matching_goal=snapshot.matching_goal,
                evaluator_role=evaluator_role,
                candidate_role=candidate_role,
                evaluator_object_type=evaluator.object_type,
                candidate_object_type=candidate.object_type,
                reciprocity_mode=ReciprocityMode.RECIPROCAL,
                reverse_job=MatchingJob.INVESTOR_TO_FOUNDER,
                reverse_path=ExecutionPath.E,
            )

        # ====================================================
        # UNSUPPORTED RELATIONSHIP
        # ====================================================

        raise JobResolutionError(
            "Unsupported matching relationship: "
            f"{evaluator_role.value} -> "
            f"{candidate.object_type.value}"
            + (
                f" ({candidate_role.value})"
                if candidate_role is not None
                else ""
            )
        )

    # ========================================================
    # D1 / D2 RESOLUTION
    # ========================================================

    @classmethod
    def _resolve_investor_to_opportunity(
        cls,
        snapshot: MatchingInputSnapshot,
        evaluator_role: EconomicRole,
    ) -> ResolvedMatchingJob:
        """
        Distinguish Path D1 from Path D2.

        D1:
            Opportunity is associated with an applicable
            scored Business.

        D2:
            Opportunity does not have an applicable scored Business.

        The distinction must come from resolved source relationship
        state, not from whether a Trust value happens to be present.
        """

        association = snapshot.opportunity_association

        if association is None:
            raise JobResolutionError(
                "Investor -> Opportunity requires an "
                "OpportunityAssociationContext so Path D1 or D2 "
                "can be determined."
            )

        association_state = (
            association.has_applicable_scored_business
        )

        if association_state is None:
            raise JobResolutionError(
                "Opportunity scored-Business applicability is "
                "unresolved. Path D1 or D2 cannot yet be selected."
            )

        if association_state is True:
            return ResolvedMatchingJob(
                job=MatchingJob.INVESTOR_TO_OPPORTUNITY,
                path=ExecutionPath.D1,
                matching_goal=snapshot.matching_goal,
                evaluator_role=evaluator_role,
                candidate_role=None,
                evaluator_object_type=(
                    snapshot.evaluator.object_type
                ),
                candidate_object_type=(
                    snapshot.candidate.object_type
                ),
                reciprocity_mode=(
                    ReciprocityMode.DIRECTIONAL_ONLY
                ),
                reverse_job=None,
                reverse_path=None,
            )

        return ResolvedMatchingJob(
            job=MatchingJob.INVESTOR_TO_OPPORTUNITY,
            path=ExecutionPath.D2,
            matching_goal=snapshot.matching_goal,
            evaluator_role=evaluator_role,
            candidate_role=None,
            evaluator_object_type=(
                snapshot.evaluator.object_type
            ),
            candidate_object_type=(
                snapshot.candidate.object_type
            ),
            reciprocity_mode=(
                ReciprocityMode.DIRECTIONAL_ONLY
            ),
            reverse_job=None,
            reverse_path=None,
        )

    # ========================================================
    # ENTITY CONSISTENCY VALIDATION
    # ========================================================

    @classmethod
    def _validate_entity_consistency(
        cls,
        entity: MatchingEntityRef,
        *,
        label: str,
        allow_roleless_opportunity: bool = False,
    ) -> None:
        """
        Protect against inconsistent role/object combinations.

        Examples of invalid combinations:

            EconomicRole.BUSINESS
            +
            MatchingObjectType.INVESTOR

        or:

            EconomicRole.FOUNDER_ENTREPRENEUR
            +
            MatchingObjectType.BUSINESS
        """

        role = entity.economic_role
        object_type = entity.object_type

        # Investment Opportunity has no autonomous economic role.
        if (
            object_type
            == MatchingObjectType.INVESTMENT_OPPORTUNITY
        ):
            if role is not None:
                raise JobResolutionError(
                    f"{label} Investment Opportunity must not "
                    "have an EconomicRole."
                )

            if allow_roleless_opportunity:
                return

            raise JobResolutionError(
                f"{label} cannot be a roleless Investment Opportunity."
            )

        if role is None:
            raise JobResolutionError(
                f"{label} must have an EconomicRole."
            )

        expected_object_type = (
            cls._expected_object_type_for_role(role)
        )

        if object_type != expected_object_type:
            raise JobResolutionError(
                f"{label} has inconsistent role/object type: "
                f"role={role.value}, "
                f"object_type={object_type.value}. "
                f"Expected object_type="
                f"{expected_object_type.value}."
            )

    # ========================================================
    # ROLE -> OBJECT TYPE MAPPING
    # ========================================================

    @staticmethod
    def _expected_object_type_for_role(
        role: EconomicRole,
    ) -> MatchingObjectType:
        """
        Return the participant/object type structurally associated
        with an active EconomicRole.
        """

        if role in {
            EconomicRole.INDIVIDUAL_INVESTOR,
            EconomicRole.PROFESSIONAL_INVESTOR,
        }:
            return MatchingObjectType.INVESTOR

        if role == EconomicRole.BUSINESS:
            return MatchingObjectType.BUSINESS

        if role == EconomicRole.FOUNDER_ENTREPRENEUR:
            return MatchingObjectType.FOUNDER_ENTREPRENEUR

        raise JobResolutionError(
            f"Unsupported EconomicRole: {role!r}"
        )