---
name: Verso
description: Estudo de inglês com música, em que cada letra acende no tempo medido na voz da gravação.
colors:
  # Papéis do tema ativo, preenchidos por 187 temas trocáveis (web/public/temas.json).
  # Os valores abaixo são os do tema padrão, serika dark, declarados em :root.
  bg: "#323437"
  main: "#e2b714"
  caret: "#e2b714"
  sub: "#646669"
  subAlt: "#2c2e31"
  text: "#d1d0c5"
  error: "#ca4754"
typography:
  brand:
    fontFamily: '"Lexend Deca", "Roboto Mono Variable", "Roboto Mono", monospace'
    fontSize: "2rem"
    fontWeight: 400
    lineHeight: 1
    letterSpacing: "-0.02em"
  display:
    fontFamily: '"Roboto Mono Variable", "Roboto Mono", monospace'
    fontSize: "clamp(1.5rem, 1rem + 1.4vw, 2.25rem)"
    fontWeight: 400
    lineHeight: 1.4
  headline:
    fontFamily: '"Roboto Mono Variable", "Roboto Mono", monospace'
    fontSize: "clamp(1.5rem, 1rem + 1.4vw, 2.25rem)"
    fontWeight: 400
    lineHeight: 1.3
  title:
    fontFamily: '"Roboto Mono Variable", "Roboto Mono", monospace'
    fontSize: "clamp(1.1rem, 1rem + 0.6vw, 1.5rem)"
    fontWeight: 400
    lineHeight: 1.5
  translation:
    fontFamily: '"Roboto Mono Variable", "Roboto Mono", monospace'
    fontSize: "clamp(1rem, 0.9rem + 0.4vw, 1.25rem)"
    fontWeight: 400
    lineHeight: 1.4
  body:
    fontFamily: '"Roboto Mono Variable", "Roboto Mono", monospace'
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: '"Roboto Mono Variable", "Roboto Mono", monospace'
    fontSize: "0.8rem"
    fontWeight: 400
    lineHeight: 1.5
  label-sm:
    fontFamily: '"Roboto Mono Variable", "Roboto Mono", monospace'
    fontSize: "0.75rem"
    fontWeight: 400
    lineHeight: 1.5
rounded:
  key: "0.25rem"
  panel: "0.5rem"
  dialog: "1rem"
  full: "50%"
spacing:
  xs: "0.25rem"
  sm: "0.75rem"
  md: "1rem"
  lg: "1.25rem"
  xl: "1.5rem"
  control-y: "0.55rem"
  page-block: "clamp(1rem, 3.5dvh, 2rem)"
  page-inline: "clamp(1rem, 5vw, 5rem)"
  column: "1000px"
components:
  drop-panel:
    backgroundColor: "{colors.subAlt}"
    textColor: "{colors.text}"
    typography: "{typography.title}"
    rounded: "{rounded.panel}"
    padding: "{spacing.xl}"
    height: "clamp(9rem, 28dvh, 15rem)"
  drop-panel-hover:
    textColor: "{colors.main}"
  drop-panel-dragging:
    backgroundColor: "{colors.main}"
    textColor: "{colors.bg}"
  field:
    backgroundColor: "{colors.subAlt}"
    textColor: "{colors.text}"
    typography: "{typography.body}"
    rounded: "{rounded.panel}"
    padding: "0.8rem 1rem"
  field-icon:
    textColor: "{colors.sub}"
  field-icon-focus:
    textColor: "{colors.text}"
  button:
    backgroundColor: "{colors.subAlt}"
    textColor: "{colors.text}"
    typography: "{typography.body}"
    rounded: "{rounded.panel}"
    padding: "0.55rem 1.25rem"
  button-hover:
    backgroundColor: "{colors.text}"
    textColor: "{colors.bg}"
  button-text:
    textColor: "{colors.sub}"
  button-text-hover:
    textColor: "{colors.text}"
  config-bar:
    backgroundColor: "{colors.subAlt}"
    textColor: "{colors.sub}"
    typography: "{typography.label}"
    rounded: "{rounded.panel}"
    padding: "0.55rem 1.25rem"
  config-option-hover:
    textColor: "{colors.text}"
  config-option-active:
    textColor: "{colors.main}"
  list:
    backgroundColor: "{colors.subAlt}"
    rounded: "{rounded.panel}"
  list-item:
    textColor: "{colors.sub}"
    padding: "0.7rem 1rem"
  list-item-hover:
    textColor: "{colors.text}"
  list-item-selected:
    backgroundColor: "{colors.text}"
    textColor: "{colors.bg}"
  key:
    backgroundColor: "{colors.sub}"
    textColor: "{colors.bg}"
    rounded: "{rounded.key}"
    padding: "0.1em 0.45em"
  letter-unsung:
    textColor: "{colors.sub}"
    typography: "{typography.display}"
  letter-sung:
    textColor: "{colors.text}"
    typography: "{typography.display}"
  caret:
    backgroundColor: "{colors.caret}"
    rounded: "{rounded.panel}"
    width: "0.09em"
    height: "1.2em"
  translation:
    textColor: "{colors.text}"
    typography: "{typography.translation}"
  palette:
    backgroundColor: "{colors.bg}"
    textColor: "{colors.text}"
    rounded: "{rounded.dialog}"
    width: "min(600px, calc(100vw - 2rem))"
  palette-row:
    textColor: "{colors.sub}"
    typography: "{typography.label-sm}"
    padding: "0.3rem 1rem"
  palette-row-selected:
    backgroundColor: "{colors.text}"
    textColor: "{colors.bg}"
  progress-track:
    backgroundColor: "{colors.subAlt}"
    rounded: "{rounded.panel}"
    height: "0.5rem"
  progress-fill:
    backgroundColor: "{colors.main}"
    rounded: "{rounded.panel}"
    width: "30%"
---

# Design System: Verso

## Overview

**Creative North Star: "O cantor digita"**

O mundo visual do Verso foi fixado pelo usuário em 2026-11-09: estilo e temas do Monkeytype, seguidos de propósito. Essa direção substituiu a anterior, chamada Sessão legendada, e não saiu de uma lista de opções, então uma tela nova entra neste mundo em vez de propor outro. O nome Verso e a marca são próprios, e a interface não mostra nome nem logotipo do site de referência.

A tela usa a forma de um teste de digitação e troca quem digita. Letras apagadas acendem uma a uma, o cursor anda no tempo medido na voz da gravação e, durante a reprodução, topo e rodapé somem até sobrar a frase. A densidade é baixa porque a pessoa olha de relance, por longos períodos, para a mesma música ouvida umas 10 vezes. O usuário pediu uma tela minimalista e amigável, confortável para longas sessões.

As cores são papéis. Sete variáveis CSS recebem os valores de 187 temas trocáveis, com serika dark como padrão, e nenhuma decisão deste documento vale para um tema só. A recusa visual confirmada é a tela de letras de streaming, com fundo colorido e letra rolando.

**Key Characteristics:**
- Sete papéis de cor trocados em tempo real; o CSS não tem outra cor literal além dos padrões em `:root` e de `transparent`.
- Roboto Mono em peso 400 em todo o texto; Lexend Deca só na palavra "verso".
- Profundidade tonal: painéis `subAlt` sobre `bg`, sem bordas e sem sombra projetada.
- Um cursor fino anda letra por letra, no tempo da voz.
- Modo foco: topo, rodapé e ponteiro somem enquanto a música toca.
- Uso guiado por teclado, com as teclas da tela atual no rodapé.

## Colors

Sete papéis preenchidos pelo tema ativo e sempre lidos por variável CSS. Os hex entre parênteses são os do serika dark, padrão declarado em `:root`; cada um dos 187 temas de `web/public/temas.json` traz seus próprios valores para os mesmos papéis.

### Primary
- **Destaque** (`main`, `--main-color`, padrão #e2b714): ícone da marca, opção ligada na barra de configuração, etapa atual do preparo, barra de progresso, chamada do painel de soltar sob o ponteiro, fundo desse painel durante o arraste, anel de foco e seleção de texto.
- **Cursor** (`caret`, `--caret-color`, padrão #e2b714): cursor da frase e cursor de digitação dos campos. Em 95 dos 187 temas ele difere de `main`, então segue como papel próprio mesmo onde os dois coincidem.

### Error
- **Erro** (`error`, `--error-color`, padrão #ca4754): aviso na tela de entrada e frase da tela de erro. Não aparece em nenhum outro lugar.

### Neutral
- **Fundo** (`bg`, `--bg-color`, padrão #323437): página e paleta de temas. Vira cor de texto sobre teclas e blocos invertidos. A meta `theme-color` acompanha este papel.
- **Superfície** (`subAlt`, `--sub-alt-color`, padrão #2c2e31): painéis, campos, botões, barra de configuração, listas, trilha do progresso e anel da paleta.
- **Apagado** (`sub`, `--sub-color`, padrão #646669): letras ainda não cantadas, rótulos em repouso, placeholder, dicas do rodapé, fundo das teclas, nota de trecho instrumental e barras de rolagem.
- **Texto** (`text`, `--text-color`, padrão #d1d0c5): letra já cantada, chamadas, frases de estado, texto digitado e fundo dos blocos invertidos. A tradução usa este papel a 72% de opacidade.

### Troca de tema

Cada tema é um registro com `nome` e os sete papéis em hex (`bg`, `main`, `caret`, `sub`, `subAlt`, `text`, `error`). Aplicar um tema grava as variáveis no elemento raiz e atualiza `theme-color`. O tema salvo em `localStorage` (`verso.tema`) volta por um script inline no `<head>`, antes da primeira pintura. Dos 187 temas, 60 têm fundo claro, e a interface precisa funcionar nas duas polaridades.

### Named Rules

**A Regra do Papel.** Toda cor aponta para uma das sete variáveis. Um hex novo no CSS quebra 186 temas de uma vez.

**A Regra da Inversão.** Item selecionado e botão sob o ponteiro ganham fundo `text` e letra `bg`. Entre os painéis, o fundo `main` fica reservado ao arraste de arquivo.

**A Regra do Apagado.** `sub` guarda o que ainda não aconteceu e o que pode ser ignorado sem perder o caminho. O que a pessoa precisa ler para seguir, como a chamada do painel e as frases de estado, vai em `text`.

## Typography

**Display Font:** Roboto Mono Variable (com `"Roboto Mono", monospace`)
**Body Font:** Roboto Mono Variable, a mesma família
**Brand Font:** Lexend Deca 400 (com Roboto Mono de reserva)

**Character:** A grade monoespaçada faz o cursor andar em passos regulares e dá à frase a aparência de um teste de digitação. A Lexend Deca, mais redonda, aparece uma vez, na marca.

### Hierarchy
- **Brand** (400, `2rem`, 1, `-0.02em`): a palavra "verso" no topo.
- **Display** (400, `clamp(1.5rem, 1rem + 1.4vw, 2.25rem)`, 1.4): a frase em inglês na sessão.
- **Headline** (400, mesmo tamanho, 1.3): frases de estado, título da música pronta e mensagem de erro.
- **Title** (400, `clamp(1.1rem, 1rem + 0.6vw, 1.5rem)`, 1.5): chamada do painel de soltar.
- **Translation** (400, `clamp(1rem, 0.9rem + 0.4vw, 1.25rem)`, 1.4): a tradução da frase.
- **Body** (400, `1rem`, 1.5): campos, botões, listas e texto de apoio.
- **Label** (400, `0.8rem`, 1.5): barra de configuração e etapas do preparo.
- **Label-sm** (400, `0.75rem`, 1.5): rodapé e lista de temas.

### Named Rules

**A Regra do Peso Único.** Todo texto usa peso 400, inclusive os títulos semânticos. A hierarquia vem de tamanho e cor.

**A Regra das Minúsculas.** Rótulos, botões, etapas e frases de estado ficam em minúsculas ("começar", "não é essa", "lendo o arquivo"). Mensagem de erro é frase completa, com maiúscula inicial e ponto ("Não achei essa música.").

## Layout

Página única em três faixas: topo e rodapé do tamanho do conteúdo, palco com o restante da altura. A margem é fluida (`clamp(1rem, 3.5dvh, 2rem)` no bloco e `clamp(1rem, 5vw, 5rem)` nas laterais) e a altura mínima é `100dvh`.

O topo põe a marca à esquerda e a barra de configuração centralizada logo abaixo. O palco centraliza uma coluna de até `1000px`, com itens alinhados à esquerda e `1rem` entre blocos. O rodapé centraliza as teclas da tela atual e põe o nome do tema à direita.

A frase começa sempre na mesma altura. A linha principal reserva duas linhas (2.8 vezes o tamanho da frase) e a secundária reserva `2.8em`, ou `4.2em` até `640px` de largura. Trocar a ordem troca o conteúdo dos dois blocos, que ficam sempre no mesmo lugar.

Com a música tocando, topo e rodapé vão a opacidade 0 e o ponteiro some, sem mexer no layout. O modo foco começa 4 s depois de iniciar a sessão e 2,5 s depois do último movimento do ponteiro. Pausar devolve tudo.

Até `640px` de largura, as linhas da lista de candidatos empilham música e artista. Com altura até `560px`, o painel de soltar cai para `6rem`. Em ponteiro grosso, as dicas clicáveis ganham `44px` e o atalho de temas sai do rodapé. Com movimento reduzido, transições e laços param, e o cursor salta de letra em letra.

## Elevation & Depth

O sistema é plano e a profundidade é tonal: `subAlt` sobre `bg`. Nenhum componente usa sombra projetada nem gradiente. A paleta de temas é a única camada que flutua, e se separa da página por um anel sem deslocamento nem desfoque. O fundo não escurece quando ela abre, porque a página inteira é a prévia do tema.

### Shadow Vocabulary
- **Anel da paleta** (`box-shadow: 0 0 0 0.2em var(--sub-alt-color)`): contorno da caixa de temas sobre a página.

### Named Rules

**A Regra do Plano.** Painéis ficam no plano da página, sem sombra e sem borda. Só a paleta de temas se destaca, e por um anel.

## Shapes

Cantos suavemente arredondados em três tamanhos: `0.25rem` nas teclas e no anel de foco, `0.5rem` (`--raio`) em painéis, campos, botões e barras, `1rem` na paleta de temas e na cápsula das amostras. Círculo só nas bolhas das amostras (`50%`). Nenhum componente tem borda.

Ícones são SVG traçados em `currentColor`, sem preenchimento: grade de 24, traço de 2.2, pontas e junções redondas e `1em` de lado. A nota do trecho instrumental é a exceção, preenchida em `sub`.

## Components

Mudanças de estado duram `125ms ease` (`--curva`), inclusive a troca de tema. O foco por teclado é um contorno `main` de `0.1em`, afastado `0.2em`.

### Buttons
- **Forma:** cantos de `0.5rem`, padding `0.55rem 1.25rem`.
- **Principal:** fundo `subAlt` e texto `text`, em minúsculas.
- **Hover / Foco:** sob o ponteiro inverte para fundo `text` e letra `bg`; no teclado recebe o contorno `main`.
- **Texto:** sem fundo, ícone e rótulo em `sub`, passando a `text` sob o ponteiro. É o formato do nome do tema no rodapé.

### Teclas de atalho
Pequenos blocos que dão ao rodapé a cara de teclado.
- **Estilo:** fundo `sub`, texto `bg`, cantos de `0.25rem`, padding `0.1em 0.45em` e `0.85em` do texto em volta.
- **Uso:** sempre no formato "tecla - ação", só no rodapé e só para a tela atual. Na sessão as dicas são clicáveis e passam a `text` sob o ponteiro.

### Cards / Containers
- **Cantos:** `0.5rem`.
- **Fundo:** `subAlt`.
- **Sombra e borda:** nenhuma.
- **Painel de soltar:** chamada centralizada em `text` com ícone de `2rem`, padding `1.5rem` e altura mínima `clamp(9rem, 28dvh, 15rem)`. Sob o ponteiro a chamada passa a `main`. Durante o arraste o painel inteiro fica `main` com letra `bg`, e o texto muda para "pode soltar".
- **Lista de candidatos:** linhas com padding `0.7rem 1rem`, música e artista nas pontas, em `sub`. Sob o ponteiro passam a `text`, e a selecionada inverte. As setas escolhem.
- **Lista de recentes:** a mesma lista, na tela de entrada, abaixo da busca, com até 5 músicas e o título "tocadas recentemente" em `sub`, a `0.8rem`. A música fica em `text` e o artista em `sub`. Sob o ponteiro ou com foco a linha inverte. Sem nenhuma música pronta, nada aparece. Com a lista na tela, o painel de soltar cai para altura mínima `clamp(6rem, 18dvh, 10rem)`.

### Inputs / Fields
- **Estilo:** fundo `subAlt`, cantos de `0.5rem`, sem borda, padding `0.8rem 1rem`, lupa e placeholder em `sub`, texto digitado em `text`.
- **Foco:** a lupa passa a `text`, e o cursor de digitação usa o papel `caret`.
- **Área de texto:** padding `1rem`, altura máxima `40dvh`, sem alça de redimensionar.

### Navigation
- **Barra de configuração:** cápsula `subAlt` centralizada sob a marca, em `0.8rem`, padding `0.55rem 1.25rem`. Opções em `sub`, `text` sob o ponteiro e `main` quando ligada. Aparece na entrada, na tela pronta e na sessão; nas outras telas continua ocupando o espaço, invisível.
- **Rodapé:** teclas da tela atual centralizadas em `0.75rem`, atalho de temas na linha seguinte e nome do tema à direita. Some junto com o topo no modo foco.

### Frase cantada
O momento que define o produto: a frase aparece apagada e acende no ritmo em que é cantada.
- **Letras:** cada caractere é uma unidade própria e cada palavra fica inteira na mesma linha. Apagada em `sub`, acesa em `text`, com transição de `60ms linear`.
- **Cursor:** barra vertical de `0.09em` por `1.2em` no papel `caret`, que desliza entre as letras em `90ms linear`. A primeira posição de cada frase é um salto sem animação. Com a música pausada, pisca em ciclos de `1s`.
- **Linha secundária:** abaixo da principal, a `0.75rem` de distância, menor e em `text` a 72%. A tecla `t` troca as línguas: a de cima é sempre grande, preenche e tem cursor. Em português, o tempo é estimado pelo ritmo do inglês cantado.
- **Linha sem confirmação no áudio:** preenche e tem cursor como as outras, com o tempo medido ou estimado. O cursor só some se a linha não tiver tempo nenhum.
- **Trecho instrumental:** a frase dá lugar a uma nota musical em `sub`.

### Paleta de temas
Caixa aberta por `ctrl + shift + p` ou pelo nome do tema no rodapé.
- **Forma:** largura `min(600px, calc(100vw - 2rem))`, altura até `min(708px, calc(100dvh - 12rem))`, `6rem` do topo, cantos de `1rem`, fundo `bg` e anel `subAlt`.
- **Busca:** campo sem fundo no alto, com lupa em `sub`.
- **Linhas:** `0.75rem`, em `sub`, com marca de confirmação no tema atual, nome com espaços e amostra à direita. A selecionada inverte.
- **Amostra:** cápsula no `bg` do tema listado com três bolhas de `0.75rem`, em `main`, `sub` e `text`. Essas cores são dados do tema, e por isso vêm inline.
- **Prévia:** ponteiro ou setas aplicam o tema à página na hora. `enter` ou clique confirmam e salvam; `esc` ou clique fora restauram o tema salvo.

### Preparo
- **Etapas:** a barra de configuração vira lista de letra, voz, palavras e tradução. Etapa futura em `sub`, atual em `main`, feita em `text`.
- **Frase de estado:** descreve o trabalho real ("separando a voz da música").
- **Barra:** trilha `subAlt` de `0.5rem`, com um trecho de 30% em `main` indo e voltando em `1.4s ease-in-out`. É indeterminada e não mostra porcentagem.

### Marca
A palavra "verso" em minúsculas, em Lexend Deca na cor `text`, ao lado de um ícone de `2.5rem` por `1.75rem` traçado em `main`: retângulo arredondado com linhas de texto e um cursor vertical. O favicon repete a ideia com uma linha apagada, um trecho aceso e o cursor, nas cores fixas do serika dark, e não acompanha o tema.

## Do's and Don'ts

### Do:
- **Faça** cada cor nova usar `var(--bg-color)`, `var(--main-color)`, `var(--caret-color)`, `var(--sub-color)`, `var(--sub-alt-color)`, `var(--text-color)` ou `var(--error-color)`.
- **Faça** o teste de toda tela nova em um tema claro e em um escuro.
- **Faça** a letra cantada em `text` e o cursor em `caret`, deixando `main` para os controles.
- **Faça** a seleção por inversão, com fundo `text` e letra `bg`.
- **Faça** painéis em `subAlt`, com cantos de `0.5rem` (`--raio`).
- **Faça** a frase reservar sua altura antes de o texto chegar, para que ela comece sempre no mesmo lugar.
- **Faça** o modo foco apagar topo e rodapé por opacidade, sem deslocar a frase.
- **Faça** ícones em SVG traçado com `currentColor`.

### Don't:
- **Não** escreva cor literal no CSS. Os padrões em `:root` e `transparent` são as únicas exceções do build.
- **Não** mostre nome nem logotipo do Monkeytype. A interface se chama Verso e a marca é própria.
- **Não** faça tela de letras de streaming, com fundo colorido e letra rolando.
- **Não** acrescente elementos ao palco da sessão. Ele mostra a frase com a tradução ou, nos trechos instrumentais, a nota.
- **Não** mostre cursor em linha sem tempo medido por palavra.
- **Não** escureça o fundo ao abrir a paleta de temas.
- **Não** dê sombra projetada ou borda a painéis.
- **Não** use Lexend Deca fora da palavra "verso".
- **Não** use peso de fonte diferente de 400.

### Não canonizado

Defeitos que o build carrega. Estão aqui para não virarem regra de telas futuras.

- **Contraste do tema padrão:** sobre `bg`, `error` dá 2,7:1 e `sub` dá 2,17:1, e as teclas (`bg` sobre `sub`) também dão 2,17:1. Mensagem de erro e placeholder são os casos em que isso prejudica leitura necessária. Nos 187 temas, `error` fica abaixo de 3:1 em 72, `sub` em 119 e `text` em 18.
- **Foco nos campos:** o contorno de foco é removido e o sinal fica na lupa e no cursor de digitação. Na área de texto e no campo sem ícone sobra só o cursor.
- **Toque:** em ponteiro grosso, as dicas clicáveis perdem os espaços em volta do hífen ("espaço-pausa"), e as opções da barra de configuração ficam abaixo de `44px`.
- **Polaridade nativa:** `color-scheme` fica fixo em `dark light` e ignora o tema ativo, então os 60 temas claros podem receber controles nativos da polaridade errada.
- **Teclas pequenas:** no rodapé, `0.85em` de `0.75rem` resulta em cerca de 10px.
