"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.inference.compatibility.geographic_fit

Purpose:
    Calculates the standardized Geographic Fit relationship
    feature.

Architecture:
    Resolved Goal-Relevant Business Geographies
                    +
    Resolved Investor Target Geographies
                    +
    Canonical Geographic Containment Resolver
                    |
                    v
              Geographic Fit
                    |
                    v
    StandardizedValue(
        variable=geographic_fit_score
    )

Mathematical Baseline:

    Let:

        G_B = goal-relevant Business geography set
        G_I = Investor acceptable/target geography set

    For each Business geography g_B:

        r_G(g_B)
        =
        max over g_I in G_I of kappa_G(g_B, g_I)

    where:

        kappa_G(g_B, g_I) = 1

    when g_B exactly matches g_I or is geographically
    contained within g_I, and 0 otherwise.

    Then:

                      sum r_G(g_B)
        G_f = 100 * ----------------
                          |G_B|

Important:
    - Geographic Fit is asymmetric.
    - The denominator is the Business geography set only.
    - Investor geographic breadth does not reduce fit.
    - Geographic containment is resolved through the canonical
      taxonomy.
    - Geographic specificity does not create partial scores.
    - A numerical zero is a valid calculated result.
    - Missing or unresolved geography is NOT converted to zero.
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

GEOGRAPHIC_FIT_PRODUCER = (
    "matching_engine.inference.compatibility.geographic_fit"
)

GEOGRAPHIC_FIT_METHOD_VERSION = "provisional-1"


# ============================================================
# EXCEPTIONS
# ============================================================

class GeographicFitInputError(ValueError):
    """
    Raised when Geographic Fit receives structurally invalid
    resolved inputs.
    """


class GeographicContainmentError(RuntimeError):
    """
    Raised when the canonical geographic containment dependency
    cannot provide a valid containment result.
    """


# ============================================================
# CONTAINMENT CONTRACT
# ============================================================

class GeographicContainmentResolver(Protocol):
    """
    Contract for the canonical geographic taxonomy.

    Implementations may later be backed by:
        - RDBMS geography tables;
        - a taxonomy service;
        - another approved Raymoch geographic resolver.

    The Geographic Fit calculator does not own the taxonomy.
    """

    def is_contained_within(
        self,
        *,
        child_geography: str,
        parent_geography: str,
    ) -> bool:
        """
        Return True when child_geography is geographically
        contained within parent_geography.
        """
        ...


# ============================================================
# INPUT CONTRACT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class GeographicFitInputs:
    """
    Resolved inputs for one Geographic Fit calculation.

    business_geographies:
        Goal-relevant Business geographies.

        These must already reflect the applicable matching
        context, such as:
            - selected funding geography;
            - multiple selected funding geographies;
            - funded-entity operating footprint;
            - subnational/city-level funding geography.

    investor_target_geographies:
        Investor acceptable or targeted investment geographies.

        These may include:
            - regions;
            - countries;
            - subnational regions;
            - cities.

    geographic_taxonomy_version:
        Version of the canonical geographic hierarchy used
        during containment resolution.
    """

    business_geographies: tuple[str, ...]

    investor_target_geographies: tuple[str, ...]

    geographic_taxonomy_version: str

    def __post_init__(self) -> None:

        self._validate_geography_collection(
            name="business_geographies",
            values=self.business_geographies,
        )

        self._validate_geography_collection(
            name="investor_target_geographies",
            values=self.investor_target_geographies,
        )

        if (
            not isinstance(
                self.geographic_taxonomy_version,
                str,
            )
            or not self.geographic_taxonomy_version.strip()
        ):
            raise GeographicFitInputError(
                "geographic_taxonomy_version must be "
                "a non-empty string."
            )

    @staticmethod
    def _validate_geography_collection(
        *,
        name: str,
        values: tuple[str, ...],
    ) -> None:

        if not isinstance(values, tuple):
            raise GeographicFitInputError(
                f"{name} must be a tuple."
            )

        if not values:
            raise GeographicFitInputError(
                f"{name} must contain at least one "
                "resolved geography identifier."
            )

        for value in values:

            if (
                not isinstance(value, str)
                or not value.strip()
            ):
                raise GeographicFitInputError(
                    f"{name} must contain only "
                    "non-empty canonical geography "
                    "identifiers."
                )

    @property
    def business_geography_set(
        self,
    ) -> frozenset[str]:
        """
        Mathematical Business geography set.

        Duplicate source rows cannot increase or reduce
        Geographic Fit.
        """

        return frozenset(
            self.business_geographies
        )

    @property
    def investor_target_geography_set(
        self,
    ) -> frozenset[str]:
        """
        Mathematical Investor target-geography set.

        Investor breadth does not enter the denominator.
        """

        return frozenset(
            self.investor_target_geographies
        )


# ============================================================
# GEOGRAPHIC FIT CALCULATOR
# ============================================================

class GeographicFitCalculator:
    """
    Deterministic calculator for Geographic Fit.

    This calculator owns only the relationship mathematics.

    It does NOT:
        - determine which Business geography is goal-relevant;
        - retrieve Business operating geography;
        - interpret funding_geography_scope;
        - determine the funded entity;
        - maintain the geographic taxonomy;
        - infer Investor geographic preferences;
        - classify missing information;
        - calculate Compatibility C;
        - calculate the final Match Score.
    """

    def __init__(
        self,
        *,
        containment_resolver: GeographicContainmentResolver,
        method_version: str = (
            GEOGRAPHIC_FIT_METHOD_VERSION
        ),
    ) -> None:

        if containment_resolver is None:
            raise GeographicFitInputError(
                "containment_resolver is required."
            )

        if (
            not isinstance(method_version, str)
            or not method_version.strip()
        ):
            raise GeographicFitInputError(
                "method_version must be "
                "a non-empty string."
            )

        self.containment_resolver = (
            containment_resolver
        )

        self.method_version = method_version

    # ========================================================
    # CANONICAL COMPATIBILITY
    # ========================================================

    def _is_geographically_compatible(
        self,
        *,
        business_geography: str,
        investor_geography: str,
    ) -> bool:
        """
        Implement kappa_G(g_B, g_I).

        Exact equality is automatically compatible.

        Otherwise, compatibility exists only when the Business
        geography is contained within the Investor geography.
        """

        if business_geography == investor_geography:
            return True

        try:
            result = (
                self.containment_resolver
                .is_contained_within(
                    child_geography=business_geography,
                    parent_geography=investor_geography,
                )
            )

        except Exception as exc:
            raise GeographicContainmentError(
                "Canonical geographic containment "
                "resolution failed."
            ) from exc

        if not isinstance(result, bool):
            raise GeographicContainmentError(
                "Geographic containment resolver "
                "must return bool."
            )

        return result

    # ========================================================
    # CALCULATION
    # ========================================================

    def calculate(
        self,
        *,
        inputs: GeographicFitInputs,
        metadata: Mapping[str, Any] | None = None,
    ) -> StandardizedValue:
        """
        Calculate one standardized Geographic Fit result.

        Formula:

                         sum r_G(g_B)
            G_f = 100 * -------------
                             |G_B|
        """

        business_geographies = (
            inputs.business_geography_set
        )

        investor_geographies = (
            inputs.investor_target_geography_set
        )

        covered_business_geographies: set[str] = set()

        coverage_matches: dict[
            str,
            tuple[str, ...],
        ] = {}

        # ----------------------------------------------------
        # Evaluate each Business geography independently.
        # ----------------------------------------------------

        for business_geography in sorted(
            business_geographies
        ):

            matching_investor_geographies: list[str] = []

            for investor_geography in sorted(
                investor_geographies
            ):

                compatible = (
                    self._is_geographically_compatible(
                        business_geography=(
                            business_geography
                        ),
                        investor_geography=(
                            investor_geography
                        ),
                    )
                )

                if compatible:
                    matching_investor_geographies.append(
                        investor_geography
                    )

            if matching_investor_geographies:

                covered_business_geographies.add(
                    business_geography
                )

                coverage_matches[
                    business_geography
                ] = tuple(
                    matching_investor_geographies
                )

        n_business = len(
            business_geographies
        )

        n_investor = len(
            investor_geographies
        )

        n_covered = len(
            covered_business_geographies
        )

        # ----------------------------------------------------
        # Defensive invariant.
        #
        # Resolved Business geography input is required to be
        # non-empty, so denominator cannot legitimately be zero.
        # ----------------------------------------------------

        if n_business <= 0:
            raise GeographicFitInputError(
                "Geographic Fit denominator must be "
                "greater than zero."
            )

        geographic_fit_score = (
            100.0
            * n_covered
            / n_business
        )

        uncovered_business_geographies = (
            business_geographies
            - covered_business_geographies
        )

        result_metadata = dict(
            metadata or {}
        )

        result_metadata.update(
            {
                "business_geography_count": (
                    n_business
                ),
                "investor_target_geography_count": (
                    n_investor
                ),
                "covered_business_geography_count": (
                    n_covered
                ),
                "uncovered_business_geography_count": (
                    len(
                        uncovered_business_geographies
                    )
                ),
                "covered_business_geography_ids": tuple(
                    sorted(
                        covered_business_geographies
                    )
                ),
                "uncovered_business_geography_ids": tuple(
                    sorted(
                        uncovered_business_geographies
                    )
                ),
                "coverage_matches": (
                    coverage_matches
                ),
            }
        )

        return available_value(
            variable=(
                StandardVariable
                .GEOGRAPHIC_FIT_SCORE
            ),
            value=geographic_fit_score,
            producer=GEOGRAPHIC_FIT_PRODUCER,
            method_version=(
                self.method_version
            ),
            source_version=(
                inputs.geographic_taxonomy_version
            ),
            metadata=result_metadata,
        )