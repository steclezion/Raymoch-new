"""
Raymoch Investment Matching Engine
===================================

Implementation Block: COMP-001
Module: matching_engine.components.compatibility

Purpose:
    Constructs the directional Compatibility component from
    relationship-specific features produced during S07.

Architecture Mapping:
    S08-C - Compatibility Construction

Applicable Paths:
    A, B, C-I, C-IP, D1, D2, E, F

Conceptual Flow:
    Resolved Source Inputs
        ->
    Relational Features
        ->
    Directional Compatibility C(A -> B, G)

Responsibilities:
    - obtain the Compatibility component configuration;
    - obtain configured relational-feature weights;
    - validate feature-weight normalization;
    - require the configured relational features;
    - combine relational features into a normalized
      Compatibility value on [0, 100];
    - preserve feature-level contribution traceability.

Architectural Boundary:
    This module does NOT:
        - retrieve source data;
        - calculate relational feature mappings;
        - calculate CTI or ATS;
        - calculate Business Trust;
        - calculate Adaptive Evidence;
        - calculate the final Match Score;
        - calculate Match Confidence;
        - calculate Mutual Fit.

Important:
    Relational Feature != Compatibility

    Compatibility is constructed FROM relational features.

    The current deterministic baseline uses weighted arithmetic
    construction within Compatibility where configured.

    The final Match Score may later use a different aggregation
    method, such as the weighted harmonic mean.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import isclose
from typing import Any, Mapping

from matching_engine.config import (
    MatchingConfiguration,
)

from matching_engine.domain import (
    ComponentType,
)

from matching_engine.features import (
    RelationalFeatureSet,
)


# ============================================================
# EXCEPTIONS
# ============================================================

class CompatibilityError(RuntimeError):
    """
    Base exception for Compatibility construction.
    """


class CompatibilityConfigurationError(CompatibilityError):
    """
    Raised when the active MatchingConfiguration does not contain
    sufficient information to construct Compatibility.
    """


class CompatibilityInputError(CompatibilityError):
    """
    Raised when a relational feature required by the configured
    Compatibility model is unavailable.
    """


class CompatibilityValueError(CompatibilityError):
    """
    Raised when Compatibility construction produces an invalid
    value outside [0, 100].
    """


# ============================================================
# FEATURE CONTRIBUTION
# ============================================================

@dataclass(frozen=True, slots=True)
class CompatibilityContribution:
    """
    Traceable contribution of one relational feature to the
    directional Compatibility component.
    """

    feature_id: str

    feature_value: float

    weight: float

    weighted_contribution: float


# ============================================================
# COMPATIBILITY RESULT
# ============================================================

@dataclass(frozen=True, slots=True)
class CompatibilityResult:
    """
    Result of S08-C Compatibility construction.

    Compatibility remains directional and relationship-specific.
    """

    value: float

    contributions: tuple[
        CompatibilityContribution,
        ...
    ]

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        """
        Preserve the normalized Compatibility range.
        """

        if not 0.0 <= self.value <= 100.0:
            raise CompatibilityValueError(
                "Compatibility must remain within [0, 100]. "
                f"Received {self.value}."
            )

    # --------------------------------------------------------
    # CONTRIBUTION LOOKUP
    # --------------------------------------------------------

    def get_contribution(
        self,
        feature_id: str,
    ) -> CompatibilityContribution | None:
        """
        Return one feature-level Compatibility contribution.
        """

        for contribution in self.contributions:

            if contribution.feature_id == feature_id:
                return contribution

        return None


# ============================================================
# COMPATIBILITY ENGINE
# ============================================================

class CompatibilityEngine:
    """
    Constructs directional Compatibility from the relational
    feature set produced during S07.

    Feature selection and feature weights belong to the active
    versioned MatchingConfiguration.

    This class does not hard-code path-specific feature weights.
    """

    # --------------------------------------------------------
    # CALCULATE
    # --------------------------------------------------------

    def calculate(
        self,
        features: RelationalFeatureSet,
        configuration: MatchingConfiguration,
    ) -> CompatibilityResult:
        """
        Construct the directional Compatibility component.

        The active Compatibility ComponentRule must provide:

            parameters = {
                "feature_weights": {
                    "feature_id": weight,
                    ...
                }
            }

        Example only:

            {
                "sector_fit": 0.20,
                "ticket_fit": 0.20,
                ...
            }

        The actual feature set and weights are controlled by
        the versioned path configuration.
        """

        component_rule = configuration.get_component(
            ComponentType.COMPATIBILITY
        )

        if component_rule is None:
            raise CompatibilityConfigurationError(
                "The active MatchingConfiguration does not "
                "include a Compatibility component."
            )

        feature_weights = self._extract_feature_weights(
            component_rule.parameters
        )

        self._validate_feature_weights(
            feature_weights
        )

        contributions: list[
            CompatibilityContribution
        ] = []

        compatibility_value = 0.0

        for feature_id, weight in feature_weights.items():

            feature = features.get(
                feature_id
            )

            if feature is None:
                raise CompatibilityInputError(
                    "Compatibility requires relational feature "
                    f"'{feature_id}', but that feature was not "
                    "produced during S07."
                )

            contribution_value = (
                weight
                * feature.value
            )

            contributions.append(
                CompatibilityContribution(
                    feature_id=feature_id,
                    feature_value=feature.value,
                    weight=weight,
                    weighted_contribution=(
                        contribution_value
                    ),
                )
            )

            compatibility_value += (
                contribution_value
            )

        compatibility_value = (
            self._validate_compatibility_value(
                compatibility_value
            )
        )

        return CompatibilityResult(
            value=compatibility_value,
            contributions=tuple(
                contributions
            ),
            metadata={
                "configuration_id": (
                    configuration.configuration_id
                ),
                "configuration_version": (
                    configuration.version
                ),
                "path": configuration.path.value,
                "job": configuration.job.value,
                "construction_method": (
                    "weighted_arithmetic"
                ),
            },
        )

    # ========================================================
    # FEATURE-WEIGHT EXTRACTION
    # ========================================================

    @staticmethod
    def _extract_feature_weights(
        parameters: Mapping[str, Any],
    ) -> dict[str, float]:
        """
        Extract the Compatibility relational-feature weighting
        configuration.

        Missing configuration is treated as a model-definition
        problem rather than silently inventing weights.
        """

        raw_weights = parameters.get(
            "feature_weights"
        )

        if raw_weights is None:
            raise CompatibilityConfigurationError(
                "Compatibility component configuration does not "
                "define 'feature_weights'."
            )

        if not isinstance(raw_weights, dict):
            raise CompatibilityConfigurationError(
                "'feature_weights' must be a dictionary mapping "
                "feature IDs to numerical weights."
            )

        if not raw_weights:
            raise CompatibilityConfigurationError(
                "'feature_weights' cannot be empty."
            )

        feature_weights: dict[
            str,
            float
        ] = {}

        for feature_id, weight in raw_weights.items():

            if not isinstance(feature_id, str):
                raise CompatibilityConfigurationError(
                    "Compatibility feature IDs must be strings."
                )

            if not feature_id:
                raise CompatibilityConfigurationError(
                    "Compatibility feature IDs cannot be empty."
                )

            try:
                numeric_weight = float(
                    weight
                )

            except (TypeError, ValueError) as exc:
                raise CompatibilityConfigurationError(
                    "Compatibility feature weight for "
                    f"'{feature_id}' is not numerical."
                ) from exc

            feature_weights[
                feature_id
            ] = numeric_weight

        return feature_weights

    # ========================================================
    # FEATURE-WEIGHT VALIDATION
    # ========================================================

    @staticmethod
    def _validate_feature_weights(
        feature_weights: Mapping[str, float],
    ) -> None:
        """
        Require non-negative normalized feature weights.
        """

        for feature_id, weight in feature_weights.items():

            if not 0.0 <= weight <= 1.0:
                raise CompatibilityConfigurationError(
                    "Compatibility feature weight for "
                    f"'{feature_id}' must lie within [0, 1]. "
                    f"Received {weight}."
                )

        total_weight = sum(
            feature_weights.values()
        )

        if not isclose(
            total_weight,
            1.0,
            rel_tol=1e-9,
            abs_tol=1e-9,
        ):
            raise CompatibilityConfigurationError(
                "Compatibility feature weights must sum to 1.0. "
                f"Received total={total_weight}."
            )

    # ========================================================
    # COMPATIBILITY VALUE VALIDATION
    # ========================================================

    @staticmethod
    def _validate_compatibility_value(
        value: float,
    ) -> float:
        """
        Ensure Compatibility remains normalized to [0, 100].
        """

        numeric_value = float(
            value
        )

        if not 0.0 <= numeric_value <= 100.0:
            raise CompatibilityValueError(
                "Calculated Compatibility must remain within "
                f"[0, 100]. Received {numeric_value}."
            )

        return numeric_value


# ============================================================
# DEFAULT COMPATIBILITY ENGINE
# ============================================================

DEFAULT_COMPATIBILITY_ENGINE = CompatibilityEngine()


# ============================================================
# UNRESOLVED MODEL QUESTIONS
# ============================================================

# TODO-MODEL?:
# Freeze the canonical relational-feature IDs used by each
# Matching Job before production configuration is finalized.


# TODO-MODEL?:
# Investor -> Business documentation provides the initial
# Compatibility factor weights:
#
#     Sector / thematic alignment          0.20
#     Ticket / investment amount alignment 0.20
#     Mandate / objective / risk alignment 0.20
#     Geographic alignment                 0.15
#     Financial instrument alignment       0.15
#     Business-stage alignment             0.10
#
# The exact feature-mapping functions remain unresolved.


# TODO-MODEL?:
# Confirm whether the same internal Compatibility factor weights
# apply to both:
#
#     Path A - Individual Investor -> Business
#     Path B - Professional Investor -> Business
#
# or whether Path B receives an independently calibrated
# institutional Compatibility profile.


# TODO-MODEL?:
# Define the internal Compatibility feature-weight profiles for:
#
#     Path C-I
#     Path C-IP
#     Path D1
#     Path D2
#     Path E
#     Path F
#
# Do not manufacture default values.