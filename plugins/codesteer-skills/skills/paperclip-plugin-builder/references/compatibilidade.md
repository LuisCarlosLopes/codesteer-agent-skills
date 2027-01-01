# Versões, geração e verificação

## Determinar a versão alvo

A referência do pacote é `v2026.1221.0`. Consulte `catalogo-paperclip.json` para tag, commit, fontes e diferenças observadas na data da pesquisa. Para identificar o destino, confira versão de servidor e frontend e os pacotes efetivamente instalados. Em uma instância autorizada, `paperclipai plugin target` ajuda a identificar a API. A versão do CLI isoladamente não prova a versão do host.

Para outra release, consulte os mesmos caminhos da lista `fontes` no commit ou tag correspondente e os tipos da versão publicada de `@paperclipai/plugin-sdk` e `@paperclipai/shared`. Use a biblioteca instalada, seus arquivos .d.ts, exemplos da release, rotas e testes. Verifique no mínimo os elementos usados pela jornada.

| Dúvida | Arquivo no repositório oficial |
|---|---|
| Campos, nomes, restrições cruzadas | `packages/shared/src/constants.ts`, `types/plugin.ts` e `validators/plugin.ts` dentro de `packages/shared/src` |
| Clientes públicos, configuração e registro | `packages/plugins/sdk/src/types.ts`, `define-plugin.ts`, `worker-rpc-host.ts` |
| Métodos de serviço e permissões | `packages/plugins/sdk/src/host-client-factory.ts`, `server/src/services/plugin-capability-validator.ts` e `plugin-host-services.ts` |
| Rotas, credenciais e instalação | `server/src/routes/plugins.ts` e `server/src/services/plugin-loader.ts` |
| Telas e gestos disponíveis | `ui/src/plugins/slots.tsx`, `launchers.tsx`, `ui/src/App.tsx`, consumidores nas páginas e componentes |
| Mudanças de build | `packages/plugins/sdk/src/bundlers.ts` e `packages/plugins/create-paperclip-plugin/src/index.ts` |

Não converta automaticamente um nome RPC em chamada `ctx`. Por exemplo, a versão congelada tem `costs.read` sem um cliente público `ctx.costs.list`. Um slot aceito pelo esquema também pode não ter montagem em uma página específica.

Ao portar, atualize ambas as dependências fixadas e o lockfile com o gerenciador do projeto. Ajuste os testes de versão. Não altere só o campo `versao` do catálogo. Gere uma cópia local com referências, constantes, mapeamentos, restrições e evidência de montagem da release alvo. Use `--catalog` se o verificador também for compatível com os contratos dessa versão. Se houver divergência, substitua as verificações afetadas por testes dos contratos reais e registre os limites. Preserve o inventário instalado.

## Scripts da habilidade

Use Node 24.11 ou superior. Os scripts aceitam `--help`. Sempre confira o diretório e o `package.json` local antes de rodar npm. Não instale dependências no diretório da habilidade.

### create.mjs

Recebe modo, pasta nova, nome npm com escopo, título e autor. O modo pode ser `app`, `automation` ou `connector`. O gerador aceita identificadores simples com letras minúsculas, números e hífens. Essa convenção não limita o SDK. Cria pacote privado com SDK fixado, lockfile, fontes, testes e README. Não instala dependências, não chama servidores e não substitui diretórios existentes. Cada modelo contém uma função de demonstração com testes. Reescreva-os para a tarefa real.

### verify.mjs

```bash
node "$SKILL/scripts/verify.mjs" . --probe --out ../pacote-0.1.0.tgz
```

Para pacote independente ESM no formato dos modelos, exige build já realizado, npm, SDK e shared instalados localmente. Valida o schema do shared, a versão do inventário, os entrypoints, duplicatas, permissões de slots, exports carregáveis em Node, rotas, migrações e arquivos empacotados. Faz `npm pack --ignore-scripts` em área temporária, inspeciona o inventário, emite o hash de integridade e só copia o .tgz se `--out` for informado. O diretório pai do destino deve existir. Não sobrescreve o arquivo. O campo `private` evita publicação acidental e não impede gerar tarball local.

A importação do manifesto e dos módulos da interface executa código local. Revise fontes e artefatos antes. `--probe` também executa o setup do worker com o harness e observa registros de jobs, conectores, ferramentas e ações de launcher, além dos hooks de API, webhook e ciclo obrigatório de agentes. Não use em código desconhecido ou com efeitos externos de inicialização. A sondagem não reproduz o isolamento de um host. Se o pacote exigir navegador ao importar, outro layout de monorepo ou um bootstrap especial, use testes dedicados.

O script não prova correspondência de todas as chamadas do worker com permissões, ausência de segredos, política de acesso, validade das migrações, disponibilidade de todas as telas ou autorização do gateway. Revise avisos de montagem, conteúdo final, dependências e documentação. Corrija a origem de uma incompatibilidade antes da entrega. 



### smoke.mjs

Execute `node "$SKILL/scripts/smoke.mjs" /caminho/pacote.tgz 2026.1221.0` para um pacote produzido pelo projeto confiável. Requer o executável tar. O script extrai em uma pasta temporária, importa o manifesto e inicia o worker compilado diretamente da distribuição, sem instalar dependências. Envia initialize por stdio, admite log e assinatura de evento na inicialização, confere a resposta e o encerramento. Remove os arquivos temporários ao terminar. Não conecta ao servidor Paperclip nem renderiza a UI. É adequado para os exemplos autocontidos. É um teste de empacotamento, não um mecanismo de segurança. Importar módulos e executar o worker pode disparar efeitos se o código contiver chamadas externas.
