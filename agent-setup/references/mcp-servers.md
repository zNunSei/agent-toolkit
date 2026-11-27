# Antigravity MCP Server Recommendations (`mcp_config.json`)

Model Context Protocol (MCP) servers connect Antigravity to external databases, tools, APIs, and cloud platforms.

## Configuration Locations
- **Project Scope**: `.agents/mcp_config.json` (shared with the repository team)
- **Global Scope**: `~/.gemini/config/mcp_config.json` (available across all workspaces on your machine)
- **Plugin Scope**: `plugins/<plugin_name>/mcp_config.json`

## Configuration Schema

Antigravity supports both **Stdio** (local CLI / npx / python) and **Streamable HTTP** (remote endpoints).

```json
{
  "mcpServers": {
    "server-name": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-name"],
      "env": {
        "API_KEY": "your_key_here"
      }
    },
    "remote-server": {
      "url": "https://mcp.company.internal/sse",
      "headers": {
        "Authorization": "Bearer TOKEN"
      }
    }
  }
}
```

---

## Recommended MCP Servers by Tech Stack

| Codebase Signal | Recommended MCP Server | Config Example |
| :--- | :--- | :--- |
| **PostgreSQL / Supabase / Prisma** | `postgres` MCP | `{"command": "npx", "args": ["-y", "@modelcontextprotocol/server-postgres", "postgresql://user:pass@localhost:5432/db"]}` |
| **SQLite / local database** | `sqlite` MCP | `{"command": "uvx", "args": ["mcp-server-sqlite", "--db-path", "./data.db"]}` |
| **Frontend UI / E2E / Next.js / React** | `playwright` MCP | `{"command": "npx", "args": ["-y", "@modelcontextprotocol/server-playwright"]}` |
| **GitHub repository / CI** | `github` MCP | `{"command": "npx", "args": ["-y", "@modelcontextprotocol/server-github"], "env": {"GITHUB_PERSONAL_ACCESS_TOKEN": "..."}}` |
| **GitLab repository** | `gitlab` MCP | `{"command": "npx", "args": ["-y", "@modelcontextprotocol/server-gitlab"]}` |
| **Sentry error tracking** | `sentry` MCP | `{"command": "uvx", "args": ["mcp-server-sentry", "--auth-token", "..."]}` |
| **Docker / Microservices** | `docker` MCP | `{"command": "uvx", "args": ["mcp-server-docker"]}` |
| **Cloudflare Workers / D1 / KV** | Cloudflare Marketplace Plugin / MCP | Available via `search_marketplace` |
| **Linear / Issue Tracker** | `linear` MCP | `{"command": "npx", "args": ["-y", "@linear/mcp-server"]}` |
| **OpenAPI / Swagger specs** | `openapi` MCP | Connect to OpenAPI definition for instant live API calls |
| **Live Docs / SDKs / Frameworks** | `context7` MCP | `{"url": "https://mcp.context7.com/mcp", "headers": {"Authorization": "Bearer TOKEN"}}` ou `{"command": "npx", "args": ["-y", "@upstash/context7-mcp"]}` |
| **Frontend UI Marketplace / React / Tailwind** | `21st` MCP | `{"url": "https://21st.dev/api/mcp", "headers": {"x-api-key": "YOUR_API_KEY"}}` |

---

## Pro-Tip for Antigravity
Before setting up raw MCP servers manually, check if an official Antigravity Marketplace plugin exists (`search_marketplace`). Marketplace plugins often package MCP servers together with tailored skills, rules, and UI sidecars.
