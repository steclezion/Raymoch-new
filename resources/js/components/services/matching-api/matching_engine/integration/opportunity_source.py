"""
Investment Opportunity Source Contract
======================================

Read-only source contract for persisted Investment Opportunities.

This layer represents source facts only.

It does NOT:
    - calculate Compatibility;
    - calculate Business Trust;
    - calculate Adaptive Evidence;
    - select Path D1 or D2;
    - calculate a Match Score.

An Investment Opportunity is a company-owned matching object.

Business Trust, when applicable, belongs to the associated Business,
not to the Opportunity itself.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional


# ============================================================
# INVESTMENT OPPORTUNITY SOURCE RECORD
# ============================================================

@dataclass(frozen=True)
class InvestmentOpportunitySourceRecord:
    """
    Persisted source state for one Investment Opportunity.

    Identity:
        opportunity_id

    Ownership:
        company_id

    Relationship-specific source attributes:
        capital range
        currency
        timing
        sectors
        countries
        funding instruments

    IMPORTANT:
        company_id identifies the Business that owns the
        Opportunity.

        This record does not imply that Business Trust exists.
        Trust applicability and Trust resolution are separate
        runtime concerns.
    """

    opportunity_id: str
    company_id: int

    title: str
    description: Optional[str]

    amount_min: Decimal
    amount_max: Decimal
    currency_code: str

    start_from_month: int
    start_to_month: int

    status: str

    published_at: Optional[datetime]
    closes_at: Optional[datetime]

    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    sector_ids: tuple[int, ...] = ()
    country_ids: tuple[int, ...] = ()
    funding_instrument_ids: tuple[int, ...] = ()