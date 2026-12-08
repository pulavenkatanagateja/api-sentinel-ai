# API Sentinel AI — 3-Minute Hackathon Presentation Script

## Slide / Minute 0:00–0:35 — Problem & Vision
- "Monitoring alerts tell developers *something returned 500 or 504*, but engineers spend hours stitching together request logs, CSV metrics, and API docs while risking credential leaks into AI prompts."
- "We built **API Sentinel AI** — an end-to-end diagnostic workbench that ingests logs, metrics, errors, and documentation, scrubs secrets *before* storage or AI calls, correlates evidence strictly by endpoint and time window, and outputs ranked, evidence-cited diagnoses with safe read-only verification steps."

## Minute 0:35–1:30 — Live Walkthrough: Timeout & Correlation (Scenario 4)
- Open **New Diagnosis** -> point out the **Local Diagnostic Mode** badge (works seamlessly even with zero API key, or upgrades with Gemini API).
- Select **Scenario 4: HTTP 504 Timeout (Downstream Dependency Latency Spike)** and click **Analyze Failure**.
- Show the 7 pipeline stages completing and opening **Diagnosis Results**:
  - Classified as **Timeout** (`HTTP 504`, `5012 ms`, `/api/v1/payments/authorize`).
  - Point out the **Recharts Metric Correlation Timeline** showing P95 latency spiking to `5120 ms` and `payment-gateway-core` marked `degraded`.
  - Click `EVD-REQ-001` and `EVD-DOC-001` badges to prove every citation opens the exact redacted evidence record and retrieved API documentation section (`Timeout Limits: 5000 ms`).
  - Show **Safe Verification Steps** labeled **Read-Only Only** with access levels and escalation guidance.

## Minute 1:30–2:20 — Trustworthiness: Contradictions, Uncertainty & Redaction
- Briefly highlight **Scenario 9 (Contradictory Evidence)** and **Scenario 10 (Secret Redaction)**:
  - In Scenario 10, paste/run logs containing synthetic JWTs, AWS keys, DB URIs, and a prompt-injection string.
  - Show the **`7 secret(s) redacted`** badge and open the Evidence Modal to confirm all secrets are replaced with `[REDACTED:*]` and the injection attempt is flagged as untrusted data.
  - Point out **Reviewer Feedback** (`Confirm Diagnosis` persisted in SQLite) and click **Export PDF / Export JSON** to show audit-ready reports.

## Minute 2:20–3:00 — Reproducible Evaluation & Closing
- Click **Evaluation Dashboard** in the sidebar.
- Present real measured metrics from the 16-case suite (10 demo scenarios + 6 held-out cases): **100.0% Classification Accuracy, 100.0% Top-1 Accuracy, 1.000 MRR, 100.0% Redaction Effectiveness**, and explicit documentation of heuristic scoring and limitations.
- "Thank you — API Sentinel AI brings reliable, audit-ready, privacy-first failure triage to API engineering teams."
