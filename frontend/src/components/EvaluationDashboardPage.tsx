import React from 'react'
import { CheckCircle2, ShieldAlert, XCircle } from 'lucide-react'
import type { EvaluationData } from '../types'

interface EvaluationDashboardPageProps {
  evaluation: EvaluationData | null
  onRefresh: () => void
}

export const EvaluationDashboardPage: React.FC<EvaluationDashboardPageProps> = ({
  evaluation,
  onRefresh,
}) => {
  if (!evaluation || !evaluation.available) {
    return (
      <div className="bg-navy-900 border border-slate-800 rounded-xl p-8 text-center space-y-3">
        <p className="text-slate-200 font-medium">Evaluation results not generated yet.</p>
        <p className="text-xs text-slate-400">
          {evaluation?.message ||
            'Execute the Python evaluation pipeline (python -m evaluation.run_evaluation) to compute live accuracy metrics.'}
        </p>
        <button
          type="button"
          onClick={onRefresh}
          className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-xs font-medium"
        >
          Refresh Evaluation Data
        </button>
      </div>
    )
  }

  const pct = (val?: number) => (val != null ? `${(val * 100).toFixed(1)}%` : '—')

  const kpis = [
    { label: 'Classification Accuracy', value: pct(evaluation.classification_accuracy) },
    { label: 'Top-1 Diagnosis Accuracy', value: pct(evaluation.top1_diagnosis_accuracy) },
    { label: 'Top-3 Diagnosis Accuracy', value: pct(evaluation.top3_diagnosis_accuracy) },
    {
      label: 'Mean Reciprocal Rank (MRR)',
      value: evaluation.mean_reciprocal_rank != null ? evaluation.mean_reciprocal_rank.toFixed(3) : '—',
    },
    { label: 'Evidence Citation Validity', value: pct(evaluation.evidence_citation_correctness) },
    { label: 'Metric Correlation Accuracy', value: pct(evaluation.metric_correlation_accuracy) },
    { label: 'Redaction Effectiveness', value: pct(evaluation.redaction_effectiveness) },
    { label: 'Unsupported-Case Handling', value: pct(evaluation.unsupported_case_handling_accuracy) },
  ]

  const matrix = evaluation.confusion_matrix || {}
  const matrixLabels = Object.keys(matrix)

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold text-slate-100">Evaluation Dashboard</h2>
          <p className="text-sm text-slate-400">
            Measured metrics from executed evaluation suite ({evaluation.total_cases_evaluated} cases:{' '}
            {evaluation.demo_scenarios_count} demo + {evaluation.held_out_cases_count} held-out).
          </p>
        </div>
        <span className="text-xs text-slate-400 font-mono">
          Run: {evaluation.run_timestamp ? new Date(evaluation.run_timestamp).toLocaleString() : '—'}
        </span>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        {kpis.map((k) => (
          <div key={k.label} className="bg-navy-900 border border-slate-800 rounded-xl p-4">
            <span className="text-xs text-slate-400 block">{k.label}</span>
            <span className="text-2xl font-bold text-cyan-300 mt-1 block">{k.value}</span>
          </div>
        ))}
      </div>

      {/* Redaction Verification */}
      {evaluation.redaction_tests && evaluation.redaction_tests.length > 0 && (
        <div className="bg-navy-900 border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 text-emerald-400" />
            Secret Redaction & Safety Tests
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
            {evaluation.redaction_tests.map((rt) => (
              <div
                key={rt.test_name}
                className="bg-navy-950 border border-slate-800 rounded-lg p-3 flex items-center justify-between"
              >
                <div>
                  <p className="font-medium text-slate-200">{rt.test_name}</p>
                  <p className="text-slate-400">
                    Detected: {rt.secrets_detected} | Raw secret leaked:{' '}
                    {rt.raw_secret_leaked ? 'YES' : 'No'}
                  </p>
                </div>
                {rt.passed ? (
                  <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                ) : (
                  <XCircle className="w-4 h-4 text-rose-400 shrink-0" />
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Confusion Matrix */}
      {matrixLabels.length > 0 && (
        <div className="bg-navy-900 border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-200">Classification Confusion Matrix</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-navy-950 text-slate-400">
                <tr>
                  <th className="px-3 py-2">Expected \ Predicted</th>
                  {matrixLabels.map((lbl) => (
                    <th key={lbl} className="px-3 py-2">
                      {lbl}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {matrixLabels.map((rowLbl) => (
                  <tr key={rowLbl}>
                    <td className="px-3 py-2 font-medium text-slate-200">{rowLbl}</td>
                    {matrixLabels.map((colLbl) => {
                      const val = matrix[rowLbl]?.[colLbl] ?? 0
                      return (
                        <td
                          key={colLbl}
                          className={`px-3 py-2 font-mono ${
                            rowLbl === colLbl && val > 0
                              ? 'text-emerald-300 font-bold bg-emerald-950/30'
                              : val > 0
                              ? 'text-rose-300 bg-rose-950/20'
                              : 'text-slate-600'
                          }`}
                        >
                          {val}
                        </td>
                      )
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Scenario-level Results */}
      {evaluation.scenario_results && (
        <div className="bg-navy-900 border border-slate-800 rounded-xl overflow-hidden">
          <div className="px-5 py-3.5 border-b border-slate-800">
            <h3 className="text-sm font-semibold text-slate-200">Scenario-Level Evaluation Results</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-navy-950/70 text-slate-400 uppercase">
                <tr>
                  <th className="px-4 py-2.5">Scenario</th>
                  <th className="px-4 py-2.5">Dataset</th>
                  <th className="px-4 py-2.5">Expected</th>
                  <th className="px-4 py-2.5">Predicted</th>
                  <th className="px-4 py-2.5">Top-1</th>
                  <th className="px-4 py-2.5">Citations</th>
                  <th className="px-4 py-2.5">Safe Steps</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {evaluation.scenario_results.map((sr) => (
                  <tr key={sr.id} className="hover:bg-navy-800/40">
                    <td className="px-4 py-2.5 text-slate-200 font-medium">{sr.name}</td>
                    <td className="px-4 py-2.5 text-slate-400">{sr.dataset}</td>
                    <td className="px-4 py-2.5 text-slate-300">{sr.expected_category}</td>
                    <td
                      className={`px-4 py-2.5 font-medium ${
                        sr.classification_correct ? 'text-emerald-300' : 'text-rose-300'
                      }`}
                    >
                      {sr.predicted_category}
                    </td>
                    <td className="px-4 py-2.5">{sr.top1_correct ? 'Pass' : 'Miss'}</td>
                    <td className="px-4 py-2.5">{sr.citation_valid ? 'Valid' : 'Invalid'}</td>
                    <td className="px-4 py-2.5">{sr.guidance_safe ? 'Safe' : 'Flagged'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Known Limitations */}
      {evaluation.known_limitations && evaluation.known_limitations.length > 0 && (
        <div className="bg-navy-900 border border-slate-800 rounded-xl p-5 space-y-2">
          <h3 className="text-sm font-semibold text-slate-200">Known Limitations & Trade-Offs</h3>
          <ul className="list-disc list-inside text-xs text-slate-300 space-y-1">
            {evaluation.known_limitations.map((lim, idx) => (
              <li key={idx}>{lim}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
