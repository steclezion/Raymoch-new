"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.inference.historical.pair_evidence

Purpose:
    Constructs Direct Business-Investor Historical Evidence
    from resolved qualifying pair evidence units.

Architecture:

    Direct Business-Investor History
                |
                v
    QualifyingEvidenceUnit set
                |
                v
    PairHistoricalEvidenceCalculator
                |
                v
    E_BI = direct_pair_historical_evidence_score


Baseline:

    mu+_BI =
        sum a_u^(v) d_u(t)
        for pair units with p_u = +1

    mu-_BI =
        sum a_u^(v) d_u(t)
        for pair units with p_u = -1

    Where:

        mu+_BI + mu-_BI > 0

    define:

                         mu+_BI
        E_BI = 100 * ----------------
                      mu+_BI + mu-_BI

Important:
    - Direct pair history is optional.
    - No signed pair history produces UNAVAILABLE.
    - No-history is never represented as 0 or 50.
    - Contextual units contribute to neither signed mass.
    - Pair attribution must already be resolved.
    - Episode, repeated-event, and supersession processing must
      already have occurred.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Mapping

from matching_engine.inference.contracts import (
    StandardizedValue,
    StandardVariable,
    available_value,
    unavailable_value,
)

from matching_engine.inference.historical.evidence_units import (
    EvidencePolarity,
    QualifyingEvidenceUnit,
)


# ============================================================
# CONSTANTS
# ============================================================

PAIR_EVIDENCE_PRODUCER = (
    "matching_engine.inference.historical.pair_evidence"
)

PAIR_EVIDENCE_METHOD_VERSION = "provisional-1"


# ============================================================
# EXCEPTIONS
# ============================================================

class PairEvidenceInputError(ValueError):
    """
    Raised when a supposedly resolved direct pair evidence set
    violates the Historical Evidence pair contract.
    """


# ============================================================
# INPUT CONTRACT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class PairEvidenceInputs:
    """
    Resolved direct Business-Investor Historical Evidence input.

    business_account_id:
        Business participating in the direct pair.

    investor_account_id:
        Investor participating in the direct pair.

    goal_id:
        Matching goal under which the pair evidence is being
        interpreted.

    evidence_units:
        Final resolved pair-relevant evidence units.

        Empty tuple is valid and means that no qualifying direct
        pair history currently exists.

    policy_version:
        Historical Evidence policy version under which the
        evidence units were resolved.

    relationship_id:
        Optional persistent relationship identifier where one
        already exists.
    """

    business_account_id: str

    investor_account_id: str

    goal_id: str

    evidence_units: tuple[
        QualifyingEvidenceUnit,
        ...
    ]

    policy_version: str

    relationship_id: str | None = None

    def __post_init__(self) -> None:

        # ----------------------------------------------------
        # REQUIRED IDENTIFIERS
        # ----------------------------------------------------

        for name, value in (
            (
                "business_account_id",
                self.business_account_id,
            ),
            (
                "investor_account_id",
                self.investor_account_id,
            ),
            (
                "goal_id",
                self.goal_id,
            ),
            (
                "policy_version",
                self.policy_version,
            ),
        ):

            if (
                not isinstance(value, str)
                or not value.strip()
            ):
                raise PairEvidenceInputError(
                    f"{name} must be a non-empty string."
                )

        if (
            self.business_account_id
            == self.investor_account_id
        ):
            raise PairEvidenceInputError(
                "Business and Investor account IDs "
                "must be distinct."
            )

        # ----------------------------------------------------
        # OPTIONAL RELATIONSHIP ID
        # ----------------------------------------------------

        if (
            self.relationship_id is not None
            and (
                not isinstance(
                    self.relationship_id,
                    str,
                )
                or not self.relationship_id.strip()
            )
        ):
            raise PairEvidenceInputError(
                "relationship_id must be None or "
                "a non-empty string."
            )

        # ----------------------------------------------------
        # EVIDENCE COLLECTION
        # ----------------------------------------------------

        if not isinstance(
            self.evidence_units,
            tuple,
        ):
            raise PairEvidenceInputError(
                "evidence_units must be a tuple."
            )

        for unit in self.evidence_units:

            if not isinstance(
                unit,
                QualifyingEvidenceUnit,
            ):
                raise PairEvidenceInputError(
                    "evidence_units must contain only "
                    "QualifyingEvidenceUnit objects."
                )

        # ----------------------------------------------------
        # DUPLICATE PROTECTION
        # ----------------------------------------------------

        unit_ids = tuple(
            unit.unit_id
            for unit in self.evidence_units
        )

        if (
            len(set(unit_ids))
            != len(unit_ids)
        ):
            raise PairEvidenceInputError(
                "evidence_units contains duplicate "
                "unit_id values."
            )

        expected_pair = {
            self.business_account_id,
            self.investor_account_id,
        }

        # ----------------------------------------------------
        # PAIR ATTRIBUTION
        # ----------------------------------------------------

        for unit in self.evidence_units:

            if not unit.pair_relevant:
                raise PairEvidenceInputError(
                    "Every direct pair evidence unit must "
                    "be explicitly pair_relevant."
                )

            if unit.counterparty_account_id is None:
                raise PairEvidenceInputError(
                    "Direct pair evidence units must preserve "
                    "counterparty_account_id."
                )

            actual_pair = {
                unit.subject_account_id,
                unit.counterparty_account_id,
            }

            if actual_pair != expected_pair:
                raise PairEvidenceInputError(
                    "Evidence unit is not attributable to "
                    "the specified Business-Investor pair."
                )

            if unit.goal_id != self.goal_id:
                raise PairEvidenceInputError(
                    "Evidence-unit goal_id does not match "
                    "the pair Historical Evidence goal."
                )

            if (
                unit.policy_version
                != self.policy_version
            ):
                raise PairEvidenceInputError(
                    "All pair evidence units must use the "
                    "same Historical Evidence policy version."
                )

            if (
                self.relationship_id is not None
                and unit.relationship_id is not None
                and unit.relationship_id
                != self.relationship_id
            ):
                raise PairEvidenceInputError(
                    "Evidence-unit relationship_id does not "
                    "match the specified relationship."
                )

        # ----------------------------------------------------
        # SUPERSESSION INTEGRITY
        #
        # Supersession must already have been processed.
        # ----------------------------------------------------

        active_unit_ids = set(
            unit_ids
        )

        superseded_unit_ids = {
            superseded_id
            for unit in self.evidence_units
            for superseded_id
            in unit.supersedes_unit_ids
        }

        if active_unit_ids.intersection(
            superseded_unit_ids
        ):
            raise PairEvidenceInputError(
                "Resolved pair evidence cannot contain "
                "both an active unit and a unit superseded "
                "by another active unit."
            )


# ============================================================
# DIRECT PAIR HISTORICAL EVIDENCE CALCULATOR
# ============================================================

class PairHistoricalEvidenceCalculator:
    """
    Deterministic Direct Pair Historical Evidence calculator.

    This calculator does NOT:
        - retrieve raw interactions or outcomes;
        - determine whether an event is pair relevant;
        - assign polarity;
        - assign authority;
        - apply decay;
        - perform deduplication;
        - perform supersession;
        - calculate E_B or E_I;
        - calculate relationship Historical Evidence E_R.

    It consumes only final resolved pair evidence units.
    """

    def __init__(
        self,
        *,
        method_version: str = (
            PAIR_EVIDENCE_METHOD_VERSION
        ),
    ) -> None:

        if (
            not isinstance(
                method_version,
                str,
            )
            or not method_version.strip()
        ):
            raise PairEvidenceInputError(
                "method_version must be "
                "a non-empty string."
            )

        self.method_version = (
            method_version
        )

    def calculate(
        self,
        *,
        inputs: PairEvidenceInputs,
        metadata: Mapping[str, Any] | None = None,
    ) -> StandardizedValue:
        """
        Calculate Direct Pair Historical Evidence E_BI.
        """

        positive_mass = 0.0
        negative_mass = 0.0

        positive_count = 0
        negative_count = 0
        contextual_count = 0

        latest_qualifying_event_at: (
            datetime | None
        ) = None

        # ----------------------------------------------------
        # SIGNED EVIDENCE MASS
        # ----------------------------------------------------

        for unit in inputs.evidence_units:

            positive_mass += (
                unit.positive_evidence_mass
            )

            negative_mass += (
                unit.negative_evidence_mass
            )

            if (
                unit.polarity
                is EvidencePolarity.POSITIVE
            ):
                positive_count += 1

            elif (
                unit.polarity
                is EvidencePolarity.NEGATIVE
            ):
                negative_count += 1

            else:
                contextual_count += 1

            if (
                latest_qualifying_event_at
                is None
                or unit.event_timestamp
                > latest_qualifying_event_at
            ):
                latest_qualifying_event_at = (
                    unit.event_timestamp
                )

        signed_mass = (
            positive_mass
            + negative_mass
        )

        signed_count = (
            positive_count
            + negative_count
        )

        # ----------------------------------------------------
        # TRACEABILITY
        # ----------------------------------------------------

        result_metadata = dict(
            metadata or {}
        )

        result_metadata.update(
            {
                "business_account_id": (
                    inputs.business_account_id
                ),
                "investor_account_id": (
                    inputs.investor_account_id
                ),
                "relationship_id": (
                    inputs.relationship_id
                ),
                "goal_id": (
                    inputs.goal_id
                ),
                "positive_evidence_mass": (
                    positive_mass
                ),
                "negative_evidence_mass": (
                    negative_mass
                ),
                "signed_evidence_mass": (
                    signed_mass
                ),
                "qualifying_evidence_count": (
                    len(inputs.evidence_units)
                ),
                "signed_evidence_count": (
                    signed_count
                ),
                "positive_evidence_count": (
                    positive_count
                ),
                "negative_evidence_count": (
                    negative_count
                ),
                "contextual_evidence_count": (
                    contextual_count
                ),
                "latest_qualifying_event_at": (
                    latest_qualifying_event_at
                ),
            }
        )

        # ----------------------------------------------------
        # NO SIGNED DIRECT PAIR HISTORY
        # ----------------------------------------------------

        if signed_mass <= 0.0:

            return unavailable_value(
                variable=(
                    StandardVariable
                    .DIRECT_PAIR_HISTORICAL_EVIDENCE_SCORE
                ),
                producer=(
                    PAIR_EVIDENCE_PRODUCER
                ),
                method_version=(
                    self.method_version
                ),
                policy_version=(
                    inputs.policy_version
                ),
                metadata=result_metadata,
            )

        # ----------------------------------------------------
        # E_BI
        # ----------------------------------------------------

        pair_evidence_score = (
            100.0
            * positive_mass
            / signed_mass
        )

        return available_value(
            variable=(
                StandardVariable
                .DIRECT_PAIR_HISTORICAL_EVIDENCE_SCORE
            ),
            value=pair_evidence_score,
            producer=PAIR_EVIDENCE_PRODUCER,
            method_version=(
                self.method_version
            ),
            policy_version=(
                inputs.policy_version
            ),
            metadata=result_metadata,
        )


# ============================================================
# DEFAULT CALCULATOR
# ============================================================

DEFAULT_PAIR_HISTORICAL_EVIDENCE_CALCULATOR = (
    PairHistoricalEvidenceCalculator()
)