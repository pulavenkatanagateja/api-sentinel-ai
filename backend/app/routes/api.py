"""FastAPI REST endpoints for API Sentinel AI."""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from backend.app.config import ROOT_DIR, get_settings
from backend.app.models.case import DiagnosisCase, ReviewerFeedback
from backend.app.models.database import get_db
from backend.app.schemas.diagnosis import (
    CaseSummaryItem,
    CorrelatedMetrics,
    DiagnoseRequest,
    DiagnosisCaseResponse,
    DocCitation,
    EvidenceItem,
    FeedbackCreate,
    FeedbackOut,
    PipelineStageStatus,
    RankedCause,
    RedactionSummary,
    RequestAnalysis,
    VerificationStep,
)
from backend.app.services.ingestion import extract_text_from_bytes
from backend.app.services.pipeline import run_diagnosis_pipeline
from backend.app.services.report_generator import generate_json_report, generate_pdf_report
from backend.app.services.scenarios import get_scenario, list_scenarios

router = APIRouter(prefix="/api", tags=["API Sentinel AI"])


def _orm_to_response(row: DiagnosisCase) -> DiagnosisCaseResponse:
    feedback_list = [
        FeedbackOut(
            id=fb.id,
            case_id=fb.case_id,
            decision=fb.decision,
            reviewer_name=fb.reviewer_name,
            selected_cause_rank=fb.selected_cause_rank,
            annotations=fb.annotations,
            created_at=fb.created_at.isoformat(),
        )
        for fb in row.feedback_items
    ]
    return DiagnosisCaseResponse(
        id=row.id,
        title=row.title,
        scenario_id=row.scenario_id,
        created_at=row.created_at.isoformat(),
        diagnosis_mode=row.diagnosis_mode,
        model_name=row.model_name,
        failure_category=row.failure_category,
        http_status=row.http_status,
        endpoint=row.endpoint,
        method=row.method,
        latency_ms=row.latency_ms,
        request_id=row.request_id,
        correlation_id=row.correlation_id,
        trace_id=row.trace_id,
        overall_confidence=row.overall_confidence,
        confidence_label=row.confidence_label,
        is_uncertain=row.is_uncertain,
        summary=row.summary,
        request_analysis=RequestAnalysis.model_validate_json(row.request_analysis_json),
        evidence_inventory=[EvidenceItem.model_validate(i) for i in json.loads(row.evidence_inventory_json)],
        correlated_metrics=CorrelatedMetrics.model_validate_json(row.correlated_metrics_json),
        doc_citations=[DocCitation.model_validate(c) for c in json.loads(row.doc_citations_json)],
        ranked_causes=[RankedCause.model_validate(r) for r in json.loads(row.ranked_causes_json)],
        verification_steps=[VerificationStep.model_validate(v) for v in json.loads(row.verification_steps_json)],
        limitations=json.loads(row.limitations_json),
        redaction_summary=RedactionSummary.model_validate_json(row.redaction_summary_json),
        pipeline_stages=[PipelineStageStatus.model_validate(s) for s in json.loads(row.pipeline_stages_json)],
        feedback=feedback_list,
    )


def _persist_case(db: Session, resp: DiagnosisCaseResponse) -> DiagnosisCase:
    row = DiagnosisCase(
        id=resp.id,
        title=resp.title,
        scenario_id=resp.scenario_id,
        diagnosis_mode=resp.diagnosis_mode,
        model_name=resp.model_name,
        failure_category=resp.failure_category,
        http_status=resp.http_status,
        endpoint=resp.endpoint,
        method=resp.method,
        latency_ms=resp.latency_ms,
        request_id=resp.request_id,
        correlation_id=resp.correlation_id,
        trace_id=resp.trace_id,
        overall_confidence=resp.overall_confidence,
        confidence_label=resp.confidence_label,
        is_uncertain=resp.is_uncertain,
        summary=resp.summary,
        request_analysis_json=resp.request_analysis.model_dump_json(),
        evidence_inventory_json=json.dumps([e.model_dump() for e in resp.evidence_inventory]),
        correlated_metrics_json=resp.correlated_metrics.model_dump_json(),
        doc_citations_json=json.dumps([c.model_dump() for c in resp.doc_citations]),
        ranked_causes_json=json.dumps([r.model_dump() for r in resp.ranked_causes]),
        verification_steps_json=json.dumps([v.model_dump() for v in resp.verification_steps]),
        limitations_json=json.dumps(resp.limitations),
        redaction_summary_json=resp.redaction_summary.model_dump_json(),
        pipeline_stages_json=json.dumps([s.model_dump() for s in resp.pipeline_stages]),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("/health")
def health_check() -> Dict[str, Any]:
    settings = get_settings()
    return {
        "status": "ok",
        "app_name": settings.app_name,
        "version": settings.app_version,
        "ai_configured": settings.ai_available,
        "active_mode": "ai_assisted" if settings.ai_available else "local_deterministic",
        "gemini_model": settings.gemini_model,
        "metric_time_window_minutes": settings.metric_time_window_minutes,
        "max_upload_size_mb": settings.max_upload_size_mb,
    }


@router.post("/evidence/upload")
async def upload_evidence_file(
    file: UploadFile = File(...),
    source_type: str = Form("request_log"),
) -> Dict[str, Any]:
    """Safely parse and redact an uploaded evidence file (.json, .csv, .txt, .log, .md, .pdf, .docx)."""
    filename = file.filename or "uploaded_evidence.txt"
    raw = await file.read()
    try:
        extracted = extract_text_from_bytes(filename, raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    from backend.app.security.redactor import redact_text

    redacted_text, counts = redact_text(extracted)
    return {
        "filename": filename,
        "source_type": source_type,
        "content": redacted_text,
        "redacted_fields_count": sum(counts.values()),
        "char_count": len(redacted_text),
    }


@router.post("/diagnose", response_model=DiagnosisCaseResponse, status_code=201)
def diagnose_failure(payload: DiagnoseRequest, db: Session = Depends(get_db)) -> DiagnosisCaseResponse:
    """Run the 9-stage diagnosis pipeline and persist the redacted case to SQLite."""
    try:
        result = run_diagnosis_pipeline(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    saved = _persist_case(db, result)
    return _orm_to_response(saved)


@router.get("/cases", response_model=List[CaseSummaryItem])
def list_cases(
    search: Optional[str] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
) -> List[CaseSummaryItem]:
    query = db.query(DiagnosisCase).order_by(DiagnosisCase.created_at.desc())
    if category and category.lower() != "all":
        query = query.filter(DiagnosisCase.failure_category == category)
    rows = query.all()

    items: List[CaseSummaryItem] = []
    q = (search or "").strip().lower()
    for row in rows:
        if q:
            haystack = f"{row.id} {row.title} {row.endpoint or ''} {row.failure_category} {row.summary}".lower()
            if q not in haystack:
                continue
        fb_status = row.feedback_items[0].decision if row.feedback_items else None
        items.append(
            CaseSummaryItem(
                id=row.id,
                title=row.title,
                scenario_id=row.scenario_id,
                created_at=row.created_at.isoformat(),
                diagnosis_mode=row.diagnosis_mode,
                failure_category=row.failure_category,
                http_status=row.http_status,
                endpoint=row.endpoint,
                method=row.method,
                overall_confidence=row.overall_confidence,
                confidence_label=row.confidence_label,
                is_uncertain=row.is_uncertain,
                feedback_status=fb_status,
                feedback_count=len(row.feedback_items),
            )
        )
    return items


@router.get("/cases/{case_id}", response_model=DiagnosisCaseResponse)
def get_case(case_id: str, db: Session = Depends(get_db)) -> DiagnosisCaseResponse:
    row = db.query(DiagnosisCase).filter(DiagnosisCase.id == case_id).first()
    if not row:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")
    return _orm_to_response(row)


@router.post("/cases/{case_id}/feedback", response_model=FeedbackOut, status_code=201)
def submit_feedback(case_id: str, payload: FeedbackCreate, db: Session = Depends(get_db)) -> FeedbackOut:
    row = db.query(DiagnosisCase).filter(DiagnosisCase.id == case_id).first()
    if not row:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")

    fb = ReviewerFeedback(
        case_id=case_id,
        decision=payload.decision,
        reviewer_name=payload.reviewer_name.strip(),
        selected_cause_rank=payload.selected_cause_rank,
        annotations=payload.annotations.strip(),
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return FeedbackOut(
        id=fb.id,
        case_id=fb.case_id,
        decision=fb.decision,
        reviewer_name=fb.reviewer_name,
        selected_cause_rank=fb.selected_cause_rank,
        annotations=fb.annotations,
        created_at=fb.created_at.isoformat(),
    )


@router.get("/cases/{case_id}/report/json")
def download_json_report(case_id: str, db: Session = Depends(get_db)) -> Response:
    row = db.query(DiagnosisCase).filter(DiagnosisCase.id == case_id).first()
    if not row:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")
    case_resp = _orm_to_response(row)
    content = generate_json_report(case_resp)
    return Response(
        content=content,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{case_id}_report.json"'},
    )


@router.get("/cases/{case_id}/report/pdf")
def download_pdf_report(case_id: str, db: Session = Depends(get_db)) -> Response:
    row = db.query(DiagnosisCase).filter(DiagnosisCase.id == case_id).first()
    if not row:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")
    case_resp = _orm_to_response(row)
    pdf_bytes = generate_pdf_report(case_resp)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{case_id}_report.pdf"'},
    )


@router.get("/scenarios")
def get_all_scenarios() -> List[Dict[str, Any]]:
    return list_scenarios()


@router.get("/scenarios/{scenario_id}")
def get_single_scenario(scenario_id: str) -> Dict[str, Any]:
    sc = get_scenario(scenario_id)
    if not sc:
        raise HTTPException(status_code=404, detail=f"Scenario '{scenario_id}' not found.")
    return sc


@router.get("/evaluation")
def get_evaluation_results() -> Dict[str, Any]:
    """Return actual evaluation metrics generated by the evaluation pipeline (never hardcoded)."""
    eval_file = ROOT_DIR / "evaluation" / "latest_results.json"
    if not eval_file.exists():
        return {
            "available": False,
            "message": "Evaluation suite has not been executed yet. Run python -m evaluation.run_evaluation.",
        }
    return json.loads(eval_file.read_text(encoding="utf-8"))


@router.get("/stats")
def get_dashboard_stats(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Compute real live dashboard statistics from SQLite (never fabricated)."""
    rows = db.query(DiagnosisCase).order_by(DiagnosisCase.created_at.desc()).all()
    total = len(rows)
    reviewed = sum(1 for r in rows if len(r.feedback_items) > 0)
    uncertain = sum(1 for r in rows if r.is_uncertain)
    avg_conf = round(sum(r.overall_confidence for r in rows) / total, 3) if total else 0.0

    cat_dist: Dict[str, int] = {}
    trend_map: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        cat_dist[r.failure_category] = cat_dist.get(r.failure_category, 0) + 1
        day = r.created_at.strftime("%Y-%m-%d")
        if day not in trend_map:
            trend_map[day] = {"date": day, "total": 0, "uncertain": 0}
        trend_map[day]["total"] += 1
        if r.is_uncertain:
            trend_map[day]["uncertain"] += 1

    recent = [
        {
            "id": r.id,
            "title": r.title,
            "failure_category": r.failure_category,
            "http_status": r.http_status,
            "endpoint": r.endpoint,
            "overall_confidence": r.overall_confidence,
            "confidence_label": r.confidence_label,
            "diagnosis_mode": r.diagnosis_mode,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows[:8]
    ]

    return {
        "total_cases": total,
        "reviewed_cases": reviewed,
        "uncertain_cases": uncertain,
        "average_confidence": avg_conf,
        "category_distribution": [{"category": k, "count": v} for k, v in sorted(cat_dist.items(), key=lambda x: -x[1])],
        "failure_trends": [trend_map[k] for k in sorted(trend_map.keys())],
        "recent_diagnoses": recent,
    }
