// Traduz os textos fixos da tela. Nao altera dados nem calculos.
(() => {
const lang = localStorage.getItem("moneyball_idioma") || (/^pt/i.test(navigator.language) ? "pt" : "en");
const sel = document.getElementById("top-lang");
if (sel) { sel.value = lang; sel.addEventListener("change", () => { localStorage.setItem("moneyball_idioma", sel.value); location.reload(); }); }
document.documentElement.lang = lang === "pt" ? "pt-BR" : "en";
if (lang !== "pt") return;
const T = {}; const add = s => s.trim().split("\n").forEach(l => { const i = l.indexOf("="); T[l.slice(0, i).trim()] = l.slice(i + 1).trim(); });
add(`
Season=Temporada
Language=Idioma
My squad=Meu elenco
Undisclosed=Não informado
Clinical Striker=Matador
Shot Quality vs Volume=Qualidade x quantidade de chutes
Link Play vs Aerials=Jogo de apoio x jogo aéreo
Finishing Overperformance=Gols acima do esperado
Weighted Percentile (0–100)=Comparação com os outros (0 a 100)
Weighted Z-Score (0–100 scaled)=Distância da média (0 a 100)
Weighted Min-Max (0–100)=Do pior ao melhor (0 a 100)
Position Defaults=Principais da posição
Adj Def Actions / 90=Ações defensivas ajustadas / 90
Adj np-xG+xA / 90=xG sem pênalti + xA ajustado / 90
Aerials Att / 90=Disputas pelo alto / 90
Age-Peer Score=Nota entre jogadores da mesma idade
Assists vs xA / 90=Assistências x esperadas / 90
Availability & Consistency=Lesões e regularidade
Available Mins %=% dos minutos possíveis
Away Rating=Nota média fora de casa
Box Shot %=% de chutes dentro da área
Career Injuries=Lesões na carreira
Career Seasons=Temporadas na carreira
Clause Discount %=% de desconto da multa
Clean Tackle %=% de desarmes sem falta
Club Est Poss %=% de posse do clube (estimada)
Club PPG=Pontos por jogo do clube
Club Tenure (Yrs)=Anos no clube
Cont np-xG+xA / 90=xG sem pênalti + xA continental / 90
Context & Value=Contexto e custo
Continental Mins=Minutos em torneio continental
Continental Rating=Nota em torneio continental
Cross %=% de cruzamentos certos
Crosses Att / 90=Cruzamentos tentados / 90
Crosses Cmp / 90=Cruzamentos certos, com bola parada / 90
Def Actions / 90=Ações defensivas / 90
Finishing vs xG / 90=Gols acima do esperado / 90
Fouls Made / 90=Faltas cometidas / 90
Fouls Won / 90=Faltas sofridas / 90
Free Kick Shots / 90=Chutes de falta / 90
GK Catch %=% de bolas agarradas
Headers Lost / 90=Disputas pelo alto perdidas / 90
Injuries (12m)=Lesões em 12 meses
Intl Mins=Minutos pela seleção
Intl Rating=Nota pela seleção
Key Headers / 90=Cabeceios decisivos / 90
Key Tackles / 90=Desarmes decisivos / 90
League Avg Rep=Reputação média da liga
Major/Mod Injuries=Lesões graves ou moderadas
Match Injuries=Lesões em jogo
Mins / App=Minutos por jogo
Net Fouls / 90=Saldo de faltas / 90
Net Poss / 90=Saldo de posse / 90
OP Cross %=% de cruzamentos certos, bola rolando
OP Cross Share %=% dos cruzamentos com bola rolando
OP Crosses Att / 90=Cruzamentos tentados, bola rolando / 90
OP Key Pass %=% de passes decisivos com bola rolando
Offsides / 90=Impedimentos / 90
Other=Outros
PAdj Def Actions / 90=Ações defensivas pela posse / 90
PAdj Interceptions / 90=Interceptações pela posse / 90
PAdj Tackles / 90=Desarmes pela posse / 90
Passes Att / 90=Passes tentados / 90
Penalties Scored / 90=Pênaltis convertidos / 90
Penalties Taken / 90=Pênaltis cobrados / 90
Penalty %=% de pênaltis convertidos
Player of the Match / 90=Melhor em campo / 90
Poss Retention %=% de posse mantida
Pressure %=% de pressões certas
Pressures Att / 90=Pressões tentadas / 90
Prog Pass Share %=% de passes para a frente
Proj Avg Rating=Nota média projetada
Proj League Δ=Diferença na projeção
Proj np-xG+xA / 90=xG sem pênalti + xA projetado / 90
Rating Volatility=Oscilação da nota
Red Cards / 90=Cartões vermelhos / 90
Saves Held / 90=Defesas seguras / 90
Saves Parried / 90=Defesas rebatidas / 90
Saves Tipped / 90=Defesas desviadas / 90
Shot Accuracy %=% de chutes no gol
Shots Blocked / 90=Chutes bloqueados / 90
Shots Faced / 90=Chutes no gol sofridos / 90
Shots Outside Box / 90=Chutes de fora da área / 90
Start %=% de jogos como titular
Step-Up Splits=Seleção e torneio continental
Strength-Adj Score=Nota ajustada pela força da liga
Tackles Att / 90=Desarmes tentados / 90
Team Goal Share %=% dos gols do time
Team np-xG Share %=% do xG do time
Team xA Share %=% do xA do time
Training Injuries=Lesões em treino
Value Efficiency=Nota pelo valor de mercado
Wage Efficiency=Nota pelo salário
Within-League Score=Nota dentro da própria liga
Yellow Cards / 90=Cartões amarelos / 90
np-xG + xA / 90=xG sem pênalti + xA / 90
np-xG / Shot=xG sem pênalti por chute
xA / Key Pass=xA por passe decisivo
xG Prev / SoT=Gols evitados por chute no gol
Select for comparison=Marcar para comparar
Add to shortlist=Pôr em Observados
Remove from shortlist=Tirar de Observados
Unavailable=Sem dado
Percentile unavailable=Sem comparação
Expiring soon=Contrato acabando
Below transfer value=Abaixo do valor de mercado
Partial Quick-ME (untracked stats omitted from role score)=Estatísticas parciais: parte dos jogos foi só simulada
Projection unavailable (Free Agent)=Sem projeção: jogador livre
Projection unavailable (Reserves / youth tier)=Sem projeção: joga na base ou no time B
Projection unavailable (missing league tier reputation)=Sem projeção: falta a reputação da liga
Sort table by Projected League Score instead of raw Role Score=Ordena por quanto o jogador renderia na sua liga
Toggle percentile badges in metric cells=Mostra ou esconde a comparação de 0 a 100 ao lado de cada número
Expand table height to reduce nested scrolling=Deixa a tabela mais alta
Clear comparison selection=Limpa a comparação
Select FM27 save file=Escolher o save
Select archived season=Escolher a temporada
Keyboard shortcuts (?)=Atalhos do teclado (?)
Toggle light/dark theme=Tema claro ou escuro
Saved scouting views=Visões salvas
Save current filters and axes as a new view=Salva os filtros atuais como visão
Rename selected view=Renomeia a visão
Delete selected view=Apaga a visão
Reset scatter plot zoom=Volta o zoom do gráfico
Swap X and Y axes=Troca os eixos
Rebuild scouting data from selected FM27 save=Lê de novo o save escolhido
Newer FM27 save detected on disk — click to refresh=Há um save mais novo: clique para atualizar
Statistics=Estatísticas
Attributes=Atributos
From 1 to 20, as in FM. They only filter the list; scores still come from stats. To include players with little game time, set Min Mins to All=De 1 a 20, como no FM. Eles só filtram a lista; as notas continuam vindo das estatísticas. Para incluir quem jogou pouco, ponha Minutos mínimos em Todos
Each filter hides whoever is below or above the value you type=Cada filtro esconde quem fica abaixo ou acima do valor que você digitar
Non-pen Goals / 90=Gols sem pênalti / 90
Penalty xG / 90=xG de pênalti / 90
My team=Meu time
Currency and rate=Moeda e câmbio
Max=Máx.
Age=Idade
Wage=Salário
Transfer Value=Valor de mercado
Max Release Clause=Multa máxima
Type any amount: 150 mil, 1,5 mi or 150000=Digite como quiser: 150 mil, 1,5 mi ou 150000
Any reputation=Qualquer
2,000+=2.000+
2,500+=2.500+
3,000+=3.000+
3,500+=3.500+
Add to Shortlist=Observar
Remove from Shortlist=Deixar de observar
+ Add=+ Incluir
Home-Grown=Formado em
Height=Altura
Natural Positions=Posições naturais
Weekly Wage=Salário semanal
Contract Ends=Fim do contrato
Club Option=Opção do clube
Optional Extension=Renovação opcional
Joined Club=Chegou ao clube
Club Context=Situação do clube
Search player in position...=Buscar jogador da posição...
Model calibration=Detalhes do cálculo
Small Step Up=Liga um pouco mais forte
Partial Quick-ME:=Dados incompletos:
Tracking stats unavailable for this club — shown as — and omitted from role score.=Faltam estatísticas deste clube. Elas aparecem como — e não entram na nota.
Headers Won=Cabeceios ganhos
Pass %=% de passes certos
Prog Passes=Passes para a frente
Poss Won=Bolas recuperadas
Blocks=Bloqueios
Clearances=Cortes
Interceptions=Interceptações
Tackles=Desarmes
Find players=Buscar reforços
Preferences=Preferências
Score settings=Como a nota é calculada
List=Lista
Chart=Gráfico
Where they play=Onde joga
Profile=Perfil
Cost & contract=Custo e contrato
Brazil (Other)=Brasil (demais divisões)
All players=Todos os jogadores
My League=Minha liga
Target Pool=Outros jogadores
Shortlisted=Observados
Avg=Média
Elite Quadrant=Melhores nos dois
Save=Save
Refresh Save=Atualizar save
Shortlist (=Observados (
Shortlist=Observados
Keyboard Shortcuts=Atalhos de teclado
Close=Fechar
Focus search box=Ir para a busca
Open shortcuts help=Abrir esta ajuda
Prev / Next player in profile=Jogador anterior / próximo
Multi-column table sort=Ordenar por várias colunas
Close active popover or dialog=Fechar a janela aberta
Switch to dark theme=Usar tema escuro
Switch to light theme=Usar tema claro
Refreshing save in background...=Lendo o save...
No Scouting Dataset Built Yet=Nenhum save processado ainda
Build Initial Dataset=Processar o save
ST=Atacante
W / Wide=Ponta
AM=Meia ofensivo
CM=Meio-campo
DM=Volante
FB / WB=Lateral
CB=Zagueiro
GK=Goleiro
Strikers=Atacantes
Wingers / Wide=Pontas
Attacking Midfielders=Meias ofensivos
Central Midfielders=Meio-campistas
Defensive Midfielders=Volantes
Full-Backs / Wing-Backs=Laterais
Centre-Backs=Zagueiros
Goalkeepers=Goleiros
Filters=Filtros
Relax Default Caps=Liberar limites padrão
Restore Last View=Voltar à última visão
View=Visão
— Saved Views —=— Visões salvas —
Manage Views=Salvar / gerenciar visões
Manage saved views=Gerenciar visões salvas
View Name=Nome da visão
View name (optional)=Nome da visão (opcional)
Save New=Salvar nova
Update=Atualizar
Rename=Renomear
Delete=Apagar
Role Score=Nota da função
Overall Moneyball Score=Nota geral
Customize=Personalizar
Benchmark Player=Jogador de referência
None=Nenhum
Target League=Projetar para a liga
Dynamic pool percentiles=Comparar só com os filtrados
Age-peer scoring=Comparar com a mesma idade
Shrink low-min rates=Corrigir quem jogou pouco
Include managed club=Incluir meu clube
Search=Buscar
Name, club, pos, league, nation...=Nome, clube, posição, liga, país...
Leagues=Ligas
All Leagues=Todas as ligas
All leagues=Todas as ligas
Search leagues...=Buscar liga...
Matching players=Jogadores encontrados
Clear=Limpar
Done=Pronto
Clubs=Clubes
All Clubs=Todos os clubes
Search clubs...=Buscar clube...
Show More=Mostrar mais
Positions=Posições
All Positions=Todas as posições
Matches any selected=Qualquer uma das marcadas
Nationality=Nacionalidade
All Nationalities=Todas as nacionalidades
Search nationalities...=Buscar país...
Multi-select=Pode marcar várias
Preferred Foot=Pé preferido
Any Foot=Qualquer pé
Left=Esquerdo
Right=Direito
Both=Os dois
Status=Situação
Any Status=Qualquer situação
Expiring Soon=Contrato acabando
On Loan=Emprestado
Last season=Temporada passada
Not On Loan=Não emprestado
Free Agent=Sem clube
Release Clause=Multa rescisória
Low Injury Risk=Baixo risco de lesão
High Injury Risk=Alto risco de lesão
Traits=Características
Any Trait=Qualquer característica
Search traits...=Buscar característica...
Min Minutes=Minutos mínimos
All Mins=Todos
900+ (Recommended)=900+ (recomendado)
Age (Min – Max)=Idade (mín. – máx.)
Min=Mín.
Any=Qualquer
Custom…=Outro valor…
Transfer Value (£)=Valor de mercado (£)
Weekly Wage (£)=Salário semanal (£)
Contract Expiry=Fim do contrato
Any Contract=Qualquer contrato
Max Release Clause (£)=Multa máxima (£)
Any Clause=Qualquer multa
Max Injuries (12m)=Máx. de lesões (12 meses)
Any Injuries=Qualquer número
Chance of coming=Chance de vir
Any chance=Qualquer chance
Good only=Só boa
Good or fair=Boa ou média
Low chance=Baixa
Fair chance=Média
Good chance=Boa
Good chance of coming=Chance de vir: boa
Fair or good chance of coming=Chance de vir: boa ou média
Estimate from reputation: his, his club's and your squad's=Estimativa pela reputação dele, do clube dele e do seu elenco
Compares the player's reputation, and his club's, with your squad. It is an estimate and never changes scores or suggestions=Compara a reputação do jogador e do clube dele com a do seu elenco. É uma estimativa e não muda notas nem sugestões
Fixed Height=Altura normal
0 (None in 12m)=0 (nenhuma em 12 meses)
Min Club Reputation=Reputação mínima do clube
Unavailable in this dataset=Indisponível neste save
Clear Filters=Limpar filtros
Scatter Plot=Gráfico
Per-90 Scatter Plot=Gráfico por 90 minutos
Loading dataset...=Carregando...
Reset Zoom=Desfazer zoom
Export PNG=Salvar imagem
Preset=Modelo pronto
Custom Axes=Eixos à escolha
X Axis=Eixo X
Y Axis=Eixo Y
⇄ Swap=⇄ Trocar
Click dot for profile · Click legend to toggle · Box Zoom or Ctrl + scroll=Clique num ponto para abrir o jogador · clique na legenda para ocultar · Ctrl + rolagem para zoom
Hold Shift + click column headers for multi-column sort=Clique no título da coluna para ordenar; com Shift, ordena por várias
Compare (=Comparar (
Rank by Proj=Ordenar pela projeção
Hide %=Esconder %
Show %=Mostrar %
Expand Table=Ampliar tabela
Columns=Colunas
Export Filtered CSV=Exportar planilha
Loading scouting table…=Carregando tabela…
Squad Profiles=Perfis do elenco
Show More Players=Mostrar mais jogadores
Player=Jogador
Club=Clube
Age=Idade
Pos=Pos.
Nation=País
Foot=Pé
League=Liga
Mins=Min.
Value=Valor
Wage/wk=Salário/sem.
Contract=Contrato
Injury Risk=Risco de lesão
Proj League=Projeção na liga
‹ Prev=‹ Anterior
Next ›=Próximo ›
Copy Name=Copiar nome
Pin Compare=Fixar para comparar
League Translation=Projeção para outra liga
Player Profile=Perfil do jogador
Role Fit Breakdown=Encaixe por função
League Season Stats=Números na liga
Compare Player=Comparar jogador
Find Any Player=Buscar qualquer jogador
Per-90 Output & Percentiles=Números por 90 min e percentis
Season-by-Season Progression=Evolução por temporada
Customize Role Score=Personalizar nota
Reset to Role=Voltar ao padrão
Cancel=Cancelar
Apply & Done=Aplicar
Saved Shortlist=Jogadores observados
Clear Selection=Limpar seleção
Export Shortlist CSV=Exportar observados
Clear Shortlist=Apagar lista
Name, club, or note...=Nome, clube ou anotação...
Position=Posição
Sort by=Ordenar por
Recently Added=Adicionados por último
Recommendation=Recomendação
Current level=Nível hoje
Potential=Potencial
Stars=Estrelas
Transfer Value=Valor de mercado
Name=Nome
Summary=Resumo
Attacking=Ataque
Passing & Creation=Passe e criação
Defending & Aerial=Defesa e jogo aéreo
Physical=Físico
Goalkeeping=Goleiro
Avg Rating=Nota média do FM
Minutes=Minutos
Starts=Titular
Appearances=Jogos
Goals=Gols
Assists=Assistências
np-xG / 90=xG sem pênalti / 90
Goals / 90=Gols / 90
Assists / 90=Assistências / 90
Shots / 90=Finalizações / 90
Shots on Target / 90=Finalizações no alvo / 90
Conversion %=% de conversão
xG / Shot=xG por finalização
Key Passes / 90=Passes decisivos / 90
OP Key Passes / 90=Passes decisivos (bola rolando) / 90
Chances Created / 90=Chances criadas / 90
Passes Cmp / 90=Passes certos / 90
Pass %=% de passes certos
Prog Passes / 90=Passes para a frente / 90
OP Crosses / 90=Cruzamentos certos / 90
Dribbles / 90=Dribles / 90
Tackles / 90=Desarmes / 90
Tackle %=% de desarmes
Interceptions / 90=Interceptações / 90
Clearances / 90=Cortes / 90
Blocks / 90=Bloqueios / 90
Poss Won / 90=Bolas recuperadas / 90
Poss Lost / 90=Bolas perdidas / 90
Pressures / 90=Pressões / 90
Headers Won / 90=Cabeceios ganhos / 90
Headers Won %=% ganho pelo alto
Mistakes / 90=Erros / 90
Distance km / 90=Km corridos / 90
Sprints / 90=Piques / 90
xG Prevented / 90=Gols evitados / 90
Save %=% de defesas
Saves / 90=Defesas / 90
Goals Allowed / 90=Gols sofridos / 90
Clean Sheet %=% sem sofrer gol
Proj League Score=Nota projetada na liga
Finisher=Finalizador
Complete Forward=Atacante completo
Creator=Criador
Destroyer=Marcador
Deep Playmaker=Armador recuado
Stopper=Zagueiro de combate
Ball-Playing=Zagueiro construtor
Aerial % vs Progression=Jogo aéreo x passe para a frente
Headers Won vs Interceptions=Cabeceios x interceptações
Passing Accuracy vs Volume=Precisão x volume de passes
Progression vs Tackles=Passe para a frente x desarmes
Interceptions vs Tackle %=Interceptações x % de desarmes
Threat vs Creation=Perigo de gol x criação
Finishing vs xG=Gols x gols esperados
`);
const R = [
 [/^(.+) — Showing all ([\d.,]+) matching players$/, (m, p, n) => `${T[p] || p}: ${n} jogadores encontrados`],
 [/^Defaults: Mins ≥ (\d+) · Age ≤ (\d+) · Value ≤ (\S+) · Rep ≥ (\S+)$/, "Padrão: minutos ≥ $1 · idade ≤ $2 · valor ≤ $3 · reputação ≥ $4"],
 [/^([\d.,]+) targets? matched(?: \(incl\. (\d+) [^)]+\))?.*$/, (m, n, c) => `${n} jogadores no filtro${c ? `, ${c} do seu time` : ""}. Seu time aparece em laranja; quem não tem um dos dois números fica fora do gráfico.`],
 [/^Max (Age|Value|Wage): ≤ (.+)$/, (m, k, v) => ({ Age: "Idade", Value: "Valor", Wage: "Salário" })[k] + " até " + v],
 [/^Min (Age|Transfer Value|Weekly Wage): ≥ (.+)$/, (m, k, v) => ({ Age: "Idade", "Transfer Value": "Valor", "Weekly Wage": "Salário" })[k] + " a partir de " + v],
 [/^Active Role Score projected to (.+?)(?: \(Rep (\d+)\))?\.$/, (m, l, r) => `Quanto o jogador renderia em: ${tr(l) ?? l}${r ? ` (reputação ${r})` : ""}. O número ao lado é a diferença para a nota atual.`],
 [/^Projected in (.+?): ([\d.]+) \((.+?)\)(.*)$/, (m, l, n, d, h) => `Projeção em ${tr(l) ?? l}: ${n} (${d === "Same league" ? "mesma liga" : d.replace("vs current", "sobre a nota atual")})${h ? ". Força da liga estimada" : ""}`],
 [/^Proxy Tier.*$/, "Força da liga estimada"],
 [/^Partial Quick-ME.*$/, "Estatísticas parciais"],
 [/^On loan(?: from (.+))?$/, (m, c) => "Emprestado" + (c ? " pelo " + c : "")],
 [/^Defaults: Mins ≥ (\d+)$/, "Padrão: minutos ≥ $1"],
 [/^Expiring ≤ (\d+)$/, "Acaba até $1"],
 [/^(\d),(\d{3})\+ \(.+\)$/, "$1.$2+"],
 [/^(.+) \(Rep (\d+)\)$/, "$1 (reputação $2)"],
 [/^Clause: ≤ (.+)$/, "Multa até $1"],
 [/^Position: (.+)$/, "Posição: $1"],
 [/^League: (.+)$/, (m, l) => `Liga: ${tr(l) ?? l}`],
 [/^Min Mins: (\d+)\+$/, "Minutos: $1+"],
 [/^(Age|Value|Rep) Cap: Off.*$/, (m, k) => ({ Age: "Idade", Value: "Valor", Rep: "Reputação" })[k] + " sem limite"],
 [/^League Translation · (.+)$/, "Projeção para outra liga · $1"],
 [/^Score ([\d.]+) · (.+)$/, (m, n, r) => `Nota ${n} · ${r === "Overall" ? "geral" : T[r] ?? r}`],
 [/^Proj ([\d.]+ \(.+\))$/, "Projeção $1"],
 [/^Default age, value, and reputation caps cleared$/, "Limites de idade, valor e reputação liberados"],
 [/^(\d+) custom filters? active · Active caps: Mins ≥ (\d+)$/, "$1 filtros ativos · minutos ≥ $2"],
];
const D = window.__PT, P = Object.fromEntries(D.paises.split("|").map(l => l.split("=")));
const antes = { ...T }; add(D.textos); Object.assign(T, antes);
window.__descPt = Object.fromEntries(D.descricoes.trim().split("\n").map(l => { const i = l.indexOf("="); return [l.slice(0, i), l.slice(i + 1)]; }));
const X = s => tr(s) ?? s, S = s => s.replace(/[A-Z_]{1,5}/g, p => D.siglas[p] ?? p);
R.push(...D.regras(X, S));
const memo = new Map();
const busca = k => {
  if (Object.hasOwn(T, k)) return T[k]; if (Object.hasOwn(P, k)) return P[k];
  for (const [r, f] of R) if (r.test(k)) { const v = k.replace(r, f); if (v !== "null") return v.replace(/(^|[^\d.,])([+-]?\d+)\.(\d{1,2})(?![\d.])/g, "$1$2,$3"); }
  if (k.includes(" · ")) { const p = k.split(" · "), v = p.map(X); if (v.some((x, i) => x !== p[i])) return v.join(" · "); }
  const b = k.match(/^· (.+)$/) || k.match(/^(.+) ·$/); if (b) { const v = tr(b[1]); if (v !== null) return k.replace(b[1], () => v); }
  if (k.includes(", ") && k.length < 200) { const p = k.split(", "), v = p.map(x => T[x] ?? P[x]); if (v.every(x => x)) return v.join(", "); }
  return null; };
const tr = s => { const k = s.replace(/\s+/g, " ").trim(); if (!k || !/[A-Za-z\d]/.test(k)) return null;
  let v = memo.get(k); if (v === undefined) { v = busca(k); if (memo.size > 40000) memo.clear(); memo.set(k, v); }
  return v === null ? null : s.replace(s.trim(), () => v); };
// Nomes de jogador e de clube nunca sao traduzidos (ex.: jogador chamado Jordan).
const NOMES = ".player-link,.tab-club-name,#dialog-player-name,#club-title,.search-suggestions li>span,#list-clubs .opt-label,[data-nome]";
const text = n => { const p = n.parentElement; if (!p || p.closest("script,style,svg,input,textarea")) return;
  if (p.matches(NOMES) && !/^\s*(Free Agent|Unknown Club)\s*$/.test(n.data)) return;
  const cel = p.closest('.tabulator-cell[tabulator-field="positions"]');
  const v = cel ? S(n.data) : tr(n.data); if (v === null || v === n.data) return;
  if (p.tagName === "OPTION" && !p.hasAttribute("value")) p.value = p.text; n.data = v; };
const ATR = ["title", "aria-label", "placeholder"];
const dica = e => { for (const a of ATR) { const s = e.getAttribute?.(a); if (!s) continue; const v = tr(s); if (v !== null && v !== s) e.setAttribute(a, v); } if (e.tagName === "OPTGROUP") { const v = tr(e.label); if (v !== null && v !== e.label) e.label = v; } };
const walk = r => { if (r.nodeType === 3) return text(r); if (r.nodeType !== 1) return;
  const w = document.createTreeWalker(r, NodeFilter.SHOW_TEXT); const a = []; while (w.nextNode()) a.push(w.currentNode); a.forEach(text);
  dica(r); r.querySelectorAll("[title],[aria-label],[placeholder],optgroup").forEach(dica); };
window.__t = X;
walk(document.body);
new MutationObserver(l => l.forEach(m => m.type === "characterData" ? text(m.target) : m.type === "attributes" ? dica(m.target) : m.addedNodes.forEach(walk))).observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATR });
})();
