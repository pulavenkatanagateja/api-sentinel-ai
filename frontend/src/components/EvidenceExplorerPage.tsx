import React, { useMemo, useState } from 'react'
import { FileSearch, Search, ShieldCheck } from 'lucide-react'
import type { DiagnosisCase, EvidenceItem } from '../types'

interface EvidenceExplorerPageProps {
  caseData: DiagnosisCase | null
  onOpenEvidence: (item: EvidenceItem) => void
}

const SOURCE_TABS = [
  { id: 'all', label: 'All Evidence' },
  { id: 'request_log', label: 'Request Logs' },
  { id: 'response_log', label: 'Response Logs' },
  { id: 'metric', label: 'Metrics' },
  { id: 'error_message', label: 'Error Messages' },
  { id: 'documentation', label: 'Documentation Chunks' },
]

export const EvidenceExplorerPage: React.FC<EvidenceExplorerPageProps> = ({
  caseData,
  onOpenEvidence,
}) => {
  const [sourceFilter, setSourceFilter] = useState('all')
  const [searchQuery, setSearchQuery] = useState('')

  const filteredItems = useMemo(() => {
    if (!caseData) return []
    const q = searchQuery.trim().toLowerCase()
    return caseData.evidence_inventory.filter((item) => {
      if (sourceFilter !== 'all' && item.source_type !== sourceFilter) return false
      if (!q) return true
      return (
        item.evidence_id.toLowerCase().includes(q) ||
        item.filename.toLowerCase().includes(q) ||
        (item.endpoint || '').toLowerCase().includes(q) ||
        item.content.toLowerCase().includes(q)
      )
    })
  }, [caseData, sourceFilter, searchQuery])

  if (!caseData) {
    return (
      <div className="bg-navy-900 border border-slate-800 rounded-xl p-10 text-center text-sm text-slate-400">
        Select or run a diagnosis case to inspect its redacted evidence records and documentation chunks.
      </div>
    )
  }

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-semibold text-slate-100">Evidence Explorer</h2>
        <p className="text-sm text-slate-400">
          Inspecting redacted evidence records for{' '}
          <span className="font-mono text-cyan-300">{caseData.id}</span>
        </p>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-1.5">
          {SOURCE_TABS.map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setSourceFilter(t.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                sourceFilter === t.id
                  ? 'bg-cyan-600 text-white'
                  : 'bg-navy-900 border border-slate-800 text-slate-300 hover:bg-navy-800'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
        <div className="relative w-full sm:w-64">
          <Search className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Filter by ID, endpoint, text..."
            className="w-full bg-navy-900 border border-slate-800 rounded-lg pl-9 pr-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-cyan-500"
          />
        </div>
      </div>

      {filteredItems.length === 0 ? (
        <div className="bg-navy-900 border border-slate-800 rounded-xl p-8 text-center text-xs text-slate-500">
          <FileSearch className="w-6 h-6 mx-auto mb-2 text-slate-600" />
          No evidence items match your current filter.
        </div>
      ) : (
        <div className="space-y-3">
          {filteredItems.map((item) => (
            <div
              key={item.evidence_id}
              className="bg-navy-900 border border-slate-800 rounded-xl p-4 space-y-2.5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className="px-2 py-0.5 rounded bg-cyan-500/15 text-cyan-300 font-mono font-semibold border border-cyan-500/30">
                    {item.evidence_id}
                  </span>
                  <span className="uppercase text-[11px] font-semibold text-slate-400">
                    {item.source_type.replace('_', ' ')}
                  </span>
                  <span className="text-slate-300 font-medium">{item.filename}</span>
                  {item.endpoint && (
                    <span className="font-mono text-slate-400">{item.endpoint}</span>
                  )}
                  {item.timestamp && (
                    <span className="font-mono text-slate-500">{item.timestamp}</span>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  {item.redacted_fields_count > 0 && (
                    <span className="inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300">
                      <ShieldCheck className="w-3 h-3" />
                      {item.redacted_fields_count} masked
                    </span>
                  )}
                  <button
                    type="button"
                    onClick={() => onOpenEvidence(item)}
                    className="px-2.5 py-1 rounded bg-navy-800 hover:bg-navy-700 border border-slate-700 text-xs text-cyan-300"
                  >
                    Open Full Record
                  </button>
                </div>
              </div>
              <pre className="bg-navy-950 border border-slate-800 rounded-lg p-3 text-[11px] font-mono text-slate-300 overflow-x-auto max-h-40 whitespace-pre-wrap">
                {item.content.slice(0, 700)}
                {item.content.length > 700 ? '\n... (truncated, click Open Full Record)' : ''}
              </pre>
            </div>
          ))}
        </div>
      )}

      {caseData.doc_citations.length > 0 && (
        <div className="bg-navy-900 border border-slate-800 rounded-xl p-4 space-y-2">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Indexed Documentation Chunks Retrieved
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {caseData.doc_citations.map((c, idx) => (
              <div
                key={`${c.evidence_id}-${idx}`}
                className="bg-navy-950 border border-slate-800 rounded-lg p-3 text-xs space-y-1"
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-cyan-300">{c.section}</span>
                  <span className="text-slate-500 font-mono">
                    {c.evidence_id} • rel {c.relevance_score.toFixed(2)}
                  </span>
                </div>
                <p className="text-slate-300 line-clamp-3">{c.snippet}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
