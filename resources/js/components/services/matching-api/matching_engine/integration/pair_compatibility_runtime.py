from __future__ import annotations

from dataclasses import dataclass
from typing import Any

# ============================================================
# APPLICATION / SOURCE REPOSITORIES
# ============================================================

from infrastructure.repositories.matching_application_repository import (
    MatchingApplicationRepository,
)

from infrastructure.repositories.business_matching_input_repository import (
    BusinessMatchingInputRepository,
)

from infrastructure.repositories.business_source_repository import (
    BusinessSourceRepository,
)

from infrastructure.repositories.investor_source_repository import (
    InvestorSourceRepository,
)

from infrastructure.repositories.reference_data_repository import (
    ReferenceDataRepository,
)

# ============================================================
# CONFIGURATION
# ============================================================

from matching_engine.config import (
    DEFAULT_CONFIGURATION_REGISTRY,
)

from matching_engine.domain import (
    MatchingJob,
    ExecutionPath,
)

# ============================================================
# REFERENCE RESOLUTION
# ============================================================

from matching_engine.integration.reference_resolution import (
    BusinessReferenceResolver,
    InvestorReferenceResolver,
)

# ============================================================
# COMPATIBILITY FEATURE RUNTIME
# ============================================================

from matching_engine.integration.compatibility_runtime import (
    CompatibilityFeatureRuntime,
    CompatibilityFeatureRuntimeResult,
    build_compatibility_feature_policy,
)

# ============================================================
# COMPATIBILITY AGGREGATION
# ============================================================

from matching_engine.inference.compatibility.compatibility import (
    DEFAULT_COMPATIBILITY_CALCULATOR,
)


# ============================================================
# ERRORS
# ============================================================


class PairCompatibilityRuntimeError(
    RuntimeError
):
    """
    Base error for production pair-level Compatibility
    orchestration.
    """


class PairCompatibilitySourceNotFoundError(
    PairCompatibilityRuntimeError
):
    """
    Raised when required persisted source state cannot be
    located for the requested Business-Investor relationship.
    """


class PairCompatibilityStateError(
    PairCompatibilityRuntimeError
):
    """
    Raised when persisted source state exists but cannot form
    a valid pair-level Compatibility calculation.
    """


# ============================================================
# RESULT
# ============================================================


@dataclass(
    frozen=True,
    slots=True,
)
class PairCompatibilityRuntimeResult:
    """
    Complete production Compatibility result for one
    Business-Investor pair.

    The runtime preserves both:

        1. the six atomic standardized relational features;
        2. the aggregated standardized Compatibility value.

    It does not calculate Trust, Adaptive Evidence, E1/E2,
    or a final Match Score.
    """

    application_id: int
    company_id: int
    investor_id: int

    matching_job: MatchingJob
    execution_path: ExecutionPath

    feature_result: CompatibilityFeatureRuntimeResult

    # Deliberately left as the native standardized-value object
    # returned by DEFAULT_COMPATIBILITY_CALCULATOR.
    #
    # Once we confirm the concrete public StandardizedValue type,
    # this annotation can be tightened without changing behavior.
    compatibility_score: Any

    configuration_id: str
    configuration_version: str

    def __post_init__(
        self,
    ) -> None:

        if self.application_id <= 0:
            raise ValueError(
                "application_id must be positive."
            )

        if self.company_id <= 0:
            raise ValueError(
                "company_id must be positive."
            )

        if self.investor_id <= 0:
            raise ValueError(
                "investor_id must be positive."
            )

        if not isinstance(
            self.feature_result,
            CompatibilityFeatureRuntimeResult,
        ):
            raise TypeError(
                "feature_result must be a "
                "CompatibilityFeatureRuntimeResult."
            )


# ============================================================
# PAIR COMPATIBILITY RUNTIME
# ============================================================


class PairCompatibilityRuntime:
    """
    Production orchestration boundary for one
    Business-Investor Compatibility calculation.

    This runtime owns orchestration only.

    It does NOT own:

        - Business persistence;
        - Investor persistence;
        - reference vocabularies;
        - Sector Fit mathematics;
        - Geographic Fit mathematics;
        - Ticket Fit mathematics;
        - Objective Fit mathematics;
        - Instrument Fit mathematics;
        - Stage Fit mathematics;
        - Compatibility aggregation mathematics;
        - Trust;
        - Adaptive Evidence;
        - E1;
        - E2;
        - final Match Score construction.

    Existing source repositories remain authoritative.
    Existing reference resolvers remain authoritative.
    Existing feature calculators remain authoritative.
    Existing MatchingConfiguration remains authoritative.
    """

    def __init__(
        self,
        *,
        application_repository: (
            MatchingApplicationRepository
            | None
        ) = None,
        business_input_repository: (
            BusinessMatchingInputRepository
            | None
        ) = None,
        business_source_repository: (
            BusinessSourceRepository
            | None
        ) = None,
        investor_source_repository: (
            InvestorSourceRepository
            | None
        ) = None,
        reference_repository: (
            ReferenceDataRepository
            | None
        ) = None,
        feature_runtime: (
            CompatibilityFeatureRuntime
            | None
        ) = None,
    ) -> None:

        self._application_repository = (
            application_repository
            if application_repository is not None
            else MatchingApplicationRepository()
        )

        self._business_input_repository = (
            business_input_repository
            if business_input_repository is not None
            else BusinessMatchingInputRepository()
        )

        self._business_source_repository = (
            business_source_repository
            if business_source_repository is not None
            else BusinessSourceRepository()
        )

        self._investor_source_repository = (
            investor_source_repository
            if investor_source_repository is not None
            else InvestorSourceRepository()
        )

        self._reference_repository = (
            reference_repository
            if reference_repository is not None
            else ReferenceDataRepository()
        )

        self._feature_runtime = (
            feature_runtime
            if feature_runtime is not None
            else CompatibilityFeatureRuntime()
        )

    # ========================================================
    # PUBLIC EXECUTION
    # ========================================================

    def calculate(
        self,
        *,
        application_id: int,
        investor_id: int,
        matching_job: MatchingJob = (
            MatchingJob
            .INDIVIDUAL_INVESTOR_TO_BUSINESS
        ),
        execution_path: ExecutionPath = (
            ExecutionPath.A
        ),
    ) -> PairCompatibilityRuntimeResult:
        """
        Calculate complete Compatibility C for one persisted
        Business application against one persisted Investor.

        Existing production boundaries are reused unchanged.
        """

        if application_id <= 0:
            raise ValueError(
                "application_id must be positive."
            )

        if investor_id <= 0:
            raise ValueError(
                "investor_id must be positive."
            )

        # ----------------------------------------------------
        # 1. Load parent Matching application
        # ----------------------------------------------------

        application = (
            self._application_repository
            .get_by_id(
                application_id
            )
        )

        if application is None:
            raise PairCompatibilitySourceNotFoundError(
                "Matching application "
                f"{application_id} was not found."
            )

        company_id = (
            application.business_profile_id
        )

        if company_id is None:
            raise PairCompatibilityStateError(
                "Matching application "
                f"{application_id} does not contain "
                "a Business Profile."
            )

        # ----------------------------------------------------
        # 2. Load Business application-owned Matching input
        # ----------------------------------------------------

        business_input = (
            self._business_input_repository
            .get_by_application_id(
                application_id
            )
        )

        if business_input is None:
            raise PairCompatibilitySourceNotFoundError(
                "Business Matching input was not found "
                f"for application {application_id}."
            )

        # ----------------------------------------------------
        # 3. Load authoritative Business source state
        # ----------------------------------------------------

        business_source = (
            self._business_source_repository
            .get_by_company_id(
                company_id
            )
        )

        if business_source is None:
            raise PairCompatibilitySourceNotFoundError(
                "Business source state was not found "
                f"for company {company_id}."
            )

        # ----------------------------------------------------
        # 4. Load authoritative Investor source state
        # ----------------------------------------------------

        investor_source = (
            self._investor_source_repository
            .get_by_investor_id(
                investor_id
            )
        )

        if investor_source is None:
            raise PairCompatibilitySourceNotFoundError(
                "Investor source state was not found "
                f"for investor {investor_id}."
            )

        # ----------------------------------------------------
        # 5. Resolve canonical reference state
        # ----------------------------------------------------

        business_resolver = (
            BusinessReferenceResolver(
                reference_reader=(
                    self._reference_repository
                )
            )
        )

        investor_resolver = (
            InvestorReferenceResolver(
                reference_reader=(
                    self._reference_repository
                )
            )
        )

        resolved_business = (
            business_resolver.resolve(
                profile=business_source,
                matching_input=business_input,
            )
        )

        resolved_investor = (
            investor_resolver.resolve(
                source=investor_source,
            )
        )

        # ----------------------------------------------------
        # 6. Calculate six standardized relational features
        # ----------------------------------------------------

        feature_result = (
            self._feature_runtime
            .calculate(
                business=resolved_business,
                investor=resolved_investor,
            )
        )

        # ----------------------------------------------------
        # 7. Resolve active Matching configuration
        # ----------------------------------------------------

        configuration = (
            DEFAULT_CONFIGURATION_REGISTRY.get(
                job=matching_job,
                path=execution_path,
            )
        )

        # ----------------------------------------------------
        # 8. Derive Compatibility feature policy
        #
        # MatchingConfiguration remains the source of truth.
        # ----------------------------------------------------

        compatibility_policy = (
            build_compatibility_feature_policy(
                configuration=configuration,
            )
        )

        # ----------------------------------------------------
        # 9. Aggregate standardized features -> C
        # ----------------------------------------------------

        compatibility_score = (
            DEFAULT_COMPATIBILITY_CALCULATOR
            .calculate(
                feature_values=(
                    feature_result.as_mapping()
                ),
                policy=(
                    compatibility_policy
                ),
                metadata={
                    "application_id": (
                        application_id
                    ),
                    "company_id": (
                        company_id
                    ),
                    "investor_id": (
                        investor_id
                    ),
                    "matching_job": (
                        matching_job.value
                    ),
                    "execution_path": (
                        execution_path.value
                    ),
                },
            )
        )

        # ----------------------------------------------------
        # 10. Return complete pair-level result
        # ----------------------------------------------------

        return PairCompatibilityRuntimeResult(
            application_id=application_id,
            company_id=company_id,
            investor_id=investor_id,
            matching_job=matching_job,
            execution_path=execution_path,
            feature_result=feature_result,
            compatibility_score=(
                compatibility_score
            ),
            configuration_id=(
                configuration.configuration_id
            ),
            configuration_version=(
                configuration.version
            ),
        )


# ============================================================
# DEFAULT RUNTIME
# ============================================================


DEFAULT_PAIR_COMPATIBILITY_RUNTIME = (
    PairCompatibilityRuntime()
)


def calculate_pair_compatibility(
    *,
    application_id: int,
    investor_id: int,
    matching_job: MatchingJob = (
        MatchingJob
        .INDIVIDUAL_INVESTOR_TO_BUSINESS
    ),
    execution_path: ExecutionPath = (
        ExecutionPath.A
    ),
) -> PairCompatibilityRuntimeResult:
    """
    Convenience entry point for production pair-level
    Compatibility calculation.
    """

    return (
        DEFAULT_PAIR_COMPATIBILITY_RUNTIME
        .calculate(
            application_id=application_id,
            investor_id=investor_id,
            matching_job=matching_job,
            execution_path=execution_path,
        )
    )


__all__ = [
    "PairCompatibilityRuntimeError",
    "PairCompatibilitySourceNotFoundError",
    "PairCompatibilityStateError",
    "PairCompatibilityRuntimeResult",
    "PairCompatibilityRuntime",
    "DEFAULT_PAIR_COMPATIBILITY_RUNTIME",
    "calculate_pair_compatibility",
]