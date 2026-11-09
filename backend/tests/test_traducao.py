import json
import subprocess

import pytest

from verso.traducao import ErroLogin, ErroTraducao, traduzir


def resposta(*traducoes):
    saida = json.dumps({"is_error": False, "structured_output": {"traducoes": list(traducoes)}})
    return lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout=saida, stderr="")


def test_refrao_recebe_a_mesma_traducao_e_vocalizacao_fica_vazia():
    # Cenário
    linhas = ["Love me", "Oh oh", "Love me."]

    # Ação
    saida = traduzir(linhas, "A", "B", executar=resposta("Me ame"))

    # Validação
    assert saida == ["Me ame", "", "Me ame"]


def test_numero_errado_de_traducoes_tenta_de_novo_e_desiste():
    # Cenário
    chamadas = []

    def executar(*a, **k):
        chamadas.append(a)
        return resposta("uma", "duas")(*a, **k)

    # Ação e Validação
    with pytest.raises(ErroTraducao):
        traduzir(["so uma linha"], "A", "B", executar=executar)
    assert len(chamadas) == 2


def test_cli_sem_login_vira_erro_de_traducao():
    # Cenário
    def executar(*a, **k):
        return subprocess.CompletedProcess(a, 1, stdout="", stderr="Invalid API key")

    # Ação e Validação
    with pytest.raises(ErroTraducao):
        traduzir(["so uma linha"], "A", "B", executar=executar)


def test_cli_ausente_vira_erro_de_traducao():
    # Cenário
    def executar(*a, **k):
        raise FileNotFoundError("claude")

    # Ação e Validação
    with pytest.raises(ErroTraducao):
        traduzir(["so uma linha"], "A", "B", executar=executar)


def test_letra_inteira_vai_no_prompt_mas_so_linhas_unicas_sao_pedidas():
    # Cenário
    enviado = {}

    def executar(comando, input, **k):
        enviado["comando"], enviado["prompt"] = comando, input
        return resposta("Me ame", "Volte")(comando)

    # Ação
    traduzir(["Love me", "Come back", "Love me"], "Artista", "Música", executar=executar)

    # Validação
    assert enviado["prompt"].count("Love me") == 3
    assert "1. Love me" in enviado["prompt"]
    assert "2. Come back" in enviado["prompt"]
    assert "3." not in enviado["prompt"]


def test_tradutor_roda_sem_nenhuma_ferramenta():
    # Cenário
    enviado = {}

    def executar(comando, input, **k):
        enviado["comando"] = comando
        return resposta("Oi")(comando)

    # Ação
    traduzir(["Hi there"], "A", "B", executar=executar)

    # Validação
    posicao = enviado["comando"].index("--tools")
    assert enviado["comando"][posicao + 1] == ""


def test_letra_so_de_vocalizacao_nao_chama_o_tradutor():
    # Cenário
    def executar(*a, **k):
        raise AssertionError("não deveria chamar")

    # Ação
    saida = traduzir(["Oh oh", "La la la"], "A", "B", executar=executar)

    # Validação
    assert saida == ["", ""]


def test_falta_de_login_vira_um_erro_proprio():
    # Cenário: o CLI responde com sucesso de processo, mas avisa que não há login
    saida = json.dumps({"is_error": True, "result": "Not logged in · Please run /login"})

    def executar(*a, **k):
        return subprocess.CompletedProcess(a, 1, stdout=saida, stderr="")

    # Ação e Validação
    with pytest.raises(ErroLogin):
        traduzir(["so uma linha"], "A", "B", executar=executar)


def test_falta_de_login_nao_tenta_de_novo():
    # Cenário
    chamadas = []

    def executar(*a, **k):
        chamadas.append(a)
        return subprocess.CompletedProcess(a, 1, stdout="", stderr="Invalid API key")

    # Ação e Validação
    with pytest.raises(ErroLogin):
        traduzir(["so uma linha"], "A", "B", executar=executar)
    assert len(chamadas) == 1
