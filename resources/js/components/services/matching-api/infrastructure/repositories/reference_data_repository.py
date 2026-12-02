"""
Reference Data Repository
=========================

Purpose
-------
Read-only repository for retrieving canonical Raymoch reference data
used by the Matching integration layer.

Authoritative reference tables:

    sectors
    countries_all
    stages
    funding_instruments
    funding_objectives
    ticket_currency

Responsibilities
----------------
    - retrieve reference rows by authoritative database ID;
    - request explicit source columns only;
    - preserve reference-table values;
    - return typed reference records.

Non-responsibilities
--------------------
This repository does NOT:

    - calculate relationship-fit scores;
    - calculate Compatibility;
    - perform exchange-rate conversion;
    - infer taxonomy relationships;
    - calculate Geographic containment;
    - invoke E1 or E2;
    - calculate a Match Score.

Existing database state remains authoritative.
"""

from __future__ import annotations

from typing import Callable, Optional

from infrastructure.db.connection import get_connection

from matching_engine.integration.reference_resolution import (
    CurrencyReferenceRecord,
    FundingInstrumentReferenceRecord,
    FundingObjectiveReferenceRecord,
    GeographyReferenceRecord,
    SectorReferenceRecord,
    StageReferenceRecord,
)


class ReferenceDataRepository:
    """
    Read-only reference-data repository.
    """

    def __init__(
        self,
        connection_factory: Callable = get_connection,
    ) -> None:
        self._connection_factory = connection_factory

    # ========================================================
    # SECTOR
    # ========================================================

    def get_sector_by_id(
        self,
        sector_id: int,
    ) -> Optional[SectorReferenceRecord]:

        self._validate_positive_id(
            name="sector_id",
            value=sector_id,
        )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        id,
                        title,
                        description
                    FROM sectors
                    WHERE id = %s
                    LIMIT 1
                    """,
                    (sector_id,),
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                return SectorReferenceRecord(
                    sector_id=int(row["id"]),
                    title=str(row["title"]),
                    description=row["description"],
                )

        finally:
            conn.close()

    # ========================================================
    # GEOGRAPHY
    # ========================================================

    def get_country_by_id(
        self,
        country_id: int,
    ) -> Optional[GeographyReferenceRecord]:

        self._validate_positive_id(
            name="country_id",
            value=country_id,
        )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        id,
                        name,
                        iso3,
                        iso2,
                        region,
                        subregion,
                        status
                    FROM countries_all
                    WHERE id = %s
                    LIMIT 1
                    """,
                    (country_id,),
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                return GeographyReferenceRecord(
                    country_id=int(row["id"]),
                    name=str(row["name"]),
                    iso3=row["iso3"],
                    iso2=row["iso2"],
                    region=row["region"],
                    subregion=row["subregion"],
                    status=int(row["status"]),
                )

        finally:
            conn.close()

    # ========================================================
    # STAGE
    # ========================================================

    def get_stage_by_id(
        self,
        stage_id: int,
    ) -> Optional[StageReferenceRecord]:

        self._validate_positive_id(
            name="stage_id",
            value=stage_id,
        )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        id,
                        code,
                        name,
                        description
                    FROM stages
                    WHERE id = %s
                    LIMIT 1
                    """,
                    (stage_id,),
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                return StageReferenceRecord(
                    stage_id=int(row["id"]),
                    code=str(row["code"]),
                    name=str(row["name"]),
                    description=row["description"],
                )

        finally:
            conn.close()

    # ========================================================
    # FUNDING INSTRUMENT
    # ========================================================

    def get_funding_instrument_by_id(
        self,
        funding_instrument_id: int,
    ) -> Optional[FundingInstrumentReferenceRecord]:

        self._validate_positive_id(
            name="funding_instrument_id",
            value=funding_instrument_id,
        )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        id,
                        code,
                        name,
                        description,
                        is_active
                    FROM funding_instruments
                    WHERE id = %s
                    LIMIT 1
                    """,
                    (funding_instrument_id,),
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                return FundingInstrumentReferenceRecord(
                    funding_instrument_id=int(row["id"]),
                    code=str(row["code"]),
                    name=str(row["name"]),
                    description=row["description"],
                    is_active=bool(row["is_active"]),
                )

        finally:
            conn.close()

    # ========================================================
    # FUNDING OBJECTIVE
    # ========================================================

    def get_funding_objective_by_id(
        self,
        objective_id: int,
    ) -> Optional[FundingObjectiveReferenceRecord]:

        self._validate_positive_id(
            name="objective_id",
            value=objective_id,
        )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        id,
                        code,
                        name,
                        description,
                        taxonomy_version,
                        is_active
                    FROM funding_objectives
                    WHERE id = %s
                    LIMIT 1
                    """,
                    (objective_id,),
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                return FundingObjectiveReferenceRecord(
                    objective_id=int(row["id"]),
                    code=str(row["code"]),
                    name=str(row["name"]),
                    description=row["description"],
                    taxonomy_version=str(
                        row["taxonomy_version"]
                    ),
                    is_active=bool(row["is_active"]),
                )

        finally:
            conn.close()

    # ========================================================
    # CURRENCY
    # ========================================================

    def get_currency_by_id(
        self,
        currency_id: int,
    ) -> Optional[CurrencyReferenceRecord]:

        self._validate_positive_id(
            name="currency_id",
            value=currency_id,
        )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        id,
                        name,
                        country_name,
                        code,
                        description
                    FROM ticket_currency
                    WHERE id = %s
                    LIMIT 1
                    """,
                    (currency_id,),
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                return CurrencyReferenceRecord(
                    currency_id=int(row["id"]),
                    name=str(row["name"]),
                    country_name=str(
                        row["country_name"]
                    ),
                    code=row["code"],
                    description=row["description"],
                )

        finally:
            conn.close()

    # ========================================================
    # VALIDATION
    # ========================================================

    @staticmethod
    def _validate_positive_id(
        *,
        name: str,
        value: int,
    ) -> None:

        if isinstance(value, bool):
            raise TypeError(
                f"{name} must be an integer."
            )

        if not isinstance(value, int):
            raise TypeError(
                f"{name} must be an integer."
            )

        if value <= 0:
            raise ValueError(
                f"{name} must be greater than zero."
            )
        

    # ========================================================
    # Sector by title
    # ========================================================


    def get_sector_by_title(
        self,
        title: str,
    ) -> Optional[SectorReferenceRecord]:

        if (
            not isinstance(title, str)
            or not title.strip()
        ):
            raise ValueError(
                "title must be a non-empty string."
            )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        id,
                        title,
                        description
                    FROM sectors
                    WHERE TRIM(LOWER(title))
                        = TRIM(LOWER(%s))
                    LIMIT 1
                    """,
                    (title,),
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                return SectorReferenceRecord(
                    sector_id=int(row["id"]),
                    title=str(row["title"]),
                    description=row["description"],
                )

        finally:
            conn.close()




    

    # ========================================================
    # Sector by title
    # ========================================================



    def get_stage_by_value(
        self,
        value: str,
    ) -> Optional[StageReferenceRecord]:

        if (
            not isinstance(value, str)
            or not value.strip()
        ):
            raise ValueError(
                "value must be a non-empty string."
            )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        id,
                        code,
                        name,
                        description
                    FROM stages
                    WHERE
                        TRIM(LOWER(code))
                            = TRIM(LOWER(%s))
                        OR
                        TRIM(LOWER(name))
                            = TRIM(LOWER(%s))
                    LIMIT 1
                    """,
                    (
                        value,
                        value,
                    ),
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                return StageReferenceRecord(
                    stage_id=int(row["id"]),
                    code=str(row["code"]),
                    name=str(row["name"]),
                    description=row["description"],
                )

        finally:
            conn.close()