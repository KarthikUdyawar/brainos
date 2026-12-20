---
title: Sample Project Notes
tags: [projects, example]
---

# Sample Project Notes

Project: **Mark2Audio** (example)

## Stack

- Backend: FastAPI
- Background worker for long-running jobs
- PostgreSQL for state
- Redis for queues

## Decisions

1. Use async SQLAlchemy 2.x for all database access
2. Prefer SSE over WebSockets for LLM streaming (simpler reverse-proxy story)
3. Keep agents tool-restricted — no arbitrary shell

## Open Questions

- How to handle very large PDFs efficiently?
- Should memory consolidation run nightly or on-demand?

See [[Architecture Overview]] for the system design.
