// Botao "Meu orcamento" da busca: aplica o salario que cabe hoje, ou o que cabe no lugar de alguem do elenco.
(async () => {
  const L = window.L, M = window.Moeda, bt = document.getElementById("btn-my-league"); if (!bt) return;
  const get = async (u) => { const r = await fetch(u, { cache: "no-store" }); if (!r.ok) throw new Error(u); return r.json(); };
  let D; try { D = await get(`/seasons/${(await get("/seasons/index.json")).latest_season}/data/time.json`); } catch { return; }
  const F = D.contratos || {}; if (F.livre == null) return;
  const sal = (v) => M.fmt(v, "wage") + L(M.cfg.periodo === "mes" ? "/mês" : "/sem.", M.cfg.periodo === "mes" ? "/month" : "/wk"), s = document.createElement("select"), lb = document.createElement("label"), sp = document.createElement("span"), livre = Math.max(0, F.livre);
  lb.className = "field inline-field"; lb.dataset.pronto = "1"; sp.textContent = L("Meu orçamento", "My budget"); lb.append(sp, s);
  s.append(new Option(L("Escolha", "Choose"), ""), new Option(L(`Só o que sobra hoje: ${sal(livre)}`, `Only what is spare today: ${sal(livre)}`), String(livre)));
  const g = document.createElement("optgroup"); g.label = L("No lugar de", "Replacing");
  for (const p of D.elenco.filter((p) => p.salario).sort((a, b) => a.nome.localeCompare(b.nome, L("pt-BR", "en")))) g.append(new Option(`${p.nome}: ${sal(p.salario + livre)}`, String(p.salario + livre)));
  s.append(g); lb.title = L(`Salário livre no último mês fechado: ${sal(F.livre)}. Verba de transferência: ${M.fmt(F.verba || 0)}.`, `Spare wages in the last closed month: ${sal(F.livre)}. Transfer budget: ${M.fmt(F.verba || 0)}.`);
  s.onchange = () => {
    if (s.value === "") return; const v = Number(s.value), w = document.getElementById("r-wage-max"), c = document.getElementById("f-contract"), ano = "lte:" + D.data.slice(0, 4);
    s.value = "";
    // Sem verba para comprar, so interessa quem fica sem contrato este ano ou ja esta sem clube.
    if (!(F.verba > 0) && [...c.options].some((o) => o.value === ano)) { c.value = ano; c.dispatchEvent(new Event("change", { bubbles: true })); }
    w.value = M.num(Math.floor(v * M.fator("wage"))); w.dispatchEvent(new Event("input", { bubbles: true }));
  };
  s.style.inlineSize = "150px"; bt.after(lb);
})();
