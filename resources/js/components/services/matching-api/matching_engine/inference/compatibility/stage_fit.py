"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.inference.compatibility.stage_fit

Purpose:
    Calculates the standardized Stage Fit relationship feature.

Architecture:
    Resolved Business Current Stage
                +
    Resolved Investor Target Stages
                |
                v
             Stage Fit
                |
                v
    StandardizedValue(
        variable=stage_fit_score
    )

Baseline:

    Let:

        b_B = resolved current Business stage

        B_I = canonical Business stages supported
              by the Investor

    Then:

        B_f = 100, if b_B in B_I
        B_f =   0, otherwise

Important:
    - The Business has one resolved current stage.
    - Investor stage ranges or broad categories must already
      be expanded into canonical stage identifiers.
    - Business Stage != Funding Round Type.
    - Investor stage breadth does not reduce Stage Fit.
    - Numerical zero is a valid AVAILABLE result.
    - Missing/unresolved stage information is not converted
      to zero.
    - Stage preference remains separate from Hard Eligibility.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from matching_engine.inference.contracts import (
    StandardizedValue,
    StandardVariable,
    available_value,
)


# ============================================================
# CONSTANTS
# ============================================================

STAGE_FIT_PRODUCER = (
    "matching_engine.inference.compatibility.stage_fit"
)

STAGE_FIT_METHOD_VERSION = "provisional-1"


# ============================================================
# EXCEPTIONS
# ============================================================

class StageFitInputError(ValueError):
    """
    Raised when Stage Fit receives structurally invalid
    resolved stage inputs.

    Missing/unresolved source states should be handled before
    this calculator is invoked.
    """


# ============================================================
# INPUT CONTRACT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class StageFitInputs:
    """
    Resolved inputs for one Stage Fit calculation.

    business_current_stage:
        One canonical identifier representing the Business's
        resolved current stage.

    investor_target_stages:
        Canonical Business-stage identifiers the Investor is
        currently willing or interested to fund.

    stage_taxonomy_version:
        Version of the canonical Business-stage taxonomy under
        which both sides were resolved.
    """

    business_current_stage: str

    investor_target_stages: tuple[str, ...]

    stage_taxonomy_version: str

    def __post_init__(self) -> None:

        if (
            not isinstance(
                self.business_current_stage,
                str,
            )
            or not self.business_current_stage.strip()
        ):
            raise StageFitInputError(
                "business_current_stage must be "
                "a non-empty canonical stage identifier."
            )

        if not isinstance(
            self.investor_target_stages,
            tuple,
        ):
            raise StageFitInputError(
                "investor_target_stages must be a tuple."
            )

        if not self.investor_target_stages:
            raise StageFitInputError(
                "investor_target_stages must contain "
                "at least one resolved stage identifier."
            )

        for stage in self.investor_target_stages:

            if (
                not isinstance(stage, str)
                or not stage.strip()
            ):
                raise StageFitInputError(
                    "investor_target_stages must contain "
                    "only non-empty canonical stage "
                    "identifiers."
                )

        if (
            not isinstance(
                self.stage_taxonomy_version,
                str,
            )
            or not self.stage_taxonomy_version.strip()
        ):
            raise StageFitInputError(
                "stage_taxonomy_version must be "
                "a non-empty string."
            )

    @property
    def investor_target_stage_set(
        self,
    ) -> frozenset[str]:
        """
        Mathematical Investor target-stage set.

        Duplicate source rows cannot affect Stage Fit.
        """

        return frozenset(
            self.investor_target_stages
        )


# ============================================================
# STAGE FIT CALCULATOR
# ============================================================

class StageFitCalculator:
    """
    Deterministic calculator for baseline Stage Fit.

    This calculator owns only the final relationship test:

        Is the Business's resolved current stage included
        within the Investor's resolved canonical target-stage
        set?

    It does NOT:
        - infer Business stage;
        - infer stage from funding-round name;
        - expand Investor stage ranges;
        - maintain the stage taxonomy;
        - determine hard eligibility;
        - calculate Compatibility C;
        - calculate the final Match Score.
    """

    def __init__(
        self,
        *,
        method_version: str = (
            STAGE_FIT_METHOD_VERSION
        ),
    ) -> None:

        if (
            not isinstance(method_version, str)
            or not method_version.strip()
        ):
            raise StageFitInputError(
                "method_version must be "
                "a non-empty string."
            )

        self.method_version = method_version

    def calculate(
        self,
        *,
        inputs: StageFitInputs,
        metadata: Mapping[str, Any] | None = None,
    ) -> StandardizedValue:
        """
        Calculate one standardized Stage Fit result.

        Baseline:

            B_f = 100 if b_B in B_I
            B_f =   0 otherwise
        """

        business_stage = (
            inputs.business_current_stage
        )

        investor_stages = (
            inputs.investor_target_stage_set
        )

        stage_supported = (
            business_stage
            in investor_stages
        )

        if stage_supported:
            stage_fit_score = 100.0
        else:
            stage_fit_score = 0.0

        result_metadata = dict(
            metadata or {}
        )

        result_metadata.update(
            {
                "business_current_stage": (
                    business_stage
                ),
                "investor_target_stage_count": (
                    len(investor_stages)
                ),
                "investor_target_stage_ids": tuple(
                    sorted(
                        investor_stages
                    )
                ),
                "business_stage_supported": (
                    stage_supported
                ),
            }
        )

        return available_value(
            variable=(
                StandardVariable
                .STAGE_FIT_SCORE
            ),
            value=stage_fit_score,
            producer=STAGE_FIT_PRODUCER,
            method_version=(
                self.method_version
            ),
            source_version=(
                inputs.stage_taxonomy_version
            ),
            metadata=result_metadata,
        )


# ============================================================
# DEFAULT CALCULATOR
# ============================================================

DEFAULT_STAGE_FIT_CALCULATOR = (
    StageFitCalculator()
)