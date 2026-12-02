"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.integration.source_bundle

Purpose:
    Assembles independently produced standardized Raymoch
    values into one immutable source bundle before E1 input
    resolution.

Architecture:

    Compatibility -------------------- C
    Historical Evidence -------------- E
    Evidence Maturity ---------------- M_B / M_I
    Predictive Evidence -------------- P / P*
    Adaptive Evidence ---------------- D
    Trust Engine --------------------- T
                                        |
                                        v
                         StandardizedSourceBundle
                                        |
                                        v
                                      E1
                                        |
                                        v
                                      E2
                                        |
                                        v
                               Matching Engine


Important:

    This bundle is NOT E1.
    This bundle is NOT E2.
    This bundle is NOT a Match Score.

It performs no mathematical inference.

Its responsibilities are:

    - preserve standardized values;
    - preserve value states;
    - prevent duplicate variables;
    - prevent future-data contamination;
    - prevent cross-request / cross-relationship mixing;
    - preserve source provenance;
    - expose deterministic lookup for E1.

Core Principle:

    Source Assembly != Input Resolution != Matching
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Mapping

from matching_engine.inference.contracts import (
    StandardizedValue,
    StandardValueState,
    StandardVariable,
)


# ============================================================
# CONSTANTS
# ============================================================

SOURCE_BUNDLE_VERSION = "provisional-1"


# ============================================================
# EXCEPTIONS
# ============================================================

class StandardizedSourceBundleError(ValueError):
    """
    Raised when a standardized source bundle violates the
    integration-boundary contract.
    """


# ============================================================
# STANDARDIZED SOURCE BUNDLE
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class StandardizedSourceBundle:
    """
    Immutable collection of standardized source/inference
    outputs belonging to one matching request.

    This is the information state presented to E1.

    E1 will later decide:

        - which variables are required;
        - which variables are applicable;
        - whether unresolved inputs block execution;
        - which values enter E2.

    Therefore this class deliberately does NOT impose one
    universal required-variable set.

    Different Matching Jobs may legitimately have different
    source requirements.
    """

    bundle_id: str

    bundle_version: str

    request_id: str

    relationship_id: str

    goal_id: str

    evaluator_id: str

    candidate_id: str

    values: tuple[
        StandardizedValue,
        ...
    ]

    assembled_at: datetime

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:

        # ----------------------------------------------------
        # REQUIRED IDENTIFIERS
        # ----------------------------------------------------

        for name, value in (
            (
                "bundle_id",
                self.bundle_id,
            ),
            (
                "bundle_version",
                self.bundle_version,
            ),
            (
                "request_id",
                self.request_id,
            ),
            (
                "relationship_id",
                self.relationship_id,
            ),
            (
                "goal_id",
                self.goal_id,
            ),
            (
                "evaluator_id",
                self.evaluator_id,
            ),
            (
                "candidate_id",
                self.candidate_id,
            ),
        ):

            if (
                not isinstance(value, str)
                or not value.strip()
            ):
                raise StandardizedSourceBundleError(
                    f"{name} must be a non-empty string."
                )

        # ----------------------------------------------------
        # DISTINCT RELATIONSHIP PARTICIPANTS
        # ----------------------------------------------------

        if (
            self.evaluator_id
            == self.candidate_id
        ):
            raise StandardizedSourceBundleError(
                "evaluator_id and candidate_id "
                "must be distinct."
            )

        # ----------------------------------------------------
        # ASSEMBLY TIMESTAMP
        # ----------------------------------------------------

        if not isinstance(
            self.assembled_at,
            datetime,
        ):
            raise StandardizedSourceBundleError(
                "assembled_at must be a datetime."
            )

        # ----------------------------------------------------
        # STANDARDIZED VALUE COLLECTION
        # ----------------------------------------------------

        if not isinstance(
            self.values,
            tuple,
        ):
            raise StandardizedSourceBundleError(
                "values must be a tuple."
            )

        if not self.values:
            raise StandardizedSourceBundleError(
                "A standardized source bundle cannot "
                "be empty."
            )

        for value in self.values:

            if not isinstance(
                value,
                StandardizedValue,
            ):
                raise StandardizedSourceBundleError(
                    "values must contain only "
                    "StandardizedValue objects."
                )

        # ----------------------------------------------------
        # ONE VALUE PER STANDARD VARIABLE
        #
        # We must never silently decide which duplicate wins.
        # ----------------------------------------------------

        variables = tuple(
            value.variable
            for value in self.values
        )

        if (
            len(set(variables))
            != len(variables)
        ):
            raise StandardizedSourceBundleError(
                "A source bundle cannot contain duplicate "
                "StandardVariable values."
            )

        # ----------------------------------------------------
        # TEMPORAL INTEGRITY
        #
        # Every source value must already exist when the bundle
        # is assembled.
        #
        # t_source <= t_bundle
        # ----------------------------------------------------

        for value in self.values:

            try:

                source_is_future = (
                    value.calculated_at
                    > self.assembled_at
                )

            except TypeError as exc:

                raise StandardizedSourceBundleError(
                    "Source-value and bundle timestamps must "
                    "use compatible datetime timezone "
                    "representations."
                ) from exc

            if source_is_future:
                raise StandardizedSourceBundleError(
                    f"{value.variable.value} was calculated "
                    "after the source bundle was assembled."
                )

        # ----------------------------------------------------
        # RELATIONSHIP / REQUEST TRACEABILITY
        #
        # Not every producer is required to write these metadata
        # keys. But when it does, they must agree with the bundle.
        # ----------------------------------------------------

        expected_metadata = {
            "request_id": self.request_id,
            "relationship_id": self.relationship_id,
            "goal_id": self.goal_id,
        }

        for value in self.values:

            for key, expected in (
                expected_metadata.items()
            ):

                observed = (
                    value.metadata.get(key)
                )

                if (
                    observed is not None
                    and observed != expected
                ):
                    raise StandardizedSourceBundleError(
                        f"{value.variable.value} metadata "
                        f"{key}='{observed}' does not match "
                        f"bundle {key}='{expected}'."
                    )

        # ----------------------------------------------------
        # P / P* CONSISTENCY
        #
        # When both prediction forms are present, they must
        # represent the same prediction.
        #
        # P* = 100 P
        # ----------------------------------------------------

        probability = self.get(
            StandardVariable
            .PREDICTION_PROBABILITY
        )

        score_100 = self.get(
            StandardVariable
            .PREDICTION_SCORE_100
        )

        if (
            probability is not None
            and score_100 is not None
        ):

            if (
                probability.state
                is not score_100.state
            ):
                raise StandardizedSourceBundleError(
                    "prediction_probability and "
                    "prediction_score_100 must preserve "
                    "the same operational state."
                )

            if (
                probability.state
                is StandardValueState.AVAILABLE
            ):

                expected_score = (
                    100.0
                    * float(
                        probability.value
                    )
                )

                actual_score = float(
                    score_100.value
                )

                if (
                    abs(
                        expected_score
                        - actual_score
                    )
                    > 1e-9
                ):
                    raise StandardizedSourceBundleError(
                        "prediction_score_100 must equal "
                        "100 * prediction_probability."
                    )

    # ========================================================
    # VALUE LOOKUP
    # ========================================================

    def get(
        self,
        variable: StandardVariable,
    ) -> StandardizedValue | None:
        """
        Return a standardized value when present.

        Absence here means only:

            "not supplied to this source bundle"

        It does NOT mean:

            UNAVAILABLE
            UNRESOLVED
            NOT_APPLICABLE

        Those are explicit StandardValueState values.
        """

        if not isinstance(
            variable,
            StandardVariable,
        ):
            raise StandardizedSourceBundleError(
                "variable must be a StandardVariable."
            )

        for value in self.values:

            if value.variable is variable:
                return value

        return None

    # ========================================================
    # REQUIRED LOOKUP
    # ========================================================

    def require(
        self,
        variable: StandardVariable,
    ) -> StandardizedValue:
        """
        Return one present standardized value.

        This helper does not require AVAILABLE state.
        It requires only that the variable is explicitly present.

        E1 owns state-resolution policy.
        """

        value = self.get(
            variable
        )

        if value is None:
            raise StandardizedSourceBundleError(
                f"Required source variable "
                f"'{variable.value}' is absent "
                "from the source bundle."
            )

        return value

    # ========================================================
    # STATE LOOKUP
    # ========================================================

    def state_of(
        self,
        variable: StandardVariable,
    ) -> StandardValueState | None:

        value = self.get(
            variable
        )

        if value is None:
            return None

        return value.state

    # ========================================================
    # AVAILABLE VALUE LOOKUP
    # ========================================================

    def available_value_of(
        self,
        variable: StandardVariable,
    ) -> Any | None:
        """
        Return the numerical/vector value only when AVAILABLE.

        Explicit zero is preserved.

        Therefore:

            AVAILABLE 0 -> 0

        not:

            AVAILABLE 0 -> None
        """

        standardized = self.get(
            variable
        )

        if standardized is None:
            return None

        if (
            standardized.state
            is not StandardValueState.AVAILABLE
        ):
            return None

        return standardized.value

    # ========================================================
    # DETERMINISTIC VARIABLE ORDER
    # ========================================================

    @property
    def variables(
        self,
    ) -> tuple[
        StandardVariable,
        ...
    ]:

        return tuple(
            value.variable
            for value in self.values
        )

    # ========================================================
    # DEBUG / TRACEABILITY VIEW
    # ========================================================

    def to_debug_dict(
        self,
    ) -> dict[str, Any]:
        """
        Produce a readable inspection view.

        This is intentionally useful while wiring E1/E2.

        It does not alter any source state or value.
        """

        return {
            "bundle_id": self.bundle_id,
            "bundle_version": (
                self.bundle_version
            ),
            "request_id": (
                self.request_id
            ),
            "relationship_id": (
                self.relationship_id
            ),
            "goal_id": (
                self.goal_id
            ),
            "evaluator_id": (
                self.evaluator_id
            ),
            "candidate_id": (
                self.candidate_id
            ),
            "assembled_at": (
                self.assembled_at.isoformat()
            ),
            "values": {
                value.variable.value: {
                    "state": (
                        value.state.value
                    ),
                    "value": (
                        value.value
                    ),
                    "producer": (
                        value.producer
                    ),
                    "method_version": (
                        value.method_version
                    ),
                    "policy_version": (
                        value.policy_version
                    ),
                    "source_version": (
                        value.source_version
                    ),
                    "calculated_at": (
                        value.calculated_at.isoformat()
                    ),
                }
                for value
                in self.values
            },
        }