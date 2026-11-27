# Antigravity Hooks & Worker Daemon (`antigravity-hooks.md`)

## Hooks Lifecycle (`~/.gemini/config/hooks.json`)

The memory engine intercepts agent lifecycle events in Antigravity:

| Hook Event | Role |
|---|---|
| `SessionStart` | Injects initial memory context once at session start via ephemeral steps |
| `PreInvocation` | Unwraps user requests and injects file-specific history when reading targets |
| `PostToolUse` | Normalizes tool calls (including `call_mcp_tool`) and captures execution outputs |
| `PostInvocation` | Extracts assistant responses and logs key takeaways |
| `Stop` | Flushes unindexed observations and records session summaries |

## Worker Daemon Management

The background worker runs via Bun/Node.js and exposes SQLite/FTS5 services on port 37775:

```bash
# Check worker status and database health
npx claude-mem status

# Restart background worker daemon
npx claude-mem restart

# Stream worker execution logs
npx claude-mem logs

# Install / update hooks in Antigravity CLI
npx claude-mem install --ide antigravity
```
