"""
Raymoch Investment Matching Engine
===================================

Implementation Block: ENG-001
Module: matching_engine.orchestrator

Purpose:
    Coordinates the execution of the Matching Engine's
    stage-specific modules into one deterministic runtime flow.

Architecture Mapping:
    S01-S15 - Matching Engine Runtime Orchestration

Current Integration Phase:
    The engine accepts a MatchingInputSnapshot produced outside
    the Matching Engine.

    Job resolution and configuration selection are performed by
    the engine.

    For controlled integration testing, S08 major component
    results may be supplied explicitly until the unresolved S07
    relational-feature mappings and related source contracts are
    formally frozen.

Architectural Principle:
    Orchestration != Model Definition

    This module coordinates already-defined engine stages.
    It does not invent mathematical rules.

Conceptual Flow:

    MatchingInputSnapshot
            |
            v
    S02 Job Resolution
            |
            v
    S03 Eligibility Confirmation
            |
            +---- ineligible ----> E-1 Stop / No Match Score
            |
            v
    S04 Configuration
            |
            v
    S08 Prepared / Calculated C-T-D
            |
            v
    S09 Directional Match Score
            |
            v
    S10 Match Confidence, where executable
            |
            v
    S14 Directional Qualification
            |
            v
    S15 MatchResult

Reciprocal execution is intentionally handled separately because
the reverse direction requires an independent snapshot, job,
configuration, components, score, and confidence state.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from matching_engine.components import (
    AdaptiveEvidenceResult,
    BusinessTrustResult,
    CompatibilityResult,
)

from matching_engine.config import (
    ConfigurationRegistry,
    DEFAULT_CONFIGURATION_REGISTRY,
    MatchingConfiguration,
)

from matching_engine.confidence import (
    MatchConfidenceInputs,
    MatchConfidenceResult,
    MatchConfidenceEngine,
    DEFAULT_MATCH_CONFIDENCE_ENGINE,
    ConfidenceCalculatorNotFoundError,
)

from matching_engine.domain import (
    JobResolver,
    MatchingInputSnapshot,
    ResolvedMatchingJob,
)

from matching_engine.output import (
    DirectionalQualificationResult,
    MatchReason,
    MatchResult,
    MatchResultBuilder,
    DEFAULT_DIRECTIONAL_QUALIFICATION_ENGINE,
    DEFAULT_MATCH_RESULT_BUILDER,
)

from matching_engine.scoring import (
    DirectionalComponentInputs,
    DirectionalScoreEngine,
    DirectionalScoreResult,
    DEFAULT_DIRECTIONAL_SCORE_ENGINE,
)


# ============================================================
# EXCEPTIONS
# ============================================================

class MatchingEngineError(RuntimeError):
    """
    Base exception for top-level Matching Engine execution.
    """


class MatchingEngineInputError(
    MatchingEngineError
):
    """
    Raised when runtime inputs are structurally inconsistent.
    """


class MatchingEngineStageError(
    MatchingEngineError
):
    """
    Raised when one required engine stage cannot be completed.
    """


class IneligibleMatchError(
    MatchingEngineStageError
):
    """
    Raised when the externally established eligibility state
    prevents a Matching Job from proceeding beyond S03.

    Architecture:
        S03 -> E-1

    Important:
        Ineligible != Match Score 0

    An ineligible relationship does not enter directional scoring
    and therefore receives no Match Score, Match Confidence,
    qualification, or MatchResult.
    """

    def __init__(
        self,
        *,
        snapshot_id: str,
        reason_codes: list[str] | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:

        self.snapshot_id = snapshot_id
        self.reason_codes = list(
            reason_codes or []
        )
        self.details = dict(
            details or {}
        )

        reason_text = (
            ", ".join(self.reason_codes)
            if self.reason_codes
            else "unspecified eligibility restriction"
        )

        super().__init__(
            "Matching execution stopped at S03 / E-1. "
            f"Snapshot '{snapshot_id}' is ineligible. "
            f"Reason(s): {reason_text}."
        )


# ============================================================
# PREPARED COMPONENT STATE
# ============================================================

@dataclass(frozen=True, slots=True)
class PreparedDirectionalComponents:
    """
    Explicit S08 component results supplied to one controlled
    directional Matching Engine execution.

    This is an integration bridge.

    It allows the engine runtime to be tested before every S07
    feature-mapping function has been mathematically frozen.

    These values remain real typed outputs from:

        COMP-001
        COMP-002
        COMP-003

    rather than arbitrary dictionaries.

    Compatibility:
        Required where the active configuration uses C.

    Business Trust:
        Required only where the active configuration uses T.

    Adaptive Evidence:
        Required where the active configuration declares D.

        A cold-start AdaptiveEvidenceResult may legitimately have:

            value = None
    """

    compatibility: CompatibilityResult | None = None

    business_trust: BusinessTrustResult | None = None

    adaptive_evidence: AdaptiveEvidenceResult | None = None

    def as_directional_inputs(
        self,
    ) -> DirectionalComponentInputs:
        """
        Convert controlled S08 results into the S09 input
        structure.
        """

        return DirectionalComponentInputs(
            compatibility=self.compatibility,
            business_trust=self.business_trust,
            adaptive_evidence=self.adaptive_evidence,
        )


# ============================================================
# DIRECTIONAL EXECUTION REQUEST
# ============================================================

@dataclass(frozen=True, slots=True)
class DirectionalExecutionRequest:
    """
    One complete controlled directional Matching Engine request.

    snapshot:
        Versioned external MatchingInputSnapshot.

    components:
        Explicit S08 component results for current integration
        testing.

    confidence_inputs:
        Optional S10 confidence dimensions.

        When omitted, Match Confidence is not calculated.

    evaluator_role_label / candidate_role_label:
        Human/API-facing role labels preserved in MatchResult.

    reasons:
        Optional explanation records.

    metadata:
        Additional traceability information.
    """

    snapshot: MatchingInputSnapshot

    components: PreparedDirectionalComponents

    evaluator_role_label: str

    candidate_role_label: str

    confidence_inputs: MatchConfidenceInputs | None = None

    reasons: tuple[
        MatchReason,
        ...
    ] = ()

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )


# ============================================================
# DIRECTIONAL EXECUTION TRACE
# ============================================================

@dataclass(frozen=True, slots=True)
class DirectionalExecutionTrace:
    """
    Internal execution record exposing the major stage outputs
    generated during one directional engine run.

    Useful for controlled testing and debugging.

    MatchResult remains the downstream-facing final output.
    """

    resolved_job: ResolvedMatchingJob

    configuration: MatchingConfiguration

    directional_score: DirectionalScoreResult

    confidence: MatchConfidenceResult | None

    qualification: DirectionalQualificationResult

    result: MatchResult


# ============================================================
# MATCHING ENGINE ORCHESTRATOR
# ============================================================

class MatchingEngine:
    """
    Top-level coordinator for one directional Matching Engine
    execution.

    Current controlled execution boundary:

        E2 MatchingInputSnapshot
            ->
        S02 Job Resolution
            ->
        S03 Eligibility Confirmation
            |
            +-> E-1 when ineligible
            |
            ->
        S04 Configuration
            ->
        prepared S08 component state
            ->
        S09 Score
            ->
        S10 Confidence, when executable
            ->
        S14 Qualification
            ->
        S15 MatchResult

    S05/S06/S07/S08 automatic runtime construction will be
    inserted into this same orchestrator as their remaining
    source contracts and model mappings are frozen.
    """

    def __init__(
        self,
        *,
        job_resolver: JobResolver | None = None,
        configuration_registry: ConfigurationRegistry | None = None,
        directional_score_engine: DirectionalScoreEngine | None = None,
        confidence_engine: MatchConfidenceEngine | None = None,
        result_builder: MatchResultBuilder | None = None,
    ) -> None:

        self.job_resolver = (
            job_resolver
            if job_resolver is not None
            else JobResolver()
        )

        self.configuration_registry = (
            configuration_registry
            if configuration_registry is not None
            else DEFAULT_CONFIGURATION_REGISTRY
        )

        self.directional_score_engine = (
            directional_score_engine
            if directional_score_engine is not None
            else DEFAULT_DIRECTIONAL_SCORE_ENGINE
        )

        self.confidence_engine = (
            confidence_engine
            if confidence_engine is not None
            else DEFAULT_MATCH_CONFIDENCE_ENGINE
        )

        self.qualification_engine = (
            DEFAULT_DIRECTIONAL_QUALIFICATION_ENGINE
        )

        self.result_builder = (
            result_builder
            if result_builder is not None
            else DEFAULT_MATCH_RESULT_BUILDER
        )

    # ========================================================
    # EXECUTE DIRECTIONAL MATCH
    # ========================================================

    def execute_directional(
        self,
        request: DirectionalExecutionRequest,
    ) -> DirectionalExecutionTrace:
        """
        Execute one directional Match calculation.

        This is the first real integration path across the
        previously independent engine modules.
        """

        # ====================================================
        # S02
        # JOB / DIRECTION RESOLUTION
        # ====================================================

        resolved_job = self._resolve_job(
            request.snapshot
        )

        # ====================================================
        # S03
        # ELIGIBILITY CONFIRMATION
        #
        # Eligibility is established outside the Matching Engine
        # and supplied through MatchingInputSnapshot.
        #
        # Ineligible:
        #     -> E-1
        #     -> no configuration execution
        #     -> no scoring
        #     -> no confidence
        #     -> no qualification
        #     -> no MatchResult
        # ====================================================

        self._confirm_eligibility(
            request.snapshot
        )

        # ====================================================
        # S04
        # CONFIGURATION SELECTION
        # ====================================================

        configuration = (
            self.configuration_registry
            .get_for_resolved_job(
                resolved_job
            )
        )

        # ====================================================
        # CONTROLLED S08 STATE VALIDATION
        # ====================================================

        self._validate_prepared_components(
            configuration=configuration,
            components=request.components,
        )

        # ====================================================
        # S09
        # DIRECTIONAL MATCH SCORE
        # ====================================================

        directional_score = (
            self.directional_score_engine.calculate(
                snapshot=request.snapshot,
                resolved_job=resolved_job,
                configuration=configuration,
                components=(
                    request.components
                    .as_directional_inputs()
                ),
            )
        )

        # ====================================================
        # S10
        # MATCH CONFIDENCE
        # ====================================================

        confidence = self._calculate_confidence(
            request=request,
            directional_score=directional_score,
            configuration=configuration,
        )

        # ====================================================
        # S14
        # BAND / TREATMENT QUALIFICATION
        # ====================================================

        qualification = (
            self.qualification_engine.calculate(
                score=directional_score,
                configuration=configuration,
                confidence=confidence,
            )
        )

        # ====================================================
        # S15
        # FINAL MATCH RESULT
        # ====================================================

        result = self.result_builder.build(
            directional_score=directional_score,
            directional_qualification=qualification,
            evaluator_role=(
                request.evaluator_role_label
            ),
            candidate_role=(
                request.candidate_role_label
            ),
            confidence=confidence,
            reasons=request.reasons,
            metadata={
                **dict(request.metadata),

                "execution_mode": (
                    "controlled_integration"
                ),

                "resolved_job": (
                    resolved_job.job.value
                ),

                "resolved_path": (
                    resolved_job.path.value
                ),

                "configuration_id": (
                    configuration.configuration_id
                ),

                "configuration_version": (
                    configuration.version
                ),
            },
        )

        return DirectionalExecutionTrace(
            resolved_job=resolved_job,
            configuration=configuration,
            directional_score=directional_score,
            confidence=confidence,
            qualification=qualification,
            result=result,
        )

    # ========================================================
    # JOB RESOLUTION
    # ========================================================

    def _resolve_job(
        self,
        snapshot: MatchingInputSnapshot,
    ) -> ResolvedMatchingJob:
        """
        Resolve the active directional Matching Job.

        DOM-003 owns this decision.
        """

        try:
            return self.job_resolver.resolve(
                snapshot
            )

        except Exception as exc:
            raise MatchingEngineStageError(
                "S02 Job Resolution failed."
            ) from exc

    # ========================================================
    # S03
    # ELIGIBILITY CONFIRMATION
    # ========================================================

    @staticmethod
    def _confirm_eligibility(
        snapshot: MatchingInputSnapshot,
    ) -> None:
        """
        Confirm the externally established eligibility state.

        The Matching Engine does not determine authentication,
        authorization, regulatory eligibility, legal status, or
        platform access policy.

        It only enforces the eligibility state supplied through
        the E2 MatchingInputSnapshot.

        Exit:
            E-1 when eligible is False.
        """

        eligibility = snapshot.eligibility

        if eligibility.eligible:
            return

        raise IneligibleMatchError(
            snapshot_id=snapshot.snapshot_id,
            reason_codes=eligibility.reason_codes,
            details=eligibility.details,
        )

    # ========================================================
    # CONTROLLED COMPONENT VALIDATION
    # ========================================================

    @staticmethod
    def _validate_prepared_components(
        *,
        configuration: MatchingConfiguration,
        components: PreparedDirectionalComponents,
    ) -> None:
        """
        Ensure the prepared S08 component state is consistent
        with the active directional configuration.

        This duplicates no scoring mathematics.

        It provides an earlier, clearer integration error before
        S09 receives an inconsistent component bundle.
        """

        from matching_engine.domain import ComponentType

        # ----------------------------------------------------
        # COMPATIBILITY
        # ----------------------------------------------------

        if (
            configuration.uses_component(
                ComponentType.COMPATIBILITY
            )
            and components.compatibility is None
        ):
            raise MatchingEngineInputError(
                "Active configuration requires Compatibility, "
                "but no CompatibilityResult was supplied."
            )

        # ----------------------------------------------------
        # BUSINESS TRUST
        # ----------------------------------------------------

        if (
            configuration.uses_component(
                ComponentType.BUSINESS_TRUST
            )
            and components.business_trust is None
        ):
            raise MatchingEngineInputError(
                "Active configuration requires Business Trust, "
                "but no BusinessTrustResult was supplied."
            )

        if (
            not configuration.uses_component(
                ComponentType.BUSINESS_TRUST
            )
            and components.business_trust is not None
        ):
            raise MatchingEngineInputError(
                "Business Trust was supplied to a directional "
                "configuration where Trust is not applicable."
            )

        # ----------------------------------------------------
        # ADAPTIVE EVIDENCE
        # ----------------------------------------------------

        if (
            configuration.uses_component(
                ComponentType.ADAPTIVE_EVIDENCE
            )
            and components.adaptive_evidence is None
        ):
            raise MatchingEngineInputError(
                "Active configuration declares Adaptive Evidence. "
                "Supply an AdaptiveEvidenceResult, including an "
                "explicit value=None cold-start result when D is "
                "legitimately N/A."
            )

    # ========================================================
    # MATCH CONFIDENCE
    # ========================================================

    def _calculate_confidence(
        self,
        *,
        request: DirectionalExecutionRequest,
        directional_score: DirectionalScoreResult,
        configuration: MatchingConfiguration,
    ) -> MatchConfidenceResult | None:
        """
        Calculate S10 only when explicit confidence inputs are
        supplied.

        The current default confidence function remains marked
        TODO-MODEL?, so controlled integration may legitimately
        execute without Q.

        We do not fabricate confidence merely to complete the
        pipeline.
        """

        if request.confidence_inputs is None:
            return None

        try:

            return self.confidence_engine.calculate(
                inputs=request.confidence_inputs,
                directional_score=directional_score,
                configuration=configuration,
            )

        except ConfidenceCalculatorNotFoundError as exc:

            raise MatchingEngineStageError(
                "S10 Match Confidence inputs were supplied, but "
                "the configured confidence calculator has not "
                "yet been mathematically frozen and registered."
            ) from exc


# ============================================================
# DEFAULT MATCHING ENGINE
# ============================================================

DEFAULT_MATCHING_ENGINE = MatchingEngine()


# ============================================================
# INTEGRATED GUARDRAILS
# ============================================================

# S03 / E-1:
# External eligibility is now enforced before S04 configuration
# execution and before any scoring work.
#
# Ineligible != Match Score 0.


# ============================================================
# UNRESOLVED INTEGRATION WORK
# ============================================================

# TODO-CODE:
# Insert automatic S05 input-state evaluation once canonical
# required_inputs are populated in CFG-002.


# TODO-CODE:
# Insert automatic S06 hard-constraint execution before any
# relational scoring work.


# TODO-CODE:
# Insert automatic S07 RelationalFeatureEngine execution once
# the TODO-MODEL? mappings for SectorFit, TicketFit,
# InstrumentFit, GeographicFit, StageFit, and other
# path-specific features are frozen.


# TODO-CODE:
# Replace PreparedDirectionalComponents with direct S08
# construction through:
#
#     CompatibilityEngine
#     BusinessTrustEngine
#     AdaptiveEvidenceEngine
#
# once their final source/input contracts are frozen.


# TODO-CODE:
# Add execute_reciprocal(...) after the directional integration
# test succeeds.
#
# It will execute:
#
#     forward directional run
#     reverse independent directional run
#     MutualFitEngine
#     MutualQualificationEngine
#     final reciprocal MatchResult


# TODO-MODEL?:
# Do not register or fabricate default Match Confidence Phi
# merely to make integration tests pass.