"""
Raymoch Matching Engine
E1 Input Resolver

This module implements the E1 resolution boundary between the
StandardizedSourceBundle and the E2 MatchingInputSnapshot layer.

Architecture:

    StandardizedSourceBundle
            |
            v
      E1 Input Resolver
            |
            v
       Resolved Inputs
            |
            v
    E2 MatchingInputSnapshot


E1 Responsibilities
-------------------

E1 determines the matching-relative state of source/inference
variables for an already-selected matching job/configuration.

It distinguishes:

    AVAILABLE
    MISSING_APPLICABLE
    NOT_APPLICABLE
    UNAVAILABLE
    UNRESOLVED

Important semantic distinction:

    Source state != Matching-relative state

For example:

    - A variable may be absent from the source bundle.
    - Absence alone does NOT mean MISSING_APPLICABLE.
    - It becomes MISSING_APPLICABLE only when the active
      resolution plan says that variable is required.

Likewise:

    - A source system may possess a valid value.
    - The active matching job may declare that variable
      NOT_APPLICABLE.
    - E1 therefore excludes the value from the active matching
      calculation without destroying its source provenance.


Non-responsibilities
--------------------

This module does NOT:

    - calculate Compatibility;
    - calculate Trust;
    - calculate Historical Evidence;
    - calculate Evidence Maturity;
    - calculate Prediction;
    - calculate Adaptive Evidence;
    - calculate Match Score;
    - determine eligibility;
    - select a matching path;
    - select matching weights;
    - query databases;
    - infer missing values;
    - convert missing values to zero;
    - create E2 snapshots;
    - execute the Matching Engine.

E1 resolves input state only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping

from matching_engine.domain.enums import (
    InputState,
)
from matching_engine.domain.snapshot import (
    ResolvedInput,
    SourceReference,
)
from matching_engine.inference.contracts import (
    StandardizedValue,
    StandardValueState,
    StandardVariable,
)
from matching_engine.integration.source_bundle import (
    StandardizedSourceBundle,
)


# ============================================================
# Exceptions
# ============================================================


class E1ResolverError(ValueError):
    """
    Base exception for E1 input resolution.
    """


class E1ResolutionPlanError(E1ResolverError):
    """
    Raised when an E1 resolution plan is structurally invalid.
    """


class E1ResolutionConflictError(E1ResolverError):
    """
    Raised when source state and active matching requirements
    contain an irreconcilable applicability contradiction.
    """


class E1ResolutionConsistencyError(E1ResolverError):
    """
    Raised when a resolution plan and source bundle describe
    incompatible execution contexts.
    """


# ============================================================
# State mapping
# ============================================================


_SOURCE_STATE_MAP: dict[
    StandardValueState,
    InputState,
] = {
    StandardValueState.AVAILABLE:
        InputState.AVAILABLE,

    StandardValueState.NOT_APPLICABLE:
        InputState.NOT_APPLICABLE,

    StandardValueState.UNAVAILABLE:
        InputState.UNAVAILABLE,

    StandardValueState.UNRESOLVED:
        InputState.UNRESOLVED,
}


_BLOCKING_REQUIRED_STATES = frozenset(
    {
        InputState.MISSING_APPLICABLE,
        InputState.UNAVAILABLE,
        InputState.UNRESOLVED,
    }
)


# ============================================================
# E1 Resolution Plan
# ============================================================


@dataclass(
    frozen=True,
    slots=True,
)
class E1ResolutionPlan:
    """
    Explicit matching-relative input requirements.

    E1 does not invent path policy.

    The caller supplies a plan after the matching job/configuration
    has already been selected.

    required_variables:
        Variables required by the active matching model.

        If one is absent from StandardizedSourceBundle, E1 creates:

            MISSING_APPLICABLE

        If one is explicitly UNAVAILABLE or UNRESOLVED upstream,
        that state is preserved.

    not_applicable_variables:
        Variables that do not participate in the active matching
        job/configuration.

        E1 converts them to NOT_APPLICABLE even if a source system
        happens to possess a value.

        This is a matching-policy exclusion, not deletion of the
        underlying source value.

    goal_id:
        Optional guard ensuring that the plan is being applied to
        the intended matching goal.

        None means the caller is not requesting this guard.

    metadata:
        Plan-level traceability only.
    """

    plan_id: str
    plan_version: str

    required_variables: tuple[
        StandardVariable,
        ...,
    ] = ()

    not_applicable_variables: tuple[
        StandardVariable,
        ...,
    ] = ()

    goal_id: str | None = None

    metadata: Mapping[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        _require_nonempty_string(
            self.plan_id,
            "plan_id",
        )

        _require_nonempty_string(
            self.plan_version,
            "plan_version",
        )

        if self.goal_id is not None:
            _require_nonempty_string(
                self.goal_id,
                "goal_id",
            )

        _validate_variable_tuple(
            self.required_variables,
            field_name="required_variables",
        )

        _validate_variable_tuple(
            self.not_applicable_variables,
            field_name=(
                "not_applicable_variables"
            ),
        )

        required = set(
            self.required_variables
        )

        not_applicable = set(
            self.not_applicable_variables
        )

        overlap = (
            required
            & not_applicable
        )

        if overlap:
            names = ", ".join(
                sorted(
                    variable.value
                    for variable in overlap
                )
            )

            raise E1ResolutionPlanError(
                "A variable cannot be both required and "
                "not applicable. "
                f"Conflicting variables: {names}."
            )

        object.__setattr__(
            self,
            "metadata",
            MappingProxyType(
                dict(
                    self.metadata
                )
            ),
        )


# ============================================================
# E1 Resolution Result
# ============================================================


@dataclass(
    frozen=True,
    slots=True,
)
class E1ResolutionResult:
    """
    Immutable result of one E1 resolution operation.

    resolved_inputs:
        Matching-relative input state keyed by canonical
        StandardVariable.value.

    blocking_variables:
        Required variables whose resolved states prevent clean
        downstream use:

            MISSING_APPLICABLE
            UNAVAILABLE
            UNRESOLVED

    E1 does not decide what the application should do with a
    blocker. It only identifies the state faithfully.
    """

    plan_id: str
    plan_version: str

    bundle_id: str
    bundle_version: str

    request_id: str
    relationship_id: str
    goal_id: str

    resolved_inputs: Mapping[
        str,
        ResolvedInput,
    ]

    blocking_variables: tuple[
        StandardVariable,
        ...,
    ]

    metadata: Mapping[
        str,
        Any,
    ] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "resolved_inputs",
            MappingProxyType(
                dict(
                    self.resolved_inputs
                )
            ),
        )

        object.__setattr__(
            self,
            "metadata",
            MappingProxyType(
                dict(
                    self.metadata
                )
            ),
        )

    @property
    def ready_for_e2(self) -> bool:
        """
        True when no required variable is in a blocking state.

        This is input-resolution readiness only.

        It is NOT:

            - eligibility;
            - Match success;
            - Match quality;
            - confidence;
            - privilege authorization.
        """

        return not self.blocking_variables

    @property
    def missing_required_variables(
        self,
    ) -> tuple[
        StandardVariable,
        ...,
    ]:
        """
        Required variables resolved as MISSING_APPLICABLE.
        """

        return self._required_variables_with_state(
            InputState.MISSING_APPLICABLE
        )

    @property
    def unavailable_required_variables(
        self,
    ) -> tuple[
        StandardVariable,
        ...,
    ]:
        """
        Required variables explicitly UNAVAILABLE upstream.
        """

        return self._required_variables_with_state(
            InputState.UNAVAILABLE
        )

    @property
    def unresolved_required_variables(
        self,
    ) -> tuple[
        StandardVariable,
        ...,
    ]:
        """
        Required variables explicitly UNRESOLVED upstream.
        """

        return self._required_variables_with_state(
            InputState.UNRESOLVED
        )

    def get(
        self,
        variable: StandardVariable,
    ) -> ResolvedInput | None:
        """
        Deterministically retrieve one resolved input.
        """

        if not isinstance(
            variable,
            StandardVariable,
        ):
            raise TypeError(
                "variable must be a StandardVariable."
            )

        return self.resolved_inputs.get(
            variable.value
        )

    def _required_variables_with_state(
        self,
        state: InputState,
    ) -> tuple[
        StandardVariable,
        ...,
    ]:
        """
        Filter blocking variables by resolved state.
        """

        output: list[
            StandardVariable
        ] = []

        for variable in (
            self.blocking_variables
        ):
            resolved = (
                self.resolved_inputs.get(
                    variable.value
                )
            )

            if (
                resolved is not None
                and resolved.state is state
            ):
                output.append(
                    variable
                )

        return tuple(
            output
        )


# ============================================================
# Validation helpers
# ============================================================


def _require_nonempty_string(
    value: Any,
    field_name: str,
) -> None:
    """
    Validate a required identifier/string.
    """

    if (
        not isinstance(
            value,
            str,
        )
        or not value.strip()
    ):
        raise E1ResolutionPlanError(
            f"{field_name} must be a non-empty string."
        )


def _validate_variable_tuple(
    values: tuple[
        StandardVariable,
        ...,
    ],
    *,
    field_name: str,
) -> None:
    """
    Validate one immutable StandardVariable collection.
    """

    if not isinstance(
        values,
        tuple,
    ):
        raise E1ResolutionPlanError(
            f"{field_name} must be a tuple."
        )

    seen: set[
        StandardVariable
    ] = set()

    for variable in values:
        if not isinstance(
            variable,
            StandardVariable,
        ):
            raise E1ResolutionPlanError(
                f"{field_name} must contain only "
                "StandardVariable values."
            )

        if variable in seen:
            raise E1ResolutionPlanError(
                f"{field_name} contains duplicate variable "
                f"{variable.value!r}."
            )

        seen.add(
            variable
        )


# ============================================================
# Provenance conversion
# ============================================================


def _source_reference(
    standardized: StandardizedValue,
) -> SourceReference:
    """
    Convert standardized provenance into E2 source provenance.

    No provenance values are invented.
    """

    source_record_id = None

    if standardized.metadata:
        raw_record_id = (
            standardized.metadata.get(
                "source_record_id"
            )
        )

        if raw_record_id is not None:
            source_record_id = str(
                raw_record_id
            )

    return SourceReference(
        source_system=(
            standardized.producer
        ),
        source_field=(
            standardized.variable.value
        ),
        source_record_id=(
            source_record_id
        ),
        source_version=(
            standardized.source_version
        ),
        as_of=(
            standardized.calculated_at
        ),
    )


# ============================================================
# Direct source-state conversion
# ============================================================


def _resolve_supplied_value(
    standardized: StandardizedValue,
) -> ResolvedInput:
    """
    Preserve one supplied StandardizedValue in E1 form.

    AVAILABLE preserves its value, including numerical zero.

    Every non-AVAILABLE state carries value=None.
    """

    try:
        input_state = (
            _SOURCE_STATE_MAP[
                standardized.state
            ]
        )

    except KeyError as exc:
        raise E1ResolverError(
            "Unsupported StandardValueState "
            f"{standardized.state!r}."
        ) from exc

    resolved_value: Any | None

    if (
        standardized.state
        is StandardValueState.AVAILABLE
    ):
        resolved_value = (
            standardized.value
        )

    else:
        resolved_value = None

    return ResolvedInput(
        state=input_state,
        value=resolved_value,
        source=(
            _source_reference(
                standardized
            )
        ),
        notes=None,
    )


# ============================================================
# Matching-relative NOT_APPLICABLE
# ============================================================


def _resolve_not_applicable(
    variable: StandardVariable,
    *,
    standardized: StandardizedValue
    | None,
) -> ResolvedInput:
    """
    Resolve a variable as NOT_APPLICABLE according to the active
    matching plan.

    A source may still possess a value. E1 simply states that the
    active matching job does not use it.

    When a source value exists, provenance is preserved.
    """

    source = None

    if standardized is not None:
        source = (
            _source_reference(
                standardized
            )
        )

    return ResolvedInput(
        state=InputState.NOT_APPLICABLE,
        value=None,
        source=source,
        notes=(
            "Excluded by the active E1 resolution plan; "
            "not applicable to this matching job."
        ),
    )


# ============================================================
# Required-variable resolution
# ============================================================


def _resolve_required_variable(
    variable: StandardVariable,
    *,
    standardized: StandardizedValue
    | None,
) -> ResolvedInput:
    """
    Resolve one required variable.

    Rules:

        absent
            -> MISSING_APPLICABLE

        AVAILABLE
            -> AVAILABLE

        UNAVAILABLE
            -> UNAVAILABLE

        UNRESOLVED
            -> UNRESOLVED

        NOT_APPLICABLE
            -> conflict

    The final case is contradictory because the active matching
    plan says the variable is required while the source contract
    says it is not applicable.
    """

    if standardized is None:
        return ResolvedInput(
            state=(
                InputState
                .MISSING_APPLICABLE
            ),
            value=None,
            source=None,
            notes=(
                "Required by the active E1 resolution plan "
                "but absent from StandardizedSourceBundle."
            ),
        )

    if (
        standardized.state
        is StandardValueState
        .NOT_APPLICABLE
    ):
        raise E1ResolutionConflictError(
            f"{variable.value!r} is required by the active "
            "E1 resolution plan but the supplied source state "
            "is NOT_APPLICABLE."
        )

    return _resolve_supplied_value(
        standardized
    )


# ============================================================
# Core resolver
# ============================================================


class E1InputResolver:
    """
    Deterministic E1 input-state resolver.

    No source calculation occurs here.

    No matching mathematics occurs here.
    """

    def resolve(
        self,
        bundle: StandardizedSourceBundle,
        *,
        plan: E1ResolutionPlan,
    ) -> E1ResolutionResult:
        """
        Resolve one StandardizedSourceBundle according to one
        explicit E1ResolutionPlan.

        Resolution order:

            1. Validate bundle/plan consistency.
            2. Preserve all supplied standardized values.
            3. Apply matching-relative NOT_APPLICABLE policy.
            4. Resolve required variables.
            5. Identify required blocking states.
            6. Return immutable E1ResolutionResult.
        """

        if not isinstance(
            bundle,
            StandardizedSourceBundle,
        ):
            raise TypeError(
                "bundle must be a StandardizedSourceBundle."
            )

        if not isinstance(
            plan,
            E1ResolutionPlan,
        ):
            raise TypeError(
                "plan must be an E1ResolutionPlan."
            )

        self._validate_context(
            bundle,
            plan,
        )

        resolved_inputs: dict[
            str,
            ResolvedInput,
        ] = {}

        # ----------------------------------------------------
        # 1. Preserve all supplied source/inference variables.
        # ----------------------------------------------------

        for standardized in (
            bundle.values
        ):
            resolved_inputs[
                standardized.variable.value
            ] = _resolve_supplied_value(
                standardized
            )

        # ----------------------------------------------------
        # 2. Apply job-specific NOT_APPLICABLE policy.
        #
        # Applicability belongs to the active matching job.
        # Therefore this policy intentionally supersedes a
        # generally available source value.
        # ----------------------------------------------------

        for variable in (
            plan.not_applicable_variables
        ):
            standardized = bundle.get(
                variable
            )

            resolved_inputs[
                variable.value
            ] = _resolve_not_applicable(
                variable,
                standardized=standardized,
            )

        # ----------------------------------------------------
        # 3. Resolve required variables.
        #
        # Required + absent -> MISSING_APPLICABLE
        #
        # Required + explicit source state preserves:
        #     AVAILABLE
        #     UNAVAILABLE
        #     UNRESOLVED
        #
        # Required + NOT_APPLICABLE is contradictory.
        # ----------------------------------------------------

        for variable in (
            plan.required_variables
        ):
            standardized = bundle.get(
                variable
            )

            resolved_inputs[
                variable.value
            ] = _resolve_required_variable(
                variable,
                standardized=standardized,
            )

        # ----------------------------------------------------
        # 4. Identify required blockers.
        # ----------------------------------------------------

        blocking_variables: list[
            StandardVariable
        ] = []

        for variable in (
            plan.required_variables
        ):
            resolved = resolved_inputs[
                variable.value
            ]

            if (
                resolved.state
                in _BLOCKING_REQUIRED_STATES
            ):
                blocking_variables.append(
                    variable
                )

        metadata = {
            "resolution_plan_id":
                plan.plan_id,

            "resolution_plan_version":
                plan.plan_version,

            "required_variable_count":
                len(
                    plan.required_variables
                ),

            "not_applicable_variable_count":
                len(
                    plan.not_applicable_variables
                ),

            "blocking_variable_count":
                len(
                    blocking_variables
                ),

            "source_value_count":
                len(
                    bundle.values
                ),

            "plan_metadata":
                dict(
                    plan.metadata
                ),
        }

        return E1ResolutionResult(
            plan_id=(
                plan.plan_id
            ),
            plan_version=(
                plan.plan_version
            ),
            bundle_id=(
                bundle.bundle_id
            ),
            bundle_version=(
                bundle.bundle_version
            ),
            request_id=(
                bundle.request_id
            ),
            relationship_id=(
                bundle.relationship_id
            ),
            goal_id=(
                bundle.goal_id
            ),
            resolved_inputs=(
                resolved_inputs
            ),
            blocking_variables=tuple(
                blocking_variables
            ),
            metadata=metadata,
        )

    @staticmethod
    def _validate_context(
        bundle: StandardizedSourceBundle,
        plan: E1ResolutionPlan,
    ) -> None:
        """
        Validate plan/bundle execution consistency.
        """

        if (
            plan.goal_id is not None
            and plan.goal_id
            != bundle.goal_id
        ):
            raise E1ResolutionConsistencyError(
                "E1 resolution plan goal_id does not match "
                "StandardizedSourceBundle.goal_id. "
                f"Plan={plan.goal_id!r}, "
                f"bundle={bundle.goal_id!r}."
            )


# ============================================================
# Convenience function
# ============================================================


def resolve_e1_inputs(
    bundle: StandardizedSourceBundle,
    *,
    plan: E1ResolutionPlan,
) -> E1ResolutionResult:
    """
    Resolve one bundle through the default E1 resolver.
    """

    return DEFAULT_E1_INPUT_RESOLVER.resolve(
        bundle,
        plan=plan,
    )


# ============================================================
# Default resolver
# ============================================================


DEFAULT_E1_INPUT_RESOLVER = (
    E1InputResolver()
)


__all__ = [
    "E1ResolverError",
    "E1ResolutionPlanError",
    "E1ResolutionConflictError",
    "E1ResolutionConsistencyError",
    "E1ResolutionPlan",
    "E1ResolutionResult",
    "E1InputResolver",
    "DEFAULT_E1_INPUT_RESOLVER",
    "resolve_e1_inputs",
]