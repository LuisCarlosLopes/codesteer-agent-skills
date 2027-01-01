import assert from "node:assert/strict";
import test from "node:test";
import { createTestHarness } from "@paperclipai/plugin-sdk/testing";
import manifest from "../dist/manifest.js";
import plugin from "../dist/worker.js";

test("marca a tarefa uma vez e protege leituras entre empresas", async () => {
  const h = createTestHarness({manifest});
  await plugin.definition.setup(h.ctx);
  h.seed({issues: [{id:"i", companyId:"A", status:"todo", title:"Teste"}]});
  const check = companyId => h.getData("observed", {companyId, issueId:"i"});
  assert.deepEqual(await check("A"), {observed:false});
  for (let i=0; i<2; i++) await h.emit("issue.created", {}, {companyId:"A", entityId:"i", entityType:"issue"});
  assert.deepEqual(await check("A"), {observed:true});
  await assert.rejects(check("B"));
  await assert.rejects(check(""));
});

