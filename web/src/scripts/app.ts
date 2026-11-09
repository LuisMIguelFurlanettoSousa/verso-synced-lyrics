import { buscar, ErroApi, identificar, iniciar, situacao, urlAudio } from "./api.ts";
import type { Candidato, Etapa, Musica, Pedido } from "./api.ts";
import { oQueMostrar, progressoPalavra, tempoAoNavegar } from "./sessao.ts";
import type { Linha, Palavra, Tela } from "./sessao.ts";

type Estado = "entrada" | "lendo" | "confirmar" | "sem_resultado" | "colar" | "preparo" | "pronta" | "sessao" | "erro";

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

const ETAPAS: Record<Etapa, { numero: number; texto: string }> = {
  letra: { numero: 4, texto: "Procurando a letra" },
  voz: { numero: 3, texto: "Separando a voz da música" },
  palavras: { numero: 2, texto: "Encontrando cada palavra" },
  traducao: { numero: 1, texto: "Traduzindo pelo sentido da música" },
};

const INTERVALO_CONSULTA_MS = 1500;
const DICAS_INICIO_MS = 4000;
const DICAS_MOVIMENTO_MS = 2500;
const CHAVE_ORDEM = "verso.ordem";

function el<T extends HTMLElement>(id: string): T {
  return document.getElementById(id) as T;
}

const corpo = document.body;
const audio = el<HTMLAudioElement>("audio");
const seletor = el<HTMLInputElement>("arquivo");
const chamada = el("chamada");
const campoBusca = el<HTMLInputElement>("busca");
const aviso = el("aviso");
const lendo = el("lendo");
const listaCandidatos = el("candidatos");
const abrirColar = el("abrir-colar");
const letraColada = el<HTMLTextAreaElement>("letra-colada");
const nomeColado = el<HTMLInputElement>("nome-colado");
const numero = el("numero");
const textoEtapa = el("etapa");
const titulo = el("titulo");
const artista = el("artista");
const mensagemErro = el("erro-mensagem");
const tentar = el("tentar");
const frase = el("frase");
const textoIngles = el("en");
const textoTraducao = el("pt");
const nota = el("nota");

let estado: Estado = "entrada";
let envio: string | null = null;
let nomeSugerido = "";
let candidatos: Candidato[] = [];
let selecionado = 0;
let pedidoAtual: Pedido | null = null;
let consultaAgendada: number | undefined;
let arrastos = 0;

let linhas: Linha[] = [];
let quadroAgendado = 0;
let telaAtual = "";
let palavrasAtuais: Palavra[] = [];
let spansAtuais: HTMLElement[] = [];
let progressos: number[] = [];
let temporizadorDicas: number | undefined;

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
  if (arrastando) chamada.textContent = "Pode soltar";
  else chamada.textContent = envio ? "Qual é o nome dessa música?" : "Arraste o MP3 da música";
  campoBusca.placeholder = envio ? "digite o nome da música" : "ou digite o nome da música";
}

function acenderSala(acesa: boolean): void {
  if (acesa) corpo.dataset.luz = "acesa";
  else delete corpo.dataset.luz;
}

function mostrarEntrada(mensagem = ""): void {
  atualizarChamada();
  aviso.textContent = mensagem;
  ir("entrada");
  campoBusca.focus();
}

function recomecar(): void {
  envio = null;
  pedidoAtual = null;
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
      const botao = document.createElement("button");
      botao.type = "button";
      botao.tabIndex = -1;
      botao.lang = "en";
      botao.setAttribute("aria-selected", String(i === selecionado));
      const nome = document.createElement("small");
      nome.textContent = candidato.artista;
      botao.append(`${candidato.musica} `, nome);
      botao.addEventListener("click", () => {
        selecionado = i;
        void confirmar();
      });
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
  const { numero: valor, texto } = ETAPAS[etapa];
  numero.textContent = String(valor);
  textoEtapa.textContent = texto;
}

async function enviarArquivo(arquivo: File): Promise<void> {
  lendo.textContent = "Lendo o arquivo";
  ir("lendo");
  try {
    const resposta = await identificar(arquivo);
    envio = resposta.envio;
    nomeSugerido = resposta.musica ?? "";
    if (resposta.candidatos.length) mostrarCandidatos(resposta.candidatos);
    else if (resposta.musica) mostrarSemResultado();
    else mostrarEntrada("Não reconheci esse arquivo. Digite o nome da música.");
  } catch (erro) {
    envio = null;
    mostrarEntrada(MENSAGENS[codigoDo(erro)]);
  }
}

async function buscarPorNome(consulta: string): Promise<void> {
  lendo.textContent = "Procurando a música";
  ir("lendo");
  try {
    const achados = await buscar(consulta);
    nomeSugerido = consulta;
    if (achados.length) mostrarCandidatos(achados);
    else mostrarSemResultado();
  } catch (erro) {
    mostrarEntrada(MENSAGENS[codigoDo(erro)]);
  }
}

async function iniciarPreparo(pedido: Pedido): Promise<void> {
  pedidoAtual = pedido;
  mostrarEtapa("letra");
  ir("preparo");
  try {
    const { id } = await iniciar(pedido);
    history.replaceState(null, "", `#${id}`);
    void acompanhar(id);
  } catch (erro) {
    mostrarErro(codigoDo(erro));
  }
}

function confirmar(): Promise<void> {
  const { artista: nomeArtista, musica } = candidatos[selecionado];
  return iniciarPreparo({ artista: nomeArtista, musica, envio, letra: null });
}

async function acompanhar(id: string): Promise<void> {
  window.clearTimeout(consultaAgendada);
  try {
    const atual = await situacao(id);
    if (atual.estado === "preparando") {
      if (estado !== "preparo") ir("preparo");
      mostrarEtapa(atual.etapa);
      consultaAgendada = window.setTimeout(() => void acompanhar(id), INTERVALO_CONSULTA_MS);
    } else if (atual.estado === "erro") {
      mostrarErro(atual.erro);
    } else {
      mostrarPronta(atual.musica);
    }
  } catch (erro) {
    if (erro instanceof ErroApi && erro.status === 404) recomecar();
    else consultaAgendada = window.setTimeout(() => void acompanhar(id), INTERVALO_CONSULTA_MS * 2);
  }
}

function mostrarPronta(musica: Musica): void {
  linhas = musica.linhas;
  audio.src = urlAudio(musica.id);
  audio.load();
  titulo.textContent = musica.musica;
  artista.textContent = musica.artista;
  document.title = `Pronta: ${musica.musica}`;
  ir("pronta");
}

function montarFrase(linha: Linha): void {
  palavrasAtuais = linha.palavras;
  progressos = linha.palavras.map(() => -1);
  spansAtuais = linha.palavras.map((palavra) => {
    const span = document.createElement("span");
    span.className = "palavra";
    span.textContent = palavra.texto;
    return span;
  });
  textoIngles.replaceChildren(...spansAtuais.flatMap((span, i) => (i ? [" ", span] : [span])));
  textoTraducao.textContent = linha.pt;
}

function desenharTela(tela: Tela): void {
  const chave = tela.tipo === "frase" ? `frase-${tela.indice}` : tela.tipo;
  if (chave === telaAtual) return;
  telaAtual = chave;
  frase.hidden = tela.tipo !== "frase";
  nota.toggleAttribute("hidden", tela.tipo !== "musica");
  if (tela.tipo === "frase") montarFrase(linhas[tela.indice]);
}

function pintarPalavras(t: number): void {
  palavrasAtuais.forEach((palavra, i) => {
    const valor = progressoPalavra(palavra, t);
    if (valor !== progressos[i]) {
      progressos[i] = valor;
      spansAtuais[i].style.setProperty("--p", valor.toFixed(3));
    }
  });
}

function quadro(): void {
  const t = audio.currentTime;
  const tela = oQueMostrar(linhas, t);
  desenharTela(tela);
  if (tela.tipo === "frase") pintarPalavras(t);
  quadroAgendado = requestAnimationFrame(quadro);
}

function mostrarDicas(duracao: number): void {
  corpo.dataset.dicas = "sim";
  delete corpo.dataset.parado;
  window.clearTimeout(temporizadorDicas);
  temporizadorDicas = window.setTimeout(() => {
    if (audio.paused) return;
    delete corpo.dataset.dicas;
    corpo.dataset.parado = "sim";
  }, duracao);
}

function comecarSessao(): void {
  telaAtual = "";
  document.title = "Verso";
  ir("sessao");
  (document.activeElement as HTMLElement | null)?.blur();
  void audio.play();
  cancelAnimationFrame(quadroAgendado);
  quadroAgendado = requestAnimationFrame(quadro);
  mostrarDicas(DICAS_INICIO_MS);
}

function sairDaSessao(): void {
  cancelAnimationFrame(quadroAgendado);
  window.clearTimeout(temporizadorDicas);
  audio.pause();
  audio.removeAttribute("src");
  audio.load();
  linhas = [];
  acenderSala(false);
  delete corpo.dataset.dicas;
  delete corpo.dataset.parado;
  recomecar();
}

function alternarPausa(): void {
  if (audio.paused) void audio.play();
  else audio.pause();
}

function navegar(direcao: -1 | 1): void {
  audio.currentTime = tempoAoNavegar(linhas, audio.currentTime, direcao);
}

function trocarOrdem(): void {
  const nova = corpo.dataset.ordem === "ingles" ? "traducao" : "ingles";
  corpo.dataset.ordem = nova;
  try {
    localStorage.setItem(CHAVE_ORDEM, nova);
  } catch {
    // Sem armazenamento, a ordem vale só até fechar a página.
  }
}

function carregarOrdem(): void {
  try {
    if (localStorage.getItem(CHAVE_ORDEM) === "traducao") corpo.dataset.ordem = "traducao";
  } catch {
    // Sem armazenamento, começa na ordem padrão.
  }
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
  if (evento.ctrlKey || evento.metaKey || evento.altKey) return;
  if (estado === "sessao") return teclaDaSessao(evento);
  if (evento.key === "Escape" && estado !== "entrada") {
    evento.preventDefault();
    recomecar();
    return;
  }
  if (estado === "confirmar") return teclaDaConfirmacao(evento);
  if (estado === "pronta" && (evento.key === " " || evento.key === "Enter")) {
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
    acenderSala(true);
  });
  addEventListener("dragover", (evento) => evento.preventDefault());
  addEventListener("dragleave", () => {
    arrastos = Math.max(0, arrastos - 1);
    if (arrastos > 0) return;
    atualizarChamada();
    acenderSala(false);
  });
  addEventListener("drop", (evento) => {
    evento.preventDefault();
    const arquivo = evento.dataTransfer?.files[0];
    const aceito = aceitaArquivo();
    arrastos = 0;
    acenderSala(false);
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
  el("dicas").addEventListener("click", (evento) => {
    const botao = (evento.target as Element).closest<HTMLButtonElement>("button");
    if (!botao) return;
    botao.blur();
    acaoDaDica(botao.dataset.acao);
  });
  audio.addEventListener("pause", () => {
    if (estado !== "sessao") return;
    acenderSala(true);
    window.clearTimeout(temporizadorDicas);
    corpo.dataset.dicas = "sim";
    delete corpo.dataset.parado;
  });
  audio.addEventListener("play", () => {
    if (estado !== "sessao") return;
    acenderSala(false);
    mostrarDicas(DICAS_MOVIMENTO_MS);
  });
  for (const tipo of ["pointermove", "pointerdown"]) {
    addEventListener(tipo, () => {
      if (estado === "sessao") mostrarDicas(DICAS_MOVIMENTO_MS);
    });
  }
  addEventListener("keydown", aoTeclar);
}

carregarOrdem();
ligarControles();
ligarArrastar();
atualizarChamada();
campoBusca.focus();
if (location.hash.length > 1) void acompanhar(decodeURIComponent(location.hash.slice(1)));
