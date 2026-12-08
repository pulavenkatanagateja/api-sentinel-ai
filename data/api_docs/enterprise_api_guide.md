# Enterprise Commerce & Platform API Reference (Synthetic)

## Authentication Requirements
All protected endpoints require an `Authorization: Bearer <JWT>` header issued by `auth.synthetic.local`. Access tokens expire after 900 seconds (15 minutes). Expired or invalid JWT signatures return `HTTP 401 Unauthorized` with `error_code: AUTH_TOKEN_EXPIRED` or `AUTH_INVALID_SIGNATURE`.

## Authorization & RBAC Scopes
Administrative endpoints under `/api/v1/admin/*` require the `admin:users:write` OAuth scope and `ADMIN` role claim. Authenticated callers lacking required scopes receive `HTTP 403 Forbidden` with `error_code: INSUFFICIENT_SCOPE`.

## POST /api/v1/orders
Creates a new customer order.
- **Required Headers**: `Content-Type: application/json`, `X-Request-ID`, `Authorization: Bearer <token>`
- **Request Schema**:
  - `customer_id` (string, required): Unique UUID of the customer.
  - `items` (array, required): Non-empty list of `{sku, quantity}`.
  - `currency` (string, required): ISO-4217 code (`USD`, `EUR`, `INR`).
- **Error Definitions**:
  - `400 Bad Request`: Missing or malformed required payload field (`VALIDATION_ERROR`).

## POST /api/v1/payments/authorize
Authorizes a payment transaction via the downstream `payment-gateway-core` dependency.
- **Timeout Limits**: Gateway enforces a hard `5000 ms` upstream read timeout. Responses exceeding 5000 ms return `HTTP 504 Gateway Timeout`.
- **Troubleshooting**: Compare request latency and `dependency_latency_ms` in endpoint telemetry against the 5000 ms SLA.

## GET /api/v1/search/catalog
Searches product catalog entries.
- **Rate Limits**: Standard tier allows `60 requests per minute` per API key / client IP with burst cap of 15. Exceeding the limit returns `HTTP 429 Too Many Requests` with `Retry-After` and `X-RateLimit-Remaining: 0`.

## POST /api/v1/shipping/quote
Computes carrier shipping quotes using downstream `carrier-rates-svc`.
- **Error Definitions**:
  - `503 Service Unavailable`: Returned when `carrier-rates-svc` health check fails or circuit breaker trips OPEN (`UPSTREAM_UNAVAILABLE`).

## POST /api/v1/invoices/generate
Generates billing invoice PDFs.
- **Error Definitions**:
  - `500 Internal Server Error`: Unexpected unhandled server exception (`INTERNAL_SERVER_ERROR`). Check application exception logs and recent deployments.
