// Relatorio dos Observados. Compara cada um com o elenco, sugere o que fazer e guarda a evolucao entre saves.
import { state, loadJsonStorage, saveJsonStorage } from "../core/state.js";
import { clubNameOf, escapeHtml, parsePlayerPositions } from "../core/utils.js";

const HIST = "moneyball_observados_historico";
const en = () => document.documentElement.lang === "en";
const L = (pt, e) => (en() ? e : pt);
const dia = (d) => (en() ? d : d.split("-").reverse().join("/"));
const num = (v, c = 0) => Number(v).toLocaleString(en() ? "en-GB" : "pt-BR", { minimumFractionDigits: c, maximumFractionDigits: c });
const GR = { GK: "GK", DC: "CB", DL: "FB_WB", DR: "FB_WB", WBL: "FB_WB", WBR: "FB_WB", DM: "DM", MC: "CM", ML: "W", MR: "W", AML: "W", AMR: "W", AMC: "AM", STC: "ST" };
const NO = { GK: ["goleiro", "goalkeeper"], DC: ["zagueiro", "centre-back"], DL: ["lateral esquerdo", "left-back"], DR: ["lateral direito", "right-back"], WBL: ["ala esquerdo", "left wing-back"], WBR: ["ala direito", "right wing-back"], DM: ["volante", "defensive midfielder"], MC: ["meio-campo", "central midfielder"], ML: ["meia esquerdo", "left midfielder"], MR: ["meia direito", "right midfielder"], AML: ["ponta esquerda", "left winger"], AMR: ["ponta direita", "right winger"], AMC: ["meia ofensivo", "attacking midfielder"], STC: ["atacante", "striker"] };
const nomePos = (p) => (NO[p] ? L(...NO[p]) : p);
const dias = (a, b) => Math.round((new Date(b) - new Date(a)) / 864e5);
const hoje = () => state.meta?.in_game_date || "";
const chave = () => `${state.season || "latest"}:${hoje()}`;
const base = () => (state.season ? `/seasons/${encodeURIComponent(state.season)}/data/` : "data/");
const achados = new Map(); // chave da leitura -> Map(uid|grupo -> jogador ou null)
const contextos = new Map(); // chave da leitura -> elenco e tatica
const daLeitura = () => { const k = chave(); if (!achados.has(k)) achados.set(k, new Map()); return achados.get(k); };
const id = (e) => `${e.uid}|${e.pos_group || ""}`;
export const achado = (e) => daLeitura().get(id(e)) || null;

async function json(nome) { const r = await fetch(base() + nome); if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); }

async function lerContexto() {
  const k = chave(); if (contextos.has(k)) return;
  const [t, e] = await Promise.all([json("time.json"), json("elenco.json")]);
  // A tatica em uso e a que mais combina com a escalacao salva, como em Meu time.
  const por = new Map(t.elenco.map((p) => [p.uid, p])), quem = (n) => por.get(t.escalacao.find((x) => x.n === n)?.uid);
  const fit = (p, pos) => (!p ? 0 : p.natural.includes(pos) ? 2 : p.tambem.includes(pos) ? 1 : 0);
  const tatica = t.taticas.map((x) => [x, x.vagas.reduce((s, g) => s + fit(quem(g.n), g.com.pos), 0)]).sort((a, b) => b[1] - a[1])[0]?.[0];
  contextos.set(k, { tatica, titular: new Set(t.escalacao.map((x) => x.uid)), meus: e.jogadores });
}

// Le so os jogadores marcados e descarta o resto: os arquivos de cada posicao sao grandes.
async function acharJogadores() {
  const mapa = daLeitura(), falta = Object.values(state.shortlist).filter((e) => !mapa.has(id(e))), grupos = Map.groupBy(falta, (e) => e.pos_group || "");
  for (const [grp, lista] of grupos) {
    if (!grp) { for (const e of lista) mapa.set(id(e), null); continue; }
    const ds = state.cache.get(`${state.season || "latest"}:${grp}`) || (await json(`${grp}.json`));
    const uids = new Set(lista.map((e) => e.uid)); for (const p of ds.players) if (uids.has(p.uid)) { mapa.set(`${p.uid}|${grp}`, p); uids.delete(p.uid); }
    if (!uids.size) continue;
    const ex = await json(`${grp}.extra.json`).catch(() => null);
    for (const b of [ex?.com_jogo, ex?.sem_jogo]) { if (!b) continue; const i = b.fields.indexOf("uid"); for (const r of b.rows) if (uids.has(r[i])) { mapa.set(`${r[i]}|${grp}`, Object.fromEntries(b.fields.map((f, j) => [f, r[j]]))); uids.delete(r[i]); } }
    for (const u of uids) mapa.set(`${u}|${grp}`, null);
  }
}

const foto = (p) => ({ min: p.minutes ?? null, jogos: p.apps ?? null, gols: p.goals ?? null, ast: p.assists ?? null, media: p.avg_rating ?? null, nota: p.score_overall ?? null, clube: clubNameOf(p), sal: p.wage ?? null, fim: p.contract_end || "", lesao: p.last_injury || "", temp: state.season || "" });
function registrar() {
  const d = hoje(); if (!d) return;
  const h = loadJsonStorage(HIST, {}); let mudou = false;
  for (const e of Object.values(state.shortlist)) { const p = achado(e); if (!p) continue; const l = (h[e.uid] ||= {}); if (JSON.stringify(l[d]) !== JSON.stringify(foto(p))) { l[d] = foto(p); mudou = true; } }
  if (mudou) saveJsonStorage(HIST, h);
}
function historico(uid) { const h = loadJsonStorage(HIST, {})[uid] || {}, d = hoje(); return Object.entries(h).filter(([x]) => x <= d).sort((a, b) => a[0].localeCompare(b[0])); }

const emCurso = new Map();
export function preparar() {
  const k = chave(); if (!hoje()) return Promise.resolve();
  const p = (emCurso.get(k) || Promise.resolve()).then(() => Promise.all([lerContexto().catch(() => contextos.set(k, null)), acharJogadores()])).then(registrar);
  emCurso.set(k, p.catch(() => {})); return p;
}
export const pronto = () => contextos.has(chave()) && Object.values(state.shortlist).every((e) => daLeitura().has(id(e)));

// Nestas posicoes as estatisticas acompanham o nivel do jogador; em defesa e meio-campo, quase nada.
const CONFIAVEL = new Set(["GK", "AM", "W", "ST"]);
const usaNivel = () => Boolean(window.Nivel?.ver());
const NIVEL = { tentar: [3, ["Vale tentar", "Worth a bid"]], aposta: [2.5, ["Aposta para o futuro", "One for the future"]], reserva: [2, ["Boa reserva", "Good backup"]], observar: [1, ["Observar mais", "Keep watching"]], nao: [0, ["Não melhora o time", "No upgrade"]], fora: [-1, ["Sem dados agora", "No data now"]] };

export function avaliar(e) {
  const p = achado(e), c = contextos.get(chave()), grp = e.pos_group, porque = [], cuidado = [], linhas = [];
  const fim = (nivel) => ({ nivel, ordem: NIVEL[nivel][0], rotulo: L(...NIVEL[nivel][1]), porque, cuidado, linhas });
  if (!p) { porque.push(grp ? L("Ele não apareceu na última leitura do save. Pode ter parado ou saído das ligas carregadas.", "He was not in the last save reading. He may have retired or left the loaded leagues.") : L("Não há estatísticas dele para comparar.", "There are no stats to compare.")); return fim("fora"); }
  if (p.is_hull) { porque.push(L("Já está no seu time.", "Already in your team.")); return { ...fim("nao"), rotulo: L("Já é seu", "Already yours") }; }
  const n = p.proj_league_score ?? p.score_overall, porNivel = usaNivel() && p.nivel != null, vagas = c?.tatica?.vagas.filter((g) => GR[g.com.pos] === grp) || [];
  const livre = !p.club_uid, resta = p.contract_end ? dias(hoje(), p.contract_end) : null, posicoes = [...parsePlayerPositions(p.positions), ...parsePlayerPositions(p.accomplished)];
  // cuidados
  if (vagas.length && !vagas.some((g) => posicoes.includes(g.com.pos))) cuidado.push(L(`Não joga de ${[...new Set(vagas.map((g) => nomePos(g.com.pos)))].join(" nem de ")}, como a sua tática pede.`, `Does not play ${[...new Set(vagas.map((g) => nomePos(g.com.pos)))].join(" or ")}, which your tactic uses.`));
  else if (vagas.length && !vagas.some((g) => posicoes.includes(g.com.pos) && posicoes.includes(g.sem.pos))) cuidado.push(L(`Não joga de ${[...new Set(vagas.map((g) => nomePos(g.sem.pos)))].join(" nem de ")}, que a vaga pede sem a bola.`, `Does not play ${[...new Set(vagas.map((g) => nomePos(g.sem.pos)))].join(" or ")}, needed out of possession.`));
  const poucos = (p.minutes || 0) < 900, ligaFraca = ["nat_top", "nat_lower", "none"].includes(p.league_rep_source);
  if (p.last_season) cuidado.push(L(`Números da temporada ${p.last_season}: a nova ainda tem poucos jogos.`, `Numbers from season ${p.last_season}: the new one has few games so far.`));
  if (!p.minutes) cuidado.push(L("Não jogou nesta temporada.", "Has not played this season."));
  else if (poucos && !porNivel) cuidado.push(L(`Só ${p.minutes || 0} minutos na temporada: a nota ainda pode mudar bastante.`, `Only ${p.minutes || 0} minutes this season: the score may still move a lot.`));
  if (ligaFraca && !livre && !porNivel) cuidado.push(L("Liga sem detalhes no save: a nota é menos segura.", "League not detailed in the save: the score is less certain."));
  if (p.age >= 32) cuidado.push(L(`Tem ${p.age} anos: solução de curto prazo.`, `Age ${p.age}: a short-term fix.`));
  if (p.injury_risk === "High") cuidado.push(L("Histórico de lesões preocupante.", "Worrying injury record."));
  if (p.suspended) cuidado.push(L("Tem suspensão a cumprir.", "Has a suspension to serve."));
  if (!porNivel && !CONFIAVEL.has(grp)) cuidado.push(L("Nesta posição, as estatísticas dizem pouco sobre a qualidade do jogador.", "In this role, stats say little about how good a player is."));
  if (porNivel) return porEstrelas({ p, n, c, grp, vagas, livre, resta, posicoes, porque, cuidado, linhas, fim });
  if (n == null) { porque.push(L("Jogou pouco para receber nota.", "Has not played enough to get a score.")); return fim("observar"); }
  // comparacao com o elenco
  const meus = (c?.meus || []).filter((r) => r.grupo === grp && !r.base && (r.proj_league_score ?? r.score_overall) != null).map((r) => ({ nome: r.name, idade: r.age, sal: r.wage, n: r.proj_league_score ?? r.score_overall, tit: c.titular.has(String(r.uid)), pouco: r.minutes < 450 })).sort((a, b) => b.n - a.n);
  linhas.push({ nome: L("Ele, na sua liga", "Him, in your league"), n, ele: true }, ...meus.slice(0, 4).map((m) => ({ nome: m.nome, n: m.n, extra: [m.tit ? L("titular", "starter") : "", m.pouco ? L("jogou pouco", "few minutes") : ""].filter(Boolean).join(", ") })));
  if (livre) porque.push(L("Está sem clube: não tem custo de transferência.", "Free agent: no transfer fee."));
  else if (resta != null && resta >= 0 && resta <= 183) porque.push(L(`Contrato acaba em ${resta} dias: tente acertar direto com ele.`, `Contract ends in ${resta} days: try to agree terms with him directly.`));
  if (!vagas.length) { porque.unshift(L("A tática em uso não tem essa função.", "The tactic in use has no such role.")); return fim("nao"); }
  const base = meus.filter((m) => !m.pouco).length >= vagas.length ? meus.filter((m) => !m.pouco) : meus, alvo = base[vagas.length - 1], res = base[vagas.length], dif = alvo ? n - alvo.n : 99; let nivel;
  if (!alvo) { nivel = "tentar"; porque.unshift(L("Falta gente no elenco para essa função.", "Your squad is short in this role.")); }
  else if (dif >= 5) { nivel = "tentar"; porque.unshift(L(`Seria titular: nota ${num(n)} contra ${num(alvo.n)} de ${alvo.nome}.`, `Would start: ${num(n)} against ${num(alvo.n)} for ${alvo.nome}.`)); }
  else if (dif >= -5 && alvo.idade >= 32 && p.age <= alvo.idade - 5) { nivel = "tentar"; porque.unshift(L(`Rende perto de ${alvo.nome} (${num(n)} contra ${num(alvo.n)}) e é ${alvo.idade - p.age} anos mais novo.`, `Performs close to ${alvo.nome} (${num(n)} against ${num(alvo.n)}) and is ${alvo.idade - p.age} years younger.`)); }
  else if (!res || n >= res.n + 5) { nivel = "reserva"; porque.unshift(res ? L(`Não passa de ${alvo.nome} (${num(alvo.n)}), mas é melhor que ${res.nome} (${num(res.n)}).`, `Not above ${alvo.nome} (${num(alvo.n)}), but better than ${res.nome} (${num(res.n)}).`) : L(`Não passa de ${alvo.nome} (${num(alvo.n)}), mas você não tem reserva com nota nessa função.`, `Not above ${alvo.nome} (${num(alvo.n)}), but you have no rated backup in this role.`)); }
  else { nivel = "nao"; porque.unshift(L(`Você já tem opções iguais ou melhores: ${meus.slice(0, 2).map((m) => `${m.nome} (${num(m.n)})`).join(", ")}.`, `You already have equal or better options: ${meus.slice(0, 2).map((m) => `${m.nome} (${num(m.n)})`).join(", ")}.`)); }
  if (p.wage != null && alvo?.sal) { const M = window.Moeda, s = (v) => (M ? `${M.fmt(v, "wage")} ${M.sufixo()}` : v); p.wage <= alvo.sal ? porque.push(L(`Ganha menos que ${alvo.nome} (${s(alvo.sal)}).`, `Earns less than ${alvo.nome} (${s(alvo.sal)}).`)) : cuidado.push(L(`Ganha mais que ${alvo.nome} (${s(alvo.sal)}).`, `Earns more than ${alvo.nome} (${s(alvo.sal)}).`)); }
  if (nivel !== "nao" && (poucos || ligaFraca || !CONFIAVEL.has(grp) || p.injury_risk === "High" || (vagas.length && !vagas.some((g) => posicoes.includes(g.com.pos))))) nivel = "observar";
  return fim(nivel);
}

// Recomendacao pelo nivel atual, com o potencial pesando so para quem ainda tem tempo de crescer.
function porEstrelas({ p, n, c, grp, vagas, livre, resta, posicoes, porque, cuidado, linhas, fim }) {
  const est = (v) => { const t = window.Nivel.txt(v); return L(`${t} ${Number(window.Nivel.meia(v)) >= 2 ? "estrelas" : "estrela"}`, `${t} ${window.Nivel.meia(v) === 1 ? "star" : "stars"}`); };
  const meus = (c?.meus || []).filter((r) => r.grupo === grp && !r.base && r.nivel != null).map((r) => ({ nome: r.name, idade: r.age, sal: r.wage, n: r.nivel, pot: r.potencial, tit: c.titular.has(String(r.uid)) })).sort((a, b) => b.n - a.n);
  linhas.push({ nome: L("Ele", "Him"), nivel: p.nivel, pot: p.potencial, ele: true }, ...meus.slice(0, 4).map((m) => ({ nome: m.nome, nivel: m.n, pot: m.pot, extra: m.tit ? L("titular", "starter") : "" })));
  if (livre) porque.push(L("Está sem clube: não tem custo de transferência.", "Free agent: no transfer fee."));
  else if (resta != null && resta >= 0 && resta <= 183) porque.push(L(`Contrato acaba em ${resta} dias: tente acertar direto com ele.`, `Contract ends in ${resta} days: try to agree terms with him directly.`));
  const alvo = meus[vagas.length - 1], res = meus[vagas.length], dif = alvo ? p.nivel - alvo.n : 99, jovem = p.age <= 24, cresce = jovem && p.potencial != null && p.potencial >= 1.5 && p.potencial >= p.nivel + 1;
  if (cresce) porque.push(L(`Tem ${p.age} anos e pode chegar a ${est(p.potencial)}.`, `Aged ${p.age}, he could reach ${est(p.potencial)}.`));
  if (CONFIAVEL.has(grp) && n != null && (p.minutes || 0) >= 900) { if (n >= 65) porque.push(L(`Estatísticas fortes: nota ${num(n)} de 100 na sua liga.`, `Strong stats: ${num(n)} out of 100 in your league.`)); else if (n <= 35) cuidado.push(L(`Estatísticas fracas: nota ${num(n)} de 100 na sua liga.`, `Weak stats: ${num(n)} out of 100 in your league.`)); }
  if (alvo?.sal && p.wage != null) { const M = window.Moeda, s = `${M.fmt(alvo.sal, "wage")} ${M.sufixo()}`; if (p.wage <= alvo.sal) porque.push(L(`Ganha menos que ${alvo.nome} (${s}).`, `Earns less than ${alvo.nome} (${s}).`)); else cuidado.push(L(`Ganha mais que ${alvo.nome} (${s}).`, `Earns more than ${alvo.nome} (${s}).`)); }
  if (!vagas.length) { porque.unshift(L("A tática em uso não tem essa função.", "The tactic in use has no such role.")); return fim("nao"); }
  let nivel;
  if (!alvo) { nivel = p.nivel >= 1.5 ? "tentar" : "nao"; porque.unshift(nivel === "tentar" ? L("Falta gente no elenco para essa função.", "Your squad is short in this role.") : L("Falta gente nessa função, mas ele está abaixo do nível da sua liga.", "You are short in this role, but he is below your league's level.")); }
  else if (dif >= 0.5) { nivel = "tentar"; porque.unshift(L(`Seria titular: ${est(p.nivel)}, contra ${est(alvo.n)} de ${alvo.nome}.`, `Would start: ${est(p.nivel)}, against ${est(alvo.n)} for ${alvo.nome}.`)); }
  else if (dif >= -0.3 && alvo.idade >= 31 && p.age <= alvo.idade - 5) { nivel = "tentar"; porque.unshift(L(`Tem quase o mesmo nível de ${alvo.nome} e é ${alvo.idade - p.age} anos mais novo.`, `Almost the same level as ${alvo.nome} and ${alvo.idade - p.age} years younger.`)); }
  else if (cresce && dif >= -1.5 && p.potencial >= alvo.n + 0.7) { nivel = "aposta"; const igual = window.Nivel.meia(p.nivel) === window.Nivel.meia(alvo.n); porque.unshift(igual ? L(`Hoje está no nível de ${alvo.nome} e pode passar dele.`, `Level with ${alvo.nome} for now, and could overtake him.`) : L(`Hoje fica abaixo de ${alvo.nome}, mas pode passar dele.`, `Below ${alvo.nome} for now, but could overtake him.`)); }
  else if (p.nivel >= 1 && (!res || p.nivel >= res.n + 0.5)) { nivel = "reserva"; porque.unshift(res ? L(`Não passa de ${alvo.nome}, mas é melhor que ${res.nome}.`, `Not above ${alvo.nome}, but better than ${res.nome}.`) : L(`Não passa de ${alvo.nome}, mas você não tem reserva nessa função.`, `Not above ${alvo.nome}, but you have no backup in this role.`)); }
  else { nivel = "nao"; porque.unshift(p.nivel < 1 ? L("Está bem abaixo do nível da sua liga.", "Well below your league's level.") : L(`Você já tem opções iguais ou melhores: ${meus.slice(0, 2).map((m) => m.nome).join(", ")}.`, `You already have equal or better options: ${meus.slice(0, 2).map((m) => m.nome).join(", ")}.`)); }
  if (nivel !== "nao" && (p.injury_risk === "High" || !vagas.some((g) => posicoes.includes(g.com.pos)))) nivel = "observar";
  return fim(nivel);
}

export function evolucao(e) {
  const h = historico(e.uid), avisos = [];
  if (!h.length) return { texto: "", avisos };
  const [d0, a] = h[0], [d1, b] = h.at(-1);
  if (h.length < 2) return { texto: L(`Acompanhado desde ${dia(d0)}. Evolução no próximo save.`, `Tracked since ${dia(d0)}. Progress with your next save.`), avisos };
  const ant = h.at(-2)[1], M = window.Moeda, s = (v) => (v == null ? "—" : M ? M.fmt(v, "wage") : v);
  if (ant.clube !== b.clube) avisos.push(L(`Mudou de clube: ${ant.clube} para ${b.clube}.`, `Changed clubs: ${ant.clube} to ${b.clube}.`));
  if (ant.sal !== b.sal) avisos.push(L(`Salário mudou: ${s(ant.sal)} para ${s(b.sal)}.`, `Wage changed: ${s(ant.sal)} to ${s(b.sal)}.`));
  if (ant.fim !== b.fim && b.fim) avisos.push(L(`Contrato novo, até ${dia(b.fim)}.`, `New contract until ${dia(b.fim)}.`));
  if (b.lesao && ant.lesao !== b.lesao) avisos.push(L("Teve lesão nova.", "Had a new injury."));
  // Os numeros zeram a cada temporada: compara so dentro da mesma.
  const mesma = h.filter(([, x]) => x.temp === b.temp), [di, i] = mesma[0], pt = [];
  if (mesma.length > 1 && b.min >= i.min) {
    pt.push(L(`mais ${b.min - i.min} minutos`, `${b.min - i.min} more minutes`));
    if (b.gols - i.gols) pt.push(L(`mais ${b.gols - i.gols} ${b.gols - i.gols === 1 ? "gol" : "gols"}`, `${b.gols - i.gols} more ${b.gols - i.gols === 1 ? "goal" : "goals"}`)); if (b.ast - i.ast) pt.push(L(`mais ${b.ast - i.ast} assist.`, `${b.ast - i.ast} more ${b.ast - i.ast === 1 ? "assist" : "assists"}`));
    if (i.media != null && b.media != null) pt.push(L(`média no FM de ${num(i.media, 2)} para ${num(b.media, 2)}`, `FM rating ${num(i.media, 2)} to ${num(b.media, 2)}`)); if (i.nota != null && b.nota != null) pt.push(L(`nota do painel de ${num(i.nota)} para ${num(b.nota)}`, `panel score ${num(i.nota)} to ${num(b.nota)}`));
  } else pt.push(L("temporada nova, os números recomeçaram", "new season, the numbers restarted"));
  const dn = mesma.length > 1 && i.nota != null && b.nota != null ? b.nota - i.nota : 0;
  return { texto: L(`De ${dia(mesma.length > 1 ? di : d0)} a ${dia(d1)}: `, `From ${dia(mesma.length > 1 ? di : d0)} to ${dia(d1)}: `) + pt.join(", ") + ".", rumo: dn >= 3 ? "sobe" : dn <= -3 ? "cai" : "", avisos };
}

export function relatorioHtml(e) {
  if (!pronto()) return `<p class="subtitle" data-nome>${L("Comparando com o seu elenco…", "Comparing with your squad…")}</p>`;
  const a = avaliar(e), v = evolucao(e), x = escapeHtml, [resumoDele, ...favor] = a.porque;
  const col = (titulo, l, c) => (l.length ? `<section><h4>${titulo}</h4><ul class="ob-lista ${c}">${l.map((t) => `<li>${x(t)}</li>`).join("")}</ul></section>` : "");
  const bar = a.linhas.map((l) => l.nivel != null ? `<div class="ob-l est${l.ele ? " ele" : ""}"><span>${x(l.nome)}${l.extra ? ` <small>${x(l.extra)}</small>` : ""}</span>${window.Nivel.html(l.nivel, l.pot)}<strong>${window.Nivel.txt(l.nivel)} / ${window.Nivel.txt(l.pot)}</strong></div>` : `<div class="ob-l${l.ele ? " ele" : ""}"><span>${x(l.nome)}${l.extra ? ` <small>${x(l.extra)}</small>` : ""}</span><i><b style="inline-size:${Math.max(0, Math.min(100, l.n))}%"></b></i><strong>${num(l.n)}</strong></div>`).join("");
  const cols = (bar ? `<section><h4>${a.linhas[0]?.nivel != null ? L("Nível hoje / potencial", "Level now / potential") : L("Nota contra o seu elenco", "Score against your squad")}</h4><div class="ob-comp">${bar}</div></section>` : "") + col(L("A favor", "In favour"), favor, "ok") + col(L("Atenção", "Watch out"), [...v.avisos, ...a.cuidado], "atencao");
  return `<div data-nome><p class="ob-motivo">${x(resumoDele || "")}</p>${cols ? `<div class="ob">${cols}</div>` : ""}</div>`;
}
export function evolucaoHtml(e) { const v = pronto() ? evolucao(e) : {}; return `<p class="subtitle ${v.rumo || ""}" data-nome>${escapeHtml(v.texto || "")}</p>`; }
export function fatosHtml(e, { valor, salario }) {
  const f = (t, v) => `<div><dt data-nome>${t}</dt><dd>${escapeHtml(v)}</dd></div>`;
  return `<dl class="ob-fatos">${f(L("Nota geral", "Overall score"), e.active_score == null ? "—" : num(e.active_score, 1))}${f(L("Minutos", "Minutes"), e.minutes == null ? "—" : num(e.minutes))}${f(L("Valor", "Value"), valor)}${f(L("Salário", "Wage"), salario)}${f(L("Contrato até", "Contract until"), e.contract_end ? dia(e.contract_end) : "—")}</dl>`;
}
export function seloHtml(e) { if (!pronto()) return ""; const a = avaliar(e); return `<span class="ob-selo ${a.nivel}" data-nome>${escapeHtml(a.rotulo)}</span>`; }
export function resumo() {
  if (!pronto()) return ""; const l = Object.values(state.shortlist).map((e) => ({ e, a: avaliar(e) })), q = (k) => l.filter((x) => x.a.nivel === k), n = (k) => new Intl.ListFormat(en() ? "en" : "pt-BR").format(q(k).map((x) => x.e.name));
  const t = []; if (q("tentar").length) t.push(L(`Comece por ${n("tentar")}.`, `Start with ${n("tentar")}.`)); else if (l.length) t.push(L("Nenhum deles é melhora clara para o time titular.", "None of them is a clear upgrade on your first team.")); if (q("aposta").length) t.push(L(`Para o futuro: ${n("aposta")}.`, `For the future: ${n("aposta")}.`)); if (q("reserva").length) t.push(L(`Para o banco: ${n("reserva")}.`, `For the bench: ${n("reserva")}.`)); if (q("observar").length) t.push(L(`Ainda faltam certezas sobre ${n("observar")}.`, `Not certain yet about ${n("observar")}.`));
  if (l.length) t.push(L("Antes de fazer proposta, peça um relatório do olheiro no FM.", "Before bidding, ask for a scout report in FM.")); return t.join(" ");
}
// Guarda o retrato de cada save mesmo que a janela nao seja aberta.
export function agendar() {
  setTimeout(() => (window.requestIdleCallback || setTimeout)(() => { if (Object.keys(state.shortlist).length) preparar().catch(() => {}); }), 6000);
}
