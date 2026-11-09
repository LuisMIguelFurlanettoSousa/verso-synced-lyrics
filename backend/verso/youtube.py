"""Acha e baixa o áudio de uma música quando a pessoa só informou o nome."""
import json
import re
import subprocess

from verso.letra import letra_mais_proxima, normalizar, partes_do_titulo, versao_alterada

TOLERANCIA_SEGUNDOS = 3
CANDIDATOS_YOUTUBE = 10
CLIPE_OFICIAL = re.compile(r"official (music )?video|clipe oficial|videoclipe")


class AudioNaoEncontrado(Exception):
    pass


def url_video(id_video):
    # Há IDs que começam com hífen; passados soltos, o yt-dlp os leria como opção.
    return f"https://www.youtube.com/watch?v={id_video}"


def tipo_video(video):
    """Menor é melhor. Clipe oficial fica por último porque costuma ter introdução encenada."""
    titulo = normalizar(video.get("title"))
    if (video.get("channel") or "").endswith(" - Topic") or "official audio" in titulo or "audio oficial" in titulo:
        return 0
    return 2 if CLIPE_OFICIAL.search(titulo) else 1


def primeiro_credito(artista):
    return re.split(r",|&|\s(?:feat\.?|ft\.?|x)\s", artista, flags=re.I)[0].strip()


def video_compativel(video, artista, musica):
    titulo = normalizar(video.get("title"))
    canal = normalizar(video.get("channel"))
    return (video.get("duration") is not None
            and normalizar(musica) in partes_do_titulo(video.get("title"))
            and normalizar(primeiro_credito(artista)) in f"{titulo} {canal}"
            and not versao_alterada(video.get("title"), f"{musica} {artista}"))


def escolher(letras, videos, artista, musica):
    """Melhor par (letra, vídeo, diferença em segundos) dentro da tolerância, ou None."""
    pares = []
    for video in videos:
        if video_compativel(video, artista, musica):
            letra, diferenca = letra_mais_proxima(letras, video["duration"])
            if diferenca <= TOLERANCIA_SEGUNDOS:
                pares.append((tipo_video(video), diferenca, letra, video))
    if not pares:
        return None
    _, diferenca, letra, video = min(pares, key=lambda p: p[:2])
    return letra, video, diferenca


def rodar_yt_dlp(*args):
    return subprocess.run(["yt-dlp", "--no-warnings", *args], capture_output=True, text=True, check=True).stdout


def buscar_videos(artista, musica):
    alvo = f"ytsearch{CANDIDATOS_YOUTUBE}:{artista} {musica} official audio"
    saida = rodar_yt_dlp("--flat-playlist", "--dump-json", "--", alvo)
    return [json.loads(l) for l in saida.splitlines() if l.startswith("{")]


def baixar_audio(id_video, pasta):
    for antigo in pasta.glob("fonte.*"):
        antigo.unlink()
    rodar_yt_dlp("--no-playlist", "-f", "bestaudio/best", "-o", str(pasta / "fonte.%(ext)s"), "--", url_video(id_video))
    return next(pasta.glob("fonte.*"))


def obter_audio(artista, musica, letras, pasta):
    """Baixa o melhor áudio para a música e devolve (arquivo, letra que combina com ele)."""
    try:
        escolha = escolher(letras, buscar_videos(artista, musica), artista, musica)
        if escolha is None:
            raise AudioNaoEncontrado(f"{artista} - {musica}")
        letra, video, _ = escolha
        return baixar_audio(video["id"], pasta), letra
    except subprocess.CalledProcessError as erro:
        raise AudioNaoEncontrado(f"{artista} - {musica}") from erro
