"""
Raymoch Investment Matching Engine
===================================

Implementation Block: CFG-001
Module: matching_engine.config.models

Purpose:
    Defines the versioned configuration contract used by the
    Matching Engine for each directional Matching Job.

Architecture Mapping:
    S04 - Versioned Matching Configuration

Applicable Paths:
    A, B, C-I, C-IP, D1, D2, E, F

Configuration Identity:
    Theta_v^(J)

Responsibilities:
    A MatchingConfiguration defines:
        - which source inputs are required;
        - how missing applicable inputs are treated;
        - which hard constraints apply;
        - which relational features are constructed;
        - which C / T / D components participate;
        - component weights;
        - aggregation method;
        - confidence rules;
        - reciprocity behavior;
        - Mutual Fit method where applicable;
        - directional score floors;
        - score bands;
        - version and traceability metadata.

Architectural Boundary:
    This module defines configuration structures only.

    It does NOT:
        - retrieve source data;
        - calculate CTI or ATS;
        - resolve a Matching Job;
        - execute hard constraints;
        - calculate relational features;
        - calculate C, T, or D;
        - calculate Match Scores;
        - calculate Match Confidence;
        - calculate Mutual Fit.

Important:
    Path-specific numerical values are NOT defined here.

    They will be registered separately in:

        CFG-002 -> config/registry.py
"""

from __future__ import annotations

from enum import Enum
from math import isclose
from typing import Any

from pydantic import BaseModel, Field, model_validator

from matching_engine.domain import (
    ComponentType,
    ExecutionPath,
    HardConstraintOutcome,
    MatchingJob,
    ReciprocityMode,
)


# ============================================================
# AGGREGATION METHOD
# ============================================================

class AggregationMethod(str, Enum):
    """
    Supported methods for combining applicable directional
    matching components.

    The selected method is configuration-specific.
    """

    WEIGHTED_ARITHMETIC = "weighted_arithmetic"

    WEIGHTED_HARMONIC = "weighted_harmonic"


# ============================================================
# ZERO-COMPONENT POLICY
# ============================================================

class ZeroComponentPolicy(str, Enum):
    """
    Configured treatment when an applicable major scoring
    component has a legitimate numerical value of zero.

    This is distinct from:
        - Missing Applicable input;
        - Not Applicable input;
        - S06 hard-constraint failure.

    The policy is resolved before ordinary weighted-harmonic
    aggregation.
    """

    SCORE_ZERO = "score_zero"

    NO_SCORE = "no_score"

# ============================================================
# MISSING-APPLICABLE INPUT POLICY
# ============================================================

class MissingApplicablePolicy(str, Enum):
    """
    Configured treatment of an input that should be applicable
    to the active model but is unavailable.

    Missing applicable information is never silently converted
    into a numerical zero.
    """

    DEFER = "defer"

    HARD_FAIL_ZERO = "hard_fail_zero"

    HARD_FAIL_NO_SCORE = "hard_fail_no_score"


# ============================================================
# MUTUAL FIT METHOD
# ============================================================

class MutualFitMethod(str, Enum):
    """
    Supported methods for constructing Mutual Fit from two valid
    directional Match Scores.
    """

    HARMONIC_MEAN = "harmonic_mean"


# ============================================================
# REQUIRED INPUT RULE
# ============================================================

class RequiredInputRule(BaseModel):
    """
    Declares one source-level input expected by a particular
    Matching Configuration.

    Applicability is resolved at runtime against the
    MatchingInputSnapshot.
    """

    input_name: str = Field(
        ...,
        min_length=1,
        description=(
            "Canonical source-input name used by the "
            "Matching Engine."
        ),
    )

    required: bool = Field(
        default=True,
        description=(
            "Whether the active configuration requires the input "
            "when it is substantively applicable."
        ),
    )

    missing_policy: MissingApplicablePolicy = Field(
        default=MissingApplicablePolicy.DEFER,
        description=(
            "Action taken when a required applicable input is missing."
        ),
    )

    description: str | None = None


# ============================================================
# HARD CONSTRAINT RULE
# ============================================================

class HardConstraintRule(BaseModel):
    """
    Configuration declaration for one S06 hard constraint.

    The actual constraint implementation is provided later by the
    constraints package.

    The `calculator` value identifies the registered Python
    implementation to execute.
    """

    constraint_id: str = Field(
        ...,
        min_length=1,
    )

    calculator: str = Field(
        ...,
        min_length=1,
        description=(
            "Registered hard-constraint implementation identifier."
        ),
    )

    required_inputs: list[str] = Field(
        default_factory=list,
    )

    failure_outcome: HardConstraintOutcome = Field(
        default=HardConstraintOutcome.FAILED_NO_SCORE,
    )

    parameters: dict[str, Any] = Field(
        default_factory=dict,
    )

    enabled: bool = True


# ============================================================
# RELATIONAL FEATURE RULE
# ============================================================

class RelationalFeatureRule(BaseModel):
    """
    Declares one relationship-specific feature to be constructed
    during S07.

    Examples may include:

        SectorFit
        GeographicFit
        TicketFit
        InstrumentFit
        StageFit

    These are Matching Engine outputs, not source-profile fields.
    """

    feature_id: str = Field(
        ...,
        min_length=1,
    )

    calculator: str = Field(
        ...,
        min_length=1,
        description=(
            "Registered relational-feature implementation identifier."
        ),
    )

    required_inputs: list[str] = Field(
        default_factory=list,
    )

    parameters: dict[str, Any] = Field(
        default_factory=dict,
    )

    enabled: bool = True


# ============================================================
# COMPONENT WEIGHT RULE
# ============================================================

class ComponentWeightRule(BaseModel):
    """
    Defines the weight assigned to a scoring component across
    evidence maturity.

    Evidence maturity:

        m = 0.0  -> cold start
        m = 1.0  -> full maturity

    Intermediate weights are resolved by linear interpolation.

    This directly supports documented Matching Engine weight
    functions such as:

        Path A:
            T: 0.55 -> 0.45
            C: 0.45 -> 0.40
            D: 0.00 -> 0.15

    The weighting rule defines model behavior only.
    It does not determine evidence maturity itself.
    """

    cold_start_weight: float = Field(
        ...,
        ge=0.0,
        le=1.0,
    )

    full_maturity_weight: float = Field(
        ...,
        ge=0.0,
        le=1.0,
    )

    def resolve(
        self,
        maturity: float,
    ) -> float:
        """
        Resolve the component weight for maturity m in [0, 1].

        Linear interpolation:

            w(m) = w_0 + (w_1 - w_0)m
        """

        if not 0.0 <= maturity <= 1.0:
            raise ValueError(
                "Evidence maturity must be between 0.0 and 1.0."
            )

        return (
            self.cold_start_weight
            +
            (
                self.full_maturity_weight
                - self.cold_start_weight
            )
            * maturity
        )


# ============================================================
# COMPONENT RULE
# ============================================================

class ComponentRule(BaseModel):
    """
    Configuration of one major directional scoring component.

        C = Compatibility
        T = Business Trust
        D = Adaptive Evidence

    Component weights may vary with evidence maturity.

    A component omitted entirely from the configuration is not
    part of that directional matching model.

    Adaptive Evidence may be permitted to become N/A when
    sufficient evidence does not exist.
    """

    component: ComponentType

    weight_rule: ComponentWeightRule

    allow_not_applicable: bool = False

    missing_policy: MissingApplicablePolicy = Field(
        default=MissingApplicablePolicy.DEFER,
    )

    parameters: dict[str, Any] = Field(
        default_factory=dict,
    )

    def weight_at(
        self,
        maturity: float,
    ) -> float:
        """
        Resolve this component's configured weight for the
        supplied evidence maturity.
        """

        return self.weight_rule.resolve(maturity)


# ============================================================
# AGGREGATION RULE
# ============================================================

class AggregationRule(BaseModel):
    """
    Defines how the applicable C / T / D components are combined
    into a directional Match Score.

    `renormalize_after_exclusion` is particularly important when
    a component such as Adaptive Evidence is legitimately N/A.

    N/A components are excluded rather than replaced by zero.
    """

    method: AggregationMethod

    renormalize_after_exclusion: bool = True

    epsilon: float = Field(
        default=1e-9,
        gt=0.0,
        description=(
            "Numerical safety value used by aggregation methods "
            "where division may occur."
        ),
    )

    parameters: dict[str, Any] = Field(
        default_factory=dict,
    )

    zero_component_policy: ZeroComponentPolicy


# ============================================================
# CONFIDENCE RULE
# ============================================================

class ConfidenceRule(BaseModel):
    """
    Defines how S10 Match Confidence is calculated.

    Confidence remains separate from the directional Match Score.
    """

    enabled: bool = True

    calculator: str = Field(
        default="default_confidence",
        min_length=1,
    )

    parameters: dict[str, Any] = Field(
        default_factory=dict,
    )


# ============================================================
# RECIPROCITY RULE
# ============================================================

class ReciprocityRule(BaseModel):
    """
    Defines whether a directional relationship has an independently
    meaningful reverse direction.

    Identifying the reverse Job does not calculate its score.
    Reverse scoring is performed independently later at S12.
    """

    mode: ReciprocityMode

    reverse_job: MatchingJob | None = None

    reverse_path: ExecutionPath | None = None

    mutual_fit_method: MutualFitMethod | None = None

    @model_validator(mode="after")
    def validate_reciprocity(
        self,
    ) -> "ReciprocityRule":
        """
        Protect directional-only vs reciprocal semantics.
        """

        if self.mode == ReciprocityMode.RECIPROCAL:

            if self.reverse_job is None:
                raise ValueError(
                    "A reciprocal configuration must define reverse_job."
                )

            if self.reverse_path is None:
                raise ValueError(
                    "A reciprocal configuration must define reverse_path."
                )

            if self.mutual_fit_method is None:
                raise ValueError(
                    "A reciprocal configuration must define "
                    "mutual_fit_method."
                )

        if self.mode == ReciprocityMode.DIRECTIONAL_ONLY:

            if self.reverse_job is not None:
                raise ValueError(
                    "A directional-only configuration must not "
                    "define reverse_job."
                )

            if self.reverse_path is not None:
                raise ValueError(
                    "A directional-only configuration must not "
                    "define reverse_path."
                )

            if self.mutual_fit_method is not None:
                raise ValueError(
                    "A directional-only configuration must not "
                    "define a Mutual Fit method."
                )

        return self


# ============================================================
# SCORE BAND
# ============================================================

class ScoreBand(BaseModel):
    """
    One configured interpretation band for a directional
    0-100 Match Score.

    Convention:
        lower_bound is inclusive.

        upper_bound is exclusive, except a band ending at 100
        includes the final score of 100.

    minimum_confidence:
        Optional Match Confidence threshold required for the
        treatment associated with this band.

        Confidence does not alter the Match Score itself.
    """

    band_id: str = Field(
        ...,
        min_length=1,
    )

    label: str = Field(
        ...,
        min_length=1,
    )

    lower_bound: float = Field(
        ...,
        ge=0.0,
        le=100.0,
    )

    upper_bound: float = Field(
        ...,
        ge=0.0,
        le=100.0,
    )

    qualifies: bool = False

    minimum_confidence: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description=(
            "Optional confidence threshold required for the "
            "band's match-related treatment."
        ),
    )

    @model_validator(mode="after")
    def validate_bounds(
        self,
    ) -> "ScoreBand":
        """
        Ensure the configured band has a valid numerical range.
        """

        if self.lower_bound >= self.upper_bound:
            raise ValueError(
                "ScoreBand lower_bound must be less than "
                "upper_bound."
            )

        return self


# ============================================================
# MUTUAL FIT BAND
# ============================================================

class MutualFitBand(ScoreBand):
    """
    One configured Mutual Fit band.

    minimum_directional_score:
        Optional minimum required value of:

            min(M_forward, M_reverse)

        before the Mutual Fit relationship may receive the
        treatment associated with this band.

    This implements reciprocal directional-floor guardrails.
    """

    minimum_directional_score: float | None = Field(
        default=None,
        ge=0.0,
        le=100.0,
    )


# ============================================================
# MATCHING CONFIGURATION
# ============================================================

class MatchingConfiguration(BaseModel):
    """
    Complete versioned configuration for one directional
    Matching Job.

    This object is the executable representation of:

        Theta_v^(J)

    It controls the configured behavior of the Matching Engine
    without embedding scenario-specific values directly inside
    the scoring functions.
    """

    configuration_id: str = Field(
        ...,
        min_length=1,
    )

    version: str = Field(
        ...,
        min_length=1,
    )

    job: MatchingJob

    path: ExecutionPath

    description: str | None = None

    required_inputs: list[RequiredInputRule] = Field(
        default_factory=list,
    )

    hard_constraints: list[HardConstraintRule] = Field(
        default_factory=list,
    )

    relational_features: list[RelationalFeatureRule] = Field(
        default_factory=list,
    )

    components: list[ComponentRule] = Field(
        default_factory=list,
    )

    aggregation: AggregationRule

    confidence: ConfidenceRule = Field(
        default_factory=ConfidenceRule,
    )

    reciprocity: ReciprocityRule

    score_bands: list[ScoreBand] = Field(
        default_factory=list,
    )

    mutual_fit_bands: list[MutualFitBand] = Field(
        default_factory=list,
        description=(
            "Configured Mutual Fit bands and reciprocal "
            "directional-floor requirements."
        ),
    )

    directional_floor: float | None = Field(
        default=None,
        ge=0.0,
        le=100.0,
        description=(
            "Optional configured directional score floor used "
            "during match-related qualification."
        ),
    )

    metadata: dict[str, Any] = Field(
        default_factory=dict,
    )

    # ========================================================
    # CONFIGURATION VALIDATION
    # ========================================================

    @model_validator(mode="after")
    def validate_configuration(
        self,
    ) -> "MatchingConfiguration":
        """
        Perform structural validation before a configuration can
        enter the registry.
        """

        self._validate_unique_required_inputs()

        self._validate_unique_constraints()

        self._validate_unique_features()

        self._validate_components()

        self._validate_score_bands()

        return self

    # --------------------------------------------------------
    # REQUIRED INPUT UNIQUENESS
    # --------------------------------------------------------

    def _validate_unique_required_inputs(self) -> None:
        """
        Prevent duplicate canonical required-input names.
        """

        names = [
            rule.input_name
            for rule in self.required_inputs
        ]

        if len(names) != len(set(names)):
            raise ValueError(
                "MatchingConfiguration contains duplicate "
                "required input names."
            )

    # --------------------------------------------------------
    # CONSTRAINT UNIQUENESS
    # --------------------------------------------------------

    def _validate_unique_constraints(self) -> None:
        """
        Prevent duplicate hard-constraint identifiers.
        """

        ids = [
            rule.constraint_id
            for rule in self.hard_constraints
        ]

        if len(ids) != len(set(ids)):
            raise ValueError(
                "MatchingConfiguration contains duplicate "
                "hard-constraint IDs."
            )

    # --------------------------------------------------------
    # FEATURE UNIQUENESS
    # --------------------------------------------------------

    def _validate_unique_features(self) -> None:
        """
        Prevent duplicate relational-feature identifiers.
        """

        ids = [
            rule.feature_id
            for rule in self.relational_features
        ]

        if len(ids) != len(set(ids)):
            raise ValueError(
                "MatchingConfiguration contains duplicate "
                "relational-feature IDs."
            )

    # --------------------------------------------------------
    # COMPONENT VALIDATION
    # --------------------------------------------------------

    def _validate_components(self) -> None:
        """
        Validate component definitions and maturity-dependent
        component-weight normalization.

        Component weights vary linearly with evidence maturity m.

        Therefore, if the configured weights sum to 1.0 at:

            m = 0.0  (cold start)

        and:

            m = 1.0  (full maturity)

        then the total remains normalized throughout the
        maturity interval.
        """

        if not self.components:
            raise ValueError(
                "MatchingConfiguration must define at least "
                "one scoring component."
            )

        # ----------------------------------------------------
        # DUPLICATE COMPONENT CHECK
        # ----------------------------------------------------

        component_types = [
            rule.component
            for rule in self.components
        ]

        if (
            len(component_types)
            != len(set(component_types))
        ):
            raise ValueError(
                "MatchingConfiguration contains duplicate "
                "component definitions."
            )

        # ----------------------------------------------------
        # COLD-START WEIGHT VALIDATION
        # m = 0
        # ----------------------------------------------------

        cold_start_total = sum(
            rule.weight_rule.cold_start_weight
            for rule in self.components
        )

        if not isclose(
            cold_start_total,
            1.0,
            rel_tol=1e-9,
            abs_tol=1e-9,
        ):
            raise ValueError(
                "Cold-start component weights must sum to 1.0. "
                f"Received total={cold_start_total}."
            )

        # ----------------------------------------------------
        # FULL-MATURITY WEIGHT VALIDATION
        # m = 1
        # ----------------------------------------------------

        full_maturity_total = sum(
            rule.weight_rule.full_maturity_weight
            for rule in self.components
        )

        if not isclose(
            full_maturity_total,
            1.0,
            rel_tol=1e-9,
            abs_tol=1e-9,
        ):
            raise ValueError(
                "Full-maturity component weights must sum to 1.0. "
                f"Received total={full_maturity_total}."
            )

    # --------------------------------------------------------
    # SCORE-BAND VALIDATION
    # --------------------------------------------------------

    def _validate_score_bands(self) -> None:
        """
        Validate both directional Match Score bands and
        reciprocal Mutual Fit bands.
        """

        self._validate_band_collection(
            bands=self.score_bands,
            label="directional score",
        )

        self._validate_band_collection(
            bands=self.mutual_fit_bands,
            label="Mutual Fit",
        )

    # --------------------------------------------------------
    # BAND-COLLECTION VALIDATION
    # --------------------------------------------------------

    @staticmethod
    def _validate_band_collection(
        *,
        bands: list[ScoreBand],
        label: str,
    ) -> None:
        """
        Validate one configured band collection.

        Ensures:
            - unique band IDs;
            - no overlapping score ranges.
        """

        if not bands:
            return

        band_ids = [
            band.band_id
            for band in bands
        ]

        if len(band_ids) != len(set(band_ids)):
            raise ValueError(
                f"MatchingConfiguration contains duplicate "
                f"{label} band IDs."
            )

        ordered = sorted(
            bands,
            key=lambda band: band.lower_bound,
        )

        previous_upper: float | None = None

        for band in ordered:

            if (
                previous_upper is not None
                and band.lower_bound < previous_upper
            ):
                raise ValueError(
                    f"MatchingConfiguration contains "
                    f"overlapping {label} bands."
                )

            previous_upper = band.upper_bound

    # ========================================================
    # CONVENIENCE ACCESSORS
    # ========================================================

    def get_component(
        self,
        component_type: ComponentType,
    ) -> ComponentRule | None:
        """
        Return the configuration for a scoring component.

        Returns None when the component is not part of this
        directional model.
        """

        for rule in self.components:

            if rule.component == component_type:
                return rule

        return None

    def uses_component(
        self,
        component_type: ComponentType,
    ) -> bool:
        """
        Return whether a component participates in this model.
        """

        return (
            self.get_component(component_type)
            is not None
        )

    def required_input_names(
        self,
    ) -> set[str]:
        """
        Return the canonical source-input names declared by this
        configuration.
        """

        return {
            rule.input_name
            for rule in self.required_inputs
        }