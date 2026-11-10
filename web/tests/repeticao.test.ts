import assert from "node:assert/strict";
import { test } from "node:test";

import { deveRepetir, lerRepeticao, numeroDigitado, rotuloContador } from "../src/scripts/repeticao.ts";

test("não repetir para depois da primeira vez", () => {
  // Cenário e Ação e Validação
  assert.equal(deveRepetir(1, 1), false);
});

test("um número de vezes toca até completar o total", () => {
  // Cenário e Ação e Validação
  assert.equal(deveRepetir(3, 1), true);
  assert.equal(deveRepetir(3, 2), true);
  assert.equal(deveRepetir(3, 3), false);
});

test("infinito nunca para", () => {
  // Cenário e Ação e Validação
  assert.equal(deveRepetir("infinito", 5000), true);
});

test("reduzir o total depois de já ter passado dele para ao fim da vez atual", () => {
  // Cenário e Ação e Validação
  assert.equal(deveRepetir(2, 5), false);
});

test("lê a escolha salva", () => {
  // Cenário e Ação e Validação
  assert.equal(lerRepeticao("infinito"), "infinito");
  assert.equal(lerRepeticao("12"), 12);
});

test("valor salvo inválido volta para o padrão, que é infinito", () => {
  // Cenário e Ação e Validação
  assert.equal(lerRepeticao(null), "infinito");
  assert.equal(lerRepeticao("banana"), "infinito");
  assert.equal(lerRepeticao("0"), "infinito");
});

test("aceita números digitados de 1 a 999", () => {
  // Cenário e Ação e Validação
  assert.equal(numeroDigitado("1"), 1);
  assert.equal(numeroDigitado("999"), 999);
});

test("recusa o que não é uma quantidade válida", () => {
  // Cenário e Ação e Validação
  assert.equal(numeroDigitado(""), null);
  assert.equal(numeroDigitado("0"), null);
  assert.equal(numeroDigitado("1000"), null);
  assert.equal(numeroDigitado("2x"), null);
});

test("o contador mostra a vez atual e o total", () => {
  // Cenário e Ação e Validação
  assert.equal(rotuloContador(10, 3), "3/10");
  assert.equal(rotuloContador("infinito", 4), "4ª vez");
});

test("sem repetição o contador fica vazio", () => {
  // Cenário e Ação e Validação
  assert.equal(rotuloContador(1, 1), "");
});
