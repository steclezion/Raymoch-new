"""
Raymoch Investment Matching Engine
===================================

Package:
    matching_engine

Purpose:
    Provides the public Python interface to the Raymoch
    Investment Matching Engine.

The package contains the complete stage-specific architecture
for directional and reciprocal investment matching.

Architecture:
    S01-S03
        Domain definitions, Matching Job resolution,
        participant roles, paths, and source-input state.

    S04-S05
        Versioned Matching Configuration and relationship-path
        configuration.

    S06
        Hard Matching Constraints.

    S07
        Relational Feature Construction.

    S08
        Major scoring components:

            C - Compatibility
            T - Business Trust
            D - Adaptive Evidence

    S09
        Directional Match Score.

    S10
        Match Confidence.

    S11-S12
        Reciprocal / Reverse Direction control.

    S13
        Mutual Fit.

    S14
        Match Band and Match-Related Qualification.

    S15
        Final MatchResult and Calculation Traceability.

Runtime Integration:
    ENG-001 -> orchestrator.py

Architectural Boundary:
    The Matching Engine consumes resolved source information.

    It does NOT own:
        - profile-data collection;
        - database retrieval;
        - CTI or ATS calculation;
        - authentication;
        - authorization;
        - investment eligibility determination;
        - raw behavioral-event capture;
        - predictive-model training;
        - ranking;
        - routing;
        - recommendation delivery;
        - notifications;
        - introductions;
        - frontend presentation.

Core Principle:
    Source Input
        !=
    Relational Feature
        !=
    Compatibility
        !=
    Business Trust
        !=
    Adaptive Evidence
        !=
    Directional Match Score
        !=
    Match Confidence
        !=
    Mutual Fit
        !=
    Ranking
        !=
    Eligibility
        !=
    Platform Privilege

Public Usage:
    Application code should normally enter the Matching Engine
    through:

        DEFAULT_MATCHING_ENGINE

    or:

        MatchingEngine(...)

    Internal stage-specific modules remain independently
    importable for testing, debugging, calibration, and
    controlled system integration.
"""

from __future__ import annotations


# ============================================================
# PACKAGE METADATA
# ============================================================

__title__ = "Raymoch Investment Matching Engine"

__package_name__ = "matching_engine"

__version__ = "0.1.0"

__architecture_version__ = "S01-S15"

__status__ = "development"


# ============================================================
# ENG-001
# TOP-LEVEL MATCHING ENGINE ORCHESTRATION
# ============================================================

from .orchestrator import (
    MatchingEngineError,
    MatchingEngineInputError,
    MatchingEngineStageError,
    IneligibleMatchError,
    PreparedDirectionalComponents,
    DirectionalExecutionRequest,
    DirectionalExecutionTrace,
    MatchingEngine,
    DEFAULT_MATCHING_ENGINE,
)


# ============================================================
# PUBLIC PACKAGE INTERFACE
# ============================================================

__all__ = [
    # --------------------------------------------------------
    # Package metadata
    # --------------------------------------------------------
    "__title__",
    "__package_name__",
    "__version__",
    "__architecture_version__",
    "__status__",

    # --------------------------------------------------------
    # ENG-001 - Runtime orchestration
    # --------------------------------------------------------
    "MatchingEngineError",
    "MatchingEngineInputError",
    "MatchingEngineStageError",
    "PreparedDirectionalComponents",
    "DirectionalExecutionRequest",
    "DirectionalExecutionTrace",
    "MatchingEngine",
    "DEFAULT_MATCHING_ENGINE",
]