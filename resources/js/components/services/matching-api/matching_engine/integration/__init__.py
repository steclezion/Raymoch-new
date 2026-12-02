"""
Raymoch Matching Engine
Integration Package

Public integration-layer API.

Architecture:

    StandardizedSourceBundle
        ->
    E1InputResolver
        ->
    E1ResolutionResult
        ->
    E2SnapshotBuilder
        ->
    MatchingInputSnapshot
        ->
    EngineBridge
        ->
    DirectionalExecutionRuntime
        ->
    MatchingEngine

and, where reciprocal:

    ReciprocalRuntime
        ->
    Forward Direction
        ->
    Reverse Direction
        ->
    Mutual Fit
        ->
    Mutual Qualification
        ->
    Reciprocal MatchResult
"""

# ============================================================
# STANDARDIZED SOURCE BUNDLE
# ============================================================

from matching_engine.integration.source_bundle import (
    StandardizedSourceBundle,
)


# ============================================================
# E1 INPUT RESOLUTION
# ============================================================

from matching_engine.integration.e1_resolver import (
    E1ResolverError,
    E1ResolutionPlanError,
    E1ResolutionConflictError,
    E1ResolutionConsistencyError,
    E1ResolutionPlan,
    E1ResolutionResult,
    E1InputResolver,
    DEFAULT_E1_INPUT_RESOLVER,
    resolve_e1_inputs,
)


# ============================================================
# E2 SNAPSHOT BUILDING
# ============================================================

from matching_engine.integration.e2_snapshot_builder import (
    E2SnapshotBuilderError,
    E2SnapshotContextError,
    E2SnapshotConsistencyError,
    E2SnapshotContext,
    E2SnapshotBuildResult,
    E2SnapshotBuilder,
    DEFAULT_E2_SNAPSHOT_BUILDER,
    build_e2_snapshot,
)


# ============================================================
# ENGINE BRIDGE
# ============================================================

from matching_engine.integration.engine_bridge import (
    EngineBridgeError,
    EngineBridgeStateError,
    EngineBridgeConsistencyError,
    EngineBridgePreparationResult,
    EngineBridge,
    DEFAULT_ENGINE_BRIDGE,
    standardized_value_to_source_reference,
    calculate_relationship_maturity,
    resolve_relationship_maturity,
    build_compatibility_component,
    build_trust_component,
    build_adaptive_evidence_component,
    build_prepared_directional_components,
)


# ============================================================
# DIRECTIONAL EXECUTION RUNTIME
# ============================================================

from matching_engine.integration.execution_runtime import (
    DirectionalExecutionRuntimeError,
    DirectionalExecutionRuntimeInputError,
    DirectionalExecutionRuntimeConsistencyError,
    DirectionalRuntimeRequest,
    DirectionalRuntimeResult,
    DirectionalExecutionRuntime,
    DEFAULT_DIRECTIONAL_EXECUTION_RUNTIME,
    build_directional_execution_request,
    execute_directional_runtime,
)


# ============================================================
# RECIPROCAL EXECUTION RUNTIME
# ============================================================

from matching_engine.integration.reciprocal_runtime import (
    ReciprocalRuntimeError,
    ReciprocalRuntimeInputError,
    ReciprocalRuntimeStageError,
    ReciprocalNotApplicableError,
    ReciprocalDirectionMismatchError,
    ReciprocalExecutionRequest,
    ReciprocalExecutionTrace,
    ReciprocalRuntime,
    DEFAULT_RECIPROCAL_RUNTIME,
    execute_reciprocal,
)


# ============================================================
# PUBLIC API
# ============================================================

__all__ = [
    # Source bundle
    "StandardizedSourceBundle",

    # E1
    "E1ResolverError",
    "E1ResolutionPlanError",
    "E1ResolutionConflictError",
    "E1ResolutionConsistencyError",
    "E1ResolutionPlan",
    "E1ResolutionResult",
    "E1InputResolver",
    "DEFAULT_E1_INPUT_RESOLVER",
    "resolve_e1_inputs",

    # E2
    "E2SnapshotBuilderError",
    "E2SnapshotContextError",
    "E2SnapshotConsistencyError",
    "E2SnapshotContext",
    "E2SnapshotBuildResult",
    "E2SnapshotBuilder",
    "DEFAULT_E2_SNAPSHOT_BUILDER",
    "build_e2_snapshot",

    # Engine Bridge
    "EngineBridgeError",
    "EngineBridgeStateError",
    "EngineBridgeConsistencyError",
    "EngineBridgePreparationResult",
    "EngineBridge",
    "DEFAULT_ENGINE_BRIDGE",
    "standardized_value_to_source_reference",
    "calculate_relationship_maturity",
    "resolve_relationship_maturity",
    "build_compatibility_component",
    "build_trust_component",
    "build_adaptive_evidence_component",
    "build_prepared_directional_components",

    # Directional runtime
    "DirectionalExecutionRuntimeError",
    "DirectionalExecutionRuntimeInputError",
    "DirectionalExecutionRuntimeConsistencyError",
    "DirectionalRuntimeRequest",
    "DirectionalRuntimeResult",
    "DirectionalExecutionRuntime",
    "DEFAULT_DIRECTIONAL_EXECUTION_RUNTIME",
    "build_directional_execution_request",
    "execute_directional_runtime",

    # Reciprocal runtime
    "ReciprocalRuntimeError",
    "ReciprocalRuntimeInputError",
    "ReciprocalRuntimeStageError",
    "ReciprocalNotApplicableError",
    "ReciprocalDirectionMismatchError",
    "ReciprocalExecutionRequest",
    "ReciprocalExecutionTrace",
    "ReciprocalRuntime",
    "DEFAULT_RECIPROCAL_RUNTIME",
    "execute_reciprocal",
]