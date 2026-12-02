"""
Raymoch Investment Matching Engine
===================================

Package: matching_engine.features

Purpose:
    Implements and exposes relationship-specific feature
    construction used by the Matching Engine.

Architecture Mapping:
    S07 - Relational Feature Construction

Implementation Mapping:
    FEAT-001 -> relational.py

Architectural Principle:
    Source-Level Variable != Relational Feature

Examples:
    Investor sector preferences + Business sector
        -> SectorFit

    Investor ticket range + Business capital requirement
        -> TicketFit

The source information remains owned by its source system.
The Matching Engine constructs only the relationship-specific
feature state required by the active matching job.
"""

from .relational import (
    RelationalFeatureError,
    FeatureCalculatorNotFoundError,
    FeatureInputError,
    FeatureValueError,
    RelationalFeatureValue,
    RelationalFeatureSet,
    RelationalFeatureCalculator,
    RelationalFeatureCalculatorRegistry,
    RelationalFeatureEngine,
    require_available_input,
    validate_feature_score,
    build_feature_value,
    DEFAULT_RELATIONAL_FEATURE_CALCULATORS,
    DEFAULT_RELATIONAL_FEATURE_ENGINE,
)

__all__ = [
    "RelationalFeatureError",
    "FeatureCalculatorNotFoundError",
    "FeatureInputError",
    "FeatureValueError",
    "RelationalFeatureValue",
    "RelationalFeatureSet",
    "RelationalFeatureCalculator",
    "RelationalFeatureCalculatorRegistry",
    "RelationalFeatureEngine",
    "require_available_input",
    "validate_feature_score",
    "build_feature_value",
    "DEFAULT_RELATIONAL_FEATURE_CALCULATORS",
    "DEFAULT_RELATIONAL_FEATURE_ENGINE",
]