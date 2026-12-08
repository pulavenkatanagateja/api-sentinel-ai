import React from 'react'
import { BookOpen, Cpu, Lock, Settings as SettingsIcon } from 'lucide-react'
import type { HealthInfo } from '../types'

interface SettingsPageProps {
  health: HealthInfo | null
  useAiPreference: boolean
  onChangeUseAi: (val: boolean) => void
  timeWindowMinutes: number
  onChangeTimeWindow: (val: number) => void
}

export const SettingsPage: React.FC<SettingsPageProps> = ({
  health,
  useAiPreference,
  onChangeUseAi,
  timeWindowMinutes,
  onChangeTimeWindow,
}) => {
  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h2 className="text-xl font-semibold text-slate-100 flex items-center gap-2">
          <SettingsIcon className="w-5 h-5 text-cyan-400" />
          Diagnostic Engine Settings
        </h2>
        <p className="text-sm text-slate-400">
          Configure diagnostic mode preference, metric correlation window, and review security posture.
        </p>
      </div>

      <div className="bg-navy-900 border border-slate-800 rounded-xl p-5 space-y-5 text-sm">
        <div className="flex items-start justify-between gap-4 pb-4 border-b border-slate-800">
          <div>
            <p className="font-medium text-slate-100 flex items-center gap-2">
              <Cpu className="w-4 h-4 text-cyan-400" />
              Hybrid AI Mode Preference
            </p>
            <p className="text-xs text-slate-400 mt-1">
              When GEMINI_API_KEY is configured on the backend, AI-assisted interpretation enriches sanitized evidence. Otherwise, Local Diagnostic Mode is used automatically.
            </p>
            <p className="text-xs text-slate-500 mt-1">
              Backend AI Status:{' '}
              <span className="text-cyan-300 font-medium">
                {health?.ai_configured ? `Configured (${health.gemini_model})` : 'Not configured (Local Mode active)'}
              </span>
            </p>
          </div>
          <label className="inline-flex items-center gap-2 cursor-pointer shrink-0">
            <input
              type="checkbox"
              checked={useAiPreference}
              onChange={(e) => onChangeUseAi(e.target.checked)}
              className="w-4 h-4 accent-cyan-500"
            />
            <span className="text-xs text-slate-200">Prefer AI-Assisted</span>
          </label>
        </div>

        <div className="flex items-center justify-between gap-4 pb-4 border-b border-slate-800">
          <div>
            <p className="font-medium text-slate-100">Metric Correlation Time Window</p>
            <p className="text-xs text-slate-400 mt-1">
              Symmetric +/- minute window around request timestamp used to correlate endpoint telemetry.
            </p>
          </div>
          <select
            aria-label="Metric correlation time window"
            value={timeWindowMinutes}
            onChange={(e) => onChangeTimeWindow(Number(e.target.value))}
            className="bg-navy-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-100"
          >
            <option value={5}>+/- 5 minutes</option>
            <option value={15}>+/- 15 minutes (Default)</option>
            <option value={30}>+/- 30 minutes</option>
            <option value={60}>+/- 60 minutes</option>
          </select>
        </div>

        <div className="space-y-2">
          <p className="font-medium text-slate-100 flex items-center gap-2">
            <Lock className="w-4 h-4 text-emerald-400" />
            Security & Privacy Guardrails
          </p>
          <ul className="list-disc list-inside text-xs text-slate-400 space-y-1">
            <li>JWTs, Bearer/Basic auth headers, API keys, passwords, cookies, and DB URIs are redacted prior to persistence and AI calls.</li>
            <li>Uploaded documentation and logs are framed strictly as untrusted data; prompt-injection patterns are neutralized.</li>
            <li>Verification guidance enforces read-only checks; no production mutations or automated retries are performed.</li>
            <li>Upload size cap: {health?.max_upload_size_mb ?? 5} MB per file; executable extensions are blocked.</li>
          </ul>
        </div>
      </div>
    </div>
  )
}

export const HelpDocsPage: React.FC = () => {
  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h2 className="text-xl font-semibold text-slate-100 flex items-center gap-2">
          <BookOpen className="w-5 h-5 text-cyan-400" />
          Help & Documentation
        </h2>
        <p className="text-sm text-slate-400">
          Reference guide for API Sentinel AI capabilities, input formats, and diagnostic scoring.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
        <div className="bg-navy-900 border border-slate-800 rounded-xl p-5 space-y-2">
          <h3 className="text-sm font-semibold text-cyan-300">Supported Input Formats (FR-01)</h3>
          <p className="text-slate-300 leading-relaxed">
            Upload or paste request logs, response logs, error traces, endpoint metrics, and API documentation.
            Supported file types: <span className="font-mono text-slate-100">.json, .csv, .txt, .log, .md, .pdf, .docx</span>.
          </p>
        </div>
        <div className="bg-navy-900 border border-slate-800 rounded-xl p-5 space-y-2">
          <h3 className="text-sm font-semibold text-cyan-300">Heuristic Confidence Scores (FR-06)</h3>
          <p className="text-slate-300 leading-relaxed">
            Confidence scores (0–100%) are transparent heuristic evidence scores combining log signal strength,
            metric correlation, documentation citations, and penalties for contradictory or missing evidence — not calibrated probabilities.
          </p>
        </div>
        <div className="bg-navy-900 border border-slate-800 rounded-xl p-5 space-y-2">
          <h3 className="text-sm font-semibold text-cyan-300">Metric Correlation Rules (FR-04)</h3>
          <p className="text-slate-300 leading-relaxed">
            Metrics are normalized to UTC and filtered strictly by normalized endpoint path and configured time window.
            Unrelated endpoints or out-of-window rows are excluded and counted transparently.
          </p>
        </div>
        <div className="bg-navy-900 border border-slate-800 rounded-xl p-5 space-y-2">
          <h3 className="text-sm font-semibold text-cyan-300">Safe Read-Only Guidance (FR-07)</h3>
          <p className="text-slate-300 leading-relaxed">
            Every recommended verification step is screened to ensure non-destructive, read-only inspection
            and explicit escalation guidance when privileged intervention is required.
          </p>
        </div>
      </div>
    </div>
  )
}
