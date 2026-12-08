"""FR-04: Pandas-based endpoint and time-window metric correlation."""

import io
import json
from datetime import timedelta
from typing import List, Optional, Tuple

import pandas as pd

from backend.app.schemas.diagnosis import (
    CorrelatedMetrics,
    EvidenceItem,
    MetricTimelinePoint,
    RequestAnalysis,
)


def _normalize_endpoint(ep: Optional[str]) -> str:
    if not ep:
        return ""
    return ep.strip().split("?")[0].rstrip("/").lower()


def _parse_metrics_dataframe(metric_items: List[EvidenceItem]) -> Tuple[pd.DataFrame, List[str]]:
    frames: List[pd.DataFrame] = []
    evidence_ids: List[str] = []

    for item in metric_items:
        evidence_ids.append(item.evidence_id)
        text = item.content.strip()
        if not text:
            continue
        try:
            if text.startswith("[") or text.startswith("{"):
                data = json.loads(text)
                if isinstance(data, dict):
                    data = data.get("metrics") or data.get("data") or [data]
                df = pd.DataFrame(data)
            else:
                df = pd.read_csv(io.StringIO(text))
            if not df.empty:
                df["__evidence_id"] = item.evidence_id
                frames.append(df)
        except Exception:
            continue

    if not frames:
        return pd.DataFrame(), evidence_ids

    combined = pd.concat(frames, ignore_index=True)
    # Normalize column names
    combined.columns = [str(c).strip().lower() for c in combined.columns]
    return combined, evidence_ids


def _safe_float(val) -> Optional[float]:
    if val is None or pd.isna(val):
        return None
    try:
        return round(float(val), 2)
    except (TypeError, ValueError):
        return None


def correlate_metrics(
    evidence_items: List[EvidenceItem],
    request_analysis: RequestAnalysis,
    window_minutes: int = 15,
) -> CorrelatedMetrics:
    """
    Correlate failed request against endpoint metrics strictly filtered by
    normalized endpoint and UTC timestamp window. Never correlates unrelated data.
    """
    metric_items = [e for e in evidence_items if e.source_type == "metric"]
    if not metric_items:
        return CorrelatedMetrics(
            window_minutes=window_minutes,
            correlation_notes=["No endpoint metrics were provided for correlation."],
        )

    df, evidence_ids = _parse_metrics_dataframe(metric_items)
    if df.empty:
        return CorrelatedMetrics(
            window_minutes=window_minutes,
            evidence_ids=evidence_ids,
            correlation_notes=["Metric input could not be parsed into tabular time-series rows."],
        )

    notes: List[str] = []
    total_rows = len(df)

    # Normalize timestamps to UTC
    ts_col = next((c for c in ("timestamp", "ts", "time", "window_start") if c in df.columns), None)
    if ts_col:
        df["_ts_utc"] = pd.to_datetime(df[ts_col], utc=True, errors="coerce")
        df = df.dropna(subset=["_ts_utc"]).sort_values("_ts_utc")
    else:
        df["_ts_utc"] = pd.NaT
        notes.append("Metrics lacked a recognizable timestamp column; time-window filtering skipped.")

    # Endpoint filtering
    ep_col = next((c for c in ("endpoint", "path", "route", "api_endpoint") if c in df.columns), None)
    target_ep = _normalize_endpoint(request_analysis.endpoint)

    if ep_col and target_ep:
        df["_norm_ep"] = df[ep_col].astype(str).map(_normalize_endpoint)
        matched_df = df[df["_norm_ep"] == target_ep].copy()
        if matched_df.empty:
            return CorrelatedMetrics(
                matched_endpoint=request_analysis.endpoint,
                window_minutes=window_minutes,
                matched_rows_count=0,
                ignored_unrelated_count=total_rows,
                evidence_ids=evidence_ids,
                correlation_notes=[
                    f"Metrics contained {total_rows} row(s), but none matched target endpoint '{request_analysis.endpoint}'. Unrelated endpoints were excluded."
                ],
            )
    elif ep_col and not target_ep:
        # No endpoint in request logs; cannot verify endpoint match safely
        unique_eps = df[ep_col].dropna().unique().tolist()
        if len(unique_eps) == 1:
            matched_df = df.copy()
            target_ep = _normalize_endpoint(str(unique_eps[0]))
            notes.append(f"Request lacked endpoint metadata; correlated against sole metric endpoint '{unique_eps[0]}'.")
        else:
            return CorrelatedMetrics(
                window_minutes=window_minutes,
                matched_rows_count=0,
                ignored_unrelated_count=total_rows,
                evidence_ids=evidence_ids,
                correlation_notes=[
                    "Target endpoint could not be determined from logs and metrics contain multiple endpoints; skipped correlation to avoid false attribution."
                ],
            )
    else:
        matched_df = df.copy()

    # Time-window filtering
    win_start_str: Optional[str] = None
    win_end_str: Optional[str] = None
    req_ts = None
    if request_analysis.timestamp and ts_col:
        req_ts = pd.to_datetime(request_analysis.timestamp, utc=True, errors="coerce")
        if pd.notna(req_ts):
            win_start = req_ts - timedelta(minutes=window_minutes)
            win_end = req_ts + timedelta(minutes=window_minutes)
            win_start_str = win_start.isoformat()
            win_end_str = win_end.isoformat()
            in_window = matched_df[(matched_df["_ts_utc"] >= win_start) & (matched_df["_ts_utc"] <= win_end)]
            if in_window.empty:
                return CorrelatedMetrics(
                    matched_endpoint=request_analysis.endpoint or target_ep,
                    window_start=win_start_str,
                    window_end=win_end_str,
                    window_minutes=window_minutes,
                    matched_rows_count=0,
                    ignored_unrelated_count=total_rows,
                    evidence_ids=evidence_ids,
                    correlation_notes=[
                        f"No metrics for '{request_analysis.endpoint or target_ep}' fell within +/-{window_minutes} minutes of failure timestamp {req_ts.isoformat()}. Out-of-window metrics were excluded."
                    ],
                )
            matched_df = in_window.copy()

    ignored_count = max(0, total_rows - len(matched_df))
    if ignored_count > 0:
        notes.append(f"Excluded {ignored_count} metric row(s) belonging to unrelated endpoints or outside the +/-{window_minutes}m window.")

    # Extract summary aggregations
    avg_lat = _safe_float(matched_df["avg_latency_ms"].mean()) if "avg_latency_ms" in matched_df else None
    p95_lat = _safe_float(matched_df["p95_latency_ms"].max()) if "p95_latency_ms" in matched_df else None
    p99_lat = _safe_float(matched_df["p99_latency_ms"].max()) if "p99_latency_ms" in matched_df else None
    traffic = _safe_float(matched_df["request_count"].sum()) if "request_count" in matched_df else (
        _safe_float(matched_df["rps"].mean()) if "rps" in matched_df else None
    )
    err_rate = _safe_float(matched_df["error_rate_pct"].max()) if "error_rate_pct" in matched_df else None
    cpu_pct = _safe_float(matched_df["cpu_pct"].max()) if "cpu_pct" in matched_df else None
    mem_pct = _safe_float(matched_df["memory_pct"].max()) if "memory_pct" in matched_df else None

    dep_health: Optional[str] = None
    if "dependency_status" in matched_df:
        statuses = [str(s).strip().lower() for s in matched_df["dependency_status"].dropna().unique()]
        if any(s in {"unhealthy", "degraded", "down", "timeout", "critical"} for s in statuses):
            dep_health = "unhealthy"
        elif statuses:
            dep_health = statuses[-1]

    # Detect anomalies & contradictory signals
    anomalies: List[str] = []
    contradictions: List[str] = []

    if p95_lat is not None and p95_lat >= 2000:
        anomalies.append(f"Latency spike detected: peak P95 latency reached {p95_lat:.1f} ms.")
    elif avg_lat is not None and avg_lat >= 1500:
        anomalies.append(f"Elevated average latency detected ({avg_lat:.1f} ms).")

    if err_rate is not None and err_rate >= 5.0:
        anomalies.append(f"Abnormal error rate detected: peak {err_rate:.1f}%.")

    if "request_count" in matched_df and len(matched_df) >= 3:
        median_req = float(matched_df["request_count"].median())
        max_req = float(matched_df["request_count"].max())
        if median_req > 0 and max_req >= median_req * 2.5:
            anomalies.append(f"Traffic spike detected: peak {max_req:.0f} requests/interval vs median {median_req:.0f}.")

    if dep_health in {"unhealthy", "degraded", "down", "timeout", "critical"}:
        anomalies.append(f"Upstream dependency reported '{dep_health}' status during the failure window.")
    elif "dependency_latency_ms" in matched_df:
        dep_lat = _safe_float(matched_df["dependency_latency_ms"].max())
        if dep_lat is not None and dep_lat >= 2000:
            anomalies.append(f"Upstream dependency latency spiked to {dep_lat:.1f} ms.")

    if cpu_pct is not None and cpu_pct >= 85.0:
        anomalies.append(f"High CPU utilization ({cpu_pct:.1f}%).")
    if mem_pct is not None and mem_pct >= 85.0:
        anomalies.append(f"High memory utilization ({mem_pct:.1f}%).")

    # Contradiction detection: e.g., request had 504/503 or high latency, yet endpoint metrics look completely normal
    if request_analysis.status_code in {502, 503, 504} or (request_analysis.latency_ms and request_analysis.latency_ms >= 3000):
        if p95_lat is not None and p95_lat < 400 and (err_rate is None or err_rate < 2.0) and dep_health in {None, "healthy", "ok"}:
            contradictions.append(
                f"Endpoint metrics show low P95 latency ({p95_lat:.1f} ms), low error rate ({err_rate or 0:.1f}%), and healthy dependencies — contradicting a systemic service overload or outage."
            )

    if request_analysis.status_code == 429 and "request_count" in matched_df and len(matched_df) >= 2:
        max_req = float(matched_df["request_count"].max())
        if max_req < 10:
            contradictions.append(
                f"Aggregate endpoint traffic is low ({max_req:.0f} requests/interval), suggesting per-client/API-key rate limiting or burst throttling rather than global traffic saturation."
            )

    # Build timeline points
    timeline: List[MetricTimelinePoint] = []
    for _, row in matched_df.iterrows():
        ts_val = row["_ts_utc"].isoformat() if pd.notna(row["_ts_utc"]) else str(row.get(ts_col, ""))
        is_fail = False
        if req_ts is not None and pd.notna(row["_ts_utc"]):
            is_fail = abs((row["_ts_utc"] - req_ts).total_seconds()) <= 180
        timeline.append(
            MetricTimelinePoint(
                timestamp=ts_val,
                endpoint=str(row.get(ep_col, request_analysis.endpoint or target_ep or "unknown")),
                avg_latency_ms=_safe_float(row.get("avg_latency_ms")),
                p95_latency_ms=_safe_float(row.get("p95_latency_ms")),
                p99_latency_ms=_safe_float(row.get("p99_latency_ms")),
                request_count=_safe_float(row.get("request_count")),
                error_rate_pct=_safe_float(row.get("error_rate_pct")),
                dependency_latency_ms=_safe_float(row.get("dependency_latency_ms")),
                dependency_status=str(row.get("dependency_status")) if pd.notna(row.get("dependency_status")) else None,
                cpu_pct=_safe_float(row.get("cpu_pct")),
                memory_pct=_safe_float(row.get("memory_pct")),
                is_failure_window=is_fail,
            )
        )

    return CorrelatedMetrics(
        matched_endpoint=request_analysis.endpoint or target_ep,
        window_start=win_start_str,
        window_end=win_end_str,
        window_minutes=window_minutes,
        matched_rows_count=len(matched_df),
        ignored_unrelated_count=ignored_count,
        avg_latency_ms=avg_lat,
        p95_latency_ms=p95_lat,
        p99_latency_ms=p99_lat,
        request_traffic=traffic,
        error_rate_pct=err_rate,
        dependency_health=dep_health,
        cpu_pct=cpu_pct,
        memory_pct=mem_pct,
        detected_anomalies=anomalies,
        contradictory_signals=contradictions,
        timeline=timeline,
        evidence_ids=evidence_ids,
        correlation_notes=notes,
    )
