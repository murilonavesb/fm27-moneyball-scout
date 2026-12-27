// Menus em ordem alfabetica, pelo nome que aparece na tela.
// Ficam de fora os que tem ordem natural: numeros, datas, temporadas e saves (mais recente primeiro).
(() => {
const IDS = ["f-saved-view", "f-role", "f-benchmark", "f-target-league", "scatter-preset", "scatter-x", "scatter-y", "dialog-compare-select",
  "dialog-progression-metric", "score-method", "score-preset-select", "score-category-filter", "shortlist-position", "shortlist-sort", "tatica"];
const TOPO = new Set(["", "all", "overall", "__custom_draft__"]);
const col = new Intl.Collator(document.documentElement.lang || "pt-BR", { numeric: true, sensitivity: "base" });
const nome = n => (n.tagName === "OPTGROUP" ? n.label : n.text).replace(/^%\s*(de |do |dos |das |da )?/, "");
const fixo = n => n.tagName === "OPTION" && TOPO.has(n.value);
function ordenar(pai) {
  const antes = [...pai.children];
  const depois = [...antes].sort((a, b) => fixo(b) - fixo(a) || (fixo(a) ? 0 : (a.tagName === "OPTGROUP") - (b.tagName === "OPTGROUP") || col.compare(nome(a), nome(b))));
  if (depois.some((n, i) => n !== antes[i])) pai.append(...depois);
}
function menu(s) {
  const v = s.value;
  for (const g of s.querySelectorAll("optgroup")) { if (window.__t) { const t = window.__t(g.label); if (t !== g.label) g.label = t; } ordenar(g); }
  ordenar(s);
  if (s.value !== v) s.value = v;
}
for (const id of IDS) {
  const s = document.getElementById(id); if (!s) continue;
  menu(s); new MutationObserver(() => menu(s)).observe(s, { childList: true, subtree: true, characterData: true });
}
})();
