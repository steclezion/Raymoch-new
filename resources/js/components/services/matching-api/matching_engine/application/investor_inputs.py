"""
Investor Matching Input Contracts
=================================

Purpose
-------
Canonical application-layer contracts for saving the matching-relevant
state of an existing Investor Profile.

These objects do not create Investor identities.

The authenticated user's active Investor Profile is resolved upstream by
MatchingAccessService / MatchingApplicationService.

The persistence layer updates only matching-relevant Investor source
attributes belonging to that already-existing Investor Profile.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


@dataclass(frozen=True)
class InvestorMatchingInputSaveRequest:
    """
    Complete Investor matching-input state submitted by the UI.

    `application_id` identifies the parent Matching application.

    `investor_id` is the already-resolved Investor Profile identifier.
    It must never be trusted directly from browser identity state;
    the service validates it against the parent application.

    Reference collections contain canonical database IDs.
    """

    application_id: int
    investor_id: int

    ticket_min: Optional[Decimal] = None
    ticket_max: Optional[Decimal] = None
    ticket_currency_id: Optional[int] = None

    investment_objective: Optional[str] = None
    investment_mandate: Optional[str] = None
    investment_restrictions: Optional[str] = None

    verified_companies_only: bool = False

    sector_ids: tuple[int, ...] = ()
    target_country_ids: tuple[int, ...] = ()
    target_industry_ids: tuple[int, ...] = ()
    target_stage_ids: tuple[int, ...] = ()
    funding_instrument_ids: tuple[int, ...] = ()
    supported_objective_ids: tuple[int, ...] = ()

    objective_source: str = "matching_application"
    objective_source_field: str = "supported_objective_ids"
    objective_taxonomy_version: str = "funding-objective-v1"


@dataclass(frozen=True)
class InvestorMatchingInputSaveResult:
    """
    Result returned after an Investor matching-input transaction commits.
    """

    investor_id: int

    ticket_min: Optional[Decimal]
    ticket_max: Optional[Decimal]
    ticket_currency_id: Optional[int]

    investment_objective: Optional[str]
    investment_mandate: Optional[str]
    investment_strategy: Optional[str]
    investment_restrictions: Optional[str]

    verified_companies_only: bool

    sector_ids: tuple[int, ...]
    target_country_ids: tuple[int, ...]
    target_industry_ids: tuple[int, ...]
    target_stage_ids: tuple[int, ...]
    funding_instrument_ids: tuple[int, ...]
    supported_objective_ids: tuple[int, ...]