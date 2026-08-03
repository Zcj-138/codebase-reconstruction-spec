# API Contracts

## API Inventory

| API ID | Method | Path | Authentication | Handler | Caller | OpenAPI operation | Evidence |
|---|---|---|---|---|---|---|---|

### API-001 — `<METHOD /path>`

- Headers: `<name/type/required>`
- Path parameters: `<schema>`
- Query parameters: `<schema/default/pagination>`
- Request body: `<schema/validation/example source>`
- Responses: `<status/schema/headers>`
- Error format: `<status/code/message/details>`
- Idempotency/rate limit: `<verified behavior or [UNKNOWN]>`
- Handler/call chain: `<symbols>`
- Tests: `<paths>`

## OpenAPI Coverage

<Which operations are in `openapi.yaml`; explain exclusions.>

## Evidence

Evidence:
- `<route registration>`
- Symbol: `<handler>`
- Lines: `<range>`
- Confidence: `<High/Medium/Low>`
