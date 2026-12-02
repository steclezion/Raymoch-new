"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.inference.compatibility.ticket_fit

Purpose:
    Calculates the standardized Ticket / Capital Fit
    relationship feature.

Architecture:
    Resolved Business Acceptable Ticket Range
                    +
    Resolved Investor Ticket Range
                    |
                    v
             Ticket Fit
                    |
                    v
    StandardizedValue(
        variable=ticket_fit_score
    )

Baseline:

    Business:
        K_B = [L_B, U_B]

    Investor:
        K_I = [L_I, U_I]

    For two positive-width ranges:

        O_K =
            max(
                0,
                min(U_B, U_I)
                - max(L_B, L_I)
            )

        W_B = U_B - L_B
        W_I = U_I - L_I

                         O_K
        K_f = 100 * ---------------
                     min(W_B, W_I)

    Point-value and boundary-point intersections are handled
    separately under the inclusive-interval rules.

Important:
    - Inputs must already represent comparable transaction
      amounts.
    - Total capital sought is not automatically an individual
      investment ticket.
    - Currency normalization occurs before this calculator.
    - Numerical zero is a legitimate AVAILABLE result.
    - Missing/unresolved values are not converted to zero.
    - Ticket Fit does not determine hard eligibility.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Any, Mapping

from matching_engine.inference.contracts import (
    StandardizedValue,
    StandardVariable,
    available_value,
)


# ============================================================
# CONSTANTS
# ============================================================

TICKET_FIT_PRODUCER = (
    "matching_engine.inference.compatibility.ticket_fit"
)

TICKET_FIT_METHOD_VERSION = "provisional-1"


# ============================================================
# EXCEPTIONS
# ============================================================

class TicketFitInputError(ValueError):
    """
    Raised when Ticket Fit receives structurally invalid
    resolved monetary inputs.

    Missing/unresolved monetary information should be handled
    by the applicable resolver before this calculator runs.
    """


# ============================================================
# INPUT CONTRACT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class TicketFitInputs:
    """
    Comparable normalized ticket ranges for one relationship.

    business_ticket_min / business_ticket_max:
        Business-side acceptable individual investment ticket.

    investor_ticket_min / investor_ticket_max:
        Investor-supported investment ticket range.

    normalization_version:
        Version/reference for the monetary normalization state
        under which the two ranges became comparable.

    Additional provenance such as:
        - common currency;
        - monetary basis;
        - exchange-rate source;
        - normalization timestamp;

    may be supplied through calculation metadata.
    """

    business_ticket_min: float
    business_ticket_max: float

    investor_ticket_min: float
    investor_ticket_max: float

    normalization_version: str

    def __post_init__(self) -> None:

        self._validate_amount(
            name="business_ticket_min",
            value=self.business_ticket_min,
        )

        self._validate_amount(
            name="business_ticket_max",
            value=self.business_ticket_max,
        )

        self._validate_amount(
            name="investor_ticket_min",
            value=self.investor_ticket_min,
        )

        self._validate_amount(
            name="investor_ticket_max",
            value=self.investor_ticket_max,
        )

        if (
            self.business_ticket_min
            > self.business_ticket_max
        ):
            raise TicketFitInputError(
                "Business ticket range is invalid: "
                "minimum cannot exceed maximum."
            )

        if (
            self.investor_ticket_min
            > self.investor_ticket_max
        ):
            raise TicketFitInputError(
                "Investor ticket range is invalid: "
                "minimum cannot exceed maximum."
            )

        if (
            not isinstance(
                self.normalization_version,
                str,
            )
            or not self.normalization_version.strip()
        ):
            raise TicketFitInputError(
                "normalization_version must be "
                "a non-empty string."
            )

    @staticmethod
    def _validate_amount(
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
            raise TicketFitInputError(
                f"{name} must be numeric."
            )

        if not isfinite(float(value)):
            raise TicketFitInputError(
                f"{name} must be finite."
            )

        if value < 0:
            raise TicketFitInputError(
                f"{name} cannot be negative."
            )


# ============================================================
# TICKET FIT CALCULATOR
# ============================================================

class TicketFitCalculator:
    """
    Deterministic Ticket / Capital Fit calculator.

    This calculator does NOT:
        - determine total capital sought;
        - convert total capital sought into a ticket range;
        - perform currency conversion;
        - determine monetary comparability;
        - retrieve exchange rates;
        - determine hard eligibility;
        - calculate Compatibility C;
        - calculate the Match Score.

    Those responsibilities remain outside this calculator.
    """

    def __init__(
        self,
        *,
        method_version: str = (
            TICKET_FIT_METHOD_VERSION
        ),
    ) -> None:

        if (
            not isinstance(method_version, str)
            or not method_version.strip()
        ):
            raise TicketFitInputError(
                "method_version must be "
                "a non-empty string."
            )

        self.method_version = method_version

    # ========================================================
    # POINT COMPATIBILITY
    # ========================================================

    @staticmethod
    def _point_in_range(
        *,
        point: float,
        lower: float,
        upper: float,
    ) -> bool:
        """
        Inclusive point-in-range evaluation.
        """

        return lower <= point <= upper

    # ========================================================
    # CALCULATION
    # ========================================================

    def calculate(
        self,
        *,
        inputs: TicketFitInputs,
        metadata: Mapping[str, Any] | None = None,
    ) -> StandardizedValue:
        """
        Calculate one standardized Ticket Fit result.
        """

        lower_business = float(
            inputs.business_ticket_min
        )

        upper_business = float(
            inputs.business_ticket_max
        )

        lower_investor = float(
            inputs.investor_ticket_min
        )

        upper_investor = float(
            inputs.investor_ticket_max
        )

        business_width = (
            upper_business
            - lower_business
        )

        investor_width = (
            upper_investor
            - lower_investor
        )

        business_is_point = (
            business_width == 0
        )

        investor_is_point = (
            investor_width == 0
        )

        calculation_mode: str
        intersection_point: float | None = None

        # ----------------------------------------------------
        # CASE 1
        # Both sides specify a single amount.
        # ----------------------------------------------------

        if (
            business_is_point
            and investor_is_point
        ):

            calculation_mode = (
                "BOTH_POINT_VALUES"
            )

            if (
                lower_business
                == lower_investor
            ):
                ticket_fit_score = 100.0
                intersection_point = (
                    lower_business
                )

            else:
                ticket_fit_score = 0.0

        # ----------------------------------------------------
        # CASE 2
        # Business specifies one acceptable amount.
        # ----------------------------------------------------

        elif business_is_point:

            calculation_mode = (
                "BUSINESS_POINT_VALUE"
            )

            business_point = (
                lower_business
            )

            if self._point_in_range(
                point=business_point,
                lower=lower_investor,
                upper=upper_investor,
            ):
                ticket_fit_score = 100.0
                intersection_point = (
                    business_point
                )

            else:
                ticket_fit_score = 0.0

        # ----------------------------------------------------
        # CASE 3
        # Investor specifies one investment amount.
        # ----------------------------------------------------

        elif investor_is_point:

            calculation_mode = (
                "INVESTOR_POINT_VALUE"
            )

            investor_point = (
                lower_investor
            )

            if self._point_in_range(
                point=investor_point,
                lower=lower_business,
                upper=upper_business,
            ):
                ticket_fit_score = 100.0
                intersection_point = (
                    investor_point
                )

            else:
                ticket_fit_score = 0.0

        # ----------------------------------------------------
        # CASE 4
        # Both ranges have positive width.
        # ----------------------------------------------------

        else:

            overlap_lower = max(
                lower_business,
                lower_investor,
            )

            overlap_upper = min(
                upper_business,
                upper_investor,
            )

            # ------------------------------------------------
            # No intersection.
            # ------------------------------------------------

            if overlap_upper < overlap_lower:

                calculation_mode = (
                    "NO_INTERSECTION"
                )

                overlap_width = 0.0

                ticket_fit_score = 0.0

            # ------------------------------------------------
            # Boundary-point intersection.
            #
            # Inclusive ranges share exactly one valid amount.
            # The specification requires this to be evaluated
            # as point compatibility rather than zero overlap.
            # ------------------------------------------------

            elif overlap_upper == overlap_lower:

                calculation_mode = (
                    "BOUNDARY_POINT_INTERSECTION"
                )

                overlap_width = 0.0

                intersection_point = (
                    overlap_lower
                )

                ticket_fit_score = 100.0

            # ------------------------------------------------
            # Ordinary positive-width overlap.
            # ------------------------------------------------

            else:

                calculation_mode = (
                    "POSITIVE_WIDTH_OVERLAP"
                )

                overlap_width = (
                    overlap_upper
                    - overlap_lower
                )

                narrower_width = min(
                    business_width,
                    investor_width,
                )

                if narrower_width <= 0:
                    raise TicketFitInputError(
                        "Positive-width Ticket Fit "
                        "requires a positive denominator."
                    )

                ticket_fit_score = (
                    100.0
                    * overlap_width
                    / narrower_width
                )

                # Defensive numerical bounding.
                ticket_fit_score = max(
                    0.0,
                    min(
                        100.0,
                        ticket_fit_score,
                    ),
                )

        # ----------------------------------------------------
        # TRACEABILITY METADATA
        # ----------------------------------------------------

        result_metadata = dict(
            metadata or {}
        )

        result_metadata.update(
            {
                "business_ticket_min": (
                    lower_business
                ),
                "business_ticket_max": (
                    upper_business
                ),
                "investor_ticket_min": (
                    lower_investor
                ),
                "investor_ticket_max": (
                    upper_investor
                ),
                "business_ticket_width": (
                    business_width
                ),
                "investor_ticket_width": (
                    investor_width
                ),
                "calculation_mode": (
                    calculation_mode
                ),
                "intersection_point": (
                    intersection_point
                ),
            }
        )

        return available_value(
            variable=(
                StandardVariable
                .TICKET_FIT_SCORE
            ),
            value=ticket_fit_score,
            producer=TICKET_FIT_PRODUCER,
            method_version=(
                self.method_version
            ),
            source_version=(
                inputs.normalization_version
            ),
            metadata=result_metadata,
        )


# ============================================================
# DEFAULT CALCULATOR
# ============================================================

DEFAULT_TICKET_FIT_CALCULATOR = (
    TicketFitCalculator()
)