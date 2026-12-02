"""
Investor Source Repository
==========================

Purpose
-------
Read-only repository for retrieving existing Investor/Profile attributes
from the authoritative Raymoch `investors` table and its normalized
Investor child tables.

This repository does not modify existing Raymoch tables.

Responsibilities
----------------
    - retrieve one Investor by investor_id;
    - request explicit source columns only;
    - retrieve normalized Investor child attributes;
    - preserve raw source values;
    - return InvestorProfileSourceRecord.

Non-responsibilities
--------------------
This repository does NOT:

    - calculate Sector Fit;
    - calculate Geographic Fit;
    - calculate Ticket Fit;
    - calculate Objective Fit;
    - calculate Instrument Fit;
    - calculate Stage Fit;
    - calculate Compatibility;
    - normalize currency;
    - calculate Trust;
    - calculate Historical Evidence;
    - calculate Adaptive Evidence;
    - invoke E1 or E2;
    - calculate a Match Score.

Existing database state remains authoritative.
"""

from __future__ import annotations

from typing import Callable, Optional

from infrastructure.db.connection import get_connection

from matching_engine.integration.investor_source import (
    InvestorProfileSourceRecord,
    InvestorSupportedObjectiveSourceRecord,
)


class InvestorSourceRepository:
    """
    Read-only Investor source repository.
    """

    def __init__(
        self,
        connection_factory: Callable = get_connection,
    ) -> None:
        self._connection_factory = connection_factory

    def get_by_investor_id(
        self,
        investor_id: int,
    ) -> Optional[InvestorProfileSourceRecord]:

        self._validate_investor_id(investor_id)

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:

                # ====================================================
                # INVESTOR PARENT
                # ====================================================

                cursor.execute(
                    """
                    SELECT
                        id,
                        user_id,
                        investor_class,
                        investor_subtype,
                        account_type_id,
                        ticket_min,
                        ticket_max,
                        ticket_currency_id,
                        investment_objective,
                        investment_mandate,
                        investment_strategy,
                        investment_restrictions,
                        verified_companies_only,
                        status,
                        created_at,
                        updated_at
                    FROM investors
                    WHERE id = %s
                    LIMIT 1
                    """,
                    (investor_id,),
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                # ====================================================
                # TARGET SECTORS
                # ====================================================

                cursor.execute(
                    """
                    SELECT
                        sector_id
                    FROM investor_sectors
                    WHERE investor_id = %s
                    ORDER BY sector_id
                    """,
                    (investor_id,),
                )

                sector_ids = tuple(
                    int(child_row["sector_id"])
                    for child_row in cursor.fetchall()
                )

                # ====================================================
                # TARGET COUNTRIES
                # ====================================================

                cursor.execute(
                    """
                    SELECT
                        country_id
                    FROM investor_target_countries
                    WHERE investor_id = %s
                    ORDER BY country_id
                    """,
                    (investor_id,),
                )

                target_country_ids = tuple(
                    int(child_row["country_id"])
                    for child_row in cursor.fetchall()
                )

                # ====================================================
                # TARGET INDUSTRIES
                # ====================================================

                cursor.execute(
                    """
                    SELECT
                        industry_id
                    FROM investor_target_industries
                    WHERE investor_id = %s
                    ORDER BY industry_id
                    """,
                    (investor_id,),
                )

                target_industry_ids = tuple(
                    int(child_row["industry_id"])
                    for child_row in cursor.fetchall()
                )

                # ====================================================
                # TARGET STAGES
                # ====================================================

                cursor.execute(
                    """
                    SELECT
                        stage_id
                    FROM investor_target_stages
                    WHERE investor_id = %s
                    ORDER BY stage_id
                    """,
                    (investor_id,),
                )

                target_stage_ids = tuple(
                    int(child_row["stage_id"])
                    for child_row in cursor.fetchall()
                )

                # ====================================================
                # FUNDING INSTRUMENTS
                # ====================================================

                cursor.execute(
                    """
                    SELECT
                        funding_instrument_id
                    FROM investor_funding_instruments
                    WHERE investor_id = %s
                    ORDER BY funding_instrument_id
                    """,
                    (investor_id,),
                )

                funding_instrument_ids = tuple(
                    int(
                        child_row[
                            "funding_instrument_id"
                        ]
                    )
                    for child_row in cursor.fetchall()
                )

                # ====================================================
                # SUPPORTED FUNDING OBJECTIVES
                # ====================================================

                cursor.execute(
                    """
                    SELECT
                        objective_id,
                        objective_source,
                        source_field,
                        objective_taxonomy_version
                    FROM investor_supported_objectives
                    WHERE investor_id = %s
                    ORDER BY objective_id
                    """,
                    (investor_id,),
                )

                supported_objectives = tuple(
                    InvestorSupportedObjectiveSourceRecord(
                        objective_id=int(
                            child_row["objective_id"]
                        ),
                        objective_source=(
                            child_row["objective_source"]
                        ),
                        source_field=(
                            child_row["source_field"]
                        ),
                        objective_taxonomy_version=(
                            child_row[
                                "objective_taxonomy_version"
                            ]
                        ),
                    )
                    for child_row in cursor.fetchall()
                )

                # ====================================================
                # SOURCE RECORD
                # ====================================================

                return InvestorProfileSourceRecord(
                    investor_id=int(row["id"]),
                    user_id=int(row["user_id"]),

                    investor_class=str(
                        row["investor_class"]
                    ),
                    investor_subtype=str(
                        row["investor_subtype"]
                    ),

                    account_type_id=(
                        int(row["account_type_id"])
                        if row["account_type_id"]
                        is not None
                        else None
                    ),

                    status=str(row["status"]),

                    ticket_min=row["ticket_min"],
                    ticket_max=row["ticket_max"],

                    ticket_currency_id=(
                        int(row["ticket_currency_id"])
                        if row["ticket_currency_id"]
                        is not None
                        else None
                    ),

                    investment_objective=(
                        row["investment_objective"]
                    ),
                    investment_mandate=(
                        row["investment_mandate"]
                    ),
                    investment_strategy=(
                        row["investment_strategy"]
                    ),
                    investment_restrictions=(
                        row["investment_restrictions"]
                    ),

                    verified_companies_only=bool(
                        row["verified_companies_only"]
                    ),

                    sector_ids=sector_ids,

                    target_country_ids=(
                        target_country_ids
                    ),

                    target_industry_ids=(
                        target_industry_ids
                    ),

                    target_stage_ids=(
                        target_stage_ids
                    ),

                    funding_instrument_ids=(
                        funding_instrument_ids
                    ),

                    supported_objectives=(
                        supported_objectives
                    ),

                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                )

        finally:
            conn.close()

    @staticmethod
    def _validate_investor_id(
        investor_id: int,
    ) -> None:

        if isinstance(investor_id, bool):
            raise TypeError(
                "investor_id must be an integer."
            )

        if not isinstance(investor_id, int):
            raise TypeError(
                "investor_id must be an integer."
            )

        if investor_id <= 0:
            raise ValueError(
                "investor_id must be greater than zero."
            )