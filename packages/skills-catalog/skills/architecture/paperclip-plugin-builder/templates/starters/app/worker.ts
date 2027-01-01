import { definePlugin, runWorker } from "@paperclipai/plugin-sdk";

const plugin = definePlugin({
  async setup(ctx) {
    // A identidade vem do host. A chave nunca vem do formulário.
    ctx.actions.register("personal-note", async (input, { actor, companyId }) => {
      if (!companyId?.trim() || actor.type !== "user" || !actor.userId?.trim() || actor.companyId !== companyId) {
        throw new Error("É necessário entrar como usuário da empresa.");
      }
      const key = {
        scopeKind: "company" as const, scopeId: companyId,
        namespace: "notes", stateKey: encodeURIComponent(actor.userId)
      };
      if (input.operation === "read") {
        const saved = await ctx.state.get(key);
        return { text: typeof saved === "string" ? saved : "" };
      }
      if (input.operation !== "save" || typeof input.text !== "string" || input.text.length > 2000) {
        throw new Error("Operação ou texto inválido.");
      }
      await ctx.state.set(key, input.text);
      return { text: input.text };
    });
  },
  async onHealth() { return { status: "ok" }; },
  async onIdleDrain() { return "none"; }
});
export default plugin;
runWorker(plugin, import.meta.url);

