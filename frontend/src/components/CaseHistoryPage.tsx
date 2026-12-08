import React, { useMemo, useState } from 'react'
import { ArrowUpDown, ExternalLink, Search } from 'lucide-react'
import type { CaseSummary } from '../types'

interface CaseHistoryPageProps {
  cases: CaseSummary[]
  onOpenCase: (caseId: string) => void
}

export const CaseHistoryPage: React.FC<CaseHistoryPageProps> = ({ cases, onOpenCase }) => {
  const [search, setSearch] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('all')
  const [sortBy, setSortBy] = useState<'newest' | 'oldest' | 'confidence'>('newest')

  const categories = useMemo(() => {
    const set = new Set(cases.map((c) => c.failure_category))
    return ['all', ...Array.from(set)]
  }, [cases])

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase()
    const list = cases.filter((c) => {
      if (categoryFilter !== 'all' && c.failure_category !== categoryFilter) return false
      if (!q) return true
      return (
        c.id.toLowerCase().includes(q) ||
        c.title.toLowerCase().includes(q) ||
        (c.endpoint || '').toLowerCase().includes(q) ||
        c.failure_category.toLowerCase().includes(q)
      )
    })
    return [...list].sort((a, b) => {
      if (sortBy === 'confidence') return b.overall_confidence - a.overall_confidence
      if (sortBy === 'oldest') return a.created_at.localeCompare(b.created_at)
      return b.created_at.localeCompare(a.created_at)
    })
  }, [cases, search, categoryFilter, sortBy])

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-semibold text-slate-100">Case History</h2>
        <p className="text-sm text-slate-400">
          Search, filter, and reopen persisted diagnostic cases and reviewer feedback.
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by Case ID, endpoint, title..."
            className="w-full bg-navy-900 border border-slate-800 rounded-lg pl-9 pr-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-cyan-500"
          />
        </div>
        <select
          aria-label="Filter by failure category"
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="bg-navy-900 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-200"
        >
          {categories.map((cat) => (
            <option key={cat} value={cat}>
              {cat === 'all' ? 'All Categories' : cat}
            </option>
          ))}
        </select>
        <div className="inline-flex items-center gap-1.5 bg-navy-900 border border-slate-800 rounded-lg px-3 py-2 text-xs">
          <ArrowUpDown className="w-3.5 h-3.5 text-slate-400" />
          <select
            aria-label="Sort cases"
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as 'newest' | 'oldest' | 'confidence')}
            className="bg-transparent text-slate-200 focus:outline-none"
          >
            <option value="newest">Newest First</option>
            <option value="oldest">Oldest First</option>
            <option value="confidence">Highest Confidence</option>
          </select>
        </div>
      </div>

      <div className="bg-navy-900 border border-slate-800 rounded-xl overflow-hidden">
        {filtered.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-400">
            No persisted cases match your search criteria.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-navy-950/70 text-slate-400 uppercase">
                <tr>
                  <th className="px-4 py-3">Case ID</th>
                  <th className="px-4 py-3">Classification</th>
                  <th className="px-4 py-3">Endpoint</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Confidence</th>
                  <th className="px-4 py-3">Feedback</th>
                  <th className="px-4 py-3">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {filtered.map((c) => (
                  <tr key={c.id} className="hover:bg-navy-800/50">
                    <td className="px-4 py-3 font-mono text-cyan-300">{c.id}</td>
                    <td className="px-4 py-3 text-slate-200 font-medium">{c.failure_category}</td>
                    <td className="px-4 py-3 font-mono text-slate-300">{c.endpoint || '—'}</td>
                    <td className="px-4 py-3 font-mono text-slate-300">{c.http_status || '—'}</td>
                    <td className="px-4 py-3 text-slate-200">
                      {Math.round(c.overall_confidence * 100)}% ({c.confidence_label})
                    </td>
                    <td className="px-4 py-3">
                      {c.feedback_status ? (
                        <span className="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 uppercase font-mono text-[10px]">
                          {c.feedback_status} ({c.feedback_count})
                        </span>
                      ) : (
                        <span className="text-slate-500">Pending</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <button
                        type="button"
                        onClick={() => onOpenCase(c.id)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-blue-600/20 hover:bg-blue-600/30 text-cyan-300 border border-blue-500/30"
                      >
                        Open
                        <ExternalLink className="w-3 h-3" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
