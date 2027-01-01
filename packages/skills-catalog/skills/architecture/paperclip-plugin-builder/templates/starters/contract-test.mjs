import test from "node:test";
import assert from "node:assert/strict";
import { pluginManifestV1Schema } from "@paperclipai/shared";
import manifest from "../dist/manifest.js";
import { spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { once } from "node:events";
import { readFileSync } from "node:fs";

const pkg = JSON.parse(readFileSync("package.json","utf8"));
test("valida o manifesto compilado e os exports de interface", async () => {
  pluginManifestV1Schema.parse(manifest);
  assert.equal(manifest.version, pkg.version);
  if (manifest.entrypoints.ui) {
    const ui = await import("../dist/ui/index.js");
    for (const slot of manifest.ui?.slots ?? []) assert.ok(ui[slot.exportName], slot.exportName);
  }
});

test("inicia o processo real com host RPC simulado", { timeout: 8500 }, async t => {
  const proc = spawn(process.execPath, [manifest.entrypoints.worker], {stdio:["pipe","pipe","inherit"]});
  t.after(() => { if (proc.exitCode === null) proc.kill(); });
  const exit = once(proc, "exit");
  const lines = createInterface({input:proc.stdout});
  const write = data => proc.stdin.write(JSON.stringify({jsonrpc:"2.0", ...data}) + "\n");
  write({ id:"boot", method:"initialize", params:{ manifest, config:{}, apiVersion: manifest.apiVersion,
    instanceInfo:{instanceId:"test", hostVersion:pkg.devDependencies["@paperclipai/plugin-sdk"]} } });
  let ok = false;
  for await (const line of lines) {
    const msg = JSON.parse(line);
    if (msg.id === "boot") {
      assert.equal(msg.error, undefined, JSON.stringify(msg.error));
      assert.equal(msg.result?.ok, true);
      ok = true;
      break;
    }
    if (msg.id !== undefined) {
      assert.ok(["events.subscribe","log"].includes(msg.method), "Simule o RPC de setup " + msg.method);
      write({id:msg.id, result:{}});
    }
  }
  proc.stdin.end();
  await exit;
  assert.ok(ok, "O worker não confirmou a inicialização");
});

