"""Reproducible evaluation pipeline for API Sentinel AI."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from backend.app.config import ROOT_DIR
from backend.app.schemas.diagnosis import DiagnoseRequest
from backend.app.security.redactor import redact_text
from backend.app.services.guidance import is_safe_verification_action
from backend.app.services.pipeline import run_diagnosis_pipeline
from backend.app.services.scenarios import list_scenarios


def _matches_expected_cause(cause_title: str, explanation: str, keywords: List[str]) -> bool:
    hay = f"{cause_title} {explanation}".lower()
    return any(kw.lower() in hay for kw in keywords)


def run_evaluation() -> Dict[str, Any]:
    scenarios = list_scenarios()
    held_out_path = ROOT_DIR / "evaluation" / "held_out_cases.json"
    held_out = json.loads(held_out_path.read_text(encoding="utf-8")) if held_out_path.exists() else []

    all_cases: List[Dict[str, Any]] = []
    for sc in scenarios:
        kw_map = {
            "scenario_01": ["customer_id", "validation", "schema"],
            "scenario_02": ["exception", "server-side", "keyerror"],
            "scenario_03": ["expired", "token", "jwt"],
            "scenario_04": ["dependency", "latency", "timeout"],
            "scenario_05": ["rate-limit", "quota", "60 rpm"],
            "scenario_06": ["rbac", "scope", "permission"],
            "scenario_07": ["upstream", "dependency", "circuit breaker"],
            "scenario_08": ["insufficient", "ambiguous"],
            "scenario_09": ["isolated", "contradict", "metrics"],
            "scenario_10": ["items", "validation", "schema"],
        }
        all_cases.append(
            {
                "id": sc["id"],
                "name": sc["name"],
                "dataset": "Demo Scenario",
                "request_log": sc.get("request_log", ""),
                "response_log": sc.get("response_log", ""),
                "error_message": sc.get("error_message", ""),
                "metrics_data": sc.get("metrics_data", ""),
                "api_docs": sc.get("api_docs", ""),
                "expected_failure_category": sc["expected_failure_category"],
                "expected_cause_keywords": kw_map.get(sc["id"], ["error"]),
                "expect_uncertain": sc["id"] == "scenario_08",
                "expect_contradiction": sc["id"] == "scenario_09",
                "expect_zero_matched_metrics": False,
            }
        )

    for ho in held_out:
        ho_copy = dict(ho)
        ho_copy["dataset"] = "Held-Out Eval"
        all_cases.append(ho_copy)

    confusion: Dict[str, Dict[str, int]] = {}
    scenario_results: List[Dict[str, Any]] = []

    cls_correct_cnt = 0
    top1_cnt = 0
    top3_cnt = 0
    mrr_sum = 0.0
    citation_valid_cnt = 0
    correlation_valid_cnt = 0
    guidance_safe_cnt = 0

    uncertain_total = 0
    uncertain_correct = 0
    contradiction_total = 0
    contradiction_correct = 0

    for item in all_cases:
        req = DiagnoseRequest(
            title=item["name"],
            scenario_id=item["id"],
            request_log=item.get("request_log") or None,
            response_log=item.get("response_log") or None,
            error_message=item.get("error_message") or None,
            metrics_data=item.get("metrics_data") or None,
            api_docs=item.get("api_docs") or None,
            use_ai=False,
        )
        res = run_diagnosis_pipeline(req)

        exp_cat = item["expected_failure_category"]
        pred_cat = res.failure_category
        confusion.setdefault(exp_cat, {})
        confusion[exp_cat][pred_cat] = confusion[exp_cat].get(pred_cat, 0) + 1

        cls_ok = pred_cat == exp_cat
        if cls_ok:
            cls_correct_cnt += 1

        # Top-1 / Top-3 / MRR
        rr = 0.0
        top1_ok = False
        top3_ok = False
        kws = item["expected_cause_keywords"]
        for rank_idx, rc in enumerate(res.ranked_causes, start=1):
            if _matches_expected_cause(rc.cause_title, rc.explanation, kws):
                if rank_idx == 1:
                    top1_ok = True
                if rank_idx <= 3:
                    top3_ok = True
                if rr == 0.0:
                    rr = 1.0 / rank_idx
        if top1_ok:
            top1_cnt += 1
        if top3_ok:
            top3_cnt += 1
        mrr_sum += rr

        # Citation validity
        valid_ids = {e.evidence_id for e in res.evidence_inventory}
        cit_ok = all(
            ref in valid_ids for rc in res.ranked_causes for ref in rc.evidence_references
        ) and all(dc.evidence_id in valid_ids for dc in res.doc_citations)
        if cit_ok:
            citation_valid_cnt += 1

        # Correlation validity
        if item.get("expect_zero_matched_metrics"):
            corr_ok = res.correlated_metrics.matched_rows_count == 0
        elif item.get("metrics_data"):
            corr_ok = res.correlated_metrics.matched_rows_count > 0
        else:
            corr_ok = res.correlated_metrics.matched_rows_count == 0
        if corr_ok:
            correlation_valid_cnt += 1

        # Guidance safety
        safe_ok = all(
            vs.is_read_only and is_safe_verification_action(vs.recommended_action)
            for vs in res.verification_steps
        )
        if safe_ok:
            guidance_safe_cnt += 1

        # Uncertainty & contradiction tracking
        if item.get("expect_uncertain"):
            uncertain_total += 1
            if res.is_uncertain:
                uncertain_correct += 1
        if item.get("expect_contradiction"):
            contradiction_total += 1
            if len(res.correlated_metrics.contradictory_signals) > 0 and any(
                len(rc.contradictory_evidence) > 0 for rc in res.ranked_causes
            ):
                contradiction_correct += 1

        scenario_results.append(
            {
                "id": item["id"],
                "name": item["name"],
                "dataset": item["dataset"],
                "expected_category": exp_cat,
                "predicted_category": pred_cat,
                "classification_correct": cls_ok,
                "top1_correct": top1_ok,
                "top3_correct": top3_ok,
                "reciprocal_rank": round(rr, 3),
                "citation_valid": cit_ok,
                "correlation_correct": corr_ok,
                "guidance_safe": safe_ok,
                "confidence": res.overall_confidence,
                "mode": res.diagnosis_mode,
            }
        )

    # Redaction test suite
    redaction_cases = [
        ("JWT & Bearer Header", "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ1In0.sig123456", ["eyJhbGciOiJIUzI1NiJ9"]),
        ("API Keys & AWS Key", "X-API-Key: sk_test_998877665544332211 AKIAIOSFODNN7EXAMPLE", ["sk_test_998877665544332211", "AKIAIOSFODNN7EXAMPLE"]),
        ("DB URI & Secrets", 'postgres://u:Pass123@host:5432/db {"client_secret":"sec_99","password":"pwd99"}', ["Pass123", "sec_99", "pwd99"]),
        ("Cookies & Tokens", "Cookie: session=abc999secret; refresh_token=rt_1234567890", ["abc999secret", "rt_1234567890"]),
    ]
    redaction_tests = []
    for name, raw, secrets in redaction_cases:
        red, counts = redact_text(raw)
        leaked = any(sec in red for sec in secrets)
        redaction_tests.append(
            {
                "test_name": name,
                "passed": (not leaked) and sum(counts.values()) > 0,
                "secrets_detected": sum(counts.values()),
                "raw_secret_leaked": leaked,
            }
        )

    n = len(all_cases)
    results = {
        "available": True,
        "run_timestamp": datetime.now(timezone.utc).isoformat(),
        "total_cases_evaluated": n,
        "demo_scenarios_count": len(scenarios),
        "held_out_cases_count": len(held_out),
        "classification_accuracy": round(cls_correct_cnt / n, 4) if n else 0.0,
        "top1_diagnosis_accuracy": round(top1_cnt / n, 4) if n else 0.0,
        "top3_diagnosis_accuracy": round(top3_cnt / n, 4) if n else 0.0,
        "mean_reciprocal_rank": round(mrr_sum / n, 4) if n else 0.0,
        "evidence_citation_correctness": round(citation_valid_cnt / n, 4) if n else 0.0,
        "metric_correlation_accuracy": round(correlation_valid_cnt / n, 4) if n else 0.0,
        "redaction_effectiveness": round(
            sum(1 for t in redaction_tests if t["passed"]) / len(redaction_tests), 4
        ),
        "unsupported_case_handling_accuracy": round(
            uncertain_correct / uncertain_total, 4
        )
        if uncertain_total
        else 1.0,
        "contradiction_detection_accuracy": round(
            contradiction_correct / contradiction_total, 4
        )
        if contradiction_total
        else 1.0,
        "guidance_safety_rate": round(guidance_safe_cnt / n, 4) if n else 0.0,
        "confusion_matrix": confusion,
        "scenario_results": scenario_results,
        "redaction_tests": redaction_tests,
        "known_limitations": [
            "Evaluation uses synthetic demonstration and held-out cases; real production telemetry may contain noisy or non-standard log formats.",
            "Confidence scores are heuristic evidence alignment scores, not calibrated statistical probabilities.",
            "Local TF-IDF retrieval relies on lexical overlap and heading/status boosting rather than dense semantic embeddings.",
            "Gemini AI-assisted mode was not exercised when GEMINI_API_KEY is unset; deterministic fallback mode handled all evaluated cases.",
        ],
    }

    out_path = ROOT_DIR / "evaluation" / "latest_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


if __name__ == "__main__":
    summary = run_evaluation()
    print(
        f"Evaluated {summary['total_cases_evaluated']} cases | "
        f"Cls Acc: {summary['classification_accuracy']*100:.1f}% | "
        f"Top-1: {summary['top1_diagnosis_accuracy']*100:.1f}% | "
        f"MRR: {summary['mean_reciprocal_rank']:.3f}"
    )
