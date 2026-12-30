# API reference

Interactive OpenAPI UI: `/docs`; machine-readable schema: `/openapi.json`.

| Method | Path | Purpose |
|---|---|---|
| GET | /health | Service/provider status |
| POST | /api/register | Register and issue session |
| POST | /api/login | Authenticate and issue session |
| POST | /api/logout | Revoke session |
| GET | /api/documents | List current user's documents |
| POST | /api/documents | Multipart file upload |
| POST | /api/samples | Add three sample documents |
| DELETE | /api/documents/{name} | Delete own document |
| POST | /api/chat | Answer with citations |
| POST | /api/chat/stream | Server-sent events |
| GET | /api/history/{conversation} | Last 12 messages |
| POST | /api/summarize | Selected document summary |
| POST | /api/practice | Source-backed practice prompts |
| GET | /api/analytics | Usage, token and cost metrics |

## Example

```bash
curl -X POST http://localhost:8000/api/register -H "Content-Type: application/json" -d '{"username":"demo123","password":"change-this-password"}'
```

Use the returned token in all protected routes. Replace TOKEN with the actual token, not your password:

```bash
curl -X POST http://localhost:8000/api/samples -H "Authorization: Bearer TOKEN"
curl -X POST http://localhost:8000/api/chat -H "Authorization: Bearer TOKEN" -H "Content-Type: application/json" -d '{"question":"What does ACID stand for?","conversation":"study-1","documents":["Database_Systems.txt"]}'
curl -N -X POST http://localhost:8000/api/chat/stream -H "Authorization: Bearer TOKEN" -H "Content-Type: application/json" -d '{"question":"What is a deadlock?","conversation":"study-2"}'
curl http://localhost:8000/api/analytics -H "Authorization: Bearer TOKEN"
```

Response includes answer, sources (document, page, exact quote and ID), status, provider/mode, input/output tokens, token metric (estimated/provider), cost, latency, cache flag and optional fallback note. SSE emits status, delta and done events. Errors: 400 invalid input/upload, 401 invalid session, 404 missing document, 422 validation, 429 limit exceeded.
