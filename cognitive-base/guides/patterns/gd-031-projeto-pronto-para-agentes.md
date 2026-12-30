---
id: gd-031
type: how-to
title: Projeto pronto para agentes de IA — guia de boas práticas
status: draft
created: "2026-12-30"
updated: "2026-12-30"
author: "@luiscarloslopesjr"
links:
  - id: gd-001
    rel: related-to
  - id: dec-002
    rel: related-to
  - id: dec-005
    rel: related-to
  - id: sys-001
    rel: related-to
tags: [agentes, agents-md, claude-md, arquitetura, seguranca, testes, boas-praticas]
source: greenfield
migration_status: ""
meta:
  pesquisa_fechada_em: "2026-12-30"
  skill: codebase-diagnosis
---

# Projeto pronto para agentes de IA — guia de boas práticas

## Contexto

Este guia diz o que um repositório precisa ter para que um agente de código (Claude Code, Codex, Grok Build, Copilot, Antigravity) trabalhe nele com segurança e pouca supervisão. Ele reúne a documentação dos fornecedores e os estudos publicados até 30/12/2026. A skill `codebase-diagnosis`, do catálogo descrito em [[sys-001-skills-catalog]], mede um repositório contra estes mesmos critérios e gera o relatório para o time.

A conclusão da pesquisa cabe em uma frase: **o que faz um agente trabalhar bem é poder montar o ambiente, conferir o próprio trabalho e não conseguir causar dano.** O arquivo de instruções ajuda, mas não substitui nenhuma das três coisas.

### O que tem evidência e o que é recomendação

| Prática | O que se sabe |
| --- | --- |
| Ambiente que sobe a partir de um clone | É o maior gargalo medido: a montagem automática chega a no máximo 37,7% ([Multi-Docker-Eval](https://arxiv.org/abs/2512.06915)) |
| Regra verificada por ferramenta | Em um experimento, o cumprimento subiu de 67% para 88% ([ContextCov](https://arxiv.org/abs/2603.00822)) |
| Credencial fora do repositório | Commits assistidos por Claude Code vazam segredo em 3,2% dos casos, contra 1,5% da média do GitHub público ([GitGuardian](https://blog.gitguardian.com/the-state-of-secrets-sprawl-2026/)) |
| Rodar os testes ligados à mudança | Em um experimento, a regressão silenciosa caiu de 18,8% para 4,8% ([NeurIPS 2026](https://neurips.cc/virtual/2026/171452)) |
| Ter `AGENTS.md` ou `CLAUDE.md` | **Não aumentou a taxa de acerto** nos experimentos controlados ([ETH Zurich](https://arxiv.org/abs/2602.11988)). O efeito em custo varia de estudo para estudo |
| Teste unitário como camada obrigatória | Nenhum fornecedor exige. A equipe do Claude Code, se tiver de escolher um tipo, escolhe ponta a ponta ([Anthropic](https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/)) |

Vale ter `AGENTS.md`? Sim. É barato, os agentes seguem o que está escrito ali e é o único lugar para dizer o que o código não mostra. O que o guia não promete é que a existência do arquivo, sozinha, melhore o resultado.

## Estrutura obrigatória

Em ordem de retorno. Os números entre parênteses apontam a seção.

| Peça | Mínimo aceitável |
| --- | --- |
| Segurança (1) | Nenhuma credencial no git, barreira automática, agente com permissão mínima, CI que não entrega segredo a terceiros |
| Ambiente (2) | Um comando prepara, um comando verifica, versões travadas |
| Verificação (3) | Testes rápidos das regras do negócio, comando para um teste só, CI que falha de verdade |
| Instruções (4) | `AGENTS.md` na raiz com comandos, armadilhas e limites |
| Arquitetura (5) | Fronteiras declaradas em uma página e conferidas por ferramenta |

## Passo a passo

### 1. Segurança

Um agente lê tudo o que está na pasta, executa comandos com as permissões de quem o abriu e obedece a texto. Isso muda três premissas: segredo no repositório é segredo entregue, configuração de agente é código executável, e conteúdo de terceiros pode virar ordem.

**Credenciais**

- Nenhuma credencial em código, configuração, documentação ou fixture. Isso inclui `.mcp.json`, onde a varredura da GitGuardian achou mais de 24 mil segredos públicos.
- `.env*` no `.gitignore`, com exceção para `.env.example`, que traz os nomes e nunca os valores.
- Varredura de segredos no pre-commit **e** no CI, com o histórico completo. Ligue a push protection do GitHub.
- Vazou? Na ordem: gere a nova credencial, implante, revogue a antiga, confira os logs de uso, tire do código. Reescrever o histórico sem revogar não protege ninguém, e depois de revogar em geral não é necessário ([GitHub](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)).

**O agente na máquina do time**

- `permissions.deny` para leitura de segredos: `Read(.env)`, `Read(.env.*)`. `Read(./.env)` cobre só a pasta atual, e `.claudeignore` não tem efeito ([Anthropic](https://code.claude.com/docs/en/permissions)).
- Sem `bypassPermissions`, `Bash(*)` ou equivalente em configuração versionada. Libere comandos específicos, como `Bash(pnpm test:*)`.
- `deny` não é barreira completa: um script chamado pelo agente ainda lê o arquivo. Para o que é crítico, use sandbox e credencial de desenvolvimento com pouco alcance.
- Nada que baixe e execute código em hook de sessão, tarefa `folderOpen` ou `initializeCommand` de devcontainer. Foi assim que worms de 2026 persistiram em projetos.
- Servidor MCP com origem conhecida, versão exata e credencial por variável (`${TOKEN}`).

**O agente no CI**

- Nunca junte no mesmo job: texto ou código de qualquer pessoa, execução de comandos e segredo.
- `pull_request_target` não faz checkout do código do PR. Título e corpo de issue entram por `env:`, não por `${{ }}` dentro de `run:`.
- `permissions: contents: read` no topo do workflow e exceções por job. Publicação em `environment` protegido, com OIDC no lugar de token fixo.
- `claude -p` executa hooks e servidores MCP da pasta sem perguntar. Em código de terceiros, use `--bare`.

**Dependências**

- Lockfile versionado e instalação congelada no CI.
- Scripts de instalação bloqueados: npm 12, pnpm 10, Yarn e Bun atuais já fazem isso; em versões anteriores do npm e do pnpm, use `ignore-scripts=true`. Vale em dobro no job que publica.
- Espera de 3 a 7 dias para versão recém-publicada. Atenção à unidade: no pnpm, `minimumReleaseAge` é em minutos.
- Actions travadas pelo lockfile de workflows ou por SHA, com atualização automática ligada ([GitHub](https://docs.github.com/en/actions/reference/security/secure-use)).
- Pessoa confere todo pacote novo sugerido por agente. Modelos inventam nomes.

**A aplicação**

- Toda rota que lê ou muda dado verifica quem é e se pode, inclusive se o objeto pertence a quem pede.
- Entrada externa validada por esquema na borda; nunca concatenada em SQL, shell, HTML ou caminho.
- TLS verificado, debug desligado, CORS restrito e log sem senha, token ou CPF.

Neste repositório, a verificação de integridade e o scanner de skills cobrem parte disso para o conteúdo do catálogo ([[dec-005-integridade-supply-chain]]).

### 2. Ambiente

1. Um comando prepara tudo a partir de um clone limpo (`make setup`, `pnpm install`), inclusive banco e fila com dados de exemplo.
2. Um comando verifica tudo o que o CI verifica (`make check`, `pnpm verify`).
3. Versão da linguagem e das ferramentas em arquivo, lido também pelo CI e pelo Dockerfile.
4. Variáveis documentadas em `.env.example` e validadas na subida, com mensagem que diz qual faltou.

Teste assim: peça para alguém, ou para um agente em contêiner limpo, seguir só o README. Cada pergunta que surgir é uma lacuna.

### 3. Verificação

- **Testes que valem.** Rápidos, sem rede nem disco, das regras do negócio, rodando com um comando. A pasta `tests/` com o exemplo do framework não conta.
- **Primeiro onde dói.** Dinheiro, permissão, dados e os arquivos que mais mudam. Não pare o time para cobrir tudo: teste no que é novo ou alterado.
- **Um teste só.** O comando para rodar um arquivo ou caso está escrito. A verificação que o agente repete termina em cerca de 2 minutos; acima disso, a [Anthropic](https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start) recomenda um subconjunto mais rápido. No PR, até 10 minutos ([DORA](https://dora.dev/capabilities/continuous-integration/)).
- **Falha que ensina.** A mensagem diz o arquivo, a linha e como corrigir. Em um experimento, receber o local e o objetivo da correção dobrou o que o agente conseguiu reparar, de 45% para 93% ([Wynter, 2026](https://arxiv.org/abs/2611.29162)).
- **CI que falha de verdade.** Sem `|| true`, `continue-on-error` ou `--passWithNoTests`. O check é obrigatório na proteção da branch.
- **Agente não se aprova.** Os arquivos de teste, CI, hooks e instruções têm dono no `CODEOWNERS`. Um agente pressionado a passar no teste pode apagar o teste.

Mandar "faça TDD" no arquivo de instruções não trouxe ganho nos estudos. Dizer **quais** testes rodar, sim.

### 4. Instruções: `AGENTS.md` e `CLAUDE.md`

**Qual arquivo usar.** `AGENTS.md` na raiz é a escolha mais portátil. O Claude Code o lê desde a versão 2.1.277, mas **o ignora se existir um `CLAUDE.md`**. Se precisar dos dois, o `CLAUDE.md` contém a linha `@AGENTS.md` e só o que for exclusivo do Claude.

| Ferramenta | Lê `AGENTS.md` | Lê `CLAUDE.md` | Observação |
| --- | --- | --- | --- |
| Claude Code ≥ 2.1.277 | Se não houver `CLAUDE.md` | Sim | Regras por caminho em `.claude/rules/` |
| Codex | Sim | Não | Corta a soma dos arquivos em 32 KiB |
| Grok Build (o antigo Cursor) e terminal `grok` | Sim | Sim | `.cursor/rules/*.mdc` continua valendo no app |
| Copilot em nuvem, CLI e revisão | Sim | Sim | Chat fora do VS Code só lê `.github/copilot-instructions.md` |
| Antigravity | Sim | Não | Corta em 24.000 bytes; não carrega os de subpastas |
| Gemini CLI | Só com `context.fileName` | Não | Lê `GEMINI.md` |

**O que colocar.** Para cada linha, pergunte: um agente competente erraria sem ela?

1. Comandos exatos de preparar, verificar e rodar um teste só.
2. Regras que o código não mostra, com o motivo ("valores em centavos, porque a adquirente rejeita decimal").
3. Armadilhas: padrão antigo que ainda aparece, arquivo gerado, teste lento.
4. Limites: o que fazer sempre, o que perguntar antes, o que nunca fazer.
5. Definição de pronto.
6. Ponteiros com condição: "mudou o schema? leia `docs/migrations.md`".

**O que deixar de fora.** Árvore de pastas, conselho genérico ("código limpo"), estilo que o linter cobre, cópia de código, segredo, caixa alta em série, "leia todos estes documentos antes". Os estudos não mostram ganho com visão geral do repositório, e arquivo gerado por `/init` sem revisão perde para o escrito por pessoas.

**Tamanho.** A Anthropic pede menos de 200 linhas; a OpenAI usa cerca de 100, como índice para `docs/`. O motivo sustentado é custo de contexto, não obediência.

**Regra sem exceção não fica só no texto.** Se nunca pode acontecer, vira lint, teste, hook, `deny` ou proteção de branch. No Claude Code, hook que bloqueia sai com código 2; com código 1 ele não bloqueia.

**Manutenção.** Documentação errada prejudicou os modelos mais do que documentação ausente ([estudo de 2024](https://arxiv.org/abs/2404.03114)), e 23% dos repositórios analisados citavam, no arquivo de instruções, código que não existe mais ([Context Rot](https://arxiv.org/abs/2606.09090)). Trate o arquivo como código: tem dono, passa por revisão e uma checagem no CI confere se os caminhos e comandos existem.

Modelo para preencher com fatos do projeto:

```markdown
# <projeto>

<Uma frase: o que o sistema faz e para quem.>

## Comandos
- Preparar: `<comando>`
- Verificar tudo (o mesmo do CI): `<comando>`
- Um teste: `<comando com caminho real>`

## Regras que o código não mostra
- <Regra>, porque <motivo>. Verificada por `<ferramenta>`.
- `<arquivo gerado>` sai de `<fonte>`; regenere com `<comando>`.

## Pergunte antes
- Migração de banco, contrato público, dependência nova.

## Nunca
- Ler ou commitar credencial. Bloqueado por `<deny, hook ou CI>`.

## Pronto quando
- `<comando de verificação>` passa e o PR diz como foi testado.
```

### 5. Arquitetura

- **Declare o estilo em uma página**: componentes, direção das dependências, invariantes e o que é proibido. Decisões com o porquê viram ADR curto. É a régua que o agente e o diagnóstico usam.
- **Não existe estilo obrigatório.** Camadas, hexagonal, monólito modular ou o padrão do framework servem, se o código os respeitar. O erro é declarar um e praticar outro.
- **Fronteira conferida por ferramenta**: dependency-cruiser, import-linter, ArchUnit, Deptrac. Em um benchmark, 13% das saídas de agentes passaram no teste e estavam estruturalmente erradas ([Needle in the Repo](https://arxiv.org/abs/2603.27745)). Em código com violações, congele as atuais e bloqueie as novas.
- **Sem ciclos entre módulos**, e uma regra de negócio em um lugar só. Agentes copiam mais do que pessoas.
- **Erro nunca é engolido.** Em cinco sistemas distribuídos, 92% das falhas catastróficas vieram de erro mal tratado ([OSDI 2014](https://www.eecg.utoronto.ca/~stumm/Papers/Yuan-OSDI-14.pdf)). Defina onde se trata, onde se propaga e o que se registra.
- **Priorize pelo que muda.** Arquivo grande que ninguém toca pode esperar. O que concentra mudança e responsabilidade vem primeiro, com teste antes da extração.

### 6. Por onde começar em um projeto existente

| Prazo | O que fazer | Resultado |
| --- | --- | --- |
| Primeiro dia | Varrer segredos, revogar o que aparecer, revisar hooks, MCP e permissões, corrigir comandos errados nas instruções | O risco grave para |
| Primeira semana | Comando único de setup e de verificação, lockfile, CI obrigatório com testes, `AGENTS.md` enxuto | O agente consegue conferir o que fez |
| Primeiro mês | Testes nos fluxos críticos e nos arquivos que mais mudam, regra de fronteira com linha de base, cada "nunca" com a sua trava | A qualidade para de cair |
| Contínuo | Cada erro repetido do agente vira uma regra, um teste ou uma trava. Regra que não muda o comportamento sai | O arquivo não incha |

## Checklist

**Segurança**

- [ ] Nenhuma credencial na versão atual nem no histórico sem revogação
- [ ] Varredura de segredos no pre-commit e no CI
- [ ] Leitura de `.env` bloqueada para o agente; sem permissão ampla versionada
- [ ] Nenhum hook, tarefa ou MCP que baixe código sem revisão
- [ ] CI sem segredo em job que lê código ou texto de terceiros
- [ ] Rotas sensíveis com autenticação e checagem de dono

**Ambiente e verificação**

- [ ] Um comando prepara e outro verifica, iguais aos do CI
- [ ] Versões e dependências travadas
- [ ] Testes nas regras do negócio e nos arquivos que mais mudam
- [ ] Comando para rodar um teste só, escrito nas instruções
- [ ] CI obrigatório, sem passo que ignora falha

**Instruções**

- [ ] `AGENTS.md` na raiz; `CLAUDE.md`, se existir, importa com `@AGENTS.md`
- [ ] Todo comando e caminho citado existe
- [ ] Limites, armadilhas e definição de pronto escritos
- [ ] Cada "nunca" tem uma trava executável
- [ ] Arquivos de instrução, hooks e CI com dono no `CODEOWNERS`

**Arquitetura**

- [ ] Estilo e direção das dependências em uma página que bate com o código
- [ ] Fronteiras verificadas por ferramenta no CI
- [ ] Sem ciclos entre módulos e sem erro engolido em fluxo crítico

## Limites deste guia

- Quase todos os estudos usam repositórios abertos, sobretudo em Python, e medem "o teste passou". Pouco se sabe sobre código proprietário grande, segurança e manutenção.
- Nenhuma nota de "prontidão para agentes" encontrada foi validada contra resultado de agente. Use os critérios para decidir o que corrigir, não para comparar times.
- Limites numéricos (linhas por arquivo, complexidade, cobertura) são convenção. As próprias ferramentas divergem: 300, 600, 750 ou 1000 linhas por arquivo.
- Versões e nomes de produto mudam rápido. Confira a documentação antes de aplicar uma regra específica de ferramenta.

## Notas Relacionadas

- [[gd-001-visao-geral-arquitetura]] — exemplo, neste repositório, do mapa de arquitetura que a seção 5 pede
- [[dec-002-formato-canonico-skill]] — formato da skill que automatiza este guia
- [[dec-005-integridade-supply-chain]] — controles de cadeia de suprimentos já adotados aqui

## Histórico

| Versão | Data | Autor | Descrição |
| ------ | ---- | ----- | --------- |
| 1.0.0 | 2026-12-30 | @luiscarloslopesjr | Criação, a partir de pesquisa em fontes de fornecedores e estudos |
