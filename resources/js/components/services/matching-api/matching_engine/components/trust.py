"""
Raymoch Investment Matching Engine
===================================

Implementation Block: COMP-002
Module: matching_engine.components.trust

Purpose:
    Resolves and validates the Business Trust component consumed
    by the Matching Engine.

Architecture Mapping:
    S08-T - Business Trust

Applicable Paths:
    A, B, D1

Not Applicable:
    C-I, C-IP, D2, E, F

Responsibilities:
    - determine whether Business Trust belongs to the active
      directional model;
    - obtain the already calculated Trust value from the
      MatchingInputSnapshot;
    - identify the applicable CTI or ATS route;
    - validate the Trust value on the normalized [0, 100] scale;
    - preserve source and version traceability.

Architectural Boundary:
    This module does NOT:
        - calculate CTI;
        - calculate ATS;
        - select CTI versus ATS using Trust Engine methodology;
        - calculate Trust tiers;
        - alter Trust values;
        - convert Trust into Compatibility;
        - calculate Adaptive Evidence;
        - calculate the directional Match Score.

Important:
    CTI and ATS occupy the same Business Trust position.

    They are not added together.

    Business Trust != Compatibility
    Business Trust != Match Score

    A Trust value of zero is a legitimate numerical value.

    Missing Trust and Not Applicable Trust are not represented
    as zero.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from matching_engine.config import (
    MatchingConfiguration,
)

from matching_engine.domain import (
    ComponentType,
    InputState,
    MatchingInputSnapshot,
    SourceReference,
    TrustRoute,
)


# ============================================================
# EXCEPTIONS
# ============================================================

class TrustComponentError(RuntimeError):
    """
    Base exception for Business Trust component resolution.
    """


class TrustConfigurationError(TrustComponentError):
    """
    Raised when the active configuration does not define a
    valid Business Trust input contract.
    """


class TrustInputError(TrustComponentError):
    """
    Raised when Business Trust is required but the necessary
    resolved source information is unavailable or invalid.
    """


class TrustValueError(TrustComponentError):
    """
    Raised when an externally supplied Business Trust value is
    outside the required [0, 100] scale.
    """


# ============================================================
# BUSINESS TRUST RESULT
# ============================================================

@dataclass(frozen=True, slots=True)
class BusinessTrustResult:
    """
    Resolved S08-T Business Trust component.

    `value` is the externally calculated CTI or ATS value that
    occupies the Trust position in the active matching model.

    The Matching Engine does not modify this value.
    """

    value: float

    route: TrustRoute

    source: SourceReference | None = None

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        """
        Preserve the normalized Business Trust range.
        """

        if not 0.0 <= self.value <= 100.0:
            raise TrustValueError(
                "Business Trust must remain within [0, 100]. "
                f"Received {self.value}."
            )


# ============================================================
# BUSINESS TRUST ENGINE
# ============================================================

class BusinessTrustEngine:
    """
    Resolves S08-T for configurations containing a Business
    Trust component.

    Source-input names are configuration-controlled rather than
    hard-coded here.
    """

    # --------------------------------------------------------
    # CALCULATE
    # --------------------------------------------------------

    def calculate(
        self,
        snapshot: MatchingInputSnapshot,
        configuration: MatchingConfiguration,
    ) -> BusinessTrustResult:
        """
        Resolve the applicable externally calculated Business
        Trust value.

        The Business Trust ComponentRule must declare:

            parameters = {
                "trust_score_input": "<canonical source input>",
                "trust_route_input": "<canonical source input>"
            }

        No default source-field names are silently assumed.
        """

        component_rule = configuration.get_component(
            ComponentType.BUSINESS_TRUST
        )

        if component_rule is None:
            raise TrustConfigurationError(
                "The active MatchingConfiguration does not "
                "include a Business Trust component."
            )

        score_input_name = self._require_parameter(
            component_rule.parameters,
            "trust_score_input",
        )

        route_input_name = self._require_parameter(
            component_rule.parameters,
            "trust_route_input",
        )

        score_input = self._require_available_input(
            snapshot=snapshot,
            input_name=score_input_name,
        )

        route_input = self._require_available_input(
            snapshot=snapshot,
            input_name=route_input_name,
        )

        trust_value = self._validate_trust_value(
            score_input.value
        )

        trust_route = self._resolve_trust_route(
            route_input.value
        )

        return BusinessTrustResult(
            value=trust_value,
            route=trust_route,
            source=score_input.source,
            metadata={
                "configuration_id": (
                    configuration.configuration_id
                ),
                "configuration_version": (
                    configuration.version
                ),
                "path": configuration.path.value,
                "job": configuration.job.value,
                "trust_score_input": score_input_name,
                "trust_route_input": route_input_name,
                "trust_source_version": (
                    score_input.source.source_version
                    if score_input.source is not None
                    else None
                ),
            },
        )

    # ========================================================
    # CONFIGURATION PARAMETER
    # ========================================================

    @staticmethod
    def _require_parameter(
        parameters: Mapping[str, Any],
        parameter_name: str,
    ) -> str:
        """
        Require one canonical source-input identifier from the
        Business Trust component configuration.

        We intentionally do not invent source-field names here.
        """

        value = parameters.get(
            parameter_name
        )

        if not isinstance(value, str) or not value:
            raise TrustConfigurationError(
                "Business Trust component configuration must "
                f"define non-empty '{parameter_name}'."
            )

        return value

    # ========================================================
    # SOURCE INPUT ACCESS
    # ========================================================

    @staticmethod
    def _require_available_input(
        *,
        snapshot: MatchingInputSnapshot,
        input_name: str,
    ):
        """
        Return one resolved Trust source input only when its
        state is AVAILABLE.

        Missing Applicable and Not Applicable must not be
        converted to numerical zero.
        """

        resolved_input = snapshot.get_input(
            input_name
        )

        if resolved_input is None:
            raise TrustInputError(
                "Business Trust requires source input "
                f"'{input_name}', but it is absent from the "
                "MatchingInputSnapshot."
            )

        if resolved_input.state != InputState.AVAILABLE:
            raise TrustInputError(
                "Business Trust requires AVAILABLE source input "
                f"'{input_name}', but its state is "
                f"'{resolved_input.state.value}'."
            )

        return resolved_input

    # ========================================================
    # TRUST VALUE VALIDATION
    # ========================================================

    @staticmethod
    def _validate_trust_value(
        value: Any,
    ) -> float:
        """
        Validate the externally calculated CTI or ATS value.

        This function validates only.

        It does not recalculate, transform, boost, discount,
        normalize, or otherwise modify Trust.
        """

        try:
            numeric_value = float(
                value
            )

        except (TypeError, ValueError) as exc:
            raise TrustValueError(
                "Business Trust value must be numerical."
            ) from exc

        if not 0.0 <= numeric_value <= 100.0:
            raise TrustValueError(
                "Business Trust value must remain within "
                f"[0, 100]. Received {numeric_value}."
            )

        return numeric_value

    # ========================================================
    # TRUST ROUTE
    # ========================================================

    @staticmethod
    def _resolve_trust_route(
        value: Any,
    ) -> TrustRoute:
        """
        Resolve the externally supplied Trust route.

        Accepted values correspond only to the defined
        TrustRoute enum:

            CTI
            ATS
        """

        if isinstance(
            value,
            TrustRoute,
        ):
            return value

        try:
            return TrustRoute(
                str(value).lower()
            )

        except ValueError as exc:
            raise TrustInputError(
                "Unsupported Business Trust route. "
                f"Received {value!r}; expected CTI or ATS."
            ) from exc


# ============================================================
# DEFAULT BUSINESS TRUST ENGINE
# ============================================================

DEFAULT_BUSINESS_TRUST_ENGINE = BusinessTrustEngine()


# ============================================================
# UNRESOLVED MODEL / INPUT-CONTRACT QUESTIONS
# ============================================================

# TODO-MODEL?:
# Freeze the canonical MatchingInputSnapshot source-input names
# for:
#
#     Business Trust numerical score
#     Business Trust route
#
# Candidate examples must NOT be treated as final merely because
# they are convenient implementation names.


# TODO-MODEL?:
# Determine which additional Trust metadata should accompany the
# matching calculation for traceability and explanation, such as:
#
#     verification state
#     Trust tier
#     Trust calculation timestamp
#     source-calculation version
#
# Such metadata must not receive a second numerical Match Score
# weight.


# TODO-MODEL?:
# Confirm any future stale / expired Trust handling.
#
# The Matching Engine should not silently alter the CTI / ATS
# value. Staleness treatment must be explicitly assigned to the
# appropriate source-resolution, confidence, eligibility, or
# model rule.