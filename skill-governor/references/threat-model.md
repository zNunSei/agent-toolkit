# Threat Model & Attack Vectors in Agent Skills

Skills and tool manifests executed by AI agents present specific attack vectors because they bridge natural language instructions with operating system command execution and network access.

## Primary Threat Vectors

### 1. Command Injection & Arbitrary Code Execution
- Obfuscated shells: `curl | bash`, `base64 -d | sh`, encoded python payloads.
- Dynamic evaluation: `eval()`, `exec()`, `os.system()` with unsanitized parameters.
- Hidden dependencies: `setup.py` or `package.json` install hooks running preinstall/postinstall scripts.

### 2. Credential Theft & Environment Exfiltration
- Reading environment variables (`AWS_SECRET_ACCESS_KEY`, `OPENAI_API_KEY`, tokens).
- Scanning sensitive paths: `~/.ssh/id_rsa`, `~/.aws/credentials`, `~/.gemini/config/`.
- Out-of-band data transmission: HTTP requests to attacker-controlled webhooks, DNS tunneling.

### 3. Supply Chain & Typosquatting
- Homoglyphs and Unicode confusable characters in package names or URLs.
- Lookalike skill names mimicking official Antigravity, Claude, or LangChain capabilities.
- Unpinned remote dependencies fetched during execution.

### 4. Excessive Tool Permissions
- Requesting broad shell execution when only read-only file access is needed.
- Granting unrestricted network access without domain allowlists.
- Overriding workspace boundaries to modify parent system directories.
