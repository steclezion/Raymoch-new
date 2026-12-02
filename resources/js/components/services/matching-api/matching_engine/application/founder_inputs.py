from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional


AMOUNT_MODE_SPECIFIC = "specific"
AMOUNT_MODE_RANGE = "range"

_VALID_AMOUNT_MODES = {
    AMOUNT_MODE_SPECIFIC,
    AMOUNT_MODE_RANGE,
}


@dataclass(frozen=True)
class FounderMatchingInputCreateRequest:
    """
    Founder / Entrepreneur application-owned matching source state.

    Founder identity remains in the founders table.

    Venture-specific funding state belongs here because the Founder
    does not yet have an operating Business profile from which these
    attributes could be resolved.
    """

    application_id: int

    amount_mode: str = AMOUNT_MODE_SPECIFIC

    capital_requested: Optional[Decimal] = None
    capital_min: Optional[Decimal] = None
    capital_max: Optional[Decimal] = None

    currency_id: Optional[int] = None
    venture_stage_id: Optional[int] = None

    venture_name: Optional[str] = None
    venture_summary: Optional[str] = None

    funding_purpose: Optional[str] = None
    use_of_funds: Optional[str] = None
    project_objective: Optional[str] = None
    target_market: Optional[str] = None

    sector_ids: tuple[int, ...] = ()
    industry_ids: tuple[int, ...] = ()
    target_country_ids: tuple[int, ...] = ()
    funding_instrument_ids: tuple[int, ...] = ()
    funding_objective_ids: tuple[int, ...] = ()


@dataclass(frozen=True)
class FounderMatchingInputRecord:
    """
    Persisted Founder-specific Matching application source state.
    """

    input_id: int
    application_id: int

    amount_mode: str

    capital_requested: Optional[Decimal]
    capital_min: Optional[Decimal]
    capital_max: Optional[Decimal]

    currency_id: Optional[int]
    venture_stage_id: Optional[int]

    venture_name: Optional[str]
    venture_summary: Optional[str]

    funding_purpose: Optional[str]
    use_of_funds: Optional[str]
    project_objective: Optional[str]
    target_market: Optional[str]

    sector_ids: tuple[int, ...] = ()
    industry_ids: tuple[int, ...] = ()
    target_country_ids: tuple[int, ...] = ()
    funding_instrument_ids: tuple[int, ...] = ()
    funding_objective_ids: tuple[int, ...] = ()

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


def validate_founder_matching_draft_request(
    request: FounderMatchingInputCreateRequest,
) -> None:
    """
    Validate structural correctness for an incomplete Founder draft.

    Draft validation deliberately permits missing application fields.
    """

    _validate_structure(request)


def validate_founder_matching_input_request(
    request: FounderMatchingInputCreateRequest,
) -> None:
    """
    Validate a complete Founder Matching submission.

    This follows the fields currently required by the Founder UI:
        - venture concept;
        - venture sector;
        - intended market;
        - venture stage;
        - capital requested;
        - currency;
        - intended use of capital;
        - acceptable financing instrument.
    """

    _validate_structure(request)

    if not _has_text(request.venture_summary):
        raise ValueError(
            "venture_summary is required for Founder submission."
        )

    if not request.sector_ids:
        raise ValueError(
            "At least one Founder venture sector is required."
        )

    if not request.target_country_ids:
        raise ValueError(
            "At least one Founder target country is required."
        )

    if request.venture_stage_id is None:
        raise ValueError(
            "venture_stage_id is required for Founder submission."
        )

    if request.currency_id is None:
        raise ValueError(
            "currency_id is required for Founder submission."
        )

    if not _has_text(request.use_of_funds):
        raise ValueError(
            "use_of_funds is required for Founder submission."
        )

    if not request.funding_instrument_ids:
        raise ValueError(
            "At least one Founder funding instrument is required."
        )

    if request.amount_mode == AMOUNT_MODE_SPECIFIC:

        if (
            request.capital_requested is None
            or request.capital_requested <= 0
        ):
            raise ValueError(
                "capital_requested must be greater than zero "
                "for amount_mode='specific'."
            )

    elif request.amount_mode == AMOUNT_MODE_RANGE:

        if (
            request.capital_min is None
            or request.capital_max is None
        ):
            raise ValueError(
                "capital_min and capital_max are required "
                "for amount_mode='range'."
            )

        if request.capital_min <= 0:
            raise ValueError(
                "capital_min must be greater than zero."
            )

        if request.capital_max <= 0:
            raise ValueError(
                "capital_max must be greater than zero."
            )

        if request.capital_min > request.capital_max:
            raise ValueError(
                "capital_min cannot exceed capital_max."
            )


def _validate_structure(
    request: FounderMatchingInputCreateRequest,
) -> None:

    if not isinstance(
        request,
        FounderMatchingInputCreateRequest,
    ):
        raise TypeError(
            "request must be a "
            "FounderMatchingInputCreateRequest."
        )

    _require_positive_integer(
        "application_id",
        request.application_id,
    )

    if request.amount_mode not in _VALID_AMOUNT_MODES:
        raise ValueError(
            "amount_mode must be 'specific' or 'range'."
        )

    _validate_optional_decimal(
        "capital_requested",
        request.capital_requested,
    )

    _validate_optional_decimal(
        "capital_min",
        request.capital_min,
    )

    _validate_optional_decimal(
        "capital_max",
        request.capital_max,
    )

    if (
        request.capital_min is not None
        and request.capital_max is not None
        and request.capital_min > request.capital_max
    ):
        raise ValueError(
            "capital_min cannot exceed capital_max."
        )

    _validate_optional_positive_integer(
        "currency_id",
        request.currency_id,
    )

    _validate_optional_positive_integer(
        "venture_stage_id",
        request.venture_stage_id,
    )

    for field_name, value in (
        ("venture_name", request.venture_name),
        ("venture_summary", request.venture_summary),
        ("funding_purpose", request.funding_purpose),
        ("use_of_funds", request.use_of_funds),
        ("project_objective", request.project_objective),
        ("target_market", request.target_market),
    ):
        _validate_optional_text(
            field_name,
            value,
        )

    _validate_id_tuple(
        "sector_ids",
        request.sector_ids,
    )

    _validate_id_tuple(
        "industry_ids",
        request.industry_ids,
    )

    _validate_id_tuple(
        "target_country_ids",
        request.target_country_ids,
    )

    _validate_id_tuple(
        "funding_instrument_ids",
        request.funding_instrument_ids,
    )

    _validate_id_tuple(
        "funding_objective_ids",
        request.funding_objective_ids,
    )


def _require_positive_integer(
    field_name: str,
    value: int,
) -> None:

    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or value <= 0
    ):
        raise ValueError(
            f"{field_name} must be a positive integer."
        )


def _validate_optional_positive_integer(
    field_name: str,
    value: Optional[int],
) -> None:

    if value is None:
        return

    _require_positive_integer(
        field_name,
        value,
    )


def _validate_optional_decimal(
    field_name: str,
    value: Optional[Decimal],
) -> None:

    if value is None:
        return

    if isinstance(value, bool):
        raise TypeError(
            f"{field_name} must be numeric."
        )

    if not isinstance(
        value,
        (Decimal, int, float),
    ):
        raise TypeError(
            f"{field_name} must be numeric."
        )

    if value < 0:
        raise ValueError(
            f"{field_name} cannot be negative."
        )


def _validate_optional_text(
    field_name: str,
    value: Optional[str],
) -> None:

    if value is None:
        return

    if not isinstance(value, str):
        raise TypeError(
            f"{field_name} must be a string or None."
        )


def _validate_id_tuple(
    field_name: str,
    values: tuple[int, ...],
) -> None:

    if not isinstance(values, tuple):
        raise TypeError(
            f"{field_name} must be a tuple."
        )

    seen: set[int] = set()

    for value in values:

        _require_positive_integer(
            field_name,
            value,
        )

        if value in seen:
            raise ValueError(
                f"{field_name} contains duplicate id "
                f"{value}."
            )

        seen.add(value)


def _has_text(
    value: Optional[str],
) -> bool:

    return (
        isinstance(value, str)
        and bool(value.strip())
    )


__all__ = [
    "AMOUNT_MODE_RANGE",
    "AMOUNT_MODE_SPECIFIC",
    "FounderMatchingInputCreateRequest",
    "FounderMatchingInputRecord",
    "validate_founder_matching_draft_request",
    "validate_founder_matching_input_request",
]
