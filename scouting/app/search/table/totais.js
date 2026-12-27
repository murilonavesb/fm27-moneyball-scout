// Resumo da lista filtrada, logo acima da tabela.
import { POS_LABELS } from "../core/constants.js";
import { els, state } from "../core/state.js";

const pt = () => Boolean(window.__t);
const L = (a, b) => (pt() ? a : b);
const num = (v, d = 0) => v.toLocaleString(undefined, { minimumFractionDigits: d, maximumFractionDigits: d });
const validos = (rows, campo) => rows.map((r) => r[campo]).filter((v) => v !== null && v !== undefined && v !== "" && Number.isFinite(Number(v))).map(Number);
function meio(v) {
  if (!v.length) return null;
  const s = [...v].sort((a, b) => a - b), m = s.length >> 1;
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
}

export function renderTotais(dataset, rows) {
  const box = document.getElementById("totais");
  if (!box) return;
  const min = Number(els.minMins.value);
  const universo = dataset.players.reduce((n, p) => n + (p.is_hull ? p.minutes >= Math.min(90, min) : p.minutes >= min ? 1 : 0), 0);
  // O elenco proprio aparece na lista, mas nao e candidato: fica fora das medias.
  const fora = rows.filter((r) => !r.is_hull);
  const meus = rows.length - fora.length;
  const pos = POS_LABELS[dataset.position] || dataset.position;
  const nomePos = pt() ? String(window.__t(pos) ?? pos).toLowerCase() : pos.toLowerCase();
  const idade = validos(fora, "age"), salario = meio(validos(fora, "wage")), proj = validos(fora, "proj_active_score");
  const semValor = fora.filter((r) => r.value === null || r.value === undefined).length;
  const itens = [];
  if (idade.length) itens.push([L("Idade média", "Average age"), num(idade.reduce((a, b) => a + b, 0) / idade.length)]);
  if (salario !== null) itens.push([L("Salário do meio", "Median wage"), `${window.Moeda.fmt(salario, "wage")} ${window.Moeda.sufixo()}`,
    L("Metade da lista ganha até isso, metade ganha mais", "Half the list earns up to this, half earns more")]);
  if (proj.length) itens.push([L("Maior projeção", "Best projection"), num(proj.reduce((a, b) => Math.max(a, b)), 1)]);
  if (semValor) itens.push([L("Sem valor no save", "No value in save"), num(semValor),
    L("O save não informa o valor. O filtro de valor máximo não esconde esses jogadores.", "The save has no value for them. The max value filter does not hide these players.")]);

  const total = document.createElement("p");
  total.className = "totais-n"; total.setAttribute("role", "status");
  const forte = document.createElement("strong"); forte.dataset.nome = ""; forte.textContent = num(rows.length);
  const resto = document.createElement("span"); resto.dataset.nome = "";
  resto.textContent = L(`de ${num(universo)} ${nomePos}`, `of ${num(universo)} ${nomePos}`) + (meus ? L(` (${meus} do seu time)`, ` (${meus} in your team)`) : "");
  total.append(forte, resto);
  const dl = document.createElement("dl");
  for (const [k, v, dica] of itens) {
    const d = document.createElement("div"), dt = document.createElement("dt"), dd = document.createElement("dd");
    dt.textContent = k; dd.textContent = v; dt.dataset.nome = dd.dataset.nome = "";
    if (dica) d.title = dica;
    d.append(dt, dd); dl.append(d);
  }
  box.replaceChildren(total, dl);
  renderLegenda();
}

// Explica os dois numeros de cada coluna de estatistica e as cores.
export function renderLegenda() {
  const box = document.getElementById("legenda");
  if (!box) return;
  box.hidden = Boolean(state.uiPrefs?.hidePctPills);
  const pilula = (cls, txt) => `<span class="pct-pill ${cls}">${txt}</span>`;
  const faixa = (cls, txt, nome) => `<span class="legenda-item">${pilula(cls, txt)} ${nome}</span>`;
  box.innerHTML = `<p data-nome>${L("Exemplo", "Example")}: <b>${num(11.04, 2)}</b> ${L("é o número do jogador", "is the player's number")}; ${pilula("pct-elite", "91")} ${(state.comparacao?.metodo || "percentile") === "percentile" ? L("é a comparação: ele supera cerca de 91% dos jogadores da posição", "is the comparison: better than about 91% of players in the position") : L("é a comparação com a posição, de 0 a 100", "is the comparison with the position, from 0 to 100")}</p>
    <p data-nome>${faixa("pct-elite", "85+", L("ótimo", "excellent"))}${faixa("pct-good", "65–84", L("bom", "good"))}${faixa("pct-mid", "35–64", L("médio", "average"))}${faixa("pct-low", "0–34", L("fraco", "weak"))}</p>`;
}
