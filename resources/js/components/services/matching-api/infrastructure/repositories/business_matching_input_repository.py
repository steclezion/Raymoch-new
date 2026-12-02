"""
Business Matching Input Repository
==================================

Purpose
-------
Persistence boundary for Business-specific Matching application inputs.

The repository stores:

    business_matching_inputs

and its normalized multi-valued application-owned children:

    business_matching_target_countries
    business_matching_funding_instruments

Architectural position
----------------------

    Matching Application
        -> Business Matching Input Service
        -> Business Matching Input Repository
        -> business_matching_inputs
        -> linked application-input tables

This repository owns persistence only.

It does NOT:
    - determine whether the parent application is authorized;
    - determine whether the application belongs to a Business;
    - load persistent Business/Profile attributes;
    - perform currency conversion;
    - resolve exchange rates;
    - calculate Ticket Fit;
    - calculate Geographic Fit;
    - calculate Instrument Fit;
    - calculate Compatibility;
    - perform inference;
    - invoke E1 / E2;
    - calculate a Match Score.

Currency boundary
-----------------
Monetary values are persisted exactly as supplied by the application,
together with their currency identity.

No currency normalization or conversion occurs here.

Future monetary comparison follows conceptually:

    application amount + currency
        -> Currency Resolver
        -> normalized/comparable monetary value
        -> Ticket Fit

The Currency Resolver remains an independent system.

Transaction boundary
--------------------
Creation of the Business input row and its linked target-country and
funding-instrument rows occurs in one database transaction.

If any insert fails, the transaction is rolled back.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Callable, Optional

from infrastructure.db.connection import get_connection


from matching_engine.application.business_inputs import (
    BusinessMatchingInputCreateRequest,
    BusinessMatchingInputRecord,
    validate_business_matching_draft_request,
)


class BusinessMatchingInputRepository:
    """
    Persistence repository for Business Matching application inputs.
    """

    def __init__(
        self,
        connection_factory: Callable = get_connection,
    ) -> None:
        self._connection_factory = connection_factory

    def create(
        self,
        request: BusinessMatchingInputCreateRequest,
    ) -> BusinessMatchingInputRecord:
        """
        Persist one Business Matching input record and its normalized
        multi-valued application inputs.

        The parent Matching application is expected to have already
        been validated by BusinessMatchingInputService.
        """

        validate_business_matching_draft_request(request)

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO business_matching_inputs (
                        application_id,
                        amount_mode,
                        capital_requested,
                        capital_min,
                        capital_max,
                        currency_id,
                        funding_purpose,
                        use_of_funds,
                        project_objective,
                        target_market
                    )
                    VALUES (
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s
                    )
                    """,
                    (
                        request.application_id,
                        request.amount_mode,
                        request.capital_requested,
                        request.capital_min,
                        request.capital_max,
                        request.currency_id,
                        request.funding_purpose,
                        request.use_of_funds,
                        request.project_objective,
                        request.target_market,
                    ),
                )

                input_id = int(cursor.lastrowid)

                self._insert_target_countries(
                    cursor=cursor,
                    input_id=input_id,
                    country_ids=request.target_country_ids,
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
                    funding_objective_ids=(
                        request.funding_objective_ids
                    ),
                    objective_source=(
                        request.objective_source
                    ),
                    objective_source_field=(
                        request.objective_source_field
                    ),
                    objective_taxonomy_version=(
                        request.objective_taxonomy_version
                    ),
                )


            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

        record = self.get_by_id(input_id)

        if record is None:
            raise RuntimeError(
                "Business Matching input was inserted "
                "but could not be retrieved."
            )

        return record
    

    def update(
        self,
        request: BusinessMatchingInputCreateRequest,
    ) -> BusinessMatchingInputRecord:
        """
        Replace the persisted Business Matching input state for
        one existing application.

        The core Business input row and its normalized target-country
        and funding-instrument selections are updated in one database
        transaction.

        The parent Matching application is expected to have already
        been validated by BusinessMatchingInputService.
        """

        validate_business_matching_draft_request(request)

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                # --------------------------------------------------
                # 1. Resolve the existing Business input row
                # --------------------------------------------------

                cursor.execute(
                    """
                    SELECT id
                    FROM business_matching_inputs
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
                        "Business Matching input does not "
                        "exist for this application."
                    )

                input_id = int(row["id"])

                # --------------------------------------------------
                # 2. Replace core persisted input state
                # --------------------------------------------------

                cursor.execute(
                    """
                    UPDATE business_matching_inputs
                    SET
                        amount_mode = %s,
                        capital_requested = %s,
                        capital_min = %s,
                        capital_max = %s,
                        currency_id = %s,
                        funding_purpose = %s,
                        use_of_funds = %s,
                        project_objective = %s,
                        target_market = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = %s
                    """,
                    (
                        request.amount_mode,
                        request.capital_requested,
                        request.capital_min,
                        request.capital_max,
                        request.currency_id,
                        request.funding_purpose,
                        request.use_of_funds,
                        request.project_objective,
                        request.target_market,
                        input_id,
                    ),
                )

                # --------------------------------------------------
                # 3. Replace target-country selections
                # --------------------------------------------------

                cursor.execute(
                    """
                    DELETE FROM business_matching_target_countries
                    WHERE business_matching_input_id = %s
                    """,
                    (
                        input_id,
                    ),
                )

                self._insert_target_countries(
                    cursor=cursor,
                    input_id=input_id,
                    country_ids=(
                        request.target_country_ids
                    ),
                )

                # --------------------------------------------------
                # 4. Replace funding-instrument selections
                # --------------------------------------------------

                cursor.execute(
                    """
                    DELETE FROM business_matching_funding_instruments
                    WHERE business_matching_input_id = %s
                    """,
                    (
                        input_id,
                    ),
                )

                self._insert_funding_instruments(
                    cursor=cursor,
                    input_id=input_id,
                    funding_instrument_ids=(
                        request.funding_instrument_ids
                    ),
                )



                # --------------------------------------------------
                # 5. Replace funding-objective selections
                # --------------------------------------------------

                cursor.execute(
                    """
                    DELETE FROM business_matching_funding_objectives
                    WHERE business_matching_input_id = %s
                    """,
                    (
                        input_id,
                    ),
                )

                self._insert_funding_objectives(
                    cursor=cursor,
                    input_id=input_id,
                    funding_objective_ids=(
                        request.funding_objective_ids
                    ),
                    objective_source=(
                        request.objective_source
                    ),
                    objective_source_field=(
                        request.objective_source_field
                    ),
                    objective_taxonomy_version=(
                        request.objective_taxonomy_version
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
                "Business Matching input was updated "
                "but could not be retrieved."
            )

        return record
    

        

    
    def get_by_id(
        self,
        input_id: int,
    ) -> Optional[BusinessMatchingInputRecord]:
        """
        Retrieve one Business Matching input by primary key,
        including its linked application-owned selections.
        """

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

                target_country_ids = (
                    self._select_target_country_ids(
                        cursor=cursor,
                        input_id=input_id,
                    )
                )

                funding_instrument_ids = (
                    self._select_funding_instrument_ids(
                        cursor=cursor,
                        input_id=input_id,
                    )
                )

                funding_objective_ids = (
                    self._select_funding_objective_ids(
                        cursor=cursor,
                        input_id=input_id,
                    )
                )

                return self._row_to_record(
                    row=row,
                    target_country_ids=target_country_ids,
                    funding_instrument_ids=(
                        funding_instrument_ids
                    ),
                    funding_objective_ids=(
                        funding_objective_ids
                    ),
                )

        finally:
            conn.close()

    def get_by_application_id(
        self,
        application_id: int,
    ) -> Optional[BusinessMatchingInputRecord]:
        """
        Retrieve the Business Matching input attached to one
        parent Matching application.

        The database enforces one Business input row per
        application_id.
        """

        self._validate_positive_integer(
            "application_id",
            application_id,
        )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        id,
                        application_id,
                        amount_mode,
                        capital_requested,
                        capital_min,
                        capital_max,
                        currency_id,
                        funding_purpose,
                        use_of_funds,
                        project_objective,
                        target_market,
                        created_at,
                        updated_at
                    FROM business_matching_inputs
                    WHERE application_id = %s
                    LIMIT 1
                    """,
                    (application_id,),
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                input_id = int(row["id"])

                target_country_ids = (
                    self._select_target_country_ids(
                        cursor=cursor,
                        input_id=input_id,
                    )
                )

                funding_instrument_ids = (
                    self._select_funding_instrument_ids(
                        cursor=cursor,
                        input_id=input_id,
                    )
                )

                funding_objective_ids = (
                    self._select_funding_objective_ids(
                        cursor=cursor,
                        input_id=input_id,
                    )
                )

                return self._row_to_record(
                    row=row,
                    target_country_ids=target_country_ids,
                    funding_instrument_ids=(
                        funding_instrument_ids
                    ),
                    funding_objective_ids=(
                        funding_objective_ids
                    ),
                )
        finally:
            conn.close()

    @staticmethod
    def _insert_target_countries(
        cursor,
        input_id: int,
        country_ids: tuple[int, ...],
    ) -> None:
        if not country_ids:
            return

        cursor.executemany(
            """
            INSERT INTO business_matching_target_countries (
                business_matching_input_id,
                country_id
            )
            VALUES (%s, %s)
            """,
            [
                (
                    input_id,
                    country_id,
                )
                for country_id in country_ids
            ],
        )

    @staticmethod
    def _insert_funding_instruments(
        cursor,
        input_id: int,
        funding_instrument_ids: tuple[int, ...],
    ) -> None:
        if not funding_instrument_ids:
            return

        cursor.executemany(
            """
            INSERT INTO business_matching_funding_instruments (
                business_matching_input_id,
                funding_instrument_id
            )
            VALUES (%s, %s)
            """,
            [
                (
                    input_id,
                    funding_instrument_id,
                )
                for funding_instrument_id
                in funding_instrument_ids
            ],
        )
    @staticmethod
    def _insert_funding_objectives(
        cursor,
        input_id: int,
        funding_objective_ids: tuple[int, ...],
        objective_source: str,
        objective_source_field: str,
        objective_taxonomy_version: str,
    ) -> None:
        if not funding_objective_ids:
            return

        cursor.executemany(
            """
            INSERT INTO business_matching_funding_objectives (
                business_matching_input_id,
                objective_id,
                objective_source,
                source_field,
                objective_taxonomy_version
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            [
                (
                    input_id,
                    objective_id,
                    objective_source,
                    objective_source_field,
                    objective_taxonomy_version,
                )
                for objective_id
                in funding_objective_ids
            ],
        )
            
    @staticmethod
    def _select_core_by_id(
        cursor,
        input_id: int,
    ) -> Optional[dict]:
        cursor.execute(
            """
            SELECT
                id,
                application_id,
                amount_mode,
                capital_requested,
                capital_min,
                capital_max,
                currency_id,
                funding_purpose,
                use_of_funds,
                project_objective,
                target_market,
                created_at,
                updated_at
            FROM business_matching_inputs
            WHERE id = %s
            LIMIT 1
            """,
            (input_id,),
        )

        return cursor.fetchone()

    @staticmethod
    def _select_target_country_ids(
        cursor,
        input_id: int,
    ) -> tuple[int, ...]:
        cursor.execute(
            """
            SELECT country_id
            FROM business_matching_target_countries
            WHERE business_matching_input_id = %s
            ORDER BY country_id
            """,
            (input_id,),
        )

        rows = cursor.fetchall()

        return tuple(
            int(row["country_id"])
            for row in rows
        )

    @staticmethod
    def _select_funding_instrument_ids(
        cursor,
        input_id: int,
    ) -> tuple[int, ...]:
        cursor.execute(
            """
            SELECT funding_instrument_id
            FROM business_matching_funding_instruments
            WHERE business_matching_input_id = %s
            ORDER BY funding_instrument_id
            """,
            (input_id,),
        )

        rows = cursor.fetchall()

        return tuple(
            int(row["funding_instrument_id"])
            for row in rows
        )
    

    @staticmethod
    def _select_funding_objective_ids(
        cursor,
        input_id: int,
    ) -> tuple[int, ...]:
        cursor.execute(
            """
            SELECT objective_id
            FROM business_matching_funding_objectives
            WHERE business_matching_input_id = %s
            ORDER BY objective_id
            """,
            (input_id,),
        )

        rows = cursor.fetchall()

        return tuple(
            int(row["objective_id"])
            for row in rows
        )
    @staticmethod
    def _row_to_record(
        row: dict,
        target_country_ids: tuple[int, ...],
        funding_instrument_ids: tuple[int, ...],
        funding_objective_ids: tuple[int, ...],
    ) -> BusinessMatchingInputRecord:

        capital_requested = (
            BusinessMatchingInputRepository._to_decimal_or_none(
                row["capital_requested"]
            )
        )

        capital_min = (
            BusinessMatchingInputRepository._to_decimal_or_none(
                row["capital_min"]
            )
        )

        capital_max = (
            BusinessMatchingInputRepository._to_decimal_or_none(
                row["capital_max"]
            )
        )

        return BusinessMatchingInputRecord(
            input_id=int(row["id"]),
            application_id=int(
                row["application_id"]
            ),

            amount_mode=str(row["amount_mode"]),

            capital_requested=capital_requested,
            capital_min=capital_min,
            capital_max=capital_max,

            currency_id=(
                int(row["currency_id"])
                if row["currency_id"] is not None
                else None
            ),

            funding_purpose=row["funding_purpose"],
            use_of_funds=row["use_of_funds"],
            project_objective=row["project_objective"],
            target_market=row["target_market"],

            target_country_ids=target_country_ids,
            funding_instrument_ids=(
                funding_instrument_ids
            ),
            funding_objective_ids=(
                funding_objective_ids
            ),

            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def _to_decimal_or_none(
        value,
    ) -> Optional[Decimal]:
        if value is None:
            return None

        if isinstance(value, Decimal):
            return value

        return Decimal(str(value))

    @staticmethod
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