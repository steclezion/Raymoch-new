
"""
Raymoch Investment Matching Engine
===================================

Package: matching_engine.domain

Purpose:
    Defines and exposes the core domain-level types used throughout
    the Matching Engine.

This package contains shared structural definitions such as:
    - economic roles
    - matching object types
    - directional matching jobs
    - execution-path identifiers
    - input-state classifications
    - Trust routes
    - scoring-component types
    - hard-constraint outcomes
    - reciprocity modes
    - score-status values
    - confidence states

Architectural Role:
    The domain package provides the common vocabulary and data
    contracts used by the rest of the Matching Engine.

    It does not perform scoring, retrieve external data, access
    databases, calculate CTI/ATS, or implement matching logic.

Implementation Mapping:
    DOM-001 -> enums.py
    DOM-002 -> snapshot.py
    DOM-003 -> jobs.py
    DOM-004 -> results.py

Applicable Execution Paths:
    A, B, C-I, C-IP, D1, D2, E, F
"""






"""
Domain definitions for the Raymoch Investment Matching Engine.
"""

from .enums import (
    EconomicRole,
    MatchingObjectType,
    MatchingJob,
    ExecutionPath,
    InputState,
    TrustRoute,
    ComponentType,
    HardConstraintOutcome,
    ReciprocityMode,
    ScoreStatus,
    ConfidenceState,
)
from .snapshot import (
    SourceReference,
    ResolvedInput,
    MatchingEntityRef,
    OpportunityAssociationContext,
    EligibilitySnapshot,
    MatchingInputSnapshot,
)

from .jobs import (
    JobResolutionError,
    ResolvedMatchingJob,
    JobResolver,
)

__all__ = [
    "EconomicRole",
    "MatchingObjectType",
    "MatchingJob",
    "ExecutionPath",
    "InputState",
    "TrustRoute",
    "ComponentType",
    "HardConstraintOutcome",
    "ReciprocityMode",
    "ScoreStatus",
    "ConfidenceState",
    "SourceReference",
    "ResolvedInput",
    "MatchingEntityRef",
    "EligibilitySnapshot",
    "MatchingInputSnapshot",
    "OpportunityAssociationContext",
    "JobResolutionError",
    "ResolvedMatchingJob",
    "JobResolver",
]