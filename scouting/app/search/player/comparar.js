// Poe qualquer jogador ao lado de alguem do meu elenco, com as mesmas variaveis da tabela.
import { escapeHtml, formatMoney, formatStat, playerName } from "../core/utils.js";

const extras = new Map();
async function linhaDeQuemJogouPouco(uid, pos, season) {
  const url = `${season ? `/seasons/${encodeURIComponent(season)}/data/` : "data/"}${pos}.extra.json`;
  if (!extras.has(url)) {
    extras.clear();
    const p = fetch(url).then((r) => { if (!r.ok) throw new Error(url); return r.json(); });
    extras.set(url, p);
    p.catch(() => extras.delete(url));
  }
  const dados = await extras.get(url).catch(() => null);
  for (const { fields, rows } of dados ? [dados.com_jogo, dados.sem_jogo] : []) {
    const i = fields.indexOf("uid"), row = rows.find((r) => String(r[i]) === String(uid));
    if (row) return Object.fromEntries(fields.map((f, k) => [f, row[k]]));
  }
  return null;
}

// Nestas posicoes a nota do painel acompanha pouco o nivel real do jogador.
const NOTA_FRACA = ["DM", "CM", "CB", "FB_WB"];
const num = (v) => (v == null || v === "" || !Number.isFinite(Number(v)) ? null : Number(v));

export async function compararComElenco(player, dataset, season, loadPositionFn, atual, notasDe) {
  const alvo = document.getElementById("dialog-comparar"), T = (s) => (window.__t ? window.__t(s) : s);
  if (!alvo) return;
  alvo.hidden = true;
  alvo.replaceChildren();
  const pos = dataset?.position || player.position_groups?.[0];
  if (!pos) return;
  const ds = dataset || (await loadPositionFn?.(pos, season).catch(() => null));
  if (!ds || !atual()) return;
  const ele = ds.players.find((p) => String(p.uid) === String(player.uid)) || (await linhaDeQuemJogouPouco(player.uid, pos, season)) || player;
  if (!atual()) return;
  const meus = ds.players.filter((p) => p.is_hull && String(p.uid) !== String(player.uid));
  if (!meus.length) return;
  const padrao = [...meus].sort((a, b) => (b.minutes || 0) - (a.minutes || 0))[0];
  const jogou = (ele.minutes || 0) > 0, nome = playerName(player), nivel = window.Nivel?.ver();
  if (nivel && player.nivel == null && ele.nivel != null) {
    document.getElementById("dialog-player-meta")?.insertAdjacentHTML("beforeend", ` ${window.Nivel.html(ele.nivel, ele.potencial)}`);
  }
  const n1 = (v) => v.toLocaleString(L("pt-BR", "en-GB"), { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const estrela = (v) => `${window.Nivel.txt(v)} ★`;
  const inteiro = (v) => v.toLocaleString(L("pt-BR", "en-GB"));
  const data = (v) => (v ? String(v).slice(0, 10).split("-").reverse().join("/") : null);

  // sentido: 1 = maior e melhor, -1 = menor e melhor, 0 = so informa.
  const grupos = [
    [L("Visão geral", "Overview"), [
      ...(nivel ? [["nivel", L("Nível hoje", "Level now"), 1, estrela], ["potencial", L("Potencial", "Potential"), 1, estrela]] : []),
      ["score_overall", L("Nota da função", "Role score"), 1, n1], ["proj_league_score", L("Projeção na sua liga", "Projected in your league"), 1, n1],
      ["avg_rating", L("Nota média nos jogos", "Average match rating"), 1, (v) => formatStat("avg_rating", v)], ["minutes", L("Minutos", "Minutes"), 0, inteiro],
      ["vinda", L("Chance de vir", "Chance of coming"), 0, (v) => ["", L("baixa", "low"), L("média", "fair"), L("boa", "good")][v]], ["age", L("Idade", "Age"), 0, String], ["wage", L("Salário", "Wage"), -1, (v) => formatMoney(v, "wage")], ["contract_end", L("Fim do contrato", "Contract ends"), 0, data],
    ]],
    [L("Estatísticas da posição", "Position stats"), (ds.metrics || []).map((m) => [m.key, T(m.label), m.higher_is_better === false ? -1 : 1, (v) => formatStat(m.key, v)])],
  ];

  alvo.innerHTML = `<div class="cp-topo"><h3>${L("Comparação com o seu elenco", "Compared with your squad")}</h3>
    <label><span>${L("Comparar com", "Compare with")}</span><select class="cp-sel">${[...meus].sort((a, b) => playerName(a).localeCompare(playerName(b), "pt-BR"))
      .map((p) => `<option value="${escapeHtml(p.uid)}">${escapeHtml(playerName(p))}</option>`).join("")}</select></label></div><div class="cp-corpo" aria-live="polite"></div>`;
  const sel = alvo.querySelector("select"), corpo = alvo.querySelector(".cp-corpo");
  const desenhar = () => {
    const meu = meus.find((p) => String(p.uid) === sel.value), nomeMeu = playerName(meu);
    const valor = (p, k, f) => {
      const semJogo = !(p.minutes > 0) && !["nivel", "potencial", "vinda", "minutes", "age", "wage", "contract_end"].includes(k);
      const r = notasDe && !semJogo ? notasDe(p) : null;
      const bruto = r && k === "score_overall" ? r.nota : r && k === "proj_league_score" ? r.proj : p[k];
      const v = semJogo || (k === "wage" && !num(p[k])) ? null : k === "contract_end" ? p[k] || null : num(bruto);
      const pct = k.startsWith("score") || semJogo ? null : num(`pct_${k}` in p && r ? r.pct(k) : p[`pct_${k}`]);
      return { v, html: v == null ? "—" : `${escapeHtml(f(v))}${pct == null ? "" : ` <small title="${L(`Supera cerca de ${Math.round(pct)}% dos jogadores da posição`, `Better than about ${Math.round(pct)}% of players in the position`)}">${Math.round(pct)}</small>`}` };
    };
    const linha = ([k, rotulo, sentido, f]) => {
      const a = valor(ele, k, f), b = valor(meu, k, f), d = sentido && a.v != null && b.v != null && f(a.v) !== f(b.v) ? Math.sign((a.v - b.v) * sentido) : 0;
      return { d, compara: Boolean(sentido) && a.v != null && b.v != null, tem: a.v != null || b.v != null, html: `<tr><th scope="row">${escapeHtml(rotulo)}</th><td class="${d > 0 ? "sobe" : ""}">${a.html}${d > 0 ? `<span class="cp-m" aria-label="${L("melhor", "better")}">▲</span>` : ""}</td><td class="${d < 0 ? "sobe" : ""}">${b.html}${d < 0 ? `<span class="cp-m" aria-label="${L("melhor", "better")}">▲</span>` : ""}</td></tr>` };
    };
    const linhas = grupos.map(([t, ls]) => [t, ls.map(linha).filter((x) => x.tem)]);
    const est = linhas[1][1].filter((x) => x.compara), ganha = est.filter((x) => x.d > 0).length, perde = est.filter((x) => x.d < 0).length;
    const veredito = !jogou ? L(`${nome} não jogou nesta temporada. Sem estatísticas, só dá para comparar nível, potencial e custo: observe antes de contratar.`, `${nome} has not played this season. With no stats, you can only compare level, potential and cost: scout before signing.`)
      : est.length ? L(`${nome} é melhor em ${ganha} de ${est.length} estatísticas da posição, e ${nomeMeu} em ${perde}.`, `${nome} is better in ${ganha} of ${est.length} position stats, and ${nomeMeu} in ${perde}.`)
        : L("Não há estatísticas dos dois para comparar.", "There are no stats for both players to compare.");
    const falta = jogou && est.length < linhas[1][1].length ? L("Um traço quer dizer que a liga do jogador não registra aquela estatística no save.", "A dash means that player's league does not record that stat in the save.") : "";
    // Muita estatistica boa com nivel baixo engana: diz de onde vem o numero e quem e mesmo mais forte.
    const avisos = [[ele, nome], [meu, nomeMeu]].filter(([p]) => p.minutes > 0 && p.stats_league && p.stats_league !== meu.league).map(([p, n]) =>
      L(`Os números de ${n} são de outra liga: ${p.stats_league}, temporada ${p.last_season}. A projeção já desconta isso; as estatísticas abaixo, não.`,
        `${n}'s numbers are from another league: ${p.stats_league}, season ${p.last_season}. The projection already allows for that; the stats below do not.`));
    const na = num(ele.nivel), nb = num(meu.nivel);
    if (nivel && na != null && nb != null && Math.abs(na - nb) >= 0.7) {
      const [forte, fraco, x, y] = na > nb ? [nome, nomeMeu, na, nb] : [nomeMeu, nome, nb, na];
      avisos.push(L(`No nível de hoje, ${forte} está acima: ${estrela(x)} contra ${estrela(y)} de ${fraco}. Se as estatísticas disserem o contrário, dê mais peso ao nível.`,
        `On level today, ${forte} is ahead: ${estrela(x)} against ${estrela(y)} for ${fraco}. If the stats say otherwise, give level more weight.`));
    }
    corpo.innerHTML = `<p class="cp-v">${escapeHtml(veredito)}</p>${avisos.map((x) => `<p class="cp-a">${escapeHtml(x)}</p>`).join("")}<div class="cp-g">${linhas.filter(([, l]) => l.length).map(([t, l]) => `<table class="cp-t"><caption>${t}</caption><thead><tr><th scope="col"></th><th scope="col">${escapeHtml(nome)}</th><th scope="col">${escapeHtml(nomeMeu)}</th></tr></thead><tbody>${l.map((x) => x.html).join("")}</tbody></table>`).join("")}</div>
      <p class="subtitle">${[jogou ? L("O número pequeno é a comparação com a posição: 91 supera cerca de 91% dos jogadores.", "The small number compares with the position: 91 beats about 91% of players.") : "", falta, jogou && NOTA_FRACA.includes(pos) ? L("Nesta posição, a nota da função acompanha pouco o nível real: olhe o conjunto.", "In this position, the role score follows real level only loosely: look at the whole picture.") : ""].filter(Boolean).join(" ")}</p>`;
  };
  sel.value = String(padrao.uid);
  sel.onchange = desenhar;
  desenhar();
  alvo.hidden = false;
}
