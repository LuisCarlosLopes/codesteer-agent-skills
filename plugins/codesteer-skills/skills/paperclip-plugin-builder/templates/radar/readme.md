# Radar de bloqueios

Exemplo independente e somente leitura para o Paperclip `2026.1221.0`. Inclui página `/:companyPrefix/radar-bloqueios`, link lateral e widget de dashboard. O pacote npm `@oficina/radar` é ilustrativo, privado e não publicado. A chave no Paperclip é `oficina.radar`.

## Rodar os testes

Use Node ≥ 24.11.0 e npm dentro desta pasta. O ambiente usado na verificação foi Node 24.21.0.

```bash
npm ci
npm run typecheck
npm test
npm pack --dry-run
```

`npm test` compila o projeto usando os presets do SDK, verifica os contratos de versão, inicia o worker com um servidor JSON-RPC simulado e renderiza as interfaces com uma ponte simulada. Os testes que inspecionam a ponte interna são específicos desta release. O código de produção usa os hooks públicos. Para gerar somente os três artefatos em `dist`, use `npm run build`. Para recompilação contínua use `npm run dev`.

## Instalar para desenvolvimento

Use um servidor de teste autogerido compatível com gerenciamento de plugins permitido, a CLI correspondente e acesso administrativo. A pasta precisa estar acessível pelo mesmo caminho no servidor. Confira o resultado do primeiro comando antes de instalar. O segundo comando altera a instância.

```bash
paperclipai plugin target
paperclipai plugin install --local "$PWD"
paperclipai plugin inspect oficina.radar
paperclipai plugin health oficina.radar
paperclipai plugin ui-contributions
```

Abra o dashboard e o link lateral. Confira os resultados em uma empresa com bloqueios e uma sem bloqueios. O widget mostra até 3 itens e a busca da página cobre até 50 tarefas bloqueadas. A indicação 50+ significa que há mais registros. O plugin lê apenas campos necessários ao resumo e não altera tarefas. A lista depende das regras de visibilidade do host. Confira a navegação, o modo escuro e a autorização em uma instância de teste antes de usar dados reais.

## Permissões

- `issues.read` permite consultar tarefas no worker.
- `ui.page.register` registra a página.
- `ui.sidebar.register` registra a navegação.
- `ui.dashboardWidget.register` registra o widget.

Para suspender o exemplo instalado, use `paperclipai plugin disable oficina.radar`. O pacote deve ser revisado como código confiável. Nenhuma instalação real foi feita durante a preparação deste exemplo. Ao reutilizar, troque nome, autor, IDs e rotas e revise o caso de ociosidade se adicionar timers ou operações em segundo plano.

[Guia oficial](https://github.com/paperclipai/paperclip/blob/v2026.1221.0/doc/plugins/PLUGIN_AUTHORING_GUIDE.md)

