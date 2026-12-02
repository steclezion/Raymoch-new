"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.inference.compatibility.sector_fit

Purpose:
    Calculates the standardized Sector Fit relationship feature.

Architecture:
    Resolved Business Sector Set
            +
    Resolved Investor Target-Sector Set
            |
            v
        Sector Fit
            |
            v
    StandardizedValue(
        variable=sector_fit_score
    )

Mathematical Baseline:

    Let:

        S_B = resolved Business sector set
        S_I = explicitly declared Investor target-sector set

        n_B = |S_B|
        n_I = |S_I|
        n_M = |S_B intersection S_I|

    Then:

                     2 n_M
        S_f = 100 * ---------
                    n_B + n_I

Important:
    - Sector Fit is relational.
    - A numerical zero is a valid calculated result.
    - Missing information is NOT converted to zero.
    - Behavioral, Historical, Predictive, and Adaptive Evidence
      do not modify the baseline Sector Fit calculation.
    - Investor operating sector is not substituted for declared
      investment-sector interests.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from matching_engine.inference.contracts import (
    StandardizedValue,
    StandardVariable,
    available_value,
)


# ============================================================
# CONSTANTS
# ============================================================

SECTOR_FIT_PRODUCER = (
    "matching_engine.inference.compatibility.sector_fit"
)

SECTOR_FIT_METHOD_VERSION = "provisional-1"


# ============================================================
# EXCEPTIONS
# ============================================================

class SectorFitInputError(ValueError):
    """
    Raised when Sector Fit receives structurally invalid
    resolved inputs.

    This is not a missing-information state.

    Missing, unavailable, unresolved, and N/A source states
    must be handled by the applicable resolution layer before
    this calculator is invoked.
    """


# ============================================================
# INPUT CONTRACT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class SectorFitInputs:
    """
    Resolved inputs required for one Sector Fit calculation.

    business_sectors:
        Canonical sector identifiers associated with the
        applicable Business or funding context.

    investor_target_sectors:
        Canonical sectors explicitly declared by the Investor
        as current investment targets.

    sector_taxonomy_version:
        Version of the canonical sector taxonomy under which
        both sets were resolved.

    The calculator accepts resolved applicable inputs only.
    """

    business_sectors: tuple[str, ...]

    investor_target_sectors: tuple[str, ...]

    sector_taxonomy_version: str

    def __post_init__(self) -> None:
        """
        Validate the structural input contract.
        """

        self._validate_sector_collection(
            name="business_sectors",
            values=self.business_sectors,
        )

        self._validate_sector_collection(
            name="investor_target_sectors",
            values=self.investor_target_sectors,
        )

        if (
            not isinstance(
                self.sector_taxonomy_version,
                str,
            )
            or not self.sector_taxonomy_version.strip()
        ):
            raise SectorFitInputError(
                "sector_taxonomy_version must be "
                "a non-empty string."
            )

    @staticmethod
    def _validate_sector_collection(
        *,
        name: str,
        values: tuple[str, ...],
    ) -> None:
        """
        Require one non-empty tuple of canonical sector IDs.
        """

        if not isinstance(values, tuple):
            raise SectorFitInputError(
                f"{name} must be a tuple."
            )

        if not values:
            raise SectorFitInputError(
                f"{name} must contain at least one "
                "resolved sector identifier."
            )

        for value in values:

            if (
                not isinstance(value, str)
                or not value.strip()
            ):
                raise SectorFitInputError(
                    f"{name} must contain only "
                    "non-empty canonical sector "
                    "identifiers."
                )

    @property
    def business_sector_set(
        self,
    ) -> frozenset[str]:
        """
        Return the mathematical Business sector set.

        Duplicate source rows cannot increase Sector Fit.
        """

        return frozenset(
            self.business_sectors
        )

    @property
    def investor_target_sector_set(
        self,
    ) -> frozenset[str]:
        """
        Return the mathematical Investor target-sector set.

        Duplicate source rows cannot increase Sector Fit.
        """

        return frozenset(
            self.investor_target_sectors
        )


# ============================================================
# SECTOR FIT CALCULATOR
# ============================================================

class SectorFitCalculator:
    """
    Deterministic calculator for the provisional Sector Fit
    baseline.

    This calculator owns only the Sector Fit mathematics.

    It does not:
        - retrieve database rows;
        - infer Investor preferences;
        - classify missing source states;
        - calculate Compatibility C;
        - calculate Historical Evidence;
        - calculate Adaptive Evidence;
        - calculate the final Match Score.
    """

    def __init__(
        self,
        *,
        method_version: str = (
            SECTOR_FIT_METHOD_VERSION
        ),
    ) -> None:

        if (
            not isinstance(method_version, str)
            or not method_version.strip()
        ):
            raise SectorFitInputError(
                "method_version must be "
                "a non-empty string."
            )

        self.method_version = method_version

    def calculate(
        self,
        *,
        inputs: SectorFitInputs,
        metadata: Mapping[str, Any] | None = None,
    ) -> StandardizedValue:
        """
        Calculate one standardized Sector Fit result.

        Formula:

                        2 n_M
            S_f = 100 * ---------
                       n_B + n_I
        """

        business_sectors = (
            inputs.business_sector_set
        )

        investor_sectors = (
            inputs.investor_target_sector_set
        )

        matching_sectors = (
            business_sectors
            .intersection(investor_sectors)
        )

        n_business = len(
            business_sectors
        )

        n_investor = len(
            investor_sectors
        )

        n_matching = len(
            matching_sectors
        )

        denominator = (
            n_business
            + n_investor
        )

        # ----------------------------------------------------
        # Defensive invariant
        #
        # SectorFitInputs already requires both resolved sets
        # to be non-empty. The denominator therefore cannot
        # legitimately be zero.
        # ----------------------------------------------------

        if denominator <= 0:
            raise SectorFitInputError(
                "Sector Fit denominator must be "
                "greater than zero."
            )

        sector_fit_score = (
            100.0
            * (2.0 * n_matching)
            / denominator
        )

        result_metadata = dict(
            metadata or {}
        )

        result_metadata.update(
            {
                "business_sector_count": (
                    n_business
                ),
                "investor_target_sector_count": (
                    n_investor
                ),
                "matching_sector_count": (
                    n_matching
                ),
                "matching_sector_ids": tuple(
                    sorted(matching_sectors)
                ),
            }
        )

        return available_value(
            variable=(
                StandardVariable
                .SECTOR_FIT_SCORE
            ),
            value=sector_fit_score,
            producer=SECTOR_FIT_PRODUCER,
            method_version=(
                self.method_version
            ),
            source_version=(
                inputs.sector_taxonomy_version
            ),
            metadata=result_metadata,
        )


# ============================================================
# DEFAULT CALCULATOR
# ============================================================

DEFAULT_SECTOR_FIT_CALCULATOR = (
    SectorFitCalculator()
)