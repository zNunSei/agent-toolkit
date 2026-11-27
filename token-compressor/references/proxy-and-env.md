# Reverse Proxy, MCP & Environment Configuration

## Local Environment Flags

Set these environment variables for air-gapped, zero-telemetry local execution on Windows:

```powershell
$env:HEADROOM_OFFLINE = "1"                              # Skip network update checks
$env:HEADROOM_TELEMETRY = "off"                          # Disable analytics beacon
$env:HEADROOM_BEACON = "off"                             # Disable beacon uploads
$env:HEADROOM_TIKTOKEN_LOAD_TIMEOUT_SECONDS = "0.2"      # Fast fallback to token estimator
$env:HEADROOM_DETECT_BACKEND = "pure_python"             # Safe pure-Python content detection
```

## Reverse Proxy Mode

Run Headroom as a reverse proxy ahead of FreeLLMAPI:

```powershell
headroom proxy --port 8787 --openai-api-url http://localhost:3001/v1 --no-telemetry
```

Any OpenAI client configured to `http://localhost:8787/v1` has its context compressed before requests reach FreeLLMAPI.

## Antigravity MCP Server Configuration

Configured in `~/.gemini/config/mcp_config.json`:

```json
{
  "mcpServers": {
    "headroom": {
      "command": "headroom.exe",
      "args": ["mcp", "serve"]
    }
  }
}
```

Tools exposed:
- `headroom_compress`: On-demand compression of large context blocks.
- `headroom_retrieve`: Retrieves cached original uncompressed content by hash.
- `headroom_stats`: Returns session compression statistics.
