from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from infrastructure.db.connection import get_connection



# new

@dataclass(frozen=True)
class InvestorAccountLinkRecord:
    """
    Relationship metadata connecting an Investor Profile
    to an Individual account or Business Profile.

    This does not determine matching roles or scoring.
    """

    link_id: int
    linked_account_class: str
    linked_user_id: Optional[int] = None
    linked_business_profile_id: Optional[int] = None
    link_status: str = "active"


@dataclass(frozen=True)
class InvestorProfileRecord:
    investor_id: int

    # Major Investor classification:
    # individual_personal
    # business_corporate
    # institutional
    investor_class: str

    # More specific, extensible Investor type:
    # personal_investor
    # angel_investor
    # corporate_investor
    # venture_capital
    # fund
    # etc.
    investor_subtype: Optional[str]

    account_type_id: Optional[int]
    status: str

    # Access/provenance facts only.
    direct_user_access: bool = False
    account_links: tuple[InvestorAccountLinkRecord, ...] = ()


@dataclass(frozen=True)
class FounderProfileRecord:
    founder_id: int
    account_type_id: Optional[int]
    status: str


@dataclass(frozen=True)
class AccountProfileRecord:
    user_id: int
    user_exists: bool

    business_profile_ids: tuple[int, ...]
    investor_profiles: tuple[InvestorProfileRecord, ...]
    founder_profiles: tuple[FounderProfileRecord, ...]


class AccountProfileRepository:
    """
    Read-only repository for resolving the Raymoch profiles
    associated with an authenticated user.

    Existing Raymoch tables are treated as authoritative sources.

    This repository reports profile facts only.
    It does not determine active matching roles,
    matching jobs, Trust inputs, or Match Scores.

    This repository does not mutate users, companies,
    investors, founders, or application tables.
    """

    def __init__(
        self,
        connection_factory: Callable = get_connection,
    ) -> None:
        self._connection_factory = connection_factory

    def get_by_user_id(
        self,
        user_id: int,
    ) -> AccountProfileRecord:

        self._validate_user_id(user_id)

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT id
                    FROM users
                    WHERE id = %s
                    LIMIT 1
                    """,
                    (user_id,),
                )

                user_row = cursor.fetchone()

                if user_row is None:
                    return AccountProfileRecord(
                        user_id=user_id,
                        user_exists=False,
                        business_profile_ids=(),
                        investor_profiles=(),
                        founder_profiles=(),
                    )

                # -------------------------------------------------
                # Business Profiles
                # -------------------------------------------------

                cursor.execute(
                    """
                    SELECT id
                    FROM companies
                    WHERE who = %s
                    ORDER BY id
                    """,
                    (user_id,),
                )

                business_profile_ids = tuple(
                    int(row["id"])
                    for row in cursor.fetchall()
                )

                # -------------------------------------------------
                # Investor Profiles
                # -------------------------------------------------

                cursor.execute(
                    """
                    SELECT
                        id,
                        investor_class,
                        investor_subtype,
                        account_type_id,
                        status
                    FROM investors
                    WHERE user_id = %s
                    ORDER BY id
                    """,
                    (user_id,),
                )

                direct_investor_profiles = tuple(
                    InvestorProfileRecord(
                        investor_id=int(row["id"]),

                        investor_class=str(
                            row["investor_class"]
                        ),

                        investor_subtype=(
                            str(row["investor_subtype"])
                            if row["investor_subtype"] is not None
                            else None
                        ),

                        account_type_id=(
                            int(row["account_type_id"])
                            if row["account_type_id"] is not None
                            else None
                        ),

                        status=str(row["status"]),

                        direct_user_access=True,
                    )
                    for row in cursor.fetchall()
                )

                investor_profiles_by_id = {
                    profile.investor_id: profile
                    for profile in direct_investor_profiles
                }

                # -------------------------------------------------
                # Individual → Investor Profile Links
                # -------------------------------------------------

                cursor.execute(
                    """
                    SELECT
                        ial.id AS link_id,
                        ial.investor_id,
                        ial.linked_account_class,
                        ial.linked_user_id,
                        ial.linked_business_profile_id,
                        ial.link_status,
                        i.investor_class,
                        i.investor_subtype,
                        i.account_type_id,
                        i.status
                    FROM investor_account_links AS ial
                    INNER JOIN investors AS i
                        ON i.id = ial.investor_id
                    WHERE ial.linked_account_class = 'individual'
                      AND ial.linked_user_id = %s
                      AND ial.link_status = 'active'
                    ORDER BY ial.investor_id, ial.id
                    """,
                    (user_id,),
                )

                for row in cursor.fetchall():

                    investor_id = int(row["investor_id"])

                    link = InvestorAccountLinkRecord(
                        link_id=int(row["link_id"]),
                        linked_account_class=str(
                            row["linked_account_class"]
                        ),
                        linked_user_id=(
                            int(row["linked_user_id"])
                            if row["linked_user_id"] is not None
                            else None
                        ),
                        linked_business_profile_id=(
                            int(row["linked_business_profile_id"])
                            if row["linked_business_profile_id"]
                            is not None
                            else None
                        ),
                        link_status=str(row["link_status"]),
                    )

                    existing = investor_profiles_by_id.get(
                        investor_id
                    )

                    if existing is not None:
                        investor_profiles_by_id[investor_id] = (
                            InvestorProfileRecord(
                                investor_id=(
                                    existing.investor_id
                                ),
                                investor_class=(
                                    existing.investor_class
                                ),
                                investor_subtype=(
                                    existing.investor_subtype
                                ),
                                account_type_id=(
                                    existing.account_type_id
                                ),
                                status=existing.status,
                                direct_user_access=(
                                    existing.direct_user_access
                                ),
                                account_links=(
                                    existing.account_links
                                    + (link,)
                                ),
                            )
                        )

                    else:
                        investor_profiles_by_id[investor_id] = (
                            InvestorProfileRecord(
                                investor_id=investor_id,

                                investor_class=str(
                                    row["investor_class"]
                                ),

                                investor_subtype=(
                                    str(row["investor_subtype"])
                                    if row["investor_subtype"]
                                    is not None
                                    else None
                                ),

                                account_type_id=(
                                    int(row["account_type_id"])
                                    if row["account_type_id"]
                                    is not None
                                    else None
                                ),

                                status=str(row["status"]),

                                direct_user_access=False,
                                account_links=(link,),
                            )
                        )


                # -------------------------------------------------
                # Business Profile → Investor Profile Links
                # -------------------------------------------------

                if business_profile_ids:

                    placeholders = ", ".join(
                        ["%s"] * len(business_profile_ids)
                    )

                    cursor.execute(
                        f"""
                        SELECT
                            ial.id AS link_id,
                            ial.investor_id,
                            ial.linked_account_class,
                            ial.linked_user_id,
                            ial.linked_business_profile_id,
                            ial.link_status,
                            i.investor_class,
                            i.investor_subtype,
                            i.account_type_id,
                            i.status
                        FROM investor_account_links AS ial
                        INNER JOIN investors AS i
                            ON i.id = ial.investor_id
                        WHERE ial.linked_account_class = 'business'
                          AND ial.linked_business_profile_id
                              IN ({placeholders})
                          AND ial.link_status = 'active'
                        ORDER BY ial.investor_id, ial.id
                        """,
                        business_profile_ids,
                    )

                    for row in cursor.fetchall():

                        investor_id = int(row["investor_id"])

                        link = InvestorAccountLinkRecord(
                            link_id=int(row["link_id"]),

                            linked_account_class=str(
                                row["linked_account_class"]
                            ),

                            linked_user_id=(
                                int(row["linked_user_id"])
                                if row["linked_user_id"]
                                is not None
                                else None
                            ),

                            linked_business_profile_id=(
                                int(
                                    row[
                                        "linked_business_profile_id"
                                    ]
                                )
                                if row[
                                    "linked_business_profile_id"
                                ] is not None
                                else None
                            ),

                            link_status=str(
                                row["link_status"]
                            ),
                        )

                        existing = (
                            investor_profiles_by_id.get(
                                investor_id
                            )
                        )

                        if existing is not None:

                            investor_profiles_by_id[
                                investor_id
                            ] = InvestorProfileRecord(
                                investor_id=(
                                    existing.investor_id
                                ),

                                investor_class=(
                                    existing.investor_class
                                ),

                                investor_subtype=(
                                    existing.investor_subtype
                                ),

                                account_type_id=(
                                    existing.account_type_id
                                ),

                                status=existing.status,

                                direct_user_access=(
                                    existing.direct_user_access
                                ),

                                account_links=(
                                    existing.account_links
                                    + (link,)
                                ),
                            )

                        else:

                            investor_profiles_by_id[
                                investor_id
                            ] = InvestorProfileRecord(
                                investor_id=investor_id,

                                investor_class=str(
                                    row["investor_class"]
                                ),

                                investor_subtype=(
                                    str(
                                        row[
                                            "investor_subtype"
                                        ]
                                    )
                                    if row[
                                        "investor_subtype"
                                    ] is not None
                                    else None
                                ),

                                account_type_id=(
                                    int(
                                        row[
                                            "account_type_id"
                                        ]
                                    )
                                    if row[
                                        "account_type_id"
                                    ] is not None
                                    else None
                                ),

                                status=str(
                                    row["status"]
                                ),

                                direct_user_access=False,

                                account_links=(link,),
                            )




                investor_profiles = tuple(
                    investor_profiles_by_id[investor_id]
                    for investor_id in sorted(
                        investor_profiles_by_id
                    )
                )
                # -------------------------------------------------
                # Founder / Entrepreneur Profiles
                # -------------------------------------------------

                cursor.execute(
                    """
                    SELECT
                        id,
                        account_type_id,
                        status
                    FROM founders
                    WHERE user_id = %s
                    ORDER BY id
                    """,
                    (user_id,),
                )

                founder_profiles = tuple(
                    FounderProfileRecord(
                        founder_id=int(row["id"]),

                        account_type_id=(
                            int(row["account_type_id"])
                            if row["account_type_id"] is not None
                            else None
                        ),

                        status=str(row["status"]),
                    )
                    for row in cursor.fetchall()
                )

                return AccountProfileRecord(
                    user_id=user_id,
                    user_exists=True,
                    business_profile_ids=business_profile_ids,
                    investor_profiles=investor_profiles,
                    founder_profiles=founder_profiles,
                )

        finally:
            conn.close()

    @staticmethod
    def _validate_user_id(user_id: int) -> None:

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