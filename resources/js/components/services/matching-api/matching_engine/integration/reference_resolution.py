"""
Reference Resolution
====================

Purpose
-------
Defines the read-only reference-data contracts used to resolve raw
Raymoch database identifiers into canonical matching identifiers.

Architecture
------------

    Raw source identifiers
            ↓
    ReferenceDataRepository
            ↓
    Reference records
            ↓
    Reference Resolution
            ↓
    Canonical identifiers
            ↓
    Relationship Fit Inputs

Important
---------
This module does NOT:

    - query MySQL;
    - modify reference tables;
    - calculate relationship-fit scores;
    - calculate Compatibility;
    - normalize exchange rates;
    - invoke E1 or E2;
    - calculate a Match Score.

Reference retrieval != reference resolution != inference.
"""

from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional, Protocol

from matching_engine.application.business_inputs import (
    AMOUNT_MODE_RANGE,
    AMOUNT_MODE_SPECIFIC,
    BusinessMatchingInputRecord,
)

from matching_engine.integration.business_source import (
    BusinessProfileSourceRecord,
)

from matching_engine.integration.investor_source import (
    InvestorProfileSourceRecord,
)


# ============================================================
# REFERENCE RECORDS
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class SectorReferenceRecord:
    """
    Canonical Sector reference state.

    The current Raymoch `sectors` table does not expose a
    separate canonical code, so the authoritative database ID
    remains part of the canonical identity.
    """

    sector_id: int
    title: str
    description: Optional[str]


@dataclass(
    frozen=True,
    slots=True,
)
class GeographyReferenceRecord:
    """
    Canonical country/geography reference state from
    `countries_all`.
    """

    country_id: int

    name: str

    iso3: Optional[str]
    iso2: Optional[str]

    region: Optional[str]
    subregion: Optional[str]

    status: int


@dataclass(
    frozen=True,
    slots=True,
)
class StageReferenceRecord:
    """
    Canonical Business-stage reference state.
    """

    stage_id: int
    code: str
    name: str
    description: Optional[str]


@dataclass(
    frozen=True,
    slots=True,
)
class FundingInstrumentReferenceRecord:
    """
    Canonical funding-instrument reference state.
    """

    funding_instrument_id: int
    code: str
    name: str
    description: Optional[str]
    is_active: bool


@dataclass(
    frozen=True,
    slots=True,
)
class FundingObjectiveReferenceRecord:
    """
    Canonical funding-objective reference state.

    Funding objectives provide their own explicit taxonomy
    version in the authoritative reference table.
    """

    objective_id: int
    code: str
    name: str
    description: Optional[str]

    taxonomy_version: str

    is_active: bool


@dataclass(
    frozen=True,
    slots=True,
)
class CurrencyReferenceRecord:
    """
    Canonical ticket-currency reference state.

    A row may exist without a usable currency code. Such a row
    remains a valid source record but cannot be treated as a
    resolved monetary currency.
    """

    currency_id: int

    name: str
    country_name: str

    code: Optional[str]
    description: Optional[str]


# ============================================================
# CANONICAL IDENTIFIER HELPERS
# ============================================================

def canonical_sector_identifier(
    record: SectorReferenceRecord,
) -> str:
    """
    Resolve one Sector reference record to its canonical
    matching identifier.

    The Sector table currently has no canonical code column.
    Therefore the authoritative primary key is preserved in
    the canonical identifier.
    """

    return f"sector:{record.sector_id}"


def canonical_geography_identifier(
    record: GeographyReferenceRecord,
) -> Optional[str]:
    """
    Resolve one country to its canonical country identifier.

    ISO-3 is preferred because it is stable and unambiguous.
    """

    if (
        record.iso3 is None
        or not record.iso3.strip()
    ):
        return None

    return f"country:{record.iso3.strip().upper()}"


def canonical_stage_identifier(
    record: StageReferenceRecord,
) -> Optional[str]:
    """
    Resolve one Business stage to its canonical stage code.
    """

    if not record.code.strip():
        return None

    return record.code.strip()


def canonical_instrument_identifier(
    record: FundingInstrumentReferenceRecord,
) -> Optional[str]:
    """
    Resolve one funding instrument to its canonical code.
    """

    if not record.code.strip():
        return None

    return record.code.strip()


def canonical_objective_identifier(
    record: FundingObjectiveReferenceRecord,
) -> Optional[str]:
    """
    Resolve one funding objective to its canonical code.
    """

    if not record.code.strip():
        return None

    return record.code.strip()


def canonical_currency_identifier(
    record: CurrencyReferenceRecord,
) -> Optional[str]:
    """
    Resolve one ticket currency to its canonical currency code.

    Rows whose code is NULL or blank remain unresolved.
    """

    if (
        record.code is None
        or not record.code.strip()
    ):
        return None

    return record.code.strip().upper()




# ============================================================
# REFERENCE DATA READER CONTRACT
# ============================================================

class ReferenceDataReader(Protocol):
    """
    Read-only dependency contract used by reference resolution.

    Infrastructure repositories may satisfy this protocol
    without the integration layer depending directly on
    infrastructure implementations.
    """

    def get_sector_by_id(
        self,
        sector_id: int,
    ) -> Optional[SectorReferenceRecord]:
        ...

    def get_country_by_id(
        self,
        country_id: int,
    ) -> Optional[GeographyReferenceRecord]:
        ...

    def get_stage_by_id(
        self,
        stage_id: int,
    ) -> Optional[StageReferenceRecord]:
        ...

    def get_funding_instrument_by_id(
        self,
        funding_instrument_id: int,
    ) -> Optional[FundingInstrumentReferenceRecord]:
        ...

    def get_funding_objective_by_id(
        self,
        objective_id: int,
    ) -> Optional[FundingObjectiveReferenceRecord]:
        ...

    def get_currency_by_id(
        self,
        currency_id: int,
    ) -> Optional[CurrencyReferenceRecord]:
        ...

    def get_sector_by_title(
        self,
        title: str,
    ) -> Optional[SectorReferenceRecord]:
        ...

    def get_stage_by_value(
        self,
        value: str,
    ) -> Optional[StageReferenceRecord]:
        ...


# ============================================================
# RESOLVED INVESTOR REFERENCE STATE
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class ResolvedInvestorReferenceState:
    """
    Canonically resolved Investor source state.

    This object remains upstream of relationship inference.

    Empty source collections remain empty.

    Source identifiers that exist but cannot be resolved are
    preserved separately so that downstream logic can
    distinguish:

        source absent
            from
        source present but unresolved.
    """

    investor_id: int

    sectors: tuple[str, ...]
    target_geographies: tuple[str, ...]
    target_stages: tuple[str, ...]
    funding_instruments: tuple[str, ...]
    supported_objectives: tuple[str, ...]

    objective_taxonomy_versions: tuple[str, ...]

    ticket_min: Optional[Decimal]
    ticket_max: Optional[Decimal]

    ticket_currency_id: Optional[int]
    ticket_currency: Optional[str]

    target_industry_ids: tuple[int, ...]

    unresolved_sector_ids: tuple[int, ...] = ()
    unresolved_country_ids: tuple[int, ...] = ()
    unresolved_stage_ids: tuple[int, ...] = ()
    unresolved_funding_instrument_ids: tuple[int, ...] = ()
    unresolved_objective_ids: tuple[int, ...] = ()

    unresolved_ticket_currency_id: Optional[int] = None


# ============================================================
# INVESTOR REFERENCE RESOLVER
# ============================================================

class InvestorReferenceResolver:
    """
    Resolves raw Investor database references into canonical
    matching identifiers.

    This resolver performs no fit calculation.

    It does NOT:
        - calculate Sector Fit;
        - calculate Geographic Fit;
        - normalize monetary amounts;
        - calculate Ticket Fit;
        - calculate Objective Fit;
        - calculate Instrument Fit;
        - calculate Stage Fit;
        - calculate Compatibility;
        - invoke E1 or E2;
        - calculate a Match Score.
    """

    def __init__(
        self,
        *,
        reference_reader: ReferenceDataReader,
    ) -> None:

        if reference_reader is None:
            raise ValueError(
                "reference_reader is required."
            )

        self._reference_reader = reference_reader

    def resolve(
        self,
        *,
        source: InvestorProfileSourceRecord,
    ) -> ResolvedInvestorReferenceState:

        # ====================================================
        # SECTORS
        # ====================================================

        sectors: list[str] = []
        unresolved_sector_ids: list[int] = []

        for sector_id in source.sector_ids:

            record = (
                self._reference_reader
                .get_sector_by_id(
                    sector_id
                )
            )

            if record is None:
                unresolved_sector_ids.append(
                    sector_id
                )
                continue

            sectors.append(
                canonical_sector_identifier(
                    record
                )
            )

        # ====================================================
        # GEOGRAPHIES
        # ====================================================

        target_geographies: list[str] = []
        unresolved_country_ids: list[int] = []

        for country_id in source.target_country_ids:

            record = (
                self._reference_reader
                .get_country_by_id(
                    country_id
                )
            )

            if record is None:
                unresolved_country_ids.append(
                    country_id
                )
                continue

            canonical = (
                canonical_geography_identifier(
                    record
                )
            )

            if canonical is None:
                unresolved_country_ids.append(
                    country_id
                )
                continue

            target_geographies.append(
                canonical
            )

        # ====================================================
        # STAGES
        # ====================================================

        target_stages: list[str] = []
        unresolved_stage_ids: list[int] = []

        for stage_id in source.target_stage_ids:

            record = (
                self._reference_reader
                .get_stage_by_id(
                    stage_id
                )
            )

            if record is None:
                unresolved_stage_ids.append(
                    stage_id
                )
                continue

            canonical = (
                canonical_stage_identifier(
                    record
                )
            )

            if canonical is None:
                unresolved_stage_ids.append(
                    stage_id
                )
                continue

            target_stages.append(
                canonical
            )

        # ====================================================
        # FUNDING INSTRUMENTS
        # ====================================================

        funding_instruments: list[str] = []
        unresolved_instrument_ids: list[int] = []

        for instrument_id in (
            source.funding_instrument_ids
        ):

            record = (
                self._reference_reader
                .get_funding_instrument_by_id(
                    instrument_id
                )
            )

            if (
                record is None
                or not record.is_active
            ):
                unresolved_instrument_ids.append(
                    instrument_id
                )
                continue

            canonical = (
                canonical_instrument_identifier(
                    record
                )
            )

            if canonical is None:
                unresolved_instrument_ids.append(
                    instrument_id
                )
                continue

            funding_instruments.append(
                canonical
            )

        # ====================================================
        # SUPPORTED OBJECTIVES
        # ====================================================

        supported_objectives: list[str] = []
        objective_versions: list[str] = []
        unresolved_objective_ids: list[int] = []

        for objective_source in (
            source.supported_objectives
        ):

            record = (
                self._reference_reader
                .get_funding_objective_by_id(
                    objective_source.objective_id
                )
            )

            if (
                record is None
                or not record.is_active
            ):
                unresolved_objective_ids.append(
                    objective_source.objective_id
                )
                continue

            # -----------------------------------------------
            # Preserve taxonomy consistency.
            # -----------------------------------------------

            if (
                objective_source
                .objective_taxonomy_version
                is not None
                and (
                    objective_source
                    .objective_taxonomy_version
                    != record.taxonomy_version
                )
            ):
                unresolved_objective_ids.append(
                    objective_source.objective_id
                )
                continue

            canonical = (
                canonical_objective_identifier(
                    record
                )
            )

            if canonical is None:
                unresolved_objective_ids.append(
                    objective_source.objective_id
                )
                continue

            supported_objectives.append(
                canonical
            )

            objective_versions.append(
                record.taxonomy_version
            )

        # ====================================================
        # TICKET CURRENCY
        # ====================================================

        ticket_currency: Optional[str] = None

        unresolved_ticket_currency_id: (
            Optional[int]
        ) = None

        if source.ticket_currency_id is not None:

            currency_record = (
                self._reference_reader
                .get_currency_by_id(
                    source.ticket_currency_id
                )
            )

            if currency_record is None:

                unresolved_ticket_currency_id = (
                    source.ticket_currency_id
                )

            else:

                ticket_currency = (
                    canonical_currency_identifier(
                        currency_record
                    )
                )

                if ticket_currency is None:
                    unresolved_ticket_currency_id = (
                        source.ticket_currency_id
                    )

        # ====================================================
        # RESULT
        # ====================================================

        return ResolvedInvestorReferenceState(
            investor_id=source.investor_id,

            sectors=tuple(
                sectors
            ),

            target_geographies=tuple(
                target_geographies
            ),

            target_stages=tuple(
                target_stages
            ),

            funding_instruments=tuple(
                funding_instruments
            ),

            supported_objectives=tuple(
                supported_objectives
            ),

            objective_taxonomy_versions=tuple(
                dict.fromkeys(
                    objective_versions
                )
            ),

            ticket_min=source.ticket_min,
            ticket_max=source.ticket_max,

            ticket_currency_id=(
                source.ticket_currency_id
            ),

            ticket_currency=(
                ticket_currency
            ),

            target_industry_ids=(
                source.target_industry_ids
            ),

            unresolved_sector_ids=tuple(
                unresolved_sector_ids
            ),

            unresolved_country_ids=tuple(
                unresolved_country_ids
            ),

            unresolved_stage_ids=tuple(
                unresolved_stage_ids
            ),

            unresolved_funding_instrument_ids=tuple(
                unresolved_instrument_ids
            ),

            unresolved_objective_ids=tuple(
                unresolved_objective_ids
            ),

            unresolved_ticket_currency_id=(
                unresolved_ticket_currency_id
            ),
        )
    

# ============================================================
# RESOLVED BUSINESS REFERENCE STATE
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class ResolvedBusinessReferenceState:
    """
    Canonically resolved Business source state for one
    Matching application.

    Persistent Business/Profile information and current
    application intent remain distinguishable.

    Source information that exists but cannot be resolved is
    preserved separately from genuinely absent information.
    """

    company_id: int
    application_id: int

    sectors: tuple[str, ...]

    target_geographies: tuple[str, ...]

    current_stage: Optional[str]

    accepted_instruments: tuple[str, ...]

    amount_mode: str

    ticket_min: Optional[Decimal]
    ticket_max: Optional[Decimal]

    ticket_currency_id: Optional[int]
    ticket_currency: Optional[str]

    # --------------------------------------------------------
    # OBJECTIVE SOURCE STATE
    #
    # The current Business application contract stores
    # project_objective as free text rather than a normalized
    # funding_objective_id.
    #
    # Therefore no canonical funding objective is fabricated.
    # --------------------------------------------------------

    project_objective_text: Optional[str]

    canonical_funding_objectives: tuple[
        str,
        ...
    ] = ()

    # --------------------------------------------------------
    # UNRESOLVED SOURCE STATE
    # --------------------------------------------------------

    unresolved_sector_value: Optional[str] = None

    unresolved_country_ids: tuple[int, ...] = ()

    unresolved_stage_value: Optional[str] = None

    unresolved_funding_instrument_ids: tuple[
        int,
        ...
    ] = ()

    unresolved_ticket_currency_id: Optional[int] = None

    unresolved_project_objective_text: Optional[
        str
    ] = None


# ============================================================
# BUSINESS REFERENCE RESOLVER
# ============================================================

class BusinessReferenceResolver:
    """
    Resolves persistent Business source information and current
    Business Matching application inputs into canonical source
    state for deterministic relationship-feature construction.

    This resolver performs no relationship-fit calculation.

    It does NOT:
        - calculate Sector Fit;
        - calculate Geographic Fit;
        - normalize exchange rates;
        - calculate Ticket Fit;
        - infer a funding objective from free text;
        - calculate Objective Fit;
        - calculate Instrument Fit;
        - calculate Stage Fit;
        - calculate Compatibility;
        - invoke E1 or E2;
        - calculate a Match Score.
    """

    def __init__(
        self,
        *,
        reference_reader: ReferenceDataReader,
    ) -> None:

        if reference_reader is None:
            raise ValueError(
                "reference_reader is required."
            )

        self._reference_reader = reference_reader

    def resolve(
        self,
        *,
        profile: BusinessProfileSourceRecord,
        matching_input: BusinessMatchingInputRecord,
    ) -> ResolvedBusinessReferenceState:

        
        # ====================================================
        # SECTOR
        # ====================================================

        sectors: list[str] = []

        unresolved_sector_value: Optional[str] = None

        raw_sector = profile.sector

        sector_record = None

        if isinstance(raw_sector, int):

            if raw_sector > 0:
                sector_record = (
                    self._reference_reader
                    .get_sector_by_id(
                        raw_sector
                    )
                )

        elif isinstance(raw_sector, str):

            normalized_sector = (
                raw_sector.strip()
            )

            if normalized_sector:

                # --------------------------------------------
                # Existing companies data may store the
                # authoritative sector ID as a string.
                # --------------------------------------------

                if normalized_sector.isdigit():

                    sector_record = (
                        self._reference_reader
                        .get_sector_by_id(
                            int(normalized_sector)
                        )
                    )

                else:

                    sector_record = (
                        self._reference_reader
                        .get_sector_by_title(
                            normalized_sector
                        )
                    )

        if sector_record is not None:

            sectors.append(
                canonical_sector_identifier(
                    sector_record
                )
            )

        elif raw_sector is not None:

            unresolved_sector_value = str(
                raw_sector
            )

        # ====================================================
        # TARGET GEOGRAPHIES
        # ====================================================

        target_geographies: list[str] = []

        unresolved_country_ids: list[int] = []

        for country_id in (
            matching_input.target_country_ids
        ):

            country_record = (
                self._reference_reader
                .get_country_by_id(
                    country_id
                )
            )

            if country_record is None:

                unresolved_country_ids.append(
                    country_id
                )

                continue

            canonical = (
                canonical_geography_identifier(
                    country_record
                )
            )

            if canonical is None:

                unresolved_country_ids.append(
                    country_id
                )

                continue

            target_geographies.append(
                canonical
            )

        # ====================================================
        # CURRENT BUSINESS STAGE
        # ====================================================

        # ====================================================
        # CURRENT BUSINESS STAGE
        # ====================================================

        current_stage: Optional[str] = None

        unresolved_stage_value: Optional[str] = None

        raw_stage = profile.stage

        stage_record = None

        if raw_stage is not None:

            # ------------------------------------------------
            # Integer stage reference
            # ------------------------------------------------

            if (
                isinstance(raw_stage, int)
                and not isinstance(raw_stage, bool)
            ):

                if raw_stage > 0:
                    stage_record = (
                        self._reference_reader
                        .get_stage_by_id(
                            raw_stage
                        )
                    )

            # ------------------------------------------------
            # String stage source
            # ------------------------------------------------

            elif isinstance(raw_stage, str):

                normalized_stage = (
                    raw_stage.strip()
                )

                if normalized_stage:

                    # Numeric string from database, e.g. "1"
                    if normalized_stage.isdigit():

                        stage_id = int(
                            normalized_stage
                        )

                        if stage_id > 0:
                            stage_record = (
                                self._reference_reader
                                .get_stage_by_id(
                                    stage_id
                                )
                            )

                    # Legacy textual stage value
                    else:

                        stage_record = (
                            self._reference_reader
                            .get_stage_by_value(
                                normalized_stage
                            )
                        )

            # ------------------------------------------------
            # Canonical stage code
            # ------------------------------------------------

            if stage_record is not None:

                current_stage = (
                    canonical_stage_identifier(
                        stage_record
                    )
                )

            if current_stage is None:

                unresolved_stage_value = str(
                    raw_stage
                )
        # ====================================================
        # ACCEPTED FUNDING INSTRUMENTS
        # ====================================================

        accepted_instruments: list[str] = []

        unresolved_instrument_ids: list[int] = []

        for instrument_id in (
            matching_input
            .funding_instrument_ids
        ):

            instrument_record = (
                self._reference_reader
                .get_funding_instrument_by_id(
                    instrument_id
                )
            )

            if (
                instrument_record is None
                or not instrument_record.is_active
            ):

                unresolved_instrument_ids.append(
                    instrument_id
                )

                continue

            canonical = (
                canonical_instrument_identifier(
                    instrument_record
                )
            )

            if canonical is None:

                unresolved_instrument_ids.append(
                    instrument_id
                )

                continue

            accepted_instruments.append(
                canonical
            )

        # ====================================================
        # BUSINESS TICKET RANGE
        # ====================================================

        ticket_min: Optional[Decimal] = None
        ticket_max: Optional[Decimal] = None

        if (
            matching_input.amount_mode
            == AMOUNT_MODE_SPECIFIC
        ):

            if (
                matching_input.capital_requested
                is not None
            ):

                ticket_min = (
                    matching_input.capital_requested
                )

                ticket_max = (
                    matching_input.capital_requested
                )

        elif (
            matching_input.amount_mode
            == AMOUNT_MODE_RANGE
        ):

            ticket_min = (
                matching_input.capital_min
            )

            ticket_max = (
                matching_input.capital_max
            )

        # ====================================================
        # TICKET CURRENCY
        # ====================================================

        ticket_currency: Optional[str] = None

        unresolved_ticket_currency_id: (
            Optional[int]
        ) = None

        if matching_input.currency_id is not None:

            currency_record = (
                self._reference_reader
                .get_currency_by_id(
                    matching_input.currency_id
                )
            )

            if currency_record is None:

                unresolved_ticket_currency_id = (
                    matching_input.currency_id
                )

            else:

                ticket_currency = (
                    canonical_currency_identifier(
                        currency_record
                    )
                )

                if ticket_currency is None:

                    unresolved_ticket_currency_id = (
                        matching_input.currency_id
                    )

        # ====================================================
        # FUNDING OBJECTIVE
        #
        # Current application contract contains free text only.
        # Do not infer a canonical taxonomy code.
        # ====================================================



        canonical_funding_objectives: list[str] = []

        unresolved_funding_objective_ids: list[int] = []

        for objective_id in (
            matching_input.funding_objective_ids
        ):

            objective_record = (
                self._reference_reader
                .get_funding_objective_by_id(
                    objective_id
                )
            )

            if (
                objective_record is None
                or not objective_record.is_active
            ):
                unresolved_funding_objective_ids.append(
                    objective_id
                )
                continue

            canonical_objective = (
                canonical_objective_identifier(
                    objective_record
                )
            )

            if canonical_objective is None:
                unresolved_funding_objective_ids.append(
                    objective_id
                )
                continue

            canonical_funding_objectives.append(
                canonical_objective
            )


        project_objective_text: Optional[str] = (
            matching_input.project_objective
        )

        unresolved_project_objective_text: (
            Optional[str]
        ) = None

        # Free text is only unresolved when there is no usable
        # structured objective source.
        if (
            not canonical_funding_objectives
            and isinstance(
                project_objective_text,
                str,
            )
            and project_objective_text.strip()
        ):
            unresolved_project_objective_text = (
                project_objective_text
            )

        # ====================================================
        # RESULT
        # ====================================================

        return ResolvedBusinessReferenceState(
            company_id=profile.company_id,

            application_id=(
                matching_input.application_id
            ),

            sectors=tuple(
                sectors
            ),

            target_geographies=tuple(
                target_geographies
            ),

            current_stage=current_stage,

            accepted_instruments=tuple(
                accepted_instruments
            ),

            amount_mode=(
                matching_input.amount_mode
            ),

            ticket_min=ticket_min,
            ticket_max=ticket_max,

            ticket_currency_id=(
                matching_input.currency_id
            ),

            ticket_currency=(
                ticket_currency
            ),

            project_objective_text=(
                project_objective_text
            ),

            canonical_funding_objectives=tuple(
                canonical_funding_objectives
            ),

            unresolved_sector_value=(
                unresolved_sector_value
            ),

            unresolved_country_ids=tuple(
                unresolved_country_ids
            ),

            unresolved_stage_value=(
                unresolved_stage_value
            ),

            unresolved_funding_instrument_ids=tuple(
                unresolved_instrument_ids
            ),

            unresolved_ticket_currency_id=(
                unresolved_ticket_currency_id
            ),

            unresolved_project_objective_text=(
                unresolved_project_objective_text
            ),
        )