<div align="center">

# Moneyball Scout para Football Manager 27

**Descubra quem pode substituir o seu melhor jogador, dentro do seu orçamento.**<br>
Um painel gratuito e de código aberto para observar jogadores e planejar o elenco no Mac. Ele lê o seu save: sem mods, sem ler a memória do jogo e sem nuvem.

[Instalar](#instalar) · [O que ele faz](#o-que-ele-faz) · [Como escolhe](#como-ele-escolhe-um-substituto) · [Dúvidas](#dúvidas) · [English](README.md)

<img src="docs/images/demo.gif" alt="Moneyball Scout mostrando time, vagas, contratos, substitutos, busca e gráfico" width="900">

</div>

## Instalar

Você precisa de um Mac com o Football Manager 27 e do [Python 3.12 ou mais novo](https://www.python.org/downloads/).

```bash
git clone https://github.com/murilonavesb/fm27-moneyball-scout.git
cd fm27-moneyball-scout
./start.command
```

Na primeira vez, ele prepara tudo dentro da pasta, abre o painel no navegador e lê o seu último save. Depois, basta dar dois cliques em `start.command`.

Salvou de novo no FM? Clique em **Atualizar save**. Um save de 235 MB leva cerca de 45 segundos em um M3 Pro.

Se baixou o ZIP em vez de usar o git, abra o Terminal, digite `bash ` (com o espaço), arraste o `start.command` para a janela e aperte Return.

## O que ele faz

- **Substitutos para cada jogador:** três que jogam parecido e duas promessas, dentro do seu dinheiro, com link para a busca já filtrada.
- **Contratos e folha:** quem renovar, por quanto tempo, quem cobre a vaga e quanto sobra de verdade, contando quem ainda vai chegar.
- **Vagas e trocas:** nota de cada jogador em cada vaga da sua tática, com e sem a bola, e trocas que funcionam juntas.
- **Instruções da equipe:** o que manter, o que testar, quem ajuda e o que você perde.
- **Base:** quem subir, quem descer e por quê.
- **Treino e evolução:** foco individual sugerido, quem ainda pode crescer, mentoria e progresso ao longo do tempo.
- **Busca no mundo todo:** filtros por estatística a cada 90 minutos, atributos, salário, contrato, nível e potencial, com gráficos e exportação.
- **Português e inglês**, valores em real ou libra, por semana ou por mês.

## Como ele escolhe um substituto

1. **Características primeiro:** três estatísticas principais da posição e as duas outras em que o seu jogador mais se destaca.
2. **Um mínimo em cada uma**, perto do que ele faz, afrouxado por igual até sobrar gente para escolher.
3. **O seu dinheiro:** o salário dele mais metade do que sobra. Sem verba, só entram contratos que acabam em até oito meses.
4. **A liga pesa, mas não filtra:** quem vem de liga mais fraca perde pontos.

Não há IA nem caixa-preta: é conta, e está toda no [código](scouting/build_moneyball.py).

## Dúvidas

**É seguro para o meu save?** Sim. Ele lê uma cópia instantânea e nunca grava no save.

**Precisa de BepInEx, skin ou editor?** Não.

**Meus dados saem do computador?** Não. Tudo roda em `127.0.0.1`, sem conta e sem telemetria.

**Todas as ligas aparecem como "Other".** O painel não achou os arquivos do jogo. Defina `FM27_INSTALL_DIR` com a pasta que contém o `fm.app` e atualize.

**O que acontece quando vira a temporada?** A que acabou continua no seletor de temporada. Até o jogador fazer 450 minutos na nova, aparecem os números da passada, marcados com o ano.

**E se eu não quiser ver o potencial?** Desmarque **Mostrar nível e potencial**, que também desliga o filtro de atributos. As recomendações continuam usando esses dados.

**Funciona no Windows?** Ainda não. Só foi testado em Mac com Apple silicon. [Ajuda é bem-vinda](CONTRIBUTING.md).

## Participe

Achou um erro ou teve uma ideia? [Abra uma issue](https://github.com/murilonavesb/fm27-moneyball-scout/issues/new/choose), em português mesmo. Se o painel ajudou você a achar uma pechincha, uma estrela ajuda outros treinadores a encontrar o projeto.

## Créditos e licença

Feito a partir do [fm27-moneyball-mac](https://github.com/chilliesdev/fm27-moneyball-mac), de **Matthew Kayode**, e do leitor de saves [fmsave](https://github.com/rhiever/fmsave). Licença [MIT](LICENSE). Projeto de fã, sem ligação com a Sports Interactive ou a SEGA.
