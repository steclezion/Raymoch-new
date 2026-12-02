"""
Raymoch Matching Engine
=======================

Module:
    infrastructure.repositories.historical_source_repository

Purpose:
    Read the currently authorized live historical source tables
    required by the Matching inference integration layer.

This repository:
    - performs read-only database access;
    - does not interpret historical events;
    - does not assign evidence polarity;
    - does not assign maturity contribution;
    - does not calculate Historical Evidence;
    - does not calculate Evidence Maturity.

It establishes whether historical source records exist so that a
confirmed cold-start state can be distinguished from an unresolved
history source.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from infrastructure.db.connection import get_connection


HISTORICAL_SOURCE_VERSION = "live-history-boundary-v1"


# ============================================================
# EXCEPTIONS
# ============================================================

class HistoricalSourceRepositoryError(RuntimeError):
    """
    Base exception for historical-source persistence access.
    """


class HistoricalInvestorNotFoundError(
    HistoricalSourceRepositoryError
):
    """
    Raised when the requested investor cannot be resolved to its
    owning user/account identity.
    """


# ============================================================
# RESULT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class PairHistoricalSourceState:
    """
    Read-only source-state summary for one Business / Investor pair.

    Counts are intentionally preserved separately. A zero count means
    the corresponding live query succeeded and returned no rows.

    Positive counts do NOT automatically become evidence or maturity.
    They indicate that event-level inference resolution is required.
    """

    company_id: int
    investor_id: int
    investor_user_id: int

    business_activity_count: int
    business_feedback_count: int
    business_saved_match_count: int
    business_match_record_count: int

    investor_activity_count: int
    investor_company_search_count: int

    source_version: str = HISTORICAL_SOURCE_VERSION

    @property
    def business_history_count(self) -> int:
        return (
            self.business_activity_count
            + self.business_feedback_count
            + self.business_saved_match_count
            + self.business_match_record_count
        )

    @property
    def investor_history_count(self) -> int:
        return (
            self.investor_activity_count
            + self.investor_company_search_count
        )

    @property
    def business_confirmed_cold_start(self) -> bool:
        return self.business_history_count == 0

    @property
    def investor_confirmed_cold_start(self) -> bool:
        return self.investor_history_count == 0

    @property
    def pair_confirmed_cold_start(self) -> bool:
        return (
            self.business_confirmed_cold_start
            and self.investor_confirmed_cold_start
        )


# ============================================================
# REPOSITORY
# ============================================================

class HistoricalSourceRepository:
    """
    Read-only access to currently authorized historical sources.

    Current source boundary:

        Business:
            activity_logs
            match_feedback
            saved_matches
            matches

        Investor:
            activity_logs
            company_search_logs

    A future version may expand this list explicitly. Source additions
    must be versioned rather than silently changing cold-start meaning.
    """

    def __init__(
        self,
        connection_factory: Callable = get_connection,
    ) -> None:
        self._connection_factory = connection_factory

    @staticmethod
    def _scalar_count(
        cursor,
        sql: str,
        params: tuple,
    ) -> int:
        cursor.execute(sql, params)
        row = cursor.fetchone()

        if row is None:
            return 0

        if isinstance(row, dict):
            value = next(iter(row.values()))
        else:
            value = row[0]

        return int(value or 0)

    @staticmethod
    def _resolve_investor_user_id(
        cursor,
        investor_id: int,
    ) -> int:
        cursor.execute(
            """
            SELECT user_id
            FROM investors
            WHERE id = %s
            LIMIT 1
            """,
            (investor_id,),
        )

        row = cursor.fetchone()

        if row is None:
            raise HistoricalInvestorNotFoundError(
                f"Investor id={investor_id} was not found."
            )

        if isinstance(row, dict):
            user_id = row.get("user_id")
        else:
            user_id = row[0]

        if user_id is None:
            raise HistoricalInvestorNotFoundError(
                f"Investor id={investor_id} has no user_id."
            )

        return int(user_id)

    def resolve_pair_state(
        self,
        *,
        company_id: int,
        investor_id: int,
    ) -> PairHistoricalSourceState:
        """
        Resolve historical source presence for one live pair.

        No historical semantics are assigned here.
        """

        conn = self._connection_factory()

        try:
            cursor = conn.cursor()

            investor_user_id = (
                self._resolve_investor_user_id(
                    cursor,
                    investor_id,
                )
            )

            business_activity_count = self._scalar_count(
                cursor,
                """
                SELECT COUNT(*)
                FROM activity_logs
                WHERE company_id = %s
                   OR entity_id = %s
                """,
                (company_id, company_id),
            )

            business_feedback_count = self._scalar_count(
                cursor,
                """
                SELECT COUNT(*)
                FROM match_feedback
                WHERE company_id = %s
                """,
                (company_id,),
            )

            business_saved_match_count = self._scalar_count(
                cursor,
                """
                SELECT COUNT(*)
                FROM saved_matches
                WHERE company_id = %s
                """,
                (company_id,),
            )

            business_match_record_count = self._scalar_count(
                cursor,
                """
                SELECT COUNT(*)
                FROM matches
                WHERE source_company_id = %s
                   OR target_company_id = %s
                """,
                (company_id, company_id),
            )

            investor_activity_count = self._scalar_count(
                cursor,
                """
                SELECT COUNT(*)
                FROM activity_logs
                WHERE user_id = %s
                """,
                (investor_user_id,),
            )

            investor_company_search_count = self._scalar_count(
                cursor,
                """
                SELECT COUNT(*)
                FROM company_search_logs
                WHERE user_id = %s
                """,
                (investor_user_id,),
            )

            return PairHistoricalSourceState(
                company_id=company_id,
                investor_id=investor_id,
                investor_user_id=investor_user_id,
                business_activity_count=(
                    business_activity_count
                ),
                business_feedback_count=(
                    business_feedback_count
                ),
                business_saved_match_count=(
                    business_saved_match_count
                ),
                business_match_record_count=(
                    business_match_record_count
                ),
                investor_activity_count=(
                    investor_activity_count
                ),
                investor_company_search_count=(
                    investor_company_search_count
                ),
            )

        finally:
            conn.close()


DEFAULT_HISTORICAL_SOURCE_REPOSITORY = (
    HistoricalSourceRepository()
)
