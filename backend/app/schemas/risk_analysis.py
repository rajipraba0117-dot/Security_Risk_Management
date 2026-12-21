from pydantic import BaseModel, Field

from app.models.enums import RiskClassification, RiskStatus


class RiskImportRowResult(BaseModel):
    serial_number: str
    project_name: str
    title: str
    potential_incident: str
    threat_category: str
    likelihood: int = Field(ge=1, le=5)
    impact: int = Field(ge=1, le=5)
    risk_score: int = Field(ge=1, le=25)
    classification: RiskClassification
    rationale: str
    mitigation_recommendations: list[str]
    status: RiskStatus


class RiskImportResponse(BaseModel):
    analyzed_rows: int
    review_required: bool = True
    results: list[RiskImportRowResult]


class RiskAnalysisProposal(BaseModel):
    """Validated AI proposal. Score and classification are intentionally absent."""

    potential_incident: str = Field(min_length=8, max_length=500)
    threat_category: str = Field(min_length=2, max_length=100)
    likelihood: int = Field(ge=1, le=5)
    impact: int = Field(ge=1, le=5)
    rationale: str = Field(min_length=10, max_length=2000)
    mitigation_recommendations: list[str] = Field(min_length=1, max_length=5)
