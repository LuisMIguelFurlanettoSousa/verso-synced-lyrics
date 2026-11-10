import type { Linha } from "./sessao.ts";

export type Candidato = { artista: string; musica: string; duracao: number };

export type Identificacao = {
  envio: string;
  artista: string | null;
  musica: string | null;
  candidatos: Candidato[];
};

export type Pedido = { artista: string; musica: string; envio: string | null; letra: string | null };

export type Etapa = "fila" | "letra" | "voz" | "palavras" | "traducao";

export type Musica = { id: string; artista: string; musica: string; duracao: number; linhas: Linha[] };

export type Recente = { id: string; artista: string; musica: string };

export type Situacao =
  | { estado: "preparando"; etapa: Etapa }
  | { estado: "erro"; erro: string }
  | { estado: "pronta"; musica: Musica };

export class ErroApi extends Error {
  codigo: string;
  status: number;

  constructor(codigo: string, status: number) {
    super(codigo);
    this.codigo = codigo;
    this.status = status;
  }
}

async function pedir<T>(url: string, opcoes?: RequestInit): Promise<T> {
  const resposta = await fetch(url, opcoes);
  const corpo = await resposta.json().catch(() => ({}));
  if (!resposta.ok) throw new ErroApi(corpo.erro ?? "SERVIDOR", resposta.status);
  return corpo as T;
}

export function identificar(arquivo: File): Promise<Identificacao> {
  const formulario = new FormData();
  formulario.append("arquivo", arquivo);
  return pedir("/api/identificar", { method: "POST", body: formulario });
}

export async function buscar(consulta: string): Promise<Candidato[]> {
  const { candidatos } = await pedir<{ candidatos: Candidato[] }>(`/api/buscar?q=${encodeURIComponent(consulta)}`);
  return candidatos;
}

export function iniciar(pedido: Pedido): Promise<{ id: string }> {
  return pedir("/api/musicas", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(pedido),
  });
}

export function situacao(id: string): Promise<Situacao> {
  return pedir(`/api/musicas/${encodeURIComponent(id)}`);
}

export async function recentes(): Promise<Recente[]> {
  const { musicas } = await pedir<{ musicas: Recente[] }>("/api/musicas");
  return musicas;
}

export function marcarTocada(id: string): Promise<void> {
  return pedir(`/api/musicas/${encodeURIComponent(id)}/tocada`, { method: "POST" });
}

export function urlAudio(id: string): string {
  return `/api/musicas/${encodeURIComponent(id)}/audio`;
}
