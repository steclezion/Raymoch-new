"""
Founder / Investor Population Runtime
=====================================

Population orchestration for:

    Path E:
        Investor -> Founder / Entrepreneur

    Path F:
        Founder / Entrepreneur -> Investor

This module does NOT calculate Matching mathematics.

Candidate discovery is owned by MatchingApplicationRepository.

Pairwise scoring is owned by:

    execute_live_path_e(...)
    execute_live_path_f(...)

This runtime only:

    - validates the evaluator;
    - discovers current candidate applications;
    - executes each pair independently;
    - preserves MatchResult;
    - ranks by directional_score DESC;
    - exposes Top 5 / Suggested 5;
    - preserves failures separately.
"""

from __future__ import annotations

from contextlib import redirect_stdout
from dataclasses import dataclass
from datetime import datetime, timezone
from io import StringIO
from typing import Callable


from infrastructure.repositories.matching_application_repository import (
    MatchingApplicationRepository,
)

from matching_engine.access import (
    ActiveRole,
    MatchingAction,
)

from matching_engine.application.models import (
    MatchingApplicationRecord,
    MatchingApplicationStatus,
)

from matching_engine.integration.execution_runtime import (
    DirectionalRuntimeResult,
)

from matching_engine.integration.path_e_runtime import (
    execute_live_path_e,
)

from matching_engine.integration.path_f_runtime import (
    execute_live_path_f,
)

from matching_engine.output import (
    MatchResult,
)


# ============================================================
# CONSTANTS
# ============================================================

TOP_MATCH_LIMIT = 5

SUGGESTED_MATCH_LIMIT = 5

DEFAULT_CANDIDATE_LIMIT = 10_000


# ============================================================
# ERRORS
# ============================================================

class FounderPopulationRuntimeError(
    RuntimeError
):
    pass


class FounderPopulationInputError(
    FounderPopulationRuntimeError
):
    pass


class FounderPopulationEvaluatorError(
    FounderPopulationRuntimeError
):
    pass


# ============================================================
# CANDIDATE FAILURE
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class FounderPopulationCandidateFailure:

    candidate_application_id: int

    candidate_profile_id: int | None

    candidate_profile_kind: str

    error_type: str

    error_message: str


# ============================================================
# SCORED CANDIDATE
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class FounderPopulationScoredCandidate:

    candidate_application_id: int

    candidate_profile_id: int

    candidate_profile_kind: str

    match_result: MatchResult

    @property
    def directional_score(
        self,
    ) -> float:

        return float(
            self.match_result.directional_score
        )

    @property
    def treatment_qualified(
        self,
    ) -> bool:

        return bool(
            self.match_result
            .directional_treatment_qualified
        )


# ============================================================
# RANKED MATCH
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class FounderRankedPopulationMatch:

    rank: int

    candidate_application_id: int

    candidate_profile_id: int

    candidate_profile_kind: str

    match_result: MatchResult

    @property
    def directional_score(
        self,
    ) -> float:

        return float(
            self.match_result.directional_score
        )

    @property
    def match_band_label(
        self,
    ) -> str:

        return (
            self.match_result
            .match_band
            .label
        )

    @property
    def match_band_id(
        self,
    ) -> str:

        return (
            self.match_result
            .match_band
            .band_id
        )


# ============================================================
# POPULATION RESULT
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class FounderPopulationMatchingResult:

    execution_path: str

    evaluator_application_id: int

    evaluator_profile_id: int

    evaluator_profile_kind: str

    candidate_limit: int

    discovered_candidate_count: int

    scored_candidate_count: int

    qualified_candidate_count: int

    unqualified_candidate_count: int

    failed_candidate_count: int

    scored_candidates: tuple[
        FounderPopulationScoredCandidate,
        ...,
    ]

    ranked_matches: tuple[
        FounderRankedPopulationMatch,
        ...,
    ]

    top_matches: tuple[
        FounderRankedPopulationMatch,
        ...,
    ]

    suggested_matches: tuple[
        FounderRankedPopulationMatch,
        ...,
    ]

    failures: tuple[
        FounderPopulationCandidateFailure,
        ...,
    ]

    calculated_at: datetime

    @property
    def has_top_matches(
        self,
    ) -> bool:

        return bool(
            self.top_matches
        )

    @property
    def has_suggested_matches(
        self,
    ) -> bool:

        return bool(
            self.suggested_matches
        )

    @property
    def recommendation_count(
        self,
    ) -> int:

        return (
            len(self.top_matches)
            + len(self.suggested_matches)
        )


# ============================================================
# RUNTIME
# ============================================================

class FounderPopulationMatchingRuntime:

    def __init__(
        self,
        *,
        application_repository: (
            MatchingApplicationRepository | None
        ) = None,

        path_e_executor: Callable[
            ...,
            DirectionalRuntimeResult,
        ] = execute_live_path_e,

        path_f_executor: Callable[
            ...,
            DirectionalRuntimeResult,
        ] = execute_live_path_f,
    ) -> None:

        self._application_repository = (
            application_repository
            if application_repository is not None
            else MatchingApplicationRepository()
        )

        self._path_e_executor = (
            path_e_executor
        )

        self._path_f_executor = (
            path_f_executor
        )

    # ========================================================
    # PATH E POPULATION
    # Investor -> Founder
    # ========================================================

    def execute_path_e(
        self,
        *,
        evaluator_application_id: int,
        candidate_limit: int = (
            DEFAULT_CANDIDATE_LIMIT
        ),
        fail_fast: bool = False,
        suppress_pairwise_stdout: bool = True,
    ) -> FounderPopulationMatchingResult:

        self._validate_positive_integer(
            name="evaluator_application_id",
            value=evaluator_application_id,
        )

        self._validate_positive_integer(
            name="candidate_limit",
            value=candidate_limit,
        )

        evaluator = (
            self._load_path_e_evaluator(
                evaluator_application_id
            )
        )

        investor_id = (
            evaluator.investor_profile_id
        )

        if investor_id is None:
            raise FounderPopulationEvaluatorError(
                "Path E evaluator contains no "
                "Investor Profile."
            )

        candidates = (
            self._application_repository
            .list_latest_submitted_founder_candidates(
                limit=candidate_limit,
            )
        )

        scored: list[
            FounderPopulationScoredCandidate
        ] = []

        failures: list[
            FounderPopulationCandidateFailure
        ] = []

        for candidate in candidates:

            candidate_application_id = (
                candidate.application_id
            )

            founder_id = (
                candidate.founder_profile_id
            )

            if founder_id is None:

                failure = (
                    FounderPopulationCandidateFailure(
                        candidate_application_id=(
                            candidate_application_id
                        ),
                        candidate_profile_id=None,
                        candidate_profile_kind=(
                            "founder"
                        ),
                        error_type=(
                            "CandidateIdentityError"
                        ),
                        error_message=(
                            "Founder candidate contains no "
                            "Founder Profile."
                        ),
                    )
                )

                if fail_fast:
                    raise FounderPopulationRuntimeError(
                        failure.error_message
                    )

                failures.append(
                    failure
                )

                continue

            try:

                runtime = (
                    self._execute_path_e_pair(
                        evaluator_application_id=(
                            evaluator_application_id
                        ),
                        candidate_application_id=(
                            candidate_application_id
                        ),
                        investor_id=(
                            investor_id
                        ),
                        suppress_stdout=(
                            suppress_pairwise_stdout
                        ),
                    )
                )

                scored.append(
                    FounderPopulationScoredCandidate(
                        candidate_application_id=(
                            candidate_application_id
                        ),
                        candidate_profile_id=(
                            founder_id
                        ),
                        candidate_profile_kind=(
                            "founder"
                        ),
                        match_result=(
                            runtime.trace.result
                        ),
                    )
                )

            except Exception as exc:

                if fail_fast:
                    raise

                failures.append(
                    FounderPopulationCandidateFailure(
                        candidate_application_id=(
                            candidate_application_id
                        ),
                        candidate_profile_id=(
                            founder_id
                        ),
                        candidate_profile_kind=(
                            "founder"
                        ),
                        error_type=(
                            type(exc).__name__
                        ),
                        error_message=str(
                            exc
                        ),
                    )
                )

        return self._build_result(
            execution_path="E",
            evaluator_application_id=(
                evaluator_application_id
            ),
            evaluator_profile_id=(
                investor_id
            ),
            evaluator_profile_kind=(
                "investor"
            ),
            candidate_limit=(
                candidate_limit
            ),
            discovered_candidate_count=(
                len(candidates)
            ),
            scored=scored,
            failures=failures,
        )

    # ========================================================
    # PATH F POPULATION
    # Founder -> Investor
    # ========================================================

    def execute_path_f(
        self,
        *,
        evaluator_application_id: int,
        candidate_limit: int = (
            DEFAULT_CANDIDATE_LIMIT
        ),
        fail_fast: bool = False,
        suppress_pairwise_stdout: bool = True,
    ) -> FounderPopulationMatchingResult:

        self._validate_positive_integer(
            name="evaluator_application_id",
            value=evaluator_application_id,
        )

        self._validate_positive_integer(
            name="candidate_limit",
            value=candidate_limit,
        )

        evaluator = (
            self._load_path_f_evaluator(
                evaluator_application_id
            )
        )

        founder_id = (
            evaluator.founder_profile_id
        )

        if founder_id is None:
            raise FounderPopulationEvaluatorError(
                "Path F evaluator contains no "
                "Founder Profile."
            )

        candidates = (
            self._application_repository
            .list_latest_submitted_investors_for_founders(
                limit=candidate_limit,
            )
        )

        scored: list[
            FounderPopulationScoredCandidate
        ] = []

        failures: list[
            FounderPopulationCandidateFailure
        ] = []

        for candidate in candidates:

            candidate_application_id = (
                candidate.application_id
            )

            investor_id = (
                candidate.investor_profile_id
            )

            if investor_id is None:

                failure = (
                    FounderPopulationCandidateFailure(
                        candidate_application_id=(
                            candidate_application_id
                        ),
                        candidate_profile_id=None,
                        candidate_profile_kind=(
                            "investor"
                        ),
                        error_type=(
                            "CandidateIdentityError"
                        ),
                        error_message=(
                            "Investor candidate contains no "
                            "Investor Profile."
                        ),
                    )
                )

                if fail_fast:
                    raise FounderPopulationRuntimeError(
                        failure.error_message
                    )

                failures.append(
                    failure
                )

                continue

            try:

                runtime = (
                    self._execute_path_f_pair(
                        evaluator_application_id=(
                            evaluator_application_id
                        ),
                        candidate_application_id=(
                            candidate_application_id
                        ),
                        investor_id=(
                            investor_id
                        ),
                        suppress_stdout=(
                            suppress_pairwise_stdout
                        ),
                    )
                )

                scored.append(
                    FounderPopulationScoredCandidate(
                        candidate_application_id=(
                            candidate_application_id
                        ),
                        candidate_profile_id=(
                            investor_id
                        ),
                        candidate_profile_kind=(
                            "investor"
                        ),
                        match_result=(
                            runtime.trace.result
                        ),
                    )
                )

            except Exception as exc:

                if fail_fast:
                    raise

                failures.append(
                    FounderPopulationCandidateFailure(
                        candidate_application_id=(
                            candidate_application_id
                        ),
                        candidate_profile_id=(
                            investor_id
                        ),
                        candidate_profile_kind=(
                            "investor"
                        ),
                        error_type=(
                            type(exc).__name__
                        ),
                        error_message=str(
                            exc
                        ),
                    )
                )

        return self._build_result(
            execution_path="F",
            evaluator_application_id=(
                evaluator_application_id
            ),
            evaluator_profile_id=(
                founder_id
            ),
            evaluator_profile_kind=(
                "founder"
            ),
            candidate_limit=(
                candidate_limit
            ),
            discovered_candidate_count=(
                len(candidates)
            ),
            scored=scored,
            failures=failures,
        )

    # ========================================================
    # PATH E EVALUATOR
    # ========================================================

    def _load_path_e_evaluator(
        self,
        evaluator_application_id: int,
    ) -> MatchingApplicationRecord:

        evaluator = (
            self._application_repository
            .get_by_id(
                evaluator_application_id
            )
        )

        if evaluator is None:
            raise FounderPopulationEvaluatorError(
                "Path E evaluator application "
                f"{evaluator_application_id} "
                "does not exist."
            )

        if evaluator.active_role not in {
            ActiveRole.INDIVIDUAL_INVESTOR,
            ActiveRole.PROFESSIONAL_INSTITUTIONAL_INVESTOR,
        }:
            raise FounderPopulationEvaluatorError(
                "Path E population requires an "
                "Investor evaluator."
            )

        if (
            evaluator.matching_action
            != MatchingAction.FIND_FOUNDER
        ):
            raise FounderPopulationEvaluatorError(
                "Path E evaluator must use "
                "FIND_FOUNDER."
            )

        if (
            evaluator.status
            != MatchingApplicationStatus.SUBMITTED
        ):
            raise FounderPopulationEvaluatorError(
                "Path E evaluator must be SUBMITTED."
            )

        return evaluator

    # ========================================================
    # PATH F EVALUATOR
    # ========================================================

    def _load_path_f_evaluator(
        self,
        evaluator_application_id: int,
    ) -> MatchingApplicationRecord:

        evaluator = (
            self._application_repository
            .get_by_id(
                evaluator_application_id
            )
        )

        if evaluator is None:
            raise FounderPopulationEvaluatorError(
                "Path F evaluator application "
                f"{evaluator_application_id} "
                "does not exist."
            )

        if (
            evaluator.active_role
            != ActiveRole.FOUNDER_ENTREPRENEUR
        ):
            raise FounderPopulationEvaluatorError(
                "Path F population requires a "
                "Founder / Entrepreneur evaluator."
            )

        if (
            evaluator.matching_action
            != MatchingAction.FIND_INVESTOR
        ):
            raise FounderPopulationEvaluatorError(
                "Path F evaluator must use "
                "FIND_INVESTOR."
            )

        if (
            evaluator.status
            != MatchingApplicationStatus.SUBMITTED
        ):
            raise FounderPopulationEvaluatorError(
                "Path F evaluator must be SUBMITTED."
            )

        return evaluator

    # ========================================================
    # PAIRWISE E
    # ========================================================

    def _execute_path_e_pair(
        self,
        *,
        evaluator_application_id: int,
        candidate_application_id: int,
        investor_id: int,
        suppress_stdout: bool,
    ) -> DirectionalRuntimeResult:

        if not suppress_stdout:

            return self._path_e_executor(
                evaluator_application_id=(
                    evaluator_application_id
                ),
                candidate_application_id=(
                    candidate_application_id
                ),
                investor_id=(
                    investor_id
                ),
            )

        with redirect_stdout(
            StringIO()
        ):

            return self._path_e_executor(
                evaluator_application_id=(
                    evaluator_application_id
                ),
                candidate_application_id=(
                    candidate_application_id
                ),
                investor_id=(
                    investor_id
                ),
            )

    # ========================================================
    # PAIRWISE F
    # ========================================================

    def _execute_path_f_pair(
        self,
        *,
        evaluator_application_id: int,
        candidate_application_id: int,
        investor_id: int,
        suppress_stdout: bool,
    ) -> DirectionalRuntimeResult:

        if not suppress_stdout:

            return self._path_f_executor(
                evaluator_application_id=(
                    evaluator_application_id
                ),
                candidate_application_id=(
                    candidate_application_id
                ),
                investor_id=(
                    investor_id
                ),
            )

        with redirect_stdout(
            StringIO()
        ):

            return self._path_f_executor(
                evaluator_application_id=(
                    evaluator_application_id
                ),
                candidate_application_id=(
                    candidate_application_id
                ),
                investor_id=(
                    investor_id
                ),
            )

    # ========================================================
    # RESULT / RANKING
    # ========================================================

    @staticmethod
    def _build_result(
        *,
        execution_path: str,
        evaluator_application_id: int,
        evaluator_profile_id: int,
        evaluator_profile_kind: str,
        candidate_limit: int,
        discovered_candidate_count: int,
        scored: list[
            FounderPopulationScoredCandidate
        ],
        failures: list[
            FounderPopulationCandidateFailure
        ],
    ) -> FounderPopulationMatchingResult:

        ordered = tuple(
            sorted(
                scored,
                key=lambda item: (
                    -item.directional_score,
                    item.candidate_application_id,
                ),
            )
        )

        ranked = tuple(
            FounderRankedPopulationMatch(
                rank=index,
                candidate_application_id=(
                    candidate
                    .candidate_application_id
                ),
                candidate_profile_id=(
                    candidate
                    .candidate_profile_id
                ),
                candidate_profile_kind=(
                    candidate
                    .candidate_profile_kind
                ),
                match_result=(
                    candidate.match_result
                ),
            )
            for index, candidate
            in enumerate(
                ordered,
                start=1,
            )
        )

        # ----------------------------------------------------
        # Recommendation eligibility
        # ----------------------------------------------------
        #
        # ranked_matches preserves every successfully scored
        # candidate.
        #
        # Recommendation surfaces contain only candidates that
        # passed the authoritative S14 directional treatment
        # qualification.
        #
        # No score, band, or rank is modified here.
        # ----------------------------------------------------

        qualified_ranked = tuple(
            match
            for match in ranked
            if (
                match.match_result
                .directional_treatment_qualified
            )
        )

        top_matches = (
            qualified_ranked[
                :TOP_MATCH_LIMIT
            ]
        )

        suggested_matches = (
            qualified_ranked[
                TOP_MATCH_LIMIT:
                TOP_MATCH_LIMIT
                + SUGGESTED_MATCH_LIMIT
            ]
        )

        qualified_count = len(
            qualified_ranked
        )

        scored_count = len(
            ordered
        )

        return (
            FounderPopulationMatchingResult(
                execution_path=(
                    execution_path
                ),
                evaluator_application_id=(
                    evaluator_application_id
                ),
                evaluator_profile_id=(
                    evaluator_profile_id
                ),
                evaluator_profile_kind=(
                    evaluator_profile_kind
                ),
                candidate_limit=(
                    candidate_limit
                ),
                discovered_candidate_count=(
                    discovered_candidate_count
                ),
                scored_candidate_count=(
                    scored_count
                ),
                qualified_candidate_count=(
                    qualified_count
                ),
                unqualified_candidate_count=(
                    scored_count
                    - qualified_count
                ),
                failed_candidate_count=(
                    len(failures)
                ),
                scored_candidates=(
                    ordered
                ),
                ranked_matches=(
                    ranked
                ),
                top_matches=(
                    top_matches
                ),
                suggested_matches=(
                    suggested_matches
                ),
                failures=tuple(
                    failures
                ),
                calculated_at=(
                    datetime.now(
                        timezone.utc
                    )
                ),
            )
        )

    # ========================================================
    # VALIDATION
    # ========================================================

    @staticmethod
    def _validate_positive_integer(
        *,
        name: str,
        value: int,
    ) -> None:

        if (
            isinstance(value, bool)
            or not isinstance(value, int)
            or value <= 0
        ):
            raise FounderPopulationInputError(
                f"{name} must be a positive integer."
            )


# ============================================================
# DEFAULT RUNTIME
# ============================================================

DEFAULT_FOUNDER_POPULATION_MATCHING_RUNTIME = (
    FounderPopulationMatchingRuntime()
)


# ============================================================
# CONVENIENCE FUNCTIONS
# ============================================================

def execute_population_path_e(
    *,
    evaluator_application_id: int,
    candidate_limit: int = (
        DEFAULT_CANDIDATE_LIMIT
    ),
    fail_fast: bool = False,
    suppress_pairwise_stdout: bool = True,
) -> FounderPopulationMatchingResult:

    return (
        DEFAULT_FOUNDER_POPULATION_MATCHING_RUNTIME
        .execute_path_e(
            evaluator_application_id=(
                evaluator_application_id
            ),
            candidate_limit=(
                candidate_limit
            ),
            fail_fast=(
                fail_fast
            ),
            suppress_pairwise_stdout=(
                suppress_pairwise_stdout
            ),
        )
    )


def execute_population_path_f(
    *,
    evaluator_application_id: int,
    candidate_limit: int = (
        DEFAULT_CANDIDATE_LIMIT
    ),
    fail_fast: bool = False,
    suppress_pairwise_stdout: bool = True,
) -> FounderPopulationMatchingResult:

    return (
        DEFAULT_FOUNDER_POPULATION_MATCHING_RUNTIME
        .execute_path_f(
            evaluator_application_id=(
                evaluator_application_id
            ),
            candidate_limit=(
                candidate_limit
            ),
            fail_fast=(
                fail_fast
            ),
            suppress_pairwise_stdout=(
                suppress_pairwise_stdout
            ),
        )
    )


__all__ = [
    "TOP_MATCH_LIMIT",
    "SUGGESTED_MATCH_LIMIT",
    "DEFAULT_CANDIDATE_LIMIT",
    "FounderPopulationRuntimeError",
    "FounderPopulationInputError",
    "FounderPopulationEvaluatorError",
    "FounderPopulationCandidateFailure",
    "FounderPopulationScoredCandidate",
    "FounderRankedPopulationMatch",
    "FounderPopulationMatchingResult",
    "FounderPopulationMatchingRuntime",
    "DEFAULT_FOUNDER_POPULATION_MATCHING_RUNTIME",
    "execute_population_path_e",
    "execute_population_path_f",
]
