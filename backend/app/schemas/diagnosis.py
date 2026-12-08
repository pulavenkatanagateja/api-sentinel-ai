"""Pydantic v2 schemas for API Sentinel AI requests, responses, and internal contracts."""

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class FailureCategory(str, Enum):
    AUTHENTICATION = "Authentication failure"
    AUTHORIZATION = "Authorization failure"
    REQUEST_VALIDATION = "Request validation failure"
    RATE_LIMITING = "Rate limiting"
    TIMEOUT = "Timeout"
    DEPENDENCY_FAILURE = "Dependency failure"
    SERVER_SIDE = "Server-side failure"
    UNKNOWN = "Unknown or insufficient evidence"


class ConfidenceLabel(str, Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class EvidenceReference(BaseModel):
    evidence_id: str
    summary: str


class EvidenceItem(BaseModel):
    evidence_id: str
    source_type: str  # request_log | response_log | error_message | metric | documentation
    filename: str
    timestamp: Optional[str] = None
    endpoint: Optional[str] = None
    section: Optional[str] = None
    content: str  # Always redacted before persistence or return
    metadata: Dict[str, Any] = Field(default_factory=dict)
    redacted_fields_count: int = 0


class RedactionSummary(BaseModel):
    total_redactions: int = 0
    categories: Dict[str, int] = Field(default_factory=dict)
    prompt_injection_signals: List[str] = Field(default_factory=list)


class RequestAnalysis(BaseModel):
    method: Optional[str] = None
    endpoint: Optional[str] = None
    status_code: Optional[int] = None
    timestamp: Optional[str] = None
    latency_ms: Optional[float] = None
    request_headers: Dict[str, str] = Field(default_factory=dict)
    response_headers: Dict[str, str] = Field(default_factory=dict)
    payload_metadata: Dict[str, Any] = Field(default_factory=dict)
    request_id: Optional[str] = None
    correlation_id: Optional[str] = None
    trace_id: Optional[str] = None
    missing_headers: List[str] = Field(default_factory=list)
    invalid_payload_fields: List[str] = Field(default_factory=list)
    auth_issues: List[str] = Field(default_factory=list)
    anomalies: List[str] = Field(default_factory=list)


class MetricTimelinePoint(BaseModel):
    timestamp: str
    endpoint: str
    avg_latency_ms: Optional[float] = None
    p95_latency_ms: Optional[float] = None
    p99_latency_ms: Optional[float] = None
    request_count: Optional[float] = None
    error_rate_pct: Optional[float] = None
    dependency_latency_ms: Optional[float] = None
    dependency_status: Optional[str] = None
    cpu_pct: Optional[float] = None
    memory_pct: Optional[float] = None
    is_failure_window: bool = False


class CorrelatedMetrics(BaseModel):
    matched_endpoint: Optional[str] = None
    window_start: Optional[str] = None
    window_end: Optional[str] = None
    window_minutes: int = 15
    matched_rows_count: int = 0
    ignored_unrelated_count: int = 0
    avg_latency_ms: Optional[float] = None
    p95_latency_ms: Optional[float] = None
    p99_latency_ms: Optional[float] = None
    request_traffic: Optional[float] = None
    error_rate_pct: Optional[float] = None
    dependency_health: Optional[str] = None
    cpu_pct: Optional[float] = None
    memory_pct: Optional[float] = None
    detected_anomalies: List[str] = Field(default_factory=list)
    contradictory_signals: List[str] = Field(default_factory=list)
    timeline: List[MetricTimelinePoint] = Field(default_factory=list)
    evidence_ids: List[str] = Field(default_factory=list)
    correlation_notes: List[str] = Field(default_factory=list)


class DocCitation(BaseModel):
    evidence_id: str
    filename: str
    section: str
    page_number: Optional[int] = None
    chunk_index: int = 0
    relevance_score: float = 0.0
    snippet: str
    matched_topics: List[str] = Field(default_factory=list)


class RankedCause(BaseModel):
    rank: int
    cause_title: str
    explanation: str
    failure_category: str
    confidence_score: float = Field(ge=0.0, le=1.0)
    confidence_label: str
    supporting_evidence: List[EvidenceReference] = Field(default_factory=list)
    contradictory_evidence: List[EvidenceReference] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    evidence_references: List[str] = Field(default_factory=list)
    diagnosis_status: str = "Probable Cause"


class VerificationStep(BaseModel):
    step_number: int
    recommended_action: str
    reason: str
    expected_observation: str
    required_access_level: str
    escalation_recommendation: Optional[str] = None
    is_read_only: bool = True


class PipelineStageStatus(BaseModel):
    stage_number: int
    name: str
    status: str  # completed | skipped | fallback
    detail: str
    duration_ms: float = 0.0


class FeedbackCreate(BaseModel):
    decision: str = Field(pattern="^(confirmed|rejected|needs_investigation)$")
    reviewer_name: str = Field(default="SRE Reviewer", min_length=1, max_length=128)
    selected_cause_rank: Optional[int] = Field(default=None, ge=1, le=3)
    annotations: str = Field(default="", max_length=4000)


class FeedbackOut(BaseModel):
    id: int
    case_id: str
    decision: str
    reviewer_name: str
    selected_cause_rank: Optional[int] = None
    annotations: str
    created_at: str


class UploadedEvidenceInput(BaseModel):
    filename: str
    source_type: str  # request_log | response_log | error_message | metric | documentation
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DiagnoseRequest(BaseModel):
    title: Optional[str] = None
    scenario_id: Optional[str] = None
    request_log: Optional[str] = None
    response_log: Optional[str] = None
    error_message: Optional[str] = None
    metrics_data: Optional[str] = None
    api_docs: Optional[str] = None
    uploaded_files: List[UploadedEvidenceInput] = Field(default_factory=list)
    time_window_minutes: int = Field(default=15, ge=1, le=180)
    use_ai: bool = True


class DiagnosisCaseResponse(BaseModel):
    id: str
    title: str
    scenario_id: Optional[str] = None
    created_at: str
    diagnosis_mode: str
    model_name: Optional[str] = None
    failure_category: str
    http_status: Optional[int] = None
    endpoint: Optional[str] = None
    method: Optional[str] = None
    latency_ms: Optional[float] = None
    request_id: Optional[str] = None
    correlation_id: Optional[str] = None
    trace_id: Optional[str] = None
    overall_confidence: float
    confidence_label: str
    confidence_note: str = (
        "Confidence scores are heuristic evidence scores derived from rule, metric, "
        "documentation, and contradiction signals — not calibrated probabilities."
    )
    is_uncertain: bool
    summary: str
    request_analysis: RequestAnalysis
    evidence_inventory: List[EvidenceItem]
    correlated_metrics: CorrelatedMetrics
    doc_citations: List[DocCitation]
    ranked_causes: List[RankedCause]
    verification_steps: List[VerificationStep]
    limitations: List[str]
    redaction_summary: RedactionSummary
    pipeline_stages: List[PipelineStageStatus]
    feedback: List[FeedbackOut] = Field(default_factory=list)


class CaseSummaryItem(BaseModel):
    id: str
    title: str
    scenario_id: Optional[str] = None
    created_at: str
    diagnosis_mode: str
    failure_category: str
    http_status: Optional[int] = None
    endpoint: Optional[str] = None
    method: Optional[str] = None
    overall_confidence: float
    confidence_label: str
    is_uncertain: bool
    feedback_status: Optional[str] = None
    feedback_count: int = 0


class GeminiStructuredDiagnosis(BaseModel):
    """Strict schema expected from Gemini AI interpretation stage."""

    failure_category: str
    summary: str
    probable_causes: List[Dict[str, Any]] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    verification_guidance: List[Dict[str, Any]] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)
