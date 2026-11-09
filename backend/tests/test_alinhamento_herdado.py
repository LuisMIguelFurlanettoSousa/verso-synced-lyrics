"""Testes herdados da skill musica-para-anki."""
import unittest

import verso.alinhamento as m


def ouvida(palavra, inicio, fim=None):
    return {"p": palavra, "i": inicio, "f": inicio + 0.4 if fim is None else fim}


def alinhada(en, ini, fim, cobertura=1.0):
    return {"en": en, "ini": ini, "fim": fim, "cobertura": cobertura}


class AlinharPalavrasTest(unittest.TestCase):
    def test_casa_sequencias_identicas(self):
        # Cenário
        letra_, ouvidas = ["walk", "away"], ["walk", "away"]

        # Ação
        pares = m.alinhar_palavras(letra_, ouvidas)

        # Validação
        self.assertEqual(pares, {0: (0, True), 1: (1, True)})

    def test_palavra_mal_ouvida_ocupa_a_mesma_posicao(self):
        # Cenário
        letra_, ouvidas = ["walk", "away", "now"], ["walk", "xyzzy", "now"]

        # Ação
        pares = m.alinhar_palavras(letra_, ouvidas)

        # Validação
        self.assertEqual(pares, {0: (0, True), 1: (1, False), 2: (2, True)})

    def test_aceita_grafia_parecida(self):
        # Cenário
        letra_, ouvidas = ["walking"], ["walkin"]

        # Ação
        pares = m.alinhar_palavras(letra_, ouvidas)

        # Validação
        self.assertEqual(pares, {0: (0, True)})

    def test_pula_palavras_a_mais_no_audio(self):
        # Cenário
        letra_, ouvidas = ["walk", "away"], ["walk", "yeah", "yeah", "away"]

        # Ação
        pares = m.alinhar_palavras(letra_, ouvidas)

        # Validação
        self.assertEqual(pares, {0: (0, True), 1: (3, True)})

    def test_pula_palavras_que_faltam_no_audio(self):
        # Cenário
        letra_, ouvidas = ["walk", "far", "gone", "away"], ["walk", "away"]

        # Ação
        pares = m.alinhar_palavras(letra_, ouvidas)

        # Validação
        self.assertEqual(pares, {0: (0, True), 3: (1, True)})

    def test_cada_repeticao_do_refrao_cai_no_seu_lugar(self):
        # Cenário
        letra_ = ["x1", "x2", "love", "me", "not", "y1", "y2", "love", "me", "not"]
        ouvidas = ["x1", "x2", "lov", "mi", "nat", "y1", "y2", "love", "me", "not"]

        # Ação
        pares = m.alinhar_palavras(letra_, ouvidas)

        # Validação
        self.assertEqual([pares[2][0], pares[7][0]], [2, 7])


class AlinharLinhasTest(unittest.TestCase):
    def test_marca_inicio_e_fim_pelas_palavras(self):
        # Cenário
        linhas = ["walk away", "come back"]
        ouvidas = [ouvida("walk", 1.0, 1.4), ouvida("away", 1.5, 2.0), ouvida("come", 5.0, 5.4), ouvida("back", 5.5, 6.0)]

        # Ação
        resultado = m.alinhar_linhas(linhas, ouvidas)

        # Validação
        self.assertEqual(resultado[0], {"en": "walk away", "ini": 1.0, "fim": 2.0, "cobertura": 1.0})
        self.assertEqual(resultado[1]["ini"], 5.0)

    def test_usa_so_as_palavras_reconhecidas_e_informa_a_cobertura(self):
        # Cenário
        linhas = ["walk away now"]
        ouvidas = [ouvida("xyzzy", 1.0), ouvida("away", 1.5), ouvida("now", 2.0)]

        # Ação
        resultado = m.alinhar_linhas(linhas, ouvidas)

        # Validação
        self.assertEqual(resultado[0]["ini"], 1.5)
        self.assertAlmostEqual(resultado[0]["cobertura"], 2 / 3)

    def test_linha_nao_ouvida_fica_sem_tempo(self):
        # Cenário
        linhas = ["walk away", "unheard distant melody", "come back"]
        ouvidas = [ouvida("walk", 1.0), ouvida("away", 1.5), ouvida("come", 5.0), ouvida("back", 5.5)]

        # Ação
        resultado = m.alinhar_linhas(linhas, ouvidas)

        # Validação
        self.assertIsNone(resultado[1]["ini"])
        self.assertEqual(resultado[1]["cobertura"], 0)

    def test_ignora_ruido_transcrito_sem_palavras(self):
        # Cenário
        linhas = ["walk"]
        ouvidas = [ouvida("♪", 0.5), ouvida("walk", 1.0)]

        # Ação
        resultado = m.alinhar_linhas(linhas, ouvidas)

        # Validação
        self.assertEqual(resultado[0]["ini"], 1.0)


class AplicarTemposPrecisosTest(unittest.TestCase):
    def test_troca_pelos_tempos_precisos(self):
        # Cenário
        alinhadas = [alinhada("a", 10.0, 14.0)]
        precisos = [{"ini": 10.4, "fim": 14.2}]

        # Ação
        resultado = m.aplicar_tempos_precisos(alinhadas, precisos)

        # Validação
        self.assertEqual((resultado[0]["ini"], resultado[0]["fim"]), (10.4, 14.2))

    def test_descarta_tempo_preciso_longe_de_onde_a_linha_foi_ouvida(self):
        # Cenário
        alinhadas = [alinhada("a", 10.0, 14.0)]
        precisos = [{"ini": 30.0, "fim": 34.0}]

        # Ação
        resultado = m.aplicar_tempos_precisos(alinhadas, precisos)

        # Validação
        self.assertFalse(m.confiavel(resultado[0]))

    def test_linha_sem_tempo_preciso_deixa_de_ser_confiavel(self):
        # Cenário
        alinhadas = [alinhada("a", 10.0, 14.0)]

        # Ação
        resultado = m.aplicar_tempos_precisos(alinhadas, [None])

        # Validação
        self.assertFalse(m.confiavel(resultado[0]))

    def test_linha_nao_ouvida_continua_sem_tempo(self):
        # Cenário
        alinhadas = [alinhada("a", None, None, 0)]
        precisos = [{"ini": 10.0, "fim": 14.0}]

        # Ação
        resultado = m.aplicar_tempos_precisos(alinhadas, precisos)

        # Validação
        self.assertIsNone(resultado[0]["ini"])


class PalavrasDicaTest(unittest.TestCase):
    def test_junta_as_palavras_unicas_na_ordem(self):
        # Cenário
        linhas = ["Walk away, now", "walk on"]

        # Ação
        dica = m.palavras_dica(linhas)

        # Validação
        self.assertEqual(dica, "walk away now on")
