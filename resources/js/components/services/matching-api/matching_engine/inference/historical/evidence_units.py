"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.inference.historical.evidence_units

Purpose:
    Defines the canonical resolved Qualifying Evidence Unit
    used by the Historical Evidence layer.

Architecture:

    Raw Exposure / Interaction / Outcome History
                        |
                        v
              Historical Evidence Policy
                        |
                        v
        Normalization / Attribution / Role Resolution
        Deduplication / Episode Resolution
        Repeated-Event Control / Supersession
        Temporal Resolution
                        |
                        v
              QualifyingEvidenceUnit
                        |
              +---------+---------+
              |                   |
              v                   v
        Profile Evidence       Pair Evidence
        E_B / E_I                E_BI

Important:
    This module does NOT interpret raw platform events.

    It defines the resolved evidence-unit contract AFTER
    applicable Historical Evidence policy processing has
    occurred.

Core principle:

    Raw Event != Qualifying Evidence Unit

    and

    Exposure != Preference
    Shown != Rejected
    Not Clicked != Negative Evidence
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, IntEnum
from math import isfinite
from typing import Any, Mapping


# ============================================================
# EXCEPTIONS
# ============================================================

class EvidenceUnitInputError(ValueError):
    """
    Raised when a resolved Historical Evidence unit or policy
    entry violates the canonical evidence-unit contract.
    """


# ============================================================
# HISTORICAL EVENT CLASS
# ============================================================

class HistoricalEventClass(str, Enum):
    """
    Logical source class of historical information.

    These correspond to:

        H_exp = Exposure History
        H_int = Interaction History
        H_out = Outcome History
    """

    EXPOSURE = "EXPOSURE"
    INTERACTION = "INTERACTION"
    OUTCOME = "OUTCOME"


# ============================================================
# EVENT POLARITY
# ============================================================

class EvidencePolarity(IntEnum):
    """
    Directional meaning of a resolved evidence unit.

        -1 = negative Historical Evidence
         0 = contextual / non-directional
        +1 = positive Historical Evidence
    """

    NEGATIVE = -1
    CONTEXTUAL = 0
    POSITIVE = 1


# ============================================================
# AUTHORITY CLASS
# ============================================================

class EvidenceAuthorityClass(str, Enum):
    """
    Ordered descriptive authority classes available to the
    versioned Historical Evidence policy.

    The enum does NOT assign numerical authority values.

    Numerical authority remains explicit and versioned through
    the applicable Historical Evidence policy.
    """

    CONTEXT = "CONTEXT"
    WEAK = "WEAK"
    MODERATE = "MODERATE"
    STRONG = "STRONG"
    OUTCOME = "OUTCOME"


# ============================================================
# HISTORICAL EVIDENCE EVENT MAP ENTRY
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class HistoricalEventMapEntry:
    """
    One versioned Historical Evidence event-policy entry.

    This mirrors the conceptual Historical Evidence event map.

    It does not itself resolve raw events. It records the
    approved interpretation that a resolver may apply.
    """

    event_type: str

    account_class: str

    account_role: str

    event_class: HistoricalEventClass

    polarity: EvidencePolarity

    authority_class: EvidenceAuthorityClass

    authority_value: float

    policy_version: str

    goal_id: str | None = None

    pair_relevance_rule: str | None = None

    decay_rule: str | None = None

    supersession_rule: str | None = None

    def __post_init__(self) -> None:

        self._require_nonempty_string(
            name="event_type",
            value=self.event_type,
        )

        self._require_nonempty_string(
            name="account_class",
            value=self.account_class,
        )

        self._require_nonempty_string(
            name="account_role",
            value=self.account_role,
        )

        self._require_nonempty_string(
            name="policy_version",
            value=self.policy_version,
        )

        if not isinstance(
            self.event_class,
            HistoricalEventClass,
        ):
            raise EvidenceUnitInputError(
                "event_class must be a "
                "HistoricalEventClass."
            )

        if not isinstance(
            self.polarity,
            EvidencePolarity,
        ):
            raise EvidenceUnitInputError(
                "polarity must be an EvidencePolarity."
            )

        if not isinstance(
            self.authority_class,
            EvidenceAuthorityClass,
        ):
            raise EvidenceUnitInputError(
                "authority_class must be an "
                "EvidenceAuthorityClass."
            )

        self._validate_authority(
            self.authority_value
        )

        for name, value in (
            ("goal_id", self.goal_id),
            (
                "pair_relevance_rule",
                self.pair_relevance_rule,
            ),
            ("decay_rule", self.decay_rule),
            (
                "supersession_rule",
                self.supersession_rule,
            ),
        ):

            if (
                value is not None
                and (
                    not isinstance(value, str)
                    or not value.strip()
                )
            ):
                raise EvidenceUnitInputError(
                    f"{name} must be None or a "
                    "non-empty string."
                )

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
            raise EvidenceUnitInputError(
                f"{name} must be a non-empty string."
            )

    @staticmethod
    def _validate_authority(
        value: float,
    ) -> None:

        if (
            isinstance(value, bool)
            or not isinstance(
                value,
                (int, float),
            )
        ):
            raise EvidenceUnitInputError(
                "authority_value must be numeric."
            )

        if not isfinite(float(value)):
            raise EvidenceUnitInputError(
                "authority_value must be finite."
            )

        if float(value) <= 0:
            raise EvidenceUnitInputError(
                "authority_value must be greater than zero."
            )


# ============================================================
# QUALIFYING EVIDENCE UNIT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class QualifyingEvidenceUnit:
    """
    One resolved qualifying Historical Evidence unit.

    This object exists only after applicable processing such as:

        - event normalization;
        - account attribution;
        - role resolution;
        - deduplication;
        - episode grouping;
        - repeated-event control;
        - supersession processing;
        - temporal resolution.

    It is therefore NOT a raw exposure, interaction, or outcome
    record.

    authority_value:
        a_u^(v) > 0

    temporal_relevance:
        d_u(t) in (0, 1]

        Baseline no-decay behavior is represented by:

            temporal_relevance = 1.0
    """

    unit_id: str

    source_event_id: str

    event_type: str

    event_class: HistoricalEventClass

    subject_account_id: str

    account_class: str

    account_role: str

    goal_id: str

    polarity: EvidencePolarity

    authority_class: EvidenceAuthorityClass

    authority_value: float

    event_timestamp: datetime

    policy_version: str

    temporal_relevance: float = 1.0

    decay_policy_version: str | None = None

    counterparty_account_id: str | None = None

    relationship_id: str | None = None

    episode_id: str | None = None

    pair_relevant: bool = False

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
            ("goal_id", self.goal_id),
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
        # ENUM CONTRACTS
        # ----------------------------------------------------

        if not isinstance(
            self.event_class,
            HistoricalEventClass,
        ):
            raise EvidenceUnitInputError(
                "event_class must be a "
                "HistoricalEventClass."
            )

        if not isinstance(
            self.polarity,
            EvidencePolarity,
        ):
            raise EvidenceUnitInputError(
                "polarity must be an EvidencePolarity."
            )

        if not isinstance(
            self.authority_class,
            EvidenceAuthorityClass,
        ):
            raise EvidenceUnitInputError(
                "authority_class must be an "
                "EvidenceAuthorityClass."
            )

        # ----------------------------------------------------
        # AUTHORITY
        # ----------------------------------------------------

        self._validate_authority(
            self.authority_value
        )

        # ----------------------------------------------------
        # TEMPORAL RELEVANCE
        #
        # d_u(t) must remain within (0, 1].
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
            raise EvidenceUnitInputError(
                "event_timestamp must be a datetime."
            )

        # ----------------------------------------------------
        # BOOLEAN CONTRACT
        # ----------------------------------------------------

        if not isinstance(
            self.pair_relevant,
            bool,
        ):
            raise EvidenceUnitInputError(
                "pair_relevant must be bool."
            )

        # ----------------------------------------------------
        # OPTIONAL IDENTIFIERS
        # ----------------------------------------------------

        for name, value in (
            (
                "decay_policy_version",
                self.decay_policy_version,
            ),
            (
                "counterparty_account_id",
                self.counterparty_account_id,
            ),
            (
                "relationship_id",
                self.relationship_id,
            ),
            (
                "episode_id",
                self.episode_id,
            ),
        ):

            if (
                value is not None
                and (
                    not isinstance(value, str)
                    or not value.strip()
                )
            ):
                raise EvidenceUnitInputError(
                    f"{name} must be None or a "
                    "non-empty string."
                )

        # ----------------------------------------------------
        # SUPERSESSION TRACEABILITY
        # ----------------------------------------------------

        if not isinstance(
            self.supersedes_unit_ids,
            tuple,
        ):
            raise EvidenceUnitInputError(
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
            raise EvidenceUnitInputError(
                "supersedes_unit_ids must not contain "
                "duplicates."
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
            raise EvidenceUnitInputError(
                f"{name} must be a non-empty string."
            )

    @staticmethod
    def _validate_authority(
        value: float,
    ) -> None:

        if (
            isinstance(value, bool)
            or not isinstance(
                value,
                (int, float),
            )
        ):
            raise EvidenceUnitInputError(
                "authority_value must be numeric."
            )

        if not isfinite(float(value)):
            raise EvidenceUnitInputError(
                "authority_value must be finite."
            )

        if float(value) <= 0:
            raise EvidenceUnitInputError(
                "authority_value must be greater than zero."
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
            raise EvidenceUnitInputError(
                "temporal_relevance must be numeric."
            )

        if not isfinite(float(value)):
            raise EvidenceUnitInputError(
                "temporal_relevance must be finite."
            )

        if not 0.0 < float(value) <= 1.0:
            raise EvidenceUnitInputError(
                "temporal_relevance must be within "
                "(0, 1]."
            )

    # ========================================================
    # RESOLVED HISTORICAL EVIDENCE MASS
    # ========================================================

    @property
    def effective_authority(
        self,
    ) -> float:
        """
        Resolved evidentiary contribution before polarity:

            a_u^(v) * d_u(t)
        """

        return (
            float(self.authority_value)
            * float(self.temporal_relevance)
        )

    @property
    def positive_evidence_mass(
        self,
    ) -> float:
        """
        Contribution to positive Historical Evidence mass.

        Contextual and negative units contribute zero here.
        """

        if (
            self.polarity
            is EvidencePolarity.POSITIVE
        ):
            return self.effective_authority

        return 0.0

    @property
    def negative_evidence_mass(
        self,
    ) -> float:
        """
        Contribution to negative Historical Evidence mass.

        Contextual and positive units contribute zero here.
        """

        if (
            self.polarity
            is EvidencePolarity.NEGATIVE
        ):
            return self.effective_authority

        return 0.0