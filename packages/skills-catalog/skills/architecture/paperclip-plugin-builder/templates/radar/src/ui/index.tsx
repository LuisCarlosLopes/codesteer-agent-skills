import { useState } from "react";
import { useHostContext, useHostNavigation, usePluginData } from "@paperclipai/plugin-sdk/ui";

type Result = {
  companyId: string;
  more: boolean;
  items: Array<{ id: string; code: string; title: string; priority: string }>;
};
const path = "/radar-bloqueios";
const labels: Record<string, string> = { urgent: "Urgente", high: "Alta", medium: "Média", low: "Baixa" };

export function RadarNav() {
  const nav = useHostNavigation();
  return <a {...nav.linkProps(path)} style={{ display: "block", padding: "6px 12px" }}>Radar de bloqueios</a>;
}
export function RadarPage() { return <Scope compact={false} />; }
export function RadarWidget() { return <Scope compact />; }

function Scope({ compact }: { compact: boolean }) {
  const { companyId } = useHostContext();
  if (!companyId) return <p>Selecione uma empresa para consultar os bloqueios.</p>;
  return <Radar key={companyId} companyId={companyId} compact={compact} />;
}
function Radar({ compact, companyId }: { compact: boolean; companyId: string }) {
  const nav = useHostNavigation();
  const [query, setQuery] = useState("");
  const { data, loading, error, refresh } = usePluginData<Result>("blocked", { companyId });
  if (error) return <p role="alert">Consulta indisponível. <button onClick={refresh}>Tentar novamente</button></p>;
  if (!data || data.companyId !== companyId) return <p role="status">Consultando bloqueios…</p>;
  const found = data.items.filter(i => (i.code + " " + i.title).toLowerCase().includes(query.trim().toLowerCase()));
  return <section aria-label="Radar de bloqueios" style={{ display: "grid", gap: 14, padding: compact ? 12 : 24, maxWidth: 940, margin: "auto" }}>
    <header style={{ display: "flex", gap: 12, alignItems: "center", flexWrap: "wrap" }}>
      <h2 style={{ fontSize: compact ? 17 : 24, fontWeight: 650, flex: 1 }}>Tarefas bloqueadas · {data.items.length}{data.more && "+"}</h2>
      <button style={{ border: "1px solid currentColor", padding: "4px 10px", borderRadius: 6 }} disabled={loading} onClick={refresh}>{loading ? "Atualizando…" : "Atualizar"}</button>
    </header>
    {!compact && data.more && <p>A busca cobre as primeiras 50 tarefas retornadas.</p>}
    {!compact && data.items.length > 0 && <input type="search" aria-label="Filtrar tarefas" value={query} onChange={e => setQuery(e.target.value)}
      placeholder="Filtrar por código ou título" style={{ padding: 10, borderRadius: 6, border: "1px solid currentColor", background: "transparent", color: "inherit" }} />}
    {found.length === 0 && <p>{data.items.length ? "Nenhuma correspondência." : "Nenhuma tarefa bloqueada visível."}</p>}
    {found.slice(0, compact ? 3 : 50).map(i => <a key={i.id} {...nav.linkProps("/issues/" + encodeURIComponent(i.code))}
       style={{ display: "flex", gap: 10, alignItems: "baseline", flexWrap: "wrap", borderBottom: "1px solid #8885", paddingBottom: 10 }}>
      <small>{i.code}</small><span style={{ flex: "1 1 160px", overflowWrap: "anywhere" }}>{i.title}</span>
      <strong style={{ fontSize: 12 }}>{labels[i.priority] ?? i.priority}</strong>
    </a>)}
    {compact && <a style={{ textDecoration: "underline" }} {...nav.linkProps(path)}>Abrir radar →</a>}
  </section>;
}
