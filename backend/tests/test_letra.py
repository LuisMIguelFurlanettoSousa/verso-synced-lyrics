from verso.letra import candidatos_de, letra_colada, letra_mais_proxima


def test_candidatos_somem_duplicatas_e_versoes_alteradas():
    # Cenário
    base = {"duration": 219, "syncedLyrics": "[00:01.00]a"}
    resultados = [{**base, "trackName": "Love Me Not", "artistName": "Ravyn Lenae"},
                  {**base, "trackName": "love me not", "artistName": "RAVYN LENAE"},
                  {**base, "trackName": "Love Me Not (Live)", "artistName": "Ravyn Lenae"}]

    # Ação
    candidatos = candidatos_de(resultados, "love me not")

    # Validação
    assert candidatos == [{"artista": "Ravyn Lenae", "musica": "Love Me Not", "duracao": 219}]


def test_candidato_usa_o_titulo_limpo_que_o_preparo_consegue_achar():
    # Cenário
    base = {"duration": 219, "syncedLyrics": "[00:01.00]a", "artistName": "Ravyn Lenae"}
    resultados = [{**base, "trackName": "Ravyn Lenae - Love Me Not"}, {**base, "trackName": "Love Me Not (feat. Rex)"}]

    # Ação
    candidatos = candidatos_de(resultados, "love me not")

    # Validação
    assert candidatos == [{"artista": "Ravyn Lenae", "musica": "Love Me Not", "duracao": 219}]


def test_candidatos_ignoram_registro_sem_letra():
    # Cenário
    resultados = [{"duration": 200, "trackName": "Sem Letra", "artistName": "Alguém", "syncedLyrics": None,
                   "plainLyrics": None}]

    # Ação
    candidatos = candidatos_de(resultados, "sem letra")

    # Validação
    assert candidatos == []


def test_candidatos_respeitam_o_limite_e_priorizam_os_mais_repetidos():
    # Cenário
    def registro(faixa):
        return {"duration": 200, "trackName": faixa, "artistName": "Banda", "syncedLyrics": "[00:01.00]a"}
    resultados = [registro("Rara"), registro("Comum"), registro("Comum"), registro("Terceira")]

    # Ação
    candidatos = candidatos_de(resultados, "banda", limite=2)

    # Validação
    assert [c["musica"] for c in candidatos] == ["Comum", "Rara"]


def test_letra_colada_ignora_linhas_vazias_e_marcacoes():
    # Cenário
    texto = "[Chorus]\nLove me not\n\n  Love me  \n"

    # Ação
    linhas = letra_colada(texto)

    # Validação
    assert linhas == ["Love me not", "Love me"]


def _registro(faixa, artista, duracao=200):
    return {"duration": duracao, "trackName": faixa, "artistName": artista, "syncedLyrics": "[00:01.00]a"}


def test_reupload_com_o_artista_no_titulo_nao_vira_candidato():
    # Cenário: um canal publicou a música de outra pessoa como "Artista - Música"
    resultados = [_registro("Love Me Not", "Ravyn Lenae"), _registro("Ravyn Lenae - Love Me Not", "R&BHype")]

    # Ação
    candidatos = candidatos_de(resultados, "love me not")

    # Validação
    assert [(c["artista"], c["musica"]) for c in candidatos] == [("Ravyn Lenae", "Love Me Not")]


def test_titulo_que_comeca_com_o_artista_sem_separador_junta_com_a_musica():
    # Cenário
    resultados = [_registro("Love Me Not", "Ravyn Lenae"), _registro("ravyn lenae love me not", "Ravyn Lenae")]

    # Ação
    candidatos = candidatos_de(resultados, "love me not")

    # Validação
    assert [c["musica"] for c in candidatos] == ["Love Me Not"]


def test_sufixo_de_versao_no_titulo_continua_sendo_candidato():
    # Cenário
    resultados = [_registro("Yesterday - Remastered 2009", "The Beatles")]

    # Ação
    candidatos = candidatos_de(resultados, "yesterday")

    # Validação
    assert [c["musica"] for c in candidatos] == ["Yesterday"]


def _letra_com(id_, duracao, linhas):
    sincronizada = "\n".join(f"[00:{i:02d}.00]{texto}" for i, texto in enumerate(linhas, start=1))
    return {"id": id_, "duration": duracao, "syncedLyrics": sincronizada}


def test_letra_mais_proxima_prefere_a_mais_completa_no_empate():
    # Cenário: coletâneas repetem a gravação com a mesma duração, e algumas cortam o verso do convidado
    incompleta = _letra_com(1, 228, ["La la la", "Do do do"])
    completa = _letra_com(2, 228, ["La la la", "Do do do", "Verso do convidado", "Refrão final"])

    # Ação
    letra, diferenca = letra_mais_proxima([incompleta, completa], 228)

    # Validação
    assert (letra["id"], diferenca) == (2, 0)


def test_letra_mais_proxima_nao_troca_duracao_por_completude():
    # Cenário
    mais_proxima = _letra_com(1, 228, ["La la la", "Do do do"])
    mais_longa = _letra_com(2, 230, ["La la la", "Do do do", "Verso do convidado", "Refrão final"])

    # Ação
    letra, diferenca = letra_mais_proxima([mais_longa, mais_proxima], 228)

    # Validação
    assert (letra["id"], diferenca) == (1, 0)


def test_letra_mais_proxima_nao_premia_a_mesma_letra_quebrada_em_mais_linhas():
    # Cenário: o mesmo texto, só que partido em duas linhas na segunda cópia
    inteira = _letra_com(1, 228, ["We walked along the river until the morning came"])
    partida = _letra_com(2, 228, ["We walked along the river", "until the morning came"])

    # Ação
    letra, _ = letra_mais_proxima([inteira, partida], 228)

    # Validação
    assert letra["id"] == 1


def test_letra_mais_proxima_nao_conta_vocalizacao_como_letra_a_mais():
    # Cenário
    sem_vocalizacao = _letra_com(1, 228, ["We walked along the river"])
    com_vocalizacao = _letra_com(2, 228, ["Oh oh oh", "We walked along the river", "La la la"])

    # Ação
    letra, _ = letra_mais_proxima([sem_vocalizacao, com_vocalizacao], 228)

    # Validação
    assert letra["id"] == 1


def test_letra_mais_proxima_desempata_diferencas_iguais_de_duracoes_diferentes():
    # Cenário: o áudio fica exatamente entre as duas durações
    incompleta = _letra_com(1, 227, ["We walked along the river"])
    completa = _letra_com(2, 228, ["We walked along the river", "until the morning came"])

    # Ação
    letra, diferenca = letra_mais_proxima([incompleta, completa], 227.5)

    # Validação
    assert (letra["id"], diferenca) == (2, 0.5)
