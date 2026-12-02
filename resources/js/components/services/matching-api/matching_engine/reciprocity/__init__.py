"""
Raymoch Investment Matching Engine
===================================

Package: matching_engine.reciprocity

Purpose:
    Implements reciprocal-direction control and Mutual Fit for
    relationships where reciprocal evaluation is substantively
    meaningful.

Architecture Mapping:
    S11 - Meaningful Reverse Direction?
    S12 - Independent Reverse Direction
    S13 - Mutual Fit

Implementation Mapping:
    RECIP-001 -> reverse.py
    RECIP-002 -> mutual.py

Architectural Principle:
    Reverse Direction != Mathematical Inversion

    Directional scores are calculated independently before any
    Mutual Fit value is constructed.
"""


# ============================================================
# RECIP-001
# REVERSE-DIRECTION CONTROL
# ============================================================

from .reverse import (
    ReciprocityError,
    ReciprocityConfigurationError,
    ReverseDirectionNotApplicableError,
    ReverseDirectionPlan,
    ReverseDirectionController,
    DEFAULT_REVERSE_DIRECTION_CONTROLLER,
)


# ============================================================
# RECIP-002
# MUTUAL FIT
# ============================================================

from .mutual import (
    MutualFitError,
    MutualFitConfigurationError,
    MutualFitInputError,
    MutualFitVersionError,
    MutualFitValueError,
    MutualFitResult,
    harmonic_mutual_fit,
    conservative_mutual_confidence,
    MutualFitEngine,
    DEFAULT_MUTUAL_FIT_ENGINE,
)


# ============================================================
# PUBLIC PACKAGE EXPORTS
# ============================================================

__all__ = [
    # RECIP-001
    "ReciprocityError",
    "ReciprocityConfigurationError",
    "ReverseDirectionNotApplicableError",
    "ReverseDirectionPlan",
    "ReverseDirectionController",
    "DEFAULT_REVERSE_DIRECTION_CONTROLLER",

    # RECIP-002
    "MutualFitError",
    "MutualFitConfigurationError",
    "MutualFitInputError",
    "MutualFitVersionError",
    "MutualFitValueError",
    "MutualFitResult",
    "harmonic_mutual_fit",
    "conservative_mutual_confidence",
    "MutualFitEngine",
    "DEFAULT_MUTUAL_FIT_ENGINE",
]