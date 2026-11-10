import { filtrarTemas, indiceVizinho, nomeDeExibicao, variaveisDoTema } from "./temas.ts";
import type { Tema } from "./temas.ts";

const CHAVE_TEMA = "verso.tema";

type Salvo = { nome: string; vars: Record<string, string> };

function el<T extends HTMLElement>(id: string): T {
  return document.getElementById(id) as T;
}

const dialogo = el<HTMLDialogElement>("paleta");
const campo = el<HTMLInputElement>("busca-tema");
const lista = el("lista-temas");
const nomeTema = el("nome-tema");
const corTema = el<HTMLMetaElement>("cor-tema");

let todos: Tema[] = [];
let visiveis: Tema[] = [];
let selecionado = 0;
let salvo: Salvo | null = null;

function aplicar(vars: Record<string, string>): void {
  for (const [nome, valor] of Object.entries(vars)) document.documentElement.style.setProperty(nome, valor);
  corTema.content = vars["--bg-color"];
}

function iconeDeAtual(): SVGSVGElement {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("class", "icone");
  svg.setAttribute("viewBox", "0 0 24 24");
  const traco = document.createElementNS("http://www.w3.org/2000/svg", "path");
  traco.setAttribute("d", "m5 13 4.500 4.500L19 7");
  svg.append(traco);
  return svg;
}

function linhaDoTema(tema: Tema, i: number): HTMLLIElement {
  const linha = document.createElement("li");
  linha.role = "option";
  linha.dataset.i = String(i);
  linha.setAttribute("aria-selected", String(i === selecionado));

  const nome = document.createElement("span");
  nome.className = "tema-nome";
  nome.textContent = nomeDeExibicao(tema.nome);

  const bolhas = document.createElement("span");
  bolhas.className = "bolhas";
  bolhas.style.background = tema.bg;
  for (const cor of [tema.main, tema.sub, tema.text]) {
    const bolha = document.createElement("i");
    bolha.style.background = cor;
    bolhas.append(bolha);
  }

  const marca = document.createElement("span");
  marca.className = "tema-marca";
  if (tema.nome === (salvo?.nome ?? "serika_dark")) marca.append(iconeDeAtual());

  linha.append(marca, nome, bolhas);
  return linha;
}

function desenhar(): void {
  lista.replaceChildren(...visiveis.map(linhaDoTema));
}

function mostrarPrevia(): void {
  const tema = visiveis[selecionado];
  if (tema) aplicar(variaveisDoTema(tema));
}

function selecionar(indice: number, rolar: boolean): void {
  if (indice === selecionado && lista.children[indice]?.getAttribute("aria-selected") === "true") return;
  lista.children[selecionado]?.setAttribute("aria-selected", "false");
  selecionado = indice;
  const linha = lista.children[selecionado];
  linha?.setAttribute("aria-selected", "true");
  if (rolar) linha?.scrollIntoView({ block: "nearest" });
  mostrarPrevia();
}

function confirmar(): void {
  const tema = visiveis[selecionado];
  if (tema) {
    salvo = { nome: tema.nome, vars: variaveisDoTema(tema) };
    try {
      localStorage.setItem(CHAVE_TEMA, JSON.stringify(salvo));
    } catch {
      // Sem armazenamento, o tema vale só até fechar a página.
    }
    nomeTema.textContent = nomeDeExibicao(tema.nome);
    aplicar(salvo.vars);
  }
  dialogo.close();
}

function cancelar(): void {
  const original = todos.find((tema) => tema.nome === (salvo?.nome ?? "serika_dark"));
  if (original) aplicar(variaveisDoTema(original));
  dialogo.close();
}

async function abrirPaleta(): Promise<void> {
  if (dialogo.open) return;
  if (todos.length === 0) todos = await (await fetch("/temas.json")).json();
  visiveis = todos;
  campo.value = "";
  selecionado = Math.max(0, todos.findIndex((tema) => tema.nome === (salvo?.nome ?? "serika_dark")));
  desenhar();
  dialogo.showModal();
  campo.focus();
  lista.children[selecionado]?.scrollIntoView({ block: "center" });
}

export function paletaAberta(): boolean {
  return dialogo.open;
}

function indiceDaLinha(alvo: EventTarget | null): number | null {
  const linha = (alvo as Element | null)?.closest<HTMLElement>("[data-i]");
  return linha ? Number(linha.dataset.i) : null;
}

export function iniciarPaleta(): void {
  try {
    salvo = JSON.parse(localStorage.getItem(CHAVE_TEMA) ?? "null");
  } catch {
    salvo = null;
  }
  if (salvo) {
    nomeTema.textContent = nomeDeExibicao(salvo.nome);
    corTema.content = salvo.vars["--bg-color"];
  }

  el("abrir-temas").addEventListener("click", () => void abrirPaleta());
  addEventListener(
    "keydown",
    (evento) => {
      if (evento.ctrlKey && evento.shiftKey && evento.code === "KeyP") {
        evento.preventDefault();
        void abrirPaleta();
      }
    },
    true,
  );

  campo.addEventListener("input", () => {
    visiveis = filtrarTemas(todos, campo.value);
    selecionado = 0;
    desenhar();
    lista.scrollTop = 0;
    mostrarPrevia();
  });
  dialogo.addEventListener("keydown", (evento) => {
    if (evento.key === "ArrowDown" || evento.key === "ArrowUp") {
      evento.preventDefault();
      selecionar(indiceVizinho(selecionado, visiveis.length, evento.key === "ArrowDown" ? 1 : -1), true);
    } else if (evento.key === "Enter") {
      evento.preventDefault();
      confirmar();
    }
  });
  dialogo.addEventListener("cancel", (evento) => {
    evento.preventDefault();
    cancelar();
  });
  lista.addEventListener("pointermove", (evento) => {
    const indice = indiceDaLinha(evento.target);
    if (indice !== null) selecionar(indice, false);
  });
  dialogo.addEventListener("click", (evento) => {
    const indice = indiceDaLinha(evento.target);
    if (indice !== null) {
      selecionar(indice, false);
      confirmar();
    } else if (evento.target === dialogo) {
      cancelar();
    }
  });
}
