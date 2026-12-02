"""
Business Source Repository
==========================

Purpose
-------
Read-only repository for retrieving existing Business/Profile attributes
from the authoritative Raymoch `companies` table.

This repository does not modify existing Raymoch tables.

Responsibilities
----------------
    - retrieve one Business by company_id;
    - request explicit source columns only;
    - preserve raw source values;
    - return BusinessProfileSourceRecord.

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
    - resolve currency;
    - calculate or reinterpret CTI/ATS;
    - invoke E1 or E2;
    - calculate a Match Score.

Existing database state remains authoritative.
"""

from __future__ import annotations

from typing import Callable, Optional

from infrastructure.db.connection import get_connection

from matching_engine.integration.business_source import (
    BusinessProfileSourceRecord,
)


class BusinessSourceRepository:
    """
    Read-only Business source repository.
    """

    def __init__(
        self,
        connection_factory: Callable = get_connection,
    ) -> None:
        self._connection_factory = connection_factory

    def get_by_company_id(
        self,
        company_id: int,
    ) -> Optional[BusinessProfileSourceRecord]:

        self._validate_company_id(company_id)

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        id,
                        CompanyName,
                        Sector,
                        industry_id,
                        Country,
                        Region,
                        City,
                        countries_of_operation,
                        Stage,
                        created_at,
                        updated_at
                    FROM companies
                    WHERE id = %s
                    LIMIT 1
                    """,
                    (company_id,),
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                return BusinessProfileSourceRecord(
                    company_id=int(row["id"]),

                    company_name=row["CompanyName"],

                    sector=row["Sector"],

                    industry_id=(
                        int(row["industry_id"])
                        if row["industry_id"] is not None
                        else None
                    ),

                    country=row["Country"],
                    region=row["Region"],
                    city=row["City"],

                    countries_of_operation=(
                        row["countries_of_operation"]
                    ),

                    stage=row["Stage"],

                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                )

        finally:
            conn.close()

    @staticmethod
    def _validate_company_id(
        company_id: int,
    ) -> None:

        if isinstance(company_id, bool):
            raise TypeError(
                "company_id must be an integer."
            )

        if not isinstance(company_id, int):
            raise TypeError(
                "company_id must be an integer."
            )

        if company_id <= 0:
            raise ValueError(
                "company_id must be greater than zero."
            )