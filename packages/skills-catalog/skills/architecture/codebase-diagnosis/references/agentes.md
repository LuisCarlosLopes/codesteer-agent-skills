# Prontidão para agentes de IA

Critérios AG-01 a AG-09. Fatos de ferramenta conferidos em 30/12/2026; eles mudam rápido, então confirme na doc antes de citar uma versão no relatório.

## Sumário

1. O que a evidência sustenta
2. Como avaliar cada critério
3. Quem lê qual arquivo
4. Defeitos silenciosos
5. Modelo de AGENTS.md para a correção

## 1. O que a evidência sustenta

Use esta tabela para calibrar severidade e para não prometer ao time um ganho que ninguém mediu.

| Prática | Evidência | O que dizer no relatório |
| --- | --- | --- |
| Ambiente que sobe e testa a partir de um clone | Forte: montagem automática de ambiente chega a no máximo 37,7% ([2512.06915](https://arxiv.org/abs/2512.06915)) | É o maior gargalo. Prioridade alta |
| Regra verificada por ferramenta, com erro localizado | Forte: cumprimento de 67% para 88% ([2603.00822](https://arxiv.org/abs/2603.00822)) | Regra crítica só em texto é falha |
| Dizer quais testes rodar | Moderada: suíte certa reduz regressão silenciosa de 18,8% para 4,8% ([NeurIPS 2026](https://neurips.cc/virtual/2026/171452)) | Cobre o comando de teste focado |
| Instruções corretas | Moderada: 23% dos repositórios citam elemento inexistente ([2606.09090](https://arxiv.org/abs/2606.09090)); doc errada prejudica mais que doc ausente ([2404.03114](https://arxiv.org/abs/2404.03114)) | Instrução errada pesa mais que instrução faltando |
| Ter AGENTS.md ou CLAUDE.md | Nula para acerto ([2602.11988](https://arxiv.org/abs/2602.11988)); mista para custo | Recomende pelo que ele permite (comando, armadilha, limite), não como garantia de acerto |
| Menos de 200 linhas | Nula para obediência até 500 linhas ([2605.10039](https://arxiv.org/abs/2605.10039)); vale por custo de contexto | Severidade baixa |
| Árvore de pastas no arquivo | Nula para navegação (mesmo estudo da ETH) | Sugira remover, sem alarme |
| Ter skills, plugin LSP, "faça TDD" | Nula em engenharia de software | Não pontue a presença nem cobre a ausência |

## 2. Como avaliar cada critério

**AG-01 Comandos de verificação.** Procure nas instruções o comando exato de teste, lint, tipos e **um teste isolado**. Confira se cada um existe no manifesto. Se a suíte completa é lenta, as instruções devem avisar e dar o subconjunto rápido (referência da Anthropic: cerca de 2 minutos).

**AG-02 Arquivo de instruções alcançável.** `AGENTS.md` na raiz, versionado e não ignorado pelo git. Se o time usa Claude Code e existe `CLAUDE.md`, ele precisa importar com `@AGENTS.md` ou ser link simbólico. Só `CLAUDE.md` deixa Codex e Antigravity sem instruções. Ausência total: severidade média; alta se também não há README nem docs.

**AG-03 Instruções corretas.** Parta de `comandos_nao_declarados` e `caminhos_inexistentes`. Abra cada caso: caminho gerado no build, exemplo ou alvo futuro não é erro. Depois compare o que o texto afirma sobre camadas e regras com o código e com os outros documentos. Contradição entre arquivos conta como erro, porque o agente escolhe um dos lados sem avisar.

**AG-04 Conteúdo específico e enxuto.** Para cada linha pergunte: um agente competente erraria sem ela? Marque conselho genérico ("código limpo", "siga boas práticas"), regra de estilo que o linter cobre, cópia de código, árvore de pastas, ritual ("pense passo a passo") e leitura obrigatória de vários documentos antes de qualquer edição. Limites rígidos: 24.000 bytes por arquivo (Antigravity trunca) e 32 KiB na soma da cadeia (Codex corta os mais profundos).

**AG-05 Regra sem exceção tem imposição.** Liste cada "nunca", "sempre", "proibido". Para cada uma procure o par executável: lint, teste de arquitetura, hook, `permissions.deny`, CI, proteção de branch. Sem par é falha média; alta se envolve segredo, dado de produção ou deploy.

**AG-06 Limites, armadilhas e definição de pronto.** Verifique se o arquivo diz o que não tocar, quando perguntar antes (migração, contrato público, dependência nova), quais arquivos são gerados e como regenerá-los, onde o código engana, e o que precisa estar verde para a tarefa acabar. Cada regra deve trazer o motivo.

**AG-07 Conhecimento que não está no código.** Decisões com o porquê, regras de domínio, bibliotecas internas ou novas demais para o modelo conhecer. Link para Notion, Confluence ou Slack como única fonte de uma regra é falha: o agente não chega lá.

**AG-08 Instrução e verificação por pacote.** Só em monorepo. O pacote com stack ou comando próprio tem instruções próprias? Dá para testar só ele? Regra crítica fica na raiz, porque o Antigravity não carrega `AGENTS.md` de subpasta. `.claude/settings.json` também não é herdado por quem abre a sessão numa subpasta.

**AG-09 Configuração de agente passa por revisão.** Instruções, regras, hooks, MCP e CI cobertos por `CODEOWNERS` ou revisão obrigatória. Quem altera a regra não deve aprovar a própria mudança. Proteção de branch não aparece nos arquivos: sem acesso à API do provedor, marque `nao_verificado`.

## 3. Quem lê qual arquivo

| Ferramenta | AGENTS.md | CLAUDE.md | Próprio |
| --- | --- | --- | --- |
| Claude Code ≥ 2.1.277 | Só se não houver `CLAUDE.md` na pasta ou acima | Sim | `.claude/rules/*.md` |
| Codex | Sim | Não | `AGENTS.override.md` |
| Grok Build (ex-Cursor), desktop e terminal `grok` | Sim | Sim | `.cursor/rules/*.mdc`, `.grok/rules/*.md` |
| Copilot em nuvem, CLI e code review | Sim | Sim (nuvem: só na raiz) | `.github/copilot-instructions.md` |
| Copilot Chat fora do VS Code | Não listado | Não listado | `.github/copilot-instructions.md` |
| Antigravity | Sim, só da raiz para cima | Não | `GEMINI.md`, `.agents/rules/*.md` |
| Gemini CLI | Só com `context.fileName` | Não | `GEMINI.md` |
| Devin, Factory, Amp, Kiro, Junie, Zed, OpenCode | Sim | Varia | Varia |

Fontes: [Claude Code](https://code.claude.com/docs/en/memory), [Codex](https://learn.chatgpt.com/docs/agent-configuration/agents-md), [Grok Build](https://docs.grok.com/build/features/project-rules), [Copilot](https://docs.github.com/en/copilot/reference/custom-instructions-support), [Antigravity](https://antigravity.google/docs/rules), [Gemini CLI](https://geminicli.com/docs/cli/gemini-md/), [padrão](https://agents.md/).

Pergunte quais ferramentas o time usa antes de cobrar portabilidade. Sem resposta, trate `AGENTS.md` na raiz como o padrão e registre a suposição.

## 4. Defeitos silenciosos

São os achados de maior valor: a configuração parece funcionar e não funciona.

- `CLAUDE.md` e `AGENTS.md` com conteúdo diferente e sem import: o Claude Code ignora o segundo.
- `CLAUDE.md` que diz em prosa "leia o AGENTS.md": só é lido se o agente decidir abrir.
- `.claudeignore`: não tem efeito. O que bloqueia é `Read(...)` em `permissions.deny`.
- `Read(./.env)` cobre só a pasta atual; `Read(.env)` cobre qualquer profundidade; `.env.production` pede regra própria.
- `Write(caminho)`, `Grep(caminho)` e `Glob(caminho)` em `deny`: aceitos sem erro e sem efeito.
- Hook `Stop` ou `PreToolUse` que sai com código 1: não bloqueia no Claude Code. Precisa de `exit 2` e mensagem em stderr.
- Hook de segurança que falha ou expira libera a ação, salvo `onFailure: "block"` (Claude) ou `failClosed: true` (Grok Build).
- `.cursorignore` não impede leitura por terminal nem por MCP.
- `.md` em `.cursor/rules/` é ignorado no app; precisa ser `.mdc` com frontmatter.
- `.agents/rules/*.md` sem `trigger` válido é descartado pelo Antigravity.
- `.cursorrules` ou `.windsurfrules` esquecido encobre o `AGENTS.md` no Zed.
- CI com `|| true`, `continue-on-error` ou `--passWithNoTests`: o check fica verde sem checar.

## 5. Modelo de AGENTS.md para a correção

Quando a correção for criar ou reescrever o arquivo, ponha no campo `exemplo` uma versão preenchida com os comandos e fatos **reais** do repositório. Não entregue o esqueleto vazio: arquivo genérico não ajuda o agente.

```markdown
# <projeto>

<Uma frase: o que o sistema faz e para quem.>

## Comandos
- Preparar: `<comando único>`
- Verificar tudo (o mesmo do CI): `<comando>`
- Um teste: `<comando com caminho de exemplo real>`

## Regras que o código não mostra
- <Fronteira entre camadas>, porque <motivo>. Verificada por `<ferramenta>`.
- <Armadilha: padrão antigo que ainda aparece mas não deve ser copiado>.
- `<arquivo gerado>` sai de `<fonte>`; regenere com `<comando>`.

## Pergunte antes
- Migração de banco, contrato público de API, dependência nova.

## Nunca
- Ler ou commitar credencial. Bloqueado por `<deny/hook/CI>`.

## Pronto quando
- `<comando de verificação>` passa e o PR descreve como foi testado.

## Onde aprofundar
- Mudou o schema? Leia `<doc>`. Vai fazer deploy? Leia `<doc>`.
```

Para o Claude Code, crie um `CLAUDE.md` com a linha `@AGENTS.md` só se o time precisar de instruções exclusivas dele ou usar versão anterior à 2.1.277.
