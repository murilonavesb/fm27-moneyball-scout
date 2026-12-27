// Aba Contratos: quem fica sem contrato, se vale renovar, como convencer e quem entra no lugar.
window.Contratos = (() => {
  const KEY = "moneyball_contratos", el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
  const n2 = (v) => v.toLocaleString(L("pt-BR", "en-GB"), { minimumFractionDigits: 2, maximumFractionDigits: 2 }), M = window.Moeda, sal = (v) => M.fmt(v, "wage") + L(M.cfg.periodo === "mes" ? " por mês" : " por semana", M.cfg.periodo === "mes" ? " a month" : " a week");
  const data = (d) => (d ? L(d.split("-").reverse().join("/"), d) : "—"), lista = (a) => new Intl.ListFormat(L("pt-BR", "en-GB")).format(a);
  // O save nao guarda a resposta do jogador nesta versao do FM: quem responde e o usuario.
  const RESP = { nada: ["Ainda não perguntei", "Not asked yet"], topa: ["Aceita conversar", "Open to talks"], maior: ["Quer clube maior", "Wants a bigger club"], dinheiro: ["Quer mais dinheiro", "Wants more money"], jogar: ["Quer jogar mais", "Wants more playing time"], nao: ["Recusou, quer sair", "Refused, wants to leave"], fecha: ["Nem aceita conversar", "Will not even talk"] };
  const RECUSA = ["maior", "nao", "fecha"];
  function lerR() { try { return JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch { return {}; } }
  // A resposta vale para o contrato em que foi dada: se ele renovar, ela some.
  const resposta = (p) => { const r = lerR()[p.uid]; return r && r.fim === p.fim && RESP[r.v] ? r.v : "nada"; };
  function salvar(p, v) { const t = lerR(); if (v === "nada") delete t[p.uid]; else t[p.uid] = { v, fim: p.fim }; localStorage.setItem(KEY, JSON.stringify(t)); }
  const rend = (p) => ((p.avg_rating ?? 6.7) * (p.minutes || 0) + 6.7 * 270) / ((p.minutes || 0) + 270);
  const med = (l) => { const s = l.filter((x) => x != null).sort((a, b) => a - b); return s.length ? s[Math.floor(s.length / 2)] : null; };
  const ver = () => window.Nivel?.ver();
  let aberto = null;

  function valorDele(p, D, H, ctx) {
    const time = D.elenco.filter((q) => !q.base), mn = med(time.map((q) => q.nivel)), r = rend(p), cl = Recomenda.resumo(D, H, p.uid), pq = []; let n = 0;
    const bota = (v, pt, en) => { n += v; pq.push([v, L(pt, en)]); }, tp = p.last_season ? L(" na temporada passada", " last season") : "";
    if (ctx.titular(p)) bota(1, "É titular na escalação do save.", "He starts in the saved line-up.");
    if ((p.minutes || 0) >= 450) {
      if (r >= 6.95) bota(r >= 7.2 ? 2 : 1, `Joga bem: nota ${n2(p.avg_rating)} em ${p.minutes} minutos${tp}.`, `Plays well: rated ${n2(p.avg_rating)} over ${p.minutes} minutes${tp}.`);
      else if (r < 6.75) bota(-1, `Rende pouco: nota ${n2(p.avg_rating)} em ${p.minutes} minutos${tp}.`, `Low output: rated ${n2(p.avg_rating)} over ${p.minutes} minutes${tp}.`);
      else pq.push([0, L(`Rendimento normal: nota ${n2(p.avg_rating)} em ${p.minutes} minutos${tp}.`, `Average output: rated ${n2(p.avg_rating)} over ${p.minutes} minutes${tp}.`)]);
    } else pq.push([0, L(`Só ${p.minutes || 0} minutos na liga: pouco para julgar o rendimento.`, `Only ${p.minutes || 0} league minutes: too few to judge.`)]);
    if (ver() && p.nivel != null && mn != null) {
      if (p.nivel >= mn + 0.5) bota(1, `Nível acima do time: ${Nivel.txt(p.nivel)} ★, contra ${Nivel.txt(mn)} ★ no meio do elenco.`, `Above the squad level: ${Nivel.txt(p.nivel)} ★ against a squad midpoint of ${Nivel.txt(mn)} ★.`);
      else if (p.nivel <= mn - 0.6 && !(cl?.ordem >= 5)) bota(-1, `Nível abaixo do time: ${Nivel.txt(p.nivel)} ★, contra ${Nivel.txt(mn)} ★ no meio do elenco.`, `Below the squad level: ${Nivel.txt(p.nivel)} ★ against a squad midpoint of ${Nivel.txt(mn)} ★.`);
    }
    if (cl?.ordem >= 5) bota(2, "Ainda pode evoluir bastante.", "He can still develop a lot.");
    else if (p.idade >= 36) bota(-2, `Tem ${p.idade} anos: a queda nesta idade é rápida.`, `He is ${p.idade}: decline is fast at this age.`);
    else if (p.idade >= 33) bota(-1, `Tem ${p.idade} anos e já está em queda.`, `He is ${p.idade} and already declining.`);
    const anos = p.idade <= 23 ? 3 : p.idade <= 29 ? 2 : 1;
    return { n, pq, anos, d: n >= 2 ? "renovar" : n >= 0 ? "barato" : "sair" };
  }

  // Quem do elenco cobre a posicao dele e continua com contrato depois.
  function cobertura(p, D, ctx) {
    const pos = p.natural[0], g = ctx.GR[pos];
    const l = [...D.elenco, ...(D.chegando || [])].filter((q) => q.uid !== p.uid && (q.natural.includes(pos) || q.natural.some((x) => ctx.GR[x] === g) || q.tambem?.includes(pos))).map((q) => {
      const jogou = (q.minutes || 0) >= 450 && (p.minutes || 0) >= 450, nv = ver() && q.nivel != null && p.nivel != null;
      const dn = nv ? q.nivel - p.nivel : 0, dr = jogou ? rend(q) - rend(p) : 0, bom = (nv || jogou) && dn >= -0.3 && dr >= -0.15;
      return { q, bom, fica: q.fim && q.fim > (p.fim || D.data), dn: dn + dr * 2 };
    }).sort((a, b) => (b.bom && b.fica) - (a.bom && a.fica) || b.bom - a.bom || b.dn - a.dn);
    const ok = l.filter((x) => x.bom && x.fica), quase = l.filter((x) => x.bom && !x.fica);
    return { l, ok, quase, s: ok.length ? "sim" : quase.length ? "renovar" : "nao" };
  }

  function teto(p, v, D) {
    const pares = ver() && p.nivel != null ? D.elenco.filter((q) => q.uid !== p.uid && !q.base && q.salario && q.nivel != null && Math.abs(q.nivel - p.nivel) <= 0.4) : [];
    if (v.d !== "renovar" || p.idade >= 33) return p.salario;
    return Math.round(Math.max(p.salario * 1.15, pares.length >= 3 ? Math.min(med(pares.map((q) => q.salario)), p.salario * 2) : 0));
  }

  function plano(p, v, c, r, D) {
    if (v.d === "sair") return ["low", RECUSA.includes(r) ? L("Deixe sair", "Let him go") : L("Não renove", "Do not renew")];
    if (r === "fecha") return ["aviso", L("Busque outro já", "Find another now")];
    if (RECUSA.includes(r)) return v.d === "barato" ? ["", L("Não insista", "Do not push")] : c.s === "sim" ? ["", L("Venda agora", "Sell now")] : ["aviso", L("Tente de novo e busque outro", "Try again and look for another")];
    return v.d === "renovar" ? ["high", L(`Renove por ${v.anos} ${v.anos > 1 ? "anos" : "ano"}`, `Renew for ${v.anos} ${v.anos > 1 ? "years" : "year"}`)] : ["", L("Só se for barato", "Only if cheap")];
  }

  function convencer(p, v, r, D, H, t, falta) {
    const l = [], min30 = (H?.jogadores?.[p.uid]?.jogos || []).filter((m) => (new Date(D.data) - new Date(m[0])) / 864e5 <= 30).reduce((s, m) => s + m[4], 0), valor = p.valor > 0 ? M.fmt(p.valor) : null;
    if (r === "fecha") l.push(L("Com a conversa fechada, aumentar o salário não adianta: não há como fazer proposta.", "With talks closed, raising the wage does not help: you cannot make an offer."), L("Procure o substituto agora e acerte para ele chegar quando este contrato acabar.", "Find the replacement now and agree for him to arrive when this contract ends."), L("Só vale perguntar de novo se algo mudar: o time subir, uma boa sequência ou o moral dele melhorar.", "It is only worth asking again if something changes: promotion, a good run or better morale."));
    else if (v.d === "sair") l.push(L("O painel não gastaria salário com ele no ano que vem. Use o dinheiro no substituto.", "The panel would not spend next year's wages on him. Use the money on a replacement."));
    else l.push(L(`Vá até ${sal(t)} por ${v.anos} ${v.anos > 1 ? "anos" : "ano"}. Hoje ele ganha ${sal(p.salario)}.`, `Go up to ${sal(t)} for ${v.anos} ${v.anos > 1 ? "years" : "year"}. He earns ${sal(p.salario)} now.`), ...(falta ? [L("Um aumento maior não cabe na folha hoje.", "A bigger rise does not fit the wage budget today.")] : []));
    if (v.d !== "sair" && r !== "fecha") {
      if (r === "dinheiro") l.push(L("Em vez de subir o fixo, aumente o bônus por jogo, gol ou assistência: você só paga se ele render.", "Rather than raising the basic wage, raise the appearance, goal or assist bonus: you only pay if he delivers."));
      if (r === "jogar") l.push(L(`Ele fez ${min30} minutos nos últimos 30 dias. Só prometa mais tempo se for cumprir: promessa quebrada derruba o moral.`, `He played ${min30} minutes in the last 30 days. Only promise more if you will deliver: a broken promise hurts morale.`));
      if (r === "maior") l.push(L("Dinheiro raramente resolve isso. O que muda é o clube crescer: subir de divisão ou uma boa sequência. Pergunte de novo depois.", "Money rarely fixes this. What helps is the club growing: promotion or a good run. Ask again afterwards."), L("Uma cláusula de rescisão baixa pode ajudar: ele assina sabendo que consegue sair, e você ainda recebe.", "A low release clause can help: he signs knowing he can leave, and you still get a fee."));
      if (r === "nao") l.push(L("Abra a conversa com ele no FM e veja o motivo que aparece. Depois escolha esse motivo aqui, porque a saída muda.", "Open a chat with him in FM and read the reason shown. Then pick that reason here, as the answer changes."), L("Se não houver motivo claro, espere algumas semanas e tente de novo com o moral alto, depois de uma vitória ou de um elogio.", "If there is no clear reason, wait a few weeks and try again when morale is high, after a win or praise."));
      if (p.moral != null && p.moral < 12) l.push(L("O moral dele está baixo: resolva isso antes de propor.", "His morale is low: sort that out before making an offer."));
      if (r === "nada") l.push(L("Pergunte no FM e marque a resposta na tabela: a sugestão muda com ela.", "Ask in FM and mark the answer in the table: the suggestion changes with it."));
    }
    if (RECUSA.includes(r) || v.d === "sair") l.push(valor ? L(`Vendendo agora, o valor dele no save é ${valor}. No fim do contrato, ele sai de graça.`, `If you sell now, his value in the save is ${valor}. At the end of the contract he leaves for free.`) : L("O save não dá um valor de venda para ele.", "The save gives no sale value for him."));
    return l;
  }

  function tela(box, D, H, ctx) {
    if (!box) return; box.replaceChildren(); const F = D.contratos || {}, hoje = new Date(D.data), dias = (d) => Math.round((new Date(d) - hoje) / 864e5);
    // Sem data no save (o contrato venceu e nada novo foi assinado) e o caso mais urgente, nao um a esconder.
    const l = D.elenco.filter((p) => (p.fim ? dias(p.fim) <= 365 : p.salario));
    if (!l.length) { box.append(el("p", "squad-note", L("Ninguém fica sem contrato nos próximos 12 meses.", "Nobody runs out of contract in the next 12 months."))); return; }
    const ord = { renovar: 0, barato: 1, sair: 2 }, X = l.map((p) => { const v = valorDele(p, D, H, ctx), c = cobertura(p, D, ctx), r = resposta(p); return { p, v, c, r, t: teto(p, v, D), pl: plano(p, v, c, r, D) }; })
      .sort((a, b) => Boolean(a.p.fim) - Boolean(b.p.fim) || ord[a.v.d] - ord[b.v.d] || RECUSA.includes(b.r) - RECUSA.includes(a.r) || b.v.n - a.v.n);
    const semData = X.filter((x) => !x.p.fim).map((x) => x.p.nome), fim = X.map((x) => x.p.fim).filter(Boolean).sort()[0], seis = new Date(fim || D.data); seis.setUTCDate(1); seis.setUTCMonth(seis.getUTCMonth() - 5); const livre = seis.toISOString().slice(0, 10), renova = X.filter((x) => x.v.d === "renovar" && !RECUSA.includes(x.r));
    // Aumento de renovacao vale na hora: reparte o que sobra da folha hoje, na ordem da lista.
    let resta = F.livre != null ? Math.max(0, F.livre) : Infinity;
    for (const x of X) { if (x.v.d !== "renovar" || RECUSA.includes(x.r)) continue; const quer = x.t - x.p.salario, da = Math.min(quer, resta); x.falta = da < quer; x.t = x.p.salario + da; resta -= da; }
    for (const x of X) if (RECUSA.includes(x.r) && x.v.d === "renovar") { const da = Math.min(x.t - x.p.salario, Math.max(0, F.livre ?? Infinity)); x.t = x.p.salario + da; }
    const fica = D.elenco.filter((p) => !l.includes(p)).reduce((s, p) => s + (p.salario || 0), 0) + (F.chega || 0), custo = renova.reduce((s, x) => s + x.t, 0);
    const ul = el("ul", "ct-resumo"), cx = (b, t) => { const li = el("li"); li.append(el("b", "", b), el("span", "", t)); ul.append(li); };
    const n = X.length - semData.length;
    if (semData.length) cx(L(`${semData.length} sem data de fim`, `${semData.length} with no end date`), L(`${lista(semData)}: o save não traz até quando vai o contrato. Confira no FM antes dos outros`, `${lista(semData)}: the save holds no contract end. Check them in FM first`));
    if (fim) {
      cx(L(`${n} ${n === 1 ? "jogador" : "jogadores"}`, `${n} ${n === 1 ? "player" : "players"}`), L(`${n === 1 ? "fica" : "ficam"} sem contrato em até 12 meses, o primeiro em ${data(fim)}`, `${n === 1 ? "runs" : "run"} out within 12 months, the first on ${data(fim)}`));
      cx(dias(livre) > 0 ? L(`${dias(livre)} ${dias(livre) === 1 ? "dia" : "dias"}`, `${dias(livre)} ${dias(livre) === 1 ? "day" : "days"}`) : L("Já começou", "Already open"), L(`para outros clubes poderem acertar com eles de graça (${data(livre)}, seis meses antes do fim)`, `until other clubs can agree free deals with them (${data(livre)}, six months before the end)`));
    }
    if (F.livre != null) {
      const vem = (D.chegando || []).length, conta = vem ? L(`, já contando ${vem === 1 ? "1 contratação" : `${vem} contratações`} que vão chegar (${sal(F.chega)})`, `, including ${vem} signed ${vem === 1 ? "player" : "players"} still to arrive (${sal(F.chega)})`) : "";
      if (F.livre < 0) cx(sal(-F.livre), L("acima do teto de salários", "over the wage cap") + conta + L(". Não sobra para aumentos nem reforços sem alguém sair", ". No room for rises or signings unless someone leaves"));
      else cx(sal(F.livre), (F.livre > 0 ? L("livres hoje para aumentos e contratações, sem ninguém sair", "spare today for rises and signings, before anyone leaves") : L("livres hoje: a folha já passou do teto", "spare today: wages are already at the cap")) + conta);
      cx(M.fmt(F.verba || 0), F.verba > 0 ? L("de verba para comprar jogadores", "to spend on transfer fees") : L(`de verba para comprar: só dá para trazer quem chega de graça. O clube tem ${M.fmt(F.caixa)} em caixa, então vale pedir mais orçamento à diretoria`, `for transfer fees: only free arrivals are possible. The club has ${M.fmt(F.caixa)} in the bank, so ask the board for more budget`));
      cx(sal(Math.max(0, F.teto - fica - custo)), L(`livres em janeiro, se só ${renova.length} renovarem (${renova.map((x) => x.p.nome).join(", ")}) e o teto seguir igual`, `spare in January if only ${renova.length} renew (${renova.map((x) => x.p.nome).join(", ")}) and the cap stays the same`));
    }
    box.append(ul, el("p", "squad-note", L("Clique em um jogador para ver o motivo, como convencer e quem entra no lugar. O save não guarda o que ele respondeu na negociação, então marque você na coluna Resposta dele.", "Click a player to see why, how to convince him and who could replace him. The save does not hold his answer in talks, so mark it yourself in the His answer column.")));
    const w = el("div", "table-scroll"), t = el("table", "squad-table tr-tab"), h = t.createTHead().insertRow(), b = t.createTBody(); t.setAttribute("aria-label", L("Contratos", "Contracts")); w.append(t);
    for (const c of [L("Jogador", "Player"), L("Salário", "Wage"), L("Fim", "Ends"), L("Nota no FM", "FM rating"), L("Resposta dele", "His answer"), L("Sugestão", "Suggestion"), L("Se ele sair", "If he leaves"), L("Melhores substitutos", "Best replacements")]) { const th = el("th", "", c); th.scope = "col"; h.append(th); }
    const redesenha = (uid) => { tela(box, D, H, ctx); if (uid) box.querySelector(`[data-uid="${uid}"]`)?.focus({ preventScroll: true }); };
    for (const x of X) {
      const { p, v, c } = x, r = b.insertRow(), ab = aberto === p.uid, c1 = r.insertCell(), bt = el("button", "nome-bt", p.nome); r.className = "clicavel"; bt.type = "button"; bt.dataset.uid = p.uid; bt.setAttribute("aria-expanded", ab);
      const abre = () => { aberto = ab ? null : p.uid; redesenha(p.uid); }; bt.onclick = (e) => { e.stopPropagation(); abre(); }; r.onclick = (e) => { if (!e.target.closest("select")) abre(); };
      c1.append(bt, el("small", "", `${L(`${p.idade} anos`, `age ${p.idade}`)}, ${ctx.NO[p.natural[0]].toLowerCase()}`)); r.insertCell().textContent = M.fmt(p.salario, "wage"); r.insertCell().append(p.fim ? data(p.fim) : el("strong", "aviso", L("Sem data", "No date")));
      const c4 = r.insertCell(); c4.textContent = p.avg_rating != null && p.minutes ? n2(p.avg_rating) : "—"; c4.append(el("small", "", `${p.minutes || 0} min` + (p.last_season ? L(", temp. passada", ", last season") : "")));
      const s = el("select", "ct-resp"); s.setAttribute("aria-label", L("Resposta de ", "Answer from ") + p.nome);
      s.append(...Object.entries(RESP).map(([k, n]) => new Option(L(...n), k)).sort((a, z) => a.text.localeCompare(z.text, L("pt-BR", "en")))); s.value = x.r; s.onchange = () => { salvar(p, s.value); aberto = p.uid; redesenha(p.uid); }; r.insertCell().append(s);
      r.insertCell().append(el("strong", x.pl[0], x.pl[1]));
      r.insertCell().textContent = c.s === "sim" ? L(`${c.ok[0].q.nome} cobre`, `${c.ok[0].q.nome} covers`) : c.s === "renovar" ? L(`${c.quase[0].q.nome} cobre, se renovar`, `${c.quase[0].q.nome} covers, if he renews`) : L("Ninguém do mesmo nível", "Nobody at his level");
      r.insertCell().append(window.Substitutos.nomes(D, p));
      if (!ab) continue;
      const dr = b.insertRow(), dc = dr.insertCell(), g = el("div", "ct-det"); dr.className = "evol-linha"; dc.colSpan = 8; dc.append(g);
      const bl = (tt, itens) => { const d = el("div"), u = el("ul"); for (const i of itens) u.append(typeof i === "string" ? el("li", "", i) : i); d.append(el("h4", "", tt), u); g.append(d); };
      bl(L("Vale a pena?", "Is he worth it?"), v.pq.map(([, z]) => z)); bl(v.d === "sair" || x.r === "fecha" ? L("O que fazer", "What to do") : L("Como tentar renovar", "How to try to renew"), convencer(p, v, x.r, D, H, x.t, x.falta));
      const lin = (q) => `${q.nome} (${[q.chega ? L("chega em ", "arrives ") + data(q.chega) : "", L(`${q.idade} anos`, `age ${q.idade}`), ver() && q.nivel != null ? Nivel.txt(q.nivel) + " ★" : "", q.minutes >= 90 ? L("nota ", "rated ") + n2(q.avg_rating) : ""].filter(Boolean).join(", ")})`;
      bl(L("Quem você já tem", "Who you already have"), c.l.length ? c.l.slice(0, 3).map((y) => lin(y.q) + ": " + (y.bom ? y.fica ? L("atende e tem contrato.", "good enough and under contract.") : L("atende, mas também precisa renovar.", "good enough, but must renew too.") : L("ainda não chega no nível dele.", "not at his level yet."))) : [L("Ninguém mais no elenco joga na posição.", "Nobody else in the squad plays there.")]);
      const sb = window.Substitutos.bloco(D, p); if (sb) dc.append(sb);
    }
    box.append(w, el("p", "squad-note", L(`As dicas de conversa são regras gerais do FM, não medidas no seu save.${F.mes ? ` Teto e folha são do último mês fechado, ${data(F.mes).slice(3)}: se o FM mostrar outro valor, vale o do FM.` : ""}`, `The talk tips are general FM rules, not measured in your save.${F.mes ? ` Cap and payroll are from the last closed month, ${F.mes.slice(0, 7)}: if FM shows another figure, trust FM.` : ""}`)));
  }
  return { tela };
})();
