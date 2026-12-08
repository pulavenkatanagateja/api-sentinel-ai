"""Stages 1-9: End-to-end API failure diagnosis orchestrator."""

import time
import uuid
from datetime import datetime, timezone
from typing import List

from backend.app.schemas.diagnosis import (
    DiagnoseRequest,
    DiagnosisCaseResponse,
    FailureCategory,
    PipelineStageStatus,
)
from backend.app.services.ai_engine import run_gemini_interpretation
from backend.app.services.classifier import classify_failure
from backend.app.services.correlator import correlate_metrics
from backend.app.services.guidance import generate_verification_steps
from backend.app.services.ingestion import ingest_evidence
from backend.app.services.ranker import (
    build_deterministic_ranked_causes,
    merge_and_validate_ai_causes,
)
from backend.app.services.request_analyzer import analyze_request_evidence
from backend.app.services.retriever import retrieve_documentation


def run_diagnosis_pipeline(payload: DiagnoseRequest) -> DiagnosisCaseResponse:
    """Execute all 9 stages of the hybrid diagnosis pipeline."""
    stages: List[PipelineStageStatus] = []

    # Stage 1 & 2: Ingestion, validation, and secret redaction
    t0 = time.perf_counter()
    evidence_items, redaction_summary, ingestion_warnings = ingest_evidence(payload)
    t1 = time.perf_counter()
    stages.append(
        PipelineStageStatus(
            stage_number=1,
            name="Validating & normalizing evidence",
            status="completed",
            detail=f"Cataloged {len(evidence_items)} evidence item(s) with metadata.",
            duration_ms=round((t1 - t0) * 1000, 2),
        )
    )
    stages.append(
        PipelineStageStatus(
            stage_number=2,
            name="Redacting sensitive information",
            status="completed",
            detail=f"Masked {redaction_summary.total_redactions} sensitive token/credential pattern(s).",
            duration_ms=round((t1 - t0) * 1000, 2),
        )
    )

    # Request analysis (FR-03)
    t2 = time.perf_counter()
    request_analysis = analyze_request_evidence(evidence_items)
    t3 = time.perf_counter()

    # Stage 4: Metric correlation (FR-04) - run before final classification so metrics inform classification
    cor_start = time.perf_counter()
    correlated_metrics = correlate_metrics(
        evidence_items, request_analysis, window_minutes=payload.time_window_minutes
    )
    cor_end = time.perf_counter()

    # Stage 5: Documentation retrieval (FR-05)
    ret_start = time.perf_counter()
    doc_citations, _ = retrieve_documentation(evidence_items, request_analysis, top_k=5)
    ret_end = time.perf_counter()

    # Stage 3: Multi-signal failure classification (FR-02)
    cls_start = time.perf_counter()
    category, cat_scores, cls_signals = classify_failure(
        request_analysis, correlated_metrics, doc_citations, evidence_items
    )
    cls_end = time.perf_counter()

    stages.append(
        PipelineStageStatus(
            stage_number=3,
            name="Classifying failure",
            status="completed",
            detail=f"Classified as '{category.value}' using {len(cls_signals)} multi-signal indicator(s).",
            duration_ms=round(((t3 - t2) + (cls_end - cls_start)) * 1000, 2),
        )
    )
    stages.append(
        PipelineStageStatus(
            stage_number=4,
            name="Correlating metrics",
            status="completed",
            detail=(
                f"Matched {correlated_metrics.matched_rows_count} metric row(s); "
                f"excluded {correlated_metrics.ignored_unrelated_count} unrelated row(s)."
            ),
            duration_ms=round((cor_end - cor_start) * 1000, 2),
        )
    )
    stages.append(
        PipelineStageStatus(
            stage_number=5,
            name="Retrieving documentation",
            status="completed",
            detail=f"Retrieved {len(doc_citations)} relevant documentation citation(s) via TF-IDF.",
            duration_ms=round((ret_end - ret_start) * 1000, 2),
        )
    )

    # Stage 6 & 7: AI interpretation + deterministic validation & ranking
    rank_start = time.perf_counter()
    deterministic_causes, is_uncertain, missing_global = build_deterministic_ranked_causes(
        category, cat_scores, request_analysis, correlated_metrics, doc_citations, evidence_items
    )

    ai_struct, mode, model_name, fallback_reason = run_gemini_interpretation(
        category, request_analysis, correlated_metrics, doc_citations, evidence_items, use_ai=payload.use_ai
    )

    validation_notes: List[str] = []
    if ai_struct and mode == "ai_assisted":
        ranked_causes, validation_notes = merge_and_validate_ai_causes(
            ai_struct, deterministic_causes, evidence_items, correlated_metrics
        )
        summary_text = ai_struct.summary or deterministic_causes[0].explanation
    else:
        ranked_causes = deterministic_causes
        top = ranked_causes[0]
        summary_text = (
            f"Classified as {category.value} for {request_analysis.method or 'API'} "
            f"{request_analysis.endpoint or 'endpoint'} (HTTP {request_analysis.status_code or 'N/A'}). "
            f"Top probable cause: {top.cause_title} (heuristic score {top.confidence_score:.2f})."
        )
    rank_end = time.perf_counter()

    stages.append(
        PipelineStageStatus(
            stage_number=6,
            name="Ranking probable causes",
            status="completed" if mode == "ai_assisted" else "fallback",
            detail=(
                f"Mode: {mode}. Ranked {len(ranked_causes)} probable cause(s)."
                + (f" ({fallback_reason})" if fallback_reason else "")
            ),
            duration_ms=round((rank_end - rank_start) * 1000, 2),
        )
    )

    # Stage 8: Safe verification guidance (FR-07)
    g_start = time.perf_counter()
    verification_steps = generate_verification_steps(
        category, request_analysis, correlated_metrics, doc_citations, is_uncertain
    )
    g_end = time.perf_counter()
    stages.append(
        PipelineStageStatus(
            stage_number=7,
            name="Generating verification guidance",
            status="completed",
            detail=f"Generated {len(verification_steps)} read-only, non-destructive verification step(s).",
            duration_ms=round((g_end - g_start) * 1000, 2),
        )
    )

    # Limitations
    limitations: List[str] = []
    limitations.extend(ingestion_warnings)
    if fallback_reason:
        limitations.append(fallback_reason)
    limitations.extend(validation_notes)
    if missing_global:
        limitations.append(f"Missing inputs may constrain certainty: {len(missing_global)} item(s) noted.")
    if correlated_metrics.contradictory_signals:
        limitations.append("Contradictory telemetry detected between request logs and aggregated endpoint metrics.")
    if category == FailureCategory.UNKNOWN:
        limitations.append("Insufficient evidence prevented definitive classification; human triage required.")
    if not limitations:
        limitations.append(
            "Confidence scores reflect heuristic evidence alignment rather than calibrated statistical probabilities."
        )

    top_cause = ranked_causes[0]
    case_id = f"CASE-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    title = payload.title or f"{category.value}: {request_analysis.method or 'REQ'} {request_analysis.endpoint or 'Unknown Endpoint'}"

    return DiagnosisCaseResponse(
        id=case_id,
        title=title[:250],
        scenario_id=payload.scenario_id,
        created_at=datetime.now(timezone.utc).isoformat(),
        diagnosis_mode=mode,
        model_name=model_name,
        failure_category=category.value,
        http_status=request_analysis.status_code,
        endpoint=request_analysis.endpoint,
        method=request_analysis.method,
        latency_ms=request_analysis.latency_ms,
        request_id=request_analysis.request_id,
        correlation_id=request_analysis.correlation_id,
        trace_id=request_analysis.trace_id,
        overall_confidence=top_cause.confidence_score,
        confidence_label=top_cause.confidence_label,
        is_uncertain=is_uncertain,
        summary=summary_text,
        request_analysis=request_analysis,
        evidence_inventory=evidence_items,
        correlated_metrics=correlated_metrics,
        doc_citations=doc_citations,
        ranked_causes=ranked_causes,
        verification_steps=verification_steps,
        limitations=limitations,
        redaction_summary=redaction_summary,
        pipeline_stages=stages,
        feedback=[],
    )
