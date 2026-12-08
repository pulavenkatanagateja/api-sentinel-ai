"""SQLAlchemy ORM models for diagnosis cases and reviewer feedback."""

from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from backend.app.models.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class DiagnosisCase(Base):
    """Persisted API failure diagnosis case (stores only redacted evidence)."""

    __tablename__ = "diagnosis_cases"

    id = Column(String(64), primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    scenario_id = Column(String(64), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    diagnosis_mode = Column(String(32), nullable=False, default="local_deterministic")
    model_name = Column(String(64), nullable=True)

    failure_category = Column(String(64), nullable=False, index=True)
    http_status = Column(Integer, nullable=True)
    endpoint = Column(String(255), nullable=True, index=True)
    method = Column(String(16), nullable=True)
    latency_ms = Column(Float, nullable=True)
    request_id = Column(String(128), nullable=True)
    correlation_id = Column(String(128), nullable=True)
    trace_id = Column(String(128), nullable=True)

    overall_confidence = Column(Float, nullable=False, default=0.0)
    confidence_label = Column(String(32), nullable=False, default="Low")
    is_uncertain = Column(Boolean, nullable=False, default=False)

    summary = Column(Text, nullable=False)
    request_analysis_json = Column(Text, nullable=False)
    evidence_inventory_json = Column(Text, nullable=False)
    correlated_metrics_json = Column(Text, nullable=False)
    doc_citations_json = Column(Text, nullable=False)
    ranked_causes_json = Column(Text, nullable=False)
    verification_steps_json = Column(Text, nullable=False)
    limitations_json = Column(Text, nullable=False)
    redaction_summary_json = Column(Text, nullable=False)
    pipeline_stages_json = Column(Text, nullable=False)

    feedback_items = relationship(
        "ReviewerFeedback",
        back_populates="case",
        cascade="all, delete-orphan",
        order_by="ReviewerFeedback.created_at.desc()",
    )


class ReviewerFeedback(Base):
    """Persisted human reviewer feedback for auditability (FR-08)."""

    __tablename__ = "reviewer_feedback"

    id = Column(Integer, primary_key=True, autoincrement=True)
    case_id = Column(String(64), ForeignKey("diagnosis_cases.id", ondelete="CASCADE"), nullable=False, index=True)
    decision = Column(String(32), nullable=False)  # confirmed | rejected | needs_investigation
    reviewer_name = Column(String(128), nullable=False, default="SRE Reviewer")
    selected_cause_rank = Column(Integer, nullable=True)
    annotations = Column(Text, nullable=False, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    case = relationship("DiagnosisCase", back_populates="feedback_items")
