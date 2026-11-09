"""Analisa o áudio de uma música: isola a voz, transcreve e mede o tempo de cada palavra.

Uso: python -m verso.analise_audio <áudio> <pasta de trabalho> <entrada.json> <saída.json>
     python -m verso.analise_audio --baixar-modelos

Entrada: {"linhas": [[palavras da linha], ...], "vocabulario": "..."}
Saída: {"ouvidas": [{"p", "i", "f"}, ...], "precisos": [{"ini", "fim", "palavras": [[ini, fim] ou null]} ou null, ...]}
Imprime "ETAPA voz" e "ETAPA palavras" conforme avança, para a tela acompanhar.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import torch
import torchaudio
from demucs import pretrained, separate
from faster_whisper import WhisperModel

from verso.alinhamento import agrupar_por_linha

MODELO_WHISPER = "small.en"
MODELO_VOZ = "htdemucs"
ALINHADOR = torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H
TAXA = ALINHADOR.sample_rate
SEGUNDOS_POR_BLOCO = 20
AMOSTRAS_MINIMAS = TAXA // 10


def carregar_whisper():
    return WhisperModel(MODELO_WHISPER, device="cpu", compute_type="int8")


def decodificar(arquivo):
    # O decode_audio do faster-whisper 1.2.1 quebra com o PyAV atual; o ffmpeg evita essa dependência.
    bruto = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(arquivo), "-f", "f32le",
                            "-ac", "1", "-ar", str(TAXA), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(bruto, np.float32).copy()


def separar_voz(origem, pasta):
    """Isola a voz: sem os instrumentos, a transcrição e o alinhamento acertam mais."""
    mistura = pasta / "mistura.wav"
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(origem), "-ar", "44100", "-ac", "2",
                    str(mistura)], capture_output=True, check=True)
    separate.main(["--two-stems", "vocals", "-n", MODELO_VOZ, "-d", "cpu", "-o", str(pasta), str(mistura)])
    return pasta / MODELO_VOZ / mistura.stem / "vocals.wav"


def transcrever(voz, vocabulario):
    # temperature=0 torna o resultado reprodutível; com o padrão, cada execução ouvia palavras diferentes.
    segmentos, _ = carregar_whisper().transcribe(decodificar(voz), language="en", beam_size=5, temperature=0.0,
                                                 hotwords=vocabulario, word_timestamps=True,
                                                 condition_on_previous_text=False)
    return [{"p": p.word.strip(), "i": p.start, "f": p.end} for s in segmentos for p in s.words]


def probabilidades(modelo, audio):
    """Processa em blocos para caber na memória."""
    blocos, passo = [], SEGUNDOS_POR_BLOCO * TAXA
    with torch.inference_mode():
        for i in range(0, len(audio), passo):
            bloco = audio[i:i + passo]
            if len(bloco) >= AMOSTRAS_MINIMAS:
                saida, _ = modelo(bloco.unsqueeze(0))
                blocos.append(torch.log_softmax(saida, dim=-1)[0])
    return torch.cat(blocos)


def alinhar_letra(voz, linhas):
    """Tempo de cada palavra, pelo alinhamento forçado da letra inteira sobre a voz."""
    ids = {c: i for i, c in enumerate(ALINHADOR.get_labels())}
    separador = ids["|"]
    por_linha = [[[ids[c] for c in p.upper() if c in ids] for p in linha] for linha in linhas]
    presenca = [[bool(w) for w in linha] for linha in por_linha]
    alvo = [t for linha in por_linha for w in linha if w for t in (*w, separador)][:-1]
    if not alvo:
        return [None] * len(linhas)

    audio = torch.from_numpy(decodificar(voz))
    log_probs = probabilidades(ALINHADOR.get_model().eval(), audio)
    segundos_por_quadro = len(audio) / TAXA / log_probs.shape[0]
    alinhamento, notas = torchaudio.functional.forced_align(log_probs.unsqueeze(0),
                                                            torch.tensor([alvo], dtype=torch.int32), blank=0)

    palavras, atual = [], None
    for span in torchaudio.functional.merge_tokens(alinhamento[0], notas[0].exp()):
        if span.token == separador:
            atual = None
        elif atual is None:
            atual = [span.start, span.end]
            palavras.append(atual)
        else:
            atual[1] = span.end
    return agrupar_por_linha(palavras, presenca, segundos_por_quadro)


def avisar(etapa):
    print(f"ETAPA {etapa}", flush=True)


def main():
    if sys.argv[1:] == ["--baixar-modelos"]:
        carregar_whisper()
        ALINHADOR.get_model()
        pretrained.get_model(MODELO_VOZ)
        return
    origem, pasta, entrada, saida = sys.argv[1:5]
    dados = json.loads(Path(entrada).read_text(encoding="utf-8"))
    avisar("voz")
    voz = separar_voz(origem, Path(pasta))
    avisar("palavras")
    resultado = {"ouvidas": transcrever(voz, dados["vocabulario"]), "precisos": alinhar_letra(voz, dados["linhas"])}
    Path(saida).write_text(json.dumps(resultado, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
