"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.inference.historical.profile_evidence

Purpose:
    Constructs reusable Business and Investor Historical
    Evidence profile scores from resolved Qualifying Evidence
    Units.

Architecture:

    Business History
         |
         v
    QualifyingEvidenceUnit set
         |
         v
    BusinessHistoricalEvidenceCalculator
         |
         v
    E_B = business_historical_evidence_score


    Investor History
         |
         v
    QualifyingEvidenceUnit set
         |
         v
    InvestorHistoricalEvidenceCalculator
         |
         v
    E_I = investor_historical_evidence_score


Baseline:

    Positive evidence mass:

        mu+ = sum a_u^(v) d_u(t)
              for p_u = +1

    Negative evidence mass:

        mu- = sum a_u^(v) d_u(t)
              for p_u = -1

    Where:

        mu+ + mu- > 0

    Historical Evidence is:

                     mu+
        E = 100 * --------
                   mu+ + mu-

Important:
    - E measures direction/quality, not evidence quantity.
    - Contextual polarity 0 contributes no signed mass.
    - No signed evidence produces UNAVAILABLE, not 0 or 50.
    - Business and Investor profile evidence remain separate.
    - Supersession and episode resolution must already have
      occurred before this calculator receives the unit set.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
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

PROFILE_EVIDENCE_PRODUCER = (
    "matching_engine.inference.historical.profile_evidence"
)

PROFILE_EVIDENCE_METHOD_VERSION = "provisional-1"


# ============================================================
# EXCEPTIONS
# ============================================================

class ProfileEvidenceInputError(ValueError):
    """
    Raised when a supposedly resolved profile evidence-unit
    collection violates the Historical Evidence input contract.
    """


# ============================================================
# PROFILE TYPE
# ============================================================

class HistoricalProfileType(str, Enum):
    """
    Historical Evidence profile classes currently constructed
    by this module.
    """

    BUSINESS = "BUSINESS"
    INVESTOR = "INVESTOR"


# ============================================================
# INPUT CONTRACT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class ProfileEvidenceInputs:
    """
    Resolved evidence-unit collection for one profile.

    profile_account_id:
        Account whose reusable Historical Evidence profile is
        being constructed.

    profile_type:
        BUSINESS or INVESTOR.

    evidence_units:
        Final resolved qualifying evidence units after
        normalization, attribution, deduplication, episode
        handling, repeated-event control, supersession, and
        temporal resolution.

        An empty tuple is valid and represents no qualifying
        history.

    policy_version:
        Historical Evidence policy version under which all
        evidence units were resolved.
    """

    profile_account_id: str

    profile_type: HistoricalProfileType

    evidence_units: tuple[
        QualifyingEvidenceUnit,
        ...
    ]

    policy_version: str

    def __post_init__(self) -> None:

        # ----------------------------------------------------
        # PROFILE IDENTIFIER
        # ----------------------------------------------------

        if (
            not isinstance(
                self.profile_account_id,
                str,
            )
            or not self.profile_account_id.strip()
        ):
            raise ProfileEvidenceInputError(
                "profile_account_id must be "
                "a non-empty string."
            )

        # ----------------------------------------------------
        # PROFILE TYPE
        # ----------------------------------------------------

        if not isinstance(
            self.profile_type,
            HistoricalProfileType,
        ):
            raise ProfileEvidenceInputError(
                "profile_type must be a "
                "HistoricalProfileType."
            )

        # ----------------------------------------------------
        # POLICY VERSION
        # ----------------------------------------------------

        if (
            not isinstance(
                self.policy_version,
                str,
            )
            or not self.policy_version.strip()
        ):
            raise ProfileEvidenceInputError(
                "policy_version must be "
                "a non-empty string."
            )

        # ----------------------------------------------------
        # COLLECTION CONTRACT
        # ----------------------------------------------------

        if not isinstance(
            self.evidence_units,
            tuple,
        ):
            raise ProfileEvidenceInputError(
                "evidence_units must be a tuple."
            )

        for unit in self.evidence_units:

            if not isinstance(
                unit,
                QualifyingEvidenceUnit,
            ):
                raise ProfileEvidenceInputError(
                    "evidence_units must contain only "
                    "QualifyingEvidenceUnit objects."
                )

        # ----------------------------------------------------
        # UNIQUE UNIT IDS
        #
        # Prevent accidental duplicate counting.
        # ----------------------------------------------------

        unit_ids = tuple(
            unit.unit_id
            for unit in self.evidence_units
        )

        if (
            len(set(unit_ids))
            != len(unit_ids)
        ):
            raise ProfileEvidenceInputError(
                "evidence_units contains duplicate unit_id "
                "values."
            )

        # ----------------------------------------------------
        # PROFILE ATTRIBUTION
        # ----------------------------------------------------

        for unit in self.evidence_units:

            if (
                unit.subject_account_id
                != self.profile_account_id
            ):
                raise ProfileEvidenceInputError(
                    "Every evidence unit must belong to "
                    "profile_account_id."
                )

            if (
                unit.account_class
                != self.profile_type.value
            ):
                raise ProfileEvidenceInputError(
                    "Evidence-unit account_class does not "
                    "match profile_type."
                )

            if (
                unit.policy_version
                != self.policy_version
            ):
                raise ProfileEvidenceInputError(
                    "All evidence units must use the same "
                    "Historical Evidence policy version."
                )

        # ----------------------------------------------------
        # SUPERSESSION INTEGRITY
        #
        # This calculator does not execute supersession.
        # It verifies that a supposedly resolved unit set does
        # not still contain a unit explicitly superseded by
        # another active unit in the same set.
        # ----------------------------------------------------

        active_unit_ids = set(unit_ids)

        superseded_ids = {
            superseded_id
            for unit in self.evidence_units
            for superseded_id
            in unit.supersedes_unit_ids
        }

        still_present_superseded = (
            active_unit_ids
            .intersection(superseded_ids)
        )

        if still_present_superseded:
            raise ProfileEvidenceInputError(
                "Resolved evidence_units cannot contain "
                "both an active unit and a unit explicitly "
                "superseded by another active unit."
            )


# ============================================================
# PROFILE HISTORICAL EVIDENCE CALCULATOR
# ============================================================

class ProfileHistoricalEvidenceCalculator:
    """
    Shared deterministic Historical Evidence calculator for
    Business and Investor profiles.

    The profile type determines only the standardized output
    variable.

    The mathematical Historical Evidence construction remains
    identical:

        E = 100 * mu+ / (mu+ + mu-)
    """

    def __init__(
        self,
        *,
        method_version: str = (
            PROFILE_EVIDENCE_METHOD_VERSION
        ),
    ) -> None:

        if (
            not isinstance(
                method_version,
                str,
            )
            or not method_version.strip()
        ):
            raise ProfileEvidenceInputError(
                "method_version must be "
                "a non-empty string."
            )

        self.method_version = method_version

    # ========================================================
    # OUTPUT VARIABLE
    # ========================================================

    @staticmethod
    def _output_variable(
        profile_type: HistoricalProfileType,
    ) -> StandardVariable:

        if (
            profile_type
            is HistoricalProfileType.BUSINESS
        ):
            return (
                StandardVariable
                .BUSINESS_HISTORICAL_EVIDENCE_SCORE
            )

        if (
            profile_type
            is HistoricalProfileType.INVESTOR
        ):
            return (
                StandardVariable
                .INVESTOR_HISTORICAL_EVIDENCE_SCORE
            )

        raise ProfileEvidenceInputError(
            "Unsupported Historical Evidence profile type."
        )

    # ========================================================
    # CALCULATION
    # ========================================================

    def calculate(
        self,
        *,
        inputs: ProfileEvidenceInputs,
        metadata: Mapping[str, Any] | None = None,
    ) -> StandardizedValue:
        """
        Calculate reusable profile Historical Evidence.
        """

        output_variable = self._output_variable(
            inputs.profile_type
        )

        positive_mass = 0.0
        negative_mass = 0.0

        positive_unit_count = 0
        negative_unit_count = 0
        contextual_unit_count = 0

        latest_qualifying_event_at: (
            datetime | None
        ) = None

        # ----------------------------------------------------
        # ACCUMULATE RESOLVED SIGNED EVIDENCE MASS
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
                positive_unit_count += 1

            elif (
                unit.polarity
                is EvidencePolarity.NEGATIVE
            ):
                negative_unit_count += 1

            else:
                contextual_unit_count += 1

            if (
                latest_qualifying_event_at
                is None
                or unit.event_timestamp
                > latest_qualifying_event_at
            ):
                latest_qualifying_event_at = (
                    unit.event_timestamp
                )

        signed_evidence_mass = (
            positive_mass
            + negative_mass
        )

        signed_unit_count = (
            positive_unit_count
            + negative_unit_count
        )

        # ----------------------------------------------------
        # TRACEABILITY METADATA
        # ----------------------------------------------------

        result_metadata = dict(
            metadata or {}
        )

        result_metadata.update(
            {
                "profile_account_id": (
                    inputs.profile_account_id
                ),
                "profile_type": (
                    inputs.profile_type.value
                ),
                "positive_evidence_mass": (
                    positive_mass
                ),
                "negative_evidence_mass": (
                    negative_mass
                ),
                "signed_evidence_mass": (
                    signed_evidence_mass
                ),
                "qualifying_evidence_count": (
                    len(inputs.evidence_units)
                ),
                "signed_evidence_count": (
                    signed_unit_count
                ),
                "positive_evidence_count": (
                    positive_unit_count
                ),
                "negative_evidence_count": (
                    negative_unit_count
                ),
                "contextual_evidence_count": (
                    contextual_unit_count
                ),
                "latest_qualifying_event_at": (
                    latest_qualifying_event_at
                ),
            }
        )

        # ----------------------------------------------------
        # NO SIGNED HISTORICAL EVIDENCE
        #
        # This includes:
        #   - no evidence units at all; or
        #   - contextual-only evidence.
        #
        # It must NOT become E=0 or E=50.
        # ----------------------------------------------------

        if signed_evidence_mass <= 0.0:

            return unavailable_value(
                variable=output_variable,
                producer=(
                    PROFILE_EVIDENCE_PRODUCER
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
        # HISTORICAL EVIDENCE SCORE
        # ----------------------------------------------------

        historical_evidence_score = (
            100.0
            * positive_mass
            / signed_evidence_mass
        )

        return available_value(
            variable=output_variable,
            value=historical_evidence_score,
            producer=PROFILE_EVIDENCE_PRODUCER,
            method_version=(
                self.method_version
            ),
            policy_version=(
                inputs.policy_version
            ),
            metadata=result_metadata,
        )


# ============================================================
# CONVENIENCE CALCULATORS
# ============================================================

DEFAULT_PROFILE_HISTORICAL_EVIDENCE_CALCULATOR = (
    ProfileHistoricalEvidenceCalculator()
)