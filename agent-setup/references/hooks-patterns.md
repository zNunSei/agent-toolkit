# Antigravity Hooks Patterns (`hooks.json`)

Lifecycle hooks run external shell commands or scripts at specific points during Antigravity's execution loop.

## Configuration Location
- Project root: `.agents/hooks.json`
- Or bundled in a plugin: `.agents/plugins/<plugin_name>/hooks.json`

## Supported Lifecycle Events

| Event | When It Fires | Target Tool / Matcher |
| :--- | :--- | :--- |
| `PreToolUse` | Before a tool executes | Matches tool name (e.g. `run_command`, `edit_file`, `write_file`) |
| `PostToolUse` | After a tool completes | Matches tool name (e.g. `run_command`, `edit_file`, `write_file`) |
| `SessionStart` | Once when a session begins | N/A (flat list of handlers) |
| `PreInvocation` | Before the model is called | N/A (flat list of handlers) |
| `PostInvocation`| After tool execution batch finishes | N/A (flat list of handlers) |
| `Stop` | When execution loop terminates | N/A (flat list of handlers) |

---

## Practical Hook Recipes

### 1. Auto-Format on Code Edit (Prettier / Biome / Ruff / Black)
Runs linter or formatter automatically whenever `edit_file` or `write_file` touches code.

```json
{
  "auto-formatter": {
    "enabled": true,
    "PostToolUse": [
      {
        "matcher": "edit_file",
        "hooks": [
          {
            "type": "command",
            "command": "npx prettier --write .",
            "timeout": 15
          }
        ]
      },
      {
        "matcher": "write_file",
        "hooks": [
          {
            "type": "command",
            "command": "npx prettier --write .",
            "timeout": 15
          }
        ]
      }
    ]
  }
}
```

*For Python (Ruff/Black):*
Replace `npx prettier --write .` with `ruff format . && ruff check --fix .`.

### 2. Auto-Lint & Typecheck Verification
Runs type-checking or linter after commands or file edits.

```json
{
  "typecheck-guard": {
    "enabled": true,
    "PostToolUse": [
      {
        "matcher": "edit_file",
        "hooks": [
          {
            "type": "command",
            "command": "npm run typecheck",
            "timeout": 30
          }
        ]
      }
    ]
  }
}
```

### 3. Pre-Execution Safety Guard (Block Dangerous Shell Commands)
Intercepts `run_command` to prevent accidental destructive operations (e.g. `rm -rf /`, `git push --force`).

```json
{
  "destructive-command-guard": {
    "enabled": true,
    "PreToolUse": [
      {
        "matcher": "run_command",
        "hooks": [
          {
            "type": "command",
            "command": "python .agents/scripts/check_safe_command.py",
            "timeout": 5
          }
        ]
      }
    ]
  }
}
```

### 4. Session Start Context Injection
Runs when Antigravity opens a session to verify environment health or print git status.

```json
{
  "session-init": {
    "enabled": true,
    "SessionStart": [
      {
        "type": "command",
        "command": "git status -s"
      }
    ]
  }
}
```
