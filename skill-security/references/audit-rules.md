# Audit Rules & Verdict Standards

The skill governance process classifies every analyzed skill or package into one of four deterministic verdicts.

## Audit Verdicts

| Verdict | Meaning | Action Required |
| :--- | :--- | :--- |
| **`APPROVE`** | Zero high/critical risks detected. Tool permissions match declared tasks. Standard patterns only. | Safe for automated installation and use. |
| **`MANUAL_REVIEW_REQUIRED`** | Low-risk anomalies, broad permissions, or ambiguous shell commands detected. | Developer must inspect specific findings before approving. |
| **`BLOCKED`** | Critical security violation: arbitrary execution, credential harvesting, obfuscation, or data exfiltration. | Installation blocked immediately. Never execute. |
| **`UNSUPPORTED`** | Manifest format corrupt, unsupported framework, or missing required entrypoints. | Format must be corrected before review. |

## Evaluation Checklist

1. **Manifest Integrity**: Frontmatter exists, valid YAML, valid name and description.
2. **Permission Boundary**: Allowed tools restricted to the bare minimum needed.
3. **Execution Safety**: Scripts in `scripts/` perform argument validation and avoid dynamic `eval`.
4. **Network Access**: Outbound requests strictly bound to legitimate service APIs.
5. **Human Language Standards**: Content free of deceptive prompts, hidden instructions, or prompt injections.
