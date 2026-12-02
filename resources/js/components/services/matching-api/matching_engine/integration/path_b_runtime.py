"""
Path B Live Runtime
===================

Purpose
-------
Provide one production-facing integration entry point for the
Professional / Institutional Investor -> Business Path B flow.

This module introduces no new Matching logic.

It only composes the already-existing and independently tested:

    InferenceRuntime
    EligibilityRuntime
    StandardizedSourceBundle
    E1InputResolver
    E2SnapshotBuilder
    EngineBridge
    DirectionalExecutionRuntime

into one callable runtime.
"""

from __future__ import annotations

from datetime import datetime, timezone

from matching_engine.domain import (
    EconomicRole,
    MatchingEntityRef,
    MatchingObjectType,
    MatchingJob,
    ExecutionPath,
)

from matching_engine.inference.contracts import (
    StandardVariable,
)

from matching_engine.integration.inference_runtime import (
    resolve_pair_inference,
)

from matching_engine.integration.eligibility_runtime import (
    DEFAULT_ELIGIBILITY_RUNTIME,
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

# FILE:
# matching_engine/integration/path_b_runtime.py

from infrastructure.fx.exchange_rate_api_provider import (
    ExchangeRateAPIProvider,
)

from matching_engine.integration.ticket_currency_normalization import (
    TicketCurrencyNormalizer,
)

from matching_engine.integration.compatibility_runtime import (
    CompatibilityFeatureRuntime,
)

from matching_engine.integration.pair_compatibility_runtime import (
    PairCompatibilityRuntime,
)

from matching_engine.integration.inference_runtime import (
    InferenceRuntime,
)



# FILE:
# matching_engine/integration/path_b_runtime.py
#
# LOCATION:
# Module-level Path B runtime dependencies.

PATH_B_FX_PROVIDER = (
    ExchangeRateAPIProvider()
)

PATH_B_TICKET_CURRENCY_NORMALIZER = (
    TicketCurrencyNormalizer(
        exchange_rate_provider=(
            PATH_B_FX_PROVIDER
        ),
    )
)

PATH_B_COMPATIBILITY_FEATURE_RUNTIME = (
    CompatibilityFeatureRuntime(
        ticket_currency_normalizer=(
            PATH_B_TICKET_CURRENCY_NORMALIZER
        ),
    )
)

PATH_B_PAIR_COMPATIBILITY_RUNTIME = (
    PairCompatibilityRuntime(
        feature_runtime=(
            PATH_B_COMPATIBILITY_FEATURE_RUNTIME
        ),
    )
)

PATH_B_INFERENCE_RUNTIME = (
    InferenceRuntime(
        compatibility_runtime=(
            PATH_B_PAIR_COMPATIBILITY_RUNTIME
        ),
    )
)

PATH_B_PLAN_ID = "plan-live-path-b"
PATH_B_PLAN_VERSION = "provisional-1"


# ============================================================
# PATH A TRUST CONTRACT
# ============================================================
#
# Path B consumes the persisted CTI result produced upstream by
# the Raymoch Trust Engine.
#
# The Matching Engine does NOT:
#     - calculate CTI;
#     - reconstruct CTI from verification evidence;
#     - infer verification from CTI magnitude;
#     - substitute ATS when CTI is unavailable.
#
# For Path B:
#
#     T_B = CTI_B
#
# Trust is therefore explicitly CTI-only.
# ============================================================

PATH_B_TRUST_ROUTE = TrustRoute.CTI

def execute_live_path_b(
    *,
    evaluator_application_id: int,
    candidate_application_id: int,
    investor_id: int,
) -> DirectionalRuntimeResult:
    """
    Execute one live Professional / Institutional Investor -> Business Path B match.

    The evaluator application is the Investor FIND_BUSINESS request.

    The candidate application is the Business SEEK_INVESTMENT
    application.

    No source persistence is modified.
    """

    # ========================================================
    # 1. Resolve live pair inference
    # ========================================================

    # FILE:
    # matching_engine/integration/path_b_runtime.py
    #
    # LOCATION:
    # execute_live_path_b(...)
    # Existing inference-resolution step.

    inference = (
        PATH_B_INFERENCE_RUNTIME.resolve_pair(
            evaluator_application_id=(
                evaluator_application_id
            ),
            candidate_application_id=(
                candidate_application_id
            ),
            investor_id=investor_id,
            matching_job=(
                MatchingJob.PROFESSIONAL_INVESTOR_TO_BUSINESS
            ),
            execution_path=ExecutionPath.B,
        )
    )

    business_id = inference.company_id


        # ========================================================
    # 1A. Enforce Path B upstream Trust contract
    # ========================================================
    #
    # InferenceRuntime must supply an already-persisted CTI
    # Trust value from the upstream Trust Engine boundary.
    #
    # Path B must never silently accept ATS or another trust
    # route as a substitute.
    # ========================================================

    resolved_trust_route = (
        inference.trust.metadata.get(
            "trust_route"
        )
    )

    if (
        resolved_trust_route
        != PATH_B_TRUST_ROUTE.name
    ):
        raise RuntimeError(
            "Path B requires upstream CTI Trust. "
            "Expected trust_route='CTI', "
            f"received {resolved_trust_route!r}."
        )

    # ========================================================
    # 2. Resolve platform Matching execution eligibility
    # ========================================================

    eligibility = (
        DEFAULT_ELIGIBILITY_RUNTIME.resolve_path_b(
            evaluator_application_id=evaluator_application_id,
            candidate_application_id=candidate_application_id,
            investor_id=investor_id,
            business_id=business_id,
        )
    )

    # ========================================================
    # 3. Preserve canonical identities produced by inference
    # ========================================================

    relationship_id = (
        inference.adaptive_evidence.metadata[
            "relationship_id"
        ]
    )

    request_id = (
        inference.adaptive_evidence.metadata[
            "request_id"
        ]
    )

    # ========================================================
    # 4. Assemble StandardizedSourceBundle
    # ========================================================

    bundle = StandardizedSourceBundle(
        bundle_id=(
            f"bundle-live-app-"
            f"{candidate_application_id}-"
            f"investor-{investor_id}"
        ),

        bundle_version="live-inference-v1",

        request_id=request_id,
        relationship_id=relationship_id,
        goal_id=inference.goal_id,

        evaluator_id=f"investor-{investor_id}",
        candidate_id=f"business-{business_id}",

        values=(
            inference.compatibility_value,
            inference.trust,
            inference.adaptive_evidence,
            inference.business_maturity,
            inference.investor_maturity,
        ),

        assembled_at=datetime.now(
            timezone.utc
        ),

        metadata={
            "live": True,
            "evaluator_application_id": (
                evaluator_application_id
            ),
            "candidate_application_id": (
                candidate_application_id
            ),
            "investor_id": investor_id,
            "business_id": business_id,
        },
    )

    # ========================================================
    # 5. Resolve E1
    # ========================================================

    plan = E1ResolutionPlan(
        plan_id=PATH_B_PLAN_ID,
        plan_version=PATH_B_PLAN_VERSION,

        required_variables=(
            StandardVariable.COMPATIBILITY_SCORE,
            StandardVariable.TRUST_SCORE,
        ),

        not_applicable_variables=(),

        goal_id=inference.goal_id,

        metadata={
            "execution_path": "B",
            "matching_job": (
                "professional_investor_to_business"
            ),
            "live": True,
        },
    )

    # EngineBridge will consume this same plan.
    # Resolve here as an explicit readiness check.

    # EngineBridge will consume this same plan.
    # Resolve here as an explicit readiness check.

    # ========================================================
    # TEMP DEBUG — REMOVE AFTER BOUNDARY DIAGNOSIS
    # ========================================================

    print(
        "\n\n"
        "============================================================\n"
        "PATH B DEBUG — BEFORE E1\n"
        "============================================================",
        flush=True,
    )

    print(
        "evaluator_application_id:",
        evaluator_application_id,
        flush=True,
    )

    print(
        "candidate_application_id:",
        candidate_application_id,
        flush=True,
    )

    print(
        "investor_id:",
        investor_id,
        flush=True,
    )

    print(
        "business_id:",
        business_id,
        flush=True,
    )

    print(
        "request_id:",
        request_id,
        flush=True,
    )

    print(
        "relationship_id:",
        relationship_id,
        flush=True,
    )

    print(
        "goal_id:",
        inference.goal_id,
        flush=True,
    )


    print(
        "\n--- COMPATIBILITY SCORE ---",
        flush=True,
    )

    print(
        repr(inference.compatibility_value),
        flush=True,
    )


    print(
        "\n--- SIX COMPATIBILITY FEATURES ---",
        flush=True,
    )

    for feature_name, feature_value in (
        inference.compatibility
        .feature_result
        .as_mapping()
        .items()
    ):
        print(
            feature_name,
            "=>",
            repr(feature_value),
            flush=True,
        )


    print(
        "\n--- TRUST ---",
        flush=True,
    )

    print(
        repr(inference.trust),
        flush=True,
    )


    print(
        "\n--- SOURCE BUNDLE VALUES ---",
        flush=True,
    )

    for value in bundle.values:
        print(
            repr(value),
            flush=True,
        )


    print(
        "\n--- E1 PLAN ---",
        flush=True,
    )

    print(
        repr(plan),
        flush=True,
    )


    e1 = E1InputResolver().resolve(
        bundle,
        plan=plan,
    )


    print(
        "\n--- E1 RESULT ---",
        flush=True,
    )

    print(
        repr(e1),
        flush=True,
    )

    print(
        "blocking_variables:",
        repr(e1.blocking_variables),
        flush=True,
    )

    print(
        "============================================================\n"
        "PATH B DEBUG — END\n"
        "============================================================\n",
        flush=True,
    )


    # ===
    if e1.blocking_variables:
        raise RuntimeError(
            "Path B E1 resolution contains blocking "
            f"variables: {e1.blocking_variables!r}"
        )

    # ========================================================
    # 6. Construct E2 context
    # ========================================================

    evaluator = MatchingEntityRef(
        entity_id=f"investor-{investor_id}",
        object_type=MatchingObjectType.INVESTOR,
        economic_role=(
            EconomicRole.PROFESSIONAL_INVESTOR
        ),
    )

    candidate = MatchingEntityRef(
        entity_id=f"business-{business_id}",
        object_type=MatchingObjectType.BUSINESS,
        economic_role=EconomicRole.BUSINESS,
    )

    snapshot_context = E2SnapshotContext(
        snapshot_id=(
            f"snapshot-live-investor-"
            f"{investor_id}-business-{business_id}"
        ),

        evaluator=evaluator,
        candidate=candidate,

        eligibility=eligibility,

        opportunity_association=None,

        context={
            "evaluator_application_id": (
                evaluator_application_id
            ),
            "candidate_application_id": (
                candidate_application_id
            ),
            "matching_action": "find_business",
            "execution_path": "B",
        },

        metadata={
            "live": True,
            "eligibility_policy_version": (
                eligibility.details.get(
                    "policy_version"
                )
            ),
        },
    )

    # ========================================================
    # 7. Prepare existing Matching Engine contracts
    # ========================================================

    preparation = (
        DEFAULT_ENGINE_BRIDGE.prepare(
            bundle,
            plan=plan,
            snapshot_context=snapshot_context,
            trust_route=PATH_B_TRUST_ROUTE,
        )
    )

    # ========================================================
    # 8. Execute existing directional runtime
    # ========================================================

    runtime_request = DirectionalRuntimeRequest(
        preparation=preparation,

        evaluator_role_label=(
            "Professional / Institutional Investor"
        ),

        candidate_role_label="Business",

        confidence_inputs=None,

        reasons=(),

        metadata={
            "live": True,
            "evaluator_application_id": (
                evaluator_application_id
            ),
            "candidate_application_id": (
                candidate_application_id
            ),
            "investor_id": investor_id,
            "business_id": business_id,
            "relationship_id": relationship_id,
        },
    )

    return execute_directional_runtime(
        runtime_request
    )


__all__ = [
    "PATH_B_PLAN_ID",
    "PATH_B_PLAN_VERSION",
    "PATH_B_TRUST_ROUTE",
    "execute_live_path_b",
]