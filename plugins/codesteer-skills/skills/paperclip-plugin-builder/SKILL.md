---
name: paperclip-plugin-builder
description: Crie, adapte, depure, teste e empacote plugins externos para Paperclip AI (paperclipai/paperclip). Use when o pedido envolve páginas React, widgets, abas, menus, ações, workers, conectores para agentes, webhooks, automações, APIs, persistência, recursos gerenciados, drivers do SDK ou migração entre versões do Paperclip. Do NOT use for instruções de agente sem código de servidor (prefira uma skill da empresa) ou integração de outro runtime de agente (avalie um adapter).
license: Apache-2.0
compatibility: "Minimum agent tier: 2. Requires terminal: yes. Network access: yes. Script execution: yes."
metadata:
  version: 0.1.0
  author: "@codesteer"
  category: architecture
  min-agent-tier: "2"
  requires-terminal: "true"
  sandbox-network: "true"
  sandbox-allow-exec: "true"
---


# Paperclip Plugin Builder

Entregue o fluxo solicitado funcionando de ponta a ponta no nível de acesso disponível. Para pedidos de desenvolvimento, implemente o pacote, execute os testes e gere os artefatos. Um projeto inicial só é ponto de partida. Se a pessoa pediu apenas análise, planejamento ou diagnóstico, respeite esse escopo. Escreva na língua do usuário.

## 1. Identifique o alvo

- Descubra a versão do servidor, frontend, CLI e SDK nas fontes disponíveis, lockfile ou `paperclipai plugin target` de um ambiente autorizado. Registre implantação, escopo por empresa, atores, integrações, efeitos e critérios de aceite. Não exija um servidor para começar um projeto local.
- Sem alvo conhecido, adote explicitamente `2026.1221.0`, API v1, autogerido para desenvolvimento. É uma referência congelada. Não a apresente como a última versão. Confirme a política de instalação da distribuição antes de prometer instalação externa. Na Cloud gerenciada desta referência, a origem é restrita ao catálogo da imagem.
- Para versões diferentes, compare os contratos reais conforme [compatibilidade](references/compatibilidade.md). Avalie código do host e tipos da release antes de copiar uma API. Preserve estrutura, gerenciador e convenções se o plugin já existir. Pergunte apenas por decisões que alterem materialmente a implementação e não possam ser inferidas.
- Traduza cada requisito numa linha de rastreabilidade, internamente ou no README quando útil. Relacione tela/gatilho, handler, operação, permissão, empresa e ator, efeito e teste. Diferencie o código executado pelo servidor, a UI e as ferramentas disponibilizadas aos agentes.

## 2. Consulte só o necessário

Resolva `SKILL` como a pasta deste arquivo. Os recursos abaixo são locais. A habilidade funciona fora do projeto original da pesquisa.

| Tarefa | Onde consultar |
|---|---|
| Escolher mecanismo, arquitetura e superfícies | [Guia](references/guia.md), seções 1–4. Verifique tanto o esquema quanto o ponto de montagem do frontend |
| Identificar escopos, RPC e permissões | [Catálogo JSON](references/catalogo-paperclip.json), chaves `slots`, `rpc_capability`, `constantes` e `ctx`. Guia, seção 5 |
| Eventos, jobs, APIs, webhooks e SSE | Guia, seção 6 e [roteiro de implementação](references/implementacao.md) |
| Conectores, agentes, projetos, rotinas, skills, ambientes e workspaces | Guia, seção 7 e os exemplos oficiais vinculados na seção 10 |
| Segredos, empresa, configuração e ciclo de vida | Guia, seção 8 |
| Projeto de leitura, compilação, instalação e diagnóstico | [Radar](templates/radar/readme.md), [worker](templates/radar/src/worker.ts), [UI](templates/radar/src/ui/index.tsx) e [testes](templates/radar/tests/radar-test.mjs). Guia, seções 9 e 11 |
| Avaliar ou migrar | Guia, seções 12 e 13 e [compatibilidade](references/compatibilidade.md) |

Para localizar uma seção, pesquise os títulos `##` no guia. A seção 12 descreve a proposta original. Siga os procedimentos e caminhos deste SKILL.md para a implementação atual. O delta `master_apenas_comparacao` serve para pesquisa.

## 3. Gere ou adapte

Para projeto externo novo e independente na versão de referência, use Node ≥ 24.11.0 e npm. Substitua os argumentos do exemplo. Escolha uma base e remova a funcionalidade de demonstração que não pertence ao produto.

```bash
node "$SKILL/scripts/create.mjs" app ./meu-plugin @equipe/meu-plugin "Meu plugin" "Equipe"
cd ./meu-plugin
npm ci
```

- `app` cria página e lateral com persistência por usuário autenticado e empresa, usando uma ação. A rota inicial usa o escopo e o nome do pacote.
- `automation` cria worker sem UI, evento idempotente e leitura por tarefa.
- `connector` cria ferramenta de consulta de status vinculada a uma conexão. Crie handlers para todas as ferramentas estáticas e teste concessão e recusa.
- Para um painel de consulta, tome `templates/radar/` como referência ou copie seus fontes para uma pasta nova. Troque `package.json`, lockfile, autoria, chave, IDs, rotas, textos, consultas e testes. Nunca edite os recursos instalados para gerar um projeto.
- Para contratos especializados, use o gerador oficial correspondente à release, um exemplo oficial ou os módulos acima. Implemente cada recurso solicitado, incluindo dados, validações, interface, documentação, erros e testes. Elimine mocks do caminho de produção. Com uma dependência externa indisponível, entregue o cliente configurável e testes simulados, e explicite a verificação pendente.

## 4. Preserve os contratos essenciais

- Exporte o manifesto tipado como padrão. Mantenha versionamento alinhado, caminhos e exports reais. Registre handlers em `setup`. Inicie `runWorker(plugin, import.meta.url)` no entrypoint. Use `ctx.logger` e reserve stdout para RPC. Declare só as permissões exigidas pelo comportamento implementado.
- Na UI, use o SDK `/ui`, React do host e navegação com prefixo da empresa. Trate carregamento, vazio, erro, nova tentativa, troca de escopo e acessibilidade. Confirme as telas no frontend alvo. Não dependa da manipulação global do DOM ou de imports internos do host.
- Considere todo o pacote código confiável. Valide entradas, identidade autenticada, escopo e autorização da operação no servidor. Mantenha segredos fora da UI, do log e dos pacotes. Evite gravações ou gastos na abertura de uma tela. Isole estado e conexões por empresa. Consulte [implementação](references/implementacao.md) para gravações, integrações e testes específicos.
- Atualize as expectativas de testes a partir dos requisitos. Não apague uma verificação para ocultar uma falha. Troque os casos da demonstração pelos do produto e remova permissões sem uso.

## 5. Comprove e entregue

Nos projetos gerados, `npm test` recompila antes da suíte. Na pasta do pacote confiável já revisado, com `SKILL` absoluto, execute os seguintes comandos.

```bash
npm run typecheck
npm test
node "$SKILL/scripts/verify.mjs" . --probe --out ../meu-plugin-0.1.0.tgz
node "$SKILL/scripts/smoke.mjs" ../meu-plugin-0.1.0.tgz
```

O verificador importa módulos do projeto, valida manifesto, UI, permissões de slots, rotas e conteúdo do pacote npm. `--probe` executa `setup` com o harness e confere registros. Use apenas se o setup estiver isolado de serviços e efeitos externos. Para plugins com inicialização especial, substitua a sondagem por testes próprios. Veja [limites do verificador](references/compatibilidade.md). Corrija as causas das falhas e repita. O `smoke.mjs` inicia um worker autocontido do tarball confiável em pasta temporária, com host simulado. Para dependências de runtime externas ou outro protocolo de setup, prepare um ensaio limpo equivalente.

Com um host de teste autorizado, confira o alvo, instalação, saúde, navegação, comportamento, negações e desativação. Mantenha instalações em produção, publicação, concessões, disparos externos e exclusões dentro da autorização recebida. Preserve estado prévio e não use remoção forçada para testar.

Entregue fontes, lockfile, testes, README de operação, artefato npm local e, quando útil, ZIP de fontes sem dependências, caches ou segredos. Documente versões, configurações, permissões justificadas, comandos, rota, migrações e reversão aplicáveis. Identifique o que passou em análise, build, simulação, navegador e host real. Não afirme que um plugin foi instalado ou homologado apenas porque a suíte passou.

