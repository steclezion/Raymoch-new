"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.inference.contracts

Purpose:
    Defines the canonical standardized variable contracts used by
    the Relationship Feature and Inference Layer.

Architectural Boundary:
    Source-owning systems and inference calculators produce these
    standardized values.

    The Matching Engine consumes them.

    This module does NOT calculate:
        - Compatibility
        - Historical Evidence
        - Evidence Maturity
        - Predictive Evidence
        - Adaptive Evidence
        - Trust

    It defines the common contract through which those values move.

Core Principle:
    Value != State

    In particular:

        0 != N/A
        0 != UNAVAILABLE
        0 != UNRESOLVED
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Mapping
from math import isfinite


# ============================================================
# OPERATIONAL STATE
# ============================================================

class StandardValueState(str, Enum):
    """
    Operational state of one standardized inference value.

    AVAILABLE:
        A valid value was successfully produced.

    UNAVAILABLE:
        The variable is applicable, but no qualifying value
        currently exists.

    UNRESOLVED:
        The variable should be resolvable, but the responsible
        process could not produce a valid result.

    NOT_APPLICABLE:
        The variable legitimately does not apply to the current
        profile, relationship, or goal.
    """

    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"
    UNRESOLVED = "UNRESOLVED"
    NOT_APPLICABLE = "N/A"


# ============================================================
# STANDARD VARIABLE IDENTIFIERS
# ============================================================

class StandardVariable(str, Enum):
    """
    Canonical standardized names used across the inference layer.

    These names are system contracts.

    They do not require physical database columns to use the
    same names.
    """

    # --------------------------------------------------------
    # DETERMINISTIC RELATIONSHIP FEATURES
    # --------------------------------------------------------

    SECTOR_FIT_SCORE = "sector_fit_score"
    GEOGRAPHIC_FIT_SCORE = "geographic_fit_score"
    TICKET_FIT_SCORE = "ticket_fit_score"
    OBJECTIVE_FIT_SCORE = "objective_fit_score"
    INSTRUMENT_FIT_SCORE = "instrument_fit_score"
    STAGE_FIT_SCORE = "stage_fit_score"

    # --------------------------------------------------------
    # COMPATIBILITY
    # --------------------------------------------------------

    COMPATIBILITY_SCORE = "compatibility_score"

    # --------------------------------------------------------
    # HISTORICAL EVIDENCE
    # --------------------------------------------------------

    BUSINESS_HISTORICAL_EVIDENCE_SCORE = (
        "business_historical_evidence_score"
    )

    INVESTOR_HISTORICAL_EVIDENCE_SCORE = (
        "investor_historical_evidence_score"
    )

    DIRECT_PAIR_HISTORICAL_EVIDENCE_SCORE = (
        "direct_pair_historical_evidence_score"
    )

    RELATIONSHIP_HISTORICAL_EVIDENCE_SCORE = (
        "relationship_historical_evidence_score"
    )

    # --------------------------------------------------------
    # EVIDENCE MATURITY
    # --------------------------------------------------------

    BUSINESS_EVIDENCE_MATURITY = (
        "business_evidence_maturity"
    )

    INVESTOR_EVIDENCE_MATURITY = (
        "investor_evidence_maturity"
    )

    RELATIONSHIP_EVIDENCE_MATURITY = (
        "relationship_evidence_maturity"
    )

    NORMALIZED_RELATIONSHIP_MATURITY = (
        "normalized_relationship_maturity"
    )

    # --------------------------------------------------------
    # PREDICTIVE PROFILE REPRESENTATIONS
    # --------------------------------------------------------

    BUSINESS_PREDICTIVE_PROFILE = (
        "business_predictive_profile"
    )

    INVESTOR_PREDICTIVE_PROFILE = (
        "investor_predictive_profile"
    )

    # --------------------------------------------------------
    # RELATIONSHIP PREDICTION
    # --------------------------------------------------------

    PREDICTION_PROBABILITY = (
        "prediction_probability"
    )

    PREDICTION_SCORE_100 = (
        "prediction_score_100"
    )

    # --------------------------------------------------------
    # ADAPTIVE EVIDENCE
    # --------------------------------------------------------

    ADAPTIVE_EVIDENCE_SCORE = (
        "adaptive_evidence_score"
    )

    # --------------------------------------------------------
    # EXTERNAL TRUST INPUT
    # --------------------------------------------------------

    TRUST_SCORE = "trust_score"


# ============================================================
# VALUE DOMAIN
# ============================================================

class StandardValueDomain(str, Enum):
    """
    Permitted domain classes for standardized variables.
    """

    ZERO_TO_100 = "0_TO_100"
    ZERO_TO_1 = "0_TO_1"
    VECTOR = "VECTOR"


# ============================================================
# VARIABLE SPECIFICATION
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class StandardVariableSpec:
    """
    Static specification for one canonical standardized variable.
    """

    variable: StandardVariable
    domain: StandardValueDomain
    description: str


# ============================================================
# CANONICAL VARIABLE REGISTRY
# ============================================================

STANDARD_VARIABLE_SPECS: dict[
    StandardVariable,
    StandardVariableSpec,
] = {

    # --------------------------------------------------------
    # FIT VARIABLES
    # --------------------------------------------------------

    StandardVariable.SECTOR_FIT_SCORE:
        StandardVariableSpec(
            variable=StandardVariable.SECTOR_FIT_SCORE,
            domain=StandardValueDomain.ZERO_TO_100,
            description="Sector relationship fit.",
        ),

    StandardVariable.GEOGRAPHIC_FIT_SCORE:
        StandardVariableSpec(
            variable=StandardVariable.GEOGRAPHIC_FIT_SCORE,
            domain=StandardValueDomain.ZERO_TO_100,
            description="Geographic relationship fit.",
        ),

    StandardVariable.TICKET_FIT_SCORE:
        StandardVariableSpec(
            variable=StandardVariable.TICKET_FIT_SCORE,
            domain=StandardValueDomain.ZERO_TO_100,
            description="Investment ticket compatibility.",
        ),

    StandardVariable.OBJECTIVE_FIT_SCORE:
        StandardVariableSpec(
            variable=StandardVariable.OBJECTIVE_FIT_SCORE,
            domain=StandardValueDomain.ZERO_TO_100,
            description="Funding-objective alignment.",
        ),

    StandardVariable.INSTRUMENT_FIT_SCORE:
        StandardVariableSpec(
            variable=StandardVariable.INSTRUMENT_FIT_SCORE,
            domain=StandardValueDomain.ZERO_TO_100,
            description="Funding-instrument compatibility.",
        ),

    StandardVariable.STAGE_FIT_SCORE:
        StandardVariableSpec(
            variable=StandardVariable.STAGE_FIT_SCORE,
            domain=StandardValueDomain.ZERO_TO_100,
            description="Business-stage compatibility.",
        ),

    # --------------------------------------------------------
    # COMPATIBILITY
    # --------------------------------------------------------

    StandardVariable.COMPATIBILITY_SCORE:
        StandardVariableSpec(
            variable=StandardVariable.COMPATIBILITY_SCORE,
            domain=StandardValueDomain.ZERO_TO_100,
            description=(
                "Composite deterministic relationship "
                "compatibility."
            ),
        ),

    # --------------------------------------------------------
    # HISTORICAL EVIDENCE
    # --------------------------------------------------------

    StandardVariable.BUSINESS_HISTORICAL_EVIDENCE_SCORE:
        StandardVariableSpec(
            variable=(
                StandardVariable
                .BUSINESS_HISTORICAL_EVIDENCE_SCORE
            ),
            domain=StandardValueDomain.ZERO_TO_100,
            description=(
                "Observed Historical Evidence associated "
                "with the Business profile."
            ),
        ),

    StandardVariable.INVESTOR_HISTORICAL_EVIDENCE_SCORE:
        StandardVariableSpec(
            variable=(
                StandardVariable
                .INVESTOR_HISTORICAL_EVIDENCE_SCORE
            ),
            domain=StandardValueDomain.ZERO_TO_100,
            description=(
                "Observed Historical Evidence associated "
                "with the Investor profile."
            ),
        ),

    StandardVariable.DIRECT_PAIR_HISTORICAL_EVIDENCE_SCORE:
        StandardVariableSpec(
            variable=(
                StandardVariable
                .DIRECT_PAIR_HISTORICAL_EVIDENCE_SCORE
            ),
            domain=StandardValueDomain.ZERO_TO_100,
            description=(
                "Observed Historical Evidence specific to "
                "the Business-Investor pair."
            ),
        ),

    StandardVariable.RELATIONSHIP_HISTORICAL_EVIDENCE_SCORE:
        StandardVariableSpec(
            variable=(
                StandardVariable
                .RELATIONSHIP_HISTORICAL_EVIDENCE_SCORE
            ),
            domain=StandardValueDomain.ZERO_TO_100,
            description=(
                "Resolved Historical Evidence for the "
                "current relationship."
            ),
        ),

    # --------------------------------------------------------
    # MATURITY
    # --------------------------------------------------------

    StandardVariable.BUSINESS_EVIDENCE_MATURITY:
        StandardVariableSpec(
            variable=(
                StandardVariable
                .BUSINESS_EVIDENCE_MATURITY
            ),
            domain=StandardValueDomain.ZERO_TO_100,
            description=(
                "Business evidence maturity."
            ),
        ),

    StandardVariable.INVESTOR_EVIDENCE_MATURITY:
        StandardVariableSpec(
            variable=(
                StandardVariable
                .INVESTOR_EVIDENCE_MATURITY
            ),
            domain=StandardValueDomain.ZERO_TO_100,
            description=(
                "Investor evidence maturity."
            ),
        ),

    StandardVariable.RELATIONSHIP_EVIDENCE_MATURITY:
        StandardVariableSpec(
            variable=(
                StandardVariable
                .RELATIONSHIP_EVIDENCE_MATURITY
            ),
            domain=StandardValueDomain.ZERO_TO_100,
            description=(
                "Joint relationship evidence maturity."
            ),
        ),

    StandardVariable.NORMALIZED_RELATIONSHIP_MATURITY:
        StandardVariableSpec(
            variable=(
                StandardVariable
                .NORMALIZED_RELATIONSHIP_MATURITY
            ),
            domain=StandardValueDomain.ZERO_TO_1,
            description=(
                "Normalized relationship maturity used "
                "by Matching Engine weight schedules."
            ),
        ),

    # --------------------------------------------------------
    # PREDICTIVE PROFILE REPRESENTATIONS
    # --------------------------------------------------------

    StandardVariable.BUSINESS_PREDICTIVE_PROFILE:
        StandardVariableSpec(
            variable=(
                StandardVariable
                .BUSINESS_PREDICTIVE_PROFILE
            ),
            domain=StandardValueDomain.VECTOR,
            description=(
                "Reusable Business predictive profile "
                "representation."
            ),
        ),

    StandardVariable.INVESTOR_PREDICTIVE_PROFILE:
        StandardVariableSpec(
            variable=(
                StandardVariable
                .INVESTOR_PREDICTIVE_PROFILE
            ),
            domain=StandardValueDomain.VECTOR,
            description=(
                "Reusable Investor predictive profile "
                "representation."
            ),
        ),

    # --------------------------------------------------------
    # PREDICTION
    # --------------------------------------------------------

    StandardVariable.PREDICTION_PROBABILITY:
        StandardVariableSpec(
            variable=(
                StandardVariable.PREDICTION_PROBABILITY
            ),
            domain=StandardValueDomain.ZERO_TO_1,
            description=(
                "Goal-specific relationship outcome "
                "probability."
            ),
        ),

    StandardVariable.PREDICTION_SCORE_100:
        StandardVariableSpec(
            variable=(
                StandardVariable.PREDICTION_SCORE_100
            ),
            domain=StandardValueDomain.ZERO_TO_100,
            description=(
                "Relationship prediction expressed on "
                "the 0-100 standardized scale."
            ),
        ),

    # --------------------------------------------------------
    # ADAPTIVE EVIDENCE
    # --------------------------------------------------------

    StandardVariable.ADAPTIVE_EVIDENCE_SCORE:
        StandardVariableSpec(
            variable=(
                StandardVariable.ADAPTIVE_EVIDENCE_SCORE
            ),
            domain=StandardValueDomain.ZERO_TO_100,
            description=(
                "Resolved relationship Adaptive Evidence."
            ),
        ),

    # --------------------------------------------------------
    # TRUST
    # --------------------------------------------------------

    StandardVariable.TRUST_SCORE:
        StandardVariableSpec(
            variable=StandardVariable.TRUST_SCORE,
            domain=StandardValueDomain.ZERO_TO_100,
            description=(
                "Stored Business Trust Score supplied by "
                "the independent Trust Engine."
            ),
        ),
}


# ============================================================
# STANDARDIZED VALUE
# ============================================================

NumericValue = int | float

StandardValue = (
    NumericValue
    | tuple[NumericValue, ...]
)


@dataclass(
    frozen=True,
    slots=True,
)
class StandardizedValue:
    """
    One canonical standardized inference-layer value.

    This object preserves both:
        - the value itself; and
        - the operational state of that value.

    Producers may create these records independently and the
    records may later be assembled into relationship snapshots.
    """

    variable: StandardVariable

    value: StandardValue | None

    state: StandardValueState

    producer: str

    method_version: str

    calculated_at: datetime = field(
        default_factory=lambda: datetime.now(
            timezone.utc
        )
    )

    policy_version: str | None = None

    source_version: str | None = None

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        """
        Enforce the canonical value/state/domain contract.
        """

        # ----------------------------------------------------
        # STATE / VALUE CONSISTENCY
        # ----------------------------------------------------

        if (
            self.state is StandardValueState.AVAILABLE
            and self.value is None
        ):
            raise ValueError(
                f"{self.variable.value}: AVAILABLE "
                "requires a value."
            )

        if (
            self.state is not StandardValueState.AVAILABLE
            and self.value is not None
        ):
            raise ValueError(
                f"{self.variable.value}: state "
                f"{self.state.value} must not contain "
                "a numerical/vector value."
            )

        # ----------------------------------------------------
        # NOTHING FURTHER TO VALIDATE WHEN NO VALUE EXISTS
        # ----------------------------------------------------

        if self.value is None:
            return

        spec = STANDARD_VARIABLE_SPECS[
            self.variable
        ]

        # ----------------------------------------------------
        # 0-100 DOMAIN
        # ----------------------------------------------------

        if (
            spec.domain
            is StandardValueDomain.ZERO_TO_100
        ):
            if (
                isinstance(self.value, bool)
                or not isinstance(
                    self.value,
                    (int, float),
                )
            ):
                raise TypeError(
                    f"{self.variable.value} requires "
                    "a numeric scalar."
                )

            if not 0.0 <= float(self.value) <= 100.0:
                raise ValueError(
                    f"{self.variable.value} must be "
                    "within [0, 100]."
                )

        # ----------------------------------------------------
        # 0-1 DOMAIN
        # ----------------------------------------------------

        elif (
            spec.domain
            is StandardValueDomain.ZERO_TO_1
        ):
            if (
                isinstance(self.value, bool)
                or not isinstance(
                    self.value,
                    (int, float),
                )
            ):
                raise TypeError(
                    f"{self.variable.value} requires "
                    "a numeric scalar."
                )

            if not 0.0 <= float(self.value) <= 1.0:
                raise ValueError(
                    f"{self.variable.value} must be "
                    "within [0, 1]."
                )

        # ----------------------------------------------------
        # VECTOR DOMAIN
        # ----------------------------------------------------

        elif (
            spec.domain
            is StandardValueDomain.VECTOR
        ):
            if not isinstance(
                self.value,
                tuple,
            ):
                raise TypeError(
                    f"{self.variable.value} requires "
                    "a tuple vector."
                )

            if not self.value:
                raise ValueError(
                    f"{self.variable.value} vector "
                    "must not be empty."
                )

            if not all(
                isinstance(item, (int, float))
                and not isinstance(item, bool)
                and isfinite(float(item))
                for item in self.value
            ):
                raise TypeError(
                    f"{self.variable.value} vector "
                    "must contain numeric values only."
                )


# ============================================================
# CONVENIENCE CONSTRUCTORS
# ============================================================

def available_value(
    *,
    variable: StandardVariable,
    value: StandardValue,
    producer: str,
    method_version: str,
    policy_version: str | None = None,
    source_version: str | None = None,
    calculated_at: datetime | None = None,
    metadata: Mapping[str, Any] | None = None,
) -> StandardizedValue:
    """
    Construct one AVAILABLE standardized value.
    """

    return StandardizedValue(
        variable=variable,
        value=value,
        state=StandardValueState.AVAILABLE,
        producer=producer,
        method_version=method_version,
        policy_version=policy_version,
        source_version=source_version,
        calculated_at=(
            calculated_at
            if calculated_at is not None
            else datetime.now(timezone.utc)
        ),
        metadata=metadata or {},
    )


def unavailable_value(
    *,
    variable: StandardVariable,
    producer: str,
    method_version: str,
    policy_version: str | None = None,
    source_version: str | None = None,
    calculated_at: datetime | None = None,
    metadata: Mapping[str, Any] | None = None,
) -> StandardizedValue:
    """
    Construct one applicable but currently UNAVAILABLE value.
    """

    return StandardizedValue(
        variable=variable,
        value=None,
        state=StandardValueState.UNAVAILABLE,
        producer=producer,
        method_version=method_version,
        policy_version=policy_version,
        source_version=source_version,
        calculated_at=(
            calculated_at
            if calculated_at is not None
            else datetime.now(timezone.utc)
        ),
        metadata=metadata or {},
    )


def unresolved_value(
    *,
    variable: StandardVariable,
    producer: str,
    method_version: str,
    policy_version: str | None = None,
    source_version: str | None = None,
    calculated_at: datetime | None = None,
    metadata: Mapping[str, Any] | None = None,
) -> StandardizedValue:
    """
    Construct one UNRESOLVED standardized value.
    """

    return StandardizedValue(
        variable=variable,
        value=None,
        state=StandardValueState.UNRESOLVED,
        producer=producer,
        method_version=method_version,
        policy_version=policy_version,
        source_version=source_version,
        calculated_at=(
            calculated_at
            if calculated_at is not None
            else datetime.now(timezone.utc)
        ),
        metadata=metadata or {},
    )


def not_applicable_value(
    *,
    variable: StandardVariable,
    producer: str,
    method_version: str,
    policy_version: str | None = None,
    source_version: str | None = None,
    calculated_at: datetime | None = None,
    metadata: Mapping[str, Any] | None = None,
) -> StandardizedValue:
    """
    Construct one explicitly N/A standardized value.
    """

    return StandardizedValue(
        variable=variable,
        value=None,
        state=(
            StandardValueState.NOT_APPLICABLE
        ),
        producer=producer,
        method_version=method_version,
        policy_version=policy_version,
        source_version=source_version,
        calculated_at=(
            calculated_at
            if calculated_at is not None
            else datetime.now(timezone.utc)
        ),
        metadata=metadata or {},
    )