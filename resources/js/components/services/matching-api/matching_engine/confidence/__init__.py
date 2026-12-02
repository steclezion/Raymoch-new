"""
Raymoch Investment Matching Engine
===================================

Package: matching_engine.confidence

Purpose:
    Implements and exposes directional Match Confidence.

Architecture Mapping:
    S10 - Match Confidence

Implementation Mapping:
    CONF-001 -> match_confidence.py

Architectural Principle:
    Match Strength != Evidence Confidence

    M != Q

Match Confidence describes evidentiary support for a directional
Match Score. It does not secretly modify that score.
"""

from .match_confidence import (
    MatchConfidenceError,
    ConfidenceConfigurationError,
    ConfidenceCalculatorNotFoundError,
    ConfidenceInputError,
    ConfidenceValueError,
    ConfidenceDimension,
    MatchConfidenceInputs,
    MatchConfidenceResult,
    ConfidenceCalculator,
    ConfidenceCalculatorRegistry,
    MatchConfidenceEngine,
    build_confidence_result,
    DEFAULT_CONFIDENCE_CALCULATORS,
    DEFAULT_MATCH_CONFIDENCE_ENGINE,
)

__all__ = [
    "MatchConfidenceError",
    "ConfidenceConfigurationError",
    "ConfidenceCalculatorNotFoundError",
    "ConfidenceInputError",
    "ConfidenceValueError",
    "ConfidenceDimension",
    "MatchConfidenceInputs",
    "MatchConfidenceResult",
    "ConfidenceCalculator",
    "ConfidenceCalculatorRegistry",
    "MatchConfidenceEngine",
    "build_confidence_result",
    "DEFAULT_CONFIDENCE_CALCULATORS",
    "DEFAULT_MATCH_CONFIDENCE_ENGINE",
]