"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.inference.historical.relationship_evidence

Purpose:
    Constructs relationship-level Historical Evidence E_R from
    the available standardized Business, Investor, and direct
    Business-Investor Historical Evidence values.

Architecture:

        E_B ----------------\
                             \
        E_I -------------------> Relationship Historical
                             /      Evidence Constructor
        E_BI ---------------/              |
                                            v
                       relationship_historical_evidence_score


Provisional Baseline:

    Without direct pair history:

        E_R = (E_B + E_I) / 2

    With all three sources:

        E_R = (E_B + E_I + E_BI) / 3

    More generally, under the provisional equal-source baseline,
    every approved AVAILABLE participating source receives equal
    influence.

Important:
    - Arithmetic mean is intentional.
    - E = 50 is a meaningful directional midpoint.
    - Missing sources are never replaced with 0 or 50.
    - UNRESOLVED source state blocks relationship construction.
    - Single-source paths require explicit policy permission.
    - Direct-pair-only construction requires explicit policy
      permission.
    - Source scores remain unchanged and independently traceable.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping

from matching_engine.inference.contracts import (
    StandardizedValue,
    StandardValueState,
    StandardVariable,
    available_value,
    not_applicable_value,
    unavailable_value,
    unresolved_value,
)


# ============================================================
# CONSTANTS
# ============================================================

RELATIONSHIP_EVIDENCE_PRODUCER = (
    "matching_engine.inference.historical.relationship_evidence"
)

RELATIONSHIP_EVIDENCE_METHOD_VERSION = "provisional-1"


# ============================================================
# EXCEPTIONS
# ============================================================

class RelationshipEvidenceInputError(ValueError):
    """
    Raised when relationship Historical Evidence receives
    invalid standardized source values or an invocation that
    conflicts with the approved relationship policy.
    """


# ============================================================
# RELATIONSHIP HISTORICAL EVIDENCE MODE
# ============================================================

class RelationshipHistoricalEvidenceMode(str, Enum):
    """
    Provenance mode describing which Historical Evidence
    sources participated in E_R.
    """

    BUSINESS_AND_INVESTOR_PROFILE = (
        "BUSINESS_AND_INVESTOR_PROFILE"
    )

    BUSINESS_PROFILE_ONLY = (
        "BUSINESS_PROFILE_ONLY"
    )

    INVESTOR_PROFILE_ONLY = (
        "INVESTOR_PROFILE_ONLY"
    )

    PROFILE_AND_DIRECT_PAIR = (
        "PROFILE_AND_DIRECT_PAIR"
    )

    DIRECT_PAIR_ONLY = (
        "DIRECT_PAIR_ONLY"
    )

    NO_HISTORICAL_EVIDENCE = (
        "NO_HISTORICAL_EVIDENCE"
    )


# ============================================================
# RELATIONSHIP POLICY
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class RelationshipEvidencePolicy:
    """
    Versioned relationship-level Historical Evidence policy.

    relationship_applicable:
        Whether Historical Evidence is substantively applicable
        to the current relationship/job.

    allow_single_profile_source:
        Explicit permission for BUSINESS_PROFILE_ONLY or
        INVESTOR_PROFILE_ONLY construction.

    allow_direct_pair_only:
        Explicit permission for DIRECT_PAIR_ONLY construction.

    policy_version:
        Version of this relationship construction policy.

    The provisional baseline does not contain empirically
    calibrated unequal source-reliability coefficients.
    """

    relationship_applicable: bool = True

    allow_single_profile_source: bool = False

    allow_direct_pair_only: bool = False

    policy_version: str = "provisional-1"

    def __post_init__(self) -> None:

        if not isinstance(
            self.relationship_applicable,
            bool,
        ):
            raise RelationshipEvidenceInputError(
                "relationship_applicable must be bool."
            )

        if not isinstance(
            self.allow_single_profile_source,
            bool,
        ):
            raise RelationshipEvidenceInputError(
                "allow_single_profile_source must be bool."
            )

        if not isinstance(
            self.allow_direct_pair_only,
            bool,
        ):
            raise RelationshipEvidenceInputError(
                "allow_direct_pair_only must be bool."
            )

        if (
            not isinstance(
                self.policy_version,
                str,
            )
            or not self.policy_version.strip()
        ):
            raise RelationshipEvidenceInputError(
                "policy_version must be a non-empty string."
            )


# ============================================================
# INPUT CONTRACT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class RelationshipEvidenceInputs:
    """
    Standardized Historical Evidence sources for one current
    Business-Investor relationship.

    All three source records are supplied explicitly so their
    states remain traceable even when a source is unavailable.

    business_evidence:
        E_B

    investor_evidence:
        E_I

    direct_pair_evidence:
        E_BI
    """

    relationship_id: str

    goal_id: str

    business_evidence: StandardizedValue

    investor_evidence: StandardizedValue

    direct_pair_evidence: StandardizedValue

    def __post_init__(self) -> None:

        for name, value in (
            (
                "relationship_id",
                self.relationship_id,
            ),
            (
                "goal_id",
                self.goal_id,
            ),
        ):

            if (
                not isinstance(value, str)
                or not value.strip()
            ):
                raise RelationshipEvidenceInputError(
                    f"{name} must be a non-empty string."
                )

        self._validate_source(
            source=self.business_evidence,
            expected_variable=(
                StandardVariable
                .BUSINESS_HISTORICAL_EVIDENCE_SCORE
            ),
            source_name="business_evidence",
        )

        self._validate_source(
            source=self.investor_evidence,
            expected_variable=(
                StandardVariable
                .INVESTOR_HISTORICAL_EVIDENCE_SCORE
            ),
            source_name="investor_evidence",
        )

        self._validate_source(
            source=self.direct_pair_evidence,
            expected_variable=(
                StandardVariable
                .DIRECT_PAIR_HISTORICAL_EVIDENCE_SCORE
            ),
            source_name="direct_pair_evidence",
        )

    @staticmethod
    def _validate_source(
        *,
        source: StandardizedValue,
        expected_variable: StandardVariable,
        source_name: str,
    ) -> None:

        if not isinstance(
            source,
            StandardizedValue,
        ):
            raise RelationshipEvidenceInputError(
                f"{source_name} must be a "
                "StandardizedValue."
            )

        if source.variable is not expected_variable:
            raise RelationshipEvidenceInputError(
                f"{source_name} contains the wrong "
                "StandardVariable."
            )


# ============================================================
# RELATIONSHIP HISTORICAL EVIDENCE CALCULATOR
# ============================================================

class RelationshipHistoricalEvidenceCalculator:
    """
    Deterministic provisional relationship Historical Evidence
    constructor.

    This calculator does NOT:
        - calculate E_B;
        - calculate E_I;
        - calculate E_BI;
        - fabricate missing source scores;
        - calculate Evidence Maturity;
        - calculate Prediction;
        - calculate Adaptive Evidence;
        - calculate Compatibility;
        - calculate the final Match Score.
    """

    def __init__(
        self,
        *,
        method_version: str = (
            RELATIONSHIP_EVIDENCE_METHOD_VERSION
        ),
    ) -> None:

        if (
            not isinstance(
                method_version,
                str,
            )
            or not method_version.strip()
        ):
            raise RelationshipEvidenceInputError(
                "method_version must be "
                "a non-empty string."
            )

        self.method_version = method_version

    # ========================================================
    # AVAILABLE SOURCE EXTRACTION
    # ========================================================

    @staticmethod
    def _available_scalar(
        source: StandardizedValue,
    ) -> float | None:
        """
        Return the numerical score for AVAILABLE sources.

        Non-AVAILABLE sources return None.
        """

        if (
            source.state
            is not StandardValueState.AVAILABLE
        ):
            return None

        if source.value is None:
            raise RelationshipEvidenceInputError(
                "AVAILABLE Historical Evidence source "
                "contains no value."
            )

        if isinstance(
            source.value,
            tuple,
        ):
            raise RelationshipEvidenceInputError(
                "Historical Evidence source must be scalar."
            )

        return float(
            source.value
        )

    # ========================================================
    # CALCULATION
    # ========================================================

    def calculate(
        self,
        *,
        inputs: RelationshipEvidenceInputs,
        policy: RelationshipEvidencePolicy,
        metadata: Mapping[str, Any] | None = None,
    ) -> StandardizedValue:
        """
        Construct E_R from approved available source values.
        """

        sources = {
            "business_profile": (
                inputs.business_evidence
            ),
            "investor_profile": (
                inputs.investor_evidence
            ),
            "direct_pair": (
                inputs.direct_pair_evidence
            ),
        }

        source_states = {
            name: source.state.value
            for name, source in sources.items()
        }

        source_values = {
            name: (
                float(source.value)
                if (
                    source.state
                    is StandardValueState.AVAILABLE
                    and source.value is not None
                    and not isinstance(
                        source.value,
                        tuple,
                    )
                )
                else None
            )
            for name, source in sources.items()
        }

        source_method_versions = {
            name: source.method_version
            for name, source in sources.items()
        }

        source_policy_versions = {
            name: source.policy_version
            for name, source in sources.items()
        }

        result_metadata = dict(
            metadata or {}
        )

        result_metadata.update(
            {
                "relationship_id": (
                    inputs.relationship_id
                ),
                "goal_id": (
                    inputs.goal_id
                ),
                "aggregation_method": (
                    "EQUAL_AVAILABLE_SOURCE_ARITHMETIC_MEAN"
                ),
                "source_states": (
                    source_states
                ),
                "source_values": (
                    source_values
                ),
                "source_method_versions": (
                    source_method_versions
                ),
                "source_policy_versions": (
                    source_policy_versions
                ),
            }
        )

        # ----------------------------------------------------
        # RELATIONSHIP HISTORICAL EVIDENCE N/A
        # ----------------------------------------------------

        if not policy.relationship_applicable:

            result_metadata[
                "relationship_historical_evidence_mode"
            ] = None

            return not_applicable_value(
                variable=(
                    StandardVariable
                    .RELATIONSHIP_HISTORICAL_EVIDENCE_SCORE
                ),
                producer=(
                    RELATIONSHIP_EVIDENCE_PRODUCER
                ),
                method_version=(
                    self.method_version
                ),
                policy_version=(
                    policy.policy_version
                ),
                metadata=result_metadata,
            )

        # ----------------------------------------------------
        # UNRESOLVED SOURCE BLOCKS E_R
        #
        # An unresolved expected source must not be silently
        # treated as unavailable.
        # ----------------------------------------------------

        unresolved_sources = tuple(
            name
            for name, source in sources.items()
            if (
                source.state
                is StandardValueState.UNRESOLVED
            )
        )

        if unresolved_sources:

            result_metadata[
                "blocking_unresolved_sources"
            ] = unresolved_sources

            return unresolved_value(
                variable=(
                    StandardVariable
                    .RELATIONSHIP_HISTORICAL_EVIDENCE_SCORE
                ),
                producer=(
                    RELATIONSHIP_EVIDENCE_PRODUCER
                ),
                method_version=(
                    self.method_version
                ),
                policy_version=(
                    policy.policy_version
                ),
                metadata=result_metadata,
            )

        # ----------------------------------------------------
        # EXTRACT AVAILABLE SCORES
        # ----------------------------------------------------

        business_value = self._available_scalar(
            inputs.business_evidence
        )

        investor_value = self._available_scalar(
            inputs.investor_evidence
        )

        pair_value = self._available_scalar(
            inputs.direct_pair_evidence
        )

        business_available = (
            business_value is not None
        )

        investor_available = (
            investor_value is not None
        )

        pair_available = (
            pair_value is not None
        )

        # ----------------------------------------------------
        # DETERMINE APPROVED CONSTRUCTION MODE
        # ----------------------------------------------------

        mode: RelationshipHistoricalEvidenceMode

        participating_values: list[float] = []

        participating_sources: list[str] = []

        # ----------------------------------------------------
        # PROFILE + DIRECT PAIR
        #
        # This includes all three sources or direct pair plus
        # either available profile source.
        # ----------------------------------------------------

        if (
            pair_available
            and (
                business_available
                or investor_available
            )
        ):

            mode = (
                RelationshipHistoricalEvidenceMode
                .PROFILE_AND_DIRECT_PAIR
            )

            if business_available:
                participating_values.append(
                    business_value
                )
                participating_sources.append(
                    "business_profile"
                )

            if investor_available:
                participating_values.append(
                    investor_value
                )
                participating_sources.append(
                    "investor_profile"
                )

            participating_values.append(
                pair_value
            )

            participating_sources.append(
                "direct_pair"
            )

        # ----------------------------------------------------
        # BUSINESS + INVESTOR PROFILES
        # ----------------------------------------------------

        elif (
            business_available
            and investor_available
        ):

            mode = (
                RelationshipHistoricalEvidenceMode
                .BUSINESS_AND_INVESTOR_PROFILE
            )

            participating_values.extend(
                (
                    business_value,
                    investor_value,
                )
            )

            participating_sources.extend(
                (
                    "business_profile",
                    "investor_profile",
                )
            )

        # ----------------------------------------------------
        # BUSINESS PROFILE ONLY
        # ----------------------------------------------------

        elif business_available:

            if not policy.allow_single_profile_source:
                raise RelationshipEvidenceInputError(
                    "Business-profile-only Historical "
                    "Evidence is available, but the current "
                    "relationship policy does not permit a "
                    "single-profile source path."
                )

            mode = (
                RelationshipHistoricalEvidenceMode
                .BUSINESS_PROFILE_ONLY
            )

            participating_values.append(
                business_value
            )

            participating_sources.append(
                "business_profile"
            )

        # ----------------------------------------------------
        # INVESTOR PROFILE ONLY
        # ----------------------------------------------------

        elif investor_available:

            if not policy.allow_single_profile_source:
                raise RelationshipEvidenceInputError(
                    "Investor-profile-only Historical "
                    "Evidence is available, but the current "
                    "relationship policy does not permit a "
                    "single-profile source path."
                )

            mode = (
                RelationshipHistoricalEvidenceMode
                .INVESTOR_PROFILE_ONLY
            )

            participating_values.append(
                investor_value
            )

            participating_sources.append(
                "investor_profile"
            )

        # ----------------------------------------------------
        # DIRECT PAIR ONLY
        # ----------------------------------------------------

        elif pair_available:

            if not policy.allow_direct_pair_only:
                raise RelationshipEvidenceInputError(
                    "Direct-pair-only Historical Evidence "
                    "is available, but the current "
                    "relationship policy does not permit a "
                    "direct-pair-only path."
                )

            mode = (
                RelationshipHistoricalEvidenceMode
                .DIRECT_PAIR_ONLY
            )

            participating_values.append(
                pair_value
            )

            participating_sources.append(
                "direct_pair"
            )

        # ----------------------------------------------------
        # NO AVAILABLE HISTORICAL EVIDENCE
        # ----------------------------------------------------

        else:

            mode = (
                RelationshipHistoricalEvidenceMode
                .NO_HISTORICAL_EVIDENCE
            )

            result_metadata[
                "relationship_historical_evidence_mode"
            ] = mode.value

            result_metadata[
                "participating_source_ids"
            ] = ()

            return unavailable_value(
                variable=(
                    StandardVariable
                    .RELATIONSHIP_HISTORICAL_EVIDENCE_SCORE
                ),
                producer=(
                    RELATIONSHIP_EVIDENCE_PRODUCER
                ),
                method_version=(
                    self.method_version
                ),
                policy_version=(
                    policy.policy_version
                ),
                metadata=result_metadata,
            )

        # ----------------------------------------------------
        # PROVISIONAL EQUAL-SOURCE ARITHMETIC BASELINE
        # ----------------------------------------------------

        relationship_evidence_score = (
            sum(participating_values)
            / len(participating_values)
        )

        result_metadata.update(
            {
                "relationship_historical_evidence_mode": (
                    mode.value
                ),
                "participating_source_ids": tuple(
                    participating_sources
                ),
                "participating_source_count": (
                    len(participating_sources)
                ),
            }
        )

        return available_value(
            variable=(
                StandardVariable
                .RELATIONSHIP_HISTORICAL_EVIDENCE_SCORE
            ),
            value=relationship_evidence_score,
            producer=(
                RELATIONSHIP_EVIDENCE_PRODUCER
            ),
            method_version=(
                self.method_version
            ),
            policy_version=(
                policy.policy_version
            ),
            metadata=result_metadata,
        )


# ============================================================
# DEFAULT CALCULATOR
# ============================================================

DEFAULT_RELATIONSHIP_HISTORICAL_EVIDENCE_CALCULATOR = (
    RelationshipHistoricalEvidenceCalculator()
)