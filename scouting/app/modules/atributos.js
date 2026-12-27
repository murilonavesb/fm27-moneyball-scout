// Atributos de 1 a 20 do FM, para filtrar a busca. Nao entram nas notas do painel.
const L = (pt, e) => (document.documentElement.lang === "en" ? e : pt);
const GRUPOS = {
  tec: ["Técnicos", "Technical"], men: ["Mentais", "Mental"], fis: ["Físicos", "Physical"], gol: ["Goleiro", "Goalkeeping"],
};
const A = {
  corners: ["tec", "Escanteios", "Corners"], crossing: ["tec", "Cruzamento", "Crossing"], dribbling: ["tec", "Drible", "Dribbling"],
  finishing: ["tec", "Finalização", "Finishing"], first_touch: ["tec", "Domínio", "First touch"], heading: ["tec", "Cabeceio", "Heading"],
  long_shots: ["tec", "Chute de longe", "Long shots"], marking: ["tec", "Marcação", "Marking"], passing: ["tec", "Passe", "Passing"],
  tackling: ["tec", "Desarme", "Tackling"], technique: ["tec", "Técnica", "Technique"],
  aggression: ["men", "Agressividade", "Aggression"], anticipation: ["men", "Antecipação", "Anticipation"], bravery: ["men", "Coragem", "Bravery"],
  composure: ["men", "Frieza", "Composure"], concentration: ["men", "Concentração", "Concentration"], decisions: ["men", "Decisões", "Decisions"],
  determination: ["men", "Determinação", "Determination"], flair: ["men", "Improviso", "Flair"], leadership: ["men", "Liderança", "Leadership"],
  off_the_ball: ["men", "Movimentação sem bola", "Off the ball"], positioning: ["men", "Posicionamento", "Positioning"],
  teamwork: ["men", "Trabalho em equipe", "Teamwork"], vision: ["men", "Visão de jogo", "Vision"], work_rate: ["men", "Empenho", "Work rate"],
  acceleration: ["fis", "Aceleração", "Acceleration"], agility: ["fis", "Agilidade", "Agility"], balance: ["fis", "Equilíbrio", "Balance"],
  jumping_reach: ["fis", "Impulsão", "Jumping reach"], natural_fitness: ["fis", "Aptidão física", "Natural fitness"],
  pace: ["fis", "Velocidade", "Pace"], stamina: ["fis", "Resistência", "Stamina"], strength: ["fis", "Força", "Strength"],
  aerial_reach: ["gol", "Alcance aéreo", "Aerial reach"], command_of_area: ["gol", "Domínio da área", "Command of area"],
  communication: ["gol", "Comunicação", "Communication"], handling: ["gol", "Segurança com as mãos", "Handling"],
  kicking: ["gol", "Reposição com o pé", "Kicking"], one_on_ones: ["gol", "Um contra um", "One on ones"],
  punching: ["gol", "Soco na bola", "Punching"], reflexes: ["gol", "Reflexos", "Reflexes"],
  rushing_out: ["gol", "Saída do gol", "Rushing out"], throwing: ["gol", "Reposição com a mão", "Throwing"],
};
export const ehAtributo = (key) => String(key).startsWith("at_");

// Itens do menu e das colunas. Os de goleiro so aparecem para goleiros.
export function listaAtributos(dataset) {
  if (!dataset?.atributos) return []; // temporada antiga ou interruptor desligado
  return Object.entries(A)
    .filter(([, [g]]) => g !== "gol" || dataset.position === "GK")
    .map(([k, [g, pt, e]]) => ({ key: `at_${k}`, label: L(pt, e), category: L(...GRUPOS[g]), higher_is_better: true }));
}

export async function baixarAtributos(base, pos) {
  if (!window.Nivel?.ver()) return null;
  const res = await fetch(`${base}${pos}.attrs.json`).catch(() => null);
  return res?.ok ? res.json().catch(() => null) : null; // temporada lida antes desta versao nao tem
}

export function porAtributos(players, tabela) {
  if (!tabela) return;
  const campos = tabela.fields.map((f) => `at_${f}`);
  for (const p of players) {
    const s = tabela.by_uid[p.uid];
    for (let i = 0; i < campos.length; i++) {
      const v = s ? s.charCodeAt(i) - 64 : 0;
      p[campos[i]] = v >= 1 && v <= 20 ? v : null;
    }
  }
}
