"""
Raymoch Investment Matching Engine
===================================

Implementation Block: DOM-002
Module: matching_engine.domain.snapshot

Purpose:
    Defines the structured input contract consumed by the
    Matching Engine.

Architecture Mapping:
    E2  - Matching Input Snapshot
    S01 - Investment Match Request
    S03 - Eligibility confirmation
    S05 - Required Input-State Classification

Applicable Paths:
    A, B, C-I, C-IP, D1, D2, E, F

Architectural Boundary:
    This module defines the structure of resolved source information.

    It does NOT:
        - retrieve source information
        - query MySQL or another database
        - calculate CTI or ATS
        - authenticate users
        - determine legal or regulatory eligibility
        - capture behavioral events
        - calculate relational features
        - calculate Match Scores

Important:
    The external Input Resolver will eventually create instances
    of MatchingInputSnapshot.

    The Matching Engine only consumes them.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field, model_validator

from .enums import (
    EconomicRole,
    InputState,
    MatchingObjectType,
)


# ============================================================
# SOURCE REFERENCE
# ============================================================

class SourceReference(BaseModel):
    """
    Traceability reference for a resolved source value.

    This preserves where a value came from without requiring the
    Matching Engine to know how the source system produced it.
    """

    source_system: str = Field(
        ...,
        min_length=1,
        description="Name of the system that owns the source value.",
    )

    source_field: str | None = Field(
        default=None,
        description="Original field or variable name in the source system.",
    )

    source_record_id: str | None = Field(
        default=None,
        description="Optional source-system record identifier.",
    )

    source_version: str | None = Field(
        default=None,
        description="Version of the source data or calculation.",
    )

    as_of: datetime | None = Field(
        default=None,
        description="Time at which the source value was valid or calculated.",
    )


# ============================================================
# RESOLVED INPUT
# ============================================================

class ResolvedInput(BaseModel):
    """
    One source-level input resolved for possible use by the
    Matching Engine.

    The value and its state are intentionally stored separately.

    Examples:

        AVAILABLE:
            state = AVAILABLE
            value = 250000

        MISSING_APPLICABLE:
            state = MISSING_APPLICABLE
            value = None

        NOT_APPLICABLE:
            state = NOT_APPLICABLE
            value = None

        UNAVAILABLE:
            state = UNAVAILABLE
            value = None

        UNRESOLVED:
            state = UNRESOLVED
            value = None

    A legitimate numerical zero remains:

        state = AVAILABLE
        value = 0

    Therefore:

        Not Applicable != Missing Applicable
        Unavailable != Unresolved
        Numerical Zero != any non-value state
    """

    state: InputState

    value: Any | None = None

    source: SourceReference | None = None

    notes: str | None = None

    @model_validator(mode="after")
    def validate_state_and_value(self) -> "ResolvedInput":
        """
        Protect the distinction between input state and input value.

        AVAILABLE inputs must contain a substantive value.

        All non-value states must preserve value=None:

            MISSING_APPLICABLE
            NOT_APPLICABLE
            UNAVAILABLE
            UNRESOLVED
        """

        if self.state == InputState.AVAILABLE and self.value is None:
            raise ValueError(
                "An AVAILABLE input must contain a value."
            )

        if (
            self.state
            in {
                InputState.MISSING_APPLICABLE,
                InputState.NOT_APPLICABLE,
                InputState.UNAVAILABLE,
                InputState.UNRESOLVED,
            }
            and self.value is not None
        ):
            raise ValueError(
                f"{self.state.value} inputs must not contain a value."
            )

        return self

# ============================================================
# MATCHING ENTITY REFERENCE
# ============================================================

class MatchingEntityRef(BaseModel):
    """
    Identifies one participant or matching object involved in a
    requested matching calculation.

    economic_role may be None for a non-participant matching object,
    such as an Investment Opportunity.

    Role validation belongs to DOM-003 / Job Resolution rather than
    this transport-level object.
    """

    entity_id: str = Field(
        ...,
        min_length=1,
        description="Stable identifier of the participant or object.",
    )

    object_type: MatchingObjectType

    economic_role: EconomicRole | None = None

    source_profile_id: str | None = Field(
        default=None,
        description="Optional identifier of the owning source profile.",
    )


# ============================================================
# OPPORTUNITY ASSOCIATION CONTEXT
# ============================================================

class OpportunityAssociationContext(BaseModel):
    """
    Source-level relationship context for an Investment Opportunity.

    This object allows the Matching Engine to distinguish:

        Path D1:
            Investor -> Opportunity associated with an
            applicable scored Business.

        Path D2:
            Investor -> Opportunity without an applicable
            scored Business.

    IMPORTANT:
        This does not calculate Business Trust.

        It only records whether an applicable scored Business
        relationship exists according to the resolved source state.

        True  = D1 candidate state
        False = D2 candidate state
        None  = unresolved / insufficient information
    """

    associated_business: MatchingEntityRef | None = None

    has_applicable_scored_business: bool | None = Field(
        default=None,
        description=(
            "Whether the Opportunity has an associated Business "
            "for which Business Trust is applicable."
        ),
    )

    source: SourceReference | None = None

    @model_validator(mode="after")
    def validate_business_association(
        self,
    ) -> "OpportunityAssociationContext":
        """
        If an applicable scored Business is declared, an actual
        Business reference must also be supplied.
        """

        if self.has_applicable_scored_business is True:

            if self.associated_business is None:
                raise ValueError(
                    "An Opportunity marked as having an applicable "
                    "scored Business must include associated_business."
                )

            if (
                self.associated_business.object_type
                != MatchingObjectType.BUSINESS
            ):
                raise ValueError(
                    "associated_business must have object_type BUSINESS."
                )

        return self


# ============================================================
# ELIGIBILITY SNAPSHOT
# ============================================================

class EligibilitySnapshot(BaseModel):
    """
    Externally determined access / eligibility state supplied
    to the Matching Engine.

    The Matching Engine may confirm and enforce this state at S03,
    but it does not establish authentication, authorization,
    regulatory eligibility, or legal status itself.
    """

    eligible: bool

    reason_codes: list[str] = Field(
        default_factory=list
    )

    details: dict[str, Any] = Field(
        default_factory=dict
    )

    source: SourceReference | None = None


# ============================================================
# MATCHING INPUT SNAPSHOT
# ============================================================

class MatchingInputSnapshot(BaseModel):
    """
    E2 - Matching Input Snapshot

    A consistent, versioned, and traceable representation of
    resolved source-level information supplied to one requested
    matching calculation.

    This object is the formal boundary between:

        external source / input infrastructure

    and

        the Raymoch Matching Engine.
    """

    snapshot_id: str = Field(
        ...,
        min_length=1,
        description="Unique identifier for this input snapshot.",
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    evaluator: MatchingEntityRef = Field(
        ...,
        description=(
            "Participant whose directional matching perspective "
            "is being evaluated."
        ),
    )

    candidate: MatchingEntityRef = Field(
        ...,
        description=(
            "Participant or object being evaluated from the "
            "evaluator's perspective."
        ),
    )
    opportunity_association: OpportunityAssociationContext | None = Field(
        default=None,
        description=(
            "Source-level Opportunity-to-Business association state. "
            "Used only when the matching candidate is an "
            "Investment Opportunity."
        ),
    )
    matching_goal: str = Field(
        ...,
        min_length=1,
        description=(
            "Goal or matching purpose requested for this calculation."
        ),
    )

    eligibility: EligibilitySnapshot

    resolved_inputs: dict[str, ResolvedInput] = Field(
        default_factory=dict,
        description=(
            "Resolved source values available to the Matching Engine."
        ),
    )

    context: dict[str, Any] = Field(
        default_factory=dict,
        description=(
            "Current matching context that does not itself represent "
            "a derived relational feature."
        ),
    )

    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description=(
            "Additional traceability or orchestration metadata."
        ),
    )

    # ========================================================
    # SNAPSHOT ACCESS HELPERS
    # ========================================================

    def get_input(
        self,
        name: str,
    ) -> ResolvedInput | None:
        """
        Return the resolved input object for a given input name.

        Absence returns None.

        Importantly, absence is NOT automatically converted into
        MISSING_APPLICABLE because applicability is determined later
        by the selected Matching Job and configuration.
        """

        return self.resolved_inputs.get(name)

    def get_input_state(
        self,
        name: str,
    ) -> InputState | None:
        """
        Return the recorded state of an input.

        Returns None when the input is not present in the snapshot.
        """

        resolved_input = self.get_input(name)

        if resolved_input is None:
            return None

        return resolved_input.state

    def get_value(
        self,
        name: str,
        default: Any = None,
    ) -> Any:
        """
        Return an input's value only when that input is AVAILABLE.

        Missing Applicable, Not Applicable, or absent inputs return
        the supplied default value.
        """

        resolved_input = self.get_input(name)

        if resolved_input is None:
            return default

        if resolved_input.state != InputState.AVAILABLE:
            return default

        return resolved_input.value

    def has_available_input(
        self,
        name: str,
    ) -> bool:
        """
        Return True only when the named input exists and is AVAILABLE.
        """

        return (
            self.get_input_state(name)
            == InputState.AVAILABLE
        )