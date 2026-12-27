// De qual save vieram os dados, quando o FM salvou e quando o painel leu.
window.Frescor = (() => {
  const en = () => (localStorage.getItem("moneyball_idioma") || (/^pt/i.test(navigator.language) ? "pt" : "en")) === "en";
  const L = (pt, e) => (en() ? e : pt);
  const quando = (d) => {
    const loc = en() ? "en-GB" : "pt-BR";
    const hora = d.toLocaleTimeString(loc, { hour: "2-digit", minute: "2-digit" });
    const dia = (x) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime();
    const dif = Math.round((dia(new Date()) - dia(d)) / 864e5);
    const nome = dif === 0 ? L("hoje", "today") : dif === 1 ? L("ontem", "yesterday")
      : d.toLocaleDateString(loc, { day: "2-digit", month: "2-digit", year: "numeric" });
    return `${nome}, ${hora}`;
  };
  const semExt = (s) => String(s || "").normalize("NFC").replace(/\.fm$/i, "");
  // Um save conta como mais novo se for o mesmo arquivo regravado ou outro gravado depois.
  function maisNovo(meta, saves) {
    const depois = (saves || []).filter((s) => Number(s.mtime) > Number(meta.save_mtime) + 1);
    return depois.find((s) => s.path === meta.save_path) || depois.sort((a, b) => b.mtime - a.mtime)[0] || null;
  }
  function mostrar(alvo, meta, status) {
    if (!alvo) return;
    if (!meta?.save_mtime) { alvo.hidden = true; return; }
    const lido = (status?.seasons || []).find((s) => Math.abs(Number(s.save_mtime) - Number(meta.save_mtime)) < 1 && s.save_path === meta.save_path)?.updated_at;
    const novo = maisNovo(meta, status?.saves);
    const linhas = [[L("Dados de", "Data from"), semExt(meta.save_file), true],
      [L("Salvo no FM", "Saved in FM"), quando(new Date(meta.save_mtime * 1000))]];
    if (lido) linhas.push([L("Lido pelo painel", "Read by the panel"), quando(new Date(lido))]);
    const dl = document.createElement("dl");
    for (const [k, v, nome] of linhas) {
      const dt = document.createElement("dt"), dd = document.createElement("dd");
      dt.textContent = k; dd.textContent = v; if (nome) { dd.dataset.nome = ""; dd.title = v; }
      dl.append(dt, dd);
    }
    alvo.replaceChildren(dl);
    if (status?.saves?.length) {
      const p = document.createElement("p");
      p.className = novo ? "frescor-velho" : "frescor-ok";
      const h = novo && quando(new Date(novo.mtime * 1000));
      p.textContent = !novo ? L("Em dia com o último save", "Up to date with the latest save")
        : novo.path === meta.save_path ? L(`O FM salvou de novo: ${h}. Clique em Atualizar save.`, `FM saved again: ${h}. Click Refresh Save.`)
          : L(`Há um save mais novo: ${semExt(novo.name)}, ${h}.`, `There is a newer save: ${semExt(novo.name)}, ${h}.`);
      p.dataset.nome = "";
      alvo.append(p);
    }
    alvo.hidden = false;
  }
  return { mostrar };
})();
// Quando a leitura do save comecou. Fica guardado para o tempo continuar certo ao trocar de pagina.
window.Leitura = (() => {
  const K = "moneyball_leitura";
  const ler = () => { try { const n = Number(localStorage.getItem(K)); return n > 0 && Date.now() - n < 9e5 ? n : 0; } catch { return 0; } };
  const marcar = () => { try { localStorage.setItem(K, Date.now()); } catch { /* sem armazenamento, o tempo recomeca */ } };
  const limpar = () => { try { localStorage.removeItem(K); } catch { /* idem */ } };
  return { ler, marcar, limpar };
})();
