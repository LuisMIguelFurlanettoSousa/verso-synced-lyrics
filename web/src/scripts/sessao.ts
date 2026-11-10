export type Palavra = { texto: string; ini: number | null; fim: number | null };

export type Linha = {
  en: string;
  pt: string;
  ini: number;
  fim: number;
  sincronia: "palavras" | "estimada";
  palavras: Palavra[];
};

export type Tela = { tipo: "frase"; indice: number } | { tipo: "musica" } | { tipo: "nada" };

export const FANTASMA_S = 0.6;
export const FOLGA_S = 0.8;
export const VAO_MUSICA_S = 4;

const LIMIAR_REPETIR_S = 1.5;
const RECUO_AO_SALTAR_S = 0.15;
const TOLERANCIA_SALTO_S = 0.25;
const IMPRECISAO_DO_AUDIO_S = 0.03;
const PAUSA_NO_CANTO_S = 1;

function inicioVisivel(linhas: Linha[], i: number): number {
  const fantasma = linhas[i].ini - FANTASMA_S;
  if (i === 0) return fantasma;
  // A frase seguinte espera a atual terminar, mas precisa estar na tela no ponto onde o salto para.
  return Math.min(linhas[i].ini - RECUO_AO_SALTAR_S - IMPRECISAO_DO_AUDIO_S, Math.max(fantasma, linhas[i - 1].fim));
}

function ultimaAte(linhas: Linha[], t: number, inicio: (i: number) => number): number {
  let achada = -1;
  for (let i = 0; i < linhas.length && inicio(i) <= t; i++) achada = i;
  return achada;
}

export function oQueMostrar(linhas: Linha[], t: number): Tela {
  if (linhas.length === 0) return { tipo: "nada" };

  const indice = ultimaAte(linhas, t, (i) => inicioVisivel(linhas, i));
  if (indice < 0) return linhas[0].ini >= VAO_MUSICA_S ? { tipo: "musica" } : { tipo: "nada" };

  const fimDaFolga = linhas[indice].fim + FOLGA_S;
  if (t <= fimDaFolga) return { tipo: "frase", indice };
  if (indice === linhas.length - 1) return { tipo: "musica" };

  const vao = inicioVisivel(linhas, indice + 1) - fimDaFolga;
  return vao >= VAO_MUSICA_S ? { tipo: "musica" } : { tipo: "frase", indice };
}

export function progressoPalavra(palavra: Palavra, t: number): number {
  if (palavra.ini === null || palavra.fim === null) return 1;
  if (t < palavra.ini) return 0;
  if (t >= palavra.fim) return 1;
  return (t - palavra.ini) / (palavra.fim - palavra.ini);
}

export function letrasAcesas(palavra: Palavra, t: number): number {
  return Math.floor(progressoPalavra(palavra, t) * Array.from(palavra.texto).length);
}

export function posicaoCursor(palavras: Palavra[], t: number): { palavra: number; letra: number } {
  let atual = 0;
  palavras.forEach((palavra, i) => {
    if (palavra.ini !== null && palavra.ini <= t) atual = i;
  });
  return { palavra: atual, letra: letrasAcesas(palavras[atual], t) };
}

function totalDeLetras(textos: string[]): number {
  return textos.reduce((soma, texto) => soma + Array.from(texto).length, 0);
}

/** Momento em que o canto chega a esta quantidade de letras. No início de um trecho, pula as pausas. */
function tempoDaLetra(palavras: Palavra[], letras: number, noInicio: boolean): number | null {
  let acumuladas = 0;
  for (const palavra of palavras) {
    const tamanho = Array.from(palavra.texto).length;
    if (noInicio ? letras < acumuladas + tamanho : letras <= acumuladas + tamanho) {
      if (palavra.ini === null || palavra.fim === null) return null;
      return palavra.ini + ((letras - acumuladas) / tamanho) * (palavra.fim - palavra.ini);
    }
    acumuladas += tamanho;
  }
  return palavras.at(-1)?.fim ?? null;
}

/** Palavra traduzida não acende durante o silêncio: fica do lado da pausa onde está a maior parte dela. */
function semAtravessarPausa(cantadas: Palavra[], palavra: Palavra, meio: number | null): Palavra {
  if (palavra.ini === null || palavra.fim === null || meio === null) return palavra;
  let ini = palavra.ini;
  let fim = palavra.fim;
  for (let i = 1; i < cantadas.length; i++) {
    const antes = cantadas[i - 1].fim;
    const depois = cantadas[i].ini;
    if (antes === null || depois === null || depois - antes < PAUSA_NO_CANTO_S || antes < ini || depois > fim) continue;
    if (meio <= antes) fim = antes;
    else ini = depois;
  }
  return { ...palavra, ini, fim };
}

/**
 * A tradução não tem tempo medido na voz. Cada palavra dela recebe o tempo do trecho
 * equivalente do inglês, em proporção de letras, então segue o ritmo e as pausas do canto.
 */
export function palavrasDaTraducao(linha: Linha): Palavra[] {
  const textos = linha.pt.split(/\s+/).filter(Boolean);
  const letrasDaTraducao = totalDeLetras(textos);
  const letrasDoIngles = totalDeLetras(linha.palavras.map((palavra) => palavra.texto));
  let feitas = 0;
  return textos.map((texto) => {
    const comeco = (feitas / letrasDaTraducao) * letrasDoIngles;
    feitas += Array.from(texto).length;
    const final = (feitas / letrasDaTraducao) * letrasDoIngles;
    const ini = tempoDaLetra(linha.palavras, comeco, true);
    const fim = tempoDaLetra(linha.palavras, final, false);
    return semAtravessarPausa(linha.palavras, { texto, ini, fim }, tempoDaLetra(linha.palavras, (comeco + final) / 2, false));
  });
}

export function tempoAoNavegar(linhas: Linha[], t: number, direcao: -1 | 1): number {
  // O salto para pouco antes da frase; sem esta folga, ela ainda contaria como a próxima.
  const atual = ultimaAte(linhas, t + TOLERANCIA_SALTO_S, (i) => linhas[i].ini);
  let alvo: number;
  if (direcao === 1) {
    alvo = atual + 1;
    if (alvo >= linhas.length) return t;
  } else {
    alvo = atual >= 0 && t - linhas[atual].ini > LIMIAR_REPETIR_S ? atual : atual - 1;
    if (alvo < 0) return 0;
  }
  return Math.max(0, linhas[alvo].ini - RECUO_AO_SALTAR_S);
}
