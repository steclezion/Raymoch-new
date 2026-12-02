r"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.inference.adaptive.adaptive_evidence

Purpose:
    Constructs relationship-level Adaptive Evidence D_R from
    independently resolved Historical Evidence E_R and
    Predictive Evidence P*_R,G.

Architecture:

    Historical Branch               Predictive Branch

    E_B, E_I, E_BI                  Z_B, Z_I, X_R,G
           |                               |
           v                               v
          E_R                            P_R,G
                                            |
                                            v
                                         P*_R,G
              \                         /
               \                       /
                +---------------------+
                          |
                          v
                         D_R


Core relationship:

    D_R = f_D,G^(v)(E_R, P*_R,G)


Baseline when both are available:

              E_R + P*_R,G
        D_R = -------------
                    2


General calibrated form:

        rho_E * E_R + rho_P * P*_R,G
D_R = --------------------------------
                rho_E + rho_P


Important:

    D_R != E_R
    D_R != P*_R,G
    D_R != M_R
    D_R != m_R

Evidence Maturity is NOT an input to this calculator.

Maturity controls later Match-Score authority:

    m_R -> w_D(m_R)

not the numerical Adaptive Evidence value itself.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from math import isfinite
from typing import Any, Mapping

from matching_engine.inference.contracts import (
    StandardizedValue,
    StandardValueState,
    StandardVariable,
    available_value,
    not_applicable_value,
    unavailable_value,
    unresolved_value,
)


# ============================================================
# CONSTANTS
# ============================================================

ADAPTIVE_EVIDENCE_PRODUCER = (
    "matching_engine.inference.adaptive.adaptive_evidence"
)

ADAPTIVE_EVIDENCE_METHOD_VERSION = "provisional-1"


# ============================================================
# EXCEPTIONS
# ============================================================

class AdaptiveEvidenceInputError(ValueError):
    """
    Raised when Adaptive Evidence inputs or policy violate the
    relationship-level Adaptive Evidence contract.
    """


# ============================================================
# ADAPTIVE EVIDENCE MODE
# ============================================================

class AdaptiveEvidenceMode(str, Enum):
    """
    Provenance mode describing which evidence sources
    participated in D_R.
    """

    OBSERVED_AND_PREDICTIVE = (
        "OBSERVED_AND_PREDICTIVE"
    )

    OBSERVED_ONLY = (
        "OBSERVED_ONLY"
    )

    PREDICTIVE_ONLY = (
        "PREDICTIVE_ONLY"
    )

    NO_ADAPTIVE_EVIDENCE = (
        "NO_ADAPTIVE_EVIDENCE"
    )


# ============================================================
# ADAPTIVE EVIDENCE POLICY
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class AdaptiveEvidencePolicy:
    """
    Versioned Adaptive Evidence fusion policy.

    adaptive_applicable:
        Whether Adaptive Evidence legitimately applies to the
        current matching goal.

    allow_observed_only:
        Permit E_R -> D_R when no predictive evidence exists.

    allow_predictive_only:
        Permit P*_R,G -> D_R when no Historical Evidence exists.

    allow_observed_only_when_predictive_unresolved:
        Explicit permission to use observed evidence when the
        predictive branch is UNRESOLVED rather than merely
        UNAVAILABLE.

    allow_predictive_only_when_observed_unresolved:
        Explicit permission to use predictive evidence when the
        Historical Evidence branch is UNRESOLVED.

    historical_reliability:
        rho_E >= 0

    predictive_reliability:
        rho_P >= 0

    The provisional equal-source baseline is:

        rho_E = 1
        rho_P = 1

    Future unequal values must come from an approved calibrated
    policy rather than arbitrary runtime selection.
    """

    policy_version: str

    adaptive_applicable: bool = True

    allow_observed_only: bool = True

    allow_predictive_only: bool = True

    allow_observed_only_when_predictive_unresolved: bool = False

    allow_predictive_only_when_observed_unresolved: bool = False

    historical_reliability: float = 1.0

    predictive_reliability: float = 1.0

    calibration_version: str | None = None

    def __post_init__(self) -> None:

        if (
            not isinstance(
                self.policy_version,
                str,
            )
            or not self.policy_version.strip()
        ):
            raise AdaptiveEvidenceInputError(
                "policy_version must be a non-empty string."
            )

        for name, value in (
            (
                "adaptive_applicable",
                self.adaptive_applicable,
            ),
            (
                "allow_observed_only",
                self.allow_observed_only,
            ),
            (
                "allow_predictive_only",
                self.allow_predictive_only,
            ),
            (
                "allow_observed_only_when_predictive_unresolved",
                self.allow_observed_only_when_predictive_unresolved,
            ),
            (
                "allow_predictive_only_when_observed_unresolved",
                self.allow_predictive_only_when_observed_unresolved,
            ),
        ):

            if not isinstance(
                value,
                bool,
            ):
                raise AdaptiveEvidenceInputError(
                    f"{name} must be bool."
                )

        self._validate_reliability(
            name="historical_reliability",
            value=self.historical_reliability,
        )

        self._validate_reliability(
            name="predictive_reliability",
            value=self.predictive_reliability,
        )

        if (
            float(self.historical_reliability) == 0.0
            and float(self.predictive_reliability) == 0.0
        ):
            raise AdaptiveEvidenceInputError(
                "historical_reliability and "
                "predictive_reliability cannot both be zero."
            )

        if (
            self.calibration_version is not None
            and (
                not isinstance(
                    self.calibration_version,
                    str,
                )
                or not self.calibration_version.strip()
            )
        ):
            raise AdaptiveEvidenceInputError(
                "calibration_version must be None or "
                "a non-empty string."
            )

    @staticmethod
    def _validate_reliability(
        *,
        name: str,
        value: float,
    ) -> None:

        if (
            isinstance(value, bool)
            or not isinstance(
                value,
                (int, float),
            )
        ):
            raise AdaptiveEvidenceInputError(
                f"{name} must be numeric."
            )

        if not isfinite(
            float(value)
        ):
            raise AdaptiveEvidenceInputError(
                f"{name} must be finite."
            )

        if float(value) < 0.0:
            raise AdaptiveEvidenceInputError(
                f"{name} cannot be negative."
            )


# ============================================================
# INPUT CONTRACT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class AdaptiveEvidenceInputs:
    """
    Standardized source inputs for one relationship-level
    Adaptive Evidence calculation.

    historical_evidence:
        relationship_historical_evidence_score = E_R

    prediction_score_100:
        prediction_score_100 = P*_R,G

    These are already-resolved relationship-level values.
    Adaptive Evidence must not reconsume their raw inputs.
    """

    request_id: str

    relationship_id: str

    goal_id: str

    business_id: str

    investor_id: str

    historical_evidence: StandardizedValue

    prediction_score_100: StandardizedValue

    def __post_init__(self) -> None:

        for name, value in (
            (
                "request_id",
                self.request_id,
            ),
            (
                "relationship_id",
                self.relationship_id,
            ),
            (
                "goal_id",
                self.goal_id,
            ),
            (
                "business_id",
                self.business_id,
            ),
            (
                "investor_id",
                self.investor_id,
            ),
        ):

            if (
                not isinstance(
                    value,
                    str,
                )
                or not value.strip()
            ):
                raise AdaptiveEvidenceInputError(
                    f"{name} must be a non-empty string."
                )

        if self.business_id == self.investor_id:
            raise AdaptiveEvidenceInputError(
                "business_id and investor_id must be distinct."
            )

        self._validate_source(
            source=self.historical_evidence,
            expected_variable=(
                StandardVariable
                .RELATIONSHIP_HISTORICAL_EVIDENCE_SCORE
            ),
            source_name="historical_evidence",
        )

        self._validate_source(
            source=self.prediction_score_100,
            expected_variable=(
                StandardVariable
                .PREDICTION_SCORE_100
            ),
            source_name="prediction_score_100",
        )

    @staticmethod
    def _validate_source(
        *,
        source: StandardizedValue,
        expected_variable: StandardVariable,
        source_name: str,
    ) -> None:

        if not isinstance(
            source,
            StandardizedValue,
        ):
            raise AdaptiveEvidenceInputError(
                f"{source_name} must be a "
                "StandardizedValue."
            )

        if (
            source.variable
            is not expected_variable
        ):
            raise AdaptiveEvidenceInputError(
                f"{source_name} contains the wrong "
                "StandardVariable."
            )


# ============================================================
# RESULT RECORD
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class AdaptiveEvidenceRecord:
    """
    Traceable relationship-level Adaptive Evidence result.
    """

    request_id: str

    relationship_id: str

    goal_id: str

    business_id: str

    investor_id: str

    adaptive_evidence: StandardizedValue

    mode: AdaptiveEvidenceMode | None

    historical_evidence: StandardizedValue

    prediction_score_100: StandardizedValue

    method_version: str

    policy_version: str

    calibration_version: str | None

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:

        if not isinstance(
            self.adaptive_evidence,
            StandardizedValue,
        ):
            raise AdaptiveEvidenceInputError(
                "adaptive_evidence must be a "
                "StandardizedValue."
            )

        if (
            self.adaptive_evidence.variable
            is not StandardVariable.ADAPTIVE_EVIDENCE_SCORE
        ):
            raise AdaptiveEvidenceInputError(
                "adaptive_evidence contains the wrong "
                "StandardVariable."
            )

        if (
            self.mode is not None
            and not isinstance(
                self.mode,
                AdaptiveEvidenceMode,
            )
        ):
            raise AdaptiveEvidenceInputError(
                "mode must be None or AdaptiveEvidenceMode."
            )


# ============================================================
# ADAPTIVE EVIDENCE CALCULATOR
# ============================================================

class AdaptiveEvidenceCalculator:
    """
    Deterministic relationship-level Adaptive Evidence
    constructor.

    This calculator does NOT:

        - calculate E_R;
        - calculate P_R,G;
        - calculate P*_R,G;
        - consume raw historical events;
        - consume Z_B or Z_I directly;
        - calculate Evidence Maturity;
        - calculate m_R;
        - calculate w_D;
        - calculate the final Match Score.
    """

    def __init__(
        self,
        *,
        method_version: str = (
            ADAPTIVE_EVIDENCE_METHOD_VERSION
        ),
    ) -> None:

        if (
            not isinstance(
                method_version,
                str,
            )
            or not method_version.strip()
        ):
            raise AdaptiveEvidenceInputError(
                "method_version must be "
                "a non-empty string."
            )

        self.method_version = method_version

    # ========================================================
    # AVAILABLE SCALAR
    # ========================================================

    @staticmethod
    def _available_scalar(
        source: StandardizedValue,
    ) -> float | None:

        if (
            source.state
            is not StandardValueState.AVAILABLE
        ):
            return None

        if source.value is None:
            raise AdaptiveEvidenceInputError(
                "AVAILABLE Adaptive Evidence source "
                "contains no value."
            )

        if isinstance(
            source.value,
            tuple,
        ):
            raise AdaptiveEvidenceInputError(
                "Adaptive Evidence sources must be scalar."
            )

        return float(
            source.value
        )

    # ========================================================
    # CALCULATE
    # ========================================================

    def calculate(
        self,
        *,
        inputs: AdaptiveEvidenceInputs,
        policy: AdaptiveEvidencePolicy,
        metadata: Mapping[str, Any] | None = None,
    ) -> AdaptiveEvidenceRecord:

        if not isinstance(
            policy,
            AdaptiveEvidencePolicy,
        ):
            raise AdaptiveEvidenceInputError(
                "policy must be an AdaptiveEvidencePolicy."
            )

        historical = (
            inputs.historical_evidence
        )

        predictive = (
            inputs.prediction_score_100
        )

        result_metadata = dict(
            metadata or {}
        )

        result_metadata.update(
            {
                "request_id": (
                    inputs.request_id
                ),
                "relationship_id": (
                    inputs.relationship_id
                ),
                "goal_id": (
                    inputs.goal_id
                ),
                "business_id": (
                    inputs.business_id
                ),
                "investor_id": (
                    inputs.investor_id
                ),
                "historical_evidence_state": (
                    historical.state.value
                ),
                "historical_evidence_value": (
                    historical.value
                ),
                "historical_evidence_method_version": (
                    historical.method_version
                ),
                "historical_evidence_policy_version": (
                    historical.policy_version
                ),
                "historical_evidence_source_version": (
                    historical.source_version
                ),
                "prediction_state": (
                    predictive.state.value
                ),
                "prediction_score_100": (
                    predictive.value
                ),
                "prediction_method_version": (
                    predictive.method_version
                ),
                "prediction_policy_version": (
                    predictive.policy_version
                ),
                "prediction_source_version": (
                    predictive.source_version
                ),
                "adaptive_evidence_method_version": (
                    self.method_version
                ),
                "adaptive_evidence_policy_version": (
                    policy.policy_version
                ),
                "adaptive_evidence_calibration_version": (
                    policy.calibration_version
                ),
                "historical_reliability": (
                    float(
                        policy.historical_reliability
                    )
                ),
                "predictive_reliability": (
                    float(
                        policy.predictive_reliability
                    )
                ),
            }
        )

        # ----------------------------------------------------
        # ADAPTIVE EVIDENCE NOT APPLICABLE
        # ----------------------------------------------------

        if not policy.adaptive_applicable:

            adaptive_value = (
                not_applicable_value(
                    variable=(
                        StandardVariable
                        .ADAPTIVE_EVIDENCE_SCORE
                    ),
                    producer=(
                        ADAPTIVE_EVIDENCE_PRODUCER
                    ),
                    method_version=(
                        self.method_version
                    ),
                    policy_version=(
                        policy.policy_version
                    ),
                    source_version=(
                        policy.calibration_version
                    ),
                    metadata=result_metadata,
                )
            )

            return self._record(
                inputs=inputs,
                adaptive_value=adaptive_value,
                mode=None,
                policy=policy,
                metadata=result_metadata,
            )

        # ----------------------------------------------------
        # SOURCE STATES
        # ----------------------------------------------------

        historical_available = (
            historical.state
            is StandardValueState.AVAILABLE
        )

        predictive_available = (
            predictive.state
            is StandardValueState.AVAILABLE
        )

        historical_unresolved = (
            historical.state
            is StandardValueState.UNRESOLVED
        )

        predictive_unresolved = (
            predictive.state
            is StandardValueState.UNRESOLVED
        )

        # ----------------------------------------------------
        # UNRESOLVED SOURCE HANDLING
        #
        # UNRESOLVED != UNAVAILABLE.
        #
        # A fallback is permitted only where the applicable
        # policy explicitly authorizes it.
        # ----------------------------------------------------

        if historical_unresolved:

            predictive_fallback_allowed = (
                predictive_available
                and policy.allow_predictive_only
                and (
                    policy
                    .allow_predictive_only_when_observed_unresolved
                )
            )

            if not predictive_fallback_allowed:

                adaptive_value = (
                    unresolved_value(
                        variable=(
                            StandardVariable
                            .ADAPTIVE_EVIDENCE_SCORE
                        ),
                        producer=(
                            ADAPTIVE_EVIDENCE_PRODUCER
                        ),
                        method_version=(
                            self.method_version
                        ),
                        policy_version=(
                            policy.policy_version
                        ),
                        source_version=(
                            policy.calibration_version
                        ),
                        metadata=result_metadata,
                    )
                )

                return self._record(
                    inputs=inputs,
                    adaptive_value=adaptive_value,
                    mode=None,
                    policy=policy,
                    metadata=result_metadata,
                )

        if predictive_unresolved:

            observed_fallback_allowed = (
                historical_available
                and policy.allow_observed_only
                and (
                    policy
                    .allow_observed_only_when_predictive_unresolved
                )
            )

            if not observed_fallback_allowed:

                adaptive_value = (
                    unresolved_value(
                        variable=(
                            StandardVariable
                            .ADAPTIVE_EVIDENCE_SCORE
                        ),
                        producer=(
                            ADAPTIVE_EVIDENCE_PRODUCER
                        ),
                        method_version=(
                            self.method_version
                        ),
                        policy_version=(
                            policy.policy_version
                        ),
                        source_version=(
                            policy.calibration_version
                        ),
                        metadata=result_metadata,
                    )
                )

                return self._record(
                    inputs=inputs,
                    adaptive_value=adaptive_value,
                    mode=None,
                    policy=policy,
                    metadata=result_metadata,
                )

        # ----------------------------------------------------
        # EXTRACT AVAILABLE VALUES
        # ----------------------------------------------------

        historical_value = (
            self._available_scalar(
                historical
            )
        )

        predictive_value = (
            self._available_scalar(
                predictive
            )
        )

        # ----------------------------------------------------
        # BOTH OBSERVED + PREDICTIVE
        # ----------------------------------------------------

        if (
            historical_value is not None
            and predictive_value is not None
        ):

            rho_e = float(
                policy.historical_reliability
            )

            rho_p = float(
                policy.predictive_reliability
            )

            denominator = (
                rho_e
                + rho_p
            )

            if denominator <= 0.0:
                raise AdaptiveEvidenceInputError(
                    "Adaptive Evidence fusion requires "
                    "positive total source reliability."
                )

            score = (
                (
                    rho_e
                    * historical_value
                )
                +
                (
                    rho_p
                    * predictive_value
                )
            ) / denominator

            mode = (
                AdaptiveEvidenceMode
                .OBSERVED_AND_PREDICTIVE
            )

            result_metadata[
                "adaptive_evidence_mode"
            ] = mode.value

            result_metadata[
                "fusion_method"
            ] = (
                "RELIABILITY_WEIGHTED_ARITHMETIC_FUSION"
            )

            return self._available_record(
                inputs=inputs,
                score=score,
                mode=mode,
                policy=policy,
                metadata=result_metadata,
            )

        # ----------------------------------------------------
        # OBSERVED ONLY
        # ----------------------------------------------------

        if historical_value is not None:

            if not policy.allow_observed_only:

                return self._unavailable_record(
                    inputs=inputs,
                    policy=policy,
                    metadata=result_metadata,
                )

            mode = (
                AdaptiveEvidenceMode
                .OBSERVED_ONLY
            )

            result_metadata[
                "adaptive_evidence_mode"
            ] = mode.value

            result_metadata[
                "fusion_method"
            ] = "OBSERVED_ONLY_PASSTHROUGH"

            return self._available_record(
                inputs=inputs,
                score=historical_value,
                mode=mode,
                policy=policy,
                metadata=result_metadata,
            )

        # ----------------------------------------------------
        # PREDICTIVE ONLY
        # ----------------------------------------------------

        if predictive_value is not None:

            if not policy.allow_predictive_only:

                return self._unavailable_record(
                    inputs=inputs,
                    policy=policy,
                    metadata=result_metadata,
                )

            mode = (
                AdaptiveEvidenceMode
                .PREDICTIVE_ONLY
            )

            result_metadata[
                "adaptive_evidence_mode"
            ] = mode.value

            result_metadata[
                "fusion_method"
            ] = "PREDICTIVE_ONLY_PASSTHROUGH"

            return self._available_record(
                inputs=inputs,
                score=predictive_value,
                mode=mode,
                policy=policy,
                metadata=result_metadata,
            )

        # ----------------------------------------------------
        # NO ADAPTIVE EVIDENCE
        # ----------------------------------------------------

        return self._unavailable_record(
            inputs=inputs,
            policy=policy,
            metadata=result_metadata,
        )

    # ========================================================
    # AVAILABLE RESULT
    # ========================================================

    def _available_record(
        self,
        *,
        inputs: AdaptiveEvidenceInputs,
        score: float,
        mode: AdaptiveEvidenceMode,
        policy: AdaptiveEvidencePolicy,
        metadata: Mapping[str, Any],
    ) -> AdaptiveEvidenceRecord:

        adaptive_value = (
            available_value(
                variable=(
                    StandardVariable
                    .ADAPTIVE_EVIDENCE_SCORE
                ),
                value=float(score),
                producer=(
                    ADAPTIVE_EVIDENCE_PRODUCER
                ),
                method_version=(
                    self.method_version
                ),
                policy_version=(
                    policy.policy_version
                ),
                source_version=(
                    policy.calibration_version
                ),
                metadata=metadata,
            )
        )

        return self._record(
            inputs=inputs,
            adaptive_value=adaptive_value,
            mode=mode,
            policy=policy,
            metadata=metadata,
        )

    # ========================================================
    # UNAVAILABLE RESULT
    # ========================================================

    def _unavailable_record(
        self,
        *,
        inputs: AdaptiveEvidenceInputs,
        policy: AdaptiveEvidencePolicy,
        metadata: Mapping[str, Any],
    ) -> AdaptiveEvidenceRecord:

        result_metadata = dict(
            metadata
        )

        mode = (
            AdaptiveEvidenceMode
            .NO_ADAPTIVE_EVIDENCE
        )

        result_metadata[
            "adaptive_evidence_mode"
        ] = mode.value

        adaptive_value = (
            unavailable_value(
                variable=(
                    StandardVariable
                    .ADAPTIVE_EVIDENCE_SCORE
                ),
                producer=(
                    ADAPTIVE_EVIDENCE_PRODUCER
                ),
                method_version=(
                    self.method_version
                ),
                policy_version=(
                    policy.policy_version
                ),
                source_version=(
                    policy.calibration_version
                ),
                metadata=result_metadata,
            )
        )

        return self._record(
            inputs=inputs,
            adaptive_value=adaptive_value,
            mode=mode,
            policy=policy,
            metadata=result_metadata,
        )

    # ========================================================
    # RECORD CONSTRUCTOR
    # ========================================================

    def _record(
        self,
        *,
        inputs: AdaptiveEvidenceInputs,
        adaptive_value: StandardizedValue,
        mode: AdaptiveEvidenceMode | None,
        policy: AdaptiveEvidencePolicy,
        metadata: Mapping[str, Any],
    ) -> AdaptiveEvidenceRecord:

        return AdaptiveEvidenceRecord(
            request_id=inputs.request_id,
            relationship_id=(
                inputs.relationship_id
            ),
            goal_id=inputs.goal_id,
            business_id=inputs.business_id,
            investor_id=inputs.investor_id,
            adaptive_evidence=adaptive_value,
            mode=mode,
            historical_evidence=(
                inputs.historical_evidence
            ),
            prediction_score_100=(
                inputs.prediction_score_100
            ),
            method_version=(
                self.method_version
            ),
            policy_version=(
                policy.policy_version
            ),
            calibration_version=(
                policy.calibration_version
            ),
            metadata=dict(
                metadata
            ),
        )


# ============================================================
# DEFAULT CALCULATOR
# ============================================================

DEFAULT_ADAPTIVE_EVIDENCE_CALCULATOR = (
    AdaptiveEvidenceCalculator()
)
