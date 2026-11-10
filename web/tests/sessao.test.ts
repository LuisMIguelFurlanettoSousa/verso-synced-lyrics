import assert from "node:assert/strict";
import { test } from "node:test";

import { letrasAcesas, oQueMostrar, palavrasDaTraducao, posicaoCursor, progressoPalavra, tempoAoNavegar } from "../src/scripts/sessao.ts";
import type { Linha } from "../src/scripts/sessao.ts";

function linha(ini: number, fim: number): Linha {
  return { en: "a", pt: "b", ini, fim, sincronia: "palavras", palavras: [] };
}

test("mostra a frase como fantasma antes de ser cantada", () => {
  // Cenário
  const linhas = [linha(10, 12)];

  // Ação
  const antes = oQueMostrar(linhas, 9.5);

  // Validação
  assert.deepEqual(antes, { tipo: "frase", indice: 0 });
});

test("vão longo sem voz mostra a nota musical", () => {
  // Cenário
  const linhas = [linha(1, 2), linha(20, 22)];

  // Ação
  const meio = oQueMostrar(linhas, 10);

  // Validação
  assert.deepEqual(meio, { tipo: "musica" });
});

test("vão curto mantém a frase anterior na tela", () => {
  // Cenário
  const linhas = [linha(1, 2), linha(4, 6)];

  // Ação
  const meio = oQueMostrar(linhas, 3);

  // Validação
  assert.deepEqual(meio, { tipo: "frase", indice: 0 });
});

test("a próxima frase não entra enquanto a atual ainda está sendo cantada", () => {
  // Cenário
  const linhas = [linha(1, 5), linha(5.2, 7)];

  // Ação
  const quaseNoFim = oQueMostrar(linhas, 4.8);

  // Validação
  assert.deepEqual(quaseNoFim, { tipo: "frase", indice: 0 });
});

test("frases sobrepostas passam para a seguinte quando ela começa", () => {
  // Cenário
  const linhas = [linha(1, 6), linha(5, 8)];

  // Ação
  const sobreposta = oQueMostrar(linhas, 5.1);

  // Validação
  assert.deepEqual(sobreposta, { tipo: "frase", indice: 1 });
});

test("introdução longa mostra a nota musical", () => {
  // Cenário
  const linhas = [linha(16, 18)];

  // Ação
  const inicio = oQueMostrar(linhas, 0);

  // Validação
  assert.deepEqual(inicio, { tipo: "musica" });
});

test("introdução curta deixa a tela vazia", () => {
  // Cenário
  const linhas = [linha(2, 3)];

  // Ação
  const inicio = oQueMostrar(linhas, 0);

  // Validação
  assert.deepEqual(inicio, { tipo: "nada" });
});

test("depois da última frase mostra a nota musical", () => {
  // Cenário
  const linhas = [linha(1, 2)];

  // Ação
  const fim = oQueMostrar(linhas, 30);

  // Validação
  assert.deepEqual(fim, { tipo: "musica" });
});

test("música sem linhas não mostra nada", () => {
  // Cenário e Ação
  const resultado = oQueMostrar([], 3);

  // Validação
  assert.deepEqual(resultado, { tipo: "nada" });
});

test("voltar no meio da frase repete ela, e logo no início vai para a anterior", () => {
  // Cenário
  const linhas = [linha(1, 2), linha(5, 9)];

  // Ação e Validação
  assert.equal(tempoAoNavegar(linhas, 7, -1), 4.85);
  assert.equal(tempoAoNavegar(linhas, 5.5, -1), 0.85);
});

test("voltar antes da primeira frase vai para o começo da música", () => {
  // Cenário
  const linhas = [linha(1, 2)];

  // Ação e Validação
  assert.equal(tempoAoNavegar(linhas, 0.5, -1), 0);
});

test("avançar leva ao início da próxima frase", () => {
  // Cenário
  const linhas = [linha(1, 2), linha(5, 9)];

  // Ação e Validação
  assert.equal(tempoAoNavegar(linhas, 1.5, 1), 4.85);
});

test("avançar na última frase fica onde está", () => {
  // Cenário
  const linhas = [linha(1, 2)];

  // Ação e Validação
  assert.equal(tempoAoNavegar(linhas, 1.5, 1), 1.5);
});

test("linha aproximada não tem progresso por palavra", () => {
  // Cenário
  const palavra = { texto: "oi", ini: null, fim: null };

  // Ação e Validação
  assert.equal(progressoPalavra(palavra, 5), 1);
});

test("progresso da palavra avança junto com o canto", () => {
  // Cenário
  const palavra = { texto: "oi", ini: 2, fim: 4 };

  // Ação e Validação
  assert.equal(progressoPalavra(palavra, 1), 0);
  assert.equal(progressoPalavra(palavra, 3), 0.5);
  assert.equal(progressoPalavra(palavra, 5), 1);
});

test("palavra de duração zero acende de uma vez", () => {
  // Cenário
  const palavra = { texto: "&", ini: 2, fim: 2 };

  // Ação e Validação
  assert.equal(progressoPalavra(palavra, 1.9), 0);
  assert.equal(progressoPalavra(palavra, 2), 1);
});

test("avançar de novo logo depois de um salto vai para a frase seguinte", () => {
  // Cenário: o salto para um pouco antes da frase, e o áudio pode cair alguns milissegundos antes do pedido
  const linhas = [linha(1, 2), linha(5, 9), linha(12, 14)];
  const depoisDoSalto = tempoAoNavegar(linhas, 1.5, 1) - 0.004;

  // Ação
  const proximo = tempoAoNavegar(linhas, depoisDoSalto, 1);

  // Validação
  assert.equal(proximo, 11.85);
});

test("voltar logo depois de um salto vai para a frase anterior", () => {
  // Cenário
  const linhas = [linha(1, 2), linha(5, 9)];

  // Ação
  const anterior = tempoAoNavegar(linhas, 4.85, -1);

  // Validação
  assert.equal(anterior, 0.85);
});

test("as letras acendem uma a uma durante a palavra", () => {
  // Cenário
  const palavra = { texto: "love", ini: 2, fim: 4 };

  // Ação e Validação
  assert.equal(letrasAcesas(palavra, 1), 0);
  assert.equal(letrasAcesas(palavra, 3), 2);
  assert.equal(letrasAcesas(palavra, 4), 4);
});

test("linha aproximada já vem com todas as letras acesas", () => {
  // Cenário
  const palavra = { texto: "love", ini: null, fim: null };

  // Ação e Validação
  assert.equal(letrasAcesas(palavra, 0), 4);
});

test("o cursor começa antes da primeira letra", () => {
  // Cenário
  const palavras = [{ texto: "oi", ini: 2, fim: 3 }, { texto: "tu", ini: 3, fim: 4 }];

  // Ação e Validação
  assert.deepEqual(posicaoCursor(palavras, 1), { palavra: 0, letra: 0 });
});

test("o cursor acompanha a letra que está sendo cantada", () => {
  // Cenário
  const palavras = [{ texto: "oi", ini: 2, fim: 3 }, { texto: "amor", ini: 4, fim: 6 }];

  // Ação e Validação
  assert.deepEqual(posicaoCursor(palavras, 5), { palavra: 1, letra: 2 });
});

test("entre duas palavras o cursor espera no fim da anterior", () => {
  // Cenário
  const palavras = [{ texto: "oi", ini: 2, fim: 3 }, { texto: "tu", ini: 4, fim: 5 }];

  // Ação e Validação
  assert.deepEqual(posicaoCursor(palavras, 3.5), { palavra: 0, letra: 2 });
});

test("o salto com a música pausada sempre mostra a frase de destino, mesmo colada na anterior", () => {
  // Cenário: só 0,05 s separam as frases, e o áudio cai alguns milissegundos antes do pedido
  const linhas = [linha(1, 5), linha(5.05, 7), linha(7.02, 9)];

  // Ação
  const primeiroSalto = tempoAoNavegar(linhas, 2, 1) - 0.004;
  const naTela = oQueMostrar(linhas, primeiroSalto);
  const segundoSalto = tempoAoNavegar(linhas, primeiroSalto, 1) - 0.004;

  // Validação
  assert.deepEqual(naTela, { tipo: "frase", indice: 1 });
  assert.deepEqual(oQueMostrar(linhas, segundoSalto), { tipo: "frase", indice: 2 });
});

function linhaCantada(pt: string, palavras: Linha["palavras"]): Linha {
  return { en: palavras.map((p) => p.texto).join(" "), pt, ini: 1, fim: 9, sincronia: "palavras", palavras };
}

test("a tradução acompanha o ritmo do canto e respeita a pausa entre as palavras", () => {
  // Cenário: há um segundo de silêncio entre as duas palavras cantadas
  const linha = linhaCantada("xy zw", [{ texto: "ab", ini: 1, fim: 2 }, { texto: "cd", ini: 3, fim: 4 }]);

  // Ação
  const palavras = palavrasDaTraducao(linha);

  // Validação
  assert.deepEqual(palavras, [{ texto: "xy", ini: 1, fim: 2 }, { texto: "zw", ini: 3, fim: 4 }]);
});

test("tradução mais longa que o inglês começa e termina junto com o canto", () => {
  // Cenário
  const linha = linhaCantada("xy zw uv", [{ texto: "abcd", ini: 1, fim: 5 }]);

  // Ação
  const palavras = palavrasDaTraducao(linha);

  // Validação
  assert.equal(palavras[0].ini, 1);
  assert.equal(palavras[2].fim, 5);
  assert.ok(palavras[0].fim! <= palavras[1].ini! && palavras[1].fim! <= palavras[2].ini!);
});

test("o cursor e as letras andam pelas palavras da tradução", () => {
  // Cenário
  const palavras = palavrasDaTraducao(linhaCantada("xy zw", [{ texto: "ab", ini: 1, fim: 2 }, { texto: "cd", ini: 3, fim: 4 }]));

  // Ação
  const cursor = posicaoCursor(palavras, 3.5);

  // Validação
  assert.deepEqual(cursor, { palavra: 1, letra: 1 });
  assert.equal(letrasAcesas(palavras[0], 3.5), 2);
});

test("linha sem confirmação no áudio não ganha tempo na tradução", () => {
  // Cenário
  const linha = linhaCantada("xy zw", [{ texto: "ab", ini: null, fim: null }]);

  // Ação
  const palavras = palavrasDaTraducao(linha);

  // Validação
  assert.deepEqual(palavras, [{ texto: "xy", ini: null, fim: null }, { texto: "zw", ini: null, fim: null }]);
});

test("tradução vazia não gera palavras", () => {
  // Cenário
  const linha = linhaCantada("", [{ texto: "oh", ini: 1, fim: 2 }]);

  // Ação e Validação
  assert.deepEqual(palavrasDaTraducao(linha), []);
});

test("palavra traduzida que atravessa uma pausa termina antes dela se a maior parte estiver antes", () => {
  // Cenário: o canto para entre 2 e 10 s, e "xyz" cobre "ab" e o começo de "cdef"
  const linha = linhaCantada("xyz uvw", [{ texto: "ab", ini: 1, fim: 2 }, { texto: "cdef", ini: 10, fim: 11 }]);

  // Ação
  const palavras = palavrasDaTraducao(linha);

  // Validação
  assert.deepEqual(palavras[0], { texto: "xyz", ini: 1, fim: 2 });
  assert.deepEqual(palavras[1], { texto: "uvw", ini: 10.25, fim: 11 });
});

test("palavra traduzida que atravessa uma pausa espera a voz voltar se a maior parte estiver depois", () => {
  // Cenário: "xyz" cobre "a" e o começo de "bcdef"
  const linha = linhaCantada("xyz uvw", [{ texto: "a", ini: 1, fim: 2 }, { texto: "bcdef", ini: 10, fim: 11 }]);

  // Ação
  const [primeira] = palavrasDaTraducao(linha);

  // Validação
  assert.equal(primeira.ini, 10);
  assert.ok(Math.abs(primeira.fim! - 10.4) < 1e-9);
});
