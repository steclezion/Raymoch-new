"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.inference.compatibility.compatibility

Purpose:
    Constructs the standardized Compatibility score C from the
    goal-specific applicable deterministic relationship features.

Architecture:

    Sector Fit -----------\
    Geographic Fit -------|
    Ticket Fit -----------|
    Objective Fit --------|--> Goal-Specific Feature Policy
    Instrument Fit -------|             |
    Stage Fit ------------/             v
                               Compatibility Constructor
                                         |
                                         v
                               StandardizedValue(
                                   compatibility_score
                               )

Baseline:

    Let J_G denote the relationship features applicable to
    matching goal G.

    Then:

                    sum F_j
        C =        ---------
                    |J_G|

        for j in J_G

    using equal arithmetic influence among applicable resolved
    features.

Important:
    - A valid numerical zero participates normally.
    - NOT_APPLICABLE features must not belong to J_G.
    - Required unresolved/unavailable features block C.
    - Optional UNAVAILABLE features may be excluded only when
      the goal policy explicitly permits exclusion.
    - Optional UNRESOLVED features are not silently excluded.
    - Trust, Historical Evidence, Prediction, Adaptive Evidence,
      and Hard Eligibility are not Compatibility inputs.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from matching_engine.inference.contracts import (
    StandardizedValue,
    StandardValueState,
    StandardVariable,
    available_value,
    unresolved_value,
)


# ============================================================
# CONSTANTS
# ============================================================

COMPATIBILITY_PRODUCER = (
    "matching_engine.inference.compatibility.compatibility"
)

COMPATIBILITY_METHOD_VERSION = "compatibility-v1"


COMPATIBILITY_FEATURES = frozenset(
    {
        StandardVariable.SECTOR_FIT_SCORE,
        StandardVariable.GEOGRAPHIC_FIT_SCORE,
        StandardVariable.TICKET_FIT_SCORE,
        StandardVariable.OBJECTIVE_FIT_SCORE,
        StandardVariable.INSTRUMENT_FIT_SCORE,
        StandardVariable.STAGE_FIT_SCORE,
    }
)


# ============================================================
# EXCEPTIONS
# ============================================================

class CompatibilityInputError(ValueError):
    """
    Raised when Compatibility receives an invalid goal policy
    or structurally inconsistent standardized feature input.
    """


# ============================================================
# GOAL-SPECIFIC FEATURE POLICY
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class CompatibilityFeaturePolicy:
    """
    Explicit goal-specific Compatibility feature policy.

    applicable_features:
        The feature set J_G for the current matching goal.

    optional_excludable_features:
        Applicable features that the approved goal policy
        permits Compatibility to exclude when the feature state
        is specifically UNAVAILABLE.

        These remain applicable features. They are not N/A.
        Their exclusion is an explicit model-path permission.

    policy_version:
        Version of the goal-specific applicability/input-state
        policy.
    """

    applicable_features: tuple[
        StandardVariable,
        ...
    ]

    optional_excludable_features: tuple[
        StandardVariable,
        ...
    ] = ()

    policy_version: str = "provisional-1"

    def __post_init__(self) -> None:

        if not self.applicable_features:
            raise CompatibilityInputError(
                "applicable_features must contain at least "
                "one Compatibility feature."
            )

        if (
            len(set(self.applicable_features))
            != len(self.applicable_features)
        ):
            raise CompatibilityInputError(
                "applicable_features must not contain "
                "duplicate variables."
            )

        if (
            len(set(self.optional_excludable_features))
            != len(self.optional_excludable_features)
        ):
            raise CompatibilityInputError(
                "optional_excludable_features must not "
                "contain duplicate variables."
            )

        invalid_applicable = (
            set(self.applicable_features)
            - COMPATIBILITY_FEATURES
        )

        if invalid_applicable:
            raise CompatibilityInputError(
                "Compatibility policy contains variables "
                "that are not deterministic relationship "
                "fit features."
            )

        invalid_optional = (
            set(self.optional_excludable_features)
            - set(self.applicable_features)
        )

        if invalid_optional:
            raise CompatibilityInputError(
                "Every optional excludable feature must "
                "also be an applicable feature."
            )

        if (
            not isinstance(self.policy_version, str)
            or not self.policy_version.strip()
        ):
            raise CompatibilityInputError(
                "policy_version must be a non-empty string."
            )

    @property
    def applicable_feature_set(
        self,
    ) -> frozenset[StandardVariable]:

        return frozenset(
            self.applicable_features
        )

    @property
    def optional_excludable_feature_set(
        self,
    ) -> frozenset[StandardVariable]:

        return frozenset(
            self.optional_excludable_features
        )


# ============================================================
# COMPATIBILITY CALCULATOR
# ============================================================

class CompatibilityCalculator:
    """
    Deterministic baseline Compatibility Constructor.

    This calculator consumes standardized feature values.

    It does NOT:
        - calculate Sector Fit;
        - calculate Geographic Fit;
        - calculate Ticket Fit;
        - calculate Objective Fit;
        - calculate Instrument Fit;
        - calculate Stage Fit;
        - decide goal applicability;
        - invent optional-feature exclusions;
        - include Trust;
        - include Historical Evidence;
        - include Prediction;
        - include Adaptive Evidence;
        - evaluate Hard Eligibility;
        - calculate the final Match Score.
    """

    def __init__(
        self,
        *,
        method_version: str = (
            COMPATIBILITY_METHOD_VERSION
        ),
    ) -> None:

        if (
            not isinstance(method_version, str)
            or not method_version.strip()
        ):
            raise CompatibilityInputError(
                "method_version must be a non-empty string."
            )

        self.method_version = method_version

    # ========================================================
    # INPUT VALIDATION
    # ========================================================

    @staticmethod
    def _validate_feature_mapping(
        *,
        feature_values: Mapping[
            StandardVariable,
            StandardizedValue,
        ],
    ) -> None:

        for variable, result in feature_values.items():

            if variable not in COMPATIBILITY_FEATURES:
                raise CompatibilityInputError(
                    "feature_values contains a variable that "
                    "is not a deterministic Compatibility "
                    "feature."
                )

            if not isinstance(
                result,
                StandardizedValue,
            ):
                raise CompatibilityInputError(
                    "Each Compatibility feature input must "
                    "be a StandardizedValue."
                )

            if result.variable is not variable:
                raise CompatibilityInputError(
                    "Feature mapping key does not match the "
                    "StandardizedValue variable."
                )

    # ========================================================
    # CALCULATION
    # ========================================================

    def calculate(
        self,
        *,
        feature_values: Mapping[
            StandardVariable,
            StandardizedValue,
        ],
        policy: CompatibilityFeaturePolicy,
        metadata: Mapping[str, Any] | None = None,
    ) -> StandardizedValue:
        """
        Construct Compatibility from the explicit goal-specific
        applicable feature set.
        """

        self._validate_feature_mapping(
            feature_values=feature_values
        )

        optional_excludable = (
            policy.optional_excludable_feature_set
        )

        included_values: dict[
            StandardVariable,
            float,
        ] = {}

        excluded_optional_features: list[
            StandardVariable
        ] = []

        blocking_features: dict[
            StandardVariable,
            str,
        ] = {}

        feature_states: dict[
            str,
            str,
        ] = {}

        feature_method_versions: dict[
            str,
            str,
        ] = {}

        feature_source_versions: dict[
            str,
            str | None,
        ] = {}

        # ----------------------------------------------------
        # Evaluate only the goal-specific applicable features.
        # ----------------------------------------------------

        for variable in policy.applicable_features:

            result = feature_values.get(
                variable
            )

            # ------------------------------------------------
            # Missing standardized feature record.
            #
            # Missing is not equivalent to optional unavailable.
            # ------------------------------------------------

            if result is None:

                blocking_features[
                    variable
                ] = "MISSING_STANDARDIZED_VALUE"

                continue

            feature_states[
                variable.value
            ] = result.state.value

            feature_method_versions[
                variable.value
            ] = result.method_version

            feature_source_versions[
                variable.value
            ] = result.source_version

            # ------------------------------------------------
            # AVAILABLE
            #
            # Zero is intentionally retained.
            # ------------------------------------------------

            if (
                result.state
                is StandardValueState.AVAILABLE
            ):

                if result.value is None:
                    raise CompatibilityInputError(
                        "AVAILABLE Compatibility feature "
                        "contains no value."
                    )

                if isinstance(
                    result.value,
                    tuple,
                ):
                    raise CompatibilityInputError(
                        "Compatibility feature values must "
                        "be scalar."
                    )

                included_values[
                    variable
                ] = float(result.value)

                continue

            # ------------------------------------------------
            # NOT APPLICABLE
            #
            # This is a policy/input contradiction because
            # the variable was explicitly placed in J_G.
            # ------------------------------------------------

            if (
                result.state
                is StandardValueState.NOT_APPLICABLE
            ):

                raise CompatibilityInputError(
                    f"{variable.value} is marked "
                    "NOT_APPLICABLE but is present in the "
                    "goal's applicable Compatibility set."
                )

            # ------------------------------------------------
            # OPTIONAL + UNAVAILABLE
            #
            # This is the one approved baseline exclusion
            # route.
            # ------------------------------------------------

            if (
                result.state
                is StandardValueState.UNAVAILABLE
                and variable in optional_excludable
            ):

                excluded_optional_features.append(
                    variable
                )

                continue

            # ------------------------------------------------
            # REQUIRED UNAVAILABLE OR ANY UNRESOLVED
            #
            # Compatibility cannot be calculated.
            # ------------------------------------------------

            blocking_features[
                variable
            ] = result.state.value

        # ----------------------------------------------------
        # TRACEABILITY METADATA
        # ----------------------------------------------------

        result_metadata = dict(
            metadata or {}
        )

        result_metadata.update(
            {
                "aggregation_method": (
                    "EQUAL_ARITHMETIC_MEAN"
                ),
                "applicable_feature_count": (
                    len(policy.applicable_features)
                ),
                "resolved_feature_count": (
                    len(included_values)
                ),
                "included_feature_ids": tuple(
                    variable.value
                    for variable
                    in policy.applicable_features
                    if variable in included_values
                ),
                "included_feature_values": {
                    variable.value: value
                    for variable, value
                    in included_values.items()
                },
                "excluded_optional_feature_ids": tuple(
                    variable.value
                    for variable
                    in excluded_optional_features
                ),
                "blocking_feature_states": {
                    variable.value: state
                    for variable, state
                    in blocking_features.items()
                },
                "feature_states": (
                    feature_states
                ),
                "feature_method_versions": (
                    feature_method_versions
                ),
                "feature_source_versions": (
                    feature_source_versions
                ),
            }
        )

        # ----------------------------------------------------
        # BLOCKING INPUT STATE
        # ----------------------------------------------------

        if blocking_features:

            return unresolved_value(
                variable=(
                    StandardVariable
                    .COMPATIBILITY_SCORE
                ),
                producer=COMPATIBILITY_PRODUCER,
                method_version=(
                    self.method_version
                ),
                policy_version=(
                    policy.policy_version
                ),
                metadata=result_metadata,
            )

        # ----------------------------------------------------
        # NOTHING LEFT TO AGGREGATE
        #
        # This can occur only when every applicable feature was
        # optional and unavailable.
        # ----------------------------------------------------

        if not included_values:

            result_metadata[
                "blocking_reason"
            ] = "NO_RESOLVED_APPLICABLE_FEATURES"

            return unresolved_value(
                variable=(
                    StandardVariable
                    .COMPATIBILITY_SCORE
                ),
                producer=COMPATIBILITY_PRODUCER,
                method_version=(
                    self.method_version
                ),
                policy_version=(
                    policy.policy_version
                ),
                metadata=result_metadata,
            )

        # ----------------------------------------------------
        # BASELINE ARITHMETIC MEAN
        # ----------------------------------------------------

        compatibility_score = (
            sum(included_values.values())
            / len(included_values)
        )

        return available_value(
            variable=(
                StandardVariable
                .COMPATIBILITY_SCORE
            ),
            value=compatibility_score,
            producer=COMPATIBILITY_PRODUCER,
            method_version=(
                self.method_version
            ),
            policy_version=(
                policy.policy_version
            ),
            metadata=result_metadata,
        )


# ============================================================
# DEFAULT CALCULATOR
# ============================================================

DEFAULT_COMPATIBILITY_CALCULATOR = (
    CompatibilityCalculator()
)