---
title: Welcome to BrainOS
tags: [brainos, getting-started]
---

# Welcome to BrainOS

This is a **sample Obsidian vault** bundled with BrainOS.

## What is BrainOS?

BrainOS is a local-first personal AI knowledge management system. It treats your Obsidian vault as the **source of truth** and uses locally hosted LLMs (via Ollama) for intelligence.

## Core Capabilities

- Semantic and keyword search across notes
- Retrieval-Augmented Generation (RAG) with source citations
- Persistent personal memory
- Knowledge graph from wiki-links
- Controlled AI agents

## Getting Started

1. Point `HOST_VAULT_DIR` in `.env` to your real vault (or keep this sample).
2. Run `make start` then `make pull-models`.
3. Open http://localhost:3000 and click **Index Vault**.
4. Ask questions in AI Chat — answers will cite sources like `[[Welcome]]`.

See also: [[Architecture Overview]] and [[Sample Project Notes]]

