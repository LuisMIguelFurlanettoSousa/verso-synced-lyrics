"""Modelos da análise. Ficam à parte para a imagem Docker baixá-los antes de copiar o resto do código."""

MODELO_WHISPER = "small.en"
MODELO_VOZ = "htdemucs"


def baixar():
    import torchaudio
    from demucs import pretrained
    from faster_whisper import WhisperModel

    WhisperModel(MODELO_WHISPER, device="cpu", compute_type="int8")
    torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H.get_model()
    pretrained.get_model(MODELO_VOZ)
