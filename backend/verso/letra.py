"""Letras de música: busca no LRCLIB, limpeza do texto e escolha da versão certa."""
import json
import re
import unicodedata
import urllib.parse
import urllib.request

LRCLIB_BUSCA = "https://lrclib.net/api/search"
USER_AGENT = "verso/0.1"

TEMPO = re.compile(r"\[(\d+):(\d+(?:[.:]\d+)?)\]")
VOCALIZACAO = re.compile(r"^(?:o+h*|a{2,}h*|a+h+|u+h+|hu+h|m+|hm+|(?:la|na|da|sha)+h*|ba+|do+|ho+|woo+|wo+ah|whoa+|ay+e*"
                         r"|e{2,}[hy]*|e+[hy]+|yeah+|yea|hey+|ha+)$")
VERSAO_ALTERADA = re.compile(
    r"\b(live|ao vivo|cover|karaoke|instrumental|remix|8d|slowed|reverb|sped up|nightcore|acoustic|acustico"
    r"|tutorial|reaction|lesson|mashup|piano|guitar|tribute|hour|loop)\b"
)
SUFIXO_DE_VERSAO = re.compile(r"\b(remaster\w*|version|versao|edit|mix|mono|stereo|deluxe|bonus|single|album|radio"
                              r"|part|pt|\d{4})\b")


def normalizar(texto):
    """Texto comparável: sem acento, apóstrofo, pontuação nem caixa."""
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"['’‘`´]", "", texto.lower())
    return re.sub(r"[^a-z0-9]+", " ", texto).strip()


def slug(texto):
    return normalizar(texto).replace(" ", "-")


def lrc_para_linhas(lrc):
    """Lista de {"t", "texto"} em ordem de tempo. Linha sem texto marca uma pausa."""
    linhas = []
    for bruta in lrc.splitlines():
        resto, tempos = bruta.strip(), []
        while (marca := TEMPO.match(resto)):
            tempos.append(int(marca[1]) * 60 + float(marca[2].replace(":", ".")))
            resto = resto[marca.end():]
        linhas += [{"t": t, "texto": resto.strip()} for t in tempos]
    return sorted(linhas, key=lambda l: l["t"])


def letra_colada(texto):
    """Linhas de uma letra em texto puro, sem linhas vazias nem marcações como [Chorus]."""
    linhas = (l.strip() for l in (texto or "").splitlines())
    return [l for l in linhas if l and not re.fullmatch(r"\[.*\]", l)]


def linhas_da_letra(registro):
    """Texto das linhas, na ordem cantada. Só o LRC traz o refrão repetido por inteiro."""
    if registro.get("syncedLyrics"):
        return [l["texto"] for l in lrc_para_linhas(registro["syncedLyrics"]) if l["texto"]]
    return letra_colada(registro.get("plainLyrics"))


def eh_vocalizacao(texto):
    return all(VOCALIZACAO.match(p) for p in re.findall(r"\w+", texto.lower()))


def chave_repeticao(texto):
    """Só diferenças de caixa, espaço e pontuação final contam como a mesma linha."""
    texto = re.sub(r"\s+", " ", texto.lower().replace("’", "'")).strip()
    return re.sub(r"[\s.,!?;:…\"']+$", "", texto)


def versao_alterada(texto, musica):
    """Palavras do próprio título não contam: "Live Forever" não é gravação ao vivo."""
    permitidas = set(normalizar(musica).split())
    return any(achado not in permitidas for achado in VERSAO_ALTERADA.findall(normalizar(texto)))


def _trechos_do_titulo(titulo):
    """Trechos de um título, separados por traço ou barra, sem parênteses nem participações."""
    limpo = re.sub(r"[(\[].*?[)\]]", " ", titulo or "")
    limpo = re.sub(r"\s(?:feat|ft)\.?\s.*", " ", limpo, flags=re.I)
    return [p.strip() for p in re.split(r"\s+[-–—|•~]\s+|:\s|[\"“”]", limpo) if normalizar(p)]


def partes_do_titulo(titulo):
    return [normalizar(p) for p in _trechos_do_titulo(titulo)]


def eh_reupload(titulo, artista):
    """"Artista - Música" publicado por outro canal, em que o nome real está no segundo trecho."""
    trechos = partes_do_titulo(titulo)
    return (len(trechos) > 1 and trechos[0] != normalizar(artista)
            and not SUFIXO_DE_VERSAO.search(" ".join(trechos[1:])))


def titulo_limpo(titulo, artista):
    """O nome da música, sem o artista no começo nem participações, como filtrar_letras espera."""
    trechos = _trechos_do_titulo(titulo)
    if len(trechos) > 1 and normalizar(trechos[0]) == normalizar(artista):
        trechos = trechos[1:]
    return trechos[0] if trechos else titulo


def artista_bate(nome, pedido):
    """Compara por palavras inteiras: "Taylor" vale para "Taylor Swift", não para "Taylorzinho"."""
    a, b = set(normalizar(nome).split()), set(normalizar(pedido).split())
    return not b or a <= b or b <= a


def filtrar_letras(resultados, artista, musica):
    """Mantém as versões da música pedida que têm texto."""
    alvo = normalizar(musica)
    return [r for r in resultados
            if linhas_da_letra(r) and r.get("duration") and not r.get("instrumental")
            and partes_do_titulo(r.get("trackName"))[:1] == [alvo]
            and artista_bate(r.get("artistName"), artista)
            and not versao_alterada(r.get("trackName"), musica)]


def preferir_artista_exato(letras, artista):
    exatos = [l for l in letras if normalizar(l["artistName"]) == normalizar(artista)]
    return exatos or letras


def palavras_cantadas(registro):
    """Mede o quanto a letra está completa sem depender de como as linhas foram quebradas."""
    return sum(not VOCALIZACAO.match(p) for linha in linhas_da_letra(registro) for p in re.findall(r"\w+", linha.lower()))


def letra_mais_proxima(letras, duracao):
    """No empate de duração fica a mais completa: coletâneas costumam cortar o verso do convidado."""
    letra = min(letras, key=lambda l: (abs(l["duration"] - duracao), -palavras_cantadas(l)))
    return letra, abs(letra["duration"] - duracao)


def candidatos_de(resultados, consulta, limite=6):
    """Músicas diferentes encontradas, com as mais repetidas primeiro."""
    achados = {}
    for r in resultados:
        if not linhas_da_letra(r) or not r.get("duration") or r.get("instrumental"):
            continue
        if versao_alterada(r.get("trackName"), consulta) or eh_reupload(r.get("trackName"), r["artistName"]):
            continue
        musica = titulo_limpo(r["trackName"], r["artistName"])
        chave = (normalizar(r["artistName"]), normalizar(musica))
        achados.setdefault(chave, {"artista": r["artistName"], "musica": musica, "duracao": r["duration"], "vezes": 0})
        achados[chave]["vezes"] += 1
    _juntar_titulos_com_artista_no_nome(achados)
    melhores = sorted(achados.values(), key=lambda c: -c["vezes"])[:limite]
    return [{k: c[k] for k in ("artista", "musica", "duracao")} for c in melhores]


def _juntar_titulos_com_artista_no_nome(achados):
    """Une "banda musica" a "musica" do mesmo artista, se as duas existirem na busca."""
    for artista, musica in list(achados):
        resto = musica.removeprefix(f"{artista} ")
        if resto != musica and (artista, resto) in achados:
            achados[(artista, resto)]["vezes"] += achados.pop((artista, musica))["vezes"]


def _consultar_lrclib(params):
    pedido = urllib.request.Request(f"{LRCLIB_BUSCA}?{urllib.parse.urlencode(params)}",
                                    headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(pedido, timeout=30) as r:
        return json.load(r)


def buscar_letras(musica, artista):
    params = {"track_name": musica}
    if artista:
        params["artist_name"] = artista
    return _consultar_lrclib(params)


def buscar_candidatos(consulta):
    return candidatos_de(_consultar_lrclib({"q": consulta}), consulta)
