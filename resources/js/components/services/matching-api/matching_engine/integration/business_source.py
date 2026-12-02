"""
Business Source Contracts
=========================

Purpose
-------
Defines the canonical raw Business source record used by the Matching
integration layer before inference calculations begin.

This record represents existing Business/Profile information obtained from
the authoritative Raymoch database.

It is intentionally separate from:

    - Business Matching UI inputs;
    - derived relationship features;
    - Compatibility;
    - Trust;
    - Adaptive Evidence;
    - E1 / E2;
    - Match Score calculation.

Architecture
------------

    Existing companies data
            ↓
    BusinessProfileSourceRecord

    Current application data
            ↓
    BusinessMatchingInputRecord

            ↓
    Business Source Assembly
            ↓
    inference-ready source state

Important
---------
Values are preserved in their source-domain representation here.

For example:
    - sector/industry identifiers are not converted into Sector Fit;
    - geography identifiers are not converted into Geographic Fit;
    - Stage is not converted into Stage Fit;
    - capital amount is not currency-normalized;
    - CTI/ATS is not interpreted here as Matching Trust.

Source retrieval != inference.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional


@dataclass(frozen=True)
class BusinessProfileSourceRecord:
    """
    Raw existing Business profile state retrieved from Raymoch SQL.

    The repository preserves source values. Later source adapters and
    calculators determine how applicable values are normalized or compared.
    """

    company_id: int
    company_name: Optional[str]

    sector: Any
    industry_id: Optional[int]

    country: Any
    region: Any
    city: Any
    countries_of_operation: Any

    stage: Any

    created_at: Optional[datetime]
    updated_at: Optional[datetime]