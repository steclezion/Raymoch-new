"""
Path B Population Runtime
=========================

Direction
---------
Professional / Institutional Investor -> Business

Purpose
-------
Execute the already-live Path B pairwise runtime across the
current population of submitted Business SEEK_INVESTMENT
candidates.

This module contains NO Matching mathematics.

Candidate discovery:
    MatchingApplicationRepository

Pairwise scoring:
    execute_live_path_b(...)

Population responsibilities:
    - validate evaluator;
    - discover latest Business candidates;
    - execute each candidate independently;
    - preserve candidate failures;
    - rank successful MatchResult objects;
    - expose recommendation surfaces containing only
      S14-qualified results.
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

from matching_engine.integration.path_b_runtime import (
    execute_live_path_b,
)

from matching_engine.output import (
    MatchResult,
)


# ============================================================
# CONSTANTS
# ============================================================

TOP_MATCH_LIMIT = 5

SUGGESTED_MATCH_LIMIT = 5


RELATED_MATCH_LIMIT = 5


RELATED_COMPATIBILITY_FLOOR = 50.0

DEFAULT_CANDIDATE_LIMIT = 10_000


# ============================================================
# ERRORS
# ============================================================

class PathBPopulationRuntimeError(
    RuntimeError
):
    pass


class PathBPopulationInputError(
    PathBPopulationRuntimeError
):
    pass


class PathBPopulationEvaluatorError(
    PathBPopulationRuntimeError
):
    pass


# ============================================================
# FAILED CANDIDATE
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class PathBPopulationCandidateFailure:

    candidate_application_id: int

    business_profile_id: int | None

    error_type: str

    error_message: str


# ============================================================
# SUCCESSFULLY SCORED CANDIDATE
# ============================================================

@dataclass(
    frozen=True,
    slots=True,
)
class PathBPopulationScoredCandidate:

    candidate_application_id: int

    business_profile_id: int

    compatibility_score: float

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
class PathBRankedPopulationMatch:

    rank: int

    candidate_application_id: int

    business_profile_id: int

    compatibility_score: float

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
class PathBRelatedPopulationMatch:
    """
    One S14-unqualified Business candidate surfaced through
    the Path B Related-Match fallback.

    Related rank is independent of authoritative
    Match-Score population rank.

    No Compatibility value, Match Score, Match Band,
    or S14 qualification state is modified.
    """

    related_rank: int

    population_rank: int

    candidate_application_id: int

    business_profile_id: int

    compatibility_score: float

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
    def treatment_qualified(
        self,
    ) -> bool:

        return bool(
            self.match_result
            .directional_treatment_qualified
        )


@dataclass(
    frozen=True,
    slots=True,
)
class PathBPopulationMatchingResult:

    evaluator_application_id: int

    investor_id: int

    candidate_limit: int

    discovered_candidate_count: int

    scored_candidate_count: int

    qualified_candidate_count: int

    unqualified_candidate_count: int

    failed_candidate_count: int

    scored_candidates: tuple[
        PathBPopulationScoredCandidate,
        ...,
    ]

    ranked_matches: tuple[
        PathBRankedPopulationMatch,
        ...,
    ]

    top_matches: tuple[
        PathBRankedPopulationMatch,
        ...,
    ]

    suggested_matches: tuple[
        PathBRankedPopulationMatch,
        ...,
    ]


    related_matches: tuple[
        PathBRelatedPopulationMatch,
        ...,
    ]

    failures: tuple[
        PathBPopulationCandidateFailure,
        ...,
    ]

    calculated_at: datetime

    @property
    def has_related_matches(
        self,
    ) -> bool:

        return bool(
            self.related_matches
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

class PathBPopulationMatchingRuntime:

    def __init__(
        self,
        *,
        application_repository: (
            MatchingApplicationRepository | None
        ) = None,

        path_b_executor: Callable[
            ...,
            DirectionalRuntimeResult,
        ] = execute_live_path_b,
    ) -> None:

        self._application_repository = (
            application_repository
            if application_repository is not None
            else MatchingApplicationRepository()
        )

        self._path_b_executor = (
            path_b_executor
        )

    # ========================================================
    # PUBLIC EXECUTION
    # ========================================================

    def execute(
        self,
        *,
        evaluator_application_id: int,
        candidate_limit: int = (
            DEFAULT_CANDIDATE_LIMIT
        ),
        fail_fast: bool = False,
        suppress_pairwise_stdout: bool = True,
    ) -> PathBPopulationMatchingResult:

        self._validate_positive_integer(
            name="evaluator_application_id",
            value=evaluator_application_id,
        )

        self._validate_positive_integer(
            name="candidate_limit",
            value=candidate_limit,
        )

        evaluator = (
            self._load_and_validate_evaluator(
                evaluator_application_id
            )
        )

        investor_id = (
            evaluator.investor_profile_id
        )

        if investor_id is None:
            raise PathBPopulationEvaluatorError(
                "Path B evaluator contains no "
                "Investor Profile."
            )

        # ----------------------------------------------------
        # Candidate discovery
        # ----------------------------------------------------

        candidates = (
            self._application_repository
            .list_latest_submitted_business_candidates(
                limit=candidate_limit,
            )
        )

        scored: list[
            PathBPopulationScoredCandidate
        ] = []

        failures: list[
            PathBPopulationCandidateFailure
        ] = []

        # ----------------------------------------------------
        # Pairwise execution
        # ----------------------------------------------------

        for candidate in candidates:

            candidate_application_id = (
                candidate.application_id
            )

            business_profile_id = (
                candidate.business_profile_id
            )

            if business_profile_id is None:

                failure = (
                    PathBPopulationCandidateFailure(
                        candidate_application_id=(
                            candidate_application_id
                        ),
                        business_profile_id=None,
                        error_type=(
                            "CandidateIdentityError"
                        ),
                        error_message=(
                            "Business candidate contains no "
                            "Business Profile."
                        ),
                    )
                )

                if fail_fast:
                    raise PathBPopulationRuntimeError(
                        failure.error_message
                    )

                failures.append(
                    failure
                )

                continue

            try:

                runtime = (
                    self._execute_pairwise(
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

                compatibility = (
                    runtime
                    .execution_request
                    .components
                    .compatibility
                )

                if (
                    compatibility is None
                    or compatibility.value is None
                ):
                    raise RuntimeError(
                        "Successful Path B execution did not "
                        "preserve an available Compatibility "
                        "value."
                    )

                compatibility_score = float(
                    compatibility.value
                )


                scored.append(
                    PathBPopulationScoredCandidate(
                        candidate_application_id=(
                            candidate_application_id
                        ),
                        business_profile_id=(
                            business_profile_id
                        ),

                        compatibility_score=(
                            compatibility_score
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
                    PathBPopulationCandidateFailure(
                        candidate_application_id=(
                            candidate_application_id
                        ),
                        business_profile_id=(
                            business_profile_id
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
            evaluator_application_id=(
                evaluator_application_id
            ),
            investor_id=(
                investor_id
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
    # EVALUATOR VALIDATION
    # ========================================================

    def _load_and_validate_evaluator(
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
            raise PathBPopulationEvaluatorError(
                "Path B evaluator application "
                f"{evaluator_application_id} "
                "does not exist."
            )

        if (
            evaluator.active_role
            != ActiveRole
            .PROFESSIONAL_INSTITUTIONAL_INVESTOR
        ):
            raise PathBPopulationEvaluatorError(
                "Path B population requires a "
                "Professional / Institutional "
                "Investor evaluator."
            )

        if (
            evaluator.matching_action
            != MatchingAction.FIND_BUSINESS
        ):
            raise PathBPopulationEvaluatorError(
                "Path B evaluator must use "
                "FIND_BUSINESS."
            )

        if (
            evaluator.status
            != MatchingApplicationStatus.SUBMITTED
        ):
            raise PathBPopulationEvaluatorError(
                "Path B evaluator must be SUBMITTED."
            )

        if evaluator.investor_profile_id is None:
            raise PathBPopulationEvaluatorError(
                "Path B evaluator does not contain "
                "an Investor Profile."
            )

        return evaluator

    # ========================================================
    # PAIRWISE EXECUTION
    # ========================================================

    def _execute_pairwise(
        self,
        *,
        evaluator_application_id: int,
        candidate_application_id: int,
        investor_id: int,
        suppress_stdout: bool,
    ) -> DirectionalRuntimeResult:

        if not suppress_stdout:

            return self._path_b_executor(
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

            return self._path_b_executor(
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
        evaluator_application_id: int,
        investor_id: int,
        candidate_limit: int,
        discovered_candidate_count: int,
        scored: list[
            PathBPopulationScoredCandidate
        ],
        failures: list[
            PathBPopulationCandidateFailure
        ],
    ) -> PathBPopulationMatchingResult:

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
            PathBRankedPopulationMatch(
                rank=index,
                candidate_application_id=(
                    candidate
                    .candidate_application_id
                ),
                business_profile_id=(
                    candidate
                    .business_profile_id
                ),

                compatibility_score=(
                    candidate.compatibility_score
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
        # Recommendation surfaces
        # ----------------------------------------------------
        #
        # All successful scores remain in ranked_matches.
        #
        # Top / Suggested recommendations contain only
        # authoritative S14-qualified results.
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

        # ----------------------------------------------------
        # Related Matches
        # ----------------------------------------------------
        #
        # Fallback only:
        #
        #     activate when zero S14-qualified matches exist;
        #     admit only Compatibility >= 50;
        #     order by Compatibility DESC;
        #     Match Score DESC as first tie-break;
        #     application ID ASC as deterministic tie-break;
        #     cap at five.
        #
        # No score, band, Compatibility, or S14 state changes.
        # ----------------------------------------------------

        if qualified_ranked:

            related_matches = ()

        else:

            related_candidates = tuple(
                sorted(
                    (
                        match
                        for match
                        in ranked
                        if (
                            not (
                                match.match_result
                                .directional_treatment_qualified
                            )
                            and (
                                match.compatibility_score
                                >= RELATED_COMPATIBILITY_FLOOR
                            )
                        )
                    ),
                    key=lambda match: (
                        -match.compatibility_score,
                        -match.directional_score,
                        match.candidate_application_id,
                    ),
                )
            )

            related_matches = tuple(
                PathBRelatedPopulationMatch(
                    related_rank=index,
                    population_rank=(
                        match.rank
                    ),
                    candidate_application_id=(
                        match.candidate_application_id
                    ),
                    business_profile_id=(
                        match.business_profile_id
                    ),
                    compatibility_score=(
                        match.compatibility_score
                    ),
                    match_result=(
                        match.match_result
                    ),
                )
                for index, match
                in enumerate(
                    related_candidates[
                        :RELATED_MATCH_LIMIT
                    ],
                    start=1,
                )
            )


        scored_count = len(
            ordered
        )

        qualified_count = len(
            qualified_ranked
        )

        return (
            PathBPopulationMatchingResult(
                evaluator_application_id=(
                    evaluator_application_id
                ),
                investor_id=(
                    investor_id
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


                related_matches=(

                    related_matches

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
            raise PathBPopulationInputError(
                f"{name} must be a positive integer."
            )


# ============================================================
# DEFAULT RUNTIME
# ============================================================

DEFAULT_PATH_B_POPULATION_MATCHING_RUNTIME = (
    PathBPopulationMatchingRuntime()
)


# ============================================================
# CONVENIENCE FUNCTION
# ============================================================

def execute_population_path_b(
    *,
    evaluator_application_id: int,
    candidate_limit: int = (
        DEFAULT_CANDIDATE_LIMIT
    ),
    fail_fast: bool = False,
    suppress_pairwise_stdout: bool = True,
) -> PathBPopulationMatchingResult:

    return (
        DEFAULT_PATH_B_POPULATION_MATCHING_RUNTIME
        .execute(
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
    "PathBPopulationRuntimeError",
    "PathBPopulationInputError",
    "PathBPopulationEvaluatorError",
    "PathBPopulationCandidateFailure",
    "PathBPopulationScoredCandidate",
    "PathBRankedPopulationMatch",
    "PathBPopulationMatchingResult",
    "PathBPopulationMatchingRuntime",
    "DEFAULT_PATH_B_POPULATION_MATCHING_RUNTIME",
    "execute_population_path_b",
]
