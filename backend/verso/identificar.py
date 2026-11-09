"""Descobre qual música está num arquivo de áudio e prepara o áudio para tocar."""
import json
import re
import subprocess
from pathlib import Path

GENERICO = re.compile(r"^(?:track|faixa|audio|áudio|music|musica|música|song|unknown|untitled|desconhecido|new recording)"
                      r"[\s_-]*\d*$|^\d+$", flags=re.I)
NUMERO_DE_FAIXA = re.compile(r"^\d{1,3}[.\s_-]+")
PARENTESES = re.compile(r"[(\[].*?[)\]]")
SEPARADOR = re.compile(r"\s+[-–—]\s+")


def _sondar(caminho):
    return subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:format_tags:stream=codec_type:stream_tags",
                           "-of", "json", str(caminho)], capture_output=True, text=True)


def _util(texto):
    """Devolve o texto limpo, ou None quando ele não diz qual é a música."""
    texto = (texto or "").strip()
    return None if not texto or GENERICO.match(texto) else texto


def e_audio(caminho):
    sondagem = _sondar(caminho)
    if sondagem.returncode:
        return False
    return any(s.get("codec_type") == "audio" for s in json.loads(sondagem.stdout).get("streams", []))


def adivinhar_do_nome(nome):
    """(artista, música) a partir do nome do arquivo. Cada parte é None quando não dá para saber."""
    limpo = PARENTESES.sub(" ", Path(nome).stem.replace("_", " ")).strip()
    limpo = re.sub(r"\s+", " ", NUMERO_DE_FAIXA.sub("", limpo))
    partes = SEPARADOR.split(limpo, maxsplit=1)
    if len(partes) == 2:
        return _util(partes[0]), _util(partes[1])
    return None, _util(limpo)


def _etiquetas(dados):
    """Etiquetas do arquivo e das faixas, com o nome em minúsculas: cada formato escreve de um jeito."""
    achadas = {}
    for bloco in [dados.get("format", {}), *dados.get("streams", [])]:
        for chave, valor in bloco.get("tags", {}).items():
            achadas.setdefault(chave.lower(), valor)
    return achadas


def descrever(caminho, nome_original):
    """Artista, música e duração. As etiquetas valem mais que o nome do arquivo."""
    dados = json.loads(_sondar(caminho).stdout)
    etiquetas = _etiquetas(dados)
    artista_nome, musica_nome = adivinhar_do_nome(nome_original)
    return {"artista": _util(etiquetas.get("artist")) or artista_nome,
            "musica": _util(etiquetas.get("title")) or musica_nome,
            "duracao": float(dados.get("format", {}).get("duration") or 0.0)}


def duracao_audio(caminho):
    return float(json.loads(_sondar(caminho).stdout)["format"]["duration"])


def converter_para_mp3(origem, destino):
    """MP3 de taxa constante: com taxa variável, o navegador erra a posição ao saltar."""
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(origem), "-vn", "-map_metadata", "-1",
                    "-codec:a", "libmp3lame", "-b:a", "192k", str(destino)], check=True, capture_output=True)
