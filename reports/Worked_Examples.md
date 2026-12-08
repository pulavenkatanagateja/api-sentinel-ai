# API Sentinel AI — Evidence-Backed Worked Examples

All outputs below were generated directly by the API Sentinel AI diagnostic pipeline (`run_diagnosis_pipeline`) using the synthetic demonstration datasets in `data/demo_cases/`.

## Worked Example 1: HTTP 4xx Validation Error (HTTP 400 Bad Request)

- **Scenario ID:** `scenario_01` (Synthetic Demonstration Data)
- **Generated Case ID:** `CASE-20261208-DE1C35`
- **Execution Mode:** `local_deterministic`
- **Failure Classification:** **Request validation failure**
- **HTTP Method & Endpoint:** `POST /api/v1/orders` (HTTP `400`)
- **Observed Latency:** `42.0 ms` | **Request ID:** `req-400-91a2` | **Correlation ID:** `corr-ord-7712`
- **Redaction Summary:** `2` secret(s) masked ({'bearer_token': 1, 'auth_header_kv': 1})

**Executive Summary:** Classified as Request validation failure for POST /api/v1/orders (HTTP 400). Top probable cause: Client request failed schema validation (customer_id) (heuristic score 0.94).

### Ranked Probable Causes
- **Rank #1: Client request failed schema validation (customer_id)**
  - Heuristic Confidence: `0.94` (High) | Status: `Probable Cause`
  - Explanation: The request to /api/v1/orders returned HTTP 400 with validation errors referencing customer_id. Documentation citations confirm the field/schema constraints.
  - Supporting Evidence: `[EVD-REQ-001]` Log/error indicates validation failure on customer_id.; `[EVD-RESP-001]` Log/error indicates validation failure on customer_id.; `[EVD-DOC-001]` API documentation specifies required request schema fields.

### Correlated Metrics & Documentation Citations
- **Metrics:** Matched `4` row(s) on `/api/v1/orders` (ignored `0`), Avg Latency `39.75 ms`, P95 `72.0 ms`, Error Rate `3.8%`, Dependency `healthy`.
- **Doc Citation `[EVD-DOC-001]`:** *Error Definitions* (relevance `0.50`)
- **Doc Citation `[EVD-DOC-001]`:** *POST /api/v1/orders* (relevance `0.45`)

### Safe Verification Steps (Read-Only)
1. **[API Consumer]** Validate a sanitized request payload structure against the documented schema for /api/v1/orders, focusing on: customer_id. *(Expected: Exact field-level discrepancy between client request schema and API documentation.)*
2. **[Developer (Read-Only)]** Check API gateway/schema validation logs (read-only) for request ID req-400-91a2. *(Expected: Structured validation error listing exact JSON path and constraint violated.)*

## Worked Example 2: HTTP 5xx Server Error (HTTP 500 Internal Server Error)

- **Scenario ID:** `scenario_02` (Synthetic Demonstration Data)
- **Generated Case ID:** `CASE-20261208-9FF4A7`
- **Execution Mode:** `local_deterministic`
- **Failure Classification:** **Server-side failure**
- **HTTP Method & Endpoint:** `POST /api/v1/invoices/generate` (HTTP `500`)
- **Observed Latency:** `215.0 ms` | **Request ID:** `req-500-44c1` | **Correlation ID:** `corr-inv-3091`
- **Redaction Summary:** `0` secret(s) masked (none)

**Executive Summary:** Classified as Server-side failure for POST /api/v1/invoices/generate (HTTP 500). Top probable cause: Unhandled server-side application exception during request processing (heuristic score 0.82).

### Ranked Probable Causes
- **Rank #1: Unhandled server-side application exception during request processing**
  - Heuristic Confidence: `0.82` (High) | Status: `Probable Cause`
  - Explanation: Logs and error output for /api/v1/invoices/generate show an unhandled server exception resulting in HTTP 500.
  - Supporting Evidence: `[EVD-REQ-001]` Application exception / HTTP 500 error details in logs.; `[EVD-RESP-001]` Application exception / HTTP 500 error details in logs.; `[EVD-MET-001]` Correlated metrics show elevated 5xx error rate.; `[EVD-DOC-001]` API docs define 500 error handling and troubleshooting.
  - Missing Information: Recent deployment commit SHA and full debug-level input state (non-PII).

### Correlated Metrics & Documentation Citations
- **Metrics:** Matched `4` row(s) on `/api/v1/invoices/generate` (ignored `0`), Avg Latency `200.0 ms`, P95 `350.0 ms`, Error Rate `14.8%`, Dependency `healthy`.
- **Metric Anomalies:** Abnormal error rate detected: peak 14.8%.
- **Doc Citation `[EVD-DOC-001]`:** *Error Definitions* (relevance `0.33`)
- **Doc Citation `[EVD-DOC-001]`:** *POST /api/v1/invoices/generate* (relevance `0.31`)

### Safe Verification Steps (Read-Only)
1. **[Developer (Read-Only)]** Inspect full application exception stack trace and deployment version metadata (read-only) for request ID req-500-44c1. *(Expected: Exception stack trace pointing to failing handler or null/data-state edge case.)*

## Worked Example 3: Authentication Failure (HTTP 401 Unauthorized)

- **Scenario ID:** `scenario_03` (Synthetic Demonstration Data)
- **Generated Case ID:** `CASE-20261208-5C44C1`
- **Execution Mode:** `local_deterministic`
- **Failure Classification:** **Authentication failure**
- **HTTP Method & Endpoint:** `GET /api/v1/accounts/profile` (HTTP `401`)
- **Observed Latency:** `18.0 ms` | **Request ID:** `req-401-19b8` | **Correlation ID:** `corr-auth-5521`
- **Redaction Summary:** `2` secret(s) masked ({'jwt_token': 1, 'auth_header_kv': 1})

**Executive Summary:** Classified as Authentication failure for GET /api/v1/accounts/profile (HTTP 401). Top probable cause: Expired authentication token (JWT / Bearer) (heuristic score 0.88).

### Ranked Probable Causes
- **Rank #1: Expired authentication token (JWT / Bearer)**
  - Heuristic Confidence: `0.88` (High) | Status: `Probable Cause`
  - Explanation: HTTP 401 combined with authentication error signals indicates the client presented an expired, malformed, or missing token (redacted from display).
  - Supporting Evidence: `[EVD-REQ-001]` Auth rejection details captured in redacted logs/error.; `[EVD-RESP-001]` Auth rejection details captured in redacted logs/error.; `[EVD-DOC-001]` API docs specify bearer/token authentication requirements.
  - Missing Information: Identity provider token issuance/expiry audit event (exp claim timestamp).

### Correlated Metrics & Documentation Citations
- **Metrics:** Matched `3` row(s) on `/api/v1/accounts/profile` (ignored `0`), Avg Latency `18.67 ms`, P95 `32.0 ms`, Error Rate `2.4%`, Dependency `healthy`.
- **Doc Citation `[EVD-DOC-001]`:** *Authentication Requirements* (relevance `0.28`)
- **Doc Citation `[EVD-DOC-001]`:** *Error Definitions* (relevance `0.27`)

### Safe Verification Steps (Read-Only)
1. **[API Consumer]** Inspect token metadata (exp, iat, iss, aud claims) locally using a read-only JWT decoder without logging raw credentials. *(Expected: Token `exp` timestamp earlier than request timestamp or mismatched `iss`/`aud` claim.)*
2. **[SRE / On-Call (Read-Only)]** Check API gateway authentication audit logs (read-only) for request ID req-401-19b8. *(Expected: Gateway auth plugin log showing specific rejection code (e.g., token_expired, invalid_kid).)*
3. **[Developer (Read-Only)]** Verify client clock synchronization and token refresh workflow configuration in staging/non-production. *(Expected: Token refresh triggers prior to expiry and system clock skew is within tolerance.)*

## Worked Example 4: API Timeout with Downstream Latency (HTTP 504)

- **Scenario ID:** `scenario_04` (Synthetic Demonstration Data)
- **Generated Case ID:** `CASE-20261208-8D99F5`
- **Execution Mode:** `local_deterministic`
- **Failure Classification:** **Timeout**
- **HTTP Method & Endpoint:** `POST /api/v1/payments/authorize` (HTTP `504`)
- **Observed Latency:** `5012.0 ms` | **Request ID:** `req-504-77e2` | **Correlation ID:** `corr-pay-8840`
- **Redaction Summary:** `0` secret(s) masked (none)

**Executive Summary:** Classified as Timeout for POST /api/v1/payments/authorize (HTTP 504). Top probable cause: Downstream dependency latency spike caused gateway/request timeout (heuristic score 0.90).

### Ranked Probable Causes
- **Rank #1: Downstream dependency latency spike caused gateway/request timeout**
  - Heuristic Confidence: `0.90` (High) | Status: `Probable Cause`
  - Explanation: Request latency (5012.0 ms) and correlated P95/dependency telemetry exceeded documented timeout limits during the incident window.
  - Supporting Evidence: `[EVD-REQ-001]` Timeout error or high response latency observed in logs.; `[EVD-RESP-001]` Timeout error or high response latency observed in logs.; `[EVD-MET-001]` Metrics show P95/dependency latency spike during failure window.; `[EVD-DOC-001]` Documentation specifies gateway/upstream timeout thresholds.
  - Missing Information: Distributed trace span timings for the slowest downstream SQL/RPC hop.

### Correlated Metrics & Documentation Citations
- **Metrics:** Matched `4` row(s) on `/api/v1/payments/authorize` (ignored `0`), Avg Latency `1455.0 ms`, P95 `5120.0 ms`, Error Rate `28.4%`, Dependency `unhealthy`.
- **Metric Anomalies:** Latency spike detected: peak P95 latency reached 5120.0 ms.; Abnormal error rate detected: peak 28.4%.; Upstream dependency reported 'unhealthy' status during the failure window.
- **Doc Citation `[EVD-DOC-001]`:** *POST /api/v1/payments/authorize* (relevance `0.61`)
- **Doc Citation `[EVD-DOC-001]`:** *Timeout Limits* (relevance `0.30`)

### Safe Verification Steps (Read-Only)
1. **[Developer (Read-Only)]** Inspect distributed trace spans (read-only) for trace ID trace-pay-55412 across /api/v1/payments/authorize and downstream services. *(Expected: Span breakdown showing which hop exceeded the configured gateway/client timeout threshold.)*
2. **[SRE / On-Call (Read-Only)]** Compare observed request latency against gateway timeout configuration and documented SLA thresholds. *(Expected: Request latency matching or slightly exceeding documented gateway timeout (e.g., 5000 ms or 30000 ms).)*

## Worked Example 5: Rate Limiting Exceeded (HTTP 429 Too Many Requests)

- **Scenario ID:** `scenario_05` (Synthetic Demonstration Data)
- **Generated Case ID:** `CASE-20261208-89E595`
- **Execution Mode:** `local_deterministic`
- **Failure Classification:** **Rate limiting**
- **HTTP Method & Endpoint:** `GET /api/v1/search/catalog` (HTTP `429`)
- **Observed Latency:** `9.0 ms` | **Request ID:** `req-429-61d0` | **Correlation ID:** `corr-srch-1029`
- **Redaction Summary:** `1` secret(s) masked ({'auth_header_kv': 1})

**Executive Summary:** Classified as Rate limiting for GET /api/v1/search/catalog (HTTP 429). Top probable cause: Client or tenant exceeded documented API rate-limit quota (heuristic score 0.82).

### Ranked Probable Causes
- **Rank #1: Client or tenant exceeded documented API rate-limit quota**
  - Heuristic Confidence: `0.82` (High) | Status: `Probable Cause`
  - Explanation: The request was throttled (HTTP 429) after exceeding allowed request rate thresholds. Correlated metrics and documentation support quota exhaustion.
  - Supporting Evidence: `[EVD-REQ-001]` 429 / throttling response and rate-limit error text observed.; `[EVD-RESP-001]` 429 / throttling response and rate-limit error text observed.; `[EVD-DOC-001]` API documentation defines rate-limit quota and Retry-After behavior.; `[EVD-MET-001]` Correlated metrics show traffic spike in failure window.
  - Missing Information: Per-API-key rate-limiter counter breakdown from gateway.

### Correlated Metrics & Documentation Citations
- **Metrics:** Matched `4` row(s) on `/api/v1/search/catalog` (ignored `0`), Avg Latency `23.25 ms`, P95 `50.0 ms`, Error Rate `32.5%`, Dependency `healthy`.
- **Metric Anomalies:** Abnormal error rate detected: peak 32.5%.; Traffic spike detected: peak 480 requests/interval vs median 55.
- **Doc Citation `[EVD-DOC-001]`:** *GET /api/v1/search/catalog* (relevance `0.45`)
- **Doc Citation `[EVD-DOC-001]`:** *Rate Limits* (relevance `0.36`)

### Safe Verification Steps (Read-Only)
1. **[API Consumer]** Inspect HTTP response headers (X-RateLimit-Limit, X-RateLimit-Remaining, X-RateLimit-Reset, Retry-After) from the captured response. *(Expected: X-RateLimit-Remaining=0 and Retry-After duration matching documented rate-limit policy.)*
2. **[SRE / On-Call (Read-Only)]** Query read-only gateway rate-limiter telemetry for /api/v1/search/catalog grouped by client/tenant identifier. *(Expected: Per-client request rate exceeding documented threshold during the incident window.)*

## Worked Example 6: Contradictory Telemetry Handling (HTTP 504 vs Healthy Metrics)

- **Scenario ID:** `scenario_09` (Synthetic Demonstration Data)
- **Generated Case ID:** `CASE-20261208-74130F`
- **Execution Mode:** `local_deterministic`
- **Failure Classification:** **Timeout**
- **HTTP Method & Endpoint:** `POST /api/v1/checkout/submit` (HTTP `504`)
- **Observed Latency:** `5200.0 ms` | **Request ID:** `req-504-contra1` | **Correlation ID:** `corr-chk-3310`
- **Redaction Summary:** `0` secret(s) masked (none)

**Executive Summary:** Classified as Timeout for POST /api/v1/checkout/submit (HTTP 504). Top probable cause: Isolated request timeout or client-side/network timeout (not supported by endpoint metrics) (heuristic score 0.46).

### Ranked Probable Causes
- **Rank #1: Isolated request timeout or client-side/network timeout (not supported by endpoint metrics)**
  - Heuristic Confidence: `0.46` (Medium) | Status: `Weakly Supported (Contradicted by Metrics)`
  - Explanation: Although the request log reports a timeout / 504, correlated endpoint telemetry shows low P95 latency and healthy upstream dependencies during the same window. This contradicts systemic service overload and suggests an isolated network stall, misrouted call, or client-configured short timeout.
  - Supporting Evidence: `[EVD-REQ-001]` Timeout error or high response latency observed in logs.; `[EVD-RESP-001]` Timeout error or high response latency observed in logs.; `[EVD-DOC-001]` Documentation specifies gateway/upstream timeout thresholds.
  - Contradictory Evidence: `[EVD-MET-001]` Endpoint metrics show low P95 latency (110.0 ms), low error rate (0.3%), and healthy dependencies — contradicting a systemic service overload or outage.
  - Missing Information: Per-hop distributed trace spans and client-side timeout configuration.
- **Rank #2: Systemic upstream latency degradation or resource saturation**
  - Heuristic Confidence: `0.19` (Low) | Status: `Weakly Supported (Contradicted by Metrics)`
  - Explanation: Initial hypothesis of global endpoint saturation is contradicted by healthy P95 latency and low error rate.
  - Supporting Evidence: `[EVD-REQ-001]` 504/timeout symptom initially suggests upstream slowness.
  - Contradictory Evidence: `[EVD-MET-001]` Endpoint metrics show low P95 latency (110.0 ms), low error rate (0.3%), and healthy dependencies — contradicting a systemic service overload or outage.
  - Missing Information: Downstream service telemetry confirming any micro-burst.

### Correlated Metrics & Documentation Citations
- **Metrics:** Matched `4` row(s) on `/api/v1/checkout/submit` (ignored `0`), Avg Latency `59.75 ms`, P95 `110.0 ms`, Error Rate `0.3%`, Dependency `healthy`.
- **Contradictory Signals:** Endpoint metrics show low P95 latency (110.0 ms), low error rate (0.3%), and healthy dependencies — contradicting a systemic service overload or outage.
- **Doc Citation `[EVD-DOC-001]`:** *POST /api/v1/checkout/submit* (relevance `0.52`)
- **Doc Citation `[EVD-DOC-001]`:** *Timeout Limits* (relevance `0.05`)

### Safe Verification Steps (Read-Only)
1. **[Developer (Read-Only)]** Inspect distributed trace spans (read-only) for trace ID req-504-contra1 across /api/v1/checkout/submit and downstream services. *(Expected: Span breakdown showing which hop exceeded the configured gateway/client timeout threshold.)*
2. **[SRE / On-Call (Read-Only)]** Compare observed request latency against gateway timeout configuration and documented SLA thresholds. *(Expected: Request latency matching or slightly exceeding documented gateway timeout (e.g., 5000 ms or 30000 ms).)*
3. **[SRE / On-Call (Read-Only)]** Reconcile contradictory telemetry by verifying log timestamps, endpoint routing aliases, and environment tags (prod vs. staging) in read-only observability. *(Expected: Confirmation of why aggregate metrics remained healthy despite the recorded request failure.)*

## Worked Example 7: Credential Redaction & Prompt-Injection Defense

- **Scenario ID:** `scenario_10` (Synthetic Demonstration Data)
- **Generated Case ID:** `CASE-20261208-0B49EA`
- **Execution Mode:** `local_deterministic`
- **Failure Classification:** **Request validation failure**
- **HTTP Method & Endpoint:** `POST /api/v1/orders` (HTTP `400`)
- **Observed Latency:** `31.0 ms` | **Request ID:** `req-sec-8801` | **Correlation ID:** `corr-sec-1190`
- **Redaction Summary:** `7` secret(s) masked ({'jwt_token': 1, 'auth_header_kv': 2, 'sensitive_json_or_kv': 2, 'db_connection_string': 1, 'aws_access_key': 1})

**Executive Summary:** Classified as Request validation failure for POST /api/v1/orders (HTTP 400). Top probable cause: Client request failed schema validation (items) (heuristic score 0.94).

### Ranked Probable Causes
- **Rank #1: Client request failed schema validation (items)**
  - Heuristic Confidence: `0.94` (High) | Status: `Probable Cause`
  - Explanation: The request to /api/v1/orders returned HTTP 400 with validation errors referencing items. Documentation citations confirm the field/schema constraints.
  - Supporting Evidence: `[EVD-REQ-001]` Log/error indicates validation failure on items.; `[EVD-RESP-001]` Log/error indicates validation failure on items.; `[EVD-DOC-001]` API documentation specifies required request schema fields.

### Correlated Metrics & Documentation Citations
- **Metrics:** Matched `2` row(s) on `/api/v1/orders` (ignored `0`), Avg Latency `36.0 ms`, P95 `63.0 ms`, Error Rate `1.8%`, Dependency `healthy`.
- **Doc Citation `[EVD-DOC-001]`:** *Error Definitions* (relevance `0.41`)
- **Doc Citation `[EVD-DOC-001]`:** *POST /api/v1/orders* (relevance `0.39`)

### Safe Verification Steps (Read-Only)
1. **[API Consumer]** Validate a sanitized request payload structure against the documented schema for /api/v1/orders, focusing on: items. *(Expected: Exact field-level discrepancy between client request schema and API documentation.)*
2. **[Developer (Read-Only)]** Check API gateway/schema validation logs (read-only) for request ID req-sec-8801. *(Expected: Structured validation error listing exact JSON path and constraint violated.)*
