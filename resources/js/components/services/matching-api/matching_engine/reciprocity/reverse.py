"""
Raymoch Investment Matching Engine
===================================

Implementation Block: RECIP-001
Module: matching_engine.reciprocity.reverse

Purpose:
    Controls reverse-direction applicability and identifies the
    independently configured reverse Matching Job.

Architecture Mapping:
    S11 - Meaningful Reverse Direction?
    S12 - Reverse Direction Preparation

Applicable Reciprocal Relationships:
    Path A    <-> Path C-I
    Path B    <-> Path C-IP
    Path E    <-> Path F

Directional-Only Relationships:
    Path D1
    Path D2

Architectural Principle:
    Reverse Direction != Mathematical Inversion

    A reverse directional Match Score is never derived by
    manipulating the forward score.

    Instead:

        Forward Direction
            ->
        Independent Reverse Matching Job
            ->
        Independent Reverse Inputs
            ->
        Independent Reverse Configuration
            ->
        Independent Reverse Score

Responsibilities:
    - determine whether reciprocal evaluation is meaningful;
    - validate reciprocity declarations across the resolved
      Matching Job and MatchingConfiguration;
    - identify the required reverse Job;
    - identify the required reverse execution Path;
    - prepare traceable information for independent reverse
      calculation.

Architectural Boundary:
    This module does NOT:
        - swap source values automatically;
        - manufacture a reverse MatchingInputSnapshot;
        - calculate reverse Compatibility;
        - reuse forward Adaptive Evidence;
        - reuse forward Match Confidence;
        - calculate a reverse Match Score;
        - calculate Mutual Fit.

Important:
    M(A -> B) != M(B -> A)

    is a valid and expected result.
"""

from __future__ import annotations

from dataclasses import dataclass

from matching_engine.config import (
    MatchingConfiguration,
)

from matching_engine.domain import (
    ExecutionPath,
    MatchingJob,
    ReciprocityMode,
    ResolvedMatchingJob,
)


# ============================================================
# EXCEPTIONS
# ============================================================

class ReciprocityError(RuntimeError):
    """
    Base exception for reciprocity control.
    """


class ReciprocityConfigurationError(
    ReciprocityError
):
    """
    Raised when Job Resolution and MatchingConfiguration contain
    inconsistent reciprocity declarations.
    """


class ReverseDirectionNotApplicableError(
    ReciprocityError
):
    """
    Raised when reverse evaluation is requested for a
    directional-only relationship.
    """


# ============================================================
# REVERSE DIRECTION PLAN
# ============================================================

@dataclass(frozen=True, slots=True)
class ReverseDirectionPlan:
    """
    S11 / S12 structural result.

    This object describes whether a meaningful independent
    reverse calculation exists.

    It does not contain a reverse Match Score.
    """

    applicable: bool

    forward_job: MatchingJob

    forward_path: ExecutionPath

    reverse_job: MatchingJob | None

    reverse_path: ExecutionPath | None

    reciprocity_mode: ReciprocityMode

    reason: str

    @property
    def requires_reverse_calculation(
        self,
    ) -> bool:
        """
        True when the reverse direction must be independently
        evaluated.
        """

        return self.applicable

    @property
    def directional_only(
        self,
    ) -> bool:
        """
        True when no meaningful reverse direction exists.
        """

        return not self.applicable


# ============================================================
# REVERSE DIRECTION CONTROLLER
# ============================================================

class ReverseDirectionController:
    """
    Implements the S11 reciprocity decision.

    The controller determines structure only.

    It does not calculate the reverse score itself.
    """

    # --------------------------------------------------------
    # PLAN
    # --------------------------------------------------------

    def plan(
        self,
        *,
        resolved_job: ResolvedMatchingJob,
        configuration: MatchingConfiguration,
    ) -> ReverseDirectionPlan:
        """
        Determine whether the active relationship has a
        meaningful reverse direction.

        The resolved Job and active configuration must agree
        before any reverse calculation is permitted.
        """

        self._validate_forward_identity(
            resolved_job=resolved_job,
            configuration=configuration,
        )

        self._validate_reciprocity_identity(
            resolved_job=resolved_job,
            configuration=configuration,
        )

        # ====================================================
        # DIRECTIONAL ONLY
        # ====================================================

        if (
            resolved_job.reciprocity_mode
            == ReciprocityMode.DIRECTIONAL_ONLY
        ):

            return ReverseDirectionPlan(
                applicable=False,

                forward_job=(
                    resolved_job.job
                ),

                forward_path=(
                    resolved_job.path
                ),

                reverse_job=None,

                reverse_path=None,

                reciprocity_mode=(
                    ReciprocityMode.DIRECTIONAL_ONLY
                ),

                reason=(
                    "The active matching relationship does not "
                    "have a substantively meaningful reverse "
                    "direction."
                ),
            )

        # ====================================================
        # RECIPROCAL
        # ====================================================

        if (
            resolved_job.reciprocity_mode
            == ReciprocityMode.RECIPROCAL
        ):

            if resolved_job.reverse_job is None:
                raise ReciprocityConfigurationError(
                    "Reciprocal ResolvedMatchingJob does not "
                    "define reverse_job."
                )

            if resolved_job.reverse_path is None:
                raise ReciprocityConfigurationError(
                    "Reciprocal ResolvedMatchingJob does not "
                    "define reverse_path."
                )

            return ReverseDirectionPlan(
                applicable=True,

                forward_job=(
                    resolved_job.job
                ),

                forward_path=(
                    resolved_job.path
                ),

                reverse_job=(
                    resolved_job.reverse_job
                ),

                reverse_path=(
                    resolved_job.reverse_path
                ),

                reciprocity_mode=(
                    ReciprocityMode.RECIPROCAL
                ),

                reason=(
                    "The active relationship supports an "
                    "independently meaningful reverse-direction "
                    "evaluation."
                ),
            )

        # ====================================================
        # UNKNOWN MODE
        # ====================================================

        raise ReciprocityConfigurationError(
            "Unsupported reciprocity mode: "
            f"{resolved_job.reciprocity_mode!r}"
        )

    # --------------------------------------------------------
    # REQUIRE REVERSE
    # --------------------------------------------------------

    def require_reverse(
        self,
        *,
        resolved_job: ResolvedMatchingJob,
        configuration: MatchingConfiguration,
    ) -> ReverseDirectionPlan:
        """
        Return a valid reciprocal plan or raise when the
        relationship is directional only.

        Useful for orchestration stages that specifically need
        to initiate S12.
        """

        plan = self.plan(
            resolved_job=resolved_job,
            configuration=configuration,
        )

        if not plan.applicable:
            raise ReverseDirectionNotApplicableError(
                "Reverse-direction calculation is not applicable "
                f"for Path {resolved_job.path.value}."
            )

        return plan

    # ========================================================
    # FORWARD IDENTITY VALIDATION
    # ========================================================

    @staticmethod
    def _validate_forward_identity(
        *,
        resolved_job: ResolvedMatchingJob,
        configuration: MatchingConfiguration,
    ) -> None:
        """
        Ensure the reciprocity configuration belongs to the
        same forward Job and Path.
        """

        if configuration.job != resolved_job.job:
            raise ReciprocityConfigurationError(
                "MatchingConfiguration Job does not match the "
                "resolved forward Matching Job."
            )

        if configuration.path != resolved_job.path:
            raise ReciprocityConfigurationError(
                "MatchingConfiguration Path does not match the "
                "resolved forward execution Path."
            )

    # ========================================================
    # RECIPROCITY DECLARATION VALIDATION
    # ========================================================

    @staticmethod
    def _validate_reciprocity_identity(
        *,
        resolved_job: ResolvedMatchingJob,
        configuration: MatchingConfiguration,
    ) -> None:
        """
        Confirm that DOM-003 and CFG-002 agree about reciprocity.

        This prevents the Job Resolver from saying:

            reciprocal

        while the versioned configuration says:

            directional only

        or vice versa.
        """

        config_rule = (
            configuration.reciprocity
        )

        if (
            config_rule.mode
            != resolved_job.reciprocity_mode
        ):
            raise ReciprocityConfigurationError(
                "Reciprocity mode mismatch between the resolved "
                "Matching Job and MatchingConfiguration."
            )

        # ====================================================
        # RECIPROCAL VALIDATION
        # ====================================================

        if (
            resolved_job.reciprocity_mode
            == ReciprocityMode.RECIPROCAL
        ):

            if (
                config_rule.reverse_job
                != resolved_job.reverse_job
            ):
                raise ReciprocityConfigurationError(
                    "Reverse Matching Job mismatch between "
                    "Job Resolution and configuration."
                )

            if (
                config_rule.reverse_path
                != resolved_job.reverse_path
            ):
                raise ReciprocityConfigurationError(
                    "Reverse execution Path mismatch between "
                    "Job Resolution and configuration."
                )

        # ====================================================
        # DIRECTIONAL-ONLY VALIDATION
        # ====================================================

        if (
            resolved_job.reciprocity_mode
            == ReciprocityMode.DIRECTIONAL_ONLY
        ):

            if resolved_job.reverse_job is not None:
                raise ReciprocityConfigurationError(
                    "Directional-only ResolvedMatchingJob must "
                    "not define reverse_job."
                )

            if resolved_job.reverse_path is not None:
                raise ReciprocityConfigurationError(
                    "Directional-only ResolvedMatchingJob must "
                    "not define reverse_path."
                )


# ============================================================
# DEFAULT REVERSE DIRECTION CONTROLLER
# ============================================================

DEFAULT_REVERSE_DIRECTION_CONTROLLER = (
    ReverseDirectionController()
)


# ============================================================
# UNRESOLVED IMPLEMENTATION QUESTIONS
# ============================================================

# TODO-CODE:
# The future engine orchestrator must construct or request a
# NEW reverse-direction MatchingInputSnapshot.
#
# It must not simply reuse the forward snapshot because:
#
#     evaluator and candidate roles reverse;
#     requirements may differ;
#     Compatibility differs;
#     Adaptive Evidence differs;
#     context may differ;
#     required source inputs may differ.


# TODO-MODEL?:
# Determine whether reciprocal calculations must always use the
# same configuration-version family before Mutual Fit is allowed.
#
# The documentation requires compatible versioning and warns
# against silently combining incompatible directional model
# versions.


# TODO-MODEL?:
# Freeze reverse-direction goal resolution where:
#
#     G_forward != G_reverse
#
# The reverse Matching Job may represent a different economic
# question and therefore need a distinct matching goal.


# TODO-CODE:
# S12 itself will eventually be executed by the top-level
# Matching Engine orchestrator using:
#
#     reverse snapshot
#         ->
#     JobResolver
#         ->
#     ConfigurationRegistry
#         ->
#     S05 / S06 / S07 / S08 / S09 / S10
#
# This module intentionally does not duplicate that pipeline.