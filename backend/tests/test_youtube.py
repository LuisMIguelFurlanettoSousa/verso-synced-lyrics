import subprocess
from unittest import mock

import pytest

from verso import youtube


def registro_letra():
    return {"artistName": "Banda", "trackName": "Canção", "duration": 200.0, "syncedLyrics": "[00:01.00]a"}


def test_sem_video_compativel_avisa_que_nao_achou(tmp_path):
    # Cenário
    with mock.patch.object(youtube, "buscar_videos", return_value=[]):
        # Ação e Validação
        with pytest.raises(youtube.AudioNaoEncontrado):
            youtube.obter_audio("Banda", "Canção", [registro_letra()], tmp_path)


def test_falha_do_yt_dlp_vira_audio_nao_encontrado(tmp_path):
    # Cenário
    erro = subprocess.CalledProcessError(1, "yt-dlp")
    with mock.patch.object(youtube, "buscar_videos", side_effect=erro):
        # Ação e Validação
        with pytest.raises(youtube.AudioNaoEncontrado):
            youtube.obter_audio("Banda", "Canção", [registro_letra()], tmp_path)


def test_devolve_o_arquivo_e_a_letra_da_escolha(tmp_path):
    # Cenário
    video = {"id": "abc", "title": "Banda - Canção", "channel": "Canal", "duration": 200}
    letra = registro_letra()
    baixado = tmp_path / "fonte.webm"
    with mock.patch.object(youtube, "buscar_videos", return_value=[video]), \
            mock.patch.object(youtube, "baixar_audio", return_value=baixado) as baixar:
        # Ação
        arquivo, escolhida = youtube.obter_audio("Banda", "Canção", [letra], tmp_path)

    # Validação
    assert (arquivo, escolhida) == (baixado, letra)
    baixar.assert_called_once_with("abc", tmp_path)
