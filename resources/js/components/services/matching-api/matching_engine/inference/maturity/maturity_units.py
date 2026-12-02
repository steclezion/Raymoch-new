"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.inference.maturity.maturity_units

Purpose:
    Defines the canonical resolved Maturity Unit used by the
    Evidence Maturity layer.

Architecture:

    Historical Profile Information
                |
                v
       Maturity Resolution Policy
                |
                v
    Normalization / Deduplication
    Episode Grouping / Supersession
    Repeated-Event Control
    Temporal Resolution
                |
                v
          MaturityUnit
                |
                v
       Effective Maturity Mass
                |
          +-----+-----+
          |           |
          v           v
         M_B         M_I


Core distinction:

    Historical Evidence:
        "What does the observed history indicate?"

    Evidence Maturity:
        "How mature is the available evidentiary basis?"

Therefore:

    Evidence Direction != Evidence Maturity

and maturity contribution is unsigned:

    q_u^(v) >= 0

The effective maturity contribution of one resolved unit is:

    q_u^(v) * r_u(t)

where:

    r_u(t) in (0, 1]

Important:
    - Zero maturity contribution is valid.
    - Ordinary exposure may legitimately have contribution 0.
    - Positive and negative substantive events may both
      contribute positively to maturity.
    - Raw event count is NOT maturity.
    - Repeated activity must already have been resolved by the
      upstream maturity policy.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from math import isfinite
from typing import Any, Mapping

from matching_engine.inference.historical.evidence_units import (
    HistoricalEventClass,
)


# ============================================================
# EXCEPTIONS
# ============================================================

class MaturityUnitInputError(ValueError):
    """
    Raised when a resolved Evidence Maturity unit violates
    the canonical maturity-unit contract.
    """


# ============================================================
# MATURITY UNIT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class MaturityUnit:
    """
    One independently informative resolved Evidence Maturity
    unit.

    This object exists only AFTER applicable maturity-policy
    processing such as:

        - event normalization;
        - profile attribution;
        - deduplication;
        - episode grouping;
        - repeated-event control;
        - supersession;
        - temporal resolution.

    maturity_contribution:
        q_u^(v) >= 0

        Unlike Historical Evidence authority, zero is valid.

        A zero contribution means that the event may remain
        traceable but does not currently increase Evidence
        Maturity.

    temporal_relevance:
        r_u(t) in (0, 1]

        The baseline no-decay state is:

            temporal_relevance = 1.0

    episode_id:
        Optional identifier preserving the resolved episode
        associated with the maturity unit.

    supersedes_unit_ids:
        Traceability for maturity units explicitly replaced or
        compressed by this resolved unit.
    """

    unit_id: str

    source_event_id: str

    event_type: str

    event_class: HistoricalEventClass

    subject_account_id: str

    account_class: str

    account_role: str

    maturity_contribution: float

    event_timestamp: datetime

    policy_version: str

    temporal_relevance: float = 1.0

    episode_id: str | None = None

    supersedes_unit_ids: tuple[str, ...] = ()

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:

        # ----------------------------------------------------
        # REQUIRED IDENTIFIERS
        # ----------------------------------------------------

        for name, value in (
            ("unit_id", self.unit_id),
            (
                "source_event_id",
                self.source_event_id,
            ),
            ("event_type", self.event_type),
            (
                "subject_account_id",
                self.subject_account_id,
            ),
            (
                "account_class",
                self.account_class,
            ),
            (
                "account_role",
                self.account_role,
            ),
            (
                "policy_version",
                self.policy_version,
            ),
        ):

            self._require_nonempty_string(
                name=name,
                value=value,
            )

        # ----------------------------------------------------
        # EVENT CLASS
        # ----------------------------------------------------

        if not isinstance(
            self.event_class,
            HistoricalEventClass,
        ):
            raise MaturityUnitInputError(
                "event_class must be a "
                "HistoricalEventClass."
            )

        # ----------------------------------------------------
        # MATURITY CONTRIBUTION
        #
        # q_u^(v) >= 0
        #
        # Zero is deliberately valid.
        # ----------------------------------------------------

        self._validate_maturity_contribution(
            self.maturity_contribution
        )

        # ----------------------------------------------------
        # TEMPORAL RELEVANCE
        #
        # r_u(t) in (0, 1]
        # ----------------------------------------------------

        self._validate_temporal_relevance(
            self.temporal_relevance
        )

        # ----------------------------------------------------
        # TIMESTAMP
        # ----------------------------------------------------

        if not isinstance(
            self.event_timestamp,
            datetime,
        ):
            raise MaturityUnitInputError(
                "event_timestamp must be a datetime."
            )

        # ----------------------------------------------------
        # OPTIONAL EPISODE ID
        # ----------------------------------------------------

        if (
            self.episode_id is not None
            and (
                not isinstance(
                    self.episode_id,
                    str,
                )
                or not self.episode_id.strip()
            )
        ):
            raise MaturityUnitInputError(
                "episode_id must be None or "
                "a non-empty string."
            )

        # ----------------------------------------------------
        # SUPERSESSION TRACEABILITY
        # ----------------------------------------------------

        if not isinstance(
            self.supersedes_unit_ids,
            tuple,
        ):
            raise MaturityUnitInputError(
                "supersedes_unit_ids must be a tuple."
            )

        for unit_id in self.supersedes_unit_ids:

            self._require_nonempty_string(
                name="supersedes_unit_ids item",
                value=unit_id,
            )

        if (
            len(set(self.supersedes_unit_ids))
            != len(self.supersedes_unit_ids)
        ):
            raise MaturityUnitInputError(
                "supersedes_unit_ids must not "
                "contain duplicates."
            )

        if (
            self.unit_id
            in self.supersedes_unit_ids
        ):
            raise MaturityUnitInputError(
                "A maturity unit cannot supersede itself."
            )

    # ========================================================
    # VALIDATION HELPERS
    # ========================================================

    @staticmethod
    def _require_nonempty_string(
        *,
        name: str,
        value: str,
    ) -> None:

        if (
            not isinstance(value, str)
            or not value.strip()
        ):
            raise MaturityUnitInputError(
                f"{name} must be a non-empty string."
            )

    @staticmethod
    def _validate_maturity_contribution(
        value: float,
    ) -> None:
        """
        Validate:

            q_u^(v) >= 0

        Zero is a legitimate maturity contribution.
        """

        if (
            isinstance(value, bool)
            or not isinstance(
                value,
                (int, float),
            )
        ):
            raise MaturityUnitInputError(
                "maturity_contribution must be numeric."
            )

        if not isfinite(
            float(value)
        ):
            raise MaturityUnitInputError(
                "maturity_contribution must be finite."
            )

        if float(value) < 0:
            raise MaturityUnitInputError(
                "maturity_contribution cannot be negative."
            )

    @staticmethod
    def _validate_temporal_relevance(
        value: float,
    ) -> None:

        if (
            isinstance(value, bool)
            or not isinstance(
                value,
                (int, float),
            )
        ):
            raise MaturityUnitInputError(
                "temporal_relevance must be numeric."
            )

        if not isfinite(
            float(value)
        ):
            raise MaturityUnitInputError(
                "temporal_relevance must be finite."
            )

        if not 0.0 < float(value) <= 1.0:
            raise MaturityUnitInputError(
                "temporal_relevance must be "
                "within (0, 1]."
            )

    # ========================================================
    # EFFECTIVE MATURITY MASS
    # ========================================================

    @property
    def effective_maturity_mass(
        self,
    ) -> float:
        """
        Return this unit's effective contribution:

            q_u^(v) * r_u(t)
        """

        return (
            float(self.maturity_contribution)
            * float(self.temporal_relevance)
        )

    @property
    def contributes_information(
        self,
    ) -> bool:
        """
        Whether this unit contributes positive maturity mass.

        Zero-contribution units may remain traceable without
        increasing Evidence Maturity.
        """

        return (
            self.effective_maturity_mass
            > 0.0
        )