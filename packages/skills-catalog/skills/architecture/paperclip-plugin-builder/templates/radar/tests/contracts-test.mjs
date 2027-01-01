import test from "node:test";
import assert from "node:assert/strict";
import { createTestHarness } from "@paperclipai/plugin-sdk/testing";
import { pluginManifestV1Schema, PLUGIN_CAPABILITIES } from "@paperclipai/shared";
import manifest from "../dist/manifest.js";

test("contratos da release para categorias e rota reservada", () => {
  const valid = x => pluginManifestV1Schema.safeParse(x).success;
  assert.equal(valid({ ...manifest, categories: ["environment"] }), false);
  const slot = manifest.ui.slots[0];
  assert.equal(valid({ ...manifest, ui: { slots: [{ ...slot, routePath: "issues" }] } }), false);
});
test("permissão declarada não cria método no cliente do SDK", () => {
  const { ctx } = createTestHarness({ manifest });
  assert.ok(PLUGIN_CAPABILITIES.includes("costs.read"));
  assert.ok(PLUGIN_CAPABILITIES.includes("activity.read"));
  assert.equal(ctx.costs, undefined);
  assert.equal(ctx.activity.list, undefined);
  assert.equal(typeof ctx.issues.summaries.getOrchestration, "function");
});
