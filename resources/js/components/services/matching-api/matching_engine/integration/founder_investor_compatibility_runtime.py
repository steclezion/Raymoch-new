"""
Founder / Investor Compatibility Feature Runtime
================================================

Purpose
-------
Construct the six deterministic relationship-fit features for a
Founder / Entrepreneur <-> Investor relationship.

The Founder remains a Founder. No Business entity is fabricated.

This runtime reuses the existing approved compatibility calculators:

    Sector Fit
    Geographic Fit
    Ticket Fit
    Objective Fit
    Instrument Fit
    Stage Fit

It does NOT:

    - query MySQL;
    - mutate source data;
    - calculate CTI / ATS;
    - create Business Trust;
    - calculate Adaptive Evidence;
    - invoke E1 / E2;
    - calculate the final Match Score.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


# ============================================================
# STANDARDIZED CONTRACTS
# ============================================================

from matching_engine.inference.contracts import (
    StandardizedValue,
    StandardVariable,
    unavailable_value,
    unresolved_value,
)


# ============================================================
# EXISTING COMPATIBILITY CALCULATORS
# ============================================================

from matching_engine.inference.compatibility.sector_fit import (
    SectorFitCalculator,
    SectorFitInputs,
)

from matching_engine.inference.compatibility.geographic_fit import (
    GeographicFitCalculator,
    GeographicFitInputs,
)

from matching_engine.inference.compatibility.ticket_fit import (
    TicketFitCalculator,
    TicketFitInputs,
)

from matching_engine.inference.compatibility.objective_fit import (
    ObjectiveFitCalculator,
    ObjectiveFitInputs,
)

from matching_engine.inference.compatibility.instrument_fit import (
    InstrumentFitCalculator,
    InstrumentFitInputs,
)

from matching_engine.inference.compatibility.stage_fit import (
    StageFitCalculator,
    StageFitInputs,
)


# ============================================================
# EXISTING RUNTIME POLICIES / TAXONOMY VERSIONS
# ============================================================

from matching_engine.integration.compatibility_runtime import (
    ExactGeographicContainmentResolver,
    ExactInstrumentCompatibilityResolver,
    ExactObjectiveCompatibilityResolver,
    GEOGRAPHIC_TAXONOMY_VERSION,
    INSTRUMENT_COMPATIBILITY_VERSION,
    INSTRUMENT_TAXONOMY_VERSION,
    OBJECTIVE_COMPATIBILITY_VERSION,
    OBJECTIVE_TAXONOMY_VERSION,
    SAME_CURRENCY_NORMALIZATION_VERSION,
    SECTOR_TAXONOMY_VERSION,
    STAGE_TAXONOMY_VERSION,
)


# ============================================================
# RESOLVED SOURCE STATE
# ============================================================

from matching_engine.integration.founder_reference_resolution import (
    ResolvedFounderReferenceState,
)

from matching_engine.integration.reference_resolution import (
    ResolvedInvestorReferenceState,
)


# ============================================================
# RUNTIME IDENTITY
# ============================================================

FOUNDER_INVESTOR_COMPATIBILITY_PRODUCER = (
    "matching_engine.integration."
    "founder_investor_compatibility_runtime"
)

FOUNDER_INVESTOR_COMPATIBILITY_VERSION = (
    "founder-investor-compatibility-runtime-v1"
)


# ============================================================
# RESULT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class FounderInvestorCompatibilityFeatureResult:
    """
    Six standardized relational features for one persisted
    Founder / Investor pair.
    """

    founder_id: int
    investor_id: int
    application_id: int

    values: tuple[
        StandardizedValue,
        ...,
    ]

    def __post_init__(
        self,
    ) -> None:

        if self.founder_id <= 0:
            raise ValueError(
                "founder_id must be positive."
            )

        if self.investor_id <= 0:
            raise ValueError(
                "investor_id must be positive."
            )

        if self.application_id <= 0:
            raise ValueError(
                "application_id must be positive."
            )

        if len(self.values) != 6:
            raise ValueError(
                "Founder / Investor Compatibility result "
                "must contain exactly six feature values."
            )

        variables = tuple(
            value.variable
            for value in self.values
        )

        if len(set(variables)) != 6:
            raise ValueError(
                "Founder / Investor Compatibility feature "
                "variables must be unique."
            )

    def as_mapping(
        self,
    ) -> Mapping[
        StandardVariable,
        StandardizedValue,
    ]:

        return {
            value.variable: value
            for value in self.values
        }


# ============================================================
# FEATURE RUNTIME
# ============================================================

class FounderInvestorCompatibilityRuntime:
    """
    Calculate six deterministic Founder / Investor
    relationship-fit features.

    Directional Match Score semantics remain outside this
    component.

    Path E and Path F may therefore consume the same relational
    source pair while independently applying their own
    directional configuration and Match Score construction.
    """

    def __init__(
        self,
    ) -> None:

        self._sector_calculator = (
            SectorFitCalculator()
        )

        self._geographic_calculator = (
            GeographicFitCalculator(
                containment_resolver=(
                    ExactGeographicContainmentResolver()
                )
            )
        )

        self._ticket_calculator = (
            TicketFitCalculator()
        )

        self._objective_calculator = (
            ObjectiveFitCalculator(
                compatibility_resolver=(
                    ExactObjectiveCompatibilityResolver()
                )
            )
        )

        self._instrument_calculator = (
            InstrumentFitCalculator(
                compatibility_resolver=(
                    ExactInstrumentCompatibilityResolver()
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
        founder: ResolvedFounderReferenceState,
        investor: ResolvedInvestorReferenceState,
    ) -> FounderInvestorCompatibilityFeatureResult:

        if not isinstance(
            founder,
            ResolvedFounderReferenceState,
        ):
            raise TypeError(
                "founder must be a "
                "ResolvedFounderReferenceState."
            )

        if not isinstance(
            investor,
            ResolvedInvestorReferenceState,
        ):
            raise TypeError(
                "investor must be a "
                "ResolvedInvestorReferenceState."
            )

        metadata = {
            "application_id": (
                founder.application_id
            ),
            "founder_id": (
                founder.founder_id
            ),
            "investor_id": (
                investor.investor_id
            ),
        }

        sector_fit = (
            self._calculate_sector_fit(
                founder=founder,
                investor=investor,
                metadata=metadata,
            )
        )

        geographic_fit = (
            self._calculate_geographic_fit(
                founder=founder,
                investor=investor,
                metadata=metadata,
            )
        )

        ticket_fit = (
            self._calculate_ticket_fit(
                founder=founder,
                investor=investor,
                metadata=metadata,
            )
        )

        objective_fit = (
            self._calculate_objective_fit(
                founder=founder,
                investor=investor,
                metadata=metadata,
            )
        )

        instrument_fit = (
            self._calculate_instrument_fit(
                founder=founder,
                investor=investor,
                metadata=metadata,
            )
        )

        stage_fit = (
            self._calculate_stage_fit(
                founder=founder,
                investor=investor,
                metadata=metadata,
            )
        )

        return (
            FounderInvestorCompatibilityFeatureResult(
                founder_id=founder.founder_id,
                investor_id=investor.investor_id,
                application_id=(
                    founder.application_id
                ),
                values=(
                    sector_fit,
                    geographic_fit,
                    ticket_fit,
                    objective_fit,
                    instrument_fit,
                    stage_fit,
                ),
            )
        )

    # ========================================================
    # SECTOR FIT
    # ========================================================

    def _calculate_sector_fit(
        self,
        *,
        founder: ResolvedFounderReferenceState,
        investor: ResolvedInvestorReferenceState,
        metadata: Mapping[str, object],
    ) -> StandardizedValue:

        variable = (
            StandardVariable.SECTOR_FIT_SCORE
        )

        if (
            founder.unresolved_sector_ids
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
            not founder.sectors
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
                    founder.sectors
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
        founder: ResolvedFounderReferenceState,
        investor: ResolvedInvestorReferenceState,
        metadata: Mapping[str, object],
    ) -> StandardizedValue:

        variable = (
            StandardVariable
            .GEOGRAPHIC_FIT_SCORE
        )

        if (
            founder.unresolved_country_ids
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
            not founder.target_geographies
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
                        founder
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
        founder: ResolvedFounderReferenceState,
        investor: ResolvedInvestorReferenceState,
        metadata: Mapping[str, object],
    ) -> StandardizedValue:

        variable = (
            StandardVariable.TICKET_FIT_SCORE
        )

        if (
            founder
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
                    "founder_currency_id": (
                        founder
                        .ticket_currency_id
                    ),
                    "investor_currency_id": (
                        investor
                        .ticket_currency_id
                    ),
                },
            )

        if (
            founder.ticket_min is None
            or founder.ticket_max is None
            or investor.ticket_min is None
            or investor.ticket_max is None
            or founder.ticket_currency is None
            or investor.ticket_currency is None
        ):
            return self._unavailable(
                variable=variable,
                reason=(
                    "TICKET_SOURCE_UNAVAILABLE"
                ),
                metadata=metadata,
            )

        if (
            founder.ticket_currency
            != investor.ticket_currency
        ):
            return self._unresolved(
                variable=variable,
                reason=(
                    "FX_NORMALIZATION_REQUIRED"
                ),
                metadata={
                    **metadata,
                    "founder_currency": (
                        founder
                        .ticket_currency
                    ),
                    "investor_currency": (
                        investor
                        .ticket_currency
                    ),
                },
            )

        return self._ticket_calculator.calculate(
            inputs=TicketFitInputs(
                business_ticket_min=float(
                    founder.ticket_min
                ),
                business_ticket_max=float(
                    founder.ticket_max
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
                    founder.ticket_currency
                ),
            },
        )

    # ========================================================
    # OBJECTIVE FIT
    # ========================================================

    def _calculate_objective_fit(
        self,
        *,
        founder: ResolvedFounderReferenceState,
        investor: ResolvedInvestorReferenceState,
        metadata: Mapping[str, object],
    ) -> StandardizedValue:

        variable = (
            StandardVariable
            .OBJECTIVE_FIT_SCORE
        )

        if (
            founder.unresolved_objective_ids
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

        # Founder project_objective may currently exist only
        # as narrative text. It must not be silently converted
        # into a canonical funding objective.
        if (
            founder.project_objective_text
            and not founder
            .canonical_funding_objectives
        ):
            return self._unresolved(
                variable=variable,
                reason=(
                    "FOUNDER_OBJECTIVE_NOT_CANONICALIZED"
                ),
                metadata=metadata,
                source_version=(
                    OBJECTIVE_TAXONOMY_VERSION
                ),
            )

        if (
            not founder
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

        if (
            investor
            .objective_taxonomy_versions
            and any(
                version
                != OBJECTIVE_TAXONOMY_VERSION
                for version in (
                    investor
                    .objective_taxonomy_versions
                )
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

        return (
            self._objective_calculator
            .calculate(
                inputs=ObjectiveFitInputs(
                    business_funding_objectives=(
                        founder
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
        )

    # ========================================================
    # INSTRUMENT FIT
    # ========================================================

    def _calculate_instrument_fit(
        self,
        *,
        founder: ResolvedFounderReferenceState,
        investor: ResolvedInvestorReferenceState,
        metadata: Mapping[str, object],
    ) -> StandardizedValue:

        variable = (
            StandardVariable
            .INSTRUMENT_FIT_SCORE
        )

        if (
            founder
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
            not founder.accepted_instruments
            or not investor
            .funding_instruments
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
                        founder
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
        founder: ResolvedFounderReferenceState,
        investor: ResolvedInvestorReferenceState,
        metadata: Mapping[str, object],
    ) -> StandardizedValue:

        variable = (
            StandardVariable.STAGE_FIT_SCORE
        )

        if (
            founder.unresolved_stage_id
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
            founder.current_stage is None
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
                    founder.current_stage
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
    # STANDARDIZED MISSING-STATE CONSTRUCTORS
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
                FOUNDER_INVESTOR_COMPATIBILITY_PRODUCER
            ),
            method_version=(
                FOUNDER_INVESTOR_COMPATIBILITY_VERSION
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
                FOUNDER_INVESTOR_COMPATIBILITY_PRODUCER
            ),
            method_version=(
                FOUNDER_INVESTOR_COMPATIBILITY_VERSION
            ),
            source_version=source_version,
            metadata=result_metadata,
        )


DEFAULT_FOUNDER_INVESTOR_COMPATIBILITY_RUNTIME = (
    FounderInvestorCompatibilityRuntime()
)


__all__ = [
    "FounderInvestorCompatibilityFeatureResult",
    "FounderInvestorCompatibilityRuntime",
    "DEFAULT_FOUNDER_INVESTOR_COMPATIBILITY_RUNTIME",
]
