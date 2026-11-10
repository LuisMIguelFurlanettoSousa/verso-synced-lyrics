"""Junta a letra com o áudio: onde cada linha foi ouvida e quando cada palavra é cantada."""
import difflib
from functools import lru_cache

from verso.letra import eh_vocalizacao, normalizar

PONTOS_IGUAL, PONTOS_TROCA, PONTOS_BURACO = 2, -1, -1
SIMILARIDADE_MINIMA = 0.8
COBERTURA_MINIMA = 0.5
ALINHAMENTO_MINIMO = 0.6
SOBREPOSICAO_MINIMA = 0.5
VAO_ENTRE_PALAVRAS_S = 3.0
FRACAO_DO_TRECHO_PRINCIPAL = 2 / 3


@lru_cache(maxsize=None)
def palavras_parecidas(a, b):
    return a == b or difflib.SequenceMatcher(None, a, b).ratio() >= SIMILARIDADE_MINIMA


def alinhar_palavras(letra, ouvidas):
    """Alinhamento global (Needleman-Wunsch) entre a letra e o que foi ouvido.

    Devolve {índice na letra: (índice ouvido, casou)}. Palavra mal ouvida entra com casou=False.
    """
    nota = [[j * PONTOS_BURACO for j in range(len(ouvidas) + 1)]]
    nota += [[i * PONTOS_BURACO] + [0] * len(ouvidas) for i in range(1, len(letra) + 1)]

    def diagonal(i, j):
        pontos = PONTOS_IGUAL if palavras_parecidas(letra[i - 1], ouvidas[j - 1]) else PONTOS_TROCA
        return nota[i - 1][j - 1] + pontos

    for i in range(1, len(letra) + 1):
        for j in range(1, len(ouvidas) + 1):
            nota[i][j] = max(diagonal(i, j), nota[i - 1][j] + PONTOS_BURACO, nota[i][j - 1] + PONTOS_BURACO)

    pares, i, j = {}, len(letra), len(ouvidas)
    while i and j:
        if nota[i][j] == diagonal(i, j):
            pares[i - 1] = (j - 1, palavras_parecidas(letra[i - 1], ouvidas[j - 1]))
            i, j = i - 1, j - 1
        elif nota[i][j] == nota[i - 1][j] + PONTOS_BURACO:
            i -= 1
        else:
            j -= 1
    return pares


def alinhar_linhas(linhas, ouvidas):
    """Para cada linha: onde as palavras reconhecidas estão no áudio e a fração encontrada."""
    ouvidas = [{**o, "p": normalizar(o["p"]).replace(" ", "")} for o in ouvidas if normalizar(o["p"])]
    tokens = [(p, i) for i, linha in enumerate(linhas) for p in normalizar(linha).split()]
    pares = alinhar_palavras([p for p, _ in tokens], [o["p"] for o in ouvidas])

    saida = []
    for i, linha in enumerate(linhas):
        posicoes = [t for t, (_, dono) in enumerate(tokens) if dono == i]
        casadas = [pares[t][0] for t in posicoes if t in pares and pares[t][1]]
        if casadas:
            saida.append({"en": linha, "ini": ouvidas[casadas[0]]["i"], "fim": ouvidas[casadas[-1]]["f"],
                          "cobertura": len(casadas) / len(posicoes)})
        else:
            saida.append({"en": linha, "ini": None, "fim": None, "cobertura": 0})
    return saida


def intervalos_concordam(a, b):
    comum = min(a["fim"], b["fim"]) - max(a["ini"], b["ini"])
    return comum >= SOBREPOSICAO_MINIMA * min(a["fim"] - a["ini"], b["fim"] - b["ini"])


def aplicar_tempos_precisos(alinhadas, precisos):
    """Troca o tempo aproximado pelo preciso, se ele cair onde a linha foi de fato ouvida.

    O alinhamento forçado sempre devolve um tempo, mesmo errado; o Whisper serve de conferência.
    """
    saida = []
    for a, p in zip(alinhadas, precisos):
        if a["ini"] is not None and p and intervalos_concordam(a, p):
            saida.append({**a, "ini": p["ini"], "fim": p["fim"]})
        else:
            saida.append({**a, "ini": None, "fim": None, "cobertura": 0})
    return saida


def palavras_dica(linhas):
    """Vocabulário da letra, sem repetição: ajuda o Whisper a reconhecer o que é cantado."""
    return " ".join(dict.fromkeys(p for linha in linhas for p in normalizar(linha).split()))


def confiavel(alinhada):
    return alinhada["ini"] is not None and alinhada["cobertura"] >= COBERTURA_MINIMA


def agrupar_por_linha(quadros, presenca, segundos_por_quadro):
    """Distribui o tempo de cada palavra alinhada pelas linhas.

    Token sem letra reconhecível não entra no alinhamento, então não consome um quadro.
    """
    saida, k = [], 0
    for linha in presenca:
        palavras = []
        for alinhavel in linha:
            if alinhavel:
                palavras.append([round(q * segundos_por_quadro, 3) for q in quadros[k]])
                k += 1
            else:
                palavras.append(None)
        medidas = [p for p in palavras if p]
        saida.append({"ini": medidas[0][0], "fim": medidas[-1][1], "palavras": palavras} if medidas else None)
    return saida


def palavras_de_exibicao(linha, tempos):
    """Palavras como aparecem na tela, com o tempo dos tokens normalizados que cada uma cobre."""
    textos = linha.split()
    if tempos is None:
        return [{"texto": t, "ini": None, "fim": None} for t in textos]

    saida, k = [], 0
    ultimo = next((t[0] for t in tempos if t), None)
    for texto in textos:
        quantos = len(normalizar(texto).split())
        trecho = [t for t in tempos[k:k + quantos] if t]
        k += quantos
        ini, fim = (trecho[0][0], trecho[-1][1]) if trecho else (ultimo, ultimo)
        saida.append({"texto": texto, "ini": ini, "fim": fim})
        ultimo = fim
    return saida


def sem_palavras_soltas(medido):
    """Tira da linha a palavra que o alinhamento forçado jogou para longe do resto.

    Sem isso, a linha começa nessa palavra e fica na tela durante o trecho sem voz.
    Uma pausa de verdade deixa dois trechos parecidos, e aí a linha continua como está.
    """
    if not medido:
        return medido
    tempos = medido["palavras"]
    trechos, ultimo_fim = [], None
    for i, tempo in enumerate(tempos):
        if not tempo:
            continue
        if ultimo_fim is None or tempo[0] - ultimo_fim > VAO_ENTRE_PALAVRAS_S:
            trechos.append([])
        trechos[-1].append(i)
        ultimo_fim = tempo[1]
    principal = max(trechos, key=len)
    if len(trechos) == 1 or len(principal) <= FRACAO_DO_TRECHO_PRINCIPAL * sum(map(len, trechos)):
        return medido
    return {"ini": tempos[principal[0]][0], "fim": tempos[principal[-1]][1],
            "palavras": [tempo if i in principal else None for i, tempo in enumerate(tempos)]}


def _medidos_cabem(medidos, piso, teto):
    """Os tempos medidos só valem se todos existirem, em ordem e dentro do vão."""
    cursor = piso
    for m in medidos:
        if not m or m["ini"] < cursor or m["fim"] > teto or m["fim"] <= m["ini"]:
            return False
        cursor = m["fim"]
    return True


def palavras_distribuidas(linha, ini, fim):
    """Sem nenhuma medida na voz, reparte o tempo da linha em proporção de letras."""
    textos = linha.split()
    total = sum(map(len, textos))
    saida, feitas = [], 0
    for texto in textos:
        comeco = round(ini + feitas / total * (fim - ini), 3)
        feitas += len(texto)
        saida.append({"texto": texto, "ini": comeco, "fim": round(ini + feitas / total * (fim - ini), 3)})
    return saida


def _preencher_vaos(saida, medidos, duracao):
    """Dá tempo às linhas sem confirmação: o medido na voz, se couber, ou uma fatia do vão entre as vizinhas."""
    i = 0
    while i < len(saida):
        if saida[i]["ini"] is not None:
            i += 1
            continue
        fim = i
        while fim < len(saida) and saida[fim]["ini"] is None:
            fim += 1
        piso = saida[i - 1]["fim"] if i else 0.0
        teto = saida[fim]["ini"] if fim < len(saida) else duracao
        cabem = _medidos_cabem(medidos[i:fim], piso, teto)
        passo = (teto - piso) / (fim - i)
        for n, linha in enumerate(saida[i:fim]):
            if cabem:
                medido = medidos[i + n]
                linha["ini"], linha["fim"] = medido["ini"], medido["fim"]
                linha["palavras"] = palavras_de_exibicao(linha["en"], medido["palavras"])
            else:
                linha["ini"], linha["fim"] = piso + n * passo, piso + (n + 1) * passo
                linha["palavras"] = palavras_distribuidas(linha["en"], linha["ini"], linha["fim"])
        i = fim


def montar_linhas(linhas, ouvidas, precisos, duracao):
    """Linhas prontas para a tela, todas com tempo por palavra.

    "palavras" foi confirmada pelo Whisper; "estimada" não foi, e o tempo pode ser menos preciso.
    """
    precisos = [sem_palavras_soltas(medido) for medido in precisos]
    alinhadas = aplicar_tempos_precisos(alinhar_linhas(linhas, ouvidas), precisos)
    saida = []
    for linha, alinhada, medido in zip(linhas, alinhadas, precisos):
        if confiavel(alinhada):
            saida.append({"en": linha, "ini": alinhada["ini"], "fim": alinhada["fim"], "sincronia": "palavras",
                          "palavras": palavras_de_exibicao(linha, medido["palavras"])})
        else:
            saida.append({"en": linha, "ini": None, "fim": None, "sincronia": "estimada", "palavras": []})
    _preencher_vaos(saida, precisos, duracao)
    return saida


def proporcao_alinhada(linhas):
    """Vocalização não conta: ela costuma passar despercebida pelo Whisper."""
    relevantes = [l for l in linhas if not eh_vocalizacao(l["en"])]
    return sum(l["sincronia"] == "palavras" for l in relevantes) / len(relevantes) if relevantes else 0.0
