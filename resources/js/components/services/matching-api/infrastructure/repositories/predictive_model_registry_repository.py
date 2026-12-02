"""
Raymoch Matching Engine
=======================

Module:
    infrastructure.repositories.predictive_model_registry_repository

Purpose:
    Read persisted predictive-model registry definitions from MySQL
    and reconstruct the canonical Matching Engine registry contracts.

Architectural rule:

    Persistence owns stored registry/model records.
    Matching inference owns model-selection semantics.

This repository does not:
    - register models;
    - approve models;
    - execute models;
    - calculate predictions;
    - select a registry version implicitly.
"""

from __future__ import annotations

import json

from collections.abc import Callable
from typing import Any

from infrastructure.db.connection import get_connection

from matching_engine.inference.predictive.model_registry import (
    PredictiveModelKind,
    PredictiveModelRegistry,
    PredictiveModelStatus,
    RegisteredPredictiveModel,
)



# ============================================================
# EXCEPTIONS
# ============================================================

class PredictiveModelRegistryRepositoryError(
    RuntimeError
):
    """
    Base persistence-boundary error for predictive registries.
    """


# ============================================================
# REPOSITORY
# ============================================================

class PredictiveModelRegistryRepository:
    """
    Read-only repository for persisted predictive-model registries.

    Registry selection is explicit by registry_version.

    This repository deliberately does not decide which registry
    version is the current production registry.
    """

    def __init__(
        self,
        connection_factory: Callable = get_connection,
    ) -> None:

        self._connection_factory = connection_factory

    # ========================================================
    # METADATA DECODING
    # ========================================================

    @staticmethod
    def _decode_metadata(
        value: Any,
    ) -> dict[str, Any]:
        """
        Normalize MySQL JSON output into a plain dict.
        """

        if value is None:
            return {}

        if isinstance(value, dict):
            return dict(value)

        if isinstance(value, str):

            try:
                decoded = json.loads(value)

            except json.JSONDecodeError as exc:
                raise PredictiveModelRegistryRepositoryError(
                    "Persisted predictive registry metadata "
                    "contains invalid JSON."
                ) from exc

            if not isinstance(decoded, dict):
                raise PredictiveModelRegistryRepositoryError(
                    "Persisted predictive registry metadata "
                    "must decode to a JSON object."
                )

            return decoded

        raise PredictiveModelRegistryRepositoryError(
            "Persisted predictive registry metadata has "
            f"unsupported type {type(value).__name__}."
        )

    # ========================================================
    # LIST REGISTRY VERSIONS
    # ========================================================

    def list_registry_versions(
        self,
    ) -> tuple[str, ...]:
        """
        Return persisted registry versions in creation order.

        An empty tuple means no production registry header
        has been persisted.
        """

        connection = self._connection_factory()
        cursor = connection.cursor()

        try:

            cursor.execute(
                """
                SELECT
                    registry_version
                FROM predictive_model_registries
                ORDER BY
                    created_at ASC,
                    id ASC
                """
            )

            rows = cursor.fetchall()

            return tuple(
                str(row["registry_version"])
                for row in rows
            )

        finally:

            cursor.close()
            connection.close()
    # ========================================================
    # GET REGISTRY BY VERSION
    # ========================================================

    # ========================================================
    # GET REGISTRY BY VERSION
    # ========================================================

    def get_by_version(
        self,
        registry_version: str,
    ) -> PredictiveModelRegistry | None:
        """
        Reconstruct one exact persisted registry version.

        Returns None when that registry header does not exist.

        A registry header with zero model rows is still a valid,
        resolved PredictiveModelRegistry(models=()).
        """

        if (
            not isinstance(registry_version, str)
            or not registry_version.strip()
        ):
            raise PredictiveModelRegistryRepositoryError(
                "registry_version must be a non-empty string."
            )

        connection = self._connection_factory()
        cursor = connection.cursor()

        try:

            # ------------------------------------------------
            # REGISTRY HEADER
            # ------------------------------------------------

            cursor.execute(
                """
                SELECT
                    id,
                    registry_version,
                    metadata
                FROM predictive_model_registries
                WHERE registry_version = %s
                LIMIT 1
                """,
                (
                    registry_version,
                ),
            )

            registry_row = cursor.fetchone()

            if registry_row is None:
                return None

            registry_id = int(
                registry_row["id"]
            )

            resolved_registry_version = str(
                registry_row["registry_version"]
            )

            registry_metadata = (
                self._decode_metadata(
                    registry_row["metadata"]
                )
            )

            # ------------------------------------------------
            # MODEL ENTRIES
            # ------------------------------------------------

            cursor.execute(
                """
                SELECT
                    model_id,
                    model_version,
                    model_kind,
                    goal_id,
                    model_family,
                    feature_schema_version,
                    output_schema_version,
                    status,
                    registered_at,
                    approved_at,
                    calibration_version,
                    metadata
                FROM predictive_model_registry_entries
                WHERE registry_id = %s
                ORDER BY id ASC
                """,
                (
                    registry_id,
                ),
            )

            rows = cursor.fetchall()

            models: list[
                RegisteredPredictiveModel
            ] = []

            for row in rows:

                try:

                    model = RegisteredPredictiveModel(
                        model_id=str(
                            row["model_id"]
                        ),
                        model_version=str(
                            row["model_version"]
                        ),
                        model_kind=(
                            PredictiveModelKind(
                                row["model_kind"]
                            )
                        ),
                        goal_id=str(
                            row["goal_id"]
                        ),
                        model_family=str(
                            row["model_family"]
                        ),
                        feature_schema_version=str(
                            row["feature_schema_version"]
                        ),
                        output_schema_version=str(
                            row["output_schema_version"]
                        ),
                        status=(
                            PredictiveModelStatus(
                                row["status"]
                            )
                        ),
                        registered_at=(
                            row["registered_at"]
                        ),
                        approved_at=(
                            row["approved_at"]
                        ),
                        calibration_version=(
                            row["calibration_version"]
                        ),
                        metadata=(
                            self._decode_metadata(
                                row["metadata"]
                            )
                        ),
                    )

                except Exception as exc:

                    raise (
                        PredictiveModelRegistryRepositoryError(
                            "Failed to reconstruct persisted "
                            "predictive model "
                            f"{row.get('model_id')} "
                            f"{row.get('model_version')}."
                        )
                    ) from exc

                models.append(
                    model
                )

            # ------------------------------------------------
            # CANONICAL REGISTRY
            # ------------------------------------------------

            try:

                return PredictiveModelRegistry(
                    registry_version=(
                        resolved_registry_version
                    ),
                    models=tuple(
                        models
                    ),
                    metadata=(
                        registry_metadata
                    ),
                )

            except Exception as exc:

                raise (
                    PredictiveModelRegistryRepositoryError(
                        "Failed to reconstruct predictive "
                        f"registry {registry_version!r}."
                    )
                ) from exc

        finally:

            cursor.close()
            connection.close()

# ============================================================
# DEFAULT REPOSITORY
# ============================================================

DEFAULT_PREDICTIVE_MODEL_REGISTRY_REPOSITORY = (
    PredictiveModelRegistryRepository()
)