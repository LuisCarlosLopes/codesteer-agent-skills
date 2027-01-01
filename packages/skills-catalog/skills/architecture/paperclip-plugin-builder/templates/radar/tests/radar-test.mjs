import test from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { createInterface } from "node:readline";
import { createTestHarness } from "@paperclipai/plugin-sdk/testing";
import { pluginManifestV1Schema } from "@paperclipai/shared";
import manifest from "../dist/manifest.js";
import plugin from "../dist/worker.js";
import * as ui from "../dist/ui/index.js";
const item = { id: "01", identifier: "A-1", title: "Revisar", status: "blocked",
  companyId: "A", priority: "high", description: "Não expor" };
async function setup(capabilities = manifest.capabilities) {
  const h = createTestHarness({ manifest, capabilities });
  await plugin.definition.setup(h.ctx);
  return h;
}
test("manifesto compilado, slots e exports", () => {
  pluginManifestV1Schema.parse(manifest);
  for (const slot of manifest.ui.slots) assert.equal(typeof ui[slot.exportName], "function");
  assert.equal(pluginManifestV1Schema.safeParse({ ...manifest, entrypoints: { worker: "./dist/worker.js" } }).success, false);
});
test("empresa, status e campos de retorno", async () => {
  const h = await setup();
  h.seed({ issues: [item, { ...item, id: "02", companyId: "B" }, { ...item, id: "03", status: "done" }] });
  assert.deepEqual(await h.getData("blocked", { companyId: "A" }), { companyId: "A", more: false,
    items: [{ id: "01", code: "A-1", title: "Revisar", priority: "high" }] });
  assert.deepEqual((await h.getData("blocked", { companyId: "C" })).items, []);
});
test("limite explícito de 50", async () => {
  const h = await setup();
  h.seed({ issues: Array.from({ length: 55 }, (_, i) => ({ ...item, id: String(i) })) });
  const r = await h.getData("blocked", { companyId: "A" });
  assert.equal(r.items.length, 50);
  assert.equal(r.more, true);
});
test("recusa escopo ausente", async () => {
  const h = await setup();
  await assert.rejects(h.getData("blocked"), /empresa/);
});
test("sem issues.read, sem dados", async () => {
  const h = await setup(manifest.capabilities.filter(c => c !== "issues.read"));
  await assert.rejects(h.getData("blocked", { companyId: "A" }), /issues.read/);
});
test("processo real do worker com host RPC simulado", { timeout: 7000 }, async t => {
  const proc = spawn(process.execPath, ["dist/worker.js"], { stdio: ["pipe", "pipe", "inherit"] });
  t.after(() => { proc.kill(); });
  const lines = createInterface({ input: proc.stdout })[Symbol.asyncIterator]();
  function send(msg) { proc.stdin.write(JSON.stringify({ jsonrpc: "2.0", ...msg }) + "\n"); }
  async function read() {
    const { value } = await lines.next();
    const msg = JSON.parse(value);
    assert.equal(msg.error, undefined, JSON.stringify(msg.error));
    return msg;
  }
  send({ id: "boot", method: "initialize", params: { manifest, config: {}, apiVersion: 1,
    instanceInfo: { instanceId: "test", hostVersion: "2026.1221.0" } } });
  assert.equal((await read()).result.ok, true);
  send({ id: "data", method: "getData", params: { key: "blocked", companyId: "A", params: { companyId: "B" } } });
  const req = await read();
  assert.equal(req.method, "issues.list");
  assert.equal(req.params.companyId, "A");
  assert.equal(req.params.status, "blocked");
  send({ id: req.id, result: [item] });
  const returned = await read();
  assert.equal(returned.result.items[0].code, "A-1");
  proc.stdin.end();
  await once(proc, "exit");
});
