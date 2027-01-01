# Plugins externos do Paperclip

**Guia de arquitetura, interfaces e desenvolvimento** · Pesquisa de 28 de dezembro de 2026 · API v1 · Host e SDK de referência `2026.1221.0`

**Sim, dá para criar um aplicativo dentro do Paperclip.** Você pode adicionar uma página com endereço próprio, navegação lateral, tabelas, gráficos e formulários. O mesmo pacote pode incluir um processo no servidor para consultar tarefas, persistir dados, reagir a eventos e oferecer ferramentas aos agentes. O limite mais importante é onde o Paperclip aceita encaixar a interface e quais operações expõe ao código do plugin.

Imagine uma **central de entregas**. Um cartão no painel mostra bloqueios. Um clique abre uma página com filtros por projeto. Uma aba em cada tarefa mostra dependências. Um botão abre uma janela para pedir uma revisão. Um agente recebe uma ferramenta para consultar o sistema de entregas. Cada parte usa um contrato diferente, e todas podem compartilhar o mesmo pacote.

> **Antes de investir na interface, confirme a implantação.** Na versão pesquisada, uma instância autogerida que permite instalar plugins externos é o alvo natural. Na Cloud gerenciada, o servidor restringe a instalação aos pacotes incluídos no catálogo da imagem. Um administrador comum dessa instância não pode simplesmente indicar um pacote npm ou uma pasta externa. [Regra de instalação](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/routes/plugins.ts#L1166-L1260) · [Validação de origem](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/services/plugin-install-guard.ts)

### Como usar este material

- **Para decidir o que construir**, leia as seções 1 a 4 e os projetos da seção 10.
- **Para implementar**, abra o projeto `radar` do arquivo ZIP e siga as seções 5 a 9 e 11.
- **Para criar uma habilidade**, use as seções 12 e 13 e o arquivo `catalogo-paperclip.json`. Ele registra 85 permissões, 17 tipos de slot, 33 eventos de domínio e 109 associações entre métodos RPC e permissões. São inventários de contratos, não uma promessa de que todas as combinações funcionem.
- **Sobre a evidência**, “observado” significa localizado no código da versão indicada. “Testado” identifica o que executei. “Proposta” indica uma arquitetura sugerida. A instalação numa instância real, o navegador do Paperclip e integrações de terceiros ficam fora dos testes executados.

## 1. Quando vale criar um plugin

Um plugin de sistema é um pacote de software que o servidor carrega. Tem manifesto e um processo chamado *worker*. Pode ter código de interface, migrações e arquivos adicionais. Uma habilidade pode instruir um agente a usar esse software ou ensinar outro agente a criá-lo. A habilidade sozinha não registra telas no Paperclip.

| Objetivo | Caminho indicado | O que você entrega |
|---|---|---|
| Ensinar um agente a conduzir uma revisão | Skill da empresa | Instruções e referências |
| Executar uma importação eventual | CLI ou API existente | Comando ou script |
| Acionar um serviço já disponível no catálogo | Conexão com o serviço | Configuração e concessão aos agentes |
| Disponibilizar novas ferramentas de integração | Plugin com `apps` e conector | Catálogo, método, credenciais e execução |
| Adicionar tela, automação contínua ou recursos persistentes | Plugin de sistema | Manifesto, worker e módulos opcionais |
| Rodar outro tipo de agente ou interpretar seu processo de execução | Adapter | Integração com o runtime do agente |
| Oferecer o ambiente onde o agente trabalha | Plugin com driver de ambiente | Aquisição, execução, inspeção e descarte do ambiente |
| Alterar uma tela nativa onde não há slot | Propor um ponto de extensão ao projeto ou manter alteração no host | Mudança no Paperclip, com manutenção própria |

**Escala de complexidade.** Um widget que consulta tarefas precisa de poucas permissões. Um painel operacional pode combinar dados e ações, histórico e atualizações em tempo real. Uma integração de negócio pode incluir conectores, agentes, projetos e rotinas. Um provedor de ambientes assume responsabilidade pela infraestrutura, incluindo recuperação e limpeza. Comece pelo menor conjunto que cumpre o objetivo.

Referências de escopo e maturidade no [manual do SDK](https://github.com/paperclipai/paperclip-docs/blob/eb720a44a71ecf0ea33d001e7d80857306d03460/docs/reference/plugins/sdk.md), no [guia de autoria](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/doc/plugins/PLUGIN_AUTHORING_GUIDE.md) e na [administração de plugins](https://github.com/paperclipai/paperclip-docs/blob/eb720a44a71ecf0ea33d001e7d80857306d03460/docs/administration/plugins.md). O runtime é classificado como **alfa** e pode mudar entre releases.

## 2. Como o pacote funciona por dentro

```text
Usuário no Paperclip                              Serviço externo
  │  página, widget, aba, botão                    │  webhook ou resposta
  ▼                                               ▼
React do plugin ── ponte HTTP / SSE ──► servidor Paperclip
                                           │   valida empresa, ator e rota
                                           │   JSON-RPC por stdio
                                           ▼
                                    worker Node do plugin
                                      │       │        │
                                  ctx.issues  ctx.db   ctx.http
                                      │       │        └──► serviço externo
                                      └───────┴──► serviços do host
```

1. **Descoberta.** O gerenciador resolve o pacote, lê `package.json` e importa o módulo indicado por `paperclipPlugin.manifest`. Mantenha o manifesto determinístico e sem efeitos colaterais.
2. **Validação.** O servidor verifica a forma do manifesto, a versão, as permissões requeridas, as rotas e as declarações. Se houver banco gerenciado, aplica migrações antes de iniciar o processo.
3. **Inicialização.** O host inicia o worker e envia `initialize`. O SDK cria `ctx`, chama `setup(ctx)` e registra as funções. Um plugin puramente visual também declara um worker, que pode ser mínimo.
4. **Descoberta da UI.** A aplicação consulta `GET /api/plugins/ui-contributions` e carrega os módulos de interface em `/_plugins/:pluginId/ui/…`. Resolve os componentes pelos nomes exportados. Só uma contribuição ativa, compatível com o contexto e com um ponto de montagem pode aparecer.
5. **Uso.** Uma leitura chama um handler de dados. Uma ação chama um handler de comando. O worker pode pedir ao host uma operação autorizada, transformar o resultado e devolver apenas os campos necessários.
6. **Recuperação.** O supervisor pode reiniciar processos após falhas com espera progressiva e limite de tentativas. Memória do processo é transitória. Persistir cursores e tornar operações repetíveis evita duplicação após reinício.

**Três identidades diferentes.** `@oficina/radar` é o nome npm. `oficina.radar` é o `manifest.id` estável, também chamado `pluginKey`. O registro instalado tem seu próprio `id`, usado como `pluginId` em várias URLs. A CLI aceita a chave em diversas operações. Para rotas da interface, consulte a contribuição efetiva. O `id` de um slot identifica aquele encaixe dentro do plugin.

[Carregador](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/services/plugin-loader.ts) · [Supervisor](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/services/plugin-worker-manager.ts) · [Protocolo](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/plugins/sdk/src/protocol.ts) · [Worker RPC](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/plugins/sdk/src/worker-rpc-host.ts) · [Montagem no navegador](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/plugins/slots.tsx)

## 3. Onde colocar telas e controles

Um **slot** reserva um lugar para seu componente. O manifesto declara `type`, `id`, `displayName` e `exportName`. O módulo de UI exporta uma função com o mesmo nome, respeitando maiúsculas e minúsculas. `order` é uma preferência de ordenação. A coluna “onde aparece” reflete os pontos encontrados no frontend da release.

| Slot | Onde aparece e para que serve | Permissão exigida |
|---|---|---|
| `page` | [Área principal](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/pages/PluginPage.tsx). Aplicativo, calendário ou fluxo em etapas | `ui.page.register` |
| `sidebar` | [Menu da empresa](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/components/Sidebar.tsx). Link, ícone ou contador | `ui.sidebar.register` |
| `routeSidebar` | [Lateral específica da rota](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/components/Layout.tsx). Árvore, filtros ou seções internas | `ui.sidebar.register` |
| `sidebarPanel` | [Bloco na lateral](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/components/Sidebar.tsx). Resumo ou atalhos | `ui.sidebar.register` |
| `projectSidebarItem` | [Junto ao projeto](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/components/SidebarProjects.tsx). Inclua `project` em `entityTypes` | `ui.sidebar.register` |
| `dashboardWidget` | [Dashboard](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/pages/Dashboard.tsx). Indicador ou lista curta | `ui.dashboardWidget.register` |
| `detailTab` | Aba de [tarefa](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/pages/IssueDetail.tsx), [projeto](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/pages/ProjectDetail.tsx), [agente](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/pages/AgentDetailPage.tsx), [workspace de execução](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/pages/ExecutionWorkspaceDetail.tsx) ou [workspace de projeto](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/pages/ProjectWorkspaceDetail.tsx) | `ui.detailTab.register` |
| `taskDetailView` | [Bloco adicional no detalhe da tarefa](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/pages/IssueDetail.tsx#L8513-L8535), com `issue` | `ui.detailTab.register` |
| `toolbarButton` | Controle no detalhe de tarefa, projeto e workspace de execução | `ui.action.register` |
| `contextMenuItem` | Nas mesmas três superfícies, junto aos controles que o host monta. O nome não garante menu de clique direito | `ui.action.register` |
| `globalToolbarButton` | [Barra superior](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/components/BreadcrumbBar.tsx). Acesso transversal | `ui.action.register` |
| `commentAnnotation` | [Ao lado do comentário](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/components/CommentThread.tsx). Origem externa ou status | `ui.commentAnnotation.register` |
| `commentContextMenuItem` | [Ação de comentário](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/components/CommentThread.tsx). Exemplo de uso seria encaminhar para revisão | `ui.action.register` |
| `settingsPage` | [Configuração do plugin](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/pages/PluginSettings.tsx). Diagnóstico, conexão e preferências | `instance.settings.register` |
| `companySettingsPage` | [Página nas configurações da empresa](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/pages/CompanySettingsPluginPage.tsx). Exige `routePath` | `instance.settings.register` |
| `appShellOverlay` | [Camada persistente](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/components/PluginAppShellOverlays.tsx). Assistente ou mini painel que acompanha a navegação | `ui.action.register` |
| `organizationSwitcher` | [Menu de troca de organização](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/components/PluginOrganizationSwitcher.tsx). React, com uma contribuição elegível | `ui.sidebar.register` |

### O que esses encaixes realmente permitem

- **Um módulo com várias telas.** Use `page` com `routePath: "entregas"`. A URL fica `/:companyPrefix/entregas`. O roteador também reconhece o restante do caminho, por exemplo `/ACME/entregas/pedidos/42`. Interprete a parte interna com `useHostLocation()`. A rota genérica `/:companyPrefix/plugins/:pluginId` usa o ID instalado e escolhe o primeiro slot de página. [Roteador](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/App.tsx) · [Resolução da página](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/pages/PluginPage.tsx)
- **Navegação própria.** Declare `sidebar` para acesso permanente e `routeSidebar` com o mesmo `routePath` da página para o menu contextual. O host recolhe a barra principal e mantém a navegação do plugin ao lado. A configuração da empresa usa `/:companyPrefix/company/settings/<slug>`. Use um segmento minúsculo com letras sem acento, números e hífens, sem barra inicial. Confira nomes reservados e colisões com plugins instalados.
- **Entidades.** Declare `entityTypes` explicitamente nas abas e controles contextuais. Para abas observadas use `issue`, `project`, `agent`, `execution_workspace` e `project_workspace`. O enum também aceita `goal` e `run`, mas não localizei montagem de abas nessas duas telas. Para comentários use `comment` e leia `parentEntityId` para identificar a tarefa. Para um botão, especifique o alvo mesmo quando o esquema permite omiti-lo.
- **Painel técnico.** Uma aba de agente pode ser filtrada por `agentEnvironmentDriver`. A opção `taskSidePanel` permite integrar um painel à tarefa mediante rotas de disponibilidade e, opcionalmente, fechamento ou ativação. É um contrato específico, com validação cruzada. [Hook dos painéis](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/hooks/useTaskPluginPanels.ts) · [Validador](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/shared/src/validators/plugin.ts)
- **Área global.** O overlay conserva a árvore React durante a navegação comum. Mudança de conta ou empresa, saída e onboarding desmontam a árvore. Cancele assinaturas e requisições. O seletor altera a apresentação do menu, com retorno ao padrão se houver conflito ou falha. Continue usando os callbacks do host para operações de conta.

**Limites.** Não há contrato genérico para acrescentar colunas a qualquer tabela nativa, interceptar todo botão, substituir livremente o dashboard, alterar a política de autenticação ou inserir um campo permanente em qualquer formulário do núcleo. Crie uma página própria ou use o encaixe mais próximo. Manipular o DOM global dependeria da implementação interna e poderia afetar outras empresas e telas.

[Lista de slots e segmentos reservados](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/shared/src/constants.ts#L1712-L1864) · [Relação entre slots e permissões](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/services/plugin-capability-validator.ts#L161-L202) · [Filtros do frontend](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/plugins/slots.tsx)

## 4. Quanto detalhe cabe na interface

**O conteúdo do seu componente pode ser tão elaborado quanto uma aplicação React.** O Paperclip controla o ponto de entrada, o espaço disponível e a sessão. Você controla o estado da tela, os gráficos, a composição, as interações e o CSS do seu módulo. O SDK oferece componentes compartilhados e o carregador também tem suporte a Web Components em algumas superfícies. React é o caminho mais bem documentado.

| Necessidade | Recursos do SDK de UI |
|---|---|
| Indicadores, séries e tabelas | `MetricCard`, `StatusBadge`, `TimeseriesChart`, `DataTable` |
| Texto e documentos | `MarkdownBlock`, `MarkdownEditor`, `FileTree` |
| Trabalho nativo | `IssuesList`, `AssigneePicker`, `ProjectPicker`, `ManagedRoutinesList` |
| Inspeção e diagnóstico | `KeyValueList`, `LogView`, `JsonTree` |
| Ações e estados | `ActionBar`, `Spinner`, `ErrorBoundary`, `usePluginToast` |
| Componentes personalizados | React, CSS isolado e bibliotecas compatíveis empacotadas para navegador |

Para um **Kanban**, por exemplo, crie uma `page`, colunas próprias, filtros e cartões. Ao soltar um cartão, envie uma ação ao worker, revalide a tarefa e tente a transição autorizada. Se a atualização falhar, restaure o cartão e mostre o motivo. Para uma operação que exige checkout ou revisão, respeite a regra da tarefa. Um quadro desenhado por você não concede direito de gravar qualquer estado.

### Slots e launchers

Um *launcher* é um gatilho que o host desenha e executa. Escolha um slot quando quiser desenhar a própria entrada e um launcher quando o botão ou item oferecido pelo host for suficiente. Use `ui.launchers` em projetos novos. No exemplo a seguir, adicione `ui.action.register`, declare a entrada de UI e exporte `ReviewDrawer`.

```ts
// Um item de manifest.ui.launchers
{
  id: "review", displayName: "Revisar", placementZone: "toolbarButton",
  entityTypes: ["issue"],
  action: { type: "openDrawer", target: "ReviewDrawer" },
  render: { environment: "hostOverlay", bounds: "wide" }
}
```

- `navigate` abre uma rota interna. `deepLink` pode abrir uma URL externa. `performAction` chama uma chave registrada no worker e não aceita `render`. O executor passa os parâmetros declarados e a empresa. Para enviar o ID dinâmico da tarefa, prefira um componente com contexto e `usePluginAction`.
- `openModal`, `openDrawer` e `openPopover` exigem `render`. Para `hostOverlay` há `compact`, `default`, `wide` e `full`. As demais combinações dependem do esquema. Um destino `iframe` pode carregar um recurso do pacote. Isso não isola o restante do código do plugin.
- O esquema lista **13 zonas de launcher**. Encontrei consumidores diretos em `sidebar`, `globalToolbarButton` e `toolbarButton` de tarefa e projeto. Não prometa um launcher de dashboard apenas com base no enum. Para essa necessidade, use um `dashboardWidget` com um botão React.

### Como a interface pede dados ao servidor

| Na UI | No worker ou host | Quando usar |
|---|---|---|
| `useHostContext()` | `companyId`, `companyPrefix`, `projectId`, `entityId`, `entityType`, `parentEntityId`, `userId`, `renderEnvironment` | Interpretar o contexto da tela. Vários valores podem ser nulos |
| `usePluginData<T>("chave", params)` | `ctx.data.register("chave", handler)` | Consultar dados serializáveis. Tratar `loading`, `error`, `data` e `refresh()` |
| `usePluginAction("chave")` | `ctx.actions.register("chave", async (params, contexto) => …)` | Comandos explícitos e mutações. O contexto inclui `actor` autenticado e `companyId` |
| `usePluginStream("canal")` | `ctx.streams.open(canal, empresa)`, `emit`, `close` | Progresso, mensagens e atualizações por SSE. Separe canais por empresa e operação |
| `useHostNavigation()` e `useHostLocation()` | Roteador do host | Links com prefixo via `linkProps`, navegação, caminho, pesquisa e fragmento |
| `usePluginToast()` | Notificação do host | Confirmação curta. Preserve o erro na tela quando exigir correção |

A ponte usa `POST /api/plugins/:pluginId/bridge/data` e `/bridge/action` com `key`, `params` e o escopo da empresa no corpo. O stream usa `GET /api/plugins/:pluginId/bridge/stream/:channel?companyId=…`. Os hooks cuidam do transporte. O servidor verifica o acesso à empresa indicada no nível superior. A ausência de empresa exige administrador de instância nessa ponte. Em comandos sensíveis, verifique também a autoridade do ator sobre a operação e o recurso. Um campo `userId` digitado no formulário não comprova identidade.

**Regras de interface.** Use o React do host. Empacote as demais bibliotecas de navegador sem imports soltos que o carregador desconheça. Evite depender de classes de CSS do monorepo. Delimite estilos ao seu componente, confira modo escuro, navegação por teclado e largura estreita. Se o bundler gerar CSS separado, valide como será carregado. Faça paginação no servidor, descarte respostas de contexto antigo e mostre limites de amostragem.

[Exports oficiais de UI](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/plugins/sdk/src/ui/index.ts) · [Tipos](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/plugins/sdk/src/ui/types.ts) · [Ponte](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/plugins/bridge.ts) · [Launchers](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/plugins/launchers.tsx) · [Exemplo de modal](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/plugins/examples/plugin-kitchen-sink-example/src/manifest.ts#L279-L295)

## 5. Que dados e operações o worker pode manipular

As permissões, chamadas de *capabilities*, são nomes exatos declarados em `manifest.capabilities`. Para gerar código, consulte o [tipo PluginContext](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/plugins/sdk/src/types.ts), o [mapa de métodos RPC](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/plugins/sdk/src/host-client-factory.ts#L391-L549) e a [implementação dos serviços](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/services/plugin-host-services.ts). A tabela agrupa o uso comum. O catálogo JSON lista individualmente as permissões.

| Área | Operações relevantes | Permissões e limites |
|---|---|---|
| Empresas e projetos | `ctx.companies.list/get`, `ctx.projects.list/get` | `companies.read`, `projects.read`. Não presuma CRUD geral |
| Workspaces | `ctx.projects.listWorkspaces`, `getPrimaryWorkspace`, `getWorkspaceForIssue`, `ctx.executionWorkspaces.get` | `project.workspaces.read`, `execution.workspaces.read`. Metadados e conteúdo de arquivos são coisas diferentes |
| Tarefas | `ctx.issues.list/get/create/update` | `issues.read`, `issues.create`, `issues.update`. Não há método genérico de exclusão nesse cliente |
| Dependências | `relations.get/setBlockedBy/addBlockers/removeBlockers`, `getSubtree` | `issue.relations.read`, `issue.relations.write`, `issue.subtree.read` |
| Coordenação | `assertCheckoutOwner`, `requestWakeup`, `requestWakeups`, `summaries.getOrchestration` | `issues.checkout`, `issues.wakeup`, `issues.orchestration.read`. Verificar posse e adquirir posse são operações distintas |
| Comentários e anexos | `listComments`, `createComment`, `listAttachments`, `getAttachmentContent` | `issue.comments.read`, `issue.comments.create`, `issue.attachments.read`. Atribuição humana tem permissão adicional |
| Documentos da tarefa | `ctx.issues.documents.list/get/upsert/delete` | `issue.documents.read` e `issue.documents.write`. Restrinja as chaves que a integração pode alterar |
| Decisões | `createInteraction`, `listInteractions`, `respondInteraction`, `ctx.approvals.list/get/decide` | `issue.interactions.create`, `issue.interactions.read`, `issue.interactions.respond`, `approvals.read` e `approvals.respond`. Respostas exigem validações de identidade específicas |
| Agentes | `ctx.agents.list/get/pause/resume/invoke` | `agents.read`, `agents.pause`, `agents.resume`, `agents.invoke`. Invocar pode consumir orçamento |
| Sessões | `ctx.agents.sessions.create/list/sendMessage/close` | `agent.sessions.create`, `agent.sessions.list`, `agent.sessions.send`, `agent.sessions.close` |
| Metas | `ctx.goals.list/get/create/update` | `goals.read`, `goals.create`, `goals.update` |
| Membros e políticas | `ctx.access.members/invites` e `ctx.authorization.grants/policies/audit` | Permissões por operação. Exigem invocação com escopo de empresa correspondente. Evite incluí-las em plugins comuns |
| Auditoria e diagnóstico | `ctx.activity.log`, `ctx.metrics.write`, `ctx.telemetry.track`, `ctx.logger` | `activity.log.write`, `metrics.write`, `telemetry.track`. O logger tem tratamento próprio |
| Recursos de negócio | `ctx.agents.managed`, `ctx.projects.managed`, `ctx.routines.managed`, `ctx.skills.managed` | Respectivamente `agents.managed`, `projects.managed`, `routines.managed`, `skills.managed`, com declarações no manifesto |

**Não deduza APIs pelo nome.** `costs.read` e `activity.read` aparecem nas constantes. O `PluginContext` publicado não oferece `ctx.costs.list()` nem `ctx.activity.list()`. Para custos de uma tarefa, investigue `ctx.issues.summaries.getOrchestration`. Para relatórios históricos, avalie o acesso de leitura explicitamente autorizado às tabelas permitidas e o escopo da empresa. `ctx.assets` também não está disponível neste runtime. Anexos de tarefas usam o cliente específico.

### Qual armazenamento escolher

| Necessidade | Contrato | Decisão de projeto |
|---|---|---|
| Preferências da instalação por empresa | `instanceConfigSchema` e `ctx.config.get(companyId)` | JSON Schema para parâmetros. Referências para segredos |
| Último cursor ou pequeno estado | `ctx.state.get/set/delete` | `plugin.state.read` e/ou `plugin.state.write`. Defina `scopeKind`, `scopeId` quando aplicável, `stateKey` e, se útil, `namespace` |
| Correspondência entre IDs externos e locais | `ctx.entities.upsert/list` | Registros próprios do plugin. Sem permissão específica no mapa RPC. Identifique também a empresa |
| Histórico consultável e integridade relacional | `database` e `ctx.db` | Esquema gerenciado e migrações versionadas. Modele índices, empresa e chaves únicas |
| Documentos que o usuário abrirá na tarefa | `ctx.issues.documents` | Use o documento nativo quando a tarefa for a referência |
| Pasta autorizada pelo operador | `localFolders[]` e `ctx.localFolders` | `local.folders`. Configure raízes por empresa e use caminhos relativos controlados |

Os escopos de estado são `instance`, `company`, `project`, `project_workspace`, `agent`, `issue`, `goal` e `run`. Não existe `user` nessa lista. Para preferências individuais, derive a chave de um ator autenticado e da empresa em um contrato que forneça essa identidade. Não use um cache global para dados de clientes.

### Banco próprio e dados do núcleo

Declare, por exemplo, `database: { migrationsDir: "migrations", coreReadTables: ["issues"] }`. Inclua `database.namespace.migrate` e `database.namespace.read`, acrescentando `database.namespace.write` para mutações. Distribua a pasta de migrações. O servidor deriva o namespace e acompanha a ordem por nome e checksums. Adicione uma nova migração para cada alteração. Editar uma já aplicada resulta em rejeição.

`ctx.db.query` é para `SELECT` e `ctx.db.execute` para `INSERT`, `UPDATE` e `DELETE` no namespace próprio. Use parâmetros para valores. O conjunto de tabelas centrais elegíveis é fechado e está no catálogo. Há restrições a múltiplas instruções em runtime, extensões, triggers e alterações em tabelas públicas. A permissão SQL não substitui a filtragem por empresa ou as regras de visibilidade da aplicação. Prefira o cliente de domínio quando ele resolve a tarefa.

[Serviço do banco](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/services/plugin-database.ts) · [Migrações de exemplo](https://github.com/paperclipai/paperclip/tree/v2026.1221.0/packages/plugins/examples/plugin-orchestration-smoke-example/migrations) · [Estado](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/services/plugin-state-store.ts) · [Pastas locais](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/services/plugin-local-folders.ts)

## 6. Eventos, automações e APIs

### Escolha o gatilho certo

| Gatilho | Declaração ou API | Garantia a considerar |
|---|---|---|
| Criação ou mudança de tarefa | `events.subscribe` e `ctx.events.on("issue.updated", handler)` | Releia o dado quando a decisão depender do estado atual. Evite que uma escrita dispare outra indefinidamente |
| Comunicação entre plugins | `events.emit` e `ctx.events.emit(nome, companyId, payload)` | O host aplica `plugin.<pluginId>.<nome>`. Versione o conteúdo |
| Manutenção técnica periódica | `jobs.schedule`, `jobs[]`, `ctx.jobs.register(jobKey, handler)` | Cron de cinco campos em UTC. Planeje reexecução segura e registre falhas |
| Trabalho recorrente que precisa aparecer no board | `routines[]` e `routines.managed` | Permite atribuição, acompanhamento e gestão pelo operador |
| Entrega externa | `webhooks.receive`, `webhooks[]`, `onWebhook` | Autentique o remetente, verifique duplicidade e associe a conta externa à empresa autorizada |
| Cliente HTTP autenticado | `api.routes.register`, `apiRoutes[]`, `onApiRequest` | O servidor resolve usuário/agente, empresa e política de checkout |
| Ciclo de recurso persistente | `resourceLifecycle`, `events.subscribe` e `onResourceLifecycle` | Entrega ao menos uma vez para recursos elegíveis. Trate repetições |
| Fase obrigatória da vida do agente | `agentLifecycle: true`, `agents.lifecycle.manage` e `onAgentLifecycle` | Pode bloquear o avanço da operação até a conclusão do trabalho externo |

O nome de evento de conclusão na versão pesquisada é `agent.run.finished`. Outros exemplos são `issue.created`, `issue.comment.created`, `issue.relations.updated`, `agent.run.failed`, `approval.decided` e `budget.incident.opened`. `ctx.events.on` permite filtrar por empresa, projeto ou agente quando aplicável. Não trate eventos comuns como fila durável ou como veto transacional. Para integração crítica, mantenha um processo de reconciliação.

```ts
// Fragmento dentro de setup(ctx). Requer events.subscribe e plugin.state.write.
ctx.events.on("issue.created", async event => {
  if (!event.companyId || !event.entityId) return;
  await ctx.state.set({
    scopeKind: "issue", scopeId: event.entityId,
    namespace: "triagem", stateKey: "observada"
  }, true);
});
```

Um job pode declarar `{ jobKey: "limpeza", displayName: "Limpeza", schedule: "15 2 * * *" }` para 02h15 UTC. Registre a mesma chave no worker. O contexto traz `jobKey`, `runId`, `trigger` e `scheduledAt`. Não há empresa ativa implícita como em uma página. Resolva a lista de empresas configuradas e autorizadas. Propague falhas para o histórico. Preveja acionamento manual e evite depender de retentativa automática.

Na entrega durável, diferencie `acknowledged`, `retry` e `deferred`. Há também consumo manual via `listLifecycle` e `acknowledgeLifecycle`. Não misture confirmações manuais e automáticas para o mesmo fluxo. Use o ID do evento como chave de idempotência. Se o provedor concluiu uma operação e o worker caiu antes da confirmação, a repetição deve reconhecer o resultado anterior.

[Eventos válidos](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/shared/src/constants.ts#L1922-L1957) · [Barramento](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/services/plugin-event-bus.ts) · [Agendador](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/services/plugin-job-scheduler.ts) · [Cálculo UTC](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/services/cron.ts) · [Ciclo de recursos](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/doc/plugins/PLUGIN_AUTHORING_GUIDE.md#L117-L182)

### Uma API do plugin e um webhook resolvem problemas diferentes

**API para clientes autenticados.** O manifesto registra a rota relativa abaixo em `apiRoutes`. Inclua `api.routes.register` também em `capabilities`. O caminho completo fica `/api/plugins/:pluginId/api/issues/:issueId/review`. Registre `onApiRequest(input)` na definição do plugin, despache por `input.routeKey`, valide o JSON, confira a autorização específica e retorne, por exemplo, `{ status: 200, body: { ok: true } }` apenas após o sucesso.

```ts
{
  routeKey: "review", method: "POST", path: "/issues/:issueId/review",
  auth: "board-or-agent", capability: "api.routes.register",
  companyResolution: { from: "issue", param: "issueId" },
  checkoutPolicy: "required-for-agent-in-progress"
}
```

O contrato aceita `GET`, `POST`, `PATCH` e `DELETE`. Use `board`, `agent` ou `board-or-agent`. Resolva a empresa por `body`, `query`, `issue` ou `agent`. Para agentes, considere `none`, `required-for-agent-in-progress` ou `always-for-agent`. As duas últimas precisam do parâmetro `issueId`. O servidor entrega também `actor`, `headers` filtrados, `params` e `query`. Definir a política de checkout não autoriza todas as mutações.

**Webhook de provedor.** Declare `webhooks: [{ endpointKey: "pedidos", displayName: "Pedidos" }]`, inclua `webhooks.receive` e implemente `onWebhook(input)`. A entrega usa `POST /api/plugins/:pluginId/webhooks/pedidos`. O caminho comum não exige autenticação do board. Verifique a assinatura do provedor sobre o `rawBody` apropriado, timestamp e identificador de entrega, antes de confiar em `parsedBody`. Resolva a empresa por um vínculo previamente configurado. O host registra payload e cabeçalhos na entrega antes do callback. Minimize o que o provedor envia e revise retenção e acesso aos registros. Verifique o comportamento do parser com o tipo de conteúdo real do provedor.

**Duas exceções da versão.** O enum de `apiRoutes.auth` inclui `webhook`, mas o servidor rejeita esse modo. Use o canal dedicado. A documentação resumida fala em JSON, porém há suporte específico a proxy WebSocket declarado por `transport: "websocket"`. Ele exige `GET`, `board`, origem confiável, `http.outbound` e escopo sem corpo. O worker aponta um destino de servidor controlado. Para progresso unidirecional, SSE costuma resolver com menos configuração.

[Autorização das rotas](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/routes/plugins.ts#L661-L699) · [Transporte](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/routes/plugins.ts#L1895-L2010) · [Entregas de webhook](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/routes/plugins.ts#L2766-L2919) · [Testes do host](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/__tests__/plugin-scoped-api-routes.test.ts)

## 7. Agentes, conexões e infraestrutura

### Como dar uma ferramenta a um agente

Para um sistema de pedidos, o fluxo sugerido pelo SDK é criar um conector com `apps[]`. Um usuário pode ter acesso à tela do plugin sem que todos os agentes recebam as ferramentas de pedidos.

1. Declare `connectors.provide` e o aplicativo com `slug` estável, método com `transport: "plugin"`, autenticação, configuração e ferramentas. Parta do [template connector](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/plugins/create-paperclip-plugin/src/index.ts#L553-L651) para obter todos os campos obrigatórios.
2. Declare ferramentas estáticas com nome, risco e esquema de parâmetros ou descoberta dinâmica. Para uma ferramenta estática, registre o handler correspondente antes que `setup` termine. Para descoberta, veja `ctx.connectors.listTools`.
3. Em `ctx.connectors.register("pedidos", "consultar_pedido", handler)`, derive os limites de acesso de `runCtx.connection` e do contexto da execução. Valide os argumentos. A credencial resolvida para a chamada não deve ir para o modelo.
4. O operador cria e configura a conexão e concede seu uso a agentes específicos ou à empresa. Habilitar o plugin apenas disponibiliza a integração no catálogo.
5. Teste conexão ausente, acesso negado, credencial expirada, limite de tempo e falha do provedor. Para escritas, use risco adequado, política de aprovação e prevenção de duplicatas.

O padrão documentado de espera é 30 segundos para ferramentas de conector de plugin. `timeoutMs` pode ser declarado de 1.000 a 60.000 ms no método ou na ferramenta estática. Uma execução após aprovação tem orçamento próprio. Para tarefas longas, devolva um protocolo de acompanhamento e consulte o progresso depois. A API anterior `tools[]` com `agent.tools.register` e `ctx.tools.register` permanece para compatibilidade por meio de conector implícito. [SDK da release](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/plugins/sdk/README.md) · [Runtime do conector](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/services/plugin-connector-runtime.ts)

### Recursos gerenciados

Um plugin pode entregar um **projeto de pesquisa, um agente analista, uma habilidade de análise e uma rotina de revisão**. O worker roda o código de integração. O agente é um registro do Paperclip com trabalho, orçamento e supervisão próprios.

Declare `projects[]`, `agents[]`, `skills[]` e `routines[]` conforme a necessidade. Resolva dependências por chaves estáveis. Faça `get` para consultar e `reconcile(chave, companyId)` para criar, recuperar vínculo ou reutilizar. Reconcilie os recursos referenciados antes de uma rotina com `assigneeRef` ou `projectRef`. Trate `missing_refs`. Use `reset` apenas quando o operador pretende reaplicar padrões. Não transforme uma consulta automática de tela em uma operação que cria recursos ou dispara gastos.

**Exemplo de produto.** Em uma central de conhecimento, a abertura da tela só lê o estado. Um comando “Ativar manutenção” reconcilia projeto, habilidades, agente e rotina para aquela empresa. Um comando separado inicia a primeira indexação. Se a segunda etapa falhar, a próxima tentativa pode recuperar a mesma configuração sem criar um agente duplicado.

[Guia e exemplo de recursos gerenciados](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/doc/plugins/PLUGIN_AUTHORING_GUIDE.md#L341-L545) · [Serviço de rotinas](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/services/plugin-managed-routines.ts)

### Extensões especializadas

| Necessidade | Caminho | Responsabilidade extra |
|---|---|---|
| Mostrar o estado de uma URL em texto | `objectReferences[]`, `external.objects.detect` e `external.objects.read`, `onDetectExternalObjects` e `onResolveExternalObject` | Entregar identidade e metadados seguros. O host decide como renderizar. Há política de atualização e hook de refresh |
| Preparar e manter cópias de repositórios | `workspaceProvider`, `workspaces.manage`, `resourceLifecycle: ["project"]`, `events.subscribe` | Tratar `onWorkspacePrepare` e `onWorkspaceOperation`, gerações, repetição, concorrência e limpeza |
| Fornecer ambientes de execução | `environmentDrivers[]`, `environment.drivers.register` | Validar, sondar, adquirir, recuperar, liberar e destruir recursos. Drivers com `requiresAgent` também exigem o ciclo do agente |
| Executar operações estruturadas do Runner | `supportsTasks` e `onEnvironmentTask` | Respeitar limites das operações, leases, cancelamento e evidência de finalização. Execução nativa requer contrato adicional |
| Rotear conexões de IA | `aiConnectionRouter`, `ai.connections.route` e `onRouteAiConnection` | Confirmar seleção e confiança do operador, limites e política de credenciais da versão alvo |

Esses contratos têm risco operacional maior. Trate os guias de [tarefas do ambiente](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/doc/plugins/PLUGIN_ENVIRONMENT_TASKS.md), [execução do Runner](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/doc/plugins/PLUGIN_RUNNER_EXECUTION.md), [capacidades do provedor](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/doc/plugins/SANDBOX_PROVIDER_CAPABILITIES.md) e [workspace](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/plugins/sdk/src/workspace-provider.ts) como trilhas separadas da criação de interfaces.

## 8. Segurança, escopo e ciclo de vida

**Instale apenas código confiável.** O processo separado ajuda na recuperação de falhas. As permissões regulam chamadas à API do host. A UI roda na origem do próprio Paperclip e pode efetuar requisições com a sessão do usuário. O worker também executa código de servidor. Trate a revisão do pacote, das dependências, do manifesto importado e dos artefatos como uma decisão de confiança.

- **Instância e empresa.** A instalação e ativação são da instância. Configurações e dados de cada empresa precisam de escopo explícito. O worker recebe configuração inicial vazia nesse fluxo. Leia `ctx.config.get(companyId)` durante a operação. Se não houver configuração, apresente o estado “configuração necessária”.
- **Várias empresas no mesmo processo.** Se mantiver conexões proativas no `onConfigChanged(config, contexto)`, separe-as por `contexto.companyId` e declare `multiCompanyConfig: true` na definição do worker somente após implementar essa separação. Sem a opção, o SDK pode recusar a segunda configuração distinta com `CROSS_TENANT_CONFIG`.
- **Autoridade.** Valide o novo valor e a empresa do recurso a cada mutação. Use `contexto.actor` recebido do host nas ações. Ao agir em nome de uma pessoa, siga o contrato de associação humana e revalidação do host. Não conceda `approvals.respond`, `issue.interactions.respond` ou atribuição humana como padrão.
- **Segredos.** Guarde somente a referência estruturada `secret_ref`. Resolva no worker no momento de uso, por exemplo `ctx.secrets.resolve(ref, { companyId, configPath: "apiKeyRef" })` com `secrets.read-ref`. O UUID isolado legado é recusado. Não devolva tokens no resultado, no frontend, em eventos ou logs. Trate `projects.instance-secrets` e `projects.git-credentials` como acesso sensível.
- **Rede e arquivos.** Use `ctx.http.fetch` com `http.outbound`, destino validado, tempo máximo e respostas limitadas. Para arquivos, prefira a pasta declarada e os métodos controlados. Evite caminhos arbitrários recebidos do navegador.
- **Falhas.** Inclua `onHealth` com `ok`, `degraded` ou `error`. Use `onValidateConfig` para validar parâmetros e `onShutdown` para liberar recursos. `onIdleDrain(signal)` retorna `none` apenas se realmente não houver trabalho autônomo nem risco de retomada antes da liberação. `present` e `unknown` protegem trabalho em andamento. Um worker sem essa negociação pode bloquear a suspensão automática.
- **Observabilidade.** Identifique operações por empresa, plugin, execução e ID externo. Registre resultados e erros higienizados. Em transações externas, combine chave de idempotência, restrição única e reconciliação. Uma leitura seguida de gravação isolada no estado não elimina concorrência.

[Modelo de confiança](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/plugins/sdk/README.md) · [Ciclo e configuração](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/plugins/sdk/src/define-plugin.ts#L251-L349) · [Escopo da ponte](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/routes/plugins.ts#L775-L851) · [Resolução de segredos](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/services/plugin-secrets-handler.ts) · [Suspensão automática](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/doc/plugins/PLUGIN_AUTHORING_GUIDE.md#L28-L59)

## 9. Como desenvolver o primeiro plugin

### Caminho A · Usar o Radar de Bloqueios

O ZIP acompanha este guia. O Radar é somente leitura. Ele lista tarefas com status `blocked` visíveis ao plugin na empresa ativa, mostra três no dashboard e permite buscar por título ou código em até 50 resultados na página. Consulta 51 para detectar se há mais. Um link leva à tarefa original. O botão Atualizar refaz a consulta sem mutação.

```text
radar/
  package.json             nome, dependências, scripts e paperclipPlugin
  package-lock.json        versões para instalação reproduzível
  esbuild-config.mjs       três builds baseados nos presets oficiais
  tsconfig.json            verificação TypeScript
  src/manifest.ts          quatro permissões e três slots
  src/worker.ts            leitura, limite, saúde e inatividade
  src/ui/index.tsx         página, acesso lateral e widget
  tests/                   contratos, worker, ponte e renderização simulada
```

Use Node.js 24.11 ou mais recente de acordo com os pacotes desta release. Para reproduzir o teste use Node 24.21.0. Descompacte, entre na pasta com `package.json` e execute os comandos abaixo.

```bash
cd radar
npm ci
npm run typecheck
npm test
npm pack --dry-run
```

`npm test` chama o build antes dos testes. O resultado é `dist/manifest.js`, `dist/worker.js` e `dist/ui/index.js`. O comando de empacotamento apenas inspeciona os arquivos. Em desenvolvimento, deixe `npm run dev` em outro terminal para recompilar mudanças.

**O manifesto completo do exemplo**

```ts
import type { PaperclipPluginManifestV1 } from "@paperclipai/plugin-sdk";

const manifest = {
  id: "oficina.radar", apiVersion: 1, version: "0.1.0",
  displayName: "Radar de bloqueios",
  description: "Lista até 50 tarefas bloqueadas visíveis ao plugin na empresa ativa.",
  author: "Oficina", categories: ["ui"],
  capabilities: ["issues.read", "ui.page.register", "ui.sidebar.register", "ui.dashboardWidget.register"],
  entrypoints: { worker: "./dist/worker.js", ui: "./dist/ui" },
  ui: { slots: [
    { type: "page", id: "radar-page", displayName: "Radar de bloqueios", exportName: "RadarPage", routePath: "radar-bloqueios" },
    { type: "sidebar", id: "radar-nav", displayName: "Radar", exportName: "RadarNav" },
    { type: "dashboardWidget", id: "radar-widget", displayName: "Bloqueios", exportName: "RadarWidget" }
  ] }
} satisfies PaperclipPluginManifestV1;
export default manifest;
```

**O worker completo**

```ts
import { definePlugin, runWorker } from "@paperclipai/plugin-sdk";

const plugin = definePlugin({
  async setup(ctx) {
    ctx.data.register("blocked", async ({ companyId }) => {
      if (typeof companyId !== "string" || !companyId.trim()) throw new Error("Selecione uma empresa.");
      const issues = await ctx.issues.list({ companyId, status: "blocked", limit: 51 });
      const rows = issues.filter(i => i.companyId === companyId && i.status === "blocked");
      return {
        companyId, more: rows.length > 50,
        items: rows.slice(0, 50).map(i => ({
          id: i.id, code: i.identifier || i.id, title: i.title, priority: i.priority
        }))
      };
    });
  },
  async onHealth() { return { status: "ok", message: "Radar disponível" }; },
  async onIdleDrain() { return "none"; } // Este exemplo não inicia trabalho autônomo.
});
export default plugin;
runWorker(plugin, import.meta.url);
```

**A ligação com React** aparece abaixo em versão reduzida. No ZIP, `Scope` evita consultar sem empresa e remonta a árvore quando ela muda. `Radar` também confere a empresa retornada e trata carregamento, falha, ausência de resultados e lista truncada.

```tsx
import { useHostContext, useHostNavigation, usePluginData } from "@paperclipai/plugin-sdk/ui";

export function RadarNav() {
  const nav = useHostNavigation();
  return <a {...nav.linkProps("/radar-bloqueios")}>Radar de bloqueios</a>;
}

export function RadarResumo() {
  const { companyId } = useHostContext();
  const { data, loading, error } = usePluginData<{
    companyId: string; more: boolean; items: { title: string }[]
  }>("blocked", { companyId });
  if (error) return <p>Consulta indisponível.</p>;
  if (loading || !data || data.companyId !== companyId) return <p>Consultando…</p>;
  return <p>Bloqueios visíveis · {data.items.length}{data.more && "+"}</p>;
}
```

A chave `blocked` precisa coincidir nos dois lados. O nome `RadarResumo` é apenas ilustrativo. Os exports instaláveis no ZIP são `RadarNav`, `RadarWidget` e `RadarPage`.

### Caminho B · Gerador oficial de projetos

O procedimento documentado pressupõe a CLI do Paperclip e, para gerar snapshots locais, um checkout compatível com dependências e pnpm disponíveis. `--output` aponta para o diretório pai. Execute fora do monorepo se quiser um pacote independente. O nome com escopo `@acme/controle` vira pasta `controle` e ID `acme.controle`.

```bash
paperclipai plugin init @acme/controle --output ./extensoes --template default --category ui
cd extensoes/controle
pnpm install
pnpm typecheck
pnpm test
pnpm build
pnpm dev
```

Os templates são `default`, `connector`, `workspace` e `environment`. Inspecione o resultado. A opção `--sdk-path` aponta para `packages/plugins/sdk` de um checkout local. O gerador pode emitir dependência `workspace:*` dentro do workspace ou empacotar SDK e shared em `.paperclip-sdk` quando fora dele. Um projeto externo que precisa ser independente pode usar as versões publicadas exatas, como o Radar.

**Duas verificações antes do build.** A CLI e o gerador aceitam `environment`, mas as categorias válidas do manifesto desta versão são `connector`, `workspace`, `automation` e `ui`. Para um driver, escolha uma categoria válida que descreva o pacote, como `workspace`, e mantenha `environmentDrivers` e suas permissões. Além disso, confira se o gerador realmente criou os arquivos e se todas as referências locais são resolvíveis. No ensaio do pacote publicado, a chamada por `npm exec` terminou sem criar a pasta. A execução direta do entrypoint do gerador criou o projeto, com `workspace:*` no cenário observado. O Radar já resolve essa dependência pelo registro.

[Fluxo local oficial](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/doc/plugins/LOCAL_PLUGIN_DEVELOPMENT.md) · [Implementação do gerador](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/plugins/create-paperclip-plugin/src/index.ts) · [CLI](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/cli/src/commands/client/plugin.ts) · [Presets de build](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/plugins/sdk/src/bundlers.ts)

## 10. Projetos para estudar e ideias para desenvolver

### Exemplos reais do repositório

| Projeto | O que examinar | Lição reutilizável |
|---|---|---|
| [Hello World](https://github.com/paperclipai/paperclip/tree/v2026.1221.0/packages/plugins/examples/plugin-hello-world-example) | `src/manifest.ts` e `src/worker.ts` | Quanto código é necessário para um único widget |
| [Authoring Smoke](https://github.com/paperclipai/paperclip/tree/v2026.1221.0/packages/plugins/examples/plugin-authoring-smoke-example) | Evento, estado, dado, ação e widget | Como conferir a comunicação entre lados |
| [Kitchen Sink](https://github.com/paperclipai/paperclip/tree/v2026.1221.0/packages/plugins/examples/plugin-kitchen-sink-example) | Slots, modal, jobs, ferramentas, webhook e diagnóstico | Como exercitar muitos recursos. Não copie todas as permissões para um projeto menor |
| [File Browser](https://github.com/paperclipai/paperclip/tree/v2026.1221.0/packages/plugins/examples/plugin-file-browser-example) | Entrada no projeto, aba e integração com comentários | Como usar contexto de projeto e tarefa |
| [Orchestration Smoke](https://github.com/paperclipai/paperclip/tree/v2026.1221.0/packages/plugins/examples/plugin-orchestration-smoke-example) | Migração, rotas, relações, subtarefas e documentos | Como testar coordenação com persistência |
| [Workspace Diff](https://github.com/paperclipai/paperclip/tree/v2026.1221.0/packages/plugins/plugin-workspace-diff) | Aba Changes em dois tipos de workspace e visualização de diferenças | Exemplo de UI rica com uma biblioteca especializada e processamento do lado do servidor |
| [LLM Wiki](https://github.com/paperclipai/paperclip/tree/v2026.1221.0/packages/plugins/plugin-llm-wiki) | Rotas de API, navegação contextual, habilidades, agente e rotinas | Referência para um aplicativo inteiro integrado à governança do Paperclip |
| [Provedores de sandbox](https://github.com/paperclipai/paperclip/tree/v2026.1221.0/packages/plugins/sandbox-providers) | Drivers e ciclo de recursos | Referência avançada para infraestrutura de execução |

### Três propostas com decisões técnicas

**Central de operações comerciais.** Comece com `page`, `sidebar`, `routeSidebar` e `detailTab` para projetos. Guarde a relação pedido ↔ tarefa via `entities` e mantenha cursor por empresa. Uma conexão fornece `consultar_pedido` ao agente. O webhook atualiza a relação e envia um aviso de atualização à tela. Para testar a integração, envie a mesma entrega três vezes e confira se apenas uma tarefa foi criada. Só inclua uma capacidade de escrita quando o fluxo que cria a tarefa entrar no escopo.

**Revisão de qualidade.** Use `detailTab` e um launcher de tarefa com `openDrawer`. Consulte documentos e relações. A ação de solicitar revisão cria uma interação ou comentário com ator identificado. O histórico fica visível na própria tarefa. Comece sem permissões de aprovação. Confirme que o worker recusa uma tentativa de aprovação de quem só tem acesso de leitura.

**Observatório de custos.** Combine `dashboardWidget` e `page`, use `TimeseriesChart` e filtros de projeto. Escolha a fonte de custo no protótipo antes de desenhar o relatório. Para uma tarefa há resumo de orquestração. Para um histórico, investigue `cost_events` entre as tabelas permitidas e as regras de leitura. Valide período, fuso, unidade de cobrança e cobertura dos dados. Um recorte de 50 registros não pode aparecer como custo total da empresa.

## 11. Instalar, diagnosticar e atualizar

### Desenvolvimento local

Com uma instância de teste autogerida já em execução, CLI compatível e autorização administrativa, rode da pasta do plugin compilado. Verifique primeiro qual servidor receberá o pacote. O comando de instalação altera a instância.

```bash
paperclipai plugin target
paperclipai plugin install --local "$PWD"
paperclipai plugin list
paperclipai plugin inspect oficina.radar
paperclipai plugin health oficina.radar
paperclipai plugin ui-contributions
paperclipai plugin logs oficina.radar
```

O caminho precisa estar legível **no sistema de arquivos do servidor**. Um Mac e um contêiner podem ver caminhos distintos. Se o servidor estiver em contêiner, monte a pasta e use o caminho que o processo consegue resolver. Via API, o corpo de `POST /api/plugins/install` para uma pasta é `{"packageName":"/caminho/no/servidor/radar","isLocalPath":true}`. Use um cliente autenticado e respeite a política de origem da instância.

Pela interface, procure **Settings → System plugins**. A rota de referência é `/:companyPrefix/company/settings/instance/plugins` e pode estar oculta pela distribuição. O gerenciador lista pacotes incluídos e instalados. Para o Radar, confirme `ready`, procure o link lateral, abra `/ACME/radar-bloqueios` substituindo `ACME` pelo prefixo real e confira o dashboard.

### Diagnóstico por sintoma

| Sintoma | Onde conferir | Correção provável |
|---|---|---|
| O servidor responde 403 ao instalar | Papel administrativo, política da distribuição e origem | Confirmar se é gerenciada. Um pacote externo exige implantação compatível |
| O servidor não encontra o manifesto | `package.json`, caminhos reais e conteúdo do pacote | Gerar `dist` antes de instalar e conferir `npm pack --dry-run` |
| Worker encerra logo após iniciar | Logs e `dist/worker.js` | Executar `runWorker(plugin, import.meta.url)`, eliminar dependências ausentes e reservar stdout para RPC |
| `ready`, mas não aparece a tela | `ui-contributions`, slot, entidade e `exportName` | Conferir se a versão do frontend monta aquele slot e se o módulo exporta o nome exato |
| Erro ao importar React ou hook | Bundle final, imports externos e carregamento da ponte | Usar presets, evitar React duplicado e testar dentro do host |
| `CAPABILITY_DENIED` | Método RPC e manifesto instalado | Declarar somente a permissão necessária e rever o fluxo de atualização |
| `INVOCATION_SCOPE_DENIED` | Empresa autorizada, ator e recurso | Preservar o escopo da invocação. Não escolher a primeira empresa como padrão |
| `WORKER_UNAVAILABLE` ou `TIMEOUT` | Saúde, reinícios e operações pendentes | Reduzir duração, separar trabalho longo e conferir efeitos antes de repetir |
| Rota de API retorna 404 | Versão do servidor, prefixo, método e `routeKey` | Comparar a rota registrada e o alvo da CLI antes de reescrever o plugin |
| Agente não vê a ferramenta | Catálogo, conexão e concessões | Configurar uma conexão com permissão para aquele agente |
| O servidor não entra em repouso | `onIdleDrain`, filas, jobs e entregas | Contabilizar trabalho pendente. Nunca declarar ociosidade artificialmente |

**Particularidade da CLI nesta release.** Ao ler a implementação, `plugin bridge:data` e `plugin bridge:action` parecem anexar a chave à URL `/bridge/.../:key`. O roteador analisado registra `/bridge/data` e `/bridge/action` com chave no corpo e, como alternativas, `/data/:key` e `/actions/:key`. Se houver 404, confirme a versão e use os hooks ou os endpoints verificados. Trata-se de uma divergência identificada no código, sem ensaio HTTP. [CLI](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/cli/src/commands/client/plugin.ts#L833-L842) · [Rotas](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/routes/plugins.ts#L1433-L1790)

### Publicação e manutenção

1. **Prepare o pacote.** Use um nome npm sob seu controle. Defina versão semântica, `apiVersion: 1`, `minimumHostVersion` quando cabível, scripts e `files`. Alinhe versão npm e manifesto. O Radar é privado por padrão. Para publicar um derivado, revise identidade, licença, visibilidade e dependências antes de alterar `private`.
2. **Teste o artefato.** Inclua bundles, migrações, arquivos de habilidades e recursos que o manifesto lê. Retire credenciais e caminhos de desenvolvimento. O carregador npm analisado usa `--ignore-scripts`. Não dependa de `postinstall` para produzir o plugin. Uma dependência externa do worker precisa estar disponível em runtime.
3. **Distribua.** Em uma instalação autogerida compatível, prefira registro npm público ou privado e versão fixa, por exemplo `paperclipai plugin install @acme/controle --version 1.0.0` após publicar o pacote. Um URL de repositório GitHub não é o fluxo oficial de instalação. Para desenvolvimento, faça checkout e instale pelo caminho.
4. **Planeje a infraestrutura.** Instalação dinâmica pressupõe npm, rede e armazenamento persistente gravável. Com múltiplas réplicas, providencie distribuição e consistência dos artefatos. Uma imagem própria pode fornecer plugins pré-compilados por catálogo de distribuição, com versão e digest. Isso requer controle da imagem.
5. **Acompanhe os estados.** `installed` indica registro, `ready` operação, `disabled` suspensão, `error` falha, `upgrade_pending` revisão de novas permissões e `uninstalled` remoção lógica. Revise ampliações de acesso antes de ativá-las.
6. **Reversão.** Mantenha artefato anterior, cópia dos dados e estratégia compatível de migração. Em incidente, desabilite antes de considerar remoção. Reverter o código não desfaz alterações no banco nem efeitos externos. Não use `uninstall --force` como diagnóstico. Limpeza definitiva pode eliminar estado e configuração.

[Gerenciador](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/pages/PluginManager.tsx) · [Instalação de pacotes](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/services/plugin-loader.ts#L1337-L1428) · [Ciclo de vida](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/services/plugin-lifecycle.ts) · [Distribuição por imagem](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/doc/plugins/DISTRIBUTION-PLUGINS.md)

## 12. Especificação para a futura habilidade

Sugiro o nome `paperclip-plugin-builder`. Acione a habilidade para criar, adaptar, diagnosticar ou portar um plugin de sistema do Paperclip. O resultado esperado é um pacote que se possa compilar e verificar, com permissões explicadas. Se o objetivo for apenas instruções de agente ou um novo adapter, encaminhar para o mecanismo correspondente.

### Entradas e decisões

Descubra primeiro o que estiver disponível no projeto ou na instância autorizada. Pergunte apenas sobre decisões que mudem a implementação e permaneçam indefinidas. Registre versão ou commit, tipo de implantação, empresas atendidas, usuários e agentes autorizados, jornada principal, superfícies desejadas, dados lidos e alterados, integração externa, persistência e destino de distribuição.

| Se o pedido mencionar… | Investigar primeiro | Resultado esperado |
|---|---|---|
| “Uma tela completa” | Rota disponível, `page`, `sidebar` e `routeSidebar` | Caminho navegável, filtros, estados de UI e teste de troca de empresa |
| “Um botão na tarefa” | `toolbarButton`, launcher, `entityId` e ações | Comando validado no servidor e feedback de falha |
| “Informação dentro do comentário” | `commentAnnotation`, `parentEntityId` ou `objectReferences` | Dado autorizado e representação compatível com o local |
| “Sincronizar com sistema X” | Evento, webhook, identidade externa, API, cursor e idempotência | Reprocessamento sem duplicação e política de falha |
| “Agente deve usar X” | Conector existente, `apps`, risco e concessão | Ferramenta disponível apenas após configurar e conceder |
| “Criar automaticamente equipe e rotina” | Recursos gerenciados, dependências e custo | Reconciliação repetível por empresa e tratamento de refs ausentes |
| “Funcionar na Cloud” | Política de instalação e catálogo | Explicação de viabilidade antes de iniciar desenvolvimento específico |
| “Modificar qualquer tela” | Montagem real no frontend da versão alvo | Slot comprovado ou alternativa explicitando o limite |

### Instruções centrais sugeridas para o SKILL.md

1. Identifique a release alvo. Sem acesso ao host, use uma release pública explicitamente identificada e marque a compatibilidade como pendente de validação no destino.
2. Converta a jornada em uma tabela de rastreabilidade. Para cada recurso, registre **tela ou gatilho → handler → operação de domínio → permissão → empresa e ator → efeito → teste**.
3. Verifique cada ponto de montagem no frontend e cada método no tipo público, no mapeamento RPC e no serviço do backend. Consulte apenas as referências necessárias à tarefa. Não copie permissões de exemplos grandes.
4. Escolha o gerador compatível ou um pacote independente. Fixe versões, valide o manifesto compilado e confira caminhos, identificadores e exports. Use o SDK da UI só no navegador e o SDK raiz no worker.
5. Separe leitura, comando e trabalho assíncrono. Revalide escopo, autorização e entradas no servidor. Trate falha, entrega duplicada, concorrência, privacidade e recuperação segundo o risco da operação.
6. Execute typecheck, build, validação de esquema, testes de comportamento e inspeção do pacote. Se houver host de teste autorizado, valide instalação, navegação, chamadas e desativação. Relate com precisão o nível atingido.
7. Entregue código-fonte, lockfile, instruções, versão compatível, permissões justificadas, resultados, limitações e reversão. Publicar, instalar em produção, conceder acessos ou executar operações com efeitos externos exige escopo apropriado.

### Organização proposta

```text
paperclip-plugin-builder/
  SKILL.md                         decisões, sequência e critérios de conclusão
  references/
    guia.md                        este guia, com leitura por seção
    catalogo-paperclip.json         inventário versionado, renovável
  templates/radar/                    exemplo independente de leitura
  scripts/                         verificações repetíveis quando implementadas
```

O JSON separa `constantes`, `slots` com evidências, `launchers_com_montagem_observada`, `ctx`, `hooks_worker`, `rpc_capability`, `restricoes` e o delta de `master`. Um valor `null` em `rpc_capability` significa ausência de capability específica **nesse mapa**. Sempre confira as proteções adicionais do servidor. Não use o JSON como substituto do esquema do SDK.

**Verificações automatizáveis.** Aplicar `pluginManifestV1Schema.parse` ao objeto compilado, verificar se cada export existe, se os arquivos declarados estão no pacote, se as permissões dos slots foram incluídas, se a rota não é reservada e se as chaves de ferramentas estáticas têm handlers. Na instalação, conferir colisões com plugins já presentes. A validação de esquema isolada não cobre essas verificações todas.

### Casos de avaliação da habilidade

| Pedido de teste | O que deve passar | Erro que deve ser detectado |
|---|---|---|
| Painel de bloqueios | Filtra empresa e status, interpreta lista vazia e limite | Exibir registros da empresa anterior ou solicitar escrita |
| Aba para uma meta | Detecta ausência de montagem comprovada para `goal` | Prometer a aba porque o enum aceita `goal` |
| Integração com webhook duplicado | Valida remetente, empresa e entrega uma vez o efeito desejado | Criar duas tarefas após reenvio |
| Ferramenta de escrita | Testa concessão, recusa e efeitos com aprovação | Usar empresa ou ator fornecido nos argumentos pelo modelo |
| Atualização após migração | Mantém script aplicado e acrescenta nova migração | Alterar checksum de migração já executada |
| Relatório financeiro | Identifica fonte e unidade, explicita recorte | Inventar `ctx.costs.list` ou apresentar amostra como total |
| Alvo Cloud gerenciado | Explica restrição e avalia catálogo ou integração por API compatível | Instruir instalação externa que o servidor bloqueia |

## 13. Validação, diferenças entre versões e fontes

### O que foi executado

No exemplo Radar usei Node 24.21.0 e os pacotes publicados `@paperclipai/plugin-sdk` e `@paperclipai/shared` em `2026.1221.0`. A verificação TypeScript, o build e **nove testes** passaram.

- Validação de categoria e rota reservada, conferência de APIs ausentes no harness, validação do manifesto compilado e dos exports.
- Separação de empresas, filtro por status e redução de campos, limite de resultados, rejeição de empresa ausente e teste sem `issues.read`.
- Inicialização do processo real `dist/worker.js` por stdio com host JSON-RPC simulado. Um `companyId` conflitante nos parâmetros da UI foi substituído pelo escopo da chamada.
- Renderização React estática das três superfícies com ponte simulada, incluindo troca de empresa, link correto, estado sem empresa e falha sem detalhes internos.

**Ainda exige teste no destino.** Instalar em host descartável da release escolhida, cruzar privilégios com duas empresas, testar tarefas privadas, conferir o módulo carregado pelo navegador, navegar de fato pelos links, revisar tema e largura, alterar um bloqueio e atualizar a consulta. Reiniciar, desabilitar e certificar-se de que a contribuição desaparece. Em plugins com escrita, adicionar testes de concorrência, auditoria, aprovação, migração e reversão. Nenhum teste simulado demonstra por si só isolamento end-to-end.

### O que mudou na linha de desenvolvimento

A referência de implantação é a [tag v2026.1221.0](https://github.com/paperclipai/paperclip/tree/v2026.1221.0), que correspondia a `latest` no npm na pesquisa. Comparei com [master no commit e6dc684](https://github.com/paperclipai/paperclip/commit/e6dc684e3829330fffa488432f68b9631191f327). O código de desenvolvimento declara **26 slots**, nove além dos 17 da release.

| Grupo | Adições observadas somente na comparação com master |
|---|---|
| Membros e menu de conta | `companyMembersHeaderAction`, `sidebarFooterAction`, `sidebarAccountMenuAction`, `sidebarAccountMenuHeaderMeta` |
| Configuração inicial | `chatSetupMethod`, `onboardingStepBanner` |
| Período de avaliação | `trialBlockedBanner`, `trialGateOverlay` |
| Público de acesso a recursos | `resourceAccessAudience` |

O [mapa de permissões dessa revisão](https://github.com/paperclipai/paperclip/blob/e6dc684e3829330fffa488432f68b9631191f327/server/src/services/plugin-capability-validator.ts#L161-L188) associa as nove a `ui.action.register`. Há também novas capacidades para equipes, provedores de IA e serviços operados pela distribuição. Isso não comprova disponibilidade em toda instalação. Por exemplo, o [adaptador de público de acesso](https://github.com/paperclipai/paperclip/blob/e6dc684e3829330fffa488432f68b9631191f327/ui/src/components/teams/ResourceAccessAudiencePicker.tsx#L513-L522) está condicionado a uma opção de desenvolvimento. Uma habilidade deve revalidar esses pontos a cada atualização.

### Hierarquia de fontes

1. **Contrato publicado.** [SDK npm](https://www.npmjs.com/package/@paperclipai/plugin-sdk/v/2026.1221.0), [shared npm](https://www.npmjs.com/package/@paperclipai/shared/v/2026.1221.0), [gerador npm](https://www.npmjs.com/package/@paperclipai/create-paperclip-plugin/v/2026.1221.0), [tipos do manifesto](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/shared/src/types/plugin.ts) e [esquema](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/shared/src/validators/plugin.ts).
2. **Comportamento da versão alvo.** [Servidor](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/routes/plugins.ts), [permissões](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/services/plugin-capability-validator.ts), [serviços](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/server/src/services/plugin-host-services.ts), [rotas de UI](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/App.tsx), [contribuições](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/ui/src/plugins/slots.tsx), [testes do SDK](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/plugins/sdk/src/testing.ts).
3. **Intenção e aprendizagem.** [Autoria](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/doc/plugins/PLUGIN_AUTHORING_GUIDE.md), [desenvolvimento local](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/doc/plugins/LOCAL_PLUGIN_DEVELOPMENT.md), [especificação extensa](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/doc/plugins/PLUGIN_SPEC.md), [documentação de administração](https://github.com/paperclipai/paperclip-docs/blob/eb720a44a71ecf0ea33d001e7d80857306d03460/docs/administration/plugins.md), [guia do SDK](https://github.com/paperclipai/paperclip-docs/blob/eb720a44a71ecf0ea33d001e7d80857306d03460/docs/reference/plugins/sdk.md) e [exemplos](https://github.com/paperclipai/paperclip/tree/v2026.1221.0/packages/plugins/examples).
4. **Evolução.** Compare os [enums da release](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/packages/shared/src/constants.ts) com os [enums de desenvolvimento](https://github.com/paperclipai/paperclip/blob/e6dc684e3829330fffa488432f68b9631191f327/packages/shared/src/constants.ts). Atualize o catálogo, o conjunto de testes e o exemplo juntos. Na ausência de um teste no host, identifique a conclusão como análise estática.

