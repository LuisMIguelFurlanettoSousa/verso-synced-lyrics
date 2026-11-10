import io
import json
import os
import sys
from unittest.mock import Mock

import pytest

from verso.alinhamento import palavras_de_exibicao
from verso.preparo import FORMATO_MUSICA, ArquivoGrande, Preparos, Servicos, analisar_real
from verso.traducao import ErroTraducao
from verso.youtube import AudioNaoEncontrado


class ImediatoExecutor:
    def submit(self, funcao, *args):
        funcao(*args)


LETRA = {"artistName": "A", "trackName": "B", "duration": 10.0, "syncedLyrics": "[00:01.00]ola mundo"}
OUVIDAS = [{"p": "ola", "i": 1.0, "f": 1.5}, {"p": "mundo", "i": 1.5, "f": 2.0}]
PRECISOS = [{"ini": 1.0, "fim": 2.0, "palavras": [[1.0, 1.5], [1.5, 2.0]]}]


@pytest.fixture
def servicos(tmp_path):
    def obter_audio(artista, musica, letras, pasta):
        fonte = pasta / "fonte.webm"
        fonte.write_bytes(b"audio")
        return fonte, letras[0]

    def converter(origem, destino):
        destino.write_bytes(b"mp3")

    return Servicos(buscar_letras=Mock(return_value=[LETRA]), obter_audio=Mock(side_effect=obter_audio),
                    analisar=Mock(return_value=(OUVIDAS, PRECISOS)), traduzir=Mock(return_value=["olá, mundo"]),
                    converter=Mock(side_effect=converter), duracao=Mock(return_value=10.0))


def novo(tmp_path, servicos):
    return Preparos(tmp_path, servicos, executor=ImediatoExecutor())


def enviar(preparos, conteudo=b"bytes do mp3"):
    return preparos.salvar_envio(io.BytesIO(conteudo))


def test_preparo_completo_entrega_a_musica_com_palavras_e_traducao(tmp_path, servicos):
    # Cenário
    preparos = novo(tmp_path, servicos)

    # Ação
    id_ = preparos.iniciar("A", "B")
    situacao = preparos.situacao(id_)

    # Validação
    assert situacao["estado"] == "pronta"
    linha = situacao["musica"]["linhas"][0]
    assert linha["pt"] == "olá, mundo"
    assert linha["sincronia"] == "palavras"
    assert linha["palavras"] == palavras_de_exibicao("ola mundo", [[1.0, 1.5], [1.5, 2.0]])
    assert (situacao["musica"]["artista"], situacao["musica"]["musica"], situacao["musica"]["duracao"]) == ("A", "B", 10.0)


def test_falha_na_traducao_preserva_a_analise_e_nova_tentativa_so_traduz(tmp_path, servicos):
    # Cenário
    servicos.traduzir = Mock(side_effect=[ErroTraducao("sem token"), ["tradução"]])
    preparos = novo(tmp_path, servicos)

    # Ação
    id_ = preparos.iniciar("A", "B")
    primeira = preparos.situacao(id_)
    preparos.iniciar("A", "B")
    segunda = preparos.situacao(id_)

    # Validação
    assert primeira == {"estado": "erro", "erro": "TRADUCAO"}
    assert segunda["estado"] == "pronta"
    servicos.analisar.assert_called_once()


def test_musica_ja_pronta_nao_processa_de_novo(tmp_path, servicos):
    # Cenário
    preparos = novo(tmp_path, servicos)
    preparos.iniciar("A", "B")

    # Ação
    preparos.iniciar("A", "B")

    # Validação
    servicos.analisar.assert_called_once()


def test_musica_pronta_continua_disponivel_depois_de_reiniciar(tmp_path, servicos):
    # Cenário
    id_ = novo(tmp_path, servicos).iniciar("A", "B")

    # Ação
    situacao = novo(tmp_path, servicos).situacao(id_)

    # Validação
    assert situacao["estado"] == "pronta"


def test_sem_letra_informa_o_erro(tmp_path, servicos):
    # Cenário
    servicos.buscar_letras = Mock(return_value=[])
    preparos = novo(tmp_path, servicos)

    # Ação
    id_ = preparos.iniciar("A", "B")

    # Validação
    assert preparos.situacao(id_) == {"estado": "erro", "erro": "SEM_LETRA"}


def test_audio_nao_encontrado_informa_o_erro(tmp_path, servicos):
    # Cenário
    servicos.obter_audio = Mock(side_effect=AudioNaoEncontrado("x"))
    preparos = novo(tmp_path, servicos)

    # Ação
    id_ = preparos.iniciar("A", "B")

    # Validação
    assert preparos.situacao(id_) == {"estado": "erro", "erro": "AUDIO_NAO_ENCONTRADO"}


def test_letra_que_nao_bate_com_o_audio_informa_o_erro(tmp_path, servicos):
    # Cenário: o Whisper ouviu outra coisa
    servicos.analisar = Mock(return_value=([{"p": "xyzzy", "i": 1.0, "f": 2.0}], [None]))
    preparos = novo(tmp_path, servicos)

    # Ação
    id_ = preparos.iniciar("A", "B")

    # Validação
    assert preparos.situacao(id_) == {"estado": "erro", "erro": "ALINHAMENTO_RUIM"}
    servicos.traduzir.assert_not_called()


def test_falha_na_analise_informa_o_erro(tmp_path, servicos):
    # Cenário
    servicos.analisar = Mock(side_effect=RuntimeError("demucs quebrou"))
    preparos = novo(tmp_path, servicos)

    # Ação
    id_ = preparos.iniciar("A", "B")

    # Validação
    assert preparos.situacao(id_) == {"estado": "erro", "erro": "ANALISE"}


def test_letra_colada_nao_consulta_o_lrclib(tmp_path, servicos):
    # Cenário
    preparos = novo(tmp_path, servicos)
    envio = enviar(preparos)

    # Ação
    id_ = preparos.iniciar("A", "B", envio=envio, letra="[Verse]\nola mundo\n")

    # Validação
    servicos.buscar_letras.assert_not_called()
    servicos.obter_audio.assert_not_called()
    assert preparos.situacao(id_)["musica"]["linhas"][0]["en"] == "ola mundo"


def test_arquivo_enviado_nao_busca_audio_e_usa_a_letra_de_duracao_mais_proxima(tmp_path, servicos):
    # Cenário
    distante = {**LETRA, "duration": 300.0, "syncedLyrics": "[00:01.00]linha distante"}
    servicos.buscar_letras = Mock(return_value=[distante, LETRA])
    preparos = novo(tmp_path, servicos)
    envio = enviar(preparos)

    # Ação
    id_ = preparos.iniciar("A", "B", envio=envio)

    # Validação
    servicos.obter_audio.assert_not_called()
    assert preparos.situacao(id_)["musica"]["linhas"][0]["en"] == "ola mundo"


def test_arquivos_diferentes_da_mesma_musica_ficam_separados(tmp_path, servicos):
    # Cenário
    preparos = novo(tmp_path, servicos)

    # Ação
    um = preparos.iniciar("A", "B", envio=enviar(preparos, b"versao 1"))
    outro = preparos.iniciar("A", "B", envio=enviar(preparos, b"versao 2"))

    # Validação
    assert um != outro


def test_envio_desconhecido_nao_resolve_para_nenhum_caminho(tmp_path, servicos):
    # Cenário
    preparos = novo(tmp_path, servicos)

    # Ação e Validação
    assert preparos.caminho_envio("../../etc/passwd") is None


def test_id_invalido_nao_tem_situacao_nem_audio(tmp_path, servicos):
    # Cenário
    preparos = novo(tmp_path, servicos)

    # Ação e Validação
    assert preparos.situacao("../../etc") is None
    assert preparos.caminho_audio("../../etc") is None


def test_musica_gravada_em_disco_e_json_valido(tmp_path, servicos):
    # Cenário
    preparos = novo(tmp_path, servicos)

    # Ação
    id_ = preparos.iniciar("A", "B")

    # Validação
    gravado = json.loads((tmp_path / "musicas" / id_ / "musica.json").read_text(encoding="utf-8"))
    assert gravado["id"] == id_
    assert not list((tmp_path / "musicas" / id_).glob("*.tmp"))


def test_erro_de_rede_no_lrclib_vira_sem_letra(tmp_path, servicos):
    # Cenário
    servicos.buscar_letras = Mock(side_effect=OSError("sem rede"))
    preparos = novo(tmp_path, servicos)

    # Ação
    id_ = preparos.iniciar("A", "B")

    # Validação
    assert preparos.situacao(id_) == {"estado": "erro", "erro": "SEM_LETRA"}


def test_nova_tentativa_com_o_mesmo_arquivo_mantem_o_id(tmp_path, servicos):
    # Cenário
    servicos.traduzir = Mock(side_effect=[ErroTraducao("sem token"), ["tradução"]])
    preparos = novo(tmp_path, servicos)
    envio = enviar(preparos)

    # Ação
    primeiro = preparos.iniciar("A", "B", envio=envio)
    segundo = preparos.iniciar("A", "B", envio=envio)

    # Validação
    assert primeiro == segundo
    assert preparos.situacao(segundo)["estado"] == "pronta"
    assert preparos.caminho_envio(envio) is None


def test_arquivo_acima_do_limite_e_recusado_e_nao_fica_em_disco(tmp_path, servicos):
    # Cenário
    preparos = novo(tmp_path, servicos)
    preparos.limite_envio = 10

    # Ação e Validação
    with pytest.raises(ArquivoGrande):
        preparos.salvar_envio(io.BytesIO(b"x" * 11))
    assert not list((tmp_path / "envios").iterdir())


def escrever_analisador(pasta, codigo):
    script = pasta / "analisador.py"
    script.write_text(codigo, encoding="utf-8")
    return [sys.executable, "-I", str(script)]


def test_analise_real_repassa_as_etapas_e_devolve_o_resultado(tmp_path):
    # Cenário
    comando = escrever_analisador(tmp_path, """
import json, sys
print("ruído qualquer")
print("ETAPA voz", flush=True)
print("ETAPA palavras", flush=True)
open(sys.argv[4], "w").write(json.dumps({"ouvidas": ["o"], "precisos": ["p"]}))
""")
    etapas = []

    # Ação
    resultado = analisar_real(tmp_path / "a.mp3", tmp_path, ["ola mundo"], etapas.append, comando=comando)

    # Validação
    assert resultado == (["o"], ["p"])
    assert etapas == ["voz", "palavras"]


def test_analise_real_com_falha_levanta_erro(tmp_path):
    # Cenário
    comando = escrever_analisador(tmp_path, "import sys; sys.exit(3)")

    # Ação e Validação
    with pytest.raises(RuntimeError):
        analisar_real(tmp_path / "a.mp3", tmp_path, ["ola"], lambda e: None, comando=comando)


class ParadoExecutor:
    def submit(self, funcao, *args):
        pass


def test_musica_esperando_a_anterior_aparece_na_fila(tmp_path, servicos):
    # Cenário: o único trabalhador está ocupado com outra música
    preparos = Preparos(tmp_path, servicos, executor=ParadoExecutor())

    # Ação
    id_ = preparos.iniciar("A", "B")

    # Validação
    assert preparos.situacao(id_) == {"estado": "preparando", "etapa": "fila"}


def test_musica_salva_no_formato_antigo_ganha_tempo_por_palavra_sem_refazer_a_analise(tmp_path, servicos):
    # Cenário: o arquivo foi gravado quando linha não confirmada ficava sem tempo por palavra
    ouvidas = OUVIDAS + [{"p": "bom", "i": 3.0, "f": 3.5}, {"p": "dia", "i": 3.5, "f": 4.0}]
    precisos = PRECISOS + [{"ini": 3.0, "fim": 4.0, "palavras": [[3.0, 3.5], [3.5, 4.0]]},
                           {"ini": 5.0, "fim": 6.0, "palavras": [[5.0, 5.5], [5.5, 6.0]]}]
    servicos.analisar = Mock(return_value=(ouvidas, precisos))
    letra = "[00:01.00]ola mundo\n[00:03.00]bom dia\n[00:05.00]tres quatro"
    servicos.buscar_letras = Mock(return_value=[{**LETRA, "syncedLyrics": letra}])
    servicos.traduzir = Mock(return_value=["olá, mundo", "bom dia", "três quatro"])
    preparos = novo(tmp_path, servicos)
    id_ = preparos.iniciar("A", "B")
    arquivo = tmp_path / "musicas" / id_ / "musica.json"
    antigo = json.loads(arquivo.read_text(encoding="utf-8"))
    del antigo["formato"]
    antigo["linhas"][2].update(sincronia="aproximada", palavras=[{"texto": "tres", "ini": None, "fim": None},
                                                                  {"texto": "quatro", "ini": None, "fim": None}])
    arquivo.write_text(json.dumps(antigo), encoding="utf-8")

    # Ação
    situacao = preparos.situacao(id_)

    # Validação
    linha = situacao["musica"]["linhas"][2]
    assert linha["sincronia"] == "estimada"
    assert linha["palavras"][0] == {"texto": "tres", "ini": 5.0, "fim": 5.5}
    assert linha["pt"] == "três quatro"
    servicos.analisar.assert_called_once()
    assert json.loads(arquivo.read_text(encoding="utf-8"))["formato"] == FORMATO_MUSICA


def musica_pronta(preparos, nome, instante, artista="A", id_=None):
    """Cria no disco uma música já preparada e fixa a hora em que ela ficou pronta."""
    id_ = id_ or f"a-{nome}"
    pasta = preparos.musicas / id_
    pasta.mkdir()
    (pasta / "musica.json").write_text(json.dumps({"id": id_, "artista": artista, "musica": nome}), encoding="utf-8")
    os.utime(pasta / "musica.json", (instante, instante))
    return id_


def test_recentes_traz_a_ultima_tocada_primeiro(tmp_path, servicos):
    # Cenário
    preparos = novo(tmp_path, servicos)
    antiga = musica_pronta(preparos, "antiga", 100)
    musica_pronta(preparos, "nova", 200)

    # Ação
    preparos.marcar_tocada(antiga)

    # Validação
    assert [m["musica"] for m in preparos.recentes()] == ["antiga", "nova"]


def test_recentes_sem_nenhuma_tocada_segue_a_hora_em_que_ficaram_prontas(tmp_path, servicos):
    # Cenário
    preparos = novo(tmp_path, servicos)
    musica_pronta(preparos, "antiga", 100)
    id_nova = musica_pronta(preparos, "nova", 200)

    # Ação
    recentes = preparos.recentes()

    # Validação
    assert recentes == [{"id": id_nova, "artista": "A", "musica": "nova"}, {"id": "a-antiga", "artista": "A", "musica": "antiga"}]


def test_recentes_junta_versoes_da_mesma_musica_e_fica_com_a_mais_recente(tmp_path, servicos):
    # Cenário: a mesma música veio por envio e pelo YouTube
    preparos = novo(tmp_path, servicos)
    musica_pronta(preparos, "igual", 100, id_="a-igual-envio")
    musica_pronta(preparos, "igual", 200, id_="a-igual-youtube")

    # Ação
    recentes = preparos.recentes()

    # Validação
    assert [m["id"] for m in recentes] == ["a-igual-youtube"]


def test_recentes_mostra_no_maximo_cinco_musicas(tmp_path, servicos):
    # Cenário
    preparos = novo(tmp_path, servicos)
    for n in range(7):
        musica_pronta(preparos, f"m{n}", 100 + n)

    # Ação
    recentes = preparos.recentes()

    # Validação
    assert [m["musica"] for m in recentes] == ["m6", "m5", "m4", "m3", "m2"]


def test_recentes_ignora_musica_que_ainda_nao_ficou_pronta(tmp_path, servicos):
    # Cenário
    preparos = novo(tmp_path, servicos)
    (preparos.musicas / "a-pela-metade").mkdir()

    # Ação
    recentes = preparos.recentes()

    # Validação
    assert recentes == []


@pytest.mark.parametrize("id_", ["nao-existe", "../../etc"])
def test_marcar_tocada_recusa_id_invalido_ou_desconhecido(tmp_path, servicos, id_):
    # Cenário
    preparos = novo(tmp_path, servicos)

    # Ação
    marcou = preparos.marcar_tocada(id_)

    # Validação
    assert marcou is False
    assert list(preparos.musicas.iterdir()) == []


def test_recentes_junta_versoes_com_grafia_diferente(tmp_path, servicos):
    # Cenário: um registro usa apóstrofo reto e o outro, curvo
    preparos = novo(tmp_path, servicos)
    musica_pronta(preparos, "Don't Stop", 100, id_="a-reto")
    musica_pronta(preparos, "Don’t Stop", 200, id_="a-curvo")

    # Ação
    recentes = preparos.recentes()

    # Validação
    assert [m["id"] for m in recentes] == ["a-curvo"]


def test_remontar_musica_antiga_nao_muda_a_ordem_das_recentes(tmp_path, servicos):
    # Cenário
    preparos = novo(tmp_path, servicos)
    id_ = preparos.iniciar("A", "B")
    caminho = preparos.musicas / id_ / "musica.json"
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    del dados["formato"]
    caminho.write_text(json.dumps(dados), encoding="utf-8")
    os.utime(caminho, (100, 100))

    # Ação
    preparos.situacao(id_)

    # Validação
    assert caminho.stat().st_mtime == 100
