"""
Path D2 Resolved Runtime
========================

Purpose
-------
Provide the resolved-source integration runtime for:

    Investor -> Investment Opportunity
    Path D2

D2 applies when the Investment Opportunity does NOT have an
applicable scored Business associated with it.

Critical semantic rule:

    Trust N/A != Trust 0

Business Trust is therefore explicitly NOT_APPLICABLE for D2.

This runtime deliberately begins after source retrieval.

It does NOT:
    - read investment_opportunities persistence;
    - decide Investment Opportunity source taxonomy;
    - calculate Compatibility;
    - calculate Trust / CTI / ATS;
    - calculate Adaptive Evidence;
    - calculate Evidence Maturity;
    - modify Matching configuration;
    - modify Matching mathematics.

It composes the already-existing:

    StandardizedSourceBundle
        -> E1InputResolver
        -> E2SnapshotBuilder
        -> EngineBridge
        -> DirectionalExecutionRuntime
        -> Matching Engine
"""

from __future__ import annotations


# ============================================================
# DOMAIN
# ============================================================

from matching_engine.domain import (
    EligibilitySnapshot,
    MatchingEntityRef,
    MatchingObjectType,
    OpportunityAssociationContext,
)


# ============================================================
# STANDARDIZED INFERENCE CONTRACTS
# ============================================================

from matching_engine.inference.contracts import (
    StandardVariable,
)


# ============================================================
# SOURCE BUNDLE
# ============================================================

from matching_engine.integration.source_bundle import (
    StandardizedSourceBundle,
)


# ============================================================
# E1
# ============================================================

from matching_engine.integration.e1_resolver import (
    E1InputResolver,
    E1ResolutionPlan,
)


# ============================================================
# E2
# ============================================================

from matching_engine.integration.e2_snapshot_builder import (
    E2SnapshotContext,
)


# ============================================================
# ENGINE BRIDGE
# ============================================================

from matching_engine.integration.engine_bridge import (
    DEFAULT_ENGINE_BRIDGE,
)


# ============================================================
# DIRECTIONAL EXECUTION RUNTIME
# ============================================================

from matching_engine.integration.execution_runtime import (
    DirectionalRuntimeRequest,
    DirectionalRuntimeResult,
    execute_directional_runtime,
)


# ============================================================
# PATH D2 CONTRACT
# ============================================================

PATH_D2_PLAN_ID = "plan-resolved-path-d2"

PATH_D2_PLAN_VERSION = "provisional-1"


# ============================================================
# RESOLVED D2 RUNTIME
# ============================================================

def execute_resolved_path_d2(
    *,
    bundle: StandardizedSourceBundle,
    evaluator: MatchingEntityRef,
    opportunity: MatchingEntityRef,
    eligibility: EligibilitySnapshot,
    snapshot_id: str,
    evaluator_role_label: str = "Investor",
    candidate_role_label: str = "Investment Opportunity",
) -> DirectionalRuntimeResult:
    """
    Execute one resolved-source Path D2 match.

    Required D2 relationship state:

        evaluator:
            Investor

        candidate:
            Investment Opportunity

        associated Business:
            None

        has_applicable_scored_business:
            False

        Business Trust:
            NOT_APPLICABLE

    The supplied StandardizedSourceBundle remains authoritative
    for Compatibility, Adaptive Evidence, Evidence Maturity,
    provenance, and operational source state.
    """

    # ========================================================
    # 1. Validate evaluator identity
    # ========================================================

    if not isinstance(
        evaluator,
        MatchingEntityRef,
    ):
        raise TypeError(
            "evaluator must be a MatchingEntityRef."
        )

    if (
        evaluator.object_type
        != MatchingObjectType.INVESTOR
    ):
        raise ValueError(
            "Path D2 evaluator must have "
            "object_type=INVESTOR."
        )

    # ========================================================
    # 2. Validate candidate identity
    # ========================================================

    if not isinstance(
        opportunity,
        MatchingEntityRef,
    ):
        raise TypeError(
            "opportunity must be a MatchingEntityRef."
        )

    if (
        opportunity.object_type
        != MatchingObjectType.INVESTMENT_OPPORTUNITY
    ):
        raise ValueError(
            "Path D2 candidate must have "
            "object_type=INVESTMENT_OPPORTUNITY."
        )

    # ========================================================
    # 3. Construct D2 E1 plan
    # ========================================================
    #
    # Compatibility is required.
    #
    # Trust is genuinely NOT_APPLICABLE because D2 has no
    # applicable scored Business.
    #
    # Adaptive Evidence is not declared NOT_APPLICABLE here.
    # Its actual operational state comes from the source bundle.
    # At cold start that may legitimately be UNAVAILABLE while
    # the bridge still constructs:
    #
    #     AdaptiveEvidenceResult(
    #         value=None,
    #         maturity=0.0,
    #     )
    #
    # ========================================================

    plan = E1ResolutionPlan(
        plan_id=PATH_D2_PLAN_ID,
        plan_version=PATH_D2_PLAN_VERSION,

        required_variables=(
            StandardVariable.COMPATIBILITY_SCORE,
        ),

        not_applicable_variables=(
            StandardVariable.TRUST_SCORE,
        ),

        goal_id=bundle.goal_id,

        metadata={
            "execution_path": "D2",
            "matching_job": (
                "investor_to_opportunity"
            ),
            "trust_applicable": False,
            "resolved_runtime": True,
        },
    )

    # ========================================================
    # 4. Explicit E1 readiness check
    # ========================================================

    e1 = E1InputResolver().resolve(
        bundle,
        plan=plan,
    )

    if e1.blocking_variables:
        raise RuntimeError(
            "Path D2 E1 resolution contains blocking "
            f"variables: {e1.blocking_variables!r}"
        )

    # ========================================================
    # 5. Construct authoritative D2 opportunity association
    # ========================================================

    opportunity_association = (
        OpportunityAssociationContext(
            associated_business=None,
            has_applicable_scored_business=False,
            source=None,
        )
    )

    # ========================================================
    # 6. Construct E2 context
    # ========================================================

    snapshot_context = E2SnapshotContext(
        snapshot_id=snapshot_id,

        evaluator=evaluator,
        candidate=opportunity,

        eligibility=eligibility,

        opportunity_association=(
            opportunity_association
        ),

        context={
            "execution_path": "D2",
            "opportunity_case": (
                "no_applicable_scored_business"
            ),
        },

        metadata={
            "resolved_runtime": True,
            "trust_applicable": False,
        },
    )

    # ========================================================
    # 7. Bridge standardized state into engine contracts
    # ========================================================
    #
    # trust_route=None is intentional.
    #
    # E1 has already classified TRUST_SCORE as
    # NOT_APPLICABLE for this matching relationship.
    # Therefore no CTI / ATS TrustRoute belongs to D2.
    # ========================================================

    preparation = (
        DEFAULT_ENGINE_BRIDGE.prepare(
            bundle,
            plan=plan,
            snapshot_context=snapshot_context,
            trust_route=None,
        )
    )

    # ========================================================
    # 8. Execute existing directional runtime
    # ========================================================

    runtime_request = DirectionalRuntimeRequest(
        preparation=preparation,

        evaluator_role_label=(
            evaluator_role_label
        ),

        candidate_role_label=(
            candidate_role_label
        ),

        confidence_inputs=None,

        reasons=(),

        metadata={
            "resolved_runtime": True,
            "execution_path": "D2",
            "relationship_id": (
                bundle.relationship_id
            ),
            "source_bundle_id": (
                bundle.bundle_id
            ),
        },
    )

    return execute_directional_runtime(
        runtime_request
    )


__all__ = [
    "PATH_D2_PLAN_ID",
    "PATH_D2_PLAN_VERSION",
    "execute_resolved_path_d2",
]
