import React, { useState } from 'react'
import {
  AlertCircle,
  AlertTriangle,
  BookMarked,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Download,
  FileJson,
  FileText,
  Info,
  Lock,
  ShieldCheck,
  Terminal,
} from 'lucide-react'
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api } from '../api/client'
import type { DiagnosisCase, EvidenceItem } from '../types'

interface DiagnosisResultsPageProps {
  caseData: DiagnosisCase | null
  onOpenEvidence: (item: EvidenceItem) => void
  onCaseUpdated: (updated: DiagnosisCase) => void
  onGoNewDiagnosis: () => void
}

export const DiagnosisResultsPage: React.FC<DiagnosisResultsPageProps> = ({
  caseData,
  onOpenEvidence,
  onCaseUpdated,
  onGoNewDiagnosis,
}) => {
  const [expandedRanks, setExpandedRanks] = useState<Record<number, boolean>>({ 1: true })
  const [decision, setDecision] = useState<'confirmed' | 'rejected' | 'needs_investigation'>(
    'confirmed'
  )
  const [reviewerName, setReviewerName] = useState('SRE Reviewer')
  const [selectedRank, setSelectedRank] = useState<number>(1)
  const [annotations, setAnnotations] = useState('')
  const [submittingFb, setSubmittingFb] = useState(false)
  const [fbMessage, setFbMessage] = useState<string | null>(null)

  if (!caseData) {
    return (
      <div className="bg-navy-900 border border-slate-800 rounded-xl p-10 text-center space-y-3">
        <p className="text-slate-300 font-medium">No diagnosis case selected yet.</p>
        <p className="text-xs text-slate-500">
          Run a new diagnosis or reopen a case from Case History.
        </p>
        <button
          type="button"
          onClick={onGoNewDiagnosis}
          className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium"
        >
          Go to New Diagnosis
        </button>
      </div>
    )
  }

  const evidenceMap = new Map(caseData.evidence_inventory.map((e) => [e.evidence_id, e]))

  const handleCitationClick = (evId: string) => {
    const found = evidenceMap.get(evId)
    if (found) onOpenEvidence(found)
  }

  const handleSubmitFeedback = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmittingFb(true)
    setFbMessage(null)
    try {
      await api.submitFeedback(caseData.id, {
        decision,
        reviewer_name: reviewerName,
        selected_cause_rank: selectedRank,
        annotations,
      })
      const refreshed = await api.getCase(caseData.id)
      onCaseUpdated(refreshed)
      setAnnotations('')
      setFbMessage('Reviewer feedback saved to SQLite audit log.')
    } catch (err) {
      setFbMessage(err instanceof Error ? err.message : 'Failed to save feedback')
    } finally {
      setSubmittingFb(false)
    }
  }

  const severityBadge = caseData.is_uncertain
    ? 'bg-amber-500/15 text-amber-300 border-amber-500/40'
    : caseData.http_status && caseData.http_status >= 500
    ? 'bg-rose-500/15 text-rose-300 border-rose-500/40'
    : 'bg-cyan-500/15 text-cyan-300 border-cyan-500/40'

  const chartData = caseData.correlated_metrics.timeline.map((pt) => ({
    ...pt,
    shortTime: pt.timestamp.includes('T') ? pt.timestamp.split('T')[1].slice(0, 8) : pt.timestamp,
  }))

  return (
    <div className="space-y-6">
      {/* Header & Exports */}
      <div className="bg-navy-900 border border-slate-800 rounded-xl p-5 space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-xs px-2 py-0.5 rounded bg-navy-800 border border-slate-700 text-cyan-300">
                {caseData.id}
              </span>
              <span className={`text-xs font-semibold px-2.5 py-0.5 rounded-full border ${severityBadge}`}>
                {caseData.failure_category}
              </span>
              <span className="text-xs px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                Mode: {caseData.diagnosis_mode === 'ai_assisted' ? 'AI-Assisted' : 'Local Diagnostic'}
              </span>
              {caseData.redaction_summary.total_redactions > 0 && (
                <span className="inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                  <ShieldCheck className="w-3 h-3" />
                  {caseData.redaction_summary.total_redactions} secret(s) redacted
                </span>
              )}
            </div>
            <h2 className="text-lg font-semibold text-slate-100">{caseData.title}</h2>
            <p className="text-sm text-slate-300 leading-relaxed">{caseData.summary}</p>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <a
              href={api.getJsonReportUrl(caseData.id)}
              download={`${caseData.id}_report.json`}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-navy-800 hover:bg-navy-700 border border-slate-700 text-xs font-medium text-slate-200"
            >
              <FileJson className="w-3.5 h-3.5 text-cyan-400" />
              Export JSON
            </a>
            <a
              href={api.getPdfReportUrl(caseData.id)}
              download={`${caseData.id}_report.pdf`}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-xs font-medium text-white"
            >
              <Download className="w-3.5 h-3.5" />
              Export PDF
            </a>
          </div>
        </div>

        {/* Key Request Metadata Bar */}
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 pt-2 border-t border-slate-800/80 text-xs">
          <div className="bg-navy-950 rounded-lg p-2.5 border border-slate-800/80">
            <span className="text-slate-500 block">Method</span>
            <span className="font-mono font-semibold text-slate-100">{caseData.method || '—'}</span>
          </div>
          <div className="bg-navy-950 rounded-lg p-2.5 border border-slate-800/80 col-span-2 sm:col-span-1">
            <span className="text-slate-500 block">Endpoint</span>
            <span className="font-mono text-cyan-300 break-all">{caseData.endpoint || '—'}</span>
          </div>
          <div className="bg-navy-950 rounded-lg p-2.5 border border-slate-800/80">
            <span className="text-slate-500 block">HTTP Status</span>
            <span className="font-mono font-semibold text-slate-100">
              {caseData.http_status ?? '—'}
            </span>
          </div>
          <div className="bg-navy-950 rounded-lg p-2.5 border border-slate-800/80">
            <span className="text-slate-500 block">Latency</span>
            <span className="font-mono text-slate-100">
              {caseData.latency_ms != null ? `${caseData.latency_ms} ms` : '—'}
            </span>
          </div>
          <div className="bg-navy-950 rounded-lg p-2.5 border border-slate-800/80">
            <span className="text-slate-500 block">Heuristic Confidence</span>
            <span className="font-semibold text-slate-100">
              {Math.round(caseData.overall_confidence * 100)}% ({caseData.confidence_label})
            </span>
          </div>
          <div className="bg-navy-950 rounded-lg p-2.5 border border-slate-800/80">
            <span className="text-slate-500 block">Trace / Req ID</span>
            <span className="font-mono text-slate-300 truncate block">
              {caseData.request_id || caseData.correlation_id || caseData.trace_id || '—'}
            </span>
          </div>
        </div>

        <p className="text-[11px] text-slate-400 flex items-center gap-1.5">
          <Info className="w-3.5 h-3.5 text-blue-400 shrink-0" />
          {caseData.confidence_note}
        </p>
      </div>

      {/* Ranked Probable Causes */}
      <div className="space-y-3">
        <h3 className="text-sm font-semibold text-slate-200 uppercase tracking-wider">
          Ranked Probable Causes ({caseData.ranked_causes.length})
        </h3>
        {caseData.ranked_causes.map((rc) => {
          const isOpen = expandedRanks[rc.rank] ?? rc.rank === 1
          return (
            <div
              key={rc.rank}
              className="bg-navy-900 border border-slate-800 rounded-xl overflow-hidden"
            >
              <button
                type="button"
                onClick={() =>
                  setExpandedRanks((prev) => ({ ...prev, [rc.rank]: !isOpen }))
                }
                className="w-full px-5 py-4 flex items-center justify-between gap-4 text-left hover:bg-navy-800/40 transition-colors"
              >
                <div className="flex items-center gap-3 min-w-0">
                  <span className="w-7 h-7 rounded-full bg-cyan-500/15 border border-cyan-500/30 text-cyan-300 font-mono text-xs font-bold flex items-center justify-center shrink-0">
                    #{rc.rank}
                  </span>
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-slate-100 truncate">
                      {rc.cause_title}
                    </p>
                    <p className="text-xs text-slate-400">
                      {rc.failure_category} • {rc.diagnosis_status}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-3 shrink-0">
                  <div className="text-right">
                    <span className="text-xs font-semibold text-slate-100 block">
                      {Math.round(rc.confidence_score * 100)}% ({rc.confidence_label})
                    </span>
                    <div className="w-24 h-1.5 bg-slate-800 rounded-full overflow-hidden mt-1">
                      <div
                        className={`h-full ${
                          rc.confidence_score >= 0.75
                            ? 'bg-emerald-400'
                            : rc.confidence_score >= 0.45
                            ? 'bg-cyan-400'
                            : 'bg-amber-400'
                        }`}
                        style={{ width: `${Math.round(rc.confidence_score * 100)}%` }}
                      />
                    </div>
                  </div>
                  {isOpen ? (
                    <ChevronUp className="w-4 h-4 text-slate-400" />
                  ) : (
                    <ChevronDown className="w-4 h-4 text-slate-400" />
                  )}
                </div>
              </button>

              {isOpen && (
                <div className="px-5 pb-5 pt-2 border-t border-slate-800/80 space-y-4 text-xs">
                  <p className="text-sm text-slate-300 leading-relaxed">{rc.explanation}</p>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="bg-navy-950 border border-slate-800 rounded-lg p-3.5 space-y-2">
                      <span className="font-semibold text-emerald-300 flex items-center gap-1.5">
                        <CheckCircle2 className="w-3.5 h-3.5" />
                        Supporting Evidence
                      </span>
                      {rc.supporting_evidence.length === 0 ? (
                        <p className="text-slate-500">None cited.</p>
                      ) : (
                        <ul className="space-y-1.5">
                          {rc.supporting_evidence.map((ev, idx) => (
                            <li key={idx} className="text-slate-300 flex items-start gap-2">
                              <button
                                type="button"
                                onClick={() => handleCitationClick(ev.evidence_id)}
                                className="px-1.5 py-0.5 rounded bg-cyan-500/15 hover:bg-cyan-500/30 text-cyan-300 font-mono text-[11px] shrink-0 border border-cyan-500/30"
                              >
                                {ev.evidence_id}
                              </button>
                              <span>{ev.summary}</span>
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>

                    <div className="bg-navy-950 border border-slate-800 rounded-lg p-3.5 space-y-2">
                      <span className="font-semibold text-amber-300 flex items-center gap-1.5">
                        <AlertTriangle className="w-3.5 h-3.5" />
                        Contradictory Evidence
                      </span>
                      {rc.contradictory_evidence.length === 0 ? (
                        <p className="text-slate-500">No contradictory evidence detected.</p>
                      ) : (
                        <ul className="space-y-1.5">
                          {rc.contradictory_evidence.map((ev, idx) => (
                            <li key={idx} className="text-amber-200/90 flex items-start gap-2">
                              <button
                                type="button"
                                onClick={() => handleCitationClick(ev.evidence_id)}
                                className="px-1.5 py-0.5 rounded bg-amber-500/15 hover:bg-amber-500/30 text-amber-300 font-mono text-[11px] shrink-0 border border-amber-500/30"
                              >
                                {ev.evidence_id}
                              </button>
                              <span>{ev.summary}</span>
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>
                  </div>

                  {rc.missing_information.length > 0 && (
                    <div className="bg-navy-950 border border-slate-800 rounded-lg p-3 space-y-1">
                      <span className="font-semibold text-slate-300 flex items-center gap-1.5">
                        <AlertCircle className="w-3.5 h-3.5 text-blue-400" />
                        Missing Information
                      </span>
                      <ul className="list-disc list-inside text-slate-400 space-y-0.5">
                        {rc.missing_information.map((m, idx) => (
                          <li key={idx}>{m}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}
            </div>
          )
        })}
      </div>

      {/* Request Analysis + Metric Correlation Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-navy-900 border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-200">Request Analysis (FR-03)</h3>
          <div className="grid grid-cols-2 gap-2 text-xs">
            <div className="bg-navy-950 p-2.5 rounded-lg border border-slate-800">
              <span className="text-slate-500 block">Request ID</span>
              <span className="font-mono text-slate-200">{caseData.request_analysis.request_id || '—'}</span>
            </div>
            <div className="bg-navy-950 p-2.5 rounded-lg border border-slate-800">
              <span className="text-slate-500 block">Correlation ID</span>
              <span className="font-mono text-slate-200">{caseData.request_analysis.correlation_id || '—'}</span>
            </div>
          </div>
          {caseData.request_analysis.invalid_payload_fields.length > 0 && (
            <div className="text-xs text-rose-300 bg-rose-950/30 border border-rose-500/30 rounded-lg p-2.5">
              Invalid/Missing Payload Fields:{' '}
              <span className="font-mono">
                {caseData.request_analysis.invalid_payload_fields.join(', ')}
              </span>
            </div>
          )}
          {caseData.request_analysis.auth_issues.length > 0 && (
            <div className="text-xs text-amber-300 bg-amber-950/30 border border-amber-500/30 rounded-lg p-2.5">
              Auth Issues: {caseData.request_analysis.auth_issues.join(' ')}
            </div>
          )}
          <div>
            <p className="text-xs text-slate-400 mb-1">Sanitized Request Headers</p>
            <pre className="bg-navy-950 border border-slate-800 rounded-lg p-3 text-[11px] font-mono text-slate-300 overflow-x-auto">
              {Object.keys(caseData.request_analysis.request_headers).length > 0
                ? JSON.stringify(caseData.request_analysis.request_headers, null, 2)
                : 'No request headers captured.'}
            </pre>
          </div>
        </div>

        <div className="bg-navy-900 border border-slate-800 rounded-xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-200">Metric Correlation Timeline (FR-04)</h3>
            <span className="text-[11px] text-slate-400">
              Matched: {caseData.correlated_metrics.matched_rows_count} | Excluded:{' '}
              {caseData.correlated_metrics.ignored_unrelated_count}
            </span>
          </div>
          {chartData.length === 0 ? (
            <div className="h-52 flex items-center justify-center text-xs text-slate-500 bg-navy-950 rounded-lg border border-slate-800 p-4 text-center">
              {caseData.correlated_metrics.correlation_notes[0] ||
                'No matching endpoint metrics in time window.'}
            </div>
          ) : (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="shortTime" stroke="#94a3b8" fontSize={10} />
                  <YAxis yAxisId="left" stroke="#94a3b8" fontSize={10} />
                  <YAxis yAxisId="right" orientation="right" stroke="#94a3b8" fontSize={10} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#091122', borderColor: '#334155', fontSize: 11 }}
                  />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Line
                    yAxisId="left"
                    type="monotone"
                    dataKey="p95_latency_ms"
                    stroke="#06b6d4"
                    name="P95 Latency (ms)"
                    strokeWidth={2}
                  />
                  <Line
                    yAxisId="right"
                    type="monotone"
                    dataKey="error_rate_pct"
                    stroke="#f43f5e"
                    name="Error Rate (%)"
                    strokeWidth={2}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
          {caseData.correlated_metrics.detected_anomalies.length > 0 && (
            <div className="text-xs text-cyan-200 bg-cyan-950/30 border border-cyan-500/30 rounded-lg p-2.5">
              {caseData.correlated_metrics.detected_anomalies.join(' ')}
            </div>
          )}
        </div>
      </div>

      {/* Documentation Citations & Safe Verification Steps */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-navy-900 border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
            <BookMarked className="w-4 h-4 text-cyan-400" />
            Retrieved Documentation Citations (FR-05)
          </h3>
          {caseData.doc_citations.length === 0 ? (
            <p className="text-xs text-slate-500">No documentation sections matched this case.</p>
          ) : (
            <div className="space-y-2.5">
              {caseData.doc_citations.map((dc, i) => (
                <div
                  key={`${dc.evidence_id}-${i}`}
                  className="bg-navy-950 border border-slate-800 rounded-lg p-3 space-y-1.5 text-xs"
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => handleCitationClick(dc.evidence_id)}
                        className="px-1.5 py-0.5 rounded bg-cyan-500/15 hover:bg-cyan-500/30 text-cyan-300 font-mono border border-cyan-500/30"
                      >
                        {dc.evidence_id}
                      </button>
                      <span className="font-medium text-slate-200">{dc.section}</span>
                    </div>
                    <span className="text-slate-500">Score: {dc.relevance_score.toFixed(2)}</span>
                  </div>
                  <p className="text-slate-400 text-[11px]">{dc.filename}</p>
                  <p className="text-slate-300 leading-relaxed whitespace-pre-wrap">{dc.snippet}</p>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="bg-navy-900 border border-slate-800 rounded-xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
              <Terminal className="w-4 h-4 text-emerald-400" />
              Safe Verification Steps (FR-07)
            </h3>
            <span className="inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
              <Lock className="w-3 h-3" />
              Read-Only Only
            </span>
          </div>
          <div className="space-y-2.5">
            {caseData.verification_steps.map((vs) => (
              <div
                key={vs.step_number}
                className="bg-navy-950 border border-slate-800 rounded-lg p-3 space-y-1 text-xs"
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-cyan-300">Step {vs.step_number}</span>
                  <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 text-[11px]">
                    {vs.required_access_level}
                  </span>
                </div>
                <p className="text-slate-100 font-medium">{vs.recommended_action}</p>
                <p className="text-slate-400">
                  <span className="text-slate-500">Reason:</span> {vs.reason}
                </p>
                <p className="text-slate-400">
                  <span className="text-slate-500">Expected:</span> {vs.expected_observation}
                </p>
                {vs.escalation_recommendation && (
                  <p className="text-amber-300/90">
                    <span className="font-medium">Escalation:</span> {vs.escalation_recommendation}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Limitations & Reviewer Feedback */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-navy-900 border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
            <FileText className="w-4 h-4 text-blue-400" />
            Diagnostic Limitations & Redaction Audit
          </h3>
          <ul className="list-disc list-inside text-xs text-slate-300 space-y-1">
            {caseData.limitations.map((lim, idx) => (
              <li key={idx}>{lim}</li>
            ))}
          </ul>
          <div className="pt-2 border-t border-slate-800 text-xs text-slate-400">
            Evidence Items Recorded:{' '}
            <span className="inline-flex flex-wrap gap-1.5 ml-1">
              {caseData.evidence_inventory.map((ev) => (
                <button
                  key={ev.evidence_id}
                  type="button"
                  onClick={() => onOpenEvidence(ev)}
                  className="px-1.5 py-0.5 rounded bg-navy-800 hover:bg-navy-700 text-cyan-300 font-mono border border-slate-700"
                >
                  {ev.evidence_id}
                </button>
              ))}
            </span>
          </div>
        </div>

        <div className="bg-navy-900 border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-200">Reviewer Feedback (FR-08)</h3>
          <form onSubmit={handleSubmitFeedback} className="space-y-3 text-xs">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              <select
                aria-label="Feedback decision"
                value={decision}
                onChange={(e) =>
                  setDecision(
                    e.target.value as 'confirmed' | 'rejected' | 'needs_investigation'
                  )
                }
                className="bg-navy-950 border border-slate-700 rounded-lg px-2.5 py-2 text-slate-100"
              >
                <option value="confirmed">Confirm Diagnosis</option>
                <option value="rejected">Reject Diagnosis</option>
                <option value="needs_investigation">Needs Investigation</option>
              </select>
              <input
                type="text"
                value={reviewerName}
                onChange={(e) => setReviewerName(e.target.value)}
                placeholder="Reviewer Name"
                className="bg-navy-950 border border-slate-700 rounded-lg px-2.5 py-2 text-slate-100"
              />
              <select
                aria-label="Target cause rank"
                value={selectedRank}
                onChange={(e) => setSelectedRank(Number(e.target.value))}
                className="bg-navy-950 border border-slate-700 rounded-lg px-2.5 py-2 text-slate-100"
              >
                {caseData.ranked_causes.map((rc) => (
                  <option key={rc.rank} value={rc.rank}>
                    Rank #{rc.rank}
                  </option>
                ))}
              </select>
            </div>
            <textarea
              rows={2}
              value={annotations}
              onChange={(e) => setAnnotations(e.target.value)}
              placeholder="Add audit annotations or verification notes..."
              className="w-full bg-navy-950 border border-slate-700 rounded-lg p-2.5 text-slate-100"
            />
            <div className="flex items-center justify-between gap-3">
              <button
                type="submit"
                disabled={submittingFb}
                className="px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white font-semibold"
              >
                {submittingFb ? 'Saving...' : 'Submit Feedback'}
              </button>
              {fbMessage && <span className="text-emerald-400">{fbMessage}</span>}
            </div>
          </form>

          {caseData.feedback.length > 0 && (
            <div className="pt-3 border-t border-slate-800 space-y-2">
              <p className="text-xs font-medium text-slate-400">Stored Feedback Audit Trail</p>
              {caseData.feedback.map((fb) => (
                <div
                  key={fb.id}
                  className="bg-navy-950 border border-slate-800 rounded-lg p-2.5 text-xs flex justify-between gap-2"
                >
                  <div>
                    <span className="font-semibold text-slate-200">{fb.reviewer_name}</span>{' '}
                    <span className="uppercase text-cyan-300 font-mono">[{fb.decision}]</span>
                    {fb.annotations && <p className="text-slate-400 mt-1">{fb.annotations}</p>}
                  </div>
                  <span className="text-[10px] text-slate-500 shrink-0">
                    {new Date(fb.created_at).toLocaleString()}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
