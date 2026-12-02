from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Callable, Optional

from infrastructure.db.connection import get_connection


@dataclass(frozen=True)
class CTIScoreRecord:
    """
    Persisted output produced by the CTI scoring system.

    Existence of this record represents an upstream CTI
    verification result.

    Matching consumes the result. It does not calculate or
    reinterpret CTI or its tier.
    """

    id: int
    company_id: int
    score: Decimal
    tier: Optional[str]

    risk_level: str
    confidence_level: str

    calculated_at: datetime
    calculation_version: Optional[str]
    notes: Optional[str]



class TrustScoreRepository:
    """
    Read-only access to persisted Trust-engine outputs.

    Current production boundary:
        organization_cti_scores -> CTIScoreRecord

    ATS aggregation is intentionally not implemented here until
    the authoritative ATS scoring mechanism is defined.

    This repository does NOT:
        - calculate CTI;
        - calculate ATS;
        - aggregate ATS dimensions;
        - update companies.CTI_Score;
        - reinterpret Trust scores;
        - perform Matching Engine calculations.
    """

    def __init__(
        self,
        connection_factory: Callable = get_connection,
    ) -> None:
        self._connection_factory = connection_factory

    def get_latest_cti_score(
        self,
        company_id: int,
    ) -> Optional[CTIScoreRecord]:
        """
        Return the newest persisted CTI score for one company.

        Ordering is based on calculated_at first and row id second
        so repeated calculations remain deterministic.
        """

        if (
            isinstance(company_id, bool)
            or not isinstance(company_id, int)
            or company_id <= 0
        ):
            raise ValueError(
                "company_id must be a positive integer."
            )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        ocs.id,
                        ocs.company_id,
                        ocs.score,
                        c.CTI_Tier AS tier,
                        ocs.risk_level,
                        ocs.confidence_level,
                        ocs.calculated_at,
                        ocs.calculation_version,
                        ocs.notes

                    FROM organization_cti_scores AS ocs

                    INNER JOIN companies AS c
                        ON c.id = ocs.company_id

                    WHERE ocs.company_id = %s

                    ORDER BY
                        ocs.calculated_at DESC,
                        ocs.id DESC

                    LIMIT 1
                    """,
                    (company_id,),
                )

                row = cur.fetchone()

                if row is None:
                    return None

                return CTIScoreRecord(
                    id=int(row["id"]),
                    company_id=int(row["company_id"]),
                    score=row["score"],
                    tier=(
                        str(row["tier"])
                        if row["tier"] is not None
                        else None
                    ),
                    risk_level=row["risk_level"],
                    confidence_level=row["confidence_level"],
                    calculated_at=row["calculated_at"],
                    calculation_version=(
                        row["calculation_version"]
                    ),
                    notes=row["notes"],
                )

        finally:
            conn.close()
