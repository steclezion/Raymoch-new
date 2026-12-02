"""
ExchangeRate-API Provider
=========================

Infrastructure adapter for the ExchangeRate-API open-access
endpoint.

Matching logic does not depend directly on this provider.
It implements the ExchangeRateProvider boundary consumed by the
TicketCurrencyNormalizer.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from threading import RLock
from urllib.error import (
    HTTPError,
    URLError,
)
from urllib.request import (
    Request,
    urlopen,
)

from matching_engine.integration.ticket_currency_normalization import (
    ExchangeRateQuote,
    ExchangeRateUnavailableError,
)


EXCHANGE_RATE_API_SOURCE = (
    "exchange-rate-api-open"
)

EXCHANGE_RATE_API_VERSION = (
    "open-v6"
)

EXCHANGE_RATE_API_BASE_URL = (
    "https://open.er-api.com/v6/latest"
)


@dataclass(
    frozen=True,
    slots=True,
)
class _CachedRateTable:
    base_currency: str

    rates: dict[
        str,
        Decimal,
    ]

    as_of: datetime
    next_update: datetime


class ExchangeRateAPIProvider:
    """
    Resolve ISO-4217 exchange rates from ExchangeRate-API.

    Responses are cached by base currency until the provider's
    advertised next-update timestamp.
    """

    def __init__(
        self,
        *,
        timeout_seconds: float = 5.0,
    ) -> None:

        if timeout_seconds <= 0:
            raise ValueError(
                "timeout_seconds must be positive."
            )

        self._timeout_seconds = (
            float(timeout_seconds)
        )

        self._cache: dict[
            str,
            _CachedRateTable,
        ] = {}

        self._lock = RLock()

    @staticmethod
    def _currency_code(
        value: str,
    ) -> str:

        if (
            not isinstance(value, str)
            or not value.strip()
        ):
            raise ExchangeRateUnavailableError(
                "Currency code must be a "
                "non-empty string."
            )

        code = value.strip().upper()

        if len(code) != 3:
            raise ExchangeRateUnavailableError(
                "Currency code must contain "
                "exactly three characters."
            )

        return code

    def _fetch_rate_table(
        self,
        *,
        base_currency: str,
    ) -> _CachedRateTable:

        url = (
            f"{EXCHANGE_RATE_API_BASE_URL}/"
            f"{base_currency}"
        )

        request = Request(
            url,
            headers={
                "Accept": "application/json",
                "User-Agent": (
                    "Raymoch-Matching-Engine/1.0"
                ),
            },
            method="GET",
        )

        try:
            with urlopen(
                request,
                timeout=self._timeout_seconds,
            ) as response:

                payload = json.loads(
                    response.read().decode(
                        "utf-8"
                    )
                )

        except (
            HTTPError,
            URLError,
            TimeoutError,
            json.JSONDecodeError,
        ) as exc:
            raise ExchangeRateUnavailableError(
                "Exchange-rate source could "
                "not be reached."
            ) from exc

        if payload.get("result") != "success":
            raise ExchangeRateUnavailableError(
                "Exchange-rate source returned "
                f"an error: {payload!r}"
            )

        returned_base = str(
            payload.get(
                "base_code",
                "",
            )
        ).upper()

        if returned_base != base_currency:
            raise ExchangeRateUnavailableError(
                "Exchange-rate source returned "
                "an unexpected base currency."
            )

        raw_rates = payload.get("rates")

        if not isinstance(
            raw_rates,
            dict,
        ):
            raise ExchangeRateUnavailableError(
                "Exchange-rate response does not "
                "contain a rates mapping."
            )

        rates: dict[
            str,
            Decimal,
        ] = {}

        for code, raw_rate in raw_rates.items():
            try:
                rate = Decimal(
                    str(raw_rate)
                )
            except (
                InvalidOperation,
                ValueError,
                TypeError,
            ):
                continue

            if (
                rate.is_finite()
                and rate > 0
            ):
                rates[
                    str(code).upper()
                ] = rate

        if not rates:
            raise ExchangeRateUnavailableError(
                "Exchange-rate source returned "
                "no usable rates."
            )

        try:
            as_of = datetime.fromtimestamp(
                int(
                    payload[
                        "time_last_update_unix"
                    ]
                ),
                tz=timezone.utc,
            )

            next_update = (
                datetime.fromtimestamp(
                    int(
                        payload[
                            "time_next_update_unix"
                        ]
                    ),
                    tz=timezone.utc,
                )
            )

        except (
            KeyError,
            TypeError,
            ValueError,
            OverflowError,
        ) as exc:
            raise ExchangeRateUnavailableError(
                "Exchange-rate source did not "
                "provide valid timestamps."
            ) from exc

        return _CachedRateTable(
            base_currency=base_currency,
            rates=rates,
            as_of=as_of,
            next_update=next_update,
        )

    def _get_rate_table(
        self,
        *,
        base_currency: str,
    ) -> _CachedRateTable:

        now = datetime.now(
            timezone.utc
        )

        with self._lock:
            cached = self._cache.get(
                base_currency
            )

            if (
                cached is not None
                and now
                < cached.next_update
            ):
                return cached

            fresh = self._fetch_rate_table(
                base_currency=base_currency
            )

            self._cache[
                base_currency
            ] = fresh

            return fresh

    def get_rate(
        self,
        *,
        base_currency: str,
        quote_currency: str,
    ) -> ExchangeRateQuote:

        base = self._currency_code(
            base_currency
        )

        quote = self._currency_code(
            quote_currency
        )

        if base == quote:
            return ExchangeRateQuote(
                base_currency=base,
                quote_currency=quote,
                rate=Decimal("1"),
                source=EXCHANGE_RATE_API_SOURCE,
                source_version=(
                    EXCHANGE_RATE_API_VERSION
                ),
                as_of=datetime.now(
                    timezone.utc
                ),
            )

        table = self._get_rate_table(
            base_currency=base
        )

        rate = table.rates.get(
            quote
        )

        if rate is None:
            raise ExchangeRateUnavailableError(
                "No exchange rate is available "
                f"for {base}->{quote}."
            )

        return ExchangeRateQuote(
            base_currency=base,
            quote_currency=quote,
            rate=rate,
            source=EXCHANGE_RATE_API_SOURCE,
            source_version=(
                EXCHANGE_RATE_API_VERSION
            ),
            as_of=table.as_of,
        )


__all__ = [
    "EXCHANGE_RATE_API_SOURCE",
    "EXCHANGE_RATE_API_VERSION",
    "ExchangeRateAPIProvider",
]