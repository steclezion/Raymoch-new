"""

Raymoch Matching Engine

=======================



Module:

    matching_engine.integration.population_runtime



Purpose:

    Orchestrate population-level Individual Investor -> Business

    matching around the already-validated live Path A pairwise runtime.



This module does NOT implement a new Matching Engine.



It discovers the current population of fully scoreable Business

candidates, executes the existing live Path A runtime independently for

each candidate, collects the resulting MatchResult objects, preserves the

existing S14 treatment-qualification state, ranks all successfully scored

results by the existing directional Match Score, and exposes:



    - Top 5 Matches;

    - Suggested 5 Matches;

    - Full Ranked List;

    - Full Scored Candidate diagnostics;

    - Per-candidate execution failures.



======================================================================

ARCHITECTURAL POSITION

======================================================================



    Investor FIND_BUSINESS application

                |

                v

    MatchingApplicationRepository

                |

                v

    Latest distinct submitted Business

    SEEK_INVESTMENT candidate applications

                |

                v

    execute_live_path_a(...)

        repeated independently

        for each candidate

                |

                v

    MatchResult x N

                |

                +-----------------------------+

                |                             |

                v                             v

    directional_score DESC        Preserve S14 qualification

                |                 as MatchResult state

                v

       Full Ranked Population

                |

                +-------------------+

                |                   |

                v                   v

            TOP 5              SUGGESTED 5

           ranks 1-5            ranks 6-10





======================================================================

IMPORTANT CANDIDATE BOUNDARY

======================================================================



The Raymoch `companies` table contains thousands of Business profiles.



However:



    discoverable company

        !=

    fully scoreable Path A investment candidate



The current Path A Compatibility configuration requires relational

features whose source state includes:



    - Sector Fit;

    - Geographic Fit;

    - Ticket Fit;

    - Objective Fit;

    - Instrument Fit;

    - Stage Fit.



Some Business-side source values are persistent company/profile

attributes.



Other source values are owned by the Business Matching application,

including capital request / ticket state, funding objective, and

accepted funding instruments.



The existing Compatibility policy intentionally does NOT silently

exclude unavailable applicable features.



Therefore this runtime MUST NOT:



    - fabricate Business SEEK_INVESTMENT applications;

    - fabricate Ticket source state;

    - fabricate Objective source state;

    - fabricate Instrument source state;

    - convert unavailable source data into numerical zero;

    - calculate a partial Compatibility score by silently removing

      required relational features.



For the current production boundary, the scoreable population is the

set returned by:



    MatchingApplicationRepository

        .list_latest_submitted_business_candidates(...)



That repository already guarantees:



    - Business role only;

    - SEEK_INVESTMENT action only;

    - SUBMITTED state only;

    - non-null Business profile;

    - latest application per Business profile;

    - deterministic candidate retrieval.





======================================================================

RANKING RULE

======================================================================



This module does NOT calculate a ranking score.



The Matching Engine remains authoritative for:



    MatchResult.directional_score



Ranking is simply:



    directional_score DESC



A deterministic candidate application ID tie-breaker is used only when

two candidates have exactly equal Match Scores.



The tie-breaker does NOT modify either Match Score.





======================================================================

QUALIFICATION PRESERVATION

======================================================================



The Matching Engine already performs S14 directional treatment

qualification.



This module preserves:



    MatchResult.directional_treatment_qualified



for every successfully scored candidate.



Treatment qualification does NOT determine whether a valid MatchResult

participates in population ranking.



Therefore:



    successfully scored candidate

        ->

    participates in directional_score ranking



independently of:



    directional_treatment_qualified



Qualification remains available for downstream treatment, routing,

introduction privileges, diagnostics, and future calibrated policy.



Accordingly:



    Ranking != Treatment Qualification



and:



    Weak Match != Failed Match



A candidate that successfully produces a valid MatchResult remains part

of the ranked population even when treatment_qualified=False.



======================================================================

OUTPUT GROUPS

======================================================================



Top Matches:

    overall ranks 1-5 among successfully scored candidates.



Suggested Matches:

    overall ranks 6-10 among successfully scored candidates.



Full Ranked List:

    every successfully scored candidate,

    ordered by directional_score descending.



Scored Candidates:

    every successfully executed candidate, preserving the original

    MatchResult and S14 treatment qualification state.



Failures:

    candidates that did not produce a MatchResult are retained

    separately with error type and message.



A failed or blocked candidate is NEVER assigned a synthetic score of

zero.



======================================================================

NON-RESPONSIBILITIES

======================================================================



This module does NOT:



    - authenticate the requesting user;

    - modify Business persistence;

    - modify Investor persistence;

    - create Matching applications;

    - calculate Compatibility;

    - calculate Trust / CTI;

    - reinterpret CTI verification;

    - calculate Historical Evidence;

    - calculate Predictive Evidence;

    - calculate Adaptive Evidence;

    - calculate Evidence Maturity;

    - modify E1;

    - modify E2;

    - modify S03 eligibility;

    - select Matching configuration;

    - calculate directional Match Scores;

    - calculate Match Confidence;

    - calculate Match Bands;

    - redefine S14 qualification;

    - calculate Mutual Fit;

    - alter MatchResult;

    - boost scores for UI placement;

    - introduce paid/commercial ranking weight;

    - manufacture missing candidate source state.





======================================================================

IMPLEMENTATION PLAN

======================================================================



    1. Validate evaluator application ID.

    2. Load the evaluator Matching application.

    3. Verify current Path A evaluator contract.

    4. Resolve Investor Profile ID.

    5. Discover latest distinct submitted Business candidates.

    6. Execute the existing live Path A runtime for each candidate.

    7. Collect successful MatchResult objects.

    8. Record candidate execution failures separately.

    9. Sort successfully scored candidates by Match Score.

   10. Build the complete ranked population.

   11. Slice Top ranks 1-5.

   12. Slice Suggested ranks 6-10.

   13. Compute qualification and failure diagnostics.

   14. Return ranking surfaces, diagnostics, and failures.



No Matching Engine mathematics are implemented in this file.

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



from matching_engine.integration.path_a_runtime import (

    execute_live_path_a,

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



class PopulationMatchingRuntimeError(

    RuntimeError

):

    """

    Base error for population-level Matching orchestration.

    """





class PopulationMatchingInputError(

    PopulationMatchingRuntimeError

):

    """

    Raised when the population runtime request itself is invalid.



    This is different from a single candidate failing during Path A

    execution.

    """





class PopulationMatchingEvaluatorError(

    PopulationMatchingRuntimeError

):

    """

    Raised when the evaluator application cannot satisfy the current

    Individual Investor -> Business Path A contract.

    """





# ============================================================

# CANDIDATE EXECUTION FAILURE

# ============================================================



@dataclass(

    frozen=True,

    slots=True,

)

class PopulationCandidateFailure:

    """

    One candidate that did not produce a MatchResult.



    Important:

        Failure does NOT imply Match Score = 0.



    A candidate execution that fails before S15 has no valid final

    MatchResult and therefore receives no synthetic ranking score.

    """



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

class PopulationScoredCandidate:

    """

    One Business candidate for which live Path A execution completed

    successfully and produced a MatchResult.



    The MatchResult remains authoritative.



    This wrapper exists only to preserve candidate-application identity

    alongside the engine result.

    """



    candidate_application_id: int



    business_profile_id: int

    compatibility_score: float

    match_result: MatchResult



    @property

    def directional_score(

        self,

    ) -> float:

        """

        Existing authoritative directional Match Score.

        """



        return float(

            self.match_result.directional_score

        )



    @property

    def treatment_qualified(

        self,

    ) -> bool:

        """

        Existing S14 treatment qualification state.

        """



        return bool(

            self.match_result

            .directional_treatment_qualified

        )





# ============================================================

# RANKED POPULATION MATCH

# ============================================================



@dataclass(

    frozen=True,

    slots=True,

)

class RankedPopulationMatch:

    """

    One successfully scored Business candidate after population

    ordering.



    rank:

        Position inside the successfully scored population.



    The underlying MatchResult remains authoritative.



    S14 treatment qualification is preserved in MatchResult but does

    not determine whether the candidate receives a population rank.



    No numerical score is changed by assigning a rank.

    """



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

        return self.match_result.match_band.label



    @property

    def match_band_id(

        self,

    ) -> str:

        return self.match_result.match_band.band_id



    @property

    def match_confidence(

        self,

    ):

        return self.match_result.match_confidence



    @property

    def reasons(

        self,

    ):

        return self.match_result.reasons





# ============================================================

# POPULATION RESULT

# ============================================================



@dataclass(
    frozen=True,
    slots=True,
)
class RelatedPopulationMatch:
    """
    One S14-unqualified candidate surfaced through the
    Related-Match fallback.

    Related ordering is independent of the original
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

class PopulationMatchingResult:

    """

    Complete population-level Path A result.



    scored_candidates:

        Every candidate that successfully produced a MatchResult,

        ordered by directional Match Score descending.



        This collection includes both S14-qualified and unqualified

        results for diagnostics and auditing.



    ranked_matches:

        Every successfully scored result, ranked from strongest

        directional Match Score to weakest.



    top_matches:

        First five S14-qualified ranked results.



    suggested_matches:

        Qualified ranked results 6-10.



    failures:

        Candidates that did not produce a MatchResult.

    """



    evaluator_application_id: int



    investor_id: int



    candidate_limit: int



    discovered_candidate_count: int



    scored_candidate_count: int



    qualified_candidate_count: int



    unqualified_candidate_count: int



    failed_candidate_count: int



    scored_candidates: tuple[

        PopulationScoredCandidate,

        ...,

    ]



    ranked_matches: tuple[

        RankedPopulationMatch,

        ...,

    ]



    top_matches: tuple[

        RankedPopulationMatch,

        ...,

    ]



    suggested_matches: tuple[

        RankedPopulationMatch,

        ...,

    ]


    related_matches: tuple[
        RelatedPopulationMatch,
        ...,
    ]



    failures: tuple[

        PopulationCandidateFailure,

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

# POPULATION RUNTIME

# ============================================================



class PopulationMatchingRuntime:

    """

    Population-level orchestration around the existing live Path A

    pairwise runtime.



    This class intentionally contains no Matching mathematics.

    """



    def __init__(

        self,

        *,

        application_repository: (

            MatchingApplicationRepository | None

        ) = None,

        path_a_executor: Callable[

            ...,

            DirectionalRuntimeResult,

        ] = execute_live_path_a,

    ) -> None:



        self._application_repository = (

            application_repository

            if application_repository is not None

            else MatchingApplicationRepository()

        )



        self._path_a_executor = (

            path_a_executor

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

    ) -> PopulationMatchingResult:

        """

        Execute population-level Individual Investor -> Business

        matching.



        Parameters

        ----------

        evaluator_application_id:

            Submitted Individual Investor FIND_BUSINESS application.



        candidate_limit:

            Maximum number of distinct latest submitted Business

            SEEK_INVESTMENT applications retrieved for this population

            execution.



        fail_fast:

            False:

                preserve a candidate execution failure and continue

                evaluating the remaining population.



            True:

                immediately re-raise a candidate execution exception.



        suppress_pairwise_stdout:

            The current live Path A runtime contains diagnostic print

            output used during integration testing.



            When True, those pairwise prints are locally suppressed

            during population execution so thousands of candidate runs

            do not flood stdout.



            This does not modify Path A behavior or its MatchResult.

        """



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

            raise PopulationMatchingEvaluatorError(

                "Evaluator application does not contain "

                "an Investor Profile."

            )



        # ----------------------------------------------------

        # Candidate discovery

        # ----------------------------------------------------

        #

        # This repository method already returns:

        #

        #   - Business role only;

        #   - SEEK_INVESTMENT only;

        #   - SUBMITTED only;

        #   - one latest application per Business profile.

        #

        # Do not duplicate that SQL policy here.

        # ----------------------------------------------------



        candidates = (

            self._application_repository

            .list_latest_submitted_business_candidates(

                limit=candidate_limit,

            )

        )



        scored_candidates: list[

            PopulationScoredCandidate

        ] = []



        failures: list[

            PopulationCandidateFailure

        ] = []



        # ----------------------------------------------------

        # Execute stable Path A primitive independently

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

                    PopulationCandidateFailure(

                        candidate_application_id=(

                            candidate_application_id

                        ),

                        business_profile_id=None,

                        error_type=(

                            "CandidateIdentityError"

                        ),

                        error_message=(

                            "Candidate application does not "

                            "contain a Business Profile."

                        ),

                    )

                )



                if fail_fast:

                    raise PopulationMatchingRuntimeError(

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

                        investor_id=investor_id,

                        suppress_stdout=(

                            suppress_pairwise_stdout

                        ),

                    )

                )



                match_result = (

                    runtime.trace.result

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
                    raise PopulationMatchingRuntimeError(
                        "Successful Path A execution did not "
                        "preserve an available Compatibility value."
                    )

                compatibility_score = float(
                    compatibility.value
                )



                scored_candidates.append(

                    PopulationScoredCandidate(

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

                            match_result

                        ),

                    )

                )



            except Exception as exc:



                if fail_fast:

                    raise



                failures.append(

                    PopulationCandidateFailure(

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



        # ----------------------------------------------------

        # Sort every successfully scored candidate

        # ----------------------------------------------------

        #

        # Ranking never changes directional_score.

        #

        # candidate_application_id is only a deterministic

        # tie-breaker when scores are exactly equal.

        # ----------------------------------------------------



        ordered_scored_candidates = tuple(

            sorted(

                scored_candidates,

                key=lambda item: (

                    -item.directional_score,

                    item.candidate_application_id,

                ),

            )

        )



        # ----------------------------------------------------

        # Population ranking

        # ----------------------------------------------------

        #

        # Every successfully scored candidate participates in

        # descending Match Score ranking.

        #

        # S14 treatment qualification is preserved inside each

        # MatchResult but does NOT determine whether a valid

        # scored candidate may appear in the ranked population.

        #

        # Ranking != treatment qualification.

        # ----------------------------------------------------



        ranked_matches = tuple(

            RankedPopulationMatch(

                rank=index,

                candidate_application_id=(

                    candidate

                    .candidate_application_id

                ),

                business_profile_id=(

                    candidate.business_profile_id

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

                ordered_scored_candidates,

                start=1,

            )

        )



        # ----------------------------------------------------

        # Recommendation surfaces

        # ----------------------------------------------------
        #
        # Every successfully scored candidate remains visible
        # in ranked_matches.
        #
        # Only S14 treatment-qualified candidates may be
        # promoted into Top Matches / Suggested Matches.
        # ----------------------------------------------------



        qualified_ranked_matches = tuple(

            match

            for match in ranked_matches

            if (

                match.match_result

                .directional_treatment_qualified

            )

        )



        top_matches = (

            qualified_ranked_matches[

                :TOP_MATCH_LIMIT

            ]

        )



        suggested_start = (

            TOP_MATCH_LIMIT

        )



        suggested_end = (

            TOP_MATCH_LIMIT

            + SUGGESTED_MATCH_LIMIT

        )



        suggested_matches = (

            qualified_ranked_matches[

                suggested_start:

                suggested_end

            ]

        )



        # ----------------------------------------------------
        # Related Matches
        # ----------------------------------------------------
        #
        # Fallback surface only.
        #
        # If any normal S14-qualified candidate exists,
        # Related Matches remain empty.
        #
        # Otherwise:
        #
        #   - candidate must remain S14-unqualified;
        #   - Compatibility must be >= 50;
        #   - ordering is Compatibility DESC;
        #   - Match Score DESC is the first tie-breaker;
        #   - candidate application ID is deterministic final tie-breaker.
        #
        # No score, band, Compatibility value, or S14 state
        # is modified.
        # ----------------------------------------------------

        if qualified_ranked_matches:

            related_matches = ()

        else:

            related_candidates = tuple(
                sorted(
                    (
                        match
                        for match
                        in ranked_matches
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
                RelatedPopulationMatch(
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


        # ----------------------------------------------------

        # Population diagnostics

        # ----------------------------------------------------



        scored_count = len(

            ordered_scored_candidates

        )



        qualified_count = sum(

            1

            for candidate

            in ordered_scored_candidates

            if candidate.treatment_qualified

        )



        failed_count = len(

            failures

        )



        # ----------------------------------------------------

        # Final population result

        # ----------------------------------------------------



        return PopulationMatchingResult(

            evaluator_application_id=(

                evaluator_application_id

            ),



            investor_id=investor_id,



            candidate_limit=(

                candidate_limit

            ),



            discovered_candidate_count=(

                len(candidates)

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

                failed_count

            ),



            scored_candidates=(

                ordered_scored_candidates

            ),



            ranked_matches=(

                ranked_matches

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



    # ========================================================

    # EVALUATOR VALIDATION

    # ========================================================



    def _load_and_validate_evaluator(

        self,

        evaluator_application_id: int,

    ) -> MatchingApplicationRecord:

        """

        Validate the population request once before candidate iteration.



        Pairwise Path A still performs its own authoritative runtime

        validation for every relationship.



        This preflight exists only to avoid repeating an obviously

        invalid evaluator request across the whole candidate population.

        """



        evaluator = (

            self._application_repository

            .get_by_id(

                evaluator_application_id

            )

        )



        if evaluator is None:

            raise PopulationMatchingEvaluatorError(

                "Evaluator Matching application "

                f"{evaluator_application_id} "

                "does not exist."

            )



        if (

            evaluator.active_role

            != ActiveRole.INDIVIDUAL_INVESTOR

        ):

            raise PopulationMatchingEvaluatorError(

                "Population Path A requires an "

                "Individual Investor evaluator "

                "application."

            )



        if (

            evaluator.matching_action

            != MatchingAction.FIND_BUSINESS

        ):

            raise PopulationMatchingEvaluatorError(

                "Evaluator application must be a "

                "FIND_BUSINESS request."

            )



        if (

            evaluator.status

            != MatchingApplicationStatus.SUBMITTED

        ):

            raise PopulationMatchingEvaluatorError(

                "Evaluator application must be "

                "SUBMITTED."

            )



        if evaluator.investor_profile_id is None:

            raise PopulationMatchingEvaluatorError(

                "Evaluator application does not "

                "contain an Investor Profile."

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

        """

        Execute exactly one existing live Path A relationship.



        No score is calculated in this method.

        """



        if not suppress_stdout:



            return self._path_a_executor(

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



        # ----------------------------------------------------

        # Integration-debug output suppression

        # ----------------------------------------------------

        #

        # The stable Path A runtime currently emits diagnostic

        # stdout used during integration testing.

        #

        # Population execution may call it hundreds or thousands

        # of times, so stdout is locally redirected.

        #

        # The returned DirectionalRuntimeResult is unchanged.

        # ----------------------------------------------------



        with redirect_stdout(

            StringIO()

        ):



            return self._path_a_executor(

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

    # VALIDATION

    # ========================================================



    @staticmethod

    def _validate_positive_integer(

        *,

        name: str,

        value: int,

    ) -> None:



        if isinstance(

            value,

            bool,

        ):

            raise PopulationMatchingInputError(

                f"{name} must be a positive integer."

            )



        if not isinstance(

            value,

            int,

        ):

            raise PopulationMatchingInputError(

                f"{name} must be a positive integer."

            )



        if value <= 0:

            raise PopulationMatchingInputError(

                f"{name} must be a positive integer."

            )





# ============================================================

# DEFAULT RUNTIME

# ============================================================



DEFAULT_POPULATION_MATCHING_RUNTIME = (

    PopulationMatchingRuntime()

)





# ============================================================

# CONVENIENCE FUNCTION

# ============================================================



def execute_population_path_a(

    *,

    evaluator_application_id: int,

    candidate_limit: int = (

        DEFAULT_CANDIDATE_LIMIT

    ),

    fail_fast: bool = False,

    suppress_pairwise_stdout: bool = True,

) -> PopulationMatchingResult:

    """

    Convenience entry point for population-level live Path A execution.



    This function is the thin backend boundary used by the population

    matching API endpoint.

    """



    return (

        DEFAULT_POPULATION_MATCHING_RUNTIME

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





# ============================================================

# PUBLIC EXPORTS

# ============================================================



__all__ = [

    "TOP_MATCH_LIMIT",

    "SUGGESTED_MATCH_LIMIT",

    "RELATED_MATCH_LIMIT",

    "RELATED_COMPATIBILITY_FLOOR",

    "DEFAULT_CANDIDATE_LIMIT",

    "PopulationMatchingRuntimeError",

    "PopulationMatchingInputError",

    "PopulationMatchingEvaluatorError",

    "PopulationCandidateFailure",

    "PopulationScoredCandidate",

    "RankedPopulationMatch",

    "RelatedPopulationMatch",

    "PopulationMatchingResult",

    "PopulationMatchingRuntime",

    "DEFAULT_POPULATION_MATCHING_RUNTIME",

    "execute_population_path_a",

]




