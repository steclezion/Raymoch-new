"""
Raymoch Investment Matching Engine
===================================

Package: matching_engine.config

Purpose:
    Defines and exposes the versioned configuration structures
    and configuration registry used by the Matching Engine.

Architecture Mapping:
    S04 - Versioned Matching Configuration

Implementation Mapping:
    CFG-001 -> models.py
    CFG-002 -> registry.py

Architectural Boundary:
    Configuration declares matching behavior.

    It does not perform source retrieval, feature calculation,
    scoring, confidence calculation, or Mutual Fit calculation.
"""

from .models import (
    AggregationMethod,
    ZeroComponentPolicy,
    MissingApplicablePolicy,
    MutualFitMethod,
    RequiredInputRule,
    HardConstraintRule,
    RelationalFeatureRule,
    ComponentWeightRule,
    ComponentRule,
    AggregationRule,
    ConfidenceRule,
    ReciprocityRule,
    ScoreBand,
    MutualFitBand,
    MatchingConfiguration,
)

from .registry import (
    BASELINE_CONFIGURATION_VERSION,
    ConfigurationNotFoundError,
    ConfigurationRegistry,
    PATH_A_CONFIGURATION,
    PATH_B_CONFIGURATION,
    PATH_C_I_CONFIGURATION,
    PATH_C_IP_CONFIGURATION,
    PATH_D1_CONFIGURATION,
    PATH_D2_CONFIGURATION,
    PATH_E_CONFIGURATION,
    PATH_F_CONFIGURATION,
    BASELINE_CONFIGURATIONS,
    DEFAULT_CONFIGURATION_REGISTRY,
)

__all__ = [
    "AggregationMethod",
    "ZeroComponentPolicy",
    "MissingApplicablePolicy",
    "MutualFitMethod",
    "RequiredInputRule",
    "HardConstraintRule",
    "RelationalFeatureRule",
    "ComponentWeightRule",
    "ComponentRule",
    "AggregationRule",
    "ConfidenceRule",
    "ReciprocityRule",
    "ScoreBand",
    "MutualFitBand",
    "MatchingConfiguration",
    "BASELINE_CONFIGURATION_VERSION",
    "ConfigurationNotFoundError",
    "ConfigurationRegistry",
    "PATH_A_CONFIGURATION",
    "PATH_B_CONFIGURATION",
    "PATH_C_I_CONFIGURATION",
    "PATH_C_IP_CONFIGURATION",
    "PATH_D1_CONFIGURATION",
    "PATH_D2_CONFIGURATION",
    "PATH_E_CONFIGURATION",
    "PATH_F_CONFIGURATION",
    "BASELINE_CONFIGURATIONS",
    "DEFAULT_CONFIGURATION_REGISTRY",
]