"""
Raymoch Investment Matching Engine
===================================

Implementation Block: RECIP-002
Module: matching_engine.reciprocity.mutual

Purpose:
    Constructs Mutual Fit from two independently calculated
    reciprocal directional Match Scores.

Architecture Mapping:
    S13 - Mutual Fit

Applicable Reciprocal Relationships:
    Path A    <-> Path C-I
    Path B    <-> Path C-IP
    Path E    <-> Path F

Not Applicable:
    Path D1
    Path D2

Architectural Principle:
    Mutual Fit is downstream of independent directional scoring.

        M(A -> B)
            +
        M(B -> A)
            |
            v
        Mutual Fit

Responsibilities:
    - confirm that reciprocal evaluation is configured;
    - confirm that the two directional scores represent opposite
      sides of the same relationship;
    - confirm forward/reverse Job and Path identity;
    - reject incompatible score/configuration versions;
    - calculate the configured Mutual Fit function;
    - optionally calculate conservative Mutual Fit Confidence.

Architectural Boundary:
    This module does NOT:
        - calculate forward Compatibility;
        - calculate reverse Compatibility;
        - calculate CTI or ATS;
        - calculate Adaptive Evidence;
        - calculate directional Match Scores;
        - calculate directional Match Confidence;
        - manufacture reverse-direction scores;
        - determine ranking or recommendations.

Important:
    Mutual Fit is not an average of participant quality.

    It represents reciprocal relationship strength after both
    directional questions have been evaluated independently.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from matching_engine.confidence import (
    MatchConfidenceResult,
)

from matching_engine.config import (
    MatchingConfiguration,
    MutualFitMethod,
)

from matching_engine.domain import (
    ReciprocityMode,
)

from matching_engine.scoring import (
    DirectionalScoreResult,
)


# ============================================================
# EXCEPTIONS
# ============================================================

class MutualFitError(RuntimeError):
    """
    Base exception for Mutual Fit construction.
    """


class MutualFitConfigurationError(MutualFitError):
    """
    Raised when the active configurations do not support a
    valid reciprocal Mutual Fit calculation.
    """


class MutualFitInputError(MutualFitError):
    """
    Raised when the supplied directional scores do not form a
    valid reciprocal pair.
    """


class MutualFitVersionError(MutualFitError):
    """
    Raised when directional results originate from incompatible
    configuration versions.
    """


class MutualFitValueError(MutualFitError):
    """
    Raised when a Mutual Fit value lies outside the permitted
    [0, 100] range.
    """


# ============================================================
# MUTUAL FIT RESULT
# ============================================================

@dataclass(frozen=True, slots=True)
class MutualFitResult:
    """
    Completed S13 reciprocal Mutual Fit result.

    mutual_confidence:
        Optional conservative Mutual Fit Confidence.

        Under the current provisional rule:

            Q_mutual = min(Q_forward, Q_reverse)

        when both directional confidence values are available.
    """

    value: float

    method: MutualFitMethod

    forward_score: float

    reverse_score: float

    forward_job: str

    reverse_job: str

    forward_path: str

    reverse_path: str

    forward_configuration_id: str

    reverse_configuration_id: str

    forward_configuration_version: str

    reverse_configuration_version: str

    mutual_confidence: float | None = None

    metadata: Mapping[str, Any] | None = None

    def __post_init__(self) -> None:

        if not 0.0 <= self.value <= 100.0:
            raise MutualFitValueError(
                "Mutual Fit must lie within [0, 100]. "
                f"Received {self.value}."
            )

        if (
            self.mutual_confidence is not None
            and not 0.0 <= self.mutual_confidence <= 1.0
        ):
            raise MutualFitValueError(
                "Mutual Fit Confidence must lie within [0, 1]."
            )

    @property
    def score(self) -> float:
        """
        Human-readable alias for Mutual Fit.
        """

        return self.value


# ============================================================
# HARMONIC MUTUAL FIT
# ============================================================

def harmonic_mutual_fit(
    forward_score: float,
    reverse_score: float,
) -> float:
    """
    Calculate the provisional harmonic Mutual Fit:

                    2
        M_mutual = ----------------
                   1/M1 + 1/M2

    Both directional scores must be valid and strictly positive.
    """

    forward = float(
        forward_score
    )

    reverse = float(
        reverse_score
    )

    if not 0.0 < forward <= 100.0:
        raise MutualFitInputError(
            "Forward directional score must be positive and "
            "within (0, 100] before Mutual Fit can be calculated."
        )

    if not 0.0 < reverse <= 100.0:
        raise MutualFitInputError(
            "Reverse directional score must be positive and "
            "within (0, 100] before Mutual Fit can be calculated."
        )

    value = (
        2.0
        /
        (
            (1.0 / forward)
            +
            (1.0 / reverse)
        )
    )

    return max(
        0.0,
        min(
            100.0,
            value,
        ),
    )


# ============================================================
# MUTUAL CONFIDENCE
# ============================================================

def conservative_mutual_confidence(
    forward_confidence: float,
    reverse_confidence: float,
) -> float:
    """
    Calculate the provisional conservative reciprocal
    confidence rule:

        Q_mutual = min(Q_forward, Q_reverse)
    """

    forward = float(
        forward_confidence
    )

    reverse = float(
        reverse_confidence
    )

    if not 0.0 <= forward <= 1.0:
        raise MutualFitInputError(
            "Forward Match Confidence must lie within [0, 1]."
        )

    if not 0.0 <= reverse <= 1.0:
        raise MutualFitInputError(
            "Reverse Match Confidence must lie within [0, 1]."
        )

    return min(
        forward,
        reverse,
    )


# ============================================================
# MUTUAL FIT ENGINE
# ============================================================

class MutualFitEngine:
    """
    Executes S13 after two independent reciprocal directional
    calculations have completed.
    """

    # --------------------------------------------------------
    # CALCULATE
    # --------------------------------------------------------

    def calculate(
        self,
        *,
        forward_score: DirectionalScoreResult,
        reverse_score: DirectionalScoreResult,
        forward_configuration: MatchingConfiguration,
        reverse_configuration: MatchingConfiguration,
        forward_confidence: MatchConfidenceResult | None = None,
        reverse_confidence: MatchConfidenceResult | None = None,
    ) -> MutualFitResult:
        """
        Construct Mutual Fit from two valid reciprocal scores.

        Steps:
            1. validate score/configuration identity;
            2. validate reciprocal participant identity;
            3. validate Job / Path reciprocity;
            4. validate configuration-version compatibility;
            5. calculate configured Mutual Fit;
            6. calculate Mutual Confidence when both directional
               confidence values are supplied.
        """

        self._validate_score_configuration(
            score=forward_score,
            configuration=forward_configuration,
            label="forward",
        )

        self._validate_score_configuration(
            score=reverse_score,
            configuration=reverse_configuration,
            label="reverse",
        )

        self._validate_reciprocal_participants(
            forward_score=forward_score,
            reverse_score=reverse_score,
        )

        self._validate_reciprocal_configurations(
            forward_configuration=forward_configuration,
            reverse_configuration=reverse_configuration,
            forward_score=forward_score,
            reverse_score=reverse_score,
        )

        self._validate_version_compatibility(
            forward_score=forward_score,
            reverse_score=reverse_score,
        )

        mutual_method = (
            forward_configuration
            .reciprocity
            .mutual_fit_method
        )

        # ====================================================
        # HARMONIC MUTUAL FIT
        # ====================================================

        if (
            mutual_method
            == MutualFitMethod.HARMONIC_MEAN
        ):

            mutual_value = harmonic_mutual_fit(
                forward_score.value,
                reverse_score.value,
            )

        else:

            raise MutualFitConfigurationError(
                "Unsupported Mutual Fit method: "
                f"{mutual_method!r}"
            )

        mutual_confidence = (
            self._resolve_mutual_confidence(
                forward_confidence=forward_confidence,
                reverse_confidence=reverse_confidence,
                forward_score=forward_score,
                reverse_score=reverse_score,
            )
        )

        return MutualFitResult(
            value=mutual_value,

            method=mutual_method,

            forward_score=(
                forward_score.value
            ),

            reverse_score=(
                reverse_score.value
            ),

            forward_job=(
                forward_score.job
            ),

            reverse_job=(
                reverse_score.job
            ),

            forward_path=(
                forward_score.path
            ),

            reverse_path=(
                reverse_score.path
            ),

            forward_configuration_id=(
                forward_score.configuration_id
            ),

            reverse_configuration_id=(
                reverse_score.configuration_id
            ),

            forward_configuration_version=(
                forward_score.configuration_version
            ),

            reverse_configuration_version=(
                reverse_score.configuration_version
            ),

            mutual_confidence=(
                mutual_confidence
            ),

            metadata={
                "forward_snapshot_id": (
                    forward_score.snapshot_id
                ),
                "reverse_snapshot_id": (
                    reverse_score.snapshot_id
                ),
            },
        )

    # ========================================================
    # SCORE / CONFIGURATION IDENTITY
    # ========================================================

    @staticmethod
    def _validate_score_configuration(
        *,
        score: DirectionalScoreResult,
        configuration: MatchingConfiguration,
        label: str,
    ) -> None:
        """
        Ensure each directional score is paired with the
        configuration that actually produced it.
        """

        if (
            score.configuration_id
            != configuration.configuration_id
        ):
            raise MutualFitConfigurationError(
                f"{label} score configuration ID mismatch."
            )

        if (
            score.configuration_version
            != configuration.version
        ):
            raise MutualFitConfigurationError(
                f"{label} score configuration version mismatch."
            )

        if (
            score.job
            != configuration.job.value
        ):
            raise MutualFitConfigurationError(
                f"{label} score Matching Job mismatch."
            )

        if (
            score.path
            != configuration.path.value
        ):
            raise MutualFitConfigurationError(
                f"{label} score execution Path mismatch."
            )

    # ========================================================
    # PARTICIPANT RECIPROCITY
    # ========================================================

    @staticmethod
    def _validate_reciprocal_participants(
        *,
        forward_score: DirectionalScoreResult,
        reverse_score: DirectionalScoreResult,
    ) -> None:
        """
        Confirm that the reverse score actually represents the
        opposite direction of the same participant relationship.

        Forward:
            A -> B

        Reverse:
            B -> A
        """

        if (
            forward_score.evaluator_id
            != reverse_score.candidate_id
        ):
            raise MutualFitInputError(
                "Reverse candidate does not match the forward "
                "evaluator."
            )

        if (
            forward_score.candidate_id
            != reverse_score.evaluator_id
        ):
            raise MutualFitInputError(
                "Reverse evaluator does not match the forward "
                "candidate."
            )

    # ========================================================
    # RECIPROCAL CONFIGURATION
    # ========================================================

    @staticmethod
    def _validate_reciprocal_configurations(
        *,
        forward_configuration: MatchingConfiguration,
        reverse_configuration: MatchingConfiguration,
        forward_score: DirectionalScoreResult,
        reverse_score: DirectionalScoreResult,
    ) -> None:
        """
        Confirm that the two configuration declarations identify
        one another as reciprocal directions.
        """

        forward_rule = (
            forward_configuration.reciprocity
        )

        reverse_rule = (
            reverse_configuration.reciprocity
        )

        if (
            forward_rule.mode
            != ReciprocityMode.RECIPROCAL
        ):
            raise MutualFitConfigurationError(
                "Forward configuration is not reciprocal."
            )

        if (
            reverse_rule.mode
            != ReciprocityMode.RECIPROCAL
        ):
            raise MutualFitConfigurationError(
                "Reverse configuration is not reciprocal."
            )

        if (
            forward_rule.reverse_job
            != reverse_configuration.job
        ):
            raise MutualFitConfigurationError(
                "Forward configuration does not identify the "
                "supplied reverse Matching Job."
            )

        if (
            forward_rule.reverse_path
            != reverse_configuration.path
        ):
            raise MutualFitConfigurationError(
                "Forward configuration does not identify the "
                "supplied reverse execution Path."
            )

        if (
            reverse_rule.reverse_job
            != forward_configuration.job
        ):
            raise MutualFitConfigurationError(
                "Reverse configuration does not identify the "
                "supplied forward Matching Job."
            )

        if (
            reverse_rule.reverse_path
            != forward_configuration.path
        ):
            raise MutualFitConfigurationError(
                "Reverse configuration does not identify the "
                "supplied forward execution Path."
            )

        if (
            forward_rule.mutual_fit_method
            != reverse_rule.mutual_fit_method
        ):
            raise MutualFitConfigurationError(
                "Forward and reverse configurations disagree "
                "about the Mutual Fit method."
            )

        # Defensive identity check against score strings.
        if (
            reverse_score.job
            != forward_rule.reverse_job.value
        ):
            raise MutualFitConfigurationError(
                "Reverse score Job does not match the forward "
                "reciprocity declaration."
            )

        if (
            forward_score.job
            != reverse_rule.reverse_job.value
        ):
            raise MutualFitConfigurationError(
                "Forward score Job does not match the reverse "
                "reciprocity declaration."
            )

    # ========================================================
    # VERSION COMPATIBILITY
    # ========================================================

    @staticmethod
    def _validate_version_compatibility(
        *,
        forward_score: DirectionalScoreResult,
        reverse_score: DirectionalScoreResult,
    ) -> None:
        """
        Current conservative compatibility rule:

            forward configuration version
            ==
            reverse configuration version

        This prevents silent combination of directional scores
        produced under different model-version states.

        A richer future compatibility scheme may replace this
        exact-version rule once explicitly defined.
        """

        if (
            forward_score.configuration_version
            != reverse_score.configuration_version
        ):
            raise MutualFitVersionError(
                "Directional Match Scores use different "
                "configuration versions and cannot be silently "
                "combined into Mutual Fit."
            )

    # ========================================================
    # MUTUAL CONFIDENCE
    # ========================================================

    @staticmethod
    def _resolve_mutual_confidence(
        *,
        forward_confidence: MatchConfidenceResult | None,
        reverse_confidence: MatchConfidenceResult | None,
        forward_score: DirectionalScoreResult,
        reverse_score: DirectionalScoreResult,
    ) -> float | None:
        """
        Mutual Confidence is optional.

        Both directional confidence results are required before
        a reciprocal confidence value is created.

        One-sided confidence is not sufficient.
        """

        if (
            forward_confidence is None
            and reverse_confidence is None
        ):
            return None

        if (
            forward_confidence is None
            or reverse_confidence is None
        ):
            raise MutualFitInputError(
                "Mutual Fit Confidence requires both forward "
                "and reverse Match Confidence values."
            )

        if (
            forward_confidence.score_snapshot_id
            != forward_score.snapshot_id
        ):
            raise MutualFitInputError(
                "Forward Match Confidence does not belong to the "
                "forward directional score."
            )

        if (
            reverse_confidence.score_snapshot_id
            != reverse_score.snapshot_id
        ):
            raise MutualFitInputError(
                "Reverse Match Confidence does not belong to the "
                "reverse directional score."
            )

        return conservative_mutual_confidence(
            forward_confidence.value,
            reverse_confidence.value,
        )


# ============================================================
# DEFAULT MUTUAL FIT ENGINE
# ============================================================

DEFAULT_MUTUAL_FIT_ENGINE = MutualFitEngine()


# ============================================================
# UNRESOLVED MODEL QUESTIONS
# ============================================================

# TODO-MODEL?:
# The current version-compatibility rule requires identical
# configuration-version strings in both directions.
#
# Future calibration may require a more explicit concept such as:
#
#     mutual_fit_version_family
#
# or:
#
#     compatible_directional_versions
#
# Do not loosen this restriction until version compatibility has
# been formally defined.


# TODO-MODEL?:
# Confirm whether:
#
#     Q_mutual = min(Q_forward, Q_reverse)
#
# remains the preferred conservative confidence rule after
# calibration.


# TODO-MODEL?:
# Define any directional score floors required before a high
# Mutual Fit can qualify for high-level reciprocal treatment.
#
# A high harmonic Mutual Fit should not bypass explicitly
# configured directional floors.


# TODO-MODEL?:
# Define Mutual Fit-specific score bands if they differ from
# directional Match Score bands.