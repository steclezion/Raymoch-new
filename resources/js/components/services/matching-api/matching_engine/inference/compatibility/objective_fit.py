"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.inference.compatibility.objective_fit

Purpose:
    Calculates the standardized Objective Fit relationship
    feature.

Architecture:
    Resolved Business Funding Objectives
                    +
    Resolved Investor Supported Funding Objectives
                    +
    Versioned Objective Compatibility Map
                    |
                    v
               Objective Fit
                    |
                    v
    StandardizedValue(
        variable=objective_fit_score
    )

Mathematical Baseline:

    Let:

        O_B = Business objectives applicable to the current
              funding request

        O_I = Investor-supported Business funding objectives

    Define:

        kappa_O(o_B, o_I) = 1

    when:
        - o_B == o_I, or
        - the versioned compatibility map explicitly defines
          the pair as compatible.

    Otherwise:

        kappa_O(o_B, o_I) = 0

    For every Business objective:

        r_O(o_B)
        =
        max over o_I in O_I of kappa_O(o_B, o_I)

    Then:

                      sum r_O(o_B)
        O_f = 100 * ----------------
                          |O_B|

Important:
    - Objective Fit is asymmetric Business-objective coverage.
    - Investor objective breadth does not reduce fit.
    - General Business objectives are not automatically current
      funding objectives.
    - Investor portfolio objectives are not automatically
      supported Business funding objectives.
    - A numerical zero is a valid AVAILABLE result.
    - Missing/unresolved objectives are not converted to zero.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Protocol

from matching_engine.inference.contracts import (
    StandardizedValue,
    StandardVariable,
    available_value,
)


# ============================================================
# CONSTANTS
# ============================================================

OBJECTIVE_FIT_PRODUCER = (
    "matching_engine.inference.compatibility.objective_fit"
)

OBJECTIVE_FIT_METHOD_VERSION = "provisional-1"


# ============================================================
# EXCEPTIONS
# ============================================================

class ObjectiveFitInputError(ValueError):
    """
    Raised when Objective Fit receives structurally invalid
    resolved objective inputs.
    """


class ObjectiveCompatibilityError(RuntimeError):
    """
    Raised when the versioned objective compatibility
    dependency fails or returns an invalid result.
    """


# ============================================================
# OBJECTIVE COMPATIBILITY CONTRACT
# ============================================================

class ObjectiveCompatibilityResolver(Protocol):
    """
    Contract for the canonical objective compatibility map.

    The Objective Fit calculator does not own or invent
    relationships between objective codes.
    """

    def is_compatible(
        self,
        *,
        business_objective: str,
        investor_objective: str,
    ) -> bool:
        """
        Return True when the canonical compatibility map
        defines the Business and Investor objectives as an
        approved compatible relationship.
        """
        ...


# ============================================================
# INPUT CONTRACT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class ObjectiveFitInputs:
    """
    Resolved inputs for one Objective Fit calculation.

    business_funding_objectives:
        Canonical objectives applicable to the current
        Business funding request.

    investor_supported_objectives:
        Canonical Business-funding objectives currently
        supported by the Investor.

    objective_taxonomy_version:
        Version of the common canonical objective taxonomy.

    objective_compatibility_version:
        Version of the compatibility map used to evaluate
        non-identical objective relationships.
    """

    business_funding_objectives: tuple[str, ...]

    investor_supported_objectives: tuple[str, ...]

    objective_taxonomy_version: str

    objective_compatibility_version: str

    def __post_init__(self) -> None:

        self._validate_objective_collection(
            name="business_funding_objectives",
            values=self.business_funding_objectives,
        )

        self._validate_objective_collection(
            name="investor_supported_objectives",
            values=self.investor_supported_objectives,
        )

        self._validate_version(
            name="objective_taxonomy_version",
            value=self.objective_taxonomy_version,
        )

        self._validate_version(
            name="objective_compatibility_version",
            value=self.objective_compatibility_version,
        )

    @staticmethod
    def _validate_objective_collection(
        *,
        name: str,
        values: tuple[str, ...],
    ) -> None:

        if not isinstance(values, tuple):
            raise ObjectiveFitInputError(
                f"{name} must be a tuple."
            )

        if not values:
            raise ObjectiveFitInputError(
                f"{name} must contain at least one "
                "resolved objective identifier."
            )

        for value in values:

            if (
                not isinstance(value, str)
                or not value.strip()
            ):
                raise ObjectiveFitInputError(
                    f"{name} must contain only "
                    "non-empty canonical objective "
                    "identifiers."
                )

    @staticmethod
    def _validate_version(
        *,
        name: str,
        value: str,
    ) -> None:

        if (
            not isinstance(value, str)
            or not value.strip()
        ):
            raise ObjectiveFitInputError(
                f"{name} must be a non-empty string."
            )

    @property
    def business_objective_set(
        self,
    ) -> frozenset[str]:

        return frozenset(
            self.business_funding_objectives
        )

    @property
    def investor_objective_set(
        self,
    ) -> frozenset[str]:

        return frozenset(
            self.investor_supported_objectives
        )


# ============================================================
# OBJECTIVE FIT CALCULATOR
# ============================================================

class ObjectiveFitCalculator:
    """
    Deterministic calculator for Objective Fit.

    This calculator does NOT:
        - resolve funding application text;
        - infer Business objectives;
        - infer Investor objectives;
        - interpret target_market as an objective;
        - maintain the objective taxonomy;
        - maintain the objective compatibility map;
        - calculate Compatibility C;
        - calculate hard eligibility;
        - calculate the final Match Score.
    """

    def __init__(
        self,
        *,
        compatibility_resolver: ObjectiveCompatibilityResolver,
        method_version: str = (
            OBJECTIVE_FIT_METHOD_VERSION
        ),
    ) -> None:

        if compatibility_resolver is None:
            raise ObjectiveFitInputError(
                "compatibility_resolver is required."
            )

        if (
            not isinstance(method_version, str)
            or not method_version.strip()
        ):
            raise ObjectiveFitInputError(
                "method_version must be "
                "a non-empty string."
            )

        self.compatibility_resolver = (
            compatibility_resolver
        )

        self.method_version = method_version

    # ========================================================
    # CANONICAL OBJECTIVE COMPATIBILITY
    # ========================================================

    def _is_objective_compatible(
        self,
        *,
        business_objective: str,
        investor_objective: str,
    ) -> bool:
        """
        Implement kappa_O(o_B, o_I).

        Exact canonical identity is always compatible.

        Non-identical relationships require explicit support
        from the versioned objective compatibility map.
        """

        if (
            business_objective
            == investor_objective
        ):
            return True

        try:

            result = (
                self.compatibility_resolver
                .is_compatible(
                    business_objective=(
                        business_objective
                    ),
                    investor_objective=(
                        investor_objective
                    ),
                )
            )

        except Exception as exc:
            raise ObjectiveCompatibilityError(
                "Objective compatibility "
                "resolution failed."
            ) from exc

        if not isinstance(result, bool):
            raise ObjectiveCompatibilityError(
                "Objective compatibility resolver "
                "must return bool."
            )

        return result

    # ========================================================
    # CALCULATION
    # ========================================================

    def calculate(
        self,
        *,
        inputs: ObjectiveFitInputs,
        metadata: Mapping[str, Any] | None = None,
    ) -> StandardizedValue:
        """
        Calculate one standardized Objective Fit result.

        Formula:

                         sum r_O(o_B)
            O_f = 100 * -------------
                             |O_B|
        """

        business_objectives = (
            inputs.business_objective_set
        )

        investor_objectives = (
            inputs.investor_objective_set
        )

        supported_business_objectives: set[str] = set()

        objective_matches: dict[
            str,
            tuple[str, ...],
        ] = {}

        for business_objective in sorted(
            business_objectives
        ):

            matching_investor_objectives: list[str] = []

            for investor_objective in sorted(
                investor_objectives
            ):

                compatible = (
                    self._is_objective_compatible(
                        business_objective=(
                            business_objective
                        ),
                        investor_objective=(
                            investor_objective
                        ),
                    )
                )

                if compatible:
                    matching_investor_objectives.append(
                        investor_objective
                    )

            if matching_investor_objectives:

                supported_business_objectives.add(
                    business_objective
                )

                objective_matches[
                    business_objective
                ] = tuple(
                    matching_investor_objectives
                )

        n_business = len(
            business_objectives
        )

        n_investor = len(
            investor_objectives
        )

        n_supported = len(
            supported_business_objectives
        )

        if n_business <= 0:
            raise ObjectiveFitInputError(
                "Objective Fit denominator must be "
                "greater than zero."
            )

        objective_fit_score = (
            100.0
            * n_supported
            / n_business
        )

        unsupported_business_objectives = (
            business_objectives
            - supported_business_objectives
        )

        result_metadata = dict(
            metadata or {}
        )

        result_metadata.update(
            {
                "business_objective_count": (
                    n_business
                ),
                "investor_supported_objective_count": (
                    n_investor
                ),
                "supported_business_objective_count": (
                    n_supported
                ),
                "unsupported_business_objective_count": (
                    len(
                        unsupported_business_objectives
                    )
                ),
                "supported_business_objective_ids": tuple(
                    sorted(
                        supported_business_objectives
                    )
                ),
                "unsupported_business_objective_ids": tuple(
                    sorted(
                        unsupported_business_objectives
                    )
                ),
                "objective_matches": (
                    objective_matches
                ),
                "objective_compatibility_version": (
                    inputs.objective_compatibility_version
                ),
            }
        )

        return available_value(
            variable=(
                StandardVariable
                .OBJECTIVE_FIT_SCORE
            ),
            value=objective_fit_score,
            producer=OBJECTIVE_FIT_PRODUCER,
            method_version=(
                self.method_version
            ),
            source_version=(
                inputs.objective_taxonomy_version
            ),
            metadata=result_metadata,
        )