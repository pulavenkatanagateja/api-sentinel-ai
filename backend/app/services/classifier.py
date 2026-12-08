"""FR-02: Multi-signal API failure classifier (never relies on HTTP status code alone)."""

from typing import Dict, List, Tuple

from backend.app.schemas.diagnosis import (
    CorrelatedMetrics,
    DocCitation,
    EvidenceItem,
    FailureCategory,
    RequestAnalysis,
)


def classify_failure(
    request_analysis: RequestAnalysis,
    correlated_metrics: CorrelatedMetrics,
    doc_citations: List[DocCitation],
    evidence_items: List[EvidenceItem],
) -> Tuple[FailureCategory, Dict[str, float], List[str]]:
    """
    Classify the API failure using status code, error text, request anomalies,
    correlated metrics, and retrieved documentation signals.
    """
    scores: Dict[str, float] = {cat.value: 0.0 for cat in FailureCategory}
    signals: List[str] = []

    status = request_analysis.status_code
    combined_text = "\n".join(
        e.content for e in evidence_items if e.source_type in {"request_log", "response_log", "error_message"}
    ).lower()
    doc_text = "\n".join(c.snippet for c in doc_citations).lower()

    # 1. Contextual text & log signals (strongest evidence beyond raw status)
    if any(k in combined_text for k in ("expired token", "token expired", "jwt expired", "invalid token", "invalid signature", "authentication failed", "missing authorization", "unauthorized", "invalid api key", "invalid_credentials")):
        scores[FailureCategory.AUTHENTICATION.value] += 0.55
        signals.append("Authentication keywords detected in error/log payload.")

    if any(k in combined_text for k in ("forbidden", "insufficient permissions", "insufficient scope", "access denied", "rbac", "missing role", "not authorized to access", "permission denied")):
        scores[FailureCategory.AUTHORIZATION.value] += 0.55
        signals.append("Authorization/RBAC scope keywords detected in error/log payload.")

    if any(k in combined_text for k in ("validation", "missing required field", "invalid field", "schema", "malformed", "bad request", "must be a", "required property", "unprocessable")):
        scores[FailureCategory.REQUEST_VALIDATION.value] += 0.55
        signals.append("Schema/payload validation keywords detected in error/log payload.")

    if any(k in combined_text for k in ("rate limit", "too many requests", "quota exceeded", "retry-after", "throttl", "x-ratelimit")):
        scores[FailureCategory.RATE_LIMITING.value] += 0.60
        signals.append("Rate-limiting/throttling keywords or Retry-After signals detected.")

    if any(k in combined_text for k in ("timeout", "timed out", "deadline exceeded", "gateway timeout", "read timeout", "connect timeout", "socket hang up")):
        scores[FailureCategory.TIMEOUT.value] += 0.55
        signals.append("Timeout/deadline-exceeded keywords detected in logs/errors.")

    if any(k in combined_text for k in ("upstream", "dependency", "downstream", "circuit breaker", "bad gateway", "service unavailable", "connection refused", "econnrefused", "payment gateway", "database connection")):
        scores[FailureCategory.DEPENDENCY_FAILURE.value] += 0.50
        signals.append("Upstream dependency / circuit-breaker signals detected.")

    if any(k in combined_text for k in ("nullpointer", "keyerror", "attributeerror", "unhandled exception", "traceback", "internal server error", "division by zero", "stack trace", "panic:")):
        scores[FailureCategory.SERVER_SIDE.value] += 0.55
        signals.append("Unhandled server exception / stack-trace indicator detected.")

    # 2. HTTP status code weighting (contextual, never standalone)
    if status == 401:
        scores[FailureCategory.AUTHENTICATION.value] += 0.35
        signals.append("HTTP 401 status aligns with authentication failure.")
    elif status == 403:
        scores[FailureCategory.AUTHORIZATION.value] += 0.35
        signals.append("HTTP 403 status aligns with authorization failure.")
    elif status in {400, 422}:
        scores[FailureCategory.REQUEST_VALIDATION.value] += 0.35
        signals.append(f"HTTP {status} status aligns with request validation failure.")
    elif status == 429:
        scores[FailureCategory.RATE_LIMITING.value] += 0.35
        signals.append("HTTP 429 status aligns with rate limiting.")
    elif status in {408, 504}:
        scores[FailureCategory.TIMEOUT.value] += 0.35
        signals.append(f"HTTP {status} status aligns with timeout.")
    elif status in {502, 503}:
        # Could be dependency failure or server overload
        scores[FailureCategory.DEPENDENCY_FAILURE.value] += 0.30
        scores[FailureCategory.SERVER_SIDE.value] += 0.15
        signals.append(f"HTTP {status} status suggests upstream dependency or service unavailability.")
    elif status == 500:
        scores[FailureCategory.SERVER_SIDE.value] += 0.30
        signals.append("HTTP 500 status aligns with server-side failure.")

    # 3. Request analysis signals
    if request_analysis.invalid_payload_fields or request_analysis.missing_headers:
        if "Authorization" in request_analysis.missing_headers:
            scores[FailureCategory.AUTHENTICATION.value] += 0.15
        else:
            scores[FailureCategory.REQUEST_VALIDATION.value] += 0.15

    if request_analysis.auth_issues:
        for issue in request_analysis.auth_issues:
            if "scope" in issue.lower() or "permission" in issue.lower():
                scores[FailureCategory.AUTHORIZATION.value] += 0.15
            else:
                scores[FailureCategory.AUTHENTICATION.value] += 0.15

    if request_analysis.latency_ms and request_analysis.latency_ms >= 3000:
        scores[FailureCategory.TIMEOUT.value] += 0.15

    # 4. Correlated metrics signals
    if correlated_metrics.matched_rows_count > 0:
        if correlated_metrics.dependency_health in {"unhealthy", "degraded", "down", "timeout", "critical"}:
            scores[FailureCategory.DEPENDENCY_FAILURE.value] += 0.25
            signals.append("Correlated metrics show unhealthy upstream dependency.")
        if correlated_metrics.p95_latency_ms and correlated_metrics.p95_latency_ms >= 3000:
            scores[FailureCategory.TIMEOUT.value] += 0.20
            signals.append("Correlated P95 latency spike supports timeout/latency degradation.")
        if any("traffic spike" in a.lower() for a in correlated_metrics.detected_anomalies):
            scores[FailureCategory.RATE_LIMITING.value] += 0.15

    # 5. Documentation reinforcement
    if "rate limit" in doc_text or "requests per minute" in doc_text:
        if scores[FailureCategory.RATE_LIMITING.value] > 0:
            scores[FailureCategory.RATE_LIMITING.value] += 0.10
    if "timeout" in doc_text and scores[FailureCategory.TIMEOUT.value] > 0:
        scores[FailureCategory.TIMEOUT.value] += 0.10

    # Determine winner or insufficient evidence
    non_unknown = {k: v for k, v in scores.items() if k != FailureCategory.UNKNOWN.value}
    best_cat, best_score = max(non_unknown.items(), key=lambda kv: kv[1])

    # Check if evidence is truly insufficient (no status, no strong text signals, or very weak total signal)
    has_rich_log = any(e.source_type in {"request_log", "response_log", "error_message"} and len(e.content.strip()) > 15 for e in evidence_items)
    if best_score < 0.35 or (not has_rich_log and status is None):
        scores[FailureCategory.UNKNOWN.value] = 0.85
        signals.append("Evidence is too sparse or ambiguous to assign a specific failure category reliably.")
        return FailureCategory.UNKNOWN, scores, signals

    # Also check if status is generic 500/400 with zero supporting details (e.g., Scenario 8 incomplete evidence)
    if best_score <= 0.35 and len(evidence_items) <= 2 and not request_analysis.invalid_payload_fields and not correlated_metrics.detected_anomalies:
        # Only status code was available without explanatory error message, logs, or metrics
        if len(combined_text.strip()) < 60:
            scores[FailureCategory.UNKNOWN.value] = 0.75
            signals.append("Only minimal status/snippet supplied without supporting logs, stack traces, or metrics.")
            return FailureCategory.UNKNOWN, scores, signals

    return FailureCategory(best_cat), scores, signals
