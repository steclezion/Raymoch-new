"""
Compatibility Feature Runtime
=============================

Purpose
-------
Constructs the six deterministic relationship-fit features from
already-resolved Business and Investor source state.

Architecture
------------

    ResolvedBusinessReferenceState
                +
    ResolvedInvestorReferenceState
                |
                v
       CompatibilityFeatureRuntime
                |
                +--> Sector Fit
                +--> Geographic Fit
                +--> Ticket Fit
                +--> Objective Fit
                +--> Instrument Fit
                +--> Stage Fit
                |
                v
       StandardizedValue[6]
                |
                v
       CompatibilityCalculator

Important
---------
This runtime does NOT:

    - query MySQL;
    - mutate source data;
    - perform account authorization;
    - calculate Trust;
    - calculate Historical Evidence;
    - calculate Adaptive Evidence;
    - invoke E1 or E2;
    - calculate the final Match Score.

Missing source information is never converted to zero.

A numerical zero is produced only by a relationship calculator
after valid resolved inputs have been supplied.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from matching_engine.inference.compatibility.sector_fit import (
    SectorFitCalculator,
    SectorFitInputs,
)

from matching_engine.inference.compatibility.geographic_fit import (
    GeographicContainmentResolver,
    GeographicFitCalculator,
    GeographicFitInputs,
)

from matching_engine.inference.compatibility.ticket_fit import (
    TicketFitCalculator,
    TicketFitInputs,
)

from matching_engine.inference.compatibility.objective_fit import (
    ObjectiveCompatibilityResolver,
    ObjectiveFitCalculator,
    ObjectiveFitInputs,
)

from matching_engine.inference.compatibility.instrument_fit import (
    InstrumentCompatibilityResolver,
    InstrumentFitCalculator,
    InstrumentFitInputs,
)

from matching_engine.inference.compatibility.stage_fit import (
    StageFitCalculator,
    StageFitInputs,
)

from matching_engine.inference.contracts import (
    StandardizedValue,
    StandardVariable,
    unavailable_value,
    unresolved_value,
)

from matching_engine.integration.reference_resolution import (
    ResolvedBusinessReferenceState,
    ResolvedInvestorReferenceState,
)

from matching_engine.config.models import (
    MatchingConfiguration,
)

from matching_engine.inference.compatibility.compatibility import (
    CompatibilityFeaturePolicy,
)

# FILE:
# matching_engine/integration/compatibility_runtime.py

from matching_engine.integration.ticket_currency_normalization import (
    ExchangeRateUnavailableError,
    TicketCurrencyNormalizationError,
    TicketCurrencyNormalizer,
)

# ============================================================
# RUNTIME CONSTANTS
# ============================================================

COMPATIBILITY_RUNTIME_PRODUCER = (
    "matching_engine.integration.compatibility_runtime"
)

COMPATIBILITY_RUNTIME_METHOD_VERSION = (
    "compatibility-runtime-v1"
)


# ------------------------------------------------------------
# Canonical source/taxonomy versions currently established by
# the live reference-resolution layer.
# ------------------------------------------------------------

SECTOR_TAXONOMY_VERSION = (
    "raymoch-sector-db-id-v1"
)

GEOGRAPHIC_TAXONOMY_VERSION = (
    "countries-all-iso3-v1"
)

STAGE_TAXONOMY_VERSION = (
    "raymoch-stage-code-v1"
)

INSTRUMENT_TAXONOMY_VERSION = (
    "raymoch-funding-instrument-code-v1"
)

OBJECTIVE_TAXONOMY_VERSION = (
    "funding-objective-v1"
)


# ------------------------------------------------------------
# Compatibility-map versions.
#
# No approved non-identical compatibility map currently exists
# in the live source system.
#
# Therefore the provisional production baseline is exact match
# only.
# ------------------------------------------------------------

OBJECTIVE_COMPATIBILITY_VERSION = (
    "objective-exact-match-v1"
)

INSTRUMENT_COMPATIBILITY_VERSION = (
    "instrument-exact-match-v1"
)


# ------------------------------------------------------------
# Ticket normalization.
#
# At this stage, directly comparable values require both sides
# to resolve to the same canonical currency code.
#
# FX normalization can later replace/extend this dependency.
# ------------------------------------------------------------

SAME_CURRENCY_NORMALIZATION_VERSION = (
    "same-currency-v1"
)


# ============================================================
# CONSERVATIVE BASELINE RESOLVERS
# ============================================================

class ExactGeographicContainmentResolver(
    GeographicContainmentResolver,
):
    """
    Conservative baseline geographic resolver.

    At the current integration stage both Business and Investor
    geography values are canonical country identifiers.

    Exact equality is therefore supported.

    Hierarchical country -> subregion -> region containment can
    later be supplied by the approved geographic taxonomy
    implementation without changing GeographicFitCalculator.
    """

    def is_contained_within(
        self,
        *,
        child_geography: str,
        parent_geography: str,
    ) -> bool:

        return (
            child_geography
            == parent_geography
        )


class ExactObjectiveCompatibilityResolver(
    ObjectiveCompatibilityResolver,
):
    """
    Conservative objective-compatibility baseline.

    No non-identical objective compatibility map currently
    exists in the production source system.
    """

    def is_compatible(
        self,
        *,
        business_objective: str,
        investor_objective: str,
    ) -> bool:

        return (
            business_objective
            == investor_objective
        )


class ExactInstrumentCompatibilityResolver(
    InstrumentCompatibilityResolver,
):
    """
    Conservative instrument-compatibility baseline.

    No approved non-identical instrument compatibility map
    currently exists in the production source system.
    """

    def is_compatible(
        self,
        *,
        business_instrument: str,
        investor_instrument: str,
    ) -> bool:

        return (
            business_instrument
            == investor_instrument
        )



# ============================================================
# CONFIGURATION -> COMPATIBILITY POLICY
# ============================================================

COMPATIBILITY_FEATURE_VARIABLES = frozenset(
    {
        StandardVariable.SECTOR_FIT_SCORE,
        StandardVariable.GEOGRAPHIC_FIT_SCORE,
        StandardVariable.TICKET_FIT_SCORE,
        StandardVariable.OBJECTIVE_FIT_SCORE,
        StandardVariable.INSTRUMENT_FIT_SCORE,
        StandardVariable.STAGE_FIT_SCORE,
    }
)


def build_compatibility_feature_policy(
    *,
    configuration: MatchingConfiguration,
) -> CompatibilityFeaturePolicy:
    """
    Derive the goal/path-specific Compatibility feature policy
    from the versioned MatchingConfiguration.

    CFG-002 remains the source of truth for relational-feature
    applicability.

    No separate hard-coded Compatibility feature registry is
    maintained here.
    """

    applicable_features: list[
        StandardVariable
    ] = []

    for rule in configuration.relational_features:

        if not rule.enabled:
            continue

        try:
            variable = StandardVariable(
                rule.feature_id
            )

        except ValueError as exc:
            raise ValueError(
                "Unknown relational feature configured "
                f"for Compatibility: "
                f"{rule.feature_id!r}."
            ) from exc

        if (
            variable
            not in COMPATIBILITY_FEATURE_VARIABLES
        ):
            raise ValueError(
                f"{rule.feature_id!r} is not a "
                "registered Compatibility feature."
            )

        applicable_features.append(
            variable
        )

    if not applicable_features:
        raise ValueError(
            "MatchingConfiguration contains no enabled "
            "Compatibility relational features."
        )

    return CompatibilityFeaturePolicy(
        applicable_features=tuple(
            applicable_features
        ),

        # ----------------------------------------------------
        # Conservative baseline:
        #
        # No unavailable applicable feature is silently
        # excluded until a path-specific policy explicitly
        # permits that behavior.
        # ----------------------------------------------------
        optional_excludable_features=(),

        policy_version=(
            f"{configuration.configuration_id}:"
            f"{configuration.version}"
        ),
    )


# ============================================================
# RUNTIME RESULT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class CompatibilityFeatureRuntimeResult:
    """
    Six standardized deterministic relationship features
    produced for one Business-Investor relationship.
    """

    company_id: int
    investor_id: int
    application_id: int

    values: tuple[
        StandardizedValue,
        ...
    ]

    def __post_init__(
        self,
    ) -> None:

        if len(self.values) != 6:
            raise ValueError(
                "CompatibilityFeatureRuntimeResult "
                "must contain exactly six feature values."
            )

        variables = tuple(
            value.variable
            for value in self.values
        )

        if len(set(variables)) != 6:
            raise ValueError(
                "Compatibility feature variables "
                "must be unique."
            )

    def as_mapping(
        self,
    ) -> Mapping[
        StandardVariable,
        StandardizedValue,
    ]:
        """
        Return the feature collection in the format consumed
        by CompatibilityCalculator.
        """

        return {
            value.variable: value
            for value in self.values
        }


# ============================================================
# COMPATIBILITY FEATURE RUNTIME
# ============================================================

class CompatibilityFeatureRuntime:
    """
    Production integration runtime for the six deterministic
    relationship-fit features.

    The runtime owns orchestration and source-state handling.

    Individual calculators continue to own their mathematics.
    """

    def __init__(
        self,
        *,
        geographic_containment_resolver: (
            GeographicContainmentResolver
            | None
        ) = None,
        objective_compatibility_resolver: (
            ObjectiveCompatibilityResolver
            | None
        ) = None,
        # FILE:
        # matching_engine/integration/compatibility_runtime.py
        #
        # LOCATION:
        # CompatibilityFeatureRuntime.__init__

        instrument_compatibility_resolver: (
            InstrumentCompatibilityResolver
            | None
        ) = None,

        ticket_currency_normalizer: (
            TicketCurrencyNormalizer
            | None
        ) = None,
        ) -> None:

        self._sector_calculator = (
            SectorFitCalculator()
        )

        self._geographic_calculator = (
            GeographicFitCalculator(
                containment_resolver=(
                    geographic_containment_resolver
                    or ExactGeographicContainmentResolver()
                )
            )
        )

        self._ticket_calculator = (
            TicketFitCalculator()
        )


        # FILE:
        # matching_engine/integration/compatibility_runtime.py
        #
        # LOCATION:
        # CompatibilityFeatureRuntime.__init__

        self._ticket_currency_normalizer = (
            ticket_currency_normalizer
        )

        self._objective_calculator = (
            ObjectiveFitCalculator(
                compatibility_resolver=(
                    objective_compatibility_resolver
                    or ExactObjectiveCompatibilityResolver()
                )
            )
        )

        self._instrument_calculator = (
            InstrumentFitCalculator(
                compatibility_resolver=(
                    instrument_compatibility_resolver
                    or ExactInstrumentCompatibilityResolver()
                )
            )
        )

        self._stage_calculator = (
            StageFitCalculator()
        )

    # ========================================================
    # PUBLIC EXECUTION
    # ========================================================

    def calculate(
        self,
        *,
        business: ResolvedBusinessReferenceState,
        investor: ResolvedInvestorReferenceState,
    ) -> CompatibilityFeatureRuntimeResult:
        """
        Produce the six standardized deterministic relationship
        features for one resolved Business-Investor pair.
        """

        metadata = {
            "application_id": (
                business.application_id
            ),
            "company_id": (
                business.company_id
            ),
            "investor_id": (
                investor.investor_id
            ),
        }

        sector_fit = (
            self._calculate_sector_fit(
                business=business,
                investor=investor,
                metadata=metadata,
            )
        )

        geographic_fit = (
            self._calculate_geographic_fit(
                business=business,
                investor=investor,
                metadata=metadata,
            )
        )

        ticket_fit = (
            self._calculate_ticket_fit(
                business=business,
                investor=investor,
                metadata=metadata,
            )
        )

        objective_fit = (
            self._calculate_objective_fit(
                business=business,
                investor=investor,
                metadata=metadata,
            )
        )

        instrument_fit = (
            self._calculate_instrument_fit(
                business=business,
                investor=investor,
                metadata=metadata,
            )
        )

        stage_fit = (
            self._calculate_stage_fit(
                business=business,
                investor=investor,
                metadata=metadata,
            )
        )

        return CompatibilityFeatureRuntimeResult(
            company_id=business.company_id,
            investor_id=investor.investor_id,
            application_id=business.application_id,
            values=(
                sector_fit,
                geographic_fit,
                ticket_fit,
                objective_fit,
                instrument_fit,
                stage_fit,
            ),
        )

    # ========================================================
    # SECTOR FIT
    # ========================================================

    def _calculate_sector_fit(
        self,
        *,
        business: ResolvedBusinessReferenceState,
        investor: ResolvedInvestorReferenceState,
        metadata: Mapping[str, object],
    ) -> StandardizedValue:

        variable = (
            StandardVariable.SECTOR_FIT_SCORE
        )

        if (
            business.unresolved_sector_value
            is not None
            or investor.unresolved_sector_ids
        ):

            return self._unresolved(
                variable=variable,
                reason=(
                    "SECTOR_REFERENCE_UNRESOLVED"
                ),
                metadata=metadata,
                source_version=(
                    SECTOR_TAXONOMY_VERSION
                ),
            )

        if (
            not business.sectors
            or not investor.sectors
        ):

            return self._unavailable(
                variable=variable,
                reason=(
                    "SECTOR_SOURCE_UNAVAILABLE"
                ),
                metadata=metadata,
                source_version=(
                    SECTOR_TAXONOMY_VERSION
                ),
            )

        return self._sector_calculator.calculate(
            inputs=SectorFitInputs(
                business_sectors=(
                    business.sectors
                ),
                investor_target_sectors=(
                    investor.sectors
                ),
                sector_taxonomy_version=(
                    SECTOR_TAXONOMY_VERSION
                ),
            ),
            metadata=metadata,
        )

    # ========================================================
    # GEOGRAPHIC FIT
    # ========================================================

    def _calculate_geographic_fit(
        self,
        *,
        business: ResolvedBusinessReferenceState,
        investor: ResolvedInvestorReferenceState,
        metadata: Mapping[str, object],
    ) -> StandardizedValue:

        variable = (
            StandardVariable.GEOGRAPHIC_FIT_SCORE
        )

        if (
            business.unresolved_country_ids
            or investor.unresolved_country_ids
        ):

            return self._unresolved(
                variable=variable,
                reason=(
                    "GEOGRAPHY_REFERENCE_UNRESOLVED"
                ),
                metadata=metadata,
                source_version=(
                    GEOGRAPHIC_TAXONOMY_VERSION
                ),
            )

        if (
            not business.target_geographies
            or not investor.target_geographies
        ):

            return self._unavailable(
                variable=variable,
                reason=(
                    "GEOGRAPHY_SOURCE_UNAVAILABLE"
                ),
                metadata=metadata,
                source_version=(
                    GEOGRAPHIC_TAXONOMY_VERSION
                ),
            )

        return (
            self._geographic_calculator
            .calculate(
                inputs=GeographicFitInputs(
                    business_geographies=(
                        business
                        .target_geographies
                    ),
                    investor_target_geographies=(
                        investor
                        .target_geographies
                    ),
                    geographic_taxonomy_version=(
                        GEOGRAPHIC_TAXONOMY_VERSION
                    ),
                ),
                metadata=metadata,
            )
        )

    # ========================================================
    # TICKET FIT
    # ========================================================

    def _calculate_ticket_fit(
        self,
        *,
        business: ResolvedBusinessReferenceState,
        investor: ResolvedInvestorReferenceState,
        metadata: Mapping[str, object],
    ) -> StandardizedValue:

        variable = (
            StandardVariable.TICKET_FIT_SCORE
        )

        # ----------------------------------------------------
        # Source references exist but cannot be resolved.
        # ----------------------------------------------------

        if (
            business
            .unresolved_ticket_currency_id
            is not None
            or investor
            .unresolved_ticket_currency_id
            is not None
        ):

            return self._unresolved(
                variable=variable,
                reason=(
                    "TICKET_CURRENCY_UNRESOLVED"
                ),
                metadata={
                    **metadata,
                    "business_currency_id": (
                        business
                        .ticket_currency_id
                    ),
                    "investor_currency_id": (
                        investor
                        .ticket_currency_id
                    ),
                },
            )

        # ----------------------------------------------------
        # Required ticket amounts or currency are absent.
        # ----------------------------------------------------

        if (
            business.ticket_min is None
            or business.ticket_max is None
            or investor.ticket_min is None
            or investor.ticket_max is None
            or business.ticket_currency is None
            or investor.ticket_currency is None
        ):

            return self._unavailable(
                variable=variable,
                reason=(
                    "TICKET_SOURCE_UNAVAILABLE"
                ),
                metadata=metadata,
            )

        # ----------------------------------------------------
        # Both currencies resolve, but amounts are not yet
        # comparable because FX normalization has not been
        # performed.
        # ----------------------------------------------------

        # FILE:
        # matching_engine/integration/compatibility_runtime.py
        #
        # LOCATION:
        # CompatibilityFeatureRuntime._calculate_ticket_fit()

        if (
            business.ticket_currency
            != investor.ticket_currency
        ):

            # ----------------------------------------------------
            # Cross-currency values require an explicitly supplied
            # monetary normalizer.
            #
            # The default runtime remains conservative when no FX
            # normalizer has been connected.
            # ----------------------------------------------------

            if self._ticket_currency_normalizer is None:

                return self._unresolved(
                    variable=variable,
                    reason=(
                        "FX_NORMALIZATION_REQUIRED"
                    ),
                    metadata={
                        **metadata,
                        "business_currency": (
                            business.ticket_currency
                        ),
                        "investor_currency": (
                            investor.ticket_currency
                        ),
                    },
                )

            try:
                normalized = (
                    self._ticket_currency_normalizer
                    .normalize(
                        business_ticket_min=(
                            business.ticket_min
                        ),
                        business_ticket_max=(
                            business.ticket_max
                        ),
                        business_currency=(
                            business.ticket_currency
                        ),
                        investor_ticket_min=(
                            investor.ticket_min
                        ),
                        investor_ticket_max=(
                            investor.ticket_max
                        ),
                        investor_currency=(
                            investor.ticket_currency
                        ),
                    )
                )

            except ExchangeRateUnavailableError:

                return self._unresolved(
                    variable=variable,
                    reason="FX_RATE_UNAVAILABLE",
                    metadata={
                        **metadata,
                        "business_currency": (
                            business.ticket_currency
                        ),
                        "investor_currency": (
                            investor.ticket_currency
                        ),
                    },
                )

            except TicketCurrencyNormalizationError:

                return self._unresolved(
                    variable=variable,
                    reason="FX_NORMALIZATION_FAILED",
                    metadata={
                        **metadata,
                        "business_currency": (
                            business.ticket_currency
                        ),
                        "investor_currency": (
                            investor.ticket_currency
                        ),
                    },
                )

            return self._ticket_calculator.calculate(
                inputs=TicketFitInputs(
                    business_ticket_min=float(
                        normalized.business_ticket_min
                    ),
                    business_ticket_max=float(
                        normalized.business_ticket_max
                    ),
                    investor_ticket_min=float(
                        normalized.investor_ticket_min
                    ),
                    investor_ticket_max=float(
                        normalized.investor_ticket_max
                    ),
                    normalization_version=(
                        normalized.normalization_version
                    ),
                ),
                metadata={
                    **metadata,
                    "common_currency": (
                        normalized.common_currency
                    ),
                    "business_original_currency": (
                        normalized.business_original_currency
                    ),
                    "investor_original_currency": (
                        normalized.investor_original_currency
                    ),
                    "exchange_rate": float(
                        normalized.applied_rate
                    ),
                    "exchange_rate_source": (
                        normalized.exchange_rate_source
                    ),
                    "exchange_rate_source_version": (
                        normalized
                        .exchange_rate_source_version
                    ),
                    "exchange_rate_timestamp": (
                        normalized
                        .exchange_rate_timestamp
                        .isoformat()
                    ),
                },
            )

            normalized = (
                self._ticket_currency_normalizer.normalize(
                    business_ticket_min=business.ticket_min,
                    business_ticket_max=business.ticket_max,
                    business_currency=business.ticket_currency,
                    investor_ticket_min=investor.ticket_min,
                    investor_ticket_max=investor.ticket_max,
                    investor_currency=investor.ticket_currency,
                )
            )

            return self._ticket_calculator.calculate(
                inputs=TicketFitInputs(
                    business_ticket_min=float(
                        normalized.business_ticket_min
                    ),
                    business_ticket_max=float(
                        normalized.business_ticket_max
                    ),
                    investor_ticket_min=float(
                        normalized.investor_ticket_min
                    ),
                    investor_ticket_max=float(
                        normalized.investor_ticket_max
                    ),
                    normalization_version=(
                        normalized.normalization_version
                    ),
                ),
                metadata={
                    **metadata,
                    "common_currency": normalized.common_currency,
                    "exchange_rate_source": (
                        normalized.exchange_rate_source
                    ),
                    "exchange_rate_timestamp": (
                        normalized.exchange_rate_timestamp
                    ),
                },
            )

        # ----------------------------------------------------
        # Same canonical currency.
        # No FX conversion is required.
        # ----------------------------------------------------

        return self._ticket_calculator.calculate(
            inputs=TicketFitInputs(
                business_ticket_min=float(
                    business.ticket_min
                ),
                business_ticket_max=float(
                    business.ticket_max
                ),
                investor_ticket_min=float(
                    investor.ticket_min
                ),
                investor_ticket_max=float(
                    investor.ticket_max
                ),
                normalization_version=(
                    SAME_CURRENCY_NORMALIZATION_VERSION
                ),
            ),
            metadata={
                **metadata,
                "common_currency": (
                    business.ticket_currency
                ),
            },
        )

    # ========================================================
    # OBJECTIVE FIT
    # ========================================================

    def _calculate_objective_fit(
        self,
        *,
        business: ResolvedBusinessReferenceState,
        investor: ResolvedInvestorReferenceState,
        metadata: Mapping[str, object],
    ) -> StandardizedValue:

        variable = (
            StandardVariable.OBJECTIVE_FIT_SCORE
        )

        # ----------------------------------------------------
        # Business free-text objective exists, but it has not
        # been mapped to the canonical funding-objective
        # taxonomy.
        # ----------------------------------------------------

        if (
            business
            .unresolved_project_objective_text
            is not None
            or investor.unresolved_objective_ids
        ):

            return self._unresolved(
                variable=variable,
                reason=(
                    "OBJECTIVE_REFERENCE_UNRESOLVED"
                ),
                metadata=metadata,
                source_version=(
                    OBJECTIVE_TAXONOMY_VERSION
                ),
            )

        if (
            not business
            .canonical_funding_objectives
            or not investor
            .supported_objectives
        ):

            return self._unavailable(
                variable=variable,
                reason=(
                    "OBJECTIVE_SOURCE_UNAVAILABLE"
                ),
                metadata=metadata,
                source_version=(
                    OBJECTIVE_TAXONOMY_VERSION
                ),
            )

        # ----------------------------------------------------
        # Investor objective references already preserve
        # taxonomy versions.
        #
        # When populated, every resolved Investor objective
        # must belong to the same approved taxonomy used here.
        # ----------------------------------------------------

        if (
            investor.objective_taxonomy_versions
            and any(
                version
                != OBJECTIVE_TAXONOMY_VERSION
                for version
                in investor
                .objective_taxonomy_versions
            )
        ):

            return self._unresolved(
                variable=variable,
                reason=(
                    "OBJECTIVE_TAXONOMY_VERSION_MISMATCH"
                ),
                metadata=metadata,
                source_version=(
                    OBJECTIVE_TAXONOMY_VERSION
                ),
            )

        return self._objective_calculator.calculate(
            inputs=ObjectiveFitInputs(
                business_funding_objectives=(
                    business
                    .canonical_funding_objectives
                ),
                investor_supported_objectives=(
                    investor
                    .supported_objectives
                ),
                objective_taxonomy_version=(
                    OBJECTIVE_TAXONOMY_VERSION
                ),
                objective_compatibility_version=(
                    OBJECTIVE_COMPATIBILITY_VERSION
                ),
            ),
            metadata=metadata,
        )

    # ========================================================
    # INSTRUMENT FIT
    # ========================================================

    def _calculate_instrument_fit(
        self,
        *,
        business: ResolvedBusinessReferenceState,
        investor: ResolvedInvestorReferenceState,
        metadata: Mapping[str, object],
    ) -> StandardizedValue:

        variable = (
            StandardVariable.INSTRUMENT_FIT_SCORE
        )

        if (
            business
            .unresolved_funding_instrument_ids
            or investor
            .unresolved_funding_instrument_ids
        ):

            return self._unresolved(
                variable=variable,
                reason=(
                    "INSTRUMENT_REFERENCE_UNRESOLVED"
                ),
                metadata=metadata,
                source_version=(
                    INSTRUMENT_TAXONOMY_VERSION
                ),
            )

        if (
            not business.accepted_instruments
            or not investor.funding_instruments
        ):

            return self._unavailable(
                variable=variable,
                reason=(
                    "INSTRUMENT_SOURCE_UNAVAILABLE"
                ),
                metadata=metadata,
                source_version=(
                    INSTRUMENT_TAXONOMY_VERSION
                ),
            )

        return (
            self._instrument_calculator
            .calculate(
                inputs=InstrumentFitInputs(
                    business_accepted_instruments=(
                        business
                        .accepted_instruments
                    ),
                    investor_offered_instruments=(
                        investor
                        .funding_instruments
                    ),
                    instrument_taxonomy_version=(
                        INSTRUMENT_TAXONOMY_VERSION
                    ),
                    instrument_compatibility_version=(
                        INSTRUMENT_COMPATIBILITY_VERSION
                    ),
                ),
                metadata=metadata,
            )
        )

    # ========================================================
    # STAGE FIT
    # ========================================================

    def _calculate_stage_fit(
        self,
        *,
        business: ResolvedBusinessReferenceState,
        investor: ResolvedInvestorReferenceState,
        metadata: Mapping[str, object],
    ) -> StandardizedValue:

        variable = (
            StandardVariable.STAGE_FIT_SCORE
        )

        if (
            business.unresolved_stage_value
            is not None
            or investor.unresolved_stage_ids
        ):

            return self._unresolved(
                variable=variable,
                reason=(
                    "STAGE_REFERENCE_UNRESOLVED"
                ),
                metadata=metadata,
                source_version=(
                    STAGE_TAXONOMY_VERSION
                ),
            )

        if (
            business.current_stage is None
            or not investor.target_stages
        ):

            return self._unavailable(
                variable=variable,
                reason=(
                    "STAGE_SOURCE_UNAVAILABLE"
                ),
                metadata=metadata,
                source_version=(
                    STAGE_TAXONOMY_VERSION
                ),
            )

        return self._stage_calculator.calculate(
            inputs=StageFitInputs(
                business_current_stage=(
                    business.current_stage
                ),
                investor_target_stages=(
                    investor.target_stages
                ),
                stage_taxonomy_version=(
                    STAGE_TAXONOMY_VERSION
                ),
            ),
            metadata=metadata,
        )

    # ========================================================
    # STATE CONSTRUCTORS
    # ========================================================

    @staticmethod
    def _unavailable(
        *,
        variable: StandardVariable,
        reason: str,
        metadata: Mapping[str, object],
        source_version: str | None = None,
    ) -> StandardizedValue:

        result_metadata = dict(
            metadata
        )

        result_metadata[
            "reason"
        ] = reason

        return unavailable_value(
            variable=variable,
            producer=(
                COMPATIBILITY_RUNTIME_PRODUCER
            ),
            method_version=(
                COMPATIBILITY_RUNTIME_METHOD_VERSION
            ),
            source_version=source_version,
            metadata=result_metadata,
        )

    @staticmethod
    def _unresolved(
        *,
        variable: StandardVariable,
        reason: str,
        metadata: Mapping[str, object],
        source_version: str | None = None,
    ) -> StandardizedValue:

        result_metadata = dict(
            metadata
        )

        result_metadata[
            "reason"
        ] = reason

        return unresolved_value(
            variable=variable,
            producer=(
                COMPATIBILITY_RUNTIME_PRODUCER
            ),
            method_version=(
                COMPATIBILITY_RUNTIME_METHOD_VERSION
            ),
            source_version=source_version,
            metadata=result_metadata,
        )