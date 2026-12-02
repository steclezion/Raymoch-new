"""
Path D1 Resolved Runtime
========================

Purpose
-------
Execute the already-defined Investor -> Investment Opportunity
Path D1 through the production integration stack.

Path D1 means:

    - evaluator is an Investor;
    - candidate is an Investment Opportunity matching object;
    - an associated Business exists;
    - Business Trust is applicable;
    - Trust is supplied upstream as CTI;
    - the Matching Engine does NOT calculate CTI.

IMPORTANT
---------
This runtime deliberately does NOT retrieve or interpret the
`investment_opportunities` persistence table.

The current Investment Opportunity persistence/classification
question remains unresolved and is outside this runtime.

This module consumes already-resolved source state only.
"""

from __future__ import annotations

from matching_engine.domain import (
    EligibilitySnapshot,
    MatchingEntityRef,
    MatchingObjectType,
    OpportunityAssociationContext,
)

from matching_engine.inference.contracts import (
    StandardVariable,
)

from matching_engine.integration.source_bundle import (
    StandardizedSourceBundle,
)

from matching_engine.integration.e1_resolver import (
    E1InputResolver,
    E1ResolutionPlan,
)

from matching_engine.integration.e2_snapshot_builder import (
    E2SnapshotContext,
)

from matching_engine.integration.engine_bridge import (
    DEFAULT_ENGINE_BRIDGE,
    TrustRoute,
)

from matching_engine.integration.execution_runtime import (
    DirectionalRuntimeRequest,
    DirectionalRuntimeResult,
    execute_directional_runtime,
)


# ============================================================
# PATH D1 CONTRACT
# ============================================================

PATH_D1_PLAN_ID = "plan-resolved-path-d1"
PATH_D1_PLAN_VERSION = "provisional-1"

# CTI is produced by the separate Trust Engine.
# D1 merely consumes that already-resolved value.
PATH_D1_TRUST_ROUTE = TrustRoute.CTI


# ============================================================
# RUNTIME
# ============================================================

def execute_resolved_path_d1(
    *,
    bundle: StandardizedSourceBundle,
    evaluator: MatchingEntityRef,
    opportunity: MatchingEntityRef,
    associated_business: MatchingEntityRef,
    eligibility: EligibilitySnapshot,
    snapshot_id: str,
    evaluator_role_label: str = "Investor",
    candidate_role_label: str = "Investment Opportunity",
) -> DirectionalRuntimeResult:
    """
    Execute one resolved Path D1 match.

    This entry point begins after source retrieval.

    Expected source semantics:

        evaluator
            Investor

        opportunity
            Investment Opportunity matching object

        associated_business
            Business for which Business Trust is applicable

        bundle
            already-resolved Compatibility / Trust /
            Adaptive Evidence source state

    CTI remains owned and calculated outside the Matching Engine.
    """

    # ========================================================
    # 1. Validate D1 identity contract
    # ========================================================

    if not isinstance(
        bundle,
        StandardizedSourceBundle,
    ):
        raise TypeError(
            "bundle must be a StandardizedSourceBundle."
        )

    if not isinstance(
        evaluator,
        MatchingEntityRef,
    ):
        raise TypeError(
            "evaluator must be a MatchingEntityRef."
        )

    if not isinstance(
        opportunity,
        MatchingEntityRef,
    ):
        raise TypeError(
            "opportunity must be a MatchingEntityRef."
        )

    if not isinstance(
        associated_business,
        MatchingEntityRef,
    ):
        raise TypeError(
            "associated_business must be a MatchingEntityRef."
        )

    if (
        evaluator.object_type
        != MatchingObjectType.INVESTOR
    ):
        raise ValueError(
            "Path D1 evaluator must be an Investor."
        )

    if (
        opportunity.object_type
        != MatchingObjectType.INVESTMENT_OPPORTUNITY
    ):
        raise ValueError(
            "Path D1 candidate must be an "
            "Investment Opportunity."
        )

    if (
        associated_business.object_type
        != MatchingObjectType.BUSINESS
    ):
        raise ValueError(
            "Path D1 associated_business must be a Business."
        )

    if not isinstance(
        eligibility,
        EligibilitySnapshot,
    ):
        raise TypeError(
            "eligibility must be an EligibilitySnapshot."
        )

    if (
        not isinstance(snapshot_id, str)
        or not snapshot_id.strip()
    ):
        raise ValueError(
            "snapshot_id must be a non-empty string."
        )

    # ========================================================
    # 2. D1 E1 plan
    # ========================================================
    #
    # Compatibility and Trust are both applicable.
    #
    # Missing Trust remains MISSING_APPLICABLE.
    # It must never become NOT_APPLICABLE merely because
    # CTI is unavailable.
    # ========================================================

    plan = E1ResolutionPlan(
        plan_id=PATH_D1_PLAN_ID,
        plan_version=PATH_D1_PLAN_VERSION,

        required_variables=(
            StandardVariable.COMPATIBILITY_SCORE,
            StandardVariable.TRUST_SCORE,
        ),

        not_applicable_variables=(),

        goal_id=bundle.goal_id,

        metadata={
            "execution_path": "D1",
            "matching_job": "investor_to_opportunity",
            "trust_applicable": True,
            "resolved_runtime": True,
        },
    )

    # ========================================================
    # 3. Explicit E1 readiness check
    # ========================================================

    e1 = E1InputResolver().resolve(
        bundle,
        plan=plan,
    )

    if e1.blocking_variables:
        raise RuntimeError(
            "Path D1 E1 resolution contains blocking "
            f"variables: {e1.blocking_variables!r}"
        )

    # ========================================================
    # 4. Preserve D1 Opportunity -> Business association
    # ========================================================

    opportunity_association = (
        OpportunityAssociationContext(
            associated_business=(
                associated_business
            ),
            has_applicable_scored_business=True,
            source=None,
        )
    )

    # ========================================================
    # 5. Construct E2 context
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
            "execution_path": "D1",
            "matching_action": (
                "evaluate_investment_opportunity"
            ),
        },

        metadata={
            "resolved_runtime": True,
            "trust_subject": (
                associated_business.entity_id
            ),
        },
    )

    # ========================================================
    # 6. Prepare existing Matching Engine contracts
    # ========================================================

    preparation = (
        DEFAULT_ENGINE_BRIDGE.prepare(
            bundle,
            plan=plan,
            snapshot_context=snapshot_context,
            trust_route=PATH_D1_TRUST_ROUTE,
        )
    )

    # ========================================================
    # 7. Execute existing directional runtime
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
            "execution_path": "D1",
            "associated_business_id": (
                associated_business.entity_id
            ),
        },
    )

    return execute_directional_runtime(
        runtime_request
    )


__all__ = [
    "PATH_D1_PLAN_ID",
    "PATH_D1_PLAN_VERSION",
    "PATH_D1_TRUST_ROUTE",
    "execute_resolved_path_d1",
]