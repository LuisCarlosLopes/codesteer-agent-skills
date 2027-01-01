import assert from "node:assert/strict";
import test from "node:test";
import { createTestHarness } from "@paperclipai/plugin-sdk/testing";
import manifest from "../dist/manifest.js";
import plugin from "../dist/worker.js";

test("anotação isolada pelo ator e pela empresa autorizados", async () => {
  const h = createTestHarness({manifest});
  await plugin.definition.setup(h.ctx);
  const call = (companyId, userId, input = { operation: "read" }) =>
    h.performAction("personal-note", { ...input, userId: "outro", companyId: "B" }, {companyId, actor: { type: "user", userId }});
  await call("A", "u", { operation: "save", text: "Rascunho" });
  assert.deepEqual(await call("A", "u"), { text: "Rascunho" });
  assert.deepEqual(await call("B", "u"), { text: "" });
  assert.deepEqual(await call("A", "outro"), { text: "" });
  await assert.rejects(call("A","u",{ operation: "save", text: "a".repeat(2001) }));
  await assert.rejects(h.performAction("personal-note", { operation: "save", text:"x" }, {companyId:"A"}));
  assert.deepEqual(await call("A", "u"), { text: "Rascunho" });
});


// Ponte simulada apenas em testes do SDK de referência.
test("menu aponta para a rota e a página aguarda uma empresa e usuário", async t => {
  const { createElement } = await import("react");
  const { renderToStaticMarkup } = await import("react-dom/server");
  const { Page, Navigation } = await import("../dist/ui/index.js");
  let context = { companyId: "A", userId: null };
  t.after(() => { delete globalThis.__paperclipPluginBridge__; });
  globalThis.__paperclipPluginBridge__ = { sdkUi: {
    useHostContext: () => context,
    useHostNavigation: () => ({ linkProps: path => ({ href: "/ACME" + path }) }),
    usePluginAction: () => async () => ({ text: "" })
  }};
  const html = component => renderToStaticMarkup(createElement(component));
  const route = manifest.ui.slots.find(slot => slot.type === "page").routePath;
  assert.ok(html(Navigation).includes('href="/ACME/' + route + '"'));
  assert.match(html(Page), /Entre em uma empresa/);
  context = { companyId: "A", userId: "u" };
  assert.match(html(Page), /Carregando/);
});
