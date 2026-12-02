"""
Raymoch Investment Matching Engine
===================================

Implementation Block: OUT-001
Module: matching_engine.output.qualification

Purpose:
    Assigns directional Match Score and Mutual Fit bands and
    evaluates configured match-related treatment qualification.

Architecture Mapping:
    S14 - Band and Match-Related Qualification

Responsibilities:
    - map a directional Match Score to its configured Match Band;
    - map Mutual Fit to its configured Mutual Fit Band;
    - correctly include score 100 in the highest band;
    - evaluate configured Match Confidence thresholds;
    - evaluate configured directional score floors;
    - evaluate Mutual Fit directional-floor guardrails;
    - downgrade reciprocal treatment where a higher Mutual Fit
      band fails its directional-floor or confidence requirement;
    - preserve qualification traceability.

Architectural Boundary:
    This module does NOT:
        - determine investment eligibility;
        - determine authentication or authorization;
        - calculate Match Scores;
        - calculate Match Confidence;
        - calculate Mutual Fit;
        - perform ranking;
        - perform routing;
        - send recommendations;
        - send notifications;
        - create introductions;
        - modify account or subscription privileges.

Important:
    Match-Related Qualification != Investment Eligibility

    S14 determines whether an already-calculated relationship
    satisfies configured matching-treatment rules.

    Downstream systems determine what action to take with that
    qualification state.
"""

from __future__ import annotations

from dataclasses import dataclass

from matching_engine.confidence import (
    MatchConfidenceResult,
)

from matching_engine.config import (
    MatchingConfiguration,
    MutualFitBand,
    ScoreBand,
)

from matching_engine.reciprocity import (
    MutualFitResult,
)

from matching_engine.scoring import (
    DirectionalScoreResult,
)


# ============================================================
# EXCEPTIONS
# ============================================================

class QualificationError(RuntimeError):
    """
    Base exception for S14 qualification.
    """


class BandConfigurationError(
    QualificationError
):
    """
    Raised when configured score bands cannot classify a score.
    """


class QualificationInputError(
    QualificationError
):
    """
    Raised when score, confidence, configuration, or reciprocal
    inputs are inconsistent.
    """


# ============================================================
# BAND ASSIGNMENT
# ============================================================

@dataclass(frozen=True, slots=True)
class BandAssignment:
    """
    One score-to-band assignment.
    """

    band_id: str

    label: str

    lower_bound: float

    upper_bound: float

    score: float


# ============================================================
# DIRECTIONAL QUALIFICATION RESULT
# ============================================================

@dataclass(frozen=True, slots=True)
class DirectionalQualificationResult:
    """
    S14 result for one directional Match Score.
    """

    score: float

    band: BandAssignment

    confidence: float | None

    minimum_confidence: float | None

    directional_floor: float | None

    confidence_requirement_met: bool

    directional_floor_met: bool

    treatment_qualified: bool

    configuration_id: str

    configuration_version: str

    snapshot_id: str


# ============================================================
# MUTUAL QUALIFICATION RESULT
# ============================================================

@dataclass(frozen=True, slots=True)
class MutualQualificationResult:
    """
    S14 result for one reciprocal Mutual Fit relationship.

    raw_band:
        Band implied by Mutual Fit alone.

    qualified_band:
        Highest treatment level for which the band permits
        qualification and the applicable score, directional-floor,
        and confidence requirements are satisfied.

        None when the relationship has a valid raw Mutual Fit band
        but does not qualify for match-related treatment.

    The qualified band may therefore be lower than the raw band.
    """

    mutual_score: float

    minimum_directional_score: float

    raw_band: BandAssignment

    qualified_band: BandAssignment | None

    mutual_confidence: float | None

    required_directional_floor: float | None

    minimum_confidence: float | None

    directional_floor_met: bool

    confidence_requirement_met: bool

    treatment_qualified: bool

    forward_configuration_id: str

    reverse_configuration_id: str


# ============================================================
# BAND MEMBERSHIP
# ============================================================

def score_is_in_band(
    score: float,
    band: ScoreBand,
) -> bool:
    """
    Determine whether a score belongs to one configured band.

    Normal convention:

        lower_bound <= score < upper_bound

    The final band includes 100:

        lower_bound <= score <= 100
    """

    if band.upper_bound == 100.0:

        return (
            band.lower_bound
            <= score
            <= 100.0
        )

    return (
        band.lower_bound
        <= score
        < band.upper_bound
    )


# ============================================================
# BAND LOOKUP
# ============================================================

def assign_band(
    *,
    score: float,
    bands: list[ScoreBand],
) -> BandAssignment:
    """
    Map a normalized score to exactly one configured band.
    """

    try:
        numeric_score = float(
            score
        )

    except (TypeError, ValueError) as exc:
        raise QualificationInputError(
            "Score must be numerical."
        ) from exc

    if not 0.0 <= numeric_score <= 100.0:
        raise QualificationInputError(
            "Score must lie within [0, 100]. "
            f"Received {numeric_score}."
        )

    matches = [
        band
        for band in bands
        if score_is_in_band(
            numeric_score,
            band,
        )
    ]

    if not matches:
        raise BandConfigurationError(
            "No configured score band contains "
            f"score {numeric_score}."
        )

    if len(matches) > 1:
        raise BandConfigurationError(
            "More than one configured score band contains "
            f"score {numeric_score}."
        )

    band = matches[0]

    return BandAssignment(
        band_id=band.band_id,
        label=band.label,
        lower_bound=band.lower_bound,
        upper_bound=band.upper_bound,
        score=numeric_score,
    )


# ============================================================
# CONFIDENCE REQUIREMENT
# ============================================================

def confidence_requirement_met(
    *,
    minimum_confidence: float | None,
    confidence: float | None,
) -> bool:
    """
    Evaluate an optional Match Confidence threshold.

    No configured threshold:
        passes automatically.

    Threshold configured but confidence unavailable:
        fails qualification.

    Confidence never changes the Match Score itself.
    """

    if minimum_confidence is None:
        return True

    if confidence is None:
        return False

    return (
        confidence
        >= minimum_confidence
    )


# ============================================================
# SCORE FLOOR REQUIREMENT
# ============================================================

def score_floor_requirement_met(
    *,
    score: float,
    required_floor: float | None,
) -> bool:
    """
    Evaluate an optional directional score floor.
    """

    if required_floor is None:
        return True

    return score >= required_floor


# ============================================================
# DIRECTIONAL QUALIFICATION ENGINE
# ============================================================

class DirectionalQualificationEngine:
    """
    Executes S14 for one directional Match Score.
    """

    def calculate(
        self,
        *,
        score: DirectionalScoreResult,
        configuration: MatchingConfiguration,
        confidence: MatchConfidenceResult | None = None,
    ) -> DirectionalQualificationResult:
        """
        Assign the directional Match Band and evaluate configured
        confidence and directional-floor requirements.
        """

        self._validate_score_configuration(
            score=score,
            configuration=configuration,
        )

        # ====================================================
        # CONFIDENCE
        # ====================================================

        if confidence is not None:

            if (
                confidence.score_snapshot_id
                != score.snapshot_id
            ):
                raise QualificationInputError(
                    "Match Confidence does not belong to the "
                    "directional score being qualified."
                )

            if (
                confidence.configuration_id
                != score.configuration_id
            ):
                raise QualificationInputError(
                    "Match Confidence configuration does not "
                    "match the directional score."
                )

            if (
                confidence.configuration_version
                != score.configuration_version
            ):
                raise QualificationInputError(
                    "Match Confidence version does not match "
                    "the directional score."
                )

            confidence_value = (
                confidence.value
            )

        else:

            confidence_value = None

        # ====================================================
        # BAND
        # ====================================================

        assignment = assign_band(
            score=score.value,
            bands=configuration.score_bands,
        )

        band = self._find_band(
            assignment.band_id,
            configuration.score_bands,
        )

        # ====================================================
        # CONFIDENCE REQUIREMENT
        # ====================================================

        confidence_ok = (
            confidence_requirement_met(
                minimum_confidence=(
                    band.minimum_confidence
                ),
                confidence=(
                    confidence_value
                ),
            )
        )

        # ====================================================
        # DIRECTIONAL FLOOR
        # ====================================================

        floor_ok = (
            score_floor_requirement_met(
                score=score.value,
                required_floor=(
                    configuration.directional_floor
                ),
            )
        )

        return DirectionalQualificationResult(
            score=score.value,

            band=assignment,

            confidence=confidence_value,

            minimum_confidence=(
                band.minimum_confidence
            ),

            directional_floor=(
                configuration.directional_floor
            ),

            confidence_requirement_met=(
                confidence_ok
            ),

            directional_floor_met=(
                floor_ok
            ),

            treatment_qualified=(
                band.qualifies
                and confidence_ok
                and floor_ok
            ),

            configuration_id=(
                configuration.configuration_id
            ),

            configuration_version=(
                configuration.version
            ),

            snapshot_id=(
                score.snapshot_id
            ),
        )

    # --------------------------------------------------------
    # CONFIGURATION IDENTITY
    # --------------------------------------------------------

    @staticmethod
    def _validate_score_configuration(
        *,
        score: DirectionalScoreResult,
        configuration: MatchingConfiguration,
    ) -> None:
        """
        Confirm the S14 configuration is the configuration that
        produced the directional Match Score.
        """

        if (
            score.configuration_id
            != configuration.configuration_id
        ):
            raise QualificationInputError(
                "Directional score configuration ID mismatch."
            )

        if (
            score.configuration_version
            != configuration.version
        ):
            raise QualificationInputError(
                "Directional score configuration version "
                "mismatch."
            )

        if (
            score.job
            != configuration.job.value
        ):
            raise QualificationInputError(
                "Directional score Matching Job mismatch."
            )

        if (
            score.path
            != configuration.path.value
        ):
            raise QualificationInputError(
                "Directional score execution Path mismatch."
            )

    # --------------------------------------------------------
    # BAND LOOKUP BY ID
    # --------------------------------------------------------

    @staticmethod
    def _find_band(
        band_id: str,
        bands: list[ScoreBand],
    ) -> ScoreBand:
        """
        Retrieve one configured ScoreBand by ID.
        """

        for band in bands:

            if band.band_id == band_id:
                return band

        raise BandConfigurationError(
            f"Configured band '{band_id}' cannot be found."
        )


# ============================================================
# MUTUAL QUALIFICATION ENGINE
# ============================================================

class MutualQualificationEngine:
    """
    Executes S14 for an already-calculated Mutual Fit result.

    Qualification is evaluated from the highest score-eligible
    band downward.

    This allows treatment downgrade when a high Mutual Fit value
    fails a configured reciprocal directional-floor or confidence
    guardrail.
    """

    def calculate(
        self,
        *,
        mutual_fit: MutualFitResult,
        configuration: MatchingConfiguration,
    ) -> MutualQualificationResult:
        """
        Assign the raw Mutual Fit band and determine the highest
        treatment band whose configured guardrails are satisfied.
        """

        if not configuration.mutual_fit_bands:
            raise BandConfigurationError(
                "The active MatchingConfiguration does not "
                "define Mutual Fit bands."
            )

        # ====================================================
        # CONFIGURATION IDENTITY
        # ====================================================

        if (
            mutual_fit.forward_configuration_id
            != configuration.configuration_id
        ):
            raise QualificationInputError(
                "Mutual Fit forward configuration does not "
                "match the configuration supplied to S14."
            )

        # ====================================================
        # RAW BAND
        # ====================================================

        raw_assignment = assign_band(
            score=mutual_fit.value,
            bands=list(
                configuration.mutual_fit_bands
            ),
        )

        # ====================================================
        # RECIPROCAL MINIMUM DIRECTIONAL SCORE
        # ====================================================

        minimum_directional_score = min(
            mutual_fit.forward_score,
            mutual_fit.reverse_score,
        )

        # ====================================================
        # HIGHEST ELIGIBLE TREATMENT BAND FIRST
        # ====================================================

        ordered_bands = sorted(
            configuration.mutual_fit_bands,
            key=lambda band: band.lower_bound,
            reverse=True,
        )

        qualified_band: MutualFitBand | None = None

        qualified_floor_met = False

        qualified_confidence_met = False

        for band in ordered_bands:

            # Cannot qualify upward into a band whose minimum
            # Mutual Fit score was not reached.

            if mutual_fit.value < band.lower_bound:
                continue

            # A numerically reachable band may still be configured
            # as non-qualifying for match-related treatment.
            #
            # Raw band membership and treatment qualification are
            # intentionally separate states.
            if not band.qualifies:
                continue

            floor_ok = (
                score_floor_requirement_met(
                    score=(
                        minimum_directional_score
                    ),
                    required_floor=(
                        band.minimum_directional_score
                    ),
                )
            )

            confidence_ok = (
                confidence_requirement_met(
                    minimum_confidence=(
                        band.minimum_confidence
                    ),
                    confidence=(
                        mutual_fit.mutual_confidence
                    ),
                )
            )

            if (
                floor_ok
                and confidence_ok
            ):

                qualified_band = band

                qualified_floor_met = (
                    floor_ok
                )

                qualified_confidence_met = (
                    confidence_ok
                )

                break

        qualified_assignment: BandAssignment | None = None

        required_directional_floor: float | None = None
        minimum_confidence: float | None = None

        if qualified_band is not None:

            qualified_assignment = BandAssignment(
                band_id=(
                    qualified_band.band_id
                ),

                label=(
                    qualified_band.label
                ),

                lower_bound=(
                    qualified_band.lower_bound
                ),

                upper_bound=(
                    qualified_band.upper_bound
                ),

                score=(
                    mutual_fit.value
                ),
            )

            required_directional_floor = (
                qualified_band.minimum_directional_score
            )

            minimum_confidence = (
                qualified_band.minimum_confidence
            )

        return MutualQualificationResult(
            mutual_score=(
                mutual_fit.value
            ),

            minimum_directional_score=(
                minimum_directional_score
            ),

            raw_band=(
                raw_assignment
            ),

            qualified_band=(
                qualified_assignment
            ),

            mutual_confidence=(
                mutual_fit.mutual_confidence
            ),

            required_directional_floor=(
                required_directional_floor
            ),

            minimum_confidence=(
                minimum_confidence
            ),

            directional_floor_met=(
                qualified_floor_met
            ),

            confidence_requirement_met=(
                qualified_confidence_met
            ),

            treatment_qualified=(
                qualified_band is not None
            ),

            forward_configuration_id=(
                mutual_fit
                .forward_configuration_id
            ),

            reverse_configuration_id=(
                mutual_fit
                .reverse_configuration_id
            ),
        )


# ============================================================
# DEFAULT S14 ENGINES
# ============================================================

DEFAULT_DIRECTIONAL_QUALIFICATION_ENGINE = (
    DirectionalQualificationEngine()
)

DEFAULT_MUTUAL_QUALIFICATION_ENGINE = (
    MutualQualificationEngine()
)


# ============================================================
# UNRESOLVED MODEL QUESTIONS
# ============================================================

# TODO-MODEL?:
# Freeze directional Match Confidence thresholds, if any, for:
#
#     Weak Match
#     Discovery Match
#     Strong Match
#     Priority Match
#
# Do not invent them.


# TODO-MODEL?:
# Freeze Mutual Fit Confidence thresholds, if any, for:
#
#     Limited Mutual Fit
#     Exploratory Mutual Fit
#     Strong Mutual Fit
#     Priority Mutual Fit


# TODO-MODEL?:
# Confirm whether different reciprocal relationship families
# eventually require different directional-floor values.
#
# Current provisional documentation gives:
#
#     Priority Mutual Fit:
#         M_min >= 75
#
#     Strong Mutual Fit:
#         M_min >= 60


# TODO-MODEL?:
# Determine whether directional_floor in MatchingConfiguration
# should eventually vary by Match Band rather than apply as one
# configuration-wide threshold.


# TODO-MODEL?:
# Determine whether S14 should eventually expose explicit
# treatment classes such as:
#
#     discovery_only
#     standard_routing
#     priority_routing
#
# Those operational meanings should not be silently invented
# inside the numerical Matching Engine.


# TODO-CODE:
# S14 returns qualification state only.
#
# Ranking, routing, recommendations, notifications,
# introductions, UI treatment, and persistence remain downstream.