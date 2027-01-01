# Roteiro por funcionalidade

Selecione as verificações que afetam a entrega. Os caminhos do guia são relativos à pasta da habilidade. Os testes das bases demonstram o SDK da versão congelada e devem evoluir com o produto.

## Uma funcionalidade por vez

Exemplo de rastreabilidade para um plugin que consulta bloqueios e mantém uma anotação individual.

| Entrada | Função | Escopo e efeito | Capacidade | Evidência |
|---|---|---|---|---|
| Página | `usePluginData("blocked")` → `ctx.issues.list` | Empresa autorizada, projeção de campos | `issues.read` e `ui.page.register` | Duas empresas, tarefa privada, mudança de contexto e lista vazia |
| Salvar | `usePluginAction("personal-note")` → `ctx.state.set` | Empresa e usuário autenticados | `plugin.state.write` | Impersonação rejeitada, leitura posterior e limite de tamanho |
| Ler nota | Ação autenticada → `ctx.state.get` | Identidade do ator entregue pelo host | `plugin.state.read` | Outro ator não acessa a nota |

O método de dados recebe parâmetros e o escopo da empresa. Na referência, o contrato de ações também inclui o ator. Use esse segundo contexto para operações que dependem da identidade. Valide permissões de domínio adicionais quando aplicáveis.

## UI

1. Defina o caminho navegável e o comportamento para estado vazio, filtro, troca de empresa, permissão negada e retorno de uma falha. Leia o arquivo de frontend vinculado pelo catálogo quando a entidade ou montagem for incerta.
2. Mantenha `exportName` sincronizado com os exports compilados. Para `page` com navegação contextual, alinhe `routeSidebar.routePath`. `companySettingsPage` tem segmentos reservados próprios. Use `useHostNavigation().linkProps` e `useHostLocation`.
3. Pré-valide na UI e valide novamente no worker. Desabilite comandos durante gravação e trate corridas e erros sem descartar entradas. Para múltiplos editores, defina se é necessária revisão otimista ou controle de versão. Reinicie componentes e caches quando empresa ou usuário mudarem.
4. Para testes rápidos, adapte `templates/radar/tests/ui-test.mjs`. A ponte simulada desse arquivo é exclusiva de teste. Renderização estática não verifica cliques, efeitos, CSS, navegação efetiva nem SSE. Com navegador disponível, teste a jornada e transições relevantes. Para relatórios, indique limites, fuso e unidade.

## Worker, dados e autorização

- Declare `instanceConfigSchema` apenas para configurações necessárias. Use `ctx.config.get(companyId)`. Separe cache, sessão e conexões por empresa. `multiCompanyConfig: true` exige implementar essa separação. Resolva referências estruturadas de segredos apenas no ponto de uso.
- Para ações, ignore identidade alegada pelo cliente. Confira `context.actor`, `context.companyId`, acesso ao recurso e autoridade sobre a operação. Para agentes, use o contexto da execução. A concessão de uma conexão e o acesso da UI são autorizações distintas.
- Para tarefas, aplique checkout e regras de negócio relevantes. Evite dar ao plugin atribuição humana, gestão de privilégios ou poder de aprovação por padrão. Não exponha chaves de estado arbitrárias, SQL recebido do cliente ou arquivos por caminho livre.
- Estado pequeno pode usar `ctx.state`. Para integridade, concorrência ou consulta histórica, considere `database`. Inclua diretório de migrações em `files`, aplique SQL no namespace recebido pelo host, use parâmetros, índices e restrições de unicidade por empresa. Compare checksums com a versão anterior. Teste atualização partindo de banco populado e recuperação de falha. Não presuma que retornar ao pacote antigo reverte o banco.

## Entradas assíncronas e externas

- Eventos comuns devem tolerar repetições e mudanças feitas pelo próprio plugin. Fluxos de recuperação precisam de reconciliação. Para ciclo durável, confirme o evento após o efeito e use ID estável. Para jobs, confira expressão de cinco campos em UTC, políticas de repetição e falta de empresa ativa implícita. Se um trabalho deve aparecer no board, avalie uma rotina gerenciada.
- Use `webhooks[]` e `onWebhook` para entrega de provedor. Confirme assinatura sobre bytes compatíveis com o provedor, janela temporal, identidade externa, empresa e deduplicação. Teste assinatura inválida, replay, atraso, falha intermediária e repetição. Considere que os registros do host podem preservar cabeçalhos e corpo. Não invente protocolos de assinatura.
- Use `apiRoutes` e `onApiRequest` para clientes autenticados. Restrinja a rota ao namespace do plugin e informe método, resolução de empresa, ator e checkout apropriados. Na referência, o modo `apiRoutes.auth = webhook` é recusado no servidor.
- Para chamadas de saída, fixe destinos e limite tempo, tamanho e tentativas. Separe erros recuperáveis dos definitivos. Use simuladores de serviço nos testes. Uma operação externa com efeito requer idempotência ou compensação.
- Não mantenha `onIdleDrain() { return "none" }` do exemplo se adicionar timers, sockets ou trabalho solto. Implemente o contrato real ou remova o hook. Cancele recursos em `onShutdown`. Para SSE, separe canais por empresa e operação, limite o histórico e feche inscrições.

## Conectores e recursos gerenciados

Um conector novo deve declarar `apps` e `connectors.provide`. Identifique pelo slug e método, valide risco, argumentos, concessão e conexão. Registre todas as ferramentas estáticas e liste as dinâmicas. Credenciais de `runCtx.connection` não aparecem na resposta do modelo. Documente instalação da conexão e concessão. O harness não prova a política do gateway, por isso confira também um agente sem concessão no servidor de teste.

Para recursos gerenciados, use chaves determinísticas, reconcilie referências na ordem e trate `missing_refs`. Mantenha separadas as ações de consultar, configurar, restaurar padrões e iniciar trabalho faturável. Reexecutar reconciliação deve reutilizar os vínculos existentes. Para provedores de ambiente ou workspace, consulte os contratos específicos da release e teste cancelamento, retomada, posse e confirmação de limpeza.

## Encerramento

1. Rode o build e os testes positivos e de negação. Verifique o pacote com os fontes alterados. Confira dependências externas necessárias em runtime.
2. Em uma pasta temporária nova, confira a listagem de um tarball confiável, extraia-o e carregue o manifesto e o worker com apenas os arquivos distribuídos e as dependências de execução declaradas. Use o protocolo do teste de contrato para `initialize`. A UI usa o host para resolver React e SDK. Teste seus imports com o ambiente correto.
3. Se a instalação estiver no escopo, confira `paperclipai plugin target` antes da alteração. Use uma pasta visível no servidor com `plugin install --local` ou uma versão publicada no registro autorizado. Um .tgz é artefato de distribuição local, não é uma URL de instalação suportada automaticamente. Veja `plugin inspect`, `health`, `logs` e `ui-contributions`.
4. Exercite o fluxo com empresas e atores distintos. Reinicie e confira persistência. Se o teste incluir desativação, restaure a condição anterior. No relatório, separe observado no código, simulado, executado no host e pendente.

