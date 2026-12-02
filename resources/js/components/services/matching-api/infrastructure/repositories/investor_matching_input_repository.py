"""
Investor Matching Input Repository
==================================

Purpose
-------
Persistence boundary for the matching-relevant state of an existing
Investor Profile.

This repository updates the authoritative `investors` row and replaces
the normalized Investor matching sets in one atomic transaction.

Responsibilities
----------------
    - update matching-relevant single-valued Investor attributes;
    - replace Investor sector selections;
    - replace target-country selections;
    - replace target-industry selections;
    - replace target-stage selections;
    - replace funding-instrument selections;
    - replace supported funding objectives;
    - commit all changes together or roll everything back.

This repository does NOT:
    - authenticate users;
    - resolve Investor ownership;
    - create Investor identities;
    - modify Investor classification;
    - determine Matching actions;
    - calculate matching features;
    - calculate Compatibility;
    - invoke E1 / E2;
    - calculate a Match Score.

The application/service layer must resolve and authorize the Investor
Profile before calling this repository.
"""

from __future__ import annotations

from typing import Callable

from infrastructure.db.connection import get_connection

from matching_engine.application.investor_inputs import (
    InvestorMatchingInputSaveRequest,
    InvestorMatchingInputSaveResult,
)


class InvestorMatchingInputRepository:
    """
    Persistence repository for existing Investor matching state.
    """

    def __init__(
        self,
        connection_factory: Callable = get_connection,
    ) -> None:
        self._connection_factory = connection_factory

    def save(
        self,
        request: InvestorMatchingInputSaveRequest,
    ) -> InvestorMatchingInputSaveResult:
        """
        Replace the complete matching-relevant state for one
        already-existing Investor Profile.

        All parent and child writes occur inside one transaction.
        """

        self._validate_investor_id(
            request.investor_id
        )

        sector_ids = self._normalize_ids(
            request.sector_ids
        )

        target_country_ids = self._normalize_ids(
            request.target_country_ids
        )

        target_industry_ids = self._normalize_ids(
            request.target_industry_ids
        )

        target_stage_ids = self._normalize_ids(
            request.target_stage_ids
        )

        funding_instrument_ids = self._normalize_ids(
            request.funding_instrument_ids
        )

        supported_objective_ids = self._normalize_ids(
            request.supported_objective_ids
        )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:

                # ==================================================
                # 1. Lock and verify existing Investor Profile
                # ==================================================

                cursor.execute(
                    """
                    SELECT
                        id,
                        investment_strategy
                    FROM investors
                    WHERE id = %s
                    LIMIT 1
                    FOR UPDATE
                    """,
                    (
                        request.investor_id,
                    ),
                )

                investor_row = cursor.fetchone()

                if investor_row is None:
                    raise ValueError(
                        "Investor Profile "
                        f"{request.investor_id} does not exist."
                    )

                existing_investment_strategy = (
                    investor_row[
                        "investment_strategy"
                    ]
                )

                # ==================================================
                # 2. Update Investor parent matching attributes
                # ==================================================
                #
                # investment_strategy is intentionally preserved.
                #
                # The current Matching UI does not collect that
                # field, so submission must not erase an existing
                # Investor-profile strategy value.
                # ==================================================

                cursor.execute(
                    """
                    UPDATE investors
                    SET
                        ticket_min = %s,
                        ticket_max = %s,
                        ticket_currency_id = %s,
                        investment_objective = %s,
                        investment_mandate = %s,
                        investment_restrictions = %s,
                        verified_companies_only = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = %s
                    """,
                    (
                        request.ticket_min,
                        request.ticket_max,
                        request.ticket_currency_id,
                        request.investment_objective,
                        request.investment_mandate,
                        request.investment_restrictions,
                        int(
                            request.verified_companies_only
                        ),
                        request.investor_id,
                    ),
                )

                # ==================================================
                # 3. Replace target sectors
                # ==================================================

                cursor.execute(
                    """
                    DELETE FROM investor_sectors
                    WHERE investor_id = %s
                    """,
                    (
                        request.investor_id,
                    ),
                )

                if sector_ids:
                    cursor.executemany(
                        """
                        INSERT INTO investor_sectors (
                            investor_id,
                            sector_id
                        )
                        VALUES (%s, %s)
                        """,
                        tuple(
                            (
                                request.investor_id,
                                sector_id,
                            )
                            for sector_id in sector_ids
                        ),
                    )

                # ==================================================
                # 4. Replace target countries
                # ==================================================

                cursor.execute(
                    """
                    DELETE FROM investor_target_countries
                    WHERE investor_id = %s
                    """,
                    (
                        request.investor_id,
                    ),
                )

                if target_country_ids:
                    cursor.executemany(
                        """
                        INSERT INTO investor_target_countries (
                            investor_id,
                            country_id
                        )
                        VALUES (%s, %s)
                        """,
                        tuple(
                            (
                                request.investor_id,
                                country_id,
                            )
                            for country_id
                            in target_country_ids
                        ),
                    )

                # ==================================================
                # 5. Replace target industries
                # ==================================================

                cursor.execute(
                    """
                    DELETE FROM investor_target_industries
                    WHERE investor_id = %s
                    """,
                    (
                        request.investor_id,
                    ),
                )

                if target_industry_ids:
                    cursor.executemany(
                        """
                        INSERT INTO investor_target_industries (
                            investor_id,
                            industry_id
                        )
                        VALUES (%s, %s)
                        """,
                        tuple(
                            (
                                request.investor_id,
                                industry_id,
                            )
                            for industry_id
                            in target_industry_ids
                        ),
                    )

                # ==================================================
                # 6. Replace target stages
                # ==================================================

                cursor.execute(
                    """
                    DELETE FROM investor_target_stages
                    WHERE investor_id = %s
                    """,
                    (
                        request.investor_id,
                    ),
                )

                if target_stage_ids:
                    cursor.executemany(
                        """
                        INSERT INTO investor_target_stages (
                            investor_id,
                            stage_id
                        )
                        VALUES (%s, %s)
                        """,
                        tuple(
                            (
                                request.investor_id,
                                stage_id,
                            )
                            for stage_id
                            in target_stage_ids
                        ),
                    )

                # ==================================================
                # 7. Replace funding instruments
                # ==================================================

                cursor.execute(
                    """
                    DELETE FROM investor_funding_instruments
                    WHERE investor_id = %s
                    """,
                    (
                        request.investor_id,
                    ),
                )

                if funding_instrument_ids:
                    cursor.executemany(
                        """
                        INSERT INTO investor_funding_instruments (
                            investor_id,
                            funding_instrument_id
                        )
                        VALUES (%s, %s)
                        """,
                        tuple(
                            (
                                request.investor_id,
                                instrument_id,
                            )
                            for instrument_id
                            in funding_instrument_ids
                        ),
                    )

                # ==================================================
                # 8. Replace structured supported objectives
                # ==================================================

                cursor.execute(
                    """
                    DELETE FROM investor_supported_objectives
                    WHERE investor_id = %s
                    """,
                    (
                        request.investor_id,
                    ),
                )

                if supported_objective_ids:
                    cursor.executemany(
                        """
                        INSERT INTO investor_supported_objectives (
                            investor_id,
                            objective_id,
                            objective_source,
                            source_field,
                            objective_taxonomy_version
                        )
                        VALUES (
                            %s,
                            %s,
                            %s,
                            %s,
                            %s
                        )
                        """,
                        tuple(
                            (
                                request.investor_id,
                                objective_id,
                                request.objective_source,
                                request.objective_source_field,
                                request.objective_taxonomy_version,
                            )
                            for objective_id
                            in supported_objective_ids
                        ),
                    )

            # ======================================================
            # 9. Commit entire Investor state together
            # ======================================================

            conn.commit()

            return InvestorMatchingInputSaveResult(
                investor_id=request.investor_id,

                ticket_min=request.ticket_min,
                ticket_max=request.ticket_max,
                ticket_currency_id=(
                    request.ticket_currency_id
                ),

                investment_objective=(
                    request.investment_objective
                ),

                investment_mandate=(
                    request.investment_mandate
                ),

                investment_strategy=(
                    existing_investment_strategy
                ),

                investment_restrictions=(
                    request.investment_restrictions
                ),

                verified_companies_only=(
                    request.verified_companies_only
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
                supported_objective_ids=(
                    supported_objective_ids
                ),
            )

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

    @staticmethod
    def _normalize_ids(
        values: tuple[int, ...],
    ) -> tuple[int, ...]:
        """
        Validate, de-duplicate, and deterministically order one
        reference-ID collection.
        """

        normalized: set[int] = set()

        for value in values:

            if isinstance(value, bool):
                raise TypeError(
                    "Reference IDs must be integers."
                )

            if not isinstance(value, int):
                raise TypeError(
                    "Reference IDs must be integers."
                )

            if value <= 0:
                raise ValueError(
                    "Reference IDs must be greater than zero."
                )

            normalized.add(value)

        return tuple(
            sorted(normalized)
        )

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