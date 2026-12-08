"""FR-03: Request and response log parser and anomaly analyzer (secret-safe)."""

import json
import re
from typing import Any, Dict, List, Optional

from backend.app.schemas.diagnosis import EvidenceItem, RequestAnalysis
from backend.app.security.redactor import redact_dict, redact_text

_HTTP_LINE_RE = re.compile(
    r"\b(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+(/[^\s\"'?]+(?:\?[^\s\"']*)?)"
)
_STATUS_RE = re.compile(r"\b(?:status(?:_code)?|http_status|code)\s*[:=]\s*(\d{3})\b|\bHTTP/\d(?:\.\d)?\s+(\d{3})\b", re.I)
_LATENCY_RE = re.compile(r"\b(?:latency_ms|duration_ms|response_time_ms|elapsed_ms|latency)\s*[:=]\s*([\d.]+)", re.I)
_ID_PATTERNS = {
    "request_id": re.compile(r'(?i)(?:x-request-id|request_id|req_id)["\']?\s*[:=]\s*["\']?([A-Za-z0-9\-_.:]+)'),
    "correlation_id": re.compile(r'(?i)(?:x-correlation-id|correlation_id|corr_id)["\']?\s*[:=]\s*["\']?([A-Za-z0-9\-_.:]+)'),
    "trace_id": re.compile(r'(?i)(?:x-trace-id|trace_id|traceparent)["\']?\s*[:=]\s*["\']?([A-Za-z0-9\-_.:]+)'),
}


def _try_parse_json(text: str) -> Optional[Dict[str, Any]]:
    s = text.strip()
    if not s.startswith("{"):
        return None
    try:
        obj = json.loads(s)
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        return None


def _summarize_payload_metadata(payload: Any) -> Dict[str, Any]:
    """Extract schema/structural metadata from payload without exposing sensitive values."""
    if payload is None:
        return {}
    if isinstance(payload, dict):
        field_types = {}
        redacted_keys = []
        null_or_empty = []
        for k, v in payload.items():
            field_types[k] = type(v).__name__
            if v is None or v == "":
                null_or_empty.append(k)
            if isinstance(v, str) and "[REDACTED:" in v:
                redacted_keys.append(k)
        return {
            "top_level_keys": list(payload.keys()),
            "field_types": field_types,
            "null_or_empty_fields": null_or_empty,
            "redacted_fields": redacted_keys,
            "field_count": len(payload),
        }
    if isinstance(payload, list):
        return {"type": "array", "item_count": len(payload)}
    return {"type": type(payload).__name__, "length": len(str(payload))}


def analyze_request_evidence(evidence_items: List[EvidenceItem]) -> RequestAnalysis:
    """Inspect request, response, and error logs to populate RequestAnalysis safely."""
    method: Optional[str] = None
    endpoint: Optional[str] = None
    status_code: Optional[int] = None
    timestamp: Optional[str] = None
    latency_ms: Optional[float] = None
    req_headers: Dict[str, str] = {}
    resp_headers: Dict[str, str] = {}
    payload_meta: Dict[str, Any] = {}
    request_id: Optional[str] = None
    correlation_id: Optional[str] = None
    trace_id: Optional[str] = None

    missing_headers: List[str] = []
    invalid_fields: List[str] = []
    auth_issues: List[str] = []
    anomalies: List[str] = []

    req_items = [e for e in evidence_items if e.source_type == "request_log"]
    resp_items = [e for e in evidence_items if e.source_type == "response_log"]
    err_items = [e for e in evidence_items if e.source_type == "error_message"]

    for item in req_items + resp_items + err_items:
        if not timestamp and item.timestamp:
            timestamp = item.timestamp
        if not endpoint and item.endpoint:
            endpoint = item.endpoint

        parsed = _try_parse_json(item.content)
        if parsed:
            if not method and parsed.get("method"):
                method = str(parsed["method"]).upper()
            if not endpoint and (parsed.get("endpoint") or parsed.get("path") or parsed.get("url")):
                ep_raw = str(parsed.get("endpoint") or parsed.get("path") or parsed.get("url"))
                endpoint = ep_raw.split("?")[0]
            if status_code is None:
                for k in ("status_code", "status", "http_status"):
                    if parsed.get(k) is not None:
                        try:
                            status_code = int(parsed[k])
                            break
                        except (TypeError, ValueError):
                            pass
            if latency_ms is None:
                for k in ("latency_ms", "duration_ms", "response_time_ms", "elapsed_ms"):
                    if parsed.get(k) is not None:
                        try:
                            latency_ms = float(parsed[k])
                            break
                        except (TypeError, ValueError):
                            pass
            if not timestamp:
                for k in ("timestamp", "ts", "time", "created_at"):
                    if parsed.get(k):
                        timestamp = str(parsed[k])
                        break

            headers_obj = parsed.get("headers") or parsed.get("request_headers")
            if isinstance(headers_obj, dict) and item.source_type == "request_log":
                clean_h, _ = redact_dict({str(k): str(v) for k, v in headers_obj.items()})
                req_headers.update(clean_h)
            resp_h_obj = parsed.get("response_headers") or (
                parsed.get("headers") if item.source_type == "response_log" else None
            )
            if isinstance(resp_h_obj, dict):
                clean_rh, _ = redact_dict({str(k): str(v) for k, v in resp_h_obj.items()})
                resp_headers.update(clean_rh)

            if item.source_type == "request_log":
                body_obj = parsed.get("body") or parsed.get("payload") or parsed.get("request_body")
                if body_obj is not None:
                    payload_meta = _summarize_payload_metadata(body_obj)

            for id_key, aliases in (
                ("request_id", ("request_id", "x-request-id", "req_id")),
                ("correlation_id", ("correlation_id", "x-correlation-id", "corr_id")),
                ("trace_id", ("trace_id", "x-trace-id", "traceparent")),
            ):
                val = None
                for alias in aliases:
                    if parsed.get(alias):
                        val = str(parsed[alias])
                        break
                    if isinstance(headers_obj, dict):
                        for hk, hv in headers_obj.items():
                            if hk.lower() == alias:
                                val = str(hv)
                                break
                if val:
                    if id_key == "request_id" and not request_id:
                        request_id = val
                    elif id_key == "correlation_id" and not correlation_id:
                        correlation_id = val
                    elif id_key == "trace_id" and not trace_id:
                        trace_id = val

        # Regex fallbacks on raw text
        if not method or not endpoint:
            m_http = _HTTP_LINE_RE.search(item.content)
            if m_http:
                method = method or m_http.group(1).upper()
                endpoint = endpoint or m_http.group(2).split("?")[0]
        if status_code is None:
            m_st = _STATUS_RE.search(item.content)
            if m_st:
                status_code = int(m_st.group(1) or m_st.group(2))
        if latency_ms is None:
            m_lat = _LATENCY_RE.search(item.content)
            if m_lat:
                latency_ms = float(m_lat.group(1))
        if not request_id:
            m_rid = _ID_PATTERNS["request_id"].search(item.content)
            if m_rid:
                request_id = m_rid.group(1)
        if not correlation_id:
            m_cid = _ID_PATTERNS["correlation_id"].search(item.content)
            if m_cid:
                correlation_id = m_cid.group(1)
        if not trace_id:
            m_tid = _ID_PATTERNS["trace_id"].search(item.content)
            if m_tid:
                trace_id = m_tid.group(1)

    combined_text = "\n".join(e.content for e in req_items + resp_items + err_items)
    combined_lower = combined_text.lower()

    # Check common anomalies and missing fields
    if req_items and not req_headers.get("Content-Type") and not req_headers.get("content-type"):
        if method in {"POST", "PUT", "PATCH"}:
            missing_headers.append("Content-Type")
    if "missing header" in combined_lower or "missing required header" in combined_lower:
        for h_match in re.findall(r"(?i)missing(?:\s+required)?\s+header[:\s]+([A-Za-z0-9\-_]+)", combined_text):
            if h_match not in missing_headers:
                missing_headers.append(h_match)

    # Detect invalid payload fields from error/response text
    for f_match in re.findall(
        r"(?i)(?:missing required field|invalid field|field|property)\s*['\"`]?([a-zA-Z0-9_.\-]+)['\"`]?\s*(?:is required|is missing|must be|invalid|validation failed)",
        combined_text,
    ):
        if f_match not in invalid_fields:
            invalid_fields.append(f_match)
    for f_match in re.findall(
        r"(?i)(?:missing|required)\s+(?:field|parameter|property)\s*[:=]?\s*['\"`]?([a-zA-Z0-9_.\-]+)['\"`]?",
        combined_text,
    ):
        if f_match not in invalid_fields:
            invalid_fields.append(f_match)

    # Auth issues
    if "expired" in combined_lower and ("token" in combined_lower or "jwt" in combined_lower or "auth" in combined_lower):
        auth_issues.append("Expired authentication token indicated in logs/error output.")
    if "invalid signature" in combined_lower or "invalid token" in combined_lower:
        auth_issues.append("Invalid or malformed authentication token signature.")
    if "missing authorization" in combined_lower or "no authorization header" in combined_lower:
        auth_issues.append("Missing Authorization header.")
        if "Authorization" not in missing_headers:
            missing_headers.append("Authorization")
    if "insufficient" in combined_lower and ("scope" in combined_lower or "permission" in combined_lower or "role" in combined_lower):
        auth_issues.append("Token lacks required scope or RBAC permission.")

    if latency_ms is not None and latency_ms >= 3000:
        anomalies.append(f"High observed request latency ({latency_ms:.0f} ms).")
    if not correlation_id and not request_id:
        anomalies.append("No request_id or correlation_id found in supplied logs.")
    if payload_meta.get("null_or_empty_fields"):
        anomalies.append(
            f"Null or empty payload fields present: {', '.join(payload_meta['null_or_empty_fields'])}."
        )

    clean_summary_req, _ = redact_dict(req_headers)
    clean_summary_resp, _ = redact_dict(resp_headers)

    return RequestAnalysis(
        method=method,
        endpoint=endpoint,
        status_code=status_code,
        timestamp=timestamp,
        latency_ms=latency_ms,
        request_headers=clean_summary_req,
        response_headers=clean_summary_resp,
        payload_metadata=payload_meta,
        request_id=request_id,
        correlation_id=correlation_id,
        trace_id=trace_id,
        missing_headers=missing_headers,
        invalid_payload_fields=invalid_fields,
        auth_issues=auth_issues,
        anomalies=anomalies,
    )
