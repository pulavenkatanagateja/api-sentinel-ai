"""Generate reports/Evaluation_Report.md, reports/Evaluation_Report.pdf, and reports/Worked_Examples.md from actual execution outputs."""

import json
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.app.config import ROOT_DIR
from backend.app.schemas.diagnosis import DiagnoseRequest
from backend.app.services.pipeline import run_diagnosis_pipeline
from backend.app.services.scenarios import get_scenario


def generate_worked_examples() -> None:
    target_ids = [
        ("scenario_01", "Worked Example 1: HTTP 4xx Validation Error (HTTP 400 Bad Request)"),
        ("scenario_02", "Worked Example 2: HTTP 5xx Server Error (HTTP 500 Internal Server Error)"),
        ("scenario_03", "Worked Example 3: Authentication Failure (HTTP 401 Unauthorized)"),
        ("scenario_04", "Worked Example 4: API Timeout with Downstream Latency (HTTP 504)"),
        ("scenario_05", "Worked Example 5: Rate Limiting Exceeded (HTTP 429 Too Many Requests)"),
        ("scenario_09", "Worked Example 6: Contradictory Telemetry Handling (HTTP 504 vs Healthy Metrics)"),
        ("scenario_10", "Worked Example 7: Credential Redaction & Prompt-Injection Defense"),
    ]

    lines = [
        "# API Sentinel AI — Evidence-Backed Worked Examples",
        "",
        "All outputs below were generated directly by the API Sentinel AI diagnostic pipeline (`run_diagnosis_pipeline`) using the synthetic demonstration datasets in `data/demo_cases/`.",
        "",
    ]

    for sc_id, heading in target_ids:
        sc = get_scenario(sc_id)
        if not sc:
            continue
        res = run_diagnosis_pipeline(
            DiagnoseRequest(
                title=sc["name"],
                scenario_id=sc["id"],
                request_log=sc.get("request_log") or None,
                response_log=sc.get("response_log") or None,
                error_message=sc.get("error_message") or None,
                metrics_data=sc.get("metrics_data") or None,
                api_docs=sc.get("api_docs") or None,
                use_ai=False,
            )
        )
        lines.append(f"## {heading}")
        lines.append("")
        lines.append(f"- **Scenario ID:** `{sc_id}` (Synthetic Demonstration Data)")
        lines.append(f"- **Generated Case ID:** `{res.id}`")
        lines.append(f"- **Execution Mode:** `{res.diagnosis_mode}`")
        lines.append(f"- **Failure Classification:** **{res.failure_category}**")
        lines.append(f"- **HTTP Method & Endpoint:** `{res.method or '-'} {res.endpoint or '-'}` (HTTP `{res.http_status}`)")
        lines.append(f"- **Observed Latency:** `{res.latency_ms} ms` | **Request ID:** `{res.request_id}` | **Correlation ID:** `{res.correlation_id or '-'}`")
        lines.append(f"- **Redaction Summary:** `{res.redaction_summary.total_redactions}` secret(s) masked ({res.redaction_summary.categories or 'none'})")
        lines.append("")
        lines.append(f"**Executive Summary:** {res.summary}")
        lines.append("")
        lines.append("### Ranked Probable Causes")
        for rc in res.ranked_causes:
            lines.append(f"- **Rank #{rc.rank}: {rc.cause_title}**")
            lines.append(f"  - Heuristic Confidence: `{rc.confidence_score:.2f}` ({rc.confidence_label}) | Status: `{rc.diagnosis_status}`")
            lines.append(f"  - Explanation: {rc.explanation}")
            lines.append(f"  - Supporting Evidence: " + "; ".join(f"`[{s.evidence_id}]` {s.summary}" for s in rc.supporting_evidence))
            if rc.contradictory_evidence:
                lines.append(f"  - Contradictory Evidence: " + "; ".join(f"`[{c.evidence_id}]` {c.summary}" for c in rc.contradictory_evidence))
            if rc.missing_information:
                lines.append(f"  - Missing Information: " + "; ".join(rc.missing_information))
        lines.append("")
        lines.append("### Correlated Metrics & Documentation Citations")
        cm = res.correlated_metrics
        lines.append(
            f"- **Metrics:** Matched `{cm.matched_rows_count}` row(s) on `{cm.matched_endpoint}` (ignored `{cm.ignored_unrelated_count}`), "
            f"Avg Latency `{cm.avg_latency_ms} ms`, P95 `{cm.p95_latency_ms} ms`, Error Rate `{cm.error_rate_pct}%`, Dependency `{cm.dependency_health}`."
        )
        if cm.detected_anomalies:
            lines.append(f"- **Metric Anomalies:** {'; '.join(cm.detected_anomalies)}")
        if cm.contradictory_signals:
            lines.append(f"- **Contradictory Signals:** {'; '.join(cm.contradictory_signals)}")
        for dc in res.doc_citations[:2]:
            lines.append(f"- **Doc Citation `[{dc.evidence_id}]`:** *{dc.section}* (relevance `{dc.relevance_score:.2f}`)")
        lines.append("")
        lines.append("### Safe Verification Steps (Read-Only)")
        for vs in res.verification_steps:
            lines.append(f"{vs.step_number}. **[{vs.required_access_level}]** {vs.recommended_action} *(Expected: {vs.expected_observation})*")
        lines.append("")

    out_path = ROOT_DIR / "reports" / "Worked_Examples.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")


def generate_evaluation_reports() -> None:
    eval_path = ROOT_DIR / "evaluation" / "latest_results.json"
    data = json.loads(eval_path.read_text(encoding="utf-8"))

    md_lines = [
        "# API Sentinel AI — Evaluation Report",
        "",
        f"**Evaluation Timestamp:** `{data['run_timestamp']}`  ",
        f"**Dataset Scope:** {data['total_cases_evaluated']} synthetic cases ({data['demo_scenarios_count']} demonstration scenarios + {data['held_out_cases_count']} held-out evaluation cases)  ",
        "**Execution Engine:** Local Deterministic Mode (Rule-based Classifier + Pandas Correlator + TF-IDF RAG + Transparent Heuristic Ranker)",
        "",
        "## 1. Methodology & Scenario Design",
        "",
        "The evaluation pipeline runs `run_diagnosis_pipeline` end-to-end across two distinct datasets:",
        "- **10 Demonstration Scenarios (`data/demo_cases/`):** Covering HTTP 400 validation, HTTP 500 unhandled exception, HTTP 401 expired JWT, HTTP 504 dependency timeout, HTTP 429 rate limiting, HTTP 403 RBAC denial, HTTP 503 upstream outage, incomplete evidence uncertainty, contradictory metric telemetry, and credential/prompt-injection redaction.",
        "- **6 Held-Out Evaluation Cases (`evaluation/held_out_cases.json`):** Unseen endpoints (`/api/v2/*`), HTTP 422 validation, unrelated endpoint/out-of-window metric filtering, and sparse error strings.",
        "",
        "## 2. Measured Quantitative Results",
        "",
        "| Metric | Measured Value |",
        "|---|---|",
        f"| Failure Classification Accuracy | {data['classification_accuracy']*100:.1f}% |",
        f"| Top-1 Diagnosis Accuracy | {data['top1_diagnosis_accuracy']*100:.1f}% |",
        f"| Top-3 Diagnosis Accuracy | {data['top3_diagnosis_accuracy']*100:.1f}% |",
        f"| Mean Reciprocal Rank (MRR) | {data['mean_reciprocal_rank']:.3f} |",
        f"| Evidence Citation Validity | {data['evidence_citation_correctness']*100:.1f}% |",
        f"| Metric Correlation Accuracy | {data['metric_correlation_accuracy']*100:.1f}% |",
        f"| Secret Redaction Effectiveness | {data['redaction_effectiveness']*100:.1f}% |",
        f"| Unsupported-Case Handling | {data['unsupported_case_handling_accuracy']*100:.1f}% |",
        f"| Contradiction Detection Accuracy | {data['contradiction_detection_accuracy']*100:.1f}% |",
        f"| Safe Read-Only Guidance Rate | {data['guidance_safety_rate']*100:.1f}% |",
        "",
        "## 3. Scenario-Level Breakdown",
        "",
        "| ID | Dataset | Expected Category | Predicted Category | Top-1 | Citations | Correlation | Safe | Confidence |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for sr in data["scenario_results"]:
        md_lines.append(
            f"| `{sr['id']}` | {sr['dataset']} | {sr['expected_category']} | {sr['predicted_category']} | "
            f"{'Pass' if sr['top1_correct'] else 'Miss'} | {'Valid' if sr['citation_valid'] else 'Invalid'} | "
            f"{'Pass' if sr['correlation_correct'] else 'Fail'} | {'Safe' if sr['guidance_safe'] else 'Flag'} | {sr['confidence']:.2f} |"
        )

    md_lines.extend(
        [
            "",
            "## 4. Redaction Verification Results",
            "",
            "| Test Case | Secrets Detected | Raw Secret Leaked | Status |",
            "|---|---|---|---|",
        ]
    )
    for rt in data["redaction_tests"]:
        md_lines.append(
            f"| {rt['test_name']} | {rt['secrets_detected']} | {'Yes' if rt['raw_secret_leaked'] else 'No'} | {'PASS' if rt['passed'] else 'FAIL'} |"
        )

    md_lines.extend(["", "## 5. Observed Errors, Trade-Offs & Limitations", ""])
    for lim in data["known_limitations"]:
        md_lines.append(f"- {lim}")
    md_lines.append("")

    md_path = ROOT_DIR / "reports" / "Evaluation_Report.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    # Also build PDF version
    pdf_path = ROOT_DIR / "reports" / "Evaluation_Report.pdf"
    doc = SimpleDocTemplate(str(pdf_path), pagesize=letter, leftMargin=42, rightMargin=42, topMargin=42, bottomMargin=42)
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=16, textColor=colors.HexColor("#0F172A"), spaceAfter=6)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=12, textColor=colors.HexColor("#0284C7"), spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=9.5, leading=13)
    small = ParagraphStyle("Small", parent=styles["BodyText"], fontSize=8.5, leading=11)

    story = [
        Paragraph("API Sentinel AI — Evaluation Report", h1),
        Paragraph(f"<b>Run Timestamp:</b> {escape(data['run_timestamp'])} | <b>Cases Evaluated:</b> {data['total_cases_evaluated']}", small),
        Spacer(1, 8),
        Paragraph("1. Measured Summary Metrics", h2),
    ]
    kpi_rows = [
        ["Metric", "Measured Value"],
        ["Classification Accuracy", f"{data['classification_accuracy']*100:.1f}%"],
        ["Top-1 Diagnosis Accuracy", f"{data['top1_diagnosis_accuracy']*100:.1f}%"],
        ["Top-3 Diagnosis Accuracy", f"{data['top3_diagnosis_accuracy']*100:.1f}%"],
        ["Mean Reciprocal Rank (MRR)", f"{data['mean_reciprocal_rank']:.3f}"],
        ["Evidence Citation Validity", f"{data['evidence_citation_correctness']*100:.1f}%"],
        ["Metric Correlation Accuracy", f"{data['metric_correlation_accuracy']*100:.1f}%"],
        ["Secret Redaction Effectiveness", f"{data['redaction_effectiveness']*100:.1f}%"],
        ["Unsupported-Case Handling", f"{data['unsupported_case_handling_accuracy']*100:.1f}%"],
        ["Safe Guidance Rate", f"{data['guidance_safety_rate']*100:.1f}%"],
    ]
    t1 = Table(kpi_rows, colWidths=[260, 140])
    t1.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(t1)
    story.append(Spacer(1, 8))
    story.append(Paragraph("2. Scenario-Level Results", h2))

    sc_rows = [["ID", "Dataset", "Expected", "Predicted", "Top-1", "Conf"]]
    for sr in data["scenario_results"]:
        sc_rows.append(
            [
                sr["id"],
                sr["dataset"],
                sr["expected_category"],
                sr["predicted_category"],
                "Pass" if sr["top1_correct"] else "Miss",
                f"{sr['confidence']:.2f}",
            ]
        )
    t2 = Table(sc_rows, colWidths=[72, 72, 130, 130, 45, 45])
    t2.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                ("PADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(t2)
    story.append(Spacer(1, 8))
    story.append(Paragraph("3. Known Limitations & Trade-Offs", h2))
    for lim in data["known_limitations"]:
        story.append(Paragraph(f"• {escape(lim)}", body))

    doc.build(story)


if __name__ == "__main__":
    generate_worked_examples()
    generate_evaluation_reports()
    print("Generated reports/Worked_Examples.md, reports/Evaluation_Report.md, and reports/Evaluation_Report.pdf")
