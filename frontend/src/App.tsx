import React, { useCallback, useEffect, useState } from 'react'
import { api } from './api/client'
import { CaseHistoryPage } from './components/CaseHistoryPage'
import { DiagnosisResultsPage } from './components/DiagnosisResultsPage'
import { EvaluationDashboardPage } from './components/EvaluationDashboardPage'
import { EvidenceExplorerPage } from './components/EvidenceExplorerPage'
import { EvidenceModal } from './components/EvidenceModal'
import { NewDiagnosisPage } from './components/NewDiagnosisPage'
import { OverviewPage } from './components/OverviewPage'
import { HelpDocsPage, SettingsPage } from './components/SettingsHelpPages'
import { Sidebar, type NavTab } from './components/Sidebar'
import type {
  CaseSummary,
  DiagnosisCase,
  EvaluationData,
  EvidenceItem,
  HealthInfo,
  ScenarioItem,
  StatsData,
} from './types'

export function App() {
  const [activeTab, setActiveTab] = useState<NavTab>('overview')
  const [health, setHealth] = useState<HealthInfo | null>(null)
  const [stats, setStats] = useState<StatsData | null>(null)
  const [scenarios, setScenarios] = useState<ScenarioItem[]>([])
  const [cases, setCases] = useState<CaseSummary[]>([])
  const [evaluation, setEvaluation] = useState<EvaluationData | null>(null)
  const [activeCase, setActiveCase] = useState<DiagnosisCase | null>(null)
  const [modalEvidence, setModalEvidence] = useState<EvidenceItem | null>(null)
  const [loadingStats, setLoadingStats] = useState(false)

  const [useAiPreference, setUseAiPreference] = useState(true)
  const [timeWindowMinutes, setTimeWindowMinutes] = useState(15)

  const refreshAll = useCallback(async () => {
    setLoadingStats(true)
    try {
      const [h, st, sc, cs, ev] = await Promise.all([
        api.getHealth(),
        api.getStats(),
        api.getScenarios(),
        api.getCases(),
        api.getEvaluation(),
      ])
      setHealth(h)
      setStats(st)
      setScenarios(sc)
      setCases(cs)
      setEvaluation(ev)
    } catch {
      // Backend might still be starting up
    } finally {
      setLoadingStats(false)
    }
  }, [])

  useEffect(() => {
    refreshAll()
  }, [refreshAll])

  const handleOpenCase = async (caseId: string) => {
    try {
      const full = await api.getCase(caseId)
      setActiveCase(full)
      setActiveTab('results')
    } catch {
      // ignore
    }
  }

  const handleDiagnosisComplete = async (result: DiagnosisCase) => {
    setActiveCase(result)
    setActiveTab('results')
    try {
      const [st, cs] = await Promise.all([api.getStats(), api.getCases()])
      setStats(st)
      setCases(cs)
    } catch {
      // ignore
    }
  }

  const handleCaseUpdated = async (updated: DiagnosisCase) => {
    setActiveCase(updated)
    try {
      const [st, cs] = await Promise.all([api.getStats(), api.getCases()])
      setStats(st)
      setCases(cs)
    } catch {
      // ignore
    }
  }

  return (
    <div className="min-h-screen flex bg-navy-950 text-slate-100">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        health={health}
        useAiPreference={useAiPreference}
        hasActiveCase={Boolean(activeCase)}
      />

      <main className="flex-1 min-w-0 p-6 lg:p-8 overflow-y-auto">
        <div className="max-w-7xl mx-auto">
          {activeTab === 'overview' && (
            <OverviewPage
              stats={stats}
              loading={loadingStats}
              onNavigateNew={() => setActiveTab('new-diagnosis')}
              onOpenCase={handleOpenCase}
            />
          )}

          {activeTab === 'new-diagnosis' && (
            <NewDiagnosisPage
              scenarios={scenarios}
              useAiPreference={useAiPreference}
              timeWindowMinutes={timeWindowMinutes}
              onDiagnosisComplete={handleDiagnosisComplete}
            />
          )}

          {activeTab === 'results' && (
            <DiagnosisResultsPage
              caseData={activeCase}
              onOpenEvidence={(ev) => setModalEvidence(ev)}
              onCaseUpdated={handleCaseUpdated}
              onGoNewDiagnosis={() => setActiveTab('new-diagnosis')}
            />
          )}

          {activeTab === 'evidence' && (
            <EvidenceExplorerPage
              caseData={activeCase}
              onOpenEvidence={(ev) => setModalEvidence(ev)}
            />
          )}

          {activeTab === 'history' && (
            <CaseHistoryPage cases={cases} onOpenCase={handleOpenCase} />
          )}

          {activeTab === 'evaluation' && (
            <EvaluationDashboardPage evaluation={evaluation} onRefresh={refreshAll} />
          )}

          {activeTab === 'settings' && (
            <SettingsPage
              health={health}
              useAiPreference={useAiPreference}
              onChangeUseAi={setUseAiPreference}
              timeWindowMinutes={timeWindowMinutes}
              onChangeTimeWindow={setTimeWindowMinutes}
            />
          )}

          {activeTab === 'help' && <HelpDocsPage />}
        </div>
      </main>

      <EvidenceModal item={modalEvidence} onClose={() => setModalEvidence(null)} />
    </div>
  )
}

export default App
