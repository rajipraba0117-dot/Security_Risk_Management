from zipfile import BadZipFile

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from app.api.dependencies import get_current_user
from app.models import User
from app.schemas.risk_analysis import RiskImportResponse, RiskImportRowResult
from app.services.ai_risk_analyzer import AIAnalysisUnavailable, analyze_risk_row
from app.services.excel_risk_import import (
    ExcelImportError,
    build_risk_template,
    parse_risk_workbook,
)
from app.services.risk_scoring import assess_risk

router = APIRouter(prefix="/api/v1/security-risks", tags=["security risk analysis"])
MAX_UPLOAD_BYTES = 2 * 1024 * 1024
XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.get("/excel-template", response_class=StreamingResponse)
def download_excel_template(
    user: User = Depends(get_current_user),
) -> StreamingResponse:
    del user
    return StreamingResponse(
        iter([build_risk_template()]),
        media_type=XLSX_MEDIA_TYPE,
        headers={"Content-Disposition": 'attachment; filename="security-risk-import-template.xlsx"'},
    )


@router.post("/analyze-excel", response_model=RiskImportResponse)
async def analyze_excel(
    file: UploadFile = File(..., description=".xlsx workbook with serial_number, project, description columns"),
    user: User = Depends(get_current_user),
) -> RiskImportResponse:
    del user
    if not file.filename or not file.filename.casefold().endswith(".xlsx"):
        raise HTTPException(status_code=415, detail="Upload an Excel .xlsx workbook.")

    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Workbook must be 2 MB or smaller.")
    try:
        rows = parse_risk_workbook(content)
    except ExcelImportError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (BadZipFile, OSError, ValueError) as exc:
        raise HTTPException(status_code=422, detail="Workbook is invalid or could not be read.") from exc
    finally:
        await file.close()

    analyses: list[RiskImportRowResult] = []
    for row in rows:
        try:
            proposal = analyze_risk_row(
                project_name=row.project_name,
                serial_number=row.serial_number,
                description=row.description,
            )
        except AIAnalysisUnavailable as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

        assessment = assess_risk(proposal.likelihood, proposal.impact)
        analyses.append(
            RiskImportRowResult(
                serial_number=row.serial_number,
                project_name=row.project_name,
                title=proposal.potential_incident,
                potential_incident=proposal.potential_incident,
                threat_category=proposal.threat_category,
                likelihood=assessment.likelihood,
                impact=assessment.impact,
                risk_score=assessment.score,
                classification=assessment.classification,
                rationale=proposal.rationale,
                mitigation_recommendations=proposal.mitigation_recommendations,
                status="under_review",
            )
        )

    # Preview only: no SecurityRisk, assessment, or mitigation is persisted or approved.
    return RiskImportResponse(analyzed_rows=len(analyses), results=analyses)
