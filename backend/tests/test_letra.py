from verso.letra import candidatos_de, letra_colada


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
