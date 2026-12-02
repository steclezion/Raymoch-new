"""
Raymoch Matching Engine
=======================

Module:
    matching_engine.integration.goal_resolution_runtime

Purpose:
    Resolve an application-level Matching action into the
    canonical directional Matching Engine goal used by inference,
    E1, E2, configuration, and scoring.

Architectural rule:

    MatchingAction != Canonical Matching Goal

This runtime currently contains only mappings that have been
explicitly established by the live Matching Engine configuration.
Unsupported combinations fail closed.
"""

from __future__ import annotations

from dataclasses import dataclass

from matching_engine.application.models import (
    ActiveRole,
    MatchingAction,
)

from matching_engine.access import (
    ActiveRole,
    MatchingAction,
)

from matching_engine.domain import (
    MatchingJob,
)


# ============================================================
# CONSTANTS
# ============================================================

GOAL_EVALUATE_BUSINESS_FOR_INVESTMENT = (
    "evaluate_business_for_investment"
)

GOAL_RESOLUTION_POLICY_VERSION = (
    "matching-goal-resolution-v1"
)

GOAL_EVALUATE_INDIVIDUAL_INVESTOR_FOR_CAPITAL = (
    "evaluate_individual_investor_for_capital"
)

GOAL_EVALUATE_PROFESSIONAL_INVESTOR_FOR_CAPITAL = (
    "evaluate_professional_investor_for_capital"
)
# ============================================================
# EXCEPTIONS
# ============================================================

class MatchingGoalResolutionError(
    RuntimeError
):
    """
    Base canonical-goal resolution error.
    """


class UnsupportedMatchingGoalError(
    MatchingGoalResolutionError
):
    """
    Raised when no approved action/role → goal mapping exists.
    """


# ============================================================
# RESULT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class MatchingGoalResolution:
    active_role: ActiveRole
    matching_action: MatchingAction
    canonical_goal_id: str
    policy_version: str


# ============================================================
# RUNTIME
# ============================================================

class MatchingGoalResolutionRuntime:
    """
    Resolve one approved application action/role combination
    into a canonical Matching Engine goal.

    This component deliberately fails closed for combinations
    that have not yet been wired.
    """

    def resolve(
        self,
        *,
        active_role: ActiveRole,
        matching_action: MatchingAction,
        matching_job: MatchingJob | None = None,
    ) -> MatchingGoalResolution:

        if not isinstance(
            active_role,
            ActiveRole,
        ):
            raise MatchingGoalResolutionError(
                "active_role must be an ActiveRole."
            )

        if not isinstance(
            matching_action,
            MatchingAction,
        ):
            raise MatchingGoalResolutionError(
                "matching_action must be a MatchingAction."
            )

        # ----------------------------------------------------
        # LIVE PATH A
        # ----------------------------------------------------

        if (
            active_role
            is ActiveRole.INDIVIDUAL_INVESTOR
            and matching_action
            is MatchingAction.FIND_BUSINESS
        ):
            return MatchingGoalResolution(
                active_role=active_role,
                matching_action=matching_action,
                canonical_goal_id=(
                    GOAL_EVALUATE_BUSINESS_FOR_INVESTMENT
                ),
                policy_version=(
                    GOAL_RESOLUTION_POLICY_VERSION
                ),
            )
        

        # ----------------------------------------------------
        # LIVE PATH B
        # ----------------------------------------------------

        if (
            active_role
            is ActiveRole.PROFESSIONAL_INSTITUTIONAL_INVESTOR
            and matching_action
            is MatchingAction.FIND_BUSINESS
        ):
            return MatchingGoalResolution(
                active_role=active_role,
                matching_action=matching_action,
                canonical_goal_id=(
                    GOAL_EVALUATE_BUSINESS_FOR_INVESTMENT
                ),
                policy_version=(
                    GOAL_RESOLUTION_POLICY_VERSION
                ),
            )
        

        

        # ----------------------------------------------------
        # LIVE PATH C-I
        # ----------------------------------------------------

        if (
            active_role is ActiveRole.BUSINESS
            and matching_action
            is MatchingAction.FIND_INVESTOR
            and matching_job
            is MatchingJob.BUSINESS_TO_INDIVIDUAL_INVESTOR
        ):
            return MatchingGoalResolution(
                active_role=active_role,
                matching_action=matching_action,
                canonical_goal_id=(
                    GOAL_EVALUATE_INDIVIDUAL_INVESTOR_FOR_CAPITAL
                ),
                policy_version=(
                    GOAL_RESOLUTION_POLICY_VERSION
                ),
            )

        # ----------------------------------------------------
        # LIVE PATH C-IP
        # ----------------------------------------------------

        if (
            active_role is ActiveRole.BUSINESS
            and matching_action
            is MatchingAction.FIND_INVESTOR
            and matching_job
            is MatchingJob.BUSINESS_TO_PROFESSIONAL_INVESTOR
        ):
            return MatchingGoalResolution(
                active_role=active_role,
                matching_action=matching_action,
                canonical_goal_id=(
                    GOAL_EVALUATE_PROFESSIONAL_INVESTOR_FOR_CAPITAL
                ),
                policy_version=(
                    GOAL_RESOLUTION_POLICY_VERSION
                ),
            )

        # ----------------------------------------------------
        # FAIL CLOSED
        # ----------------------------------------------------

        raise UnsupportedMatchingGoalError(
            "No approved canonical Matching Goal mapping exists "
            f"for active_role={active_role.value!r}, "
            f"matching_action={matching_action.value!r}."
        )


# ============================================================
# DEFAULT
# ============================================================

DEFAULT_MATCHING_GOAL_RESOLUTION_RUNTIME = (
    MatchingGoalResolutionRuntime()
)