#!/usr/bin/env node
import { readFileSync, writeFileSync, mkdirSync, copyFileSync, existsSync } from "node:fs";
import { dirname, resolve, join } from "node:path";
import { fileURLToPath } from "node:url";

const home = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const [mode, dest, name, displayName, author, extra] = process.argv.slice(2);
const guide = "node create.mjs app|automation|connector PASTA @escopo/pacote 'Nome' 'Autor'";
const check = (ok, msg) => { if (!ok) throw new Error(msg); };
if (!mode || mode === "--help") { console.log(guide); process.exit(mode ? 0 : 1); }
check(["app","automation","connector"].includes(mode) && !!dest && !!name && !!displayName && !!author && !extra, guide);
check(/^@[a-z0-9]+(?:-[a-z0-9]+)*\/[a-z0-9]+(?:-[a-z0-9]+)*$/.test(name) && name.length <= 100, "Use @escopo/nome em minúsculas e hífens (até 100 caracteres para este gerador).");
check([displayName,author].every(x=>x.trim()===x && !/[\x00-\x1f]/.test(x) && x.length<=100), "Revise os nomes de exibição e autor.");
const root = resolve(dest);
check(!existsSync(root), "A pasta já existe. Escolha um destino novo.");
const [scope, slug] = name.slice(1).split("/");
const id = scope + "." + slug;
const catalog = JSON.parse(readFileSync(join(home,"references/catalogo-paperclip.json")));
const radar = join(home, "templates/radar");
const starters = join(home, "templates/starters");
const src = join(starters, mode);
const ui = mode === "app";
const appSlug = scope + "-" + slug;
const route = appSlug;
if (ui) check(!catalog.constantes.PLUGIN_RESERVED_COMPANY_ROUTE_SEGMENTS.includes(route), "Rota reservada pelo host.");
const settings = {
  app: ["ui","Anotações por usuário e empresa com leitura e gravação.",["plugin.state.read","plugin.state.write","ui.page.register","ui.sidebar.register"]],
  automation: ["automation","Marca tarefas observadas em issue.created e permite consultar a marca.",["events.subscribe","issues.read","plugin.state.read","plugin.state.write"]],
  connector: ["connector","Consulta o status de uma tarefa pelo ID na empresa da execução.",["connectors.provide","issues.read"]]
};
const [category, description, capabilities] = settings[mode];
const why = {
  "ui.page.register":"monta a tela de anotações", "ui.sidebar.register":"registra o acesso lateral",
  "issues.read":"confere a tarefa visível na empresa ativa", "connectors.provide":"fornece a ferramenta de leitura ao catálogo",
  "plugin.state.read":ui?"recupera a anotação do usuário":"lê a marca da tarefa",
  "plugin.state.write":ui?"persiste a anotação do usuário":"persiste a marca da tarefa",
  "events.subscribe":"observa a criação de tarefas"
};
const pkg = JSON.parse(readFileSync(join(radar,"package.json")));
const lock = JSON.parse(readFileSync(join(radar,"package-lock.json")));
pkg.name = lock.name = lock.packages[""].name = name;
pkg.description = description;
pkg.author = author;
check(pkg.devDependencies["@paperclipai/plugin-sdk"] === catalog.versao.slice(1), "Versão de referência inconsistente.");
if (!ui) {
  delete pkg.paperclipPlugin.ui;
  delete lock.packages[""].peerDependencies;
  delete pkg.peerDependencies;
}
const manifest = {id, apiVersion:1, version:pkg.version, displayName, description, author,
  categories:[category], capabilities, entrypoints:{worker:"./dist/worker.js"}};
if (ui) {
  manifest.entrypoints.ui = "./dist/ui";
  manifest.ui = { slots: [
    { type:"page", id:"main", displayName, exportName:"Page", routePath:route },
    { type:"sidebar", id:"navigation", displayName, exportName:"Navigation" }
  ] };
}
if (mode === "connector") {
  manifest.apps = [{schemaVersion:1, slug:appSlug, name:displayName, description, categories:["data"],
    branding:{logoUrl:"/brands/apps/api-key-generic.svg"}, urlPatterns:[],
    methods:[{key:"default", label:"Conectar", transport:"plugin", auth:"none", ownershipModes:["customer"],
      whenToUse:description, guidanceMd:"Informe o ID da tarefa.", riskTier:"S1",
      settingsSchema:{type:"object", properties:{}, additionalProperties:false},
      tools:{kind:"static", list:[{name:"issue_status", displayName:"Consultar status", description, risk:"read",
        parametersSchema:{ type:"object", properties:{id:{type:"string"}}, required:["id"], additionalProperties:false }
      }]}
    }]
  }];
}
const file = (p,v) => writeFileSync(join(root,p),v+"\n",{flag:"wx"});
const fmt = x => JSON.stringify(x,null,2);
mkdirSync(dirname(root),{recursive:true});
mkdirSync(root);
mkdirSync(join(root,"src"));
mkdirSync(join(root,"tests"));
file("package.json",fmt(pkg));
file("package-lock.json",fmt(lock));
file(".gitignore","node_modules/\ndist/\n*.tgz\n.env\n.env.*");
file("src/manifest.ts",'import type { PaperclipPluginManifestV1 } from "@paperclipai/plugin-sdk";\n\nconst manifest = '+fmt(manifest)+' satisfies PaperclipPluginManifestV1;\n\nexport default manifest;');
copyFileSync(join(radar,"tsconfig.json"),join(root,"tsconfig.json"));
copyFileSync(join(src,"worker.ts"),join(root,"src/worker.ts"));
copyFileSync(join(src,"behavior-test.mjs"),join(root,"tests/behavior.test.mjs"));
copyFileSync(join(starters,"contract-test.mjs"),join(root,"tests/contract.test.mjs"));
if (ui) {
  mkdirSync(join(root,"src/ui"));
  copyFileSync(join(src,"index.tsx"),join(root,"src/ui/index.tsx"));
  file("src/ui/identity.ts","export const title = "+JSON.stringify(displayName)+";\nexport const route = "+JSON.stringify(route)+";");
}
file("esbuild.config.mjs",[
  'import esbuild from "esbuild";',
  'import { createPluginBundlerPresets } from "@paperclipai/plugin-sdk/bundlers";',
  'const config = createPluginBundlerPresets({ sourcemap:false'+(ui?', uiEntry:"src/ui/index.tsx"':'')+' }).esbuild;',
  'const builds = [config.worker, config.manifest, config.ui].filter(Boolean);',
  'if (process.argv.includes("--watch")) {',
  '  for (const opts of builds) await (await esbuild.context(opts)).watch();',
  '} else {',
  '  for (const opts of builds) await esbuild.build(opts);',
  '}'
].join("\n"));
const usage = ui ? "Entre como usuário e acesse /<prefixo>/"+route+". Digite, salve e recarregue. Usuários distintos devem ver textos separados. Edições concorrentes usam a última gravação."
  : mode==="automation" ? "Crie uma tarefa de teste. Consulte a chave de dados observed pela ponte do plugin com issueId na empresa ativa. Somente tarefas observadas após a ativação recebem a marca."
  : "Crie uma conexão para "+appSlug+", conceda acesso a um agente de teste e invoque issue_status com {id} para uma tarefa da empresa. O modelo não recebe credenciais.";
file("README.md",["# "+displayName,description,usage,"## Compatibilidade","Node >=24.11.0 e Paperclip "+catalog.versao+". Chave "+id+".",
  "## Permissões",...capabilities.map(c=>"- "+c+" — "+why[c]),"## Compilar e verificar","    npm ci\n    npm run typecheck\n    npm test\n    npm pack --dry-run",
  "Os testes usam um host simulado. npm run dev recompila continuamente. Revise o pacote antes de instalar em instância autogerida autorizada. O caminho deve ser legível pelo servidor.",
  '    paperclipai plugin target\n    paperclipai plugin install --local "$PWD"\n    paperclipai plugin inspect '+id+'\n    paperclipai plugin health '+id,
  "Para suspender o plugin use paperclipai plugin disable "+id+". Desabilitar preserva o estado e não reverte efeitos externos."].join("\n\n"));
console.log(JSON.stringify({root,id,mode,version:catalog.versao,capabilities},null,2));
