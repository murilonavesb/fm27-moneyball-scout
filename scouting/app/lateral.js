// Menu lateral das paginas Meu time e Meu elenco.
const EN = (localStorage.getItem("moneyball_idioma") || (/^pt/i.test(navigator.language) ? "pt" : "en")) === "en";
document.documentElement.lang = EN ? "en" : "pt-BR";
window.L = (pt, en) => (EN ? en : pt);
document.querySelectorAll("[data-en]").forEach(e => { if (EN) e.textContent = e.dataset.en; });
(async () => {
const ic = d => `<svg class="ico" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
const aqui = location.pathname, lk = (h, t, i = "") => `<a class="side-link" href="${h}"${h === aqui ? ' aria-current="page"' : ""}>${i}<span>${t}</span></a>`;
// Os observados abrem na pagina de busca; a contagem vem do mesmo lugar que ela usa.
let nObs = 0; try { nObs = Object.keys(JSON.parse(localStorage.getItem("fm27_moneyball_shortlist_v1") || "{}") || {}).length; } catch { /* lista ilegivel conta como vazia */ }
const P = [["ST",L("Atacante","Striker")],["W",L("Ponta","Winger")],["AM",L("Meia ofensivo","Attacking midfielder")],["CM",L("Meio-campo","Central midfielder")],["DM",L("Volante","Defensive midfielder")],["FB_WB",L("Lateral","Full-back / wing-back")],["CB",L("Zagueiro","Centre-back")],["GK",L("Goleiro","Goalkeeper")]];
document.getElementById("lateral").innerHTML = `<div class="brand"><img class="crest" id="escudo" src="/api/img/club/?name=FM" alt="" width="40" height="40"><div><h1 id="clube">${L("Meu clube","My club")}</h1><p class="subtitle" id="data"></p></div></div>
<nav class="side-nav" aria-label="${L("Meu clube","My club")}">${lk("/time.html",L("Meu time","My team"),ic('<rect x="4" y="3" width="16" height="18" rx="1.5"/><path d="M4 12h16"/><circle cx="12" cy="12" r="2.6"/>'))}${lk("/elenco.html",L("Meu elenco","My squad"),ic('<circle cx="9" cy="8" r="3.2"/><path d="M3.5 19c.6-3.4 2.7-5 5.5-5s4.9 1.6 5.5 5M16 5.2a3 3 0 0 1 0 5.6M17.500 14.300c1.700.7 2.700 2.200 3 4.700"/>'))}<a class="side-link" href="/?observados=1">${ic('<path d="m12 4 2.500 5.100 5.600.8-4 3.900.9 5.600-5-2.600-5 2.600.9-5.600-4-3.900 5.600-.8z"/>')}<span>${L("Observados","Shortlist")}</span><span class="tab-count">${nObs}</span></a></nav>
<p class="side-title">${L("Buscar reforços","Find players")}</p><nav class="side-nav" aria-label="${L("Buscar reforços","Find players")}">${P.map(([k, n]) => lk("/?pos=" + k, n)).join("")}</nav>
<div class="side-foot"><label class="top-select"><span>${L("Idioma","Language")}</span><select id="top-lang"><option value="pt">Português</option><option value="en">English</option></select></label></div><button type="button" class="btn secondary" id="atualizar" disabled>${L("Atualizar save","Refresh Save")}</button><p class="frescor frescor-velho" id="erro-save" role="alert" hidden></p><div id="frescor" class="frescor" hidden></div>`;
const lg = document.getElementById("top-lang"); lg.value = EN ? "en" : "pt"; lg.onchange = () => { localStorage.setItem("moneyball_idioma", lg.value); location.reload(); };
window.Nivel?.botao(document.querySelector("#lateral .side-foot"));
window.Dados = (async () => {
  const get = async u => { const r = await fetch(u, { cache: "no-store" }); if (!r.ok) throw new Error(u); return r.json(); };
  const i = await get("/seasons/index.json"), s = i.seasons.find(x => x.season === i.latest_season), base = `/seasons/${i.latest_season}/data/`, m = await get(base + "meta.json");
  document.getElementById("clube").textContent = s.club_name; document.getElementById("data").textContent = EN ? s.in_game_date : s.in_game_date.split("-").reverse().join("/");
  document.getElementById("escudo").src = `/api/img/club/${m.club_img_id || s.club_uid}?name=${encodeURIComponent(s.club_short_name)}`;
  // Se o save foi lido em outra aba, esta pagina se recarrega sozinha (uma vez por leitura).
  const emDia = (st) => { const n = Number(st.seasons?.find((x) => x.season === i.latest_season)?.save_mtime), k = "moneyball_recarga"; if (st.building || !(n > Number(m.save_mtime) + 1) || sessionStorage.getItem(k) === String(n)) return st; sessionStorage.setItem(k, n); location.reload(); return st; };
  // A leitura roda no servidor. Esta pagina so acompanha, entao trocar de pagina nao a interrompe.
  const bt = document.getElementById("atualizar"), erro = document.getElementById("erro-save"), rotulo = bt.textContent;
  let seguindo = false;
  const falhou = (msg) => {
    erro.textContent = /If the game was saving/.test(msg)
      ? L("O FM está gravando o save agora. Espere terminar e clique de novo.", "FM is saving right now. Wait for it to finish and click again.")
      : L("Não consegui atualizar: ", "Could not refresh: ") + msg;
    erro.hidden = false;
  };
  const acompanhar = async (pedir) => {
    if (seguindo) return;
    seguindo = true; bt.disabled = true; erro.hidden = true;
    const ini = window.Leitura.ler() || Date.now(), conta = () => { bt.textContent = L("Lendo o save", "Reading save") + ` (${Math.round((Date.now() - ini) / 1000)} s)`; };
    conta(); const relogio = setInterval(conta, 500);
    try {
      let st = await pedir();
      while (st.building) {
        if (Date.now() - ini > 900000) throw new Error(L("a leitura demorou demais", "it took too long"));
        await new Promise((ok) => setTimeout(ok, 1000)); st = await get("/api/status");
      }
      window.Leitura.limpar();
      if (st.last_error) throw new Error(st.last_error);
      location.reload();
    } catch (e) {
      falhou(e.message); bt.disabled = false; bt.textContent = rotulo;
    } finally { clearInterval(relogio); seguindo = false; }
  };
  const situacao = () => get("/api/status").then((st) => {
    if (st.building) acompanhar(async () => st);
    // A leitura pedida em outra pagina falhou antes de esta abrir: o aviso aparece aqui.
    else if (!seguindo && window.Leitura.ler()) { window.Leitura.limpar(); if (st.last_error) falhou(st.last_error); }
    return st;
  }).then(emDia).then((st) => window.Frescor?.mostrar(document.getElementById("frescor"), m, st)).catch(() => {});
  bt.disabled = false;
  situacao(); window.addEventListener("focus", situacao);
  setInterval(() => { if (!document.hidden) situacao(); }, 30000);
  // Le o save de novo e recarrega a pagina com os dados novos.
  bt.onclick = () => {
    window.Leitura.limpar();
    acompanhar(async () => {
      const resp = await fetch("/api/refresh", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ save_path: m.save_path }) });
      const st = await resp.json();
      if (!resp.ok || st.error) throw new Error(st.error || `HTTP ${resp.status}`);
      window.Leitura.marcar();
      return st;
    });
  };
  return { get, base, meta: m };
})();
})();
