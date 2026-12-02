"""
Matching Application Repository
===============================

Purpose
-------
This repository is the persistence boundary for the parent
Matching application.

It receives canonical Matching application domain objects and
reads/writes the new `matching_applications` table.

Responsibilities
----------------
This repository:

    - creates a parent Matching application;
    - retrieves a Matching application by application_id;
    - converts SQL rows into MatchingApplicationRecord objects;
    - preserves the canonical ActiveRole, MatchingAction, and
      MatchingApplicationStatus vocabularies;
    - manages commit / rollback behavior for its own writes.

This repository does NOT:

    - authenticate users;
    - resolve account/profile relationships;
    - determine allowed Matching actions;
    - decide whether an application may be created;
    - collect role-specific Matching UI inputs;
    - calculate inference features;
    - invoke E1 or E2;
    - calculate a Match Score.

The MatchingApplicationService is responsible for validating the
requested role/action against MatchingAccessService before calling
this repository.

Runtime position
----------------

    MatchingAccessService
        -> MatchingApplicationService
        -> MatchingApplicationRepository
        -> matching_applications

The repository therefore owns persistence, not business policy.
"""

from __future__ import annotations

from typing import Callable, Optional

from infrastructure.db.connection import get_connection

from matching_engine.access import (
    ActiveRole,
    MatchingAction,
)

from matching_engine.application.models import (
    MatchingApplicationCreateRequest,
    MatchingApplicationRecord,
    MatchingApplicationStatus,
)



class MatchingApplicationRepository:
    """
    Persistence repository for the parent Matching application.
    """

    def __init__(
        self,
        connection_factory: Callable = get_connection,
    ) -> None:
        self._connection_factory = connection_factory

    def create(
        self,
        request: MatchingApplicationCreateRequest,
        *,
        status: MatchingApplicationStatus = (
            MatchingApplicationStatus.DRAFT
        ),
    ) -> MatchingApplicationRecord:
        """
        Persist one parent Matching application.

        Important:
        This method assumes access/role/action authorization has
        already been performed by the application service.
        """

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO matching_applications (
                        user_id,
                        business_profile_id,
                        investor_profile_id,
                        founder_profile_id,
                        active_role,
                        matching_action,
                        status
                    )
                    VALUES (
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s
                    )
                    """,
                    (
                        request.user_id,
                        request.business_profile_id,
                        request.investor_profile_id,
                        request.founder_profile_id,
                        request.active_role.value,
                        request.matching_action.value,
                        status.value,
                    ),
                )

                application_id = int(cursor.lastrowid)

            conn.commit()

            record = self.get_by_id(application_id)

            if record is None:
                raise RuntimeError(
                    "Matching application was inserted but "
                    "could not be retrieved."
                )

            return record

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

    def get_by_id(
        self,
        application_id: int,
    ) -> Optional[MatchingApplicationRecord]:
        """
        Retrieve one Matching application by primary key.
        """

        self._validate_application_id(application_id)

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        id,
                        user_id,
                        business_profile_id,
                        investor_profile_id,
                        founder_profile_id,
                        active_role,
                        matching_action,
                        status,
                        created_at,
                        updated_at
                    FROM matching_applications
                    WHERE id = %s
                    LIMIT 1
                    """,
                    (application_id,),
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                return self._row_to_record(row)

        finally:
            conn.close()

    def get_latest_business_draft(
        self,
        *,
        user_id: int,
        business_profile_id: int,
        matching_action: MatchingAction = (
            MatchingAction.SEEK_INVESTMENT
        ),
    ) -> Optional[MatchingApplicationRecord]:
        """
        Retrieve the most recently updated draft Matching application
        for one user, Business profile, and Business Matching action.

        Persistence lookup only.

        Authentication, profile ownership, and Matching authorization
        remain upstream responsibilities.
        """

        self._validate_positive_integer(
            "user_id",
            user_id,
        )

        self._validate_positive_integer(
            "business_profile_id",
            business_profile_id,
        )

        if not isinstance(
            matching_action,
            MatchingAction,
        ):
            raise TypeError(
                "matching_action must be a MatchingAction."
            )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        id,
                        user_id,
                        business_profile_id,
                        investor_profile_id,
                        founder_profile_id,
                        active_role,
                        matching_action,
                        status,
                        created_at,
                        updated_at
                    FROM matching_applications
                    WHERE user_id = %s
                    AND business_profile_id = %s
                    AND active_role = %s
                    AND matching_action = %s
                    AND status = %s
                    ORDER BY
                        updated_at DESC,
                        id DESC
                    LIMIT 1
                    """,
                    (
                        user_id,
                        business_profile_id,
                        ActiveRole.BUSINESS.value,
                        matching_action.value,
                        MatchingApplicationStatus.DRAFT.value,
                    ),
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                return self._row_to_record(row)

        finally:
            conn.close()
    
    





    def get_latest_founder_draft(
        self,
        *,
        user_id: int,
        founder_profile_id: int,
        matching_action: MatchingAction = (
            MatchingAction.FIND_INVESTOR
        ),
    ) -> Optional[MatchingApplicationRecord]:

        self._validate_positive_integer(
            "user_id",
            user_id,
        )

        self._validate_positive_integer(
            "founder_profile_id",
            founder_profile_id,
        )

        if not isinstance(
            matching_action,
            MatchingAction,
        ):
            raise TypeError(
                "matching_action must be a MatchingAction."
            )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT
                        id,
                        user_id,
                        business_profile_id,
                        investor_profile_id,
                        founder_profile_id,
                        active_role,
                        matching_action,
                        status,
                        created_at,
                        updated_at
                    FROM matching_applications
                    WHERE user_id = %s
                    AND founder_profile_id = %s
                    AND active_role = %s
                    AND matching_action = %s
                    AND status = %s
                    ORDER BY
                        updated_at DESC,
                        id DESC
                    LIMIT 1
                    """,
                    (
                        user_id,
                        founder_profile_id,
                        ActiveRole.FOUNDER_ENTREPRENEUR.value,
                        matching_action.value,
                        MatchingApplicationStatus.DRAFT.value,
                    ),
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                return self._row_to_record(
                    row
                )

        finally:
            conn.close()
     


        


    
    def get_latest_investor_draft(
        self,
        *,
        user_id: int,
        investor_profile_id: int,
        active_role: ActiveRole,
        matching_action: MatchingAction,
    ) -> Optional[MatchingApplicationRecord]:
        """
        Retrieve the most recently updated draft Matching application
        for one user, Investor profile, and Investor Matching action.

        Persistence lookup only.

        Authentication, profile ownership, and Matching authorization
        remain upstream responsibilities.
        """

        self._validate_positive_integer(
            "user_id",
            user_id,
        )

        self._validate_positive_integer(
            "investor_profile_id",
            investor_profile_id,
        )

        if active_role not in {
            ActiveRole.INDIVIDUAL_INVESTOR,
            ActiveRole.PROFESSIONAL_INSTITUTIONAL_INVESTOR,
        }:
            raise ValueError(
                "active_role must be an Investor active role."
            )

        if not isinstance(
            matching_action,
            MatchingAction,
        ):
            raise TypeError(
                "matching_action must be a MatchingAction."
            )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        id,
                        user_id,
                        business_profile_id,
                        investor_profile_id,
                        founder_profile_id,
                        active_role,
                        matching_action,
                        status,
                        created_at,
                        updated_at
                    FROM matching_applications
                    WHERE user_id = %s
                    AND investor_profile_id = %s
                    AND active_role = %s
                    AND matching_action = %s
                    AND status = %s
                    ORDER BY
                        updated_at DESC,
                        id DESC
                    LIMIT 1
                    """,
                    (
                        user_id,
                        investor_profile_id,
                        active_role.value,
                        matching_action.value,
                        MatchingApplicationStatus.DRAFT.value,
                    ),
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                return self._row_to_record(row)

        finally:
            conn.close()


    def get_latest_business_application(
        self,
        *,
        user_id: int,
        business_profile_id: int,
        matching_action: MatchingAction = (
            MatchingAction.SEEK_INVESTMENT
        ),
    ) -> Optional[MatchingApplicationRecord]:
        """
        Retrieve the most recently updated current Business
        Matching application for one user, Business profile,
        and Matching action.

        Current applications include:

            - DRAFT
            - SUBMITTED

        CANCELLED applications are excluded.

        Persistence lookup only.

        Authentication, profile ownership, and Matching
        authorization remain upstream responsibilities.
        """

        self._validate_positive_integer(
            "user_id",
            user_id,
        )

        self._validate_positive_integer(
            "business_profile_id",
            business_profile_id,
        )

        if not isinstance(
            matching_action,
            MatchingAction,
        ):
            raise TypeError(
                "matching_action must be a MatchingAction."
            )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        id,
                        user_id,
                        business_profile_id,
                        investor_profile_id,
                        founder_profile_id,
                        active_role,
                        matching_action,
                        status,
                        created_at,
                        updated_at
                    FROM matching_applications
                    WHERE user_id = %s
                    AND business_profile_id = %s
                    AND active_role = %s
                    AND matching_action = %s
                    AND status IN (%s, %s)
                    ORDER BY
                        updated_at DESC,
                        id DESC
                    LIMIT 1
                    """,
                    (
                        user_id,
                        business_profile_id,
                        ActiveRole.BUSINESS.value,
                        matching_action.value,
                        MatchingApplicationStatus.DRAFT.value,
                        MatchingApplicationStatus.SUBMITTED.value,
                    ),
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                return self._row_to_record(row)

        finally:
            conn.close()
    

    def list_latest_submitted_business_candidates(
        self,
        *,
        limit: int = 100,
    ) -> list[MatchingApplicationRecord]:
        """
        Return the latest submitted SEEK_INVESTMENT application
        for each distinct Business profile.

        Candidate retrieval only.

        This method:

            - returns only Business applications;
            - returns only SEEK_INVESTMENT applications;
            - returns only SUBMITTED applications;
            - excludes rows without a Business profile;
            - returns at most one application per Business profile;
            - prefers the most recently updated application;
            - uses application_id as a deterministic tie-breaker.

        This method does NOT:

            - calculate Compatibility;
            - calculate Trust;
            - invoke inference;
            - invoke E1 or E2;
            - calculate a Match Score;
            - modify Business persistence.
        """

        self._validate_positive_integer(
            "limit",
            limit,
        )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        a.id,
                        a.user_id,
                        a.business_profile_id,
                        a.investor_profile_id,
                        a.founder_profile_id,
                        a.active_role,
                        a.matching_action,
                        a.status,
                        a.created_at,
                        a.updated_at
                    FROM matching_applications AS a
                    WHERE a.active_role = %s
                    AND a.matching_action = %s
                    AND a.status = %s
                    AND a.business_profile_id IS NOT NULL
                    AND NOT EXISTS (
                        SELECT 1
                        FROM matching_applications AS newer
                        WHERE
                            newer.business_profile_id
                            = a.business_profile_id
                        AND newer.active_role = %s
                        AND newer.matching_action = %s
                        AND newer.status = %s
                        AND (
                            newer.updated_at > a.updated_at
                            OR (
                                newer.updated_at = a.updated_at
                                AND newer.id > a.id
                            )
                        )
                    )
                    ORDER BY
                        a.updated_at DESC,
                        a.id DESC
                    LIMIT %s
                    """,
                    (
                        ActiveRole.BUSINESS.value,
                        MatchingAction.SEEK_INVESTMENT.value,
                        MatchingApplicationStatus.SUBMITTED.value,
                        ActiveRole.BUSINESS.value,
                        MatchingAction.SEEK_INVESTMENT.value,
                        MatchingApplicationStatus.SUBMITTED.value,
                        limit,
                    ),
                )

                rows = cursor.fetchall()

                return [
                    self._row_to_record(row)
                    for row in rows
                ]

        finally:
            conn.close()





    def list_latest_submitted_investor_candidates(
        self,
        *,
        limit: int = 100,
    ) -> list[MatchingApplicationRecord]:
        """
        Return the latest submitted FIND_BUSINESS application
        for each distinct Investor profile.

        Candidate retrieval only.

        This method:

            - returns only Investor applications;
            - accepts both Individual Investor and
            Professional / Institutional Investor roles;
            - returns only FIND_BUSINESS applications;
            - returns only SUBMITTED applications;
            - excludes rows without an Investor profile;
            - returns at most one application per Investor profile;
            - prefers the most recently updated application;
            - uses application_id as a deterministic tie-breaker.

        Path selection does NOT occur here.

        The returned application's active_role remains authoritative:

            INDIVIDUAL_INVESTOR
                -> Path C-I

            PROFESSIONAL_INSTITUTIONAL_INVESTOR
                -> Path C-IP

        This method does NOT:

            - calculate Compatibility;
            - calculate Trust;
            - invoke inference;
            - invoke E1 or E2;
            - calculate a Match Score;
            - modify Investor persistence.
        """

        self._validate_positive_integer(
            "limit",
            limit,
        )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        a.id,
                        a.user_id,
                        a.business_profile_id,
                        a.investor_profile_id,
                        a.founder_profile_id,
                        a.active_role,
                        a.matching_action,
                        a.status,
                        a.created_at,
                        a.updated_at
                    FROM matching_applications AS a
                    WHERE a.active_role IN (%s, %s)
                    AND a.matching_action = %s
                    AND a.status = %s
                    AND a.investor_profile_id IS NOT NULL
                    AND NOT EXISTS (
                        SELECT 1
                        FROM matching_applications AS newer
                        WHERE
                            newer.investor_profile_id
                            = a.investor_profile_id
                        AND newer.active_role IN (%s, %s)
                        AND newer.matching_action = %s
                        AND newer.status = %s
                        AND (
                            newer.updated_at > a.updated_at
                            OR (
                                newer.updated_at = a.updated_at
                                AND newer.id > a.id
                            )
                        )
                    )
                    ORDER BY
                        a.updated_at DESC,
                        a.id DESC
                    LIMIT %s
                    """,
                    (
                        ActiveRole.INDIVIDUAL_INVESTOR.value,
                        (
                            ActiveRole
                            .PROFESSIONAL_INSTITUTIONAL_INVESTOR
                            .value
                        ),
                        MatchingAction.FIND_BUSINESS.value,
                        MatchingApplicationStatus.SUBMITTED.value,

                        ActiveRole.INDIVIDUAL_INVESTOR.value,
                        (
                            ActiveRole
                            .PROFESSIONAL_INSTITUTIONAL_INVESTOR
                            .value
                        ),
                        MatchingAction.FIND_BUSINESS.value,
                        MatchingApplicationStatus.SUBMITTED.value,

                        limit,
                    ),
                )

                rows = cursor.fetchall()

                return [
                    self._row_to_record(row)
                    for row in rows
                ]

        finally:
            conn.close()


    def update_status(
        self,
        *,
        application_id: int,
        status: MatchingApplicationStatus,
    ) -> MatchingApplicationRecord:
        """
        Update the lifecycle status of one Matching application.

        This repository performs persistence only.
        The caller is responsible for determining whether the
        requested lifecycle transition is valid.
        """

        self._validate_application_id(
            application_id
        )

        if not isinstance(
            status,
            MatchingApplicationStatus,
        ):
            raise TypeError(
                "status must be a MatchingApplicationStatus."
            )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE matching_applications
                    SET
                        status = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = %s
                    """,
                    (
                        status.value,
                        application_id,
                    ),
                )

                if cursor.rowcount != 1:
                    raise RuntimeError(
                        "Matching application status update "
                        "did not affect exactly one row."
                    )

            conn.commit()

            record = self.get_by_id(
                application_id
            )

            if record is None:
                raise RuntimeError(
                    "Matching application status was updated "
                    "but the application could not be retrieved."
                )

            return record

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()


    # ========================================================
    # PATH E CANDIDATE DISCOVERY
    # Investor -> Founder / Entrepreneur
    # ========================================================

    def list_latest_submitted_founder_candidates(
        self,
        *,
        limit: int = 100,
    ) -> tuple[MatchingApplicationRecord, ...]:
        """
        Return the latest scoreable Founder candidate application
        for each Founder Profile.

        Path E candidate contract:

            active_role      = FOUNDER_ENTREPRENEUR
            matching_action  = SEEK_INVESTMENT
            status           = SUBMITTED
            founder_profile  = required

        Exactly one latest submitted application is returned per
        Founder Profile.

        This method performs candidate discovery only.
        It does not calculate Compatibility or Match Score.
        """

        self._validate_positive_integer(
            "limit",
            limit,
        )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT
                        a.id,
                        a.user_id,
                        a.business_profile_id,
                        a.investor_profile_id,
                        a.founder_profile_id,
                        a.active_role,
                        a.matching_action,
                        a.status,
                        a.created_at,
                        a.updated_at
                    FROM matching_applications AS a
                    WHERE
                        a.founder_profile_id IS NOT NULL
                        AND a.active_role = %s
                        AND a.matching_action = %s
                        AND a.status = %s
                        AND a.id = (
                            SELECT a2.id
                            FROM matching_applications AS a2
                            WHERE
                                a2.founder_profile_id
                                    = a.founder_profile_id
                                AND a2.active_role = %s
                                AND a2.matching_action = %s
                                AND a2.status = %s
                            ORDER BY
                                a2.updated_at DESC,
                                a2.id DESC
                            LIMIT 1
                        )
                    ORDER BY
                        a.updated_at DESC,
                        a.id DESC
                    LIMIT %s
                    """,
                    (
                        ActiveRole
                        .FOUNDER_ENTREPRENEUR
                        .value,

                        MatchingAction
                        .SEEK_INVESTMENT
                        .value,

                        MatchingApplicationStatus
                        .SUBMITTED
                        .value,

                        ActiveRole
                        .FOUNDER_ENTREPRENEUR
                        .value,

                        MatchingAction
                        .SEEK_INVESTMENT
                        .value,

                        MatchingApplicationStatus
                        .SUBMITTED
                        .value,

                        limit,
                    ),
                )

                rows = cursor.fetchall()

                return tuple(
                    self._row_to_record(row)
                    for row in rows
                )

        finally:
            conn.close()


    # ========================================================
    # PATH F CANDIDATE DISCOVERY
    # Founder / Entrepreneur -> Investor
    # ========================================================

    def list_latest_submitted_investors_for_founders(
        self,
        *,
        limit: int = 100,
    ) -> tuple[MatchingApplicationRecord, ...]:
        """
        Return the latest scoreable Investor candidate application
        for each Investor Profile seeking Founder opportunities.

        Path F candidate contract:

            active_role IN:
                INDIVIDUAL_INVESTOR
                PROFESSIONAL_INSTITUTIONAL_INVESTOR

            matching_action = FIND_FOUNDER
            status          = SUBMITTED
            investor_profile = required

        Exactly one latest submitted FIND_FOUNDER application is
        returned per Investor Profile.

        This method performs candidate discovery only.
        It does not calculate Compatibility or Match Score.
        """

        self._validate_positive_integer(
            "limit",
            limit,
        )

        conn = self._connection_factory()

        try:
            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT
                        a.id,
                        a.user_id,
                        a.business_profile_id,
                        a.investor_profile_id,
                        a.founder_profile_id,
                        a.active_role,
                        a.matching_action,
                        a.status,
                        a.created_at,
                        a.updated_at
                    FROM matching_applications AS a
                    WHERE
                        a.investor_profile_id IS NOT NULL
                        AND a.active_role IN (%s, %s)
                        AND a.matching_action = %s
                        AND a.status = %s
                        AND a.id = (
                            SELECT a2.id
                            FROM matching_applications AS a2
                            WHERE
                                a2.investor_profile_id
                                    = a.investor_profile_id
                                AND a2.active_role IN (%s, %s)
                                AND a2.matching_action = %s
                                AND a2.status = %s
                            ORDER BY
                                a2.updated_at DESC,
                                a2.id DESC
                            LIMIT 1
                        )
                    ORDER BY
                        a.updated_at DESC,
                        a.id DESC
                    LIMIT %s
                    """,
                    (
                        ActiveRole
                        .INDIVIDUAL_INVESTOR
                        .value,

                        ActiveRole
                        .PROFESSIONAL_INSTITUTIONAL_INVESTOR
                        .value,

                        MatchingAction
                        .FIND_FOUNDER
                        .value,

                        MatchingApplicationStatus
                        .SUBMITTED
                        .value,

                        ActiveRole
                        .INDIVIDUAL_INVESTOR
                        .value,

                        ActiveRole
                        .PROFESSIONAL_INSTITUTIONAL_INVESTOR
                        .value,

                        MatchingAction
                        .FIND_FOUNDER
                        .value,

                        MatchingApplicationStatus
                        .SUBMITTED
                        .value,

                        limit,
                    ),
                )

                rows = cursor.fetchall()

                return tuple(
                    self._row_to_record(row)
                    for row in rows
                )

        finally:
            conn.close()


    @staticmethod
    def _row_to_record(
        row: dict,
    ) -> MatchingApplicationRecord:
        """
        Convert one database row into the canonical domain record.
        """

        return MatchingApplicationRecord(
            application_id=int(row["id"]),
            user_id=int(row["user_id"]),

            business_profile_id=(
                int(row["business_profile_id"])
                if row["business_profile_id"] is not None
                else None
            ),

            investor_profile_id=(
                int(row["investor_profile_id"])
                if row["investor_profile_id"] is not None
                else None
            ),

            founder_profile_id=(
                int(row["founder_profile_id"])
                if row["founder_profile_id"] is not None
                else None
            ),

            active_role=ActiveRole(
                row["active_role"]
            ),

            matching_action=MatchingAction(
                row["matching_action"]
            ),

            status=MatchingApplicationStatus(
                row["status"]
            ),

            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def _validate_application_id(
        application_id: int,
    ) -> None:

        MatchingApplicationRepository._validate_positive_integer(
            "application_id",
            application_id,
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