# Security

- Services bind to localhost by default
- API key authentication (`X-API-Key`)
- No public registration
- Path traversal protection on vault/upload paths
- Agents restricted to registered tools only
- No arbitrary shell execution exposed to LLM
- Execution timeouts and iteration limits
- Sensitive data excluded from default logs
- Validate external URLs (SSRF protection) when web research is enabled
- Docker: no privileged containers; limited volume mounts
