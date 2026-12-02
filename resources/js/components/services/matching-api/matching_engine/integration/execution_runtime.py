"""
Raymoch Matching Engine
Directional Execution Runtime

This module implements the final integration seam between the
prepared inference / E1 / E2 integration pipeline and the existing
Matching Engine orchestrator.

Architecture:

    StandardizedSourceBundle
            |
            v
          E1
            |
            v
    E1ResolutionResult
            |
            v
          E2
            |
            v
    MatchingInputSnapshot
            |
            +
    PreparedDirectionalComponents
            |
            v
    EngineBridgePreparationResult
            |
            v
    DirectionalExecutionRuntime
            |
            v
    DirectionalExecutionRequest
            |
            v
    MatchingEngine.execute_directional()
            |
            v
    DirectionalExecutionTrace
            |
            v
        MatchResult


Responsibilities
----------------

This module:

    - accepts one completed EngineBridgePreparationResult;
    - accepts execution-facing role labels;
    - accepts optional Match Confidence inputs;
    - accepts optional MatchReason records;
    - constructs the existing DirectionalExecutionRequest;
    - invokes the existing Matching Engine orchestrator;
    - returns the resulting DirectionalExecutionTrace.

Non-responsibilities
--------------------

This module does NOT:

    - resolve source data;
    - perform E1 input resolution;
    - construct E2 input state;
    - calculate Compatibility;
    - calculate Trust;
    - calculate Adaptive Evidence;
    - construct relationship maturity;
    - determine eligibility;
    - resolve Matching Job or Path;
    - select configuration;
    - calculate Match Score mathematics;
    - calculate Mutual Fit;
    - persist results;
    - rank candidates;
    - perform batch execution.

Those responsibilities remain owned by their existing modules.

Core Principle:

    Runtime Execution != Model Definition
"""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping

from matching_engine.confidence import (
    MatchConfidenceInputs,
)
from matching_engine.integration.engine_bridge import (
    EngineBridgePreparationResult,
)
from matching_engine.orchestrator import (
    DEFAULT_MATCHING_ENGINE,
    DirectionalExecutionRequest,
    DirectionalExecutionTrace,
    MatchingEngine,
)
from matching_engine.output import (
    MatchReason,
    MatchResult,
)


# ============================================================
# Exceptions
# ============================================================


class DirectionalExecutionRuntimeError(
    RuntimeError
):
    """
    Base exception for the integration execution runtime.
    """


class DirectionalExecutionRuntimeInputError(
    DirectionalExecutionRuntimeError
):
    """
    Raised when runtime execution inputs are structurally invalid.
    """


class DirectionalExecutionRuntimeConsistencyError(
    DirectionalExecutionRuntimeError
):
    """
    Raised when prepared E1/E2 integration state is internally
    inconsistent before orchestration begins.
    """


# ============================================================
# Runtime Request
# ============================================================


@dataclass(
    frozen=True,
    slots=True,
)
class DirectionalRuntimeRequest:
    """
    Complete integration-level request for one directional
    Matching Engine execution.

    preparation:
        Completed EngineBridgePreparationResult containing:

            - E1ResolutionResult
            - E2SnapshotBuildResult
            - PreparedDirectionalComponents

    evaluator_role_label:
        Human/API-facing evaluator role label preserved in the
        final MatchResult.

    candidate_role_label:
        Human/API-facing candidate role label preserved in the
        final MatchResult.

    confidence_inputs:
        Optional S10 Match Confidence inputs.

        None is legitimate and means Match Confidence is not
        calculated.

    reasons:
        Optional MatchReason records supplied to the existing
        MatchResultBuilder.

    metadata:
        Additional runtime traceability metadata.
    """

    preparation: EngineBridgePreparationResult

    evaluator_role_label: str

    candidate_role_label: str

    confidence_inputs:MatchConfidenceInputs | None = None

    reasons: tuple[
        MatchReason,
        ...,
    ] = ()

    metadata: Mapping[
        str,
        Any,
    ] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        if not isinstance(
            self.preparation,
            EngineBridgePreparationResult,
        ):
            raise DirectionalExecutionRuntimeInputError(
                "preparation must be an "
                "EngineBridgePreparationResult."
            )

        _validate_role_label(
            self.evaluator_role_label,
            field_name="evaluator_role_label",
        )

        _validate_role_label(
            self.candidate_role_label,
            field_name="candidate_role_label",
        )

        if (
            self.confidence_inputs is not None
            and not isinstance(
                self.confidence_inputs,
                MatchConfidenceInputs,
            )
        ):
            raise DirectionalExecutionRuntimeInputError(
                "confidence_inputs must be "
                "MatchConfidenceInputs or None."
            )

        if not isinstance(
            self.reasons,
            tuple,
        ):
            raise DirectionalExecutionRuntimeInputError(
                "reasons must be a tuple."
            )

        for reason in self.reasons:
            if not isinstance(
                reason,
                MatchReason,
            ):
                raise DirectionalExecutionRuntimeInputError(
                    "reasons must contain only MatchReason "
                    "instances."
                )

        if not isinstance(
            self.metadata,
            Mapping,
        ):
            raise DirectionalExecutionRuntimeInputError(
                "metadata must be a mapping."
            )

        object.__setattr__(
            self,
            "metadata",
            MappingProxyType(
                dict(
                    self.metadata
                )
            ),
        )


# ============================================================
# Runtime Result
# ============================================================


@dataclass(
    frozen=True,
    slots=True,
)
class DirectionalRuntimeResult:
    """
    Complete integration execution result.

    execution_request:
        Exact DirectionalExecutionRequest passed to the existing
        Matching Engine orchestrator.

    trace:
        DirectionalExecutionTrace returned by the orchestrator.

    metadata:
        Integration-runtime traceability.
    """

    execution_request:DirectionalExecutionRequest

    trace:DirectionalExecutionTrace

    metadata: Mapping[
        str,
        Any,
    ] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        if not isinstance(
            self.execution_request,
            DirectionalExecutionRequest,
        ):
            raise TypeError(
                "execution_request must be a "
                "DirectionalExecutionRequest."
            )

        if not isinstance(
            self.trace,
            DirectionalExecutionTrace,
        ):
            raise TypeError(
                "trace must be a DirectionalExecutionTrace."
            )

        if not isinstance(
            self.metadata,
            Mapping,
        ):
            raise TypeError(
                "metadata must be a mapping."
            )

        object.__setattr__(
            self,
            "metadata",
            MappingProxyType(
                dict(
                    self.metadata
                )
            ),
        )

    @property
    def result(
        self,
    ) -> MatchResult:
        """
        Convenience access to the downstream-facing MatchResult.
        """

        return self.trace.result


# ============================================================
# Validation Helpers
# ============================================================


def _validate_role_label(
    value: str,
    *,
    field_name: str,
) -> None:
    """
    Validate one human/API-facing role label.
    """

    if (
        not isinstance(
            value,
            str,
        )
        or not value.strip()
    ):
        raise DirectionalExecutionRuntimeInputError(
            f"{field_name} must be a non-empty string."
        )


def _validate_preparation_consistency(
    preparation: EngineBridgePreparationResult,
) -> None:
    """
    Confirm that E1, E2, and the final snapshot still describe
    the same matching execution before entering the orchestrator.

    Most of these relationships are already guaranteed by E1/E2
    construction. This check protects the runtime boundary against
    accidentally mixed prepared objects.
    """

    if not isinstance(
        preparation,
        EngineBridgePreparationResult,
    ):
        raise DirectionalExecutionRuntimeInputError(
            "preparation must be an "
            "EngineBridgePreparationResult."
        )

    resolution = (
        preparation.e1_resolution
    )

    snapshot = (
        preparation.snapshot
    )

    if (
        snapshot.matching_goal
        != resolution.goal_id
    ):
        raise DirectionalExecutionRuntimeConsistencyError(
            "E2 snapshot matching_goal does not match "
            "the E1 resolution goal_id."
        )

    snapshot_metadata = (
        snapshot.metadata
    )

    expected_identifiers = (
        (
            "source_bundle_id",
            resolution.bundle_id,
        ),
        (
            "source_bundle_version",
            resolution.bundle_version,
        ),
        (
            "request_id",
            resolution.request_id,
        ),
        (
            "relationship_id",
            resolution.relationship_id,
        ),
    )

    for (
        metadata_key,
        expected_value,
    ) in expected_identifiers:
        actual_value = (
            snapshot_metadata.get(
                metadata_key
            )
        )

        if (
            actual_value is not None
            and actual_value
            != expected_value
        ):
            raise (
                DirectionalExecutionRuntimeConsistencyError(
                    f"E2 snapshot metadata "
                    f"{metadata_key!r} does not match "
                    "the E1 resolution."
                )
            )


# ============================================================
# DirectionalExecutionRequest Construction
# ============================================================


def build_directional_execution_request(
    request: DirectionalRuntimeRequest,
) -> DirectionalExecutionRequest:
    """
    Convert one completed integration preparation into the exact
    request contract consumed by MatchingEngine.execute_directional().

    No scoring logic occurs here.
    """

    if not isinstance(
        request,
        DirectionalRuntimeRequest,
    ):
        raise DirectionalExecutionRuntimeInputError(
            "request must be a DirectionalRuntimeRequest."
        )

    preparation = (
        request.preparation
    )

    _validate_preparation_consistency(
        preparation
    )

    resolution = (
        preparation.e1_resolution
    )

    snapshot = (
        preparation.snapshot
    )

    metadata = {
        **dict(
            request.metadata
        ),

        "integration_runtime":
            "directional_execution_runtime",

        "source_bundle_id":
            resolution.bundle_id,

        "source_bundle_version":
            resolution.bundle_version,

        "request_id":
            resolution.request_id,

        "relationship_id":
            resolution.relationship_id,

        "goal_id":
            resolution.goal_id,

        "e1_plan_id":
            resolution.plan_id,

        "e1_plan_version":
            resolution.plan_version,

        "e1_ready_for_e2":
            resolution.ready_for_e2,

        "e1_blocking_variable_count":
            len(
                resolution.blocking_variables
            ),

        "snapshot_id":
            snapshot.snapshot_id,
    }

    return DirectionalExecutionRequest(
        snapshot=snapshot,

        components=(
            preparation.components
        ),

        evaluator_role_label=(
            request.evaluator_role_label
        ),

        candidate_role_label=(
            request.candidate_role_label
        ),

        confidence_inputs=(
            request.confidence_inputs
        ),

        reasons=(
            request.reasons
        ),

        metadata=metadata,
    )


# ============================================================
# Execution Runtime
# ============================================================


class DirectionalExecutionRuntime:
    """
    Thin execution coordinator between the completed integration
    preparation and the existing Matching Engine orchestrator.

    No model calculations are implemented here.
    """

    def __init__(
        self,
        *,
        matching_engine:
            MatchingEngine | None = None,
    ) -> None:
        if (
            matching_engine is not None
            and not isinstance(
                matching_engine,
                MatchingEngine,
            )
        ):
            raise DirectionalExecutionRuntimeInputError(
                "matching_engine must be a MatchingEngine "
                "or None."
            )

        self._matching_engine = (
            matching_engine
            if matching_engine is not None
            else DEFAULT_MATCHING_ENGINE
        )

    def build_request(
        self,
        request: DirectionalRuntimeRequest,
    ) -> DirectionalExecutionRequest:
        """
        Build the existing orchestrator request without executing
        the Matching Engine.
        """

        return build_directional_execution_request(
            request
        )

    def execute(
        self,
        request: DirectionalRuntimeRequest,
    ) -> DirectionalRuntimeResult:
        """
        Execute one complete directional Matching Engine runtime.

        Runtime path:

            EngineBridgePreparationResult
                    ->
            DirectionalExecutionRequest
                    ->
            MatchingEngine.execute_directional()
                    ->
            DirectionalExecutionTrace
        """

        execution_request = (
            self.build_request(
                request
            )
        )

        trace = (
            self._matching_engine
            .execute_directional(
                execution_request
            )
        )

        preparation = (
            request.preparation
        )

        resolution = (
            preparation.e1_resolution
        )

        return DirectionalRuntimeResult(
            execution_request=(
                execution_request
            ),
            trace=trace,
            metadata={
                "snapshot_id":
                    preparation
                    .snapshot
                    .snapshot_id,

                "bundle_id":
                    resolution.bundle_id,

                "bundle_version":
                    resolution.bundle_version,

                "request_id":
                    resolution.request_id,

                "relationship_id":
                    resolution.relationship_id,

                "goal_id":
                    resolution.goal_id,

                "resolved_job":
                    trace.resolved_job.job.value,

                "resolved_path":
                    trace.resolved_job.path.value,

                "configuration_id":
                    trace
                    .configuration
                    .configuration_id,

                "configuration_version":
                    trace
                    .configuration
                    .version,

                "confidence_calculated":
                    trace.confidence is not None,
            },
        )


# ============================================================
# Convenience Function
# ============================================================


def execute_directional_runtime(
    request: DirectionalRuntimeRequest,
) -> DirectionalRuntimeResult:
    """
    Execute one directional integration request through the
    default runtime.
    """

    return (
        DEFAULT_DIRECTIONAL_EXECUTION_RUNTIME
        .execute(
            request
        )
    )


# ============================================================
# Default Runtime
# ============================================================


DEFAULT_DIRECTIONAL_EXECUTION_RUNTIME = (
    DirectionalExecutionRuntime()
)


# ============================================================
# Public Exports
# ============================================================


__all__ = [
    "DirectionalExecutionRuntimeError",
    "DirectionalExecutionRuntimeInputError",
    "DirectionalExecutionRuntimeConsistencyError",
    "DirectionalRuntimeRequest",
    "DirectionalRuntimeResult",
    "DirectionalExecutionRuntime",
    "DEFAULT_DIRECTIONAL_EXECUTION_RUNTIME",
    "build_directional_execution_request",
    "execute_directional_runtime",
]