"""
Raymoch Investment Matching Engine
===================================

Package: matching_engine.components

Purpose:
    Implements and exposes the major directional scoring
    components used by the Matching Engine.

Architecture Mapping:
    S08 - Applicable Component Construction

Component Mapping:
    S08-C -> Compatibility
    S08-T -> Business Trust
    S08-D -> Adaptive Evidence

Implementation Mapping:
    COMP-001 -> compatibility.py
    COMP-002 -> trust.py
    COMP-003 -> adaptive_evidence.py

Architectural Principle:
    Compatibility != Business Trust != Adaptive Evidence

Each component has a separate meaning, source structure,
calculation process, and traceability path.
"""

from .compatibility import (
    CompatibilityError,
    CompatibilityConfigurationError,
    CompatibilityInputError,
    CompatibilityValueError,
    CompatibilityContribution,
    CompatibilityResult,
    CompatibilityEngine,
    DEFAULT_COMPATIBILITY_ENGINE,
)

from .trust import (
    TrustComponentError,
    TrustConfigurationError,
    TrustInputError,
    TrustValueError,
    BusinessTrustResult,
    BusinessTrustEngine,
    DEFAULT_BUSINESS_TRUST_ENGINE,
)

from .adaptive_evidence import (
    PROVISIONAL_BEHAVIOR_WEIGHT,
    PROVISIONAL_HISTORY_WEIGHT,
    PROVISIONAL_MAX_PREDICTIVE_INFLUENCE,
    AdaptiveEvidenceError,
    AdaptiveEvidenceConfigurationError,
    AdaptiveEvidenceInputError,
    AdaptiveEvidenceValueError,
    SignedEvidenceObservation,
    NormalizedEvidenceResult,
    ObservedAdaptiveEvidenceResult,
    AdaptiveEvidenceResult,
    AdaptiveEvidenceInputs,
    calculate_half_life_decay,
    calculate_signed_evidence_score,
    calculate_behavior_score,
    calculate_history_score,
    calculate_observed_adaptive_evidence,
    calculate_evidence_maturity,
    resolve_evidence_maturity,
    calculate_predictive_influence,
    AdaptiveEvidenceEngine,
    DEFAULT_ADAPTIVE_EVIDENCE_ENGINE,
)

__all__ = [
    "CompatibilityError",
    "CompatibilityConfigurationError",
    "CompatibilityInputError",
    "CompatibilityValueError",
    "CompatibilityContribution",
    "CompatibilityResult",
    "CompatibilityEngine",
    "DEFAULT_COMPATIBILITY_ENGINE",
    "TrustComponentError",
    "TrustConfigurationError",
    "TrustInputError",
    "TrustValueError",
    "BusinessTrustResult",
    "BusinessTrustEngine",
    "DEFAULT_BUSINESS_TRUST_ENGINE",
    "PROVISIONAL_BEHAVIOR_WEIGHT",
    "PROVISIONAL_HISTORY_WEIGHT",
    "PROVISIONAL_MAX_PREDICTIVE_INFLUENCE",
    "AdaptiveEvidenceError",
    "AdaptiveEvidenceConfigurationError",
    "AdaptiveEvidenceInputError",
    "AdaptiveEvidenceValueError",
    "SignedEvidenceObservation",
    "NormalizedEvidenceResult",
    "ObservedAdaptiveEvidenceResult",
    "AdaptiveEvidenceResult",
    "AdaptiveEvidenceInputs",
    "calculate_half_life_decay",
    "calculate_signed_evidence_score",
    "calculate_behavior_score",
    "calculate_history_score",
    "calculate_observed_adaptive_evidence",
    "calculate_evidence_maturity",
    "resolve_evidence_maturity",
    "calculate_predictive_influence",
    "AdaptiveEvidenceEngine",
    "DEFAULT_ADAPTIVE_EVIDENCE_ENGINE",
]