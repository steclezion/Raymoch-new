"""
Raymoch Investment Matching Engine
===================================

Implementation Block: SCOR-001
Module: matching_engine.scoring.aggregation

Purpose:
    Implements the mathematical aggregation functions used to
    combine applicable major scoring components into a
    directional Match Score.

Architecture Mapping:
    S09 - Directional Match Score

Applicable Components:
    C - Compatibility
    T - Business Trust
    D - Adaptive Evidence

Responsibilities:
    - resolve maturity-dependent component weights;
    - exclude legitimately Not Applicable components;
    - renormalize remaining weights when configured;
    - apply the configured aggregation method;
    - implement the provisional weighted harmonic baseline;
    - preserve component-level calculation traceability.

Architectural Boundary:
    This module does NOT:
        - resolve Matching Jobs;
        - retrieve source inputs;
        - calculate Compatibility;
        - calculate CTI or ATS;
        - calculate Adaptive Evidence;
        - determine Match Confidence;
        - calculate reverse-direction scores;
        - calculate Mutual Fit;
        - assign score bands.

Important:
    N/A != Missing != 0

    A component represented as None here means that the component
    is legitimately Not Applicable to the current calculation.

    Missing applicable information must already have been
    resolved before S09.

    A numerical zero is preserved as an actual evaluated value.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isclose
from typing import Mapping

from matching_engine.config import (
    AggregationMethod,
    MatchingConfiguration,
    ZeroComponentPolicy,
)

from matching_engine.domain import (
    ComponentType,
)



# ============================================================
# EXCEPTIONS
# ============================================================

class AggregationError(RuntimeError):
    """
    Base exception for directional Match Score aggregation.
    """


class AggregationConfigurationError(AggregationError):
    """
    Raised when the active aggregation configuration is invalid.
    """


class AggregationInputError(AggregationError):
    """
    Raised when supplied component values are inconsistent with
    the active MatchingConfiguration.
    """


class ZeroComponentAggregationError(AggregationError):
    """
    Raised when ordinary weighted-harmonic aggregation encounters
    an applicable component with a legitimate numerical value
    of zero.

    The configured zero / hard-failure policy must be resolved
    before ordinary harmonic aggregation.
    """


# ============================================================
# AGGREGATED COMPONENT
# ============================================================

@dataclass(frozen=True, slots=True)
class AggregatedComponent:
    """
    One major component participating in directional aggregation.

    configured_weight:
        Weight produced by the maturity-dependent configuration.

    normalized_weight:
        Effective weight after exclusion of legitimately N/A
        components and configured renormalization.
    """

    component: ComponentType

    value: float

    configured_weight: float

    normalized_weight: float


# ============================================================
# AGGREGATION RESULT
# ============================================================

@dataclass(frozen=True, slots=True)
class AggregationResult:
    """
    Result of major-component aggregation.
    """

    value: float

    method: AggregationMethod

    maturity: float

    components: tuple[
        AggregatedComponent,
        ...
    ]

    @property
    def component_count(self) -> int:
        """
        Number of components that actually participated.
        """

        return len(self.components)


# ============================================================
# COMPONENT VALUE VALIDATION
# ============================================================

def validate_component_value(
    component: ComponentType,
    value: float,
) -> float:
    """
    Validate one numerical major-component value.

    Major scoring components use the normalized [0, 100] scale.
    """

    try:
        numeric_value = float(value)

    except (TypeError, ValueError) as exc:
        raise AggregationInputError(
            f"{component.value} must be numerical."
        ) from exc

    if not 0.0 <= numeric_value <= 100.0:
        raise AggregationInputError(
            f"{component.value} must lie within [0, 100]. "
            f"Received {numeric_value}."
        )

    return numeric_value


# ============================================================
# MATURITY VALIDATION
# ============================================================

def validate_maturity(
    maturity: float,
) -> float:
    """
    Validate evidence maturity m on [0, 1].
    """

    try:
        numeric_maturity = float(maturity)

    except (TypeError, ValueError) as exc:
        raise AggregationInputError(
            "Evidence maturity must be numerical."
        ) from exc

    if not 0.0 <= numeric_maturity <= 1.0:
        raise AggregationInputError(
            "Evidence maturity must lie within [0, 1]. "
            f"Received {numeric_maturity}."
        )

    return numeric_maturity


# ============================================================
# APPLICABLE COMPONENT RESOLUTION
# ============================================================

def resolve_applicable_components(
    *,
    component_values: Mapping[
        ComponentType,
        float | None,
    ],
    configuration: MatchingConfiguration,
    maturity: float,
) -> tuple[AggregatedComponent, ...]:
    """
    Resolve the applicable component set for the active
    directional model.

    Rules:
        1. Every configured component must have an explicit state.
        2. Numerical values participate normally.
        3. None means legitimate N/A only when permitted.
        4. N/A components are excluded rather than set to zero.
        5. Missing applicable components are not silently
           converted to N/A.
        6. Remaining weights may be renormalized according to
           the active AggregationRule.
    """

    maturity = validate_maturity(maturity)

    participating: list[
        tuple[
            ComponentType,
            float,
            float,
        ]
    ] = []

    for rule in configuration.components:

        component = rule.component

        if component not in component_values:
            raise AggregationInputError(
                "No component state supplied for configured "
                f"component '{component.value}'."
            )

        raw_value = component_values[component]

        configured_weight = rule.weight_at(
            maturity
        )

        # ====================================================
        # LEGITIMATE N/A
        # ====================================================

        if raw_value is None:

            if not rule.allow_not_applicable:
                raise AggregationInputError(
                    f"Component '{component.value}' is required "
                    "by the active configuration and cannot be "
                    "Not Applicable."
                )

            continue

        # ====================================================
        # NUMERICAL COMPONENT
        # ====================================================

        numeric_value = validate_component_value(
            component,
            raw_value,
        )

        participating.append(
            (
                component,
                numeric_value,
                configured_weight,
            )
        )

    if not participating:
        raise AggregationInputError(
            "No applicable scoring components remain after "
            "component-state resolution."
        )

    total_weight = sum(
        configured_weight
        for _, _, configured_weight
        in participating
    )

    if isclose(
        total_weight,
        0.0,
        abs_tol=1e-12,
    ):
        raise AggregationConfigurationError(
            "Applicable scoring components have zero total weight."
        )

    # ========================================================
    # NORMALIZE AFTER N/A EXCLUSION
    # ========================================================

    if (
        configuration
        .aggregation
        .renormalize_after_exclusion
    ):

        return tuple(
            AggregatedComponent(
                component=component,
                value=value,
                configured_weight=(
                    configured_weight
                ),
                normalized_weight=(
                    configured_weight
                    / total_weight
                ),
            )
            for (
                component,
                value,
                configured_weight,
            )
            in participating
        )

    # ========================================================
    # NO RENORMALIZATION
    # ========================================================

    if not isclose(
        total_weight,
        1.0,
        rel_tol=1e-9,
        abs_tol=1e-9,
    ):
        raise AggregationConfigurationError(
            "Applicable component weights do not sum to 1.0 "
            "and renormalization is disabled. "
            f"Received total={total_weight}."
        )

    return tuple(
        AggregatedComponent(
            component=component,
            value=value,
            configured_weight=(
                configured_weight
            ),
            normalized_weight=(
                configured_weight
            ),
        )
        for (
            component,
            value,
            configured_weight,
        )
        in participating
    )


# ============================================================
# WEIGHTED ARITHMETIC MEAN
# ============================================================

def weighted_arithmetic_mean(
    components: tuple[
        AggregatedComponent,
        ...
    ],
) -> float:
    """
    Calculate:

        M = sum(w_i * x_i)

    where normalized weights sum to 1.
    """

    if not components:
        raise AggregationInputError(
            "Weighted arithmetic aggregation requires at least "
            "one component."
        )

    value = sum(
        component.normalized_weight
        * component.value
        for component in components
    )

    return max(
        0.0,
        min(
            100.0,
            value,
        ),
    )


# ============================================================
# WEIGHTED HARMONIC MEAN
# ============================================================

def weighted_harmonic_mean(
    components: tuple[
        AggregatedComponent,
        ...
    ],
) -> float:
    """
    Calculate the provisional weighted harmonic score:

                       1
        M = -------------------------
             sum_i (w_i / x_i)

    where:

        x_i > 0
        sum_i w_i = 1

    A numerical zero is NOT treated as N/A.

    An applicable zero must be resolved according to the
    configured zero-component policy before ordinary harmonic
    aggregation.
    """

    if not components:
        raise AggregationInputError(
            "Weighted harmonic aggregation requires at least "
            "one component."
        )

    for component in components:

        if isclose(
            component.value,
            0.0,
            abs_tol=1e-12,
        ):
            raise ZeroComponentAggregationError(
                "Weighted harmonic aggregation encountered "
                f"applicable component "
                f"'{component.component.value}' = 0. "
                "Resolve the configured zero-component policy "
                "before ordinary harmonic aggregation."
            )

    denominator = sum(
        component.normalized_weight
        / component.value
        for component in components
    )

    if denominator <= 0.0:
        raise AggregationError(
            "Weighted harmonic denominator must be positive."
        )

    value = 1.0 / denominator

    return max(
        0.0,
        min(
            100.0,
            value,
        ),
    )


# ============================================================
# AGGREGATION ENGINE
# ============================================================

class AggregationEngine:
    """
    Executes the aggregation method selected by the active
    MatchingConfiguration.
    """

    def calculate(
        self,
        *,
        component_values: Mapping[
            ComponentType,
            float | None,
        ],
        configuration: MatchingConfiguration,
        maturity: float,
    ) -> AggregationResult:
        """
        Resolve applicable components and calculate the
        configured directional aggregate.
        """

        maturity = validate_maturity(
            maturity
        )

        components = resolve_applicable_components(
            component_values=component_values,
            configuration=configuration,
            maturity=maturity,
        )

        method = (
            configuration
            .aggregation
            .method
        )

        # ====================================================
        # WEIGHTED HARMONIC
        # ====================================================

        if (
            method
            == AggregationMethod.WEIGHTED_HARMONIC
        ):

            # ====================================================
            # CONFIGURED ZERO-COMPONENT POLICY
            # ====================================================

            has_applicable_zero = any(
                (
                    component.normalized_weight > 0.0
                    and isclose(
                        component.value,
                        0.0,
                        abs_tol=1e-12,
                    )
                )
                for component in components
            )

            if has_applicable_zero:

                zero_policy = (
                    configuration
                    .aggregation
                    .zero_component_policy
                )

                if (
                    zero_policy
                    == ZeroComponentPolicy.SCORE_ZERO
                ):

                    value = 0.0

                elif (
                    zero_policy
                    == ZeroComponentPolicy.NO_SCORE
                ):

                    raise ZeroComponentAggregationError(
                        "The active MatchingConfiguration specifies "
                        "ZeroComponentPolicy.NO_SCORE. "
                        "No numerical directional Match Score may be "
                        "produced for this aggregation."
                    )

                else:
                    raise AggregationConfigurationError(
                        "Unsupported zero-component policy: "
                        f"{zero_policy!r}"
                    )

            else:

                value = weighted_harmonic_mean(
                    components
                )

        # ====================================================
        # WEIGHTED ARITHMETIC
        # ====================================================

        elif (
            method
            == AggregationMethod.WEIGHTED_ARITHMETIC
        ):

            value = weighted_arithmetic_mean(
                components
            )

        # ====================================================
        # UNKNOWN METHOD
        # ====================================================

        else:
            raise AggregationConfigurationError(
                "Unsupported aggregation method: "
                f"{method!r}"
            )

        return AggregationResult(
            value=value,
            method=method,
            maturity=maturity,
            components=components,
        )


# ============================================================
# DEFAULT AGGREGATION ENGINE
# ============================================================

DEFAULT_AGGREGATION_ENGINE = AggregationEngine()


# ============================================================
# UNRESOLVED MODEL QUESTIONS
# ============================================================

# TODO-MODEL?:
# Freeze the explicit zero-component treatment for each active
# MatchingConfiguration.
#
# An applicable numerical zero cannot enter ordinary harmonic
# aggregation because division by zero is undefined.
#
# The model must explicitly determine whether the relationship:
#
#     - receives Match Score 0;
#     - receives no valid Match Score;
#     - triggers another configured treatment.
#
# Do not manufacture this rule inside aggregation.py.


# TODO-MODEL?:
# Confirm whether future MatchingConfigurations may use
# aggregation methods beyond:
#
#     WEIGHTED_HARMONIC
#     WEIGHTED_ARITHMETIC


# TODO-MODEL?:
# Determine whether component-specific floors and other
# non-compensation guardrails belong:
#
#     immediately before SCOR-001
#
# or in:
#
#     a dedicated pre-aggregation guardrail module.