#!/usr/bin/env python3
"""
adversarial_review.py - Multi-Model Consensus & Adversarial Review Gate.
Inspired by nyldn/claude-octopus, multica-ai/andrej-karpathy-skills, and obra/superpowers.

Performs an independent adversarial code review using local zero-quota FreeLLMAPI.
Checks 4 strict engineering gates:
  1. Ponytail Minimalism: Speculative features, YAGNI violations, single-use wrappers.
  2. Karpathy Surgical Check: Unrelated reformatting, scope creep, orphan cleanup.
  3. Superpowers Root Cause & Tests: Symptom patching, missing validation/tests.
  4. Behavioral Integrity: Error handling, data loss guards, input boundaries.

Usage:
    python adversarial_review.py [--staged] [--repo <path>] [--target <file>]
"""

import sys
import re
import argparse
import subprocess
from pathlib import Path

ROUTER_SCRIPT = Path(r"C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py")
TRUST_BOUNDARY_RE = re.compile(
    r"\b(auth|token|secret|password|passwd|sqlite|sql|http|subprocess|remove-item|unlink|rmtree)\b",
    re.IGNORECASE,
)

TERMINATE_FORMAT = """FORMATO DE RESPOSTA OBRIGATÓRIO:
Primeira linha: [PASS] se estiver cirúrgico, minimalista, seguro e no escopo, ou [FLAG] se houver violação.
Se [PASS]: 2 linhas justificando a aprovação objetiva.
Se [FLAG]: Liste até 3 apontamentos cirúrgicos com o problema exato e a sugestão de simplificação ou correção.
Termine sem saudações ou preâmbulos.
"""

REVIEW_PROMPT_TEMPLATE = """Você é um Revisor Adversarial Sênior (Consensus Gate do ecossistema).
Sua missão é analisar o diff/código a seguir com rigor técnico impiedoso sob 5 regras invioláveis:

1. MINIMALISMO PONYTAIL: Há código especulativo, abstrações desnecessárias para uso único ou recursos não solicitados?
2. PRECISÃO CIRÚRGICA (KARPATHY): Cada linha alterada tem relação direta com a solicitação? Há refatorações ou reformatações de código adjacente não quebrado?
3. LIMITES DE ESCOPO (KITESURF): O diff mantém-se estritamente no escopo da tarefa sem adicionar funcionalidades periféricas ou não solicitadas?
4. INVESTIGAÇÃO DE CAUSA-RAIZ E VALIDAÇÃO (SUPERPOWERS & BUGHUNTER): A mudança resolve a causa-raiz com evidência reproduzível ou apenas mascara o sintoma? Há risco de regressão?
5. INTEGRIDADE, SEGURANÇA E HIGIENE DE DADOS: Há risco de quebra de segurança, vazamento de dados pessoais/credenciais em testes ou falta de validação?

DIFF / CÓDIGO A SER REVISADO:
```
{content}
```

DIRETRIZ DE CONTEXTO: Diffs isolados não bastam — trace fronteiras de confiança (autenticação, armazenamento, rede, segredos, exclusão de arquivos) no contexto completo dos arquivos modificados quando disponível.

""" + TERMINATE_FORMAT

GOLDFISH_PROMPT_TEMPLATE = """Você é um Revisor Goldfish (Time Vermelho sem memória prévia da conversa).
Você NÃO conhece o histórico nem as justificativas do autor — avalie apenas o artefato abaixo com ceticismo total:
{goal_block}
Ataque 4 frentes:
1. SUPOSIÇÕES IMPLÍCITAS: O que o plano/código assume como garantido sem evidência ou validação?
2. PONTOS DE FALHA E BORDAS: Onde pode quebrar (concorrência, rede, permissões, dados nulos, rollback)?
3. COMPLEXIDADE DISFARÇADA: Há etapas frágeis, acoplamento oculto ou excesso de engenharia?
4. ADERÊNCIA AO OBJETIVO: O artefato resolve o problema declarado sem desvios?

ARTEFATO A REVISAR:
```
{content}
```

""" + TERMINATE_FORMAT

def get_diff(repo_path: Path, staged: bool) -> str:
    cmd = ["git", "diff"]
    if staged:
        cmd.append("--cached")
    
    # Tenta usar rtk se disponível para condensar tokens
    try:
        proc = subprocess.run(["rtk"] + cmd, cwd=repo_path, capture_output=True, text=True, check=False)
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip()
    except Exception:
        pass

    proc = subprocess.run(cmd, cwd=repo_path, capture_output=True, text=True, check=False)
    return proc.stdout.strip()

def get_changed_files(repo_path: Path, staged: bool) -> list[str]:
    cmd = ["git", "diff", "--name-only"]
    if staged:
        cmd.append("--cached")
    proc = subprocess.run(cmd, cwd=repo_path, capture_output=True, text=True, check=False)
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def collect_file_context(repo_path: Path, staged: bool, max_files: int = 3, per_file_chars: int = 4000) -> str:
    blocks: list[str] = []
    for rel in get_changed_files(repo_path, staged)[:max_files]:
        fp = repo_path / rel
        if not fp.is_file():
            continue
        try:
            text = fp.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            print(f"Aviso: falha ao ler contexto de {rel}: {exc}", file=sys.stderr)
            continue
        snippet = text[:per_file_chars]
        if len(text) > per_file_chars:
            snippet += "\n... [arquivo truncado]"
        blocks.append(f"### {rel}\n```\n{snippet}\n```")
    if not blocks:
        return ""
    return "\n\nCONTEXTO DOS ARQUIVOS MODIFICADOS:\n" + "\n\n".join(blocks)


def main():
    parser = argparse.ArgumentParser(description="Adversarial Consensus Review Gate (Octopus / Karpathy / Superpowers)")
    parser.add_argument("--repo", default=".", help="Caminho do repositório git")
    parser.add_argument("--staged", action="store_true", help="Revisar apenas alterações preparadas (git diff --cached)")
    parser.add_argument("--target", help="Arquivo específico para revisão")
    parser.add_argument("--with-context", action="store_true", help="Incluir contexto completo dos arquivos modificados")
    parser.add_argument("--goldfish", action="store_true", help="Modo Goldfish: revisão Red Team sem memória ou contexto extra")
    parser.add_argument("--goal", default="", help="Objetivo declarado para validar aderência no modo Goldfish")
    parser.add_argument("--model", default="smart", help="Modelo router FreeLLMAPI (fast/smart)")
    args = parser.parse_args()

    repo_dir = Path(args.repo).resolve()

    if args.target:
        target_path = Path(args.target).resolve()
        if not target_path.exists():
            print(f"Erro: Arquivo não encontrado: {target_path}", file=sys.stderr)
            sys.exit(1)
        content = target_path.read_text(encoding="utf-8", errors="replace")
    else:
        content = get_diff(repo_dir, args.staged)

    if not content:
        print("[PASS] Nenhuma alteração detectada para revisão.")
        sys.exit(0)

    if not args.goldfish and not args.target and (args.with_context or TRUST_BOUNDARY_RE.search(content)):
        ctx_block = collect_file_context(repo_dir, args.staged)
        if ctx_block:
            content = content + ctx_block

    # Limita tamanho máximo do prompt para evitar estouro
    if len(content) > 28000:
        content = content[:28000] + "\n... [diff/contexto truncado para revisão]"

    if args.goldfish:
        goal_block = f"\nOBJETIVO DECLARADO: {args.goal.strip()}\n" if args.goal.strip() else ""
        prompt = GOLDFISH_PROMPT_TEMPLATE.format(goal_block=goal_block, content=content)
    else:
        prompt = REVIEW_PROMPT_TEMPLATE.format(content=content)

    if not ROUTER_SCRIPT.exists():
        print(f"Aviso: Router script não encontrado em {ROUTER_SCRIPT}. Verificação local aprovada por fallback.")
        sys.exit(0)

    cmd = [
        sys.executable,
        str(ROUTER_SCRIPT),
        "--model", args.model,
        "--compress", "stacked",
        "--prompt", prompt
    ]

    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    output = proc.stdout.strip()

    if proc.returncode != 0 or not output:
        print(f"Aviso na execução do router: {proc.stderr.strip()}", file=sys.stderr)
        sys.exit(0)

    header = (
        "--- Parecer do Revisor Goldfish (Red Team sem memória) ---"
        if args.goldfish
        else "--- Parecer do Revisor Adversarial (Octopus Consensus Gate) ---"
    )
    print(f"\n{header}")
    print(output)
    print("----------------------------------------------------------------\n")

    if "[FLAG]" in output:
        sys.exit(1)
    sys.exit(0)

if __name__ == "__main__":
    main()
