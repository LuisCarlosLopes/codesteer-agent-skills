import { definePlugin, runWorker } from "@paperclipai/plugin-sdk";
import manifest from "./manifest.js";

const plugin = definePlugin({
  async setup(ctx) {
    ctx.connectors.register(manifest.apps[0].slug, "issue_status", async (params, run) => {
      if (!run.companyId?.trim() || !run.connection?.grantId?.trim() || !run.connection.id?.trim()
          || run.connection.appSlug !== manifest.apps[0].slug || run.connection.methodKey !== "default"
          || !params || typeof params !== "object" || Array.isArray(params)
          || !("id" in params) || typeof params.id !== "string" || !params.id.trim()
          || Object.keys(params).some(key => key !== "id")) throw new Error("Consulta inválida.");
      const issue = await ctx.issues.get(params.id.trim(), run.companyId).catch(() => null);
      if (!issue || issue.companyId !== run.companyId) throw new Error("Tarefa indisponível.");
      return { content: issue.status, data: { status: issue.status } };
    });
  },
  async onHealth() { return { status: "ok" }; },
  async onIdleDrain() { return "none"; }
});
export default plugin;
runWorker(plugin, import.meta.url);

