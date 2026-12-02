"""
Path F Live Runtime
===================

Direction
---------
Founder / Entrepreneur -> Investor

Purpose
-------
Execute Path F from real persisted Matching applications and
real Founder / Investor source data.

Business Trust is NOT applicable.

Current live state is cold start:

    C = resolved Founder / Investor Compatibility
    T = N/A
    D = N/A
    maturity = 0.0

Path F is calculated independently from Path E.
"""

from __future__ import annotations

from infrastructure.repositories.matching_application_repository import (
    MatchingApplicationRepository,
)

from infrastructure.repositories.founder_matching_input_repository import (
    FounderMatchingInputRepository,
)

from infrastructure.repositories.investor_source_repository import (
    InvestorSourceRepository,
)

from infrastructure.repositories.reference_data_repository import (
    ReferenceDataRepository,
)

from matching_engine import (
    DEFAULT_MATCHING_ENGINE,
    DirectionalExecutionRequest,
    PreparedDirectionalComponents,
)

from matching_engine.components import (
    AdaptiveEvidenceResult,
    CompatibilityResult,
)

from matching_engine.config import (
    DEFAULT_CONFIGURATION_REGISTRY,
)

from matching_engine.domain import (
    EconomicRole,
    EligibilitySnapshot,
    ExecutionPath,
    MatchingEntityRef,
    MatchingInputSnapshot,
    MatchingJob,
    MatchingObjectType,
)

from matching_engine.inference.compatibility.compatibility import (
    DEFAULT_COMPATIBILITY_CALCULATOR,
)

from matching_engine.integration.compatibility_runtime import (
    build_compatibility_feature_policy,
)

from matching_engine.integration.execution_runtime import (
    DirectionalRuntimeResult,
)

from matching_engine.integration.founder_investor_compatibility_runtime import (
    FounderInvestorCompatibilityRuntime,
)

from matching_engine.integration.founder_reference_resolution import (
    FounderReferenceResolver,
)

from matching_engine.integration.reference_resolution import (
    InvestorReferenceResolver,
)


PATH_F_MATCHING_GOAL = (
    "evaluate_investor_for_founder_capital"
)


# ============================================================
# ENUM RESOLUTION
# ============================================================

def _enum_value(
    enum_type,
    *candidate_values: str,
):
    for candidate in candidate_values:

        try:
            return enum_type(candidate)

        except ValueError:
            continue

    raise RuntimeError(
        f"None of {candidate_values!r} exists in "
        f"{enum_type.__name__}."
    )


def _investor_economic_role(
    active_role_value: str,
) -> EconomicRole:

    if active_role_value == "individual_investor":
        return _enum_value(
            EconomicRole,
            "individual_investor",
        )

    if active_role_value in {
        "professional_institutional_investor",
        "professional_investor",
    }:
        return _enum_value(
            EconomicRole,
            "professional_investor",
            "professional_institutional_investor",
        )

    raise RuntimeError(
        "Path F candidate must be an Investor role."
    )


def _investor_role_label(
    active_role_value: str,
) -> str:

    if active_role_value == "individual_investor":
        return "Individual / Personal Investor"

    if active_role_value in {
        "professional_institutional_investor",
        "professional_investor",
    }:
        return "Professional / Institutional Investor"

    return "Investor"


def _founder_object_type() -> MatchingObjectType:

    return _enum_value(
        MatchingObjectType,
        "founder",
        "founder_entrepreneur",
    )


def _founder_economic_role() -> EconomicRole:

    return _enum_value(
        EconomicRole,
        "founder_entrepreneur",
        "founder",
    )


# ============================================================
# LIVE PATH F
# ============================================================

def execute_live_path_f(
    *,
    evaluator_application_id: int,
    candidate_application_id: int,
    investor_id: int,
) -> DirectionalRuntimeResult:
    """
    Execute one persisted Founder -> Investor Path F match.

    evaluator_application_id:
        Founder FIND_INVESTOR application.

    candidate_application_id:
        Investor FIND_FOUNDER application.

    investor_id:
        Candidate Investor Profile identifier.
    """

    application_repository = (
        MatchingApplicationRepository()
    )

    # ========================================================
    # 1. Load persisted applications
    # ========================================================

    evaluator_application = (
        application_repository.get_by_id(
            evaluator_application_id
        )
    )

    candidate_application = (
        application_repository.get_by_id(
            candidate_application_id
        )
    )

    if evaluator_application is None:
        raise RuntimeError(
            "Path F evaluator application was not found."
        )

    if candidate_application is None:
        raise RuntimeError(
            "Path F candidate application was not found."
        )

    if (
        evaluator_application.status.value
        != "submitted"
    ):
        raise RuntimeError(
            "Path F evaluator application must be submitted."
        )

    if (
        candidate_application.status.value
        != "submitted"
    ):
        raise RuntimeError(
            "Path F candidate application must be submitted."
        )

    # ========================================================
    # 2. Validate persisted direction
    # ========================================================

    if (
        evaluator_application.active_role.value
        != "founder_entrepreneur"
    ):
        raise RuntimeError(
            "Path F evaluator must use the "
            "Founder / Entrepreneur role."
        )

    if (
        evaluator_application.matching_action.value
        != "find_investor"
    ):
        raise RuntimeError(
            "Path F evaluator application must use "
            "FIND_INVESTOR."
        )

    if (
        candidate_application.active_role.value
        not in {
            "individual_investor",
            "professional_institutional_investor",
            "professional_investor",
        }
    ):
        raise RuntimeError(
            "Path F candidate must use an Investor role."
        )

    if (
        candidate_application.matching_action.value
        != "find_founder"
    ):
        raise RuntimeError(
            "Path F Investor candidate application must use "
            "FIND_FOUNDER."
        )

    if (
        candidate_application.investor_profile_id
        != investor_id
    ):
        raise RuntimeError(
            "Path F candidate Investor Profile does not "
            "match investor_id."
        )

    founder_id = (
        evaluator_application.founder_profile_id
    )

    if founder_id is None:
        raise RuntimeError(
            "Path F Founder application contains no "
            "Founder Profile."
        )

    # ========================================================
    # 3. Load persisted source state
    # ========================================================

    founder_input = (
        FounderMatchingInputRepository()
        .get_by_application_id(
            evaluator_application_id
        )
    )

    if founder_input is None:
        raise RuntimeError(
            "Path F Founder Matching input was not found."
        )

    investor_source = (
        InvestorSourceRepository()
        .get_by_investor_id(
            investor_id
        )
    )

    if investor_source is None:
        raise RuntimeError(
            "Path F Investor source state was not found."
        )

    # ========================================================
    # 4. Canonical reference resolution
    # ========================================================

    reference_repository = (
        ReferenceDataRepository()
    )

    founder = (
        FounderReferenceResolver(
            reference_reader=(
                reference_repository
            )
        )
        .resolve(
            founder_id=founder_id,
            matching_input=founder_input,
        )
    )

    investor = (
        InvestorReferenceResolver(
            reference_reader=(
                reference_repository
            )
        )
        .resolve(
            source=investor_source
        )
    )

    # ========================================================
    # 5. Six deterministic relational features
    # ========================================================

    feature_result = (
        FounderInvestorCompatibilityRuntime()
        .calculate(
            founder=founder,
            investor=investor,
        )
    )

    # ========================================================
    # 6. Path F Compatibility
    # ========================================================

    configuration = (
        DEFAULT_CONFIGURATION_REGISTRY.get(
            job=(
                MatchingJob
                .FOUNDER_TO_INVESTOR
            ),
            path=ExecutionPath.F,
        )
    )

    compatibility_policy = (
        build_compatibility_feature_policy(
            configuration=configuration
        )
    )

    compatibility_value = (
        DEFAULT_COMPATIBILITY_CALCULATOR
        .calculate(
            feature_values=(
                feature_result.as_mapping()
            ),
            policy=compatibility_policy,
            metadata={
                "live": True,
                "founder_id": founder_id,
                "investor_id": investor_id,
                "evaluator_application_id": (
                    evaluator_application_id
                ),
                "candidate_application_id": (
                    candidate_application_id
                ),
                "execution_path": "F",
                "matching_job": (
                    MatchingJob
                    .FOUNDER_TO_INVESTOR
                    .value
                ),
            },
        )
    )

    if (
        compatibility_value.state.value
        != "AVAILABLE"
        or compatibility_value.value is None
    ):
        raise RuntimeError(
            "Path F Compatibility is not ready for "
            "directional execution. "
            f"state={compatibility_value.state.value!r}"
        )

    # ========================================================
    # 7. Construct S08 component state
    # ========================================================

    compatibility = CompatibilityResult(
        value=float(
            compatibility_value.value
        ),
        contributions=(),
        metadata={
            "live": True,
            "component": "C",
            "source": (
                "founder_investor_compatibility_runtime"
            ),
            "feature_states": {
                value.variable.value:
                value.state.value
                for value in feature_result.values
            },
        },
    )

    adaptive_evidence = AdaptiveEvidenceResult(
        value=None,
        maturity=0.0,
        observed_value=None,
        behavior_value=None,
        history_value=None,
        predictive_value=None,
        predictive_confidence=0.0,
        predictive_influence=0.0,
        metadata={
            "live": True,
            "component": "D",
            "cold_start": True,
            "relationship": (
                "founder_to_investor"
            ),
        },
    )

    components = PreparedDirectionalComponents(
        compatibility=compatibility,
        business_trust=None,
        adaptive_evidence=adaptive_evidence,
    )

    # ========================================================
    # 8. Construct Path F snapshot
    # ========================================================

    evaluator = MatchingEntityRef(
        entity_id=(
            f"founder-{founder_id}"
        ),
        object_type=(
            _founder_object_type()
        ),
        economic_role=(
            _founder_economic_role()
        ),
        source_profile_id=(
            f"founder-profile-{founder_id}"
        ),
    )

    investor_role = (
        _investor_economic_role(
            candidate_application
            .active_role
            .value
        )
    )

    candidate = MatchingEntityRef(
        entity_id=(
            f"investor-{investor_id}"
        ),
        object_type=(
            MatchingObjectType.INVESTOR
        ),
        economic_role=investor_role,
        source_profile_id=(
            f"investor-profile-{investor_id}"
        ),
    )

    eligibility = EligibilitySnapshot(
        eligible=True,
        reason_codes=[],
        details={
            "live": True,
            "scope": (
                "platform_matching_execution"
            ),
            "evaluator_application_id": (
                evaluator_application_id
            ),
            "candidate_application_id": (
                candidate_application_id
            ),
            "regulatory_eligibility_checked": False,
            "legal_eligibility_checked": False,
        },
        source=None,
    )

    snapshot = MatchingInputSnapshot(
        snapshot_id=(
            f"snapshot-live-founder-"
            f"{founder_id}-investor-{investor_id}"
        ),
        evaluator=evaluator,
        candidate=candidate,
        opportunity_association=None,
        matching_goal=(
            PATH_F_MATCHING_GOAL
        ),
        eligibility=eligibility,
        resolved_inputs={},
        context={
            "live": True,
            "execution_path": "F",
            "evidence_state": (
                "cold_start"
            ),
        },
        metadata={
            "live": True,
            "founder_id": founder_id,
            "investor_id": investor_id,
            "evaluator_application_id": (
                evaluator_application_id
            ),
            "candidate_application_id": (
                candidate_application_id
            ),
        },
    )

    # ========================================================
    # 9. Execute existing Matching Engine
    # ========================================================

    execution_request = (
        DirectionalExecutionRequest(
            snapshot=snapshot,
            components=components,
            evaluator_role_label=(
                "Founder / Entrepreneur"
            ),
            candidate_role_label=(
                _investor_role_label(
                    candidate_application
                    .active_role
                    .value
                )
            ),
            confidence_inputs=None,
            reasons=(),
            metadata={
                "live": True,
                "execution_path": "F",
                "founder_id": founder_id,
                "investor_id": investor_id,
                "evaluator_application_id": (
                    evaluator_application_id
                ),
                "candidate_application_id": (
                    candidate_application_id
                ),
            },
        )
    )

    trace = (
        DEFAULT_MATCHING_ENGINE
        .execute_directional(
            execution_request
        )
    )

    return DirectionalRuntimeResult(
        execution_request=(
            execution_request
        ),
        trace=trace,
    )


__all__ = [
    "execute_live_path_f",
]
