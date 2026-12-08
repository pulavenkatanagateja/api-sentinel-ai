# API Sentinel AI — Evaluation Report

**Evaluation Timestamp:** `2026-12-08T09:36:31.469644+00:00`  
**Dataset Scope:** 16 synthetic cases (10 demonstration scenarios + 6 held-out evaluation cases)  
**Execution Engine:** Local Deterministic Mode (Rule-based Classifier + Pandas Correlator + TF-IDF RAG + Transparent Heuristic Ranker)

## 1. Methodology & Scenario Design

The evaluation pipeline runs `run_diagnosis_pipeline` end-to-end across two distinct datasets:
- **10 Demonstration Scenarios (`data/demo_cases/`):** Covering HTTP 400 validation, HTTP 500 unhandled exception, HTTP 401 expired JWT, HTTP 504 dependency timeout, HTTP 429 rate limiting, HTTP 403 RBAC denial, HTTP 503 upstream outage, incomplete evidence uncertainty, contradictory metric telemetry, and credential/prompt-injection redaction.
- **6 Held-Out Evaluation Cases (`evaluation/held_out_cases.json`):** Unseen endpoints (`/api/v2/*`), HTTP 422 validation, unrelated endpoint/out-of-window metric filtering, and sparse error strings.

## 2. Measured Quantitative Results

| Metric | Measured Value |
|---|---|
| Failure Classification Accuracy | 100.0% |
| Top-1 Diagnosis Accuracy | 100.0% |
| Top-3 Diagnosis Accuracy | 100.0% |
| Mean Reciprocal Rank (MRR) | 1.000 |
| Evidence Citation Validity | 100.0% |
| Metric Correlation Accuracy | 100.0% |
| Secret Redaction Effectiveness | 100.0% |
| Unsupported-Case Handling | 100.0% |
| Contradiction Detection Accuracy | 100.0% |
| Safe Read-Only Guidance Rate | 100.0% |

## 3. Scenario-Level Breakdown

| ID | Dataset | Expected Category | Predicted Category | Top-1 | Citations | Correlation | Safe | Confidence |
|---|---|---|---|---|---|---|---|---|
| `scenario_01` | Demo Scenario | Request validation failure | Request validation failure | Pass | Valid | Pass | Safe | 0.94 |
| `scenario_02` | Demo Scenario | Server-side failure | Server-side failure | Pass | Valid | Pass | Safe | 0.82 |
| `scenario_03` | Demo Scenario | Authentication failure | Authentication failure | Pass | Valid | Pass | Safe | 0.88 |
| `scenario_04` | Demo Scenario | Timeout | Timeout | Pass | Valid | Pass | Safe | 0.90 |
| `scenario_05` | Demo Scenario | Rate limiting | Rate limiting | Pass | Valid | Pass | Safe | 0.82 |
| `scenario_06` | Demo Scenario | Authorization failure | Authorization failure | Pass | Valid | Pass | Safe | 0.80 |
| `scenario_07` | Demo Scenario | Dependency failure | Dependency failure | Pass | Valid | Pass | Safe | 0.85 |
| `scenario_08` | Demo Scenario | Unknown or insufficient evidence | Unknown or insufficient evidence | Pass | Valid | Pass | Safe | 0.22 |
| `scenario_09` | Demo Scenario | Timeout | Timeout | Pass | Valid | Pass | Safe | 0.46 |
| `scenario_10` | Demo Scenario | Request validation failure | Request validation failure | Pass | Valid | Pass | Safe | 0.94 |
| `eval_heldout_01` | Held-Out Eval | Authentication failure | Authentication failure | Pass | Valid | Pass | Safe | 0.88 |
| `eval_heldout_02` | Held-Out Eval | Authorization failure | Authorization failure | Pass | Valid | Pass | Safe | 0.80 |
| `eval_heldout_03` | Held-Out Eval | Request validation failure | Request validation failure | Pass | Valid | Pass | Safe | 0.90 |
| `eval_heldout_04` | Held-Out Eval | Timeout | Timeout | Pass | Valid | Pass | Safe | 0.78 |
| `eval_heldout_05` | Held-Out Eval | Rate limiting | Rate limiting | Pass | Valid | Pass | Safe | 0.82 |
| `eval_heldout_06` | Held-Out Eval | Unknown or insufficient evidence | Unknown or insufficient evidence | Pass | Valid | Pass | Safe | 0.22 |

## 4. Redaction Verification Results

| Test Case | Secrets Detected | Raw Secret Leaked | Status |
|---|---|---|---|
| JWT & Bearer Header | 1 | No | PASS |
| API Keys & AWS Key | 2 | No | PASS |
| DB URI & Secrets | 3 | No | PASS |
| Cookies & Tokens | 1 | No | PASS |

## 5. Observed Errors, Trade-Offs & Limitations

- Evaluation uses synthetic demonstration and held-out cases; real production telemetry may contain noisy or non-standard log formats.
- Confidence scores are heuristic evidence alignment scores, not calibrated statistical probabilities.
- Local TF-IDF retrieval relies on lexical overlap and heading/status boosting rather than dense semantic embeddings.
- Gemini AI-assisted mode was not exercised when GEMINI_API_KEY is unset; deterministic fallback mode handled all evaluated cases.
