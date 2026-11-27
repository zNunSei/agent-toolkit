# Fluxo de publicação e gate de aprovação

Checklist de 6 etapas antes de enviar qualquer vídeo para redes sociais.

## 1. Sequência obrigatória

1. **Inspeção técnica**: execute `check_short_video.py <video.mp4> --platform all --json` para garantir proporção `9:16`, áudio válido e duração dentro do limite.
2. **Metadados nativos**: gere título/legenda separados para TikTok, Reels e Shorts.
3. **Privacidade e divulgação**: defina visibilidade (`public`, `unlisted`, `private`) e marque divulgação de conteúdo sintético/IA quando gerado ou dublado por IA.
4. **Gate de aprovação**: apresente ao usuário o resumo (arquivo, duração, plataformas, legendas e privacidade) e aguarde confirmação explícita antes de publicar.
5. **Envio**: publique pelo conector disponível (API oficial YouTube Data / Instagram Graph / TikTok Content Posting, conector MCP como SocialClaw, ou exportação para fila manual em CSV/planilha).
6. **Confirmação**: retorne os links publicados ou o status do agendamento.
