from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from infrastructure.repositories.founder_matching_input_repository import (
    FounderMatchingInputRepository,
)

from infrastructure.repositories.matching_application_repository import (
    MatchingApplicationRepository,
)

from matching_engine.access import (
    ActiveRole,
    MatchingAction,
)

from .founder_inputs import (
    FounderMatchingInputCreateRequest,
    FounderMatchingInputRecord,
    validate_founder_matching_draft_request,
    validate_founder_matching_input_request,
)

from .models import (
    MatchingApplicationRecord,
    MatchingApplicationStatus,
)


class FounderMatchingInputServiceError(RuntimeError):
    """Base error for Founder Matching input operations."""


class FounderMatchingApplicationNotFoundError(
    FounderMatchingInputServiceError
):
    """Parent Matching application does not exist."""


class FounderMatchingApplicationOwnershipError(
    FounderMatchingInputServiceError
):
    """Application does not belong to authenticated user."""


class InvalidFounderMatchingApplicationError(
    FounderMatchingInputServiceError
):
    """Parent application is not a valid Founder application."""


class FounderMatchingInputAlreadyExistsError(
    FounderMatchingInputServiceError
):
    """Founder input already exists for this application."""


@dataclass(frozen=True)
class FounderMatchingInputCreationResult:
    application: MatchingApplicationRecord
    founder_input: FounderMatchingInputRecord

    @property
    def application_id(self) -> int:
        return self.application.application_id

    @property
    def input_id(self) -> int:
        return self.founder_input.input_id

    @property
    def user_id(self) -> int:
        return self.application.user_id

    @property
    def founder_profile_id(self) -> Optional[int]:
        return self.application.founder_profile_id


@dataclass(frozen=True)
class FounderMatchingInputSaveResult:
    application: MatchingApplicationRecord
    founder_input: FounderMatchingInputRecord
    created: bool

    @property
    def application_id(self) -> int:
        return self.application.application_id

    @property
    def input_id(self) -> int:
        return self.founder_input.input_id


class FounderMatchingInputService:
    """
    Authorization/policy boundary between one Founder Matching
    application and Founder-specific application source inputs.
    """

    def __init__(
        self,
        application_repository: Optional[
            MatchingApplicationRepository
        ] = None,
        input_repository: Optional[
            FounderMatchingInputRepository
        ] = None,
    ) -> None:

        self._application_repository = (
            application_repository
            or MatchingApplicationRepository()
        )

        self._input_repository = (
            input_repository
            or FounderMatchingInputRepository()
        )

    # ============================================================
    # CREATE
    # ============================================================

    def create(
        self,
        *,
        user_id: int,
        request: FounderMatchingInputCreateRequest,
    ) -> FounderMatchingInputCreationResult:

        self._validate_user_id(user_id)

        validate_founder_matching_input_request(
            request
        )

        application = self._load_application(
            request.application_id
        )

        self._validate_application_owner(
            user_id=user_id,
            application=application,
        )

        self._validate_founder_application(
            application
        )

        existing = (
            self._input_repository
            .get_by_application_id(
                request.application_id
            )
        )

        if existing is not None:
            raise FounderMatchingInputAlreadyExistsError(
                "Founder Matching input already exists "
                f"for application {request.application_id}."
            )

        founder_input = (
            self._input_repository.create(
                request
            )
        )

        return FounderMatchingInputCreationResult(
            application=application,
            founder_input=founder_input,
        )

    # ============================================================
    # SAVE DRAFT
    # ============================================================

    def save_draft(
        self,
        *,
        user_id: int,
        request: FounderMatchingInputCreateRequest,
    ) -> FounderMatchingInputSaveResult:

        self._validate_user_id(user_id)

        validate_founder_matching_draft_request(
            request
        )

        application = self._load_application(
            request.application_id
        )

        self._validate_application_owner(
            user_id=user_id,
            application=application,
        )

        self._validate_founder_application(
            application
        )

        existing = (
            self._input_repository
            .get_by_application_id(
                request.application_id
            )
        )

        if existing is None:
            founder_input = (
                self._input_repository.create(
                    request
                )
            )
            created = True

        else:
            founder_input = (
                self._input_repository.update(
                    request
                )
            )
            created = False

        return FounderMatchingInputSaveResult(
            application=application,
            founder_input=founder_input,
            created=created,
        )

    # ============================================================
    # SAVE COMPLETE INPUT STATE BEFORE SUBMISSION
    # ============================================================

    def save_for_submission(
        self,
        *,
        user_id: int,
        request: FounderMatchingInputCreateRequest,
    ) -> FounderMatchingInputSaveResult:

        self._validate_user_id(user_id)

        validate_founder_matching_input_request(
            request
        )

        application = self._load_application(
            request.application_id
        )

        self._validate_application_owner(
            user_id=user_id,
            application=application,
        )

        self._validate_founder_application(
            application
        )

        existing = (
            self._input_repository
            .get_by_application_id(
                request.application_id
            )
        )

        if existing is None:
            founder_input = (
                self._input_repository.create(
                    request
                )
            )
            created = True

        else:
            founder_input = (
                self._input_repository.update(
                    request
                )
            )
            created = False

        return FounderMatchingInputSaveResult(
            application=application,
            founder_input=founder_input,
            created=created,
        )

    # ============================================================
    # PARENT APPLICATION VALIDATION
    # ============================================================

    def _load_application(
        self,
        application_id: int,
    ) -> MatchingApplicationRecord:

        application = (
            self._application_repository.get_by_id(
                application_id
            )
        )

        if application is None:
            raise FounderMatchingApplicationNotFoundError(
                "Matching application "
                f"{application_id} does not exist."
            )

        return application

    @staticmethod
    def _validate_application_owner(
        *,
        user_id: int,
        application: MatchingApplicationRecord,
    ) -> None:

        if application.user_id != user_id:
            raise FounderMatchingApplicationOwnershipError(
                "Founder Matching application does not "
                "belong to the authenticated user."
            )

    @staticmethod
    def _validate_founder_application(
        application: MatchingApplicationRecord,
    ) -> None:

        if (
            application.active_role
            is not ActiveRole.FOUNDER_ENTREPRENEUR
        ):
            raise InvalidFounderMatchingApplicationError(
                "Founder Matching inputs require "
                "active_role='founder_entrepreneur'."
            )

        if application.matching_action not in {
            MatchingAction.SEEK_INVESTMENT,
            MatchingAction.FIND_INVESTOR,
        }:
            raise InvalidFounderMatchingApplicationError(
                "Founder Matching inputs require "
                "matching_action='seek_investment' "
                "or 'find_investor'."
            )

        if (
            application.status
            is not MatchingApplicationStatus.DRAFT
        ):
            raise InvalidFounderMatchingApplicationError(
                "Founder Matching inputs may only be "
                "modified while the parent application "
                "is in DRAFT state."
            )

        if application.founder_profile_id is None:
            raise InvalidFounderMatchingApplicationError(
                "Founder Matching application requires "
                "an active Founder Profile."
            )

        if application.business_profile_id is not None:
            raise InvalidFounderMatchingApplicationError(
                "Founder Matching application must not "
                "persist an active Business Profile."
            )

        if application.investor_profile_id is not None:
            raise InvalidFounderMatchingApplicationError(
                "Founder Matching application must not "
                "persist an active Investor Profile."
            )

    @staticmethod
    def _validate_user_id(
        user_id: int,
    ) -> None:

        if (
            isinstance(user_id, bool)
            or not isinstance(user_id, int)
            or user_id <= 0
        ):
            raise ValueError(
                "user_id must be a positive integer."
            )


DEFAULT_FOUNDER_MATCHING_INPUT_SERVICE = (
    FounderMatchingInputService()
)


__all__ = [
    "FounderMatchingInputAlreadyExistsError",
    "FounderMatchingInputCreationResult",
    "FounderMatchingInputSaveResult",
    "FounderMatchingInputService",
    "FounderMatchingInputServiceError",
    "FounderMatchingApplicationNotFoundError",
    "FounderMatchingApplicationOwnershipError",
    "InvalidFounderMatchingApplicationError",
    "DEFAULT_FOUNDER_MATCHING_INPUT_SERVICE",
]
