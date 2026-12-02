"""
Raymoch Investment Matching Engine
===================================

Implementation Block: SCOR-002
Module: matching_engine.scoring.directional

Purpose:
    Produces the versioned directional Match Score for one
    resolved investment-matching relationship.

Architecture Mapping:
    S09 - Directional Match Score

Conceptual Flow:
    MatchingInputSnapshot
            +
    Resolved Matching Job
            +
    Versioned Matching Configuration
            +
    Compatibility C
            +
    Applicable Business Trust T
            +
    Adaptive Evidence D
            |
            v
    Configured Aggregation
            |
            v
    Directional Match Score M(A -> B, G)

Applicable Paths:
    A, B, C-I, C-IP, D1, D2, E, F

Responsibilities:
    - verify Job / Path / Configuration consistency;
    - accept already-calculated major scoring components;
    - prevent components from entering models where they do
      not belong;
    - resolve evidence maturity;
    - invoke the configured aggregation engine;
    - preserve directional score traceability.

Architectural Boundary:
    This module does NOT:
        - retrieve source information;
        - resolve Matching Jobs;
        - calculate relational features;
        - calculate Compatibility;
        - calculate CTI or ATS;
        - calculate Adaptive Evidence;
        - calculate Match Confidence;
        - calculate reverse-direction scores;
        - calculate Mutual Fit;
        - assign Match Bands;
        - perform ranking or recommendations.

Important:
    The Match Score is relational and directional.

        M(A -> B) != M(B -> A)

    may be a valid and expected result.

    Reverse-direction calculation is performed independently
    later at S12.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from matching_engine.components import (
    AdaptiveEvidenceResult,
    BusinessTrustResult,
    CompatibilityResult,
)

from matching_engine.config import (
    MatchingConfiguration,
)

from matching_engine.domain import (
    ComponentType,
    MatchingInputSnapshot,
    ResolvedMatchingJob,
)

from .aggregation import (
    AggregatedComponent,
    AggregationEngine,
    AggregationResult,
    DEFAULT_AGGREGATION_ENGINE,
)


# ============================================================
# EXCEPTIONS
# ============================================================

class DirectionalScoreError(RuntimeError):
    """
    Base exception for directional Match Score calculation.
    """


class DirectionalScoreConfigurationError(
    DirectionalScoreError
):
    """
    Raised when the resolved Job / Path and active configuration
    do not agree.
    """


class DirectionalScoreInputError(
    DirectionalScoreError
):
    """
    Raised when the component state supplied to S09 is
    inconsistent with the active MatchingConfiguration.
    """


# ============================================================
# DIRECTIONAL COMPONENT INPUTS
# ============================================================

@dataclass(frozen=True, slots=True)
class DirectionalComponentInputs:
    """
    Major component state supplied to S09.

    Each component must already have been calculated by its
    responsible S08 module.

    Compatibility:
        COMP-001 / S08-C

    Business Trust:
        COMP-002 / S08-T

    Adaptive Evidence:
        COMP-003 / S08-D

    AdaptiveEvidenceResult may legitimately contain:

        value = None

    during true cold start.

    That represents D = N/A, not D = 0.
    """

    compatibility: CompatibilityResult | None = None

    business_trust: BusinessTrustResult | None = None

    adaptive_evidence: AdaptiveEvidenceResult | None = None


# ============================================================
# DIRECTIONAL SCORE RESULT
# ============================================================

@dataclass(frozen=True, slots=True)
class DirectionalScoreResult:
    """
    Traceable result of S09 directional Match Score calculation.

    This is not yet the final MatchResult.

    Match Confidence, reverse direction, Mutual Fit, band,
    qualification, reasons, and final output metadata are
    constructed in later stages.
    """

    value: float

    snapshot_id: str

    evaluator_id: str

    candidate_id: str

    matching_goal: str

    job: str

    path: str

    configuration_id: str

    configuration_version: str

    maturity: float

    aggregation_method: str

    components: tuple[
        AggregatedComponent,
        ...
    ]

    calculated_at: datetime

    # --------------------------------------------------------
    # SCORE ALIAS
    # --------------------------------------------------------

    @property
    def score(self) -> float:
        """
        Human-readable alias for the directional numerical value.
        """

        return self.value

    # --------------------------------------------------------
    # COMPONENT LOOKUP
    # --------------------------------------------------------

    def get_component(
        self,
        component_type: ComponentType,
    ) -> AggregatedComponent | None:
        """
        Return one component that participated in the score.
        """

        for component in self.components:

            if component.component == component_type:
                return component

        return None


# ============================================================
# DIRECTIONAL MATCH SCORE ENGINE
# ============================================================

class DirectionalScoreEngine:
    """
    Executes S09 for one already-resolved directional
    investment-matching relationship.

    This layer deliberately consumes the outputs of earlier
    calculation stages rather than recreating them.
    """

    def __init__(
        self,
        aggregation_engine: AggregationEngine | None = None,
    ) -> None:

        self.aggregation_engine = (
            aggregation_engine
            if aggregation_engine is not None
            else DEFAULT_AGGREGATION_ENGINE
        )

    # --------------------------------------------------------
    # CALCULATE
    # --------------------------------------------------------

    def calculate(
        self,
        *,
        snapshot: MatchingInputSnapshot,
        resolved_job: ResolvedMatchingJob,
        configuration: MatchingConfiguration,
        components: DirectionalComponentInputs,
    ) -> DirectionalScoreResult:
        """
        Calculate:

            M^(v)_(A -> B, G)

        using the active versioned MatchingConfiguration.

        Execution:
            1. validate Job / Path / Configuration identity;
            2. validate component applicability;
            3. resolve evidence maturity;
            4. build applicable C / T / D state;
            5. invoke configured aggregation;
            6. return traceable directional score.
        """

        self._validate_configuration_identity(
            resolved_job=resolved_job,
            configuration=configuration,
        )

        self._validate_snapshot_identity(
            snapshot=snapshot,
            resolved_job=resolved_job,
        )

        component_values = (
            self._build_component_values(
                configuration=configuration,
                components=components,
            )
        )

        maturity = self._resolve_maturity(
            configuration=configuration,
            components=components,
        )

        aggregation = (
            self.aggregation_engine.calculate(
                component_values=component_values,
                configuration=configuration,
                maturity=maturity,
            )
        )

        return self._build_result(
            snapshot=snapshot,
            resolved_job=resolved_job,
            configuration=configuration,
            aggregation=aggregation,
        )

    # ========================================================
    # CONFIGURATION IDENTITY VALIDATION
    # ========================================================

    @staticmethod
    def _validate_configuration_identity(
        *,
        resolved_job: ResolvedMatchingJob,
        configuration: MatchingConfiguration,
    ) -> None:
        """
        Prevent one path's mathematical configuration from being
        applied to another path.

        Both MatchingJob and ExecutionPath must agree.
        """

        if configuration.job != resolved_job.job:
            raise DirectionalScoreConfigurationError(
                "MatchingConfiguration Job does not match the "
                "resolved Matching Job. "
                f"Resolved={resolved_job.job.value}, "
                f"Configured={configuration.job.value}."
            )

        if configuration.path != resolved_job.path:
            raise DirectionalScoreConfigurationError(
                "MatchingConfiguration Path does not match the "
                "resolved execution Path. "
                f"Resolved={resolved_job.path.value}, "
                f"Configured={configuration.path.value}."
            )

    # ========================================================
    # SNAPSHOT / JOB IDENTITY VALIDATION
    # ========================================================

    @staticmethod
    def _validate_snapshot_identity(
        *,
        snapshot: MatchingInputSnapshot,
        resolved_job: ResolvedMatchingJob,
    ) -> None:
        """
        Confirm that the resolved Job still describes the
        MatchingInputSnapshot being scored.

        This prevents a previously resolved job object from being
        accidentally reused with a different snapshot.
        """

        if (
            snapshot.matching_goal
            != resolved_job.matching_goal
        ):
            raise DirectionalScoreInputError(
                "MatchingInputSnapshot goal does not match the "
                "resolved Matching Job goal."
            )

        if (
            snapshot.evaluator.economic_role
            != resolved_job.evaluator_role
        ):
            raise DirectionalScoreInputError(
                "Snapshot evaluator role does not match the "
                "resolved Matching Job."
            )

        if (
            snapshot.candidate.object_type
            != resolved_job.candidate_object_type
        ):
            raise DirectionalScoreInputError(
                "Snapshot candidate object type does not match "
                "the resolved Matching Job."
            )

    # ========================================================
    # BUILD COMPONENT VALUES
    # ========================================================

    @classmethod
    def _build_component_values(
        cls,
        *,
        configuration: MatchingConfiguration,
        components: DirectionalComponentInputs,
    ) -> dict[
        ComponentType,
        float | None,
    ]:
        """
        Construct the C / T / D state passed to aggregation.

        Only components belonging to the active configuration
        are allowed to participate.

        This method deliberately rejects accidental Trust
        injection into a non-Trust path.
        """

        values: dict[
            ComponentType,
            float | None,
        ] = {}

        # ====================================================
        # COMPATIBILITY
        # ====================================================

        if configuration.uses_component(
            ComponentType.COMPATIBILITY
        ):

            if components.compatibility is None:
                raise DirectionalScoreInputError(
                    "The active configuration requires "
                    "Compatibility, but no CompatibilityResult "
                    "was supplied."
                )

            values[
                ComponentType.COMPATIBILITY
            ] = components.compatibility.value

        elif components.compatibility is not None:

            raise DirectionalScoreInputError(
                "CompatibilityResult was supplied to a "
                "configuration that does not use Compatibility."
            )

        # ====================================================
        # BUSINESS TRUST
        # ====================================================

        if configuration.uses_component(
            ComponentType.BUSINESS_TRUST
        ):

            if components.business_trust is None:
                raise DirectionalScoreInputError(
                    "The active configuration requires Business "
                    "Trust, but no BusinessTrustResult was "
                    "supplied."
                )

            values[
                ComponentType.BUSINESS_TRUST
            ] = components.business_trust.value

        elif components.business_trust is not None:

            raise DirectionalScoreInputError(
                "BusinessTrustResult was supplied to a "
                "configuration where Business Trust is not "
                "applicable."
            )

        # ====================================================
        # ADAPTIVE EVIDENCE
        # ====================================================

        if configuration.uses_component(
            ComponentType.ADAPTIVE_EVIDENCE
        ):

            if components.adaptive_evidence is None:
                raise DirectionalScoreInputError(
                    "The active configuration declares Adaptive "
                    "Evidence, but no AdaptiveEvidenceResult was "
                    "supplied. Supply an explicit cold-start "
                    "AdaptiveEvidenceResult with value=None when "
                    "D is legitimately N/A."
                )

            values[
                ComponentType.ADAPTIVE_EVIDENCE
            ] = components.adaptive_evidence.value

        elif components.adaptive_evidence is not None:

            raise DirectionalScoreInputError(
                "AdaptiveEvidenceResult was supplied to a "
                "configuration that does not use Adaptive "
                "Evidence."
            )

        return values

    # ========================================================
    # EVIDENCE MATURITY
    # ========================================================

    @staticmethod
    def _resolve_maturity(
        *,
        configuration: MatchingConfiguration,
        components: DirectionalComponentInputs,
    ) -> float:
        """
        Resolve m used by maturity-dependent component weights.

        When Adaptive Evidence belongs to the model, its resolved
        evidence maturity controls the component-weight
        interpolation.

        When Adaptive Evidence does not belong to the model,
        maturity defaults to 0.0 because no D-weight transition
        is active.
        """

        if configuration.uses_component(
            ComponentType.ADAPTIVE_EVIDENCE
        ):

            if components.adaptive_evidence is None:
                raise DirectionalScoreInputError(
                    "Evidence maturity cannot be resolved because "
                    "AdaptiveEvidenceResult is absent."
                )

            return (
                components
                .adaptive_evidence
                .maturity
            )

        return 0.0

    # ========================================================
    # RESULT CONSTRUCTION
    # ========================================================

    @staticmethod
    def _build_result(
        *,
        snapshot: MatchingInputSnapshot,
        resolved_job: ResolvedMatchingJob,
        configuration: MatchingConfiguration,
        aggregation: AggregationResult,
    ) -> DirectionalScoreResult:
        """
        Construct the traceable S09 result.

        Final MatchResult construction occurs later at S15.
        """

        return DirectionalScoreResult(
            value=aggregation.value,

            snapshot_id=snapshot.snapshot_id,

            evaluator_id=(
                snapshot.evaluator.entity_id
            ),

            candidate_id=(
                snapshot.candidate.entity_id
            ),

            matching_goal=(
                snapshot.matching_goal
            ),

            job=(
                resolved_job.job.value
            ),

            path=(
                resolved_job.path.value
            ),

            configuration_id=(
                configuration.configuration_id
            ),

            configuration_version=(
                configuration.version
            ),

            maturity=(
                aggregation.maturity
            ),

            aggregation_method=(
                aggregation.method.value
            ),

            components=(
                aggregation.components
            ),

            calculated_at=(
                datetime.now(timezone.utc)
            ),
        )


# ============================================================
# DEFAULT DIRECTIONAL SCORE ENGINE
# ============================================================

DEFAULT_DIRECTIONAL_SCORE_ENGINE = (
    DirectionalScoreEngine()
)


# ============================================================
# UNRESOLVED MODEL QUESTIONS
# ============================================================

# TODO-MODEL?:
# Define the explicit configured treatment when an applicable
# major scoring component has a legitimate numerical value of 0.
#
# Ordinary weighted harmonic aggregation cannot proceed through
# division by zero. The documented architecture requires the
# applicable zero / hard-failure rule to execute before ordinary
# harmonic aggregation.


# TODO-MODEL?:
# Confirm whether any future matching configurations may contain
# major scoring components beyond:
#
#     Compatibility
#     Business Trust
#     Adaptive Evidence
#
# The current directional orchestration is intentionally explicit
# so that a new component cannot silently enter the Match Score.


# TODO-MODEL?:
# Determine whether a dedicated pre-aggregation guardrail module
# should sit between:
#
#     S08 Component Construction
#
# and:
#
#     S09 Aggregation
#
# for component floors, non-compensation rules, and other
# configured scoring guardrails.