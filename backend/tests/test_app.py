import subprocess
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from verso.app import criar_app
from verso.preparo import Preparos, Servicos


class ImediatoExecutor:
    def submit(self, funcao, *args):
        funcao(*args)


LETRA = {"artistName": "A", "trackName": "B", "duration": 10.0, "syncedLyrics": "[00:01.00]ola mundo"}
OUVIDAS = [{"p": "ola", "i": 1.0, "f": 1.5}, {"p": "mundo", "i": 1.5, "f": 2.0}]
PRECISOS = [{"ini": 1.0, "fim": 2.0, "palavras": [[1.0, 1.5], [1.5, 2.0]]}]


def gerar_audio(destino, *metadados):
    args = [a for chave, valor in metadados for a in ("-metadata", f"{chave}={valor}")]
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
                    *args, str(destino)], check=True)
    return destino


@pytest.fixture
def buscar():
    return Mock(return_value=[{"artista": "A", "musica": "B", "duracao": 10.0}])


@pytest.fixture
def cliente(tmp_path, buscar):
    def obter_audio(artista, musica, letras, pasta):
        fonte = pasta / "fonte.webm"
        fonte.write_bytes(b"audio")
        return fonte, letras[0]

    def converter(origem, destino):
        destino.write_bytes(bytes(range(256)) * 4)

    servicos = Servicos(buscar_letras=Mock(return_value=[LETRA]), obter_audio=obter_audio,
                        analisar=Mock(return_value=(OUVIDAS, PRECISOS)), traduzir=Mock(return_value=["olá, mundo"]),
                        converter=converter, duracao=Mock(return_value=10.0))
    preparos = Preparos(tmp_path / "dados", servicos, executor=ImediatoExecutor())
    return TestClient(criar_app(preparos, buscar_candidatos=buscar))


def test_arquivo_de_texto_e_recusado(cliente):
    # Cenário
    arquivos = {"arquivo": ("musica.mp3", b"nao sou audio", "audio/mpeg")}

    # Ação
    resposta = cliente.post("/api/identificar", files=arquivos)

    # Validação
    assert resposta.status_code == 415
    assert resposta.json() == {"erro": "NAO_E_AUDIO"}


def test_arquivo_grande_demais_e_recusado(cliente):
    # Cenário
    cliente.app.state.preparos.limite_envio = 10
    arquivos = {"arquivo": ("musica.mp3", b"x" * 11, "audio/mpeg")}

    # Ação
    resposta = cliente.post("/api/identificar", files=arquivos)

    # Validação
    assert resposta.status_code == 413
    assert resposta.json() == {"erro": "ARQUIVO_GRANDE"}


def test_etiquetas_guiam_a_busca_quando_o_nome_do_arquivo_nao_ajuda(cliente, buscar, tmp_path):
    # Cenário
    audio = gerar_audio(tmp_path / "x.mp3", ("artist", "Ravyn Lenae"), ("title", "Love Me Not"))

    # Ação
    resposta = cliente.post("/api/identificar", files={"arquivo": ("track01.mp3", audio.read_bytes(), "audio/mpeg")})

    # Validação
    corpo = resposta.json()
    assert resposta.status_code == 200
    assert (corpo["artista"], corpo["musica"]) == ("Ravyn Lenae", "Love Me Not")
    assert len(corpo["envio"]) == 32
    buscar.assert_called_once_with("Ravyn Lenae Love Me Not")


def test_candidatos_saem_ordenados_pela_duracao_mais_proxima_do_arquivo(cliente, buscar, tmp_path):
    # Cenário: o arquivo tem cerca de 1 segundo
    buscar.return_value = [{"artista": "A", "musica": "Longa", "duracao": 200}, {"artista": "A", "musica": "Curta", "duracao": 2}]
    audio = gerar_audio(tmp_path / "x.mp3", ("title", "Qualquer"))

    # Ação
    resposta = cliente.post("/api/identificar", files={"arquivo": ("x.mp3", audio.read_bytes(), "audio/mpeg")})

    # Validação
    assert [c["musica"] for c in resposta.json()["candidatos"]] == ["Curta", "Longa"]


def test_arquivo_sem_pista_alguma_nao_busca_e_devolve_lista_vazia(cliente, buscar, tmp_path):
    # Cenário
    audio = gerar_audio(tmp_path / "x.mp3")

    # Ação
    resposta = cliente.post("/api/identificar", files={"arquivo": ("track01.mp3", audio.read_bytes(), "audio/mpeg")})

    # Validação
    assert resposta.json()["candidatos"] == []
    buscar.assert_not_called()


def test_busca_por_nome_devolve_candidatos(cliente):
    # Cenário e Ação
    resposta = cliente.get("/api/buscar", params={"q": "love me not"})

    # Validação
    assert resposta.json() == {"candidatos": [{"artista": "A", "musica": "B", "duracao": 10.0}]}


def test_busca_sem_rede_devolve_lista_vazia(cliente, buscar):
    # Cenário
    buscar.side_effect = OSError("sem rede")

    # Ação
    resposta = cliente.get("/api/buscar", params={"q": "love me not"})

    # Validação
    assert resposta.json() == {"candidatos": []}


def test_preparar_e_consultar_uma_musica(cliente):
    # Cenário e Ação
    criado = cliente.post("/api/musicas", json={"artista": "A", "musica": "B"})
    situacao = cliente.get(f"/api/musicas/{criado.json()['id']}")

    # Validação
    assert criado.status_code == 202
    assert situacao.json()["estado"] == "pronta"


def test_letra_colada_sem_arquivo_e_recusada(cliente):
    # Cenário e Ação
    resposta = cliente.post("/api/musicas", json={"artista": "A", "musica": "B", "letra": "ola mundo"})

    # Validação
    assert resposta.status_code == 422


def test_audio_responde_a_pedido_parcial(cliente):
    # Cenário
    id_ = cliente.post("/api/musicas", json={"artista": "A", "musica": "B"}).json()["id"]

    # Ação
    resposta = cliente.get(f"/api/musicas/{id_}/audio", headers={"Range": "bytes=0-99"})

    # Validação
    assert resposta.status_code == 206
    assert len(resposta.content) == 100
    assert resposta.headers["content-type"] == "audio/mpeg"


@pytest.mark.parametrize("caminho", ["/api/musicas/..%2f..%2fetc", "/api/musicas/INVALIDO!", "/api/musicas/nao-existe",
                                     "/api/musicas/nao-existe/audio", "/api/musicas/..%2f..%2fetc/audio"])
def test_id_invalido_ou_desconhecido_responde_404(cliente, caminho):
    # Cenário e Ação
    resposta = cliente.get(caminho)

    # Validação
    assert resposta.status_code == 404


def test_musica_preparada_aparece_nas_recentes(cliente):
    # Cenário
    id_ = cliente.post("/api/musicas", json={"artista": "A", "musica": "B"}).json()["id"]

    # Ação
    resposta = cliente.get("/api/musicas")

    # Validação
    assert resposta.json() == {"musicas": [{"id": id_, "artista": "A", "musica": "B"}]}


def test_marcar_como_tocada_responde_sem_corpo(cliente):
    # Cenário
    id_ = cliente.post("/api/musicas", json={"artista": "A", "musica": "B"}).json()["id"]

    # Ação
    resposta = cliente.post(f"/api/musicas/{id_}/tocada")

    # Validação
    assert resposta.status_code == 204
    assert resposta.content == b""


@pytest.mark.parametrize("caminho", ["/api/musicas/nao-existe/tocada", "/api/musicas/INVALIDO!/tocada"])
def test_marcar_como_tocada_musica_desconhecida_responde_404(cliente, caminho):
    # Cenário e Ação
    resposta = cliente.post(caminho)

    # Validação
    assert resposta.status_code == 404
    assert resposta.json() == {"erro": "NAO_ENCONTRADA"}


def test_pagina_e_servida_na_raiz(tmp_path, buscar):
    # Cenário
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("<h1>Verso</h1>", encoding="utf-8")
    servicos = Servicos(*[Mock() for _ in range(6)])
    app = criar_app(Preparos(tmp_path / "d", servicos, executor=ImediatoExecutor()), pasta_web=web, buscar_candidatos=buscar)

    # Ação
    resposta = TestClient(app).get("/")

    # Validação
    assert "Verso" in resposta.text
