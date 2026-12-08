import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { vi } from 'vitest'
import App from './App'

const mockHealth = {
  status: 'ok',
  app_name: 'API Sentinel AI',
  version: '1.0.0',
  ai_configured: false,
  active_mode: 'local_deterministic',
  gemini_model: 'gemini-2.5-flash',
  metric_time_window_minutes: 15,
  max_upload_size_mb: 5,
}

const mockStats = {
  total_cases: 2,
  reviewed_cases: 1,
  uncertain_cases: 0,
  average_confidence: 0.82,
  category_distribution: [{ category: 'Timeout', count: 2 }],
  failure_trends: [{ date: '2026-12-08', total: 2, uncertain: 0 }],
  recent_diagnoses: [],
}

const mockScenarios = [
  {
    id: 'scenario_01',
    name: 'Scenario 1: HTTP 400 Bad Request',
    is_synthetic: true,
    label: 'SYNTHETIC DEMONSTRATION DATA',
    description: 'Missing field',
    request_log: '{"method":"POST"}',
    response_log: '{"status_code":400}',
    error_message: 'Missing customer_id',
    metrics_data: '',
    api_docs: '# Docs',
    expected_failure_category: 'Request validation failure',
    expected_probable_cause: 'Missing customer_id',
    expected_supporting_evidence: [],
    expected_contradictory_evidence: [],
    missing_information: [],
    safe_verification_steps: [],
  },
]

describe('API Sentinel AI Dashboard', () => {
  beforeEach(() => {
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string) => {
        if (url.includes('/api/health')) {
          return Promise.resolve(new Response(JSON.stringify(mockHealth), { status: 200 }))
        }
        if (url.includes('/api/stats')) {
          return Promise.resolve(new Response(JSON.stringify(mockStats), { status: 200 }))
        }
        if (url.includes('/api/scenarios')) {
          return Promise.resolve(new Response(JSON.stringify(mockScenarios), { status: 200 }))
        }
        if (url.includes('/api/evaluation')) {
          return Promise.resolve(
            new Response(
              JSON.stringify({ available: true, total_cases_evaluated: 16, classification_accuracy: 1.0 }),
              { status: 200 }
            )
          )
        }
        return Promise.resolve(new Response(JSON.stringify([]), { status: 200 }))
      })
    )
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('renders sidebar navigation, Local Diagnostic Mode, and switches views cleanly', async () => {
    render(<App />)
    expect(screen.getByText('API Sentinel AI')).toBeInTheDocument()

    await waitFor(() => {
      expect(screen.getByText('Local Diagnostic Mode')).toBeInTheDocument()
      expect(screen.getByText('Total Analyzed Cases')).toBeInTheDocument()
    })

    fireEvent.click(screen.getAllByText('New Diagnosis')[0])
    expect(screen.getByText('New Failure Diagnosis')).toBeInTheDocument()
    expect(screen.getByText('SYNTHETIC DEMONSTRATION DATA')).toBeInTheDocument()

    fireEvent.click(screen.getByText('Evaluation Dashboard'))
    expect(screen.getByText('Classification Accuracy')).toBeInTheDocument()
  })
})
