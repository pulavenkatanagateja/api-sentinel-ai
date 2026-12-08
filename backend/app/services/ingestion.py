"""Stage 1 & 2: File parsing, input validation, metadata extraction, and redaction."""

import io
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from docx import Document as DocxDocument
from pypdf import PdfReader

from backend.app.config import get_settings
from backend.app.schemas.diagnosis import (
    DiagnoseRequest,
    EvidenceItem,
    RedactionSummary,
)
from backend.app.security.redactor import (
    detect_prompt_injections,
    merge_redaction_summaries,
    redact_text,
)

ALLOWED_EXTENSIONS = {".json", ".csv", ".txt", ".log", ".md", ".markdown", ".pdf", ".docx"}
DISALLOWED_EXECUTABLE_EXTENSIONS = {
    ".exe", ".dll", ".bat", ".cmd", ".ps1", ".sh", ".py", ".js", ".vbs", ".msi", ".jar"
}

_TS_REGEX = re.compile(
    r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?\b"
)
_ENDPOINT_REGEX = re.compile(r"(?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+(/[^\s\"'?,]+)|(/api/[^\s\"'?,]+|/v\d+/[^\s\"'?,]+)")


def extract_text_from_bytes(filename: str, raw_bytes: bytes) -> str:
    """Safely parse supported document/log bytes without executing any file content."""
    settings = get_settings()
    if len(raw_bytes) > settings.max_upload_bytes:
        raise ValueError(
            f"File '{filename}' exceeds maximum allowed size of {settings.max_upload_size_mb} MB."
        )
    if not raw_bytes.strip():
        raise ValueError(f"File '{filename}' is empty.")

    ext = Path(filename).suffix.lower()
    if ext in DISALLOWED_EXECUTABLE_EXTENSIONS:
        raise ValueError(f"Executable or script files ('{ext}') are not permitted.")
    if ext and ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file extension '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}."
        )

    if ext == ".pdf":
        reader = PdfReader(io.BytesIO(raw_bytes))
        pages: List[str] = []
        for idx, page in enumerate(reader.pages, start=1):
            page_text = (page.extract_text() or "").strip()
            if page_text:
                pages.append(f"[Page {idx}]\n{page_text}")
        if not pages:
            raise ValueError(f"PDF '{filename}' contained no extractable text.")
        return "\n\n".join(pages)

    if ext == ".docx":
        doc = DocxDocument(io.BytesIO(raw_bytes))
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text and c.text.strip()]
                if cells:
                    paragraphs.append(" | ".join(cells))
        if not paragraphs:
            raise ValueError(f"DOCX '{filename}' contained no extractable text.")
        return "\n".join(paragraphs)

    # Text-based formats (.json, .csv, .txt, .log, .md)
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1", errors="replace")

    if ext == ".json":
        try:
            parsed = json.loads(text)
            return json.dumps(parsed, indent=2, ensure_ascii=False)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Malformed JSON in '{filename}': {exc.msg}") from exc

    return text


def _extract_metadata_from_text(text: str, source_type: str) -> Dict[str, Optional[str]]:
    """Best-effort extraction of timestamp, endpoint, and section from text."""
    timestamp: Optional[str] = None
    endpoint: Optional[str] = None
    section: Optional[str] = None

    # Attempt JSON parse first
    stripped = text.strip()
    if stripped.startswith("{") or stripped.startswith("["):
        try:
            data = json.loads(stripped)
            obj = data[0] if isinstance(data, list) and data else data
            if isinstance(obj, dict):
                for key in ("timestamp", "ts", "time", "created_at", "request_timestamp"):
                    if obj.get(key):
                        timestamp = str(obj[key])
                        break
                for key in ("endpoint", "path", "url", "uri", "route"):
                    if obj.get(key):
                        endpoint = str(obj[key]).split("?")[0]
                        break
        except Exception:
            pass

    if not timestamp:
        m_ts = _TS_REGEX.search(text)
        if m_ts:
            timestamp = m_ts.group(0)

    if not endpoint:
        m_ep = _ENDPOINT_REGEX.search(text)
        if m_ep:
            endpoint = (m_ep.group(1) or m_ep.group(2) or "").split("?")[0]

    if source_type == "documentation":
        for line in text.splitlines():
            line_s = line.strip()
            if line_s.startswith("#"):
                section = line_s.lstrip("#").strip()
                break
        if not section:
            section = "API Documentation"
    elif source_type == "metric":
        section = "Endpoint Telemetry"
    elif source_type == "error_message":
        section = "Error Output"
    elif source_type == "request_log":
        section = "HTTP Request Log"
    elif source_type == "response_log":
        section = "HTTP Response Log"

    return {"timestamp": timestamp, "endpoint": endpoint, "section": section}


def ingest_evidence(payload: DiagnoseRequest) -> Tuple[List[EvidenceItem], RedactionSummary, List[str]]:
    """
    Validate, normalize, redact, and catalog all supplied evidence items.
    Returns (evidence_inventory, redaction_summary, validation_warnings).
    """
    raw_sources: List[Tuple[str, str, str, Dict[str, Any]]] = []
    warnings: List[str] = []

    if payload.request_log and payload.request_log.strip():
        raw_sources.append(("request_log", "request_log.txt", payload.request_log.strip(), {}))
    if payload.response_log and payload.response_log.strip():
        raw_sources.append(("response_log", "response_log.txt", payload.response_log.strip(), {}))
    if payload.error_message and payload.error_message.strip():
        raw_sources.append(("error_message", "error_message.txt", payload.error_message.strip(), {}))
    if payload.metrics_data and payload.metrics_data.strip():
        raw_sources.append(("metric", "endpoint_metrics.csv", payload.metrics_data.strip(), {}))
    if payload.api_docs and payload.api_docs.strip():
        raw_sources.append(("documentation", "api_documentation.md", payload.api_docs.strip(), {}))

    for up in payload.uploaded_files:
        if up.content and up.content.strip():
            raw_sources.append((up.source_type, up.filename, up.content.strip(), up.metadata or {}))

    if not raw_sources:
        raise ValueError("At least one evidence input (log, error message, metrics, or documentation) is required.")

    prefix_map = {
        "request_log": "EVD-REQ",
        "response_log": "EVD-RESP",
        "error_message": "EVD-ERR",
        "metric": "EVD-MET",
        "documentation": "EVD-DOC",
    }
    counters: Dict[str, int] = {}
    items: List[EvidenceItem] = []
    count_maps: List[Dict[str, int]] = []
    injection_lists: List[List[str]] = []

    for source_type, filename, content, extra_meta in raw_sources:
        norm_type = source_type if source_type in prefix_map else "error_message"
        counters[norm_type] = counters.get(norm_type, 0) + 1
        evd_id = f"{prefix_map[norm_type]}-{counters[norm_type]:03d}"

        # Stage 2: Redact BEFORE metadata inspection or persistence
        redacted_content, redaction_counts = redact_text(content)
        injections = detect_prompt_injections(redacted_content)
        if injections:
            warnings.append(
                f"Untrusted input '{filename}' ({evd_id}) contained instruction-like text ({', '.join(injections)}); treated strictly as data."
            )

        meta = _extract_metadata_from_text(redacted_content, norm_type)
        count_maps.append(redaction_counts)
        injection_lists.append(injections)

        # Validate JSON / CSV sanity without crashing on free-form logs
        if filename.lower().endswith(".json") and not (
            redacted_content.lstrip().startswith("{") or redacted_content.lstrip().startswith("[")
        ):
            warnings.append(f"'{filename}' has .json extension but does not appear to be JSON; parsed as raw text.")

        items.append(
            EvidenceItem(
                evidence_id=evd_id,
                source_type=norm_type,
                filename=filename,
                timestamp=extra_meta.get("timestamp") or meta["timestamp"],
                endpoint=extra_meta.get("endpoint") or meta["endpoint"],
                section=extra_meta.get("section") or meta["section"],
                content=redacted_content,
                metadata={k: v for k, v in extra_meta.items() if k not in {"timestamp", "endpoint", "section"}},
                redacted_fields_count=sum(redaction_counts.values()),
            )
        )

    summary = merge_redaction_summaries(count_maps, injection_lists)
    return items, summary, warnings
