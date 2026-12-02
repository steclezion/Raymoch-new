from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .account_access import (
    AccountAccessContext,
    AccountAccessResolver,
    AccountAccessState,
)

from .account_profile_resolver import (
    AccountProfileResolution,
    AccountProfileResolver,
)


@dataclass(frozen=True)
class MatchingAccessResult:
    """
    Complete account-access resolution result for one
    authenticated Raymoch user.

    This object preserves each stage of the access handoff so
    downstream API/UI layers can inspect both the resolved
    profile state and the final permitted actions.

    No Match Score, Compatibility, Trust, or inference
    calculation occurs here.
    """

    profile_resolution: AccountProfileResolution
    access_context: AccountAccessContext
    access_state: AccountAccessState

    @property
    def user_id(self) -> int:
        return self.profile_resolution.user_id

    @property
    def account_class(self):
        return self.access_state.account_class

    @property
    def available_roles(self):
        return self.access_state.available_roles

    @property
    def allowed_actions(self):
        return self.access_state.allowed_actions

    @property
    def blocked_actions(self):
        return self.access_state.blocked_actions

    @property
    def investor_profile_required(self) -> bool:
        return self.access_state.investor_profile_required


class MatchingAccessService:
    """
    Application service for resolving Matching UI access.

    Runtime sequence:

        authenticated user_id
            -> AccountProfileResolver
            -> AccountProfileResolution
            -> AccountAccessContext
            -> AccountAccessResolver
            -> AccountAccessState

    The service is intentionally orchestration-only.

    Responsibilities:
        - resolve live account/profile state;
        - select applicable active profiles;
        - construct the access context;
        - resolve allowed and blocked Matching UI actions;
        - preserve the full resolution trace.

    Non-responsibilities:
        - authentication;
        - creation or mutation of profiles;
        - E1/E2 input resolution;
        - matching eligibility;
        - compatibility calculation;
        - Trust calculation;
        - inference;
        - Match Score calculation.
    """

    def __init__(
        self,
        profile_resolver: Optional[
            AccountProfileResolver
        ] = None,
        access_resolver: Optional[
            AccountAccessResolver
        ] = None,
    ) -> None:

        self._profile_resolver = (
            profile_resolver
            or AccountProfileResolver()
        )

        self._access_resolver = (
            access_resolver
            or AccountAccessResolver()
        )

    def resolve(
        self,
        user_id: int,
        *,
        business_profile_id: Optional[int] = None,
        investor_profile_id: Optional[int] = None,
        founder_profile_id: Optional[int] = None,
    ) -> MatchingAccessResult:
        """
        Resolve the Matching UI access state for an
        authenticated user.

        Optional profile identifiers are supplied when one
        user possesses multiple profiles of the same type and
        an active profile must be selected explicitly.
        """

        profile_resolution = (
            self._profile_resolver.resolve(user_id)
        )

        access_context = (
            profile_resolution.to_access_context(
                business_profile_id=business_profile_id,
                investor_profile_id=investor_profile_id,
                founder_profile_id=founder_profile_id,
            )
        )

        access_state = (
            self._access_resolver.resolve(
                access_context
            )
        )

        return MatchingAccessResult(
            profile_resolution=profile_resolution,
            access_context=access_context,
            access_state=access_state,
        )


DEFAULT_MATCHING_ACCESS_SERVICE = MatchingAccessService()