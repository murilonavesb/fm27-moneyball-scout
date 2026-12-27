// Campos livres de minimo e maximo. Eles comandam os controles originais, que ficam escondidos.
import { els } from "../core/state.js";
const M = window.Moeda;
const F = [
  { k: "age", min: "minAge", max: "maxAge", custom: "maxAgeCustom", off: "99", money: null },
  { k: "value", min: "minVal", max: "maxVal", custom: "maxValCustom", off: "999999999", money: "value" },
  { k: "wage", min: "minWage", max: "maxWage", custom: "maxWageCustom", off: "999999999", money: "wage" },
  { k: "clause", max: "maxClause", off: "", money: "value" },
];
const el = (k, side) => document.getElementById(`r-${k}-${side}`);
const show = (f, v) => { if (v === null) return ""; const n = f.money ? v * M.fator(f.money) : v; return M.num(Math.round(n)); };
function readMax(f) {
  const s = els[f.max]; if (!s || s.value === f.off) return null;
  const v = s.value === "__custom__" ? els[f.custom]?.value : s.value;
  return v === "" || v == null ? null : Number(v);
}
export function syncFaixas() {
  for (const f of F) {
    const a = f.min && el(f.k, "min"), b = el(f.k, "max");
    if (a && a !== document.activeElement) { a.value = els[f.min].value === "" ? "" : show(f, Number(els[f.min].value)); a.removeAttribute("aria-invalid"); }
    if (b && b !== document.activeElement) { b.value = show(f, readMax(f)); b.removeAttribute("aria-invalid"); }
  }
}
export function setupFaixas(refresh) {
  for (const id of ["lbl-range-val", "lbl-range-wage", "lbl-clause"]) {
    const n = document.getElementById(id); if (n) n.dataset.unit = id === "lbl-range-wage" ? `${M.simbolo()} ${M.sufixo()}` : M.simbolo();
  }
  for (const f of F) for (const side of ["min", "max"]) {
    const i = el(f.k, side); if (!i) continue; let t;
    const apply = () => {
      const typed = M.ler(i.value), bad = Number.isNaN(typed) || (!f.money && typed !== null && (!Number.isInteger(typed) || typed > 60));
      i.toggleAttribute("aria-invalid", bad); if (bad) { i.setAttribute("aria-invalid", "true"); return; }
      const v = typed === null ? null : f.money ? typed / M.fator(f.money) : typed;
      if (side === "min") els[f.min].value = v === null ? "" : String(v);
      else if (v === null) els[f.max].value = f.off;
      else if (f.custom) { els[f.max].value = "__custom__"; els[f.custom].value = String(v); }
      else { let o = els[f.max].querySelector("[data-livre]"); if (!o) { o = new Option(); o.dataset.livre = "1"; els[f.max].append(o); } o.value = String(v); els[f.max].value = o.value; }
      refresh();
    };
    i.addEventListener("input", () => { clearTimeout(t); t = setTimeout(apply, 300); });
    i.addEventListener("blur", () => { clearTimeout(t); apply(); if (i.getAttribute("aria-invalid") !== "true") syncFaixas(); });
    i.addEventListener("keydown", e => { if (e.key === "Enter") i.blur(); });
  }
}
