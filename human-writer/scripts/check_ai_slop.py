#!/usr/bin/env python3
"""
check_ai_slop.py - Linter para detecção de vícios e sinais de texto gerado por IA.
Baseado nas diretrizes de: Wikipédia: Sinais de texto gerado por inteligência artificial.

Uso:
    python check_ai_slop.py <caminho_arquivo>
    python check_ai_slop.py --text "Seu texto para análise..."
"""

import sys
import re
import argparse
from pathlib import Path

# 1. Vocabulário de IA Proibido / Suspeito
AI_WORDS = {
    # Português
    "crucial": "Substitua por 'necessário', 'exigido', ou explique a exigência técnica.",
    "divisor de águas": "Diga o que mudou objetivamente sem clichês dramáticos.",
    "tapeçaria": "Evite metáforas de 'tapeçaria rica/vibrante'. Diga o conteúdo factual.",
    "farol de": "Evite metáforas de 'farol de esperança/progresso'.",
    "testemunho de": "Evite 'serve como um testemunho de'. Diga o fato real.",
    "ecossistema dinâmico": "Jargão corporativo oco. Descreva a estrutura ou o mercado real.",
    "cenário em constante evolução": "Clichê genérico de abertura/conclusão de IA.",
    "intrincado": "Use 'complexo', 'detalhado' ou explique as etapas.",
    "multifacetado": "Clichê vago. Descreva as partes componentes reais.",
    "lapidar": "Evite em sentido figurado genérico.",
    "resiliência": "Verifique se é propriedade física de materiais; evite como buzzword vaga.",
    "sublinhar": "Se usado como 'vale sublinhar que...', corte e vá direto ao dado.",
    "ressaltar": "Se usado como 'cabe ressaltar...', corte o preâmbulo.",
    # Inglês (se houver texto misto)
    "delve": "AI slop clássico em inglês. Use 'explore', 'examine' ou descreva a ação.",
    "tapestry": "AI slop clássico em inglês.",
    "testament to": "Use 'proves', 'shows' ou afirme o fato diretamente.",
    "pivotal": "Use 'central', 'important' ou mostre o efeito real.",
    "underscore": "Evite como tique retórico.",
    "foster": "Evite como verbo coringa para tudo.",
    "bolster": "Evite como substituto mecânico de 'support/increase'."
}

# 2. Padrões Sintáticos Típicos de IA
SYNTAX_PATTERNS = [
    # Fuga de cópula ("serve como", "atua como" em vez de "é", "foi", "tem")
    (
        r"\b(serve|serviu|atuou|atua|figura|figurou|desempenha|desempenhou)\s+como\b",
        "Evitação de verbo de ligação ('é'/'são'/'foi'). Substitua por 'é', 'foi' ou 'tem'."
    ),
    (
        r"\bconstitui-se\s+como\b",
        "Substitua pelo verbo direto: 'é' ou 'constitui'."
    ),
    # Paralelismos negativos (Falso contraste)
    (
        r"\bnão\s+(apenas|só|somente)\b.*?\bmas\s+(também|ainda)\b",
        "Paralelismo negativo ('não apenas X, mas também Y'). Declare Y diretamente sem falso contraste."
    ),
    (
        r"\blonge\s+de\s+ser\s+(apenas|um|uma)\b",
        "Falso contraste defensivo. Declare o que o elemento é diretamente."
    ),
    (
        r"\bem\s+vez\s+de\s+simplesmente\b",
        "Falso contraste de IA. Apresente o fato real diretamente."
    ),
    # Tiques de conversação e bajulação
    (
        r"\b(certamente|com certeza)!?\b",
        "Bajulação ou cumprimento conversacional desnecessário de chatbot."
    ),
    (
        r"\b(espero\s+que\s+ajude|sinta-se\s+à\s+vontade|qualquer\s+dúvida\s+estou\s+à\s+disposição|fico\s+à\s+disposição|não\s+hesite\s+em\s+perguntar)\b",
        "Fechamento servil de chatbot (violação do padrão executivo / ADHD). Encerre diretamente na última ação ou dado técnico."
    ),
    (
        r"\b(ótima\s+pergunta|excelente\s+pergunta|vamos\s+lá)\b",
        "Preâmbulo vazio de chatbot. Comece diretamente pela resposta ou ação."
    ),
    (
        r"\b(vale\s+ressaltar|é\s+importante\s+(notar|lembrar|destacar)|cabe\s+salientar)\s+que\b",
        "Disclaimer defensivo de IA. Corte a frase de introdução e comece direto no fato."
    ),
    # Conclusões clichês de desafios e futuro
    (
        r"\bapesar\s+dos\s+desafios\b.*?\bo\s+futuro\b",
        "Fórmula clichê de conclusão de IA sobre desafios e perspectivas futuras."
    ),
    (
        r"\bem\s+última\s+análise\b",
        "Clichê conclusivo oco. Se os dados terminaram, encerre sem resumo moral."
    ),
    # Compulsão de listas mecânicas com negrito no início
    (
        r"^\s*[-*]\s+\*\*[^*]+?\*\*:\s+",
        "Item de lista com início em negrito padronizado ('**Termo:** Explicação'). Avalie se não cabe prosa contínua."
    ),
]

# 3. Verificação de Title Case em títulos em português
PT_STOPWORDS = {"de", "da", "do", "das", "dos", "em", "no", "na", "nos", "nas", "para", "com", "por", "um", "uma", "uns", "umas", "ao", "aos", "à", "às"}

def check_title_case(line):
    # Se a linha for um cabeçalho Markdown (# Título ou ## Título)
    m = re.match(r"^(#+)\s+(.+)$", line)
    if not m:
        return None
    title = m.group(2).strip()
    words = [w for w in title.split() if w.isalpha()]
    
    # Verifica se há indícios claros de texto em português no título
    has_pt_words = any(w.lower() in PT_STOPWORDS for w in words)
    has_pt_accents = bool(re.search(r"[áéíóúãõçêâôà]", title, re.IGNORECASE))
    
    # Aplica a regra de Title Case apenas a títulos em português
    if (has_pt_words or has_pt_accents) and len(words) >= 3:
        cap_words = [w for w in words if len(w) > 3 and w[0].isupper()]
        med_words = [w for w in words if len(w) > 3]
        if med_words and (len(cap_words) / len(med_words) >= 0.8):
            return f"Título em português com Title Case ('{title}'). No português correto, use Sentence case (apenas a inicial maiúscula)."
    return None

def analyze_text(text: str, filename: str = "entrada"):
    lines = text.splitlines()
    findings = []

    for idx, line in enumerate(lines, start=1):
        # 1. Busca de vocabulário de IA
        line_lower = line.lower()
        for word, advice in AI_WORDS.items():
            pattern = rf"\b{re.escape(word)}\b"
            if re.search(pattern, line_lower):
                findings.append({
                    "line": idx,
                    "type": "VOCABULÁRIO IA",
                    "match": word,
                    "advice": advice,
                    "snippet": line.strip()[:100]
                })

        # 2. Busca de padrões sintáticos
        for pat, advice in SYNTAX_PATTERNS:
            matches = list(re.finditer(pat, line, flags=re.IGNORECASE))
            for m in matches:
                findings.append({
                    "line": idx,
                    "type": "SINTAXE / ESTILO IA",
                    "match": m.group(0),
                    "advice": advice,
                    "snippet": line.strip()[:100]
                })

        # 3. Busca de Title Case
        tc_warn = check_title_case(line)
        if tc_warn:
            findings.append({
                "line": idx,
                "type": "TITLE CASE INDEVIDO",
                "match": line.strip(),
                "advice": tc_warn,
                "snippet": line.strip()[:100]
            })

    return findings

def main():
    parser = argparse.ArgumentParser(description="Verificador de sinais de texto gerado por IA (anti-slop linter).")
    parser.add_argument("file", nargs="?", help="Caminho do arquivo de texto ou markdown para inspecionar.")
    parser.add_argument("--text", help="Texto direto passado via linha de comando.")
    args = parser.parse_args()

    if args.text:
        content = args.text
        filename = "<argumento --text>"
    elif args.file:
        p = Path(args.file)
        if not p.exists():
            print(f"Erro: Arquivo não encontrado: {p}", file=sys.stderr)
            sys.exit(2)
        content = p.read_text(encoding="utf-8", errors="ignore")
        filename = str(p)
    else:
        # Se receber via stdin
        if not sys.stdin.isatty():
            content = sys.stdin.read()
            filename = "<stdin>"
        else:
            parser.print_help()
            sys.exit(0)

    findings = analyze_text(content, filename)

    print("=" * 65)
    print(f"Relatório Anti-Slop (human-writer) - Alvo: {filename}")
    print("=" * 65)

    if not findings:
        print("✓ Nenhum sinal de texto de IA ou vício sintático detectado!")
        print("  Texto em conformidade com o padrão humano e enciclopédico.")
        sys.exit(0)

    print(f"Atenção: Encontrados {len(findings)} pontos de atenção com padrão típico de IA:\n")
    for f in findings:
        print(f"  [Linha {f['line']:03d}] [{f['type']}]")
        print(f"    Detectado : \"{f['match']}\"")
        print(f"    Orientação: {f['advice']}")
        print(f"    Trecho    : {f['snippet']}")
        print("  " + "-" * 60)

    print(f"\nResumo: {len(findings)} desvios identificados. Revise o texto para torná-lo 100% natural.")
    sys.exit(1)

if __name__ == "__main__":
    main()
