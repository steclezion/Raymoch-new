"""
Raymoch Matching Engine
=======================

Module:
    matching_engine.integration.inference_runtime

Purpose:
    Assemble already-owned inference outputs for one live
    directional relationship.

Current integration phase:
    - Compatibility is produced by PairCompatibilityRuntime.
    - Trust is retrieved from the upstream Trust Engine persistence
      layer and adapted into the Matching standardized-value contract.

Architectural principle:
    Inference Runtime != Model Definition

This module does not:
    - calculate Compatibility mathematics;
    - calculate CTI or ATS;
    - reinterpret Trust;
    - execute E1 or E2;
    - calculate a Match Score;
    - modify source data.

It coordinates existing components only.
"""

from __future__ import annotations

from dataclasses import dataclass

from matching_engine.domain import (
    MatchingJob,
    ExecutionPath,
)

from infrastructure.repositories.trust_score_repository import (
    CTIScoreRecord,
    TrustScoreRepository,
)

from matching_engine.integration.pair_compatibility_runtime import (
    PairCompatibilityRuntime,
    PairCompatibilityRuntimeResult,
    DEFAULT_PAIR_COMPATIBILITY_RUNTIME,
)

from matching_engine.integration.trust_adapter import (
    build_cti_trust_value,
)



from infrastructure.repositories.historical_source_repository import (
    HistoricalSourceRepository,
    PairHistoricalSourceState,
    DEFAULT_HISTORICAL_SOURCE_REPOSITORY,
)

from infrastructure.repositories.matching_application_repository import (
    MatchingApplicationRepository,
)

from matching_engine.inference.historical.profile_evidence import (
    HistoricalProfileType,
    ProfileEvidenceInputs,
    ProfileHistoricalEvidenceCalculator,
)

from matching_engine.inference.historical.pair_evidence import (
    PairEvidenceInputs,
    PairHistoricalEvidenceCalculator,
)

from matching_engine.inference.historical.relationship_evidence import (
    RelationshipEvidenceInputs,
    RelationshipEvidencePolicy,
    RelationshipHistoricalEvidenceCalculator,
)

from matching_engine.inference.contracts import (
    StandardizedValue,
    StandardVariable,
    StandardValueState,
    unavailable_value,
    not_applicable_value,
    unresolved_value,
)


from matching_engine.inference.adaptive.adaptive_evidence import (
    AdaptiveEvidenceCalculator,
    AdaptiveEvidenceInputs,
    AdaptiveEvidencePolicy,
    AdaptiveEvidenceRecord,
)

from matching_engine.integration.predictive_registry_runtime import (
    PredictiveRegistryRuntime,
    PredictiveRegistryResolutionState,
    DEFAULT_PREDICTIVE_REGISTRY_RUNTIME,
)

from matching_engine.inference.predictive.model_registry import (
    PredictiveModelKind,
)

from matching_engine.integration.goal_resolution_runtime import (
    MatchingGoalResolutionRuntime,
    MatchingGoalResolutionError,
    DEFAULT_MATCHING_GOAL_RESOLUTION_RUNTIME,
)

# ============================================================
# HISTORICAL EVIDENCE POLICY
# ============================================================

HISTORICAL_EVIDENCE_POLICY_VERSION = "history-policy-v1"

ADAPTIVE_EVIDENCE_POLICY_VERSION = "adaptive-policy-v1"

# ============================================================
# EXCEPTIONS
# ============================================================

class InferenceRuntimeError(RuntimeError):
    """
    Base error for live inference assembly.
    """


class InferenceTrustSourceNotFoundError(
    InferenceRuntimeError
):
    """
    Raised when a relationship requires upstream company Trust,
    but no persisted CTI source record can be found.

    Missing Trust is not converted to zero.
    """

class InferenceHistoricalResolutionRequiredError(
    InferenceRuntimeError
):
    """
    Raised when live historical records exist but event-level
    historical / maturity inference has not yet been connected.

    Positive history must not be silently treated as cold start.
    """

# ============================================================
# RESULT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class PairInferenceRuntimeResult:
    """
    Live standardized inference state currently resolved for one
    Business / Investor relationship.

    This object is intentionally upstream of SourceBundle / E1.

    compatibility:
        Full PairCompatibilityRuntime result, preserving the six
        atomic compatibility features and final standardized C.

    trust_record:
        Original persisted CTI source record retrieved from the
        Trust Engine persistence boundary.

    trust:
        Standardized Matching inference value T produced by the
        Trust adapter.

    Future phases may add:

        business_historical_evidence
        investor_historical_evidence
        pair_historical_evidence
        relationship_historical_evidence

        business_maturity
        investor_maturity

        prediction
        adaptive_evidence

    without changing the ownership of the existing C or T paths.
    """
   
    evaluator_application_id: int

    candidate_application_id: int

    goal_id: str

    compatibility: PairCompatibilityRuntimeResult

    trust_record: CTIScoreRecord | None

    trust: StandardizedValue

    historical_source_state: PairHistoricalSourceState

    business_historical_evidence: StandardizedValue

    investor_historical_evidence: StandardizedValue

    direct_pair_historical_evidence: StandardizedValue

    relationship_historical_evidence: StandardizedValue

    business_maturity: StandardizedValue

    investor_maturity: StandardizedValue

    prediction_score_100: StandardizedValue

    adaptive_evidence_record: AdaptiveEvidenceRecord

    @property
    def business_maturity_value(
        self,
    ) -> StandardizedValue:
        return self.business_maturity

    @property
    def investor_maturity_value(
        self,
    ) -> StandardizedValue:
        return self.investor_maturity


    @property
    def company_id(self) -> int:
        return self.compatibility.company_id

    @property
    def investor_id(self) -> int:
        return self.compatibility.investor_id
    
    @property
    def application_id(self) -> int:
        """
        Backward-compatible candidate application identifier.
        """
        return self.candidate_application_id

    @property
    def compatibility_value(
        self,
    ) -> StandardizedValue:
        return self.compatibility.compatibility_score
    
    @property
    def adaptive_evidence(
        self,
    ) -> StandardizedValue:
        return self.adaptive_evidence_record.adaptive_evidence


# ============================================================
# RUNTIME
# ============================================================

class InferenceRuntime:
    """
    Coordinate live inference-source resolution for one
    directional relationship.

    Current implemented outputs:

        C   = Compatibility
        T   = upstream Business Trust
        M_B = Business Evidence Maturity
        M_I = Investor Evidence Maturity

    Current maturity integration supports the mathematically
    certain confirmed-cold-start case only.

    If historical source records exist, this runtime refuses to
    fabricate maturity and requires the event-level historical /
    maturity inference pipeline.

    This class deliberately delegates all calculations to their
    existing owning components.
    """

    def __init__(
        self,
        *,
        compatibility_runtime: (
            PairCompatibilityRuntime | None
        ) = None,
        trust_repository: (
            TrustScoreRepository | None
        ) = None,
        historical_source_repository: (
            HistoricalSourceRepository | None
        ) = None,
        application_repository: (
            MatchingApplicationRepository | None
        ) = None,

        profile_historical_evidence_calculator: (
            ProfileHistoricalEvidenceCalculator | None
        ) = None,

        pair_historical_evidence_calculator: (
            PairHistoricalEvidenceCalculator | None
        ) = None,

        relationship_historical_evidence_calculator: (
            RelationshipHistoricalEvidenceCalculator | None
        ) = None,

        adaptive_evidence_calculator: (
            AdaptiveEvidenceCalculator | None
        ) = None,

        predictive_registry_runtime: (
            PredictiveRegistryRuntime | None
        ) = None,

        goal_resolution_runtime: (
            MatchingGoalResolutionRuntime | None
        ) = None,

        ) -> None:

        self._compatibility_runtime = (
            compatibility_runtime
            if compatibility_runtime is not None
            else DEFAULT_PAIR_COMPATIBILITY_RUNTIME
        )

        self._trust_repository = (
            trust_repository
            if trust_repository is not None
            else TrustScoreRepository()
        )

        self._application_repository = (
            application_repository
            if application_repository is not None
            else MatchingApplicationRepository()
        )

        self._goal_resolution_runtime = (
            goal_resolution_runtime
            if goal_resolution_runtime is not None
            else DEFAULT_MATCHING_GOAL_RESOLUTION_RUNTIME
        )

        self._historical_source_repository = (
            historical_source_repository
            if historical_source_repository is not None
            else DEFAULT_HISTORICAL_SOURCE_REPOSITORY
        )

        self._profile_historical_evidence_calculator = (
            profile_historical_evidence_calculator
            if profile_historical_evidence_calculator is not None
            else ProfileHistoricalEvidenceCalculator()
        )

        self._pair_historical_evidence_calculator = (
            pair_historical_evidence_calculator
            if pair_historical_evidence_calculator is not None
            else PairHistoricalEvidenceCalculator()
        )

        self._relationship_historical_evidence_calculator = (
            relationship_historical_evidence_calculator
            if relationship_historical_evidence_calculator is not None
            else RelationshipHistoricalEvidenceCalculator()
        )

        self._adaptive_evidence_calculator = (
            adaptive_evidence_calculator
            if adaptive_evidence_calculator is not None
            else AdaptiveEvidenceCalculator()
        )

        self._predictive_registry_runtime = (
            predictive_registry_runtime
            if predictive_registry_runtime is not None
            else DEFAULT_PREDICTIVE_REGISTRY_RUNTIME
)
    # ========================================================
    # CONFIRMED COLD-START MATURITY
    # ========================================================

    @staticmethod
    def _build_confirmed_cold_start_maturity(
        *,
        variable: StandardVariable,
        profile_type: str,
        profile_id: int,
        history_count: int,
        historical_state: PairHistoricalSourceState,
    ) -> StandardizedValue:
        """
        Construct Evidence Maturity = 0 only when the live
        historical source boundary resolved successfully and
        confirmed that no historical source records exist.

        This is not an empirical maturity calculation.

        No maturity contribution q, saturation scale tau, or
        maturity policy is invented here.

        Once positive historical records exist, the real
        event-level maturity pipeline must resolve them.
        """

        if history_count != 0:
            raise InferenceHistoricalResolutionRequiredError(
                f"{profile_type} profile id={profile_id} has "
                f"{history_count} historical source record(s). "
                "Confirmed cold-start maturity is no longer "
                "applicable. Event-level Historical Evidence "
                "and Evidence Maturity resolution is required."
            )

        return StandardizedValue(
            variable=variable,
            value=0.0,
            state=StandardValueState.AVAILABLE,
            producer=(
                "matching_engine.integration."
                "inference_runtime"
            ),
            method_version=(
                "confirmed-cold-start-maturity-v1"
            ),
            policy_version=None,
            source_version=(
                historical_state.source_version
            ),
            metadata={
                "resolution_mode": (
                    "CONFIRMED_ZERO_HISTORY"
                ),
                "profile_type": profile_type,
                "profile_id": profile_id,
                "history_record_count": history_count,
                "historical_source_version": (
                    historical_state.source_version
                ),
                "maturity_scale_applied": False,
                "maturity_policy_applied": False,
            },
        )

    # ========================================================
    # RESOLVE PAIR
    # ========================================================
    def resolve_pair(
        self,
        *,
        evaluator_application_id: int,
        candidate_application_id: int,
        investor_id: int,
        matching_job: MatchingJob = (
            MatchingJob.INDIVIDUAL_INVESTOR_TO_BUSINESS
        ),
        execution_path: ExecutionPath = (
            ExecutionPath.A
        ),
    ) -> PairInferenceRuntimeResult:
        """
        Resolve the currently integrated inference values for one
        Business / Investor pair.

        Current sequence:

            live persisted Business + Investor sources
                ->
            PairCompatibilityRuntime
                ->
            C

            resolved company_id
                ->
            TrustScoreRepository
                ->
            CTIScoreRecord
                ->
            trust adapter
                ->
            T

            company_id + investor_id
                ->
            HistoricalSourceRepository
                ->
            confirmed source-history state
                ->
            M_B / M_I = 0 when confirmed cold start

        No Match Score is calculated here.
        """

        # ----------------------------------------------------
        # EVALUATOR APPLICATION / DIRECTIONAL GOAL
        # ----------------------------------------------------

        evaluator_application = (
            self._application_repository.get_by_id(
                evaluator_application_id
            )
        )

        if evaluator_application is None:
            raise InferenceApplicationStateError(
                "Evaluator matching application "
                f"id={evaluator_application_id} was not found."
            )
        
        business_to_investor = matching_job in (
            MatchingJob.BUSINESS_TO_INDIVIDUAL_INVESTOR,
            MatchingJob.BUSINESS_TO_PROFESSIONAL_INVESTOR,
        )

        if business_to_investor:

            if (
                evaluator_application.business_profile_id
                is None
            ):
                raise InferenceApplicationStateError(
                    "Business-to-Investor evaluator application "
                    "does not contain a Business profile."
                )

        else:

            if (
                evaluator_application.investor_profile_id
                != investor_id
            ):
                raise InferenceApplicationStateError(
                    "Evaluator application does not belong to "
                    f"investor_id={investor_id}. "
                    "Resolved evaluator investor_profile_id="
                    f"{evaluator_application.investor_profile_id}."
                )

        matching_action = (
            evaluator_application.matching_action
        )

        # ----------------------------------------------------
        # CANONICAL MATCHING GOAL
        # ----------------------------------------------------

        try:

            goal_resolution = (
                self._goal_resolution_runtime.resolve(
                    active_role=(
                        evaluator_application.active_role
                    ),
                    matching_action=matching_action,
                    matching_job=matching_job,
                )
            )

        except MatchingGoalResolutionError as exc:

            raise InferenceApplicationStateError(
                "Evaluator application could not resolve "
                "an approved canonical Matching goal. "
                f"application_id={evaluator_application_id}, "
                f"active_role="
                f"{evaluator_application.active_role.value!r}, "
                f"matching_action="
                f"{matching_action.value!r}."
            ) from exc


        goal_id = (
            goal_resolution.canonical_goal_id
        )
        # ----------------------------------------------------
        # CANDIDATE APPLICATION
        # ----------------------------------------------------

        candidate_application = (
            self._application_repository.get_by_id(
                candidate_application_id
            )
        )

        if candidate_application is None:
            raise InferenceApplicationStateError(
                "Candidate matching application "
                f"id={candidate_application_id} was not found."
            )

        

        if business_to_investor:

            if (
                candidate_application.investor_profile_id
                != investor_id
            ):
                raise InferenceApplicationStateError(
                    "Business-to-Investor candidate application "
                    "does not belong to "
                    f"investor_id={investor_id}. "
                    "Resolved candidate investor_profile_id="
                    f"{candidate_application.investor_profile_id}."
                )

            business_application_id = (
                evaluator_application_id
            )

            business_profile_id = (
                evaluator_application.business_profile_id
            )

        else:

            if (
                candidate_application.business_profile_id
                is None
            ):
                raise InferenceApplicationStateError(
                    "Candidate application does not contain "
                    "a Business profile."
                )

            business_application_id = (
                candidate_application_id
            )

            business_profile_id = (
                candidate_application.business_profile_id
            )

        # ----------------------------------------------------
        # COMPATIBILITY
        # ----------------------------------------------------

        compatibility = (
            self._compatibility_runtime.calculate(
                application_id=business_application_id,
                investor_id=investor_id,
                matching_job=matching_job,
                execution_path=execution_path,
            )
        )

        if (
            business_profile_id
            != compatibility.company_id
        ):
            raise InferenceApplicationStateError(
                "Resolved Business profile does not match "
                "the company resolved by "
                "PairCompatibilityRuntime. "
                f"application business_profile_id="
                f"{business_profile_id}, "
                f"resolved company_id="
                f"{compatibility.company_id}."
            )
        

        # ----------------------------------------------------
        # UPSTREAM TRUST SOURCE
        # ----------------------------------------------------

        if business_to_investor:

            # C-I / C-IP
            # Investor is candidate.
            # CTI is NOT_APPLICABLE.

            trust_record = None

            trust = not_applicable_value(
                variable=(
                    StandardVariable.TRUST_SCORE
                ),
                producer=(
                    "matching_engine.integration."
                    "inference_runtime"
                ),
                method_version=(
                    "directional-trust-applicability-v1"
                ),
                metadata={
                    "resolution_mode": (
                        "INVESTOR_CANDIDATE_"
                        "TRUST_NOT_APPLICABLE"
                    ),
                    "matching_job": matching_job.value,
                    "execution_path": execution_path.value,
                    "company_id": compatibility.company_id,
                    "investor_id": investor_id,
                },
            )

        else:

            # A / B
            # Business is candidate.
            # CTI is required and comes from the Trust Engine.

            trust_record = (
                self._trust_repository.get_latest_cti_score(
                    compatibility.company_id
                )
            )

            if trust_record is None:
                raise InferenceTrustSourceNotFoundError(
                    "No persisted CTI Trust source was found for "
                    f"company_id={compatibility.company_id}. "
                    "Missing Trust must not be represented as zero."
                )

            trust = build_cti_trust_value(
                trust_record
            )
            
            







        # ----------------------------------------------------
        # STANDARDIZED TRUST
        # ----------------------------------------------------

        # trust = build_cti_trust_value(
        #     trust_record
        # )

        # ----------------------------------------------------
        # LIVE HISTORICAL SOURCE STATE
        # ----------------------------------------------------

        historical_source_state = (
            self._historical_source_repository
            .resolve_pair_state(
                company_id=compatibility.company_id,
                investor_id=investor_id,
            )
        )


        # ----------------------------------------------------
        # HISTORICAL EVIDENCE COLD-START GUARD
        # ----------------------------------------------------

        if not historical_source_state.pair_confirmed_cold_start:
            raise InferenceHistoricalResolutionRequiredError(
                "Historical source records exist for this relationship. "
                "Event-level QualifyingEvidenceUnit resolution is required "
                "before Historical Evidence can be calculated."
            )

        # ----------------------------------------------------
        # BUSINESS HISTORICAL EVIDENCE
        # ----------------------------------------------------

        business_historical_evidence = (
            self._profile_historical_evidence_calculator.calculate(
                inputs=ProfileEvidenceInputs(
                    profile_account_id=(
                        f"business-{compatibility.company_id}"
                    ),
                    profile_type=(
                        HistoricalProfileType.BUSINESS
                    ),
                    evidence_units=(),
                    policy_version=(
                        HISTORICAL_EVIDENCE_POLICY_VERSION
                    ),
                ),
                metadata={
                    "resolution_mode": "CONFIRMED_ZERO_HISTORY",
                    "company_id": compatibility.company_id,
                    "historical_source_version": (
                        historical_source_state.source_version
                    ),
                },
            )
        )

        # ----------------------------------------------------
        # INVESTOR HISTORICAL EVIDENCE
        # ----------------------------------------------------

        investor_historical_evidence = (
            self._profile_historical_evidence_calculator.calculate(
                inputs=ProfileEvidenceInputs(
                    profile_account_id=(
                        f"investor-{investor_id}"
                    ),
                    profile_type=(
                        HistoricalProfileType.INVESTOR
                    ),
                    evidence_units=(),
                    policy_version=(
                        HISTORICAL_EVIDENCE_POLICY_VERSION
                    ),
                ),
                metadata={
                    "resolution_mode": "CONFIRMED_ZERO_HISTORY",
                    "investor_id": investor_id,
                    "historical_source_version": (
                        historical_source_state.source_version
                    ),
                },
            )
        )

        # ----------------------------------------------------
        # DIRECT PAIR HISTORICAL EVIDENCE
        # ----------------------------------------------------

        if business_to_investor:

            relationship_id = (
                f"business-{compatibility.company_id}"
                f"->investor-{investor_id}"
                f":{goal_id}"
            )

        else:

            relationship_id = (
                f"investor-{investor_id}"
                f"->business-{compatibility.company_id}"
                f":{goal_id}"
            )

        direct_pair_historical_evidence = (
            self._pair_historical_evidence_calculator.calculate(
                inputs=PairEvidenceInputs(
                    business_account_id=(
                        f"business-{compatibility.company_id}"
                    ),
                    investor_account_id=(
                        f"investor-{investor_id}"
                    ),
                    goal_id=goal_id,
                    evidence_units=(),
                    policy_version=(
                        HISTORICAL_EVIDENCE_POLICY_VERSION
                    ),
                    relationship_id=relationship_id,
                ),
                metadata={
                    "resolution_mode": "CONFIRMED_ZERO_HISTORY",
                    "evaluator_application_id": (
                        evaluator_application_id
                    ),
                    "candidate_application_id": (
                        candidate_application_id
                    ),
                    "historical_source_version": (
                        historical_source_state.source_version
                    ),
                },
            )
        )

        # ----------------------------------------------------
        # RELATIONSHIP HISTORICAL EVIDENCE
        # ----------------------------------------------------

        relationship_historical_evidence = (
            self._relationship_historical_evidence_calculator.calculate(
                inputs=RelationshipEvidenceInputs(
                    relationship_id=relationship_id,
                    goal_id=goal_id,
                    business_evidence=(
                        business_historical_evidence
                    ),
                    investor_evidence=(
                        investor_historical_evidence
                    ),
                    direct_pair_evidence=(
                        direct_pair_historical_evidence
                    ),
                ),
                policy=RelationshipEvidencePolicy(),
                metadata={
                    "resolution_mode": "CONFIRMED_ZERO_HISTORY",
                    "historical_source_version": (
                        historical_source_state.source_version
                    ),
                },
            )
        )


        # ----------------------------------------------------
        # PREDICTIVE MODEL REGISTRY RESOLUTION
        # ----------------------------------------------------

        predictive_registry_resolution = (
            self._predictive_registry_runtime
            .resolve_approved_models(
                goal_id=goal_id,
                model_kind=(
                    PredictiveModelKind.RELATIONSHIP
                ),
            )
        )

        # ----------------------------------------------------
        # PREDICTIVE EVIDENCE SOURCE STATE
        # ----------------------------------------------------

        if (
            predictive_registry_resolution.state
            is PredictiveRegistryResolutionState.UNRESOLVED
        ):
            prediction_score_100 = unresolved_value(
                variable=(
                    StandardVariable.PREDICTION_SCORE_100
                ),
                producer=(
                    "matching_engine.integration."
                    "inference_runtime"
                ),
                method_version=(
                    "predictive-registry-resolution-v1"
                ),
                policy_version=None,
                source_version=None,
                metadata={
                    "resolution_mode": (
                        "PREDICTIVE_REGISTRY_UNRESOLVED"
                    ),
                    "relationship_id": relationship_id,
                    "goal_id": goal_id,
                    "company_id": compatibility.company_id,
                    "investor_id": investor_id,
                },
            )

        elif not predictive_registry_resolution.approved_models:
            prediction_score_100 = unavailable_value(
                variable=(
                    StandardVariable.PREDICTION_SCORE_100
                ),
                producer=(
                    "matching_engine.integration."
                    "inference_runtime"
                ),
                method_version=(
                    "predictive-registry-resolution-v1"
                ),
                policy_version=None,
                source_version=(
                    predictive_registry_resolution
                    .registry.registry_version
                ),
                metadata={
                    "resolution_mode": (
                        "NO_APPROVED_RELATIONSHIP_MODEL"
                    ),
                    "relationship_id": relationship_id,
                    "goal_id": goal_id,
                    "company_id": compatibility.company_id,
                    "investor_id": investor_id,
                    "approved_model_count": 0,
                },
            )

        else:
            prediction_score_100 = unresolved_value(
                variable=(
                    StandardVariable.PREDICTION_SCORE_100
                ),
                producer=(
                    "matching_engine.integration."
                    "inference_runtime"
                ),
                method_version=(
                    "predictive-registry-resolution-v1"
                ),
                policy_version=None,
                source_version=(
                    predictive_registry_resolution
                    .registry.registry_version
                ),
                metadata={
                    "resolution_mode": (
                        "APPROVED_MODEL_FOUND_EXECUTION_NOT_RESOLVED"
                    ),
                    "relationship_id": relationship_id,
                    "goal_id": goal_id,
                    "company_id": compatibility.company_id,
                    "investor_id": investor_id,
                    "approved_model_count": len(
                        predictive_registry_resolution
                        .approved_models
                    ),
                },
            )
        # ----------------------------------------------------
        # ADAPTIVE EVIDENCE
        # ----------------------------------------------------

        adaptive_evidence_record = (
            self._adaptive_evidence_calculator.calculate(
                inputs=AdaptiveEvidenceInputs(
                    request_id=(
                        f"application-{evaluator_application_id}"
                    ),
                    relationship_id=relationship_id,
                    goal_id=goal_id,
                    business_id=(
                        f"business-{compatibility.company_id}"
                    ),
                    investor_id=(
                        f"investor-{investor_id}"
                    ),
                    historical_evidence=(
                        relationship_historical_evidence
                    ),
                    prediction_score_100=(
                        prediction_score_100
                    ),
                ),
                policy=AdaptiveEvidencePolicy(
                    policy_version=(
                        ADAPTIVE_EVIDENCE_POLICY_VERSION
                    ),
                ),
                metadata={
                    "evaluator_application_id": (
                        evaluator_application_id
                    ),
                    "candidate_application_id": (
                        candidate_application_id
                    ),
                    "historical_source_version": (
                        historical_source_state.source_version
                    ),
                },
            )
        )

        # ----------------------------------------------------
        # BUSINESS EVIDENCE MATURITY
        # ----------------------------------------------------

        business_maturity = (
            self._build_confirmed_cold_start_maturity(
                variable=(
                    StandardVariable
                    .BUSINESS_EVIDENCE_MATURITY
                ),
                profile_type="BUSINESS",
                profile_id=compatibility.company_id,
                history_count=(
                    historical_source_state
                    .business_history_count
                ),
                historical_state=(
                    historical_source_state
                ),
            )
        )

        # ----------------------------------------------------
        # INVESTOR EVIDENCE MATURITY
        # ----------------------------------------------------

        investor_maturity = (
            self._build_confirmed_cold_start_maturity(
                variable=(
                    StandardVariable
                    .INVESTOR_EVIDENCE_MATURITY
                ),
                profile_type="INVESTOR",
                profile_id=investor_id,
                history_count=(
                    historical_source_state
                    .investor_history_count
                ),
                historical_state=(
                    historical_source_state
                ),
            )
        )

        # ----------------------------------------------------
        # RESULT
        # ----------------------------------------------------

        return PairInferenceRuntimeResult(
            evaluator_application_id=(
                evaluator_application_id
            ),
            candidate_application_id=(
                candidate_application_id
            ),
            goal_id=goal_id,
            compatibility=compatibility,
            trust_record=trust_record,
            trust=trust,
            historical_source_state=(
                historical_source_state
            ),
            business_maturity=business_maturity,
            investor_maturity=investor_maturity,

            business_historical_evidence=(
                business_historical_evidence
            ),
            investor_historical_evidence=(
                investor_historical_evidence
            ),
            direct_pair_historical_evidence=(
                direct_pair_historical_evidence
            ),
            relationship_historical_evidence=(
                relationship_historical_evidence
            ),
            prediction_score_100=prediction_score_100,

            adaptive_evidence_record=(
                adaptive_evidence_record
            ),
        )
            

class InferenceApplicationStateError(
    InferenceRuntimeError
):
    """
    Raised when evaluator / candidate application state is missing
    or inconsistent with the requested directional relationship.
    """


# ============================================================
# DEFAULT RUNTIME
# ============================================================

DEFAULT_INFERENCE_RUNTIME = InferenceRuntime()


def resolve_pair_inference(
    *,
    evaluator_application_id: int,
    candidate_application_id: int,
    investor_id: int,
) -> PairInferenceRuntimeResult:
    """
    Convenience entry point for the default live inference runtime.

    evaluator_application_id:
        Originating directional request / goal.

        Example:
            application 28
            Individual Investor
            FIND_BUSINESS

    candidate_application_id:
        Candidate-side source application.

        Example:
            application 29
            Business 7465
            SEEK_INVESTMENT

    investor_id:
        Investor profile executing the forward directional request.
    """

    return DEFAULT_INFERENCE_RUNTIME.resolve_pair(
        evaluator_application_id=(
            evaluator_application_id
        ),
        candidate_application_id=(
            candidate_application_id
        ),
        investor_id=investor_id,
    )

