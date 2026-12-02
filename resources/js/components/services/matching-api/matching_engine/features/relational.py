"""
Raymoch Investment Matching Engine
===================================

Implementation Block: FEAT-001
Module: matching_engine.features.relational

Purpose:
    Implements the S07 relationship-specific feature-construction
    framework used by the Matching Engine.

Architecture Mapping:
    S07 - Relational Feature Construction

Applicable Paths:
    A, B, C-I, C-IP, D1, D2, E, F

Responsibilities:
    - execute relational-feature calculators declared by the
      active MatchingConfiguration;
    - transform resolved source-level information into
      relationship-specific feature values;
    - preserve feature identity, value, calculator identity,
      and traceability metadata;
    - validate that feature values remain on the normalized
      0-100 scale;
    - keep source inputs separate from relationally derived values.

Examples of relational features:
    - SectorFit(A, B)
    - TicketFit(A, B)
    - InstrumentFit(A, B)
    - GeographicFit(A, B)
    - StageFit(A, B)

Architectural Boundary:
    This module does NOT:
        - retrieve source data;
        - modify source-owned values;
        - calculate CTI or ATS;
        - determine eligibility;
        - apply hard constraints;
        - calculate the final Compatibility component;
        - calculate Business Trust;
        - calculate Adaptive Evidence;
        - calculate the directional Match Score.

Important:
    Source-Level Variable != Relational Feature

    For example:

        investor.sector_interests
        business.sector

    are source-level values.

    SectorFit(investor, business)

    is a relational feature produced by this layer.

Implementation Status:
    This module provides the feature-execution infrastructure.

    Exact feature-mapping functions are registered separately
    only when their mathematical definitions have been established
    by the versioned Matching Engine model. No undocumented mapping
    is silently invented here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Mapping

from matching_engine.config import (
    MatchingConfiguration,
    RelationalFeatureRule,
)

from matching_engine.domain import (
    InputState,
    MatchingInputSnapshot,
)


# ============================================================
# EXCEPTIONS
# ============================================================

class RelationalFeatureError(RuntimeError):
    """
    Base exception for relational-feature construction errors.
    """


class FeatureCalculatorNotFoundError(RelationalFeatureError):
    """
    Raised when a MatchingConfiguration references a feature
    calculator that has not been registered.
    """


class FeatureInputError(RelationalFeatureError):
    """
    Raised when a relational feature cannot be calculated because
    an explicitly required source input is unavailable.

    Normally S05 should resolve this condition before S07.
    """


class FeatureValueError(RelationalFeatureError):
    """
    Raised when a relational-feature calculator produces a value
    outside the normalized 0-100 feature scale.
    """


# ============================================================
# RELATIONAL FEATURE VALUE
# ============================================================

@dataclass(frozen=True, slots=True)
class RelationalFeatureValue:
    """
    One calculated relationship-specific feature.

    The value represents relational fit on the normalized
    0-100 scale.

    It is not a stored participant property.
    """

    feature_id: str

    value: float

    calculator: str

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        """
        Validate feature identity and normalized value.
        """

        if not self.feature_id:
            raise FeatureValueError(
                "Relational feature_id cannot be empty."
            )

        if not 0.0 <= self.value <= 100.0:
            raise FeatureValueError(
                "Relational feature values must remain within "
                f"[0, 100]. Received {self.value} for "
                f"feature '{self.feature_id}'."
            )


# ============================================================
# RELATIONAL FEATURE SET
# ============================================================

@dataclass(frozen=True, slots=True)
class RelationalFeatureSet:
    """
    Complete S07 feature state produced for one directional
    matching calculation.

    The feature set is directional and belongs to the current
    matching relationship, not permanently to either participant.
    """

    features: tuple[RelationalFeatureValue, ...] = ()

    # --------------------------------------------------------
    # GET FEATURE
    # --------------------------------------------------------

    def get(
        self,
        feature_id: str,
    ) -> RelationalFeatureValue | None:
        """
        Return one relational feature by feature ID.
        """

        for feature in self.features:

            if feature.feature_id == feature_id:
                return feature

        return None

    # --------------------------------------------------------
    # GET SCORE
    # --------------------------------------------------------

    def get_value(
        self,
        feature_id: str,
        default: float | None = None,
    ) -> float | None:
        """
        Return only the numerical value of a feature.
        """

        feature = self.get(feature_id)

        if feature is None:
            return default

        return feature.value

    # --------------------------------------------------------
    # CONTAINS
    # --------------------------------------------------------

    def contains(
        self,
        feature_id: str,
    ) -> bool:
        """
        Return whether the feature set contains a feature.
        """

        return self.get(feature_id) is not None

    # --------------------------------------------------------
    # VALUES AS DICTIONARY
    # --------------------------------------------------------

    def as_dict(
        self,
    ) -> dict[str, float]:
        """
        Return a simple feature_id -> score mapping.

        Useful for Compatibility construction and later
        explanation generation.
        """

        return {
            feature.feature_id: feature.value
            for feature in self.features
        }

    # --------------------------------------------------------
    # COUNT
    # --------------------------------------------------------

    def __len__(
        self,
    ) -> int:

        return len(self.features)


# ============================================================
# FEATURE CALCULATOR TYPE
# ============================================================

RelationalFeatureCalculator = Callable[
    [MatchingInputSnapshot, RelationalFeatureRule],
    RelationalFeatureValue,
]


# ============================================================
# FEATURE CALCULATOR REGISTRY
# ============================================================

class RelationalFeatureCalculatorRegistry:
    """
    Registry of executable relational-feature calculators.

    Configuration stores calculator identifiers as strings.

    This registry maps those stable identifiers to Python
    implementations.
    """

    def __init__(self) -> None:

        self._calculators: dict[
            str,
            RelationalFeatureCalculator,
        ] = {}

    # --------------------------------------------------------
    # REGISTER
    # --------------------------------------------------------

    def register(
        self,
        name: str,
        calculator: RelationalFeatureCalculator,
        *,
        replace: bool = False,
    ) -> None:
        """
        Register one relational-feature calculator.
        """

        if not name:
            raise ValueError(
                "Relational-feature calculator name "
                "cannot be empty."
            )

        if (
            name in self._calculators
            and not replace
        ):
            raise ValueError(
                "Relational-feature calculator already "
                f"registered: {name}"
            )

        self._calculators[name] = calculator

    # --------------------------------------------------------
    # GET
    # --------------------------------------------------------

    def get(
        self,
        name: str,
    ) -> RelationalFeatureCalculator:
        """
        Return a registered relational-feature calculator.
        """

        try:
            return self._calculators[name]

        except KeyError as exc:
            raise FeatureCalculatorNotFoundError(
                "No relational-feature calculator registered "
                f"for identifier '{name}'."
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

        return len(self._calculators)


# ============================================================
# SOURCE-INPUT ACCESS
# ============================================================

def require_available_input(
    snapshot: MatchingInputSnapshot,
    input_name: str,
) -> Any:
    """
    Retrieve one source-level value required by a relational
    feature calculator.

    Only AVAILABLE source inputs are returned.

    Missing Applicable and Not Applicable remain distinct from
    an actual numerical or categorical value.
    """

    resolved_input = snapshot.get_input(
        input_name
    )

    if resolved_input is None:
        raise FeatureInputError(
            "Relational feature requires source input "
            f"'{input_name}', but it is absent from the "
            "MatchingInputSnapshot."
        )

    if (
        resolved_input.state
        != InputState.AVAILABLE
    ):
        raise FeatureInputError(
            "Relational feature requires AVAILABLE source input "
            f"'{input_name}', but its state is "
            f"'{resolved_input.state.value}'."
        )

    return resolved_input.value


# ============================================================
# SCORE NORMALIZATION GUARD
# ============================================================

def validate_feature_score(
    value: int | float,
    *,
    feature_id: str,
) -> float:
    """
    Validate and normalize a calculated relational-feature
    value to float.

    This function does NOT transform an arbitrary raw value
    into a score.

    It only verifies that an already calculated relational
    feature lies inside the required 0-100 range.
    """

    numeric_value = float(value)

    if not 0.0 <= numeric_value <= 100.0:
        raise FeatureValueError(
            "Relational feature "
            f"'{feature_id}' must be within [0, 100]. "
            f"Received {numeric_value}."
        )

    return numeric_value


# ============================================================
# FEATURE CONSTRUCTION HELPER
# ============================================================

def build_feature_value(
    *,
    rule: RelationalFeatureRule,
    value: int | float,
    metadata: Mapping[str, Any] | None = None,
) -> RelationalFeatureValue:
    """
    Construct a validated RelationalFeatureValue from the
    output of a feature calculator.

    Calculators may use this helper to standardize output.
    """

    normalized_value = validate_feature_score(
        value,
        feature_id=rule.feature_id,
    )

    return RelationalFeatureValue(
        feature_id=rule.feature_id,
        value=normalized_value,
        calculator=rule.calculator,
        metadata=(
            metadata
            if metadata is not None
            else {}
        ),
    )


# ============================================================
# RELATIONAL FEATURE ENGINE
# ============================================================

class RelationalFeatureEngine:
    """
    Executes S07 relational-feature construction using the
    active MatchingConfiguration.

    The engine does not decide which features belong to the
    relationship.

    That responsibility belongs to the versioned configuration.
    """

    def __init__(
        self,
        calculator_registry: (
            RelationalFeatureCalculatorRegistry | None
        ) = None,
    ) -> None:

        self.calculator_registry = (
            calculator_registry
            if calculator_registry is not None
            else DEFAULT_RELATIONAL_FEATURE_CALCULATORS
        )

    # --------------------------------------------------------
    # CALCULATE
    # --------------------------------------------------------

    def calculate(
        self,
        snapshot: MatchingInputSnapshot,
        configuration: MatchingConfiguration,
    ) -> RelationalFeatureSet:
        """
        Calculate all enabled relational features required by
        the active directional configuration.

        Returns:
            RelationalFeatureSet

        If no relational features are currently registered in
        the configuration, an empty feature set is returned.
        """

        enabled_rules = tuple(
            rule
            for rule in configuration.relational_features
            if rule.enabled
        )

        if not enabled_rules:
            return RelationalFeatureSet(
                features=()
            )

        calculated_features: list[
            RelationalFeatureValue
        ] = []

        for rule in enabled_rules:

            self._validate_required_inputs(
                snapshot=snapshot,
                rule=rule,
            )

            calculator = (
                self.calculator_registry.get(
                    rule.calculator
                )
            )

            feature = calculator(
                snapshot,
                rule,
            )

            self._validate_calculator_result(
                rule=rule,
                feature=feature,
            )

            calculated_features.append(
                feature
            )

        self._validate_unique_feature_ids(
            calculated_features
        )

        return RelationalFeatureSet(
            features=tuple(
                calculated_features
            )
        )

    # --------------------------------------------------------
    # REQUIRED INPUT VALIDATION
    # --------------------------------------------------------

    @staticmethod
    def _validate_required_inputs(
        snapshot: MatchingInputSnapshot,
        rule: RelationalFeatureRule,
    ) -> None:
        """
        Defensively confirm that all source inputs explicitly
        required by a feature rule are AVAILABLE.

        Normally S05 should have already resolved these states.
        """

        for input_name in rule.required_inputs:

            require_available_input(
                snapshot=snapshot,
                input_name=input_name,
            )

    # --------------------------------------------------------
    # RESULT VALIDATION
    # --------------------------------------------------------

    @staticmethod
    def _validate_calculator_result(
        *,
        rule: RelationalFeatureRule,
        feature: RelationalFeatureValue,
    ) -> None:
        """
        Ensure a calculator returns the feature it was asked
        to construct.

        This protects configuration/calculator traceability.
        """

        if feature.feature_id != rule.feature_id:
            raise RelationalFeatureError(
                "Relational-feature calculator returned "
                f"feature_id='{feature.feature_id}' while "
                f"configuration requested "
                f"feature_id='{rule.feature_id}'."
            )

        if feature.calculator != rule.calculator:
            raise RelationalFeatureError(
                "Relational-feature calculator identity mismatch "
                f"for feature '{rule.feature_id}'. "
                f"Expected '{rule.calculator}', "
                f"received '{feature.calculator}'."
            )

    # --------------------------------------------------------
    # FEATURE-ID UNIQUENESS
    # --------------------------------------------------------

    @staticmethod
    def _validate_unique_feature_ids(
        features: Iterable[RelationalFeatureValue],
    ) -> None:
        """
        Prevent duplicate relational-feature outputs.
        """

        feature_ids = [
            feature.feature_id
            for feature in features
        ]

        if (
            len(feature_ids)
            != len(set(feature_ids))
        ):
            raise RelationalFeatureError(
                "Relational Feature Engine produced duplicate "
                "feature IDs."
            )


# ============================================================
# DEFAULT FEATURE-CALCULATOR REGISTRY
# ============================================================

DEFAULT_RELATIONAL_FEATURE_CALCULATORS = (
    RelationalFeatureCalculatorRegistry()
)


# ============================================================
# DEFAULT RELATIONAL FEATURE ENGINE
# ============================================================

DEFAULT_RELATIONAL_FEATURE_ENGINE = (
    RelationalFeatureEngine(
        calculator_registry=(
            DEFAULT_RELATIONAL_FEATURE_CALCULATORS
        )
    )
)







# ============================================================
# UNRESOLVED RELATIONAL FEATURE MAPPINGS
# ============================================================

# TODO-MODEL?:
# Define the deterministic SectorFit(A, B) mapping from
# resolved sector / thematic source information to [0, 100].
#
# The architecture establishes SectorFit as a relational feature,
# but the exact partial-match scoring mapping is not yet frozen.


# TODO-MODEL?:
# Define the deterministic TicketFit(A, B) mapping from
# investor ticket range and requested capital / investment amount
# to [0, 100].
#
# Need to determine treatment of:
#     - amount inside range
#     - amount near range boundary
#     - amount outside range
#     - overlapping ranges


# TODO-MODEL?:
# Define the deterministic InstrumentFit(A, B) mapping from
# preferred / accepted financial instruments to [0, 100].
#
# Need to determine treatment of:
#     - exact instrument match
#     - multiple acceptable instruments
#     - partial compatibility
#     - incompatible instruments


# TODO-MODEL?:
# Define the deterministic GeographicFit(A, B) mapping from
# geographic preferences / mandates and candidate geography
# to [0, 100].
#
# Need to determine treatment of:
#     - exact country match
#     - regional match
#     - multi-country mandate
#     - unrestricted geography


# TODO-MODEL?:
# Define the deterministic StageFit(A, B) mapping from
# preferred investment stage and Business / venture stage
# to [0, 100].
#
# Need to determine treatment of:
#     - exact stage match
#     - adjacent stages
#     - multi-stage preferences
#     - incompatible stages


# TODO-MODEL?:
# Define the relational feature corresponding to the documented
# investment mandate / objective / risk-alignment factor used in
# Investor -> Business Compatibility.
#
# The current documentation gives this factor a 20% compatibility
# weight but the exact feature name and deterministic mapping
# still need to be frozen.