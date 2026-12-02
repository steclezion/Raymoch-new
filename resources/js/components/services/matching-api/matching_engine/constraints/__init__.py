"""
Raymoch Investment Matching Engine
===================================

Package: matching_engine.constraints

Purpose:
    Implements and exposes relationship-specific hard-constraint
    execution for the Matching Engine.

Architecture Mapping:
    S06 - Hard Constraints

Implementation Mapping:
    CON-001 -> hard_constraints.py

Architectural Boundary:
    Hard constraints are relationship-validity rules.

    They are separate from:
        - access and eligibility;
        - source-input resolution;
        - Compatibility;
        - Business Trust;
        - Adaptive Evidence;
        - ordinary Match Score aggregation.
"""

from .hard_constraints import (
    HardConstraintError,
    ConstraintCalculatorNotFoundError,
    ConstraintInputError,
    ConstraintDecision,
    ConstraintCheckResult,
    HardConstraintEvaluation,
    ConstraintCalculator,
    HardConstraintCalculatorRegistry,
    HardConstraintEngine,
    require_available_input,
    DEFAULT_HARD_CONSTRAINT_CALCULATORS,
    DEFAULT_HARD_CONSTRAINT_ENGINE,
)

__all__ = [
    "HardConstraintError",
    "ConstraintCalculatorNotFoundError",
    "ConstraintInputError",
    "ConstraintDecision",
    "ConstraintCheckResult",
    "HardConstraintEvaluation",
    "ConstraintCalculator",
    "HardConstraintCalculatorRegistry",
    "HardConstraintEngine",
    "require_available_input",
    "DEFAULT_HARD_CONSTRAINT_CALCULATORS",
    "DEFAULT_HARD_CONSTRAINT_ENGINE",
]