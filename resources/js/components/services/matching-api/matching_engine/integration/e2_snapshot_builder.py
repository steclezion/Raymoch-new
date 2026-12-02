"""
Raymoch Matching Engine
E2 Matching Input Snapshot Builder

This module implements the E2 boundary of the Matching Engine
integration architecture.

Architecture:

    StandardizedSourceBundle
            |
            v
      E1 Input Resolver
            |
            v
    E1ResolutionResult
            |
            v
    E2 Snapshot Builder
            |
            v
    MatchingInputSnapshot
            |
            v
      Matching Engine


E2 Responsibilities
-------------------

E2 creates one consistent, versioned, traceable representation
of the resolved matching-input state for a specific directional
matching request.

E2 receives:

    - an already-completed E1ResolutionResult;
    - explicit evaluator and candidate entity references;
    - explicit eligibility state;
    - optional opportunity-association context;
    - explicit snapshot identity;
    - optional runtime context and metadata.

E2 preserves:

    AVAILABLE
    MISSING_APPLICABLE
    NOT_APPLICABLE
    UNAVAILABLE
    UNRESOLVED

without reinterpreting them.


Non-responsibilities
--------------------

This module does NOT:

    - retrieve source data;
    - calculate inference variables;
    - calculate Compatibility;
    - calculate Trust;
    - calculate Historical Evidence;
    - calculate Prediction;
    - calculate Adaptive Evidence;
    - determine Matching path;
    - determine variable applicability;
    - create MISSING_APPLICABLE;
    - determine eligibility;
    - calculate Match Score;
    - calculate confidence;
    - determine privileges;
    - execute the Matching Engine.

E1 resolves input state.

E2 freezes that resolved state into a MatchingInputSnapshot.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping

from matching_engine.domain.snapshot import (
    EligibilitySnapshot,
    MatchingEntityRef,
    MatchingInputSnapshot,
    OpportunityAssociationContext,
)
from matching_engine.integration.e1_resolver import (
    E1ResolutionResult,
)


# ============================================================
# Exceptions
# ============================================================


class E2SnapshotBuilderError(ValueError):
    """
    Base exception for E2 snapshot construction.
    """


class E2SnapshotContextError(
    E2SnapshotBuilderError
):
    """
    Raised when explicit E2 execution context is invalid.
    """


class E2SnapshotConsistencyError(
    E2SnapshotBuilderError
):
    """
    Raised when E1 resolution information and E2 context are
    internally inconsistent.
    """


# ============================================================
# E2 Snapshot Context
# ============================================================


@dataclass(
    frozen=True,
    slots=True,
)
class E2SnapshotContext:
    """
    Explicit execution context required to construct E2.

    evaluator:
        Directional evaluator entity.

    candidate:
        Directional candidate entity.

    eligibility:
        Already-resolved eligibility result.

        E2 preserves eligibility but does not calculate it.

    snapshot_id:
        Explicit unique identifier for the E2 snapshot.

        The builder deliberately does not invent a snapshot ID.

    opportunity_association:
        Optional D1/D2-style opportunity-to-business association
        context.

    context:
        Runtime matching context that belongs in E2.

    metadata:
        Additional snapshot traceability.
    """

    snapshot_id: str

    evaluator: MatchingEntityRef

    candidate: MatchingEntityRef

    eligibility: EligibilitySnapshot

    opportunity_association: OpportunityAssociationContext | None = None

    context: Mapping[
        str,
        Any,
    ] = field(
        default_factory=dict
    )

    metadata: Mapping[
        str,
        Any,
    ] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        if (
            not isinstance(
                self.snapshot_id,
                str,
            )
            or not self.snapshot_id.strip()
        ):
            raise E2SnapshotContextError(
                "snapshot_id must be a non-empty string."
            )

        if not isinstance(
            self.evaluator,
            MatchingEntityRef,
        ):
            raise E2SnapshotContextError(
                "evaluator must be a MatchingEntityRef."
            )

        if not isinstance(
            self.candidate,
            MatchingEntityRef,
        ):
            raise E2SnapshotContextError(
                "candidate must be a MatchingEntityRef."
            )

        if (
            self.evaluator.entity_id
            == self.candidate.entity_id
        ):
            raise E2SnapshotContextError(
                "evaluator and candidate must represent "
                "different entities."
            )

        if not isinstance(
            self.eligibility,
            EligibilitySnapshot,
        ):
            raise E2SnapshotContextError(
                "eligibility must be an EligibilitySnapshot."
            )

        if (
            self.opportunity_association
            is not None
            and not isinstance(
                self.opportunity_association,
                OpportunityAssociationContext,
            )
        ):
            raise E2SnapshotContextError(
                "opportunity_association must be an "
                "OpportunityAssociationContext or None."
            )

        object.__setattr__(
            self,
            "context",
            MappingProxyType(
                dict(
                    self.context
                )
            ),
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
# E2 Build Result
# ============================================================


@dataclass(
    frozen=True,
    slots=True,
)
class E2SnapshotBuildResult:
    """
    Result of one E2 construction operation.

    snapshot:
        Final MatchingInputSnapshot.

    e1_ready:
        Whether E1 contained no required blocking variables.

        This is preserved for traceability only.

        E2 may still construct a snapshot when e1_ready=False
        because MISSING_APPLICABLE, UNAVAILABLE, and UNRESOLVED
        are legitimate snapshot states that downstream logic may
        need to inspect.

    blocking_input_count:
        Number of required E1 blockers represented in this
        snapshot.
    """

    snapshot: MatchingInputSnapshot

    e1_ready: bool

    blocking_input_count: int

    metadata: Mapping[
        str,
        Any,
    ] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        if not isinstance(
            self.snapshot,
            MatchingInputSnapshot,
        ):
            raise TypeError(
                "snapshot must be a MatchingInputSnapshot."
            )

        if not isinstance(
            self.e1_ready,
            bool,
        ):
            raise TypeError(
                "e1_ready must be bool."
            )

        if (
            not isinstance(
                self.blocking_input_count,
                int,
            )
            or isinstance(
                self.blocking_input_count,
                bool,
            )
            or self.blocking_input_count < 0
        ):
            raise ValueError(
                "blocking_input_count must be a "
                "non-negative integer."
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
# Context / resolution validation
# ============================================================


def _validate_resolution(
    resolution: E1ResolutionResult,
) -> None:
    """
    Validate the E1 object entering the E2 boundary.
    """

    if not isinstance(
        resolution,
        E1ResolutionResult,
    ):
        raise TypeError(
            "resolution must be an E1ResolutionResult."
        )

    if not resolution.resolved_inputs:
        raise E2SnapshotConsistencyError(
            "E1ResolutionResult contains no resolved inputs."
        )


def _validate_context(
    context: E2SnapshotContext,
) -> None:
    """
    Validate explicit E2 context.
    """

    if not isinstance(
        context,
        E2SnapshotContext,
    ):
        raise TypeError(
            "context must be an E2SnapshotContext."
        )


# ============================================================
# Snapshot metadata
# ============================================================


def _build_snapshot_metadata(
    resolution: E1ResolutionResult,
    context: E2SnapshotContext,
) -> dict[
    str,
    Any,
]:
    """
    Construct E2 traceability metadata.

    E1 information is preserved rather than recreated.
    """

    metadata = dict(
        context.metadata
    )

    metadata.update(
        {
            "e1_plan_id":
                resolution.plan_id,

            "e1_plan_version":
                resolution.plan_version,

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

            "e1_ready_for_e2":
                resolution.ready_for_e2,

            "e1_blocking_variable_count":
                len(
                    resolution
                    .blocking_variables
                ),

            "e1_resolution_metadata":
                dict(
                    resolution.metadata
                ),
        }
    )

    return metadata


# ============================================================
# Snapshot construction
# ============================================================


def build_e2_snapshot(
    resolution: E1ResolutionResult,
    *,
    context: E2SnapshotContext,
) -> E2SnapshotBuildResult:
    """
    Construct one MatchingInputSnapshot from one completed
    E1ResolutionResult.

    E2 does not reject an E1 result merely because required
    blockers exist.

    Example:

        TRUST_SCORE = MISSING_APPLICABLE

    is still meaningful E2 state.

    The downstream engine/orchestrator may determine that the
    matching request cannot proceed, but E2's job is to faithfully
    represent the input state rather than erase the failed
    resolution.
    """

    _validate_resolution(
        resolution
    )

    _validate_context(
        context
    )

    resolved_inputs = dict(
        resolution.resolved_inputs
    )

    snapshot_metadata = (
        _build_snapshot_metadata(
            resolution,
            context,
        )
    )

    snapshot = MatchingInputSnapshot(
        snapshot_id=(
            context.snapshot_id
        ),
        evaluator=(
            context.evaluator
        ),
        candidate=(
            context.candidate
        ),
        opportunity_association=(
            context
            .opportunity_association
        ),
        matching_goal=(
            resolution.goal_id
        ),
        eligibility=(
            context.eligibility
        ),
        resolved_inputs=(
            resolved_inputs
        ),
        context=dict(
            context.context
        ),
        metadata=(
            snapshot_metadata
        ),
    )

    return E2SnapshotBuildResult(
        snapshot=snapshot,
        e1_ready=(
            resolution.ready_for_e2
        ),
        blocking_input_count=(
            len(
                resolution
                .blocking_variables
            )
        ),
        metadata={
            "snapshot_id":
                context.snapshot_id,

            "request_id":
                resolution.request_id,

            "relationship_id":
                resolution.relationship_id,

            "goal_id":
                resolution.goal_id,
        },
    )


# ============================================================
# E2 Builder
# ============================================================


class E2SnapshotBuilder:
    """
    Deterministic E2 snapshot constructor.

    Input:
        E1ResolutionResult

    Output:
        MatchingInputSnapshot

    No inference or matching mathematics occurs here.
    """

    def build(
        self,
        resolution: E1ResolutionResult,
        *,
        context: E2SnapshotContext,
    ) -> E2SnapshotBuildResult:
        """
        Build one E2 snapshot.
        """

        return build_e2_snapshot(
            resolution,
            context=context,
        )

    def build_snapshot(
        self,
        resolution: E1ResolutionResult,
        *,
        context: E2SnapshotContext,
    ) -> MatchingInputSnapshot:
        """
        Convenience method returning only the domain snapshot.
        """

        return self.build(
            resolution,
            context=context,
        ).snapshot


# ============================================================
# Default builder
# ============================================================


DEFAULT_E2_SNAPSHOT_BUILDER = (
    E2SnapshotBuilder()
)


# ============================================================
# Public exports
# ============================================================


__all__ = [
    "E2SnapshotBuilderError",
    "E2SnapshotContextError",
    "E2SnapshotConsistencyError",
    "E2SnapshotContext",
    "E2SnapshotBuildResult",
    "E2SnapshotBuilder",
    "DEFAULT_E2_SNAPSHOT_BUILDER",
    "build_e2_snapshot",
]