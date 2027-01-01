import { definePlugin, runWorker } from "@paperclipai/plugin-sdk";

const plugin = definePlugin({
  async setup(ctx) {
    ctx.events.on("issue.created", async event => {
      if (!event.companyId || !event.entityId) return;
      // Repetições do evento resultam no mesmo valor.
      await ctx.state.set({ scopeKind: "issue", scopeId: event.entityId,
        namespace: "triage", stateKey: "observed" }, true);
    });
    ctx.data.register("observed", async ({companyId, issueId}) => {
      if (typeof companyId !== "string" || !companyId.trim() || typeof issueId !== "string" || !issueId.trim()) {
        throw new Error("Empresa e tarefa obrigatórias.");
      }
      const issue = await ctx.issues.get(issueId, companyId).catch(() => null);
      if (!issue || issue.companyId !== companyId) throw new Error("Tarefa indisponível.");
      const value = await ctx.state.get({ scopeKind: "issue", scopeId: issue.id,
        namespace: "triage", stateKey: "observed" });
      return { observed: value === true };
    });
  },
  async onHealth() { return { status: "ok" }; },
  async onIdleDrain() { return "none"; }
});
export default plugin;
runWorker(plugin, import.meta.url);

