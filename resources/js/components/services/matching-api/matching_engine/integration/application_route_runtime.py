"""
Live Application Route Runtime
==============================

Purpose
-------
Resolve persisted Matching applications into the already-existing
live execution paths:

    A
        Individual / Personal Investor -> Business

    B
        Professional / Institutional Investor -> Business

    C-I
        Business -> Individual / Personal Investor

    C-IP
        Business -> Professional / Institutional Investor

This layer owns application-level route selection only.

It does NOT:
    - calculate Compatibility;
    - calculate Trust / CTI / ATS;
    - calculate Adaptive Evidence;
    - calculate Evidence Maturity;
    - calculate Match Scores;
    - alter Matching configuration;
    - perform authentication;
    - create or modify Matching applications;
    - route D1 / D2 Investment Opportunity persistence.

D1 / D2 remain intentionally outside this live dispatcher until
Investment Opportunity live-source semantics are finalized.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


from infrastructure.repositories.matching_application_repository import (
    MatchingApplicationRepository,
)

from matching_engine.access import (
    ActiveRole,
    MatchingAction,
)

from matching_engine.application.models import (
    MatchingApplicationRecord,
    MatchingApplicationStatus,
)

from matching_engine.domain import (
    ExecutionPath,
    MatchingJob,
)

from matching_engine.integration.execution_runtime import (
    DirectionalRuntimeResult,
)

from matching_engine.integration.path_a_runtime import (
    execute_live_path_a,
)

from matching_engine.integration.path_b_runtime import (
    execute_live_path_b,
)

from matching_engine.integration.path_c_i_runtime import (
    execute_live_path_c_i,
)

from matching_engine.integration.path_c_ip_runtime import (
    execute_live_path_c_ip,
)


# ============================================================
# ERRORS
# ============================================================


from matching_engine.integration.path_e_runtime import (
    execute_live_path_e,
)

from matching_engine.integration.path_f_runtime import (
    execute_live_path_f,
)


class LiveApplicationRouteError(RuntimeError):
    """Base error for live application route resolution."""


class LiveApplicationNotFoundError(
    LiveApplicationRouteError
):
    """Required Matching application does not exist."""


class LiveApplicationStateError(
    LiveApplicationRouteError
):
    """Persisted application state cannot be executed."""


class UnsupportedLiveApplicationRouteError(
    LiveApplicationRouteError
):
    """No approved live route exists for the application pair."""


# ============================================================
# ROUTE SELECTION
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class LiveApplicationRouteSelection:
    """
    Fully resolved live route for one evaluator/candidate pair.
    """

    evaluator_application: MatchingApplicationRecord
    candidate_application: MatchingApplicationRecord

    matching_job: MatchingJob
    execution_path: ExecutionPath

    investor_id: int
    founder_id: int | None = None


# ============================================================
# EXECUTION RESULT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class LiveApplicationExecutionResult:
    """
    Route selection together with the executed directional runtime.
    """

    selection: LiveApplicationRouteSelection
    runtime: DirectionalRuntimeResult


# ============================================================
# RUNTIME
# ============================================================

class LiveApplicationRouteRuntime:
    """
    Resolve and execute one supported persisted application pair.
    """

    def __init__(
        self,
        *,
        application_repository: (
            MatchingApplicationRepository | None
        ) = None,

        path_a_executor: Callable[..., DirectionalRuntimeResult] = (
            execute_live_path_a
        ),

        path_b_executor: Callable[..., DirectionalRuntimeResult] = (
            execute_live_path_b
        ),

        path_c_i_executor: Callable[..., DirectionalRuntimeResult] = (
            execute_live_path_c_i
        ),

        path_c_ip_executor: Callable[..., DirectionalRuntimeResult] = (
            execute_live_path_c_ip
        ),

        path_e_executor: Callable[
            ...,
            DirectionalRuntimeResult,
        ] = execute_live_path_e,

        path_f_executor: Callable[
            ...,
            DirectionalRuntimeResult,
        ] = execute_live_path_f,
    ) -> None:

        self._application_repository = (
            application_repository
            if application_repository is not None
            else MatchingApplicationRepository()
        )

        self._path_a_executor = path_a_executor
        self._path_b_executor = path_b_executor
        self._path_c_i_executor = path_c_i_executor
        self._path_c_ip_executor = path_c_ip_executor

    # ========================================================
    # RESOLVE
    # ========================================================


        self._path_e_executor = (
            path_e_executor
        )

        self._path_f_executor = (
            path_f_executor
        )

    def resolve(
        self,
        *,
        evaluator_application_id: int,
        candidate_application_id: int,
    ) -> LiveApplicationRouteSelection:
        """
        Resolve the approved live route from persisted application
        state.

        The browser does not select MatchingJob or ExecutionPath.
        """

        self._validate_application_id(
            "evaluator_application_id",
            evaluator_application_id,
        )

        self._validate_application_id(
            "candidate_application_id",
            candidate_application_id,
        )

        if (
            evaluator_application_id
            == candidate_application_id
        ):
            raise LiveApplicationStateError(
                "Evaluator and candidate application IDs "
                "must be distinct."
            )

        evaluator = (
            self._application_repository.get_by_id(
                evaluator_application_id
            )
        )

        if evaluator is None:
            raise LiveApplicationNotFoundError(
                "Evaluator Matching application "
                f"{evaluator_application_id} was not found."
            )

        candidate = (
            self._application_repository.get_by_id(
                candidate_application_id
            )
        )

        if candidate is None:
            raise LiveApplicationNotFoundError(
                "Candidate Matching application "
                f"{candidate_application_id} was not found."
            )

        self._require_submitted(
            "Evaluator",
            evaluator,
        )

        self._require_submitted(
            "Candidate",
            candidate,
        )

        # ====================================================
        # PATH A
        #
        # Individual Investor -> Business
        # ====================================================

        if (
            evaluator.active_role
            is ActiveRole.INDIVIDUAL_INVESTOR

            and evaluator.matching_action
            is MatchingAction.FIND_BUSINESS

            and candidate.active_role
            is ActiveRole.BUSINESS

            and candidate.matching_action
            is MatchingAction.SEEK_INVESTMENT
        ):
            investor_id = self._require_investor_profile(
                "Path A evaluator",
                evaluator,
            )

            self._require_business_profile(
                "Path A candidate",
                candidate,
            )

            return LiveApplicationRouteSelection(
                evaluator_application=evaluator,
                candidate_application=candidate,
                matching_job=(
                    MatchingJob
                    .INDIVIDUAL_INVESTOR_TO_BUSINESS
                ),
                execution_path=ExecutionPath.A,
                investor_id=investor_id,
            )

        # ====================================================
        # PATH B
        #
        # Professional / Institutional Investor -> Business
        # ====================================================

        if (
            evaluator.active_role
            is ActiveRole.PROFESSIONAL_INSTITUTIONAL_INVESTOR

            and evaluator.matching_action
            is MatchingAction.FIND_BUSINESS

            and candidate.active_role
            is ActiveRole.BUSINESS

            and candidate.matching_action
            is MatchingAction.SEEK_INVESTMENT
        ):
            investor_id = self._require_investor_profile(
                "Path B evaluator",
                evaluator,
            )

            self._require_business_profile(
                "Path B candidate",
                candidate,
            )

            return LiveApplicationRouteSelection(
                evaluator_application=evaluator,
                candidate_application=candidate,
                matching_job=(
                    MatchingJob
                    .PROFESSIONAL_INVESTOR_TO_BUSINESS
                ),
                execution_path=ExecutionPath.B,
                investor_id=investor_id,
            )

        # ====================================================
        # PATH C-I
        #
        # Business -> Individual Investor
        # ====================================================

        if (
            evaluator.active_role
            is ActiveRole.BUSINESS

            and evaluator.matching_action
            is MatchingAction.FIND_INVESTOR

            and candidate.active_role
            is ActiveRole.INDIVIDUAL_INVESTOR

            and candidate.matching_action
            is MatchingAction.FIND_BUSINESS
        ):
            self._require_business_profile(
                "Path C-I evaluator",
                evaluator,
            )

            investor_id = self._require_investor_profile(
                "Path C-I candidate",
                candidate,
            )

            return LiveApplicationRouteSelection(
                evaluator_application=evaluator,
                candidate_application=candidate,
                matching_job=(
                    MatchingJob
                    .BUSINESS_TO_INDIVIDUAL_INVESTOR
                ),
                execution_path=ExecutionPath.C_I,
                investor_id=investor_id,
            )

        # ====================================================
        # PATH C-IP
        #
        # Business -> Professional / Institutional Investor
        # ====================================================

        if (
            evaluator.active_role
            is ActiveRole.BUSINESS

            and evaluator.matching_action
            is MatchingAction.FIND_INVESTOR

            and candidate.active_role
            is ActiveRole.PROFESSIONAL_INSTITUTIONAL_INVESTOR

            and candidate.matching_action
            is MatchingAction.FIND_BUSINESS
        ):
            self._require_business_profile(
                "Path C-IP evaluator",
                evaluator,
            )

            investor_id = self._require_investor_profile(
                "Path C-IP candidate",
                candidate,
            )

            return LiveApplicationRouteSelection(
                evaluator_application=evaluator,
                candidate_application=candidate,
                matching_job=(
                    MatchingJob
                    .BUSINESS_TO_PROFESSIONAL_INVESTOR
                ),
                execution_path=ExecutionPath.C_IP,
                investor_id=investor_id,
            )
        

        # ====================================================
        # PATH E
        #
        # Investor -> Founder / Entrepreneur
        # ====================================================

        if (
            evaluator.active_role
            in {
                ActiveRole.INDIVIDUAL_INVESTOR,
                ActiveRole.PROFESSIONAL_INSTITUTIONAL_INVESTOR,
            }

            and evaluator.matching_action
            is MatchingAction.FIND_FOUNDER

            and candidate.active_role
            is ActiveRole.FOUNDER_ENTREPRENEUR

            and candidate.matching_action
            is MatchingAction.SEEK_INVESTMENT
        ):
            investor_id = self._require_investor_profile(
                "Path E evaluator",
                evaluator,
            )

            founder_id = self._require_founder_profile(
                "Path E candidate",
                candidate,
            )

            return LiveApplicationRouteSelection(
                evaluator_application=evaluator,
                candidate_application=candidate,
                matching_job=(
                    MatchingJob.INVESTOR_TO_FOUNDER
                ),
                execution_path=ExecutionPath.E,
                investor_id=investor_id,
                founder_id=founder_id,
            )

        # ====================================================
        # PATH F
        #
        # Founder / Entrepreneur -> Investor
        #
        # This is NOT a Founder investment action.
        #
        # The Founder is evaluating an Investor as a potential
        # source of capital.
        # ====================================================

        if (
            evaluator.active_role
            is ActiveRole.FOUNDER_ENTREPRENEUR

            and evaluator.matching_action
            is MatchingAction.FIND_INVESTOR

            and candidate.active_role
            in {
                ActiveRole.INDIVIDUAL_INVESTOR,
                ActiveRole.PROFESSIONAL_INSTITUTIONAL_INVESTOR,
            }

            and candidate.matching_action
            is MatchingAction.FIND_FOUNDER
        ):
            founder_id = self._require_founder_profile(
                "Path F evaluator",
                evaluator,
            )

            investor_id = self._require_investor_profile(
                "Path F candidate",
                candidate,
            )

            return LiveApplicationRouteSelection(
                evaluator_application=evaluator,
                candidate_application=candidate,
                matching_job=(
                    MatchingJob.FOUNDER_TO_INVESTOR
                ),
                execution_path=ExecutionPath.F,
                investor_id=investor_id,
                founder_id=founder_id,
            )

        # ====================================================
        # FAIL CLOSED
        # ====================================================

        raise UnsupportedLiveApplicationRouteError(
            "No approved live Matching route exists for "
            "the supplied application pair. "
            f"evaluator_role={evaluator.active_role.value!r}, "
            f"evaluator_action={evaluator.matching_action.value!r}, "
            f"candidate_role={candidate.active_role.value!r}, "
            f"candidate_action={candidate.matching_action.value!r}."
        )

    # ========================================================
    # EXECUTE SELECTION
    # ========================================================

    def execute(
        self,
        selection: LiveApplicationRouteSelection,
    ) -> LiveApplicationExecutionResult:
        """
        Execute one previously resolved live route.
        """

        if not isinstance(
            selection,
            LiveApplicationRouteSelection,
        ):
            raise TypeError(
                "selection must be a "
                "LiveApplicationRouteSelection."
            )

        kwargs = {
            "evaluator_application_id": (
                selection
                .evaluator_application
                .application_id
            ),
            "candidate_application_id": (
                selection
                .candidate_application
                .application_id
            ),
            "investor_id": selection.investor_id,
        }

        if selection.execution_path is ExecutionPath.A:
            runtime = self._path_a_executor(
                **kwargs
            )

        elif selection.execution_path is ExecutionPath.B:
            runtime = self._path_b_executor(
                **kwargs
            )

        elif selection.execution_path is ExecutionPath.C_I:
            runtime = self._path_c_i_executor(
                **kwargs
            )

        elif selection.execution_path is ExecutionPath.C_IP:
            runtime = self._path_c_ip_executor(
                **kwargs
            )

        else:
    
            if (
                selection.execution_path
                is ExecutionPath.E
            ):
                return self._path_e_executor(
                    evaluator_application_id=(
                        selection
                        .evaluator_application
                        .application_id
                    ),
                    candidate_application_id=(
                        selection
                        .candidate_application
                        .application_id
                    ),
                    investor_id=(
                        selection.investor_id
                    ),
                )

            if (
                selection.execution_path
                is ExecutionPath.F
            ):
                return self._path_f_executor(
                    evaluator_application_id=(
                        selection
                        .evaluator_application
                        .application_id
                    ),
                    candidate_application_id=(
                        selection
                        .candidate_application
                        .application_id
                    ),
                    investor_id=(
                        selection.investor_id
                    ),
                )
            
            raise UnsupportedLiveApplicationRouteError(
                "Resolved execution path is not attached to "
                "the live application dispatcher: "
                f"{selection.execution_path.value!r}."
            )

        return LiveApplicationExecutionResult(
            selection=selection,
            runtime=runtime,
        )

    # ========================================================
    # RESOLVE + EXECUTE
    # ========================================================

    def execute_pair(
        self,
        *,
        evaluator_application_id: int,
        candidate_application_id: int,
    ) -> LiveApplicationExecutionResult:
        """
        Resolve and execute one live application pair.
        """

        selection = self.resolve(
            evaluator_application_id=(
                evaluator_application_id
            ),
            candidate_application_id=(
                candidate_application_id
            ),
        )

        return self.execute(selection)

    # ========================================================
    # VALIDATION
    # ========================================================

    @staticmethod
    def _validate_application_id(
        name: str,
        value: int,
    ) -> None:

        if (
            not isinstance(value, int)
            or isinstance(value, bool)
            or value <= 0
        ):
            raise ValueError(
                f"{name} must be a positive integer."
            )

    @staticmethod
    def _require_submitted(
        label: str,
        application: MatchingApplicationRecord,
    ) -> None:

        if (
            application.status
            is not MatchingApplicationStatus.SUBMITTED
        ):
            raise LiveApplicationStateError(
                f"{label} Matching application "
                f"{application.application_id} must be submitted."
            )

    @staticmethod
    def _require_business_profile(
        label: str,
        application: MatchingApplicationRecord,
    ) -> int:

        business_profile_id = (
            application.business_profile_id
        )

        if business_profile_id is None:
            raise LiveApplicationStateError(
                f"{label} does not contain a Business Profile."
            )

        return business_profile_id

    @staticmethod
    def _require_investor_profile(
        label: str,
        application: MatchingApplicationRecord,
    ) -> int:

        investor_profile_id = (
            application.investor_profile_id
        )

        if investor_profile_id is None:
            raise LiveApplicationStateError(
                f"{label} does not contain an Investor Profile."
            )

        return investor_profile_id
    


    @staticmethod
    def _require_founder_profile(
        label: str,
        application: MatchingApplicationRecord,
    ) -> int:

        founder_profile_id = (
            application.founder_profile_id
        )

        if founder_profile_id is None:
            raise LiveApplicationStateError(
                f"{label} does not contain a "
                "Founder / Entrepreneur Profile."
            )

        return founder_profile_id

# ============================================================
# DEFAULT
# ============================================================

DEFAULT_LIVE_APPLICATION_ROUTE_RUNTIME = (
    LiveApplicationRouteRuntime()
)


def execute_live_application_pair(
    *,
    evaluator_application_id: int,
    candidate_application_id: int,
) -> LiveApplicationExecutionResult:
    """
    Resolve and execute one supported live application pair.
    """

    return (
        DEFAULT_LIVE_APPLICATION_ROUTE_RUNTIME
        .execute_pair(
            evaluator_application_id=(
                evaluator_application_id
            ),
            candidate_application_id=(
                candidate_application_id
            ),
        )
    )


__all__ = [
    "LiveApplicationRouteError",
    "LiveApplicationNotFoundError",
    "LiveApplicationStateError",
    "UnsupportedLiveApplicationRouteError",
    "LiveApplicationRouteSelection",
    "LiveApplicationExecutionResult",
    "LiveApplicationRouteRuntime",
    "DEFAULT_LIVE_APPLICATION_ROUTE_RUNTIME",
    "execute_live_application_pair",
]
