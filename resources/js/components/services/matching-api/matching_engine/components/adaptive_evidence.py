"""
Raymoch Investment Matching Engine
===================================

Implementation Block: COMP-003
Module: matching_engine.components.adaptive_evidence

Purpose:
    Implements the provisional deterministic Adaptive Evidence
    framework used by the Matching Engine.

Architecture Mapping:
    S08-D - Directional Adaptive Evidence

Applicable Paths:
    A, B, C-I, C-IP, D1, D2, E, F

Conceptual Flow:
    Role-Specific Behavior
            +
    Role-Specific Historical Outcomes
            |
            v
    Observed Adaptive Evidence E
            |
            v
    Confidence-Limited Prediction
            |
            v
    Directional Adaptive Evidence D

Responsibilities:
    - calculate recency decay;
    - normalize signed behavioral evidence;
    - normalize signed historical evidence;
    - combine available observed evidence;
    - apply confidence-limited predictive adjustment;
    - calculate or validate evidence maturity;
    - preserve true cold-start behavior;
    - preserve directional and role-specific evidence semantics.

Architectural Boundary:
    This module does NOT:
        - capture raw user events;
        - retrieve behavioral records from a database;
        - train predictive models;
        - determine predictive confidence;
        - calculate Compatibility;
        - calculate CTI or ATS;
        - calculate the final directional Match Score.

Important:
    No Evidence != Neutral Evidence != Negative Evidence

    During true cold start:

        D = N/A

    rather than:

        D = 0
"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import isclose
from typing import Any, Iterable, Mapping

from matching_engine.config import MatchingConfiguration

from matching_engine.domain import ComponentType


# ============================================================
# PROVISIONAL BASELINE CONSTANTS
# ============================================================

# These values are documented provisional deterministic
# baselines. They remain subject to model calibration/versioning.

PROVISIONAL_BEHAVIOR_WEIGHT = 0.40

PROVISIONAL_HISTORY_WEIGHT = 0.60

PROVISIONAL_MAX_PREDICTIVE_INFLUENCE = 0.30


# ============================================================
# EXCEPTIONS
# ============================================================

class AdaptiveEvidenceError(RuntimeError):
    """
    Base exception for Adaptive Evidence calculation.
    """


class AdaptiveEvidenceConfigurationError(
    AdaptiveEvidenceError
):
    """
    Raised when the active configuration cannot support
    Adaptive Evidence calculation.
    """


class AdaptiveEvidenceInputError(
    AdaptiveEvidenceError
):
    """
    Raised when supplied evidence information is structurally
    invalid.
    """


class AdaptiveEvidenceValueError(
    AdaptiveEvidenceError
):
    """
    Raised when evidence values fall outside their required
    mathematical ranges.
    """


# ============================================================
# SIGNED EVIDENCE OBSERVATION
# ============================================================

@dataclass(frozen=True, slots=True)
class SignedEvidenceObservation:
    """
    One directional behavioral or historical observation.

    signed_value:
        Evidence direction in [-1, 1].

        Positive:
            positive evidence

        Negative:
            explicit negative evidence

        Zero:
            neutral / non-informative observation

    relevance:
        Candidate / goal relevance in [0, 1].

    age:
        Non-negative age of the observation.

        The unit must match the configured half-life unit.

        Example:
            if half_life is measured in days,
            age must also be measured in days.

    metadata:
        Traceability only. Does not itself alter the score.
    """

    signed_value: float

    relevance: float

    age: float

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:

        if not -1.0 <= self.signed_value <= 1.0:
            raise AdaptiveEvidenceValueError(
                "signed_value must lie within [-1, 1]. "
                f"Received {self.signed_value}."
            )

        if not 0.0 <= self.relevance <= 1.0:
            raise AdaptiveEvidenceValueError(
                "relevance must lie within [0, 1]. "
                f"Received {self.relevance}."
            )

        if self.age < 0.0:
            raise AdaptiveEvidenceValueError(
                "Evidence age cannot be negative."
            )


# ============================================================
# NORMALIZED EVIDENCE RESULT
# ============================================================

@dataclass(frozen=True, slots=True)
class NormalizedEvidenceResult:
    """
    Result of behavioral or historical evidence normalization.

    value=None represents insufficient meaningful evidence.

    It does NOT represent numerical zero.
    """

    value: float | None

    signed_ratio: float | None

    denominator: float

    observation_count: int

    evidence_type: str

    @property
    def available(self) -> bool:
        """
        Whether sufficient evidence produced a numerical score.
        """

        return self.value is not None


# ============================================================
# OBSERVED ADAPTIVE EVIDENCE RESULT
# ============================================================

@dataclass(frozen=True, slots=True)
class ObservedAdaptiveEvidenceResult:
    """
    Combination of available Behavioral and Historical Evidence.
    """

    value: float | None

    behavior_value: float | None

    history_value: float | None

    behavior_weight_used: float

    history_weight_used: float

    @property
    def available(self) -> bool:
        """
        True when observed evidence exists.
        """

        return self.value is not None


# ============================================================
# ADAPTIVE EVIDENCE RESULT
# ============================================================

@dataclass(frozen=True, slots=True)
class AdaptiveEvidenceResult:
    """
    Resolved S08-D Adaptive Evidence component supplied to S09.

    Canonical runtime fields
    ------------------------

    value:
        Relationship-level Adaptive Evidence score D_R in [0, 100].

        None means that no legitimate Adaptive Evidence value is
        currently available.

        D_R is produced upstream by the inference architecture.
        The Matching Engine does not reconstruct D_R from behavioral,
        historical, or predictive subcomponents.

    maturity:
        Normalized relationship evidence maturity m_R in [0, 1].

        Maturity is separate from the value of D_R.

        It controls maturity-dependent Match component weights during
        S09 aggregation. It does not alter or calculate D_R itself.

    metadata:
        Traceability and provenance associated with the resolved
        Adaptive Evidence component.

    Legacy compatibility fields
    ---------------------------

    The remaining fields are retained temporarily so the previous
    provisional AdaptiveEvidenceEngine and its tests can coexist
    during migration.

    New inference-to-Matching integration code must not rely on them.

    They may be removed after the old provisional Adaptive Evidence
    calculation path has been retired.
    """

    # --------------------------------------------------------
    # CANONICAL MATCHING-ENGINE BOUNDARY
    # --------------------------------------------------------

    value: float | None

    maturity: float

    # --------------------------------------------------------
    # LEGACY / DEPRECATED MIGRATION FIELDS
    # --------------------------------------------------------

    observed_value: float | None = None

    behavior_value: float | None = None

    history_value: float | None = None

    predictive_value: float | None = None

    predictive_confidence: float = 0.0

    predictive_influence: float = 0.0

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        """
        Validate the canonical S08-D boundary.

        D_R and m_R are independent quantities.

        In particular, an unavailable D_R does not imply that
        relationship maturity must also be zero.
        """

        # ====================================================
        # ADAPTIVE EVIDENCE VALUE
        # ====================================================

        if (
            self.value is not None
            and not 0.0 <= self.value <= 100.0
        ):
            raise AdaptiveEvidenceValueError(
                "Adaptive Evidence must lie within [0, 100]."
            )

        # ====================================================
        # RELATIONSHIP EVIDENCE MATURITY
        # ====================================================

        if not 0.0 <= self.maturity <= 1.0:
            raise AdaptiveEvidenceValueError(
                "Evidence maturity must lie within [0, 1]."
            )

        # ====================================================
        # LEGACY FIELD VALIDATION
        # ====================================================

        for label, value in (
            ("observed_value", self.observed_value),
            ("behavior_value", self.behavior_value),
            ("history_value", self.history_value),
            ("predictive_value", self.predictive_value),
        ):
            if (
                value is not None
                and not 0.0 <= value <= 100.0
            ):
                raise AdaptiveEvidenceValueError(
                    f"{label} must lie within [0, 100]."
                )

        if not 0.0 <= self.predictive_confidence <= 1.0:
            raise AdaptiveEvidenceValueError(
                "Predictive confidence must lie within [0, 1]."
            )

        if not 0.0 <= self.predictive_influence <= 1.0:
            raise AdaptiveEvidenceValueError(
                "Predictive influence must lie within [0, 1]."
            )

    @property
    def available(self) -> bool:
        """
        True when Adaptive Evidence has a numerical value.
        """

        return self.value is not None

    @property
    def is_cold_start(self) -> bool:
        """
        Legacy compatibility alias for unavailable Adaptive Evidence.

        Under the current architecture, value=None does not by itself
        imply that relationship maturity is zero.
        """

        return self.value is None


# ============================================================
# ADAPTIVE EVIDENCE INPUTS
# ============================================================

@dataclass(frozen=True, slots=True)
class AdaptiveEvidenceInputs:
    """
    Prepared evidence supplied to the legacy Adaptive Evidence Engine.

    Behavioral and historical inputs may be supplied either as:

        1. normalized scores already produced by the documented
           evidence formulas; or

        2. raw SignedEvidenceObservation collections processed
           using the helper functions in this module.

    This structure does not retrieve evidence from source systems.

    It is retained temporarily for compatibility with the previous
    provisional S08-D calculation path. New inference-to-Matching
    integration should supply resolved D_R and m_R at the component
    boundary instead of reconstructing them here.
    """

    behavior_score: float | None = None

    history_score: float | None = None

    predictive_score: float | None = None

    predictive_confidence: float = 0.0

    evidence_maturity: float | None = None

    effective_evidence_count: float | None = None

    maturity_threshold: float | None = None

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:

        for label, value in (
            ("behavior_score", self.behavior_score),
            ("history_score", self.history_score),
            ("predictive_score", self.predictive_score),
        ):

            if value is not None and not 0.0 <= value <= 100.0:
                raise AdaptiveEvidenceValueError(
                    f"{label} must lie within [0, 100]. "
                    f"Received {value}."
                )

        if not 0.0 <= self.predictive_confidence <= 1.0:
            raise AdaptiveEvidenceValueError(
                "predictive_confidence must lie within [0, 1]."
            )

        if (
            self.evidence_maturity is not None
            and not 0.0 <= self.evidence_maturity <= 1.0
        ):
            raise AdaptiveEvidenceValueError(
                "evidence_maturity must lie within [0, 1]."
            )

        if (
            self.effective_evidence_count is not None
            and self.effective_evidence_count < 0.0
        ):
            raise AdaptiveEvidenceValueError(
                "effective_evidence_count cannot be negative."
            )

        if (
            self.maturity_threshold is not None
            and self.maturity_threshold <= 0.0
        ):
            raise AdaptiveEvidenceValueError(
                "maturity_threshold must be greater than zero."
            )


# ============================================================
# RECENCY DECAY
# ============================================================

def calculate_half_life_decay(
    *,
    age: float,
    half_life: float,
) -> float:
    """
    Calculate the documented half-life decay:

        d = 2^(-age / half_life)

    Used by both behavioral and historical evidence.

    The age and half-life must use the same unit.
    """

    if age < 0.0:
        raise AdaptiveEvidenceValueError(
            "Evidence age cannot be negative."
        )

    if half_life <= 0.0:
        raise AdaptiveEvidenceValueError(
            "Evidence half-life must be greater than zero."
        )

    return 2.0 ** (
        -age / half_life
    )


# ============================================================
# GENERIC SIGNED EVIDENCE NORMALIZATION
# ============================================================

def calculate_signed_evidence_score(
    observations: Iterable[SignedEvidenceObservation],
    *,
    half_life: float,
    evidence_type: str,
) -> NormalizedEvidenceResult:
    """
    Calculate a normalized directional evidence score.

    For evidence observations k:

        R =
            sum(d_k * s_k * e_k)
            --------------------
            sum(d_k * s_k * |e_k|)

    where:

        d_k = recency decay
        s_k = relevance / similarity
        e_k = signed evidence value

    Then:

        Score = 50(1 + R)

    producing:

        Score in [0, 100]

    If the denominator is zero, evidence is insufficient and
    the result is N/A rather than zero.
    """

    observation_list = tuple(
        observations
    )

    numerator = 0.0
    denominator = 0.0

    for observation in observation_list:

        decay = calculate_half_life_decay(
            age=observation.age,
            half_life=half_life,
        )

        weighted_relevance = (
            decay
            * observation.relevance
        )

        numerator += (
            weighted_relevance
            * observation.signed_value
        )

        denominator += (
            weighted_relevance
            * abs(
                observation.signed_value
            )
        )

    if isclose(
        denominator,
        0.0,
        abs_tol=1e-12,
    ):
        return NormalizedEvidenceResult(
            value=None,
            signed_ratio=None,
            denominator=denominator,
            observation_count=len(
                observation_list
            ),
            evidence_type=evidence_type,
        )

    signed_ratio = (
        numerator
        / denominator
    )

    # Protect against tiny floating-point excursions.
    signed_ratio = max(
        -1.0,
        min(
            1.0,
            signed_ratio,
        ),
    )

    normalized_value = (
        50.0
        * (
            1.0
            + signed_ratio
        )
    )

    return NormalizedEvidenceResult(
        value=normalized_value,
        signed_ratio=signed_ratio,
        denominator=denominator,
        observation_count=len(
            observation_list
        ),
        evidence_type=evidence_type,
    )


# ============================================================
# BEHAVIORAL EVIDENCE
# ============================================================

def calculate_behavior_score(
    observations: Iterable[SignedEvidenceObservation],
    *,
    half_life: float,
) -> NormalizedEvidenceResult:
    """
    Calculate normalized directional Behavioral Evidence B.

    The meaning and signed value assigned to each behavioral
    action must be defined by the active role-specific model.
    """

    return calculate_signed_evidence_score(
        observations,
        half_life=half_life,
        evidence_type="behavior",
    )


# ============================================================
# HISTORICAL EVIDENCE
# ============================================================

def calculate_history_score(
    observations: Iterable[SignedEvidenceObservation],
    *,
    half_life: float,
) -> NormalizedEvidenceResult:
    """
    Calculate normalized directional Historical Evidence H.

    The historical half-life may differ from the behavioral
    half-life.
    """

    return calculate_signed_evidence_score(
        observations,
        half_life=half_life,
        evidence_type="history",
    )


# ============================================================
# OBSERVED ADAPTIVE EVIDENCE
# ============================================================

def calculate_observed_adaptive_evidence(
    *,
    behavior_score: float | None,
    history_score: float | None,
    behavior_weight: float = PROVISIONAL_BEHAVIOR_WEIGHT,
    history_weight: float = PROVISIONAL_HISTORY_WEIGHT,
) -> ObservedAdaptiveEvidenceResult:
    """
    Construct Observed Adaptive Evidence E.

    Provisional baseline when both are available:

        E = 0.40 B + 0.60 H

    More generally, only available evidence components
    participate and their weights are renormalized.

    A missing component is never replaced with zero.
    """

    for label, value in (
        ("behavior_score", behavior_score),
        ("history_score", history_score),
    ):

        if value is not None and not 0.0 <= value <= 100.0:
            raise AdaptiveEvidenceValueError(
                f"{label} must lie within [0, 100]."
            )

    if behavior_weight < 0.0 or history_weight < 0.0:
        raise AdaptiveEvidenceConfigurationError(
            "Observed evidence weights cannot be negative."
        )

    available_values: list[
        tuple[str, float, float]
    ] = []

    if behavior_score is not None:
        available_values.append(
            (
                "behavior",
                behavior_score,
                behavior_weight,
            )
        )

    if history_score is not None:
        available_values.append(
            (
                "history",
                history_score,
                history_weight,
            )
        )

    # True cold start / insufficient observed evidence.
    if not available_values:
        return ObservedAdaptiveEvidenceResult(
            value=None,
            behavior_value=None,
            history_value=None,
            behavior_weight_used=0.0,
            history_weight_used=0.0,
        )

    total_weight = sum(
        weight
        for _, _, weight in available_values
    )

    if isclose(
        total_weight,
        0.0,
        abs_tol=1e-12,
    ):
        raise AdaptiveEvidenceConfigurationError(
            "Available observed evidence has zero total weight."
        )

    observed_value = sum(
        value
        * (
            weight
            / total_weight
        )
        for _, value, weight in available_values
    )

    behavior_weight_used = 0.0
    history_weight_used = 0.0

    if behavior_score is not None:
        behavior_weight_used = (
            behavior_weight
            / total_weight
        )

    if history_score is not None:
        history_weight_used = (
            history_weight
            / total_weight
        )

    return ObservedAdaptiveEvidenceResult(
        value=observed_value,
        behavior_value=behavior_score,
        history_value=history_score,
        behavior_weight_used=(
            behavior_weight_used
        ),
        history_weight_used=(
            history_weight_used
        ),
    )


# ============================================================
# EVIDENCE MATURITY
# ============================================================

def calculate_evidence_maturity(
    *,
    effective_evidence_count: float,
    maturity_threshold: float,
) -> float:
    """
    Calculate provisional evidence maturity:

        m = min(1, n_eff / n*)

    where:

        n_eff
            effective amount of meaningful and sufficiently
            diverse evidence

        n*
            maturity threshold for the applicable role / goal
    """

    if effective_evidence_count < 0.0:
        raise AdaptiveEvidenceValueError(
            "effective_evidence_count cannot be negative."
        )

    if maturity_threshold <= 0.0:
        raise AdaptiveEvidenceValueError(
            "maturity_threshold must be greater than zero."
        )

    return min(
        1.0,
        effective_evidence_count
        / maturity_threshold,
    )




# ============================================================
# MATURITY RESOLUTION
# ============================================================

def resolve_evidence_maturity(
    inputs: AdaptiveEvidenceInputs,
) -> float:
    """
    Resolve evidence maturity.

    If a validated maturity value has already been supplied by
    the responsible evidence/input process, use that value.

    Otherwise, where n_eff and n* are available, calculate the
    documented provisional maturity function.

    If neither representation is available, maturity remains
    0.0 until the input contract is further resolved.
    """

    if inputs.evidence_maturity is not None:

        return inputs.evidence_maturity

    if (
        inputs.effective_evidence_count is not None
        and inputs.maturity_threshold is not None
    ):
        return calculate_evidence_maturity(
            effective_evidence_count=(
                inputs.effective_evidence_count
            ),
            maturity_threshold=(
                inputs.maturity_threshold
            ),
        )

    return 0.0


# ============================================================
# PREDICTIVE INFLUENCE
# ============================================================

def calculate_predictive_influence(
    *,
    predictive_confidence: float,
    maximum_predictive_influence: float = (
        PROVISIONAL_MAX_PREDICTIVE_INFLUENCE
    ),
) -> float:
    """
    Calculate:

        lambda = lambda_max * q_P

    Under the current provisional baseline:

        lambda_max = 0.30
    """

    if not 0.0 <= predictive_confidence <= 1.0:
        raise AdaptiveEvidenceValueError(
            "predictive_confidence must lie within [0, 1]."
        )

    if not 0.0 <= maximum_predictive_influence <= 1.0:
        raise AdaptiveEvidenceConfigurationError(
            "maximum_predictive_influence must lie "
            "within [0, 1]."
        )

    return (
        maximum_predictive_influence
        * predictive_confidence
    )


# ============================================================
# ADAPTIVE EVIDENCE ENGINE
# ============================================================

class AdaptiveEvidenceEngine:
    """
    Implements S08-D.

    Adaptive Evidence is calculated independently for each
    directional relationship.

    Reverse-direction evidence must therefore be calculated
    separately using its own evidence state.
    """

    def __init__(
        self,
        *,
        behavior_weight: float = (
            PROVISIONAL_BEHAVIOR_WEIGHT
        ),
        history_weight: float = (
            PROVISIONAL_HISTORY_WEIGHT
        ),
        maximum_predictive_influence: float = (
            PROVISIONAL_MAX_PREDICTIVE_INFLUENCE
        ),
    ) -> None:

        if behavior_weight < 0.0:
            raise AdaptiveEvidenceConfigurationError(
                "behavior_weight cannot be negative."
            )

        if history_weight < 0.0:
            raise AdaptiveEvidenceConfigurationError(
                "history_weight cannot be negative."
            )

        if not 0.0 <= maximum_predictive_influence <= 1.0:
            raise AdaptiveEvidenceConfigurationError(
                "maximum_predictive_influence must lie "
                "within [0, 1]."
            )

        self.behavior_weight = (
            behavior_weight
        )

        self.history_weight = (
            history_weight
        )

        self.maximum_predictive_influence = (
            maximum_predictive_influence
        )

    # --------------------------------------------------------
    # CALCULATE
    # --------------------------------------------------------

    def calculate(
        self,
        inputs: AdaptiveEvidenceInputs,
        configuration: MatchingConfiguration,
    ) -> AdaptiveEvidenceResult:
        """
        Calculate directional Adaptive Evidence D.

        Steps:
            1. confirm D belongs to the active model;
            2. construct observed evidence E;
            3. resolve maturity m;
            4. calculate confidence-limited prediction influence;
            5. calculate final D.

        Prediction cannot independently manufacture Adaptive
        Evidence when observed evidence is unavailable.
        """

        component_rule = configuration.get_component(
            ComponentType.ADAPTIVE_EVIDENCE
        )

        if component_rule is None:
            raise AdaptiveEvidenceConfigurationError(
                "The active MatchingConfiguration does not "
                "include Adaptive Evidence."
            )

        observed = (
            calculate_observed_adaptive_evidence(
                behavior_score=(
                    inputs.behavior_score
                ),
                history_score=(
                    inputs.history_score
                ),
                behavior_weight=(
                    self.behavior_weight
                ),
                history_weight=(
                    self.history_weight
                ),
            )
        )

        maturity = resolve_evidence_maturity(
            inputs
        )

        # ====================================================
        # TRUE COLD START
        # ====================================================

        if not observed.available:

            return AdaptiveEvidenceResult(
                value=None,
                maturity=maturity,
                observed_value=None,
                behavior_value=(
                    inputs.behavior_score
                ),
                history_value=(
                    inputs.history_score
                ),
                predictive_value=(
                    inputs.predictive_score
                ),
                predictive_confidence=(
                    inputs.predictive_confidence
                ),
                predictive_influence=0.0,
                metadata={
                    "configuration_id": (
                        configuration.configuration_id
                    ),
                    "configuration_version": (
                        configuration.version
                    ),
                    "path": (
                        configuration.path.value
                    ),
                    "job": (
                        configuration.job.value
                    ),
                    "state": "cold_start_or_insufficient_evidence",
                },
            )

        # ====================================================
        # PREDICTIVE ADJUSTMENT
        # ====================================================

        predictive_influence = 0.0

        adaptive_value = observed.value

        if inputs.predictive_score is not None:

            predictive_influence = (
                calculate_predictive_influence(
                    predictive_confidence=(
                        inputs.predictive_confidence
                    ),
                    maximum_predictive_influence=(
                        self.maximum_predictive_influence
                    ),
                )
            )

            adaptive_value = (
                (
                    1.0
                    - predictive_influence
                )
                * observed.value
                +
                predictive_influence
                * inputs.predictive_score
            )

        # No prediction available:
        #
        #     D = E
        #
        # No artificial prediction value is created.

        adaptive_value = max(
            0.0,
            min(
                100.0,
                adaptive_value,
            ),
        )

        return AdaptiveEvidenceResult(
            value=adaptive_value,
            maturity=maturity,
            observed_value=observed.value,
            behavior_value=(
                inputs.behavior_score
            ),
            history_value=(
                inputs.history_score
            ),
            predictive_value=(
                inputs.predictive_score
            ),
            predictive_confidence=(
                inputs.predictive_confidence
            ),
            predictive_influence=(
                predictive_influence
            ),
            metadata={
                "configuration_id": (
                    configuration.configuration_id
                ),
                "configuration_version": (
                    configuration.version
                ),
                "path": (
                    configuration.path.value
                ),
                "job": (
                    configuration.job.value
                ),
                "behavior_weight_used": (
                    observed.behavior_weight_used
                ),
                "history_weight_used": (
                    observed.history_weight_used
                ),
                "maximum_predictive_influence": (
                    self.maximum_predictive_influence
                ),
                "state": "available",
            },
        )


# ============================================================
# DEFAULT ADAPTIVE EVIDENCE ENGINE
# ============================================================

DEFAULT_ADAPTIVE_EVIDENCE_ENGINE = (
    AdaptiveEvidenceEngine()
)


# ============================================================
# UNRESOLVED MODEL QUESTIONS
# ============================================================

# TODO-MODEL?:
# Freeze role-specific signed behavioral-action values e_A,k.
#
# Examples requiring formal mapping include:
#     save / follow
#     introduction request
#     return visit
#     meaningful review
#     explicit rejection
#     other deliberate actions
#
# Passive exposure must not automatically count as positive
# evidence.


# TODO-MODEL?:
# Freeze similarity / relevance functions:
#
#     s_k,B,G
#     u_j,B,G
#
# These determine how strongly prior behavior or historical
# outcomes relate to the current candidate and goal.


# TODO-MODEL?:
# Freeze role- and goal-specific behavioral half-lives h_A,G.


# TODO-MODEL?:
# Freeze role- and goal-specific historical half-lives h^H_A,G.


# TODO-MODEL?:
# Define precisely how n_eff is calculated.
#
# Repeated interactions with the same candidate must not be
# treated as fully independent observations. Diversity, recency,
# similarity, and informational value may affect n_eff.


# TODO-MODEL?:
# Freeze maturity thresholds n* for each applicable role / goal.


# TODO-MODEL?:
# The current baseline uses:
#
#     E = 0.40 B + 0.60 H
#
# and:
#
#     lambda_max = 0.30
#
# These are provisional versioned calibration parameters.
# Move them into path/job configuration when final configuration
# parameter ownership is frozen.


# TODO-MODEL?:
# Confirm whether any separately validated future predictive
# model may create Adaptive Evidence without observed evidence.
#
# Current baseline intentionally prohibits this:
#
#     E = N/A  =>  D = N/A