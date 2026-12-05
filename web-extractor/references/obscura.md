# Obscura CLI (`web-extractor`)

O Obscura é um navegador headless em Rust com V8 embutido e renderização própria (`taffy` e `tiny-skia`), instalado como CLI portátil em `C:\Projetos\tools\bin\obscura\`. Ele complementa o `agent-reach` em páginas que dependem de JavaScript ou renderização no cliente.

## Quando usar

Use o Obscura CLI para páginas SPA (React, Vue, Angular), extração limpa em Markdown (`--dump markdown --quiet`), coleta paralela de múltiplas URLs (`scrape`), listagem de sub-recursos (`--dump assets`) e capturas PNG/PDF de servidores locais (`--allow-private-network`).

O `agent-reach` continua sendo o canal principal para as 14 plataformas sociais suportadas (YouTube, GitHub, Reddit, X, etc.), enquanto o subagente `browser` atende fluxos interativos em sites autenticados ou ações visuais no navegador do usuário.

## Comandos principais

```powershell
# Extrair Markdown limpo após carregar JavaScript e rede ociosa
obscura fetch https://example.com --wait-until networkidle0 --dump markdown --quiet

# Aguardar seletor específico e avaliar expressão JS
obscura fetch https://example.com --selector "main" --eval "document.title"

# Coletar múltiplas URLs em paralelo (JSON)
obscura scrape https://example.com https://news.ycombinator.com --concurrency 10 --format json --quiet

# Capturar screenshot PNG de servidor local (desbloqueando rede privada)
obscura fetch http://127.0.0.1:3000 --allow-private-network --screenshot "$env:TEMP\preview.png" --quiet
```

## Segurança e limitações

O bootstrap instala apenas a variante padrão sem stealth (`obscura-x86_64-windows.zip`). Nunca use a ferramenta para burlar CAPTCHAs, desafios anti-bot ou controles de acesso.

Acessos a `localhost` e IPs privados são bloqueados por padrão contra SSRF; libere apenas quando necessário com `--allow-private-network`. Páginas não confiáveis rodam no mesmo processo V8 sem sandbox de sistema operacional contra exploits, portanto use o Obscura para documentação, pesquisa e servidores locais, evitando alvos hostis em escala sem container ou VM.

No Windows, o cliente HTTPS ignora o repositório de certificados do sistema (issue `#1695`, podendo falhar atrás de proxies corporativos com inspeção TLS) e não há suporte a WebGL no binário.

## Instalação e manutenção

A instalação e a atualização são gerenciadas por `C:\Projetos\tools\setup-tools.ps1` com validação SHA256. Siga o protocolo CLI-First (`obscura fetch`, `obscura scrape`, `obscura serve`) e não registre `obscura mcp` no Antigravity para evitar sobrecarga de tokens no prompt do sistema.
