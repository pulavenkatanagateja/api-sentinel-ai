# API Sentinel AI — Intelligent API Failure Diagnosis Assistant

**Hackathon:** HCLTech Future Ready AI Engineer Hackathon (Use Case 4)  
**Industry:** API Reliability and Developer Support  

API Sentinel AI is an end-to-end diagnostic workbench that investigates API failures across request logs, response logs, error traces, endpoint time-series metrics, and API documentation. It classifies failures across 8 reliability categories, correlates telemetry strictly by endpoint and UTC time window, retrieves grounded API documentation via local TF-IDF RAG, detects contradictions and missing evidence, enforces pre-persistence credential redaction, recommends safe read-only verification steps, and generates audit-ready PDF and JSON reports.

---

## 1. Key Capabilities (FR-01 – FR-08)

- **FR-01 Evidence Ingestion:** Upload `.json`, `.csv`, `.txt`, `.log`, `.md`, `.pdf`, or `.docx` files, paste raw logs/metrics/docs, or load 10 synthetic demonstration scenarios with preserved metadata (`evidence_id`, `filename`, `timestamp`, `endpoint`, `source_type`).
- **FR-02 Multi-Signal Failure Classification:** Classifies failures into `Authentication failure`, `Authorization failure`, `Request validation failure`, `Rate limiting`, `Timeout`, `Dependency failure`, `Server-side failure`, or `Unknown or insufficient evidence` using status codes, error traces, request anomalies, metrics, and docs together.
- **FR-03 Request Analysis:** Extracts HTTP method, endpoint, status code, latency, sanitized headers, payload schema metadata, `request_id`, `correlation_id`, and `trace_id`, flagging missing headers and invalid payload fields without revealing secrets.
- **FR-04 Metric Correlation:** Normalizes timestamps to UTC via Pandas and correlates latency (avg, P95, P99), traffic, error rate, dependency health, CPU, and memory strictly within matching endpoint + configurable time window, ignoring unrelated rows.
- **FR-05 Documentation Retrieval (TF-IDF RAG):** Chunks API documentation by heading/page, indexes with `scikit-learn` `TfidfVectorizer`, retrieves top relevant sections with citations, and defends against embedded prompt injections.
- **FR-06 Ranked Diagnosis:** Produces up to 3 evidence-backed probable causes with transparent heuristic confidence scores, supporting evidence, contradictory evidence, missing information, and explicit uncertainty when evidence is insufficient.
- **FR-07 Safe Verification Guidance:** Generates read-only, non-destructive verification steps with required access level and escalation paths, filtered against mutating/destructive commands.
- **FR-08 Audit Reports & Feedback:** Persists redacted cases and reviewer decisions (`confirmed`, `rejected`, `needs_investigation`) in SQLite and exports full audit reports in **PDF** and **JSON**.

---

## 2. Technology Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide React, Vitest
- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy, SQLite, Pandas, scikit-learn, ReportLab, pypdf, python-docx
- **AI Integration:** `google-genai` SDK (configurable `GEMINI_MODEL`, default `gemini-2.5-flash`) with automatic **Local Diagnostic Mode** deterministic fallback when no API key is configured

---

## 3. Project Structure

```text
api-sentinel-ai/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, CORS, safe exception handler
│   │   ├── config.py            # Pydantic env settings
│   │   ├── models/              # SQLAlchemy ORM & SQLite engine
│   │   ├── schemas/             # Pydantic v2 contracts
│   │   ├── security/            # Secret redaction & prompt-injection defense
│   │   ├── services/            # Ingestion, analyzer, classifier, correlator, RAG, ranker, AI, guidance, reports
│   │   └── routes/              # REST API endpoints (/api/*)
│   └── tests/                   # Pytest unit & integration tests
├── frontend/                    # React + Vite + TypeScript + Tailwind CSS dashboard
├── data/
│   ├── api_docs/                # Reference synthetic API documentation
│   └── demo_cases/              # 10 synthetic demonstration scenarios (scenario_01..10.json)
├── evaluation/
│   ├── held_out_cases.json      # 6 unseen held-out evaluation cases
│   ├── run_evaluation.py        # Reproducible evaluation runner
│   ├── generate_reports.py      # Generates Evaluation & Worked Examples deliverables
│   └── latest_results.json      # Measured metrics consumed by Evaluation Dashboard
├── reports/
│   ├── Evaluation_Report.md
│   ├── Evaluation_Report.pdf
│   └── Worked_Examples.md
├── docs/
│   ├── Architecture.md
│   ├── Requirements_Traceability.md
│   ├── Demo_Script.md
│   └── Judges_QA.md
├── .env.example
├── .gitignore
├── requirements.txt
└── docker-compose.yml
```

---

## 4. Setup & Running Locally

### Prerequisites
- Python 3.12+
- Node.js 20+ (LTS)

### 1) Configure Environment
```bash
cp .env.example .env
# Optional: set GEMINI_API_KEY in .env for AI-Assisted Mode.
# Leave empty to run in Local Diagnostic Mode.
```

### 2) Install Backend & Frontend Dependencies
```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

cd frontend
npm install
cd ..
```

### 3) Run Evaluation & Tests
```bash
python -m pytest backend/tests -v
python -m evaluation.run_evaluation
python -m evaluation.generate_reports

cd frontend
npm test
npm run build
cd ..
```

### 4) Start Backend & Frontend
```bash
# Terminal 1 (Backend on port 8000, Swagger at http://127.0.0.1:8000/docs)
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

# Terminal 2 (Frontend on port 5173)
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Open **http://127.0.0.1:5173** in your browser.

---

## 5. API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Service health & active mode (`ai_assisted` / `local_deterministic`) |
| `POST` | `/api/evidence/upload` | Safe file parsing & immediate redaction |
| `POST` | `/api/diagnose` | Run 9-stage pipeline and persist redacted case |
| `GET` | `/api/cases` | List/search/filter persisted cases |
| `GET` | `/api/cases/{id}` | Retrieve full diagnosis case & feedback |
| `POST` | `/api/cases/{id}/feedback` | Submit reviewer confirmation/rejection/annotations |
| `GET` | `/api/cases/{id}/report/pdf` | Download audit-friendly PDF report |
| `GET` | `/api/cases/{id}/report/json` | Download full structured JSON report |
| `GET` | `/api/scenarios` | List all 10 synthetic demonstration scenarios |
| `GET` | `/api/scenarios/{id}` | Retrieve a single demonstration scenario |
| `GET` | `/api/evaluation` | Retrieve measured evaluation results |
| `GET` | `/api/stats` | Live SQLite case statistics for Overview dashboard |

---

## 6. Evaluation Results (Measured)

Executed across **16 synthetic cases** (10 demonstration scenarios + 6 held-out cases) in Local Diagnostic Mode (`evaluation/latest_results.json`):

- **Failure Classification Accuracy:** `100.0%`
- **Top-1 Diagnosis Accuracy:** `100.0%`
- **Top-3 Diagnosis Accuracy:** `100.0%`
- **Mean Reciprocal Rank (MRR):** `1.000`
- **Evidence Citation Validity:** `100.0%`
- **Metric Correlation Accuracy:** `100.0%`
- **Secret Redaction Effectiveness:** `100.0%` (0 raw secrets leaked)
- **Unsupported-Case & Contradiction Handling:** `100.0%`
- **Safe Read-Only Guidance Rate:** `100.0%`

---

## 7. Security, Trade-Offs & Limitations

- **Redaction Controls:** JWTs, Bearer/Basic headers, API keys, passwords, client secrets, cookies, and DB connection URIs are masked prior to persistence, AI prompts, UI rendering, and exports.
- **Design Trade-Offs:** Local TF-IDF RAG avoids heavyweight vector database setup and external embedding dependencies while staying deterministic and auditable, at the cost of lexical rather than dense semantic matching.
- **Known Limitations:** Evaluation scenarios are synthetic; real production logs may require custom parsers. Confidence scores are transparent heuristic scores, not calibrated statistical probabilities.
