"""
Investor Source Contracts
=========================

Purpose
-------
Defines the canonical raw Investor profile source state used by the
Matching integration layer before inference calculations begin.

The source state is retrieved from the authoritative Raymoch Investor
profile tables:

    investors

and its normalized child tables:

    investor_sectors
    investor_target_countries
    investor_target_industries
    investor_target_stages
    investor_funding_instruments
    investor_supported_objectives

Architecture
------------

    investors + normalized Investor child tables
                    ↓
        InvestorProfileSourceRecord
                    ↓
        Investor Source Resolution
                    ↓
        Relationship Feature Construction
                    ↓
               Inference Layer

Important
---------
This module preserves source-domain information.

It does NOT:

    - query or write MySQL;
    - calculate Sector Fit;
    - calculate Geographic Fit;
    - normalize currency;
    - calculate Ticket Fit;
    - calculate Objective Fit;
    - calculate Instrument Fit;
    - calculate Stage Fit;
    - calculate Compatibility;
    - calculate Trust;
    - calculate Historical Evidence;
    - calculate Adaptive Evidence;
    - invoke E1 / E2;
    - calculate a Match Score.

Raw database identifiers remain raw source identifiers here.

For example:

    sector_id = 13

remains:

    sector_ids = (13,)

It is not converted here into a canonical sector identifier or
Sector Fit score.

Source retrieval != source resolution != inference.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional


# ============================================================
# NORMALIZED OBJECTIVE SOURCE
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class InvestorSupportedObjectiveSourceRecord:
    """
    One normalized Investor-supported funding objective.

    The additional provenance fields are preserved because the
    Investor objective table already records how the objective
    was established and under which taxonomy version.
    """

    objective_id: int

    objective_source: Optional[str]
    source_field: Optional[str]

    objective_taxonomy_version: Optional[str]


# ============================================================
# INVESTOR PROFILE SOURCE
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class InvestorProfileSourceRecord:
    """
    Raw persistent Investor profile state retrieved from Raymoch SQL.

    Parent attributes originate from `investors`.

    Multi-valued profile attributes originate from normalized
    Investor child tables.

    These values have not yet been converted into relationship-fit
    inputs.
    """

    # --------------------------------------------------------
    # PROFILE IDENTITY
    # --------------------------------------------------------

    investor_id: int
    user_id: int

    investor_class: str
    investor_subtype: str

    account_type_id: Optional[int]

    status: str

    # --------------------------------------------------------
    # INVESTMENT TICKET
    # --------------------------------------------------------

    ticket_min: Optional[Decimal]
    ticket_max: Optional[Decimal]

    ticket_currency_id: Optional[int]

    # --------------------------------------------------------
    # PROFILE TEXT / POLICY SOURCE STATE
    # --------------------------------------------------------

    investment_objective: Optional[str]
    investment_mandate: Optional[str]
    investment_strategy: Optional[str]
    investment_restrictions: Optional[str]

    verified_companies_only: bool

    # --------------------------------------------------------
    # NORMALIZED PROFILE DIMENSIONS
    # --------------------------------------------------------

    sector_ids: tuple[int, ...] = ()

    target_country_ids: tuple[int, ...] = ()

    target_industry_ids: tuple[int, ...] = ()

    target_stage_ids: tuple[int, ...] = ()

    funding_instrument_ids: tuple[int, ...] = ()

    supported_objectives: tuple[
        InvestorSupportedObjectiveSourceRecord,
        ...
    ] = ()

    # --------------------------------------------------------
    # SOURCE TIMESTAMPS
    # --------------------------------------------------------

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None