"""
Raymoch Matching Engine
Integration Engine Bridge

This module provides the integration seam between standardized
source/inference outputs and the existing Matching Engine runtime.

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

    StandardizedSourceBundle
            |
            +-----------------------------+
            |                             |
            v                             v
    E1ResolutionResult          Standardized values
            |                             |
            +-------------+---------------+
                          |
                          v
              PreparedDirectionalComponents
                          |
                          v
                    Matching Engine


Responsibilities
----------------

The Engine Bridge coordinates already-defined integration stages.

It:

    - invokes E1 input resolution;
    - invokes E2 snapshot construction;
    - packages already-calculated Compatibility;
    - packages already-calculated Trust;
    - constructs relationship evidence maturity;
    - packages already-calculated Adaptive Evidence;
    - returns the prepared Matching Engine boundary.

It does NOT:

    - query the database;
    - calculate Compatibility;
    - calculate Trust / CTI / ATS;
    - calculate Historical Evidence;
    - calculate Prediction;
    - calculate Adaptive Evidence;
    - determine account eligibility;
    - determine Matching paths;
    - invent source values;
    - convert missing values to zero;
    - determine final Match Score;
    - replace E1;
    - replace E2.

Core principle:

    Integration != Inference != Matching
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Any

from matching_engine.components.adaptive_evidence import (
    AdaptiveEvidenceResult,
)
from matching_engine.components.compatibility import (
    CompatibilityResult,
)
from matching_engine.components.trust import (
    BusinessTrustResult,
)
from matching_engine.domain.enums import (
    InputState,
    TrustRoute,
)
from matching_engine.domain.snapshot import (
    MatchingInputSnapshot,
    SourceReference,
)
from matching_engine.inference.contracts import (
    StandardizedValue,
    StandardValueState,
    StandardVariable,
)
from matching_engine.integration.e1_resolver import (
    DEFAULT_E1_INPUT_RESOLVER,
    E1InputResolver,
    E1ResolutionPlan,
    E1ResolutionResult,
)
from matching_engine.integration.e2_snapshot_builder import (
    DEFAULT_E2_SNAPSHOT_BUILDER,
    E2SnapshotBuilder,
    E2SnapshotBuildResult,
    E2SnapshotContext,
)
from matching_engine.integration.source_bundle import (
    StandardizedSourceBundle,
)
from matching_engine.orchestrator import (
    PreparedDirectionalComponents,
)


# ============================================================
# Exceptions
# ============================================================


class EngineBridgeError(ValueError):
    """
    Base exception for Engine Bridge integration.
    """


class EngineBridgeStateError(
    EngineBridgeError
):
    """
    Raised when a resolved or standardized state cannot
    legitimately be converted into a Matching Engine component.
    """


class EngineBridgeConsistencyError(
    EngineBridgeError
):
    """
    Raised when objects crossing the integration boundary refer
    to different bundles, requests, relationships, or goals.
    """


# ============================================================
# Bridge result
# ============================================================


@dataclass(
    frozen=True,
    slots=True,
)
class EngineBridgePreparationResult:
    """
    Complete result of one Engine Bridge preparation.

    e1_resolution:
        Matching-relative input resolution produced by E1.

    e2_result:
        Snapshot construction result produced by E2.

    components:
        Existing PreparedDirectionalComponents boundary used by
        the Matching Engine.

    The bridge does not execute scoring here.
    """

    e1_resolution: E1ResolutionResult

    e2_result: E2SnapshotBuildResult

    components: PreparedDirectionalComponents

    def __post_init__(self) -> None:
        if not isinstance(
            self.e1_resolution,
            E1ResolutionResult,
        ):
            raise TypeError(
                "e1_resolution must be an E1ResolutionResult."
            )

        if not isinstance(
            self.e2_result,
            E2SnapshotBuildResult,
        ):
            raise TypeError(
                "e2_result must be an E2SnapshotBuildResult."
            )

        if not isinstance(
            self.components,
            PreparedDirectionalComponents,
        ):
            raise TypeError(
                "components must be "
                "PreparedDirectionalComponents."
            )

    @property
    def snapshot(
        self,
    ) -> MatchingInputSnapshot:
        """
        Convenience access to the final E2 snapshot.
        """

        return self.e2_result.snapshot


# ============================================================
# Cross-boundary consistency
# ============================================================


def _validate_bundle_resolution_consistency(
    bundle: StandardizedSourceBundle,
    resolution: E1ResolutionResult,
) -> None:
    """
    Ensure that an E1 resolution belongs to the supplied source
    bundle.

    Component construction must never combine values from one
    relationship with resolution policy from another.
    """

    if not isinstance(
        bundle,
        StandardizedSourceBundle,
    ):
        raise TypeError(
            "bundle must be a StandardizedSourceBundle."
        )

    if not isinstance(
        resolution,
        E1ResolutionResult,
    ):
        raise TypeError(
            "resolution must be an E1ResolutionResult."
        )

    checks = (
        (
            "bundle_id",
            bundle.bundle_id,
            resolution.bundle_id,
        ),
        (
            "bundle_version",
            bundle.bundle_version,
            resolution.bundle_version,
        ),
        (
            "request_id",
            bundle.request_id,
            resolution.request_id,
        ),
        (
            "relationship_id",
            bundle.relationship_id,
            resolution.relationship_id,
        ),
        (
            "goal_id",
            bundle.goal_id,
            resolution.goal_id,
        ),
    )

    for (
        label,
        bundle_value,
        resolution_value,
    ) in checks:
        if (
            bundle_value
            != resolution_value
        ):
            raise EngineBridgeConsistencyError(
                f"{label} mismatch between "
                "StandardizedSourceBundle and "
                "E1ResolutionResult. "
                f"bundle={bundle_value!r}, "
                f"resolution={resolution_value!r}."
            )


# ============================================================
# Source provenance
# ============================================================


def standardized_value_to_source_reference(
    value: StandardizedValue,
) -> SourceReference:
    """
    Convert standardized provenance to the Matching Engine
    SourceReference contract.

    No provenance values are invented.
    """

    if not isinstance(
        value,
        StandardizedValue,
    ):
        raise TypeError(
            "value must be a StandardizedValue."
        )

    source_record_id = None

    if value.metadata:
        raw_record_id = (
            value.metadata.get(
                "source_record_id"
            )
        )

        if raw_record_id is not None:
            source_record_id = str(
                raw_record_id
            )

    return SourceReference(
        source_system=(
            value.producer
        ),
        source_field=(
            value.variable.value
        ),
        source_record_id=(
            source_record_id
        ),
        source_version=(
            value.source_version
        ),
        as_of=(
            value.calculated_at
        ),
    )


# ============================================================
# Numerical validation
# ============================================================


def _require_available_numeric(
    standardized: StandardizedValue,
    *,
    variable: StandardVariable,
) -> float:
    """
    Resolve one AVAILABLE standardized numerical value.

    Explicit non-AVAILABLE states are never converted to zero.
    """

    if not isinstance(
        standardized,
        StandardizedValue,
    ):
        raise TypeError(
            "standardized must be a StandardizedValue."
        )

    if (
        standardized.variable
        is not variable
    ):
        raise EngineBridgeConsistencyError(
            "Unexpected standardized variable. "
            f"Expected {variable.value!r}, "
            f"received "
            f"{standardized.variable.value!r}."
        )

    if (
        standardized.state
        is not StandardValueState.AVAILABLE
    ):
        raise EngineBridgeStateError(
            f"{variable.value} is not AVAILABLE; "
            f"state={standardized.state.value!r}."
        )

    raw_value = (
        standardized.value
    )

    if isinstance(
        raw_value,
        bool,
    ):
        raise EngineBridgeStateError(
            f"{variable.value} must be numerical, "
            "not bool."
        )

    try:
        numeric = float(
            raw_value
        )

    except (
        TypeError,
        ValueError,
    ) as exc:
        raise EngineBridgeStateError(
            f"{variable.value} must contain "
            "a numerical value."
        ) from exc

    if not isfinite(
        numeric
    ):
        raise EngineBridgeStateError(
            f"{variable.value} must be finite."
        )

    return numeric


# ============================================================
# E1-aware standardized lookup
# ============================================================


def _resolved_available_standardized(
    bundle: StandardizedSourceBundle,
    resolution: E1ResolutionResult,
    *,
    variable: StandardVariable,
) -> StandardizedValue | None:
    """
    Return the standardized source value only when E1 says the
    variable is AVAILABLE for the active matching job.

    This is critical.

    Example:

        source TRUST_SCORE = AVAILABLE 88
        E1 TRUST_SCORE     = NOT_APPLICABLE

    Result:

        None

    The bridge must respect E1 matching-relative applicability and
    must not package Trust merely because the source system has it.
    """

    _validate_bundle_resolution_consistency(
        bundle,
        resolution,
    )

    resolved = resolution.get(
        variable
    )

    if resolved is None:
        return None

    if (
        resolved.state
        is not InputState.AVAILABLE
    ):
        return None

    standardized = bundle.get(
        variable
    )

    if standardized is None:
        raise EngineBridgeConsistencyError(
            f"E1 resolved {variable.value!r} as AVAILABLE "
            "but the StandardizedSourceBundle does not "
            "contain that variable."
        )

    if (
        standardized.state
        is not StandardValueState.AVAILABLE
    ):
        raise EngineBridgeConsistencyError(
            f"E1 resolved {variable.value!r} as AVAILABLE "
            "but the source state is "
            f"{standardized.state.value!r}."
        )

    return standardized


# ============================================================
# Component metadata
# ============================================================


def _component_metadata(
    bundle: StandardizedSourceBundle,
    resolution: E1ResolutionResult,
    standardized: StandardizedValue,
) -> dict[str, Any]:
    """
    Common source and E1 traceability metadata carried into
    Matching Engine component results.
    """

    resolved = resolution.get(
        standardized.variable
    )

    resolved_state = None

    if resolved is not None:
        resolved_state = (
            resolved.state.value
        )

    return {
        "source_bundle_id":
            bundle.bundle_id,

        "source_bundle_version":
            bundle.bundle_version,

        "request_id":
            bundle.request_id,

        "relationship_id":
            bundle.relationship_id,

        "goal_id":
            bundle.goal_id,

        "e1_plan_id":
            resolution.plan_id,

        "e1_plan_version":
            resolution.plan_version,

        "variable":
            standardized.variable.value,

        "source_state":
            standardized.state.value,

        "matching_input_state":
            resolved_state,

        "producer":
            standardized.producer,

        "method_version":
            standardized.method_version,

        "policy_version":
            standardized.policy_version,

        "source_version":
            standardized.source_version,

        "calculated_at":
            standardized.calculated_at,

        "source_metadata":
            dict(
                standardized.metadata
            ),
    }


# ============================================================
# Compatibility component
# ============================================================


def build_compatibility_component(
    bundle: StandardizedSourceBundle,
    *,
    resolution: E1ResolutionResult,
) -> CompatibilityResult | None:
    """
    Package already-calculated relationship Compatibility C.

    Compatibility is not recalculated here.

    E1 applicability is authoritative for the active Matching Job.
    """

    standardized = (
        _resolved_available_standardized(
            bundle,
            resolution,
            variable=(
                StandardVariable
                .COMPATIBILITY_SCORE
            ),
        )
    )

    if standardized is None:
        return None

    compatibility = (
        _require_available_numeric(
            standardized,
            variable=(
                StandardVariable
                .COMPATIBILITY_SCORE
            ),
        )
    )

    return CompatibilityResult(
        value=compatibility,
        contributions=(),
        metadata=(
            _component_metadata(
                bundle,
                resolution,
                standardized,
            )
        ),
    )


# ============================================================
# Trust component
# ============================================================


def build_trust_component(
    bundle: StandardizedSourceBundle,
    *,
    resolution: E1ResolutionResult,
    trust_route: TrustRoute | None,
) -> BusinessTrustResult | None:
    """
    Package already-calculated Business Trust T.

    The Trust Engine owns T.

    E1 determines whether Trust applies to the active matching
    configuration.

    TrustRoute must be explicit whenever an AVAILABLE Trust value
    is actually used.

    The bridge never infers CTI vs ATS from the numerical score.
    """

    standardized = (
        _resolved_available_standardized(
            bundle,
            resolution,
            variable=(
                StandardVariable.TRUST_SCORE
            ),
        )
    )

    if standardized is None:
        return None

    if trust_route is None:
        raise EngineBridgeStateError(
            "AVAILABLE and applicable trust_score requires "
            "an explicit TrustRoute."
        )

    if not isinstance(
        trust_route,
        TrustRoute,
    ):
        raise TypeError(
            "trust_route must be a TrustRoute."
        )

    trust = (
        _require_available_numeric(
            standardized,
            variable=(
                StandardVariable.TRUST_SCORE
            ),
        )
    )

    return BusinessTrustResult(
        value=trust,
        route=trust_route,
        source=(
            standardized_value_to_source_reference(
                standardized
            )
        ),
        metadata=(
            _component_metadata(
                bundle,
                resolution,
                standardized,
            )
        ),
    )


# ============================================================
# Relationship evidence maturity
# ============================================================


def calculate_relationship_maturity(
    business_maturity: float,
    investor_maturity: float,
) -> tuple[
    float,
    float,
]:
    """
    Construct relationship evidence maturity.

    Finalized provisional baseline:

                    2 M_B M_I
        M_R = -------------------
                  M_B + M_I

    when:

        M_B + M_I > 0

    and:

        M_R = 0

    when both profile maturity values are zero.

    Matching weighting maturity:

        m_R = M_R / 100

    Returns:

        (M_R, m_R)
    """

    for (
        name,
        value,
    ) in (
        (
            "business_maturity",
            business_maturity,
        ),
        (
            "investor_maturity",
            investor_maturity,
        ),
    ):
        if (
            not isinstance(
                value,
                (int, float),
            )
            or isinstance(
                value,
                bool,
            )
        ):
            raise TypeError(
                f"{name} must be numerical."
            )

        numeric = float(
            value
        )

        if not isfinite(
            numeric
        ):
            raise EngineBridgeStateError(
                f"{name} must be finite."
            )

        if not (
            0.0
            <= numeric
            <= 100.0
        ):
            raise EngineBridgeStateError(
                f"{name} must lie within [0, 100]."
            )

    business = float(
        business_maturity
    )

    investor = float(
        investor_maturity
    )

    denominator = (
        business
        + investor
    )

    if denominator == 0.0:
        relationship = 0.0

    else:
        relationship = (
            2.0
            * business
            * investor
            / denominator
        )

    normalized = (
        relationship
        / 100.0
    )

    return (
        relationship,
        normalized,
    )


def resolve_relationship_maturity(
    bundle: StandardizedSourceBundle,
    *,
    resolution: E1ResolutionResult,
) -> tuple[
    float,
    float,
]:
    """
    Resolve profile-level maturity inputs according to E1 and
    construct relationship maturity M_R / m_R.

    Architecture:

        source/inference systems
            -> M_B
            -> M_I

        Matching boundary
            -> M_R
            -> m_R

    The bridge deliberately does not consume a precomputed
    NORMALIZED_RELATIONSHIP_MATURITY as the authoritative Match
    weighting maturity.
    """

    business = (
        _resolved_available_standardized(
            bundle,
            resolution,
            variable=(
                StandardVariable
                .BUSINESS_EVIDENCE_MATURITY
            ),
        )
    )

    investor = (
        _resolved_available_standardized(
            bundle,
            resolution,
            variable=(
                StandardVariable
                .INVESTOR_EVIDENCE_MATURITY
            ),
        )
    )

    if business is None:
        raise EngineBridgeStateError(
            "business_evidence_maturity must be AVAILABLE "
            "and applicable before relationship maturity "
            "can be constructed."
        )

    if investor is None:
        raise EngineBridgeStateError(
            "investor_evidence_maturity must be AVAILABLE "
            "and applicable before relationship maturity "
            "can be constructed."
        )

    business_value = (
        _require_available_numeric(
            business,
            variable=(
                StandardVariable
                .BUSINESS_EVIDENCE_MATURITY
            ),
        )
    )

    investor_value = (
        _require_available_numeric(
            investor,
            variable=(
                StandardVariable
                .INVESTOR_EVIDENCE_MATURITY
            ),
        )
    )

    return calculate_relationship_maturity(
        business_value,
        investor_value,
    )


# ============================================================
# Adaptive Evidence component
# ============================================================


def build_adaptive_evidence_component(
    bundle: StandardizedSourceBundle,
    *,
    resolution: E1ResolutionResult,
) -> AdaptiveEvidenceResult | None:
    """
    Package relationship Adaptive Evidence D_R and construct
    relationship maturity m_R independently.

    D_R:
        produced upstream by the adaptive inference system.

    M_R / m_R:
        constructed at the Matching boundary from M_B and M_I.

    Important:

        D_R unavailable != maturity zero.

    E1 remains authoritative for matching-relative applicability.
    """

    _validate_bundle_resolution_consistency(
        bundle,
        resolution,
    )

    resolved = resolution.get(
        StandardVariable
        .ADAPTIVE_EVIDENCE_SCORE
    )

    if resolved is None:
        return None

    # --------------------------------------------------------
    # NOT_APPLICABLE
    #
    # Adaptive Evidence does not participate in this matching
    # configuration.
    # --------------------------------------------------------

    if (
        resolved.state
        is InputState.NOT_APPLICABLE
    ):
        return None

    # --------------------------------------------------------
    # MISSING_APPLICABLE
    #
    # E1 expected D but no source/inference value exists.
    # Do not fabricate an AdaptiveEvidenceResult.
    # --------------------------------------------------------

    if (
        resolved.state
        is InputState.MISSING_APPLICABLE
    ):
        return None

    standardized = bundle.get(
        StandardVariable
        .ADAPTIVE_EVIDENCE_SCORE
    )

    if standardized is None:
        raise EngineBridgeConsistencyError(
            "Adaptive Evidence has an explicit E1 state but "
            "ADAPTIVE_EVIDENCE_SCORE is absent from the "
            "StandardizedSourceBundle."
        )

    (
        relationship_maturity,
        normalized_maturity,
    ) = resolve_relationship_maturity(
        bundle,
        resolution=resolution,
    )

    adaptive_value: float | None

    if (
        resolved.state
        is InputState.AVAILABLE
    ):
        if (
            standardized.state
            is not StandardValueState.AVAILABLE
        ):
            raise EngineBridgeConsistencyError(
                "E1 resolved adaptive_evidence_score as "
                "AVAILABLE but the standardized source "
                "state is not AVAILABLE."
            )

        adaptive_value = (
            _require_available_numeric(
                standardized,
                variable=(
                    StandardVariable
                    .ADAPTIVE_EVIDENCE_SCORE
                ),
            )
        )

    elif (
        resolved.state
        in {
            InputState.UNAVAILABLE,
            InputState.UNRESOLVED,
        }
    ):
        adaptive_value = None

    else:
        raise EngineBridgeStateError(
            "Unsupported E1 state for "
            "adaptive_evidence_score: "
            f"{resolved.state.value!r}."
        )

    metadata = (
        _component_metadata(
            bundle,
            resolution,
            standardized,
        )
    )

    metadata.update(
        {
            "relationship_evidence_maturity":
                relationship_maturity,

            "normalized_relationship_maturity":
                normalized_maturity,
        }
    )

    return AdaptiveEvidenceResult(
        value=adaptive_value,
        maturity=normalized_maturity,
        metadata=metadata,
    )


# ============================================================
# Prepared S08 boundary
# ============================================================


def build_prepared_directional_components(
    bundle: StandardizedSourceBundle,
    *,
    resolution: E1ResolutionResult,
    trust_route: TrustRoute | None = None,
) -> PreparedDirectionalComponents:
    """
    Convert source/inference outputs into the existing prepared
    S08 component boundary while respecting E1 applicability.

    E1 determines whether each variable participates in the active
    matching configuration.

    No component is fabricated merely because a source value
    happens to exist.
    """

    _validate_bundle_resolution_consistency(
        bundle,
        resolution,
    )

    return PreparedDirectionalComponents(
        compatibility=(
            build_compatibility_component(
                bundle,
                resolution=resolution,
            )
        ),
        business_trust=(
            build_trust_component(
                bundle,
                resolution=resolution,
                trust_route=trust_route,
            )
        ),
        adaptive_evidence=(
            build_adaptive_evidence_component(
                bundle,
                resolution=resolution,
            )
        ),
    )


# ============================================================
# Engine Bridge
# ============================================================


class EngineBridge:
    """
    Thin coordinator for the tested integration stages.

    Runtime preparation:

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

    Component preparation:

        StandardizedSourceBundle
                +
        E1ResolutionResult
                |
                v
        PreparedDirectionalComponents

    The bridge does not execute scoring mathematics.
    """

    def __init__(
        self,
        *,
        e1_resolver: E1InputResolver
        | None = None,
        e2_builder: E2SnapshotBuilder
        | None = None,
    ) -> None:
        self._e1_resolver = (
            e1_resolver
            if e1_resolver is not None
            else DEFAULT_E1_INPUT_RESOLVER
        )

        self._e2_builder = (
            e2_builder
            if e2_builder is not None
            else DEFAULT_E2_SNAPSHOT_BUILDER
        )

    def resolve_inputs(
        self,
        bundle: StandardizedSourceBundle,
        *,
        plan: E1ResolutionPlan,
    ) -> E1ResolutionResult:
        """
        Execute the real E1 resolution layer.
        """

        return self._e1_resolver.resolve(
            bundle,
            plan=plan,
        )

    def build_snapshot(
        self,
        resolution: E1ResolutionResult,
        *,
        context: E2SnapshotContext,
    ) -> E2SnapshotBuildResult:
        """
        Execute the real E2 snapshot layer.
        """

        return self._e2_builder.build(
            resolution,
            context=context,
        )

    def build_components(
        self,
        bundle: StandardizedSourceBundle,
        *,
        resolution: E1ResolutionResult,
        trust_route: TrustRoute | None = None,
    ) -> PreparedDirectionalComponents:
        """
        Construct the prepared S08 component boundary.
        """

        return (
            build_prepared_directional_components(
                bundle,
                resolution=resolution,
                trust_route=trust_route,
            )
        )

    def prepare(
        self,
        bundle: StandardizedSourceBundle,
        *,
        plan: E1ResolutionPlan,
        snapshot_context: E2SnapshotContext,
        trust_route: TrustRoute | None = None,
    ) -> EngineBridgePreparationResult:
        """
        Execute the complete integration preparation chain:

            SourceBundle
                ->
            E1ResolutionResult
                ->
            E2SnapshotBuildResult
                ->
            PreparedDirectionalComponents

        No final Match Score is calculated here.
        """

        if not isinstance(
            bundle,
            StandardizedSourceBundle,
        ):
            raise TypeError(
                "bundle must be a StandardizedSourceBundle."
            )

        if not isinstance(
            plan,
            E1ResolutionPlan,
        ):
            raise TypeError(
                "plan must be an E1ResolutionPlan."
            )

        if not isinstance(
            snapshot_context,
            E2SnapshotContext,
        ):
            raise TypeError(
                "snapshot_context must be "
                "an E2SnapshotContext."
            )

        # ----------------------------------------------------
        # E1
        # ----------------------------------------------------

        resolution = self.resolve_inputs(
            bundle,
            plan=plan,
        )

        # ----------------------------------------------------
        # E2
        # ----------------------------------------------------

        e2_result = self.build_snapshot(
            resolution,
            context=snapshot_context,
        )

        # ----------------------------------------------------
        # Prepared S08 component boundary
        # ----------------------------------------------------

        components = self.build_components(
            bundle,
            resolution=resolution,
            trust_route=trust_route,
        )

        return EngineBridgePreparationResult(
            e1_resolution=resolution,
            e2_result=e2_result,
            components=components,
        )


# ============================================================
# Default bridge
# ============================================================


DEFAULT_ENGINE_BRIDGE = (
    EngineBridge()
)


# ============================================================
# Public exports
# ============================================================


__all__ = [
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
]