import type {
  CaseSummary,
  DiagnosisCase,
  EvaluationData,
  FeedbackItem,
  HealthInfo,
  ScenarioItem,
  StatsData,
  UploadedEvidenceFile,
} from '../types'

const BASE = '/api'

async function requestJson<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, options)
  if (!res.ok) {
    let msg = `Request failed (${res.status})`
    try {
      const err = await res.json()
      if (err?.detail) msg = String(err.detail)
    } catch {
      // ignore parse error
    }
    throw new Error(msg)
  }
  return res.json() as Promise<T>
}

export const api = {
  getHealth: () => requestJson<HealthInfo>(`${BASE}/health`),
  getStats: () => requestJson<StatsData>(`${BASE}/stats`),
  getScenarios: () => requestJson<ScenarioItem[]>(`${BASE}/scenarios`),
  getEvaluation: () => requestJson<EvaluationData>(`${BASE}/evaluation`),
  getCases: (search?: string, category?: string) => {
    const params = new URLSearchParams()
    if (search) params.set('search', search)
    if (category && category !== 'all') params.set('category', category)
    const qs = params.toString()
    return requestJson<CaseSummary[]>(`${BASE}/cases${qs ? `?${qs}` : ''}`)
  },
  getCase: (id: string) => requestJson<DiagnosisCase>(`${BASE}/cases/${encodeURIComponent(id)}`),
  diagnose: (payload: {
    title?: string
    scenario_id?: string
    request_log?: string
    response_log?: string
    error_message?: string
    metrics_data?: string
    api_docs?: string
    uploaded_files?: UploadedEvidenceFile[]
    time_window_minutes?: number
    use_ai?: boolean
  }) =>
    requestJson<DiagnosisCase>(`${BASE}/diagnose`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  uploadEvidenceFile: async (
    file: File,
    sourceType: UploadedEvidenceFile['source_type']
  ): Promise<UploadedEvidenceFile> => {
    const form = new FormData()
    form.append('file', file)
    form.append('source_type', sourceType)
    const res = await fetch(`${BASE}/evidence/upload`, { method: 'POST', body: form })
    if (!res.ok) {
      let msg = `Upload failed (${res.status})`
      try {
        const err = await res.json()
        if (err?.detail) msg = String(err.detail)
      } catch {
        // ignore
      }
      throw new Error(msg)
    }
    return res.json()
  },
  submitFeedback: (
    caseId: string,
    payload: {
      decision: 'confirmed' | 'rejected' | 'needs_investigation'
      reviewer_name: string
      selected_cause_rank?: number | null
      annotations: string
    }
  ) =>
    requestJson<FeedbackItem>(`${BASE}/cases/${encodeURIComponent(caseId)}/feedback`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  getJsonReportUrl: (caseId: string) => `${BASE}/cases/${encodeURIComponent(caseId)}/report/json`,
  getPdfReportUrl: (caseId: string) => `${BASE}/cases/${encodeURIComponent(caseId)}/report/pdf`,
}
