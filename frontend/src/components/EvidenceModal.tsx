import React from 'react'
import { ShieldAlert, X } from 'lucide-react'
import type { EvidenceItem } from '../types'

interface EvidenceModalProps {
  item: EvidenceItem | null
  onClose: () => void
}

export const EvidenceModal: React.FC<EvidenceModalProps> = ({ item, onClose }) => {
  if (!item) return null

  return (
    <div
      className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-3xl bg-navy-900 border border-slate-700 rounded-xl shadow-2xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="px-5 py-4 bg-navy-800 border-b border-slate-700 flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2">
              <span className="px-2 py-0.5 text-xs font-mono font-semibold rounded bg-cyan-500/20 text-cyan-300 border border-cyan-500/30">
                {item.evidence_id}
              </span>
              <span className="text-xs uppercase tracking-wider text-slate-400 font-semibold">
                {item.source_type.replace('_', ' ')}
              </span>
              {item.redacted_fields_count > 0 && (
                <span className="inline-flex items-center gap-1 px-2 py-0.5 text-xs rounded bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                  <ShieldAlert className="w-3 h-3" />
                  {item.redacted_fields_count} secret(s) redacted
                </span>
              )}
            </div>
            <p className="text-sm text-slate-200 font-medium mt-1">
              {item.filename} {item.section ? `— ${item.section}` : ''}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-700/50"
            aria-label="Close evidence record"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-5 space-y-3">
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
            <div className="bg-navy-950 border border-slate-800 rounded-lg p-2.5">
              <span className="text-slate-500 block">Endpoint</span>
              <span className="font-mono text-slate-200">{item.endpoint || 'N/A'}</span>
            </div>
            <div className="bg-navy-950 border border-slate-800 rounded-lg p-2.5">
              <span className="text-slate-500 block">Timestamp</span>
              <span className="font-mono text-slate-200">{item.timestamp || 'N/A'}</span>
            </div>
            <div className="bg-navy-950 border border-slate-800 rounded-lg p-2.5">
              <span className="text-slate-500 block">Section</span>
              <span className="text-slate-200">{item.section || 'General'}</span>
            </div>
          </div>

          <div>
            <p className="text-xs font-medium text-slate-400 mb-1.5">Redacted Evidence Record</p>
            <pre className="bg-navy-950 border border-slate-800 rounded-lg p-4 text-xs font-mono text-slate-200 overflow-x-auto max-h-96 whitespace-pre-wrap break-words">
              {item.content}
            </pre>
          </div>
        </div>
      </div>
    </div>
  )
}
