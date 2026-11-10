"""Prepara uma música em etapas, uma de cada vez, guardando em disco o que já foi feito."""
import hashlib
import json
import logging
import os
import re
import subprocess
import sys
import tempfile
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Callable

from verso.alinhamento import ALINHAMENTO_MINIMO, montar_linhas, palavras_dica, proporcao_alinhada
from verso.letra import (filtrar_letras, letra_colada, letra_mais_proxima, linhas_da_letra, normalizar,
                         preferir_artista_exato, slug)
from verso.traducao import ErroTraducao
from verso.youtube import AudioNaoEncontrado

ID_VALIDO = re.compile(r"^[a-z0-9-]{1,200}$")
ENVIO_VALIDO = re.compile(r"^[a-f0-9]{32}$")
LIMITE_ENVIO = 50 * 1024 * 1024
TAMANHO_BLOCO = 1024 * 1024
TAMANHO_SLUG = 80
FORMATO_MUSICA = 3
LIMITE_RECENTES = 5

log = logging.getLogger(__name__)


class ArquivoGrande(Exception):
    pass


class ErroDoPreparo(Exception):
    def __init__(self, codigo):
        super().__init__(codigo)
        self.codigo = codigo


@dataclass
class Servicos:
    buscar_letras: Callable
    obter_audio: Callable
    analisar: Callable
    traduzir: Callable
    converter: Callable
    duracao: Callable


def analisar_real(audio, pasta, linhas, avisar, comando=None):
    """Roda a análise em outro processo, para o torch devolver a memória ao terminar."""
    comando = comando or [sys.executable, "-m", "verso.analise_audio"]
    with tempfile.TemporaryDirectory(dir=pasta) as trabalho:
        entrada, saida = Path(trabalho) / "entrada.json", Path(trabalho) / "analise.json"
        entrada.write_text(json.dumps({"linhas": [normalizar(l).split() for l in linhas],
                                       "vocabulario": palavras_dica(linhas)}, ensure_ascii=False), encoding="utf-8")
        processo = subprocess.Popen([*comando, str(audio), trabalho, str(entrada), str(saida)],
                                    stdout=subprocess.PIPE, text=True)
        for linha in processo.stdout:
            if linha.startswith("ETAPA "):
                avisar(linha.split()[1])
        if processo.wait():
            raise RuntimeError(f"a análise terminou com o código {processo.returncode}")
        dados = json.loads(saida.read_text(encoding="utf-8"))
    return dados["ouvidas"], dados["precisos"]


def _gravar_json(caminho, dados):
    """Grava num arquivo temporário e renomeia, para nunca deixar um JSON pela metade."""
    temporario = caminho.with_suffix(".tmp")
    temporario.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    os.replace(temporario, caminho)


def _ler_json(caminho):
    return json.loads(caminho.read_text(encoding="utf-8"))


def _ultima_vez(pasta):
    """Hora da última reprodução; música que nunca tocou conta de quando ficou pronta."""
    tocada = pasta / "tocada"
    return (tocada if tocada.exists() else pasta / "musica.json").stat().st_mtime


class Preparos:
    def __init__(self, raiz, servicos, executor=None):
        self.musicas = Path(raiz) / "musicas"
        self.envios = Path(raiz) / "envios"
        self.musicas.mkdir(parents=True, exist_ok=True)
        self.envios.mkdir(parents=True, exist_ok=True)
        self.servicos = servicos
        self.executor = executor or ThreadPoolExecutor(max_workers=1)
        self.limite_envio = LIMITE_ENVIO
        self.estados = {}
        self.trava = Lock()

    def salvar_envio(self, arquivo):
        """Guarda o arquivo recebido e devolve o token dele. Quem escolhe o nome é o servidor."""
        envio = uuid.uuid4().hex
        destino = self.envios / envio
        total = 0
        with open(destino, "wb") as saida:
            while bloco := arquivo.read(TAMANHO_BLOCO):
                total += len(bloco)
                if total > self.limite_envio:
                    saida.close()
                    destino.unlink()
                    raise ArquivoGrande()
                saida.write(bloco)
        return envio

    def caminho_envio(self, envio):
        if not envio or not ENVIO_VALIDO.match(envio):
            return None
        caminho = self.envios / envio
        return caminho if caminho.exists() else None

    def _id_de(self, artista, musica, fonte_envio, letra):
        resumo = hashlib.sha1()
        if fonte_envio:
            resumo.update(fonte_envio.read_bytes())
        if letra is not None:
            resumo.update(letra.encode())
        if not fonte_envio and letra is None:
            resumo.update(b"youtube")
        return f"{slug(artista)[:TAMANHO_SLUG]}-{slug(musica)[:TAMANHO_SLUG]}-{resumo.hexdigest()[:8]}"

    def iniciar(self, artista, musica, envio=None, letra=None):
        fonte_envio = self.caminho_envio(envio)
        id_ = self._id_de(artista, musica, fonte_envio, letra)
        with self.trava:
            if (self.musicas / id_ / "musica.json").exists():
                if fonte_envio:
                    fonte_envio.unlink()
                return id_
            if self.estados.get(id_, {}).get("estado") == "preparando":
                return id_
            self.estados[id_] = {"estado": "preparando", "etapa": "fila"}
        self.executor.submit(self._executar, id_, artista, musica, fonte_envio, letra)
        return id_

    def situacao(self, id_):
        if not ID_VALIDO.match(id_):
            return None
        pronta = self.musicas / id_ / "musica.json"
        if pronta.exists():
            dados = _ler_json(pronta)
            return {"estado": "pronta", "musica": dados if dados.get("formato") == FORMATO_MUSICA else self._remontar(id_, dados)}
        with self.trava:
            return self.estados.get(id_)

    def caminho_audio(self, id_):
        if not ID_VALIDO.match(id_):
            return None
        caminho = self.musicas / id_ / "audio.mp3"
        return caminho if caminho.exists() else None

    def marcar_tocada(self, id_):
        if not ID_VALIDO.match(id_):
            return False
        pasta = self.musicas / id_
        if not (pasta / "musica.json").exists():
            return False
        (pasta / "tocada").touch()
        return True

    def recentes(self):
        """Envio e YouTube da mesma música são pastas diferentes, mas na lista seriam duas linhas iguais."""
        prontas = [pasta for pasta in self.musicas.iterdir() if (pasta / "musica.json").exists()]
        achadas = {}
        for pasta in sorted(prontas, key=_ultima_vez, reverse=True):
            dados = _ler_json(pasta / "musica.json")
            achadas.setdefault((normalizar(dados["artista"]), normalizar(dados["musica"])),
                               {"id": dados["id"], "artista": dados["artista"], "musica": dados["musica"]})
            if len(achadas) == LIMITE_RECENTES:
                break
        return list(achadas.values())

    def _marcar(self, id_, estado):
        with self.trava:
            self.estados[id_] = estado

    def _etapa(self, id_, etapa):
        self._marcar(id_, {"estado": "preparando", "etapa": etapa})

    def _executar(self, id_, artista, musica, fonte_envio, letra):
        try:
            self._preparar(id_, artista, musica, fonte_envio, letra)
            if fonte_envio:
                fonte_envio.unlink(missing_ok=True)
        except ErroDoPreparo as erro:
            self._marcar(id_, {"estado": "erro", "erro": erro.codigo})
        except AudioNaoEncontrado:
            self._marcar(id_, {"estado": "erro", "erro": "AUDIO_NAO_ENCONTRADO"})
        except ErroTraducao:
            log.exception("a tradução falhou")
            self._marcar(id_, {"estado": "erro", "erro": "TRADUCAO"})
        except Exception:
            log.exception("a análise falhou")
            self._marcar(id_, {"estado": "erro", "erro": "ANALISE"})

    def _buscar_letras(self, artista, musica):
        try:
            encontradas = self.servicos.buscar_letras(musica, artista)
        except OSError:
            return []
        return preferir_artista_exato(filtrar_letras(encontradas, artista, musica), artista)

    def _letra_e_fonte(self, pasta, artista, musica, fonte_envio, letra):
        if letra is not None:
            linhas = letra_colada(letra)
            if not linhas:
                raise ErroDoPreparo("SEM_LETRA")
            return linhas, fonte_envio
        letras = self._buscar_letras(artista, musica)
        if not letras:
            raise ErroDoPreparo("SEM_LETRA")
        if fonte_envio:
            registro, _ = letra_mais_proxima(letras, self.servicos.duracao(fonte_envio))
            return linhas_da_letra(registro), fonte_envio
        fonte, registro = self.servicos.obter_audio(artista, musica, letras, pasta)
        return linhas_da_letra(registro), fonte

    def _preparar(self, id_, artista, musica, fonte_envio, letra):
        """Cada etapa grava seu resultado; numa nova tentativa, o que já existe é aproveitado."""
        pasta = self.musicas / id_
        pasta.mkdir(parents=True, exist_ok=True)
        audio, arquivo_letra = pasta / "audio.mp3", pasta / "letra.json"
        if not (audio.exists() and arquivo_letra.exists()):
            self._etapa(id_, "letra")
            linhas, fonte = self._letra_e_fonte(pasta, artista, musica, fonte_envio, letra)
            self.servicos.converter(fonte, audio)
            if fonte != fonte_envio:
                fonte.unlink(missing_ok=True)
            _gravar_json(arquivo_letra, linhas)
        linhas = _ler_json(arquivo_letra)

        arquivo_analise = pasta / "analise.json"
        if not arquivo_analise.exists():
            self._etapa(id_, "voz")
            ouvidas, precisos = self.servicos.analisar(audio, pasta, linhas, lambda etapa: self._etapa(id_, etapa))
            _gravar_json(arquivo_analise, {"ouvidas": ouvidas, "precisos": precisos})
        analise = _ler_json(arquivo_analise)

        duracao = self.servicos.duracao(audio)
        montadas = montar_linhas(linhas, analise["ouvidas"], analise["precisos"], duracao)
        if proporcao_alinhada(montadas) < ALINHAMENTO_MINIMO:
            raise ErroDoPreparo("ALINHAMENTO_RUIM")

        arquivo_traducao = pasta / "traducao.json"
        if not arquivo_traducao.exists():
            self._etapa(id_, "traducao")
            _gravar_json(arquivo_traducao, self.servicos.traduzir(linhas, artista, musica))
        traducoes = _ler_json(arquivo_traducao)

        self._gravar_musica(id_, artista, musica, duracao, montadas, traducoes)

    def _gravar_musica(self, id_, artista, musica, duracao, montadas, traducoes):
        linhas = [{**linha, "pt": pt} for linha, pt in zip(montadas, traducoes)]
        dados = {"id": id_, "formato": FORMATO_MUSICA, "artista": artista, "musica": musica, "duracao": duracao,
                 "linhas": linhas}
        _gravar_json(self.musicas / id_ / "musica.json", dados)
        return dados

    def _remontar(self, id_, antiga):
        """Atualiza uma música gravada em formato antigo, sem refazer análise nem tradução."""
        pasta = self.musicas / id_
        analise = _ler_json(pasta / "analise.json")
        montadas = montar_linhas(_ler_json(pasta / "letra.json"), analise["ouvidas"], analise["precisos"], antiga["duracao"])
        instante = (pasta / "musica.json").stat().st_mtime
        dados = self._gravar_musica(id_, antiga["artista"], antiga["musica"], antiga["duracao"], montadas,
                                    _ler_json(pasta / "traducao.json"))
        # Atualizar o formato não é tocar a música: a ordem das recentes não muda.
        os.utime(pasta / "musica.json", (instante, instante))
        return dados
