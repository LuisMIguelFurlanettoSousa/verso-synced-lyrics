import json
import subprocess

import pytest

from verso.traducao import ESPERA_ENTRE_LINHAS_S, ErroTraducao, interpretar_google, traduzir, traduzir_local


COM_TOKEN = {"CLAUDE_CODE_OAUTH_TOKEN": "token"}


def google_fora_do_ar(texto):
    raise OSError("sem rede")


def local_fora_do_ar(linhas):
    raise ErroTraducao("sem tradutor local")


def via_claude(linhas, artista, musica, executar):
    return traduzir(linhas, artista, musica, executar=executar, ambiente=COM_TOKEN, consultar=google_fora_do_ar,
                    local=local_fora_do_ar)


def resposta(*traducoes):
    saida = json.dumps({"is_error": False, "structured_output": {"traducoes": list(traducoes)}})
    return lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout=saida, stderr="")


def test_refrao_recebe_a_mesma_traducao_e_vocalizacao_fica_vazia():
    # Cenário
    linhas = ["Love me", "Oh oh", "Love me."]

    # Ação
    saida = via_claude(linhas, "A", "B", executar=resposta("Me ame"))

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
        via_claude(["so uma linha"], "A", "B", executar=executar)
    assert len(chamadas) == 2


def test_cli_sem_login_vira_erro_de_traducao():
    # Cenário
    def executar(*a, **k):
        return subprocess.CompletedProcess(a, 1, stdout="", stderr="Invalid API key")

    # Ação e Validação
    with pytest.raises(ErroTraducao):
        via_claude(["so uma linha"], "A", "B", executar=executar)


def test_cli_ausente_vira_erro_de_traducao():
    # Cenário
    def executar(*a, **k):
        raise FileNotFoundError("claude")

    # Ação e Validação
    with pytest.raises(ErroTraducao):
        via_claude(["so uma linha"], "A", "B", executar=executar)


def test_letra_inteira_vai_no_prompt_mas_so_linhas_unicas_sao_pedidas():
    # Cenário
    enviado = {}

    def executar(comando, input, **k):
        enviado["comando"], enviado["prompt"] = comando, input
        return resposta("Me ame", "Volte")(comando)

    # Ação
    via_claude(["Love me", "Come back", "Love me"], "Artista", "Música", executar=executar)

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
    via_claude(["Hi there"], "A", "B", executar=executar)

    # Validação
    posicao = enviado["comando"].index("--tools")
    assert enviado["comando"][posicao + 1] == ""


def test_letra_so_de_vocalizacao_nao_chama_o_tradutor():
    # Cenário
    def executar(*a, **k):
        raise AssertionError("não deveria chamar")

    # Ação
    saida = via_claude(["Oh oh", "La la la"], "A", "B", executar=executar)

    # Validação
    assert saida == ["", ""]


def sem_token_nao_chama(*a, **k):
    raise AssertionError("não deveria chamar o Claude")


def test_sem_token_traduz_tudo_numa_chamada_so():
    # Cenário
    chamadas = []

    def consultar(texto):
        chamadas.append(texto)
        return "Me ame\nVolte"

    # Ação
    saida = traduzir(["Love me", "Oh oh", "Come back", "Love me."], "A", "B", executar=sem_token_nao_chama, ambiente={},
                     consultar=consultar)

    # Validação
    assert saida == ["Me ame", "", "Volte", "Me ame"]
    assert chamadas == ["Love me\nCome back"]


def test_com_token_nao_consulta_o_google():
    # Cenário
    def consultar(texto):
        raise AssertionError("não deveria chamar o Google")

    # Ação
    saida = traduzir(["Hi there"], "A", "B", executar=resposta("Oi"), ambiente=COM_TOKEN, consultar=consultar)

    # Validação
    assert saida == ["Oi"]


def test_token_invalido_nao_trava_e_usa_o_google():
    # Cenário
    def executar(*a, **k):
        return subprocess.CompletedProcess(a, 1, stdout="", stderr="Invalid API key")

    # Ação
    saida = traduzir(["Hi there"], "A", "B", executar=executar, ambiente=COM_TOKEN, consultar=lambda texto: "Oi")

    # Validação
    assert saida == ["Oi"]


def test_numero_errado_de_linhas_traduz_uma_por_uma():
    # Cenário: o bloco voltou com as linhas emendadas
    def consultar(texto):
        return "tudo emendado" if "\n" in texto else texto.upper()

    # Ação
    saida = traduzir(["um", "dois"], "A", "B", executar=sem_token_nao_chama, ambiente={}, consultar=consultar)

    # Validação
    assert saida == ["UM", "DOIS"]


def test_letra_longa_e_dividida_sem_perder_a_ordem():
    # Cenário: cada linha tem 3 mil caracteres, e o limite por chamada é 4,5 mil
    linhas = [("a" * 2999) + str(i) for i in range(3)]
    chamadas = []

    def consultar(texto):
        chamadas.append(texto)
        return texto

    # Ação
    saida = traduzir(linhas, "A", "B", executar=sem_token_nao_chama, ambiente={}, consultar=consultar)

    # Validação
    assert saida == linhas
    assert len(chamadas) == 3


def test_google_e_tradutor_local_fora_do_ar_viram_erro_de_traducao():
    # Cenário e Ação e Validação
    with pytest.raises(ErroTraducao):
        traduzir(["Hi there"], "A", "B", executar=sem_token_nao_chama, ambiente={}, consultar=google_fora_do_ar,
                 local=local_fora_do_ar)


def test_google_recusando_passa_as_linhas_unicas_para_o_tradutor_local():
    # Cenário: o refrão aparece duas vezes e o Google recusa o pedido
    recebidas = []

    def local(linhas):
        recebidas.extend(linhas)
        return ["Oi", "Tchau"]

    # Ação
    saida = traduzir(["Hi there", "Bye now", "Hi there"], "A", "B", executar=sem_token_nao_chama, ambiente={},
                     consultar=google_fora_do_ar, local=local)

    # Validação
    assert recebidas == ["Hi there", "Bye now"]
    assert saida == ["Oi", "Tchau", "Oi"]


def processo(codigo=0, saida=""):
    return lambda *a, **k: subprocess.CompletedProcess(a, codigo, stdout=saida, stderr="falhou")


def test_tradutor_local_devolve_uma_traducao_por_linha():
    # Cenário: bibliotecas podem escrever avisos antes do resultado
    executar = processo(saida='aviso qualquer\n["Oi", "Tchau"]\n')

    # Ação
    saida = traduzir_local(["Hi", "Bye"], executar=executar)

    # Validação
    assert saida == ["Oi", "Tchau"]


@pytest.mark.parametrize("executar", [processo(codigo=1), processo(saida=""), processo(saida="nao e json"),
                                      processo(saida='["so uma"]'), processo(saida='{"a": 1, "b": 2}')])
def test_tradutor_local_com_problema_vira_erro_de_traducao(executar):
    # Cenário e Ação e Validação
    with pytest.raises(ErroTraducao):
        traduzir_local(["Hi", "Bye"], executar=executar)


def test_tradutor_local_ausente_vira_erro_de_traducao():
    # Cenário
    def executar(*a, **k):
        raise OSError("python não encontrado")

    # Ação e Validação
    with pytest.raises(ErroTraducao):
        traduzir_local(["Hi"], executar=executar)


def test_resposta_do_google_junta_os_trechos_e_ignora_os_vazios():
    # Cenário
    dados = [[["Oi\n", "Hi\n", None], ["Tchau", "Bye", None], [None, None, "translit"]], None, "en"]

    # Ação
    texto = interpretar_google(dados)

    # Validação
    assert texto == "Oi\nTchau"


def test_resposta_estranha_do_google_vira_erro():
    # Cenário e Ação e Validação
    with pytest.raises(ErroTraducao):
        interpretar_google({"erro": "algo mudou"})


def test_traducao_linha_a_linha_espera_entre_as_consultas():
    # Cenário: o bloco volta sem a separação das linhas, e o Verso manda uma por uma
    respostas = iter(["tudo junto", "um", "dois"])
    esperas = []

    # Ação
    saida = traduzir(["one", "two"], "A", "B", executar=sem_token_nao_chama, ambiente={},
                     consultar=lambda texto: next(respostas), esperar=esperas.append)

    # Validação
    assert saida == ["um", "dois"]
    assert esperas == [ESPERA_ENTRE_LINHAS_S, ESPERA_ENTRE_LINHAS_S]
