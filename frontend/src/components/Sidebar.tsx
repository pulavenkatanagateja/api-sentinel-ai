import React from 'react'
import {
  Activity,
  BarChart3,
  BookOpen,
  Cpu,
  FileSearch,
  History,
  LayoutDashboard,
  PlusCircle,
  Settings,
  ShieldCheck,
} from 'lucide-react'
import type { HealthInfo } from '../types'

export type NavTab =
  | 'overview'
  | 'new-diagnosis'
  | 'results'
  | 'evidence'
  | 'history'
  | 'evaluation'
  | 'settings'
  | 'help'

interface SidebarProps {
  activeTab: NavTab
  onSelectTab: (tab: NavTab) => void
  health: HealthInfo | null
  useAiPreference: boolean
  hasActiveCase: boolean
}

const NAV_ITEMS: { id: NavTab; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'new-diagnosis', label: 'New Diagnosis', icon: PlusCircle },
  { id: 'results', label: 'Diagnosis Results', icon: Activity },
  { id: 'evidence', label: 'Evidence Explorer', icon: FileSearch },
  { id: 'history', label: 'Case History', icon: History },
  { id: 'evaluation', label: 'Evaluation Dashboard', icon: BarChart3 },
  { id: 'settings', label: 'Settings', icon: Settings },
  { id: 'help', label: 'Help & Documentation', icon: BookOpen },
]

export const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  onSelectTab,
  health,
  useAiPreference,
  hasActiveCase,
}) => {
  const aiActive = Boolean(health?.ai_configured && useAiPreference)

  return (
    <aside className="w-64 shrink-0 bg-navy-900 border-r border-slate-800/80 flex flex-col min-h-screen">
      <div className="px-5 py-5 border-b border-slate-800/80">
        <div className="flex items-center gap-2.5">
          <div className="h-9 w-9 rounded-lg bg-cyan-500/15 border border-cyan-500/30 flex items-center justify-center">
            <ShieldCheck className="w-5 h-5 text-cyan-400" />
          </div>
          <div>
            <h1 className="text-sm font-semibold tracking-tight text-slate-100">API Sentinel AI</h1>
            <p className="text-[11px] text-slate-400">Failure Diagnosis Engine</p>
          </div>
        </div>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon
          const isActive = activeTab === item.id
          const disabled = item.id === 'results' && !hasActiveCase
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelectTab(item.id)}
              className={`w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-blue-600/20 text-cyan-300 border border-blue-500/30'
                  : 'text-slate-300 hover:bg-navy-800 hover:text-slate-100 border border-transparent'
              }`}
            >
              <span className="flex items-center gap-2.5">
                <Icon className={`w-4 h-4 ${isActive ? 'text-cyan-400' : 'text-slate-400'}`} />
                {item.label}
              </span>
              {disabled && (
                <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">None</span>
              )}
            </button>
          )
        })}
      </nav>

      <div className="p-4 border-t border-slate-800/80 space-y-2.5">
        <div
          className={`rounded-lg p-3 border text-xs ${
            aiActive
              ? 'bg-cyan-950/30 border-cyan-500/30 text-cyan-200'
              : 'bg-navy-800 border-slate-700/70 text-slate-300'
          }`}
        >
          <div className="flex items-center gap-2 font-semibold mb-1">
            <Cpu className={`w-3.5 h-3.5 ${aiActive ? 'text-cyan-400' : 'text-blue-400'}`} />
            <span>{aiActive ? 'AI-Assisted Mode' : 'Local Diagnostic Mode'}</span>
          </div>
          <p className="text-[11px] text-slate-400 leading-relaxed">
            {aiActive
              ? `Gemini (${health?.gemini_model}) with deterministic validation.`
              : 'Deterministic rule, TF-IDF RAG & Pandas correlation engine active.'}
          </p>
        </div>
        <div className="text-[11px] text-slate-500 flex items-center justify-between px-1">
          <span>Privacy Redaction</span>
          <span className="text-emerald-400 font-medium">Active</span>
        </div>
      </div>
    </aside>
  )
}
