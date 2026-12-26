// Quem combina com cada vaga da tatica, com e sem a bola, e o que as instrucoes pedem.
// Tudo parte de atributos visiveis no FM, comparados com jogadores da mesma posicao em clubes do mesmo tamanho.
window.Encaixe = (() => {
  const L = window.L;
  const GRUPO = { GK: "GK", DC: "DC", DL: "LAT", DR: "LAT", WBL: "LAT", WBR: "LAT", DM: "DM", MC: "MC", ML: "MEIA", MR: "MEIA", AML: "MEIA", AMR: "MEIA", AMC: "AMC", STC: "STC" };
  const A = {
    corners: ["escanteios", "corners"], determination: ["determinação", "determination"], leadership: ["liderança", "leadership"], natural_fitness: ["aptidão física", "natural fitness"], punching: ["soco na bola", "punching"],
    crossing: ["cruzamento", "crossing"], dribbling: ["drible", "dribbling"], finishing: ["finalização", "finishing"], heading: ["cabeceio", "heading"],
    long_shots: ["chute de longe", "long shots"], marking: ["marcação", "marking"], off_the_ball: ["movimentação sem bola", "off the ball"], passing: ["passe", "passing"],
    tackling: ["desarme", "tackling"], vision: ["visão de jogo", "vision"], first_touch: ["domínio", "first touch"], technique: ["técnica", "technique"], flair: ["improviso", "flair"],
    teamwork: ["trabalho em equipe", "teamwork"], work_rate: ["empenho", "work rate"], acceleration: ["aceleração", "acceleration"], strength: ["força", "strength"],
    stamina: ["resistência", "stamina"], pace: ["velocidade", "pace"], jumping_reach: ["impulsão", "jumping reach"], bravery: ["coragem", "bravery"], aggression: ["agressividade", "aggression"],
    agility: ["agilidade", "agility"], balance: ["equilíbrio", "balance"], composure: ["frieza", "composure"], concentration: ["concentração", "concentration"], anticipation: ["antecipação", "anticipation"],
    decisions: ["decisões", "decisions"], positioning: ["posicionamento", "positioning"], handling: ["segurança com as mãos", "handling"], aerial_reach: ["alcance aéreo", "aerial reach"],
    command_of_area: ["domínio da área", "command of area"], communication: ["comunicação", "communication"], kicking: ["reposição com o pé", "kicking"], throwing: ["reposição com a mão", "throwing"],
    one_on_ones: ["um contra um", "one on ones"], reflexes: ["reflexos", "reflexes"], rushing_out: ["saída do gol", "rushing out"],
  };
  const nomeA = (k) => (A[k] ? L(...A[k]) : k);
  const p = (s) => !s ? {} : Object.fromEntries(s.split(" ").map((x) => { const [k, w] = x.split(":"); return [k, Number(w || 1)]; }));
  // Peso 2 = decisivo na vaga; peso 1 = ajuda.
  const PERFIL = {
    GK: { com: p("passing kicking first_touch composure:2 decisions:2"), sem: p("reflexes:2 handling:2 positioning:2 agility:2 one_on_ones aerial_reach command_of_area concentration communication") },
    DC: { com: p("passing first_touch composure:2 decisions:2 technique"), sem: p("marking:2 tackling:2 positioning:2 heading:2 jumping_reach:2 concentration:2 strength anticipation decisions bravery pace") },
    LAT: { com: p("crossing:2 stamina:2 work_rate pace acceleration dribbling off_the_ball passing first_touch technique"), sem: p("marking:2 tackling:2 positioning:2 pace:2 concentration:2 acceleration anticipation teamwork stamina") },
    DM: { com: p("passing:2 decisions:2 teamwork:2 first_touch composure vision technique"), sem: p("tackling:2 positioning:2 anticipation:2 concentration:2 teamwork:2 work_rate:2 marking stamina strength") },
    MC: { com: p("passing:2 first_touch:2 decisions:2 technique vision off_the_ball teamwork composure"), sem: p("work_rate:2 stamina:2 positioning:2 teamwork:2 tackling concentration anticipation decisions") },
    MEIA: { com: p("crossing:2 dribbling:2 pace:2 acceleration:2 technique off_the_ball first_touch flair"), sem: p("work_rate:2 stamina:2 teamwork:2 positioning concentration pace marking tackling") },
    AMC: { com: p("passing:2 technique:2 first_touch:2 vision:2 decisions:2 off_the_ball composure flair"), sem: p("work_rate:2 teamwork:2 stamina anticipation aggression") },
    STC: { com: p("finishing:2 off_the_ball:2 composure:2 pace:2 acceleration:2 first_touch technique heading strength"), sem: p("work_rate:2 teamwork stamina aggression anticipation bravery") },
  };
  // O que cada funcao pede alem do basico da posicao.
  const FUNCAO = {
    com: {
      "Ball-Playing Goalkeeper": ["Goleiro que joga com os pés", p("passing:2 kicking:2 first_touch:2 vision")],
      "Ball-Playing Centre-Back": ["Zagueiro construtor", p("passing:2 first_touch:2 technique:2 vision")],
      "Advanced Centre-Back": ["Zagueiro avançado", p("passing:2 dribbling stamina work_rate")], "No-Nonsense Centre-Back": ["Zagueiro prático", p("heading:2 strength:2 bravery")],
      "Centre-Back": ["Zagueiro", {}], "Full-Back": ["Lateral", {}], "Wing-Back": ["Ala", p("dribbling:2 off_the_ball:2 pace:2")],
      "Deep-Lying Playmaker": ["Armador recuado", p("passing:3 vision:3 technique:2 first_touch:2")], "Box-to-Box Midfielder": ["Área a área", p("stamina:3 work_rate:3 off_the_ball:2")],
      "Defensive Midfielder": ["Volante", {}], "Inverted Winger": ["Ponta invertido", p("dribbling:2 passing:2 vision")], "Inside Forward": ["Atacante interior", p("finishing:2 off_the_ball:2 composure")],
      "Advanced Playmaker": ["Armador avançado", p("passing:3 vision:3")], "Centre Forward": ["Centroavante", {}], Poacher: ["Finalizador", p("finishing:3 anticipation:2 off_the_ball:3")],
      "Channel Forward": ["Atacante de lado", p("pace:3 acceleration:2 off_the_ball:3 work_rate")],
    },
    sem: {
      Goalkeeper: ["Goleiro", {}], "Sweeper Keeper": ["Goleiro líbero", p("rushing_out:2 acceleration anticipation:2")], "Centre-Back": ["Zagueiro", {}],
      "Stopping Centre-Back": ["Zagueiro que sai no bote", p("aggression:2 bravery:2 tackling:3")], "Covering Centre-Back": ["Zagueiro na cobertura", p("pace:2 anticipation:3 positioning:3 concentration:3")],
      "Full-Back": ["Lateral", {}], "Defensive Midfielder": ["Volante", {}], "Pressing Defensive Midfielder": ["Volante que pressiona", p("aggression:2 stamina:2 work_rate:3")],
      "Wide Midfielder": ["Meia aberto", {}], "Central Midfielder": ["Meio-campo", {}], "Pressing Central Midfielder": ["Meio-campo que pressiona", p("aggression:2 stamina:3 work_rate:3")],
      "Tracking Winger": ["Ponta que recompõe", p("work_rate:3 stamina:3 marking:2 tackling")], Winger: ["Ponta", {}], "Tracking Attacking Midfielder": ["Meia que recompõe", p("stamina:2 work_rate:3 marking")],
      "Attacking Midfielder": ["Meia ofensivo", {}], "Centre Forward": ["Centroavante", {}],
    },
  };
  const nomeFuncao = (fase, f) => (f ? L(FUNCAO[fase][f]?.[0] || f, f) : "");
  // Onde cada posicao fica: [lado, altura]. Serve para medir quanto o jogador corre na troca de fase.
  const LUGAR = { GK: [0, 0], DC: [0, 1], DL: [-2, 1.2], DR: [2, 1.2], WBL: [-2, 2], WBR: [2, 2], DM: [0, 2], MC: [0, 3], ML: [-2, 3], MR: [2, 3], AMC: [0, 4], AML: [-2, 4], AMR: [2, 4], STC: [0, 5] };
  const corrida = (g) => { const [a, b] = LUGAR[g.com.pos] || [0, 0], [c, d] = LUGAR[g.sem.pos] || [0, 0]; return Math.hypot(a - c, b - d); };
  const HABITO = {
    GETS_FORWARD_WHENEVER_POSSIBLE: [["costuma subir sempre que pode", "gets forward whenever possible"], ["DC", "DM"], ["deixa espaço atrás dele quando o time perde a bola", "leaves space behind when you lose the ball"]],
    DIVES_INTO_TACKLES: [["entra de carrinho com frequência", "dives into tackles"], ["DC", "LAT", "DM"], ["risco de falta e cartão perto da área", "risks fouls and cards near the box"]],
    RUNS_WITH_BALL_OFTEN: [["conduz muito a bola", "runs with the ball often"], ["DC", "DM"], ["pode perder a bola em zona perigosa", "may lose it in a dangerous area"]],
    TRIES_LONG_RANGE_PASSES: [["arrisca lançamentos", "tries long-range passes"], ["DC", "DM"], ["atrapalha um jogo de passe curto", "works against short passing"]],
    TRIES_KILLER_BALLS_OFTEN: [["arrisca passes decisivos", "tries killer balls often"], ["DC", "DM"], ["perde mais bolas ao arriscar", "gives the ball away more"]],
    COMES_DEEP_TO_GET_BALL: [["recua para buscar a bola", "comes deep to get the ball"], ["STC"], ["tira presença da área; combina se outro atacante fica na frente", "takes a body out of the box; fine if another striker stays up"]],
  };
  // Instrucoes do FM27. Valores de -2 a 2; `menos` e `mais` dizem quem sustenta cada lado e o que se perde nele.
  const N3 = (a, b, c) => [[-1, a], [0, b], [1, c]], PAD = ["Normal", "Standard"];
  const N5 = (a, b, c, d) => [[-2, a], [-1, b], [0, PAD], [1, c], [2, d]];
  const lado = (quem, pede, perde) => ({ quem: quem.split(" "), pede: p(pede), perde });
  const INSTR = [
    { id: "saida", fase: "com", nome: ["Saída de bola", "Build-Up Strategy"], opcoes: N3(["Sair jogando", "Play Through Press"], ["Mista", "Mixed"], ["Lançar direto", "Direct"]),
      menos: lado("GK DC DM", "passing:2 first_touch:2 composure:2 decisions", ["um erro perto da sua área vira chance do adversário", "one mistake near your box becomes a chance"]),
      mais: lado("STC", "jumping_reach:2 heading:2 strength:2 pace", ["você perde mais a bola, e o meio-campo participa menos", "you lose the ball more and midfield is bypassed"]) },
    { id: "passe", fase: "com", nome: ["Passe", "Passing Directness"], opcoes: N5(["Muito curto", "Much Shorter"], ["Curto", "Shorter"], ["Direto", "More Direct"], ["Muito direto", "Much More Direct"]),
      menos: lado("DC DM MC MEIA AMC", "passing:2 first_touch:2 technique decisions:2", ["o ataque demora mais, e o adversário tem tempo de se fechar", "attacks are slower and the opponent can settle"]),
      mais: lado("MEIA AMC STC", "pace:2 acceleration off_the_ball:2 strength", ["mais passes errados e menos controle do jogo", "more misplaced passes and less control"]) },
    { id: "ritmo", fase: "com", nome: ["Ritmo", "Tempo"], opcoes: N5(["Muito lento", "Much Lower"], ["Lento", "Lower"], ["Rápido", "Higher"], ["Muito rápido", "Much Higher"]),
      menos: lado("DC DM MC", "composure:2 passing:2 decisions", ["o adversário tem tempo de se arrumar", "the opponent has time to get organised"]),
      mais: lado("DM MC MEIA AMC STC", "decisions:2 first_touch:2 technique:2 anticipation stamina", ["mais erros de passe e mais cansaço no fim do jogo", "more errors and tired legs late on"]) },
    { id: "largura", fase: "com", nome: ["Largura", "Attacking Width"], opcoes: N5(["Muito fechada", "Much Narrower"], ["Fechada", "Narrower"], ["Aberta", "Wider"], ["Muito aberta", "Much Wider"]),
      menos: lado("MC AMC STC MEIA", "passing:2 first_touch:2 technique off_the_ball", ["os lados do campo ficam vazios no ataque", "the flanks are empty when you attack"]),
      mais: lado("LAT MEIA", "dribbling:2 crossing:2 pace:2 acceleration", ["o meio fica mais vazio quando você perde a bola", "the middle is emptier when you lose it"]) },
    { id: "drible", fase: "com", nome: ["Drible", "Dribbling"], opcoes: N3(["Desencorajar", "Discourage"], ["Normal", "Balanced"], ["Incentivar", "Encourage"]),
      inverso: true, menos: lado("", "", ["menos jogadas individuais para abrir a defesa", "fewer individual moments to open a defence"]),
      mais: lado("LAT MEIA AMC STC", "dribbling:2 pace acceleration agility technique", ["mais bolas perdidas quando o drible não sai", "more turnovers when the dribble fails"]) },
    { id: "recepcao", fase: "com", nome: ["Passe para quem recebe", "Pass Reception"], opcoes: [[0, ["Normal", "Balanced"]], [1, ["No espaço", "Pass Into Space"]]],
      mais: lado("MEIA AMC STC", "pace:2 acceleration:2 off_the_ball:2 anticipation", ["muitas bolas ficam com o goleiro ou a zaga adversária", "many balls run through to their keeper or defence"]) },
    { id: "paciencia", fase: "com", nome: ["Paciência na área", "Patience"], opcoes: [[-1, ["Trabalhar até a área", "Work Ball Into Box"]], [0, PAD]],
      menos: lado("MC MEIA AMC STC", "passing:2 vision decisions:2 composure first_touch", ["menos finalizações e mais chance de perder a bola na frente", "fewer shots and more chance of losing it up front"]) },
    { id: "cruzamento", fase: "com", nome: ["Tipo de cruzamento", "Crossing Style"], opcoes: N3(["Baixo", "Low Crosses"], ["Normal", "Balanced"], ["Alto", "High Crosses"]),
      menos: lado("STC", "pace:2 acceleration anticipation:2 off_the_ball:2", ["o primeiro zagueiro corta com mais facilidade", "the first defender clears it more easily"]),
      mais: lado("STC", "heading:2 jumping_reach:2 strength bravery", ["depende de ganhar pelo alto; se perder, sofre contra-ataque", "you must win headers; otherwise it feeds a counter"]) },
    { id: "chute", fase: "com", nome: ["Chutes de longe", "Shots from Distance"], opcoes: N3(["Desencorajar", "Discourage"], ["Normal", "Balanced"], ["Incentivar", "Encourage"]),
      inverso: true, menos: lado("", "", ["uma defesa fechada fica mais confortável", "a deep defence is more comfortable"]),
      mais: lado("DM MC AMC MEIA", "long_shots:3 technique", ["você troca chances boas por chutes difíceis", "you trade good chances for hard shots"]) },
    { id: "ultrapassagem", fase: "com", nome: ["Ultrapassagem por fora", "Overlap"], opcoes: [[0, ["Normal", "Balanced"]], [1, ["Pelos dois lados", "Overlap Both Flanks"]]],
      mais: lado("LAT MEIA", "crossing:2 pace:2 stamina:2 work_rate", ["sobra espaço nas costas de quem sobe", "there is space behind whoever goes forward"]) },
    { id: "infiltracao", fase: "com", nome: ["Ultrapassagem por dentro", "Underlap"], opcoes: [[0, ["Normal", "Balanced"]], [1, ["Pelos dois lados", "Underlap Both Flanks"]]],
      mais: lado("LAT MEIA", "passing:2 off_the_ball:2 dribbling first_touch stamina", ["o time fica sem gente aberta para cruzar", "nobody stays wide to cross"]) },
    { id: "ganhou", fase: "com", nome: ["Quando recupera a bola", "Attacking Transition"], opcoes: N3(["Segurar a posição", "Hold Shape"], PAD, ["Contra-atacar", "Counter-Attack"]),
      menos: lado("DC DM MC", "composure:2 passing:2 decisions", ["você deixa de pegar o adversário desarrumado", "you give up catching them out of shape"]),
      mais: lado("MEIA AMC STC", "pace:2 acceleration:2 off_the_ball decisions", ["quando o contra-ataque falha, a bola volta rápido", "when the break fails, the ball comes straight back"]) },
    { id: "bloco", fase: "sem", nome: ["Altura da marcação", "Line of Engagement"], opcoes: N3(["Bloco baixo", "Low Block"], ["Bloco médio", "Mid Block"], ["Pressão alta", "High Press"]),
      menos: lado("DC LAT DM", "positioning:2 concentration:2 marking:2 heading", ["o adversário joga à vontade até perto da sua área", "the opponent plays freely up to your box"]),
      mais: lado("STC AMC MEIA MC", "work_rate:2 stamina:2 teamwork:2 acceleration aggression", ["se a pressão falha, sobra campo atrás dela", "if the press is beaten there is space behind it"]) },
    { id: "linha", fase: "sem", nome: ["Linha defensiva", "Defensive Line"], opcoes: N5(["Muito baixa", "Much Lower"], ["Baixa", "Lower"], ["Alta", "Higher"], ["Muito alta", "Much Higher"]),
      menos: lado("DC GK", "heading:2 jumping_reach:2 marking:2 strength aerial_reach", ["você defende mais perto do próprio gol", "you defend closer to your own goal"]),
      mais: lado("DC LAT", "pace:2 acceleration:2 anticipation:2 positioning concentration", ["sobra espaço nas costas da zaga para bola longa", "there is space behind for long balls"]) },
    { id: "gatilho", fase: "sem", nome: ["Frequência da pressão", "Trigger Press"], opcoes: N5(["Muito menos", "Much Less Often"], ["Menos", "Less Often"], ["Mais", "More Often"], ["Muito mais", "Much More Often"]),
      menos: lado("DC DM MC", "positioning:2 concentration:2 marking", ["o adversário tem mais tempo para pensar", "opponents get more time to think"]),
      mais: lado("DM MC MEIA AMC STC", "work_rate:2 stamina:2 aggression teamwork:2 acceleration", ["cansa mais e abre buraco se alguém não acompanhar", "it tires the team and opens gaps if someone does not follow"]) },
    { id: "bote", fase: "sem", nome: ["Desarme", "Tackling"], opcoes: N3(["Ficar em pé", "Stay On Feet"], PAD, ["Entrar duro", "Get Stuck In"]),
      menos: lado("DC LAT DM", "positioning:2 concentration:2 marking:2", ["você rouba menos bolas", "you win fewer balls"]),
      mais: lado("DC LAT DM", "tackling:2 decisions:2 anticipation bravery", ["mais faltas e cartões", "more fouls and cards"]) },
    { id: "cruzadv", fase: "sem", nome: ["Cruzamento do adversário", "Cross Engagement"], opcoes: N3(["Deixar cruzar", "Invite Crosses"], ["Normal", "Balanced"], ["Impedir", "Stop Crosses"]),
      menos: lado("DC GK", "heading:2 jumping_reach:2 marking:2 aerial_reach command_of_area", ["chega mais bola na sua área", "more balls reach your box"]),
      mais: lado("LAT", "tackling:2 pace:2 acceleration work_rate", ["abre espaço entre o lateral e o zagueiro", "it opens a gap between full-back and centre-back"]) },
    { id: "perdeu", fase: "sem", nome: ["Quando perde a bola", "Defensive Transition"], opcoes: N3(["Recompor", "Regroup"], PAD, ["Pressionar na hora", "Counter-Press"]),
      menos: lado("DC LAT DM MC", "positioning:2 concentration:2 teamwork:2", ["você recupera a bola mais longe do gol adversário", "you win the ball further from their goal"]),
      mais: lado("DM MC MEIA AMC STC", "work_rate:2 stamina:2 acceleration teamwork:2 aggression", ["se falhar, sobra campo atrás, e o time cansa antes", "if it fails there is space behind, and legs go sooner"]) },
  ];

  // O save guarda as instrucoes em codigo. Estes codigos sao os das fichas publicadas no metaFM para as mesmas taticas.
  // Chave = bytes das instrucoes sem o terceiro, que e a mentalidade.
  const comuns = { saida: -1, largura: -2, ritmo: 2, drible: 1, paciencia: 0, cruzamento: -1, chute: -1, ganhou: -1, bloco: 1, linha: -1, gatilho: 2, bote: 0, cruzadv: -1, perdeu: -1 };
  const OUTRAS = (veloc, lados) => [["Criatividade: normal", "Creative Freedom: Balanced"], ["Bola parada: manter a bola em jogo", "Set Pieces: Keep Ball in Play"], ["Gastar tempo: menos", "Time Wasting: Less Often"],
    ["Goleiro sai com: zagueiros", "GK Distribution: Centre-Backs"], veloc, ["Tiro de meta: curto", "Goal Kicks: Short"], lados, ["Goleiro nas bolas paradas: não sobe", "Goalkeeper Up For Set Pieces: Do not join"],
    ["Comportamento da linha: normal", "Defensive Line Behaviour: Balanced"], ["Impedir saída curta do goleiro: não", "Short Goalkeeper Distribution: No"], ["Armadilha de pressão: normal", "Pressing Trap: Balanced"]];
  const LIDAS = [
    { nome: "3133 plums 2", sinal: "4-2-7-2-3-132-48-1-17-8-84-160-36-130-0-8-0-255", v: { ...comuns, passe: 1, recepcao: 0, ultrapassagem: 0, infiltracao: 1 },
      outras: OUTRAS(["Velocidade da reposição: rápida", "GK Distribution Speed: Quickly"], ["Atacar por: dois lados", "Progress Through: Both Flanks"]) },
    { nome: "Vanco 2143flat low line", sinal: "4-2-7-2-3-162-48-1-2-8-80-160-36-130-0-8-0-255", v: { ...comuns, passe: 2, recepcao: 1, ultrapassagem: 1, infiltracao: 0 },
      outras: OUTRAS(["Velocidade da reposição: normal", "GK Distribution Speed: Balanced"], ["Atacar por: normal", "Progress Through: Balanced"]) },
  ];
  const semMentalidade = (s) => (s || "").split("-").filter((_, i) => i !== 2).join("-");
  // certo = codigo identico ao da ficha; caso contrario, so o nome da tatica bate e algo foi mexido no FM.
  function lerInstrucoes(t) {
    const s = semMentalidade(t.sinal), igual = LIDAS.find((x) => x.sinal === s);
    if (igual) return { v: igual.v, outras: igual.outras, certo: true, sinal: s };
    const base = LIDAS.find((x) => t.nome.startsWith(x.nome));
    return { v: base?.v || {}, outras: base?.outras || [], certo: false, base: Boolean(base), sinal: s };
  }

  const MENT = { 1: ["Muito defensiva", "Very Defensive"], 2: ["Defensiva", "Defensive"], 3: ["Cautelosa", "Cautious"], 4: ["Equilibrada", "Balanced"], 5: ["Positiva", "Positive"], 6: ["Ofensiva", "Attacking"], 7: ["Muito ofensiva", "Very Attacking"] };
  const pesoCom = (m) => 0.5 + ((m || 4) - 4) * 0.03;

  let R = {};
  const usar = (regua) => { R = regua || {}; };
  const z = (j, k, g) => { const r = R[g]?.[k], v = j.attrs?.[k]; return r && v != null ? (v - r[0]) / r[1] : null; };
  function media(j, pesos, g) {
    let s = 0, w = 0;
    for (const [k, q] of Object.entries(pesos)) { const v = z(j, k, g); if (v == null) continue; s += v * q; w += q; }
    return w ? s / w : null;
  }
  const pesosDe = (fase, vaga) => { const base = { ...(PERFIL[GRUPO[vaga.pos]]?.[fase] || {}) }; for (const [k, w] of Object.entries(FUNCAO[fase][vaga.funcao]?.[1] || {})) base[k] = Math.max(base[k] || 0, w); return base; };
  const nota = (v) => Math.max(0, Math.min(100, 50 + 25 * (v ?? 0)));
  const nivel = (j, pos) => j.pos?.[pos] ?? 0;
  const PEN_COM = [45, 12, 3, 0], PEN_SEM = [12, 6, 2, 0];

  function avaliar(j, g, ment) {
    const gc = GRUPO[g.com.pos], gs = GRUPO[g.sem.pos] || gc, com = nota(media(j, pesosDe("com", g.com), gc)), sem = nota(media(j, pesosDe("sem", g.sem), gs));
    const goleiro = gc === "GK", pc = goleiro ? 0.25 : pesoCom(ment);
    const ajustes = [], poe = (v, t) => { if (Math.abs(v) >= 0.5) ajustes.push([v, t]); };
    poe(-PEN_COM[nivel(j, g.com.pos)], L("posição com a bola", "position in possession"));
    if (g.sem.pos !== g.com.pos) poe(-PEN_SEM[nivel(j, g.sem.pos)], L("posição sem a bola", "position out of possession"));
    if (j.minutes && j.avg_rating) { const f = (j.avg_rating * j.minutes + 6.7 * 270) / (j.minutes + 270) - 6.7; poe(Math.max(-6, Math.min(8, f * 10)), L("nota média nos jogos", "average match rating")); }
    if (j.condicao != null && j.condicao < 85) poe(-Math.min(8, (85 - j.condicao) * 0.6), L("cansaço", "fatigue"));
    const total = Math.max(0, Math.min(100, com * pc + sem * (1 - pc) + ajustes.reduce((s, a) => s + a[0], 0)));
    return { com, sem, total, ajustes };
  }
  const extremos = (j, g, fase, sinal) => {
    const v = g[fase], gr = GRUPO[v.pos], pes = pesosDe(fase, v);
    return Object.entries(pes).map(([k, w]) => ({ k, w, z: z(j, k, gr), v: j.attrs?.[k], ref: R[gr]?.[k]?.[0] })).filter((x) => x.z != null && x.z * sinal > 0.6)
      .sort((a, b) => b.z * b.w * sinal - a.z * a.w * sinal).slice(0, 3);
  };

  // Conselhos sobre um jogador numa vaga. n = gravidade (3 grave, 1 leve).
  function dicas(j, g, nomeVaga) {
    const out = [], add = (n, t) => out.push({ n, t }), gc = GRUPO[g.com.pos], gs = GRUPO[g.sem.pos] || gc;
    const nc = nivel(j, g.com.pos), ns = nivel(j, g.sem.pos);
    if (nc === 0) add(3, L("Não conhece a posição que ocupa com a bola.", "Does not know the position he takes in possession."));
    else if (nc === 1) add(2, L("Conhece pouco a posição que ocupa com a bola.", "Barely knows the position he takes in possession."));
    if (g.sem.pos !== g.com.pos) {
      const onde = nomeVaga(g.sem).toLowerCase();
      if (ns === 0) add(2, L(`Sem a bola ele vira ${onde}, posição que não conhece.`, `Out of possession he becomes a ${onde}, a position he does not know.`));
      else if (ns === 1) add(1, L(`Sem a bola ele vira ${onde}, posição que conhece pouco.`, `Out of possession he becomes a ${onde}, a position he barely knows.`));
      const folego = media(j, { stamina: 2, work_rate: 2, pace: 1 }, gs);
      if (corrida(g) >= 1.9 && folego != null && (folego < -0.4 || j.idade >= 34)) add(2, L(`Muda bastante de lugar entre atacar e defender, e ${j.idade >= 34 ? `tem ${j.idade} anos` : "falta fôlego"}: pode chegar atrasado.`, `Covers a lot of ground between phases and ${j.idade >= 34 ? `is ${j.idade}` : "lacks the engine"}: may arrive late.`));
    }
    const ordem = media(j, { positioning: 2, concentration: 2, teamwork: 1, decisions: 1 }, gs);
    if (["DC", "LAT", "DM", "MC"].includes(gs) && ordem != null && ordem < -0.4) add(ordem < -0.9 ? 3 : 2, L("Pouco organizado para defender aqui: posicionamento, concentração, trabalho em equipe e decisões ficam abaixo do normal.", "Not disciplined enough to defend here: positioning, concentration, teamwork and decisions are below par."));
    for (const fase of ["com", "sem"]) {
      const f = extremos(j, g, fase, -1).filter((x) => x.w >= 2 && x.z < -0.75);
      if (!f.length) continue;
      const fn = nomeFuncao(fase, g[fase].funcao) || nomeVaga(g[fase]);
      const lista = f.map((x) => `${nomeA(x.k)} ${x.v} (${L("normal", "typical")}: ${Math.round(x.ref)})`).join(", ");
      add(f.length > 1 ? 2 : 1, L(`${fase === "com" ? "Com" : "Sem"} a bola, a função de ${fn.toLowerCase()} pede mais: ${lista}.`, `${fase === "com" ? "In" : "Out of"} possession, the ${fn} role needs more: ${lista}.`));
    }
    for (const t of j.tracos || []) { const h = HABITO[t]; if (h && h[1].some((x) => x === gc || (x === gs && t !== "COMES_DEEP_TO_GET_BALL"))) add(1, L(`${h[0][0][0].toUpperCase()}${h[0][0].slice(1)}: ${h[2][0]}.`, `${h[0][1][0].toUpperCase()}${h[0][1].slice(1)}: ${h[2][1]}.`)); }
    const lado = /L$/.test(g.com.pos) ? "esq" : /R$/.test(g.com.pos) ? "dir" : "";
    if (lado && (lado === "esq" ? j.pe_esq : j.pe_dir) < 10) add(1, L(`Usa mal o pé ${lado === "esq" ? "esquerdo" : "direito"}: tende a cortar para dentro em vez de cruzar na linha de fundo.`, `Weak ${lado === "esq" ? "left" : "right"} foot: tends to cut inside rather than cross from the byline.`));
    if (j.condicao != null && j.condicao < 85) add(j.condicao < 75 ? 2 : 1, L(`Está com ${j.condicao}% de condição física: melhor descansar.`, `At ${j.condicao}% condition: better to rest him.`));
    return out.sort((a, b) => b.n - a.n);
  }

  // Quanto a escalacao mostrada sustenta um lado de uma instrucao, e quem puxa para cima e para baixo.
  function sustenta(def, l, pares) {
    if (!l) return null;
    const q = pares.filter(([j]) => j).map(([j, g]) => ({ j, gr: GRUPO[g[def.fase].pos] })).filter((x) => l.quem.includes(x.gr)).map((x) => ({ ...x, z: media(x.j, l.pede, x.gr) })).filter((x) => x.z != null);
    if (!q.length) return null;
    const pesa = (x, s) => Object.keys(l.pede).map((k) => ({ k, z: z(x.j, k, x.gr), v: x.j.attrs[k], ref: R[x.gr]?.[k]?.[0] })).filter((y) => y.z != null && y.z * s > 0.4).sort((a, b) => (b.z - a.z) * s).slice(0, 2);
    const lista = (s) => [...q].sort((a, b) => (b.z - a.z) * s).filter((x) => x.z * s > 0.35).slice(0, 2).map((x) => ({ j: x.j, at: pesa(x, s) })).filter((x) => x.at.length);
    return { m: q.reduce((t, x) => t + x.z, 0) / q.length, bons: lista(1), fracos: lista(-1) };
  }
  // Combinacoes que abrem um buraco no campo. Sinal + = lado `mais`, - = lado `menos`.
  const CHOQUES = [
    ["bloco+", "linha-", ["Pressão alta com linha baixa: abre um vão no meio, entre quem pressiona e a zaga.", "High press with a low line: a gap opens between the press and the defence."]],
    ["gatilho-", "linha+", ["Linha alta com pouca pressão: o adversário tem tempo de lançar nas costas da zaga.", "High line with little pressing: the opponent has time to play in behind."]],
    ["perdeu+", "linha-", ["Pressionar na perda com linha baixa: o meio-campo fica sem apoio atrás.", "Counter-pressing with a low line: midfield has no support behind."]],
    ["perdeu-", "linha+", ["Recompor com linha alta: a zaga fica adiantada enquanto o time volta.", "Regrouping with a high line: the back line stays exposed."]],
    ["bloco-", "gatilho+", ["Bloco baixo com pressão constante: tira jogadores do lugar perto da sua área.", "Low block with constant pressing: it pulls players out near your box."]],
    ["saida-", "passe+", ["Sair jogando com passe direto: a posse dura pouco depois da saída.", "Playing out with direct passing: possession is short after the build-up."]],
    ["saida+", "passe-", ["Lançar direto com passe curto: são planos opostos.", "Direct build-up with short passing: opposite plans."]],
    ["ganhou+", "ritmo-", ["Contra-atacar em ritmo lento: o adversário volta a tempo.", "Countering at a low tempo: the opponent recovers."]],
    ["ganhou-", "ritmo+", ["Segurar a posição com ritmo rápido: o time recupera e já arrisca, com pouca gente na frente.", "Holding shape at a high tempo: you win it and force it with few men forward."]],
    ["paciencia-", "passe+", ["Trabalhar até a área com passe direto: o passe acelera, e a paciência não acontece.", "Working it into the box with direct passing conflicts."]],
    ["ultrapassagem+", "largura-", ["Ultrapassagem por fora com time fechado: só quem ultrapassa dá largura.", "Overlaps while narrow: only the overlapping player gives width."]],
    ["cruzamento+", "largura-", ["Cruzamento alto com time fechado: falta gente aberta para cruzar.", "High crosses while narrow: nobody is wide enough to cross."]],
  ];
  const marca = (id, v) => (v ? id + (v > 0 ? "+" : "-") : "");
  const batem = (vals) => { const m = Object.entries(vals).map(([k, v]) => marca(k, v)); return CHOQUES.filter(([a, b]) => m.includes(a) && m.includes(b)); };
  const choques = (vals) => batem(vals).map((c) => L(...c[2]));

  // Para cada instrucao: como esta, o que combina mais com a escalacao e por que. So sugere troca com diferenca clara.
  function analisarInstrucoes(pares, atuais) {
    const plano = { ...atuais }, lista = INSTR.map((def) => {
      const mais = sustenta(def, def.mais, pares), menos = def.inverso ? mais && { m: -mais.m, bons: mais.fracos, fracos: mais.bons } : sustenta(def, def.menos, pares), atual = atuais[def.id], sabe = atual != null;
      const doLado = (v) => (v > 0 ? mais : v < 0 ? menos : null), a = sabe ? doLado(atual) : null, tem = (v) => def.opcoes.some((o) => o[0] === v);
      const mm = menos?.m ?? -9, mp = mais?.m ?? -9, sinal = mp >= mm ? 1 : -1, forte = Math.max(mm, mp);
      const c = a ? a.m - (Math.abs(atual) === 2 ? 0.1 : 0) : 0; // o nivel "muito" exige mais
      let sug = atual ?? 0;
      if (!sabe || atual === 0) { if (forte > 0.4 && Math.abs(mm - mp) > 0.2) sug = sinal; }
      else if (a && Math.sign(atual) !== sinal && forte > 0.25 && (forte - c > 0.35 || (c < 0.1 && forte - c > 0.2))) sug = sinal;
      else if (a && c < -0.3) sug = 0;
      else if (a && c < 0 && Math.abs(atual) === 2) sug = Math.sign(atual);
      if (!tem(sug)) sug = 0;
      return { def, atual, sug, a, s: doLado(sug), forca: sug === atual ? 0 : forte - c };
    });
    // A troca mais clara entra primeiro; as outras nao podem criar um choque novo com o plano que vai se formando.
    for (const x of [...lista].filter((y) => y.sug !== y.atual).sort((y, w) => w.forca - y.forca)) {
      const antes = batem(plano), teste = { ...plano, [x.def.id]: x.sug };
      const novo = batem(teste).find((c) => !antes.includes(c));
      if (novo) { x.evitou = { v: x.sug, porque: L(...novo[2]) }; x.sug = x.atual ?? 0; x.s = x.sug > 0 || x.sug < 0 ? x.a : null; } else plano[x.def.id] = x.sug;
    }
    return { lista, plano };
  }
  return { usar, avaliar, dicas, extremos, choques, analisarInstrucoes, conhece: (j, g) => nivel(j, g.com.pos) > 0, pesosDe, z, nivel, ref: (k, g) => R[g]?.[k]?.[0], grupoDe: (pos) => GRUPO[pos], nomeA, nomeFuncao, lerInstrucoes, MENT, INSTR, L };
})();
