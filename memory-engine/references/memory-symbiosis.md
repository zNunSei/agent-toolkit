# Memory Symbiosis: Hot Episodic + Cold Declarative (`memory-symbiosis.md`)

The workspace uses a dual-engine memory architecture:

## 1. Division of Responsibility

| Dimension | Episodic Layer (Claude-Mem) | Declarative Layer (Memory Bank) |
|---|---|---|
| **Role** | Hot short/medium term memory | Cold authoritative source of truth |
| **Storage** | SQLite + FTS5 (`port 37775`) | Structured Markdown (`bank-memory/<project>/`) |
| **Questions** | "What error did that command throw?", "What files did we edit?" | "What is the system architecture?", "What are the business rules?" |
| **Access** | MCP tools (`search`, `timeline`, `get_observations`) | Direct file reads (`read_file` on `MEMORY.md` and `details/`) |

## 2. ReasoningBank Trajectory Distillation
Convert resolved incidents and architectural patterns into reusable heuristics:
```powershell
python C:\Projetos\agent-toolkit\memory-engine\scripts\distill_trajectory.py --task "<problema>" --solution "<solucao>" --title "<slug>" [--model fast|smart]
```
The script uses `llm-router` to extract an actionable principle and saves it under `bank-memory/trajectories/`.

## 3. Memory Bank CLI
```powershell
# List memory banks
powershell -File C:\Projetos\agent-toolkit\memory-engine\scripts\memory-bank.ps1 list

# Scaffold bank for a new repository
powershell -File C:\Projetos\agent-toolkit\memory-engine\scripts\memory-bank.ps1 init <nome-do-projeto>

# Read bank index
powershell -File C:\Projetos\agent-toolkit\memory-engine\scripts\memory-bank.ps1 read <nome-do-projeto>
```
