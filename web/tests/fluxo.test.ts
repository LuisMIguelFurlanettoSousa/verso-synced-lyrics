import assert from "node:assert/strict";
import { test } from "node:test";

import { criarFluxos } from "../src/scripts/fluxo.ts";

test("um fluxo continua valendo enquanto nada novo começa", () => {
  // Cenário
  const fluxos = criarFluxos();

  // Ação
  const vale = fluxos.novo();

  // Validação
  assert.equal(vale(), true);
});

test("começar outro fluxo invalida o anterior", () => {
  // Cenário
  const fluxos = criarFluxos();
  const primeiro = fluxos.novo();

  // Ação
  const segundo = fluxos.novo();

  // Validação
  assert.equal(primeiro(), false);
  assert.equal(segundo(), true);
});

test("cancelar invalida o fluxo em andamento", () => {
  // Cenário
  const fluxos = criarFluxos();
  const vale = fluxos.novo();

  // Ação
  fluxos.cancelar();

  // Validação
  assert.equal(vale(), false);
});
