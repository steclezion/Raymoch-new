from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import FrozenSet, Optional


class AccountClass(str, Enum):
    INDIVIDUAL = "individual"
    BUSINESS = "business"
    INVESTOR = "investor"
    FOUNDER = "founder"


class InvestorSubtype(str, Enum):
    INDIVIDUAL_PERSONAL = "individual_personal"
    PROFESSIONAL_INSTITUTIONAL = "professional_institutional"


class ActiveRole(str, Enum):
    INDIVIDUAL = "individual"
    BUSINESS = "business"
    INDIVIDUAL_INVESTOR = "individual_investor"
    PROFESSIONAL_INSTITUTIONAL_INVESTOR = (
        "professional_institutional_investor"
    )
    FOUNDER_ENTREPRENEUR = "founder_entrepreneur"


class MatchingAction(str, Enum):
    BROWSE = "browse"

    SEEK_INVESTMENT = "seek_investment"
    INVEST = "invest"

    FIND_BUSINESS = "find_business"
    FIND_INVESTOR = "find_investor"
    FIND_FOUNDER = "find_founder"
    FIND_OPPORTUNITY = "find_opportunity"

    CREATE_INVESTOR_PROFILE = "create_investor_profile"


@dataclass(frozen=True)
class AccountAccessContext:
    """
    Account and linked-profile state resolved after authentication.

    This object contains access/profile facts only.
    It does not contain Match Scores, Compatibility,
    Trust calculations, or relationship-specific features.
    """

    account_id: int
    account_class: AccountClass

    has_business_profile: bool = False
    business_profile_id: Optional[int] = None

    has_investor_profile: bool = False
    investor_profile_id: Optional[int] = None
    investor_subtype: Optional[InvestorSubtype] = None

    has_founder_profile: bool = False
    founder_profile_id: Optional[int] = None

    is_active: bool = True


@dataclass(frozen=True)
class AccountAccessState:
    """
    Capability state returned to the application/UI layer.
    """

    account_id: int
    account_class: AccountClass

    available_roles: FrozenSet[ActiveRole]
    allowed_actions: FrozenSet[MatchingAction]
    blocked_actions: FrozenSet[MatchingAction]

    investor_profile_required: bool = False


class AccountAccessResolver:
    """
    Resolves which investment-matching roles and actions
    are available to an authenticated Raymoch account.

    This resolver is an access/capability gate.

    It is separate from:
        - E1 input resolution
        - E2 matching snapshots
        - Matching Engine eligibility
        - Match Score calculation
    """

    _ALL_MATCHING_ACTIONS = frozenset(
        {
            MatchingAction.BROWSE,
            MatchingAction.SEEK_INVESTMENT,
            MatchingAction.INVEST,
            MatchingAction.FIND_BUSINESS,
            MatchingAction.FIND_INVESTOR,
            MatchingAction.FIND_FOUNDER,
            MatchingAction.FIND_OPPORTUNITY,
            MatchingAction.CREATE_INVESTOR_PROFILE,
        }
    )

    def resolve(
        self,
        context: AccountAccessContext,
    ) -> AccountAccessState:

        if not context.is_active:
            return AccountAccessState(
                account_id=context.account_id,
                account_class=context.account_class,
                available_roles=frozenset(),
                allowed_actions=frozenset(),
                blocked_actions=self._ALL_MATCHING_ACTIONS,
                investor_profile_required=False,
            )

        self._validate_context(context)

        roles: set[ActiveRole] = set()
        actions: set[MatchingAction] = {
            MatchingAction.BROWSE,
        }

        if context.account_class == AccountClass.INDIVIDUAL:
            roles.add(ActiveRole.INDIVIDUAL)

            if context.has_investor_profile:
                roles.add(
                    self._investor_role(
                        context.investor_subtype
                    )
                )

                actions.update(
                    {
                        MatchingAction.INVEST,
                        MatchingAction.FIND_BUSINESS,
                        MatchingAction.FIND_FOUNDER,
                        MatchingAction.FIND_OPPORTUNITY,
                    }
                )
            else:
                actions.add(
                    MatchingAction.CREATE_INVESTOR_PROFILE
                )

        elif context.account_class == AccountClass.BUSINESS:
            roles.add(ActiveRole.BUSINESS)

            actions.update(
                {
                    MatchingAction.SEEK_INVESTMENT,
                    MatchingAction.FIND_INVESTOR,
                }
            )

            if context.has_investor_profile:
                roles.add(
                    self._investor_role(
                        context.investor_subtype
                    )
                )

                actions.update(
                    {
                        MatchingAction.INVEST,
                        MatchingAction.FIND_BUSINESS,
                        MatchingAction.FIND_FOUNDER,
                        MatchingAction.FIND_OPPORTUNITY,
                    }
                )
            else:
                actions.add(
                    MatchingAction.CREATE_INVESTOR_PROFILE
                )

        elif context.account_class == AccountClass.INVESTOR:
            roles.add(
                self._investor_role(
                    context.investor_subtype
                )
            )

            actions.update(
                {
                    MatchingAction.INVEST,
                    MatchingAction.FIND_BUSINESS,
                    MatchingAction.FIND_FOUNDER,
                    MatchingAction.FIND_OPPORTUNITY,
                }
            )

        elif context.account_class == AccountClass.FOUNDER:
            roles.add(
                ActiveRole.FOUNDER_ENTREPRENEUR
            )

            actions.update(
                {
                    MatchingAction.SEEK_INVESTMENT,
                    MatchingAction.FIND_INVESTOR,
                    
                }
            )

        allowed = frozenset(actions)

        blocked = frozenset(
            self._ALL_MATCHING_ACTIONS - allowed
        )

        investor_profile_required = (
            MatchingAction.INVEST in blocked
            and context.account_class
            in {
                AccountClass.INDIVIDUAL,
                AccountClass.BUSINESS,
            }
        )

        return AccountAccessState(
            account_id=context.account_id,
            account_class=context.account_class,
            available_roles=frozenset(roles),
            allowed_actions=allowed,
            blocked_actions=blocked,
            investor_profile_required=investor_profile_required,
        )

    @staticmethod
    def _investor_role(
        subtype: Optional[InvestorSubtype],
    ) -> ActiveRole:

        if subtype is None:
            raise ValueError(
                "Investor subtype is required when "
                "Investor access exists."
            )

        if subtype == InvestorSubtype.INDIVIDUAL_PERSONAL:
            return ActiveRole.INDIVIDUAL_INVESTOR

        if (
            subtype
            == InvestorSubtype.PROFESSIONAL_INSTITUTIONAL
        ):
            return (
                ActiveRole.PROFESSIONAL_INSTITUTIONAL_INVESTOR
            )

        raise ValueError(
            f"Unsupported Investor subtype: {subtype!r}"
        )

    @staticmethod
    def _validate_context(
        context: AccountAccessContext,
    ) -> None:

        if context.has_business_profile:
            if context.business_profile_id is None:
                raise ValueError(
                    "business_profile_id is required when "
                    "has_business_profile=True."
                )

        if (
            not context.has_business_profile
            and context.business_profile_id is not None
        ):
            raise ValueError(
                "business_profile_id cannot be supplied when "
                "has_business_profile=False."
            )

        if context.has_investor_profile:
            if context.investor_profile_id is None:
                raise ValueError(
                    "investor_profile_id is required when "
                    "has_investor_profile=True."
                )

            if context.investor_subtype is None:
                raise ValueError(
                    "investor_subtype is required when "
                    "has_investor_profile=True."
                )

        if (
            not context.has_investor_profile
            and context.investor_profile_id is not None
        ):
            raise ValueError(
                "investor_profile_id cannot be supplied when "
                "has_investor_profile=False."
            )

        if (
            not context.has_investor_profile
            and context.investor_subtype is not None
        ):
            raise ValueError(
                "investor_subtype cannot be supplied when "
                "has_investor_profile=False."
            )

        if context.has_founder_profile:
            if context.founder_profile_id is None:
                raise ValueError(
                    "founder_profile_id is required when "
                    "has_founder_profile=True."
                )

        if (
            not context.has_founder_profile
            and context.founder_profile_id is not None
        ):
            raise ValueError(
                "founder_profile_id cannot be supplied when "
                "has_founder_profile=False."
            )


DEFAULT_ACCOUNT_ACCESS_RESOLVER = AccountAccessResolver()