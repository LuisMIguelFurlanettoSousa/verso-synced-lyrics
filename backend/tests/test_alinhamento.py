from verso.alinhamento import agrupar_por_linha, montar_linhas, palavras_de_exibicao, proporcao_alinhada, sem_palavras_soltas


def preciso(*tempos):
    return {"ini": tempos[0][0], "fim": tempos[-1][1], "palavras": [list(t) for t in tempos]}


def ouvidas_de(*itens):
    return [{"p": p, "i": i, "f": f} for p, i, f in itens]


def test_token_sem_letras_nao_desloca_as_palavras_seguintes():
    # Cenário: "1999" não existe no vocabulário do alinhador
    quadros, presenca = [(0, 10), (20, 30)], [[True, False, True]]

    # Ação
    grupos = agrupar_por_linha(quadros, presenca, 0.1)

    # Validação
    assert grupos == [{"ini": 0.0, "fim": 3.0, "palavras": [[0.0, 1.0], None, [2.0, 3.0]]}]


def test_linha_sem_nenhuma_palavra_alinhavel_fica_sem_tempo():
    # Cenário
    quadros, presenca = [(0, 10)], [[False], [True]]

    # Ação
    grupos = agrupar_por_linha(quadros, presenca, 0.1)

    # Validação
    assert grupos == [None, {"ini": 0.0, "fim": 1.0, "palavras": [[0.0, 1.0]]}]


def test_palavra_dividida_na_normalizacao_vira_um_trecho_so():
    # Cenário: "rock-n-roll" normaliza para três tokens e "&" para nenhum
    tempos = [[1.0, 1.2], [1.2, 1.3], [1.3, 1.6], [2.0, 2.5]]

    # Ação
    palavras = palavras_de_exibicao("rock-n-roll & baby,", tempos)

    # Validação
    assert palavras == [{"texto": "rock-n-roll", "ini": 1.0, "fim": 1.6},
                        {"texto": "&", "ini": 1.6, "fim": 1.6},
                        {"texto": "baby,", "ini": 2.0, "fim": 2.5}]


def test_simbolo_no_inicio_da_linha_acende_junto_com_a_primeira_palavra():
    # Cenário
    tempos = [[3.0, 3.5]]

    # Ação
    palavras = palavras_de_exibicao("& baby", tempos)

    # Validação
    assert palavras[0] == {"texto": "&", "ini": 3.0, "fim": 3.0}


def test_token_sem_tempo_herda_o_fim_da_palavra_anterior():
    # Cenário: "1999" chegou sem tempo porque só tem dígitos
    tempos = [[1.0, 1.5], None, [2.0, 2.5]]

    # Ação
    palavras = palavras_de_exibicao("back 1999 again", tempos)

    # Validação
    assert palavras[1] == {"texto": "1999", "ini": 1.5, "fim": 1.5}


def test_sem_tempos_todas_as_palavras_ficam_nulas():
    # Cenário e Ação
    palavras = palavras_de_exibicao("ola mundo", None)

    # Validação
    assert palavras == [{"texto": "ola", "ini": None, "fim": None}, {"texto": "mundo", "ini": None, "fim": None}]


def test_linha_sem_nenhuma_medida_reparte_o_tempo_do_vao_entre_as_palavras():
    # Cenário: o Whisper só ouviu a primeira e a última linha, e o alinhador não mediu a do meio
    linhas = ["um dois", "tres quatro", "cinco seis"]
    ouvidas = ouvidas_de(("um", 1.0, 1.5), ("dois", 1.5, 2.0), ("cinco", 8.0, 8.5), ("seis", 8.5, 9.0))
    precisos = [preciso((1.0, 1.5), (1.5, 2.0)), None, preciso((8.0, 8.5), (8.5, 9.0))]

    # Ação
    saida = montar_linhas(linhas, ouvidas, precisos, 10.0)

    # Validação
    assert [l["sincronia"] for l in saida] == ["palavras", "estimada", "palavras"]
    assert saida[1]["palavras"] == [{"texto": "tres", "ini": 2.0, "fim": 4.4}, {"texto": "quatro", "ini": 4.4, "fim": 8.0}]


def test_refrao_repetido_aparece_nas_duas_vezes():
    # Cenário
    linhas = ["ola mundo", "ola mundo"]
    ouvidas = ouvidas_de(("ola", 1.0, 1.5), ("mundo", 1.5, 2.0), ("ola", 5.0, 5.5), ("mundo", 5.5, 6.0))
    precisos = [preciso((1.0, 1.5), (1.5, 2.0)), preciso((5.0, 5.5), (5.5, 6.0))]

    # Ação
    saida = montar_linhas(linhas, ouvidas, precisos, 10.0)

    # Validação
    assert [l["ini"] for l in saida] == [1.0, 5.0]


def test_linha_sem_confirmacao_usa_o_tempo_medido_de_cada_palavra():
    # Cenário: o alinhador mediu a linha do meio, mas o Whisper não a ouviu
    linhas = ["um dois", "tres quatro", "cinco seis"]
    ouvidas = ouvidas_de(("um", 1.0, 1.5), ("dois", 1.5, 2.0), ("cinco", 8.0, 8.5), ("seis", 8.5, 9.0))
    precisos = [preciso((1.0, 1.5), (1.5, 2.0)), preciso((4.0, 4.5), (4.5, 5.0)), preciso((8.0, 8.5), (8.5, 9.0))]

    # Ação
    saida = montar_linhas(linhas, ouvidas, precisos, 10.0)

    # Validação
    assert (saida[1]["ini"], saida[1]["fim"], saida[1]["sincronia"]) == (4.0, 5.0, "estimada")
    assert saida[1]["palavras"] == [{"texto": "tres", "ini": 4.0, "fim": 4.5}, {"texto": "quatro", "ini": 4.5, "fim": 5.0}]


def test_toda_linha_tem_tempo_em_todas_as_palavras():
    # Cenário
    linhas = ["um dois", "x y", "z w", "cinco seis"]
    ouvidas = ouvidas_de(("um", 1.0, 1.5), ("dois", 1.5, 2.0), ("cinco", 8.0, 8.5), ("seis", 8.5, 9.0))
    precisos = [preciso((1.0, 1.5), (1.5, 2.0)), None, None, preciso((8.0, 8.5), (8.5, 9.0))]

    # Ação
    saida = montar_linhas(linhas, ouvidas, precisos, 10.0)

    # Validação
    assert all(p["ini"] is not None and p["fim"] is not None for l in saida for p in l["palavras"])


def test_varias_linhas_sem_confirmacao_dividem_o_vao_sem_sair_de_ordem():
    # Cenário
    linhas = ["um dois", "x y", "z w", "cinco seis"]
    ouvidas = ouvidas_de(("um", 1.0, 1.5), ("dois", 1.5, 2.0), ("cinco", 8.0, 8.5), ("seis", 8.5, 9.0))
    precisos = [preciso((1.0, 1.5), (1.5, 2.0)), None, None, preciso((8.0, 8.5), (8.5, 9.0))]

    # Ação
    saida = montar_linhas(linhas, ouvidas, precisos, 10.0)

    # Validação
    tempos = [(l["ini"], l["fim"]) for l in saida]
    assert tempos[1] == (2.0, 5.0)
    assert tempos[2] == (5.0, 8.0)


def test_sem_nenhuma_confirmacao_o_vao_vai_ate_a_duracao_da_musica():
    # Cenário
    linhas = ["um dois"]

    # Ação
    saida = montar_linhas(linhas, [], [None], 10.0)

    # Validação
    assert (saida[0]["ini"], saida[0]["fim"]) == (0.0, 10.0)


def test_proporcao_conta_so_linhas_confirmadas_e_ignora_vocalizacao():
    # Cenário
    linhas = [{"en": "walk away", "sincronia": "palavras"}, {"en": "come back", "sincronia": "estimada"},
              {"en": "Ooh, ooh", "sincronia": "estimada"}]

    # Ação
    proporcao = proporcao_alinhada(linhas)

    # Validação
    assert proporcao == 0.5


def test_letra_so_de_vocalizacao_tem_proporcao_zero():
    # Cenário
    linhas = [{"en": "Ooh, ooh", "sincronia": "estimada"}]

    # Ação e Validação
    assert proporcao_alinhada(linhas) == 0.0


def test_palavra_jogada_para_longe_sai_da_linha():
    # Cenário: a primeira palavra foi parar 17 s antes do resto, no meio de um instrumental
    medido = preciso((122.3, 122.5), (139.8, 140.0), (140.1, 140.4), (140.6, 141.0))

    # Ação
    limpo = sem_palavras_soltas(medido)

    # Validação
    assert limpo == {"ini": 139.8, "fim": 141.0, "palavras": [None, [139.8, 140.0], [140.1, 140.4], [140.6, 141.0]]}


def test_palavra_jogada_para_longe_no_fim_da_linha_tambem_sai():
    # Cenário
    medido = preciso((10.0, 10.5), (10.6, 11.0), (11.1, 11.5), (30.0, 30.5))

    # Ação
    limpo = sem_palavras_soltas(medido)

    # Validação
    assert limpo == {"ini": 10.0, "fim": 11.5, "palavras": [[10.0, 10.5], [10.6, 11.0], [11.1, 11.5], None]}


def test_pausa_de_verdade_no_meio_da_linha_continua_como_esta():
    # Cenário: metade da linha de cada lado do vão
    medido = preciso((1.0, 1.5), (1.6, 2.0), (8.0, 8.5), (8.6, 9.0))

    # Ação
    limpo = sem_palavras_soltas(medido)

    # Validação
    assert limpo == medido


def test_vao_curto_entre_palavras_nao_muda_a_linha():
    # Cenário: 2,5 s entre as palavras é pausa normal de canto
    medido = preciso((1.0, 1.5), (4.0, 4.5), (4.6, 5.0), (5.1, 5.5))

    # Ação
    limpo = sem_palavras_soltas(medido)

    # Validação
    assert limpo == medido


def test_linha_sem_medida_continua_sem_medida():
    # Cenário e Ação
    limpo = sem_palavras_soltas(None)

    # Validação
    assert limpo is None


def test_linha_montada_comeca_onde_o_canto_comeca():
    # Cenário
    ouvidas = ouvidas_de(("after", 139.8, 140.0), ("nine", 140.1, 140.4), ("days", 140.6, 141.0))
    precisos = [preciso((122.3, 122.5), (139.8, 140.0), (140.1, 140.4), (140.6, 141.0))]

    # Ação
    [linha] = montar_linhas(["And after nine days"], ouvidas, precisos, 200.0)

    # Validação
    assert (linha["ini"], linha["fim"]) == (139.8, 141.0)
    assert linha["palavras"][0] == {"texto": "And", "ini": 139.8, "fim": 139.8}


def test_linha_curta_com_pausa_de_verdade_continua_como_esta():
    # Cenário: uma palavra e, 3,5 s depois, as outras duas
    medido = preciso((10.0, 10.5), (14.0, 14.4), (14.5, 15.0))

    # Ação
    limpo = sem_palavras_soltas(medido)

    # Validação
    assert limpo == medido
