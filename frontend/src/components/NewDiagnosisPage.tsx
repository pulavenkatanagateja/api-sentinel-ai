import React, { useState } from 'react'
import {
  CheckCircle2,
  FileUp,
  Loader2,
  Play,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  Trash2,
  X,
} from 'lucide-react'
import { api } from '../api/client'
import type { DiagnosisCase, ScenarioItem, UploadedEvidenceFile } from '../types'

interface NewDiagnosisPageProps {
  scenarios: ScenarioItem[]
  useAiPreference: boolean
  timeWindowMinutes: number
  onDiagnosisComplete: (result: DiagnosisCase) => void
}

const ANALYSIS_STAGES = [
  'Validating evidence',
  'Redacting sensitive information',
  'Classifying failure',
  'Correlating metrics',
  'Retrieving documentation',
  'Ranking probable causes',
  'Generating verification guidance',
]

export const NewDiagnosisPage: React.FC<NewDiagnosisPageProps> = ({
  scenarios,
  useAiPreference,
  timeWindowMinutes,
  onDiagnosisComplete,
}) => {
  const [selectedScenarioId, setSelectedScenarioId] = useState<string>('')
  const [title, setTitle] = useState('')
  const [requestLog, setRequestLog] = useState('')
  const [responseLog, setResponseLog] = useState('')
  const [errorMessage, setErrorMessage] = useState('')
  const [metricsData, setMetricsData] = useState('')
  const [apiDocs, setApiDocs] = useState('')
  const [uploadedFiles, setUploadedFiles] = useState<UploadedEvidenceFile[]>([])
  const [uploadSourceType, setUploadSourceType] =
    useState<UploadedEvidenceFile['source_type']>('request_log')
  const [dragActive, setDragActive] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [analyzing, setAnalyzing] = useState(false)
  const [activeStageIdx, setActiveStageIdx] = useState<number>(-1)
  const [errorBanner, setErrorBanner] = useState<string | null>(null)

  const handleSelectScenario = (scenarioId: string) => {
    setSelectedScenarioId(scenarioId)
    setErrorBanner(null)
    if (!scenarioId) return
    const sc = scenarios.find((s) => s.id === scenarioId)
    if (!sc) return
    setTitle(sc.name)
    setRequestLog(sc.request_log || '')
    setResponseLog(sc.response_log || '')
    setErrorMessage(sc.error_message || '')
    setMetricsData(sc.metrics_data || '')
    setApiDocs(sc.api_docs || '')
  }

  const handleClear = () => {
    setSelectedScenarioId('')
    setTitle('')
    setRequestLog('')
    setResponseLog('')
    setErrorMessage('')
    setMetricsData('')
    setApiDocs('')
    setUploadedFiles([])
    setActiveStageIdx(-1)
    setErrorBanner(null)
  }

  const handleReset = () => {
    if (selectedScenarioId) {
      handleSelectScenario(selectedScenarioId)
      setUploadedFiles([])
    } else {
      handleClear()
    }
  }

  const processFiles = async (files: FileList | null) => {
    if (!files || files.length === 0) return
    setUploading(true)
    setErrorBanner(null)
    try {
      const results: UploadedEvidenceFile[] = []
      for (const file of Array.from(files)) {
        const uploaded = await api.uploadEvidenceFile(file, uploadSourceType)
        results.push(uploaded)
      }
      setUploadedFiles((prev) => [...prev, ...results])
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : 'File upload failed')
    } finally {
      setUploading(false)
    }
  }

  const handleAnalyze = async () => {
    setErrorBanner(null)
    setAnalyzing(true)
    setActiveStageIdx(0)

    // Advance visual stage indicator smoothly while awaiting backend response
    const timer = window.setInterval(() => {
      setActiveStageIdx((prev) => (prev < ANALYSIS_STAGES.length - 2 ? prev + 1 : prev))
    }, 220)

    try {
      const result = await api.diagnose({
        title: title || undefined,
        scenario_id: selectedScenarioId || undefined,
        request_log: requestLog || undefined,
        response_log: responseLog || undefined,
        error_message: errorMessage || undefined,
        metrics_data: metricsData || undefined,
        api_docs: apiDocs || undefined,
        uploaded_files: uploadedFiles,
        time_window_minutes: timeWindowMinutes,
        use_ai: useAiPreference,
      })
      window.clearInterval(timer)
      setActiveStageIdx(ANALYSIS_STAGES.length)
      onDiagnosisComplete(result)
    } catch (err) {
      window.clearInterval(timer)
      setActiveStageIdx(-1)
      setErrorBanner(err instanceof Error ? err.message : 'Diagnosis failed')
    } finally {
      setAnalyzing(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold text-slate-100">New Failure Diagnosis</h2>
          <p className="text-sm text-slate-400">
            Ingest logs, metrics, error output, and API documentation. Secrets are redacted before processing.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleReset}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-navy-800 hover:bg-navy-700 border border-slate-700 text-xs font-medium text-slate-200"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            Reset
          </button>
          <button
            type="button"
            onClick={handleClear}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-navy-800 hover:bg-navy-700 border border-slate-700 text-xs font-medium text-slate-300"
          >
            <Trash2 className="w-3.5 h-3.5" />
            Clear
          </button>
          <button
            type="button"
            disabled={analyzing}
            onClick={handleAnalyze}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white text-sm font-semibold transition-colors"
          >
            {analyzing ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
            Analyze Failure
          </button>
        </div>
      </div>

      {errorBanner && (
        <div className="p-3.5 rounded-lg bg-rose-950/60 border border-rose-500/40 text-rose-200 text-sm">
          {errorBanner}
        </div>
      )}

      {/* Demo Scenario Selector */}
      <div className="bg-navy-900 border border-slate-800 rounded-xl p-4 flex flex-col md:flex-row md:items-center gap-4">
        <div className="flex items-center gap-2.5 shrink-0">
          <Sparkles className="w-4 h-4 text-cyan-400" />
          <div>
            <span className="text-sm font-medium text-slate-200 block">Demonstration Scenarios</span>
            <span className="text-[11px] text-amber-400/90 font-medium">
              SYNTHETIC DEMONSTRATION DATA
            </span>
          </div>
        </div>
        <select
          aria-label="Demo scenario selector"
          value={selectedScenarioId}
          onChange={(e) => handleSelectScenario(e.target.value)}
          className="flex-1 bg-navy-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 focus:outline-none focus:border-cyan-500"
        >
          <option value="">-- Select a preloaded synthetic scenario (1-10) --</option>
          {scenarios.map((sc) => (
            <option key={sc.id} value={sc.id}>
              {sc.name}
            </option>
          ))}
        </select>
      </div>

      {/* Pipeline Stages Progress */}
      <div className="bg-navy-900 border border-slate-800 rounded-xl p-4">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Diagnostic Pipeline Stages
          </h3>
          <span className="inline-flex items-center gap-1 text-xs text-emerald-400">
            <ShieldCheck className="w-3.5 h-3.5" />
            Pre-Persistence Redaction Enabled
          </span>
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2">
          {ANALYSIS_STAGES.map((stage, idx) => {
            const done = activeStageIdx > idx
            const current = analyzing && activeStageIdx === idx
            return (
              <div
                key={stage}
                className={`rounded-lg p-2.5 border text-xs transition-colors ${
                  done
                    ? 'bg-emerald-950/30 border-emerald-500/40 text-emerald-200'
                    : current
                    ? 'bg-cyan-950/40 border-cyan-500/50 text-cyan-200'
                    : 'bg-navy-950 border-slate-800 text-slate-400'
                }`}
              >
                <div className="flex items-center justify-between mb-1">
                  <span className="font-mono text-[10px]">0{idx + 1}</span>
                  {done && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />}
                  {current && <Loader2 className="w-3.5 h-3.5 text-cyan-400 animate-spin" />}
                </div>
                <p className="font-medium leading-snug">{stage}</p>
              </div>
            )
          })}
        </div>
      </div>

      {/* Drag & Drop File Upload */}
      <div className="bg-navy-900 border border-slate-800 rounded-xl p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-sm font-medium text-slate-200">Upload Evidence Files</h3>
            <p className="text-xs text-slate-400">
              Supports JSON, CSV, TXT, LOG, Markdown, PDF, and DOCX (max 5 MB).
            </p>
          </div>
          <select
            aria-label="Evidence file source type"
            value={uploadSourceType}
            onChange={(e) =>
              setUploadSourceType(e.target.value as UploadedEvidenceFile['source_type'])
            }
            className="bg-navy-950 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-slate-200"
          >
            <option value="request_log">Request Log</option>
            <option value="response_log">Response Log</option>
            <option value="error_message">Error Message</option>
            <option value="metric">Endpoint Metrics</option>
            <option value="documentation">API Documentation</option>
          </select>
        </div>

        <label
          onDragOver={(e) => {
            e.preventDefault()
            setDragActive(true)
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={(e) => {
            e.preventDefault()
            setDragActive(false)
            processFiles(e.dataTransfer.files)
          }}
          className={`flex flex-col items-center justify-center border-2 border-dashed rounded-xl p-6 cursor-pointer transition-colors ${
            dragActive
              ? 'border-cyan-400 bg-cyan-950/20'
              : 'border-slate-700 hover:border-slate-500 bg-navy-950/50'
          }`}
        >
          <input
            type="file"
            multiple
            accept=".json,.csv,.txt,.log,.md,.markdown,.pdf,.docx"
            className="hidden"
            onChange={(e) => processFiles(e.target.files)}
          />
          {uploading ? (
            <Loader2 className="w-6 h-6 text-cyan-400 animate-spin mb-2" />
          ) : (
            <FileUp className="w-6 h-6 text-cyan-400 mb-2" />
          )}
          <span className="text-sm text-slate-200 font-medium">
            Drag and drop evidence files here, or click to browse
          </span>
          <span className="text-xs text-slate-500 mt-1">
            Files are parsed safely and scrubbed for credentials immediately on upload
          </span>
        </label>

        {uploadedFiles.length > 0 && (
          <div className="flex flex-wrap gap-2">
            {uploadedFiles.map((uf, i) => (
              <div
                key={`${uf.filename}-${i}`}
                className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-navy-800 border border-slate-700 text-xs text-slate-200"
              >
                <span className="font-mono text-cyan-300">{uf.source_type}</span>
                <span>{uf.filename}</span>
                {uf.redacted_fields_count ? (
                  <span className="text-emerald-400">({uf.redacted_fields_count} redacted)</span>
                ) : null}
                <button
                  type="button"
                  onClick={() => setUploadedFiles((prev) => prev.filter((_, idx) => idx !== i))}
                  className="text-slate-400 hover:text-white"
                >
                  <X className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Paste Inputs */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="bg-navy-900 border border-slate-800 rounded-xl p-4 space-y-2">
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400 block">
            Request Log (JSON or raw HTTP log)
          </label>
          <textarea
            rows={6}
            value={requestLog}
            onChange={(e) => setRequestLog(e.target.value)}
            placeholder='{"timestamp": "2026-12-08T08:15:10Z", "method": "POST", "endpoint": "/api/v1/orders", ...}'
            className="w-full bg-navy-950 border border-slate-800 rounded-lg p-3 text-xs font-mono text-slate-200 focus:outline-none focus:border-cyan-500"
          />
        </div>

        <div className="bg-navy-900 border border-slate-800 rounded-xl p-4 space-y-2">
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400 block">
            Response Log (Status, headers, body)
          </label>
          <textarea
            rows={6}
            value={responseLog}
            onChange={(e) => setResponseLog(e.target.value)}
            placeholder='{"status_code": 400, "latency_ms": 42, "body": {"error_code": "VALIDATION_ERROR"}}'
            className="w-full bg-navy-950 border border-slate-800 rounded-lg p-3 text-xs font-mono text-slate-200 focus:outline-none focus:border-cyan-500"
          />
        </div>

        <div className="bg-navy-900 border border-slate-800 rounded-xl p-4 space-y-2 lg:col-span-2">
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400 block">
            Error Message / Exception Stack Trace
          </label>
          <textarea
            rows={3}
            value={errorMessage}
            onChange={(e) => setErrorMessage(e.target.value)}
            placeholder="Paste manual error message, gateway fault, or application exception log..."
            className="w-full bg-navy-950 border border-slate-800 rounded-lg p-3 text-xs font-mono text-slate-200 focus:outline-none focus:border-cyan-500"
          />
        </div>

        <div className="bg-navy-900 border border-slate-800 rounded-xl p-4 space-y-2">
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400 block">
            Endpoint Metrics (CSV or JSON time-series)
          </label>
          <textarea
            rows={6}
            value={metricsData}
            onChange={(e) => setMetricsData(e.target.value)}
            placeholder="timestamp,endpoint,avg_latency_ms,p95_latency_ms,request_count,error_rate_pct,dependency_status"
            className="w-full bg-navy-950 border border-slate-800 rounded-lg p-3 text-xs font-mono text-slate-200 focus:outline-none focus:border-cyan-500"
          />
        </div>

        <div className="bg-navy-900 border border-slate-800 rounded-xl p-4 space-y-2">
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400 block">
            API Documentation (Markdown or plain text)
          </label>
          <textarea
            rows={6}
            value={apiDocs}
            onChange={(e) => setApiDocs(e.target.value)}
            placeholder="# Endpoint Specification&#10;Required headers, schema fields, rate limits, timeout SLA, error definitions..."
            className="w-full bg-navy-950 border border-slate-800 rounded-lg p-3 text-xs font-mono text-slate-200 focus:outline-none focus:border-cyan-500"
          />
        </div>
      </div>
    </div>
  )
}
