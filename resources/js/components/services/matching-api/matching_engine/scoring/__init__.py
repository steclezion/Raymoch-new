"""
Raymoch Investment Matching Engine
===================================

Package: matching_engine.scoring

Purpose:
    Implements and exposes the directional Match Score
    calculation layer of the Matching Engine.

Architecture Mapping:
    S09 - Directional Match Score

Implementation Mapping:
    SCOR-001 -> aggregation.py
    SCOR-002 -> directional.py

Architectural Principle:
    Major scoring components are calculated independently before
    they are combined by the active versioned scoring model.

Conceptual Flow:
    Compatibility
        +
    Applicable Business Trust
        +
    Adaptive Evidence
        |
        v
    Versioned Aggregation
        |
        v
    Directional Match Score

Architectural Boundary:
    This package does not calculate:
        - source inputs;
        - relational features;
        - CTI or ATS;
        - Match Confidence;
        - reverse-direction scores;
        - Mutual Fit;
        - Match Bands;
        - downstream ranking or recommendations.
"""


# ============================================================
# SCOR-001
# AGGREGATION
# ============================================================

from .aggregation import (
    AggregationError,
    AggregationConfigurationError,
    AggregationInputError,
    ZeroComponentAggregationError,
    AggregatedComponent,
    AggregationResult,
    validate_component_value,
    validate_maturity,
    resolve_applicable_components,
    weighted_arithmetic_mean,
    weighted_harmonic_mean,
    AggregationEngine,
    DEFAULT_AGGREGATION_ENGINE,
)


# ============================================================
# SCOR-002
# DIRECTIONAL MATCH SCORE
# ============================================================

from .directional import (
    DirectionalScoreError,
    DirectionalScoreConfigurationError,
    DirectionalScoreInputError,
    DirectionalComponentInputs,
    DirectionalScoreResult,
    DirectionalScoreEngine,
    DEFAULT_DIRECTIONAL_SCORE_ENGINE,
)


# ============================================================
# PUBLIC PACKAGE EXPORTS
# ============================================================

__all__ = [
    # --------------------------------------------------------
    # SCOR-001 - Aggregation
    # --------------------------------------------------------
    "AggregationError",
    "AggregationConfigurationError",
    "AggregationInputError",
    "ZeroComponentAggregationError",
    "AggregatedComponent",
    "AggregationResult",
    "validate_component_value",
    "validate_maturity",
    "resolve_applicable_components",
    "weighted_arithmetic_mean",
    "weighted_harmonic_mean",
    "AggregationEngine",
    "DEFAULT_AGGREGATION_ENGINE",

    # --------------------------------------------------------
    # SCOR-002 - Directional Match Score
    # --------------------------------------------------------
    "DirectionalScoreError",
    "DirectionalScoreConfigurationError",
    "DirectionalScoreInputError",
    "DirectionalComponentInputs",
    "DirectionalScoreResult",
    "DirectionalScoreEngine",
    "DEFAULT_DIRECTIONAL_SCORE_ENGINE",
]