// Filtros por estatistica (gols por 90, xG sem penalti...) e por atributo (1 a 20). So encurtam a lista; as notas nao mudam.
import { state, activeDataset } from "../core/state.js";
import { getMetricCatalog } from "../scoring/scoring.js";
import { matchesPlayer, positionPopoverFallback, readScalarFilters } from "./filters.js";
import { ehAtributo } from "./atributos.js";
import { formatStat, showToast } from "../core/utils.js";
import { toggleRowShortlist } from "../player/profile.js";

const en = () => document.documentElement.lang === "en";
const tr = (s) => (window.__t ? window.__t(s) : s);
const L = (pt, e) => (en() ? e : pt);
const num = (k, v) => k === "nivel" || k === "potencial" ? `${window.Nivel.txt(v)} ★` : (en() ? formatStat(k, v) : formatStat(k, v).replace(".", ","));
const RAPIDAS = {
  GK: ["save_pct", "xg_prevented_p90", "goals_allowed_p90", "pass_pct"],
  CB: ["headers_won_pct", "tackle_pct", "interceptions_p90", "pass_pct", "mistakes_p90"],
  FB_WB: ["tackle_pct", "op_crosses_cmp_p90", "xa_p90", "dribbles_p90"],
  DM: ["tackle_pct", "interceptions_p90", "poss_won_p90", "pass_pct"],
  CM: ["pass_pct", "prog_passes_p90", "key_passes_p90", "xa_p90"],
  AM: ["xa_p90", "key_passes_p90", "npxg_p90", "dribbles_p90"],
  W: ["dribbles_p90", "xa_p90", "npxg_p90", "op_crosses_cmp_p90"],
  ST: ["goals_p90", "npg_p90", "npxg_p90", "conversion_pct", "xa_p90"],
};
const col = new Intl.Collator("pt-BR", { numeric: true, sensitivity: "base" });
const semPct = (s) => s.replace(/^%\s*(de |do |dos |das |da )?/, "");
const ATRIBUTOS = {
  GK: ["reflexes", "handling", "one_on_ones", "aerial_reach", "positioning"],
  CB: ["heading", "jumping_reach", "marking", "tackling", "positioning", "strength"],
  FB_WB: ["crossing", "tackling", "pace", "stamina", "marking"],
  DM: ["tackling", "positioning", "passing", "stamina", "decisions"],
  CM: ["passing", "vision", "first_touch", "stamina", "decisions"],
  AM: ["passing", "vision", "technique", "first_touch", "finishing"],
  W: ["dribbling", "crossing", "pace", "acceleration", "finishing"],
  ST: ["finishing", "heading", "off_the_ball", "composure", "pace"],
};
// Os dois blocos dividem a mesma lista de filtros; cada um cuida do seu tipo.
const PAINEIS = [
  {
    id: "estat", meu: (k) => !ehAtributo(k), itens: (cat) => cat.list,
    rapidas: () => ["nivel", "potencial", ...(RAPIDAS[state.pos] || [])],
    outra: () => L("Outra estatística", "Another stat"), busca: () => L("Buscar estatística...", "Search stats..."),
    varias: () => L("Estatísticas", "Statistics"), vazio: () => L("Nenhuma estatística encontrada", "No stats found"),
  },
  {
    id: "atrib", meu: ehAtributo, itens: (cat) => cat.atributos,
    rapidas: () => (ATRIBUTOS[state.pos] || []).map((k) => `at_${k}`),
    outra: () => L("Outro atributo", "Another attribute"), busca: () => L("Buscar atributo...", "Search attributes..."),
    varias: () => L("Atributos", "Attributes"), vazio: () => L("Nenhum atributo encontrado", "No attributes found"),
  },
];
for (const p of PAINEIS) { p.box = document.getElementById(p.id); p.desenhado = ""; }
const ativos = () => (state.statFilters[state.pos] ||= []);
let refresh = () => {};

function valores(ds, key) {
  const s = readScalarFilters();
  return ds.players
    .filter((p) => Number.isFinite(p[key]) && matchesPlayer(p, s, "stats"))
    .map((p) => (window.Nivel ? window.Nivel.filtro(key, p[key]) : p[key]))
    .sort((a, b) => a - b);
}
const quantil = (v, q) => (v.length ? v[Math.min(v.length - 1, Math.floor(v.length * q))] : null);
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}
function adicionar(painel, key) {
  const meta = getMetricCatalog(activeDataset()).byKey.get(key);
  ativos().push({ key, op: meta.higher_is_better ? "min" : "max", value: null });
  painel.desenhado = "";
  refresh();
  [...painel.box.querySelectorAll(".estat-linha input")].at(-1)?.focus();
}

// Mesmo menu de Ligas e Clubes: botao, busca e lista.
function menuOutra(painel, cat, usados) {
  const btn = el("button", "multi-trigger");
  btn.type = "button";
  btn.id = `btn-${painel.id}-outra`;
  btn.setAttribute("popovertarget", `pop-${painel.id}`);
  btn.setAttribute("aria-haspopup", "dialog");
  btn.setAttribute("aria-expanded", "false");
  btn.append(el("span", "trigger-label", painel.outra()));
  const pop = el("div", "filter-popover");
  pop.id = `pop-${painel.id}`;
  pop.popover = "auto";
  pop.setAttribute("role", "dialog");
  pop.setAttribute("aria-label", painel.outra());
  const wrap = el("div", "popover-search-wrap");
  const busca = el("input", "popover-search");
  busca.type = "search";
  busca.placeholder = painel.busca();
  busca.setAttribute("aria-label", busca.placeholder);
  wrap.append(busca);
  const list = el("div", "popover-list");
  list.setAttribute("role", "listbox");
  list.setAttribute("aria-label", painel.varias());
  pop.append(wrap, list);
  const limpo = (t) => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const itens = painel.itens(cat)
    .filter((m) => !usados.has(m.key) && (m.category !== "Goalkeeping" || ehAtributo(m.key) || state.pos === "GK"))
    .map((m) => ({ key: m.key, nome: tr(m.label), grupo: tr(m.category), alvo: limpo(`${tr(m.label)} ${m.label} ${m.outros || ""}`) }))
    .sort((a, b) => col.compare(a.grupo, b.grupo) || col.compare(semPct(a.nome), semPct(b.nome)));
  const desenhar = () => {
    const q = limpo(busca.value.trim());
    const achados = itens.filter((m) => m.alvo.includes(q));
    let grupo = "";
    list.replaceChildren();
    for (const m of achados) {
      if (m.grupo !== grupo) {
        grupo = m.grupo;
        const g = el("div", "popover-grupo", grupo);
        g.setAttribute("role", "presentation");
        list.append(g);
      }
      const o = el("button", "popover-option");
      o.type = "button";
      o.dataset.key = m.key;
      o.setAttribute("role", "option");
      o.setAttribute("aria-selected", "false");
      o.tabIndex = -1;
      o.append(el("span", "opt-label", m.nome));
      o.onclick = () => { pop.hidePopover(); adicionar(painel, m.key); };
      list.append(o);
    }
    if (!achados.length) list.append(el("div", "popover-empty", painel.vazio()));
  };
  busca.oninput = desenhar;
  pop.addEventListener("keydown", (e) => {
    const ops = [...list.querySelectorAll(".popover-option")];
    const i = ops.indexOf(document.activeElement);
    if (e.key === "ArrowDown") { e.preventDefault(); ops[Math.min(ops.length - 1, i + 1)]?.focus(); }
    else if (e.key === "ArrowUp") { e.preventDefault(); (i <= 0 ? busca : ops[i - 1]).focus(); }
    else if (e.key === "Enter" && e.target === busca) { e.preventDefault(); ops[0]?.click(); }
  });
  pop.addEventListener("toggle", (e) => {
    const aberto = e.newState === "open";
    btn.setAttribute("aria-expanded", String(aberto));
    if (!aberto) return;
    busca.value = "";
    desenhar();
    positionPopoverFallback(pop, btn);
    busca.focus();
  });
  return [btn, pop];
}

function dica(linha, f, ds) {
  const v = valores(ds, f.key);
  const alto = f.op === "min";
  const meio = quantil(v, 0.5);
  const topo = quantil(v, alto ? 0.75 : 0.25);
  linha.querySelector(".estat-dica").textContent = v.length
    ? L(
        `Entre ${v.length} jogadores, o do meio tem ${num(f.key, meio)}`,
        `Among ${v.length} players, the middle one has ${num(f.key, meio)}`
      )
    : L("Nenhum jogador da lista tem este dado", "No player in the list has this stat");
  const b = linha.querySelector(".estat-topo");
  b.hidden = !v.length;
  b.textContent = L(`Só os 25% melhores (${num(f.key, topo)})`, `Top 25% only (${num(f.key, topo)})`);
  b.onclick = () => {
    if (topo === null) return;
    f.value = Math.round(topo * 100) / 100;
    linha.querySelector("input").value = String(f.value).replace(".", en() ? "." : ",");
    refresh();
  };
}

function desenharPainel(painel, ds, cat) {
  const { box } = painel;
  if (!box) return;
  if (painel.id === "atrib" && !cat.atributos.length) return;
  const lista = ativos().filter((f) => painel.meu(f.key));
  const sig = `${state.pos}|${document.documentElement.lang}|${JSON.stringify(lista)}`;
  const focado = box.contains(document.activeElement) && document.activeElement.tagName === "INPUT";
  if (sig !== painel.desenhado && !focado) {
    painel.desenhado = sig;
    const linhas = lista.map((f) => {
      const nome = tr(cat.byKey.get(f.key)?.label || f.key);
      const row = el("div", "estat-linha");
      const op = el("select");
      op.setAttribute("aria-label", L(`Regra de ${nome}`, `Rule for ${nome}`));
      op.append(new Option(L("no mínimo", "at least"), "min"), new Option(L("no máximo", "at most"), "max"));
      op.value = f.op;
      op.onchange = () => { f.op = op.value; refresh(); };
      const inp = el("input");
      inp.type = "text";
      inp.inputMode = "decimal";
      inp.placeholder = ehAtributo(f.key) ? L("1 a 20", "1 to 20") : L("Valor", "Value");
      inp.setAttribute("aria-label", nome);
      inp.value = f.value === null ? "" : String(f.value).replace(".", en() ? "." : ",");
      let t;
      inp.oninput = () => {
        clearTimeout(t);
        t = setTimeout(() => {
          const s = inp.value.trim().replace("%", "").replace(",", ".");
          const n = s === "" ? null : Number(s);
          if (Number.isNaN(n)) { inp.setAttribute("aria-invalid", "true"); return; }
          inp.removeAttribute("aria-invalid");
          f.value = n;
          refresh();
        }, 300);
      };
      const x = el("button", "btn-link", L("Tirar", "Remove"));
      x.type = "button";
      x.setAttribute("aria-label", L(`Tirar ${nome}`, `Remove ${nome}`));
      x.onclick = () => { const l = ativos(); l.splice(l.indexOf(f), 1); painel.desenhado = ""; refresh(); };
      const topo = el("button", "btn-link estat-topo");
      topo.type = "button";
      row.append(el("strong", "", nome), op, inp, topo, x, el("span", "estat-dica"));
      return row;
    });
    const usados = new Set(lista.map((f) => f.key));
    const add = el("div", "estat-add");
    for (const k of painel.rapidas()) {
      if (usados.has(k) || !cat.byKey.has(k)) continue;
      const b = el("button", "btn secondary btn-compact", `+ ${tr(cat.byKey.get(k).label)}`);
      b.type = "button";
      b.onclick = () => adicionar(painel, k);
      add.append(b);
    }
    add.append(...menuOutra(painel, cat, usados));
    box.replaceChildren(...linhas, add);
  }
  box.querySelectorAll(".estat-linha").forEach((row, i) => lista[i] && dica(row, lista[i], ds));
}

export function syncEstat() {
  const ds = activeDataset();
  if (!ds || !document.getElementById("estat")) return;
  const cat = getMetricCatalog(ds);
  const tem = cat.atributos.length > 0 && Boolean(ds.atributos);
  document.getElementById("atrib").hidden = !tem;
  const aviso = document.getElementById("atrib-aviso");
  aviso.hidden = tem;
  aviso.textContent = tem ? "" : window.Nivel?.ver()
    ? L("Esta temporada foi lida sem os atributos. Clique em Atualizar save.", "This season was read without attributes. Click Refresh Save.")
    : L("Ligue \"Mostrar nível e potencial\" no menu para usar este filtro.", "Turn on \"Show level and potential\" in the menu to use this filter.");
  for (const painel of PAINEIS) desenharPainel(painel, ds, cat);
  const obs = document.getElementById("btn-observar");
  const novos = state.filtered.filter((p) => !p.is_hull && !state.shortlist[p.uid]).length;
  obs.disabled = !novos || novos > 50;
  obs.textContent = L(novos && novos <= 50 ? `Observar os ${novos}` : "Observar todos", novos && novos <= 50 ? `Shortlist all ${novos}` : "Shortlist all");
  obs.title = novos > 50 ? L("Filtre até sobrar no máximo 50 jogadores", "Filter down to 50 players or fewer") : "";
}

export function setupEstat(fn) {
  refresh = fn;
  document.getElementById("btn-observar").onclick = () => {
    const novos = state.filtered.filter((p) => !p.is_hull && !state.shortlist[p.uid]);
    for (const p of novos) toggleRowShortlist(p);
    fn();
    showToast(L(`${novos.length} jogadores foram para Observados`, `${novos.length} players added to the shortlist`));
  };
}
