/** Total de vezes que a música toca, contando a primeira. */
export type Repeticao = number | "infinito";

const MAXIMO = 999;

export function deveRepetir(repeticao: Repeticao, tocadas: number): boolean {
  return repeticao === "infinito" || tocadas < repeticao;
}

export function numeroDigitado(texto: string): number | null {
  if (!/^\d+$/.test(texto)) return null;
  const numero = Number(texto);
  return numero >= 1 && numero <= MAXIMO ? numero : null;
}

export function lerRepeticao(salvo: string | null): Repeticao {
  return numeroDigitado(salvo ?? "") ?? "infinito";
}

export function rotuloContador(repeticao: Repeticao, tocadas: number): string {
  if (repeticao === "infinito") return `${tocadas}ª vez`;
  return repeticao > 1 ? `${tocadas}/${repeticao}` : "";
}
