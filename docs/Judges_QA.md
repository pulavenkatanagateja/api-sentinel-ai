# Technical Judges Q&A

### 1. Why did you build a hybrid AI + deterministic engine instead of calling an LLM directly?
Enterprise reliability tools must remain reliable even when external AI APIs are unreachable, rate-limited, or disabled for air-gapped security. Our deterministic pipeline (multi-signal classifier, Pandas UTC metric correlator, TF-IDF retriever, and evidence-weighted ranker) guarantees complete functionality without an API key, while Gemini optionally enriches sanitized evidence behind strict Pydantic schema validation and citation checks.

### 2. How do you prevent LLM hallucinations or fabricated documentation citations?
Every ingested artifact receives a deterministic `EVD-*` identifier (`EVD-REQ-001`, `EVD-DOC-001`, etc.). In `merge_and_validate_ai_causes()` (`backend/app/services/ranker.py`), every evidence reference returned by Gemini is verified against the actual `evidence_inventory` set. Any fabricated ID is stripped, the cause score is penalized, and if no verified supporting evidence remains, the engine reverts to deterministic ranked causes.

### 3. How do you guarantee sensitive credentials never reach Gemini, SQLite, or the UI?
Stage 2 (`backend/app/security/redactor.py`) executes *before* metadata extraction, database persistence, AI prompt construction, or report export. It masks JWTs, Bearer/Basic tokens, API keys (`sk-`, `pk_`, `AKIA`, `AIza`), `Authorization`/`Cookie` headers, `password`/`client_secret` fields, and database connection URIs.

### 4. How does metric correlation avoid false attribution?
`backend/app/services/correlator.py` normalizes all timestamps to UTC (`pd.to_datetime(..., utc=True)`), normalizes endpoint paths, and filters rows strictly within the configured `+/- time_window_minutes` (default 15 minutes). Unrelated endpoints or out-of-window rows are counted in `ignored_unrelated_count` and never blended into averages or charts.

### 5. What happens when logs and metrics disagree (contradictory evidence)?
`correlator.py` actively checks for contradictions (e.g., an HTTP 504 timeout when correlated metrics show low P95 latency, <2% error rate, and healthy dependencies). `ranker.py` surfaces these in `contradictory_evidence`, applies a `-0.22` penalty per contradiction, and adjusts `diagnosis_status` to `Weakly Supported (Contradicted by Metrics)`.

### 6. Why are confidence scores described as heuristic rather than calibrated probabilities?
Without large-scale labeled production incident corpora for Platt scaling or isotonic calibration, assigning a statistical probability would be misleading. Our scores reflect transparent evidence alignment across logs, metrics, documentation, and contradiction penalties.
