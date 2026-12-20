# API Reference

Base: `/api/v1`

Auth: `X-API-Key` header (optional in development)

## Health

- `GET /health`
- `GET /health/ready`
- `GET /health/dependencies`

## Vault

- `GET /vault/status`
- `POST /vault/index`
- `GET /vault/files`

## Documents

- `GET /documents`
- `GET /documents/stats`
- `GET /documents/{id}`
- `POST /documents/upload`
- `DELETE /documents/{id}`

## Search

- `POST /search` — body: `{ query, top_k, mode }`
- `GET /search/suggestions`

## Conversations

- `POST /conversations`
- `GET /conversations`
- `GET /conversations/{id}`
- `DELETE /conversations/{id}`
- `POST /conversations/{id}/messages` — supports SSE streaming
- `GET /conversations/{id}/messages`

## Memory

- `GET /memories`
- `POST /memories`
- `PATCH /memories/{id}`
- `DELETE /memories/{id}`
- `GET /memories/candidates`
- `POST /memories/candidates/{id}/approve`
- `POST /memories/candidates/{id}/reject`

## Agents

- `GET /agents`
- `POST /agents/{id}/execute`
- `GET /agents/tasks`
- `GET /agents/tasks/{id}`
- `POST /agents/tasks/{id}/cancel`

## Graph

- `GET /graph`
- `POST /graph/rebuild`
