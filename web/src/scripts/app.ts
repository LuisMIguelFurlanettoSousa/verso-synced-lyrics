import { buscar, ErroApi, identificar, iniciar, marcarTocada, recentes, situacao, urlAudio } from "./api.ts";
import type { Candidato, Etapa, Musica, Pedido, Recente } from "./api.ts";
import { criarFluxos } from "./fluxo.ts";
import { iniciarPaleta, paletaAberta } from "./paleta.ts";
import { deveRepetir, lerRepeticao, numeroDigitado, rotuloContador } from "./repeticao.ts";
import type { Repeticao } from "./repeticao.ts";
import { letrasAcesas, oQueMostrar, palavrasDaTraducao, posicaoCursor, tempoAoNavegar } from "./sessao.ts";
import type { Linha, Palavra, Tela } from "./sessao.ts";

type Estado = "entrada" | "lendo" | "confirmar" | "sem_resultado" | "colar" | "preparo" | "pronta" | "sessao" | "erro";
type Ordem = "ingles" | "traducao";

const MENSAGENS: Record<string, string> = {
  SEM_LETRA: "Não achei a letra dessa música.",
  AUDIO_NAO_ENCONTRADO: "Não achei o áudio dessa música. Tente arrastar o MP3.",
  ALINHAMENTO_RUIM: "A letra não bateu com esse áudio. Pode ser outra versão da música.",
  ANALISE: "A análise do áudio falhou.",
  TRADUCAO: "A tradução falhou. A análise ficou salva, então tentar de novo é rápido.",
  NAO_E_AUDIO: "Esse arquivo não parece ser uma música.",
  ARQUIVO_GRANDE: "Esse arquivo passa de 50 MB.",
  SERVIDOR: "Não consegui falar com o servidor. Confira se o Verso está rodando.",
};

const ORDEM_DAS_ETAPAS: Etapa[] = ["letra", "voz", "palavras", "traducao"];
const TEXTO_DAS_ETAPAS: Record<Etapa, string> = {
  fila: "esperando a música anterior terminar",
  letra: "procurando a letra",
  voz: "separando a voz da música",
  palavras: "encontrando cada palavra",
  traducao: "traduzindo pelo sentido da música",
};

const INTERVALO_CONSULTA_MS = 1500;
const FOCO_INICIO_MS = 4000;
const FOCO_MOVIMENTO_MS = 2500;
const CHAVE_ORDEM = "verso.ordem";
const CHAVE_PEDIDO = "verso.pedido";
const CHAVE_REPETICAO = "verso.repeticao";

function el<T extends HTMLElement>(id: string): T {
  return document.getElementById(id) as T;
}

const corpo = document.body;
const audio = el<HTMLAudioElement>("audio");
const seletor = el<HTMLInputElement>("arquivo");
const chamada = el("chamada");
const campoBusca = el<HTMLInputElement>("busca");
const aviso = el("aviso");
const caixaRecentes = el("recentes");
const listaRecentes = el("lista-recentes");
const lendo = el("lendo");
const listaCandidatos = el("candidatos");
const abrirColar = el("abrir-colar");
const letraColada = el<HTMLTextAreaElement>("letra-colada");
const nomeColado = el<HTMLInputElement>("nome-colado");
const textoEtapa = el("etapa");
const titulo = el("titulo");
const artista = el("artista");
const mensagemErro = el("erro-mensagem");
const tentar = el("tentar");
const frase = el("frase");
const textoPrincipal = el("principal");
const textoSecundario = el("secundaria");
const cursor = el("cursor");
const nota = el("nota");
const dicaPausa = el("dica-pausa");
const campoRepetir = el<HTMLInputElement>("repetir-numero");
const contador = el("contador");
const resumo = el("resumo");

let estado: Estado = "entrada";
let envio: string | null = null;
let nomeSugerido = "";
let candidatos: Candidato[] = [];
let selecionado = 0;
let pedidoAtual: Pedido | null = null;
let consultaAgendada: number | undefined;
let arrastos = 0;
const fluxos = criarFluxos();

let linhas: Linha[] = [];
let idDaMusica: string | null = null;
let quadroAgendado = 0;
let telaAtual = "";
let linhaAtual: Linha | null = null;
let palavrasAtuais: Palavra[] = [];
let letrasDaLinha: HTMLElement[][] = [];
let acesasPorPalavra: number[] = [];
let posicaoAnterior = "";
let cursorSaltando = false;
let temporizadorFoco: number | undefined;
let repeticao: Repeticao = "infinito";
let tocadas = 1;

function ir(novo: Estado): void {
  estado = novo;
  corpo.dataset.estado = novo;
  for (const secao of document.querySelectorAll<HTMLElement>("[data-tela]")) {
    secao.hidden = secao.dataset.tela !== novo;
  }
}

function codigoDo(erro: unknown): string {
  return erro instanceof ErroApi ? erro.codigo : "SERVIDOR";
}

function aceitaArquivo(): boolean {
  return estado === "entrada" || estado === "sem_resultado" || estado === "erro";
}

function atualizarChamada(arrastando = false): void {
  if (arrastando) chamada.textContent = "pode soltar";
  else chamada.textContent = envio ? "qual é o nome dessa música?" : "arraste aqui o MP3 da música";
  campoBusca.placeholder = envio ? "digite o nome da música" : "ou digite o nome da música";
  if (arrastando) corpo.dataset.arrastando = "sim";
  else delete corpo.dataset.arrastando;
}

function botaoDeMusica(nomeDaMusica: string, nomeDoArtista: string, aoClicar: () => void): HTMLButtonElement {
  const botao = document.createElement("button");
  botao.type = "button";
  botao.lang = "en";
  const nome = document.createElement("span");
  nome.textContent = nomeDaMusica;
  const quem = document.createElement("span");
  quem.textContent = nomeDoArtista;
  botao.append(nome, quem);
  botao.addEventListener("click", aoClicar);
  return botao;
}

function abrirRecente(id: string): void {
  guardarPedido(null);
  history.replaceState(null, "", `#${id}`);
  void acompanhar(id, fluxos.novo());
}

function desenharRecentes(musicas: Recente[]): void {
  caixaRecentes.hidden = musicas.length === 0;
  listaRecentes.replaceChildren(
    ...musicas.map(({ id, musica, artista: nomeArtista }) => {
      const item = document.createElement("li");
      item.append(botaoDeMusica(musica, nomeArtista, () => abrirRecente(id)));
      return item;
    }),
  );
}

async function atualizarRecentes(): Promise<void> {
  try {
    desenharRecentes(await recentes());
  } catch {
    // A lista é um atalho: sem ela, buscar e arrastar continuam funcionando.
  }
}

function mostrarEntrada(mensagem = ""): void {
  atualizarChamada();
  aviso.textContent = mensagem;
  ir("entrada");
  campoBusca.focus();
  void atualizarRecentes();
}

// O pedido fica na sessão da aba para "tentar de novo" continuar funcionando depois de recarregar.
function guardarPedido(pedido: Pedido | null): void {
  pedidoAtual = pedido;
  try {
    if (pedido) sessionStorage.setItem(CHAVE_PEDIDO, JSON.stringify(pedido));
    else sessionStorage.removeItem(CHAVE_PEDIDO);
  } catch {
    // Sem armazenamento, o pedido vale até recarregar a página.
  }
}

function lerPedidoGuardado(): Pedido | null {
  try {
    return JSON.parse(sessionStorage.getItem(CHAVE_PEDIDO) ?? "null");
  } catch {
    return null;
  }
}

function recomecar(): void {
  fluxos.cancelar();
  envio = null;
  guardarPedido(null);
  nomeSugerido = "";
  campoBusca.value = "";
  window.clearTimeout(consultaAgendada);
  history.replaceState(null, "", location.pathname);
  document.title = "Verso";
  mostrarEntrada();
}

function desenharCandidatos(): void {
  listaCandidatos.replaceChildren(
    ...candidatos.map((candidato, i) => {
      const item = document.createElement("li");
      const botao = botaoDeMusica(candidato.musica, candidato.artista, () => {
        selecionado = i;
        void confirmar();
      });
      botao.tabIndex = -1;
      botao.setAttribute("aria-selected", String(i === selecionado));
      item.append(botao);
      return item;
    }),
  );
}

function mostrarCandidatos(lista: Candidato[]): void {
  candidatos = lista;
  selecionado = 0;
  desenharCandidatos();
  ir("confirmar");
  (document.activeElement as HTMLElement | null)?.blur();
}

function mostrarSemResultado(): void {
  abrirColar.hidden = !envio;
  ir("sem_resultado");
}

function mostrarErro(codigo: string): void {
  mensagemErro.textContent = MENSAGENS[codigo] ?? MENSAGENS.ANALISE;
  tentar.hidden = !pedidoAtual;
  ir("erro");
}

function mostrarEtapa(etapa: Etapa): void {
  textoEtapa.textContent = TEXTO_DAS_ETAPAS[etapa];
  const atual = ORDEM_DAS_ETAPAS.indexOf(etapa);
  for (const item of document.querySelectorAll<HTMLElement>("[data-etapa]")) {
    const posicao = ORDEM_DAS_ETAPAS.indexOf(item.dataset.etapa as Etapa);
    item.dataset.situacao = posicao < atual ? "feita" : posicao === atual ? "atual" : "falta";
  }
}

async function enviarArquivo(arquivo: File): Promise<void> {
  const vale = fluxos.novo();
  lendo.textContent = "lendo o arquivo";
  ir("lendo");
  try {
    const resposta = await identificar(arquivo);
    if (!vale()) return;
    envio = resposta.envio;
    nomeSugerido = resposta.musica ?? "";
    if (resposta.candidatos.length) mostrarCandidatos(resposta.candidatos);
    else if (resposta.musica) mostrarSemResultado();
    else mostrarEntrada("Não reconheci esse arquivo. Digite o nome da música.");
  } catch (erro) {
    if (!vale()) return;
    envio = null;
    mostrarEntrada(MENSAGENS[codigoDo(erro)]);
  }
}

async function buscarPorNome(consulta: string): Promise<void> {
  const vale = fluxos.novo();
  lendo.textContent = "procurando a música";
  ir("lendo");
  try {
    const achados = await buscar(consulta);
    if (!vale()) return;
    nomeSugerido = consulta;
    if (achados.length) mostrarCandidatos(achados);
    else mostrarSemResultado();
  } catch (erro) {
    if (vale()) mostrarEntrada(MENSAGENS[codigoDo(erro)]);
  }
}

async function iniciarPreparo(pedido: Pedido): Promise<void> {
  const vale = fluxos.novo();
  guardarPedido(pedido);
  mostrarEtapa("letra");
  ir("preparo");
  try {
    const { id } = await iniciar(pedido);
    if (!vale()) return;
    history.replaceState(null, "", `#${id}`);
    void acompanhar(id, vale);
  } catch (erro) {
    if (vale()) mostrarErro(codigoDo(erro));
  }
}

function confirmar(): Promise<void> {
  const { artista: nomeArtista, musica } = candidatos[selecionado];
  return iniciarPreparo({ artista: nomeArtista, musica, envio, letra: null });
}

async function acompanhar(id: string, vale: () => boolean): Promise<void> {
  window.clearTimeout(consultaAgendada);
  try {
    const atual = await situacao(id);
    if (!vale()) return;
    if (atual.estado === "preparando") {
      if (estado !== "preparo") ir("preparo");
      mostrarEtapa(atual.etapa);
      consultaAgendada = window.setTimeout(() => void acompanhar(id, vale), INTERVALO_CONSULTA_MS);
    } else if (atual.estado === "erro") {
      mostrarErro(atual.erro);
    } else {
      mostrarPronta(atual.musica);
    }
  } catch (erro) {
    if (!vale()) return;
    if (erro instanceof ErroApi && erro.status === 404) recomecar();
    else consultaAgendada = window.setTimeout(() => void acompanhar(id, vale), INTERVALO_CONSULTA_MS * 2);
  }
}

function mostrarPronta(musica: Musica): void {
  idDaMusica = musica.id;
  linhas = musica.linhas;
  audio.src = urlAudio(musica.id);
  audio.load();
  titulo.textContent = musica.musica;
  artista.textContent = musica.artista;
  resumo.textContent = "";
  document.title = `Pronta: ${musica.musica}`;
  ir("pronta");
}

function montarFrase(linha: Linha): void {
  // Vocalização não tem tradução; nesse caso o inglês continua sendo a linha principal.
  const emPortugues = corpo.dataset.ordem === "traducao" && linha.pt !== "";
  linhaAtual = linha;
  palavrasAtuais = emPortugues ? palavrasDaTraducao(linha) : linha.palavras;
  acesasPorPalavra = palavrasAtuais.map(() => -1);
  letrasDaLinha = [];
  const palavras = palavrasAtuais.map((palavra) => {
    const span = document.createElement("span");
    span.className = "palavra";
    const letras = Array.from(palavra.texto, (caractere) => {
      const letra = document.createElement("span");
      letra.className = "letra";
      letra.textContent = caractere;
      return letra;
    });
    span.append(...letras);
    letrasDaLinha.push(letras);
    return span;
  });
  textoPrincipal.replaceChildren(...palavras.flatMap((span, i) => (i ? [" ", span] : [span])));
  textoPrincipal.lang = emPortugues ? "pt-BR" : "en";
  textoSecundario.textContent = emPortugues ? linha.en : linha.pt;
  textoSecundario.lang = emPortugues ? "en" : "pt-BR";
  cursor.hidden = palavrasAtuais.every((palavra) => palavra.ini === null);
  posicaoAnterior = "";
  cursorSaltando = true;
  cursor.classList.add("sem-animacao");
}

function desenharTela(tela: Tela): void {
  const chave = tela.tipo === "frase" ? `frase-${tela.indice}` : tela.tipo;
  if (chave === telaAtual) return;
  telaAtual = chave;
  frase.hidden = tela.tipo !== "frase";
  nota.toggleAttribute("hidden", tela.tipo !== "musica");
  if (tela.tipo === "frase") montarFrase(linhas[tela.indice]);
}

function pintarLetras(t: number): void {
  palavrasAtuais.forEach((palavra, i) => {
    const acesas = letrasAcesas(palavra, t);
    if (acesas === acesasPorPalavra[i]) return;
    acesasPorPalavra[i] = acesas;
    letrasDaLinha[i].forEach((letra, k) => letra.classList.toggle("acesa", k < acesas));
  });
}

function moverCursor(t: number): void {
  if (cursor.hidden) return;
  const { palavra, letra } = posicaoCursor(palavrasAtuais, t);
  const chave = `${palavra}:${letra}:${textoPrincipal.offsetWidth}`;
  if (chave !== posicaoAnterior) {
    posicaoAnterior = chave;
    const letras = letrasDaLinha[palavra];
    const alvo = letras[Math.min(letra, letras.length - 1)];
    const x = alvo.offsetLeft + (letra >= letras.length ? alvo.offsetWidth : 0);
    cursor.style.transform = `translate(${x}px, ${alvo.offsetTop}px)`;
  }
  if (cursorSaltando) {
    // A primeira posição de cada frase é um salto; só depois o cursor desliza.
    void cursor.offsetWidth;
    cursor.classList.remove("sem-animacao");
    cursorSaltando = false;
  }
}

function quadro(): void {
  const t = audio.currentTime;
  const tela = oQueMostrar(linhas, t);
  desenharTela(tela);
  if (tela.tipo === "frase" && linhaAtual) {
    pintarLetras(t);
    moverCursor(t);
  }
  quadroAgendado = requestAnimationFrame(quadro);
}

function mostrarInterface(duracao: number): void {
  delete corpo.dataset.foco;
  window.clearTimeout(temporizadorFoco);
  temporizadorFoco = window.setTimeout(() => {
    if (!audio.paused) corpo.dataset.foco = "sim";
  }, duracao);
}

function atualizarContador(): void {
  contador.textContent = rotuloContador(repeticao, tocadas);
}

function comecarSessao(): void {
  telaAtual = "";
  linhaAtual = null;
  tocadas = 1;
  atualizarContador();
  document.title = "Verso";
  ir("sessao");
  (document.activeElement as HTMLElement | null)?.blur();
  void audio.play();
  // Falhar aqui só deixa a lista de recentes desatualizada; a música segue tocando.
  if (idDaMusica) marcarTocada(idDaMusica).catch(() => {});
  cancelAnimationFrame(quadroAgendado);
  quadroAgendado = requestAnimationFrame(quadro);
  mostrarInterface(FOCO_INICIO_MS);
}

function terminarMusica(): void {
  if (deveRepetir(repeticao, tocadas)) {
    tocadas += 1;
    atualizarContador();
    audio.currentTime = 0;
    void audio.play();
    return;
  }
  cancelAnimationFrame(quadroAgendado);
  window.clearTimeout(temporizadorFoco);
  delete corpo.dataset.foco;
  delete corpo.dataset.pausado;
  audio.currentTime = 0;
  resumo.textContent = tocadas > 1 ? `você ouviu ${tocadas} vezes` : "";
  ir("pronta");
}

function sairDaSessao(): void {
  cancelAnimationFrame(quadroAgendado);
  window.clearTimeout(temporizadorFoco);
  audio.pause();
  audio.removeAttribute("src");
  audio.load();
  linhas = [];
  linhaAtual = null;
  delete corpo.dataset.foco;
  delete corpo.dataset.pausado;
  dicaPausa.textContent = "pausa";
  recomecar();
}

function alternarPausa(): void {
  if (audio.paused) void audio.play();
  else audio.pause();
}

function navegar(direcao: -1 | 1): void {
  audio.currentTime = tempoAoNavegar(linhas, audio.currentTime, direcao);
}

function aplicarOrdem(ordem: Ordem): void {
  corpo.dataset.ordem = ordem;
  for (const botao of document.querySelectorAll<HTMLElement>("[data-ordem-botao]")) {
    botao.setAttribute("aria-pressed", String(botao.dataset.ordemBotao === ordem));
  }
  // Força montar a frase de novo, agora com a outra língua como principal.
  telaAtual = "";
}

function escolherOrdem(ordem: Ordem): void {
  aplicarOrdem(ordem);
  try {
    localStorage.setItem(CHAVE_ORDEM, ordem);
  } catch {
    // Sem armazenamento, a ordem vale só até fechar a página.
  }
}

function trocarOrdem(): void {
  escolherOrdem(corpo.dataset.ordem === "ingles" ? "traducao" : "ingles");
}

function carregarOrdem(): void {
  let salva: string | null = null;
  try {
    salva = localStorage.getItem(CHAVE_ORDEM);
  } catch {
    // Sem armazenamento, começa na ordem padrão.
  }
  aplicarOrdem(salva === "traducao" ? "traducao" : "ingles");
}

function marcarRepeticao(digitada: boolean): void {
  for (const botao of document.querySelectorAll<HTMLElement>("[data-repetir]")) {
    botao.setAttribute("aria-pressed", String(!digitada && botao.dataset.repetir === String(repeticao)));
  }
  if (digitada) campoRepetir.dataset.ativo = "sim";
  else delete campoRepetir.dataset.ativo;
  atualizarContador();
}

function escolherRepeticao(nova: Repeticao, digitada: boolean): void {
  repeticao = nova;
  marcarRepeticao(digitada);
  try {
    localStorage.setItem(CHAVE_REPETICAO, String(nova));
  } catch {
    // Sem armazenamento, a escolha vale só até fechar a página.
  }
}

function carregarRepeticao(): void {
  let salva: string | null = null;
  try {
    salva = localStorage.getItem(CHAVE_REPETICAO);
  } catch {
    // Sem armazenamento, começa no padrão.
  }
  repeticao = lerRepeticao(salva);
  const ehPadrao = document.querySelector(`[data-repetir="${repeticao}"]`) !== null;
  campoRepetir.value = ehPadrao ? "" : String(repeticao);
  marcarRepeticao(!ehPadrao);
}

function teclaDaSessao(evento: KeyboardEvent): void {
  const acoes: Record<string, () => void> = {
    " ": alternarPausa,
    ArrowLeft: () => navegar(-1),
    ArrowRight: () => navegar(1),
    t: trocarOrdem,
    T: trocarOrdem,
    Escape: sairDaSessao,
  };
  const acao = acoes[evento.key];
  if (!acao) return;
  evento.preventDefault();
  if (!evento.repeat || evento.key.startsWith("Arrow")) acao();
}

function teclaDaConfirmacao(evento: KeyboardEvent): void {
  const total = candidatos.length;
  if (evento.key === "ArrowDown" || evento.key === "ArrowUp") {
    evento.preventDefault();
    selecionado = (selecionado + (evento.key === "ArrowDown" ? 1 : total - 1)) % total;
    desenharCandidatos();
  } else if (evento.key === "Enter" && !(evento.target as Element).closest("button")) {
    evento.preventDefault();
    void confirmar();
  }
}

function aoTeclar(evento: KeyboardEvent): void {
  if (paletaAberta() || evento.ctrlKey || evento.metaKey || evento.altKey) return;
  if (evento.target === campoRepetir) {
    if (evento.key === "Enter" || evento.key === "Escape") {
      evento.preventDefault();
      campoRepetir.blur();
    }
    return;
  }
  if (estado === "sessao") return teclaDaSessao(evento);
  if (evento.key === "Escape" && estado !== "entrada") {
    evento.preventDefault();
    recomecar();
    return;
  }
  if (estado === "confirmar") return teclaDaConfirmacao(evento);
  // Com o foco num botão, a tecla aciona aquele botão, e "voltar" não pode virar "começar".
  if (estado === "pronta" && (evento.key === " " || evento.key === "Enter") && !(evento.target as Element).closest("button")) {
    evento.preventDefault();
    comecarSessao();
  }
}

function acaoDaDica(acao: string | undefined): void {
  const acoes: Record<string, () => void> = {
    pausar: alternarPausa,
    voltar: () => navegar(-1),
    avancar: () => navegar(1),
    ordem: trocarOrdem,
    sair: sairDaSessao,
  };
  if (acao) acoes[acao]?.();
}

function ligarArrastar(): void {
  addEventListener("dragenter", (evento) => {
    evento.preventDefault();
    if (!aceitaArquivo()) return;
    arrastos += 1;
    if (estado !== "entrada") mostrarEntrada();
    atualizarChamada(true);
  });
  addEventListener("dragover", (evento) => evento.preventDefault());
  addEventListener("dragleave", () => {
    arrastos = Math.max(0, arrastos - 1);
    if (arrastos === 0) atualizarChamada();
  });
  addEventListener("drop", (evento) => {
    evento.preventDefault();
    const arquivo = evento.dataTransfer?.files[0];
    const aceito = aceitaArquivo();
    arrastos = 0;
    atualizarChamada();
    if (arquivo && aceito) void enviarArquivo(arquivo);
  });
}

function ligarControles(): void {
  seletor.addEventListener("change", () => {
    const arquivo = seletor.files?.[0];
    seletor.value = "";
    if (arquivo) void enviarArquivo(arquivo);
  });
  el("form-busca").addEventListener("submit", (evento) => {
    evento.preventDefault();
    const consulta = campoBusca.value.trim();
    if (consulta) void buscarPorNome(consulta);
  });
  el("nao-e-essa").addEventListener("click", () => {
    campoBusca.value = nomeSugerido;
    mostrarEntrada();
    campoBusca.select();
  });
  el("outro-nome").addEventListener("click", () => {
    campoBusca.value = "";
    mostrarEntrada();
  });
  abrirColar.addEventListener("click", () => {
    nomeColado.value = nomeSugerido;
    ir("colar");
    letraColada.focus();
  });
  el("form-colar").addEventListener("submit", (evento) => {
    evento.preventDefault();
    void iniciarPreparo({ artista: "", musica: nomeColado.value.trim(), envio, letra: letraColada.value });
  });
  el("comecar").addEventListener("click", comecarSessao);
  tentar.addEventListener("click", () => {
    if (pedidoAtual) void iniciarPreparo(pedidoAtual);
  });
  el("voltar").addEventListener("click", recomecar);
  el("voltar-pronta").addEventListener("click", recomecar);
  el("dicas").addEventListener("click", (evento) => {
    const botao = (evento.target as Element).closest<HTMLButtonElement>("button");
    if (!botao) return;
    botao.blur();
    acaoDaDica(botao.dataset.acao);
  });
  for (const botao of document.querySelectorAll<HTMLElement>("[data-ordem-botao]")) {
    botao.addEventListener("click", () => {
      botao.blur();
      escolherOrdem(botao.dataset.ordemBotao as Ordem);
    });
  }
  for (const botao of document.querySelectorAll<HTMLElement>("[data-repetir]")) {
    botao.addEventListener("click", () => {
      botao.blur();
      campoRepetir.value = "";
      const valor = botao.dataset.repetir as string;
      escolherRepeticao(valor === "infinito" ? "infinito" : Number(valor), false);
    });
  }
  campoRepetir.addEventListener("input", () => {
    campoRepetir.value = campoRepetir.value.replace(/\D/g, "");
    const numero = numeroDigitado(campoRepetir.value);
    if (numero !== null) escolherRepeticao(numero, true);
  });
  audio.addEventListener("ended", () => {
    if (estado === "sessao") terminarMusica();
  });
  audio.addEventListener("pause", () => {
    // Ao chegar no fim o navegador também avisa "pause", e isso não é uma pausa da pessoa.
    if (estado !== "sessao" || audio.ended) return;
    dicaPausa.textContent = "continua";
    corpo.dataset.pausado = "sim";
    window.clearTimeout(temporizadorFoco);
    delete corpo.dataset.foco;
  });
  audio.addEventListener("play", () => {
    if (estado !== "sessao") return;
    dicaPausa.textContent = "pausa";
    delete corpo.dataset.pausado;
    mostrarInterface(FOCO_MOVIMENTO_MS);
  });
  for (const tipo of ["pointermove", "pointerdown"]) {
    addEventListener(tipo, () => {
      if (estado === "sessao" && !audio.paused) mostrarInterface(FOCO_MOVIMENTO_MS);
    });
  }
  addEventListener("resize", () => {
    posicaoAnterior = "";
  });
  addEventListener("keydown", aoTeclar);
}

iniciarPaleta();
carregarOrdem();
carregarRepeticao();
ligarControles();
ligarArrastar();
atualizarChamada();
campoBusca.focus();
void atualizarRecentes();
if (location.hash.length > 1) {
  pedidoAtual = lerPedidoGuardado();
  void acompanhar(decodeURIComponent(location.hash.slice(1)), fluxos.novo());
}
