export type Tema = {
  nome: string;
  bg: string;
  main: string;
  caret: string;
  sub: string;
  subAlt: string;
  text: string;
  error: string;
};

export function nomeDeExibicao(nome: string): string {
  return nome.replaceAll("_", " ");
}

export function filtrarTemas(temas: Tema[], consulta: string): Tema[] {
  const termos = consulta.toLowerCase().split(/\s+/).filter(Boolean);
  return temas.filter((tema) => termos.every((termo) => nomeDeExibicao(tema.nome).includes(termo)));
}

export function indiceVizinho(atual: number, total: number, direcao: -1 | 1): number {
  return total === 0 ? 0 : (atual + direcao + total) % total;
}

export function variaveisDoTema(tema: Tema): Record<string, string> {
  return {
    "--bg-color": tema.bg,
    "--main-color": tema.main,
    "--caret-color": tema.caret,
    "--sub-color": tema.sub,
    "--sub-alt-color": tema.subAlt,
    "--text-color": tema.text,
    "--error-color": tema.error,
  };
}
