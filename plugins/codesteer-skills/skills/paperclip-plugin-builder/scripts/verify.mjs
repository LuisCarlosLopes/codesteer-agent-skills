#!/usr/bin/env node
// Executa módulos locais. Uso restrito a projetos revisados e confiáveis.
import { readFileSync, realpathSync, mkdtempSync, rmSync, copyFileSync, constants, readdirSync } from "node:fs";
import { resolve, join, dirname, relative, isAbsolute, sep } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { tmpdir } from "node:os";
import { execFileSync } from "node:child_process";
const usage = "node verify.mjs PASTA [--probe] [--out ARQUIVO.tgz] [--catalog ARQUIVO.json]";
const flags = process.argv.slice(2);
if (flags[0]==="--help") { console.log(usage); process.exit(0); }
const home = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const json = path => JSON.parse(readFileSync(path,"utf8"));
const requireOK = (ok,msg) => { if (!ok) throw new Error(msg); };
const warn = msg => console.error("AVISO · "+msg);
const load = path => import(pathToFileURL(path).href);
function unique(items,label) {
  const seen = new Set();
  for (const item of items) {
    requireOK(!seen.has(item),label+" duplicado: "+item);
    seen.add(item);
  }
}
async function probe(root,m,workerFile) {
  const harness = await load(join(root,"node_modules/@paperclipai/plugin-sdk/dist/testing.js"));
  const h = harness.createTestHarness({manifest:m});
  const registrations = new Set();
  for (const [name,method,n] of [["jobs","register",1],["tools","register",1],["connectors","register",2],["connectors","listTools",1],["actions","register",1]]) {
    if (!h.ctx[name]?.[method]) continue;
    const original=h.ctx[name][method].bind(h.ctx[name]);
    h.ctx[name][method]=(...args)=>{
      const key=[name,method,...args.slice(0,n)].join("/");
      requireOK(!registrations.has(key),"Registro duplicado: "+key);
      registrations.add(key);
      return original(...args);
    };
  }
  const worker=(await load(workerFile)).default?.definition;
  requireOK(typeof worker?.setup==="function","--probe requer export default definePlugin(...) no worker.");
  await worker.setup(h.ctx);
  try {
    const has = key=>requireOK(registrations.has(key),"Handler ausente em setup: "+key);
    for (const j of m.jobs??[]) has("jobs/register/"+j.jobKey);
    for (const t of m.tools??[]) has("tools/register/"+t.name);
    for (const a of m.apps??[]) for (const method of a.methods) {
      if (method.transport!=="plugin") continue;
      if (method.tools?.kind==="dynamic") has("connectors/listTools/"+a.slug);
      for(const t of method.tools?.list??[]) has("connectors/register/"+a.slug+"/"+t.name);
    }
    for (const l of [...(m.ui?.launchers??[]),...(m.launchers??[])]) if(l.action.type==="performAction") has("actions/register/"+l.action.target);
    for (const [active,key] of [[m.webhooks?.length,"onWebhook"],[m.apiRoutes?.length,"onApiRequest"],[m.agentLifecycle,"onAgentLifecycle"]]) {
      if (active) requireOK(typeof worker[key]==="function","Hook ausente: "+key);
    }
  } finally { await worker.onShutdown?.(); }
}

async function main(){
  const arg=flags.shift();
  requireOK(arg && !arg.startsWith("-"),usage);
  const root=realpathSync(arg);
  let out,runProbe=false,catalog=join(home,"references/catalogo-paperclip.json");
  while(flags.length) {
    const opt=flags.shift();
    if(opt==="--probe") runProbe=true;
    else if(opt==="--out" && flags.length) out=resolve(flags.shift());
    else if(opt==="--catalog" && flags.length) catalog=resolve(flags.shift());
    else throw new Error(usage);
  }
  if(out)requireOK(out.endsWith(".tgz"),"Use extensão .tgz");
  const pkg=json(join(root,"package.json")),cat=json(catalog);
  const cp=pkg.paperclipPlugin;
  requireOK(cp?.manifest,"package.json deve indicar paperclipPlugin.manifest");
  const packageDir=key=>join(root,"node_modules/@paperclipai",key);
  const v=json(join(packageDir("plugin-sdk"),"package.json")).version;
  const sharedRoot=packageDir("shared");
  const info=json(join(sharedRoot,"package.json"));
  requireOK(info.version===v,"A versão instalada de shared difere do SDK.");
  requireOK("v"+v===cat.versao,"Catálogo "+cat.versao+" incompatível com SDK "+v+". Forneça --catalog da versão alvo ou valide diretamente com os contratos dessa versão.");
  const shared=await load(resolve(sharedRoot,info.exports["."].import));
  for(const [name,entries] of Object.entries(cat.constantes)){
    if(Array.isArray(shared[name])) requireOK(JSON.stringify(entries)===JSON.stringify(shared[name]),"Catálogo divergente de "+name);
  }
  const pathOf = name =>{
    requireOK(typeof name==="string" && name && !isAbsolute(name),"Caminho de pacote inválido: "+name);
    const file=resolve(root,name),rel=relative(root,realpathSync(file));
    requireOK(rel && !isAbsolute(rel) && rel!==".." && !rel.startsWith(".."+sep),"Arquivo fora do pacote: "+name);
    return file;
  };
  const manifestFile=pathOf(cp.manifest);
  const raw=(await load(manifestFile)).default;
  const parsed=shared.pluginManifestV1Schema.safeParse(raw);
  requireOK(parsed.success,parsed.success ? "" : parsed.error.issues.map(i=>i.path.join(".")+" — "+i.message).join("\n"));
  const m=parsed.data;
  const ignored=Object.keys(raw).filter(k=>!(k in m));
  requireOK(!ignored.length,"Campos de manifesto ignorados pelo schema: "+ignored.join(", "));
  requireOK(m.version===pkg.version,"Versão npm diferente da versão do manifesto.");
  const worker=pathOf(m.entrypoints.worker);
  if(cp.worker) requireOK(pathOf(cp.worker)===worker,"Entradas do worker divergentes.");
  const files=[manifestFile,worker];
  const slots=m.ui?.slots??[], launches=[...(m.ui?.launchers??[]),...(m.launchers??[])];
  const caps=new Set(m.capabilities);
  const need=c=>requireOK(c && caps.has(c),"Falta capability: "+c);
  unique(m.capabilities,"Capability");
  unique(slots.map(s=>s.id),"ID de slot");
  unique(launches.map(l=>l.id),"ID de launcher");
  for (const type of ["page","companySettingsPage"]) unique(slots.filter(s=>s.type===type&&s.routePath).map(s=>s.routePath),"Rota de "+type);
  const exportsNeeded=new Set();
  for(const s of slots){
    const meta=cat.slots[s.type];
    requireOK(meta,"Slot desconhecido no catálogo: "+s.type);
    need(meta.capability);
    exportsNeeded.add(s.exportName);
    if(s.type==="routeSidebar") requireOK(slots.some(p=>p.type==="page"&&s.routePath===p.routePath),"routeSidebar sem página correspondente.");
    if(["detailTab","toolbarButton","contextMenuItem","taskDetailView"].includes(s.type))
      for(const t of s.entityTypes??[]) if(!meta.observado.split(/,\s*/).includes(t)) warn("Montagem não confirmada: "+s.type+" para "+t);
  }
  const resources=[];
  for(const l of launches){
    need(cat.slots[l.placementZone]?.capability);
    if(!Object.hasOwn(cat.launchers_com_montagem_observada,l.placementZone)) warn("Montagem de launcher não confirmada: "+l.placementZone);
    if(["openModal","openDrawer","openPopover"].includes(l.action.type)){
      if (l.render?.environment==="iframe" && !l.exportName) resources.push(l.action.target);
      else exportsNeeded.add(l.exportName??l.action.target);
    }
  }
  if(m.entrypoints.ui){
    const folder=pathOf(m.entrypoints.ui);
    if(cp.ui) requireOK(folder===pathOf(cp.ui),"Entradas da UI divergentes.");
    for(const target of resources) files.push(pathOf(join(m.entrypoints.ui,target)));
    if(exportsNeeded.size){
      const uiFile=pathOf(join(m.entrypoints.ui,"index.js"));
      files.push(uiFile);
      const ui=await load(uiFile);
      for(const key of exportsNeeded) requireOK(Object.hasOwn(ui,key)&&ui[key]!=null,"Export da UI ausente: "+key);
    }
  } else requireOK(!exportsNeeded.size&&!resources.length&&!cp.ui,"Entrada de UI ausente ou inconsistente.");
  for(const route of m.apiRoutes??[]) {
    requireOK(route.auth!=="webhook","apiRoutes.auth webhook desativado na referência. Use webhooks[] e onWebhook.");
    if (route.checkoutPolicy && route.checkoutPolicy!=="none") requireOK(route.path.split("/").includes(":issueId"),"Checkout requer :issueId");
  }
  if (m.database) {
    need("database.namespace.migrate"); need("database.namespace.read");
    const folder=pathOf(m.database.migrationsDir);
    const migrations=readdirSync(folder).filter(p=>p.endsWith(".sql"));
    requireOK(migrations.length,"Nenhuma migração SQL encontrada.");
    for (const sql of migrations) files.push(pathOf(join(m.database.migrationsDir,sql)));
  }
  if(runProbe) await probe(root,m,worker);
  const dir=mkdtempSync(join(tmpdir(),"paperclip-verify-"));
  try {
    const result=JSON.parse(execFileSync("npm",["pack","--json","--ignore-scripts","--pack-destination",dir],{cwd:root,encoding:"utf8",maxBuffer:16*1024*1024}))[0];
    const included=new Set(result.files.map(f=>f.path));
    for (const file of files){
      const rel=relative(root,file).split(sep).join("/");
      requireOK(included.has(rel),"Arquivo ausente no npm pack: "+rel);
    }
    for(const p of included)requireOK(!/(^|\/)(\.env($|\.)|\.npmrc$|id_rsa$|.*\.(pem|key|pfx)$)/i.test(p),"Arquivo potencialmente sensível no pacote: "+p);
    if(out) copyFileSync(join(dir,result.filename),out,constants.COPYFILE_EXCL);
    console.log(JSON.stringify({plugin:m.id,version:m.version,sdk:v,slots:slots.length,capabilities:m.capabilities,probe:runProbe,files:[...included],integrity:result.integrity,artifact:out??null},null,2));
  } finally {rmSync(dir,{force:true,recursive:true});}
}
const limit=setTimeout(()=>{console.error("Tempo de verificação excedido.");process.exit(1);},60000);
main().then(()=>{clearTimeout(limit);},err=>{console.error("FALHA · "+err.message);process.exit(1);});

