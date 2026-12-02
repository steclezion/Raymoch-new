"""
Ticket Currency Normalization
=============================

Purpose
-------
Convert Business and Investor ticket ranges onto one comparable
currency basis before TicketFitCalculator is invoked.

This module owns monetary normalization only.

It does NOT:
    - retrieve Business or Investor persistence;
    - determine currency identity;
    - calculate Ticket Fit;
    - calculate Compatibility;
    - calculate a Match Score.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Protocol


class TicketCurrencyNormalizationError(
    RuntimeError
):
    """
    Base error for ticket-currency normalization.
    """


class ExchangeRateUnavailableError(
    TicketCurrencyNormalizationError
):
    """
    Raised when a required FX rate cannot be resolved.
    """


def _normalize_currency_code(
    value: str,
) -> str:
    if (
        not isinstance(value, str)
        or not value.strip()
    ):
        raise TicketCurrencyNormalizationError(
            "currency code must be a non-empty string."
        )

    code = value.strip().upper()

    if len(code) != 3:
        raise TicketCurrencyNormalizationError(
            "currency code must contain exactly "
            "three characters."
        )

    return code


def _as_decimal(
    value: object,
    *,
    name: str,
) -> Decimal:
    if isinstance(value, bool):
        raise TicketCurrencyNormalizationError(
            f"{name} must be numeric."
        )

    try:
        decimal_value = Decimal(str(value))
    except (
        InvalidOperation,
        ValueError,
        TypeError,
    ) as exc:
        raise TicketCurrencyNormalizationError(
            f"{name} must be numeric."
        ) from exc

    if not decimal_value.is_finite():
        raise TicketCurrencyNormalizationError(
            f"{name} must be finite."
        )

    if decimal_value < 0:
        raise TicketCurrencyNormalizationError(
            f"{name} cannot be negative."
        )

    return decimal_value


@dataclass(
    frozen=True,
    slots=True,
)
class ExchangeRateQuote:
    """
    One resolved FX conversion rate.

    rate means:

        1 base_currency
            =
        rate quote_currency
    """

    base_currency: str
    quote_currency: str

    rate: Decimal

    source: str
    source_version: str

    as_of: datetime

    def __post_init__(
        self,
    ) -> None:
        base = _normalize_currency_code(
            self.base_currency
        )

        quote = _normalize_currency_code(
            self.quote_currency
        )

        object.__setattr__(
            self,
            "base_currency",
            base,
        )

        object.__setattr__(
            self,
            "quote_currency",
            quote,
        )

        if self.rate <= 0:
            raise TicketCurrencyNormalizationError(
                "exchange rate must be greater than zero."
            )

        if (
            not isinstance(self.source, str)
            or not self.source.strip()
        ):
            raise TicketCurrencyNormalizationError(
                "source must be a non-empty string."
            )

        if (
            not isinstance(
                self.source_version,
                str,
            )
            or not self.source_version.strip()
        ):
            raise TicketCurrencyNormalizationError(
                "source_version must be a "
                "non-empty string."
            )

        if self.as_of.tzinfo is None:
            raise TicketCurrencyNormalizationError(
                "exchange-rate as_of must be timezone-aware."
            )


class ExchangeRateProvider(Protocol):
    """
    Infrastructure boundary for obtaining one FX rate.
    """

    def get_rate(
        self,
        *,
        base_currency: str,
        quote_currency: str,
    ) -> ExchangeRateQuote:
        ...


@dataclass(
    frozen=True,
    slots=True,
)
class NormalizedTicketRanges:
    """
    Business and Investor ticket ranges expressed on one
    comparable monetary basis.
    """

    business_ticket_min: Decimal
    business_ticket_max: Decimal

    investor_ticket_min: Decimal
    investor_ticket_max: Decimal

    common_currency: str

    applied_rate: Decimal

    normalization_version: str

    exchange_rate_source: str
    exchange_rate_source_version: str
    exchange_rate_timestamp: datetime

    business_original_currency: str
    investor_original_currency: str


class TicketCurrencyNormalizer:
    """
    Normalize the Business ticket range into the Investor's
    canonical currency.

    Only one FX conversion is therefore required.
    """

    METHOD_VERSION = "ticket-fx-normalization-v1"

    def __init__(
        self,
        *,
        exchange_rate_provider: ExchangeRateProvider,
    ) -> None:
        self._exchange_rate_provider = (
            exchange_rate_provider
        )

    def normalize(
        self,
        *,
        business_ticket_min: object,
        business_ticket_max: object,
        business_currency: str,
        investor_ticket_min: object,
        investor_ticket_max: object,
        investor_currency: str,
    ) -> NormalizedTicketRanges:

        business_min = _as_decimal(
            business_ticket_min,
            name="business_ticket_min",
        )

        business_max = _as_decimal(
            business_ticket_max,
            name="business_ticket_max",
        )

        investor_min = _as_decimal(
            investor_ticket_min,
            name="investor_ticket_min",
        )

        investor_max = _as_decimal(
            investor_ticket_max,
            name="investor_ticket_max",
        )

        if business_min > business_max:
            raise TicketCurrencyNormalizationError(
                "Business ticket minimum cannot "
                "exceed maximum."
            )

        if investor_min > investor_max:
            raise TicketCurrencyNormalizationError(
                "Investor ticket minimum cannot "
                "exceed maximum."
            )

        business_code = _normalize_currency_code(
            business_currency
        )

        investor_code = _normalize_currency_code(
            investor_currency
        )

        # ----------------------------------------------------
        # Identity normalization
        # ----------------------------------------------------

        if business_code == investor_code:
            return NormalizedTicketRanges(
                business_ticket_min=business_min,
                business_ticket_max=business_max,
                investor_ticket_min=investor_min,
                investor_ticket_max=investor_max,
                common_currency=investor_code,
                applied_rate=Decimal("1"),
                normalization_version=(
                    "same-currency-v1"
                ),
                exchange_rate_source=(
                    "identity"
                ),
                exchange_rate_source_version=(
                    "identity-v1"
                ),
                exchange_rate_timestamp=(
                    datetime.now().astimezone()
                ),
                business_original_currency=(
                    business_code
                ),
                investor_original_currency=(
                    investor_code
                ),
            )

        # ----------------------------------------------------
        # Cross-currency normalization
        #
        # Convert Business range into Investor currency.
        # ----------------------------------------------------

        quote = (
            self._exchange_rate_provider.get_rate(
                base_currency=business_code,
                quote_currency=investor_code,
            )
        )

        if (
            quote.base_currency
            != business_code
            or quote.quote_currency
            != investor_code
        ):
            raise TicketCurrencyNormalizationError(
                "Exchange-rate provider returned "
                "an unexpected currency pair."
            )

        normalized_business_min = (
            business_min
            * quote.rate
        )

        normalized_business_max = (
            business_max
            * quote.rate
        )

        return NormalizedTicketRanges(
            business_ticket_min=(
                normalized_business_min
            ),
            business_ticket_max=(
                normalized_business_max
            ),
            investor_ticket_min=investor_min,
            investor_ticket_max=investor_max,
            common_currency=investor_code,
            applied_rate=quote.rate,
            normalization_version=(
                f"{self.METHOD_VERSION}:"
                f"{quote.source_version}"
            ),
            exchange_rate_source=quote.source,
            exchange_rate_source_version=(
                quote.source_version
            ),
            exchange_rate_timestamp=quote.as_of,
            business_original_currency=(
                business_code
            ),
            investor_original_currency=(
                investor_code
            ),
        )


__all__ = [
    "ExchangeRateProvider",
    "ExchangeRateQuote",
    "ExchangeRateUnavailableError",
    "NormalizedTicketRanges",
    "TicketCurrencyNormalizationError",
    "TicketCurrencyNormalizer",
]