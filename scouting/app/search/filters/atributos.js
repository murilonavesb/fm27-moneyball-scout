// Atributos de 1 a 20 do FM, para filtrar a busca. Nao entram nas notas do painel.
const L = (pt, e) => (document.documentElement.lang === "en" ? e : pt);
const GRUPOS = {
  tec: ["Técnicos", "Technical"], men: ["Mentais", "Mental"], fis: ["Físicos", "Physical"], gol: ["Goleiro", "Goalkeeping"],
};
const A = window.NomesAtributos;
export const ehAtributo = (key) => String(key).startsWith("at_");

// Itens do menu e das colunas. Os de goleiro so aparecem para goleiros.
export function listaAtributos(dataset) {
  if (!dataset?.atributos) return []; // temporada antiga ou interruptor desligado
  return Object.entries(A)
    .filter(([, [g]]) => g !== "gol" || dataset.position === "GK")
    .map(([k, [g, pt, e, outros]]) => ({ key: `at_${k}`, label: L(pt, e), category: L(...GRUPOS[g]), outros: `${pt} ${e} ${outros}`, higher_is_better: true }));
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
