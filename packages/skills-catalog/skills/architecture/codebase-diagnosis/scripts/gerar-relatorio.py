#!/usr/bin/env python3
"""Valida achados.json e gera o relatório HTML da skill codebase-diagnosis.

A validação existe para que o relatório só afirme o que o repositório sustenta: arquivo e linha
citados precisam existir, toda falha crítica ou alta precisa de um próximo passo, e nenhum
segredo pode aparecer em texto claro. A faixa de cada dimensão é calculada aqui, não opinada.

Uso: python3 gerar-relatorio.py achados.json --repo <repo> [--out relatorio.html] [--so-validar]

Sem --out, grava em <repo>/.memory-bank/diagnosis/diagnostico-<repo>-<AAAA-MM-DD>.html.
"""

import argparse
from base64 import b64encode
from collections import Counter
from datetime import date
from html import escape
import importlib.util
import json
from pathlib import Path
import re
import sys

BASE = Path(__file__).resolve().parent.parent
PASTA_PADRAO = Path(".memory-bank") / "diagnosis"
# Embutidas no HTML: abrir um relatório interno não pode depender de um servidor de fontes
FONTES = {"Sora": ("sora", "100 800"), "DM Sans": ("dm-sans", "100 1000"), "JetBrains Mono": ("jetbrains-mono", "100 800")}
SEVERIDADES = {"critica": "Crítica", "alta": "Alta", "media": "Média", "baixa": "Baixa"}
STATUS = {"atende": "Atende", "parcial": "Parcial", "nao_atende": "Não atende", "nao_verificado": "Não verificado", "nao_se_aplica": "Não se aplica"}
CONFIANCA = {"confirmado": "Confirmado no código", "provavel": "Provável", "a_verificar": "A verificar com o time"}
ESFORCO = {"P": "até 1 dia", "M": "até 1 semana", "G": "mais de 1 semana"}
ORDEM_CELULAS = ["nao_atende", "parcial", "atende", "nao_verificado", "nao_se_aplica"]
HORIZONTES = {"agora": ("Agora", "Antes de qualquer outra entrega"), "em_seguida": ("Em seguida", "Próximo ciclo de trabalho"), "depois": ("Depois", "Entra no backlog com dono")}
# Faixas, e não uma nota: métrica única esconde o que importa e não prevê dívida técnica (Google, IEEE Software 2023)
FAIXAS = [("solido", "Sólido", 85), ("adequado", "Adequado", 70), ("fragil", "Frágil", 40), ("critico", "Crítico", 0)]
# Uma falha aberta limita a faixa: critérios atendidos não compensam uma credencial exposta
TETO = {"critica": "critico", "alta": "fragil"}
ICONE = {
    "critica": '<path d="M8 1l7 7-7 7-7-7z"/>', "alta": '<path d="M8 2l7 12H1z"/>',
    "media": '<rect x="2" y="2" width="12" height="12" rx="2"/>', "baixa": '<circle cx="8" cy="8" r="5.5"/>',
    "atende": '<path d="M2 8.5l4 4 8-9" fill="none" stroke="currentColor" stroke-width="2.4"/>',
    "parcial": '<circle cx="8" cy="8" r="6" fill="none" stroke="currentColor" stroke-width="2"/><path d="M8 2a6 6 0 010 12z"/>',
    "nao_atende": '<path d="M3 3l10 10M13 3L3 13" fill="none" stroke="currentColor" stroke-width="2.4"/>',
    "nao_verificado": '<path d="M3 8h10" fill="none" stroke="currentColor" stroke-width="2.4" stroke-dasharray="2.5 2"/>',
    "nao_se_aplica": '<path d="M3 8h10" fill="none" stroke="currentColor" stroke-width="1.6"/>',
}


def e(valor) -> str:
    return escape(str(valor if valor is not None else ""), quote=True)


def prosa(valor) -> str:
    """Escape text and turn `code` into <code>; no other markup is accepted from the JSON."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", e(valor))


def pergunta(x) -> str:
    if isinstance(x, dict):
        rec = x.get("recomendacao")
        return f"<b>{prosa(x.get('pergunta', ''))}</b>" + (f"<br>{prosa(rec)}" if rec else "")
    return prosa(x)


def icone(nome: str) -> str:
    return f'<svg class="ic" viewBox="0 0 16 16" aria-hidden="true">{ICONE[nome]}</svg>'


def padroes_de_segredo():
    spec = importlib.util.spec_from_file_location("coletor", BASE / "scripts" / "coletar-sinais.py")
    modulo = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(modulo)
    return modulo.SEGREDOS_ESPECIFICOS, modulo.PLACEHOLDER


# ---------------------------------------------------------------- validação


def validar(d: dict, repo: "Path | None", catalogo: dict) -> list[str]:
    erros: list[str] = []
    dims = {x["id"] for x in catalogo["dimensoes"]}
    crits = {c["id"]: c for x in catalogo["dimensoes"] for c in x["criterios"]}

    def exigir(cond, msg):
        if not cond:
            erros.append(msg)

    for campo in ("projeto", "resumo", "criterios", "achados", "proximos_passos", "arquitetura", "limites"):
        exigir(campo in d, f"falta o campo `{campo}` na raiz")
    if erros:
        return erros
    exigir(d["resumo"].get("manchete"), "resumo.manchete: escreva a conclusão em uma frase")
    exigir(d["resumo"].get("texto"), "resumo.texto: escreva de 2 a 4 frases")

    vistos = {c.get("id") for c in d["criterios"]}
    for c in d["criterios"]:
        exigir(c.get("id") in crits, f"critério desconhecido: {c.get('id')}")
        exigir(c.get("status") in STATUS, f"{c.get('id')}: status deve ser um de {list(STATUS)}")
        exigir(c.get("nota"), f"{c.get('id')}: falta `nota` com o que foi observado")
    faltam = sorted(set(crits) - vistos)
    exigir(not faltam, f"critérios sem avaliação (use nao_verificado ou nao_se_aplica se for o caso): {', '.join(faltam)}")

    ids = [a.get("id") for a in d["achados"]]
    exigir(len(ids) == len(set(ids)), "há ids de achado repetidos")
    cobertos = {i for p in d["proximos_passos"] for i in p.get("achados", [])}
    cobertos_agora = {i for p in d["proximos_passos"] if p.get("horizonte") == "agora" for i in p.get("achados", [])}
    for a in d["achados"]:
        n = a.get("id", "?")
        for campo in ("id", "titulo", "descricao", "impacto"):
            exigir(a.get(campo), f"{n}: falta `{campo}`")
        exigir(a.get("dimensao") in dims, f"{n}: dimensao deve ser uma de {sorted(dims)}")
        exigir(a.get("severidade") in SEVERIDADES, f"{n}: severidade deve ser uma de {list(SEVERIDADES)}")
        exigir(a.get("confianca") in CONFIANCA, f"{n}: confianca deve ser uma de {list(CONFIANCA)}")
        exigir(a.get("esforco") in ESFORCO, f"{n}: esforco deve ser P, M ou G")
        exigir(not (a.get("severidade") == "critica" and a.get("confianca") != "confirmado"), f"{n}: severidade crítica exige confianca `confirmado`; confirme no código ou rebaixe")
        for c in a.get("criterios", []):
            exigir(c in crits, f"{n}: critério desconhecido {c}")
        corr = a.get("correcao") or {}
        exigir(corr.get("passos"), f"{n}: falta correcao.passos")
        exigir(corr.get("como_verificar"), f"{n}: falta correcao.como_verificar")
        if a.get("severidade") in ("critica", "alta"):
            exigir(corr.get("evitar_retorno"), f"{n}: falta correcao.evitar_retorno (regra, teste ou trava que impede a falha de voltar)")
        exigir(a.get("evidencias"), f"{n}: achado sem evidência não entra no relatório")
        for ev in a.get("evidencias", []):
            erros += conferir_evidencia(n, ev, repo)
        if a.get("severidade") in ("critica", "alta"):
            exigir(n in cobertos, f"{n}: falha {a.get('severidade')} sem próximo passo que a cubra")
        if a.get("severidade") == "critica" and n in cobertos:
            exigir(n in cobertos_agora, f"{n}: falha crítica sem ação em `agora`; se a correção leva dias, ponha a contenção em `agora` e a correção em `em_seguida`")
    for i, p in enumerate(d["proximos_passos"], 1):
        exigir(p.get("horizonte") in HORIZONTES, f"próximo passo {i}: horizonte deve ser um de {list(HORIZONTES)}")
        exigir(p.get("acao"), f"próximo passo {i}: falta `acao`")
        exigir(p.get("esforco") in ESFORCO, f"próximo passo {i}: esforco deve ser P, M ou G")
        for x in p.get("achados", []):
            exigir(x in ids, f"próximo passo {i}: achado inexistente {x}")

    exigir(sum(p.get("horizonte") == "agora" for p in d["proximos_passos"]) <= 6, "próximos passos: mais de 6 ações em `agora`; junte as que são o mesmo trabalho ou passe para `em_seguida`")

    comps = {c.get("id") for c in d["arquitetura"].get("componentes", [])}
    for c in d["arquitetura"].get("componentes", []):
        exigir(len(str(c.get("nome", ""))) <= 24, f"componente {c.get('id')}: nome com mais de 24 caracteres é cortado no mapa; encurte e deixe o detalhe em `papel`")
    exigir(d["arquitetura"].get("resumo"), "arquitetura.resumo: descreva o estilo observado")
    exigir(len(comps) >= 2, "arquitetura.componentes: descreva pelo menos 2 componentes")
    for dep in d["arquitetura"].get("dependencias", []):
        exigir(dep.get("de") in comps and dep.get("para") in comps, f"dependência com componente inexistente: {dep.get('de')} → {dep.get('para')}")
        exigir(dep.get("tipo", "ok") in ("ok", "violacao"), f"dependência {dep.get('de')} → {dep.get('para')}: tipo deve ser ok ou violacao")

    # Critério reprovado e achado precisam contar a mesma história
    com_achado = {c for a in d["achados"] for c in a.get("criterios", [])}
    for c in d["criterios"]:
        if c.get("status") == "nao_atende" and c.get("id") in crits and crits[c["id"]]["peso"] == 3 and c["id"] not in com_achado:
            erros.append(f"{c['id']}: critério essencial não atendido, mas nenhum achado o cita em `criterios`")
        if c.get("status") == "atende" and any(c["id"] in a.get("criterios", []) and a.get("severidade") != "baixa" for a in d["achados"]):
            erros.append(f"{c['id']}: marcado como `atende`, mas um achado de severidade média ou maior o cita; use `parcial` ou `nao_atende`")

    especificos, placeholder = padroes_de_segredo()
    for onde, texto in textos_do_json(d):
        for tipo, padrao in especificos:
            for m in re.finditer(padrao, texto):
                if tipo != "Chave privada" and not placeholder.search(m.group(m.lastindex or 0)):
                    erros.append(f"SEGREDO EM TEXTO CLARO em {onde} ({tipo}): troque o valor por [REDACTED]. Se for só um exemplo, use um marcador como <senha>")
    return erros


def textos_do_json(no, onde=""):
    """Every string in the document with a readable path, using the finding id when there is one."""
    if isinstance(no, dict):
        for k, v in no.items():
            yield from textos_do_json(v, f"{onde}.{k}" if onde else str(k))
    elif isinstance(no, list):
        for i, v in enumerate(no):
            nome = v["id"] if isinstance(v, dict) and isinstance(v.get("id"), str) else f"{onde}[{i}]"
            yield from textos_do_json(v, nome)
    elif isinstance(no, str):
        yield onde, no


def conferir_evidencia(n: str, ev: dict, repo: "Path | None") -> list[str]:
    alvo = ev.get("arquivo")
    if not alvo:
        return [] if ev.get("observacao") else [f"{n}: evidência precisa de `arquivo` ou de `observacao`"]
    # Evidência no histórico ou sobre ausência não tem arquivo no disco para conferir
    if ev.get("commit") or ev.get("ausente") or repo is None:
        return []
    caminho = (repo / alvo).resolve()
    if repo != caminho and repo not in caminho.parents:
        return [f"{n}: evidência aponta para fora do repositório: {alvo}"]
    if not caminho.exists():
        return [f"{n}: evidência cita arquivo inexistente: {alvo} (use `ausente: true` se a falha é a falta dele)"]
    if caminho.is_dir() or not (ev.get("linha") or ev.get("trecho")):
        return []
    linhas = caminho.read_text(encoding="utf-8", errors="replace").splitlines()
    linha = ev.get("linha")
    if linha is not None and not (isinstance(linha, int) and 1 <= linha <= len(linhas)):
        return [f"{n}: {alvo} tem {len(linhas)} linhas, mas a evidência cita a linha {linha}"]
    trecho = ev.get("trecho")
    if trecho:
        def compacta(s):
            return re.sub(r"\s+", "", s)
        primeira = compacta(next((l for l in trecho.splitlines() if l.strip()), ""))
        perto = "\n".join(linhas[max(0, linha - 6) : linha + 25]) if linha else "\n".join(linhas)
        partes = [p for p in re.split(r"…|\.\.\.|\[REDACTED\]", primeira) if p]
        if not all(p in compacta(perto) for p in partes):
            dica = ". Copie a linha como está e troque só o valor secreto por [REDACTED]" if "[REDACTED]" in trecho else ""
            return [f"{n}: o trecho citado não está em {alvo}" + (f" perto da linha {linha}" if linha else "") + dica]
    return []


# ---------------------------------------------------------------- faixas


def calcular_faixas(d: dict, catalogo: dict) -> list[dict]:
    status = {c["id"]: c for c in d["criterios"]}
    saida = []
    for dim in catalogo["dimensoes"]:
        ganho = total = sem_ver = 0
        for c in dim["criterios"]:
            s = status[c["id"]]["status"]
            if s == "nao_verificado":
                sem_ver += c["peso"]
            if s in ("nao_verificado", "nao_se_aplica"):
                continue
            total += c["peso"]
            ganho += c["peso"] * {"atende": 1, "parcial": 0.5, "nao_atende": 0}[s]
        ordem = [f[0] for f in FAIXAS]
        pior = next((s for s in TETO if any(a["severidade"] == s and a["dimensao"] == dim["id"] for a in d["achados"])), None)
        limitada = None
        # Com menos da metade do peso verificada, uma faixa boa seria palpite; uma falha grave aberta continua valendo
        faixa = next(f for f, _, minimo in FAIXAS if 100 * ganho / total >= minimo) if total > sem_ver else "inconclusivo"
        if pior and (faixa == "inconclusivo" or ordem.index(TETO[pior]) > ordem.index(faixa)):
            faixa, limitada = TETO[pior], pior
        saida.append({
            "id": dim["id"], "titulo": dim["titulo"], "faixa": faixa, "limitada_por": limitada,
            "nome": {f: n for f, n, _ in FAIXAS}.get(faixa, "Inconclusivo"),
            "celulas": sorted(((status[c["id"]]["status"], c["titulo"]) for c in dim["criterios"]), key=lambda x: ORDEM_CELULAS.index(x[0])),
        })
    return saida


# ---------------------------------------------------------------- HTML


def bloco_dimensoes(faixas: list[dict], comentarios: dict) -> str:
    linhas = []
    for f in faixas:
        cont = Counter(s for s, _ in f["celulas"])
        validos = sum(cont[s] for s in ("atende", "parcial", "nao_atende"))
        partes = [f"{cont['atende']} de {validos} atendidos"] + [f"{cont[s]} {STATUS[s].lower()}" for s in ("nao_verificado",) if cont[s]]
        celulas = "".join(f'<i class="{s}" title="{e(STATUS[s])}: {e(t)}">{icone(s)}</i>' for s, t in f["celulas"])
        limite = f' <small>Faixa limitada por falha {SEVERIDADES[f["limitada_por"]].lower()} aberta.</small>' if f["limitada_por"] else ""
        linhas.append(
            f'<li><div class="quem"><a href="#criterios-{e(f["id"])}">{e(f["titulo"])}</a><b class="faixa {f["faixa"]}">{e(f["nome"])}</b></div>'
            f'<div><div class="celulas" role="img" aria-label="{e(", ".join(f"{cont[s]} {STATUS[s].lower()}" for s in ORDEM_CELULAS if cont[s]))}">{celulas}</div><small>{e(", ".join(partes))}</small></div>'
            f'<p>{prosa(comentarios.get(f["id"], ""))}{limite}</p></li>'
        )
    return "".join(linhas)


def bloco_passos(d: dict) -> str:
    achados = {a["id"]: a for a in d["achados"]}
    colunas = []
    for chave, (titulo, sub) in HORIZONTES.items():
        itens = [p for p in d["proximos_passos"] if p["horizonte"] == chave]
        lis = "".join(
            f'<li><p>{prosa(p["acao"])}</p><p class="meta">Esforço: {ESFORCO[p["esforco"]]}'
            + (f' · Responsável sugerido: {e(p["responsavel"])}' if p.get("responsavel") else "")
            + "</p><p class=refs>"
            + "".join(f'<a class="ref {achados[i]["severidade"]}" href="#{e(i)}">{icone(achados[i]["severidade"])}{e(i)}</a>' for i in p.get("achados", []))
            + "</p></li>"
            for p in itens
        )
        colunas.append(f'<section><h3>{titulo}</h3><p class="meta">{sub}</p>' + (f"<ol>{lis}</ol>" if itens else '<p class="vazio">Nada neste horizonte.</p>') + "</section>")
    return "".join(colunas)


def locais(a: dict) -> str:
    return "\n".join(f"- {x.get('arquivo') or x.get('observacao')}" + (f":{x['linha']}" if x.get("linha") else "") + (f" (commit {x['commit']})" if x.get("commit") else "") for x in a["evidencias"])


def texto_de_issue(d: dict, a: dict) -> str:
    c = a["correcao"]
    trava = f"\n### Para não voltar\n{c['evitar_retorno']}\n" if c.get("evitar_retorno") else ""
    return (
        f"## {a['titulo']}\n\n**Severidade:** {SEVERIDADES[a['severidade']]} · **Esforço:** {ESFORCO[a['esforco']]} · **Origem:** diagnóstico {a['id']}"
        + (f", commit `{d['projeto']['commit']}`" if d["projeto"].get("commit") else "")
        + f"\n\n### Problema\n{a['descricao']}\n\n### Impacto\n{a['impacto']}\n\n### Onde\n{locais(a)}\n\n### O que fazer\n"
        + "\n".join(f"- [ ] {p}" for p in c["passos"]) + f"\n{trava}\n### Pronto quando\n{c['como_verificar']}\n"
    )


def pedido_para_agente(d: dict, a: dict) -> str:
    c = a["correcao"]
    ev = locais(a)
    passos = "\n".join(f"{i}. {p}" for i, p in enumerate(c["passos"], 1))
    return (
        f"Corrija o achado {a['id']} do diagnóstico do repositório {d['projeto'].get('nome', '')}: {a['titulo']}.\n\n"
        f"Problema: {a['descricao']}\nImpacto: {a['impacto']}\n\nOnde está:\n{ev}\n\nPassos sugeridos:\n{passos}\n\n"
        f"Está pronto quando: {c['como_verificar']}\n"
        + (f"Para não voltar: {c['evitar_retorno']}\n\n" if c.get("evitar_retorno") else "\n") +
        "Antes de editar, abra os arquivos citados e confirme que o problema ainda existe. Mantenha a mudança restrita a este achado, "
        "rode os testes do projeto e mostre a saída. Se algum passo exigir ação fora do repositório (trocar credencial, mudar painel), liste para eu fazer."
    )


def bloco_achado(d: dict, a: dict, catalogo: dict) -> str:
    dims = {x["id"]: x["titulo"] for x in catalogo["dimensoes"]}
    evs = []
    for x in a["evidencias"]:
        local = e(x.get("arquivo", "")) + (f":{x['linha']}" if x.get("linha") else "")
        extra = f' <span class="meta">commit {e(x["commit"])}</span>' if x.get("commit") else (' <span class="meta">não existe no repositório</span>' if x.get("ausente") else "")
        evs.append(
            "<li>" + (f"<code>{local}</code>{extra}" if local else "")
            + (f'<p>{prosa(x["observacao"])}</p>' if x.get("observacao") else "")
            + (f'<pre><code>{e(x["trecho"])}</code></pre>' if x.get("trecho") else "") + "</li>"
        )
    c = a["correcao"]
    exemplo = f'<pre><code>{e(c["exemplo"])}</code></pre>' if c.get("exemplo") else ""
    fontes = "".join(f'<li><a href="{e(u)}" rel="noreferrer">{e(u)}</a></li>' for u in a.get("referencias", []) if re.match(r"https?://", str(u)))
    aberto = " open" if a["severidade"] == "critica" else ""
    return (
        f'<details class="achado {a["severidade"]}" id="{e(a["id"])}" data-sev="{a["severidade"]}" data-dim="{e(a["dimensao"])}"{aberto}>'
        f'<summary><span class="selo {a["severidade"]}">{icone(a["severidade"])}{SEVERIDADES[a["severidade"]]}</span>'
        f'<span class="tit">{prosa(a["titulo"])}</span><span class="meta">{e(a["id"])} · {e(dims[a["dimensao"]])} · Esforço: {ESFORCO[a["esforco"]]}</span></summary>'
        f'<div class="corpo"><div><h4>O que acontece</h4><p>{prosa(a["descricao"])}</p><h4>Por que importa</h4><p>{prosa(a["impacto"])}</p>'
        f'<h4>Evidência</h4><ul class="evs">{"".join(evs)}</ul><p class="meta">{CONFIANCA[a["confianca"]]}</p></div>'
        f'<div><h4>Como corrigir</h4><ol>{"".join(f"<li>{prosa(p)}</li>" for p in c["passos"])}</ol>{exemplo}'
        f'<h4>Como conferir</h4><p>{prosa(c["como_verificar"])}</p>'
        + (f'<h4>Para não voltar</h4><p>{prosa(c["evitar_retorno"])}</p>' if c.get("evitar_retorno") else "")
        + (f"<h4>Referências</h4><ul class=fontes>{fontes}</ul>" if fontes else "")
        + f'<div class="acoes"><button type="button" class="copiar" data-texto="{e(texto_de_issue(d, a))}">Copiar como issue</button>'
        f'<button type="button" class="copiar sec" data-texto="{e(pedido_para_agente(d, a))}">Copiar pedido para agente</button></div></div></div></details>'
    )


def diagrama(arq: dict) -> str:
    """Layered SVG: one row per `nivel`, arrows between boxes, violations dashed."""
    comps = arq["componentes"]
    niveis = sorted({c.get("nivel", 0) for c in comps})
    larg, alt, vao_x, vao_y, margem = 210, 66, 34, 84, 24
    linhas = {n: [c for c in comps if c.get("nivel", 0) == n] for n in niveis}
    total = max(len(l) for l in linhas.values())
    deps = arq.get("dependencias", [])
    nivel = {c["id"]: niveis.index(c.get("nivel", 0)) for c in comps}
    # Dependência que pula nível corre por uma faixa lateral, para não cruzar as caixas do meio
    pulam = [x for x in deps if abs(nivel[x["de"]] - nivel[x["para"]]) > 1]
    lateral = 18 * len(pulam) + (12 if pulam else 0)
    w = max(margem * 2 + total * larg + (total - 1) * vao_x, 560) + lateral
    h = margem * 2 + len(niveis) * alt + (len(niveis) - 1) * vao_y
    pos, caixas = {}, []
    for i, n in enumerate(niveis):
        grupo = linhas[n]
        x0 = (w - lateral - (len(grupo) * larg + (len(grupo) - 1) * vao_x)) / 2
        for j, c in enumerate(grupo):
            x, y = x0 + j * (larg + vao_x), margem + i * (alt + vao_y)
            pos[c["id"]] = (x, y)
            nome, papel = str(c.get("nome", c["id"])), str(c.get("caminho") or c.get("papel", ""))
            caixas.append(
                f'<g><title>{e(c.get("papel", ""))}</title><rect x="{x:.0f}" y="{y:.0f}" width="{larg}" height="{alt}" rx="10"/>'
                f'<text x="{x + larg / 2:.0f}" y="{y + 28:.0f}" class="nm">{e(nome if len(nome) <= 24 else nome[:23] + "…")}</text>'
                f'<text x="{x + larg / 2:.0f}" y="{y + 48:.0f}" class="cm">{e(papel if len(papel) <= 30 else "…" + papel[-29:])}</text></g>'
            )
    saidas, chegadas, setas = Counter(), Counter(), []
    grau_s, grau_c = Counter(x["de"] for x in deps), Counter(x["para"] for x in deps)
    # Violações por último para ficarem por cima das setas normais
    for dep in sorted(deps, key=lambda x: x.get("tipo") == "violacao"):
        (x1, y1), (x2, y2) = pos[dep["de"]], pos[dep["para"]]
        saidas[dep["de"]] += 1
        chegadas[dep["para"]] += 1
        # Distribui as setas ao longo da borda para não se sobreporem
        a = x1 + larg * saidas[dep["de"]] / (grau_s[dep["de"]] + 1)
        b = x2 + larg * chegadas[dep["para"]] / (grau_c[dep["para"]] + 1)
        cls = "viola" if dep.get("tipo") == "violacao" else "ok"
        if dep in pulam:
            k = pulam.index(dep)
            faixa, desce = w - 14 - 18 * k, y1 < y2
            p, q = (y1 + alt, y2 - 7) if desce else (y1, y2 + alt + 7)
            s = 1 if desce else -1
            ya, yb = p + s * (18 + 6 * k % 24), q - s * (18 + 6 * k % 24)
            va, vb = (8 if faixa > a else -8), (8 if faixa > b else -8)
            d = (
                f"M{a:.0f} {p} V{ya - s * 8} Q{a:.0f} {ya} {a + va:.0f} {ya} H{faixa - va} Q{faixa} {ya} {faixa} {ya + s * 8} "
                f"V{yb - s * 8} Q{faixa} {yb} {faixa - vb} {yb} H{b + vb:.0f} Q{b:.0f} {yb} {b:.0f} {yb + s * 8} V{q}"
            )
        elif y1 < y2:
            p, q = y1 + alt, y2 - 7
            d = f"M{a:.0f} {p} C{a:.0f} {p + 38} {b:.0f} {q - 38} {b:.0f} {q}"
        elif y1 > y2:
            p, q = y1, y2 + alt + 7
            d = f"M{a:.0f} {p} C{a:.0f} {p - 38} {b:.0f} {q + 38} {b:.0f} {q}"
        else:
            p = y1 + alt
            d = f"M{a:.0f} {p} C{a:.0f} {p + 44} {b:.0f} {p + 44} {b:.0f} {p + 7}"
        setas.append(f'<path class="{cls}" d="{d}" marker-end="url(#{cls})"/>')
    marcas = "".join(f'<marker id="{m}" viewBox="0 0 8 8" refX="4" refY="4" markerWidth="10" markerHeight="10" markerUnits="userSpaceOnUse" orient="auto"><path class="p-{m}" d="M0 0l8 4-8 4z"/></marker>' for m in ("ok", "viola"))
    n_viola = sum(1 for x in deps if x.get("tipo") == "violacao")
    return (
        f'<svg class="mapa" viewBox="0 0 {w:.0f} {h + 20:.0f}" style="min-width:{min(w, 760):.0f}px;max-width:{w * 1.15:.0f}px" role="img" aria-label="Mapa de componentes com {len(comps)} blocos, {len(deps)} dependências e {n_viola} violações; a lista completa está abaixo">'
        f"<defs>{marcas}</defs>{''.join(caixas)}{''.join(setas)}</svg>"
    )


def bloco_fontes() -> str:
    """Return the @font-face rules; a missing file falls back to the system font."""
    regras = []
    for familia, (arquivo, pesos) in FONTES.items():
        caminho = BASE / "assets" / "fontes" / f"{arquivo}.woff2"
        if not caminho.is_file():
            print(f"aviso: {caminho.relative_to(BASE)} não encontrado; o relatório usa a fonte do sistema", file=sys.stderr)
            continue
        dados = b64encode(caminho.read_bytes()).decode()
        regras.append(f'@font-face{{font-family:"{familia}";font-weight:{pesos};font-display:swap;src:url(data:font/woff2;base64,{dados}) format("woff2")}}')
    return "\n".join(regras)


def bloco_arquitetura(arq: dict) -> str:
    nomes = {c["id"]: c.get("nome", c["id"]) for c in arq["componentes"]}
    viol = [x for x in arq.get("dependencias", []) if x.get("tipo") == "violacao"]
    lista_v = "".join(f'<li>{icone("nao_atende")}<b>{e(nomes[x["de"]])} → {e(nomes[x["para"]])}</b> {prosa(x.get("nota", ""))}</li>' for x in viol)
    papeis = "".join(f'<li><b>{e(c.get("nome", c["id"]))}</b>' + (f' <code>{e(c["caminho"])}</code>' if c.get("caminho") else "") + f'<br>{prosa(c.get("papel", ""))}</li>' for c in arq["componentes"])
    declarado = f'<dt>Estilo declarado</dt><dd>{prosa(arq.get("estilo_declarado") or "Nenhum estilo documentado")}</dd>'
    legenda = '<p class="legenda"><span class="l-ok"></span>dependência esperada' + ('<span class="l-viola"></span>dependência que contraria a regra do projeto' if viol else "") + "</p>"
    return (
        f'<p class="lead">{prosa(arq["resumo"])}</p><dl class="estilos">{declarado}<dt>Estilo observado</dt><dd>{prosa(arq.get("estilo_observado", ""))}</dd></dl>'
        f'<div class="rolar">{diagrama(arq)}</div>{legenda}'
        + (f'<h3>Dependências que contrariam a regra</h3><ul class="viols">{lista_v}</ul>' if viol else "")
        + f'<h3>Papel de cada componente</h3><ul class="papeis">{papeis}</ul>'
    )


def bloco_criterios(d: dict, catalogo: dict) -> str:
    status = {c["id"]: c for c in d["criterios"]}
    partes = []
    ordem = ["nao_atende", "parcial", "nao_verificado", "atende", "nao_se_aplica"]
    for dim in catalogo["dimensoes"]:
        cont = Counter(status[c["id"]]["status"] for c in dim["criterios"])
        lis = "".join(
            f'<li class="{status[c["id"]]["status"]}"><span class="st">{icone(status[c["id"]]["status"])}{STATUS[status[c["id"]]["status"]]}</span>'
            f'<div><b>{prosa(c["titulo"])}</b> <span class="meta">{e(c["id"])}{" · essencial" if c["peso"] == 3 else ""}</span><p>{prosa(status[c["id"]]["nota"])}</p><p class="porque">Por que conta: {prosa(c["porque"])}. Evidência: {e(c["base"])}.</p></div></li>'
            for c in sorted(dim["criterios"], key=lambda c: (ordem.index(status[c["id"]]["status"]), -c["peso"]))
        )
        resumo = ", ".join(f"{cont[s]} {STATUS[s].lower()}" for s in ("atende", "parcial", "nao_atende", "nao_verificado", "nao_se_aplica") if cont[s])
        partes.append(f'<details class="dim" id="criterios-{e(dim["id"])}"{" open" if dim["id"] == "agentes" else ""}><summary><span class="tit">{e(dim["titulo"])}</span><span class="meta">{e(resumo)}</span></summary><ul class="crits">{lis}</ul></details>')
    return "".join(partes)


def montar(d: dict, catalogo: dict) -> str:
    ordem = list(SEVERIDADES)
    achados = sorted(d["achados"], key=lambda a: (ordem.index(a["severidade"]), {"P": 0, "M": 1, "G": 2}[a["esforco"]], a["id"]))
    cont = Counter(a["severidade"] for a in achados)
    p = d["projeto"]
    ficha = [("Commit", p.get("commit")), ("Branch", p.get("branch")), ("Stack", p.get("stack")), ("Tamanho", p.get("tamanho")), ("Data", p.get("data") or date.today().strftime("%d/%m/%Y"))]
    valores = {
        "TITULO": e(f'Diagnóstico de {p.get("nome", "projeto")}'),
        "PROJETO": e(p.get("nome", "projeto")),
        "FICHA": "".join(f"<div><dt>{k}</dt><dd>{e(v)}</dd></div>" for k, v in ficha if v),
        "MANCHETE": prosa(d["resumo"]["manchete"]),
        "RESUMO": prosa(d["resumo"]["texto"]),
        "CONTAGEM": "".join(f'<li class="{s}"><a href="#falhas" data-ir="{s}"><b>{cont[s]}</b><span>{icone(s)}{SEVERIDADES[s]}{"" if cont[s] == 1 else "s"}</span></a></li>' for s in ordem),
        "DIMENSOES": bloco_dimensoes(calcular_faixas(d, catalogo), d["resumo"].get("por_dimensao", {})),
        "PASSOS": bloco_passos(d),
        "FILTRO_SEV": '<button type="button" data-f="" aria-pressed="true">Todas</button>' + "".join(f'<button type="button" data-f="{s}" aria-pressed="false">{icone(s)}{SEVERIDADES[s]} ({cont[s]})</button>' for s in ordem if cont[s]),
        "FILTRO_DIM": "".join(f'<option value="{e(x["id"])}">{e(x["titulo"])}</option>' for x in catalogo["dimensoes"]),
        "ACHADOS": "".join(bloco_achado(d, a, catalogo) for a in achados) or '<p class="vazio">Nenhuma falha confirmada.</p>',
        "ARQUITETURA": bloco_arquitetura(d["arquitetura"]),
        "CRITERIOS": bloco_criterios(d, catalogo),
        "FORTES": "".join(f"<li>{icone('atende')}<span>{prosa(x)}</span></li>" for x in d.get("pontos_fortes", [])) or "<li>Nenhum ponto registrado.</li>",
        "PERGUNTAS": f'<div class="lim"><h2>Perguntas para o time</h2><ul>{"".join(f"<li>{pergunta(x)}</li>" for x in d["perguntas"])}</ul></div>' if d.get("perguntas") else "",
        "LIMITES": "".join(f"<li>{prosa(x)}</li>" for x in d["limites"]),
        "REGRA": prosa(
            "A faixa vem da proporção de critérios atendidos, com peso maior para os essenciais: Sólido a partir de 85%, Adequado de 70%, Frágil de 40%. "
            "Falha crítica aberta leva a dimensão a Crítico, e falha alta, no máximo a Frágil. Não verificado e não se aplica ficam fora da conta. Os cortes são convenção deste relatório, não padrão de mercado."
        ),
        "BASES": "".join(f"<li><b>Evidência {e(k)}:</b> {e(v[0].lower() + v[1:])}.</li>" for k, v in catalogo["bases"].items()),
    }
    valores["FONTES"] = bloco_fontes()
    html = (BASE / "templates" / "relatorio.html").read_text(encoding="utf-8")
    return re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: valores[m.group(1)], html)


def destino_padrao(repo: Path) -> Path:
    """Return the default report path, refusing one that a symlink takes out of the repo."""
    pasta = repo / PASTA_PADRAO
    nome = re.sub(r"[^\w.-]+", "-", repo.name).strip("-.") or "projeto"
    saida = pasta / f"diagnostico-{nome}-{date.today().isoformat()}.html"
    # Um link simbólico plantado no repositório faria o relatório sobrescrever um arquivo de fora dele
    for alvo in (saida, saida.with_suffix(".json")):
        if repo not in alvo.resolve().parents:
            raise ValueError(f"{alvo.relative_to(repo)} leva para fora do repositório; informe --out")
    return saida


def preparar_pasta(pasta: Path) -> None:
    """Create the output folder; the default one is born ignored by git."""
    nova = not pasta.exists()
    pasta.mkdir(parents=True, exist_ok=True)
    if pasta.parts[-2:] != PASTA_PADRAO.parts:
        return
    if nova:
        # O relatório descreve falhas abertas; versionar é escolha do time, que pode apagar este arquivo
        (pasta / ".gitignore").write_text("*\n", encoding="utf-8")
    elif not (pasta / ".gitignore").exists():
        print(f"aviso: {pasta} não tem .gitignore próprio; confira se o relatório deve ir para o git", file=sys.stderr)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("achados")
    ap.add_argument("--repo", help="raiz do repositório diagnosticado; sem ela as evidências não são conferidas")
    ap.add_argument("--out", help=f"caminho do HTML; o padrão é <repo>/{PASTA_PADRAO}/diagnostico-<repo>-<data>.html")
    ap.add_argument("--so-validar", action="store_true")
    a = ap.parse_args()
    try:
        d = json.loads(Path(a.achados).read_text(encoding="utf-8"))
    except (OSError, ValueError) as erro:
        print(f"erro ao ler {a.achados}: {erro}", file=sys.stderr)
        return 2
    catalogo = json.loads((BASE / "references" / "criterios.json").read_text(encoding="utf-8"))
    repo = Path(a.repo).expanduser().resolve() if a.repo else None
    erros = validar(d, repo, catalogo)
    if erros:
        print(f"{len(erros)} problema(s) em {a.achados}; nada foi gerado:", file=sys.stderr)
        for x in dict.fromkeys(erros):
            print(f"  - {x}", file=sys.stderr)
        return 1
    if repo is None:
        print("aviso: sem --repo, as evidências não foram conferidas no disco", file=sys.stderr)
    for f in calcular_faixas(d, catalogo):
        print(f"{f['titulo']}: {f['nome']}")
    if not a.so_validar:
        try:
            if a.out:
                saida = Path(a.out).expanduser().resolve()
            else:
                saida = destino_padrao(repo) if repo else Path("relatorio.html").resolve()
            preparar_pasta(saida.parent)
        except (OSError, ValueError) as erro:
            print(f"erro no destino: {erro}", file=sys.stderr)
            return 2
        saida.write_text(montar(d, catalogo), encoding="utf-8")
        # O JSON ao lado permite comparar com o próximo diagnóstico e reaproveitar os ids
        saida.with_suffix(".json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"relatório → {saida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
