// Nivel atual e potencial em estrelas, na regua da liga do clube (3 = jogador do meio da liga).
window.Nivel = (() => {
  const CH = "moneyball_nivel";
  const en = () => (localStorage.getItem("moneyball_idioma") || (/^pt/i.test(navigator.language) ? "pt" : "en")) === "en";
  const L = (pt, e) => (en() ? e : pt);
  const ver = () => localStorage.getItem(CH) !== "0";
  // Na tela, de meia em meia estrela, de 0,5 a 5, como no FM.
  const meia = (v) => (v == null ? null : Math.max(0.5, Math.min(5, Math.round(v * 2) / 2)));
  const txt = (v) => (v == null ? "?" : meia(v).toLocaleString(en() ? "en-GB" : "pt-BR"));
  // O filtro usa as mesmas meias estrelas que aparecem na tela.
  const filtro = (chave, v) => (chave === "nivel" || chave === "potencial" ? meia(v) : v);
  function html(n, p) {
    if (n == null) return "—";
    const a = L(`${txt(n)} de 5 estrelas hoje, ${p == null ? "potencial desconhecido" : `potencial de ${txt(p)}`}`, `${txt(n)} of 5 stars now, ${p == null ? "unknown potential" : `potential ${txt(p)}`}`);
    return `<span class="estrelas" role="img" aria-label="${a}" title="${a}" data-nome style="--hoje:${meia(n) * 20}%;--teto:${Math.max(meia(n), meia(p ?? n)) * 20}%"></span>`;
  }
  // Interruptor: quem preferir jogar so com o olheiro esconde tudo.
  function botao(alvo) {
    if (!alvo) return;
    const l = document.createElement("label"), c = document.createElement("input"), s = document.createElement("span");
    l.className = "ver-nivel"; l.dataset.nome = ""; c.type = "checkbox"; c.checked = ver();
    s.textContent = L("Mostrar nível e potencial", "Show level and potential");
    l.title = L("São números que o FM esconde. Desligue para depender só do olheiro.", "FM hides these. Turn off to rely on your scouts only.");
    c.onchange = () => { localStorage.setItem(CH, c.checked ? "1" : "0"); location.reload(); };
    l.append(c, s); alvo.append(l);
  }
  return { ver, filtro, html, txt, meia, botao };
})();
