"""FR-07 & Stage 8: Safe, non-destructive verification guidance generator with safety guardrails."""

import re
from typing import List

from backend.app.schemas.diagnosis import (
    CorrelatedMetrics,
    DocCitation,
    FailureCategory,
    RequestAnalysis,
    VerificationStep,
)

# Forbidden destructive/mutating command patterns
_UNSAFE_ACTION_PATTERN = re.compile(
    r"\b(?:restart|reboot|kill\s+-9|delete\s+from|drop\s+table|truncate\s+table|update\s+\w+\s+set|"
    r"insert\s+into|alter\s+table|kubectl\s+delete|kubectl\s+apply|kubectl\s+scale|"
    r"rotate\s+key|revoke\s+token|flushdb|flushall|rm\s+-rf|curl\s+-X\s+(?:POST|PUT|DELETE|PATCH)|"
    r"automatically\s+retry|replay\s+production)\b",
    re.I,
)


def is_safe_verification_action(text: str) -> bool:
    """Ensure a recommended step is strictly read-only and non-destructive."""
    return not bool(_UNSAFE_ACTION_PATTERN.search(text or ""))


def generate_verification_steps(
    category: FailureCategory,
    request_analysis: RequestAnalysis,
    correlated_metrics: CorrelatedMetrics,
    doc_citations: List[DocCitation],
    is_uncertain: bool,
) -> List[VerificationStep]:
    """Generate safe, read-only, non-destructive verification steps tailored to the diagnosis."""
    ep = request_analysis.endpoint or "the target endpoint"
    req_id = request_analysis.request_id or request_analysis.correlation_id or "<request_id>"
    steps: List[VerificationStep] = []

    if is_uncertain or category == FailureCategory.UNKNOWN:
        steps = [
            VerificationStep(
                step_number=1,
                recommended_action=f"Inspect full structured gateway and application logs for correlation ID {req_id} around {request_analysis.timestamp or 'the failure timestamp'}.",
                reason="Supplied evidence lacks complete request/response context or stack details needed for high-confidence classification.",
                expected_observation="Complete HTTP status code, response body error code, and server-side exception or upstream call trace.",
                required_access_level="Developer (Read-Only)",
                escalation_recommendation="Escalate to Service Owner if logs are absent from centralized observability.",
            ),
            VerificationStep(
                step_number=2,
                recommended_action=f"Query read-only APM/metrics dashboard for {ep} covering +/-30 minutes around the incident.",
                reason="Determine whether the failure was isolated to a single request or reflects elevated endpoint error rates or latency.",
                expected_observation="Baseline vs. incident P95 latency, 4xx/5xx counts, and dependency health status.",
                required_access_level="SRE / On-Call (Read-Only)",
                escalation_recommendation=None,
            ),
            VerificationStep(
                step_number=3,
                recommended_action="Compare client request headers and payload schema against the official API specification.",
                reason="Rule out missing required headers, malformed JSON fields, or stale auth credentials.",
                expected_observation="Confirmation of whether client request conforms to documented schema and auth requirements.",
                required_access_level="API Consumer",
                escalation_recommendation=None,
            ),
        ]
        return steps

    if category == FailureCategory.AUTHENTICATION:
        steps = [
            VerificationStep(
                step_number=1,
                recommended_action="Inspect token metadata (exp, iat, iss, aud claims) locally using a read-only JWT decoder without logging raw credentials.",
                reason="Verify whether the bearer token expired before the request timestamp or targets an unexpected issuer/audience.",
                expected_observation="Token `exp` timestamp earlier than request timestamp or mismatched `iss`/`aud` claim.",
                required_access_level="API Consumer",
                escalation_recommendation=None,
            ),
            VerificationStep(
                step_number=2,
                recommended_action=f"Check API gateway authentication audit logs (read-only) for request ID {req_id}.",
                reason="Confirm exact token validation failure reason (expired, signature mismatch, missing header, or revoked key ID).",
                expected_observation="Gateway auth plugin log showing specific rejection code (e.g., token_expired, invalid_kid).",
                required_access_level="SRE / On-Call (Read-Only)",
                escalation_recommendation="Escalate to Identity/Auth Platform team if valid, unexpired tokens are rejected due to JWKS key rotation lag.",
            ),
            VerificationStep(
                step_number=3,
                recommended_action="Verify client clock synchronization and token refresh workflow configuration in staging/non-production.",
                reason="Prevent recurring authentication failures without altering production credentials directly.",
                expected_observation="Token refresh triggers prior to expiry and system clock skew is within tolerance.",
                required_access_level="Developer (Read-Only)",
                escalation_recommendation=None,
            ),
        ]
    elif category == FailureCategory.AUTHORIZATION:
        steps = [
            VerificationStep(
                step_number=1,
                recommended_action="Inspect non-sensitive token scope/role claims in a read-only decoder and compare against documented endpoint permissions.",
                reason="Confirm whether the caller principal possesses the required RBAC role or OAuth scope for this endpoint.",
                expected_observation="Missing required scope or role in token claims compared to API documentation.",
                required_access_level="API Consumer",
                escalation_recommendation="Escalate to Tenant/IAM Administrator if scope assignment is managed centrally.",
            ),
            VerificationStep(
                step_number=2,
                recommended_action=f"Review authorization policy evaluation logs (read-only) for {ep} and correlation ID {req_id}.",
                reason="Determine whether denial came from gateway scope enforcement, tenant boundary check, or resource ownership ACL.",
                expected_observation="Policy decision log identifying the specific missing permission or tenant mismatch.",
                required_access_level="SRE / On-Call (Read-Only)",
                escalation_recommendation="Escalate to Security/IAM team if policy configuration differs from documented endpoint permissions.",
            ),
        ]
    elif category == FailureCategory.REQUEST_VALIDATION:
        missing_str = ", ".join(request_analysis.invalid_payload_fields or request_analysis.missing_headers) or "documented required fields/headers"
        steps = [
            VerificationStep(
                step_number=1,
                recommended_action=f"Validate a sanitized request payload structure against the documented schema for {ep}, focusing on: {missing_str}.",
                reason="Identify missing required fields, type mismatches, enum violations, or missing headers without mutating production state.",
                expected_observation="Exact field-level discrepancy between client request schema and API documentation.",
                required_access_level="API Consumer",
                escalation_recommendation=None,
            ),
            VerificationStep(
                step_number=2,
                recommended_action=f"Check API gateway/schema validation logs (read-only) for request ID {req_id}.",
                reason="Confirm whether rejection occurred at the API gateway schema validator or inside application business-rule validation.",
                expected_observation="Structured validation error listing exact JSON path and constraint violated.",
                required_access_level="Developer (Read-Only)",
                escalation_recommendation="Escalate to API Maintainers if error response contradicts published OpenAPI/API documentation.",
            ),
        ]
    elif category == FailureCategory.RATE_LIMITING:
        steps = [
            VerificationStep(
                step_number=1,
                recommended_action="Inspect HTTP response headers (X-RateLimit-Limit, X-RateLimit-Remaining, X-RateLimit-Reset, Retry-After) from the captured response.",
                reason="Determine the exact quota bucket exhausted (per-IP, per-API-key, or global) and reset window.",
                expected_observation="X-RateLimit-Remaining=0 and Retry-After duration matching documented rate-limit policy.",
                required_access_level="API Consumer",
                escalation_recommendation=None,
            ),
            VerificationStep(
                step_number=2,
                recommended_action=f"Query read-only gateway rate-limiter telemetry for {ep} grouped by client/tenant identifier.",
                reason="Distinguish a single noisy client/retry storm from an unexpected global traffic spike.",
                expected_observation="Per-client request rate exceeding documented threshold during the incident window.",
                required_access_level="SRE / On-Call (Read-Only)",
                escalation_recommendation="Escalate to API Platform team if legitimate business traffic requires a documented quota tier review.",
            ),
        ]
    elif category == FailureCategory.TIMEOUT:
        steps = [
            VerificationStep(
                step_number=1,
                recommended_action=f"Inspect distributed trace spans (read-only) for trace ID {request_analysis.trace_id or req_id} across {ep} and downstream services.",
                reason="Isolate whether latency accumulated inside application compute, database queries, or an external upstream dependency.",
                expected_observation="Span breakdown showing which hop exceeded the configured gateway/client timeout threshold.",
                required_access_level="Developer (Read-Only)",
                escalation_recommendation=None,
            ),
            VerificationStep(
                step_number=2,
                recommended_action="Compare observed request latency against gateway timeout configuration and documented SLA thresholds.",
                reason="Verify whether the timeout occurred at the client, API gateway, or upstream proxy boundary.",
                expected_observation="Request latency matching or slightly exceeding documented gateway timeout (e.g., 5000 ms or 30000 ms).",
                required_access_level="SRE / On-Call (Read-Only)",
                escalation_recommendation="Escalate to Downstream Dependency Owner if upstream P95/P99 latency breached SLA.",
            ),
        ]
    elif category == FailureCategory.DEPENDENCY_FAILURE:
        steps = [
            VerificationStep(
                step_number=1,
                recommended_action="Check read-only health-check endpoints, circuit-breaker metrics, and upstream status dashboards for the linked dependency.",
                reason="Confirm whether upstream outage or circuit-breaker open state aligns with the failure window.",
                expected_observation="Degraded upstream health status, elevated dependency latency, or open circuit-breaker telemetry.",
                required_access_level="SRE / On-Call (Read-Only)",
                escalation_recommendation="Escalate to Upstream Dependency Team or Incident Commander if external/internal dependency remains unhealthy.",
            ),
            VerificationStep(
                step_number=2,
                recommended_action=f"Review application outbound HTTP/RPC error logs (read-only) for correlation ID {req_id}.",
                reason="Verify exact upstream status code, connection error, or DNS/TLS failure without sending live test traffic.",
                expected_observation="Outbound call failure record matching the dependency degradation window.",
                required_access_level="Developer (Read-Only)",
                escalation_recommendation=None,
            ),
        ]
    else:  # SERVER_SIDE
        steps = [
            VerificationStep(
                step_number=1,
                recommended_action=f"Inspect full application exception stack trace and deployment version metadata (read-only) for request ID {req_id}.",
                reason="Identify the exact unhandled exception class, code module, and whether a recent release correlates with the error onset.",
                expected_observation="Exception stack trace pointing to failing handler or null/data-state edge case.",
                required_access_level="Developer (Read-Only)",
                escalation_recommendation="Escalate to Backend Service On-Call if 5xx error rate impacts multiple requests or tenants.",
            ),
            VerificationStep(
                step_number=2,
                recommended_action=f"Review host CPU, memory, and pod restart/OOM events (read-only) for {ep} during the incident window.",
                reason="Rule out resource exhaustion or container instability contributing to 500 errors.",
                expected_observation="Telemetry confirming normal or saturated compute resources alongside 5xx surge.",
                required_access_level="SRE / On-Call (Read-Only)",
                escalation_recommendation="Escalate to Infrastructure/SRE if container OOMKills or resource saturation are observed.",
            ),
        ]

    # Contradiction-aware extra step
    if correlated_metrics.contradictory_signals:
        steps.append(
            VerificationStep(
                step_number=len(steps) + 1,
                recommended_action="Reconcile contradictory telemetry by verifying log timestamps, endpoint routing aliases, and environment tags (prod vs. staging) in read-only observability.",
                reason="Correlated metrics contradict the initial failure hypothesis, indicating possible isolated client error, stale metrics, or misrouted traffic.",
                expected_observation="Confirmation of why aggregate metrics remained healthy despite the recorded request failure.",
                required_access_level="SRE / On-Call (Read-Only)",
                escalation_recommendation=None,
            )
        )

    # Final safety assertion pass
    safe_steps: List[VerificationStep] = []
    for idx, step in enumerate(steps, start=1):
        if is_safe_verification_action(step.recommended_action):
            step.step_number = idx
            step.is_read_only = True
            safe_steps.append(step)
    return safe_steps
