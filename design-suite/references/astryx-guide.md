# Astryx Design System Guide (`meta/astryx`)

Sistema de design open-source desenvolvido pela Meta para **React 19+**, desenvolvido internamente por 8 anos e construído de ponta a ponta com **StyleX** e arquitetura pensada para agentes autônomos de IA e desenvolvedores.

---

## 1. Pilares de Arquitetura

### A. Zero Lock-in & Atomic CSS sem Plugins Obrigatórios
- **CSS Pré-compilado**: Os componentes já distribuem CSS atômico gerado pelo StyleX envolto em camadas CSS (`@layer astryx-base`), eliminando a necessidade de configurar bundlers ou plugins de compilação apenas para consumir a biblioteca.
- **Interoperabilidade Total**:
  - `xstyle`: aceita regras de estilo tipadas com StyleX (`stylex.create()`).
  - `className`: aceita classes padrão de Tailwind CSS, CSS Modules ou CSS puro.

### B. Theming por Variáveis CSS nativas (Zero Re-render)
- A troca de tema e ativação de Dark Mode ocorrem no nível de cascata CSS via propriedades customizadas (`var(--color-...)` / `var(--spacing-...)`).
- Não utiliza Context Providers pesados para aplicar temas, evitando re-renderização da árvore React durante trocas de modo claro/escuro.

### C. Feito para Agentes e CI (`agent-ready`)
- Todos os comandos da CLI rodam sem prompts interativos (non-blocking).
- Gera automaticamente arquivos de contexto estruturados (`AGENTS.md` / `CLAUDE.md`) no projeto com contratos de componentes e tokens.

---

## 2. CLI de Orquestração (`@astryxdesign/cli`)

### Comandos Essenciais

```bash
# 1. Inicializar o design system e gerar documentação para agentes
npx @astryxdesign/cli init

# 2. Ejetar código-fonte de um componente no workspace para customização profunda
npx @astryxdesign/cli swizzle Button
npx @astryxdesign/cli swizzle Card

# 3. Adicionar temas de marca oficiais
npx @astryxdesign/cli theme add @astryxdesign/theme-neutral

# 4. Relatório de conformidade e lacunas de design
npx @astryxdesign/cli audit
```

---

## 3. Instalação e Uso Rápido

### Instalação de Pacotes

```bash
npm install @astryxdesign/core @astryxdesign/theme-neutral @stylexjs/stylex
npm install -D @astryxdesign/cli
```

### Exemplo de Aplicação (React 19+)

```tsx
import '@astryxdesign/core/astryx.css';
import '@astryxdesign/theme-neutral/theme.css';

import { Button, Card, Stack, Heading, Text } from '@astryxdesign/core';

export function DashboardHeader() {
  return (
    <Card elevation="sm">
      <Stack gap="md" align="start">
        <Heading level={2}>Visão Geral</Heading>
        <Text variant="subtle">Métricas consolidadas do ecossistema.</Text>
        <Button variant="primary" size="md">
          Atualizar Dados
        </Button>
      </Stack>
    </Card>
  );
}
```

---

## 4. Integração no `design-suite`

| Módulo | Papel no Ecossistema |
|---|---|
| **Astryx (`meta/astryx`)** | Componentes acessíveis de alta escala (150+), CSS atômico via StyleX, swizzle CLI e theming por CSS vars |
| **Taste-Skill** | Direção de arte editorial, proporções assimétricas e eliminação de clichês visuais de IA |
| **Transitions.dev** | Tokens de motion acelerados por GPU (`transform`, `opacity`) e 43+ transições de microinteração |
| **React Bits** | Efeitos interativos, fundos generativos (`Aurora`, `Beams`) e tipografia dinâmica (`BlurText`) |
