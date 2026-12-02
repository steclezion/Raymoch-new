"""
Business Matching Input Contracts
=================================

Purpose
-------
This module defines the canonical application-layer contracts for a
Business entering the Matching system in the Business role, primarily
for an active capital-seeking Matching application.

These values represent current application intent.

They are intentionally separate from persistent Business/Profile data
already stored in `companies` and its linked Raymoch tables.

Examples of existing Business source information:
    - company identity
    - sector / industry
    - Business stage
    - operating geography
    - company characteristics
    - CTI / ATS or other applicable Trust information
    - historical company information

Examples of application-specific information represented here:
    - requested capital structure
    - requested currency
    - funding purpose
    - use of funds
    - project / investment objective
    - target market context
    - structured target countries
    - accepted funding instruments

Architectural distinction
-------------------------

    Business Profile Data
            +
    Business Matching Application Inputs
            ↓
    Resolved Business Source State
            ↓
    Relationship Feature Construction
            ↓
    Inference Layer

This module does NOT:
    - query or write MySQL;
    - determine account access;
    - decide whether the Business may seek investment;
    - calculate Compatibility;
    - calculate Ticket Fit;
    - calculate Objective Fit;
    - calculate Instrument Fit;
    - calculate Trust;
    - invoke E1 / E2;
    - calculate a Match Score.

Multi-valued application inputs are represented through linked
contracts/tables rather than encoded as comma-separated strings.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional


AMOUNT_MODE_SPECIFIC = "specific"
AMOUNT_MODE_RANGE = "range"

VALID_AMOUNT_MODES = frozenset(
    {
        AMOUNT_MODE_SPECIFIC,
        AMOUNT_MODE_RANGE,
    }
)


@dataclass(frozen=True)
class BusinessMatchingInputCreateRequest:
    """
    Request to create the Business-specific source-input record for
    one existing parent Matching application.

    `application_id` must refer to an authorized Business Matching
    application created through MatchingApplicationService.

    Existing Business/Profile attributes such as sector, industry,
    operating geography, and stage do not belong here.

    Application-specific multi-valued inputs are carried as immutable
    ID tuples and persisted through normalized linked tables.
    """

    application_id: int

    amount_mode: str = AMOUNT_MODE_SPECIFIC

    capital_requested: Optional[Decimal] = None
    capital_min: Optional[Decimal] = None
    capital_max: Optional[Decimal] = None

    currency_id: Optional[int] = None

    funding_purpose: Optional[str] = None
    use_of_funds: Optional[str] = None
    project_objective: Optional[str] = None
    target_market: Optional[str] = None

    target_country_ids: tuple[int, ...] = ()
    funding_instrument_ids: tuple[int, ...] = ()
    funding_objective_ids: tuple[int, ...] = ()
    objective_source: str = "matching_application"
    objective_source_field: str = "funding_objective_ids"
    objective_taxonomy_version: str = "funding-objective-v1"


@dataclass(frozen=True)
class BusinessMatchingInputRecord:
    """
    Persisted Business Matching input record.

    This record is linked one-to-one with the parent
    `matching_applications` row through application_id.

    Multi-valued application-specific selections are loaded from
    normalized linked tables.

    Existing Business/Profile attributes and derived Matching
    variables are deliberately excluded.
    """

    input_id: int
    application_id: int

    amount_mode: str

    capital_requested: Optional[Decimal]
    capital_min: Optional[Decimal]
    capital_max: Optional[Decimal]

    currency_id: Optional[int]

    funding_purpose: Optional[str]
    use_of_funds: Optional[str]
    project_objective: Optional[str]
    target_market: Optional[str]

    target_country_ids: tuple[int, ...] = ()
    funding_instrument_ids: tuple[int, ...] = ()
    funding_objective_ids: tuple[int, ...] = ()

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


def validate_business_matching_input_request(
    request: BusinessMatchingInputCreateRequest,
) -> None:
    """
    Validate a complete Business Matching input request.

    Used when the application is being finally submitted.
    """

    _validate_business_matching_input_structure(
        request,
        require_complete_amount=True,
    )




def validate_business_matching_draft_request(
    request: BusinessMatchingInputCreateRequest,
) -> None:
    """
    Validate partial Business Matching input state while the
    application remains in DRAFT.

    Incomplete monetary entry is allowed while the user is
    still working.
    """

    _validate_business_matching_input_structure(
        request,
        require_complete_amount=False,
    )


def _validate_business_matching_input_structure(
    request: BusinessMatchingInputCreateRequest,
    *,
    require_complete_amount: bool,
) -> None:
    """
    Validate structural/domain constraints shared by draft
    persistence and final submission.
    """

    _validate_positive_integer(
        "application_id",
        request.application_id,
    )

    if not isinstance(request.amount_mode, str):
        raise TypeError(
            "amount_mode must be a string."
        )

    if request.amount_mode not in VALID_AMOUNT_MODES:
        raise ValueError(
            "amount_mode must be either "
            "'specific' or 'range'."
        )

    _validate_optional_positive_decimal(
        "capital_requested",
        request.capital_requested,
    )

    _validate_optional_positive_decimal(
        "capital_min",
        request.capital_min,
    )

    _validate_optional_positive_decimal(
        "capital_max",
        request.capital_max,
    )

    # ----------------------------------------------------------
    # Specific amount
    # ----------------------------------------------------------

    if request.amount_mode == AMOUNT_MODE_SPECIFIC:

        if (
            require_complete_amount
            and request.capital_requested is None
        ):
            raise ValueError(
                "capital_requested is required when "
                "amount_mode is 'specific'."
            )

        if request.capital_min is not None:
            raise ValueError(
                "capital_min must be None when "
                "amount_mode is 'specific'."
            )

        if request.capital_max is not None:
            raise ValueError(
                "capital_max must be None when "
                "amount_mode is 'specific'."
            )

    # ----------------------------------------------------------
    # Range amount
    # ----------------------------------------------------------

    if request.amount_mode == AMOUNT_MODE_RANGE:

        if request.capital_requested is not None:
            raise ValueError(
                "capital_requested must be None when "
                "amount_mode is 'range'."
            )

        if require_complete_amount:

            if request.capital_min is None:
                raise ValueError(
                    "capital_min is required when "
                    "amount_mode is 'range'."
                )

            if request.capital_max is None:
                raise ValueError(
                    "capital_max is required when "
                    "amount_mode is 'range'."
                )

        if (
            request.capital_min is not None
            and request.capital_max is not None
            and request.capital_min
            > request.capital_max
        ):
            raise ValueError(
                "capital_min cannot be greater than "
                "capital_max."
            )

    # ----------------------------------------------------------
    # Currency
    # ----------------------------------------------------------

    if request.currency_id is not None:
        _validate_positive_integer(
            "currency_id",
            request.currency_id,
        )

    # ----------------------------------------------------------
    # Narrative inputs
    # ----------------------------------------------------------

    _validate_optional_text(
        "funding_purpose",
        request.funding_purpose,
    )

    _validate_optional_text(
        "use_of_funds",
        request.use_of_funds,
    )

    _validate_optional_text(
        "project_objective",
        request.project_objective,
    )

    _validate_optional_text(
        "target_market",
        request.target_market,
    )

    # ----------------------------------------------------------
    # Multi-valued structured inputs
    # ----------------------------------------------------------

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












def _validate_optional_positive_decimal(
    field_name: str,
    value: Optional[Decimal],
) -> None:
    if value is None:
        return

    if not isinstance(value, Decimal):
        raise TypeError(
            f"{field_name} must be a Decimal "
            "when supplied."
        )

    if value <= Decimal("0"):
        raise ValueError(
            f"{field_name} must be greater than zero."
        )


def _validate_positive_integer(
    field_name: str,
    value: int,
) -> None:
    if isinstance(value, bool):
        raise TypeError(
            f"{field_name} must be an integer."
        )

    if not isinstance(value, int):
        raise TypeError(
            f"{field_name} must be an integer."
        )

    if value <= 0:
        raise ValueError(
            f"{field_name} must be greater than zero."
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
        _validate_positive_integer(
            field_name,
            value,
        )

        if value in seen:
            raise ValueError(
                f"{field_name} cannot contain "
                "duplicate IDs."
            )

        seen.add(value)


def _validate_optional_text(
    field_name: str,
    value: Optional[str],
) -> None:
    if value is None:
        return

    if not isinstance(value, str):
        raise TypeError(
            f"{field_name} must be a string when supplied."
        )

    if not value.strip():
        raise ValueError(
            f"{field_name} cannot be blank when supplied."
        )