from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from matching_engine.application.founder_inputs import (
    FounderMatchingInputRecord,
)

from matching_engine.integration.reference_resolution import (
    ReferenceDataReader,
    canonical_currency_identifier,
    canonical_geography_identifier,
    canonical_instrument_identifier,
    canonical_objective_identifier,
    canonical_sector_identifier,
    canonical_stage_identifier,
)


@dataclass(
    frozen=True,
    slots=True,
)
class ResolvedFounderReferenceState:
    """
    Canonically resolved Founder / Entrepreneur source state.

    This object remains upstream of Compatibility and Match scoring.
    """

    founder_id: int
    application_id: int

    sectors: tuple[str, ...]
    industry_ids: tuple[int, ...]

    target_geographies: tuple[str, ...]

    current_stage: Optional[str]

    accepted_instruments: tuple[str, ...]

    amount_mode: str

    ticket_min: Optional[Decimal]
    ticket_max: Optional[Decimal]

    ticket_currency_id: Optional[int]
    ticket_currency: Optional[str]

    project_objective_text: Optional[str]

    canonical_funding_objectives: tuple[
        str,
        ...
    ]

    unresolved_sector_ids: tuple[int, ...] = ()
    unresolved_country_ids: tuple[int, ...] = ()

    unresolved_stage_id: Optional[int] = None

    unresolved_funding_instrument_ids: tuple[
        int,
        ...
    ] = ()

    unresolved_objective_ids: tuple[int, ...] = ()

    unresolved_ticket_currency_id: Optional[int] = None


class FounderReferenceResolver:
    """
    Resolve application-owned Founder source identifiers against
    Raymoch canonical reference tables.

    This resolver does NOT:
        - calculate relationship fit;
        - calculate Compatibility;
        - calculate Trust;
        - invoke E1 / E2;
        - calculate Match Score.
    """

    def __init__(
        self,
        *,
        reference_reader: ReferenceDataReader,
    ) -> None:

        self._reference_reader = reference_reader

    def resolve(
        self,
        *,
        founder_id: int,
        matching_input: FounderMatchingInputRecord,
    ) -> ResolvedFounderReferenceState:

        self._validate_positive_integer(
            "founder_id",
            founder_id,
        )

        if not isinstance(
            matching_input,
            FounderMatchingInputRecord,
        ):
            raise TypeError(
                "matching_input must be a "
                "FounderMatchingInputRecord."
            )

        # ========================================================
        # SECTORS
        # ========================================================

        sectors: list[str] = []
        unresolved_sector_ids: list[int] = []

        for sector_id in matching_input.sector_ids:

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

        # ========================================================
        # GEOGRAPHIES
        # ========================================================

        target_geographies: list[str] = []
        unresolved_country_ids: list[int] = []

        for country_id in (
            matching_input.target_country_ids
        ):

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

        # ========================================================
        # STAGE
        # ========================================================

        current_stage: Optional[str] = None
        unresolved_stage_id: Optional[int] = None

        if (
            matching_input.venture_stage_id
            is not None
        ):

            stage_id = (
                matching_input.venture_stage_id
            )

            record = (
                self._reference_reader
                .get_stage_by_id(
                    stage_id
                )
            )

            if record is None:
                unresolved_stage_id = stage_id

            else:
                canonical = (
                    canonical_stage_identifier(
                        record
                    )
                )

                if canonical is None:
                    unresolved_stage_id = (
                        stage_id
                    )

                else:
                    current_stage = canonical

        # ========================================================
        # FUNDING INSTRUMENTS
        # ========================================================

        accepted_instruments: list[str] = []

        unresolved_instrument_ids: list[
            int
        ] = []

        for instrument_id in (
            matching_input
            .funding_instrument_ids
        ):

            record = (
                self._reference_reader
                .get_funding_instrument_by_id(
                    instrument_id
                )
            )

            if record is None:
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

            accepted_instruments.append(
                canonical
            )

        # ========================================================
        # FUNDING OBJECTIVES
        # ========================================================

        canonical_objectives: list[str] = []

        unresolved_objective_ids: list[
            int
        ] = []

        for objective_id in (
            matching_input
            .funding_objective_ids
        ):

            record = (
                self._reference_reader
                .get_funding_objective_by_id(
                    objective_id
                )
            )

            if record is None:
                unresolved_objective_ids.append(
                    objective_id
                )
                continue

            canonical = (
                canonical_objective_identifier(
                    record
                )
            )

            if canonical is None:
                unresolved_objective_ids.append(
                    objective_id
                )
                continue

            canonical_objectives.append(
                canonical
            )

        # ========================================================
        # CURRENCY
        # ========================================================

        ticket_currency: Optional[str] = None

        unresolved_currency_id: Optional[
            int
        ] = None

        if matching_input.currency_id is not None:

            currency_id = (
                matching_input.currency_id
            )

            record = (
                self._reference_reader
                .get_currency_by_id(
                    currency_id
                )
            )

            if record is None:
                unresolved_currency_id = (
                    currency_id
                )

            else:
                canonical = (
                    canonical_currency_identifier(
                        record
                    )
                )

                if canonical is None:
                    unresolved_currency_id = (
                        currency_id
                    )

                else:
                    ticket_currency = canonical

        # ========================================================
        # CAPITAL REQUEST -> TICKET RANGE
        # ========================================================

        ticket_min: Optional[Decimal]
        ticket_max: Optional[Decimal]

        if (
            matching_input.amount_mode
            == "specific"
        ):
            ticket_min = (
                matching_input
                .capital_requested
            )

            ticket_max = (
                matching_input
                .capital_requested
            )

        else:
            ticket_min = (
                matching_input.capital_min
            )

            ticket_max = (
                matching_input.capital_max
            )

        # ========================================================
        # RESULT
        # ========================================================

        return ResolvedFounderReferenceState(
            founder_id=founder_id,

            application_id=(
                matching_input.application_id
            ),

            sectors=tuple(sectors),

            industry_ids=(
                matching_input.industry_ids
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
                matching_input
                .project_objective
            ),

            canonical_funding_objectives=tuple(
                canonical_objectives
            ),

            unresolved_sector_ids=tuple(
                unresolved_sector_ids
            ),

            unresolved_country_ids=tuple(
                unresolved_country_ids
            ),

            unresolved_stage_id=(
                unresolved_stage_id
            ),

            unresolved_funding_instrument_ids=tuple(
                unresolved_instrument_ids
            ),

            unresolved_objective_ids=tuple(
                unresolved_objective_ids
            ),

            unresolved_ticket_currency_id=(
                unresolved_currency_id
            ),
        )

    @staticmethod
    def _validate_positive_integer(
        field_name: str,
        value: int,
    ) -> None:

        if (
            isinstance(value, bool)
            or not isinstance(value, int)
            or value <= 0
        ):
            raise ValueError(
                f"{field_name} must be a positive integer."
            )


__all__ = [
    "FounderReferenceResolver",
    "ResolvedFounderReferenceState",
]
