export interface EvidenceReference {
  evidence_id: string
  summary: string
}

export interface EvidenceItem {
  evidence_id: string
  source_type: 'request_log' | 'response_log' | 'error_message' | 'metric' | 'documentation' | string
  filename: string
  timestamp?: string | null
  endpoint?: string | null
  section?: string | null
  content: string
  metadata: Record<string, unknown>
  redacted_fields_count: number
}

export interface RedactionSummary {
  total_redactions: number
  categories: Record<string, number>
  prompt_injection_signals: string[]
}

export interface RequestAnalysis {
  method?: string | null
  endpoint?: string | null
  status_code?: number | null
  timestamp?: string | null
  latency_ms?: number | null
  request_headers: Record<string, string>
  response_headers: Record<string, string>
  payload_metadata: Record<string, unknown>
  request_id?: string | null
  correlation_id?: string | null
  trace_id?: string | null
  missing_headers: string[]
  invalid_payload_fields: string[]
  auth_issues: string[]
  anomalies: string[]
}

export interface MetricTimelinePoint {
  timestamp: string
  endpoint: string
  avg_latency_ms?: number | null
  p95_latency_ms?: number | null
  p99_latency_ms?: number | null
  request_count?: number | null
  error_rate_pct?: number | null
  dependency_latency_ms?: number | null
  dependency_status?: string | null
  cpu_pct?: number | null
  memory_pct?: number | null
  is_failure_window: boolean
}

export interface CorrelatedMetrics {
  matched_endpoint?: string | null
  window_start?: string | null
  window_end?: string | null
  window_minutes: number
  matched_rows_count: number
  ignored_unrelated_count: number
  avg_latency_ms?: number | null
  p95_latency_ms?: number | null
  p99_latency_ms?: number | null
  request_traffic?: number | null
  error_rate_pct?: number | null
  dependency_health?: string | null
  cpu_pct?: number | null
  memory_pct?: number | null
  detected_anomalies: string[]
  contradictory_signals: string[]
  timeline: MetricTimelinePoint[]
  evidence_ids: string[]
  correlation_notes: string[]
}

export interface DocCitation {
  evidence_id: string
  filename: string
  section: string
  page_number?: number | null
  chunk_index: number
  relevance_score: number
  snippet: string
  matched_topics: string[]
}

export interface RankedCause {
  rank: number
  cause_title: string
  explanation: string
  failure_category: string
  confidence_score: number
  confidence_label: string
  supporting_evidence: EvidenceReference[]
  contradictory_evidence: EvidenceReference[]
  missing_information: string[]
  evidence_references: string[]
  diagnosis_status: string
}

export interface VerificationStep {
  step_number: number
  recommended_action: string
  reason: string
  expected_observation: string
  required_access_level: string
  escalation_recommendation?: string | null
  is_read_only: boolean
}

export interface PipelineStageStatus {
  stage_number: number
  name: string
  status: string
  detail: string
  duration_ms: number
}

export interface FeedbackItem {
  id: number
  case_id: string
  decision: 'confirmed' | 'rejected' | 'needs_investigation'
  reviewer_name: string
  selected_cause_rank?: number | null
  annotations: string
  created_at: string
}

export interface DiagnosisCase {
  id: string
  title: string
  scenario_id?: string | null
  created_at: string
  diagnosis_mode: 'ai_assisted' | 'local_deterministic' | string
  model_name?: string | null
  failure_category: string
  http_status?: number | null
  endpoint?: string | null
  method?: string | null
  latency_ms?: number | null
  request_id?: string | null
  correlation_id?: string | null
  trace_id?: string | null
  overall_confidence: number
  confidence_label: string
  confidence_note: string
  is_uncertain: boolean
  summary: string
  request_analysis: RequestAnalysis
  evidence_inventory: EvidenceItem[]
  correlated_metrics: CorrelatedMetrics
  doc_citations: DocCitation[]
  ranked_causes: RankedCause[]
  verification_steps: VerificationStep[]
  limitations: string[]
  redaction_summary: RedactionSummary
  pipeline_stages: PipelineStageStatus[]
  feedback: FeedbackItem[]
}

export interface CaseSummary {
  id: string
  title: string
  scenario_id?: string | null
  created_at: string
  diagnosis_mode: string
  failure_category: string
  http_status?: number | null
  endpoint?: string | null
  method?: string | null
  overall_confidence: number
  confidence_label: string
  is_uncertain: boolean
  feedback_status?: string | null
  feedback_count: number
}

export interface ScenarioItem {
  id: string
  name: string
  is_synthetic: boolean
  label: string
  description: string
  request_log: string
  response_log: string
  error_message: string
  metrics_data: string
  api_docs: string
  expected_failure_category: string
  expected_probable_cause: string
  expected_supporting_evidence: string[]
  expected_contradictory_evidence: string[]
  missing_information: string[]
  safe_verification_steps: string[]
}

export interface HealthInfo {
  status: string
  app_name: string
  version: string
  ai_configured: boolean
  active_mode: string
  gemini_model: string
  metric_time_window_minutes: number
  max_upload_size_mb: number
}

export interface StatsData {
  total_cases: number
  reviewed_cases: number
  uncertain_cases: number
  average_confidence: number
  category_distribution: { category: string; count: number }[]
  failure_trends: { date: string; total: number; uncertain: number }[]
  recent_diagnoses: {
    id: string
    title: string
    failure_category: string
    http_status?: number | null
    endpoint?: string | null
    overall_confidence: number
    confidence_label: string
    diagnosis_mode: string
    created_at: string
  }[]
}

export interface EvaluationData {
  available: boolean
  run_timestamp?: string
  total_cases_evaluated?: number
  demo_scenarios_count?: number
  held_out_cases_count?: number
  classification_accuracy?: number
  top1_diagnosis_accuracy?: number
  top3_diagnosis_accuracy?: number
  mean_reciprocal_rank?: number
  evidence_citation_correctness?: number
  metric_correlation_accuracy?: number
  redaction_effectiveness?: number
  unsupported_case_handling_accuracy?: number
  contradiction_detection_accuracy?: number
  guidance_safety_rate?: number
  confusion_matrix?: Record<string, Record<string, number>>
  scenario_results?: {
    id: string
    name: string
    dataset: string
    expected_category: string
    predicted_category: string
    classification_correct: boolean
    top1_correct: boolean
    top3_correct: boolean
    reciprocal_rank: number
    citation_valid: boolean
    correlation_correct: boolean
    guidance_safe: boolean
    confidence: number
    mode: string
  }[]
  redaction_tests?: {
    test_name: string
    passed: boolean
    secrets_detected: number
    raw_secret_leaked: boolean
  }[]
  known_limitations?: string[]
  message?: string
}

export interface UploadedEvidenceFile {
  filename: string
  source_type: 'request_log' | 'response_log' | 'error_message' | 'metric' | 'documentation'
  content: string
  redacted_fields_count?: number
}
