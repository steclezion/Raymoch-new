"""
Investor Matching Application Context Repository
================================================

Stores application-level Investor classification context.

Important:
    declared_investor_type is descriptive historical data.

It does NOT:
    - alter Investor account classification;
    - alter Investor profile subtype;
    - determine ActiveRole;
    - determine MatchingAction;
    - determine execution path;
    - alter E1 / E2;
    - calculate any Matching feature or score.
"""

from __future__ import annotations

from typing import Callable

from infrastructure.db.connection import (
    get_connection,
)


class InvestorMatchingApplicationContextRepository:

    TAXONOMY_VERSION = "investor-type-v1"

    def __init__(
        self,
        connection_factory: Callable = get_connection,
    ) -> None:
        self._connection_factory = (
            connection_factory
        )

    def save(
        self,
        *,
        application_id: int,
        investor_profile_id: int,
        declared_investor_type: str,
    ) -> None:

        if (
            not isinstance(application_id, int)
            or application_id <= 0
        ):
            raise ValueError(
                "application_id must be a positive integer."
            )

        if (
            not isinstance(investor_profile_id, int)
            or investor_profile_id <= 0
        ):
            raise ValueError(
                "investor_profile_id must be a positive integer."
            )

        declared_type = str(
            declared_investor_type
        ).strip()

        if not declared_type:
            raise ValueError(
                "declared_investor_type is required."
            )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    INSERT INTO
                        investor_matching_application_contexts (
                            application_id,
                            investor_profile_id,
                            declared_investor_type,
                            taxonomy_version
                        )
                    VALUES (
                        %s,
                        %s,
                        %s,
                        %s
                    )
                    ON DUPLICATE KEY UPDATE
                        investor_profile_id =
                            VALUES(investor_profile_id),

                        declared_investor_type =
                            VALUES(declared_investor_type),

                        taxonomy_version =
                            VALUES(taxonomy_version),

                        updated_at =
                            CURRENT_TIMESTAMP
                    """,
                    (
                        application_id,
                        investor_profile_id,
                        declared_type,
                        self.TAXONOMY_VERSION,
                    ),
                )

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()
