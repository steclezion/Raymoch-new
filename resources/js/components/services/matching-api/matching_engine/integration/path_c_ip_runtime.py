"""
Path C-IP Live Runtime
=====================

Purpose
-------
Provide one production-facing integration entry point for the
Business -> Professional / Institutional Investor Path C-IP flow.

This module introduces no new Matching mathematics.

It composes the existing:

    InferenceRuntime
    EligibilityRuntime
    StandardizedSourceBundle
    E1InputResolver
    E2SnapshotBuilder
    EngineBridge
    DirectionalExecutionRuntime

into one callable live runtime.

Directional contract
--------------------

    Evaluator:
        Business

    Candidate:
        Professional / Institutional Investor

    Matching Job:
        BUSINESS_TO_PROFESSIONAL_INVESTOR

    Execution Path:
        C-IP

    Trust:
        NOT APPLICABLE

    Cold-start scoring:
        Compatibility only
"""

from __future__ import annotations

from datetime import datetime, timezone

from matching_engine.domain import (
    EconomicRole,
    ExecutionPath,
    MatchingEntityRef,
    MatchingJob,
    MatchingObjectType,
)

from matching_engine.inference.contracts import (
    StandardVariable,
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
)

from matching_engine.integration.execution_runtime import (
    DirectionalRuntimeRequest,
    DirectionalRuntimeResult,
    execute_directional_runtime,
)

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


# ============================================================
# PATH C-IP LIVE DEPENDENCIES
# ============================================================

PATH_C_IP_FX_PROVIDER = (
    ExchangeRateAPIProvider()
)

PATH_C_IP_TICKET_CURRENCY_NORMALIZER = (
    TicketCurrencyNormalizer(
        exchange_rate_provider=(
            PATH_C_IP_FX_PROVIDER
        ),
    )
)

PATH_C_IP_COMPATIBILITY_FEATURE_RUNTIME = (
    CompatibilityFeatureRuntime(
        ticket_currency_normalizer=(
            PATH_C_IP_TICKET_CURRENCY_NORMALIZER
        ),
    )
)

PATH_C_IP_PAIR_COMPATIBILITY_RUNTIME = (
    PairCompatibilityRuntime(
        feature_runtime=(
            PATH_C_IP_COMPATIBILITY_FEATURE_RUNTIME
        ),
    )
)

PATH_C_IP_INFERENCE_RUNTIME = (
    InferenceRuntime(
        compatibility_runtime=(
            PATH_C_IP_PAIR_COMPATIBILITY_RUNTIME
        ),
    )
)

PATH_C_IP_PLAN_ID = "plan-live-path-c-ip"

PATH_C_IP_PLAN_VERSION = "provisional-1"


# ============================================================
# LIVE PATH C-IP
# ============================================================

def execute_live_path_c_ip(
    *,
    evaluator_application_id: int,
    candidate_application_id: int,
    investor_id: int,
) -> DirectionalRuntimeResult:
    """
    Execute one live Business -> Professional / Institutional Investor
    Path C-IP match.

    evaluator_application_id:
        Business FIND_INVESTOR application.

    candidate_application_id:
        Individual Investor FIND_BUSINESS application.

    investor_id:
        Candidate Professional / Institutional Investor profile.

    No source persistence is modified.
    """

    # ========================================================
    # 1. Resolve live pair inference
    # ========================================================

    inference = (
        PATH_C_IP_INFERENCE_RUNTIME.resolve_pair(
            evaluator_application_id=(
                evaluator_application_id
            ),
            candidate_application_id=(
                candidate_application_id
            ),
            investor_id=investor_id,
            matching_job=(
                MatchingJob
                .BUSINESS_TO_PROFESSIONAL_INVESTOR
            ),
            execution_path=ExecutionPath.C_IP,
        )
    )

    business_id = inference.company_id

    # ========================================================
    # 2. Resolve platform Matching execution eligibility
    # ========================================================

    eligibility = (
        DEFAULT_ELIGIBILITY_RUNTIME.resolve_path_c_ip(
            evaluator_application_id=(
                evaluator_application_id
            ),
            candidate_application_id=(
                candidate_application_id
            ),
            investor_id=investor_id,
            business_id=business_id,
        )
    )

    # ========================================================
    # 3. Preserve canonical inference identities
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
            f"{evaluator_application_id}-"
            f"investor-{investor_id}"
        ),

        bundle_version="live-inference-v1",

        request_id=request_id,
        relationship_id=relationship_id,
        goal_id=inference.goal_id,

        evaluator_id=f"business-{business_id}",
        candidate_id=f"investor-{investor_id}",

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
            "matching_job": (
                MatchingJob
                .BUSINESS_TO_PROFESSIONAL_INVESTOR
                .value
            ),
            "execution_path": (
                ExecutionPath.C_IP.value
            ),
        },
    )

    # ========================================================
    # 5. Resolve E1
    # ========================================================

    plan = E1ResolutionPlan(
        plan_id=PATH_C_IP_PLAN_ID,
        plan_version=PATH_C_IP_PLAN_VERSION,

        required_variables=(
            StandardVariable.COMPATIBILITY_SCORE,
        ),

        not_applicable_variables=(
            StandardVariable.TRUST_SCORE,
        ),

        goal_id=inference.goal_id,

        metadata={
            "execution_path": (
                ExecutionPath.C_IP.value
            ),
            "matching_job": (
                MatchingJob
                .BUSINESS_TO_PROFESSIONAL_INVESTOR
                .value
            ),
            "live": True,
        },
    )

    e1 = E1InputResolver().resolve(
        bundle,
        plan=plan,
    )

    if e1.blocking_variables:
        raise RuntimeError(
            "Path C-IP E1 resolution contains blocking "
            f"variables: {e1.blocking_variables!r}"
        )

    # ========================================================
    # 6. Construct E2 context
    # ========================================================

    evaluator = MatchingEntityRef(
        entity_id=f"business-{business_id}",
        object_type=MatchingObjectType.BUSINESS,
        economic_role=EconomicRole.BUSINESS,
    )

    candidate = MatchingEntityRef(
        entity_id=f"investor-{investor_id}",
        object_type=MatchingObjectType.INVESTOR,
        economic_role=(
            EconomicRole.PROFESSIONAL_INVESTOR
        ),
    )

    snapshot_context = E2SnapshotContext(
        snapshot_id=(
            f"snapshot-live-business-"
            f"{business_id}-investor-{investor_id}"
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
            "matching_action": "find_investor",
            "execution_path": (
                ExecutionPath.C_IP.value
            ),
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
    #
    # Trust is deliberately not routed for C-IP.
    #
    # The candidate is an Professional / Institutional Investor.
    # CTI applies to Business candidates, not natural persons.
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

        evaluator_role_label="Business",

        candidate_role_label=(
            "Professional / Institutional Investor"
        ),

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
    "PATH_C_IP_PLAN_ID",
    "PATH_C_IP_PLAN_VERSION",
    "execute_live_path_c_ip",
]
