// Aba Treino: compara o calendario, a comissao e o treino individual com a tatica e o elenco.
window.Treino = (() => {
  const E = window.Encaixe, V = window.Evolucao, { el, num, sinal, dia, up } = V;
  // Nomes na ordem em que o FM27 mostra cada grupo de sessoes.
  const S = { 0: ["Estilo de passe", "Passing Style"], 1: ["Saída de bola", "Build Up"], 2: ["Criação de chances", "Chance Creation"], 3: ["Formação com a bola", "In Possession Shape"], 4: ["Altura da marcação", "Line of Engagement"], 5: ["Intensidade da pressão", "Pressing Intensity"], 6: ["Armadilha de pressão", "Pressing Trap"], 7: ["Formação sem a bola", "Out of Possession Shape"],
    100: ["Fugir da pressão", "Press Avoidance"], 101: ["Avançar com a bola", "Ball Progression"], 102: ["Terço final", "Final Third"], 103: ["Bloco defensivo", "Defensive Block"], 104: ["Posição defensiva", "Defensive Positioning"], 105: ["Combate defensivo", "Defensive Engagement"], 106: ["Escanteios", "Corners"], 107: ["Faltas", "Free Kicks"], 108: ["Pênaltis", "Penalties"],
    200: ["Desenvolvimento individual", "Individual Development"], 201: ["Ataque com bola", "Attacking Ball Work"], 202: ["Defesa com bola", "Defensive Ball Work"], 203: ["Posse com bola", "Possession Ball Work"],
    300: ["Descanso", "Rest"], 301: ["Recuperação", "Recovery"], 302: ["Físico leve", "Light Conditioning"], 303: ["Físico", "Conditioning"], 304: ["Físico pesado", "Heavy Conditioning"], 400: ["União do grupo", "Team Bonding"], 401: ["Ação na comunidade", "Community Outreach"], 402: ["Viagem", "Travel"], 500: ["Jogo", "Match"] };
  const nome = (c) => (S[c] ? L(...S[c]) : L("Outra sessão", "Other session"));
  const TIPO = (c) => (c === 500 ? "jogo" : c < 100 ? "tatico" : c < 200 ? "previa" : c < 300 ? "tecnico" : c === 300 || c === 301 ? "descanso" : c < 400 ? "fisico" : "extra");
  const NTIPO = { jogo: ["Jogo", "Match"], tatico: ["Entendimento da tática", "Tactical understanding"], previa: ["Preparação para o jogo", "Match preparation"], tecnico: ["Desenvolvimento", "Playing development"], fisico: ["Físico", "Conditioning"], descanso: ["Descanso e recuperação", "Rest and recovery"], extra: ["Viagem e grupo", "Travel and team"] };
  const carga = (c) => ["tatico", "previa", "tecnico", "fisico"].includes(TIPO(c));
  // Instrucoes da tatica que cada sessao de entendimento treina.
  const LIGA = { 0: ["passe", "ritmo"], 1: ["saida"], 2: ["paciencia", "chute", "recepcao", "ganhou"], 3: ["largura", "ultrapassagem", "infiltracao"], 4: ["bloco", "linha"], 5: ["gatilho"], 6: [], 7: ["cruzadv", "perdeu"] };
  const FOCO = [["Rapidez", "Quickness", ["pace", "acceleration"], 1], ["Agilidade e Equilíbrio", "Agility and Balance", ["agility", "balance"], 1], ["Resistência", "Resistance", ["strength"], 1], ["Cardio", "Endurance", ["stamina", "work_rate"], 1],
    ["Finalização", "Shooting", ["finishing", "long_shots"]], ["Passe", "Passing", ["passing", "vision"]], ["Cruzamentos", "Crossing", ["crossing"]], ["Controlo de Bola", "Ball Control", ["first_touch", "technique"]], ["Desarme", "Tackling", ["tackling"]], ["Marcação", "Marking", ["marking"]], ["Jogo aéreo", "Aerial", ["heading", "jumping_reach"]],
    ["Movimento Atacante", "Attacking Movement", ["off_the_ball"]], ["Posicionamento Defensivo", "Defensive Positioning", ["positioning", "concentration"]], ["Pressão", "Pressing", ["work_rate", "aggression"]]];
  const INT = { half: ["Metade", "Half"], normal: ["Normal", "Normal"], double: ["Dobrada", "Double"], automatic: ["Automática", "Automatic"] };
  const AREA = { FISICO: ["Físico", "Fitness", ["fitness"]], GOLEIROS: ["Goleiros", "Goalkeeping", ["goalkeeping"]], DEF_TATICO: ["Defesa, tático", "Defending, tactical", ["defending", "tactical"]], DEF_TECNICO: ["Defesa, técnico", "Defending, technical", ["defending", "technical"]], POSSE_TATICO: ["Posse, tático", "Possession, tactical", ["possession", "tactical"]], POSSE_TECNICO: ["Posse, técnico", "Possession, technical", ["possession", "technical"]], ATQ_TATICO: ["Ataque, tático", "Attacking, tactical", ["attacking", "tactical"]], ATQ_TECNICO: ["Ataque, técnico", "Attacking, technical", ["attacking", "technical"]], BOLA_PARADA: ["Bola parada", "Set pieces", ["set_pieces"]] };
  const mais = (d, n) => { const x = new Date(d + "T12:00Z"); x.setUTCDate(x.getUTCDate() + n); return x.toISOString().slice(0, 10); };
  const lista = (a) => new Intl.ListFormat(L("pt-BR", "en-GB")).format(a);
  const COND = 80;

  function foco(p, vaga, H) {
    if (p.natural.includes("GK")) return null;
    const w = {}; for (const f of ["com", "sem"]) for (const [k, q] of Object.entries(E.pesosDe(f, vaga[f]))) w[k] = Math.max(w[k] || 0, q);
    const g = E.grupoDe(vaga.sem.pos) || E.grupoDe(vaga.com.pos), m = V.mudancas(H, p.uid), queda = Object.fromEntries((m?.cai || []).map((x) => [x.k, -x.d]));
    const l = FOCO.filter((f) => p.idade < 31 || f[3]).map((f) => { let t = 0; for (const k of f[2]) t += (w[k] || (f[3] ? 0.5 : 0)) * Math.max(0, 0.3 - (E.z(p, k, g) ?? 0.3)) + (queda[k] || 0) * 1.5; return { f, t: t / f[2].length * (f[1] === "Quickness" ? 1.3 : 1) }; }).sort((a, b) => b.t - a.t);
    if (!(l[0].t > 0.25)) return null;
    const f = l[0].f, peso = (q) => f[2].reduce((s, k) => s + (E.pesosDe(q, vaga[q])[k] || 0), 0), fracos = f[2].filter((k) => p.attrs[k] < Math.round(E.ref(k, g) ?? 0));
    if (p.idade < 31 && !fracos.length) return null;
    return { ...l[0], g, queda, fase: peso("sem") > peso("com") ? "sem" : "com", attrs: fracos.length ? fracos : f[2] };
  }

  function analisar(D, H, ctx) {
    const T = D.treino || {}, hoje = D.data, sem = T.semanas || [], prox = sem.filter((s) => mais(s.inicio, 6) >= hoje), atual = prox[0];
    const conta = (l) => { const n = {}; for (const s of l) for (const d of s.dias) for (const c of d) n[c] = (n[c] || 0) + 1; return n; }, tot = conta(sem), depois = conta(prox);
    const lida = ctx.lida, pede = (c) => LIGA[c].filter((id) => lida.v[id]);
    const falta = Object.keys(LIGA).map(Number).filter((c) => pede(c).length && !tot[c]).sort((a, b) => Math.max(...pede(b).map((i) => Math.abs(lida.v[i]))) - Math.max(...pede(a).map((i) => Math.abs(lida.v[i]))));
    const sobra = lida.certo ? Object.keys(LIGA).map(Number).filter((c) => !pede(c).length && (tot[c] || 0) >= 3) : [];
    const jogos = sem.flatMap((s) => s.dias.map((d, i) => [mais(s.inicio, i), d])).filter(([, d]) => d.includes(500));
    const cansados = D.elenco.filter((p) => !p.base && p.condicao != null && p.condicao < COND), fixos = D.elenco.filter((p) => !p.base && p.intensidade && p.intensidade !== "automatic");
    const linhas = D.elenco.filter((p) => !p.base).map((p) => { const vaga = ctx.vagaDe(p), f = vaga && p.attrs ? foco(p, vaga, H) : null, tit = ctx.titular(p);
      return { p, vaga, f, tit, rank: f ? (p.idade <= 23 ? 3 : p.idade <= 27 ? 2 : p.idade <= 30 ? 1 : 0) + (tit ? 1.5 : (p.minutes || 0) > 200 ? 0.8 : 0) + Math.min(2, f.t) : -1 }; });
    const prior = new Set([...linhas].filter((x) => x.f && x.p.idade < 31 && (x.p.condicao ?? 100) >= COND).sort((a, b) => b.rank - a.rank).slice(0, 5).map((x) => x.p.uid));
    return { T, hoje, sem, prox, atual, tot, depois, lida, pede, falta, sobra, jogos, cansados, fixos, linhas, prior, H };
  }

  function acoes(A) {
    const l = [], c = A.T.treinadores || [], cf = A.cansados.filter((p) => p.intensidade && p.intensidade !== "automatic" && p.intensidade !== "half");
    if (cf.length) l.push([L("Volte a intensidade individual para Automática", "Set individual intensity back to Automatic"),
      L(`${A.fixos.length} jogadores estão com intensidade fixa, e ela vale mais que a regra da equipe. Por isso ${lista(cf.map((p) => `${p.nome} (${p.condicao}%)`))} seguem treinando forte mesmo cansados. No automático, a carga cai sozinha quando a condição cai.`, `${A.fixos.length} players have a fixed intensity, which overrides the team rule. That is why ${lista(cf.map((p) => `${p.nome} (${p.condicao}%)`))} keep training hard while tired. On automatic, the load drops by itself when condition drops.`)]);
    if (A.falta.length) { const f = A.falta[0], s = [...A.sobra].sort((a, b) => A.tot[b] - A.tot[a])[0];
      l.push([s != null ? L(`Troque uma sessão de ${nome(s).toLowerCase()} por ${nome(f).toLowerCase()}`, `Swap one ${nome(s)} session for ${nome(f)}`) : L(`Inclua uma sessão de ${nome(f).toLowerCase()} por semana`, `Add one ${nome(f)} session a week`),
        L(`Sua tática depende disso (${A.pede(f).map((i) => ctxNome(i, A.lida.v[i])).join(", ")}), mas nenhuma das ${A.sem.length} semanas que olhei tem essa sessão.`, `Your tactic relies on it (${A.pede(f).map((i) => ctxNome(i, A.lida.v[i])).join(", ")}), but none of the ${A.sem.length} weeks checked has this session.`) + (s != null ? L(` Enquanto isso, ${nome(s).toLowerCase()} aparece ${A.tot[s]} vezes, e a sua tática deixa isso no normal.`, ` Meanwhile ${nome(s)} appears ${A.tot[s]} times, and your tactic leaves it on standard.`) : "")]); }
    const cheios = c.filter((x) => x.areas.length >= 4);
    if (cheios.length) l.push([L("Procure um treinador de campo", "Look for an outfield coach"), up(L(`${lista(cheios.map((x) => x.voce ? "você" : x.nome || "alguém sem nome no save"))} ${cheios.length > 1 ? "cuidam" : "cuida"} de quase tudo que não é físico nem goleiro. Quem acumula áreas treina pior cada uma. Um treinador já alivia; dois é o ideal se a folha deixar.`, `${lista(cheios.map((x) => x.voce ? "you" : x.nome || "someone unnamed in the save"))} ${cheios.length > 1 ? "cover" : "covers"} almost everything beyond fitness and goalkeeping. Coaches spread over many areas train each one worse. One more coach helps; two is ideal if wages allow.`))]);
    const pr = A.linhas.filter((x) => A.prior.has(x.p.uid)).sort((a, b) => b.rank - a.rank);
    if (pr.length) l.push([L("Dê foco individual a poucos jogadores", "Give individual focus to a few players"), L(`Comece por ${lista(pr.map((x) => `${x.p.nome} (${x.f.f[0]})`))}. São os que mais podem crescer e jogar.`, `Start with ${lista(pr.map((x) => `${x.p.nome} (${x.f.f[1]})`))}. They have the most room to grow and play.`)]);
    return l;
  }
  const ctxNome = (id, v) => { const d = E.INSTR.find((x) => x.id === id), o = d?.opcoes.find((x) => x[0] === v); return d ? `${L(...d.nome).toLowerCase()}: ${o ? L(...o[1]).toLowerCase() : v}` : id; };

  function calendario(A) {
    const w = el("div", "tr-sems"), DS = L("Seg Ter Qua Qui Sex Sáb Dom", "Mon Tue Wed Thu Fri Sat Sun").split(" ");
    A.prox.slice(0, 3).forEach((s, n) => { const sec = el("div", "tr-sem"), g = el("div", "tr-dias"), nj = s.dias.filter((d) => d.includes(500)).length, ns = s.dias.flat().filter(carga).length;
      sec.append(el("h4", "", (n === 0 ? L("Esta semana", "This week") : L("Semana de ", "Week of ") + dia(s.inicio))), el("p", "squad-note", [s.nome || L("Montada pelo FM", "Set by FM"), L(`${ns} sessões de treino`, `${ns} training sessions`), L(`${nj} ${nj === 1 ? "jogo" : "jogos"}`, `${nj} ${nj === 1 ? "match" : "matches"}`)].join(" · ")));
      s.dias.forEach((d, i) => { const dt = mais(s.inicio, i), c = el("div", "tr-dia" + (dt === A.hoje ? " hoje" : dt < A.hoje ? " passou" : "")), ol = el("ol"); c.append(el("span", "tr-data", `${DS[i]} ${dia(dt)}`));
        const vis = d.every((x) => x === 300) ? [300] : d; for (const x of vis) { const li = el("li", "tr-s t-" + TIPO(x), x === 300 && vis.length === 1 ? L("Folga", "Day off") : nome(x)); li.title = L(...NTIPO[TIPO(x)]) + (S[x] ? `: ${S[x][1]}` : ""); ol.append(li); } c.append(ol); g.append(c); });
      sec.append(g); w.append(sec); }); return w;
  }
  const h3 = (pt, en) => el("h3", "", L(pt, en)), nota = (t) => el("p", "squad-note", t);
  const tabela = (cab, rot) => { const w = el("div", "table-scroll"), t = el("table", "squad-table tr-tab"), h = t.createTHead().insertRow(); t.setAttribute("aria-label", rot); for (const c of cab) { const th = el("th", "", c); th.scope = "col"; h.append(th); } w.append(t); t.createTBody(); return [w, t.tBodies[0]]; };
  const bloco = (...f) => { const s = el("section", "painel"); s.append(...f); return s; };

  function tela(box, D, H, ctx) {
    box.replaceChildren(); const A = analisar(D, H, ctx);
    if (!A.sem.length) { box.append(bloco(h3("Treino", "Training"), nota(L("O painel não conseguiu ler o calendário de treino deste save. Clique em Atualizar save e tente de novo.", "The panel could not read this save's training calendar. Click Refresh Save and try again.")))); return; }
    const ac = acoes(A), ol = el("ol", "tr-acoes"); for (const [t, x] of ac) { const li = el("li"); li.append(el("strong", "", t), el("p", "", x)); ol.append(li); }
    const cond = A.sem.filter((s) => s.nome).length;
    box.append(bloco(h3("O que eu faria", "What I would do"), el("p", "", (A.sem.every((s) => s.dias.some((d) => d.every((c) => c === 300))) ? L("O calendário está bem montado: toda semana tem folga completa, e o treino do time não é o problema. ", "The calendar is well built: every week has a full day off, and team training is not the problem. ") : L("Há semanas sem nenhum dia de folga completa: abra espaço para uma. ", "Some weeks have no full day off: make room for one. ")) + (cond ? L("Pode manter os treinos que você baixou. O que dá para melhorar, em ordem de importância:", "Keep the schedules you downloaded. What can improve, most important first:") : L("O que dá para melhorar, em ordem de importância:", "What can improve, most important first:"))), ol));

    // calendario
    const dois = A.prox.filter((s) => s.dias.filter((d, i) => d.includes(500) && mais(s.inicio, i) >= A.hoje).length > 1), vesp = A.prox.flatMap((s) => s.dias.map((d, i) => [mais(s.inicio, i), d])).filter(([dt, d]) => dt >= A.hoje && A.jogos.some(([j]) => j === mais(dt, 1)) && d.filter(carga).length >= 2 && !d.some((c) => TIPO(c) === "previa"));
    const cal = bloco(h3("Calendário", "Calendar"), calendario(A)); const ul = el("ul", "dicas");
    if (dois.length) ul.append(el("li", "atencao", L(`Semana de dois jogos: ${lista(dois.map((s) => dia(s.inicio)))}. Rode o time e deixe os cansados em Metade.`, `Two-match week: ${lista(dois.map((s) => dia(s.inicio)))}. Rotate and put tired players on Half.`)));
    if (vesp.length) ul.append(el("li", "", L(`Véspera de jogo sem preparação para o jogo: ${lista(vesp.map(([d]) => dia(d)))}. Vale trocar uma das sessões por Avançar com a bola ou Bloco defensivo, conforme o adversário.`, `No match preparation on the day before a match: ${lista(vesp.map(([d]) => dia(d)))}. Swap one session for Ball Progression or Defensive Block, depending on the opponent.`)));
    if (!A.tot[301] && A.jogos.length) ul.append(el("li", "", L("Depois dos jogos o plano dá folga completa, sem sessão de Recuperação. Folga também recupera, então não é erro.", "After matches the plan gives a full day off, with no Recovery session. Rest recovers too, so this is not a mistake.")));
    if (ul.childElementCount) cal.append(ul); box.append(cal);

    // tatica
    const [w1, b1] = tabela([L("Sessão", "Session"), L("Vezes", "Times"), L("O que a sua tática pede", "What your tactic asks")], L("Sessões de entendimento da tática", "Tactical understanding sessions"));
    for (const c of Object.keys(LIGA).map(Number).sort((a, b) => nome(a).localeCompare(nome(b), L("pt-BR", "en")))) { const r = b1.insertRow(), n = A.tot[c] || 0, q = A.pede(c); r.insertCell().append(el("strong", "", nome(c))); const v = r.insertCell(); v.textContent = n; v.className = !n && q.length ? "low" : ""; r.insertCell().textContent = !A.lida.certo ? L("Não sei ler esta tática", "This tactic cannot be read") : q.length ? up(q.map((i) => ctxNome(i, A.lida.v[i])).join(", ")) : L("Nada fora do normal", "Nothing beyond standard"); }
    box.append(bloco(h3("O treino combina com a tática?", "Does training match the tactic?"), nota(L(`Sessões de entendimento da tática entre ${dia(A.sem[0].inicio)} e ${dia(mais(A.sem.at(-1).inicio, 6))}, já contando as próximas semanas do calendário. Em vermelho, o que a tática usa e o time nunca treina.`, `Tactical understanding sessions from ${dia(A.sem[0].inicio)} to ${dia(mais(A.sem.at(-1).inicio, 6))}, including the coming weeks. Red marks what the tactic uses and the team never trains.`)), w1));

    // individual
    const [w2, b2] = tabela([L("Jogador", "Player"), L("Condição", "Condition"), L("Intensidade", "Intensity"), L("Foco sugerido", "Suggested focus"), L("Por quê", "Why")], L("Treino individual", "Individual training"));
    for (const { p, vaga, f } of [...A.linhas].sort((a, b) => A.prior.has(b.p.uid) - A.prior.has(a.p.uid) || b.rank - a.rank)) {
      const r = b2.insertRow(), c1 = r.insertCell(), a = el("a", "tr-nome", p.nome); a.href = "/elenco.html#" + p.uid; a.title = L("Ver a evolução", "See his progress"); c1.append(a); if (A.prior.has(p.uid)) c1.append(" ", el("span", "selo", L("Prioridade", "Priority"))); c1.append(el("small", "", [L(`${p.idade} anos`, `age ${p.idade}`), vaga ? ctx.nomeVaga(vaga.com).toLowerCase() : ""].filter(Boolean).join(", ")));
      const cs = (p.condicao ?? 100) < COND, c2 = r.insertCell(); c2.textContent = p.condicao != null ? p.condicao + "%" : "—"; if (cs) c2.className = "low";
      const c3 = r.insertCell(), agora = INT[p.intensidade] ? L(...INT[p.intensidade]) : "—"; c3.append(el("span", "", agora)); if (p.intensidade && p.intensidade !== "automatic") c3.append(el("small", "", cs ? L("mude para Automática ou Metade", "change to Automatic or Half") : L("mude para Automática", "change to Automatic")));
      const c4 = r.insertCell(), w = r.insertCell(), pq = []; w.className = "tr-pq";
      if (p.natural.includes("GK")) { c4.textContent = L("Nenhum", "None"); pq.push(L("Goleiro: basta o treino da posição, com os treinadores de goleiros.", "Goalkeeper: role training with the goalkeeping coaches is enough.")); }
      else if (!f) { c4.textContent = L("Nenhum", "None"); pq.push(L("Nada chama atenção para a vaga dele.", "Nothing stands out for his slot.")); }
      else { c4.append(el("strong", "", L(...f.f))); if (f.f[2].length > 1) c4.append(el("small", "", up(lista(f.f[2].map((k) => E.nomeA(k))))));
        const at = f.attrs.map((k) => `${E.nomeA(k)} ${p.attrs[k]}${p.idade < 31 && E.ref(k, f.g) != null ? L(", normal ", ", typical ") + Math.round(E.ref(k, f.g)) : ""}`).join("; "), cai = f.f[2].filter((k) => f.queda[k]);
        pq.push(p.idade >= 31 ? L(`Nesta idade o foco serve para segurar a queda, não para crescer (${at}).`, `At this age the focus slows the decline rather than adding growth (${at}).`) : (f.fase === "sem" ? L(`Sem a bola ele joga de ${ctx.nomeVaga(vaga.sem).toLowerCase()} e precisa de mais: ${at}.`, `Out of possession he plays ${ctx.nomeVaga(vaga.sem).toLowerCase()} and needs more: ${at}.`) : L(`Com a bola ele joga de ${ctx.nomeVaga(vaga.com).toLowerCase()} e precisa de mais: ${at}.`, `In possession he plays ${ctx.nomeVaga(vaga.com).toLowerCase()} and needs more: ${at}.`))); if (cai.length) pq.push(L(`Caiu desde a primeira leitura: ${lista(cai.map(E.nomeA))}.`, `Down since the first reading: ${lista(cai.map(E.nomeA))}.`));
        if (cs) pq.push(L("Só comece quando descansar: foco aumenta a carga.", "Start only once he is rested: a focus adds load.")); }
      if (vaga && p.idade < 31) { const x = [vaga.com, vaga.sem].filter((v, i, l) => E.nivel(p, v.pos) < 2 && l.findIndex((y) => y.pos === v.pos) === i); if (x.length) pq.push(L(`Treine também a posição: ${lista(x.map((v) => ctx.nomeVaga(v).toLowerCase()))}.`, `Also train the position: ${lista(x.map((v) => ctx.nomeVaga(v).toLowerCase()))}.`)); }
      if (p.pe_fraco) pq.push(L("Já treina o pé fraco.", "Already training the weaker foot.")); for (const t of pq) w.append(el("p", "", t)); }
    box.append(bloco(h3("Treino individual", "Individual training"), nota(L("O save mostra a intensidade de cada um, mas não o foco escolhido: confira no FM, em Treino, Treino Individual, no campo Foco no Treino Individual. Dê foco a uns cinco de cada vez, começando pelos marcados como prioridade.", "The save shows each player's intensity but not the chosen focus: check it in FM, under Training, Individual. Focus on about five at a time, starting with those marked as priority.")), w2));

    // evolucao
    const mv = A.linhas.map(({ p }) => ({ p, m: V.mudancas(H, p.uid) })).filter((x) => x.m?.comparado), sob = mv.filter((x) => x.m.soma >= 0.4).sort((a, b) => b.m.soma - a.m.soma), cai = mv.filter((x) => x.m.soma <= -0.4).sort((a, b) => a.m.soma - b.m.soma), g = el("div", "tr-duas");
    for (const [t, l, k] of [[L("Subindo", "Improving"), sob, "sobe"], [L("Caindo", "Declining"), cai, "cai"]]) { const d = el("div"), u = el("ul", "tr-ev"); d.append(el("h4", "", t)); if (!l.length) u.append(el("li", "squad-note", L("Ninguém por enquanto.", "Nobody so far."))); for (const { p, m } of l) { const li = el("li"), a = el("a", "tr-nome", p.nome); a.href = "/elenco.html#" + p.uid; li.append(a, el("b", k, sinal(m.soma)), el("small", "", [L(`${p.idade} anos`, `age ${p.idade}`), m[k].slice(0, 3).map((x) => E.nomeA(x.k)).join(", ")].join(": "))); u.append(li); } d.append(u); g.append(d); }
    box.append(bloco(h3("Quem está evoluindo", "Who is developing"), nota(mv.length ? L(`Soma das mudanças nos atributos, de ${dia(H.datas[0])} a ${dia(H.datas.at(-1))}. ${mv.length - sob.length - cai.length} jogadores quase não mudaram. Clique no nome para ver o detalhe.`, `Sum of attribute changes from ${dia(H.datas[0])} to ${dia(H.datas.at(-1))}. ${mv.length - sob.length - cai.length} players barely changed. Click a name for details.`) : L("A comparação aparece depois da segunda leitura do save.", "The comparison appears after the second reading of the save.")), g));

    // comissao
    const [w3, b3] = tabela([L("Área", "Area"), L("Quem treina", "Coached by")], L("Comissão técnica", "Coaching staff"));
    for (const [k, a] of Object.entries(AREA).sort((x, y) => L(...x[1]).localeCompare(L(...y[1]), L("pt-BR", "en")))) { const q = (A.T.treinadores || []).filter((c) => c.areas.includes(k)), r = b3.insertRow(), c = r.insertCell(); c.append(el("strong", "", L(a[0], a[1]))); const d = r.insertCell(); d.textContent = q.length ? q.map((c) => c.voce ? L("Você", "You") : `${c.nome || L("Sem nome no save", "Unnamed in the save")}${a[2].every((x) => c.attrs[x] != null) ? ` (${num(a[2].reduce((s, x) => s + c.attrs[x], 0) / a[2].length, 0)})` : ""}`).join(", ") : L("Ninguém", "Nobody"); if (!q.length) d.className = "low"; }
    const cm = bloco(h3("Comissão técnica", "Coaching staff"), nota(L("O número é a média, de 1 a 20, dos atributos do treinador para aquela área. O save não mostra os seus.", "The number is the coach's average, from 1 to 20, in the attributes for that area. The save does not show yours.")), w3);
    const les = (A.T.lesoes?.lista || []).filter((x) => (new Date(A.hoje) - new Date(x.data)) / 864e5 <= 90), lt = les.filter((x) => x.treino);
    if (les.length) cm.append(el("h4", "", L("Lesões nos últimos 90 dias", "Injuries in the last 90 days")), el("p", "", L(`${lt.length} de ${les.length} foram em treino: ${lista(lt.map((x) => `${x.nome} (${dia(x.data)})`))}.`, `${lt.length} of ${les.length} came in training: ${lista(lt.map((x) => `${x.nome} (${dia(x.data)})`))}.`) + (A.T.lesoes.mundo ? L(` É comum: no seu save inteiro, ${Math.round(A.T.lesoes.mundo * 100)}% das lesões registradas são em treino. Mesmo assim, tirar carga dos cansados ajuda.`, ` That is common: across your whole save, ${Math.round(A.T.lesoes.mundo * 100)}% of recorded injuries come in training. Easing the load on tired players still helps.`) : "")));
    box.append(cm);

    const d = el("details", "painel"); d.append(el("summary", "", L("De onde vêm estas sugestões", "Where these suggestions come from")));
    const f = el("ul", "tr-fontes"), it = (t, u, n) => { const li = el("li", "", t + " "); if (u) { const a = el("a", "", n); a.href = u; a.target = "_blank"; a.rel = "noopener"; li.append(a); } f.append(li); };
    it(L("Oficial: o treino em equipe cuida da tática e da preparação; o individual desenvolve atributos e posições.", "Official: team training covers tactics and match preparation; individual training develops attributes and positions."), "https://www.footballmanager.com/fm27/features/fm27-training-and-tactical-effectiveness", "footballmanager.com");
    it(L("Guia da comunidade para o FM27: intensidade pela condição, lista de sessões e de focos.", "FM27 community guide: intensity by condition, session and focus lists."), "https://allthings.how/fm27-training-guide/", "allthings.how");
    it(L("Teste da comunidade no FM24, que pode não valer igual no FM27: minutos em campo são o que mais faz crescer, foco individual ajuda, e quem passou dos 28 cresce pouco.", "FM24 community testing, which may not hold in FM27: playing time drives growth most, individual focus helps, and players past 28 grow little."), "https://pastebin.com/2SkjzaNz", "pastebin.com");
    it(L("Escolha do painel: qual foco combina com cada vaga, o limite de 80% para considerar cansado, e a ligação entre sessões e instruções da tática.", "This panel's choice: which focus suits each slot, the 80% line for tired players, and how sessions map to tactic instructions."));
    d.append(f); box.append(d);
  }
  return { tela, foco };
})();
