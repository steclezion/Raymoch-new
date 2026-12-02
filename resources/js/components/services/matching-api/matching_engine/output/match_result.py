"""
Raymoch Investment Matching Engine
===================================

Implementation Block: OUT-002
Module: matching_engine.output.match_result

Purpose:
    Constructs the final structured and traceable output package
    returned by the Matching Engine after directional scoring,
    confidence, reciprocity, Mutual Fit, and S14 qualification
    have completed.

Architecture Mapping:
    S15 - Match Result and Traceability

Conceptual Flow:
    Directional Match Score
            +
    Match Confidence
            +
    Reverse Direction, where applicable
            +
    Mutual Fit, where applicable
            +
    S14 Qualification
            +
    Principal Match Reasons
            |
            v
    Final MatchResult
            |
            v
    Downstream Platform Systems

Responsibilities:
    - assemble the completed directional result;
    - attach Match Band and treatment qualification;
    - attach Match Confidence where available;
    - attach independently calculated reverse-direction results
      where applicable;
    - attach Mutual Fit and Mutual Fit qualification where
      applicable;
    - attach principal Match Reasons;
    - preserve configuration and snapshot traceability;
    - expose an API-friendly dictionary representation.

Architectural Boundary:
    This module does NOT:
        - retrieve source data;
        - calculate relational features;
        - calculate Compatibility;
        - calculate CTI or ATS;
        - calculate Adaptive Evidence;
        - calculate Match Scores;
        - calculate Match Confidence;
        - calculate reverse scores;
        - calculate Mutual Fit;
        - determine investment eligibility;
        - perform ranking or routing;
        - send recommendations or notifications;
        - create introductions;
        - persist results to a database.

Important:
    This module assembles already-completed Matching Engine
    outputs.

    It does not recalculate or reinterpret them.

    Downstream systems may consume MatchResult, but they do not
    rewrite the underlying Match Score.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping
from uuid import uuid4

from matching_engine.confidence import (
    MatchConfidenceResult,
)

from matching_engine.reciprocity import (
    MutualFitResult,
)

from matching_engine.scoring import (
    DirectionalScoreResult,
)

from .qualification import (
    BandAssignment,
    DirectionalQualificationResult,
    MutualQualificationResult,
)


# ============================================================
# EXCEPTIONS
# ============================================================

class MatchResultError(RuntimeError):
    """
    Base exception for S15 MatchResult construction.
    """


class MatchResultInputError(
    MatchResultError
):
    """
    Raised when supplied outputs do not belong to the same
    matching calculation.
    """


class MatchResultTraceabilityError(
    MatchResultError
):
    """
    Raised when required calculation identity or traceability
    information is inconsistent.
    """


# ============================================================
# MATCH REASON
# ============================================================

@dataclass(frozen=True, slots=True)
class MatchReason:
    """
    One principal explanatory reason supporting or limiting a
    Match Result.

    Match Reasons communicate the principal factors behind the
    result without exposing proprietary weighting or calibration
    information.

    `source_stage` may identify the responsible engine stage,
    for example:

        S07
        S08-C
        S08-T
        S08-D
        S09
        S14

    Exact automated reason-generation policy remains separate
    from this output structure.
    """

    reason_code: str

    label: str

    description: str

    source_stage: str | None = None

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:

        if not self.reason_code:
            raise MatchResultInputError(
                "MatchReason reason_code cannot be empty."
            )

        if not self.label:
            raise MatchResultInputError(
                "MatchReason label cannot be empty."
            )

        if not self.description:
            raise MatchResultInputError(
                "MatchReason description cannot be empty."
            )


# ============================================================
# FINAL MATCH RESULT
# ============================================================

@dataclass(frozen=True, slots=True)
class MatchResult:
    """
    Final S15 Matching Engine output.

    This object represents the completed calculation state
    supplied to downstream platform functions.
    """

    # --------------------------------------------------------
    # RESULT IDENTITY
    # --------------------------------------------------------

    result_id: str

    evaluator_id: str

    candidate_id: str

    evaluator_role: str

    candidate_role: str

    matching_goal: str

    matching_job: str

    execution_path: str

    # --------------------------------------------------------
    # DIRECTIONAL RESULT
    # --------------------------------------------------------

    directional_score: float

    match_band: BandAssignment

    match_confidence: float | None

    directional_treatment_qualified: bool

    # --------------------------------------------------------
    # REVERSE DIRECTION
    # --------------------------------------------------------

    reverse_directional_score: float | None = None

    reverse_match_confidence: float | None = None

    reverse_matching_job: str | None = None

    reverse_execution_path: str | None = None

    # --------------------------------------------------------
    # MUTUAL FIT
    # --------------------------------------------------------

    mutual_fit: float | None = None

    mutual_fit_confidence: float | None = None

    mutual_raw_band: BandAssignment | None = None

    mutual_qualified_band: BandAssignment | None = None

    mutual_treatment_qualified: bool | None = None

    # --------------------------------------------------------
    # EXPLANATION
    # --------------------------------------------------------

    reasons: tuple[
        MatchReason,
        ...
    ] = ()

    # --------------------------------------------------------
    # CONFIGURATION TRACEABILITY
    # --------------------------------------------------------

    configuration_id: str = ""

    configuration_version: str = ""

    reverse_configuration_id: str | None = None

    reverse_configuration_version: str | None = None

    # --------------------------------------------------------
    # INPUT TRACEABILITY
    # --------------------------------------------------------

    snapshot_id: str = ""

    reverse_snapshot_id: str | None = None

    # --------------------------------------------------------
    # TIME TRACEABILITY
    # --------------------------------------------------------

    directional_calculated_at: datetime = field(
        default_factory=lambda: datetime.now(
            timezone.utc
        )
    )

    result_created_at: datetime = field(
        default_factory=lambda: datetime.now(
            timezone.utc
        )
    )

    # --------------------------------------------------------
    # SUPPORTING METADATA
    # --------------------------------------------------------

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    # ========================================================
    # VALIDATION
    # ========================================================

    def __post_init__(self) -> None:

        if not self.result_id:
            raise MatchResultInputError(
                "MatchResult result_id cannot be empty."
            )

        if not self.evaluator_id:
            raise MatchResultInputError(
                "MatchResult evaluator_id cannot be empty."
            )

        if not self.candidate_id:
            raise MatchResultInputError(
                "MatchResult candidate_id cannot be empty."
            )

        if not 0.0 <= self.directional_score <= 100.0:
            raise MatchResultInputError(
                "Directional Match Score must lie within "
                "[0, 100]."
            )

        if (
            self.match_confidence is not None
            and not 0.0 <= self.match_confidence <= 1.0
        ):
            raise MatchResultInputError(
                "Match Confidence must lie within [0, 1]."
            )

        if (
            self.reverse_directional_score is not None
            and not 0.0
            <= self.reverse_directional_score
            <= 100.0
        ):
            raise MatchResultInputError(
                "Reverse directional Match Score must lie "
                "within [0, 100]."
            )

        if (
            self.reverse_match_confidence is not None
            and not 0.0
            <= self.reverse_match_confidence
            <= 1.0
        ):
            raise MatchResultInputError(
                "Reverse Match Confidence must lie "
                "within [0, 1]."
            )

        if (
            self.mutual_fit is not None
            and not 0.0 <= self.mutual_fit <= 100.0
        ):
            raise MatchResultInputError(
                "Mutual Fit must lie within [0, 100]."
            )

        if (
            self.mutual_fit_confidence is not None
            and not 0.0
            <= self.mutual_fit_confidence
            <= 1.0
        ):
            raise MatchResultInputError(
                "Mutual Fit Confidence must lie within [0, 1]."
            )

    # ========================================================
    # API-FRIENDLY REPRESENTATION
    # ========================================================

    def to_dict(
        self,
    ) -> dict[str, Any]:
        """
        Return an API-friendly representation suitable for
        eventual FastAPI serialization and React consumption.

        This method performs representation only.

        It does not alter any Matching Engine values.
        """

        return {
            "result_id": self.result_id,

            "evaluator": {
                "entity_id": self.evaluator_id,
                "role": self.evaluator_role,
            },

            "candidate": {
                "entity_id": self.candidate_id,
                "role": self.candidate_role,
            },

            "matching_goal": (
                self.matching_goal
            ),

            "matching_job": (
                self.matching_job
            ),

            "execution_path": (
                self.execution_path
            ),

            "directional": {
                "score": (
                    self.directional_score
                ),

                "band": {
                    "band_id": (
                        self.match_band.band_id
                    ),

                    "label": (
                        self.match_band.label
                    ),

                    "lower_bound": (
                        self.match_band.lower_bound
                    ),

                    "upper_bound": (
                        self.match_band.upper_bound
                    ),
                },

                "confidence": (
                    self.match_confidence
                ),

                "treatment_qualified": (
                    self.directional_treatment_qualified
                ),
            },

            "reverse_direction": (
                None
                if self.reverse_directional_score is None
                else {
                    "score": (
                        self.reverse_directional_score
                    ),

                    "confidence": (
                        self.reverse_match_confidence
                    ),

                    "matching_job": (
                        self.reverse_matching_job
                    ),

                    "execution_path": (
                        self.reverse_execution_path
                    ),

                    "configuration_id": (
                        self.reverse_configuration_id
                    ),

                    "configuration_version": (
                        self.reverse_configuration_version
                    ),

                    "snapshot_id": (
                        self.reverse_snapshot_id
                    ),
                }
            ),

            "mutual_fit": (
                None
                if self.mutual_fit is None
                else {
                    "score": (
                        self.mutual_fit
                    ),

                    "confidence": (
                        self.mutual_fit_confidence
                    ),

                    "raw_band": (
                        None
                        if self.mutual_raw_band is None
                        else {
                            "band_id": (
                                self.mutual_raw_band.band_id
                            ),

                            "label": (
                                self.mutual_raw_band.label
                            ),
                        }
                    ),

                    "qualified_band": (
                        None
                        if self.mutual_qualified_band is None
                        else {
                            "band_id": (
                                self
                                .mutual_qualified_band
                                .band_id
                            ),

                            "label": (
                                self
                                .mutual_qualified_band
                                .label
                            ),
                        }
                    ),

                    "treatment_qualified": (
                        self.mutual_treatment_qualified
                    ),
                }
            ),

            "reasons": [
                {
                    "reason_code": (
                        reason.reason_code
                    ),

                    "label": (
                        reason.label
                    ),

                    "description": (
                        reason.description
                    ),

                    "source_stage": (
                        reason.source_stage
                    ),

                    "metadata": dict(
                        reason.metadata
                    ),
                }

                for reason in self.reasons
            ],

            "traceability": {
                "configuration_id": (
                    self.configuration_id
                ),

                "configuration_version": (
                    self.configuration_version
                ),

                "snapshot_id": (
                    self.snapshot_id
                ),

                "directional_calculated_at": (
                    self
                    .directional_calculated_at
                    .isoformat()
                ),

                "result_created_at": (
                    self
                    .result_created_at
                    .isoformat()
                ),
            },

            "metadata": dict(
                self.metadata
            ),
        }


# ============================================================
# MATCH RESULT BUILDER
# ============================================================

class MatchResultBuilder:
    """
    Constructs the final S15 MatchResult from already-completed
    Matching Engine stage outputs.

    The builder validates identity relationships between stages
    before assembling the output.
    """

    def build(
        self,
        *,
        directional_score: DirectionalScoreResult,
        directional_qualification: (
            DirectionalQualificationResult
        ),
        evaluator_role: str,
        candidate_role: str,
        confidence: MatchConfidenceResult | None = None,
        reverse_score: DirectionalScoreResult | None = None,
        reverse_confidence: MatchConfidenceResult | None = None,
        mutual_fit: MutualFitResult | None = None,
        mutual_qualification: (
            MutualQualificationResult | None
        ) = None,
        reasons: Iterable[MatchReason] = (),
        metadata: Mapping[str, Any] | None = None,
    ) -> MatchResult:
        """
        Assemble the completed Matching Engine output package.
        """

        # ====================================================
        # FORWARD DIRECTION
        # ====================================================

        self._validate_directional_qualification(
            directional_score=directional_score,
            qualification=(
                directional_qualification
            ),
        )

        self._validate_directional_confidence(
            directional_score=directional_score,
            confidence=confidence,
        )

        # ====================================================
        # REVERSE DIRECTION
        # ====================================================

        self._validate_reverse_state(
            directional_score=directional_score,
            reverse_score=reverse_score,
            reverse_confidence=reverse_confidence,
        )

        # ====================================================
        # MUTUAL FIT
        # ====================================================

        self._validate_mutual_state(
            directional_score=directional_score,
            reverse_score=reverse_score,
            mutual_fit=mutual_fit,
            mutual_qualification=(
                mutual_qualification
            ),
        )

        # ====================================================
        # FINAL RESULT
        # ====================================================

        return MatchResult(
            result_id=str(
                uuid4()
            ),

            evaluator_id=(
                directional_score.evaluator_id
            ),

            candidate_id=(
                directional_score.candidate_id
            ),

            evaluator_role=(
                evaluator_role
            ),

            candidate_role=(
                candidate_role
            ),

            matching_goal=(
                directional_score.matching_goal
            ),

            matching_job=(
                directional_score.job
            ),

            execution_path=(
                directional_score.path
            ),

            directional_score=(
                directional_score.value
            ),

            match_band=(
                directional_qualification.band
            ),

            match_confidence=(
                None
                if confidence is None
                else confidence.value
            ),

            directional_treatment_qualified=(
                directional_qualification
                .treatment_qualified
            ),

            reverse_directional_score=(
                None
                if reverse_score is None
                else reverse_score.value
            ),

            reverse_match_confidence=(
                None
                if reverse_confidence is None
                else reverse_confidence.value
            ),

            reverse_matching_job=(
                None
                if reverse_score is None
                else reverse_score.job
            ),

            reverse_execution_path=(
                None
                if reverse_score is None
                else reverse_score.path
            ),

            mutual_fit=(
                None
                if mutual_fit is None
                else mutual_fit.value
            ),

            mutual_fit_confidence=(
                None
                if mutual_fit is None
                else mutual_fit.mutual_confidence
            ),

            mutual_raw_band=(
                None
                if mutual_qualification is None
                else mutual_qualification.raw_band
            ),

            mutual_qualified_band=(
                None
                if mutual_qualification is None
                else mutual_qualification.qualified_band
            ),

            mutual_treatment_qualified=(
                None
                if mutual_qualification is None
                else (
                    mutual_qualification
                    .treatment_qualified
                )
            ),

            reasons=tuple(
                reasons
            ),

            configuration_id=(
                directional_score.configuration_id
            ),

            configuration_version=(
                directional_score
                .configuration_version
            ),

            reverse_configuration_id=(
                None
                if reverse_score is None
                else reverse_score.configuration_id
            ),

            reverse_configuration_version=(
                None
                if reverse_score is None
                else (
                    reverse_score
                    .configuration_version
                )
            ),

            snapshot_id=(
                directional_score.snapshot_id
            ),

            reverse_snapshot_id=(
                None
                if reverse_score is None
                else reverse_score.snapshot_id
            ),

            directional_calculated_at=(
                directional_score.calculated_at
            ),

            result_created_at=(
                datetime.now(
                    timezone.utc
                )
            ),

            metadata=(
                metadata
                if metadata is not None
                else {}
            ),
        )

    # ========================================================
    # DIRECTIONAL QUALIFICATION VALIDATION
    # ========================================================

    @staticmethod
    def _validate_directional_qualification(
        *,
        directional_score: DirectionalScoreResult,
        qualification: DirectionalQualificationResult,
    ) -> None:
        """
        Ensure S14 qualification belongs to the same S09 score.
        """

        if (
            qualification.snapshot_id
            != directional_score.snapshot_id
        ):
            raise MatchResultTraceabilityError(
                "Directional qualification snapshot mismatch."
            )

        if (
            qualification.configuration_id
            != directional_score.configuration_id
        ):
            raise MatchResultTraceabilityError(
                "Directional qualification configuration "
                "ID mismatch."
            )

        if (
            qualification.configuration_version
            != directional_score.configuration_version
        ):
            raise MatchResultTraceabilityError(
                "Directional qualification configuration "
                "version mismatch."
            )

        if (
            qualification.score
            != directional_score.value
        ):
            raise MatchResultInputError(
                "Directional qualification score does not match "
                "the directional Match Score."
            )

    # ========================================================
    # DIRECTIONAL CONFIDENCE VALIDATION
    # ========================================================

    @staticmethod
    def _validate_directional_confidence(
        *,
        directional_score: DirectionalScoreResult,
        confidence: MatchConfidenceResult | None,
    ) -> None:
        """
        Ensure Q belongs to the same directional score.
        """

        if confidence is None:
            return

        if (
            confidence.score_snapshot_id
            != directional_score.snapshot_id
        ):
            raise MatchResultTraceabilityError(
                "Directional Match Confidence snapshot mismatch."
            )

        if (
            confidence.configuration_id
            != directional_score.configuration_id
        ):
            raise MatchResultTraceabilityError(
                "Directional Match Confidence configuration "
                "ID mismatch."
            )

        if (
            confidence.configuration_version
            != directional_score.configuration_version
        ):
            raise MatchResultTraceabilityError(
                "Directional Match Confidence version mismatch."
            )

    # ========================================================
    # REVERSE STATE VALIDATION
    # ========================================================

    @staticmethod
    def _validate_reverse_state(
        *,
        directional_score: DirectionalScoreResult,
        reverse_score: DirectionalScoreResult | None,
        reverse_confidence: MatchConfidenceResult | None,
    ) -> None:
        """
        Validate optional independently calculated reverse state.
        """

        if reverse_score is None:

            if reverse_confidence is not None:
                raise MatchResultInputError(
                    "Reverse Match Confidence was supplied "
                    "without a reverse directional score."
                )

            return

        # Forward A -> B
        # Reverse B -> A

        if (
            directional_score.evaluator_id
            != reverse_score.candidate_id
        ):
            raise MatchResultTraceabilityError(
                "Reverse candidate does not match the forward "
                "evaluator."
            )

        if (
            directional_score.candidate_id
            != reverse_score.evaluator_id
        ):
            raise MatchResultTraceabilityError(
                "Reverse evaluator does not match the forward "
                "candidate."
            )

        if reverse_confidence is not None:

            if (
                reverse_confidence.score_snapshot_id
                != reverse_score.snapshot_id
            ):
                raise MatchResultTraceabilityError(
                    "Reverse Match Confidence snapshot mismatch."
                )

            if (
                reverse_confidence.configuration_id
                != reverse_score.configuration_id
            ):
                raise MatchResultTraceabilityError(
                    "Reverse Match Confidence configuration "
                    "ID mismatch."
                )

            if (
                reverse_confidence.configuration_version
                != reverse_score.configuration_version
            ):
                raise MatchResultTraceabilityError(
                    "Reverse Match Confidence version mismatch."
                )

    # ========================================================
    # MUTUAL STATE VALIDATION
    # ========================================================

    @staticmethod
    def _validate_mutual_state(
        *,
        directional_score: DirectionalScoreResult,
        reverse_score: DirectionalScoreResult | None,
        mutual_fit: MutualFitResult | None,
        mutual_qualification: (
            MutualQualificationResult | None
        ),
    ) -> None:
        """
        Validate optional reciprocal Mutual Fit state.
        """

        if mutual_fit is None:

            if mutual_qualification is not None:
                raise MatchResultInputError(
                    "Mutual qualification was supplied without "
                    "a Mutual Fit result."
                )

            return

        if reverse_score is None:
            raise MatchResultInputError(
                "Mutual Fit cannot exist without an independently "
                "calculated reverse directional score."
            )

        if (
            mutual_fit.forward_configuration_id
            != directional_score.configuration_id
        ):
            raise MatchResultTraceabilityError(
                "Mutual Fit forward configuration mismatch."
            )

        if (
            mutual_fit.reverse_configuration_id
            != reverse_score.configuration_id
        ):
            raise MatchResultTraceabilityError(
                "Mutual Fit reverse configuration mismatch."
            )

        if (
            mutual_fit.forward_score
            != directional_score.value
        ):
            raise MatchResultInputError(
                "Mutual Fit forward score does not match the "
                "directional Match Score."
            )

        if (
            mutual_fit.reverse_score
            != reverse_score.value
        ):
            raise MatchResultInputError(
                "Mutual Fit reverse score does not match the "
                "reverse directional Match Score."
            )

        if mutual_qualification is not None:

            if (
                mutual_qualification.mutual_score
                != mutual_fit.value
            ):
                raise MatchResultInputError(
                    "Mutual qualification score does not match "
                    "the Mutual Fit result."
                )

            if (
                mutual_qualification
                .forward_configuration_id
                != mutual_fit.forward_configuration_id
            ):
                raise MatchResultTraceabilityError(
                    "Mutual qualification forward configuration "
                    "mismatch."
                )

            if (
                mutual_qualification
                .reverse_configuration_id
                != mutual_fit.reverse_configuration_id
            ):
                raise MatchResultTraceabilityError(
                    "Mutual qualification reverse configuration "
                    "mismatch."
                )


# ============================================================
# DEFAULT MATCH RESULT BUILDER
# ============================================================

DEFAULT_MATCH_RESULT_BUILDER = (
    MatchResultBuilder()
)


# ============================================================
# UNRESOLVED MODEL / EXPLANATION QUESTIONS
# ============================================================

# TODO-MODEL?:
# Freeze automated Match Reason selection rules.
#
# Match Reasons should identify principal factors supporting or
# limiting the result without exposing proprietary calibration
# values or internal weighting details.


# TODO-MODEL?:
# Determine the maximum number of Match Reasons exposed to:
#
#     internal systems
#     Business users
#     Investors
#     Founder / Entrepreneur users
#     public or non-authenticated interfaces


# TODO-MODEL?:
# Determine whether reason explanations should vary by:
#
#     execution path
#     active economic role
#     account privilege
#     interface context


# TODO-CODE:
# Database persistence belongs outside this output module.
#
# Future persistence may store:
#
#     result_id
#     configuration version
#     snapshot reference
#     directional result
#     confidence
#     reverse result
#     Mutual Fit
#     qualification
#     explanation metadata


# TODO-CODE:
# FastAPI response schemas may later wrap MatchResult.to_dict()
# or map MatchResult into dedicated API-layer Pydantic models.
#
# React must consume the API representation rather than import
# Python model logic directly.