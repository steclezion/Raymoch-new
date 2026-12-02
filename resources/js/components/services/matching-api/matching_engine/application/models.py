from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional

from matching_engine.access import (
    ActiveRole,
    MatchingAction,
)


class MatchingApplicationStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class MatchingApplicationCreateRequest:
    """
    Request to open a Matching application after the
    account-access gate has already been resolved.

    The active role and action must still be validated
    against MatchingAccessService before persistence.
    """

    user_id: int
    active_role: ActiveRole
    matching_action: MatchingAction

    business_profile_id: Optional[int] = None
    investor_profile_id: Optional[int] = None
    founder_profile_id: Optional[int] = None


@dataclass(frozen=True)
class MatchingApplicationRecord:
    """
    Persisted parent Matching application.

    This record identifies the matching session/application
    but intentionally contains no role-specific matching
    attributes such as capital requested, ticket range,
    sectors, geography, instruments, or objectives.
    """

    application_id: int
    user_id: int

    business_profile_id: Optional[int]
    investor_profile_id: Optional[int]
    founder_profile_id: Optional[int]

    active_role: ActiveRole
    matching_action: MatchingAction
    status: MatchingApplicationStatus

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None




"""

Matching Application Domain Models
==================================

Purpose
-------
This module defines the canonical Python contracts used to represent a
Matching application after a user has passed the upstream account-access
gate and selected an allowed Matching action.

The objects in this module answer:

    - Who is opening the Matching application?
    - Which profile is active?
    - In which economic role is the participant acting?
    - Which Matching action initiated the application?
    - What is the lifecycle state of the application?

Current responsibility
----------------------
This module currently defines:

    MatchingApplicationStatus
        Lifecycle state of the parent Matching application.

    MatchingApplicationCreateRequest
        The request contract used when opening a new application.

    MatchingApplicationRecord
        The persisted parent-application representation returned after
        repository storage.

Architectural boundary
----------------------
These models deliberately do NOT contain the actual Matching inputs.

For example, this module does not currently store:

    Business-side inputs:
        - capital requested
        - funding purpose
        - use of funds
        - accepted instruments
        - current funding objectives

    Investor-side inputs:
        - investment mandate
        - ticket range
        - sector preferences
        - geographic preferences
        - target stages
        - supported instruments
        - investment objectives
        - restrictions

    Founder-side inputs:
        - venture concept
        - proposed sector
        - intended market
        - venture stage
        - requested capital
        - intended use of capital
        - proposed instruments

Those values belong to later role-specific Matching UI input contracts and
their associated persistence layer.

Also not performed here
-----------------------
This module does not:

    - query MySQL;
    - create or update database records;
    - authenticate users;
    - decide account access;
    - determine whether an action is allowed;
    - calculate compatibility;
    - calculate Trust;
    - calculate Historical or Adaptive Evidence;
    - invoke E1 or E2;
    - calculate a Match Score.

Those responsibilities remain in their respective services and layers.

Intended flow
-------------
    MatchingAccessService
        -> allowed Matching action selected
        -> MatchingApplicationCreateRequest
        -> MatchingApplicationService
        -> MatchingApplicationRepository
        -> matching_applications
        -> role-specific Matching input collection
        -> Inference Layer
        -> E1
        -> E2
        -> Matching Engine

This separation keeps application identity and lifecycle state distinct from
the substantive data used to calculate a Match.
"""






