from dataclasses import dataclass
from enum import Enum

from app.models.enums import RiskClassification


@dataclass(frozen=True, slots=True)
class RiskAssessmentResult:
    likelihood: int
    impact: int
    score: int
    classification: RiskClassification


def assess_risk(likelihood: int, impact: int) -> RiskAssessmentResult:
    """Validate 1–5 factors and calculate risk score/classification in trusted code."""
    for name, value in (("likelihood", likelihood), ("impact", impact)):
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 5:
            raise ValueError(f"{name} must be an integer from 1 to 5")

    score = likelihood * impact
    if score <= 4:
        classification = RiskClassification.LOW
    elif score <= 9:
        classification = RiskClassification.MEDIUM
    elif score <= 16:
        classification = RiskClassification.HIGH
    else:
        classification = RiskClassification.CRITICAL

    return RiskAssessmentResult(
        likelihood=likelihood,
        impact=impact,
        score=score,
        classification=classification,
    )
