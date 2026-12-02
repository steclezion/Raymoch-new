"""
Business Matching Input Service
===============================

Purpose
-------
This service is the authorization and policy boundary between an
existing parent Matching application and persistence of Business-specific
Matching UI inputs.

It verifies that:

    - the parent Matching application exists;
    - the application belongs to the authenticated user;
    - the active role is Business;
    - the Matching action is seek_investment;
    - the application remains in draft state;
    - an active Business Profile is attached;
    - Business inputs have not already been created.

Only after those conditions are satisfied are the Business inputs
persisted.

Architectural position
----------------------

    authenticated user
        -> Matching Application
        -> BusinessMatchingInputService
        -> BusinessMatchingInputRepository
        -> business_matching_inputs

This service does NOT:
    - resolve exchange rates;
    - normalize currencies;
    - calculate Ticket Fit;
    - calculate Compatibility;
    - calculate Trust;
    - calculate Evidence;
    - invoke E1 / E2;
    - calculate a Match Score.

Currency remains source state here:

    capital_requested + currency_id

A separate Currency Resolver will later establish comparable monetary
values before Ticket Fit is calculated.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from infrastructure.repositories.business_matching_input_repository import (
    BusinessMatchingInputRepository,
)

from infrastructure.repositories.matching_application_repository import (
    MatchingApplicationRepository,
)

from matching_engine.access import (
    ActiveRole,
    MatchingAction,
)

from .business_inputs import (
    BusinessMatchingInputCreateRequest,
    BusinessMatchingInputRecord,
    validate_business_matching_input_request,
    validate_business_matching_draft_request,
)

from .models import (
    MatchingApplicationRecord,
    MatchingApplicationStatus,
)




class BusinessMatchingInputServiceError(RuntimeError):
    """Base error for Business Matching input creation."""


class MatchingApplicationNotFoundError(
    BusinessMatchingInputServiceError
):
    """Parent Matching application does not exist."""


class MatchingApplicationOwnershipError(
    BusinessMatchingInputServiceError
):
    """Application does not belong to the authenticated user."""


class InvalidBusinessMatchingApplicationError(
    BusinessMatchingInputServiceError
):
    """
    Parent application is not a valid Business
    seek-investment application.
    """


class BusinessMatchingInputAlreadyExistsError(
    BusinessMatchingInputServiceError
):
    """Business input already exists for the application."""


@dataclass(frozen=True)
class BusinessMatchingInputCreationResult:
    """
    Result of successfully attaching Business-specific inputs
    to an authorized parent Matching application.
    """

    application: MatchingApplicationRecord
    business_input: BusinessMatchingInputRecord

    @property
    def application_id(self) -> int:
        return self.application.application_id

    @property
    def input_id(self) -> int:
        return self.business_input.input_id

    @property
    def user_id(self) -> int:
        return self.application.user_id

    @property
    def business_profile_id(self) -> Optional[int]:
        return self.application.business_profile_id


@dataclass(frozen=True)
class BusinessMatchingInputSaveResult:
    """
    Result of saving Business-specific input state for an
    existing draft Matching application.

    The save may create the application's Business input row
    on first persistence or update the existing row on later saves.
    """

    application: MatchingApplicationRecord
    business_input: BusinessMatchingInputRecord
    created: bool

    @property
    def application_id(self) -> int:
        return self.application.application_id

    @property
    def input_id(self) -> int:
        return self.business_input.input_id

class BusinessMatchingInputService:
    """
    Validates and persists Business-specific Matching inputs.

    The service owns application-to-input authorization policy.
    The repository owns persistence.
    """

    def __init__(
        self,
        application_repository: Optional[
            MatchingApplicationRepository
        ] = None,
        input_repository: Optional[
            BusinessMatchingInputRepository
        ] = None,
    ) -> None:

        self._application_repository = (
            application_repository
            or MatchingApplicationRepository()
        )

        self._input_repository = (
            input_repository
            or BusinessMatchingInputRepository()
        )

    def create(
        self,
        user_id: int,
        request: BusinessMatchingInputCreateRequest,
    ) -> BusinessMatchingInputCreationResult:
        """
        Validate and persist Business Matching input state.

        user_id represents the authenticated Raymoch user making
        the request. It must match the owner of the parent
        Matching application.
        """

        self._validate_user_id(user_id)

        validate_business_matching_input_request(
            request
        )

        application = (
            self._application_repository.get_by_id(
                request.application_id
            )
        )

        if application is None:
            raise MatchingApplicationNotFoundError(
                f"Matching application "
                f"{request.application_id} does not exist."
            )

        self._validate_application_owner(
            user_id=user_id,
            application=application,
        )

        self._validate_business_application(
            application
        )

        existing = (
            self._input_repository.get_by_application_id(
                request.application_id
            )
        )

        if existing is not None:
            raise BusinessMatchingInputAlreadyExistsError(
                "Business Matching input already exists "
                f"for application {request.application_id}."
            )

        business_input = (
            self._input_repository.create(
                request
            )
        )

        return BusinessMatchingInputCreationResult(
            application=application,
            business_input=business_input,
        )
    
    def save_draft(
        self,
        user_id: int,
        request: BusinessMatchingInputCreateRequest,
    ) -> BusinessMatchingInputSaveResult:
        """
        Persist the current Business input state for one DRAFT
        Matching application.

        First save:
            no Business input exists -> create it.

        Later saves:
            existing Business input -> update the same record.

        This method never submits the parent application.
        """

        self._validate_user_id(user_id)

        validate_business_matching_draft_request(
            request
        )

        application = (
            self._application_repository.get_by_id(
                request.application_id
            )
        )

        if application is None:
            raise MatchingApplicationNotFoundError(
                f"Matching application "
                f"{request.application_id} does not exist."
            )

        self._validate_application_owner(
            user_id=user_id,
            application=application,
        )

        self._validate_business_application(
            application
        )

        existing = (
            self._input_repository.get_by_application_id(
                request.application_id
            )
        )

        if existing is None:
            business_input = (
                self._input_repository.create(
                    request
                )
            )

            created = True

        else:
            business_input = (
                self._input_repository.update(
                    request
                )
            )

            created = False

        return BusinessMatchingInputSaveResult(
            application=application,
            business_input=business_input,
            created=created,
        )
    





    def save_for_submission(
        self,
        user_id: int,
        request: BusinessMatchingInputCreateRequest,
    ) -> BusinessMatchingInputSaveResult:
        """
        Persist the complete Business input state immediately before
        final submission.

        Unlike save_draft(), this method applies the strict final-input
        validator.

        If no Business input exists yet, it is created.
        If draft input already exists, that same input is updated.

        The parent Matching application must still be DRAFT.
        This method does not itself transition the application to
        SUBMITTED.
        """

        self._validate_user_id(user_id)

        # Strict final-submission validation.
        validate_business_matching_input_request(
            request
        )

        application = (
            self._application_repository.get_by_id(
                request.application_id
            )
        )

        if application is None:
            raise MatchingApplicationNotFoundError(
                f"Matching application "
                f"{request.application_id} does not exist."
            )

        self._validate_application_owner(
            user_id=user_id,
            application=application,
        )

        self._validate_business_application(
            application
        )

        existing = (
            self._input_repository.get_by_application_id(
                request.application_id
            )
        )

        if existing is None:
            business_input = (
                self._input_repository.create(
                    request
                )
            )

            created = True

        else:
            business_input = (
                self._input_repository.update(
                    request
                )
            )

            created = False

        return BusinessMatchingInputSaveResult(
            application=application,
            business_input=business_input,
            created=created,
        )





    @staticmethod
    def _validate_application_owner(
        *,
        user_id: int,
        application: MatchingApplicationRecord,
    ) -> None:

        if application.user_id != user_id:
            raise MatchingApplicationOwnershipError(
                f"Application {application.application_id} "
                f"does not belong to user {user_id}."
            )

    @staticmethod
    def _validate_business_application(
        application: MatchingApplicationRecord,
    ) -> None:

        if application.active_role != ActiveRole.BUSINESS:
            raise InvalidBusinessMatchingApplicationError(
                "Business Matching inputs require "
                "active_role='business'."
            )



        if (
            application.matching_action
            not in {
                MatchingAction.SEEK_INVESTMENT,
                MatchingAction.FIND_INVESTOR,
            }
        ):
            raise InvalidBusinessMatchingApplicationError(
                "Business Matching inputs require "
                "matching_action='seek_investment' or "
                "matching_action='find_investor'."
            )






        if (
            application.status
            != MatchingApplicationStatus.DRAFT
        ):
            raise InvalidBusinessMatchingApplicationError(
                "Business Matching inputs may only be "
                "created while the parent application "
                "is in draft status."
            )

        if application.business_profile_id is None:
            raise InvalidBusinessMatchingApplicationError(
                "Business Matching application requires "
                "an active Business Profile."
            )

        if application.investor_profile_id is not None:
            raise InvalidBusinessMatchingApplicationError(
                "Business Matching application must not "
                "persist an active Investor Profile."
            )

        if application.founder_profile_id is not None:
            raise InvalidBusinessMatchingApplicationError(
                "Business Matching application must not "
                "persist an active Founder Profile."
            )

    @staticmethod
    def _validate_user_id(
        user_id: int,
    ) -> None:

        if isinstance(user_id, bool):
            raise TypeError(
                "user_id must be an integer."
            )

        if not isinstance(user_id, int):
            raise TypeError(
                "user_id must be an integer."
            )

        if user_id <= 0:
            raise ValueError(
                "user_id must be greater than zero."
            )


DEFAULT_BUSINESS_MATCHING_INPUT_SERVICE = (
    BusinessMatchingInputService()
)