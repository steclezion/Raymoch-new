from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, Protocol

from matching_engine.inference.contracts import (
    StandardVariable,
    StandardizedValue,
    available_value,
)


class CTIScoreSource(Protocol):
    """
    Minimal structural contract required from an upstream
    persisted CTI score record.

    The adapter intentionally does not depend on the
    infrastructure/database repository implementation.
    """

    id: int
    company_id: int
    score: Decimal
    risk_level: str
    confidence_level: str
    calculated_at: datetime
    calculation_version: Optional[str]
    notes: Optional[str]


def _normalize_db_timestamp(
    value: datetime,
) -> datetime:
    """
    Normalize a persisted database timestamp to an aware UTC
    datetime.

    The Raymoch MySQL session currently operates at UTC
    (NOW() == UTC_TIMESTAMP()), while PyMySQL returns DATETIME /
    TIMESTAMP values without tzinfo.

    A naive value is therefore interpreted as UTC rather than
    converted from local application time.
    """

    if not isinstance(value, datetime):
        raise TypeError(
            "Trust source calculated_at must be a datetime."
        )

    if value.tzinfo is None:

        return value.replace(
            tzinfo=timezone.utc
        )

    return value.astimezone(
        timezone.utc
    )


def build_cti_trust_value(
    record: CTIScoreSource,
) -> StandardizedValue:
    """
    Convert one persisted CTI result into the canonical
    Matching Engine TRUST_SCORE contract.

    This function does NOT calculate CTI and does not
    reinterpret the score. It only adapts an already-produced
    upstream CTI result to the Matching inference boundary.
    """

    if record.id <= 0:
        raise ValueError(
            "CTI source record id must be greater than zero."
        )

    if record.company_id <= 0:
        raise ValueError(
            "CTI company_id must be greater than zero."
        )

    score = float(record.score)

    if not 0.0 <= score <= 100.0:
        raise ValueError(
            "CTI score must be within [0, 100]."
        )

    calculated_at = _normalize_db_timestamp(
        record.calculated_at
    )

    return available_value(
        variable=StandardVariable.TRUST_SCORE,
        value=score,
        producer=(
            "matching_engine.integration.trust_adapter"
        ),
        method_version="cti-trust-adapter-v1",
        source_version=(
            record.calculation_version
            or "cti-source-version-unreported"
        ),
        calculated_at=calculated_at,
        metadata={
            "trust_route": "CTI",
            "company_id": record.company_id,
            "source_table": (
                "organization_cti_scores"
            ),
            "source_record_id": record.id,
            "risk_level": record.risk_level,
            "confidence_level": (
                record.confidence_level
            ),
            "source_calculation_version": (
                record.calculation_version
            ),
        },
    )