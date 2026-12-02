"""
Raymoch Investment Matching Engine
===================================

Implementation Block: CONF-001
Module: matching_engine.confidence.match_confidence

Purpose:
    Implements the Match Confidence framework for a completed
    directional Match Score.

Architecture Mapping:
    S10 - Match Confidence

Conceptual Definition:
    Q^(v)_(A -> B, G)(t) in [0, 1]

Match Confidence represents the amount and reliability of
information supporting a directional Match Score.

Architectural Principle:
    Match Score != Match Confidence

    M answers:
        How strong is the estimated investment relationship?

    Q answers:
        How much reliable information supports that estimate?

Responsibilities:
    - represent confidence-relevant evidence dimensions;
    - validate confidence dimensions on [0, 1];
    - execute a configured confidence calculator;
    - preserve confidence-calculation traceability;
    - keep Match Confidence mathematically separate from
      the numerical Match Score.

Potential Confidence Dimensions:
    - Compatibility coverage / completeness;
    - Business Trust availability and currency where applicable;
    - Adaptive Evidence maturity;
    - behavioral evidence diversity / independence;
    - historical evidence quality;
    - contextual reliability;
    - predictive confidence / validation quality.

Architectural Boundary:
    This module does NOT:
        - alter the Match Score;
        - calculate Compatibility;
        - calculate CTI or ATS;
        - calculate Adaptive Evidence;
        - determine eligibility;
        - calculate reverse-direction Match Scores;
        - calculate Mutual Fit;
        - determine rankings or platform privileges.

Important:
    Low Match Confidence must not silently become a hidden
    Match Score penalty.

    Any numerical adjustment caused by incomplete information
    must occur explicitly in the appropriate scoring component,
    not by modifying M through Q.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Mapping

from matching_engine.config import (
    ConfidenceRule,
    MatchingConfiguration,
)

from matching_engine.scoring import (
    DirectionalScoreResult,
)


# ============================================================
# EXCEPTIONS
# ============================================================

class MatchConfidenceError(RuntimeError):
    """
    Base exception for Match Confidence calculation.
    """


class ConfidenceConfigurationError(
    MatchConfidenceError
):
    """
    Raised when the active confidence configuration cannot
    support a valid confidence calculation.
    """


class ConfidenceCalculatorNotFoundError(
    MatchConfidenceError
):
    """
    Raised when configuration references a confidence calculator
    that has not been registered.
    """


class ConfidenceInputError(
    MatchConfidenceError
):
    """
    Raised when confidence-relevant inputs are structurally
    inconsistent or invalid.
    """


class ConfidenceValueError(
    MatchConfidenceError
):
    """
    Raised when a calculated confidence value lies outside [0, 1].
    """


# ============================================================
# CONFIDENCE DIMENSION
# ============================================================

@dataclass(frozen=True, slots=True)
class ConfidenceDimension:
    """
    One dimension of evidentiary support used by Match Confidence.

    value:
        Normalized confidence / quality value in [0, 1].

        None means no numerical value is currently available.

    applicable:
        Whether the dimension belongs to the active directional
        confidence model.

    This structure preserves the distinction between:

        not applicable

    and:

        applicable but unavailable.
    """

    dimension_id: str

    value: float | None

    applicable: bool = True

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:

        if not self.dimension_id:
            raise ConfidenceInputError(
                "Confidence dimension_id cannot be empty."
            )

        if (
            self.value is not None
            and not 0.0 <= self.value <= 1.0
        ):
            raise ConfidenceValueError(
                "Confidence dimension "
                f"'{self.dimension_id}' must lie within [0, 1]. "
                f"Received {self.value}."
            )

        if (
            not self.applicable
            and self.value is not None
        ):
            raise ConfidenceInputError(
                "A Not Applicable confidence dimension must not "
                "contain a numerical value."
            )

    @property
    def available(self) -> bool:
        """
        True only when the dimension is applicable and numerical.
        """

        return (
            self.applicable
            and self.value is not None
        )

    @property
    def missing_applicable(self) -> bool:
        """
        True when the dimension applies but no numerical value
        is available.
        """

        return (
            self.applicable
            and self.value is None
        )

    @property
    def not_applicable(self) -> bool:
        """
        True when the dimension does not belong to the active
        confidence model.
        """

        return not self.applicable


# ============================================================
# MATCH CONFIDENCE INPUTS
# ============================================================

@dataclass(frozen=True, slots=True)
class MatchConfidenceInputs:
    """
    Confidence-relevant state for one directional Match Score.

    The named fields correspond to evidence-quality dimensions
    explicitly identified by the Matching Engine specification.

    Additional future dimensions may be supplied through
    extra_dimensions without changing the fundamental interface.
    """

    compatibility_coverage: float | None = None

    trust_quality: float | None = None

    trust_applicable: bool = False

    evidence_maturity: float | None = None

    behavioral_quality: float | None = None

    historical_quality: float | None = None

    contextual_quality: float | None = None

    predictive_confidence: float | None = None

    extra_dimensions: Mapping[
        str,
        float | None,
    ] = field(
        default_factory=dict
    )

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        """
        Validate every supplied numerical confidence dimension.
        """

        standard_values = {
            "compatibility_coverage": (
                self.compatibility_coverage
            ),
            "trust_quality": (
                self.trust_quality
            ),
            "evidence_maturity": (
                self.evidence_maturity
            ),
            "behavioral_quality": (
                self.behavioral_quality
            ),
            "historical_quality": (
                self.historical_quality
            ),
            "contextual_quality": (
                self.contextual_quality
            ),
            "predictive_confidence": (
                self.predictive_confidence
            ),
        }

        for name, value in standard_values.items():

            self._validate_optional_value(
                name=name,
                value=value,
            )

        for name, value in self.extra_dimensions.items():

            if not name:
                raise ConfidenceInputError(
                    "Extra confidence dimension IDs cannot "
                    "be empty."
                )

            self._validate_optional_value(
                name=name,
                value=value,
            )

        if (
            not self.trust_applicable
            and self.trust_quality is not None
        ):
            raise ConfidenceInputError(
                "trust_quality was supplied even though "
                "trust_applicable=False."
            )

    @staticmethod
    def _validate_optional_value(
        *,
        name: str,
        value: float | None,
    ) -> None:

        if value is None:
            return

        if not 0.0 <= value <= 1.0:
            raise ConfidenceValueError(
                f"{name} must lie within [0, 1]. "
                f"Received {value}."
            )

    # --------------------------------------------------------
    # DIMENSION REPRESENTATION
    # --------------------------------------------------------

    def dimensions(
        self,
    ) -> tuple[ConfidenceDimension, ...]:
        """
        Convert the confidence-input structure into normalized
        dimension objects.
        """

        dimensions: list[
            ConfidenceDimension
        ] = [
            ConfidenceDimension(
                dimension_id="compatibility_coverage",
                value=self.compatibility_coverage,
                applicable=True,
            ),

            ConfidenceDimension(
                dimension_id="trust_quality",
                value=(
                    self.trust_quality
                    if self.trust_applicable
                    else None
                ),
                applicable=self.trust_applicable,
            ),

            ConfidenceDimension(
                dimension_id="evidence_maturity",
                value=self.evidence_maturity,
                applicable=True,
            ),

            ConfidenceDimension(
                dimension_id="behavioral_quality",
                value=self.behavioral_quality,
                applicable=True,
            ),

            ConfidenceDimension(
                dimension_id="historical_quality",
                value=self.historical_quality,
                applicable=True,
            ),

            ConfidenceDimension(
                dimension_id="contextual_quality",
                value=self.contextual_quality,
                applicable=True,
            ),

            ConfidenceDimension(
                dimension_id="predictive_confidence",
                value=self.predictive_confidence,
                applicable=True,
            ),
        ]

        for dimension_id, value in (
            self.extra_dimensions.items()
        ):

            dimensions.append(
                ConfidenceDimension(
                    dimension_id=dimension_id,
                    value=value,
                    applicable=True,
                )
            )

        return tuple(
            dimensions
        )


# ============================================================
# MATCH CONFIDENCE RESULT
# ============================================================

@dataclass(frozen=True, slots=True)
class MatchConfidenceResult:
    """
    Completed S10 Match Confidence result.
    """

    value: float

    calculator: str

    configuration_id: str

    configuration_version: str

    score_snapshot_id: str

    dimensions_used: tuple[
        ConfidenceDimension,
        ...
    ]

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:

        if not 0.0 <= self.value <= 1.0:
            raise ConfidenceValueError(
                "Match Confidence must lie within [0, 1]. "
                f"Received {self.value}."
            )

    @property
    def confidence(self) -> float:
        """
        Human-readable alias for Q.
        """

        return self.value


# ============================================================
# CONFIDENCE CALCULATOR TYPE
# ============================================================

ConfidenceCalculator = Callable[
    [
        MatchConfidenceInputs,
        DirectionalScoreResult,
        MatchingConfiguration,
        ConfidenceRule,
    ],
    MatchConfidenceResult,
]


# ============================================================
# CONFIDENCE CALCULATOR REGISTRY
# ============================================================

class ConfidenceCalculatorRegistry:
    """
    Registry mapping versioned configuration calculator IDs to
    executable Match Confidence functions.
    """

    def __init__(self) -> None:

        self._calculators: dict[
            str,
            ConfidenceCalculator,
        ] = {}

    # --------------------------------------------------------
    # REGISTER
    # --------------------------------------------------------

    def register(
        self,
        name: str,
        calculator: ConfidenceCalculator,
        *,
        replace: bool = False,
    ) -> None:
        """
        Register one Match Confidence calculator.
        """

        if not name:
            raise ValueError(
                "Confidence calculator name cannot be empty."
            )

        if (
            name in self._calculators
            and not replace
        ):
            raise ValueError(
                "Confidence calculator already registered: "
                f"{name}"
            )

        self._calculators[name] = calculator

    # --------------------------------------------------------
    # GET
    # --------------------------------------------------------

    def get(
        self,
        name: str,
    ) -> ConfidenceCalculator:
        """
        Retrieve a registered Match Confidence calculator.
        """

        try:
            return self._calculators[name]

        except KeyError as exc:
            raise ConfidenceCalculatorNotFoundError(
                "No Match Confidence calculator registered for "
                f"identifier '{name}'."
            ) from exc

    # --------------------------------------------------------
    # CONTAINS
    # --------------------------------------------------------

    def contains(
        self,
        name: str,
    ) -> bool:
        """
        Return whether a calculator is registered.
        """

        return name in self._calculators

    # --------------------------------------------------------
    # COUNT
    # --------------------------------------------------------

    def __len__(
        self,
    ) -> int:

        return len(
            self._calculators
        )


# ============================================================
# MATCH CONFIDENCE ENGINE
# ============================================================

class MatchConfidenceEngine:
    """
    Executes S10 without altering the directional Match Score.

    The exact confidence function is selected through the active
    versioned MatchingConfiguration.
    """

    def __init__(
        self,
        calculator_registry: (
            ConfidenceCalculatorRegistry | None
        ) = None,
    ) -> None:

        self.calculator_registry = (
            calculator_registry
            if calculator_registry is not None
            else DEFAULT_CONFIDENCE_CALCULATORS
        )

    # --------------------------------------------------------
    # CALCULATE
    # --------------------------------------------------------

    def calculate(
        self,
        *,
        inputs: MatchConfidenceInputs,
        directional_score: DirectionalScoreResult,
        configuration: MatchingConfiguration,
    ) -> MatchConfidenceResult:
        """
        Calculate directional Match Confidence Q.

        This function deliberately does not modify:

            directional_score.value

        under any circumstance.
        """

        rule = configuration.confidence

        if not rule.enabled:
            raise ConfidenceConfigurationError(
                "Match Confidence is disabled for the active "
                "MatchingConfiguration."
            )

        self._validate_score_configuration(
            directional_score=directional_score,
            configuration=configuration,
        )

        calculator = (
            self.calculator_registry.get(
                rule.calculator
            )
        )

        result = calculator(
            inputs,
            directional_score,
            configuration,
            rule,
        )

        self._validate_result(
            result=result,
            rule=rule,
            configuration=configuration,
            directional_score=directional_score,
        )

        return result

    # ========================================================
    # SCORE / CONFIGURATION VALIDATION
    # ========================================================

    @staticmethod
    def _validate_score_configuration(
        *,
        directional_score: DirectionalScoreResult,
        configuration: MatchingConfiguration,
    ) -> None:
        """
        Ensure Q is calculated for the same versioned model that
        produced M.
        """

        if (
            directional_score.configuration_id
            != configuration.configuration_id
        ):
            raise ConfidenceConfigurationError(
                "Directional Match Score configuration ID does "
                "not match the confidence configuration."
            )

        if (
            directional_score.configuration_version
            != configuration.version
        ):
            raise ConfidenceConfigurationError(
                "Directional Match Score configuration version "
                "does not match the confidence configuration."
            )

    # ========================================================
    # RESULT VALIDATION
    # ========================================================

    @staticmethod
    def _validate_result(
        *,
        result: MatchConfidenceResult,
        rule: ConfidenceRule,
        configuration: MatchingConfiguration,
        directional_score: DirectionalScoreResult,
    ) -> None:
        """
        Protect confidence-calculation traceability.
        """

        if result.calculator != rule.calculator:
            raise ConfidenceConfigurationError(
                "Confidence calculator identity mismatch."
            )

        if (
            result.configuration_id
            != configuration.configuration_id
        ):
            raise ConfidenceConfigurationError(
                "Confidence result configuration ID mismatch."
            )

        if (
            result.configuration_version
            != configuration.version
        ):
            raise ConfidenceConfigurationError(
                "Confidence result configuration version mismatch."
            )

        if (
            result.score_snapshot_id
            != directional_score.snapshot_id
        ):
            raise ConfidenceInputError(
                "Confidence result snapshot does not match the "
                "directional Match Score snapshot."
            )


# ============================================================
# RESULT CONSTRUCTION HELPER
# ============================================================

def build_confidence_result(
    *,
    value: float,
    calculator: str,
    inputs: MatchConfidenceInputs,
    directional_score: DirectionalScoreResult,
    configuration: MatchingConfiguration,
    metadata: Mapping[str, Any] | None = None,
) -> MatchConfidenceResult:
    """
    Standard helper for registered confidence calculators.
    """

    return MatchConfidenceResult(
        value=float(
            value
        ),

        calculator=calculator,

        configuration_id=(
            configuration.configuration_id
        ),

        configuration_version=(
            configuration.version
        ),

        score_snapshot_id=(
            directional_score.snapshot_id
        ),

        dimensions_used=tuple(
            dimension
            for dimension in inputs.dimensions()
            if dimension.available
        ),

        metadata=(
            metadata
            if metadata is not None
            else {}
        ),
    )


# ============================================================
# DEFAULT CONFIDENCE CALCULATOR REGISTRY
# ============================================================

DEFAULT_CONFIDENCE_CALCULATORS = (
    ConfidenceCalculatorRegistry()
)


# ============================================================
# DEFAULT MATCH CONFIDENCE ENGINE
# ============================================================

DEFAULT_MATCH_CONFIDENCE_ENGINE = (
    MatchConfidenceEngine(
        calculator_registry=(
            DEFAULT_CONFIDENCE_CALCULATORS
        )
    )
)


# ============================================================
# UNRESOLVED MODEL QUESTIONS
# ============================================================

# TODO-MODEL?:
# Freeze the precise directional Match Confidence function:
#
#     Q = Phi(q_C, q_T, m, q_H, q_P, ...)
#
# The documentation identifies candidate confidence dimensions
# but intentionally leaves Phi provisional.
#
# Do NOT invent numerical confidence weights merely to make the
# calculator executable.


# TODO-MODEL?:
# Freeze which confidence dimensions are applicable to each:
#
#     Path A
#     Path B
#     Path C-I
#     Path C-IP
#     Path D1
#     Path D2
#     Path E
#     Path F


# TODO-MODEL?:
# Define Compatibility coverage / completeness q_C precisely.


# TODO-MODEL?:
# Define Trust-quality / currency q_T where Business Trust
# applies.


# TODO-MODEL?:
# Define historical evidence quality q_H and behavioral
# diversity / independence quality.


# TODO-MODEL?:
# Determine whether predictive confidence q_P should enter Match
# Confidence directly when prediction contributes to D, and how
# predictive-model validation quality should be represented.


# TODO-MODEL?:
# Define confidence thresholds for downstream match-related
# treatment.
#
# Such thresholds must not alter the numerical Match Score.


# TODO-CODE:
# Register the calculator identified by:
#
#     "default_confidence"
#
# only after the Match Confidence function Phi and its versioned
# parameters are frozen.