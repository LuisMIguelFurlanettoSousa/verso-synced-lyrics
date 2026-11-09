import subprocess

import pytest

from verso.identificar import adivinhar_do_nome, converter_para_mp3, descrever, duracao_audio, e_audio


def gerar_audio(destino, *metadados):
    args = [a for chave, valor in metadados for a in ("-metadata", f"{chave}={valor}")]
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
                    *args, str(destino)], check=True)
    return destino


@pytest.mark.parametrize("nome, esperado", [
    ("Ravyn Lenae - Love Me Not.mp3", ("Ravyn Lenae", "Love Me Not")),
    ("03. Love Me Not (Official Video).mp3", (None, "Love Me Not")),
    ("Ravyn_Lenae_-_Love_Me_Not.mp3", ("Ravyn Lenae", "Love Me Not")),
    ("track01.mp3", (None, None)),
    ("Faixa 3.mp3", (None, None)),
    ("20240101.mp3", (None, None)),
])
def test_adivinhar_do_nome(nome, esperado):
    # Cenário e Ação
    resultado = adivinhar_do_nome(nome)

    # Validação
    assert resultado == esperado


def test_arquivo_de_texto_nao_e_audio(tmp_path):
    # Cenário
    falso = tmp_path / "musica.mp3"
    falso.write_text("não sou uma música", encoding="utf-8")

    # Ação e Validação
    assert e_audio(falso) is False


def test_mp3_de_verdade_e_audio(tmp_path):
    # Cenário
    arquivo = gerar_audio(tmp_path / "ok.mp3")

    # Ação e Validação
    assert e_audio(arquivo) is True


def test_descrever_prefere_as_etiquetas_ao_nome_do_arquivo(tmp_path):
    # Cenário
    arquivo = gerar_audio(tmp_path / "x.mp3", ("artist", "Ravyn Lenae"), ("title", "Love Me Not"))

    # Ação
    dados = descrever(arquivo, "Outro - Nome.mp3")

    # Validação
    assert (dados["artista"], dados["musica"]) == ("Ravyn Lenae", "Love Me Not")
    assert dados["duracao"] == pytest.approx(1.0, abs=0.2)


def test_descrever_usa_o_nome_quando_nao_ha_etiquetas(tmp_path):
    # Cenário
    arquivo = gerar_audio(tmp_path / "x.mp3")

    # Ação
    dados = descrever(arquivo, "Ravyn Lenae - Love Me Not.mp3")

    # Validação
    assert (dados["artista"], dados["musica"]) == ("Ravyn Lenae", "Love Me Not")


def test_descrever_sem_pista_alguma_devolve_nulos(tmp_path):
    # Cenário
    arquivo = gerar_audio(tmp_path / "x.mp3", ("title", "Track 01"))

    # Ação
    dados = descrever(arquivo, "track01.mp3")

    # Validação
    assert (dados["artista"], dados["musica"]) == (None, None)


def test_converter_gera_mp3_de_mesma_duracao(tmp_path):
    # Cenário
    origem = gerar_audio(tmp_path / "origem.wav")
    destino = tmp_path / "audio.mp3"

    # Ação
    converter_para_mp3(origem, destino)

    # Validação
    assert e_audio(destino) is True
    assert duracao_audio(destino) == pytest.approx(1.0, abs=0.2)
