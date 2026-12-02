"""
Raymoch Investment Matching Engine
===================================

Implementation Block: CON-001
Module: matching_engine.constraints.hard_constraints

Purpose:
    Implements the execution framework for relationship-specific
    hard constraints.

Architecture Mapping:
    S06 - Hard Constraints

Applicable Paths:
    A, B, C-I, C-IP, D1, D2, E, F

Responsibilities:
    - execute hard constraints declared by the active
      MatchingConfiguration;
    - verify that constraint-required source inputs are available;
    - prevent ordinary score aggregation from overriding a hard
      relationship failure;
    - preserve failure reasons and traceability;
    - distinguish configured score-zero failures from
      no-valid-score failures.

Architectural Boundary:
    This module does NOT:
        - determine investment eligibility;
        - retrieve source data;
        - calculate CTI or ATS;
        - classify missing inputs at S05;
        - calculate relational features;
        - calculate Compatibility;
        - calculate Adaptive Evidence;
        - calculate Match Scores;
        - calculate Match Confidence.

Important:
    Investment eligibility and matching hard constraints are
    separate concepts.

    Eligibility determines whether matching may begin.

    Hard constraints determine whether a particular eligible
    relationship remains valid for scoring.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Mapping

from matching_engine.config import (
    HardConstraintRule,
    MatchingConfiguration,
)

from matching_engine.domain import (
    HardConstraintOutcome,
    InputState,
    MatchingInputSnapshot,
)


# ============================================================
# EXCEPTIONS
# ============================================================

class HardConstraintError(RuntimeError):
    """
    Base exception for hard-constraint execution errors.
    """


class ConstraintCalculatorNotFoundError(HardConstraintError):
    """
    Raised when configuration references a constraint calculator
    that has not been registered.
    """


class ConstraintInputError(HardConstraintError):
    """
    Raised when S06 is reached without an input required by a
    configured hard constraint.

    Normally S05 should prevent this condition.
    """


# ============================================================
# CALCULATOR DECISION
# ============================================================

@dataclass(frozen=True, slots=True)
class ConstraintDecision:
    """
    Raw decision returned by one hard-constraint calculator.

    The calculator determines whether the relationship satisfies
    the constraint.

    The configured HardConstraintRule determines the consequence
    of failure.
    """

    passed: bool

    reason_code: str | None = None

    message: str | None = None

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )


# ============================================================
# CONSTRAINT CHECK RESULT
# ============================================================

@dataclass(frozen=True, slots=True)
class ConstraintCheckResult:
    """
    Traceable result for one configured hard constraint.
    """

    constraint_id: str

    calculator: str

    passed: bool

    outcome: HardConstraintOutcome

    reason_code: str | None = None

    message: str | None = None

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )


# ============================================================
# AGGREGATE HARD-CONSTRAINT RESULT
# ============================================================

@dataclass(frozen=True, slots=True)
class HardConstraintEvaluation:
    """
    Aggregate S06 result.

    final_outcome controls whether ordinary relational scoring
    may continue.
    """

    final_outcome: HardConstraintOutcome

    checks: tuple[ConstraintCheckResult, ...]

    @property
    def passed(self) -> bool:
        """
        True only when all applicable configured hard
        constraints passed.
        """

        return (
            self.final_outcome
            == HardConstraintOutcome.PASSED
        )

    @property
    def should_continue_scoring(self) -> bool:
        """
        Whether execution may proceed to S07.
        """

        return self.passed

    @property
    def failed_checks(
        self,
    ) -> tuple[ConstraintCheckResult, ...]:
        """
        Return only failed hard-constraint checks.
        """

        return tuple(
            check
            for check in self.checks
            if not check.passed
        )


# ============================================================
# CALCULATOR TYPE
# ============================================================

ConstraintCalculator = Callable[
    [MatchingInputSnapshot, HardConstraintRule],
    ConstraintDecision,
]


# ============================================================
# CALCULATOR REGISTRY
# ============================================================

class HardConstraintCalculatorRegistry:
    """
    Registry of executable hard-constraint calculators.

    MatchingConfiguration stores calculator identifiers as
    strings.

    This registry maps those identifiers to Python functions.
    """

    def __init__(self) -> None:

        self._calculators: dict[
            str,
            ConstraintCalculator,
        ] = {}

    # --------------------------------------------------------
    # REGISTER
    # --------------------------------------------------------

    def register(
        self,
        name: str,
        calculator: ConstraintCalculator,
        *,
        replace: bool = False,
    ) -> None:
        """
        Register one hard-constraint calculator.
        """

        if not name:
            raise ValueError(
                "Constraint calculator name cannot be empty."
            )

        if (
            name in self._calculators
            and not replace
        ):
            raise ValueError(
                f"Constraint calculator already registered: {name}"
            )

        self._calculators[name] = calculator

    # --------------------------------------------------------
    # GET
    # --------------------------------------------------------

    def get(
        self,
        name: str,
    ) -> ConstraintCalculator:
        """
        Retrieve a registered calculator.
        """

        try:
            return self._calculators[name]

        except KeyError as exc:
            raise ConstraintCalculatorNotFoundError(
                "No hard-constraint calculator registered for "
                f"identifier '{name}'."
            ) from exc

    # --------------------------------------------------------
    # CONTAINS
    # --------------------------------------------------------

    def contains(
        self,
        name: str,
    ) -> bool:
        """
        Return whether a calculator identifier is registered.
        """

        return name in self._calculators

    # --------------------------------------------------------
    # COUNT
    # --------------------------------------------------------

    def __len__(
        self,
    ) -> int:

        return len(self._calculators)


# ============================================================
# AVAILABLE INPUT HELPER
# ============================================================

def require_available_input(
    snapshot: MatchingInputSnapshot,
    input_name: str,
) -> Any:
    """
    Return one source-input value only if it is AVAILABLE.

    This helper is intended for hard-constraint calculators.

    S05 should already have resolved input-state handling before
    S06 begins. Rechecking here protects the scoring engine from
    accidental execution against unresolved input state.
    """

    resolved_input = snapshot.get_input(input_name)

    if resolved_input is None:
        raise ConstraintInputError(
            "Hard constraint requires input "
            f"'{input_name}', but the input is absent from "
            "the MatchingInputSnapshot."
        )

    if resolved_input.state != InputState.AVAILABLE:
        raise ConstraintInputError(
            "Hard constraint requires AVAILABLE input "
            f"'{input_name}', but state is "
            f"'{resolved_input.state.value}'."
        )

    return resolved_input.value


# ============================================================
# HARD-CONSTRAINT ENGINE
# ============================================================

class HardConstraintEngine:
    """
    Executes S06 using the active MatchingConfiguration.

    If no hard constraints are configured, the relationship
    passes S06 and proceeds normally.
    """

    def __init__(
        self,
        calculator_registry: (
            HardConstraintCalculatorRegistry | None
        ) = None,
    ) -> None:

        self.calculator_registry = (
            calculator_registry
            if calculator_registry is not None
            else DEFAULT_HARD_CONSTRAINT_CALCULATORS
        )

    # --------------------------------------------------------
    # EVALUATE
    # --------------------------------------------------------

    def evaluate(
        self,
        snapshot: MatchingInputSnapshot,
        configuration: MatchingConfiguration,
    ) -> HardConstraintEvaluation:
        """
        Execute all enabled hard constraints for the active
        directional configuration.

        Returns:
            HardConstraintEvaluation

        The engine does not silently convert missing inputs into
        constraint failures. Missing input state belongs to S05.
        """

        enabled_rules = tuple(
            rule
            for rule in configuration.hard_constraints
            if rule.enabled
        )

        # No configured hard constraints means S06 passes.
        if not enabled_rules:
            return HardConstraintEvaluation(
                final_outcome=HardConstraintOutcome.PASSED,
                checks=(),
            )

        checks: list[ConstraintCheckResult] = []

        for rule in enabled_rules:

            self._validate_required_inputs(
                snapshot=snapshot,
                rule=rule,
            )

            calculator = (
                self.calculator_registry.get(
                    rule.calculator
                )
            )

            decision = calculator(
                snapshot,
                rule,
            )

            if decision.passed:

                outcome = HardConstraintOutcome.PASSED

            else:

                outcome = rule.failure_outcome

            checks.append(
                ConstraintCheckResult(
                    constraint_id=rule.constraint_id,
                    calculator=rule.calculator,
                    passed=decision.passed,
                    outcome=outcome,
                    reason_code=decision.reason_code,
                    message=decision.message,
                    metadata=decision.metadata,
                )
            )

        final_outcome = self._resolve_final_outcome(
            checks
        )

        return HardConstraintEvaluation(
            final_outcome=final_outcome,
            checks=tuple(checks),
        )

    # --------------------------------------------------------
    # REQUIRED INPUT VALIDATION
    # --------------------------------------------------------

    @staticmethod
    def _validate_required_inputs(
        snapshot: MatchingInputSnapshot,
        rule: HardConstraintRule,
    ) -> None:
        """
        Confirm that every source input explicitly required by
        the hard constraint is AVAILABLE.

        This is a defensive check.

        Proper S05 execution should already have resolved these
        states before S06.
        """

        for input_name in rule.required_inputs:

            require_available_input(
                snapshot=snapshot,
                input_name=input_name,
            )

    # --------------------------------------------------------
    # FINAL OUTCOME
    # --------------------------------------------------------

    @staticmethod
    def _resolve_final_outcome(
        checks: Iterable[ConstraintCheckResult],
    ) -> HardConstraintOutcome:
        """
        Resolve multiple hard-constraint results.

        Execution-control precedence:

            FAILED_NO_SCORE
                >
            FAILED_SCORE_ZERO
                >
            PASSED

        A no-valid-score failure is therefore not weakened by
        another constraint whose configured failure behavior is
        merely score zero.
        """

        outcomes = {
            check.outcome
            for check in checks
        }

        if (
            HardConstraintOutcome.FAILED_NO_SCORE
            in outcomes
        ):
            return (
                HardConstraintOutcome
                .FAILED_NO_SCORE
            )

        if (
            HardConstraintOutcome.FAILED_SCORE_ZERO
            in outcomes
        ):
            return (
                HardConstraintOutcome
                .FAILED_SCORE_ZERO
            )

        return HardConstraintOutcome.PASSED


# ============================================================
# DEFAULT CALCULATOR REGISTRY
# ============================================================

DEFAULT_HARD_CONSTRAINT_CALCULATORS = (
    HardConstraintCalculatorRegistry()
)


# ============================================================
# DEFAULT HARD-CONSTRAINT ENGINE
# ============================================================

DEFAULT_HARD_CONSTRAINT_ENGINE = HardConstraintEngine(
    calculator_registry=DEFAULT_HARD_CONSTRAINT_CALCULATORS
)