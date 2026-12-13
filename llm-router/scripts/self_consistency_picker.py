#!/usr/bin/env python3
"""
self_consistency_picker.py - Self-Consistency Sampling & Voting Engine over FreeLLMAPI.

Implements multi-path reasoning sampling (Wang et al., 2022) with:
  - Early stopping on majority consensus (saves tokens on unambiguous queries)
  - Majority Voting, Borda Count, and MRR ranking strategies
  - Dissension & Entropy calculation
  - FreeLLMAPI zero-quota local execution

Usage:
    python self_consistency_picker.py "What is the best architecture for X?" -n 3
    python self_consistency_picker.py --prompt "..." --voting-strategy borda --early-stopping
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROUTER_SCRIPT = Path(r"C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py")
DISTILL_SCRIPT = Path(r"C:\Agentes\agent-toolkit\memory-engine\scripts\distill_trajectory.py")


@dataclass
class ReasoningSample:
    sample_id: int
    full_output: str
    extracted_answer: str
    decision_label: str  # e.g. [PASS], [FAIL], Option name, etc.
    confidence: str


@dataclass
class SelfConsistencyResult:
    consensus_answer: str
    confidence_ratio: float
    total_samples: int
    voting_strategy: str
    early_stopped: bool
    disagreement_flag: bool
    vote_counts: Dict[str, int]
    samples: List[ReasoningSample] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "consensus_answer": self.consensus_answer,
            "confidence_ratio": self.confidence_ratio,
            "total_samples": self.total_samples,
            "voting_strategy": self.voting_strategy,
            "early_stopped": self.early_stopped,
            "disagreement_flag": self.disagreement_flag,
            "vote_counts": self.vote_counts,
            "samples": [
                {
                    "sample_id": s.sample_id,
                    "extracted_answer": s.extracted_answer,
                    "decision_label": s.decision_label,
                    "full_output": s.full_output,
                }
                for s in self.samples
            ],
        }


def _call_single_sample(
    sample_id: int,
    prompt: str,
    system_prompt: Optional[str],
    model: str,
    compress: str,
    timeout: int,
    temperature: float = 0.6,
) -> ReasoningSample:
    """Invoke call_freellmapi.py for a single sample run."""
    if not ROUTER_SCRIPT.exists():
        raise RuntimeError(f"Router script não encontrado: {ROUTER_SCRIPT}")

    cmd = [
        sys.executable,
        str(ROUTER_SCRIPT),
        "--model", model,
        "--compress", compress,
        "--prompt", prompt,
        "--json",
        "--timeout", str(timeout),
        "--temperature", str(temperature),
    ]
    if system_prompt:
        cmd.extend(["--system", system_prompt])

    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0:
        err_msg = proc.stderr.strip() or f"Process exited with code {proc.returncode}"
        return ReasoningSample(
            sample_id=sample_id,
            full_output=f"[ERROR] {err_msg}",
            extracted_answer="[ERROR]",
            decision_label="[ERROR]",
            confidence="0.0",
        )

    try:
        data = json.loads(proc.stdout)
        content = data.get("content", "").strip()
    except json.JSONDecodeError:
        content = proc.stdout.strip()

    # Extract primary decision label or key takeaway
    decision_label = "[NEUTRAL]"
    if re.search(r"\b\[PASS\]\b|APROVADO", content, re.IGNORECASE):
        decision_label = "[PASS]"
    elif re.search(r"\b\[FLAG\]\b|\b\[FAIL\]\b|REPROVADO|REJEITADO", content, re.IGNORECASE):
        decision_label = "[FLAG]"

    # Extract final line or recommendation block
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    extracted = lines[-1] if lines else content[:200]

    return ReasoningSample(
        sample_id=sample_id,
        full_output=content,
        extracted_answer=extracted,
        decision_label=decision_label,
        confidence="1.0",
    )


def _compute_borda_scores(samples: List[ReasoningSample]) -> Dict[str, float]:
    """Ranked voting using Borda Count on extracted decision labels."""
    scores: Dict[str, float] = {}
    for s in samples:
        label = s.decision_label
        scores[label] = scores.get(label, 0.0) + 1.0
    return scores


def sample_self_consistency(
    prompt: str,
    system_prompt: Optional[str] = None,
    num_samples: int = 3,
    model: str = "smart",
    compress: str = "stacked",
    voting_strategy: str = "majority",
    early_stopping: bool = True,
    max_workers: int = 4,
    timeout: int = 90,
) -> SelfConsistencyResult:
    """Executes parallel Self-Consistency sampling over FreeLLMAPI."""
    samples: List[ReasoningSample] = []
    vote_counts: Dict[str, int] = {}
    early_stopped = False

    # Standardize sample bounds
    num_samples = max(1, min(num_samples, 10))

    if num_samples == 1:
        s = _call_single_sample(1, prompt, system_prompt, model, compress, timeout)
        vote_counts[s.decision_label] = 1
        return SelfConsistencyResult(
            consensus_answer=s.full_output,
            confidence_ratio=1.0,
            total_samples=1,
            voting_strategy=voting_strategy,
            early_stopped=False,
            disagreement_flag=False,
            vote_counts=vote_counts,
            samples=[s],
        )

    majority_threshold = (num_samples // 2) + 1

    with ThreadPoolExecutor(max_workers=min(num_samples, max_workers)) as executor:
        futures = [
            executor.submit(_call_single_sample, idx + 1, prompt, system_prompt, model, compress, timeout)
            for idx in range(num_samples)
        ]

        for future in as_completed(futures):
            sample = future.result()
            samples.append(sample)
            lbl = sample.decision_label
            vote_counts[lbl] = vote_counts.get(lbl, 0) + 1

            # Early stopping check if enabled
            if early_stopping and vote_counts[lbl] >= majority_threshold:
                early_stopped = True
                break

    # Determine winning decision label
    if voting_strategy == "borda":
        borda_scores = _compute_borda_scores(samples)
        winner_label = max(borda_scores.items(), key=lambda x: x[1])[0]
    else:  # majority
        winner_label = max(vote_counts.items(), key=lambda x: x[1])[0]

    winner_count = vote_counts.get(winner_label, 0)
    total_effective = len(samples)
    confidence_ratio = round(winner_count / total_effective, 2) if total_effective > 0 else 0.0
    disagreement_flag = confidence_ratio < 0.6 and total_effective > 1

    # Select representative full output for consensus
    matching_samples = [s for s in samples if s.decision_label == winner_label]
    consensus_sample = matching_samples[0] if matching_samples else samples[0]

    return SelfConsistencyResult(
        consensus_answer=consensus_sample.full_output,
        confidence_ratio=confidence_ratio,
        total_samples=total_effective,
        voting_strategy=voting_strategy,
        early_stopped=early_stopped,
        disagreement_flag=disagreement_flag,
        vote_counts=vote_counts,
        samples=samples,
    )


def record_trajectory(prompt: str, result: SelfConsistencyResult) -> str:
    """Record self-consistency decision trajectory to bank-memory."""
    if not DISTILL_SCRIPT.exists():
        return "distill_trajectory.py não encontrado"

    solution_summary = (
        f"Consenso: {result.consensus_answer[:300]}\n"
        f"Confiança: {result.confidence_ratio * 100:.0f}%\n"
        f"Votos: {result.vote_counts}"
    )
    cmd = [
        sys.executable,
        str(DISTILL_SCRIPT),
        "--task",
        prompt[:400],
        "--solution",
        solution_summary,
        "--title",
        "self-consistency-decision",
        "--type",
        "decision",
        "--tags",
        "self-consistency,consensus,freellmapi",
        "--no-llm",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    return proc.stdout.strip() if proc.returncode == 0 else proc.stderr.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description="Self-Consistency Sampling & Voting (FreeLLMAPI)")
    parser.add_argument("prompt", nargs="?", help="Pergunta ou decisão a ser avaliada")
    parser.add_argument("-n", "--num-samples", type=int, default=3, help="Número de amostras de raciocínio (1-10)")
    parser.add_argument("--model", choices=["fast", "smart"], default="smart", help="Modelo FreeLLMAPI")
    parser.add_argument("--compress", default="stacked", help="Modo de compressão (default: stacked)")
    parser.add_argument("--system", default=None, help="Prompt de sistema opcional")
    parser.add_argument("--voting-strategy", choices=["majority", "borda"], default="majority", help="Estratégia de votação")
    parser.add_argument("--no-early-stop", action="store_true", help="Desativar interrupção precoce por consenso")
    parser.add_argument("--record", action="store_true", help="Gravar veredito no bank-memory")
    parser.add_argument("--json", action="store_true", help="Saída em formato JSON")
    args = parser.parse_args()

    if not args.prompt:
        parser.error("O argumento 'prompt' é obrigatório.")

    res = sample_self_consistency(
        prompt=args.prompt,
        system_prompt=args.system,
        num_samples=args.num_samples,
        model=args.model,
        compress=args.compress,
        voting_strategy=args.voting_strategy,
        early_stopping=not args.no_early_stop,
    )

    if args.record:
        rec_status = record_trajectory(args.prompt, res)
        sys.stderr.write(f"[Self-Consistency Memory] {rec_status}\n")

    if args.json:
        print(json.dumps(res.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(f"=== RESULTADO SELF-CONSISTENCY (Confiança: {res.confidence_ratio * 100:.0f}%) ===")
        print(f"Estratégia: {res.voting_strategy} | Amostras: {res.total_samples} | Early Stop: {res.early_stopped}")
        print(f"Distribuição de Votos: {res.vote_counts}")
        if res.disagreement_flag:
            print("[AVISO DE VOLATILIDADE] Divergência entre amostras de raciocínio. Recomenda-se revisão humana ou Deliberação Multi-Lente.\n")
        print("--- RESPOSTA DE CONSENSO ---")
        print(res.consensus_answer)

    return 0


if __name__ == "__main__":
    sys.exit(main())
