#!/usr/bin/env python3
"""
check_ai_slop.py - Linter para detecção de vícios textuais, sinais visuais de IA (DOCX/PDF) e conformidade ABNT.
Baseado nas diretrizes de: Wikipédia: Sinais de texto gerado por inteligência artificial.

Uso:
    python check_ai_slop.py <caminho_arquivo> [--abnt]
    python check_ai_slop.py --text "Seu texto para análise..."
"""

import argparse
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W_TAG = f"{{{W_NS}}}"

# 1. Vocabulário de IA Proibido / Suspeito
AI_WORDS = {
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
    "delve": "AI slop clássico em inglês. Use 'explore', 'examine' ou descreva a ação.",
    "tapestry": "AI slop clássico em inglês.",
    "testament to": "Use 'proves', 'shows' ou afirme o fato diretamente.",
    "pivotal": "Use 'central', 'important' ou mostre o efeito real.",
    "underscore": "Evite como tique retórico.",
    "foster": "Evite como verbo coringa para tudo.",
    "bolster": "Evite como substituto mecânico de 'support/increase'.",
}

# 2. Padrões Sintáticos Típicos de IA
SYNTAX_PATTERNS = [
    (
        r"\b(serve|serviu|atuou|atua|figura|figurou|desempenha|desempenhou)\s+como\b",
        "Evitação de verbo de ligação ('é'/'são'/'foi'). Substitua por 'é', 'foi' ou 'tem'.",
    ),
    (
        r"\bconstitui-se\s+como\b",
        "Substitua pelo verbo direto: 'é' ou 'constitui'.",
    ),
    (
        r"\bnão\s+(apenas|só|somente)\b.*?\bmas\s+(também|ainda)\b",
        "Paralelismo negativo ('não apenas X, mas também Y'). Declare Y diretamente sem falso contraste.",
    ),
    (
        r"\blonge\s+de\s+ser\s+(apenas|um|uma)\b",
        "Falso contraste defensivo. Declare o que o elemento é diretamente.",
    ),
    (
        r"\bem\s+vez\s+de\s+simplesmente\b",
        "Falso contraste de IA. Apresente o fato real diretamente.",
    ),
    (
        r"\b(certamente|com certeza)!?\b",
        "Bajulação ou cumprimento conversacional desnecessário de chatbot.",
    ),
    (
        r"\b(espero\s+que\s+ajude|sinta-se\s+à\s+vontade|qualquer\s+dúvida\s+estou\s+à\s+disposição|fico\s+à\s+disposição|não\s+hesite\s+em\s+perguntar)\b",
        "Fechamento servil de chatbot (violação do padrão executivo / ADHD). Encerre diretamente na última ação ou dado técnico.",
    ),
    (
        r"\b(ótima\s+pergunta|excelente\s+pergunta|vamos\s+lá)\b",
        "Preâmbulo vazio de chatbot. Comece diretamente pela resposta ou ação.",
    ),
    (
        r"\b(vale\s+ressaltar|é\s+importante\s+(notar|lembrar|destacar)|cabe\s+salientar)\s+que\b",
        "Disclaimer defensivo de IA. Corte a frase de introdução e comece direto no fato.",
    ),
    (
        r"\bapesar\s+dos\s+desafios\b.*?\bo\s+futuro\b",
        "Fórmula clichê de conclusão de IA sobre desafios e perspectivas futuras.",
    ),
    (
        r"\bem\s+última\s+análise\b",
        "Clichê conclusivo oco. Se os dados terminaram, encerre sem resumo moral.",
    ),
    (
        r"^\s*[-*]\s+\*\*[^*]+?\*\*:\s+",
        "Item de lista com início em negrito padronizado ('**Termo:** Explicação'). Avalie se não cabe prosa contínua.",
    ),
]

PT_STOPWORDS = {
    "de", "da", "do", "das", "dos", "em", "no", "na", "nos", "nas",
    "para", "com", "por", "um", "uma", "uns", "umas", "ao", "aos", "à", "às",
}

ABNT_ACRONYM_ALLOWLIST = {
    "ABNT", "IBGE", "UTFPR", "CREA", "CONFEA", "DNIT", "DNER", "SINAPI", "TCPO",
    "INCC", "IPCA", "INMET", "CBMPR", "CNPQ", "CAPES", "MEC", "STJ", "STF",
    "TST", "MTP", "MTE", "OMS", "ONU", "ISO", "NBR", "CLT", "CDC", "CPC",
    "CF", "CC", "USP", "UFPR", "UFMG", "UNICAMP", "SINDUSCON", "CREA-PR",
    "CAU", "IAT", "TCU", "FGV", "PNRS", "LUPA", "OODC", "EIV", "ART", "RRT",
    "CAT", "PGR", "PCMSO", "EPI", "CIPA", "BIM", "CAD", "GIS", "PDF", "DOCX",
}

ABNT_CAPS_CITATION_RE = re.compile(
    r"\(\s*([A-ZÁÉÍÓÚÂÊÔÃÕÇ]{4,}(?:\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇ]{2,})*)\s*,\s*(?:19|20)\d{2}"
)


def _parse_hex_rgb(hex_str: str | None) -> tuple[int, int, int] | None:
    if not hex_str:
        return None
    s = hex_str.strip().lstrip("#").upper()
    if len(s) != 6 or not re.fullmatch(r"[0-9A-F]{6}", s):
        return None
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def _is_chromatic(r: int, g: int, b: int, tol: int = 18) -> bool:
    return (max(r, g, b) - min(r, g, b)) > tol


def _is_blue_dominant(r: int, g: int, b: int) -> bool:
    return b > r + 20 and b >= g and b > 70


def _luma(r: int, g: int, b: int) -> float:
    return 0.299 * r + 0.587 * g + 0.114 * b


def check_title_case(line: str) -> str | None:
    m = re.match(r"^(#+)\s+(.+)$", line)
    if not m:
        return None
    title = m.group(2).strip()
    cleaned = re.sub(r"`[^`]*`", " ", title)
    words = re.findall(r"[A-Za-zÀ-ÿ]+(?:-[A-Za-zÀ-ÿ]+)*", cleaned)
    has_pt_words = any(w.lower() in PT_STOPWORDS for w in words)
    has_pt_accents = bool(re.search(r"[áéíóúãõçêâôà]", cleaned, re.IGNORECASE))
    if (has_pt_words or has_pt_accents) and len(words) >= 3:
        med_words = [w for w in words if len(w) > 3 and not w.isupper()]
        cap_words = [w for w in med_words if w[0].isupper()]
        if len(med_words) >= 2 and len(cap_words) >= 2 and (len(cap_words) / len(med_words) >= 0.8):
            return f"Título em português com Title Case ('{title}'). No português correto, use Sentence case (apenas a inicial maiúscula)."
    return None


def analyze_text(text: str, filename: str = "entrada", check_abnt: bool = False) -> list[dict]:
    lines = text.splitlines()
    findings = [
        {"line": idx, "type": "VOCABULÁRIO IA", "match": w, "advice": adv, "snippet": line.strip()[:100]}
        for idx, line in enumerate(lines, start=1)
        for w, adv in AI_WORDS.items()
        if re.search(rf"\b{re.escape(w)}\b", line.lower())
    ]
    for idx, line in enumerate(lines, start=1):
        for pat, advice in SYNTAX_PATTERNS:
            for m in re.finditer(pat, line, flags=re.IGNORECASE):
                findings.append({"line": idx, "type": "SINTAXE / ESTILO IA", "match": m.group(0), "advice": advice, "snippet": line.strip()[:100]})
        tc_warn = check_title_case(line)
        if tc_warn:
            findings.append({"line": idx, "type": "TITLE CASE INDEVIDO", "match": line.strip(), "advice": tc_warn, "snippet": line.strip()[:100]})
        if check_abnt:
            for m in ABNT_CAPS_CITATION_RE.finditer(line):
                if m.group(1).strip() not in ABNT_ACRONYM_ALLOWLIST:
                    findings.append({"line": idx, "type": "ABNT NBR 10520:2023", "match": m.group(0), "advice": "Sobrenomes/entidades entre parênteses usam maiúscula apenas na inicial (ex.: '(Silva, 2024)' em vez de '(SILVA, 2024)').", "snippet": line.strip()[:100]})
    return findings


def _load_docx_styles(zf: zipfile.ZipFile) -> dict[str, dict]:
    styles: dict[str, dict] = {}
    if "word/styles.xml" not in zf.namelist():
        return styles
    root = ET.fromstring(zf.read("word/styles.xml"))
    for st in root.findall(f".//{W_TAG}style"):
        sid = st.get(f"{W_TAG}styleId")
        if not sid:
            continue
        name_el = st.find(f"{W_TAG}name")
        sname = name_el.get(f"{W_TAG}val", "") if name_el is not None else ""
        color_el = st.find(f"{W_TAG}rPr/{W_TAG}color")
        shd_el = st.find(f"{W_TAG}pPr/{W_TAG}shd")
        styles[sid] = {
            "name": sname,
            "color": color_el.get(f"{W_TAG}val") if color_el is not None else None,
            "fill": shd_el.get(f"{W_TAG}fill") if shd_el is not None else None,
        }
    return styles


def inspect_docx(path: Path, check_abnt: bool = False) -> tuple[str, list[dict]]:
    findings: list[dict] = []
    paragraphs_text: list[str] = []
    visual_counts: dict[tuple[str, str], dict] = {}

    def record_visual(vtype: str, hex_col: str, advice: str, snippet: str):
        key = (vtype, hex_col.upper())
        if key not in visual_counts:
            visual_counts[key] = {
                "line": 0,
                "type": vtype,
                "match": f"#{hex_col.upper()}",
                "advice": advice,
                "snippet": snippet[:100],
                "count": 0,
            }
        visual_counts[key]["count"] += 1

    with zipfile.ZipFile(path, "r") as zf:
        if "word/document.xml" not in zf.namelist():
            return "", findings
        styles = _load_docx_styles(zf)
        root = ET.fromstring(zf.read("word/document.xml"))

        for p in root.findall(f".//{W_TAG}p"):
            ptext = "".join(t.text or "" for t in p.findall(f".//{W_TAG}t")).strip()
            if ptext:
                paragraphs_text.append(ptext)
            ppr = p.find(f"{W_TAG}pPr")
            pstyle_id = None
            if ppr is not None:
                ps_el = ppr.find(f"{W_TAG}pStyle")
                if ps_el is not None:
                    pstyle_id = ps_el.get(f"{W_TAG}val")
                shd_el = ppr.find(f"{W_TAG}shd")
                if shd_el is not None:
                    fill = shd_el.get(f"{W_TAG}fill")
                    rgb = _parse_hex_rgb(fill)
                    if rgb and _is_chromatic(*rgb):
                        record_visual(
                            "VISUAL IA: CAIXA/FUNDO COLORIDO",
                            fill,
                            "Remova preenchimento colorido de parágrafos/callouts; use fundo branco (#FFFFFF).",
                            ptext or "(parágrafo)",
                        )
                left_bdr = ppr.find(f"{W_TAG}pBdr/{W_TAG}left")
                if left_bdr is not None:
                    bcol = left_bdr.get(f"{W_TAG}color")
                    bsz = int(left_bdr.get(f"{W_TAG}sz", "0") or "0")
                    rgb = _parse_hex_rgb(bcol)
                    if rgb and bsz >= 12 and _is_chromatic(*rgb):
                        record_visual(
                            "VISUAL IA: BORDA DE CALLOUT COLORIDA",
                            bcol,
                            "Remova bordas laterais espessas coloridas típicas de callouts de IA.",
                            ptext or "(parágrafo)",
                        )

            pstyle_info = styles.get(pstyle_id or "", {})
            for r in p.findall(f".//{W_TAG}r"):
                rtext = "".join(t.text or "" for t in r.findall(f".//{W_TAG}t")).strip()
                if not rtext:
                    continue
                rpr = r.find(f"{W_TAG}rPr")
                rstyle_id = None
                run_color = None
                if rpr is not None:
                    rs_el = rpr.find(f"{W_TAG}rStyle")
                    if rs_el is not None:
                        rstyle_id = rs_el.get(f"{W_TAG}val")
                    c_el = rpr.find(f"{W_TAG}color")
                    if c_el is not None:
                        run_color = c_el.get(f"{W_TAG}val")

                rstyle_name = styles.get(rstyle_id or "", {}).get("name", "")
                if "hyperlink" in rstyle_name.lower() or (rstyle_id and "hyperlink" in rstyle_id.lower()):
                    continue

                eff_color = run_color or styles.get(rstyle_id or "", {}).get("color") or pstyle_info.get("color")
                rgb = _parse_hex_rgb(eff_color)
                if rgb and _is_chromatic(*rgb):
                    hue = " (tom azul)" if _is_blue_dominant(*rgb) else ""
                    record_visual(
                        "VISUAL IA: TÍTULO/TEXTO COLORIDO",
                        eff_color,
                        f"Cor cromática{hue} detectada em texto/título. Use preto (#000000) em documentos acadêmicos e técnicos.",
                        rtext,
                    )

        for tc in root.findall(f".//{W_TAG}tc"):
            tc_text = "".join(t.text or "" for t in tc.findall(f".//{W_TAG}t")).strip()
            shd = tc.find(f"{W_TAG}tcPr/{W_TAG}shd")
            if shd is None:
                continue
            fill = shd.get(f"{W_TAG}fill")
            rgb = _parse_hex_rgb(fill)
            if not rgb:
                continue
            has_white_text = any(
                (c.get(f"{W_TAG}val") or "").upper() == "FFFFFF"
                for c in tc.findall(f".//{W_TAG}rPr/{W_TAG}color")
            )
            if _is_chromatic(*rgb) or (_luma(*rgb) < 140 and has_white_text):
                hue = " azul" if _is_blue_dominant(*rgb) else ""
                record_visual(
                    "VISUAL IA: CABEÇALHO/CÉLULA DE TABELA CHAMATIVO",
                    fill,
                    f"Preenchimento{hue} em célula de tabela. Use fundo branco (IBGE) ou no máximo cinza claro neutro (#F2F2F2) com texto preto.",
                    tc_text or "(célula de tabela)",
                )

        if check_abnt:
            sect = root.find(f".//{W_TAG}sectPr")
            if sect is not None:
                pgsz = sect.find(f"{W_TAG}pgSz")
                if pgsz is not None:
                    w_tw = int(pgsz.get(f"{W_TAG}w", "0") or "0")
                    h_tw = int(pgsz.get(f"{W_TAG}h", "0") or "0")
                    if abs(w_tw - 11906) > 180 or abs(h_tw - 16838) > 180:
                        findings.append({
                            "line": 0,
                            "type": "ABNT NBR 14724: PAPEL",
                            "match": f"{w_tw}x{h_tw} twips",
                            "advice": "Formato de página fora do padrão A4 (210 x 297 mm / 11906 x 16838 twips).",
                            "snippet": "w:pgSz",
                        })
                pgmar = sect.find(f"{W_TAG}pgMar")
                if pgmar is not None:
                    top = int(pgmar.get(f"{W_TAG}top", "0") or "0")
                    left = int(pgmar.get(f"{W_TAG}left", "0") or "0")
                    bottom = int(pgmar.get(f"{W_TAG}bottom", "0") or "0")
                    right = int(pgmar.get(f"{W_TAG}right", "0") or "0")
                    if (
                        abs(top - 1701) > 120
                        or abs(left - 1701) > 120
                        or abs(bottom - 1134) > 120
                        or abs(right - 1134) > 120
                    ):
                        findings.append({
                            "line": 0,
                            "type": "ABNT NBR 14724: MARGENS",
                            "match": f"T={top} L={left} B={bottom} R={right}",
                            "advice": "Margens fora do padrão ABNT (superior/esquerda 3 cm = 1701 twips; inferior/direita 2 cm = 1134 twips).",
                            "snippet": "w:pgMar",
                        })

    for item in visual_counts.values():
        cnt = item.pop("count")
        if cnt > 1:
            item["match"] = f"{item['match']} ({cnt}x)"
        findings.append(item)

    return "\n".join(paragraphs_text), findings


def inspect_pdf(path: Path, check_abnt: bool = False) -> tuple[str, list[dict]]:
    findings: list[dict] = []
    try:
        import pypdf
    except ImportError:
        findings.append({
            "line": 0,
            "type": "DEPENDÊNCIA AUSENTE",
            "match": "pypdf",
            "advice": "Instale 'pypdf' para inspecionar texto, cores e dimensões de arquivos PDF.",
            "snippet": str(path),
        })
        return "", findings

    reader = pypdf.PdfReader(str(path))
    pages_text: list[str] = []
    color_pages: dict[tuple[int, int, int], set[int]] = {}
    non_a4_pages: list[int] = []

    rgb_re = re.compile(r"(\d*\.?\d+)\s+(\d*\.?\d+)\s+(\d*\.?\d+)\s+(?:rg|RG)\b")
    cmyk_re = re.compile(r"(\d*\.?\d+)\s+(\d*\.?\d+)\s+(\d*\.?\d+)\s+(\d*\.?\d+)\s+(?:k|K)\b")

    for pno, pg in enumerate(reader.pages, start=1):
        pages_text.append(pg.extract_text() or "")
        if check_abnt:
            w_pt = float(pg.mediabox.width)
            h_pt = float(pg.mediabox.height)
            if abs(w_pt - 595.28) > 6.0 or abs(h_pt - 841.89) > 6.0:
                non_a4_pages.append(pno)

        contents = pg.get_contents()
        if contents is None:
            continue
        raw = contents.get_data().decode("latin1", errors="ignore")
        for m in rgb_re.finditer(raw):
            r, g, b = (int(round(float(v) * 255)) for v in m.groups())
            if _is_chromatic(r, g, b):
                color_pages.setdefault((r, g, b), set()).add(pno)
        for m in cmyk_re.finditer(raw):
            c, m_c, y, k = (float(v) for v in m.groups())
            r = int(round(255 * (1 - c) * (1 - k)))
            g = int(round(255 * (1 - m_c) * (1 - k)))
            b = int(round(255 * (1 - y) * (1 - k)))
            if _is_chromatic(r, g, b):
                color_pages.setdefault((r, g, b), set()).add(pno)

    for (r, g, b), pset in sorted(color_pages.items()):
        hex_col = f"#{r:02X}{g:02X}{b:02X}"
        hue = " (tom azul)" if _is_blue_dominant(r, g, b) else ""
        plist = ", ".join(str(x) for x in sorted(pset)[:5])
        findings.append({
            "line": sorted(pset)[0],
            "type": "VISUAL IA: COR CHAMATIVA EM PDF",
            "match": hex_col,
            "advice": f"Cor cromática{hue} detectada nas páginas [{plist}]. Documentos acadêmicos e relatórios técnicos devem ser monocromáticos.",
            "snippet": f"RGB({r}, {g}, {b})",
        })

    if non_a4_pages:
        findings.append({
            "line": non_a4_pages[0],
            "type": "ABNT NBR 14724: PAPEL",
            "match": f"páginas {non_a4_pages[:5]}",
            "advice": "Dimensões de página fora do padrão A4 (595,28 x 841,89 pt).",
            "snippet": "MediaBox",
        })

    return "\n".join(pages_text), findings


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Verificador de sinais de texto gerado por IA, estilo visual (DOCX/PDF) e normas ABNT."
    )
    parser.add_argument("file", nargs="?", help="Caminho do arquivo (.md, .txt, .docx ou .pdf).")
    parser.add_argument("--text", help="Texto direto passado via linha de comando.")
    parser.add_argument("--abnt", action="store_true", help="Ativa verificações ABNT (A4, margens 3/3/2/2 cm e NBR 10520:2023).")
    args = parser.parse_args()

    extra_findings: list[dict] = []
    if args.text:
        content = args.text
        filename = "<argumento --text>"
    elif args.file:
        p = Path(args.file)
        if not p.exists():
            print(f"Erro: Arquivo não encontrado: {p}", file=sys.stderr)
            sys.exit(2)
        filename = str(p)
        suffix = p.suffix.lower()
        if suffix == ".docx":
            content, extra_findings = inspect_docx(p, check_abnt=args.abnt)
        elif suffix == ".pdf":
            content, extra_findings = inspect_pdf(p, check_abnt=args.abnt)
        else:
            content = p.read_text(encoding="utf-8", errors="ignore")
    else:
        if not sys.stdin.isatty():
            content = sys.stdin.read()
            filename = "<stdin>"
        else:
            parser.print_help()
            sys.exit(0)

    findings = extra_findings + analyze_text(content, filename, check_abnt=args.abnt)

    print("=" * 65)
    print(f"Relatório Anti-Slop (human-writer) - Alvo: {filename}")
    print("=" * 65)

    if not findings:
        print("✓ Nenhum sinal de texto de IA, cor chamativa ou desvio detectado!")
        sys.exit(0)

    print(f"Atenção: Encontrados {len(findings)} pontos de atenção:\n")
    for f in findings:
        loc = f"Página/Linha {f['line']:03d}" if f["line"] else "Documento"
        print(f"  [{loc}] [{f['type']}]")
        print(f"    Detectado : \"{f['match']}\"")
        print(f"    Orientação: {f['advice']}")
        print(f"    Trecho    : {f['snippet']}")
        print("  " + "-" * 60)

    print(f"\nResumo: {len(findings)} desvios identificados.")
    sys.exit(1)


if __name__ == "__main__":
    main()
