"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.integration.reciprocal_runtime

Purpose:
    Execute one complete reciprocal Matching Engine relationship
    from two independently prepared directional execution requests.

Architecture:
    Forward E2 / S08 state
        ->
    Forward S02 -> S03 -> S04 -> S09 -> S10 -> S14
        ->
    S11 Reverse-Direction Control
        ->
    Independent Reverse E2 / S08 state
        ->
    Reverse S02 -> S03 -> S04 -> S09 -> S10 -> S14
        ->
    S13 Mutual Fit
        ->
    S14 Mutual Qualification
        ->
    S15 Reciprocal MatchResult

Important:
    Reciprocal execution does NOT manufacture the reverse direction
    from the forward score.

    Both directional relationships execute independently through the
    existing MatchingEngine.

    Mutual Fit is calculated only after both directional scores exist
    and only where ReverseDirectionController confirms that a
    reciprocal relationship is substantively applicable.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping

from matching_engine.orchestrator import (
    DirectionalExecutionRequest,
    DirectionalExecutionTrace,
    MatchingEngine,
    DEFAULT_MATCHING_ENGINE,
)

from matching_engine.output import (
    MatchReason,
    MatchResult,
    MatchResultBuilder,
    MutualQualificationResult,
    DEFAULT_MATCH_RESULT_BUILDER,
    DEFAULT_MUTUAL_QUALIFICATION_ENGINE,
)

from matching_engine.reciprocity import (
    MutualFitEngine,
    MutualFitResult,
    ReverseDirectionController,
    ReverseDirectionPlan,
    DEFAULT_MUTUAL_FIT_ENGINE,
    DEFAULT_REVERSE_DIRECTION_CONTROLLER,
)


# ============================================================
# EXCEPTIONS
# ============================================================


class ReciprocalRuntimeError(RuntimeError):
    """
    Base exception for reciprocal runtime integration.
    """


class ReciprocalRuntimeInputError(
    ReciprocalRuntimeError
):
    """
    Raised when reciprocal runtime inputs are structurally
    inconsistent.
    """


class ReciprocalRuntimeStageError(
    ReciprocalRuntimeError
):
    """
    Raised when one reciprocal execution stage cannot complete.
    """


class ReciprocalNotApplicableError(
    ReciprocalRuntimeError
):
    """
    Raised when reciprocal execution is requested for a
    relationship whose active forward configuration does not
    support a meaningful reverse direction.
    """


class ReciprocalDirectionMismatchError(
    ReciprocalRuntimeInputError
):
    """
    Raised when the supplied reverse execution request does not
    match the reverse direction declared by S11.
    """


# ============================================================
# RECIPROCAL EXECUTION REQUEST
# ============================================================


@dataclass(frozen=True, slots=True)
class ReciprocalExecutionRequest:
    """
    Complete input for one reciprocal runtime execution.

    forward:
        Independently prepared directional request for the
        forward relationship.

    reverse:
        Independently prepared directional request for the
        reverse relationship.

        The reverse request must already contain its own:
            - E2 MatchingInputSnapshot;
            - eligibility state;
            - prepared S08 component state;
            - directional role labels;
            - optional Match Confidence inputs.

        The runtime does not derive reverse inputs from the
        forward request.

    reasons:
        Optional final reciprocal explanation records.

        When None, the forward request's reasons are reused.

    metadata:
        Reciprocal execution metadata.
    """

    forward: DirectionalExecutionRequest

    reverse: DirectionalExecutionRequest

    reasons: tuple[
        MatchReason,
        ...
    ] | None = None

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:

        if not isinstance(
            self.forward,
            DirectionalExecutionRequest,
        ):
            raise ReciprocalRuntimeInputError(
                "forward must be a DirectionalExecutionRequest."
            )

        if not isinstance(
            self.reverse,
            DirectionalExecutionRequest,
        ):
            raise ReciprocalRuntimeInputError(
                "reverse must be a DirectionalExecutionRequest."
            )

        if (
            self.reasons is not None
            and not isinstance(self.reasons, tuple)
        ):
            raise ReciprocalRuntimeInputError(
                "reasons must be a tuple or None."
            )

        object.__setattr__(
            self,
            "metadata",
            MappingProxyType(
                dict(self.metadata)
            ),
        )


# ============================================================
# RECIPROCAL EXECUTION TRACE
# ============================================================


@dataclass(frozen=True, slots=True)
class ReciprocalExecutionTrace:
    """
    Full trace of one completed reciprocal runtime execution.

    forward:
        Independent forward MatchingEngine execution.

    reverse_plan:
        S11 determination produced from the forward resolved job
        and forward configuration.

    reverse:
        Independent reverse MatchingEngine execution.

    mutual_fit:
        S13 Mutual Fit calculated from the two directional scores.

    mutual_qualification:
        S14 qualification of the Mutual Fit relationship.

    result:
        Final S15 reciprocal MatchResult.
    """

    forward: DirectionalExecutionTrace

    reverse_plan: ReverseDirectionPlan

    reverse: DirectionalExecutionTrace

    mutual_fit: MutualFitResult

    mutual_qualification: MutualQualificationResult

    result: MatchResult


# ============================================================
# RECIPROCAL RUNTIME
# ============================================================


class ReciprocalRuntime:
    """
    Integration coordinator for one reciprocal Matching Engine
    relationship.

    This class coordinates already-existing engine modules.

    It does NOT:
        - resolve raw source data;
        - perform E1 input resolution;
        - construct E2 snapshots;
        - calculate Compatibility;
        - calculate Business Trust;
        - calculate Adaptive Evidence;
        - calculate eligibility;
        - invent reverse-direction inputs;
        - alter directional Match Scores;
        - redefine Mutual Fit mathematics.
    """

    def __init__(
        self,
        *,
        matching_engine: MatchingEngine | None = None,
        reverse_direction_controller:
            ReverseDirectionController | None = None,
        mutual_fit_engine: MutualFitEngine | None = None,
        mutual_qualification_engine: Any | None = None,
        result_builder: MatchResultBuilder | None = None,
    ) -> None:

        self.matching_engine = (
            matching_engine
            if matching_engine is not None
            else DEFAULT_MATCHING_ENGINE
        )

        self.reverse_direction_controller = (
            reverse_direction_controller
            if reverse_direction_controller is not None
            else DEFAULT_REVERSE_DIRECTION_CONTROLLER
        )

        self.mutual_fit_engine = (
            mutual_fit_engine
            if mutual_fit_engine is not None
            else DEFAULT_MUTUAL_FIT_ENGINE
        )

        self.mutual_qualification_engine = (
            mutual_qualification_engine
            if mutual_qualification_engine is not None
            else DEFAULT_MUTUAL_QUALIFICATION_ENGINE
        )

        self.result_builder = (
            result_builder
            if result_builder is not None
            else DEFAULT_MATCH_RESULT_BUILDER
        )

    # ========================================================
    # EXECUTE
    # ========================================================

    def execute(
        self,
        request: ReciprocalExecutionRequest,
    ) -> ReciprocalExecutionTrace:
        """
        Execute one complete reciprocal relationship.
        """

        if not isinstance(
            request,
            ReciprocalExecutionRequest,
        ):
            raise ReciprocalRuntimeInputError(
                "request must be a ReciprocalExecutionRequest."
            )

        # ====================================================
        # FORWARD DIRECTION
        # ====================================================

        try:

            forward_trace = (
                self.matching_engine.execute_directional(
                    request.forward
                )
            )

        except Exception as exc:

            raise ReciprocalRuntimeStageError(
                "Forward directional Matching Engine execution "
                "failed."
            ) from exc

        # ====================================================
        # S11
        # REVERSE-DIRECTION CONTROL
        # ====================================================

        try:

            reverse_plan = (
                self.reverse_direction_controller.plan(
                    resolved_job=(
                        forward_trace.resolved_job
                    ),
                    configuration=(
                        forward_trace.configuration
                    ),
                )
            )

        except Exception as exc:

            raise ReciprocalRuntimeStageError(
                "S11 Reverse-Direction Control failed."
            ) from exc

        self._validate_forward_plan(
            forward_trace=forward_trace,
            reverse_plan=reverse_plan,
        )

        if not reverse_plan.applicable:

            raise ReciprocalNotApplicableError(
                "The forward Matching Job does not support a "
                "substantively meaningful reciprocal direction. "
                f"Reason: {reverse_plan.reason}"
            )

        if (
            reverse_plan.reverse_job is None
            or reverse_plan.reverse_path is None
        ):
            raise ReciprocalRuntimeStageError(
                "S11 marked reciprocal evaluation applicable but "
                "did not provide both reverse_job and reverse_path."
            )

        # ====================================================
        # STRUCTURAL RELATIONSHIP CHECK
        # ====================================================

        self._validate_entity_reversal(
            request=request,
        )

        # ====================================================
        # S12
        # INDEPENDENT REVERSE DIRECTION
        # ====================================================

        try:

            reverse_trace = (
                self.matching_engine.execute_directional(
                    request.reverse
                )
            )

        except Exception as exc:

            raise ReciprocalRuntimeStageError(
                "S12 independent reverse directional Matching "
                "Engine execution failed."
            ) from exc

        self._validate_reverse_execution(
            reverse_plan=reverse_plan,
            reverse_trace=reverse_trace,
        )

        # ====================================================
        # S13
        # MUTUAL FIT
        # ====================================================

        try:

            mutual_fit = (
                self.mutual_fit_engine.calculate(
                    forward_score=(
                        forward_trace.directional_score
                    ),
                    reverse_score=(
                        reverse_trace.directional_score
                    ),
                    forward_configuration=(
                        forward_trace.configuration
                    ),
                    reverse_configuration=(
                        reverse_trace.configuration
                    ),
                    forward_confidence=(
                        forward_trace.confidence
                    ),
                    reverse_confidence=(
                        reverse_trace.confidence
                    ),
                )
            )

        except Exception as exc:

            raise ReciprocalRuntimeStageError(
                "S13 Mutual Fit calculation failed."
            ) from exc

        # ====================================================
        # S14
        # MUTUAL QUALIFICATION
        # ====================================================

        try:

            mutual_qualification = (
                self.mutual_qualification_engine.calculate(
                    mutual_fit=mutual_fit,
                    configuration=(
                        forward_trace.configuration
                    ),
                )
            )

        except Exception as exc:

            raise ReciprocalRuntimeStageError(
                "S14 Mutual Fit qualification failed."
            ) from exc

        # ====================================================
        # S15
        # FINAL RECIPROCAL MATCH RESULT
        # ====================================================

        final_reasons = (
            request.forward.reasons
            if request.reasons is None
            else request.reasons
        )

        final_metadata = {
            **dict(request.metadata),

            "execution_mode": (
                "controlled_reciprocal_integration"
            ),

            "forward_snapshot_id": (
                request.forward.snapshot.snapshot_id
            ),

            "reverse_snapshot_id": (
                request.reverse.snapshot.snapshot_id
            ),

            "forward_configuration_id": (
                forward_trace
                .configuration
                .configuration_id
            ),

            "forward_configuration_version": (
                forward_trace
                .configuration
                .version
            ),

            "reverse_configuration_id": (
                reverse_trace
                .configuration
                .configuration_id
            ),

            "reverse_configuration_version": (
                reverse_trace
                .configuration
                .version
            ),

            "forward_job": (
                forward_trace
                .resolved_job
                .job
                .value
            ),

            "forward_path": (
                forward_trace
                .resolved_job
                .path
                .value
            ),

            "reverse_job": (
                reverse_trace
                .resolved_job
                .job
                .value
            ),

            "reverse_path": (
                reverse_trace
                .resolved_job
                .path
                .value
            ),
        }

        try:

            result = self.result_builder.build(
                directional_score=(
                    forward_trace.directional_score
                ),
                directional_qualification=(
                    forward_trace.qualification
                ),
                evaluator_role=(
                    request.forward
                    .evaluator_role_label
                ),
                candidate_role=(
                    request.forward
                    .candidate_role_label
                ),
                confidence=(
                    forward_trace.confidence
                ),
                reverse_score=(
                    reverse_trace.directional_score
                ),
                reverse_confidence=(
                    reverse_trace.confidence
                ),
                mutual_fit=mutual_fit,
                mutual_qualification=(
                    mutual_qualification
                ),
                reasons=final_reasons,
                metadata=final_metadata,
            )

        except Exception as exc:

            raise ReciprocalRuntimeStageError(
                "S15 reciprocal MatchResult construction failed."
            ) from exc

        return ReciprocalExecutionTrace(
            forward=forward_trace,
            reverse_plan=reverse_plan,
            reverse=reverse_trace,
            mutual_fit=mutual_fit,
            mutual_qualification=(
                mutual_qualification
            ),
            result=result,
        )

    # ========================================================
    # FORWARD PLAN VALIDATION
    # ========================================================

    @staticmethod
    def _validate_forward_plan(
        *,
        forward_trace: DirectionalExecutionTrace,
        reverse_plan: ReverseDirectionPlan,
    ) -> None:
        """
        Confirm that S11 describes the directional execution that
        actually produced the forward score.
        """

        if (
            reverse_plan.forward_job
            != forward_trace.resolved_job.job
        ):
            raise ReciprocalDirectionMismatchError(
                "S11 forward Matching Job does not match the "
                "executed forward directional job."
            )

        if (
            reverse_plan.forward_path
            != forward_trace.resolved_job.path
        ):
            raise ReciprocalDirectionMismatchError(
                "S11 forward execution Path does not match the "
                "executed forward directional path."
            )

    # ========================================================
    # ENTITY REVERSAL VALIDATION
    # ========================================================

    @staticmethod
    def _validate_entity_reversal(
        *,
        request: ReciprocalExecutionRequest,
    ) -> None:
        """
        Confirm that the reverse request represents the same
        relationship with evaluator and candidate reversed.

        This is an identity check only.

        It does not copy any scoring values or component state from
        one direction into the other.
        """

        forward_evaluator = (
            request.forward
            .snapshot
            .evaluator
            .entity_id
        )

        forward_candidate = (
            request.forward
            .snapshot
            .candidate
            .entity_id
        )

        reverse_evaluator = (
            request.reverse
            .snapshot
            .evaluator
            .entity_id
        )

        reverse_candidate = (
            request.reverse
            .snapshot
            .candidate
            .entity_id
        )

        if reverse_evaluator != forward_candidate:
            raise ReciprocalDirectionMismatchError(
                "Reverse evaluator must be the forward candidate. "
                f"Expected '{forward_candidate}', received "
                f"'{reverse_evaluator}'."
            )

        if reverse_candidate != forward_evaluator:
            raise ReciprocalDirectionMismatchError(
                "Reverse candidate must be the forward evaluator. "
                f"Expected '{forward_evaluator}', received "
                f"'{reverse_candidate}'."
            )

    # ========================================================
    # REVERSE PLAN / EXECUTION VALIDATION
    # ========================================================

    @staticmethod
    def _validate_reverse_execution(
        *,
        reverse_plan: ReverseDirectionPlan,
        reverse_trace: DirectionalExecutionTrace,
    ) -> None:
        """
        Confirm that the independently executed reverse direction
        is exactly the Matching Job and execution Path declared by
        S11.
        """

        if not reverse_plan.applicable:
            raise ReciprocalNotApplicableError(
                "Reverse execution cannot be validated because "
                "S11 marked reciprocity not applicable."
            )

        if reverse_plan.reverse_job is None:
            raise ReciprocalRuntimeStageError(
                "Applicable reverse plan has no reverse_job."
            )

        if reverse_plan.reverse_path is None:
            raise ReciprocalRuntimeStageError(
                "Applicable reverse plan has no reverse_path."
            )

        if (
            reverse_trace.resolved_job.job
            != reverse_plan.reverse_job
        ):
            raise ReciprocalDirectionMismatchError(
                "Executed reverse Matching Job does not match the "
                "job declared by S11. "
                f"Expected '{reverse_plan.reverse_job.value}', "
                f"received "
                f"'{reverse_trace.resolved_job.job.value}'."
            )

        if (
            reverse_trace.resolved_job.path
            != reverse_plan.reverse_path
        ):
            raise ReciprocalDirectionMismatchError(
                "Executed reverse Path does not match the Path "
                "declared by S11. "
                f"Expected '{reverse_plan.reverse_path.value}', "
                f"received "
                f"'{reverse_trace.resolved_job.path.value}'."
            )


# ============================================================
# CONVENIENCE FUNCTION
# ============================================================


def execute_reciprocal(
    request: ReciprocalExecutionRequest,
    *,
    runtime: ReciprocalRuntime | None = None,
) -> ReciprocalExecutionTrace:
    """
    Execute one reciprocal relationship through the default
    ReciprocalRuntime unless an explicit runtime is supplied.
    """

    executor = (
        runtime
        if runtime is not None
        else DEFAULT_RECIPROCAL_RUNTIME
    )

    return executor.execute(
        request
    )


# ============================================================
# DEFAULT RUNTIME
# ============================================================


DEFAULT_RECIPROCAL_RUNTIME = (
    ReciprocalRuntime()
)


# ============================================================
# ARCHITECTURAL GUARANTEES
# ============================================================

# 1.
# The forward and reverse Matching Jobs are executed independently.
#
# 2.
# ReverseDirectionController owns whether reciprocal evaluation is
# substantively applicable.
#
# 3.
# A reverse score is never copied, inverted, transformed, or
# inferred from the forward score.
#
# 4.
# MutualFitEngine remains the sole owner of S13 mathematics.
#
# 5.
# MutualQualificationEngine remains the sole owner of reciprocal
# S14 band / guardrail qualification.
#
# 6.
# MatchResultBuilder remains the sole owner of final S15 result
# construction.
#
# 7.
# Match Confidence remains optional. No confidence value is
# fabricated when either directional execution legitimately
# returns None.
#
# 8.
# ReciprocalRuntime performs orchestration and consistency
# validation only. It does not redefine model mathematics.