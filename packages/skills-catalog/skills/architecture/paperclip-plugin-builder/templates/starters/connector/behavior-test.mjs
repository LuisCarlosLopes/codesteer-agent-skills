import assert from "node:assert/strict";
import test from "node:test";
import { createTestHarness } from "@paperclipai/plugin-sdk/testing";
import manifest from "../dist/manifest.js";
import plugin from "../dist/worker.js";

test("retorna apenas o status no escopo da execução", async () => {
  const h = createTestHarness({manifest});
  await plugin.definition.setup(h.ctx);
  h.seed({issues: [{id:"i", companyId:"A", status:"todo", title:"Não expor"}]});
  const invoke = (companyId, args = {id:"i"}, grantId = "g") =>
    h.executeConnectorTool(manifest.apps[0].slug, "issue_status", args, {grantId}, {companyId});
  assert.deepEqual(await invoke("A"), {content:"todo",data:{status:"todo"}});
  await assert.rejects(invoke("B"));
  await assert.rejects(invoke("B", {id:"i", companyId:"A"}));
  await assert.rejects(invoke("A", {id:"i"}, ""));
  await assert.rejects(invoke("A", {id:"i"}, "  "));
  await assert.rejects(h.executeConnectorTool(manifest.apps[0].slug, "issue_status", {id:"i"}, {id:" "}, {companyId:"A"}));
  h.ctx.issues.get = async () => { throw new Error("Não expor o título"); };
  await assert.rejects(invoke("A"), {message:"Tarefa indisponível."});
});

