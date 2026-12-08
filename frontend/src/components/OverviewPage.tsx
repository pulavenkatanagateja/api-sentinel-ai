import React from 'react'
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  FolderKanban,
  Gauge,
  PlusCircle,
} from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { StatsData } from '../types'

interface OverviewPageProps {
  stats: StatsData | null
  loading: boolean
  onNavigateNew: () => void
  onOpenCase: (caseId: string) => void
}

export const OverviewPage: React.FC<OverviewPageProps> = ({
  stats,
  loading,
  onNavigateNew,
  onOpenCase,
}) => {
  if (loading && !stats) {
    return <div className="text-sm text-slate-400 py-12">Loading live case statistics...</div>
  }

  const s = stats || {
    total_cases: 0,
    reviewed_cases: 0,
    uncertain_cases: 0,
    average_confidence: 0,
    category_distribution: [],
    failure_trends: [],
    recent_diagnoses: [],
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold text-slate-100">Reliability Overview</h2>
          <p className="text-sm text-slate-400">
            Live diagnostic metrics computed directly from persisted cases in SQLite.
          </p>
        </div>
        <button
          type="button"
          onClick={onNavigateNew}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium transition-colors"
        >
          <PlusCircle className="w-4 h-4" />
          New Diagnosis
        </button>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-navy-900 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
            <span>Total Analyzed Cases</span>
            <FolderKanban className="w-4 h-4 text-cyan-400" />
          </div>
          <p className="text-2xl font-bold text-slate-100 mt-2">{s.total_cases}</p>
          <p className="text-xs text-slate-500 mt-1">Persisted audit records</p>
        </div>

        <div className="bg-navy-900 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
            <span>Reviewed Cases</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
          </div>
          <p className="text-2xl font-bold text-slate-100 mt-2">{s.reviewed_cases}</p>
          <p className="text-xs text-slate-500 mt-1">With human feedback</p>
        </div>

        <div className="bg-navy-900 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
            <span>Uncertain Cases</span>
            <AlertTriangle className="w-4 h-4 text-amber-400" />
          </div>
          <p className="text-2xl font-bold text-slate-100 mt-2">{s.uncertain_cases}</p>
          <p className="text-xs text-slate-500 mt-1">Flagged insufficient evidence</p>
        </div>

        <div className="bg-navy-900 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
            <span>Avg Heuristic Confidence</span>
            <Gauge className="w-4 h-4 text-blue-400" />
          </div>
          <p className="text-2xl font-bold text-slate-100 mt-2">
            {s.total_cases > 0 ? `${Math.round(s.average_confidence * 100)}%` : '—'}
          </p>
          <p className="text-xs text-slate-500 mt-1">Evidence alignment score</p>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-navy-900 border border-slate-800 rounded-xl p-5">
          <h3 className="text-sm font-semibold text-slate-200 mb-4">Failure Category Distribution</h3>
          {s.category_distribution.length === 0 ? (
            <div className="h-56 flex flex-col items-center justify-center text-xs text-slate-500">
              <Activity className="w-6 h-6 mb-2 text-slate-600" />
              No cases analyzed yet. Run a diagnosis or demo scenario to populate charts.
            </div>
          ) : (
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={s.category_distribution} layout="vertical" margin={{ left: 10, right: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis type="number" allowDecimals={false} stroke="#94a3b8" fontSize={11} />
                  <YAxis dataKey="category" type="category" width={150} stroke="#94a3b8" fontSize={11} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#091122', borderColor: '#334155', fontSize: 12 }}
                  />
                  <Bar dataKey="count" fill="#06b6d4" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="bg-navy-900 border border-slate-800 rounded-xl p-5">
          <h3 className="text-sm font-semibold text-slate-200 mb-4">Daily Diagnosis Trend</h3>
          {s.failure_trends.length === 0 ? (
            <div className="h-56 flex flex-col items-center justify-center text-xs text-slate-500">
              <Activity className="w-6 h-6 mb-2 text-slate-600" />
              Trend data appears once cases are persisted.
            </div>
          ) : (
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={s.failure_trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="date" stroke="#94a3b8" fontSize={11} />
                  <YAxis allowDecimals={false} stroke="#94a3b8" fontSize={11} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#091122', borderColor: '#334155', fontSize: 12 }}
                  />
                  <Line type="monotone" dataKey="total" stroke="#3b82f6" strokeWidth={2} name="Total Cases" />
                  <Line type="monotone" dataKey="uncertain" stroke="#f59e0b" strokeWidth={2} name="Uncertain" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      {/* Recent Diagnoses */}
      <div className="bg-navy-900 border border-slate-800 rounded-xl overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-800 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-slate-200">Recent Diagnoses</h3>
          <span className="text-xs text-slate-500">{s.recent_diagnoses.length} shown</span>
        </div>
        {s.recent_diagnoses.length === 0 ? (
          <div className="p-6 text-center text-sm text-slate-400">
            No diagnoses recorded yet. Go to <span className="text-cyan-400">New Diagnosis</span> to investigate an API failure.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-navy-950/60 text-slate-400 uppercase">
                <tr>
                  <th className="px-4 py-2.5">Case ID</th>
                  <th className="px-4 py-2.5">Category</th>
                  <th className="px-4 py-2.5">Endpoint</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5">Confidence</th>
                  <th className="px-4 py-2.5">Mode</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {s.recent_diagnoses.map((item) => (
                  <tr
                    key={item.id}
                    onClick={() => onOpenCase(item.id)}
                    className="hover:bg-navy-800/60 cursor-pointer transition-colors"
                  >
                    <td className="px-4 py-3 font-mono text-cyan-300">{item.id}</td>
                    <td className="px-4 py-3 text-slate-200 font-medium">{item.failure_category}</td>
                    <td className="px-4 py-3 font-mono text-slate-300">{item.endpoint || '—'}</td>
                    <td className="px-4 py-3 font-mono text-slate-300">{item.http_status || '—'}</td>
                    <td className="px-4 py-3 text-slate-200">
                      {Math.round(item.overall_confidence * 100)}% ({item.confidence_label})
                    </td>
                    <td className="px-4 py-3 text-slate-400">{item.diagnosis_mode}</td>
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
