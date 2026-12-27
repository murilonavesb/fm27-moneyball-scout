// Evolucao de cada jogador: atributos entre leituras do save, notas e gols por jogo.
window.Evolucao = (() => {
  const E = window.Encaixe, loc = () => L("pt-BR", "en-GB");
  const num = (v, c = 1) => v.toLocaleString(loc(), { minimumFractionDigits: c, maximumFractionDigits: c });
  const sinal = (v, c = 1) => (v > 0 ? "+" : v < 0 ? "−" : "") + num(Math.abs(v), c);
  const dia = (d) => L(d.split("-").reverse().slice(0, 2).join("/"), new Date(d + "T12:00").toLocaleDateString("en-GB", { day: "numeric", month: "short" }));
  const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
  const up = (t) => t.replace(/^./, (c) => c.toUpperCase());
  // O save guarda os atributos de 0 a 100; aqui viram a escala de 1 a 20 do FM, com casa decimal.
  function mudancas(H, uid) {
    const j = H?.jogadores?.[uid]; if (!j) return null;
    const attrs = []; let de = null, ate = null;
    for (const [k, v] of Object.entries(j.attrs)) {
      const i = v.findIndex((x) => x != null), f = v.findLastIndex((x) => x != null);
      if (f < 0) continue;
      de = H.datas[i]; ate = H.datas[f];
      attrs.push({ k, a: v[i] / 5, b: v[f] / 5, d: (v[f] - v[i]) / 5 });
    }
    return { j, attrs, de, ate, comparado: de !== ate, soma: attrs.reduce((s, x) => s + x.d, 0),
      sobe: attrs.filter((x) => x.d > 0).sort((a, b) => b.d - a.d), cai: attrs.filter((x) => x.d < 0).sort((a, b) => a.d - b.d) };
  }
  // Uma dica so para a pagina: fica fora da tabela para nao ser cortada pela rolagem.
  let dica = null;
  const some = () => { if (dica) dica.hidden = true; };
  function mostra(alvo, m, x) {
    if (!dica) { dica = el("div", "ev-dica"); dica.setAttribute("aria-hidden", "true"); document.body.append(dica); window.addEventListener("scroll", some, true); }
    dica.replaceChildren(el("b", "", (m[5] ? L("Contra ", "v ") + m[5] : L("Jogo", "Match")) + ", " + dia(m[0])),
      el("span", "", m[1] == null ? L("Sem nota", "No rating") : L("Nota ", "Rating ") + num(m[1])), el("span", "", L(`${m[4]} minutos`, `${m[4]} minutes`)),
      ...(m[2] ? [el("span", "", m[2] === 1 ? L("1 gol", "1 goal") : L(`${m[2]} gols`, `${m[2]} goals`))] : []),
      ...(m[3] ? [el("span", "", m[3] === 1 ? L("1 assistência", "1 assist") : L(`${m[3]} assistências`, `${m[3]} assists`))] : []));
    if (m[6]?.placar) dica.children[0].after(el("span", "", L("Placar: ", "Score: ") + m[6].placar.join(" x ")));
    if (x.mm != null) dica.append(el("span", "ev-mm", L("Média dos últimos 5 jogos: ", "Average of last 5 matches: ") + num(x.mm, 2)));
    const e = x.explica?.(m);
    if (e) {
      dica.append(el("b", "ev-pq", e.baixa ? L("O que explica, abaixo da média dele", "What explains it, below his average") : L("O que explica, acima da média dele", "What explains it, above his average")));
      if (!e.linhas.length) dica.append(el("span", "", L("Nenhum número fora do normal dele.", "No numbers out of the ordinary for him.")));
      for (const y of e.linhas) dica.append(el("span", y.ruim ? "cai" : "sobe", (y.ruim ? "↓ " : "↑ ") + up(y.txt)));
      if (!e.detalhe) dica.append(el("small", "", L("Sem chutes nem desarmes deste jogo.", "No shots or tackles for this match.")));
    }
    dica.hidden = false;
    const a = alvo.getBoundingClientRect(), d = dica.getBoundingClientRect(), acima = a.top - d.height - 8;
    dica.style.left = Math.max(8, Math.min(innerWidth - d.width - 8, a.left + a.width / 2 - d.width / 2)) + "px";
    dica.style.top = (acima > 8 ? acima : a.bottom + 8) + "px";
  }
  function grafico(jogos, explica) {
    const W = Math.max(320, jogos.length * L(31.5, 38)), A = 150, NS = "http://www.w3.org/2000/svg", y = (n) => 16 + (10 - n) / 5 * 96, x = (i) => 40 + i * ((W - 64) / Math.max(1, jogos.length - 1));
    const s = document.createElementNS(NS, "svg"), g = (t, at, txt) => { const e = document.createElementNS(NS, t); for (const [k, v] of Object.entries(at)) e.setAttribute(k, v); if (txt != null) e.textContent = txt; s.append(e); return e; };
    s.setAttribute("viewBox", `0 0 ${W} ${A}`); s.setAttribute("width", W); s.setAttribute("height", A); s.setAttribute("role", "img"); s.setAttribute("aria-label", L("Nota em cada jogo. Os valores estão na lista de jogos.", "Rating in each match. Values are in the match list."));
    for (const n of [6, 8, 10]) { g("line", { x1: 28, x2: W - 8, y1: y(n), y2: y(n), class: "ev-grade" }); g("text", { x: 22, y: y(n) + 4, "text-anchor": "end" }, n); }
    const com = jogos.map((m, i) => [m, i]).filter(([m]) => m[1] != null);
    const med = media(jogos), mm = new Map();
    // Media movel: os ultimos 5 jogos com nota, a partir do terceiro.
    com.forEach(([, i], k) => { if (k >= 2) { const j5 = com.slice(Math.max(0, k - 4), k + 1); mm.set(i, j5.reduce((t, [m]) => t + m[1], 0) / j5.length); } });
    if (med != null) g("line", { x1: 28, x2: W - 8, y1: y(med), y2: y(med), class: "ev-media" });
    if (mm.size > 1) g("polyline", { points: [...mm].map(([i, v]) => `${x(i)},${y(Math.max(5, v))}`).join(" "), class: "ev-movel" });
    g("polyline", { points: com.map(([m, i]) => `${x(i)},${y(Math.max(5, m[1]))}`).join(" "), class: "ev-linha" });
    const passo = (W - 64) / Math.max(1, jogos.length - 1), junto = passo < L(36, 44);
    if (jogos.some((m) => m[2])) g("text", { x: 0, y: 146 }, L("Gols", "Goals"));
    jogos.forEach((m, i) => {
      // Apertado, mostra uma data sim, outra nao; a do ultimo jogo sempre aparece.
      if (!junto || (jogos.length - 1 - i) % 2 === 0) g("text", { x: x(i), y: 130, "text-anchor": "middle" }, dia(m[0]));
      if (m[2]) g("text", { x: x(i), y: 146, "text-anchor": "middle", class: "ev-gol" }, m[2]);
      if (m[1] == null) return;
      g("circle", { cx: x(i), cy: y(Math.max(5, m[1])), r: 4.5, class: "ev-ponto" });
      // O valor vai para baixo nos vales, para a linha nao passar por cima dele.
      const k = com.findIndex(([, q]) => q === i), antes = com[k - 1]?.[0][1] ?? m[1], depois = com[k + 1]?.[0][1] ?? m[1], vale = m[1] >= 6 && m[1] <= antes && m[1] <= depois && (m[1] < antes || m[1] < depois);
      g("text", { x: x(i), y: y(Math.max(5, m[1])) + (vale ? 18 : -9), "text-anchor": "middle", class: "ev-gol ev-valor" }, num(m[1]));
    });
    jogos.forEach((m, i) => {
      const guia = g("line", { x1: x(i), x2: x(i), y1: y(10), y2: y(5), class: "ev-guia" }), area = g("rect", { x: x(i) - passo / 2, y: 0, width: passo, height: A, fill: "transparent" });
      area.addEventListener("pointerenter", () => { guia.classList.add("on"); mostra(area, m, { mm: mm.get(i), explica }); });
      area.addEventListener("pointerleave", () => { guia.classList.remove("on"); some(); });
    });
    const c = el("div"), w = el("div", "ev-graf"), lg = el("p", "ev-leg"); w.append(s);
    for (const [k, t] of [["ev-linha", L("Nota no jogo", "Match rating")], ["ev-movel", L("Média dos últimos 5", "Average of last 5")], ["ev-media", L("Média geral: ", "Overall average: ") + (med != null ? num(med, 2) : "—")]]) { const i = el("span"), ic = document.createElementNS(NS, "svg"), ln = document.createElementNS(NS, "line"); ic.setAttribute("width", 22); ic.setAttribute("height", 8); ic.setAttribute("aria-hidden", "true"); for (const [q, v] of Object.entries({ x1: 0, x2: 22, y1: 4, y2: 4, class: k })) ln.setAttribute(q, v); ic.append(ln); i.append(ic, t); lg.append(i); }
    c.append(lg, w);
    // Se nao couber, abre nos jogos mais recentes.
    requestAnimationFrame(() => { w.scrollLeft = w.scrollWidth; });
    return c;
  }
  const media = (l) => { const n = l.filter((m) => m[1] != null); return n.length ? n.reduce((s, m) => s + m[1] * m[4], 0) / n.reduce((s, m) => s + m[4], 0) : null; };
  function linhaAttr(x) {
    const li = el("li"); li.append(el("span", "", up(E.nomeA(x.k))), el("span", "ev-de", `${num(x.a)} → ${num(x.b)}`), el("b", x.d > 0 ? "sobe" : "cai", (x.d > 0 ? "↑ " : "↓ ") + num(Math.abs(x.d)))); return li;
  }
  function painel(H, uid, D) {
    const m = mudancas(H, uid), c = el("div", "evol"); if (!m) { c.append(el("p", "squad-note", L("Ainda não há histórico deste jogador.", "There is no history for this player yet."))); return c; }
    const js = m.j.jogos, com = js.filter((x) => x[1] != null), meio = Math.floor(com.length / 2), a = media(com.slice(0, meio)), b = media(com.slice(meio));
    const s1 = el("section"), s2 = el("section"); s1.append(el("h4", "", L("Jogos", "Matches")));
    if (js.length) {
      const g = js.reduce((s, x) => s + x[2], 0), as = js.reduce((s, x) => s + x[3], 0);
      let t = L(`${js.length} ${js.length === 1 ? "jogo" : "jogos"}, ${g} ${g === 1 ? "gol" : "gols"}, ${as} ${as === 1 ? "assistência" : "assistências"}, nota média ${com.length ? num(media(com), 2) : "—"}. `, `${js.length} ${js.length === 1 ? "match" : "matches"}, ${g} ${g === 1 ? "goal" : "goals"}, ${as} ${as === 1 ? "assist" : "assists"}, average rating ${com.length ? num(media(com), 2) : "—"}. `);
      if (com.length >= 6) t += Math.abs(b - a) < 0.2 ? L(`Rendimento estável: ${num(a, 2)} na primeira metade, ${num(b, 2)} na segunda.`, `Steady form: ${num(a, 2)} in the first half of these games, ${num(b, 2)} in the second.`) : b > a ? L(`Está melhorando: ${num(a, 2)} na primeira metade, ${num(b, 2)} na segunda.`, `Improving: ${num(a, 2)} in the first half of these games, ${num(b, 2)} in the second.`) : L(`Está caindo: ${num(a, 2)} na primeira metade, ${num(b, 2)} na segunda.`, `Dropping: ${num(a, 2)} in the first half of these games, ${num(b, 2)} in the second.`);
      s1.append(el("p", "", t), el("p", "squad-note", L("Conta todas as competições. A tabela acima conta só a liga.", "Counts all competitions. The table above counts the league only."))); if (com.length > 1) s1.append(grafico(js, window.Recomenda && ((x) => Recomenda.explica(H, m.j, x))), el("p", "squad-note", L("Passe o mouse em um jogo para ver o que pesou na nota.", "Hover over a match to see what drove the rating.")));
      const d = el("details"), tb = el("table", "ev-tab"), h = tb.createTHead().insertRow(), bd = tb.createTBody(); d.append(el("summary", "", L("Lista de jogos", "Match list")));
      for (const x of [L("Data", "Date"), L("Adversário", "Opponent"), "Min", L("Nota", "Rating"), L("Gols", "Goals"), L("Assist.", "Assists")]) h.append(el("th", "", x));
      for (const x of [...js].reverse()) { const r = bd.insertRow(); for (const v of [dia(x[0]), x[5] || "—", x[4], x[1] == null ? "—" : num(x[1]), x[2], x[3]]) r.insertCell().textContent = v; }
      d.append(tb); s1.append(d);
    } else s1.append(el("p", "", L("Nenhum jogo registrado no último ano.", "No matches recorded in the last year.")));
    if (m.j.temporadas.length) { s1.append(el("h4", "", L("Temporadas anteriores", "Previous seasons"))); const ul = el("ul", "ev-temp"); for (const t of [...m.j.temporadas].reverse()) ul.append(el("li", "", [t.season, t.club, t.competition_name, L(`${t.minutes} min, ${t.goals ?? 0} gols`, `${t.minutes} min, ${t.goals ?? 0} goals`), t.avg_rating != null ? L("nota ", "rating ") + num(t.avg_rating, 2) : ""].filter(Boolean).join(" · "))); s1.append(ul); }
    s2.append(el("h4", "", L("Atributos", "Attributes")));
    if (!m.comparado) s2.append(el("p", "", L("Esta é a primeira leitura dele. A comparação aparece quando você atualizar o save mais para a frente.", "This is his first reading. The comparison appears when you refresh a later save.")));
    else {
      s2.append(el("p", "", L(`De ${dia(m.de)} a ${dia(m.ate)}: `, `From ${dia(m.de)} to ${dia(m.ate)}: `) + (m.sobe.length || m.cai.length ? L(`${m.sobe.length} subiram e ${m.cai.length} caíram. Saldo: ${sinal(m.soma)}.`, `${m.sobe.length} up and ${m.cai.length} down. Net: ${sinal(m.soma)}.`) : L("nenhum mudou.", "no change."))));
      for (const l of [m.sobe, m.cai]) if (l.length) { const ul = el("ul", "ev-attrs"); l.slice(0, 8).forEach((x) => ul.append(linhaAttr(x))); s2.append(ul); if (l.length > 8) { const d = el("details"), u = el("ul", "ev-attrs"); d.append(el("summary", "", L(`Mais ${l.length - 8}`, `${l.length - 8} more`))); l.slice(8).forEach((x) => u.append(linhaAttr(x))); d.append(u); s2.append(d); } }
    }
    const s3 = window.Recomenda?.bloco(D, H, uid); if (s3) c.append(s3); c.append(s1, s2); return c;
  }
  return { mudancas, painel, num, sinal, dia, el, up };
})();
