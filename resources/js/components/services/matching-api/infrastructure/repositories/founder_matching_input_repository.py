from __future__ import annotations

from decimal import Decimal
from typing import Callable, Optional

from infrastructure.db.connection import get_connection

from matching_engine.application.founder_inputs import (
    FounderMatchingInputCreateRequest,
    FounderMatchingInputRecord,
    validate_founder_matching_draft_request,
)


class FounderMatchingInputRepository:
    """
    Persistence boundary for Founder / Entrepreneur
    Matching application source inputs.

    This repository owns persistence only.

    It does not:
        - authorize Matching applications;
        - calculate Compatibility;
        - calculate Trust;
        - calculate Adaptive Evidence;
        - invoke E1 / E2;
        - calculate Match Scores.
    """

    def __init__(
        self,
        connection_factory: Callable = get_connection,
    ) -> None:
        self._connection_factory = connection_factory

    # ============================================================
    # CREATE
    # ============================================================

    def create(
        self,
        request: FounderMatchingInputCreateRequest,
    ) -> FounderMatchingInputRecord:

        validate_founder_matching_draft_request(
            request
        )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    INSERT INTO founder_matching_inputs (
                        application_id,
                        amount_mode,
                        capital_requested,
                        capital_min,
                        capital_max,
                        currency_id,
                        venture_stage_id,
                        venture_name,
                        venture_summary,
                        funding_purpose,
                        use_of_funds,
                        project_objective,
                        target_market
                    )
                    VALUES (
                        %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s,
                        %s, %s, %s
                    )
                    """,
                    (
                        request.application_id,
                        request.amount_mode,
                        request.capital_requested,
                        request.capital_min,
                        request.capital_max,
                        request.currency_id,
                        request.venture_stage_id,
                        request.venture_name,
                        request.venture_summary,
                        request.funding_purpose,
                        request.use_of_funds,
                        request.project_objective,
                        request.target_market,
                    ),
                )

                input_id = int(
                    cursor.lastrowid
                )

                self._insert_sectors(
                    cursor=cursor,
                    input_id=input_id,
                    sector_ids=request.sector_ids,
                )

                self._insert_industries(
                    cursor=cursor,
                    input_id=input_id,
                    industry_ids=(
                        request.industry_ids
                    ),
                )

                self._insert_target_countries(
                    cursor=cursor,
                    input_id=input_id,
                    country_ids=(
                        request.target_country_ids
                    ),
                )

                self._insert_funding_instruments(
                    cursor=cursor,
                    input_id=input_id,
                    funding_instrument_ids=(
                        request.funding_instrument_ids
                    ),
                )

                self._insert_funding_objectives(
                    cursor=cursor,
                    input_id=input_id,
                    objective_ids=(
                        request.funding_objective_ids
                    ),
                )

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

        record = self.get_by_id(
            input_id
        )

        if record is None:
            raise RuntimeError(
                "Founder Matching input was inserted "
                "but could not be retrieved."
            )

        return record

    # ============================================================
    # UPDATE
    # ============================================================

    def update(
        self,
        request: FounderMatchingInputCreateRequest,
    ) -> FounderMatchingInputRecord:

        validate_founder_matching_draft_request(
            request
        )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT id
                    FROM founder_matching_inputs
                    WHERE application_id = %s
                    LIMIT 1
                    """,
                    (
                        request.application_id,
                    ),
                )

                row = cursor.fetchone()

                if row is None:
                    raise RuntimeError(
                        "Founder Matching input does not "
                        "exist for application "
                        f"{request.application_id}."
                    )

                input_id = int(
                    row["id"]
                )

                cursor.execute(
                    """
                    UPDATE founder_matching_inputs
                    SET
                        amount_mode = %s,
                        capital_requested = %s,
                        capital_min = %s,
                        capital_max = %s,
                        currency_id = %s,
                        venture_stage_id = %s,
                        venture_name = %s,
                        venture_summary = %s,
                        funding_purpose = %s,
                        use_of_funds = %s,
                        project_objective = %s,
                        target_market = %s
                    WHERE id = %s
                    """,
                    (
                        request.amount_mode,
                        request.capital_requested,
                        request.capital_min,
                        request.capital_max,
                        request.currency_id,
                        request.venture_stage_id,
                        request.venture_name,
                        request.venture_summary,
                        request.funding_purpose,
                        request.use_of_funds,
                        request.project_objective,
                        request.target_market,
                        input_id,
                    ),
                )

                self._delete_children(
                    cursor=cursor,
                    input_id=input_id,
                )

                self._insert_sectors(
                    cursor=cursor,
                    input_id=input_id,
                    sector_ids=request.sector_ids,
                )

                self._insert_industries(
                    cursor=cursor,
                    input_id=input_id,
                    industry_ids=(
                        request.industry_ids
                    ),
                )

                self._insert_target_countries(
                    cursor=cursor,
                    input_id=input_id,
                    country_ids=(
                        request.target_country_ids
                    ),
                )

                self._insert_funding_instruments(
                    cursor=cursor,
                    input_id=input_id,
                    funding_instrument_ids=(
                        request.funding_instrument_ids
                    ),
                )

                self._insert_funding_objectives(
                    cursor=cursor,
                    input_id=input_id,
                    objective_ids=(
                        request.funding_objective_ids
                    ),
                )

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

        record = self.get_by_id(
            input_id
        )

        if record is None:
            raise RuntimeError(
                "Founder Matching input was updated "
                "but could not be retrieved."
            )

        return record

    # ============================================================
    # GET BY PRIMARY KEY
    # ============================================================

    def get_by_id(
        self,
        input_id: int,
    ) -> Optional[FounderMatchingInputRecord]:

        self._validate_positive_integer(
            "input_id",
            input_id,
        )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:

                row = self._select_core_by_id(
                    cursor=cursor,
                    input_id=input_id,
                )

                if row is None:
                    return None

                return self._build_record(
                    cursor=cursor,
                    row=row,
                )

        finally:
            conn.close()

    # ============================================================
    # GET BY MATCHING APPLICATION
    # ============================================================

    def get_by_application_id(
        self,
        application_id: int,
    ) -> Optional[FounderMatchingInputRecord]:

        self._validate_positive_integer(
            "application_id",
            application_id,
        )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT *
                    FROM founder_matching_inputs
                    WHERE application_id = %s
                    LIMIT 1
                    """,
                    (
                        application_id,
                    ),
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                return self._build_record(
                    cursor=cursor,
                    row=row,
                )

        finally:
            conn.close()

    # ============================================================
    # CORE SELECT
    # ============================================================

    @staticmethod
    def _select_core_by_id(
        *,
        cursor,
        input_id: int,
    ):

        cursor.execute(
            """
            SELECT *
            FROM founder_matching_inputs
            WHERE id = %s
            LIMIT 1
            """,
            (
                input_id,
            ),
        )

        return cursor.fetchone()

    # ============================================================
    # RECORD ASSEMBLY
    # ============================================================

    def _build_record(
        self,
        *,
        cursor,
        row,
    ) -> FounderMatchingInputRecord:

        input_id = int(
            row["id"]
        )

        return FounderMatchingInputRecord(
            input_id=input_id,
            application_id=int(
                row["application_id"]
            ),

            amount_mode=str(
                row["amount_mode"]
            ),

            capital_requested=(
                self._to_decimal_or_none(
                    row["capital_requested"]
                )
            ),
            capital_min=(
                self._to_decimal_or_none(
                    row["capital_min"]
                )
            ),
            capital_max=(
                self._to_decimal_or_none(
                    row["capital_max"]
                )
            ),

            currency_id=(
                int(row["currency_id"])
                if row["currency_id"]
                is not None
                else None
            ),

            venture_stage_id=(
                int(row["venture_stage_id"])
                if row["venture_stage_id"]
                is not None
                else None
            ),

            venture_name=(
                row["venture_name"]
            ),
            venture_summary=(
                row["venture_summary"]
            ),
            funding_purpose=(
                row["funding_purpose"]
            ),
            use_of_funds=(
                row["use_of_funds"]
            ),
            project_objective=(
                row["project_objective"]
            ),
            target_market=(
                row["target_market"]
            ),

            sector_ids=(
                self._select_sector_ids(
                    cursor=cursor,
                    input_id=input_id,
                )
            ),

            industry_ids=(
                self._select_industry_ids(
                    cursor=cursor,
                    input_id=input_id,
                )
            ),

            target_country_ids=(
                self._select_target_country_ids(
                    cursor=cursor,
                    input_id=input_id,
                )
            ),

            funding_instrument_ids=(
                self._select_funding_instrument_ids(
                    cursor=cursor,
                    input_id=input_id,
                )
            ),

            funding_objective_ids=(
                self._select_funding_objective_ids(
                    cursor=cursor,
                    input_id=input_id,
                )
            ),

            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    # ============================================================
    # CHILD INSERTS
    # ============================================================

    @staticmethod
    def _insert_sectors(
        *,
        cursor,
        input_id: int,
        sector_ids: tuple[int, ...],
    ) -> None:

        for sector_id in sector_ids:
            cursor.execute(
                """
                INSERT INTO founder_matching_sectors (
                    founder_matching_input_id,
                    sector_id
                )
                VALUES (%s, %s)
                """,
                (
                    input_id,
                    sector_id,
                ),
            )
    


    @staticmethod
    def _insert_industries(
        *,
        cursor,
        input_id: int,
        industry_ids: tuple[int, ...],
    ) -> None:

        for industry_id in industry_ids:
            cursor.execute(
                """
                INSERT INTO founder_matching_industries (
                    founder_matching_input_id,
                    industry_id
                )
                VALUES (%s, %s)
                """,
                (
                    input_id,
                    industry_id,
                ),
            )




    @staticmethod
    def _insert_target_countries(
        *,
        cursor,
        input_id: int,
        country_ids: tuple[int, ...],
    ) -> None:

        for country_id in country_ids:
            cursor.execute(
                """
                INSERT INTO founder_matching_target_countries (
                    founder_matching_input_id,
                    country_id
                )
                VALUES (%s, %s)
                """,
                (
                    input_id,
                    country_id,
                ),
            )

    @staticmethod
    def _insert_funding_instruments(
        *,
        cursor,
        input_id: int,
        funding_instrument_ids: tuple[int, ...],
    ) -> None:

        for instrument_id in funding_instrument_ids:
            cursor.execute(
                """
                INSERT INTO founder_matching_funding_instruments (
                    founder_matching_input_id,
                    funding_instrument_id
                )
                VALUES (%s, %s)
                """,
                (
                    input_id,
                    instrument_id,
                ),
            )

    @staticmethod
    def _insert_funding_objectives(
        *,
        cursor,
        input_id: int,
        objective_ids: tuple[int, ...],
    ) -> None:

        for objective_id in objective_ids:
            cursor.execute(
                """
                INSERT INTO founder_matching_funding_objectives (
                    founder_matching_input_id,
                    objective_id,
                    objective_source,
                    source_field,
                    objective_taxonomy_version
                )
                VALUES (
                    %s,
                    %s,
                    'explicit_selection',
                    NULL,
                    'funding-objective-v1'
                )
                """,
                (
                    input_id,
                    objective_id,
                ),
            )

    # ============================================================
    # CHILD SELECTS
    # ============================================================

    @staticmethod
    def _select_sector_ids(
        *,
        cursor,
        input_id: int,
    ) -> tuple[int, ...]:

        cursor.execute(
            """
            SELECT sector_id
            FROM founder_matching_sectors
            WHERE founder_matching_input_id = %s
            ORDER BY sector_id
            """,
            (
                input_id,
            ),
        )

        return tuple(
            int(row["sector_id"])
            for row in cursor.fetchall()
        )
    @staticmethod
    def _select_industry_ids(
        *,
        cursor,
        input_id: int,
    ) -> tuple[int, ...]:

        cursor.execute(
            """
            SELECT industry_id
            FROM founder_matching_industries
            WHERE founder_matching_input_id = %s
            ORDER BY industry_id
            """,
            (
                input_id,
            ),
        )

        return tuple(
            int(row["industry_id"])
            for row in cursor.fetchall()
        )
    
     
    @staticmethod
    def _select_target_country_ids(
        *,
        cursor,
        input_id: int,
    ) -> tuple[int, ...]:

        cursor.execute(
            """
            SELECT country_id
            FROM founder_matching_target_countries
            WHERE founder_matching_input_id = %s
            ORDER BY country_id
            """,
            (
                input_id,
            ),
        )

        return tuple(
            int(row["country_id"])
            for row in cursor.fetchall()
        )

    @staticmethod
    def _select_funding_instrument_ids(
        *,
        cursor,
        input_id: int,
    ) -> tuple[int, ...]:

        cursor.execute(
            """
            SELECT funding_instrument_id
            FROM founder_matching_funding_instruments
            WHERE founder_matching_input_id = %s
            ORDER BY funding_instrument_id
            """,
            (
                input_id,
            ),
        )

        return tuple(
            int(row["funding_instrument_id"])
            for row in cursor.fetchall()
        )

    @staticmethod
    def _select_funding_objective_ids(
        *,
        cursor,
        input_id: int,
    ) -> tuple[int, ...]:

        cursor.execute(
            """
            SELECT objective_id
            FROM founder_matching_funding_objectives
            WHERE founder_matching_input_id = %s
            ORDER BY objective_id
            """,
            (
                input_id,
            ),
        )

        return tuple(
            int(row["objective_id"])
            for row in cursor.fetchall()
        )

    # ============================================================
    # CHILD REPLACEMENT
    # ============================================================

    @staticmethod
    def _delete_children(
        *,
        cursor,
        input_id: int,
    ) -> None:

        for table in (
            "founder_matching_sectors",
            "founder_matching_target_countries",
            "founder_matching_industries",
            "founder_matching_funding_instruments",
            "founder_matching_funding_objectives",
        ):
            cursor.execute(
                f"""
                DELETE FROM {table}
                WHERE founder_matching_input_id = %s
                """,
                (
                    input_id,
                ),
            )

    # ============================================================
    # UTILITIES
    # ============================================================

    @staticmethod
    def _to_decimal_or_none(
        value,
    ) -> Optional[Decimal]:

        if value is None:
            return None

        if isinstance(value, Decimal):
            return value

        return Decimal(
            str(value)
        )

    @staticmethod
    def _validate_positive_integer(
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


DEFAULT_FOUNDER_MATCHING_INPUT_REPOSITORY = (
    FounderMatchingInputRepository()
)


__all__ = [
    "FounderMatchingInputRepository",
    "DEFAULT_FOUNDER_MATCHING_INPUT_REPOSITORY",
]
