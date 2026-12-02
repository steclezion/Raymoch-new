"""
Raymoch Matching Engine
=======================

Module:
    matching_engine.integration.predictive_registry_runtime

Purpose:
    Resolve the production Predictive Model Registry boundary
    without confusing an unconfigured registry with an empty
    approved-model result.

Architectural rule:

    registry unavailable / not connected
        !=
    registry resolved with zero approved models

This module does not:
    - execute predictive models;
    - create model registrations;
    - calculate prediction probabilities;
    - calculate Adaptive Evidence.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from matching_engine.inference.predictive.model_registry import (
    PredictiveModelKind,
    PredictiveModelRegistry,
    RegisteredPredictiveModel,
)

from infrastructure.repositories.predictive_model_registry_repository import (
    PredictiveModelRegistryRepository,
    DEFAULT_PREDICTIVE_MODEL_REGISTRY_REPOSITORY,
)
import os
# ============================================================
# RESOLUTION STATE
# ============================================================

class PredictiveRegistryResolutionState(
    str,
    Enum,
):
    """
    State of the production predictive-registry boundary.
    """

    UNRESOLVED = "UNRESOLVED"

    RESOLVED = "RESOLVED"


# ============================================================
# RESULT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class PredictiveRegistryResolution:
    """
    Result of resolving approved predictive models for one goal.

    registry:
        Production registry when successfully resolved.

    approved_models:
        Approved models matching the requested model kind and goal.

        Meaning:
            None
                Registry itself has not been resolved.

            ()
                Registry resolved successfully, but no approved
                model exists for the requested goal.

            non-empty tuple
                One or more approved models exist.
    """

    state: PredictiveRegistryResolutionState

    goal_id: str

    model_kind: PredictiveModelKind

    registry: PredictiveModelRegistry | None

    approved_models: (
        tuple[RegisteredPredictiveModel, ...]
        | None
    )

    @property
    def registry_resolved(self) -> bool:
        return (
            self.state
            is PredictiveRegistryResolutionState.RESOLVED
        )

    @property
    def has_approved_models(self) -> bool:
        return bool(
            self.approved_models
        )


# ============================================================
# RUNTIME
# ============================================================

class PredictiveRegistryRuntime:
    """
    Production predictive-registry resolver.

    The registry may be:

        1. injected directly; or
        2. loaded explicitly from persistence by registry_version.

    No registry is fabricated and no registry version is selected
    implicitly.
    """

    def __init__(
        self,
        *,
        registry: PredictiveModelRegistry | None = None,
        registry_repository: (
            PredictiveModelRegistryRepository | None
        ) = None,
        registry_version: str | None = None,
    ) -> None:

        self._registry = registry

        self._registry_repository = (
            registry_repository
            if registry_repository is not None
            else DEFAULT_PREDICTIVE_MODEL_REGISTRY_REPOSITORY
        )

        self._registry_version = registry_version

    # ========================================================
    # RESOLVE APPROVED MODELS
    # ========================================================

    def resolve_approved_models(
        self,
        *,
        goal_id: str,
        model_kind: PredictiveModelKind,
    ) -> PredictiveRegistryResolution:
        """
        Resolve approved predictive models for one goal and model kind.

        Resolution semantics:

            no injected registry
            + no explicit registry_version
                -> UNRESOLVED

            explicit registry_version
            + registry not found
                -> UNRESOLVED

            registry resolved
            + zero approved matching models
                -> RESOLVED with approved_models=()

            registry resolved
            + approved matching model(s)
                -> RESOLVED with approved_models=(...)
        """

        if (
            not isinstance(goal_id, str)
            or not goal_id.strip()
        ):
            raise ValueError(
                "goal_id must be a non-empty string."
            )

        if not isinstance(
            model_kind,
            PredictiveModelKind,
        ):
            raise ValueError(
                "model_kind must be a PredictiveModelKind."
            )

        # ----------------------------------------------------
        # RESOLVE REGISTRY SOURCE
        # ----------------------------------------------------

        registry = self._registry

        if (
            registry is None
            and self._registry_version is not None
        ):
            registry = (
                self._registry_repository.get_by_version(
                    self._registry_version
                )
            )

        # ----------------------------------------------------
        # REGISTRY UNRESOLVED
        # ----------------------------------------------------

        if registry is None:

            return PredictiveRegistryResolution(
                state=(
                    PredictiveRegistryResolutionState
                    .UNRESOLVED
                ),
                goal_id=goal_id,
                model_kind=model_kind,
                registry=None,
                approved_models=None,
            )

        # ----------------------------------------------------
        # REGISTRY RESOLVED
        # ----------------------------------------------------

        approved_models = registry.approved_models(
            model_kind=model_kind,
            goal_id=goal_id,
        )

        return PredictiveRegistryResolution(
            state=(
                PredictiveRegistryResolutionState
                .RESOLVED
            ),
            goal_id=goal_id,
            model_kind=model_kind,
            registry=registry,
            approved_models=approved_models,
        )

# ============================================================
# CONFIGURED REGISTRY VERSION
# ============================================================

def _configured_registry_version() -> str | None:
    """
    Return the explicitly configured production predictive
    registry version.

    Missing or blank configuration preserves the unresolved
    registry state.
    """

    value = os.getenv(
        "PREDICTIVE_REGISTRY_VERSION"
    )

    if value is None:
        return None

    value = value.strip()

    return value or None

# ============================================================
# DEFAULT RUNTIME
# ============================================================

DEFAULT_PREDICTIVE_REGISTRY_RUNTIME = (
    PredictiveRegistryRuntime(
        registry_version=(
            _configured_registry_version()
        ),
    )
)