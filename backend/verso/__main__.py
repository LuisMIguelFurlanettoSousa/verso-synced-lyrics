"""Sobe o Verso com os serviços reais."""
import logging
import os
from pathlib import Path

import uvicorn

from verso import identificar, letra, traducao, youtube
from verso.app import criar_app
from verso.preparo import Preparos, Servicos, analisar_real


def main():
    logging.basicConfig(level=logging.INFO)
    servicos = Servicos(buscar_letras=letra.buscar_letras, obter_audio=youtube.obter_audio, analisar=analisar_real,
                        traduzir=traducao.traduzir, converter=identificar.converter_para_mp3,
                        duracao=identificar.duracao_audio)
    preparos = Preparos(Path(os.environ.get("VERSO_DADOS", "dados")), servicos)
    uvicorn.run(criar_app(preparos, pasta_web=os.environ.get("VERSO_WEB")),
                host=os.environ.get("VERSO_HOST", "127.0.0.1"), port=int(os.environ.get("VERSO_PORTA", "8000")))


if __name__ == "__main__":
    main()
