import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { filtrarTemas, indiceVizinho, nomeDeExibicao, variaveisDoTema } from "../src/scripts/temas.ts";
import type { Tema } from "../src/scripts/temas.ts";

function tema(nome: string): Tema {
  return { nome, bg: "#000", main: "#111", caret: "#222", sub: "#333", subAlt: "#444", text: "#555", error: "#666" };
}

test("o nome do tema aparece sem sublinhado", () => {
  // Cenário e Ação
  const nome = nomeDeExibicao("serika_dark");

  // Validação
  assert.equal(nome, "serika dark");
});

test("a busca encontra por qualquer parte do nome, sem diferenciar caixa", () => {
  // Cenário
  const temas = [tema("serika_dark"), tema("serika"), tema("nord")];

  // Ação
  const achados = filtrarTemas(temas, "DARK ser");

  // Validação
  assert.deepEqual(achados.map((t) => t.nome), ["serika_dark"]);
});

test("busca vazia devolve todos os temas", () => {
  // Cenário
  const temas = [tema("a"), tema("b")];

  // Ação e Validação
  assert.equal(filtrarTemas(temas, "   ").length, 2);
});

test("as setas dão a volta na lista", () => {
  // Cenário e Ação e Validação
  assert.equal(indiceVizinho(0, 3, -1), 2);
  assert.equal(indiceVizinho(2, 3, 1), 0);
  assert.equal(indiceVizinho(1, 3, 1), 2);
});

test("lista vazia mantém o índice em zero", () => {
  // Cenário e Ação e Validação
  assert.equal(indiceVizinho(0, 0, 1), 0);
});

test("o tema vira as variáveis usadas no CSS", () => {
  // Cenário e Ação
  const vars = variaveisDoTema(tema("x"));

  // Validação
  assert.equal(vars["--bg-color"], "#000");
  assert.equal(vars["--sub-alt-color"], "#444");
  assert.equal(vars["--caret-color"], "#222");
});

test("o arquivo de temas tem todas as cores em cada tema", () => {
  // Cenário
  const temas: Tema[] = JSON.parse(readFileSync(new URL("../public/temas.json", import.meta.url), "utf-8"));

  // Ação
  const incompletos = temas.filter((t) => Object.values(variaveisDoTema(t)).some((cor) => !/^#[0-9a-f]{3,8}$/i.test(cor)));

  // Validação
  assert.equal(temas.length, 187);
  assert.deepEqual(incompletos, []);
});
