"""
Raymoch Investment Matching Engine
===================================

Module:
    matching_engine.inference.predictive.feature_snapshot

Purpose:
    Defines the approved, versioned Predictive Feature Snapshot
    consumed by predictive-profile and relationship-prediction
    processes.

Architecture:

    Approved Predictive Sources
                |
                v
       Feature Authorization
                |
                v
      Temporal Integrity Check
                |
                v
    PredictiveFeatureSnapshot
            X^(v)


Core Rules:

    Feature Availability != Feature Authorization

    and

        t_feature <= t_snapshot <= t_prediction

A valid Predictive Feature Snapshot:

    - contains only explicitly authorized features;
    - contains every required feature;
    - contains no duplicate feature identifiers;
    - preserves source/version provenance;
    - preserves the feature-schema version;
    - contains no future information relative to the snapshot.

Important:
    This module does NOT:
        - determine Hard Eligibility;
        - calculate Compatibility;
        - calculate Historical Evidence;
        - calculate Evidence Maturity;
        - calculate Adaptive Evidence;
        - construct Z_B or Z_I;
        - execute an ML model;
        - produce prediction_probability;
        - produce prediction_score_100.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Mapping


# ============================================================
# EXCEPTIONS
# ============================================================

class PredictiveFeatureSnapshotError(ValueError):
    """
    Raised when a predictive feature or feature snapshot
    violates the approved snapshot contract.
    """


# ============================================================
# SNAPSHOT SCOPE
# ============================================================

class PredictiveFeatureScope(str, Enum):
    """
    Logical scope of a Predictive Feature Snapshot.

    BUSINESS:
        Feature snapshot used to construct Business predictive
        information.

    INVESTOR:
        Feature snapshot used to construct Investor predictive
        information.

    RELATIONSHIP:
        Additional relationship-level predictive information
        X_R,G used by a relationship predictor.
    """

    BUSINESS = "BUSINESS"
    INVESTOR = "INVESTOR"
    RELATIONSHIP = "RELATIONSHIP"


# ============================================================
# PREDICTIVE FEATURE
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class PredictiveFeature:
    """
    One resolved model-ready predictive feature.

    feature_id:
        Canonical feature identifier.

    value:
        Resolved model input value.

        None is not permitted in a valid snapshot. If a required
        feature cannot be resolved, a valid snapshot cannot be
        constructed.

    feature_timestamp:
        Time associated with the information represented by this
        feature.

    source_system:
        Source-owning system or feature service.

    source_version:
        Version of the source calculation/schema used to produce
        this feature.

    metadata:
        Optional feature-level provenance.
    """

    feature_id: str

    value: Any

    feature_timestamp: datetime

    source_system: str

    source_version: str

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:

        for name, value in (
            (
                "feature_id",
                self.feature_id,
            ),
            (
                "source_system",
                self.source_system,
            ),
            (
                "source_version",
                self.source_version,
            ),
        ):

            if (
                not isinstance(value, str)
                or not value.strip()
            ):
                raise PredictiveFeatureSnapshotError(
                    f"{name} must be a non-empty string."
                )

        if self.value is None:
            raise PredictiveFeatureSnapshotError(
                "A feature contained in a valid predictive "
                "snapshot cannot have value=None."
            )

        if not isinstance(
            self.feature_timestamp,
            datetime,
        ):
            raise PredictiveFeatureSnapshotError(
                "feature_timestamp must be a datetime."
            )


# ============================================================
# FEATURE AUTHORIZATION POLICY
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class PredictiveFeaturePolicy:
    """
    Explicit versioned feature-authorization policy.

    authorized_feature_ids:
        Complete set of feature identifiers that the applicable
        predictive schema permits.

    required_feature_ids:
        Features that must be present for a valid snapshot.

    feature_schema_version:
        Version of the predictive feature schema.

    policy_version:
        Version of the feature-authorization policy.

    Authorization belongs here rather than being inferred from
    whatever source information happens to exist.
    """

    authorized_feature_ids: tuple[
        str,
        ...
    ]

    required_feature_ids: tuple[
        str,
        ...
    ]

    feature_schema_version: str

    policy_version: str

    def __post_init__(self) -> None:

        if not self.authorized_feature_ids:
            raise PredictiveFeatureSnapshotError(
                "authorized_feature_ids must contain "
                "at least one feature."
            )

        self._validate_feature_ids(
            name="authorized_feature_ids",
            values=self.authorized_feature_ids,
        )

        self._validate_feature_ids(
            name="required_feature_ids",
            values=self.required_feature_ids,
        )

        if (
            len(set(self.authorized_feature_ids))
            != len(self.authorized_feature_ids)
        ):
            raise PredictiveFeatureSnapshotError(
                "authorized_feature_ids must not contain "
                "duplicates."
            )

        if (
            len(set(self.required_feature_ids))
            != len(self.required_feature_ids)
        ):
            raise PredictiveFeatureSnapshotError(
                "required_feature_ids must not contain "
                "duplicates."
            )

        unauthorized_required = (
            set(self.required_feature_ids)
            - set(self.authorized_feature_ids)
        )

        if unauthorized_required:
            raise PredictiveFeatureSnapshotError(
                "Every required predictive feature must also "
                "be explicitly authorized."
            )

        for name, value in (
            (
                "feature_schema_version",
                self.feature_schema_version,
            ),
            (
                "policy_version",
                self.policy_version,
            ),
        ):

            if (
                not isinstance(value, str)
                or not value.strip()
            ):
                raise PredictiveFeatureSnapshotError(
                    f"{name} must be a non-empty string."
                )

    @staticmethod
    def _validate_feature_ids(
        *,
        name: str,
        values: tuple[str, ...],
    ) -> None:

        if not isinstance(
            values,
            tuple,
        ):
            raise PredictiveFeatureSnapshotError(
                f"{name} must be a tuple."
            )

        for feature_id in values:

            if (
                not isinstance(feature_id, str)
                or not feature_id.strip()
            ):
                raise PredictiveFeatureSnapshotError(
                    f"{name} must contain only "
                    "non-empty strings."
                )

    @property
    def authorized_feature_set(
        self,
    ) -> frozenset[str]:

        return frozenset(
            self.authorized_feature_ids
        )

    @property
    def required_feature_set(
        self,
    ) -> frozenset[str]:

        return frozenset(
            self.required_feature_ids
        )


# ============================================================
# PREDICTIVE FEATURE SNAPSHOT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class PredictiveFeatureSnapshot:
    """
    Immutable approved Predictive Feature Snapshot X^(v).

    feature_snapshot_id:
        Unique snapshot identifier.

    feature_snapshot_version:
        Version of this stored snapshot representation.

    scope:
        BUSINESS, INVESTOR, or RELATIONSHIP.

    subject_id:
        Business ID, Investor ID, or relationship ID whose
        predictive information is represented.

    goal_id:
        Matching goal for which the snapshot is authorized.

    features:
        Resolved authorized predictive features.

    snapshot_timestamp:
        Point in time at which this predictive information state
        was captured.

    policy:
        Versioned predictive feature authorization/schema policy.
    """

    feature_snapshot_id: str

    feature_snapshot_version: str

    scope: PredictiveFeatureScope

    subject_id: str

    goal_id: str

    features: tuple[
        PredictiveFeature,
        ...
    ]

    snapshot_timestamp: datetime

    policy: PredictiveFeaturePolicy

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:

        # ----------------------------------------------------
        # REQUIRED IDENTIFIERS
        # ----------------------------------------------------

        for name, value in (
            (
                "feature_snapshot_id",
                self.feature_snapshot_id,
            ),
            (
                "feature_snapshot_version",
                self.feature_snapshot_version,
            ),
            (
                "subject_id",
                self.subject_id,
            ),
            (
                "goal_id",
                self.goal_id,
            ),
        ):

            if (
                not isinstance(value, str)
                or not value.strip()
            ):
                raise PredictiveFeatureSnapshotError(
                    f"{name} must be a non-empty string."
                )

        # ----------------------------------------------------
        # SCOPE
        # ----------------------------------------------------

        if not isinstance(
            self.scope,
            PredictiveFeatureScope,
        ):
            raise PredictiveFeatureSnapshotError(
                "scope must be a PredictiveFeatureScope."
            )

        # ----------------------------------------------------
        # POLICY
        # ----------------------------------------------------

        if not isinstance(
            self.policy,
            PredictiveFeaturePolicy,
        ):
            raise PredictiveFeatureSnapshotError(
                "policy must be a PredictiveFeaturePolicy."
            )

        # ----------------------------------------------------
        # SNAPSHOT TIMESTAMP
        # ----------------------------------------------------

        if not isinstance(
            self.snapshot_timestamp,
            datetime,
        ):
            raise PredictiveFeatureSnapshotError(
                "snapshot_timestamp must be a datetime."
            )

        # ----------------------------------------------------
        # FEATURE COLLECTION
        # ----------------------------------------------------

        if not isinstance(
            self.features,
            tuple,
        ):
            raise PredictiveFeatureSnapshotError(
                "features must be a tuple."
            )

        for feature in self.features:

            if not isinstance(
                feature,
                PredictiveFeature,
            ):
                raise PredictiveFeatureSnapshotError(
                    "features must contain only "
                    "PredictiveFeature objects."
                )

        feature_ids = tuple(
            feature.feature_id
            for feature in self.features
        )

        if (
            len(set(feature_ids))
            != len(feature_ids)
        ):
            raise PredictiveFeatureSnapshotError(
                "Predictive snapshot contains duplicate "
                "feature identifiers."
            )

        feature_id_set = set(
            feature_ids
        )

        # ----------------------------------------------------
        # AUTHORIZATION
        #
        # Feature Availability != Feature Authorization
        # ----------------------------------------------------

        unauthorized_features = (
            feature_id_set
            - self.policy.authorized_feature_set
        )

        if unauthorized_features:
            raise PredictiveFeatureSnapshotError(
                "Predictive snapshot contains one or more "
                "features not authorized by the applicable "
                "feature policy."
            )

        # ----------------------------------------------------
        # REQUIRED FEATURES
        # ----------------------------------------------------

        missing_required_features = (
            self.policy.required_feature_set
            - feature_id_set
        )

        if missing_required_features:
            raise PredictiveFeatureSnapshotError(
                "Predictive snapshot is missing one or more "
                "required features."
            )

        # ----------------------------------------------------
        # TEMPORAL INTEGRITY
        #
        # t_feature <= t_snapshot
        #
        # relationship_prediction.py will later enforce:
        #
        # t_snapshot <= t_prediction
        # ----------------------------------------------------

        for feature in self.features:

            try:

                feature_is_future = (
                    feature.feature_timestamp
                    > self.snapshot_timestamp
                )

            except TypeError as exc:

                raise PredictiveFeatureSnapshotError(
                    "Feature timestamps and snapshot timestamp "
                    "must use compatible datetime timezone "
                    "representations."
                ) from exc

            if feature_is_future:
                raise PredictiveFeatureSnapshotError(
                    "Predictive feature contains information "
                    "from after snapshot_timestamp."
                )

    # ========================================================
    # DETERMINISTIC FEATURE ACCESS
    # ========================================================

    @property
    def feature_map(
        self,
    ) -> Mapping[str, PredictiveFeature]:
        """
        Feature lookup by canonical feature identifier.
        """

        return {
            feature.feature_id: feature
            for feature in self.features
        }

    @property
    def ordered_feature_ids(
        self,
    ) -> tuple[str, ...]:
        """
        Return present features in the canonical schema order.

        The caller's input tuple ordering does not control model
        feature ordering.
        """

        present = set(
            self.feature_map
        )

        return tuple(
            feature_id
            for feature_id
            in self.policy.authorized_feature_ids
            if feature_id in present
        )

    @property
    def ordered_feature_values(
        self,
    ) -> tuple[Any, ...]:
        """
        Return feature values in canonical schema order.
        """

        lookup = self.feature_map

        return tuple(
            lookup[feature_id].value
            for feature_id
            in self.ordered_feature_ids
        )