"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.inference.predictive.relationship_prediction

Purpose:
    Validates and standardizes relationship-level predictive
    output.

Architecture:

        Business Predictive Profile Z_B
                    \
                     \
        Investor Predictive Profile Z_I
                       \
                        +----> Approved Relationship Model
                       /                  |
        Relationship X_R,G              |
                                          v
                               P_R,G in [0,1]
                                          |
                                          v
                              P*_R,G in [0,100]


Core identity:

    P*_R,G = 100 * P_R,G

These are the same prediction represented on two numerical
scales. They are not independent predictive quantities.

Important:
    This module does NOT:

        - train a predictive model;
        - select the winning model;
        - calculate Z_B;
        - calculate Z_I;
        - determine Hard Eligibility;
        - calculate Compatibility;
        - calculate Historical Evidence;
        - calculate Evidence Maturity;
        - calculate Adaptive Evidence;
        - calculate the final Match Score.

The numerical probability is produced by an external approved
predictive model. This module validates its provenance,
authorization, schema compatibility, temporal integrity, and
standardized output.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from math import isfinite
from typing import Any, Mapping

from matching_engine.inference.contracts import (
    StandardizedValue,
    StandardValueState,
    StandardVariable,
    available_value,
)

from matching_engine.inference.predictive.feature_snapshot import (
    PredictiveFeatureScope,
    PredictiveFeatureSnapshot,
)

from matching_engine.inference.predictive.model_registry import (
    PredictiveModelKind,
    PredictiveModelRegistry,
)

from matching_engine.inference.predictive.profile_representation import (
    PredictiveProfileRepresentation,
    PredictiveProfileType,
)


# ============================================================
# CONSTANTS
# ============================================================

RELATIONSHIP_PREDICTION_PRODUCER = (
    "matching_engine.inference.predictive.relationship_prediction"
)

RELATIONSHIP_PREDICTION_METHOD_VERSION = "provisional-1"


# ============================================================
# EXCEPTIONS
# ============================================================

class RelationshipPredictionError(ValueError):
    """
    Raised when relationship prediction input, model provenance,
    temporal integrity, or standardized output violates the
    Predictive Evidence contract.
    """


# ============================================================
# RELATIONSHIP PREDICTION INPUTS
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class RelationshipPredictionInputs:
    """
    Approved standardized inputs for one relationship-level
    prediction.

    relationship_id:
        Current instantiated Business-Investor relationship.

    goal_id:
        Goal for which the probability is being predicted.

    business_profile:
        Reusable Business predictive representation Z_B.

    investor_profile:
        Reusable Investor predictive representation Z_I.

    input_schema_version:
        Version of the assembled relationship-model input
        contract.

        This covers the complete model input boundary:

            Z_B + Z_I + optional X_R,G

        rather than merely the feature schema of one component.

    relationship_feature_snapshot:
        Optional relationship-level predictive feature snapshot
        X_R,G.

        Whether a given deployed model requires such a snapshot
        belongs to that model's approved input assembly contract.
    """

    relationship_id: str

    goal_id: str

    business_profile: PredictiveProfileRepresentation

    investor_profile: PredictiveProfileRepresentation

    input_schema_version: str

    relationship_feature_snapshot: (
        PredictiveFeatureSnapshot | None
    ) = None

    def __post_init__(self) -> None:

        # ----------------------------------------------------
        # REQUIRED IDENTIFIERS
        # ----------------------------------------------------

        for name, value in (
            (
                "relationship_id",
                self.relationship_id,
            ),
            (
                "goal_id",
                self.goal_id,
            ),
            (
                "input_schema_version",
                self.input_schema_version,
            ),
        ):

            if (
                not isinstance(value, str)
                or not value.strip()
            ):
                raise RelationshipPredictionError(
                    f"{name} must be a non-empty string."
                )

        # ----------------------------------------------------
        # PROFILE RECORD TYPES
        # ----------------------------------------------------

        if not isinstance(
            self.business_profile,
            PredictiveProfileRepresentation,
        ):
            raise RelationshipPredictionError(
                "business_profile must be a "
                "PredictiveProfileRepresentation."
            )

        if not isinstance(
            self.investor_profile,
            PredictiveProfileRepresentation,
        ):
            raise RelationshipPredictionError(
                "investor_profile must be a "
                "PredictiveProfileRepresentation."
            )

        # ----------------------------------------------------
        # PROFILE CLASS
        # ----------------------------------------------------

        if (
            self.business_profile.profile_type
            is not PredictiveProfileType.BUSINESS
        ):
            raise RelationshipPredictionError(
                "business_profile must contain a "
                "BUSINESS predictive representation."
            )

        if (
            self.investor_profile.profile_type
            is not PredictiveProfileType.INVESTOR
        ):
            raise RelationshipPredictionError(
                "investor_profile must contain an "
                "INVESTOR predictive representation."
            )

        # ----------------------------------------------------
        # DISTINCT ACCOUNTS
        # ----------------------------------------------------

        if (
            self.business_profile.account_id
            == self.investor_profile.account_id
        ):
            raise RelationshipPredictionError(
                "Business and Investor account IDs "
                "must be distinct."
            )

        # ----------------------------------------------------
        # GOAL CONSISTENCY
        # ----------------------------------------------------

        if (
            self.business_profile.goal_id
            != self.goal_id
        ):
            raise RelationshipPredictionError(
                "Business predictive profile goal does not "
                "match relationship prediction goal."
            )

        if (
            self.investor_profile.goal_id
            != self.goal_id
        ):
            raise RelationshipPredictionError(
                "Investor predictive profile goal does not "
                "match relationship prediction goal."
            )

        # ----------------------------------------------------
        # OPTIONAL RELATIONSHIP FEATURE SNAPSHOT
        # ----------------------------------------------------

        if (
            self.relationship_feature_snapshot
            is not None
        ):

            snapshot = (
                self.relationship_feature_snapshot
            )

            if not isinstance(
                snapshot,
                PredictiveFeatureSnapshot,
            ):
                raise RelationshipPredictionError(
                    "relationship_feature_snapshot must be "
                    "None or a PredictiveFeatureSnapshot."
                )

            if (
                snapshot.scope
                is not PredictiveFeatureScope.RELATIONSHIP
            ):
                raise RelationshipPredictionError(
                    "relationship_feature_snapshot must use "
                    "RELATIONSHIP scope."
                )

            if (
                snapshot.subject_id
                != self.relationship_id
            ):
                raise RelationshipPredictionError(
                    "Relationship feature snapshot subject_id "
                    "does not match relationship_id."
                )

            if (
                snapshot.goal_id
                != self.goal_id
            ):
                raise RelationshipPredictionError(
                    "Relationship feature snapshot goal does "
                    "not match prediction goal."
                )


# ============================================================
# RAW APPROVED MODEL OUTPUT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class RelationshipPredictionModelOutput:
    """
    Raw output from the selected relationship predictive model.

    probability:
        Calibrated or approved model probability P_R,G in [0,1].

    model_id / model_version:
        Exact model version claiming responsibility for this
        prediction.

    output_schema_version:
        Output contract emitted by the model.

    predicted_at:
        Time the relationship prediction was produced.

    calibration_version:
        Calibration artifact used for this model output,
        where applicable.
    """

    probability: float

    model_id: str

    model_version: str

    output_schema_version: str

    predicted_at: datetime

    calibration_version: str | None = None

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:

        # ----------------------------------------------------
        # PROBABILITY
        # ----------------------------------------------------

        if (
            isinstance(
                self.probability,
                bool,
            )
            or not isinstance(
                self.probability,
                (int, float),
            )
        ):
            raise RelationshipPredictionError(
                "probability must be numeric."
            )

        probability = float(
            self.probability
        )

        if not isfinite(
            probability
        ):
            raise RelationshipPredictionError(
                "probability must be finite."
            )

        if not 0.0 <= probability <= 1.0:
            raise RelationshipPredictionError(
                "probability must be within [0, 1]."
            )

        # ----------------------------------------------------
        # REQUIRED MODEL IDENTIFIERS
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
                "output_schema_version",
                self.output_schema_version,
            ),
        ):

            if (
                not isinstance(value, str)
                or not value.strip()
            ):
                raise RelationshipPredictionError(
                    f"{name} must be a non-empty string."
                )

        # ----------------------------------------------------
        # PREDICTION TIMESTAMP
        # ----------------------------------------------------

        if not isinstance(
            self.predicted_at,
            datetime,
        ):
            raise RelationshipPredictionError(
                "predicted_at must be a datetime."
            )

        # ----------------------------------------------------
        # OPTIONAL CALIBRATION VERSION
        # ----------------------------------------------------

        if (
            self.calibration_version
            is not None
            and (
                not isinstance(
                    self.calibration_version,
                    str,
                )
                or not self.calibration_version.strip()
            )
        ):
            raise RelationshipPredictionError(
                "calibration_version must be None or "
                "a non-empty string."
            )


# ============================================================
# STANDARDIZED RELATIONSHIP PREDICTION RECORD
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class RelationshipPredictionRecord:
    """
    Standardized traceable Predictive Evidence result.

    prediction_probability:
        P_R,G in [0,1].

    prediction_score_100:
        P*_R,G in [0,100].

    Invariant:

        prediction_score_100
            =
        100 * prediction_probability
    """

    prediction_id: str

    relationship_id: str

    business_account_id: str

    investor_account_id: str

    goal_id: str

    prediction_probability: StandardizedValue

    prediction_score_100: StandardizedValue

    model_id: str

    model_version: str

    registry_version: str

    input_schema_version: str

    output_schema_version: str

    calibration_version: str | None

    predicted_at: datetime

    business_representation_id: str

    investor_representation_id: str

    relationship_feature_snapshot_id: (
        str | None
    )

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:

        # ----------------------------------------------------
        # REQUIRED IDS
        # ----------------------------------------------------

        for name, value in (
            (
                "prediction_id",
                self.prediction_id,
            ),
            (
                "relationship_id",
                self.relationship_id,
            ),
            (
                "business_account_id",
                self.business_account_id,
            ),
            (
                "investor_account_id",
                self.investor_account_id,
            ),
            (
                "goal_id",
                self.goal_id,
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
                "registry_version",
                self.registry_version,
            ),
            (
                "input_schema_version",
                self.input_schema_version,
            ),
            (
                "output_schema_version",
                self.output_schema_version,
            ),
            (
                "business_representation_id",
                self.business_representation_id,
            ),
            (
                "investor_representation_id",
                self.investor_representation_id,
            ),
        ):

            if (
                not isinstance(value, str)
                or not value.strip()
            ):
                raise RelationshipPredictionError(
                    f"{name} must be a non-empty string."
                )

        # ----------------------------------------------------
        # STANDARDIZED P VARIABLE
        # ----------------------------------------------------

        if not isinstance(
            self.prediction_probability,
            StandardizedValue,
        ):
            raise RelationshipPredictionError(
                "prediction_probability must be a "
                "StandardizedValue."
            )

        if (
            self.prediction_probability.variable
            is not StandardVariable.PREDICTION_PROBABILITY
        ):
            raise RelationshipPredictionError(
                "prediction_probability contains the wrong "
                "StandardVariable."
            )

        # ----------------------------------------------------
        # STANDARDIZED P* VARIABLE
        # ----------------------------------------------------

        if not isinstance(
            self.prediction_score_100,
            StandardizedValue,
        ):
            raise RelationshipPredictionError(
                "prediction_score_100 must be a "
                "StandardizedValue."
            )

        if (
            self.prediction_score_100.variable
            is not StandardVariable.PREDICTION_SCORE_100
        ):
            raise RelationshipPredictionError(
                "prediction_score_100 contains the wrong "
                "StandardVariable."
            )

        if (
            self.prediction_probability.state
            is not StandardValueState.AVAILABLE
            or self.prediction_score_100.state
            is not StandardValueState.AVAILABLE
        ):
            raise RelationshipPredictionError(
                "Completed relationship prediction must "
                "contain AVAILABLE P and P* values."
            )

        # ----------------------------------------------------
        # P* = 100 P
        # ----------------------------------------------------

        expected_score_100 = (
            100.0
            * float(
                self.prediction_probability.value
            )
        )

        actual_score_100 = float(
            self.prediction_score_100.value
        )

        if (
            abs(
                expected_score_100
                - actual_score_100
            )
            > 1e-9
        ):
            raise RelationshipPredictionError(
                "prediction_score_100 must equal "
                "100 * prediction_probability."
            )

        if not isinstance(
            self.predicted_at,
            datetime,
        ):
            raise RelationshipPredictionError(
                "predicted_at must be a datetime."
            )


# ============================================================
# RELATIONSHIP PREDICTION BUILDER
# ============================================================

class RelationshipPredictionBuilder:
    """
    Validates one externally generated relationship prediction
    and converts it into canonical P and P* standardized values.

    Runtime boundary:

        Z_B
          \
           \
        Z_I ---> approved relationship model ---> P ---> P*
           /
        X_R,G

    No model inference occurs inside this builder.
    """

    def __init__(
        self,
        *,
        method_version: str = (
            RELATIONSHIP_PREDICTION_METHOD_VERSION
        ),
    ) -> None:

        if (
            not isinstance(
                method_version,
                str,
            )
            or not method_version.strip()
        ):
            raise RelationshipPredictionError(
                "method_version must be "
                "a non-empty string."
            )

        self.method_version = method_version

    # ========================================================
    # BUILD
    # ========================================================

    def build(
        self,
        *,
        prediction_id: str,
        inputs: RelationshipPredictionInputs,
        model_output: RelationshipPredictionModelOutput,
        registry: PredictiveModelRegistry,
        metadata: Mapping[str, Any] | None = None,
    ) -> RelationshipPredictionRecord:

        if (
            not isinstance(
                prediction_id,
                str,
            )
            or not prediction_id.strip()
        ):
            raise RelationshipPredictionError(
                "prediction_id must be "
                "a non-empty string."
            )

        if not isinstance(
            inputs,
            RelationshipPredictionInputs,
        ):
            raise RelationshipPredictionError(
                "inputs must be "
                "RelationshipPredictionInputs."
            )

        if not isinstance(
            model_output,
            RelationshipPredictionModelOutput,
        ):
            raise RelationshipPredictionError(
                "model_output must be "
                "RelationshipPredictionModelOutput."
            )

        if not isinstance(
            registry,
            PredictiveModelRegistry,
        ):
            raise RelationshipPredictionError(
                "registry must be a "
                "PredictiveModelRegistry."
            )

        # ----------------------------------------------------
        # EXACT MODEL APPROVAL
        # ----------------------------------------------------

        registered_model = (
            registry.require_approved(
                model_id=(
                    model_output.model_id
                ),
                model_version=(
                    model_output.model_version
                ),
            )
        )

        # ----------------------------------------------------
        # MODEL ROLE
        # ----------------------------------------------------

        if (
            registered_model.model_kind
            is not PredictiveModelKind.RELATIONSHIP
        ):
            raise RelationshipPredictionError(
                "Selected predictive model is approved, "
                "but is not a RELATIONSHIP model."
            )

        # ----------------------------------------------------
        # GOAL COMPATIBILITY
        # ----------------------------------------------------

        if (
            registered_model.goal_id
            != inputs.goal_id
        ):
            raise RelationshipPredictionError(
                "Registered relationship model goal does not "
                "match prediction goal."
            )

        # ----------------------------------------------------
        # INPUT SCHEMA COMPATIBILITY
        # ----------------------------------------------------

        if (
            registered_model.feature_schema_version
            != inputs.input_schema_version
        ):
            raise RelationshipPredictionError(
                "Relationship model input schema does not "
                "match assembled prediction input schema."
            )

        # ----------------------------------------------------
        # OUTPUT SCHEMA COMPATIBILITY
        # ----------------------------------------------------

        if (
            registered_model.output_schema_version
            != model_output.output_schema_version
        ):
            raise RelationshipPredictionError(
                "Relationship model output schema does not "
                "match registered output schema."
            )

        # ----------------------------------------------------
        # CALIBRATION VERSION
        # ----------------------------------------------------

        if (
            registered_model.calibration_version
            != model_output.calibration_version
        ):
            raise RelationshipPredictionError(
                "Prediction calibration version does not "
                "match the registered model version."
            )

        prediction_time = (
            model_output.predicted_at
        )

        # ----------------------------------------------------
        # MODEL MUST ALREADY BE APPROVED
        # ----------------------------------------------------

        if (
            registered_model.approved_at
            is not None
        ):

            try:

                prediction_before_approval = (
                    prediction_time
                    < registered_model.approved_at
                )

            except TypeError as exc:

                raise RelationshipPredictionError(
                    "Prediction and model approval timestamps "
                    "must use compatible datetime timezone "
                    "representations."
                ) from exc

            if prediction_before_approval:
                raise RelationshipPredictionError(
                    "Production relationship prediction "
                    "cannot predate model approval."
                )

        # ----------------------------------------------------
        # PROFILE TEMPORAL INTEGRITY
        #
        # Z_B and Z_I must exist no later than prediction time.
        # ----------------------------------------------------

        for name, profile in (
            (
                "business_profile",
                inputs.business_profile,
            ),
            (
                "investor_profile",
                inputs.investor_profile,
            ),
        ):

            try:

                profile_is_future = (
                    profile.generated_at
                    > prediction_time
                )

            except TypeError as exc:

                raise RelationshipPredictionError(
                    f"{name} and prediction timestamps must "
                    "use compatible datetime timezone "
                    "representations."
                ) from exc

            if profile_is_future:
                raise RelationshipPredictionError(
                    f"{name} was generated after "
                    "predicted_at."
                )

        # ----------------------------------------------------
        # RELATIONSHIP SNAPSHOT TEMPORAL INTEGRITY
        # ----------------------------------------------------

        relationship_snapshot = (
            inputs.relationship_feature_snapshot
        )

        if relationship_snapshot is not None:

            try:

                relationship_snapshot_is_future = (
                    relationship_snapshot
                    .snapshot_timestamp
                    > prediction_time
                )

            except TypeError as exc:

                raise RelationshipPredictionError(
                    "Relationship snapshot and prediction "
                    "timestamps must use compatible datetime "
                    "timezone representations."
                ) from exc

            if relationship_snapshot_is_future:
                raise RelationshipPredictionError(
                    "Relationship predictive feature snapshot "
                    "cannot occur after predicted_at."
                )

        # ----------------------------------------------------
        # P AND P*
        # ----------------------------------------------------

        probability = float(
            model_output.probability
        )

        score_100 = (
            100.0
            * probability
        )

        result_metadata = dict(
            metadata or {}
        )

        result_metadata.update(
            {
                "relationship_id": (
                    inputs.relationship_id
                ),
                "business_account_id": (
                    inputs.business_profile
                    .account_id
                ),
                "investor_account_id": (
                    inputs.investor_profile
                    .account_id
                ),
                "business_representation_id": (
                    inputs.business_profile
                    .representation_id
                ),
                "investor_representation_id": (
                    inputs.investor_profile
                    .representation_id
                ),
                "business_representation_schema_version": (
                    inputs.business_profile
                    .representation_schema_version
                ),
                "investor_representation_schema_version": (
                    inputs.investor_profile
                    .representation_schema_version
                ),
                "relationship_feature_snapshot_id": (
                    relationship_snapshot
                    .feature_snapshot_id
                    if relationship_snapshot
                    is not None
                    else None
                ),
                "relationship_feature_schema_version": (
                    relationship_snapshot
                    .policy
                    .feature_schema_version
                    if relationship_snapshot
                    is not None
                    else None
                ),
                "model_id": (
                    registered_model.model_id
                ),
                "model_version": (
                    registered_model.model_version
                ),
                "model_family": (
                    registered_model.model_family
                ),
                "registry_version": (
                    registry.registry_version
                ),
                "input_schema_version": (
                    inputs.input_schema_version
                ),
                "output_schema_version": (
                    registered_model
                    .output_schema_version
                ),
                "calibration_version": (
                    registered_model
                    .calibration_version
                ),
                "predicted_at": (
                    prediction_time
                ),
            }
        )

        # ----------------------------------------------------
        # STANDARDIZED P
        # ----------------------------------------------------

        standardized_probability = (
            available_value(
                variable=(
                    StandardVariable
                    .PREDICTION_PROBABILITY
                ),
                value=probability,
                producer=(
                    RELATIONSHIP_PREDICTION_PRODUCER
                ),
                method_version=(
                    self.method_version
                ),
                policy_version=(
                    registry.registry_version
                ),
                metadata=result_metadata,
            )
        )

        # ----------------------------------------------------
        # STANDARDIZED P*
        # ----------------------------------------------------

        standardized_score_100 = (
            available_value(
                variable=(
                    StandardVariable
                    .PREDICTION_SCORE_100
                ),
                value=score_100,
                producer=(
                    RELATIONSHIP_PREDICTION_PRODUCER
                ),
                method_version=(
                    self.method_version
                ),
                policy_version=(
                    registry.registry_version
                ),
                metadata=result_metadata,
            )
        )

        # ----------------------------------------------------
        # RESULT RECORD
        # ----------------------------------------------------

        combined_metadata = dict(
            model_output.metadata
        )

        combined_metadata.update(
            metadata or {}
        )

        return RelationshipPredictionRecord(
            prediction_id=prediction_id,
            relationship_id=(
                inputs.relationship_id
            ),
            business_account_id=(
                inputs.business_profile
                .account_id
            ),
            investor_account_id=(
                inputs.investor_profile
                .account_id
            ),
            goal_id=(
                inputs.goal_id
            ),
            prediction_probability=(
                standardized_probability
            ),
            prediction_score_100=(
                standardized_score_100
            ),
            model_id=(
                registered_model.model_id
            ),
            model_version=(
                registered_model.model_version
            ),
            registry_version=(
                registry.registry_version
            ),
            input_schema_version=(
                inputs.input_schema_version
            ),
            output_schema_version=(
                registered_model
                .output_schema_version
            ),
            calibration_version=(
                registered_model
                .calibration_version
            ),
            predicted_at=(
                prediction_time
            ),
            business_representation_id=(
                inputs.business_profile
                .representation_id
            ),
            investor_representation_id=(
                inputs.investor_profile
                .representation_id
            ),
            relationship_feature_snapshot_id=(
                relationship_snapshot
                .feature_snapshot_id
                if relationship_snapshot
                is not None
                else None
            ),
            metadata=combined_metadata,
        )


# ============================================================
# DEFAULT BUILDER
# ============================================================

DEFAULT_RELATIONSHIP_PREDICTION_BUILDER = (
    RelationshipPredictionBuilder()
)