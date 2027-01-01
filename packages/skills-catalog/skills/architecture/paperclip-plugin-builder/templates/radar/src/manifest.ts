import type { PaperclipPluginManifestV1 } from "@paperclipai/plugin-sdk";

const manifest = {
  id: "oficina.radar", apiVersion: 1, version: "0.1.0",
  displayName: "Radar de bloqueios",
  description: "Lista até 50 tarefas bloqueadas visíveis ao plugin na empresa ativa.",
  author: "Oficina", categories: ["ui"],
  capabilities: ["issues.read", "ui.page.register", "ui.sidebar.register", "ui.dashboardWidget.register"],
  entrypoints: { worker: "./dist/worker.js", ui: "./dist/ui" },
  ui: { slots: [
    { type: "page", id: "radar-page", displayName: "Radar de bloqueios", exportName: "RadarPage", routePath: "radar-bloqueios" },
    { type: "sidebar", id: "radar-nav", displayName: "Radar", exportName: "RadarNav" },
    { type: "dashboardWidget", id: "radar-widget", displayName: "Bloqueios", exportName: "RadarWidget" }
  ] }
} satisfies PaperclipPluginManifestV1;
export default manifest;
