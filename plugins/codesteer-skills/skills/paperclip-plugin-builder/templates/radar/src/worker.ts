import { definePlugin, runWorker } from "@paperclipai/plugin-sdk";

const plugin = definePlugin({
  async setup(ctx) {
    ctx.data.register("blocked", async ({ companyId }) => {
      if (typeof companyId !== "string" || !companyId.trim()) throw new Error("Selecione uma empresa.");
      const issues = await ctx.issues.list({ companyId, status: "blocked", limit: 51 });
      const rows = issues.filter(i => i.companyId === companyId && i.status === "blocked");
      return {
        companyId, more: rows.length > 50,
        items: rows.slice(0, 50).map(i => ({
          id: i.id, code: i.identifier || i.id, title: i.title, priority: i.priority
        }))
      };
    });
  },
  async onHealth() { return { status: "ok", message: "Radar disponível" }; },
  async onIdleDrain() { return "none"; } // Este exemplo não inicia trabalho autônomo.
});
export default plugin;
runWorker(plugin, import.meta.url);
