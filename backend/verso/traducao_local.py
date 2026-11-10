"""Tradução feita na própria máquina: sem rede, sem cota e sem token.

Fica num arquivo à parte para a imagem Docker baixar o modelo sem depender do resto do código.
Roda em outro processo, para o torch devolver a memória ao terminar.
"""
import json
import sys

MODELO = "Helsinki-NLP/opus-mt-tc-big-en-pt"
PORTUGUES_DO_BRASIL = ">>pob<<"
TAMANHO_DO_LOTE = 16


def _carregar():
    from transformers import MarianMTModel, MarianTokenizer

    return MarianTokenizer.from_pretrained(MODELO), MarianMTModel.from_pretrained(MODELO)


def baixar():
    _carregar()


def traduzir_linhas(linhas):
    tokenizador, modelo = _carregar()
    saida = []
    for i in range(0, len(linhas), TAMANHO_DO_LOTE):
        lote = [f"{PORTUGUES_DO_BRASIL} {linha}" for linha in linhas[i:i + TAMANHO_DO_LOTE]]
        entrada = tokenizador(lote, return_tensors="pt", padding=True, truncation=True)
        saida += tokenizador.batch_decode(modelo.generate(**entrada), skip_special_tokens=True)
    return saida


if __name__ == "__main__":
    print(json.dumps(traduzir_linhas(json.load(sys.stdin)), ensure_ascii=False))
