# API Sentinel AI — Architecture & Pipeline Design

## 1. End-to-End 9-Stage Hybrid Diagnosis Pipeline

```mermaid
flowchart TD
    A["Stage 1: Input Validation & Normalization (FR-01)"] --> B["Stage 2: Secret Detection & Redaction (Security)"]
    B --> C["Request & Payload Metadata Analysis (FR-03)"]
    C --> D["Stage 4: Pandas Endpoint & UTC Window Correlation (FR-04)"]
    C --> E["Stage 5: TF-IDF API Documentation RAG (FR-05)"]
    D --> F["Stage 3: Multi-Signal Failure Classifier (FR-02)"]
    E --> F
    F --> G{"GEMINI_API_KEY configured & enabled?"}
    G -- Yes --> H["Stage 6: Gemini Structured JSON Interpretation (Sanitized Only)"]
    G -- No --> I["Deterministic Rule & Evidence Ranker"]
    H --> J["Stage 7: Evidence ID Validation & Contradiction Penalty (FR-06)"]
    I --> J
    J --> K["Stage 8: Safe Read-Only Verification Guidance (FR-07)"]
    K --> L["Stage 9: SQLite Persistence, Feedback & PDF/JSON Reports (FR-08)"]
```

## 2. Security & Privacy Boundary

```mermaid
flowchart LR
    U["Untrusted User Uploads / Logs / Docs"] --> R["Pre-Persistence Redactor"]
    R -->|Masks JWT, Bearer, API Keys, DB URIs, Passwords, Cookies| S["Sanitized Evidence Inventory (EVD-*)"]
    R -->|Detects Prompt-Injection Patterns| W["Untrusted-Data Warning Flags"]
    S --> DB[("SQLite Database")]
    S --> AI["Gemini API (Optional, Sanitized Only)"]
    S --> UI["React Dashboard & PDF/JSON Exports"]
```

## 3. Component Responsibilities

| Layer | Module | Responsibility |
|---|---|---|
| Ingestion & Parsing | `backend/app/services/ingestion.py` | Safe `.json`, `.csv`, `.txt`, `.log`, `.md`, `.pdf`, `.docx` parsing, size limits, metadata extraction, `EVD-*` ID assignment |
| Security & Redaction | `backend/app/security/redactor.py` | Regex + header redaction before DB persistence, AI calls, or UI rendering; prompt-injection flagging |
| Request Analyzer | `backend/app/services/request_analyzer.py` | HTTP method, endpoint, status, latency, correlation/trace/request IDs, missing headers, payload structure metadata |
| Metric Correlator | `backend/app/services/correlator.py` | Pandas UTC normalization, strict endpoint + time-window filtering, spike/dependency/contradiction detection |
| Documentation RAG | `backend/app/services/retriever.py` | Section/page chunking + `TfidfVectorizer` cosine retrieval with endpoint/status boosting |
| Classifier & Ranker | `backend/app/services/classifier.py`, `ranker.py` | Multi-signal 8-category classification, transparent heuristic scoring, contradiction penalties, AI citation validator |
| AI & Fallback | `backend/app/services/ai_engine.py` | `google-genai` structured JSON calls with automatic fallback to Local Diagnostic Mode |
| Guidance & Reports | `backend/app/services/guidance.py`, `report_generator.py` | Read-only verification step generator with destructive-command filter; ReportLab PDF + JSON export |
| Persistence | `backend/app/models/case.py`, `database.py` | SQLAlchemy + SQLite storage for redacted cases and human reviewer feedback |
| Frontend | `frontend/src/` | React, TypeScript, Tailwind CSS, Recharts, Lucide React enterprise SaaS dashboard |
