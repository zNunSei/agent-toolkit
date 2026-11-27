# Higiene de Evidências, PoC e Redação de Dados Sensíveis

Inspirado no protocolo de *Evidence Hygiene* do `elementalsouls/Claude-BugHunter`.

---

## 1. Princípio Fundamental de Higiene

Nenhum arquivo de teste, fixture, log, dump de rede ou reprodução de erro pode ser commitado ou compartilhado com dados reais de usuários, credenciais ativas ou infraestrutura interna desprotegida.

## 2. Protocolo de Redação Obrigatório

Ao capturar ou registrar saídas de terminal, curl, HAR ou requisições HTTP:

| Tipo de Dado | O que Redigir | Formato de Substituição |
|---|---|---|
| **Tokens & Sessões** | Cabeçalhos `Authorization: Bearer ...`, cookies de sessão (`PHPSESSID`, `connect.sid`, `jwt`) | `Authorization: Bearer [REDACTED_TOKEN]` |
| **Credenciais** | Senhas, chaves de API, secrets de webhooks | `api_key: "[REDACTED_API_KEY]"` |
| **PII (Dados Pessoais)** | Nomes reais, CPFs, e-mails de clientes, telefones | `user_test_01@example.com`, `000.000.000-00` |
| **Infraestrutura Interna** | IPs de rede interna (`10.x.x.x`, `192.168.x.x`), hosts de VPN, domínios de staging não públicos | `internal-host.local`, `10.0.0.X` |

## 3. Validação de Provas de Conceito (PoC)

Antes de considerar um bug ou vulnerabilidade válido:
1. **Reprodução Hermética:** A falha deve ser demonstrável em um teste automatizado ou script isolado sem depender de estado residual ou variáveis externas desconhecidas.
2. **Setup Mínimo:** Especificar o menor conjunto de dados para recriar o problema.
3. **Sem Especulação:** Se a reprodução exige "analisar o código mais a fundo sem saber se o fluxo acontece", a hipótese é descartada (*Kill Gate*).
