// Mostra e le dinheiro na moeda do jogador. O save guarda tudo em libras, salario por semana.
(() => {
const KEY = "moneyball_moeda", PT = (localStorage.getItem("moneyball_idioma") || (/^pt/i.test(navigator.language) ? "pt" : "en")) === "pt", BASE = { moeda: PT ? "BRL" : "GBP", periodo: "semana", taxa: 7.1, calibrada: false };
let cfg = { ...BASE };
try { cfg = { ...cfg, ...JSON.parse(localStorage.getItem(KEY) || "{}") }; } catch {}
if (!(cfg.taxa > 0)) cfg.taxa = BASE.taxa;
const en = () => document.documentElement.lang === "en";
const fator = tipo => (cfg.moeda === "GBP" ? 1 : cfg.taxa) * (tipo === "wage" && cfg.periodo === "mes" ? 52 / 12 : 1);
const simbolo = () => (cfg.moeda === "GBP" ? "£" : "R$");
const num = (v, d = 0) => v.toLocaleString(en() ? "en-GB" : "pt-BR", { maximumFractionDigits: d });
function fmt(v, tipo) {
  if (v === null || v === undefined || v === "" || !Number.isFinite(Number(v))) return "—";
  const n = Number(v) * fator(tipo), s = simbolo() + (cfg.moeda === "GBP" ? "" : " ");
  if (n >= 999500) return s + num(n / 1e6, 1) + (en() ? "M" : " mi");
  if (n >= 1e5) return s + num(n / 1e3) + (en() ? "k" : " mil");
  return s + num(n);
}
// Aceita "150 mil", "150k", "1,5 mi", "150.000", "R$ 150000". Devolve null se vazio e NaN se invalido.
function ler(txt) {
  let t = String(txt).toLowerCase().replace(/r\$|£|\s/g, ""); if (!t) return null;
  const m = t.match(/^([\d.,]+)(milhões|milhoes|milhão|milhao|mil|mi|m|k)?$/); if (!m) return NaN;
  let n = m[1]; n = /^\d{1,3}([.,]\d{3})+$/.test(n) ? n.replace(/[.,]/g, "") : n.replace(",", ".");
  const u = m[2]; return Number(n) * (!u ? 1 : u === "mil" || u === "k" ? 1e3 : 1e6);
}
// Numeros seguem o idioma escolhido no painel.
const original = Number.prototype.toLocaleString;
Number.prototype.toLocaleString = function (l, o) { return original.call(this, l ?? (en() ? "en-GB" : "pt-BR"), o); };
window.Moeda = { fmt, ler, fator, num, simbolo, get cfg() { return cfg; }, sufixo: () => (cfg.periodo === "mes" ? (en() ? "/month" : "/mês") : en() ? "/wk" : "/sem."),
  salvar(n) { cfg = { ...cfg, ...n }; localStorage.setItem(KEY, JSON.stringify(cfg)); } };
})();
