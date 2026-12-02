"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.inference.predictive.profile_representation

Purpose:
    Validates and standardizes reusable Business and Investor
    predictive profile representations.

Architecture:

    Business Predictive Snapshot X_B
                |
                v
      Approved Profile Model
                |
                v
              Z_B


    Investor Predictive Snapshot X_I
                |
                v
      Approved Profile Model
                |
                v
              Z_I


Important:

    Z_B != Relationship Prediction
    Z_I != Relationship Prediction

The profile representation belongs to the account class and may
be reused across multiple authorized matching relationships.

This module does NOT:

    - select a production ML model;
    - train a model;
    - perform Hard Eligibility;
    - calculate Compatibility;
    - calculate Historical Evidence;
    - calculate Evidence Maturity;
    - calculate relationship probability P_R,G;
    - calculate prediction_score_100;
    - calculate Adaptive Evidence.

The numerical transformation f_P,B or f_P,I is performed by an
approved external/versioned predictive model.

This module receives that model output and converts it into the
canonical Raymoch standardized predictive-profile contract.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from math import isfinite
from typing import Any, Mapping

from matching_engine.inference.contracts import (
    StandardizedValue,
    StandardVariable,
    available_value,
)

from matching_engine.inference.predictive.feature_snapshot import (
    PredictiveFeatureScope,
    PredictiveFeatureSnapshot,
)


# ============================================================
# CONSTANTS
# ============================================================

PROFILE_REPRESENTATION_PRODUCER = (
    "matching_engine.inference.predictive.profile_representation"
)

PROFILE_REPRESENTATION_METHOD_VERSION = "provisional-1"


# ============================================================
# EXCEPTIONS
# ============================================================

class PredictiveProfileRepresentationError(ValueError):
    """
    Raised when a predictive profile representation violates
    the profile-representation contract.
    """


# ============================================================
# PROFILE TYPE
# ============================================================

class PredictiveProfileType(str, Enum):
    """
    Account classes that currently support reusable predictive
    profile representations.
    """

    BUSINESS = "BUSINESS"
    INVESTOR = "INVESTOR"


# ============================================================
# MODEL OUTPUT CONTRACT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class PredictiveProfileModelOutput:
    """
    Raw output produced by an approved predictive profile model.

    vector:
        Learned multidimensional representation.

        The vector is deliberately not interpreted here as a
        probability vector or score vector.

        Its dimensions are defined by the applicable versioned
        predictive model.

    model_id:
        Stable model identifier.

    model_version:
        Exact deployed model version that produced the vector.

    representation_schema_version:
        Version defining the meaning/order of vector dimensions.

    generated_at:
        Timestamp at which the representation was generated.

    metadata:
        Optional model-level traceability information.
    """

    vector: tuple[
        float,
        ...
    ]

    model_id: str

    model_version: str

    representation_schema_version: str

    generated_at: datetime

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:

        # ----------------------------------------------------
        # VECTOR CONTRACT
        # ----------------------------------------------------

        if not isinstance(
            self.vector,
            tuple,
        ):
            raise PredictiveProfileRepresentationError(
                "vector must be a tuple."
            )

        if not self.vector:
            raise PredictiveProfileRepresentationError(
                "vector cannot be empty."
            )

        for value in self.vector:

            if (
                isinstance(value, bool)
                or not isinstance(
                    value,
                    (int, float),
                )
            ):
                raise PredictiveProfileRepresentationError(
                    "Predictive profile vector elements must "
                    "be numeric."
                )

            if not isfinite(
                float(value)
            ):
                raise PredictiveProfileRepresentationError(
                    "Predictive profile vector elements must "
                    "be finite."
                )

        # ----------------------------------------------------
        # MODEL IDENTIFIERS
        # ----------------------------------------------------

        for name, value in (
            (
                "model_id",
                self.model_id,
            ),
            (
                "model_version",
                self.model_version,
            ),
            (
                "representation_schema_version",
                self.representation_schema_version,
            ),
        ):

            if (
                not isinstance(value, str)
                or not value.strip()
            ):
                raise PredictiveProfileRepresentationError(
                    f"{name} must be a non-empty string."
                )

        # ----------------------------------------------------
        # TIMESTAMP
        # ----------------------------------------------------

        if not isinstance(
            self.generated_at,
            datetime,
        ):
            raise PredictiveProfileRepresentationError(
                "generated_at must be a datetime."
            )


# ============================================================
# STANDARDIZED PROFILE REPRESENTATION RECORD
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class PredictiveProfileRepresentation:
    """
    Traceable standardized reusable predictive-profile record.

    representation:
        StandardizedValue containing either:

            BUSINESS_PREDICTIVE_PROFILE

        or:

            INVESTOR_PREDICTIVE_PROFILE

    The original account-level feature snapshot remains
    independently identifiable through feature_snapshot_id and
    feature_snapshot_version.
    """

    representation_id: str

    account_id: str

    profile_type: PredictiveProfileType

    goal_id: str

    representation: StandardizedValue

    feature_snapshot_id: str

    feature_snapshot_version: str

    feature_schema_version: str

    model_id: str

    model_version: str

    representation_schema_version: str

    generated_at: datetime

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:

        for name, value in (
            (
                "representation_id",
                self.representation_id,
            ),
            (
                "account_id",
                self.account_id,
            ),
            (
                "goal_id",
                self.goal_id,
            ),
            (
                "feature_snapshot_id",
                self.feature_snapshot_id,
            ),
            (
                "feature_snapshot_version",
                self.feature_snapshot_version,
            ),
            (
                "feature_schema_version",
                self.feature_schema_version,
            ),
            (
                "model_id",
                self.model_id,
            ),
            (
                "model_version",
                self.model_version,
            ),
            (
                "representation_schema_version",
                self.representation_schema_version,
            ),
        ):

            if (
                not isinstance(value, str)
                or not value.strip()
            ):
                raise PredictiveProfileRepresentationError(
                    f"{name} must be a non-empty string."
                )

        if not isinstance(
            self.profile_type,
            PredictiveProfileType,
        ):
            raise PredictiveProfileRepresentationError(
                "profile_type must be a "
                "PredictiveProfileType."
            )

        if not isinstance(
            self.representation,
            StandardizedValue,
        ):
            raise PredictiveProfileRepresentationError(
                "representation must be a "
                "StandardizedValue."
            )

        if not isinstance(
            self.generated_at,
            datetime,
        ):
            raise PredictiveProfileRepresentationError(
                "generated_at must be a datetime."
            )

        expected_variable = (
            StandardVariable.BUSINESS_PREDICTIVE_PROFILE
            if (
                self.profile_type
                is PredictiveProfileType.BUSINESS
            )
            else
            StandardVariable.INVESTOR_PREDICTIVE_PROFILE
        )

        if (
            self.representation.variable
            is not expected_variable
        ):
            raise PredictiveProfileRepresentationError(
                "Standardized predictive-profile variable "
                "does not match profile_type."
            )


# ============================================================
# PROFILE REPRESENTATION BUILDER
# ============================================================

class PredictiveProfileRepresentationBuilder:
    """
    Converts approved model output into a standardized reusable
    Business or Investor predictive profile representation.

    The builder validates the boundary:

        Feature Snapshot
            ->
        Approved Model Output
            ->
        Standardized Z_B / Z_I

    It does not execute the ML model itself.
    """

    def __init__(
        self,
        *,
        method_version: str = (
            PROFILE_REPRESENTATION_METHOD_VERSION
        ),
    ) -> None:

        if (
            not isinstance(
                method_version,
                str,
            )
            or not method_version.strip()
        ):
            raise PredictiveProfileRepresentationError(
                "method_version must be a non-empty string."
            )

        self.method_version = method_version

    # ========================================================
    # SCOPE MAPPING
    # ========================================================

    @staticmethod
    def _profile_type_from_scope(
        scope: PredictiveFeatureScope,
    ) -> PredictiveProfileType:

        if (
            scope
            is PredictiveFeatureScope.BUSINESS
        ):
            return PredictiveProfileType.BUSINESS

        if (
            scope
            is PredictiveFeatureScope.INVESTOR
        ):
            return PredictiveProfileType.INVESTOR

        raise PredictiveProfileRepresentationError(
            "Relationship feature snapshots cannot be used "
            "to construct account-level predictive profiles."
        )

    @staticmethod
    def _output_variable(
        profile_type: PredictiveProfileType,
    ) -> StandardVariable:

        if (
            profile_type
            is PredictiveProfileType.BUSINESS
        ):
            return (
                StandardVariable
                .BUSINESS_PREDICTIVE_PROFILE
            )

        if (
            profile_type
            is PredictiveProfileType.INVESTOR
        ):
            return (
                StandardVariable
                .INVESTOR_PREDICTIVE_PROFILE
            )

        raise PredictiveProfileRepresentationError(
            "Unsupported predictive profile type."
        )

    # ========================================================
    # BUILD
    # ========================================================

    def build(
        self,
        *,
        representation_id: str,
        feature_snapshot: PredictiveFeatureSnapshot,
        model_output: PredictiveProfileModelOutput,
        metadata: Mapping[str, Any] | None = None,
    ) -> PredictiveProfileRepresentation:
        """
        Construct a standardized reusable predictive profile.
        """

        if (
            not isinstance(
                representation_id,
                str,
            )
            or not representation_id.strip()
        ):
            raise PredictiveProfileRepresentationError(
                "representation_id must be "
                "a non-empty string."
            )

        if not isinstance(
            feature_snapshot,
            PredictiveFeatureSnapshot,
        ):
            raise PredictiveProfileRepresentationError(
                "feature_snapshot must be a "
                "PredictiveFeatureSnapshot."
            )

        if not isinstance(
            model_output,
            PredictiveProfileModelOutput,
        ):
            raise PredictiveProfileRepresentationError(
                "model_output must be a "
                "PredictiveProfileModelOutput."
            )

        profile_type = (
            self._profile_type_from_scope(
                feature_snapshot.scope
            )
        )

        # ----------------------------------------------------
        # TEMPORAL INTEGRITY
        #
        # The profile representation cannot exist before the
        # feature snapshot used to produce it.
        #
        # t_snapshot <= t_profile
        # ----------------------------------------------------

        try:

            generated_before_snapshot = (
                model_output.generated_at
                < feature_snapshot.snapshot_timestamp
            )

        except TypeError as exc:

            raise PredictiveProfileRepresentationError(
                "Feature-snapshot and model-output timestamps "
                "must use compatible datetime timezone "
                "representations."
            ) from exc

        if generated_before_snapshot:
            raise PredictiveProfileRepresentationError(
                "Predictive profile representation cannot "
                "be generated before its feature snapshot."
            )

        # ----------------------------------------------------
        # STANDARDIZED OUTPUT VARIABLE
        # ----------------------------------------------------

        output_variable = (
            self._output_variable(
                profile_type
            )
        )

        result_metadata = dict(
            metadata or {}
        )

        result_metadata.update(
            {
                "feature_snapshot_id": (
                    feature_snapshot
                    .feature_snapshot_id
                ),
                "feature_snapshot_version": (
                    feature_snapshot
                    .feature_snapshot_version
                ),
                "feature_schema_version": (
                    feature_snapshot
                    .policy
                    .feature_schema_version
                ),
                "feature_policy_version": (
                    feature_snapshot
                    .policy
                    .policy_version
                ),
                "model_id": (
                    model_output.model_id
                ),
                "model_version": (
                    model_output.model_version
                ),
                "representation_schema_version": (
                    model_output
                    .representation_schema_version
                ),
                "vector_dimension": (
                    len(model_output.vector)
                ),
                "generated_at": (
                    model_output.generated_at
                ),
            }
        )

        # ----------------------------------------------------
        # STANDARDIZED Z_B / Z_I
        # ----------------------------------------------------

        standardized_representation = (
            available_value(
                variable=output_variable,
                value=tuple(
                    float(value)
                    for value
                    in model_output.vector
                ),
                producer=(
                    PROFILE_REPRESENTATION_PRODUCER
                ),
                method_version=(
                    self.method_version
                ),
                policy_version=(
                    feature_snapshot
                    .policy
                    .policy_version
                ),
                metadata=result_metadata,
            )
        )

        combined_metadata = dict(
            model_output.metadata
        )

        combined_metadata.update(
            metadata or {}
        )

        return PredictiveProfileRepresentation(
            representation_id=representation_id,
            account_id=(
                feature_snapshot.subject_id
            ),
            profile_type=profile_type,
            goal_id=(
                feature_snapshot.goal_id
            ),
            representation=(
                standardized_representation
            ),
            feature_snapshot_id=(
                feature_snapshot
                .feature_snapshot_id
            ),
            feature_snapshot_version=(
                feature_snapshot
                .feature_snapshot_version
            ),
            feature_schema_version=(
                feature_snapshot
                .policy
                .feature_schema_version
            ),
            model_id=(
                model_output.model_id
            ),
            model_version=(
                model_output.model_version
            ),
            representation_schema_version=(
                model_output
                .representation_schema_version
            ),
            generated_at=(
                model_output.generated_at
            ),
            metadata=combined_metadata,
        )


# ============================================================
# DEFAULT BUILDER
# ============================================================

DEFAULT_PREDICTIVE_PROFILE_REPRESENTATION_BUILDER = (
    PredictiveProfileRepresentationBuilder()
)