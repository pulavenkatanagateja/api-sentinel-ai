"""FR-08: Audit-friendly PDF and JSON report generation."""

import io
import json
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.app.schemas.diagnosis import DiagnosisCaseResponse


def generate_json_report(case: DiagnosisCaseResponse) -> bytes:
    """Serialize full audit-friendly DiagnosisCaseResponse to formatted JSON bytes."""
    payload = case.model_dump()
    return json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")


def generate_pdf_report(case: DiagnosisCaseResponse) -> bytes:
    """Render an audit-friendly PDF diagnosis report using ReportLab."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=42,
        rightMargin=42,
        topMargin=42,
        bottomMargin=42,
        title=f"API Sentinel AI - {case.id}",
    )

    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=16, textColor=colors.HexColor("#0F172A"), spaceAfter=6)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=12, textColor=colors.HexColor("#0284C7"), spaceBefore=12, spaceAfter=4)
    body = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=9.5, leading=13, textColor=colors.HexColor("#1E293B"))
    small = ParagraphStyle("Small", parent=styles["BodyText"], fontSize=8.5, leading=11, textColor=colors.HexColor("#475569"))

    story = []
    story.append(Paragraph(f"API Sentinel AI — Audit Diagnosis Report ({escape(case.id)})", h1))
    story.append(
        Paragraph(
            f"<b>Timestamp:</b> {escape(case.created_at)} &nbsp;|&nbsp; "
            f"<b>Mode:</b> {escape(case.diagnosis_mode)} &nbsp;|&nbsp; "
            f"<b>Category:</b> {escape(case.failure_category)}",
            small,
        )
    )
    story.append(Spacer(1, 8))

    # Summary Table
    meta_rows = [
        ["Endpoint", escape(f"{case.method or '-'} {case.endpoint or '-'}"), "HTTP Status", escape(str(case.http_status or "-"))],
        ["Latency (ms)", escape(str(case.latency_ms or "-")), "Confidence", f"{case.overall_confidence:.2f} ({escape(case.confidence_label)})"],
        ["Request ID", escape(case.request_id or "-"), "Correlation ID", escape(case.correlation_id or "-")],
        ["Redactions", str(case.redaction_summary.total_redactions), "Uncertain", "Yes" if case.is_uncertain else "No"],
    ]
    tbl = Table(meta_rows, colWidths=[85, 175, 90, 175])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F1F5F9")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(tbl)
    story.append(Spacer(1, 8))

    story.append(Paragraph("Executive Summary", h2))
    story.append(Paragraph(escape(case.summary), body))
    story.append(Paragraph(f"<i>Note: {escape(case.confidence_note)}</i>", small))

    # Ranked Causes
    story.append(Paragraph("Ranked Probable Causes", h2))
    for rc in case.ranked_causes:
        story.append(
            Paragraph(
                f"<b>#{rc.rank}: {escape(rc.cause_title)}</b> — "
                f"Score: {rc.confidence_score:.2f} ({escape(rc.confidence_label)}) | Status: {escape(rc.diagnosis_status)}",
                body,
            )
        )
        story.append(Paragraph(escape(rc.explanation), body))
        if rc.supporting_evidence:
            supp_str = "; ".join(f"[{escape(s.evidence_id)}] {escape(s.summary)}" for s in rc.supporting_evidence)
            story.append(Paragraph(f"<b>Supporting:</b> {supp_str}", small))
        if rc.contradictory_evidence:
            con_str = "; ".join(f"[{escape(c.evidence_id)}] {escape(c.summary)}" for c in rc.contradictory_evidence)
            story.append(Paragraph(f"<b>Contradictory:</b> {con_str}", small))
        if rc.missing_information:
            story.append(Paragraph(f"<b>Missing Info:</b> {escape('; '.join(rc.missing_information))}", small))
        story.append(Spacer(1, 5))

    # Correlated Metrics
    story.append(Paragraph("Correlated Metrics", h2))
    cm = case.correlated_metrics
    story.append(
        Paragraph(
            f"Matched Endpoint: {escape(cm.matched_endpoint or 'None')} | Rows Matched: {cm.matched_rows_count} "
            f"(Ignored Unrelated: {cm.ignored_unrelated_count}) | Avg Latency: {cm.avg_latency_ms or '-'} ms | "
            f"P95: {cm.p95_latency_ms or '-'} ms | Error Rate: {cm.error_rate_pct or '-'}% | "
            f"Dependency Health: {escape(cm.dependency_health or '-')}",
            body,
        )
    )
    if cm.detected_anomalies:
        story.append(Paragraph(f"<b>Metric Anomalies:</b> {escape('; '.join(cm.detected_anomalies))}", small))
    if cm.contradictory_signals:
        story.append(Paragraph(f"<b>Contradictory Metric Signals:</b> {escape('; '.join(cm.contradictory_signals))}", small))

    # Documentation Citations
    story.append(Paragraph("Documentation Citations", h2))
    if case.doc_citations:
        for dc in case.doc_citations:
            story.append(
                Paragraph(
                    f"<b>[{escape(dc.evidence_id)}]</b> {escape(dc.filename)} — {escape(dc.section)} "
                    f"(Relevance: {dc.relevance_score:.2f}): {escape(dc.snippet[:260])}...",
                    small,
                )
            )
    else:
        story.append(Paragraph("No matching documentation sections retrieved.", small))

    # Verification Guidance
    story.append(Paragraph("Safe Verification Guidance (Read-Only)", h2))
    for vs in case.verification_steps:
        story.append(
            Paragraph(
                f"<b>Step {vs.step_number} [{escape(vs.required_access_level)}]:</b> {escape(vs.recommended_action)}<br/>"
                f"<i>Reason:</i> {escape(vs.reason)} | <i>Expected:</i> {escape(vs.expected_observation)}",
                small,
            )
        )
        if vs.escalation_recommendation:
            story.append(Paragraph(f"<i>Escalation:</i> {escape(vs.escalation_recommendation)}", small))

    # Evidence Inventory
    story.append(Paragraph("Redacted Evidence Inventory", h2))
    for ev in case.evidence_inventory:
        story.append(
            Paragraph(
                f"<b>{escape(ev.evidence_id)}</b> ({escape(ev.source_type)}) — {escape(ev.filename)} "
                f"| Endpoint: {escape(ev.endpoint or '-')} | Timestamp: {escape(ev.timestamp or '-')} "
                f"| Redactions: {ev.redacted_fields_count}",
                small,
            )
        )

    # Limitations & Reviewer Feedback
    story.append(Paragraph("Limitations & Reviewer Feedback", h2))
    for lim in case.limitations:
        story.append(Paragraph(f"• {escape(lim)}", small))
    if case.feedback:
        for fb in case.feedback:
            story.append(
                Paragraph(
                    f"<b>Reviewer ({escape(fb.reviewer_name)}):</b> {escape(fb.decision.upper())} "
                    f"({escape(fb.created_at)}) — {escape(fb.annotations)}",
                    body,
                )
            )
    else:
        story.append(Paragraph("No reviewer feedback submitted yet.", small))

    doc.build(story)
    return buf.getvalue()
