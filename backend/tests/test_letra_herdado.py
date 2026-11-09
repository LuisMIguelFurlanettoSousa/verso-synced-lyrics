"""Testes herdados da skill musica-para-anki."""
import unittest

import verso.letra as m


def letra(artista="Banda Teste", faixa="Canção Teste", duracao=200.0, album="Disco", sincronizada="[00:01.00]linha",
          plana=None):
    return {"artistName": artista, "trackName": faixa, "albumName": album, "duration": duracao,
            "instrumental": False, "syncedLyrics": sincronizada, "plainLyrics": plana}


class LrcParaLinhasTest(unittest.TestCase):
    def test_le_tempo_e_texto(self):
        # Cenário
        lrc = "[00:10.50]primeira linha\n[01:02.25]segunda linha"

        # Ação
        linhas = m.lrc_para_linhas(lrc)

        # Validação
        self.assertEqual(linhas, [{"t": 10.5, "texto": "primeira linha"}, {"t": 62.25, "texto": "segunda linha"}])

    def test_expande_varios_tempos_na_mesma_linha(self):
        # Cenário
        lrc = "[00:30.00][00:10.00]refrão\n[00:20.00]verso"

        # Ação
        linhas = m.lrc_para_linhas(lrc)

        # Validação
        self.assertEqual([(l["t"], l["texto"]) for l in linhas], [(10.0, "refrão"), (20.0, "verso"), (30.0, "refrão")])

    def test_mantem_linha_vazia_como_marcador_de_pausa(self):
        # Cenário
        lrc = "[00:10.00]linha\n[00:15.00]"

        # Ação
        linhas = m.lrc_para_linhas(lrc)

        # Validação
        self.assertEqual(linhas[1], {"t": 15.0, "texto": ""})

    def test_ignora_tags_de_metadados(self):
        # Cenário
        lrc = "[ar:Banda]\n[ti:Canção]\n[00:10.00]linha"

        # Ação
        linhas = m.lrc_para_linhas(lrc)

        # Validação
        self.assertEqual(len(linhas), 1)


class LinhasDaLetraTest(unittest.TestCase):
    def test_prefere_a_versao_com_tempos_para_manter_as_repeticoes(self):
        # Cenário
        registro = letra(sincronizada="[00:20.00]b\n[00:10.00][00:30.00]a", plana="a")

        # Ação
        linhas = m.linhas_da_letra(registro)

        # Validação
        self.assertEqual(linhas, ["a", "b", "a"])

    def test_usa_a_letra_simples_quando_nao_ha_tempos(self):
        # Cenário
        registro = letra(sincronizada=None, plana="verso um\n\n[Chorus]\nverso dois\n")

        # Ação
        linhas = m.linhas_da_letra(registro)

        # Validação
        self.assertEqual(linhas, ["verso um", "verso dois"])

    def test_ignora_marcador_vazio_de_pausa(self):
        # Cenário
        registro = letra(sincronizada="[00:10.00]a\n[00:15.00]\n[00:20.00]b")

        # Ação
        linhas = m.linhas_da_letra(registro)

        # Validação
        self.assertEqual(linhas, ["a", "b"])


class VocalizacaoTest(unittest.TestCase):
    def test_reconhece_linha_so_de_vocalizacao(self):
        # Cenário
        exemplos = ["Ooh, ooh", "La la la", "(Mmm)", "Yeah, yeah", "♪", "Nah nah nah", "Uh-huh", "Do do do",
                    "Woo-hoo", "Lalala", "Aaa", "Hey-ey"]

        # Ação
        resultados = [m.eh_vocalizacao(e) for e in exemplos]

        # Validação
        self.assertEqual(resultados, [True] * len(exemplos))

    def test_mantem_linha_com_palavra_real(self):
        # Cenário
        exemplos = ["Oh, my love", "Na na na, I miss you"]

        # Ação
        resultados = [m.eh_vocalizacao(e) for e in exemplos]

        # Validação
        self.assertEqual(resultados, [False, False])


class FiltrarLetrasTest(unittest.TestCase):
    def test_aceita_letra_sem_tempos(self):
        # Cenário
        resultados = [letra(sincronizada=None, plana="verso")]

        # Ação
        letras = m.filtrar_letras(resultados, "Banda Teste", "Canção Teste")

        # Validação
        self.assertEqual(len(letras), 1)

    def test_descarta_registro_sem_texto(self):
        # Cenário
        resultados = [letra(sincronizada=None, plana=None), letra()]

        # Ação
        letras = m.filtrar_letras(resultados, "Banda Teste", "Canção Teste")

        # Validação
        self.assertEqual(len(letras), 1)

    def test_descarta_outro_artista(self):
        # Cenário
        resultados = [letra(artista="Outra Pessoa")]

        # Ação
        letras = m.filtrar_letras(resultados, "Banda Teste", "Canção Teste")

        # Validação
        self.assertEqual(letras, [])

    def test_descarta_versao_ao_vivo(self):
        # Cenário
        resultados = [letra(faixa="Canção Teste (Live)")]

        # Ação
        letras = m.filtrar_letras(resultados, "Banda Teste", "Canção Teste")

        # Validação
        self.assertEqual(letras, [])

    def test_sem_artista_aceita_qualquer_um(self):
        # Cenário
        resultados = [letra(artista="Outra Pessoa")]

        # Ação
        letras = m.filtrar_letras(resultados, None, "Canção Teste")

        # Validação
        self.assertEqual(len(letras), 1)


    def test_descarta_outra_musica_que_comeca_igual(self):
        # Cenário
        resultados = [letra(faixa="Canção Teste Longa")]

        # Ação
        letras = m.filtrar_letras(resultados, "Banda Teste", "Canção Teste")

        # Validação
        self.assertEqual(letras, [])

    def test_aceita_sufixo_de_versao_no_titulo(self):
        # Cenário
        resultados = [letra(faixa="Canção Teste (feat. Alguém)"), letra(faixa="Canção Teste - Remastered 2011")]

        # Ação
        letras = m.filtrar_letras(resultados, "Banda Teste", "Canção Teste")

        # Validação
        self.assertEqual(len(letras), 2)

    def test_descarta_registro_so_com_marcas_vazias(self):
        # Cenário
        resultados = [letra(sincronizada="[00:01.00]\n[00:02.00]")]

        # Ação
        letras = m.filtrar_letras(resultados, "Banda Teste", "Canção Teste")

        # Validação
        self.assertEqual(letras, [])

    def test_compara_artista_por_palavras_inteiras(self):
        # Cenário
        resultados = [letra(artista="Taylorzinho")]

        # Ação
        letras = m.filtrar_letras(resultados, "Taylor", "Canção Teste")

        # Validação
        self.assertEqual(letras, [])


class PreferirArtistaExatoTest(unittest.TestCase):
    def test_fica_so_com_o_nome_exato(self):
        # Cenário
        letras = [letra(artista="Jeff Beck"), letra(artista="Beck"), letra(artista="Beck")]

        # Ação
        resultado = m.preferir_artista_exato(letras, "jeff beck")

        # Validação
        self.assertEqual([l["artistName"] for l in resultado], ["Jeff Beck"])

    def test_sem_nome_exato_mantem_todos(self):
        # Cenário
        letras = [letra(artista="Taylor Swift"), letra(artista="James Taylor")]

        # Ação
        resultado = m.preferir_artista_exato(letras, "Taylor")

        # Validação
        self.assertEqual(len(resultado), 2)
