"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.inference.compatibility.instrument_fit

Purpose:
    Calculates the standardized Instrument Fit relationship
    feature.

Architecture:
    Resolved Business Accepted Instruments
                    +
    Resolved Investor Offered Instruments
                    +
    Versioned Instrument Compatibility Map
                    |
                    v
              Instrument Fit
                    |
                    v
    StandardizedValue(
        variable=instrument_fit_score
    )

Baseline:

    Let:

        I_B = instruments accepted by the Business
        I_I = instruments offered by the Investor

    Define:

        kappa_I(i_B, i_I) = 1

    when:
        - i_B == i_I, or
        - the versioned compatibility map explicitly defines
          the pair as compatible.

    Define:

        I_M =
        {
            (i_B, i_I):
            i_B in I_B,
            i_I in I_I,
            kappa_I(i_B, i_I) = 1
        }

    Then:

        I_f = 100, if |I_M| > 0
        I_f =   0, if |I_M| = 0

Important:
    - One valid funding mechanism is sufficient for full
      baseline Instrument Fit.
    - Additional alternatives do not reduce the score.
    - Number of selected instruments is not preference strength.
    - Numerical zero is a valid AVAILABLE result.
    - Missing/unresolved instruments are not converted to zero.
    - Instrument-type compatibility is not instrument-term
      compatibility.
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

INSTRUMENT_FIT_PRODUCER = (
    "matching_engine.inference.compatibility.instrument_fit"
)

INSTRUMENT_FIT_METHOD_VERSION = "provisional-1"


# ============================================================
# EXCEPTIONS
# ============================================================

class InstrumentFitInputError(ValueError):
    """
    Raised when Instrument Fit receives structurally invalid
    resolved instrument inputs.
    """


class InstrumentCompatibilityError(RuntimeError):
    """
    Raised when the versioned instrument compatibility
    dependency fails or returns an invalid result.
    """


# ============================================================
# INSTRUMENT COMPATIBILITY CONTRACT
# ============================================================

class InstrumentCompatibilityResolver(Protocol):
    """
    Contract for the canonical instrument compatibility map.

    The Instrument Fit calculator does not own or invent
    relationships between instrument codes.
    """

    def is_compatible(
        self,
        *,
        business_instrument: str,
        investor_instrument: str,
    ) -> bool:
        """
        Return True when the canonical compatibility map
        defines an approved compatible relationship.
        """
        ...


# ============================================================
# INPUT CONTRACT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class InstrumentFitInputs:
    """
    Resolved inputs for one Instrument Fit calculation.

    business_accepted_instruments:
        Canonical funding instruments accepted by the Business
        for the current funding request.

    investor_offered_instruments:
        Canonical funding instruments the Investor is currently
        willing or able to provide.

    instrument_taxonomy_version:
        Version of the common canonical instrument taxonomy.

    instrument_compatibility_version:
        Version of the compatibility map used for non-identical
        instrument relationships.

    The baseline assumes selected instruments represent
    acceptable alternatives.

    If a funding request explicitly requires multiple
    instruments jointly, that relationship requires separately
    defined versioned logic and must not be silently treated as
    this alternatives baseline.
    """

    business_accepted_instruments: tuple[str, ...]

    investor_offered_instruments: tuple[str, ...]

    instrument_taxonomy_version: str

    instrument_compatibility_version: str

    def __post_init__(self) -> None:

        self._validate_instrument_collection(
            name="business_accepted_instruments",
            values=self.business_accepted_instruments,
        )

        self._validate_instrument_collection(
            name="investor_offered_instruments",
            values=self.investor_offered_instruments,
        )

        self._validate_version(
            name="instrument_taxonomy_version",
            value=self.instrument_taxonomy_version,
        )

        self._validate_version(
            name="instrument_compatibility_version",
            value=self.instrument_compatibility_version,
        )

    @staticmethod
    def _validate_instrument_collection(
        *,
        name: str,
        values: tuple[str, ...],
    ) -> None:

        if not isinstance(values, tuple):
            raise InstrumentFitInputError(
                f"{name} must be a tuple."
            )

        if not values:
            raise InstrumentFitInputError(
                f"{name} must contain at least one "
                "resolved instrument identifier."
            )

        for value in values:

            if (
                not isinstance(value, str)
                or not value.strip()
            ):
                raise InstrumentFitInputError(
                    f"{name} must contain only "
                    "non-empty canonical instrument "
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
            raise InstrumentFitInputError(
                f"{name} must be a non-empty string."
            )

    @property
    def business_instrument_set(
        self,
    ) -> frozenset[str]:

        return frozenset(
            self.business_accepted_instruments
        )

    @property
    def investor_instrument_set(
        self,
    ) -> frozenset[str]:

        return frozenset(
            self.investor_offered_instruments
        )


# ============================================================
# INSTRUMENT FIT CALCULATOR
# ============================================================

class InstrumentFitCalculator:
    """
    Deterministic calculator for baseline Instrument Fit.

    This calculator does NOT:
        - resolve funding application instrument selections;
        - infer acceptable Business instruments;
        - infer Investor offered instruments;
        - maintain the instrument taxonomy;
        - maintain the compatibility map;
        - evaluate interest rates;
        - evaluate maturity;
        - evaluate collateral;
        - evaluate seniority;
        - evaluate valuation;
        - evaluate ownership percentage;
        - evaluate control rights;
        - calculate Compatibility C;
        - calculate hard eligibility;
        - calculate the final Match Score.
    """

    def __init__(
        self,
        *,
        compatibility_resolver: InstrumentCompatibilityResolver,
        method_version: str = (
            INSTRUMENT_FIT_METHOD_VERSION
        ),
    ) -> None:

        if compatibility_resolver is None:
            raise InstrumentFitInputError(
                "compatibility_resolver is required."
            )

        if (
            not isinstance(method_version, str)
            or not method_version.strip()
        ):
            raise InstrumentFitInputError(
                "method_version must be "
                "a non-empty string."
            )

        self.compatibility_resolver = (
            compatibility_resolver
        )

        self.method_version = method_version

    # ========================================================
    # CANONICAL INSTRUMENT COMPATIBILITY
    # ========================================================

    def _is_instrument_compatible(
        self,
        *,
        business_instrument: str,
        investor_instrument: str,
    ) -> bool:
        """
        Implement kappa_I(i_B, i_I).

        Exact canonical identity is compatible automatically.

        Non-identical relationships require explicit approval
        from the versioned instrument compatibility map.
        """

        if (
            business_instrument
            == investor_instrument
        ):
            return True

        try:

            result = (
                self.compatibility_resolver
                .is_compatible(
                    business_instrument=(
                        business_instrument
                    ),
                    investor_instrument=(
                        investor_instrument
                    ),
                )
            )

        except Exception as exc:
            raise InstrumentCompatibilityError(
                "Instrument compatibility "
                "resolution failed."
            ) from exc

        if not isinstance(result, bool):
            raise InstrumentCompatibilityError(
                "Instrument compatibility resolver "
                "must return bool."
            )

        return result

    # ========================================================
    # CALCULATION
    # ========================================================

    def calculate(
        self,
        *,
        inputs: InstrumentFitInputs,
        metadata: Mapping[str, Any] | None = None,
    ) -> StandardizedValue:
        """
        Calculate one standardized Instrument Fit result.
        """

        business_instruments = (
            inputs.business_instrument_set
        )

        investor_instruments = (
            inputs.investor_instrument_set
        )

        compatible_pairs: set[
            tuple[str, str]
        ] = set()

        for business_instrument in sorted(
            business_instruments
        ):

            for investor_instrument in sorted(
                investor_instruments
            ):

                compatible = (
                    self._is_instrument_compatible(
                        business_instrument=(
                            business_instrument
                        ),
                        investor_instrument=(
                            investor_instrument
                        ),
                    )
                )

                if compatible:

                    compatible_pairs.add(
                        (
                            business_instrument,
                            investor_instrument,
                        )
                    )

        # ----------------------------------------------------
        # BASELINE BINARY INSTRUMENT FIT
        #
        # One valid funding mechanism is sufficient.
        # ----------------------------------------------------

        if compatible_pairs:
            instrument_fit_score = 100.0
        else:
            instrument_fit_score = 0.0

        result_metadata = dict(
            metadata or {}
        )

        result_metadata.update(
            {
                "business_instrument_count": (
                    len(business_instruments)
                ),
                "investor_instrument_count": (
                    len(investor_instruments)
                ),
                "shared_instrument_count": (
                    len(compatible_pairs)
                ),
                "compatible_instrument_pairs": tuple(
                    sorted(
                        compatible_pairs
                    )
                ),
                "instrument_compatibility_version": (
                    inputs.instrument_compatibility_version
                ),
            }
        )

        return available_value(
            variable=(
                StandardVariable
                .INSTRUMENT_FIT_SCORE
            ),
            value=instrument_fit_score,
            producer=INSTRUMENT_FIT_PRODUCER,
            method_version=(
                self.method_version
            ),
            source_version=(
                inputs.instrument_taxonomy_version
            ),
            metadata=result_metadata,
        )