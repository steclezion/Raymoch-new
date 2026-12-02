from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from infrastructure.repositories.account_profile_repository import (
    AccountProfileRecord,
    AccountProfileRepository,
    FounderProfileRecord,
    InvestorProfileRecord,
)

from .account_access import (
    AccountAccessContext,
    AccountClass,
    InvestorSubtype,
)


class AccountProfileResolutionError(RuntimeError):
    pass


class UserProfileNotFoundError(AccountProfileResolutionError):
    pass


class ActiveProfileSelectionRequired(
    AccountProfileResolutionError
):
    pass


@dataclass(frozen=True)
class AccountProfileResolution:
    """
    Resolved account/profile state for one authenticated user.

    Multiple profile IDs are preserved because one authenticated
    user may own or control more than one Business, Investor,
    or Founder profile.
    """

    user_id: int

    primary_account_class: AccountClass
    available_account_classes: frozenset[AccountClass]

    business_profile_ids: tuple[int, ...]
    investor_profiles: tuple[InvestorProfileRecord, ...]
    founder_profiles: tuple[FounderProfileRecord, ...]

    def to_access_context(
        self,
        *,
        business_profile_id: Optional[int] = None,
        investor_profile_id: Optional[int] = None,
        founder_profile_id: Optional[int] = None,
    ) -> AccountAccessContext:

        # ---------------------------------------------------------
        # Explicit active-profile selection
        # ---------------------------------------------------------
        #
        # When the caller explicitly supplies one profile ID,
        # that profile class becomes the active Matching context.
        #
        # Other owned profile classes remain discoverable and
        # selectable, but they must not be auto-selected into the
        # same access context.
        # ---------------------------------------------------------

        explicit_profile_selection = any(
            profile_id is not None
            for profile_id in (
                business_profile_id,
                investor_profile_id,
                founder_profile_id,
            )
        )

        if explicit_profile_selection:

            supplied_profile_count = sum(
                profile_id is not None
                for profile_id in (
                    business_profile_id,
                    investor_profile_id,
                    founder_profile_id,
                )
            )

            if supplied_profile_count != 1:
                raise AccountProfileResolutionError(
                    "Exactly one active profile must be selected."
                )

        selected_business_id = (
            self._select_profile_id(
                supplied_id=business_profile_id,
                available_ids=self.business_profile_ids,
                profile_name="Business",
            )
            if (
                not explicit_profile_selection
                or business_profile_id is not None
            )
            else None
        )

        active_investor_profiles = tuple(
            profile
            for profile in self.investor_profiles
            if profile.status.lower() == "active"
        )

        selected_investor = (
            self._select_investor_profile(
                supplied_id=investor_profile_id,
                available_profiles=active_investor_profiles,
            )
            if (
                not explicit_profile_selection
                or investor_profile_id is not None
            )
            else None
        )

        active_founder_profiles = tuple(
            profile
            for profile in self.founder_profiles
            if profile.status.lower() == "active"
        )

        selected_founder = (
            self._select_founder_profile(
                supplied_id=founder_profile_id,
                available_profiles=active_founder_profiles,
            )
            if (
                not explicit_profile_selection
                or founder_profile_id is not None
            )
            else None
        )

        # ---------------------------------------------------------
        # Active account class
        # ---------------------------------------------------------
        #
        # The authenticated user's primary account class describes
        # the account as a whole.
        #
        # When the UI explicitly selects one acting profile,
        # access resolution must use that selected profile's class,
        # not the user's primary account class.
        # ---------------------------------------------------------

        active_account_class = self.primary_account_class

        if explicit_profile_selection:

            if business_profile_id is not None:
                active_account_class = AccountClass.BUSINESS

            elif investor_profile_id is not None:
                active_account_class = AccountClass.INVESTOR

            elif founder_profile_id is not None:
                active_account_class = AccountClass.FOUNDER

        return AccountAccessContext(
            account_id=self.user_id,
            account_class=active_account_class,

            has_business_profile=(
                selected_business_id is not None
            ),
            business_profile_id=selected_business_id,

            has_investor_profile=(
                selected_investor is not None
            ),
            investor_profile_id=(
                selected_investor.investor_id
                if selected_investor
                else None
            ),



            investor_subtype=(
                self._map_investor_subtype(
                    selected_investor.investor_class
                )
                if selected_investor
                else None
            ),




            has_founder_profile=(
                selected_founder is not None
            ),
            founder_profile_id=(
                selected_founder.founder_id
                if selected_founder
                else None
            ),

            is_active=True,
        )

    @staticmethod
    def _select_profile_id(
        *,
        supplied_id: Optional[int],
        available_ids: tuple[int, ...],
        profile_name: str,
    ) -> Optional[int]:

        if not available_ids:
            return None

        if supplied_id is not None:
            if supplied_id not in available_ids:
                raise AccountProfileResolutionError(
                    f"{profile_name} profile "
                    f"{supplied_id} does not belong "
                    "to this account."
                )
            return supplied_id

        if len(available_ids) == 1:
            return available_ids[0]

        raise ActiveProfileSelectionRequired(
            f"Multiple {profile_name} profiles exist. "
            "An active profile must be selected."
        )

    @staticmethod
    def _select_investor_profile(
        *,
        supplied_id: Optional[int],
        available_profiles: tuple[
            InvestorProfileRecord, ...
        ],
    ) -> Optional[InvestorProfileRecord]:

        if not available_profiles:
            return None

        if supplied_id is not None:
            for profile in available_profiles:
                if profile.investor_id == supplied_id:
                    return profile

            raise AccountProfileResolutionError(
                f"Investor profile {supplied_id} does not "
                "belong to this account or is not active."
            )

        if len(available_profiles) == 1:
            return available_profiles[0]

        raise ActiveProfileSelectionRequired(
            "Multiple active Investor profiles exist. "
            "An active Investor profile must be selected."
        )

    @staticmethod
    def _select_founder_profile(
        *,
        supplied_id: Optional[int],
        available_profiles: tuple[
            FounderProfileRecord, ...
        ],
    ) -> Optional[FounderProfileRecord]:

        if not available_profiles:
            return None

        if supplied_id is not None:
            for profile in available_profiles:
                if profile.founder_id == supplied_id:
                    return profile

            raise AccountProfileResolutionError(
                f"Founder profile {supplied_id} does not "
                "belong to this account or is not active."
            )

        if len(available_profiles) == 1:
            return available_profiles[0]

        raise ActiveProfileSelectionRequired(
            "Multiple active Founder profiles exist. "
            "An active Founder profile must be selected."
        )

    @staticmethod
    def _map_investor_subtype(
        value: str,
    ) -> InvestorSubtype:

        normalized = value.strip().lower()

        if normalized == "individual_personal":
            return InvestorSubtype.INDIVIDUAL_PERSONAL

        if normalized in {
            "business_corporate",
            "institutional",
        }:
            return InvestorSubtype.PROFESSIONAL_INSTITUTIONAL

        raise AccountProfileResolutionError(
            f"Unsupported investor class: {value!r}"
        )


class AccountProfileResolver:
    """
    Resolves authenticated Raymoch user/profile state before
    AccountAccessResolver determines allowed Matching UI actions.
    """

    def __init__(
        self,
        repository: Optional[AccountProfileRepository] = None,
    ) -> None:
        self._repository = (
            repository or AccountProfileRepository()
        )

    def resolve(
        self,
        user_id: int,
    ) -> AccountProfileResolution:

        record = self._repository.get_by_user_id(user_id)

        if not record.user_exists:
            raise UserProfileNotFoundError(
                f"User {user_id} does not exist."
            )

        active_investors = tuple(
            profile
            for profile in record.investor_profiles
            if profile.status.lower() == "active"
        )

        active_founders = tuple(
            profile
            for profile in record.founder_profiles
            if profile.status.lower() == "active"
        )

        classes: set[AccountClass] = set()

        if record.business_profile_ids:
            classes.add(AccountClass.BUSINESS)

        if active_investors:
            classes.add(AccountClass.INVESTOR)

        if active_founders:
            classes.add(AccountClass.FOUNDER)

        if not classes:
            classes.add(AccountClass.INDIVIDUAL)

        primary_class = self._resolve_primary_class(
            business_profile_ids=record.business_profile_ids,
            active_investors=active_investors,
            active_founders=active_founders,
        )

        return AccountProfileResolution(
            user_id=record.user_id,
            primary_account_class=primary_class,
            available_account_classes=frozenset(classes),
            business_profile_ids=record.business_profile_ids,
            investor_profiles=record.investor_profiles,
            founder_profiles=record.founder_profiles,
        )

    @staticmethod
    def _resolve_primary_class(
        *,
        business_profile_ids: tuple[int, ...],
        active_investors: tuple[
            InvestorProfileRecord, ...
        ],
        active_founders: tuple[
            FounderProfileRecord, ...
        ],
    ) -> AccountClass:

        # Current production-resolution rule:
        #
        # Existing Business profile has priority because the
        # company remains a Business even if Investor capability
        # is later added.
        if business_profile_ids:
            return AccountClass.BUSINESS

        # Founder remains a distinct account/profile class.
        if active_founders:
            return AccountClass.FOUNDER

        # Investor-only state currently resolves as a standalone
        # Investor. Linked Individual-Investor relationships can
        # later be made explicit through the account-link layer.
        if active_investors:
            return AccountClass.INVESTOR

        return AccountClass.INDIVIDUAL


DEFAULT_ACCOUNT_PROFILE_RESOLVER = AccountProfileResolver()

