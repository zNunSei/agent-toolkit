# AI Providers & Redaction Privacy (`providers-and-privacy.md`)

## AI Providers Configuration (`~/.claude-mem/settings.json`)

The worker daemon uses an LLM to synthesize tool executions into concise observations:

### Option A: Local FreeLLMAPI Router (Default / Zero Quota Cost)
```json
{
  "CLAUDE_MEM_PROVIDER": "openrouter",
  "CLAUDE_MEM_OPENROUTER_BASE_URL": "http://localhost:3001/v1",
  "CLAUDE_MEM_OPENROUTER_API_KEY": "sk-local-freellmapi"
}
```

### Option B: Google Gemini API (Free Studio Tier)
```json
{
  "CLAUDE_MEM_PROVIDER": "gemini",
  "CLAUDE_MEM_GEMINI_API_KEY": "YOUR_GEMINI_API_KEY"
}
```

## Privacy & Redaction Standards
- `<private>` tags: Any string enclosed in `<private>...</private>` in tool output or prompts is stripped before indexing.
- Local storage: Database records remain strictly on the local machine in `~/.claude-mem/`.
- Telemetry disable:
  ```bash
  npx claude-mem telemetry disable
  ```
- Local Web Explorer: Browse memory records locally at `http://localhost:37777`.
