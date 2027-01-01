import { useEffect, useRef, useState } from "react";
import { useHostContext, useHostNavigation, usePluginAction } from "@paperclipai/plugin-sdk/ui";
import { title, route } from "./identity.js";

export function Navigation() {
  const nav = useHostNavigation();
  return <a {...nav.linkProps("/" + route)} style={{ display: "block", padding: "6px 12px" }}>{title}</a>;
}
export function Page() {
  const { companyId, userId } = useHostContext();
  if (!companyId || !userId) return <p>Entre em uma empresa com uma conta de usuário.</p>;
  return <Editor key={JSON.stringify([companyId, userId])} />;
}

function Editor() {
  const action = usePluginAction("personal-note");
  const current = useRef(action);
  useEffect(() => { current.current = action; }, [action]);
  const [text, setText] = useState("");
  const [state, setState] = useState<"loading"|"unavailable"|"ready"|"saving"|"saved"|"error">("loading");
  const [attempt, retry] = useState(0);
  useEffect(() => {
    let active = true;
    setState("loading");
    current.current({ operation: "read" }).then(value => {
      if (!active) return;
      if (!value || typeof value !== "object" || !("text" in value) || typeof value.text !== "string") {
        setState("unavailable"); return;
      }
      setText(value.text); setState("ready");
    }).catch(() => { if (active) setState("unavailable"); });
    return () => { active = false; };
  }, [attempt]);
  if (state === "loading") return <p role="status">Carregando anotações…</p>;
  if (state === "unavailable") return <p role="alert">Falha ao carregar. <button onClick={() => retry(n => n+1)}>Tentar novamente</button></p>;
  async function save() {
    setState("saving");
    try { await action({ operation: "save", text }); setState("saved"); }
    catch { setState("error"); }
  }
  return <section style={{maxWidth: 740, padding: 24, margin: "auto", display: "grid", gap: 16}}>
    <h1 style={{fontSize: 26, fontWeight: 650}}>{title}</h1>
    <label htmlFor="personal-note">Minhas anotações nesta empresa</label>
    <textarea id="personal-note" value={text} rows={10} maxLength={2000} disabled={state === "saving"}
      style={{background:"transparent", color:"inherit", padding:12, border:"1px solid currentColor", borderRadius:8}}
      onChange={e => { setText(e.currentTarget.value); setState("ready"); }} />
    <div style={{display:"flex", justifyContent:"space-between", alignItems:"center"}}>
      <small>{text.length} / 2000</small>
      <button style={{border:"1px solid currentColor", borderRadius:6, padding:"6px 16px"}}
        onClick={save} disabled={state === "saving"}>{state === "saving" ? "Salvando…" : "Salvar"}</button>
    </div>
    {state === "saved" && <p role="status">Anotação salva.</p>}
    {state === "error" && <p role="alert">Falha ao salvar. Seu texto continua no editor.</p>}
  </section>;
}

