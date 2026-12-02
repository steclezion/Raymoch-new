"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.inference.predictive.model_registry

Purpose:
    Defines the versioned registry contract for predictive
    models used by the Raymoch inference architecture.

Architecture:

    Candidate / Trained Model
              |
              v
       Model Registration
              |
              v
       PredictiveModelRegistry
              |
              v
      Exact Model + Version
              |
              v
        Approval Validation
              |
        +-----+-----+
        |           |
        v           v
    permitted    blocked
    for runtime  from runtime


Core Principles:

    Model Identity != Model Approval

    Model Family != Model Version

    Candidate Model != Production Model

    A predictive process must be traceable to an exact
    registered model version.

Important:
    This module does NOT:
        - train models;
        - select the empirically best model;
        - execute models;
        - load model binaries;
        - calculate profile representations;
        - calculate relationship probability;
        - calculate calibration;
        - calculate Adaptive Evidence.

The registry records governance and provenance only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Mapping


# ============================================================
# EXCEPTIONS
# ============================================================

class PredictiveModelRegistryError(ValueError):
    """
    Raised when predictive model registration or lookup
    violates the registry contract.
    """


# ============================================================
# MODEL KIND
# ============================================================

class PredictiveModelKind(str, Enum):
    """
    Logical predictive model role.

    BUSINESS_PROFILE:
        Produces reusable Business predictive representation Z_B.

    INVESTOR_PROFILE:
        Produces reusable Investor predictive representation Z_I.

    RELATIONSHIP:
        Produces relationship prediction probability P_R,G.
    """

    BUSINESS_PROFILE = "BUSINESS_PROFILE"

    INVESTOR_PROFILE = "INVESTOR_PROFILE"

    RELATIONSHIP = "RELATIONSHIP"


# ============================================================
# MODEL STATUS
# ============================================================

class PredictiveModelStatus(str, Enum):
    """
    Registry lifecycle status.

    CANDIDATE:
        Registered for evaluation but not authorized for
        production prediction.

    APPROVED:
        Explicitly approved for production use.

    RETIRED:
        Preserved for historical reproducibility but no longer
        approved for new production predictions.
    """

    CANDIDATE = "CANDIDATE"

    APPROVED = "APPROVED"

    RETIRED = "RETIRED"


# ============================================================
# REGISTERED MODEL
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class RegisteredPredictiveModel:
    """
    Immutable predictive model registry entry.

    model_id:
        Stable logical model identifier.

    model_version:
        Exact model version.

    model_kind:
        BUSINESS_PROFILE, INVESTOR_PROFILE, or RELATIONSHIP.

    goal_id:
        Matching goal for which this model is registered.

    model_family:
        Descriptive implementation family such as logistic
        regression, gradient-boosted tree, neural model, etc.

        The registry does not privilege or select any family.

    feature_schema_version:
        Exact approved input feature schema expected by the
        model.

    output_schema_version:
        Exact output representation/probability schema emitted
        by the model.

    status:
        Candidate, Approved, or Retired.

    registered_at:
        Time the model version entered the registry.

    approved_at:
        Time production approval occurred.

        Required when status == APPROVED.

    calibration_version:
        Optional calibration artifact/version associated with
        the model output.

    metadata:
        Additional model provenance such as training dataset
        identifiers, artifact hashes, experiment IDs, etc.
    """

    model_id: str

    model_version: str

    model_kind: PredictiveModelKind

    goal_id: str

    model_family: str

    feature_schema_version: str

    output_schema_version: str

    status: PredictiveModelStatus

    registered_at: datetime

    approved_at: datetime | None = None

    calibration_version: str | None = None

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:

        # ----------------------------------------------------
        # REQUIRED STRING VALUES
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
                "goal_id",
                self.goal_id,
            ),
            (
                "model_family",
                self.model_family,
            ),
            (
                "feature_schema_version",
                self.feature_schema_version,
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
                raise PredictiveModelRegistryError(
                    f"{name} must be a non-empty string."
                )

        # ----------------------------------------------------
        # MODEL KIND
        # ----------------------------------------------------

        if not isinstance(
            self.model_kind,
            PredictiveModelKind,
        ):
            raise PredictiveModelRegistryError(
                "model_kind must be a PredictiveModelKind."
            )

        # ----------------------------------------------------
        # STATUS
        # ----------------------------------------------------

        if not isinstance(
            self.status,
            PredictiveModelStatus,
        ):
            raise PredictiveModelRegistryError(
                "status must be a PredictiveModelStatus."
            )

        # ----------------------------------------------------
        # REGISTERED TIMESTAMP
        # ----------------------------------------------------

        if not isinstance(
            self.registered_at,
            datetime,
        ):
            raise PredictiveModelRegistryError(
                "registered_at must be a datetime."
            )

        # ----------------------------------------------------
        # APPROVAL TIMESTAMP
        # ----------------------------------------------------

        if (
            self.approved_at is not None
            and not isinstance(
                self.approved_at,
                datetime,
            )
        ):
            raise PredictiveModelRegistryError(
                "approved_at must be None or a datetime."
            )

        if (
            self.status
            is PredictiveModelStatus.APPROVED
            and self.approved_at is None
        ):
            raise PredictiveModelRegistryError(
                "APPROVED model must preserve approved_at."
            )

        if self.approved_at is not None:

            try:

                approval_predates_registration = (
                    self.approved_at
                    < self.registered_at
                )

            except TypeError as exc:

                raise PredictiveModelRegistryError(
                    "registered_at and approved_at must use "
                    "compatible datetime timezone "
                    "representations."
                ) from exc

            if approval_predates_registration:
                raise PredictiveModelRegistryError(
                    "approved_at cannot precede registered_at."
                )

        # ----------------------------------------------------
        # OPTIONAL CALIBRATION VERSION
        # ----------------------------------------------------

        if (
            self.calibration_version is not None
            and (
                not isinstance(
                    self.calibration_version,
                    str,
                )
                or not self.calibration_version.strip()
            )
        ):
            raise PredictiveModelRegistryError(
                "calibration_version must be None or "
                "a non-empty string."
            )

    # ========================================================
    # EXACT MODEL KEY
    # ========================================================

    @property
    def registry_key(
        self,
    ) -> tuple[str, str]:
        """
        Exact immutable model identity:

            (model_id, model_version)
        """

        return (
            self.model_id,
            self.model_version,
        )

    # ========================================================
    # APPROVAL
    # ========================================================

    @property
    def approved_for_runtime(
        self,
    ) -> bool:
        """
        Whether this exact model version is currently permitted
        for new production prediction.
        """

        return (
            self.status
            is PredictiveModelStatus.APPROVED
        )


# ============================================================
# MODEL REGISTRY
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class PredictiveModelRegistry:
    """
    Immutable versioned collection of registered predictive
    model versions.

    registry_version:
        Version of the registry snapshot.

    models:
        Registered model/version entries.

    Multiple versions of the same logical model_id are valid.

    The same exact:

        (model_id, model_version)

    may appear only once.
    """

    registry_version: str

    models: tuple[
        RegisteredPredictiveModel,
        ...
    ]

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:

        # ----------------------------------------------------
        # REGISTRY VERSION
        # ----------------------------------------------------

        if (
            not isinstance(
                self.registry_version,
                str,
            )
            or not self.registry_version.strip()
        ):
            raise PredictiveModelRegistryError(
                "registry_version must be "
                "a non-empty string."
            )

        # ----------------------------------------------------
        # COLLECTION CONTRACT
        # ----------------------------------------------------

        if not isinstance(
            self.models,
            tuple,
        ):
            raise PredictiveModelRegistryError(
                "models must be a tuple."
            )

        for model in self.models:

            if not isinstance(
                model,
                RegisteredPredictiveModel,
            ):
                raise PredictiveModelRegistryError(
                    "models must contain only "
                    "RegisteredPredictiveModel objects."
                )

        # ----------------------------------------------------
        # EXACT VERSION UNIQUENESS
        # ----------------------------------------------------

        model_keys = tuple(
            model.registry_key
            for model in self.models
        )

        if (
            len(set(model_keys))
            != len(model_keys)
        ):
            raise PredictiveModelRegistryError(
                "Registry cannot contain duplicate "
                "(model_id, model_version) entries."
            )

    # ========================================================
    # EXACT LOOKUP
    # ========================================================

    def get(
        self,
        *,
        model_id: str,
        model_version: str,
    ) -> RegisteredPredictiveModel:
        """
        Return one exact registered model version.

        No implicit latest-version selection occurs.
        """

        if (
            not isinstance(model_id, str)
            or not model_id.strip()
        ):
            raise PredictiveModelRegistryError(
                "model_id must be a non-empty string."
            )

        if (
            not isinstance(model_version, str)
            or not model_version.strip()
        ):
            raise PredictiveModelRegistryError(
                "model_version must be a non-empty string."
            )

        key = (
            model_id,
            model_version,
        )

        for model in self.models:

            if model.registry_key == key:
                return model

        raise PredictiveModelRegistryError(
            "Requested predictive model/version is not "
            "present in this registry."
        )

    # ========================================================
    # APPROVED LOOKUP
    # ========================================================

    def require_approved(
        self,
        *,
        model_id: str,
        model_version: str,
    ) -> RegisteredPredictiveModel:
        """
        Return the exact registered model only when its current
        registry status is APPROVED.

        Candidate and retired models remain traceable but cannot
        be used for new production prediction.
        """

        model = self.get(
            model_id=model_id,
            model_version=model_version,
        )

        if not model.approved_for_runtime:
            raise PredictiveModelRegistryError(
                "Requested predictive model/version is "
                "registered but is not APPROVED for runtime."
            )

        return model

    # ========================================================
    # APPROVED MODEL FILTER
    # ========================================================

    def approved_models(
        self,
        *,
        model_kind: PredictiveModelKind | None = None,
        goal_id: str | None = None,
    ) -> tuple[
        RegisteredPredictiveModel,
        ...
    ]:
        """
        Return approved models matching optional registry
        filters.

        This is discovery only.

        It does NOT choose a winner or automatically select a
        production model.
        """

        if (
            model_kind is not None
            and not isinstance(
                model_kind,
                PredictiveModelKind,
            )
        ):
            raise PredictiveModelRegistryError(
                "model_kind must be None or a "
                "PredictiveModelKind."
            )

        if (
            goal_id is not None
            and (
                not isinstance(goal_id, str)
                or not goal_id.strip()
            )
        ):
            raise PredictiveModelRegistryError(
                "goal_id must be None or "
                "a non-empty string."
            )

        result = []

        for model in self.models:

            if not model.approved_for_runtime:
                continue

            if (
                model_kind is not None
                and model.model_kind
                is not model_kind
            ):
                continue

            if (
                goal_id is not None
                and model.goal_id
                != goal_id
            ):
                continue

            result.append(
                model
            )

        return tuple(
            result
        )