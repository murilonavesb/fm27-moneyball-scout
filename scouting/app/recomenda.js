// Por que a nota de cada jogo foi aquela e o que fazer para o jogador crescer.
window.Recomenda = (() => {
  const E = window.Encaixe, V = window.Evolucao, { el, num, up } = V;
  const lista = (a) => new Intl.ListFormat(L("pt-BR", "en-GB")).format(a);
  const setor = (pos) => (pos === "GOALKEEPER" ? "GK" : /^(DEFENDER|WING)/.test(pos || "") ? "D" : "O");
  // Regras medidas no save e refeitas a cada leitura (regras.json). Os numeros abaixo so valem se faltarem.
  let RG = {};
  function usarRegras(r) { RG = r || {}; for (const k of Object.keys(PESO)) if (RG.pesos?.[k]) Object.assign(PESO[k], RG.pesos[k]); }
  const PADRAO = { linha: { 15: 0.6, 16: 0.67, 17: 0.91, 18: 0.8, 19: 0.52, 20: 0.39, 21: 0.25, 22: 0.24, 23: 0.23, 24: 0.14, 25: 0.13, 26: 0.07, 27: 0.03, 28: 0.01, 29: 0.01, 30: -0.05, 31: -0.26, 32: -0.59, 33: -0.71, 34: -0.79 }, gol: { 15: 0.3, 16: 0.3, 17: 0.45, 18: 0.43, 19: 0.35, 20: 0.28, 21: 0.15, 22: 0.21, 23: 0.31, 24: 0.25, 25: 0.21, 26: 0.13, 27: 0.11, 28: 0.09, 29: 0.03, 30: 0, 31: -0.05, 32: -0.1, 33: -0.3, 34: -0.5 } };
  const taxa = (k) => RG.cresce?.[k]?.[1] ?? null;
  // Quanto cresce por mes de jogo quem tem essa idade, suavizado com as idades vizinhas.
  function porMes(idade, gk) { const g = gk ? "gol" : "linha", v = (i) => { const x = Math.max(15, i); return taxa(`${g}:${x}`) ?? PADRAO[g][Math.min(34, x)]; }; return (v(idade - 1) + 2 * v(idade) + v(idade + 1)) / 4; }
  // Minutos por mes que ja trazem quase todo o ganho naquela faixa de idade.
  function metaMin(idade) {
    const f = idade <= 20 ? "min19" : idade <= 23 ? "min21" : "min24", b = RG.faixas || [0, 90, 180, 300, 450], v = [1, 2, 3, 4, 5].map((i) => taxa(`${f}:${i}`)), max = Math.max(...v.filter((x) => x != null));
    if (!(max > 0)) return 270; const i = v.findIndex((x) => x != null && x >= max * 0.8); return Math.max(180, Math.min(450, b[i] ?? 0));
  }
  const PESO = { O: { gol: 0.79, ast: 0.74, certo: 0.005, errado: -0.008, sofrido: 0 }, D: { gol: 0.76, ast: 0.8, certo: 0.002, errado: -0.008, sofrido: -0.08 }, GK: { gol: 0, ast: 0, certo: 0, errado: 0, sofrido: -0.28 } };
  // [chave, bom quando sobe?, texto, minimo de diferenca por jogo]
  const NUM = [["possession_lost", -1, (a, n) => L(`perdeu a bola ${a} vezes (o normal dele seria ${n})`, `lost the ball ${a} times (his usual would be ${n})`), 3],
    ["mistakes_leading_to_goal", -1, (a) => L(a === 1 ? "errou em um lance de gol sofrido" : `errou em ${a} lances de gol sofrido`, a === 1 ? "made a mistake that led to a goal" : `made ${a} mistakes that led to goals`), 0.5],
    ["fouls_made", -1, (a, n) => L(`fez ${a} faltas (normal: ${n})`, `made ${a} fouls (usual: ${n})`), 1.5],
    ["offsides", -1, (a, n) => L(`ficou impedido ${a} vezes (normal: ${n})`, `was offside ${a} times (usual: ${n})`), 1.5],
    ["possession_won", 1, (a, n) => L(`recuperou a bola ${a} ${a === 1 ? "vez" : "vezes"} (normal: ${n})`, `won the ball back ${a} ${a === 1 ? "time" : "times"} (usual: ${n})`), 2],
    ["key_passes", 1, (a, n) => L(`deu ${a} ${a === 1 ? "passe decisivo" : "passes decisivos"} (normal: ${n})`, `made ${a} key ${a === 1 ? "pass" : "passes"} (usual: ${n})`), 1]];
  const PARES = [["shots", "shots_on_target", L("acertou no gol", "hit the target with"), L("chutes", "shots"), 3], ["tackles_attempted", "tackles_completed", L("ganhou", "won"), L("desarmes", "tackles"), 3], ["aerial_challenges_attempted", "headers_won", L("ganhou", "won"), L("bolas aéreas", "aerial duels"), 4], ["crosses_attempted", "crosses_completed", L("acertou", "completed"), L("cruzamentos", "crosses"), 4]];

  function perfil(H, j) {
    const c = H.campos || [], t = {}; for (const v of Object.values(j.totais || {})) c.forEach((k, i) => { t[k] = (t[k] || 0) + v[i]; });
    const pj = j.jogos.filter((m) => m[1] != null && m[6]?.passes?.[1]), mp = pj.reduce((s, m) => s + m[6].passes[1], 0);
    const mn = pj.reduce((s, m) => s + m[4], 0), com = j.jogos.filter((m) => m[1] != null);
    return { t, passe: mp ? pj.reduce((s, m) => s + m[6].passes[0], 0) / mp : null, passesMin: mn ? mp / mn : 0, media: com.length ? com.reduce((s, m) => s + m[1], 0) / com.length : null };
  }
  // Devolve [{ruim, txt, id, f}] do que mais pesou para o menos.
  function porque(H, j, m, P = perfil(H, j)) {
    const x = m[6], l = []; if (!x || m[1] == null) return l;
    const s = setor(x.pos), w = PESO[s], q = m[4] / 90, por = (id, f, txt) => l.push({ id, f, txt, ruim: f < 0 });
    if (m[2]) por("gol", w.gol * m[2] || 0.5, L(m[2] === 1 ? "fez 1 gol" : `fez ${m[2]} gols`, m[2] === 1 ? "scored once" : `scored ${m[2]}`));
    if (m[3]) por("ast", w.ast * m[3] || 0.5, L(m[3] === 1 ? "deu 1 assistência" : `deu ${m[3]} assistências`, m[3] === 1 ? "made 1 assist" : `made ${m[3]} assists`));
    // Volante e meio-campo sem gol e o normal: explica a nota, mas nao vira problema a corrigir.
    if (s === "O" && !m[2] && !m[3]) { const meio = /^(DEFENSIVE_MIDFIELDER|MIDFIELDER_CENTRE)$/.test(x.pos); por(meio ? "meio" : "gol", meio ? -0.12 : -0.6, meio ? L("não fez gol nem deu assistência, comum na posição", "no goal or assist, common in his position") : L("não fez gol nem deu assistência, o que mais pesa na nota", "no goal or assist, which weighs most in the rating")); }
    if (x.placar && s !== "O") { const g = x.placar[1]; if (g >= (s === "GK" ? 1 : 2)) por("sofrido", w.sofrido * g, L(`o time levou ${g} ${g === 1 ? "gol" : "gols"}`, `the team conceded ${g}`)); else if (!g) por("sofrido", 0.3, L("o time não levou gol", "clean sheet")); }
    const [c, t] = x.passes || [];
    if (t >= 10 && P.passe != null) { const d = c / t - P.passe; if (Math.abs(d) >= 0.08) por("passe", d < 0 ? Math.min(-0.15, w.errado * (t - c)) : 0.15, L(`acertou ${Math.round(c / t * 100)}% dos passes (normal dele: ${Math.round(P.passe * 100)}%)`, `completed ${Math.round(c / t * 100)}% of passes (his usual: ${Math.round(P.passe * 100)}%)`)); }
    if (s !== "GK" && m[4] >= 45 && P.passesMin && t < P.passesMin * m[4] * 0.6) por("sumido", -0.3, L(`participou pouco: ${t} passes, quando o normal seriam ${Math.round(P.passesMin * m[4])}`, `barely involved: ${t} passes, when ${Math.round(P.passesMin * m[4])} would be usual`));
    if (x.entrou != null && m[4] < 45) por("banco", -0.1, L(`entrou aos ${x.entrou} minutos`, `came on in minute ${x.entrou}`));
    const st = x.stats;
    if (st) {
      if (st.red_cards) por("cartao", -1, L("foi expulso", "was sent off"));
      for (const [tt, ok, verbo, nome, min] of PARES) if (st[tt] >= min) { const a = st[ok] / st[tt], n = P.t[tt] ? P.t[ok] / P.t[tt] : null; if (n != null && Math.abs(a - n) >= 0.15) por(tt, a < n ? -0.35 : 0.2, L(`${verbo} ${st[ok]} de ${st[tt]} ${nome} (normal dele: ${Math.round(n * 100)}%)`, `${verbo} ${st[ok]} of ${st[tt]} ${nome} (his usual: ${Math.round(n * 100)}%)`)); }
      for (const [k, bom, txt, min] of NUM) { const n = P.t.minutes ? P.t[k] / P.t.minutes * m[4] : 0, d = st[k] - n; if (Math.abs(d) >= min && (k !== "mistakes_leading_to_goal" || st[k])) por(k, d * bom > 0 ? 0.2 : k === "mistakes_leading_to_goal" ? -0.8 : -0.3, txt(st[k], num(n, n < 3 ? 1 : 0))); }
    }
    return l.sort((a, b) => a.f - b.f);
  }
  // Linhas para a dica do grafico: o lado que explica a nota vem primeiro.
  function explica(H, j, m) {
    const P = perfil(H, j), l = porque(H, j, m, P); if (!m[6] || m[1] == null) return null;
    const baixa = m[1] < P.media, a = l.filter((x) => x.ruim === baixa).sort((x, y) => Math.abs(y.f) - Math.abs(x.f)), b = l.filter((x) => x.ruim !== baixa).sort((x, y) => Math.abs(y.f) - Math.abs(x.f));
    return { baixa, linhas: [...a.slice(0, 4), ...b.slice(0, a.length ? 1 : 2)], detalhe: Boolean(m[6]?.stats) };
  }
  const NOME = { gol: ["passar em branco, sem gol nem assistência", "no goal or assist"], sofrido: ["gols sofridos pelo time", "goals conceded by the team"], passe: ["passes errados acima do normal dele", "more misplaced passes than usual"], sumido: ["participar pouco do jogo", "being barely involved"], shots: ["chutes para fora", "shots off target"], tackles_attempted: ["desarmes perdidos", "lost tackles"], aerial_challenges_attempted: ["bolas aéreas perdidas", "lost aerial duels"], crosses_attempted: ["cruzamentos errados", "misplaced crosses"], possession_lost: ["bolas perdidas", "losing the ball"], fouls_made: ["faltas demais", "too many fouls"], offsides: ["impedimentos", "offsides"], possession_won: ["recuperar poucas bolas", "winning few balls back"], key_passes: ["criar pouco", "creating little"], mistakes_leading_to_goal: ["erros em gols sofridos", "mistakes leading to goals"] };
  function recorrente(H, j) {
    const P = perfil(H, j), com = j.jogos.filter((m) => m[1] != null).slice(-10), ruins = com.filter((m) => m[1] < Math.min(6.7, P.media - 0.1)), n = {};
    if (ruins.length < 3) return null;
    for (const m of ruins) for (const id of new Set(porque(H, j, m, P).filter((x) => x.ruim && NOME[x.id]).map((x) => x.id))) n[id] = (n[id] || 0) + 1;
    return { ruins: ruins.length, de: com.length, causas: Object.entries(n).filter(([, v]) => v >= Math.max(2, ruins.length / 2)).sort((a, b) => b[1] - a[1]).slice(0, 2) };
  }

  let mem = null;
  const treino = (D, uid) => D.treino?.jogadores?.[uid] || {};
  // Mudanca de um grupo de atributos nos ultimos 90 dias, na escala de 1 a 20.
  function rumo(H, uid, attrs, desde) {
    const j = H.jogadores[uid], fim = H.datas.at(-1), de = desde || new Date(new Date(fim) - 90 * 864e5).toISOString().slice(0, 10); let d = 0, ini = null;
    for (const k of attrs) { const v = j.attrs[k]; if (!v) continue; const i = v.findIndex((x, n) => x != null && H.datas[n] >= de), f = v.findLastIndex((x) => x != null); if (i < 0 || f <= i) continue; ini = !ini || H.datas[i] < ini ? H.datas[i] : ini; d += (v[f] - v[i]) / 5; }
    return ini ? { d: Math.round(d * 10) / 10, de: ini } : null;
  }
  const SIT = { falta: ["low", "Falta fazer", "To do"], feito: ["", "Já aplicado", "Already in place"], bom: ["high", "Já aplicado, dando resultado", "In place and working"], sem: ["aviso", "Já aplicado, sem efeito ainda", "In place, no effect yet"], ver: ["aviso", "Confira no FM", "Check in FM"], info: null };
  function fase(D, H, p) {
    const gk = p.natural.includes("GK"), ver = window.Nivel?.ver() && p.nivel != null && p.potencial != null, t = porMes(p.idade, gk);
    if (t < -0.1) return "cai";
    // Potencial de ate 1 estrela: a idade ajuda, mas ele nao chega ao nivel da liga.
    if (ver && p.idade < 29 && window.Nivel.meia(p.potencial) <= 1) return "baixo";
    if (ver && p.idade < 29 && p.potencial - p.nivel < 0.4) return "teto";
    // Quem ja vem crescendo de verdade vale mais que a media da idade.
    const q = p.idade <= 26 && rumo(H, p.uid, Object.keys(H.jogadores[p.uid].attrs)); if (q && q.d >= 1.5 && t < 0.35) return "bom";
    return t >= 0.35 ? "muito" : t >= 0.2 ? "bom" : t >= 0.08 ? "pouco" : "quase";
  }
  // Para a coluna da tabela: [ordem, classe, texto].
  const CURTO = { muito: [6, "high", "Muito", "A lot"], bom: [5, "high", "Sim", "Yes"], pouco: [4, "", "Pouco", "A little"], quase: [3, "", "Quase nada", "Barely"], teto: [2, "", "Perto do teto", "Near ceiling"], baixo: [1.5, "", "Teto baixo", "Low ceiling"], cai: [1, "low", "Em queda", "Declining"] };
  function resumo(D, H, uid) { const x = D && recomendar(D, H, uid); if (!x) return null; const c = CURTO[x.fase]; return { ordem: c[0], cls: c[1], txt: L(c[2], c[3]), fazer: x.l.filter((y) => y.s === "falta").length, dica: x.v[1] + ". " + x.v[2] }; }
  function preparo(D) {
    if (mem?.D === D) return mem; E.usar(D.regua || {});
    const J = new Map(D.elenco.map((p) => [p.uid, p])), pts = D.taticas.map((t) => t.vagas.reduce((s, g) => { const p = J.get(D.escalacao.find((e) => e.n === g.n)?.uid); return s + (p ? (p.natural.includes(g.com.pos) ? 2 : p.tambem.includes(g.com.pos) ? 1 : 0) : 0); }, 0)), t = D.taticas[pts.indexOf(Math.max(...pts))];
    const salvo = new Map(D.escalacao.map((e) => [e.uid, e.n]));
    const vaga = (p) => { if (!t || !p.attrs) return null; const tr = t.vagas[treino(D, p.uid).vaga]; if (tr) return tr; const s = t.vagas.find((g) => g.n === salvo.get(p.uid)); if (s && E.nivel(p, s.com.pos) >= 2) return s; return t.vagas.filter((g) => p.natural.includes("GK") === (g.com.pos === "GK")).map((g) => [E.avaliar(p, g, t.mentalidade).total, g]).sort((a, b) => b[0] - a[0])[0]?.[1]; };
    return (mem = { D, J, t, titular: new Set(salvo.keys()), vaga });
  }
  const recentes = (j, hoje, d) => j.jogos.filter((m) => { const n = (new Date(hoje) - new Date(m[0])) / 864e5; return n >= 0 && n <= d; });

  // Grupos de mentoria de 3 (o maximo que o FM aceita): dois bons exemplos para cada jovem, sem repetir ninguem.
  // Quem ja joga vem primeiro; depois, o mais novo. Quem ja aparece em um grupo no save fica de fora.
  function gruposMentoria(D, H) {
    const ver = window.Nivel?.ver(), em = new Set(D.elenco.filter((q) => treino(D, q.uid).mentoria?.length).map((q) => q.uid));
    const nota = (q) => q.attrs.determination + (ver ? q.prof || 0 : 0), joga = (q) => recentes(H.jogadores[q.uid], D.data, 30).reduce((t, m) => t + m[4], 0) >= 90;
    const bons = D.elenco.filter((q) => !q.base && !em.has(q.uid) && q.idade >= 26 && q.attrs?.determination >= 11 && (!ver || (q.prof ?? 0) >= 10)).sort((x, y) => nota(y) - nota(x) || y.idade - x.idade);
    const novos = D.elenco.filter((q) => !em.has(q.uid) && H.jogadores[q.uid] && q.attrs?.determination < 10 && ["muito", "bom"].includes(fase(D, H, q))).sort((x, y) => joga(y) - joga(x) || x.idade - y.idade || x.attrs.determination - y.attrs.determination);
    return novos.map((jovem, i) => ({ jovem, com: bons.slice(2 * i, 2 * i + 2) })).map((g) => (g.com.length === 2 ? g : { ...g, com: [] }));
  }

  // Quem subir da base e quem descer do principal, na tatica que o time usa.
  // Sobe: ja joga como o ultimo reserva da vaga, ou a vaga esta sem reserva e ele e a melhor opcao da base.
  // Desce: ate 20 anos, ainda cresce, quase nao joga, tem gente suficiente a frente e nao deixa buraco.
  const IDADE_BASE = 20;
  function movimentos(D, H) {
    const A = preparo(D); if (A.mov && A.movH === H) return A.mov;
    const joga = (p, pos) => E.nivel(p, pos) >= 2, out = { sobe: [], desce: [], base: D.elenco.filter((p) => p.base).length };
    A.movH = H; if (!A.t) return (A.mov = out);
    const vagas = Map.groupBy(A.t.vagas, (g) => g.com.pos), main = D.elenco.filter((p) => !p.base && p.nivel != null);
    // Uma vaga pede titular e reserva; duas pedem tres jogadores e tres pedem cinco.
    const pede = (pos) => { const n = vagas.get(pos).length; return n + Math.ceil(n / 2); }, cobre = (pos, sem) => main.filter((p) => p !== sem && joga(p, pos)).sort((a, b) => b.nivel - a.nivel);
    for (const [pos] of vagas) {
      const c = cobre(pos), falta = c.length < pede(pos), ref = c[Math.min(c.length, pede(pos)) - 1];
      const op = D.elenco.filter((p) => p.base && p.nivel != null && joga(p, pos)).sort((a, b) => b.nivel - a.nivel)[0]; if (!op) continue;
      const pronto = ref && op.nivel >= ref.nivel - 0.3, serve = falta && op.nivel >= (ref ? ref.nivel - 2.5 : 0);
      if (!pronto && !serve) continue;
      const vem = falta && (D.chegando || []).filter((p) => p.natural.includes(pos)).sort((a, b) => a.chega.localeCompare(b.chega))[0];
      const x = { p: op, pos, falta, pronto, ref, vem: vem || null }, ja = out.sobe.find((y) => y.p === op);
      if (!ja) out.sobe.push(x); else if (falta && !ja.falta) Object.assign(ja, x);
    }
    // So da para dizer que alguem joga pouco se o time jogou nos ultimos dois meses.
    const min60 = (p) => (H.jogadores[p.uid] ? recentes(H.jogadores[p.uid], D.data, 60).reduce((s, m) => s + m[4], 0) : 0), time = Math.max(0, ...main.map(min60));
    if (time >= 360) for (const p of D.elenco) {
      if (p.base || p.idade > IDADE_BASE || p.nivel == null || !H.jogadores[p.uid] || A.titular.has(p.uid) || (p.chegou && (new Date(D.data) - new Date(p.chegou)) / 864e5 < 45)) continue;
      const m = min60(p), ps = [...vagas.keys()].filter((pos) => joga(p, pos)); if (m >= time * 0.25 || !["muito", "bom"].includes(fase(D, H, p))) continue;
      if (ps.some((pos) => cobre(pos, p).filter((q) => q.nivel >= p.nivel).length < pede(pos))) continue;
      out.desce.push({ p, m, time, frente: ps.length ? cobre(ps[0], p).slice(0, pede(ps[0])) : [] });
    }
    return (A.mov = out);
  }
  function motivo(x, nomePos) {
    const dm = (d) => L(d.split("-").reverse().join("/"), d), n = x.p.nome;
    if (x.frente) return L(`Jogou ${x.m} minutos em 60 dias, contra ${x.time} de quem mais jogou.`, `Played ${x.m} minutes in 60 days, against ${x.time} for the most used player.`) + " " + (x.frente.length ? L(`Tem ${x.frente.map((q) => q.nome).join(", ")} à frente. `, `${x.frente.map((q) => q.nome).join(", ")} are ahead of him. `) : L("Sua tática não usa a posição dele. ", "Your tactic does not use his position. ")) + L(`Com ${x.p.idade} anos ainda cresce, e na base deve ter mais espaço para jogar.`, `At ${x.p.idade} he can still grow, and should get more games in the youth team.`);
    if (x.falta) {
      const a = L(`Falta reserva para ${nomePos.toLowerCase()}`, `You are short of cover at ${nomePos.toLowerCase()}`) + (x.vem ? L(` até ${dm(x.vem.chega)}, quando chega ${x.vem.nome}`, ` until ${x.vem.nome} arrives on ${dm(x.vem.chega)}`) : "") + ".";
      return a + " " + L(`${n} é a melhor opção da base`, `${n} is the best option in the youth team`) + (x.pronto ? L(" e já tem nível de reserva.", " and is already at backup level.") : L(", mas está abaixo do time principal: use só para cobrir a vaga.", ", but he is below first-team level: use him only as cover."));
    }
    return L(`Já está no nível de ${x.ref.nome}, o último reserva para ${nomePos.toLowerCase()}.`, `He is already at the level of ${x.ref.nome}, your last backup at ${nomePos.toLowerCase()}.`) + (x.p.idade < x.ref.idade ? L(` E é mais novo: ${x.p.idade} anos contra ${x.ref.idade}.`, ` And he is younger: ${x.p.idade} against ${x.ref.idade}.`) : "");
  }

  function recomendar(D, H, uid) {
    const A = preparo(D), p = A.J.get(uid), j = H?.jogadores?.[uid]; if (!p || !j) return null;
    const gk = p.natural.includes("GK"), ver = window.Nivel?.ver() && p.nivel != null, F = fase(D, H, p), tr = treino(D, uid), id = p.idade;
    const min30 = recentes(j, D.data, 30).reduce((s, m) => s + m[4], 0), l = [], bota = (n, s, t, x) => l.push({ n, s, t, x });
    const v = { muito: ["high", L("Pode crescer bastante", "Can grow a lot"), L("Esta é a melhor idade para evoluir. Vale investir nele.", "This is the best age to develop. Worth investing in him.")],
      bom: ["high", L("Pode crescer", "Can grow"), L("Ainda evolui bem, mas o ritmo cai a cada ano. O que você fizer agora conta mais.", "He still develops well, but slower each year. What you do now counts most.")],
      pouco: ["", L("Pode crescer um pouco", "Can grow a little"), L("Nesta idade a evolução é lenta. Espere ganhos pequenos.", "Growth is slow at this age. Expect small gains.")],
      quase: ["", L("Quase não cresce mais", "Hardly grows any more"), L("Nesta idade quase ninguém evolui. Use o que ele já é.", "Hardly anyone develops at this age. Use him for what he already is.")],
      teto: ["", L("Já está perto do teto", "Already near his ceiling"), L("O nível de hoje é quase o máximo dele. Treino muda pouco o total.", "His level is almost his maximum. Training changes little overall.")],
      baixo: ["", L("Teto baixo", "Low ceiling"), L("Pode melhorar com a idade, mas o potencial fica bem abaixo do nível da sua liga.", "He may improve with age, but his potential is well below the level of your league.")],
      cai: ["low", L("Não cresce mais", "No longer grows"), porMes(id, gk) <= -0.45 ? L("Nesta idade a queda é rápida, jogando ou não. Já planeje o substituto.", "At this age the decline is fast, whether he plays or not. Plan his replacement.") : L("Nesta idade os atributos começam a cair. O objetivo é segurar.", "At this age attributes start to drop. The aim is to hold them.")] }[F];
    const cresce = ["muito", "bom", "pouco"].includes(F), cansado = p.condicao != null && p.condicao < 80, jovem = F === "muito" || F === "bom", tudo = rumo(H, uid, Object.keys(j.attrs)), dd = (x) => V.dia(x);
    const efeito = (q) => (q == null ? "feito" : q.d >= 0.2 ? "bom" : "sem"), conta = (q) => (q == null ? "" : L(` Desde ${dd(q.de)}, a soma dos atributos dele mudou ${V.sinal(q.d)}.`, ` Since ${dd(q.de)}, his attributes moved ${V.sinal(q.d)} in total.`));
    if (p.intensidade && !["automatic", "half"].includes(p.intensidade) && cansado) bota(95, "falta", L("Baixe a intensidade do treino", "Lower his training intensity"), L(`Ele está com ${p.condicao}% de condição e a intensidade fixa em ${p.intensidade === "double" ? "Dobrada" : "Normal"}. Mude para Automática em Treino, Treino Individual.`, `He is at ${p.condicao}% condition with intensity fixed on ${p.intensidade === "double" ? "Double" : "Normal"}. Switch to Automatic under Training, Individual.`));
    if (cresce) {
      const meta = metaMin(id), jg = Math.round(meta / 90), mire = L(`Mire uns ${meta} por mês, perto de ${jg} jogos inteiros.`, `Aim for about ${meta} a month, close to ${jg} full matches.`);
      if (min30 < meta * 0.8) bota(jovem ? 90 : 60, "falta", jovem && min30 < 90 ? L("Faça ele jogar, aqui ou emprestado", "Get him playing, here or on loan") : L("Dê mais minutos", "Give him more minutes"), (min30 ? L(`Ele jogou ${min30} minutos nos últimos 30 dias. `, `He played ${min30} minutes in the last 30 days. `) : L("Ele não jogou nos últimos 30 dias. ", "He has not played in the last 30 days. ")) + mire + (jovem && min30 < 90 ? L(" Se não couber no seu time, empreste para um clube em que ele seja titular.", " If he does not fit in your side, loan him to a club where he starts.") : ""));
      else bota(30, efeito(tudo), L("Minutos em campo", "Playing time"), L(`Ele jogou ${min30} minutos nos últimos 30 dias, o bastante para evoluir.`, `He played ${min30} minutes in the last 30 days, enough to develop.`) + conta(tudo));
    }
    const vg = A.vaga(p), f = vg && window.Treino?.foco(p, vg, H);
    if (f && F !== "quase") {
      const q = rumo(H, uid, f.f[2]), um = f.f[2].length === 1, n0 = lista(f.f[2].map((k) => E.nomeA(k))), nomes = um ? n0 : L("a soma de ", "the total of ") + n0;
      bota(cresce ? 80 : 50, "ver", L(`Foco individual: ${f.f[0]}`, `Individual focus: ${f.f[1]}`), (id >= 31 ? L("Serve para segurar a queda. ", "This is to slow the decline. ") : L("É o que mais falta para a vaga que ele treina na sua tática. ", "It is what the slot he trains for in your tactic lacks most. ")) + L("Treina ", "It trains ") + n0 + ". " + lista(f.attrs.map((k) => `${up(E.nomeA(k))}: ${p.attrs[k]}`)) + "."
        + (q ? (q.d >= 0.2 ? L(` Desde ${dd(q.de)}, ${nomes} subiu ${num(q.d)}: se o foco já está ligado, está funcionando.`, ` Since ${dd(q.de)}, ${nomes} rose ${num(q.d)}: if the focus is on, it is working.`) : L(` Desde ${dd(q.de)}, ${nomes} ${q.d <= -0.2 ? `caiu ${num(-q.d)}` : "não mudou"}: ${id >= 31 ? "ligue o foco se ainda não estiver." : "se o foco já está ligado há mais de dois meses, troque."}`, ` Since ${dd(q.de)}, ${nomes} ${q.d <= -0.2 ? `fell ${num(-q.d)}` : "did not change"}: ${id >= 31 ? "turn the focus on if it is off." : "if the focus has been on for over two months, change it."}`)) : "")
        + L(` O save não me mostra o foco escolhido. Confira em Treino, Treino Individual.`, " The save does not show me the chosen focus.") + (cansado ? L(" Comece só quando ele descansar.", " Start once he is rested.") : ""));
    }
    const rec = recorrente(H, j);
    if (rec) bota(rec.ruins >= rec.de / 2 ? 75 : 55, "info", L("O que está puxando a nota para baixo", "What is dragging his rating down"), L(`${rec.ruins} dos últimos ${rec.de} jogos com nota foram fracos. `, `${rec.ruins} of his last ${rec.de} rated matches were weak. `) + (rec.causas.length ? L(`O que mais se repete: ${lista(rec.causas.map(([k, n]) => `${NOME[k][0]} (${n} ${n === 1 ? "jogo" : "jogos"})`))}.`, `Most common: ${lista(rec.causas.map(([k, n]) => `${NOME[k][1]} (${n} ${n === 1 ? "match" : "matches"})`))}.`) + (rec.causas[0][0] === "gol" && vg && ["AML", "AMR", "AMC", "STC"].includes(vg.com.pos) ? L(" Para quem joga na frente, veja se ele recebe chances: confira a função dele em Meu time.", " For a forward, check that he gets chances: look at his role in My team.") : "") : L("Sem um motivo que se repita nos números que o save guarda.", "No repeated cause in the numbers the save keeps.")));
    const det = p.attrs?.determination, nomeDe = (u) => A.J.get(u)?.nome;
    if (tr.mentoria?.length) {
      // Conta so desde que o grupo apareceu; antes de dois meses ainda e cedo para dizer se funciona.
      const desde = j.mentoria_desde, q = desde && rumo(H, uid, ["determination"], desde), dias = desde ? (new Date(D.data) - new Date(desde)) / 864e5 : 0, com = lista(tr.mentoria.map(nomeDe).filter(Boolean));
      bota(cresce ? 62 : 15, q?.d >= 0.2 ? "bom" : q && dias >= 60 ? "sem" : "feito", L("Grupo de mentoria", "Mentoring group"), L(`Ele está com ${com}`, `He is with ${com}`) + (desde ? L(`, visto no save desde ${dd(desde)}`, `, seen in the save since ${dd(desde)}`) : "") + (det != null ? L(`. Determinação hoje: ${det}`, `. Determination now: ${det}`) + (q ? L(`, ${q.d ? V.sinal(q.d) : "sem mudança"} no período`, `, ${q.d ? V.sinal(q.d) : "no change"} over that time`) : "") : "") + "." + (dias < 60 ? L(" O efeito leva meses.", " The effect takes months.") : ""));
    }
    else if (jovem && det != null && det < 10) {
      const G = gruposMentoria(D, H), men = G.find((g) => g.jovem.uid === uid)?.com || [], outros = [...new Set([...G.filter((g) => g.com.length).map((g) => g.jovem.nome), ...D.elenco.filter((x) => treino(D, x.uid).mentoria?.length && ["muito", "bom"].includes(fase(D, H, x))).map((x) => x.nome)])];
      if (men.length) bota(65, "falta", L("Coloque em um grupo de mentoria", "Put him in a mentoring group"), L(`Ele não está em nenhum grupo e a determinação dele é ${det}. Monte um grupo de 3 em Treino, Orientar, com ${lista(men.map((q) => `${q.nome} (${q.attrs.determination})`))}.${p.base ? " No último save lido ele está na base: para entrar no grupo, precisa estar no time principal." : ""}`, `He is in no group and his determination is ${det}. Make a group of 3 under Training, Mentoring, with ${lista(men.map((q) => `${q.nome} (${q.attrs.determination})`))}.${p.base ? " In the last save read he is in the youth squad: to join the group he must be in the first team." : ""}`));
      else if (outros.length) bota(20, "info", L("Mentoria: espere uma vaga", "Mentoring: wait for a slot"), L(`A determinação dele é ${det}, mas os bons exemplos do elenco já ficam com ${lista(outros)}.`, `His determination is ${det}, but the good role models are already with ${lista(outros)}.`));
    }
    const nt = (tr.notas || []).filter((x) => x != null), ult = nt.at(-1);
    if (ult >= 7.5) bota(35, "info", L("Elogie o treino", "Praise his training"), L(`Nota ${num(ult)} na última semana de treino. O elogio ajuda o moral; não aumenta atributo direto.`, `Rated ${num(ult)} in the last training week. Praise helps morale; it does not raise attributes directly.`));
    else if (cresce && nt.length >= 3 && nt.reduce((a, b) => a + b, 0) / nt.length < 6.7) bota(57, "info", L("Está treinando mal", "Training poorly"), L(`Notas das últimas semanas: ${lista(nt.map((x) => num(x)))}. Converse com ele sobre o treino e veja se está cansado.`, `Recent weekly ratings: ${lista(nt.map((x) => num(x)))}. Talk to him about training and check whether he is tired.`));
    if (p.pe_fraco) bota(cresce ? 40 : 52, "feito", L("Pé fraco", "Weaker foot"), L(`Pé esquerdo ${p.pe_esq}, pé direito ${p.pe_dir}, de 20. Costuma levar uma temporada ou mais.`, `Left foot ${p.pe_esq}, right foot ${p.pe_dir}, out of 20. It usually takes a season or more.`));
    if (p.ritmo != null && p.ritmo < 75 && !cansado) bota(45, "falta", L("Recupere o ritmo de jogo", "Rebuild match sharpness"), L(`Está em ${p.ritmo}%. Alguns minutos vindo do banco ou um amistoso resolvem, e a nota sofre menos.`, `It is at ${p.ritmo}%. A few minutes off the bench or a friendly fix it, and ratings suffer less.`));
    if (p.moral != null && p.moral < 10) bota(58, "falta", L("Cuide do moral", "Look after his morale"), L("Está baixo. Elogie depois de uma boa atuação ou de um bom treino.", "It is low. Praise him after a good match or a good training week."));
    if (cresce && ver && p.prof != null && p.prof <= 7) bota(42, "info", L("Espere menos dele", "Expect less from him"), L("Ele é pouco profissional, e isso freia a evolução.", "He is not very professional, which holds back his development."));
    if (F === "cai" && min30 > 360 && id >= 33) bota(48, "falta", L("Rode mais", "Rotate him more"), L(`Foram ${min30} minutos em 30 dias. Jogar não evita a queda nesta idade, e o cansaço aumenta o risco de lesão.`, `${min30} minutes in 30 days. Playing does not prevent the decline at this age, and fatigue raises injury risk.`));
    if (!l.length) bota(1, "info", L("Nada a mudar agora", "Nothing to change now"), L("Ele joga o suficiente e não há problema que se repita. Mantenha.", "He plays enough and there is no recurring problem. Keep going."));
    return { fase: F, v, l: l.sort((a, b) => b.n - a.n).slice(0, 6) };
  }

  function bloco(D, H, uid) {
    const r = D && recomendar(D, H, uid); if (!r) return null;
    const s = el("section", "rec"), h = el("h4", "", L("O que fazer com ele", "What to do with him")), p = el("p"); p.append(el("strong", r.v[0], r.v[1] + ". "), r.v[2]); s.append(h, p);
    if (r.l.length) { const o = el("ol", "rec-l"); for (const x of r.l) { const li = el("li"); const st = SIT[x.s], h = el("strong", "", x.t); li.append(h); if (st) li.append(el("em", "rec-s " + st[0], L(st[1], st[2]))); li.append(el("span", "", x.x)); o.append(li); } s.append(o); }
    const d = el("details"), u = el("ul", "tr-fontes"), it = (t, l, n) => { const li = el("li", "", t + " "); if (l) { const a = el("a", "", n); a.href = l; a.target = "_blank"; a.rel = "noopener"; li.append(a); } u.append(li); };
    d.append(el("summary", "", L("O que faz um jogador crescer", "What makes a player grow")));
    const P = RG.periodo, md = (ks) => { let n = 0, t = 0; for (const k of ks) { const c = RG.cresce?.[k]; if (c) { n += c[0]; t += c[0] * c[1]; } } return n ? t / n : null; }, vz = (a, b) => (a > 0 && b > 0 ? num(a / b) : null), pct = (a, b) => (a != null && b > 0 ? Math.round((a / b - 1) * 100) : null);
    if (P) {
      const id = vz(md([15, 16, 17, 18].map((i) => "linha:" + i)), md([21, 22, 23].map((i) => "linha:" + i))), mi = pct(md([3, 4, 5].map((i) => "min21:" + i)), taxa("min21:0")), dt = vz(taxa("det:muito"), taxa("det:pouco")), pf = vz(taxa("prof:muito"), taxa("prof:pouco")), mo = pct(taxa("moral:muito"), taxa("moral:pouco")), O = PESO.O;
      const cai = Object.keys(RG.cresce).filter((k) => k.startsWith("linha:")).map((k) => +k.slice(6)).sort((a, b) => a - b).find((i) => i > 25 && porMes(i, false) < -0.1);
      it(L(`Conta feita no seu save, de ${V.dia(P.de)} a ${V.dia(P.ate)}: ${P.dias} dias de jogo e ${P.jogadores.toLocaleString("pt-BR")} jogadores. Ela se refaz sozinha quando você atualiza o save${P.dias < 120 ? "; com menos de quatro meses, trate como tendência" : ""}.`, `Worked out from your save, ${V.dia(P.de)} to ${V.dia(P.ate)}: ${P.dias} game days and ${P.jogadores.toLocaleString("en-GB")} players. It updates itself when you refresh the save${P.dias < 120 ? "; under four months, treat it as a trend" : ""}.`));
      if (id) it(L(`Idade é o que mais pesa: quem tem até 18 anos cresce ${id} vezes o que cresce quem tem de 21 a 23.`, `Age matters most: players up to 18 grow ${id} times as much as those aged 21 to 23.`) + (cai ? L(` A queda começa perto dos ${cai}.`, ` The decline starts around ${cai}.`) : ""));
      if (mi != null) it(mi > 5 ? L(`Jogar ajuda: dos 21 aos 23 anos, quem faz 180 minutos ou mais por mês cresce ${mi}% mais do que quem não joga.`, `Playing helps: aged 21 to 23, those with 180 or more minutes a month grow ${mi}% more than those who do not play.`) : L("Neste período, jogar mais não fez diferença clara dos 21 aos 23 anos.", "In this period, playing more made no clear difference from 21 to 23."));
      if (dt || pf) it(L(`Personalidade: entre 19 e 24 anos, os mais determinados crescem ${dt ?? "?"} vezes o que crescem os menos determinados; nos mais profissionais, ${pf ?? "?"} vezes. Mentoria é o caminho para mexer nisso.`, `Personality: aged 19 to 24, the most determined grow ${dt ?? "?"} times as much as the least; for the most professional, ${pf ?? "?"} times. Mentoring is the way to change that.`));
      if (mo != null) it(L(`Elogio mexe no moral, não direto nos atributos. No seu save, quem tem moral alto cresce ${mo > 0 ? mo + "% mais" : "o mesmo"}, mas pode ser porque joga mais. Em um teste do FM24, o moral não fez diferença.`, `Praise affects morale, not attributes directly. In your save, players with high morale grow ${mo > 0 ? mo + "% more" : "no faster"}, but that may be because they play more. In an FM24 test, morale made no difference.`));
      it(L(`Nota do jogo: para quem joga do meio para a frente, um gol vale cerca de ${num(O.gol)} e uma assistência, ${num(O.ast)}${O.n ? `, em ${O.n.toLocaleString("pt-BR")} atuações` : ""}.`, `Match rating: for midfielders and forwards a goal is worth about ${num(O.gol)} and an assist ${num(O.ast)}${O.n ? `, over ${O.n.toLocaleString("en-GB")} appearances` : ""}.`));
    }
    it(L("Foco individual escolhe onde ele cresce, mais do que quanto. Isso vem de um teste da comunidade no FM24 e pode não valer igual no FM27.", "Individual focus decides where he grows more than how much. This comes from FM24 community testing and may differ in FM27."), "https://pastebin.com/2SkjzaNz", "pastebin.com");
    d.append(u); s.append(d); return s;
  }
  return { explica, recomendar, resumo, movimentos, motivo, gruposMentoria, bloco, perfil, usarRegras, metaMin };
})();
