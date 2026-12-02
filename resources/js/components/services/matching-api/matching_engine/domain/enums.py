"""
Raymoch Investment Matching Engine
===================================

Implementation Block: DOM-001
Module: matching_engine.domain.enums

Purpose:
    Defines the stable domain classifications shared across the
    Matching Engine.

Architecture Mapping:
    Foundation for:
        S02 - Role / Direction / Job Resolution
        S05 - Required Input-State Classification
        S06 - Hard Constraints
        S08 - Matching Components
        S11 - Reciprocity Decision
        S15 - Match Result / Traceability

Applicable Paths:
    A, B, C-I, C-IP, D1, D2, E, F

Architectural Boundary:
    This module does NOT:
        - retrieve source data
        - query a database
        - calculate CTI or ATS
        - calculate relational features
        - calculate Match Scores
        - calculate Match Confidence
        - perform ranking or recommendations
"""

from enum import Enum


# ============================================================
# ACTIVE ECONOMIC ROLE
# ============================================================

class EconomicRole(str, Enum):
    """
    Active economic role used by the Matching Engine.

    Economic role is intentionally distinct from account class.
    Matching configuration is selected according to the active
    economic relationship, not merely the account label.
    """

    INDIVIDUAL_INVESTOR = "individual_investor"

    PROFESSIONAL_INVESTOR = (
        "professional_institutional_investor"
    )

    BUSINESS = "business"

    FOUNDER_ENTREPRENEUR = "founder_entrepreneur"


# ============================================================
# MATCHING OBJECT TYPE
# ============================================================

class MatchingObjectType(str, Enum):
    """
    Identifies the type of participant or object involved in
    the matching relationship.

    An Investment Opportunity is represented as a matching
    object rather than an autonomous economic role.
    """

    INVESTOR = "investor"

    BUSINESS = "business"

    FOUNDER_ENTREPRENEUR = "founder_entrepreneur"

    INVESTMENT_OPPORTUNITY = "investment_opportunity"


# ============================================================
# MATCHING JOB
# ============================================================

class MatchingJob(str, Enum):
    """
    Supported directional matching jobs.

    A matching job identifies the substantive direction of the
    relationship being evaluated.
    """

    # PATH A
    INDIVIDUAL_INVESTOR_TO_BUSINESS = (
        "individual_investor_to_business"
    )

    # PATH B
    PROFESSIONAL_INVESTOR_TO_BUSINESS = (
        "professional_investor_to_business"
    )

    # PATH C-I
    BUSINESS_TO_INDIVIDUAL_INVESTOR = (
        "business_to_individual_investor"
    )

    # PATH C-IP
    BUSINESS_TO_PROFESSIONAL_INVESTOR = (
        "business_to_professional_investor"
    )

    # PATH D1 / D2
    INVESTOR_TO_OPPORTUNITY = (
        "investor_to_investment_opportunity"
    )

    # PATH E
    INVESTOR_TO_FOUNDER = (
        "investor_to_founder_entrepreneur"
    )

    # PATH F
    FOUNDER_TO_INVESTOR = (
        "founder_entrepreneur_to_investor"
    )


# ============================================================
# EXECUTION PATH
# ============================================================

class ExecutionPath(str, Enum):
    """
    Persistent architecture and implementation path IDs.

    D1 and D2 share the same general Investor -> Opportunity
    matching job but differ in Trust applicability.
    """

    A = "A"

    B = "B"

    C_I = "C-I"

    C_IP = "C-IP"

    D1 = "D1"

    D2 = "D2"

    E = "E"

    F = "F"



# ============================================================
# SOURCE INPUT STATE
# ============================================================

class InputState(str, Enum):
    """
    State of an input relative to the active matching model.

    IMPORTANT:

        AVAILABLE
            A legitimate value is present. Numerical zero is a
            valid AVAILABLE value when zero is substantively
            meaningful.

        MISSING_APPLICABLE
            The active matching model requires or expects the
            input, but no usable input has been supplied.

        NOT_APPLICABLE
            The input does not apply to the active matching job,
            path, or configuration.

        UNAVAILABLE
            The input is conceptually applicable, but no value
            legitimately exists or is available from its source.

            Example:
                historical evidence before qualifying history
                exists.

        UNRESOLVED
            The input is applicable and should be resolvable,
            but the source or inference process could not
            currently produce a valid resolved value.

    These states are intentionally distinct.

    In particular:

        NOT_APPLICABLE != MISSING_APPLICABLE
        UNAVAILABLE != UNRESOLVED
        AVAILABLE(value=0) != any non-value state

    A numerical value of zero is NOT an input state.

    Therefore:

        Not Applicable != Missing != Unavailable
        != Unresolved != 0
    """

    AVAILABLE = "available"

    MISSING_APPLICABLE = "missing_applicable"

    NOT_APPLICABLE = "not_applicable"

    UNAVAILABLE = "unavailable"

    UNRESOLVED = "unresolved"

# ============================================================
# TRUST ROUTE
# ============================================================

class TrustRoute(str, Enum):
    """
    Identifies which externally calculated Business Trust route
    applies.

    The Matching Engine consumes the resulting Trust information.
    It does not calculate CTI or ATS itself.
    """

    CTI = "cti"

    ATS = "ats"


# ============================================================
# COMPONENT TYPE
# ============================================================

class ComponentType(str, Enum):
    """
    Major directional matching components.

        C = Compatibility
        T = Business Trust
        D = Adaptive Evidence
    """

    COMPATIBILITY = "compatibility"

    BUSINESS_TRUST = "business_trust"

    ADAPTIVE_EVIDENCE = "adaptive_evidence"


# ============================================================
# HARD CONSTRAINT OUTCOME
# ============================================================

class HardConstraintOutcome(str, Enum):
    """
    Possible outcomes of S06 hard-constraint evaluation.

    A hard failure may either produce a configured score of zero
    or produce no valid Match Score at all.
    """

    PASSED = "passed"

    FAILED_SCORE_ZERO = "failed_score_zero"

    FAILED_NO_SCORE = "failed_no_score"


# ============================================================
# RECIPROCITY MODE
# ============================================================

class ReciprocityMode(str, Enum):
    """
    Determines whether the relationship supports an independently
    meaningful reverse-direction matching calculation.
    """

    DIRECTIONAL_ONLY = "directional_only"

    RECIPROCAL = "reciprocal"


# ============================================================
# SCORE STATUS
# ============================================================

class ScoreStatus(str, Enum):
    """
    Overall state of a directional matching calculation.

    Conditions that prevent scoring must remain distinguishable
    from a genuinely weak numerical Match Score.
    """

    SCORED = "scored"

    INELIGIBLE = "ineligible"

    DEFERRED_MISSING_INPUT = "deferred_missing_input"

    HARD_FAILURE_ZERO = "hard_failure_zero"

    HARD_FAILURE_NO_SCORE = "hard_failure_no_score"


# ============================================================
# CONFIDENCE STATE
# ============================================================

class ConfidenceState(str, Enum):
    """
    Indicates whether Match Confidence was calculated.

    Numerical Match Confidence will be represented separately
    on the interval [0, 1].
    """

    AVAILABLE = "available"

    NOT_CALCULATED = "not_calculated"


    