"""Stage 7 & FR-06: Transparent evidence validation, contradiction handling, and diagnosis ranking."""

from typing import Dict, List, Optional, Set, Tuple

from backend.app.schemas.diagnosis import (
    ConfidenceLabel,
    CorrelatedMetrics,
    DocCitation,
    EvidenceItem,
    EvidenceReference,
    FailureCategory,
    GeminiStructuredDiagnosis,
    RankedCause,
    RequestAnalysis,
)


def _confidence_label(score: float) -> str:
    if score >= 0.75:
        return ConfidenceLabel.HIGH.value
    if score >= 0.45:
        return ConfidenceLabel.MEDIUM.value
    return ConfidenceLabel.LOW.value


def _evidence_ids_by_type(evidence_items: List[EvidenceItem]) -> Dict[str, List[str]]:
    grouped: Dict[str, List[str]] = {}
    for item in evidence_items:
        grouped.setdefault(item.source_type, []).append(item.evidence_id)
    return grouped


def _collect_missing_info(
    evidence_items: List[EvidenceItem],
    request_analysis: RequestAnalysis,
    correlated_metrics: CorrelatedMetrics,
    doc_citations: List[DocCitation],
) -> List[str]:
    missing: List[str] = []
    types = {e.source_type for e in evidence_items}

    if "request_log" not in types:
        missing.append("Raw HTTP request log (method, headers, and sanitized payload metadata) was not provided.")
    if "response_log" not in types:
        missing.append("Full HTTP response log (status code and response headers) was not provided.")
    if "metric" not in types:
        missing.append("Endpoint time-series metrics (latency, error rate, traffic) were not supplied.")
    elif correlated_metrics.matched_rows_count == 0:
        missing.append("No endpoint metrics matched the target endpoint and failure time window.")
    if "documentation" not in types:
        missing.append("API documentation was not supplied to cross-check endpoint schemas, limits, and error codes.")
    elif not doc_citations:
        missing.append("Supplied documentation did not contain sections matching this failure context.")
    if not request_analysis.correlation_id and not request_analysis.trace_id:
        missing.append("Distributed trace ID or correlation ID is missing from logs, limiting cross-service attribution.")

    return missing


def build_deterministic_ranked_causes(
    category: FailureCategory,
    category_scores: Dict[str, float],
    request_analysis: RequestAnalysis,
    correlated_metrics: CorrelatedMetrics,
    doc_citations: List[DocCitation],
    evidence_items: List[EvidenceItem],
) -> Tuple[List[RankedCause], bool, List[str]]:
    """
    Generate up to 3 evidence-backed probable causes using transparent scoring.
    Never forces 3 diagnoses when fewer are supported; returns an explicit
    insufficient-evidence result when evidence is inadequate.
    """
    by_type = _evidence_ids_by_type(evidence_items)
    missing_global = _collect_missing_info(evidence_items, request_analysis, correlated_metrics, doc_citations)
    all_ev_ids = [e.evidence_id for e in evidence_items]
    req_err_ids = by_type.get("request_log", []) + by_type.get("response_log", []) + by_type.get("error_message", [])
    doc_ids = [c.evidence_id for c in doc_citations[:2]]
    met_ids = correlated_metrics.evidence_ids if correlated_metrics.matched_rows_count > 0 else []

    if category == FailureCategory.UNKNOWN:
        refs = all_ev_ids[:3]
        supporting = [
            EvidenceReference(evidence_id=eid, summary="Partial evidence inspected; insufficient signals to establish root cause.")
            for eid in refs
        ]
        uncertain_cause = RankedCause(
            rank=1,
            cause_title="Insufficient or ambiguous evidence to determine root cause",
            explanation=(
                "Supplied inputs lack corroborating request/response headers, detailed error messages, "
                "or matching endpoint telemetry within the failure window. Rather than speculating, "
                "this case is marked uncertain until additional logs or traces are provided."
            ),
            failure_category=FailureCategory.UNKNOWN.value,
            confidence_score=0.22,
            confidence_label=ConfidenceLabel.LOW.value,
            supporting_evidence=supporting,
            contradictory_evidence=[],
            missing_information=missing_global or ["Detailed error message, full response headers, and correlated metrics."],
            evidence_references=refs,
            diagnosis_status="Insufficient Evidence",
        )
        return [uncertain_cause], True, missing_global

    candidates: List[RankedCause] = []
    combined_lower = "\n".join(e.content for e in evidence_items if e.source_type != "metric").lower()
    contradictions_refs = [
        EvidenceReference(
            evidence_id=(met_ids[0] if met_ids else (all_ev_ids[0] if all_ev_ids else "EVD-MET-001")),
            summary=sig,
        )
        for sig in correlated_metrics.contradictory_signals
    ]

    def _add_candidate(
        title: str,
        explanation: str,
        cat: FailureCategory,
        base_score: float,
        supp: List[EvidenceReference],
        contra: List[EvidenceReference],
        miss: List[str],
        status: str = "Probable Cause",
    ):
        # Penalize contradictions and missing info transparently
        penalty = 0.22 * len(contra) + 0.04 * min(3, len(miss))
        final_score = round(max(0.12, min(0.94, base_score - penalty)), 2)
        if contra and final_score > 0.68:
            final_score = 0.65
        refs = sorted({r.evidence_id for r in supp + contra if r.evidence_id})
        candidates.append(
            RankedCause(
                rank=len(candidates) + 1,
                cause_title=title,
                explanation=explanation,
                failure_category=cat.value,
                confidence_score=final_score,
                confidence_label=_confidence_label(final_score),
                supporting_evidence=supp,
                contradictory_evidence=contra,
                missing_information=miss,
                evidence_references=refs,
                diagnosis_status=status if not contra else "Weakly Supported (Contradicted by Metrics)",
            )
        )

    # Primary cause builders per failure category
    if category == FailureCategory.REQUEST_VALIDATION:
        fields = ", ".join(request_analysis.invalid_payload_fields) or "required payload field(s)"
        supp = [
            EvidenceReference(evidence_id=eid, summary=f"Log/error indicates validation failure on {fields}.")
            for eid in req_err_ids[:2]
        ] + [
            EvidenceReference(evidence_id=did, summary="API documentation specifies required request schema fields.")
            for did in doc_ids[:1]
        ]
        score = 0.72 + (0.12 if request_analysis.invalid_payload_fields else 0.0) + (0.10 if doc_ids else 0.0)
        _add_candidate(
            title=f"Client request failed schema validation ({fields})",
            explanation=(
                f"The request to {request_analysis.endpoint or 'the endpoint'} returned HTTP {request_analysis.status_code or 400} "
                f"with validation errors referencing {fields}. Documentation citations confirm the field/schema constraints."
            ),
            cat=FailureCategory.REQUEST_VALIDATION,
            base_score=score,
            supp=supp,
            contra=contradictions_refs,
            miss=[m for m in missing_global if "metrics" not in m.lower()][:2],
        )
        if request_analysis.missing_headers:
            _add_candidate(
                title=f"Missing or invalid request header ({', '.join(request_analysis.missing_headers)})",
                explanation="Required HTTP headers were absent or malformed in the logged request.",
                cat=FailureCategory.REQUEST_VALIDATION,
                base_score=0.52,
                supp=[EvidenceReference(evidence_id=eid, summary="Header inspection detected missing header.") for eid in req_err_ids[:1]],
                contra=[],
                miss=["Full raw gateway ingress header capture."],
                status="Secondary Possibility",
            )

    elif category == FailureCategory.AUTHENTICATION:
        is_expired = "expired" in combined_lower
        title = "Expired authentication token (JWT / Bearer)" if is_expired else "Invalid or missing authentication credentials"
        supp = [
            EvidenceReference(evidence_id=eid, summary="Auth rejection details captured in redacted logs/error.")
            for eid in req_err_ids[:2]
        ] + [
            EvidenceReference(evidence_id=did, summary="API docs specify bearer/token authentication requirements.")
            for did in doc_ids[:1]
        ]
        score = 0.74 + (0.10 if request_analysis.auth_issues else 0.0) + (0.08 if doc_ids else 0.0)
        _add_candidate(
            title=title,
            explanation=(
                f"HTTP {request_analysis.status_code or 401} combined with authentication error signals indicates "
                "the client presented an expired, malformed, or missing token (redacted from display)."
            ),
            cat=FailureCategory.AUTHENTICATION,
            base_score=score,
            supp=supp,
            contra=contradictions_refs,
            miss=["Identity provider token issuance/expiry audit event (exp claim timestamp)."],
        )
        if not is_expired:
            _add_candidate(
                title="Signing key (JWKS) rotation mismatch or revoked API key",
                explanation="Token may have been signed with an older key or revoked prior to the request.",
                cat=FailureCategory.AUTHENTICATION,
                base_score=0.44,
                supp=[EvidenceReference(evidence_id=eid, summary="HTTP 401 without explicit expiry string.") for eid in req_err_ids[:1]],
                contra=[],
                miss=["Gateway JWKS cache age and IAM revocation logs."],
                status="Secondary Possibility",
            )

    elif category == FailureCategory.AUTHORIZATION:
        supp = [
            EvidenceReference(evidence_id=eid, summary="Logs indicate insufficient role/scope permissions.")
            for eid in req_err_ids[:2]
        ] + [
            EvidenceReference(evidence_id=did, summary="Documentation defines required RBAC role/scope.")
            for did in doc_ids[:1]
        ]
        _add_candidate(
            title="Caller lacks required RBAC role or OAuth scope for endpoint",
            explanation=(
                f"Authentication succeeded or was evaluated, but access to {request_analysis.endpoint or 'the resource'} "
                f"was denied (HTTP {request_analysis.status_code or 403}) due to missing permissions or tenant scope."
            ),
            cat=FailureCategory.AUTHORIZATION,
            base_score=0.76 + (0.08 if doc_ids else 0.0),
            supp=supp,
            contra=contradictions_refs,
            miss=["IAM policy evaluation trace and caller role assignment record."],
        )

    elif category == FailureCategory.RATE_LIMITING:
        supp = [
            EvidenceReference(evidence_id=eid, summary="429 / throttling response and rate-limit error text observed.")
            for eid in req_err_ids[:2]
        ] + [
            EvidenceReference(evidence_id=did, summary="API documentation defines rate-limit quota and Retry-After behavior.")
            for did in doc_ids[:1]
        ]
        if met_ids and any("traffic spike" in a.lower() for a in correlated_metrics.detected_anomalies):
            supp.append(EvidenceReference(evidence_id=met_ids[0], summary="Correlated metrics show traffic spike in failure window."))
        _add_candidate(
            title="Client or tenant exceeded documented API rate-limit quota",
            explanation=(
                "The request was throttled (HTTP 429) after exceeding allowed request rate thresholds. "
                + (
                    "Correlated metrics show aggregate traffic remained modest, pointing to per-client/key bursting."
                    if correlated_metrics.contradictory_signals
                    else "Correlated metrics and documentation support quota exhaustion."
                )
            ),
            cat=FailureCategory.RATE_LIMITING,
            base_score=0.78 + (0.08 if doc_ids else 0.0),
            supp=supp,
            contra=contradictions_refs,
            miss=["Per-API-key rate-limiter counter breakdown from gateway."],
        )

    elif category == FailureCategory.TIMEOUT:
        has_dep_lat = any("dependency" in a.lower() or "latency" in a.lower() for a in correlated_metrics.detected_anomalies)
        supp = [
            EvidenceReference(evidence_id=eid, summary="Timeout error or high response latency observed in logs.")
            for eid in req_err_ids[:2]
        ]
        if met_ids and has_dep_lat:
            supp.append(EvidenceReference(evidence_id=met_ids[0], summary="Metrics show P95/dependency latency spike during failure window."))
        if doc_ids:
            supp.append(EvidenceReference(evidence_id=doc_ids[0], summary="Documentation specifies gateway/upstream timeout thresholds."))

        # Check Scenario 9 style contradiction: timeout reported, but metrics show normal latency & healthy deps!
        if correlated_metrics.contradictory_signals:
            _add_candidate(
                title="Isolated request timeout or client-side/network timeout (not supported by endpoint metrics)",
                explanation=(
                    "Although the request log reports a timeout / 504, correlated endpoint telemetry shows low P95 latency "
                    "and healthy upstream dependencies during the same window. This contradicts systemic service overload "
                    "and suggests an isolated network stall, misrouted call, or client-configured short timeout."
                ),
                cat=FailureCategory.TIMEOUT,
                base_score=0.72,
                supp=supp,
                contra=contradictions_refs,
                miss=["Per-hop distributed trace spans and client-side timeout configuration."],
            )
            _add_candidate(
                title="Systemic upstream latency degradation or resource saturation",
                explanation="Initial hypothesis of global endpoint saturation is contradicted by healthy P95 latency and low error rate.",
                cat=FailureCategory.DEPENDENCY_FAILURE,
                base_score=0.45,
                supp=[EvidenceReference(evidence_id=eid, summary="504/timeout symptom initially suggests upstream slowness.") for eid in req_err_ids[:1]],
                contra=contradictions_refs,
                miss=["Downstream service telemetry confirming any micro-burst."],
                status="Contradicted by Metrics",
            )
        else:
            _add_candidate(
                title="Downstream dependency latency spike caused gateway/request timeout",
                explanation=(
                    f"Request latency ({request_analysis.latency_ms or 'elevated'} ms) and correlated P95/dependency telemetry "
                    "exceeded documented timeout limits during the incident window."
                ),
                cat=FailureCategory.TIMEOUT,
                base_score=0.76 + (0.12 if has_dep_lat else 0.0) + (0.06 if doc_ids else 0.0),
                supp=supp,
                contra=[],
                miss=["Distributed trace span timings for the slowest downstream SQL/RPC hop."],
            )

    elif category == FailureCategory.DEPENDENCY_FAILURE:
        supp = [
            EvidenceReference(evidence_id=eid, summary="Upstream dependency / 503 error indicators in logs.")
            for eid in req_err_ids[:2]
        ]
        if met_ids and correlated_metrics.dependency_health in {"unhealthy", "degraded", "down", "timeout", "critical"}:
            supp.append(EvidenceReference(evidence_id=met_ids[0], summary=f"Metrics confirm upstream dependency status '{correlated_metrics.dependency_health}'."))
        if doc_ids:
            supp.append(EvidenceReference(evidence_id=doc_ids[0], summary="API docs describe dependency failure / 503 behavior."))
        _add_candidate(
            title="Upstream dependency outage or open circuit breaker",
            explanation=(
                f"HTTP {request_analysis.status_code or 503} combined with upstream error messages "
                "and correlated dependency health telemetry points to an unhealthy downstream service."
            ),
            cat=FailureCategory.DEPENDENCY_FAILURE,
            base_score=0.77 + (0.12 if correlated_metrics.dependency_health == "unhealthy" else 0.0),
            supp=supp,
            contra=contradictions_refs,
            miss=["Upstream service internal error logs and incident status."],
        )

    else:  # SERVER_SIDE
        supp = [
            EvidenceReference(evidence_id=eid, summary="Application exception / HTTP 500 error details in logs.")
            for eid in req_err_ids[:2]
        ]
        if met_ids and any("error rate" in a.lower() for a in correlated_metrics.detected_anomalies):
            supp.append(EvidenceReference(evidence_id=met_ids[0], summary="Correlated metrics show elevated 5xx error rate."))
        if doc_ids:
            supp.append(EvidenceReference(evidence_id=doc_ids[0], summary="API docs define 500 error handling and troubleshooting."))
        _add_candidate(
            title="Unhandled server-side application exception during request processing",
            explanation=(
                f"Logs and error output for {request_analysis.endpoint or 'the endpoint'} show an unhandled server exception "
                f"resulting in HTTP {request_analysis.status_code or 500}."
            ),
            cat=FailureCategory.SERVER_SIDE,
            base_score=0.78 + (0.08 if met_ids else 0.0),
            supp=supp,
            contra=contradictions_refs,
            miss=["Recent deployment commit SHA and full debug-level input state (non-PII)."],
        )
        if correlated_metrics.cpu_pct and correlated_metrics.cpu_pct >= 80:
            _add_candidate(
                title="Compute resource saturation contributing to server instability",
                explanation=f"Correlated metrics indicate high CPU ({correlated_metrics.cpu_pct}%) during the failure window.",
                cat=FailureCategory.SERVER_SIDE,
                base_score=0.58,
                supp=[EvidenceReference(evidence_id=met_ids[0], summary="High CPU/memory utilization observed.")],
                contra=[],
                miss=["Container OOMKill / autoscaler event history."],
                status="Secondary Possibility",
            )

    # Sort descending by confidence_score and re-number ranks 1..N (max 3)
    candidates.sort(key=lambda c: c.confidence_score, reverse=True)
    candidates = candidates[:3]
    for idx, c in enumerate(candidates, start=1):
        c.rank = idx

    return candidates, False, missing_global


def merge_and_validate_ai_causes(
    ai_result: Optional[GeminiStructuredDiagnosis],
    fallback_causes: List[RankedCause],
    evidence_items: List[EvidenceItem],
    correlated_metrics: CorrelatedMetrics,
) -> Tuple[List[RankedCause], List[str]]:
    """
    Validate Gemini AI output against actual evidence IDs and guardrails.
    If AI cited invalid/fabricated evidence IDs or unsupported claims, penalize/strip them
    and fall back cleanly when necessary.
    """
    if not ai_result or not ai_result.probable_causes:
        return fallback_causes, []

    valid_ids: Set[str] = {e.evidence_id for e in evidence_items}
    validation_notes: List[str] = []
    validated: List[RankedCause] = []

    for idx, raw in enumerate(ai_result.probable_causes[:3], start=1):
        title = str(raw.get("cause_title") or "").strip()
        explanation = str(raw.get("explanation") or "").strip()
        if not title or not explanation:
            continue

        raw_supp = raw.get("supporting_evidence") or []
        supp_refs: List[EvidenceReference] = []
        dropped = 0
        for item in raw_supp:
            if isinstance(item, dict):
                eid = str(item.get("evidence_id") or "").strip()
                summ = str(item.get("summary") or "").strip()
                if eid in valid_ids and summ:
                    supp_refs.append(EvidenceReference(evidence_id=eid, summary=summ))
                else:
                    dropped += 1

        raw_contra = raw.get("contradictory_evidence") or []
        contra_refs: List[EvidenceReference] = []
        for item in raw_contra:
            if isinstance(item, dict):
                eid = str(item.get("evidence_id") or "").strip()
                summ = str(item.get("summary") or "").strip()
                if eid in valid_ids and summ:
                    contra_refs.append(EvidenceReference(evidence_id=eid, summary=summ))

        if dropped > 0:
            validation_notes.append(f"Dropped {dropped} AI-cited reference(s) not present in actual evidence inventory.")

        if not supp_refs:
            # Do not accept an unsupported AI claim without verified evidence
            continue

        try:
            score = float(raw.get("confidence_score", 0.5))
        except (TypeError, ValueError):
            score = 0.5
        if dropped > 0:
            score -= 0.12 * dropped
        if correlated_metrics.contradictory_signals and not contra_refs:
            # Ensure deterministic contradiction signals are never hidden by AI
            met_eid = correlated_metrics.evidence_ids[0] if correlated_metrics.evidence_ids else supp_refs[0].evidence_id
            for sig in correlated_metrics.contradictory_signals:
                contra_refs.append(EvidenceReference(evidence_id=met_eid, summary=sig))
            score = min(score, 0.65)

        score = round(max(0.10, min(0.94, score)), 2)
        status = str(raw.get("diagnosis_status") or "Probable Cause")
        if "confirmed root cause" in status.lower():
            status = "Probable Cause"

        refs = sorted({r.evidence_id for r in supp_refs + contra_refs})
        validated.append(
            RankedCause(
                rank=idx,
                cause_title=title,
                explanation=explanation,
                failure_category=str(raw.get("failure_category") or ai_result.failure_category),
                confidence_score=score,
                confidence_label=_confidence_label(score),
                supporting_evidence=supp_refs,
                contradictory_evidence=contra_refs,
                missing_information=[str(m) for m in (raw.get("missing_information") or []) if m],
                evidence_references=refs,
                diagnosis_status=status,
            )
        )

    if not validated:
        validation_notes.append("AI output lacked verifiable evidence references; reverted to deterministic ranked causes.")
        return fallback_causes, validation_notes

    validated.sort(key=lambda c: c.confidence_score, reverse=True)
    for i, c in enumerate(validated, start=1):
        c.rank = i
    return validated, validation_notes
