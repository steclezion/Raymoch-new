"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.inference.maturity.profile_maturity

Purpose:
    Constructs reusable Business and Investor Evidence
    Maturity values from resolved Maturity Units.

Architecture:

    Historical Profile Information
                |
                v
        Resolved Maturity Units
                |
                v
        Effective Evidence Mass
                |
                v
       Profile Maturity Transform
                |
          +-----+-----+
          |           |
          v           v
         M_B         M_I
       [0,100]      [0,100]


Effective Evidence Mass:

    N_m = sum q_u^(v) r_u(t)

Profile Maturity Transformation:

                     N_m
        M = 100 * ---------
                   N_m + tau

where:

    tau > 0

Interpretation:

    N_m = 0
        -> M = 0

    N_m = tau
        -> M = 50

    N_m >> tau
        -> M approaches 100

Important:
    - Maturity measures informational depth, not evidence
      direction.
    - Numerical zero is a valid AVAILABLE maturity value.
    - Empty resolved unit sets represent confirmed cold start.
    - UNRESOLVED is distinct from cold start.
    - NOT_APPLICABLE is distinct from cold start.
    - Business and Investor maturity are maintained separately.
    - Relationship maturity is NOT calculated here.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from math import isfinite
from typing import Any, Mapping

from matching_engine.inference.contracts import (
    StandardizedValue,
    StandardValueState,
    StandardVariable,
    available_value,
    not_applicable_value,
    unresolved_value,
)

from matching_engine.inference.maturity.maturity_units import (
    MaturityUnit,
)


# ============================================================
# CONSTANTS
# ============================================================

PROFILE_MATURITY_PRODUCER = (
    "matching_engine.inference.maturity.profile_maturity"
)

PROFILE_MATURITY_METHOD_VERSION = "provisional-1"

PROFILE_MATURITY_SCALE_VERSION = "standardized-0-100-v1"


# ============================================================
# EXCEPTIONS
# ============================================================

class ProfileMaturityInputError(ValueError):
    """
    Raised when a Profile Evidence Maturity input or policy
    violates the maturity calculation contract.
    """


# ============================================================
# PROFILE TYPE
# ============================================================

class MaturityProfileType(str, Enum):
    """
    Profile classes for which reusable Evidence Maturity is
    currently constructed.
    """

    BUSINESS = "BUSINESS"
    INVESTOR = "INVESTOR"


# ============================================================
# MATURITY POLICY
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class ProfileMaturityPolicy:
    """
    Versioned profile maturity transformation policy.

    business_scale:
        tau_B^(v) > 0

    investor_scale:
        tau_I^(v) > 0

    policy_version:
        Version governing maturity contribution / profile
        construction.

    scale_version:
        Version identifying the maturity transformation scale.

    No empirical tau values are invented by this module.
    The caller supplies the approved versioned scales.
    """

    business_scale: float

    investor_scale: float

    policy_version: str

    scale_version: str = (
        PROFILE_MATURITY_SCALE_VERSION
    )

    def __post_init__(self) -> None:

        self._validate_scale(
            name="business_scale",
            value=self.business_scale,
        )

        self._validate_scale(
            name="investor_scale",
            value=self.investor_scale,
        )

        for name, value in (
            (
                "policy_version",
                self.policy_version,
            ),
            (
                "scale_version",
                self.scale_version,
            ),
        ):

            if (
                not isinstance(value, str)
                or not value.strip()
            ):
                raise ProfileMaturityInputError(
                    f"{name} must be a non-empty string."
                )

    @staticmethod
    def _validate_scale(
        *,
        name: str,
        value: float,
    ) -> None:

        if (
            isinstance(value, bool)
            or not isinstance(
                value,
                (int, float),
            )
        ):
            raise ProfileMaturityInputError(
                f"{name} must be numeric."
            )

        if not isfinite(
            float(value)
        ):
            raise ProfileMaturityInputError(
                f"{name} must be finite."
            )

        if float(value) <= 0.0:
            raise ProfileMaturityInputError(
                f"{name} must be greater than zero."
            )

    def scale_for(
        self,
        profile_type: MaturityProfileType,
    ) -> float:

        if (
            profile_type
            is MaturityProfileType.BUSINESS
        ):
            return float(
                self.business_scale
            )

        if (
            profile_type
            is MaturityProfileType.INVESTOR
        ):
            return float(
                self.investor_scale
            )

        raise ProfileMaturityInputError(
            "Unsupported maturity profile type."
        )


# ============================================================
# INPUT CONTRACT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class ProfileMaturityInputs:
    """
    Resolved profile input for Evidence Maturity.

    profile_account_id:
        Account whose reusable maturity value is being built.

    profile_type:
        BUSINESS or INVESTOR.

    maturity_units:
        Final independently informative resolved maturity units.

        Empty tuple is valid when the historical information
        environment has been successfully resolved and confirms
        a cold-start profile.

    information_state:
        AVAILABLE:
            Historical information environment was resolved.
            Calculate M, including valid zero.

        UNRESOLVED:
            Required historical information could not be
            reliably resolved. No maturity value may be
            calculated.

        NOT_APPLICABLE:
            Evidence Maturity is legitimately not applicable.

        UNAVAILABLE is not a valid profile-maturity state under
        the current specification.
    """

    profile_account_id: str

    profile_type: MaturityProfileType

    maturity_units: tuple[
        MaturityUnit,
        ...
    ]

    information_state: StandardValueState = (
        StandardValueState.AVAILABLE
    )

    def __post_init__(self) -> None:

        # ----------------------------------------------------
        # ACCOUNT ID
        # ----------------------------------------------------

        if (
            not isinstance(
                self.profile_account_id,
                str,
            )
            or not self.profile_account_id.strip()
        ):
            raise ProfileMaturityInputError(
                "profile_account_id must be "
                "a non-empty string."
            )

        # ----------------------------------------------------
        # PROFILE TYPE
        # ----------------------------------------------------

        if not isinstance(
            self.profile_type,
            MaturityProfileType,
        ):
            raise ProfileMaturityInputError(
                "profile_type must be a "
                "MaturityProfileType."
            )

        # ----------------------------------------------------
        # INFORMATION STATE
        # ----------------------------------------------------

        if not isinstance(
            self.information_state,
            StandardValueState,
        ):
            raise ProfileMaturityInputError(
                "information_state must be a "
                "StandardValueState."
            )

        if (
            self.information_state
            is StandardValueState.UNAVAILABLE
        ):
            raise ProfileMaturityInputError(
                "UNAVAILABLE is not a valid profile "
                "Evidence Maturity state."
            )

        # ----------------------------------------------------
        # UNIT COLLECTION
        # ----------------------------------------------------

        if not isinstance(
            self.maturity_units,
            tuple,
        ):
            raise ProfileMaturityInputError(
                "maturity_units must be a tuple."
            )

        for unit in self.maturity_units:

            if not isinstance(
                unit,
                MaturityUnit,
            ):
                raise ProfileMaturityInputError(
                    "maturity_units must contain only "
                    "MaturityUnit objects."
                )

        # ----------------------------------------------------
        # DUPLICATE UNIT PROTECTION
        # ----------------------------------------------------

        unit_ids = tuple(
            unit.unit_id
            for unit in self.maturity_units
        )

        if (
            len(set(unit_ids))
            != len(unit_ids)
        ):
            raise ProfileMaturityInputError(
                "maturity_units contains duplicate "
                "unit_id values."
            )

        # ----------------------------------------------------
        # ATTRIBUTION
        # ----------------------------------------------------

        for unit in self.maturity_units:

            if (
                unit.subject_account_id
                != self.profile_account_id
            ):
                raise ProfileMaturityInputError(
                    "Every maturity unit must belong to "
                    "profile_account_id."
                )

            if (
                unit.account_class
                != self.profile_type.value
            ):
                raise ProfileMaturityInputError(
                    "Maturity-unit account_class does not "
                    "match profile_type."
                )

        # ----------------------------------------------------
        # NON-AVAILABLE INFORMATION STATES
        #
        # We deliberately prevent a caller from supplying a
        # resolved unit set while simultaneously declaring the
        # underlying information unresolved or N/A.
        # ----------------------------------------------------

        if (
            self.information_state
            is not StandardValueState.AVAILABLE
            and self.maturity_units
        ):
            raise ProfileMaturityInputError(
                "UNRESOLVED or NOT_APPLICABLE maturity "
                "inputs cannot contain resolved maturity "
                "units."
            )

        # ----------------------------------------------------
        # SUPERSESSION INTEGRITY
        #
        # Supersession has already occurred upstream.
        # Refuse to double-count an explicitly superseded unit.
        # ----------------------------------------------------

        active_unit_ids = set(
            unit_ids
        )

        superseded_unit_ids = {
            superseded_id
            for unit in self.maturity_units
            for superseded_id
            in unit.supersedes_unit_ids
        }

        if active_unit_ids.intersection(
            superseded_unit_ids
        ):
            raise ProfileMaturityInputError(
                "Resolved maturity_units cannot contain "
                "both an active unit and a unit explicitly "
                "superseded by another active unit."
            )


# ============================================================
# PROFILE MATURITY CALCULATOR
# ============================================================

class ProfileEvidenceMaturityCalculator:
    """
    Deterministic Business / Investor profile Evidence Maturity
    calculator.

    This calculator:

        1. receives final resolved Maturity Units;
        2. calculates effective evidence mass N_m;
        3. applies the versioned saturating transformation;
        4. returns standardized M in [0, 100].

    It does NOT:
        - interpret raw event logs;
        - assign maturity contribution q;
        - perform deduplication;
        - perform episode grouping;
        - perform supersession;
        - select tau empirically;
        - calculate Historical Evidence E;
        - construct Relationship Maturity M_R;
        - normalize maturity to m in [0,1];
        - calculate Adaptive Evidence weight.
    """

    def __init__(
        self,
        *,
        method_version: str = (
            PROFILE_MATURITY_METHOD_VERSION
        ),
    ) -> None:

        if (
            not isinstance(
                method_version,
                str,
            )
            or not method_version.strip()
        ):
            raise ProfileMaturityInputError(
                "method_version must be "
                "a non-empty string."
            )

        self.method_version = (
            method_version
        )

    # ========================================================
    # OUTPUT VARIABLE
    # ========================================================

    @staticmethod
    def _output_variable(
        profile_type: MaturityProfileType,
    ) -> StandardVariable:

        if (
            profile_type
            is MaturityProfileType.BUSINESS
        ):
            return (
                StandardVariable
                .BUSINESS_EVIDENCE_MATURITY
            )

        if (
            profile_type
            is MaturityProfileType.INVESTOR
        ):
            return (
                StandardVariable
                .INVESTOR_EVIDENCE_MATURITY
            )

        raise ProfileMaturityInputError(
            "Unsupported maturity profile type."
        )

    # ========================================================
    # CALCULATION
    # ========================================================

    def calculate(
        self,
        *,
        inputs: ProfileMaturityInputs,
        policy: ProfileMaturityPolicy,
        metadata: Mapping[str, Any] | None = None,
    ) -> StandardizedValue:

        output_variable = (
            self._output_variable(
                inputs.profile_type
            )
        )

        result_metadata = dict(
            metadata or {}
        )

        result_metadata.update(
            {
                "profile_account_id": (
                    inputs.profile_account_id
                ),
                "profile_type": (
                    inputs.profile_type.value
                ),
                "maturity_scale_version": (
                    policy.scale_version
                ),
            }
        )

        # ----------------------------------------------------
        # NOT APPLICABLE
        # ----------------------------------------------------

        if (
            inputs.information_state
            is StandardValueState.NOT_APPLICABLE
        ):

            return not_applicable_value(
                variable=output_variable,
                producer=(
                    PROFILE_MATURITY_PRODUCER
                ),
                method_version=(
                    self.method_version
                ),
                policy_version=(
                    policy.policy_version
                ),
                metadata=result_metadata,
            )

        # ----------------------------------------------------
        # UNRESOLVED
        # ----------------------------------------------------

        if (
            inputs.information_state
            is StandardValueState.UNRESOLVED
        ):

            return unresolved_value(
                variable=output_variable,
                producer=(
                    PROFILE_MATURITY_PRODUCER
                ),
                method_version=(
                    self.method_version
                ),
                policy_version=(
                    policy.policy_version
                ),
                metadata=result_metadata,
            )

        # ----------------------------------------------------
        # POLICY CONSISTENCY
        #
        # Every resolved maturity unit must have been produced
        # under the same maturity policy version being used for
        # this profile calculation.
        # ----------------------------------------------------

        for unit in inputs.maturity_units:

            if (
                unit.policy_version
                != policy.policy_version
            ):
                raise ProfileMaturityInputError(
                    "All maturity units must use the same "
                    "policy version as ProfileMaturityPolicy."
                )

        # ----------------------------------------------------
        # EFFECTIVE EVIDENCE MASS
        # ----------------------------------------------------

        effective_evidence_mass = sum(
            unit.effective_maturity_mass
            for unit in inputs.maturity_units
        )

        contributing_unit_count = sum(
            1
            for unit in inputs.maturity_units
            if unit.contributes_information
        )

        zero_contribution_unit_count = (
            len(inputs.maturity_units)
            - contributing_unit_count
        )

        latest_maturity_event_at: (
            datetime | None
        ) = None

        for unit in inputs.maturity_units:

            if (
                latest_maturity_event_at is None
                or unit.event_timestamp
                > latest_maturity_event_at
            ):
                latest_maturity_event_at = (
                    unit.event_timestamp
                )

        # ----------------------------------------------------
        # PROFILE-SPECIFIC SCALE
        # ----------------------------------------------------

        maturity_scale = (
            policy.scale_for(
                inputs.profile_type
            )
        )

        # ----------------------------------------------------
        # STANDARDIZED 0-100 SATURATING TRANSFORM
        #
        #                 N_m
        # M = 100 * ----------------
        #               N_m + tau
        #
        # When N_m == 0:
        #
        # M = 0
        #
        # This is AVAILABLE, not missing.
        # ----------------------------------------------------

        maturity_value = (
            100.0
            * effective_evidence_mass
            / (
                effective_evidence_mass
                + maturity_scale
            )
        )

        result_metadata.update(
            {
                "effective_evidence_mass": (
                    effective_evidence_mass
                ),
                "maturity_scale": (
                    maturity_scale
                ),
                "maturity_unit_count": (
                    len(inputs.maturity_units)
                ),
                "contributing_maturity_unit_count": (
                    contributing_unit_count
                ),
                "zero_contribution_unit_count": (
                    zero_contribution_unit_count
                ),
                "latest_maturity_event_at": (
                    latest_maturity_event_at
                ),
                "transformation": (
                    "100*N/(N+TAU)"
                ),
            }
        )

        return available_value(
            variable=output_variable,
            value=maturity_value,
            producer=PROFILE_MATURITY_PRODUCER,
            method_version=(
                self.method_version
            ),
            policy_version=(
                policy.policy_version
            ),
            metadata=result_metadata,
        )


# ============================================================
# DEFAULT CALCULATOR
# ============================================================

DEFAULT_PROFILE_EVIDENCE_MATURITY_CALCULATOR = (
    ProfileEvidenceMaturityCalculator()
)
