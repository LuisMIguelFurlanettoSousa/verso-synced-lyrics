/** Só o fluxo mais recente pode mexer na tela. Uma resposta atrasada de um fluxo antigo é ignorada. */
export function criarFluxos(): { novo: () => () => boolean; cancelar: () => void } {
  let atual = 0;
  return {
    novo() {
      const meu = ++atual;
      return () => meu === atual;
    },
    cancelar() {
      atual += 1;
    },
  };
}
