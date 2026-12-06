---
name: log-papercut
description: Registra papercuts (atritos recorrentes corrigíveis no repositório, plugin ou skill) em `.memory-bank/papercuts.md` sem interromper a tarefa atual. Use when you work around confusing setup, unstable repo scripts, misleading errors, stale generated files, wrong skill or plugin instructions, or recurring gotchas — or when the user asks to log a papercut, record friction, triage, deduplicate, or resolve papercuts. Do NOT use for one-off sandbox or environment failures, your own command typos, transient network flakes, local corrupted state you caused, product bugs to fix inline, read-only review without write consent, or entries that contain secrets or PII.
license: Apache-2.0
compatibility: "Minimum agent tier: 1. Requires terminal: yes. Network access: no. Script execution: yes."
metadata:
  version: 1.0.0
  author: "@luiscarloslopesjr"
  category: architecture
  min-agent-tier: "1"
  requires-terminal: "true"
  sandbox-network: "false"
  sandbox-allow-exec: "true"
---

# log-papercut

Um papercut é um atrito pequeno e recorrente que não bloqueia a tarefa, mas faz perder tempo. Registre o atrito no momento em que ele acontece (ou de forma discreta logo após contorná-lo) e volte imediatamente para a tarefa original.

O registro padronizado mostra ao time dono do repositório, do plugin ou da skill onde corrigir.

## Arquivo de registro

- **Caminho padrão:** `.memory-bank/papercuts.md`, a partir da raiz do repositório.
- **Compatibilidade legada:** se `.memory-bank/papercuts.md` não existir, mas `.memory-bank/pappercut.md` existir no repositório, use o arquivo legado para não fragmentar o histórico.
- Se nenhum dos dois existir, crie `.memory-bank/papercuts.md` com este conteúdo:

```markdown
# Papercuts

Atritos recorrentes do repositório e dos plugins. Formato: ver skill `log-papercut`.

## Open

## Resolved
```

- *Dica para times grandes:* para evitar conflitos de merge em linhas adjacentes no Git, adicione `.memory-bank/papercuts.md merge=union` ao `.gitattributes` do projeto.

## Política de Git e transparência

- **Tarefa normal em repositório Git:** apenas edite o arquivo de registro no working tree. Não crie um commit separado e não altere o escopo de um PR sem o usuário pedir. Ao final da resposta, avise em uma linha discreta: *"Papercut registrado em `.memory-bank/papercuts.md`."* (ou o caminho legado, se aplicável).
- **Tarefa somente leitura** (review, auditoria, plan mode, pergunta pura) **ou fora de um repositório Git:** não escreva em disco. Apenas mencione o papercut brevemente ao final da resposta e ofereça registrar se o usuário quiser.

## Teste de duas perguntas

Registre o atrito só se as duas respostas forem "sim":

1. **Outra pessoa teria o mesmo atrito?** Outro dev ou agente, num checkout limpo, encontraria o mesmo problema.
2. **Uma mudança no repositório, no plugin ou na skill corrige o atrito?** Uma mudança em código, config, script, documentação, skill ou plugin evitaria ou reduziria o problema.

Se uma resposta for "não", siga com a tarefa e não registre. Pergunte sempre: *"o problema é do repositório/plugin ou do meu ambiente?"* Só o primeiro caso é papercut.

## Não registre

- Falhas do seu ambiente: erro de sandbox, permissão negada, rede bloqueada, ferramenta de sistema ausente.
- Erros do seu próprio comando: variável reservada, glob sem aspas, sintaxe de shell errada.
- Instabilidade passageira: o comando funcionou na nova tentativa e não há causa no repositório.
- Estado local que você corrompeu: `node_modules` parcial, porta presa, cache sujo.
- Limitação de ferramenta de terceiro que o repositório não muda. Exceção: registre o contorno, se ele vale documentar.
- Bug de produto ou de lógica. Corrija agora ou trate como trabalho normal.
- O que você fez na tarefa. Isso vai no resumo da tarefa.
- Segredos, credenciais, dados pessoais, payloads de cliente ou caminhos sensíveis (como `/Users/<nome>/...`, URLs internas privadas ou nomes de clientes). Este arquivo vai para o Git.

## Como registrar

Prefira o script auxiliar `scripts/log-papercut.py` (relativo à pasta desta skill) para evitar erros de formato, data e inserção. Se não puder rodar Python, use o fluxo manual abaixo.

### Fluxo com o script auxiliar (preferencial)

1. Busque duplicatas pelo **termo técnico âncora** (comando, variável, flag, arquivo ou skill):
   ```bash
   python3 "<caminho-da-skill>/scripts/log-papercut.py" search "<termo-ancora>" --repo .
   ```
2. **Se achar entrada equivalente em `[Open]`**, acrescente `+visto` na linha retornada (`L<N>`):
   ```bash
   python3 "<caminho-da-skill>/scripts/log-papercut.py" seen --line <N> --agent "<agente>" --repo .
   ```
3. **Se achar apenas em `[Resolved]`** (regressão) **ou não achar nada**, adicione uma nova entrada (use `--regression` se for regressão):
   ```bash
   python3 "<caminho-da-skill>/scripts/log-papercut.py" add \
     --agent "<agente>" \
     --origin "<origem>" \
     --friction "<atrito em uma frase>" \
     --fix "<menor correção útil em uma frase>" \
     --repo .
   ```
4. Volte para a tarefa original e avise discretamente ao final da resposta.

### Fluxo manual (fallback)

1. Verifique se `.memory-bank/papercuts.md` (ou o legado `.memory-bank/pappercut.md`) existe; se não, crie com o template inicial.
2. Busque entrada parecida pelo termo técnico âncora usando ferramenta de busca nativa ou `grep -n -i "<termo-ancora>" .memory-bank/papercuts.md`. **Não leia o arquivo inteiro**, pois ele cresce com o tempo.
3. **Se achar entrada aberta equivalente**, não crie outra. Acrescente ao final dessa linha: `` +visto `<YYYY-MM-DD>` `<agente>` ``.
4. **Se achar entrada equivalente já em `## Resolved`**, crie uma nova entrada em `## Open` sinalizando `(regressão)`.
5. **Se não achar**, adicione uma linha no **final da seção `## Open`** (logo antes da linha em branco de `## Resolved` — inserir no fim evita conflitos de merge em branches paralelos), neste formato exato:
   ```markdown
   - [ ] `<timestamp UTC>` — `<agente>` — `<origem>` — <atrito>. Correção: <menor correção útil>.
   ```
6. Volte para a tarefa original sem transformar o papercut em trabalho paralelo.

### Campos

- **timestamp UTC:** formato `YYYY-MM-DDTHH:MM:SSZ` (`date -u +%Y-%m-%dT%H:%M:%SZ`). Em `+visto` e `resolvido`, use data curta `YYYY-MM-DD` para manter as linhas legíveis.
- **agente:** identificador curto em minúsculas do agente em uso — ex.: `antigravity`, `claude`, `codex`, `gemini`, `kiro`, `opencode`, `cursor` ou `human`.
- **origem:**
  - `repo` se vem do repositório (ou `repo:<pacote>` em monorepos).
  - `plugin:<nome>@<versão>` se vem de um plugin instalado (use `plugin:<nome>` se a versão não estiver imediatamente visível — não perca tempo procurando).
  - `skill:<nome>` se vem de uma skill avulsa sem plugin.
- **atrito:** uma frase sem quebras de linha. Comece pelo problema, não pelo que você fazia.
- **correção:** uma frase sem quebras de linha com a menor mudança que resolve ou contorna.

### Exemplos

**Exemplo 1 — atrito do repositório (registrar):**
O `make test` falha porque o README não cita a variável `DB_URL`.
```markdown
- [ ] `2026-11-26T14:30:00Z` — `claude` — `repo` — `make test` falha sem `DB_URL`, e o README não cita a variável. Correção: documentar `DB_URL` no README e no `.env.example`.
```

**Exemplo 2 — atrito de plugin (registrar):**
A skill de deploy manda rodar um comando que não existe mais.
```markdown
- [ ] `2026-11-26T15:02:11Z` — `codex` — `plugin:pitwall-kit@1.4.0` — a skill `deploy` manda rodar `scl push`, que não existe; o comando atual é `scl publish`. Correção: atualizar o passo 3 da skill.
```

**Exemplo 3 — ambiente (não registrar):**
O `npm install` falhou com `EAI_AGAIN` e funcionou na segunda tentativa. É instabilidade de rede. Siga com a tarefa.

**Exemplo 4 — duplicata já aberta (`+visto`):**
Outro agente encontrou de novo o mesmo erro de `DB_URL` em uma nova sessão:
```markdown
- [ ] `2026-11-26T14:30:00Z` — `claude` — `repo` — `make test` falha sem `DB_URL`, e o README não cita a variável. Correção: documentar `DB_URL` no README e no `.env.example`. +visto `2026-12-06` `antigravity`
```

**Exemplo 5 — resolvido (`## Resolved`):**
Com commit no repositório ou encerramento sem commit local:
```markdown
- [x] `2026-11-26T14:30:00Z` — `claude` — `repo` — `make test` falha sem `DB_URL`, e o README não cita a variável. Correção: documentar `DB_URL` no README e no `.env.example`. +visto `2026-12-06` `antigravity` — resolvido 2026-12-06 `a1b2c3d`
- [x] `2026-11-26T15:02:11Z` — `codex` — `plugin:pitwall-kit@1.4.0` — a skill `deploy` manda rodar `scl push`, que não existe; o comando atual é `scl publish`. Correção: atualizar o passo 3 da skill. — resolvido 2026-12-06 encaminhado issue #42
```

## Revisar e resolver

Execute este fluxo apenas quando o usuário pedir.

### 1. Triagem (quando pedir para revisar, triar ou listar)

1. Rode `python3 "<caminho-da-skill>/scripts/log-papercut.py" stats --repo .` (ou inspecione `## Open`) para obter contagem e ranking por `+visto`.
2. Reaplique o **teste de duas perguntas** em cada entrada aberta e remova as que falharem (são ruído).
3. Junte entradas duplicadas na mais antiga preservando todas as marcas `+visto`.
4. Valide se cada entrada restante ainda se reproduz.
5. Ordene por prioridade (mais `+visto` e menor esforço) e **apresente o resumo ao usuário antes de editar código** — a menos que ele já tenha pedido para resolver diretamente.

### 2. Resolução (quando pedir para resolver ou corrigir)

1. Corrija primeiro os itens `repo` pequenos e seguros.
2. Para itens `plugin:*` ou `skill:*` externos ao repositório, não faça gambiarras locais: prepare o resumo/issue para o dono ou marque como encaminhado.
3. Mova cada item tratado para o final de `## Resolved` usando o script (`resolve --line <N> --note "<hash-curto|obsoleto|encaminhado ref>"`) ou manualmente marcando `[x]` e acrescentando ` — resolvido YYYY-MM-DD <nota>`.
4. Encaminhe bugs reais ou mudanças grandes para o fluxo normal de trabalho.

Não apague papercuts resolvidos só para encurtar o arquivo; o histórico mostra o que já foi corrigido e ajuda a detectar regressões.

## Ativação passiva recomendada (opcional)

Skills passivas costumam sub-disparar no meio de tarefas não relacionadas. Para aumentar o disparo automático nos repositórios do time, adicione uma linha curta no `AGENTS.md` ou `CLAUDE.md` do projeto:

> Ao contornar atritos recorrentes de setup, scripts, docs ou plugins, consulte a skill `log-papercut` e registre em `.memory-bank/papercuts.md` sem desviar da tarefa.
