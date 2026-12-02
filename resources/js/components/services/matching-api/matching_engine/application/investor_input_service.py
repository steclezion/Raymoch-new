"""
Investor Matching Input Service
===============================

Purpose
-------
Application-layer authorization boundary for saving matching-relevant
state belonging to an existing Investor Profile.

The repository owns persistence.
This service owns application-to-Investor authorization policy.

Runtime position
----------------

    authenticated user
        -> MatchingApplicationService
        -> matching_applications
        -> InvestorMatchingInputService
        -> InvestorMatchingInputRepository
        -> investors + normalized Investor child tables

This service does NOT:
    - create Investor identities;
    - determine account access;
    - calculate Matching features;
    - calculate Compatibility;
    - invoke E1 / E2;
    - calculate a Match Score.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from infrastructure.repositories.investor_matching_input_repository import (
    InvestorMatchingInputRepository,
)
from infrastructure.repositories.matching_application_repository import (
    MatchingApplicationRepository,
)

from matching_engine.access import (
    ActiveRole,
    MatchingAction,
)

from matching_engine.application.investor_inputs import (
    InvestorMatchingInputSaveRequest,
    InvestorMatchingInputSaveResult,
)

from matching_engine.application.models import (
    MatchingApplicationRecord,
    MatchingApplicationStatus,
)


class InvestorMatchingInputServiceError(RuntimeError):
    """Base error for Investor Matching input persistence."""


class MatchingApplicationNotFoundError(
    InvestorMatchingInputServiceError
):
    """Parent Matching application does not exist."""


class MatchingApplicationOwnershipError(
    InvestorMatchingInputServiceError
):
    """Application does not belong to the authenticated user."""


class InvalidInvestorMatchingApplicationError(
    InvestorMatchingInputServiceError
):
    """
    Parent application is not a valid Investor Matching application.
    """


class InvestorProfileMismatchError(
    InvestorMatchingInputServiceError
):
    """
    Requested Investor Profile does not match the profile attached
    to the authorized parent Matching application.
    """


@dataclass(frozen=True)
class InvestorMatchingInputServiceSaveResult:
    """
    Result of saving matching-relevant Investor state for one
    authorized draft Matching application.
    """

    application: MatchingApplicationRecord
    investor_input: InvestorMatchingInputSaveResult

    @property
    def application_id(self) -> int:
        return self.application.application_id

    @property
    def user_id(self) -> int:
        return self.application.user_id

    @property
    def investor_profile_id(self) -> Optional[int]:
        return self.application.investor_profile_id


class InvestorMatchingInputService:
    """
    Validates and persists Investor-specific Matching state.

    The service owns application-to-Investor authorization policy.
    The repository owns the atomic database transaction.
    """

    _ALLOWED_INVESTOR_ACTIONS = frozenset(
        {
            MatchingAction.FIND_BUSINESS,
            MatchingAction.FIND_FOUNDER,
            MatchingAction.FIND_OPPORTUNITY,
        }
    )

    def __init__(
        self,
        application_repository: Optional[
            MatchingApplicationRepository
        ] = None,
        input_repository: Optional[
            InvestorMatchingInputRepository
        ] = None,
    ) -> None:

        self._application_repository = (
            application_repository
            or MatchingApplicationRepository()
        )

        self._input_repository = (
            input_repository
            or InvestorMatchingInputRepository()
        )

    def save_for_submission(
        self,
        *,
        user_id: int,
        request: InvestorMatchingInputSaveRequest,
    ) -> InvestorMatchingInputServiceSaveResult:
        """
        Validate authorization and persist complete Investor
        matching-input state for an existing draft application.
        """

        self._validate_user_id(
            user_id
        )

        self._validate_request(
            request
        )

        # ----------------------------------------------------------
        # 1. Load parent Matching application
        # ----------------------------------------------------------

        application = (
            self._application_repository.get_by_id(
                request.application_id
            )
        )

        if application is None:
            raise MatchingApplicationNotFoundError(
                "Matching application "
                f"{request.application_id} does not exist."
            )

        # ----------------------------------------------------------
        # 2. Verify authenticated ownership
        # ----------------------------------------------------------

        if application.user_id != user_id:
            raise MatchingApplicationOwnershipError(
                "Matching application does not belong to "
                "the authenticated user."
            )

        # ----------------------------------------------------------
        # 3. Verify role / action / lifecycle / profile shape
        # ----------------------------------------------------------

        self._validate_investor_application(
            application
        )

        # ----------------------------------------------------------
        # 4. Bind request to the authorized Investor Profile
        # ----------------------------------------------------------

        if (
            application.investor_profile_id
            != request.investor_id
        ):
            raise InvestorProfileMismatchError(
                "Investor Matching input investor_id does not "
                "match the Investor Profile attached to the "
                "parent Matching application."
            )

        # ----------------------------------------------------------
        # 5. Persist complete Investor matching state
        # ----------------------------------------------------------

        investor_input = (
            self._input_repository.save(
                request
            )
        )

        return InvestorMatchingInputServiceSaveResult(
            application=application,
            investor_input=investor_input,
        )

    @classmethod
    def _validate_investor_application(
        cls,
        application: MatchingApplicationRecord,
    ) -> None:

        if application.active_role not in {
            ActiveRole.INDIVIDUAL_INVESTOR,
            ActiveRole.PROFESSIONAL_INSTITUTIONAL_INVESTOR,
        }:
            raise InvalidInvestorMatchingApplicationError(
                "Investor Matching inputs require "
                "an Investor active role."
            )

        if (
            application.matching_action
            not in cls._ALLOWED_INVESTOR_ACTIONS
        ):
            raise InvalidInvestorMatchingApplicationError(
                "Investor Matching inputs require one of "
                "the supported Investor Matching actions: "
                "'find_business', 'find_founder', or "
                "'find_opportunity'."
            )

        if (
            application.status
            != MatchingApplicationStatus.DRAFT
        ):
            raise InvalidInvestorMatchingApplicationError(
                "Investor Matching inputs may only be "
                "saved while the parent application "
                "is in draft status."
            )

        if application.investor_profile_id is None:
            raise InvalidInvestorMatchingApplicationError(
                "Investor Matching application requires "
                "an active Investor Profile."
            )

        if application.business_profile_id is not None:
            raise InvalidInvestorMatchingApplicationError(
                "Investor Matching application must not "
                "persist an active Business Profile."
            )

        if application.founder_profile_id is not None:
            raise InvalidInvestorMatchingApplicationError(
                "Investor Matching application must not "
                "persist an active Founder Profile."
            )

    @classmethod
    def _validate_request(
        cls,
        request: InvestorMatchingInputSaveRequest,
    ) -> None:

        if not isinstance(
            request,
            InvestorMatchingInputSaveRequest,
        ):
            raise TypeError(
                "request must be an "
                "InvestorMatchingInputSaveRequest."
            )

        cls._validate_positive_integer(
            "application_id",
            request.application_id,
        )

        cls._validate_positive_integer(
            "investor_id",
            request.investor_id,
        )

        cls._validate_optional_positive_integer(
            "ticket_currency_id",
            request.ticket_currency_id,
        )

        cls._validate_optional_positive_decimal(
            "ticket_min",
            request.ticket_min,
        )

        cls._validate_optional_positive_decimal(
            "ticket_max",
            request.ticket_max,
        )

        if (
            request.ticket_min is not None
            and request.ticket_max is not None
            and request.ticket_min
            > request.ticket_max
        ):
            raise ValueError(
                "ticket_min must not exceed ticket_max."
            )

        if not isinstance(
            request.verified_companies_only,
            bool,
        ):
            raise TypeError(
                "verified_companies_only must be a boolean."
            )

        cls._validate_optional_text(
            "investment_objective",
            request.investment_objective,
        )

        cls._validate_optional_text(
            "investment_mandate",
            request.investment_mandate,
        )

        cls._validate_optional_text(
            "investment_restrictions",
            request.investment_restrictions,
        )

        cls._validate_reference_ids(
            "sector_ids",
            request.sector_ids,
        )

        cls._validate_reference_ids(
            "target_country_ids",
            request.target_country_ids,
        )

        cls._validate_reference_ids(
            "target_industry_ids",
            request.target_industry_ids,
        )

        cls._validate_reference_ids(
            "target_stage_ids",
            request.target_stage_ids,
        )

        cls._validate_reference_ids(
            "funding_instrument_ids",
            request.funding_instrument_ids,
        )

        cls._validate_reference_ids(
            "supported_objective_ids",
            request.supported_objective_ids,
        )

        if not isinstance(
            request.objective_source,
            str,
        ) or not request.objective_source.strip():
            raise ValueError(
                "objective_source must be a non-empty string."
            )

        if not isinstance(
            request.objective_source_field,
            str,
        ) or not request.objective_source_field.strip():
            raise ValueError(
                "objective_source_field must be a "
                "non-empty string."
            )

        if not isinstance(
            request.objective_taxonomy_version,
            str,
        ) or not request.objective_taxonomy_version.strip():
            raise ValueError(
                "objective_taxonomy_version must be a "
                "non-empty string."
            )

    @staticmethod
    def _validate_reference_ids(
        field_name: str,
        values: tuple[int, ...],
    ) -> None:

        if not isinstance(values, tuple):
            raise TypeError(
                f"{field_name} must be a tuple."
            )

        for value in values:
            InvestorMatchingInputService._validate_positive_integer(
                field_name,
                value,
            )

    @staticmethod
    def _validate_optional_text(
        field_name: str,
        value: Optional[str],
    ) -> None:

        if value is None:
            return

        if not isinstance(value, str):
            raise TypeError(
                f"{field_name} must be a string or None."
            )

    @staticmethod
    def _validate_optional_positive_decimal(
        field_name: str,
        value: Optional[Decimal],
    ) -> None:

        if value is None:
            return

        if isinstance(value, bool):
            raise TypeError(
                f"{field_name} must be numeric."
            )

        if not isinstance(
            value,
            (Decimal, int, float),
        ):
            raise TypeError(
                f"{field_name} must be numeric."
            )

        if value <= 0:
            raise ValueError(
                f"{field_name} must be greater than zero."
            )

    @staticmethod
    def _validate_optional_positive_integer(
        field_name: str,
        value: Optional[int],
    ) -> None:

        if value is None:
            return

        InvestorMatchingInputService._validate_positive_integer(
            field_name,
            value,
        )

    @staticmethod
    def _validate_positive_integer(
        field_name: str,
        value: int,
    ) -> None:

        if isinstance(value, bool):
            raise TypeError(
                f"{field_name} must be an integer."
            )

        if not isinstance(value, int):
            raise TypeError(
                f"{field_name} must be an integer."
            )

        if value <= 0:
            raise ValueError(
                f"{field_name} must be greater than zero."
            )

    @staticmethod
    def _validate_user_id(
        user_id: int,
    ) -> None:

        InvestorMatchingInputService._validate_positive_integer(
            "user_id",
            user_id,
        )


DEFAULT_INVESTOR_MATCHING_INPUT_SERVICE = (
    InvestorMatchingInputService()
)




