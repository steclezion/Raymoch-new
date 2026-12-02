"""
Raymoch Investment Matching Engine
===================================

Implementation Block: CFG-002
Module: matching_engine.config.registry

Purpose:
    Defines and registers the provisional deterministic
    Matching Engine configurations for supported investment
    matching paths.

Architecture Mapping:
    S04 - Versioned Matching Configuration
    S05-P - Relationship Path Selection

Applicable Paths:
    A, B, C-I, C-IP, D1, D2, E, F

Responsibilities:
    - create one independently identifiable configuration for
      each supported execution path;
    - preserve documented component applicability;
    - preserve documented cold-start and mature weighting states;
    - select the configured aggregation method;
    - define reciprocity relationships;
    - preserve score-band configuration;
    - provide deterministic lookup by Matching Job and Path.

Architectural Boundary:
    This module does NOT:
        - retrieve source data;
        - calculate CTI or ATS;
        - execute hard constraints;
        - calculate relational features;
        - calculate C, T, or D;
        - calculate Match Scores;
        - calculate Match Confidence;
        - calculate reverse scores;
        - calculate Mutual Fit.

Important:
    The numerical configurations in this file implement the
    provisional deterministic baseline documented for the
    Raymoch Investment Matching Engine.

    They are versioned configuration values rather than permanent
    universal constants.

Implementation Note:
    required_inputs, hard_constraints, and relational_features
    are intentionally not populated here yet.

    Their canonical identifiers will be registered only after
    the corresponding constraint and feature calculators exist.
    This prevents the configuration registry from referring to
    implementations that have not yet been defined.
"""

from __future__ import annotations

from typing import Iterable

from matching_engine.domain import (
    ComponentType,
    ExecutionPath,
    MatchingJob,
    ReciprocityMode,
    ResolvedMatchingJob,
)

from .models import (
    AggregationMethod,
    AggregationRule,
    ComponentRule,
    ComponentWeightRule,
    ConfidenceRule,
    MatchingConfiguration,
    MissingApplicablePolicy,
    MutualFitBand,
    MutualFitMethod,
    ReciprocityRule,
    RelationalFeatureRule,
    ScoreBand,
    ZeroComponentPolicy,
)

# ============================================================
# CONFIGURATION VERSION
# ============================================================

BASELINE_CONFIGURATION_VERSION = "provisional-1"


# ============================================================
# CONFIGURATION LOOKUP ERROR
# ============================================================

class ConfigurationNotFoundError(LookupError):
    """
    Raised when no MatchingConfiguration exists for a resolved
    Matching Job / Execution Path combination.
    """


# ============================================================
# COMMON SCORE BANDS
# ============================================================

def _baseline_score_bands() -> list[ScoreBand]:
    """
    Return a fresh copy of the provisional Match Score bands.

    Ranges:

        0  <= M < 55   Weak Match
        55 <= M < 70   Discovery Match
        70 <= M < 85   Strong Match
        85 <= M <= 100 Priority Match

    `qualifies` is a match-treatment configuration flag.

    It does NOT establish access, authentication, authorization,
    investment eligibility, subscription status, or platform
    privilege. Those remain separate system concerns.

    At S14, `qualifies` indicates whether membership in the
    selected Match Band permits match-related treatment, subject
    to any separately configured confidence and directional-floor
    requirements.
    """

    return [
        ScoreBand(
            band_id="weak",
            label="Weak Match",
            lower_bound=0.0,
            upper_bound=55.0,
            qualifies=False,
        ),
        ScoreBand(
            band_id="discovery",
            label="Discovery Match",
            lower_bound=55.0,
            upper_bound=70.0,
            qualifies=True,
        ),
        ScoreBand(
            band_id="strong",
            label="Strong Match",
            lower_bound=70.0,
            upper_bound=85.0,
            qualifies=True,
        ),
        ScoreBand(
            band_id="priority",
            label="Priority Match",
            lower_bound=85.0,
            upper_bound=100.0,
            qualifies=True,
        ),
    ]



# ============================================================
# COMMON MUTUAL FIT BANDS
# ============================================================

def _baseline_mutual_fit_bands() -> list[MutualFitBand]:
    """
    Return the provisional Mutual Fit bands.

    `qualifies` controls whether membership in the selected
    Mutual Fit band permits match-related treatment.

    Additional directional-floor and confidence requirements are
    evaluated independently and must also pass.

    Priority:
        M_mutual >= 85
        AND
        min(M_forward, M_reverse) >= 75

    Strong:
        M_mutual >= 70
        AND
        min(M_forward, M_reverse) >= 60

    Exploratory and Limited currently have no additional
    directional floor beyond their Mutual Fit score range.

    Confidence thresholds remain unresolved and are therefore
    not invented here.
    """

    return [
        MutualFitBand(
            band_id="limited_mutual",
            label="Limited Mutual Fit",
            lower_bound=0.0,
            upper_bound=55.0,
            qualifies=False,
            minimum_directional_score=None,
        ),

        MutualFitBand(
            band_id="exploratory_mutual",
            label="Exploratory Mutual Fit",
            lower_bound=55.0,
            upper_bound=70.0,
            qualifies=True,
            minimum_directional_score=None,
        ),

        MutualFitBand(
            band_id="strong_mutual",
            label="Strong Mutual Fit",
            lower_bound=70.0,
            upper_bound=85.0,
            qualifies=True,
            minimum_directional_score=60.0,
        ),

        MutualFitBand(
            band_id="priority_mutual",
            label="Priority Mutual Fit",
            lower_bound=85.0,
            upper_bound=100.0,
            qualifies=True,
            minimum_directional_score=75.0,
        ),
    ]

# ============================================================
# COMMON AGGREGATION
# ============================================================

def _harmonic_aggregation(
    *,
    zero_component_policy: ZeroComponentPolicy,
) -> AggregationRule:
    """
    Provisional deterministic directional aggregation rule.

    N/A components may be excluded and remaining applicable
    weights renormalized rather than replacing N/A with zero.

    Legitimate numerical-zero treatment is declared explicitly
    by the active MatchingConfiguration.
    """

    return AggregationRule(
        method=AggregationMethod.WEIGHTED_HARMONIC,
        renormalize_after_exclusion=True,
        zero_component_policy=zero_component_policy,
    )

# ============================================================
# COMMON CONFIDENCE CONFIGURATION
# ============================================================

def _default_confidence_rule() -> ConfidenceRule:
    """
    Declare Match Confidence as an independently calculated
    quantity.

    The actual confidence calculator is implemented later at S10.
    """

    return ConfidenceRule(
        enabled=True,
        calculator="default_confidence",
    )



# ============================================================
# BUSINESS / INVESTOR RELATIONAL FEATURES
# ============================================================

def _business_investor_relational_features() -> list[
    RelationalFeatureRule
]:
    """
    Return the deterministic relational features currently
    implemented for Business <-> Investor matching.

    These feature identifiers correspond to the production
    compatibility calculators and integration runtime.

    A fresh list is returned for each MatchingConfiguration.
    """

    return [
        RelationalFeatureRule(
            feature_id="sector_fit_score",
            calculator="sector_fit",
        ),
        RelationalFeatureRule(
            feature_id="geographic_fit_score",
            calculator="geographic_fit",
        ),
        RelationalFeatureRule(
            feature_id="ticket_fit_score",
            calculator="ticket_fit",
        ),
        RelationalFeatureRule(
            feature_id="objective_fit_score",
            calculator="objective_fit",
        ),
        RelationalFeatureRule(
            feature_id="instrument_fit_score",
            calculator="instrument_fit",
        ),
        RelationalFeatureRule(
            feature_id="stage_fit_score",
            calculator="stage_fit",
        ),
    ]


def _founder_investor_relational_features() -> list[
    RelationalFeatureRule
]:
    """
    Deterministic relational features implemented for
    Founder / Entrepreneur <-> Investor matching.

    Founder remains a distinct matching object. These feature
    IDs identify the shared relational mathematics only.
    """

    return [
        RelationalFeatureRule(
            feature_id="sector_fit_score",
            calculator="sector_fit",
        ),
        RelationalFeatureRule(
            feature_id="geographic_fit_score",
            calculator="geographic_fit",
        ),
        RelationalFeatureRule(
            feature_id="ticket_fit_score",
            calculator="ticket_fit",
        ),
        RelationalFeatureRule(
            feature_id="objective_fit_score",
            calculator="objective_fit",
        ),
        RelationalFeatureRule(
            feature_id="instrument_fit_score",
            calculator="instrument_fit",
        ),
        RelationalFeatureRule(
            feature_id="stage_fit_score",
            calculator="stage_fit",
        ),
    ]


# ============================================================
# PATH A
# INDIVIDUAL / PERSONAL INVESTOR -> BUSINESS
# ============================================================

PATH_A_CONFIGURATION = MatchingConfiguration(
    configuration_id="path-a-individual-investor-to-business",
    version=BASELINE_CONFIGURATION_VERSION,

    job=MatchingJob.INDIVIDUAL_INVESTOR_TO_BUSINESS,
    path=ExecutionPath.A,

    description=(
        "Individual / Personal Investor evaluates a scored "
        "Business as a potential investment target."
    ),

    components=[
        ComponentRule(
            component=ComponentType.BUSINESS_TRUST,
            weight_rule=ComponentWeightRule(
                cold_start_weight=0.55,
                full_maturity_weight=0.45,
            ),
            allow_not_applicable=False,
            missing_policy=MissingApplicablePolicy.DEFER,
        ),

        ComponentRule(
            component=ComponentType.COMPATIBILITY,
            weight_rule=ComponentWeightRule(
                cold_start_weight=0.45,
                full_maturity_weight=0.40,
            ),
            allow_not_applicable=False,
            missing_policy=MissingApplicablePolicy.DEFER,
        ),

        ComponentRule(
            component=ComponentType.ADAPTIVE_EVIDENCE,
            weight_rule=ComponentWeightRule(
                cold_start_weight=0.00,
                full_maturity_weight=0.15,
            ),
            allow_not_applicable=True,
            missing_policy=MissingApplicablePolicy.DEFER,
        ),
    ],

    relational_features=(
        _business_investor_relational_features()
    ),

    aggregation=_harmonic_aggregation(
        zero_component_policy=ZeroComponentPolicy.SCORE_ZERO,
    ),

    confidence=_default_confidence_rule(),

    reciprocity=ReciprocityRule(
        mode=ReciprocityMode.RECIPROCAL,
        reverse_job=(
            MatchingJob.BUSINESS_TO_INDIVIDUAL_INVESTOR
        ),
        reverse_path=ExecutionPath.C_I,
        mutual_fit_method=MutualFitMethod.HARMONIC_MEAN,
    ),

    score_bands=_baseline_score_bands(),
    mutual_fit_bands=_baseline_mutual_fit_bands(),

    metadata={
        "model_status": "provisional_deterministic_baseline",
        "trust_applicable": True,
    },
)


# ============================================================
# PATH B
# PROFESSIONAL / INSTITUTIONAL INVESTOR -> BUSINESS
# ============================================================

PATH_B_CONFIGURATION = MatchingConfiguration(
    configuration_id=(
        "path-b-professional-investor-to-business"
    ),
    version=BASELINE_CONFIGURATION_VERSION,

    job=MatchingJob.PROFESSIONAL_INVESTOR_TO_BUSINESS,
    path=ExecutionPath.B,

    description=(
        "Professional / Institutional Investor evaluates a "
        "scored Business as a potential investment target."
    ),

    components=[
        ComponentRule(
            component=ComponentType.BUSINESS_TRUST,
            weight_rule=ComponentWeightRule(
                cold_start_weight=0.55,
                full_maturity_weight=0.45,
            ),
            allow_not_applicable=False,
            missing_policy=MissingApplicablePolicy.DEFER,
        ),

        ComponentRule(
            component=ComponentType.COMPATIBILITY,
            weight_rule=ComponentWeightRule(
                cold_start_weight=0.45,
                full_maturity_weight=0.40,
            ),
            allow_not_applicable=False,
            missing_policy=MissingApplicablePolicy.DEFER,
        ),

        ComponentRule(
            component=ComponentType.ADAPTIVE_EVIDENCE,
            weight_rule=ComponentWeightRule(
                cold_start_weight=0.00,
                full_maturity_weight=0.15,
            ),
            allow_not_applicable=True,
            missing_policy=MissingApplicablePolicy.DEFER,
        ),
    ],

    relational_features=(
        _business_investor_relational_features()
    ),

    aggregation=_harmonic_aggregation(
        zero_component_policy=ZeroComponentPolicy.SCORE_ZERO,
    ),

    confidence=_default_confidence_rule(),

    reciprocity=ReciprocityRule(
        mode=ReciprocityMode.RECIPROCAL,
        reverse_job=(
            MatchingJob.BUSINESS_TO_PROFESSIONAL_INVESTOR
        ),
        reverse_path=ExecutionPath.C_IP,
        mutual_fit_method=MutualFitMethod.HARMONIC_MEAN,
    ),

    score_bands=_baseline_score_bands(),
    mutual_fit_bands=_baseline_mutual_fit_bands(),

    metadata={
        "model_status": "provisional_deterministic_baseline",
        "trust_applicable": True,
        "independently_calibratable": True,
    },
)


# ============================================================
# PATH C-I
# BUSINESS -> INDIVIDUAL / PERSONAL INVESTOR
# ============================================================

PATH_C_I_CONFIGURATION = MatchingConfiguration(
    configuration_id=(
        "path-c-i-business-to-individual-investor"
    ),
    version=BASELINE_CONFIGURATION_VERSION,

    job=MatchingJob.BUSINESS_TO_INDIVIDUAL_INVESTOR,
    path=ExecutionPath.C_I,

    description=(
        "Business evaluates an Individual / Personal Investor "
        "as a potential source of investment capital."
    ),

    components=[
        ComponentRule(
            component=ComponentType.COMPATIBILITY,
            weight_rule=ComponentWeightRule(
                cold_start_weight=1.00,
                full_maturity_weight=0.85,
            ),
            allow_not_applicable=False,
            missing_policy=MissingApplicablePolicy.DEFER,
        ),

        ComponentRule(
            component=ComponentType.ADAPTIVE_EVIDENCE,
            weight_rule=ComponentWeightRule(
                cold_start_weight=0.00,
                full_maturity_weight=0.15,
            ),
            allow_not_applicable=True,
            missing_policy=MissingApplicablePolicy.DEFER,
        ),
    ],

    relational_features=(
        _business_investor_relational_features()
    ),

    aggregation=_harmonic_aggregation(
        zero_component_policy=ZeroComponentPolicy.SCORE_ZERO,
    ),

    confidence=_default_confidence_rule(),

    reciprocity=ReciprocityRule(
        mode=ReciprocityMode.RECIPROCAL,
        reverse_job=(
            MatchingJob.INDIVIDUAL_INVESTOR_TO_BUSINESS
        ),
        reverse_path=ExecutionPath.A,
        mutual_fit_method=MutualFitMethod.HARMONIC_MEAN,
    ),

    score_bands=_baseline_score_bands(),
    mutual_fit_bands=_baseline_mutual_fit_bands(),

    metadata={
        "model_status": "provisional_deterministic_baseline",
        "trust_applicable": False,
    },
)


# ============================================================
# PATH C-IP
# BUSINESS -> PROFESSIONAL / INSTITUTIONAL INVESTOR
# ============================================================

PATH_C_IP_CONFIGURATION = MatchingConfiguration(
    configuration_id=(
        "path-c-ip-business-to-professional-investor"
    ),
    version=BASELINE_CONFIGURATION_VERSION,

    job=MatchingJob.BUSINESS_TO_PROFESSIONAL_INVESTOR,
    path=ExecutionPath.C_IP,

    description=(
        "Business evaluates a Professional / Institutional "
        "Investor as a potential source of investment capital."
    ),

    components=[
        ComponentRule(
            component=ComponentType.COMPATIBILITY,
            weight_rule=ComponentWeightRule(
                cold_start_weight=1.00,
                full_maturity_weight=0.85,
            ),
            allow_not_applicable=False,
            missing_policy=MissingApplicablePolicy.DEFER,
        ),

        ComponentRule(
            component=ComponentType.ADAPTIVE_EVIDENCE,
            weight_rule=ComponentWeightRule(
                cold_start_weight=0.00,
                full_maturity_weight=0.15,
            ),
            allow_not_applicable=True,
            missing_policy=MissingApplicablePolicy.DEFER,
        ),
    ],

    relational_features=(
        _business_investor_relational_features()
    ),

    aggregation=_harmonic_aggregation(
        zero_component_policy=ZeroComponentPolicy.SCORE_ZERO,
    ),

    confidence=_default_confidence_rule(),

    reciprocity=ReciprocityRule(
        mode=ReciprocityMode.RECIPROCAL,
        reverse_job=(
            MatchingJob.PROFESSIONAL_INVESTOR_TO_BUSINESS
        ),
        reverse_path=ExecutionPath.B,
        mutual_fit_method=MutualFitMethod.HARMONIC_MEAN,
    ),

    score_bands=_baseline_score_bands(),
    mutual_fit_bands=_baseline_mutual_fit_bands(),

    metadata={
        "model_status": "provisional_deterministic_baseline",
        "trust_applicable": False,
        "independently_calibratable": True,
    },
)


# ============================================================
# PATH D1
# INVESTOR -> OPPORTUNITY WITH APPLICABLE SCORED BUSINESS
# ============================================================

PATH_D1_CONFIGURATION = MatchingConfiguration(
    configuration_id=(
        "path-d1-investor-to-opportunity-scored-business"
    ),
    version=BASELINE_CONFIGURATION_VERSION,

    job=MatchingJob.INVESTOR_TO_OPPORTUNITY,
    path=ExecutionPath.D1,

    description=(
        "Investor evaluates an Investment Opportunity associated "
        "with an applicable scored Business."
    ),

    components=[
        ComponentRule(
            component=ComponentType.BUSINESS_TRUST,
            weight_rule=ComponentWeightRule(
                cold_start_weight=0.40,
                full_maturity_weight=0.35,
            ),
            allow_not_applicable=False,
            missing_policy=MissingApplicablePolicy.DEFER,
        ),

        ComponentRule(
            component=ComponentType.COMPATIBILITY,
            weight_rule=ComponentWeightRule(
                cold_start_weight=0.60,
                full_maturity_weight=0.50,
            ),
            allow_not_applicable=False,
            missing_policy=MissingApplicablePolicy.DEFER,
        ),

        ComponentRule(
            component=ComponentType.ADAPTIVE_EVIDENCE,
            weight_rule=ComponentWeightRule(
                cold_start_weight=0.00,
                full_maturity_weight=0.15,
            ),
            allow_not_applicable=True,
            missing_policy=MissingApplicablePolicy.DEFER,
        ),
    ],

    aggregation=_harmonic_aggregation(
        zero_component_policy=ZeroComponentPolicy.SCORE_ZERO,
    ),

    confidence=_default_confidence_rule(),

    reciprocity=ReciprocityRule(
        mode=ReciprocityMode.DIRECTIONAL_ONLY,
    ),

    score_bands=_baseline_score_bands(),
    mutual_fit_bands=_baseline_mutual_fit_bands(),

    metadata={
        "model_status": "provisional_deterministic_baseline",
        "trust_applicable": True,
        "opportunity_has_applicable_scored_business": True,
    },
)


# ============================================================
# PATH D2
# INVESTOR -> OPPORTUNITY WITHOUT APPLICABLE SCORED BUSINESS
# ============================================================

PATH_D2_CONFIGURATION = MatchingConfiguration(
    configuration_id=(
        "path-d2-investor-to-opportunity-no-scored-business"
    ),
    version=BASELINE_CONFIGURATION_VERSION,

    job=MatchingJob.INVESTOR_TO_OPPORTUNITY,
    path=ExecutionPath.D2,

    description=(
        "Investor evaluates an Investment Opportunity without "
        "an applicable scored Business."
    ),

    components=[
        ComponentRule(
            component=ComponentType.COMPATIBILITY,
            weight_rule=ComponentWeightRule(
                cold_start_weight=1.00,
                full_maturity_weight=0.85,
            ),
            allow_not_applicable=False,
            missing_policy=MissingApplicablePolicy.DEFER,
        ),

        ComponentRule(
            component=ComponentType.ADAPTIVE_EVIDENCE,
            weight_rule=ComponentWeightRule(
                cold_start_weight=0.00,
                full_maturity_weight=0.15,
            ),
            allow_not_applicable=True,
            missing_policy=MissingApplicablePolicy.DEFER,
        ),
    ],

    aggregation=_harmonic_aggregation(
        zero_component_policy=ZeroComponentPolicy.SCORE_ZERO,
    ),

    confidence=_default_confidence_rule(),

    reciprocity=ReciprocityRule(
        mode=ReciprocityMode.DIRECTIONAL_ONLY,
    ),

    score_bands=_baseline_score_bands(),
    mutual_fit_bands=_baseline_mutual_fit_bands(),

    metadata={
        "model_status": "provisional_deterministic_baseline",
        "trust_applicable": False,
        "opportunity_has_applicable_scored_business": False,
    },
)


# ============================================================
# PATH E
# INVESTOR -> FOUNDER / ENTREPRENEUR
# ============================================================

PATH_E_CONFIGURATION = MatchingConfiguration(
    configuration_id="path-e-investor-to-founder",
    version=BASELINE_CONFIGURATION_VERSION,

    job=MatchingJob.INVESTOR_TO_FOUNDER,
    path=ExecutionPath.E,

    description=(
        "Investor evaluates a Founder / Entrepreneur before an "
        "applicable scored Business Profile exists."
    ),

    relational_features=(
        _founder_investor_relational_features()
    ),

    components=[
        ComponentRule(
            component=ComponentType.COMPATIBILITY,
            weight_rule=ComponentWeightRule(
                cold_start_weight=1.00,
                full_maturity_weight=0.85,
            ),
            allow_not_applicable=False,
            missing_policy=MissingApplicablePolicy.DEFER,
        ),

        ComponentRule(
            component=ComponentType.ADAPTIVE_EVIDENCE,
            weight_rule=ComponentWeightRule(
                cold_start_weight=0.00,
                full_maturity_weight=0.15,
            ),
            allow_not_applicable=True,
            missing_policy=MissingApplicablePolicy.DEFER,
        ),
    ],

    aggregation=_harmonic_aggregation(
        zero_component_policy=ZeroComponentPolicy.SCORE_ZERO,
    ),

    confidence=_default_confidence_rule(),

    reciprocity=ReciprocityRule(
        mode=ReciprocityMode.RECIPROCAL,
        reverse_job=MatchingJob.FOUNDER_TO_INVESTOR,
        reverse_path=ExecutionPath.F,
        mutual_fit_method=MutualFitMethod.HARMONIC_MEAN,
    ),

    score_bands=_baseline_score_bands(),
    mutual_fit_bands=_baseline_mutual_fit_bands(),

    metadata={
        "model_status": "provisional_deterministic_baseline",
        "trust_applicable": False,
    },
)


# ============================================================
# PATH F
# FOUNDER / ENTREPRENEUR -> INVESTOR
# ============================================================

PATH_F_CONFIGURATION = MatchingConfiguration(
    configuration_id="path-f-founder-to-investor",
    version=BASELINE_CONFIGURATION_VERSION,

    job=MatchingJob.FOUNDER_TO_INVESTOR,
    path=ExecutionPath.F,

    description=(
        "Founder / Entrepreneur evaluates an Investor as a "
        "potential source of investment capital."
    ),


    relational_features=(
        _founder_investor_relational_features()
    ),

    components=[
        ComponentRule(
            component=ComponentType.COMPATIBILITY,
            weight_rule=ComponentWeightRule(
                cold_start_weight=1.00,
                full_maturity_weight=0.85,
            ),
            allow_not_applicable=False,
            missing_policy=MissingApplicablePolicy.DEFER,
        ),

        ComponentRule(
            component=ComponentType.ADAPTIVE_EVIDENCE,
            weight_rule=ComponentWeightRule(
                cold_start_weight=0.00,
                full_maturity_weight=0.15,
            ),
            allow_not_applicable=True,
            missing_policy=MissingApplicablePolicy.DEFER,
        ),
    ],

    aggregation=_harmonic_aggregation(
        zero_component_policy=ZeroComponentPolicy.SCORE_ZERO,
    ),

    confidence=_default_confidence_rule(),

    reciprocity=ReciprocityRule(
        mode=ReciprocityMode.RECIPROCAL,
        reverse_job=MatchingJob.INVESTOR_TO_FOUNDER,
        reverse_path=ExecutionPath.E,
        mutual_fit_method=MutualFitMethod.HARMONIC_MEAN,
    ),

    score_bands=_baseline_score_bands(),
    mutual_fit_bands=_baseline_mutual_fit_bands(),

    metadata={
        "model_status": "provisional_deterministic_baseline",
        "trust_applicable": False,
    },
)


# ============================================================
# BASELINE CONFIGURATION SET
# ============================================================

BASELINE_CONFIGURATIONS: tuple[MatchingConfiguration, ...] = (
    PATH_A_CONFIGURATION,
    PATH_B_CONFIGURATION,
    PATH_C_I_CONFIGURATION,
    PATH_C_IP_CONFIGURATION,
    PATH_D1_CONFIGURATION,
    PATH_D2_CONFIGURATION,
    PATH_E_CONFIGURATION,
    PATH_F_CONFIGURATION,
)


# ============================================================
# CONFIGURATION REGISTRY
# ============================================================

class ConfigurationRegistry:
    """
    Version-aware container for MatchingConfiguration objects.

    The active lookup key is:

        (MatchingJob, ExecutionPath)

    Path is included because some jobs share the same general
    directional MatchingJob but require different configurations.

    Example:

        Investor -> Opportunity

    may resolve to:

        D1
        or
        D2.
    """

    def __init__(
        self,
        configurations: Iterable[MatchingConfiguration] | None = None,
    ) -> None:

        self._configurations: dict[
            tuple[MatchingJob, ExecutionPath],
            MatchingConfiguration,
        ] = {}

        if configurations is not None:

            for configuration in configurations:
                self.register(configuration)

    # --------------------------------------------------------
    # REGISTER
    # --------------------------------------------------------

    def register(
        self,
        configuration: MatchingConfiguration,
        *,
        replace: bool = False,
    ) -> None:
        """
        Register one MatchingConfiguration.

        Duplicate Job / Path registrations are rejected unless
        replacement is explicitly requested.
        """

        key = (
            configuration.job,
            configuration.path,
        )

        if (
            key in self._configurations
            and not replace
        ):
            raise ValueError(
                "Configuration already registered for "
                f"job={configuration.job.value}, "
                f"path={configuration.path.value}."
            )

        self._configurations[key] = configuration

    # --------------------------------------------------------
    # GET
    # --------------------------------------------------------

    def get(
        self,
        job: MatchingJob,
        path: ExecutionPath,
    ) -> MatchingConfiguration:
        """
        Return the configuration for a Job / Path pair.
        """

        key = (
            job,
            path,
        )

        try:
            return self._configurations[key]

        except KeyError as exc:
            raise ConfigurationNotFoundError(
                "No MatchingConfiguration registered for "
                f"job={job.value}, "
                f"path={path.value}."
            ) from exc

    # --------------------------------------------------------
    # GET FROM RESOLVED JOB
    # --------------------------------------------------------

    def get_for_resolved_job(
        self,
        resolved_job: ResolvedMatchingJob,
    ) -> MatchingConfiguration:
        """
        Resolve configuration directly from DOM-003 output.
        """

        return self.get(
            job=resolved_job.job,
            path=resolved_job.path,
        )

    # --------------------------------------------------------
    # CONTAINS
    # --------------------------------------------------------

    def contains(
        self,
        job: MatchingJob,
        path: ExecutionPath,
    ) -> bool:
        """
        Return whether the registry contains the requested
        Job / Path configuration.
        """

        return (
            job,
            path,
        ) in self._configurations

    # --------------------------------------------------------
    # ALL CONFIGURATIONS
    # --------------------------------------------------------

    def all(
        self,
    ) -> tuple[MatchingConfiguration, ...]:
        """
        Return all currently registered configurations.
        """

        return tuple(
            self._configurations.values()
        )

    # --------------------------------------------------------
    # COUNT
    # --------------------------------------------------------

    def __len__(
        self,
    ) -> int:
        """
        Return the number of registered configurations.
        """

        return len(
            self._configurations
        )


# ============================================================
# DEFAULT MATCHING ENGINE REGISTRY
# ============================================================

DEFAULT_CONFIGURATION_REGISTRY = ConfigurationRegistry(
    BASELINE_CONFIGURATIONS
)