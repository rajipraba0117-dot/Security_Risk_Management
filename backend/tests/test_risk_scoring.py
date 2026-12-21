import pytest

from app.models.enums import RiskClassification
from app.services.risk_scoring import assess_risk


@pytest.mark.parametrize(
    ("likelihood", "impact", "score", "classification"),
    [
        (1, 1, 1, RiskClassification.LOW),
        (2, 2, 4, RiskClassification.LOW),
        (1, 5, 5, RiskClassification.MEDIUM),
        (3, 3, 9, RiskClassification.MEDIUM),
        (2, 5, 10, RiskClassification.HIGH),
        (4, 4, 16, RiskClassification.HIGH),
        (4, 5, 20, RiskClassification.CRITICAL),
        (5, 5, 25, RiskClassification.CRITICAL),
    ],
)
def test_assess_risk_uses_required_boundaries(
    likelihood: int,
    impact: int,
    score: int,
    classification: RiskClassification,
) -> None:
    result = assess_risk(likelihood, impact)

    assert result.score == score
    assert result.classification is classification


@pytest.mark.parametrize("value", [0, 6, -1, 1.5, True, "3", None])
def test_assess_risk_rejects_invalid_factors(value: object) -> None:
    with pytest.raises(ValueError):
        assess_risk(value, 3)  # type: ignore[arg-type]
