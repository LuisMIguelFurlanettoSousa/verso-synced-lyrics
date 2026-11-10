"""API e página do Verso."""
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from verso import identificar, letra
from verso.preparo import ArquivoGrande


class Pedido(BaseModel):
    artista: str = Field(default="", max_length=300)
    musica: str = Field(min_length=1, max_length=300)
    envio: str | None = None
    letra: str | None = Field(default=None, max_length=20000)


def _erro(status, codigo):
    return JSONResponse(status_code=status, content={"erro": codigo})


def criar_app(preparos, pasta_web=None, buscar_candidatos=letra.buscar_candidatos):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.state.preparos = preparos

    def buscar(consulta):
        try:
            return buscar_candidatos(consulta) if consulta else []
        except OSError:
            return []

    @app.post("/api/identificar")
    def identificar_arquivo(arquivo: UploadFile = File()):
        try:
            envio = preparos.salvar_envio(arquivo.file)
        except ArquivoGrande:
            return _erro(413, "ARQUIVO_GRANDE")
        caminho = preparos.caminho_envio(envio)
        if not identificar.e_audio(caminho):
            caminho.unlink()
            return _erro(415, "NAO_E_AUDIO")
        dados = identificar.descrever(caminho, arquivo.filename or "")
        consulta = " ".join(p for p in (dados["artista"], dados["musica"]) if p)
        candidatos = sorted(buscar(consulta), key=lambda c: abs(c["duracao"] - dados["duracao"]))
        return {"envio": envio, "artista": dados["artista"], "musica": dados["musica"], "candidatos": candidatos}

    @app.get("/api/buscar")
    def buscar_por_nome(q: str = ""):
        return {"candidatos": buscar(q.strip())}

    @app.get("/api/musicas")
    def recentes():
        return {"musicas": preparos.recentes()}

    @app.post("/api/musicas", status_code=202)
    def iniciar(pedido: Pedido):
        if pedido.letra is not None and not preparos.caminho_envio(pedido.envio):
            return _erro(422, "LETRA_SEM_ARQUIVO")
        return {"id": preparos.iniciar(pedido.artista, pedido.musica, envio=pedido.envio, letra=pedido.letra)}

    @app.get("/api/musicas/{id_}")
    def situacao(id_: str):
        atual = preparos.situacao(id_)
        return atual if atual is not None else _erro(404, "NAO_ENCONTRADA")

    @app.post("/api/musicas/{id_}/tocada", status_code=204)
    def marcar_tocada(id_: str):
        if not preparos.marcar_tocada(id_):
            return _erro(404, "NAO_ENCONTRADA")

    @app.get("/api/musicas/{id_}/audio")
    def audio(id_: str):
        caminho = preparos.caminho_audio(id_)
        if caminho is None:
            return _erro(404, "NAO_ENCONTRADA")
        return FileResponse(caminho, media_type="audio/mpeg")

    if pasta_web:
        app.mount("/", StaticFiles(directory=pasta_web, html=True), name="web")
    return app
