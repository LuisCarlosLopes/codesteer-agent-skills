#!/usr/bin/env node
// Testa um tarball local confiável, com worker empacotado e setup sem efeitos externos.
// Não é sandbox. Nunca execute um pacote de origem desconhecida.
import { mkdtempSync, rmSync, readFileSync, realpathSync } from "node:fs";
import { isAbsolute, relative, join, resolve, sep } from "node:path";
import { pathToFileURL } from "node:url";
import { tmpdir } from "node:os";
import { execFileSync, spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { once } from "node:events";
import assert from "node:assert/strict";

const [input,version="2026.1221.0",extra]=process.argv.slice(2);
if(!input || input==="--help" || extra) {
  console.log("node smoke.mjs PACOTE.tgz [VERSAO_HOST]");
  process.exit(input==="--help"?0:1);
}
const archive=realpathSync(input);
const temp=mkdtempSync(join(tmpdir(),"pc-smoke-"));
const root=join(temp,"package");
const resolveFile = p=>{
  const file=realpathSync(resolve(root,p));
  const rel=relative(realpathSync(root),file);
  assert.ok(rel && !isAbsolute(rel) && rel!==".." && !rel.startsWith(".."+sep),"Arquivo fora do pacote.");
  return file;
};
async function start() {
  const listing=execFileSync("tar",["-tzf",archive],{encoding:"utf8"}).trim().split("\n");
  for (const name of listing) assert.ok(name.startsWith("package/") && !name.split("/").includes(".."),"Estrutura de pacote inválida.");
  execFileSync("tar",["-xzf",archive,"-C",temp]);
  const pkg=JSON.parse(readFileSync(resolveFile("package.json"),"utf8"));
  const m=(await import(pathToFileURL(resolveFile(pkg.paperclipPlugin.manifest)).href)).default;
  assert.ok(m.id && m.entrypoints?.worker,"Manifesto incompleto.");
  assert.equal(pkg.version,m.version);
  const worker=resolveFile(m.entrypoints.worker);
  const proc=spawn(process.execPath,[worker],{cwd:root,stdio:["pipe","pipe","inherit"],
    env:{PATH:process.env.PATH,HOME:temp,TMPDIR:temp,NODE_ENV:"production"}});
  const exit=once(proc,"exit");
  let expired=false;
  const timeout=setTimeout(()=>{expired=true;proc.kill("SIGKILL");},10000);
  const lines=createInterface({ input:proc.stdout });
  let ok=false;
  try{
    const write=msg=>proc.stdin.write(JSON.stringify({jsonrpc:"2.0",...msg})+"\n");
    write({id:"boot",method:"initialize",params:{manifest:m,config:{},apiVersion:m.apiVersion,
      instanceInfo:{instanceId:"00000000-0000-4000-8000-000000000001",hostVersion:version}}});
    for await(const line of lines) {
      const msg=JSON.parse(line);
      if(msg.id==="boot") {
        assert.equal(msg.error,undefined,JSON.stringify(msg.error));
        assert.equal(msg.result?.ok,true);
        ok=true;
        break;
      }
      if(msg.id!==undefined) {
        assert.ok(["events.subscribe","log"].includes(msg.method),"O simulador não cobre o RPC de setup "+msg.method);
        write({id:msg.id,result:{}});
      }
    }
    proc.stdin.end();
    const [code]=await exit;
    assert.ok(!expired,"Tempo excedido na inicialização ou no encerramento.");
    assert.ok(ok,"Worker encerrou antes de confirmar initialize.");
    assert.equal(code,0);
    console.log(JSON.stringify({plugin:m.id,hostSimulado:version,worker:"ok",files:listing.length}));
  }finally{
    clearTimeout(timeout);
    if(proc.exitCode===null && proc.signalCode===null) {proc.kill("SIGKILL");await exit;}
  }
}
try{ await start(); }
catch(err){ console.error("FALHA · "+err.message);process.exitCode=1; }
finally{rmSync(temp,{force:true,recursive:true});}

