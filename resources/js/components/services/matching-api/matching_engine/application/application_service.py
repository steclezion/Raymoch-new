"""
Matching Application Service
============================

Purpose
-------
This service is the policy boundary between the completed
account-access layer and persistence of a Matching application.

It verifies that:

    - the authenticated user can access the requested role;
    - the requested Matching action is allowed;
    - the action is valid for the selected active role;
    - the required active profile exists;
    - only the profile corresponding to the active role is
      persisted as the application profile.

Runtime position
----------------

    MatchingAccessService
        -> MatchingApplicationService
        -> MatchingApplicationRepository
        -> matching_applications

This service does NOT:

    - calculate Compatibility;
    - calculate Trust;
    - calculate Historical or Adaptive Evidence;
    - collect role-specific Matching UI attributes;
    - invoke E1 or E2;
    - calculate a Match Score.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from infrastructure.repositories.matching_application_repository import (
    MatchingApplicationRepository,
)

from matching_engine.access import (
    ActiveRole,
    MatchingAction,
    MatchingAccessResult,
    MatchingAccessService,
)

from .models import (
    MatchingApplicationCreateRequest,
    MatchingApplicationRecord,
    MatchingApplicationStatus,
)


class MatchingApplicationServiceError(RuntimeError):
    """Base error for Matching application creation."""


class MatchingRoleNotAvailableError(
    MatchingApplicationServiceError
):
    """Requested active role is not available to this user."""


class MatchingActionNotAllowedError(
    MatchingApplicationServiceError
):
    """Requested action is not permitted for this user."""


class MatchingRoleActionError(
    MatchingApplicationServiceError
):
    """Requested action does not belong to the selected role."""


class MatchingApplicationProfileError(
    MatchingApplicationServiceError
):
    """Required profile for the selected role is unavailable."""

class MatchingApplicationTransitionError(
    MatchingApplicationServiceError
): 
    """Requested Matching application lifecycle transition is invalid."""


@dataclass(frozen=True)
class MatchingApplicationCreationResult:
    """
    Complete result of opening one Matching application.

    Access state is preserved together with the persisted
    application so the application/API layer retains the
    authorization trace that permitted creation.
    """

    access_result: MatchingAccessResult
    application: MatchingApplicationRecord

    @property
    def application_id(self) -> int:
        return self.application.application_id

    @property
    def user_id(self) -> int:
        return self.application.user_id

    @property
    def active_role(self) -> ActiveRole:
        return self.application.active_role

    @property
    def matching_action(self) -> MatchingAction:
        return self.application.matching_action


class MatchingApplicationService:
    """
    Validates and opens a parent Matching application.

    Access authority remains upstream in MatchingAccessService.

    This service converts that resolved access state into one
    authorized application record.
    """

    _ROLE_ACTIONS = {
        ActiveRole.BUSINESS: frozenset(
            {
                MatchingAction.SEEK_INVESTMENT,
                MatchingAction.FIND_INVESTOR,
            }
        ),

        ActiveRole.INDIVIDUAL_INVESTOR: frozenset(
            {
                MatchingAction.INVEST,
                MatchingAction.FIND_BUSINESS,
                MatchingAction.FIND_FOUNDER,
                MatchingAction.FIND_OPPORTUNITY,
            }
        ),

        ActiveRole.PROFESSIONAL_INSTITUTIONAL_INVESTOR: (
            frozenset(
                {
                    MatchingAction.INVEST,
                    MatchingAction.FIND_BUSINESS,
                    MatchingAction.FIND_FOUNDER,
                    MatchingAction.FIND_OPPORTUNITY,
                }
            )
        ),

        ActiveRole.FOUNDER_ENTREPRENEUR: frozenset(
            {
                MatchingAction.SEEK_INVESTMENT,
                MatchingAction.FIND_INVESTOR,
               
            }
        ),

        # Ordinary Individual role does not itself enter an
        # investment Matching application.
        ActiveRole.INDIVIDUAL: frozenset(),
    }

    _NON_APPLICATION_ACTIONS = frozenset(
        {
            MatchingAction.BROWSE,
            MatchingAction.CREATE_INVESTOR_PROFILE,
        }
    )

    def __init__(
        self,
        access_service: Optional[
            MatchingAccessService
        ] = None,
        repository: Optional[
            MatchingApplicationRepository
        ] = None,
    ) -> None:

        self._access_service = (
            access_service
            or MatchingAccessService()
        )

        self._repository = (
            repository
            or MatchingApplicationRepository()
        )

    def create(
        self,
        request: MatchingApplicationCreateRequest,
    ) -> MatchingApplicationCreationResult:
        """
        Validate and persist one parent Matching application.
        """

        access_result = self._access_service.resolve(
            request.user_id,
            business_profile_id=request.business_profile_id,
            investor_profile_id=request.investor_profile_id,
            founder_profile_id=request.founder_profile_id,
        )

        self._validate_role(
            request.active_role,
            access_result,
        )

        self._validate_action(
            request.matching_action,
            access_result,
        )

        self._validate_role_action(
            request.active_role,
            request.matching_action,
        )

        normalized_request = (
            self._build_persistence_request(
                request=request,
                access_result=access_result,
            )
        )

        application = self._repository.create(
            normalized_request
        )

        return MatchingApplicationCreationResult(
            access_result=access_result,
            application=application,
        )
    
    def submit(
        self,
        *,
        application_id: int,
        user_id: int,
    ) -> MatchingApplicationRecord:
        """
        Transition one Matching application from DRAFT to SUBMITTED.

        Submission is permitted only when:

            - the application exists;
            - it belongs to the authenticated user;
            - its current lifecycle state is DRAFT.

        Role-specific input completeness remains the responsibility
        of the caller/service that owns those inputs.
        """

        application = self._repository.get_by_id(
            application_id
        )

        if application is None:
            raise MatchingApplicationTransitionError(
                f"Matching application {application_id} "
                "does not exist."
            )

        if application.user_id != user_id:
            raise MatchingApplicationTransitionError(
                "Matching application does not belong "
                "to the authenticated user."
            )

        if (
            application.status
            != MatchingApplicationStatus.DRAFT
        ):
            raise MatchingApplicationTransitionError(
                "Only a draft Matching application "
                "can be submitted."
            )

        return self._repository.update_status(
            application_id=application_id,
            status=MatchingApplicationStatus.SUBMITTED,
        )

    @staticmethod
    def _validate_role(
        role: ActiveRole,
        access_result: MatchingAccessResult,
    ) -> None:

        if role not in access_result.available_roles:
            raise MatchingRoleNotAvailableError(
                f"Role {role.value!r} is not available "
                f"to user {access_result.user_id}."
            )

    def _validate_action(
        self,
        action: MatchingAction,
        access_result: MatchingAccessResult,
    ) -> None:

        if action in self._NON_APPLICATION_ACTIONS:
            raise MatchingActionNotAllowedError(
                f"Action {action.value!r} does not open "
                "a Matching application."
            )

        if action not in access_result.allowed_actions:
            raise MatchingActionNotAllowedError(
                f"Action {action.value!r} is not permitted "
                f"for user {access_result.user_id}."
            )

    def _validate_role_action(
        self,
        role: ActiveRole,
        action: MatchingAction,
    ) -> None:

        allowed_for_role = self._ROLE_ACTIONS.get(role)

        if allowed_for_role is None:
            raise MatchingRoleActionError(
                f"No Matching application policy exists "
                f"for role {role.value!r}."
            )

        if action not in allowed_for_role:
            raise MatchingRoleActionError(
                f"Action {action.value!r} is not valid "
                f"for active role {role.value!r}."
            )

    @staticmethod
    def _build_persistence_request(
        *,
        request: MatchingApplicationCreateRequest,
        access_result: MatchingAccessResult,
    ) -> MatchingApplicationCreateRequest:
        """
        Construct the canonical persisted application identity.

        Only the profile corresponding to the active economic
        role is persisted as the active application profile.

        Other profiles owned by the same user remain available
        upstream but are not treated as active for this
        application.
        """

        context = access_result.access_context

        if request.active_role == ActiveRole.BUSINESS:

            if context.business_profile_id is None:
                raise MatchingApplicationProfileError(
                    "Business role requires an active "
                    "Business Profile."
                )

            return MatchingApplicationCreateRequest(
                user_id=request.user_id,
                active_role=request.active_role,
                matching_action=request.matching_action,
                business_profile_id=(
                    context.business_profile_id
                ),
            )

        if request.active_role in {
            ActiveRole.INDIVIDUAL_INVESTOR,
            ActiveRole.PROFESSIONAL_INSTITUTIONAL_INVESTOR,
        }:

            if context.investor_profile_id is None:
                raise MatchingApplicationProfileError(
                    "Investor role requires an active "
                    "Investor Profile."
                )

            return MatchingApplicationCreateRequest(
                user_id=request.user_id,
                active_role=request.active_role,
                matching_action=request.matching_action,
                investor_profile_id=(
                    context.investor_profile_id
                ),
            )

        if (
            request.active_role
            == ActiveRole.FOUNDER_ENTREPRENEUR
        ):

            if context.founder_profile_id is None:
                raise MatchingApplicationProfileError(
                    "Founder role requires an active "
                    "Founder Profile."
                )

            return MatchingApplicationCreateRequest(
                user_id=request.user_id,
                active_role=request.active_role,
                matching_action=request.matching_action,
                founder_profile_id=(
                    context.founder_profile_id
                ),
            )

        raise MatchingApplicationProfileError(
            f"Role {request.active_role.value!r} does not "
            "have an applicable Matching application profile."
        )


DEFAULT_MATCHING_APPLICATION_SERVICE = (
    MatchingApplicationService()
)