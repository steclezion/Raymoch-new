"""
Raymoch Investment Matching Engine
===================================

Package: matching_engine.output

Purpose:
    Implements Match Band assignment, match-related
    qualification, explanation, and final traceable Matching
    Engine output.

Architecture Mapping:
    S14 - Band and Match-Related Qualification
    S15 - Match Result and Traceability

Implementation Mapping:
    OUT-001 -> qualification.py
    OUT-002 -> match_result.py

Architectural Principle:
    Match-Related Treatment != Investment Eligibility

Downstream ranking, routing, recommendation, notification,
introduction, UI presentation, and persistence remain separate
from the numerical Matching Engine.
"""


# ============================================================
# OUT-001
# BAND AND MATCH-RELATED QUALIFICATION
# ============================================================

from .qualification import (
    QualificationError,
    BandConfigurationError,
    QualificationInputError,
    BandAssignment,
    DirectionalQualificationResult,
    MutualQualificationResult,
    score_is_in_band,
    assign_band,
    confidence_requirement_met,
    score_floor_requirement_met,
    DirectionalQualificationEngine,
    MutualQualificationEngine,
    DEFAULT_DIRECTIONAL_QUALIFICATION_ENGINE,
    DEFAULT_MUTUAL_QUALIFICATION_ENGINE,
)


# ============================================================
# OUT-002
# FINAL MATCH RESULT AND TRACEABILITY
# ============================================================

from .match_result import (
    MatchResultError,
    MatchResultInputError,
    MatchResultTraceabilityError,
    MatchReason,
    MatchResult,
    MatchResultBuilder,
    DEFAULT_MATCH_RESULT_BUILDER,
)


# ============================================================
# PUBLIC PACKAGE EXPORTS
# ============================================================

__all__ = [
    # --------------------------------------------------------
    # OUT-001
    # --------------------------------------------------------
    "QualificationError",
    "BandConfigurationError",
    "QualificationInputError",
    "BandAssignment",
    "DirectionalQualificationResult",
    "MutualQualificationResult",
    "score_is_in_band",
    "assign_band",
    "confidence_requirement_met",
    "score_floor_requirement_met",
    "DirectionalQualificationEngine",
    "MutualQualificationEngine",
    "DEFAULT_DIRECTIONAL_QUALIFICATION_ENGINE",
    "DEFAULT_MUTUAL_QUALIFICATION_ENGINE",

    # --------------------------------------------------------
    # OUT-002
    # --------------------------------------------------------
    "MatchResultError",
    "MatchResultInputError",
    "MatchResultTraceabilityError",
    "MatchReason",
    "MatchResult",
    "MatchResultBuilder",
    "DEFAULT_MATCH_RESULT_BUILDER",
]