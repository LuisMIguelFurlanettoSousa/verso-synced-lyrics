"""Testes herdados da skill musica-para-anki."""
import unittest

import verso.youtube as m


def letra(artista="Banda Teste", faixa="Canção Teste", duracao=200.0, album="Disco", sincronizada="[00:01.00]linha",
          plana=None):
    return {"artistName": artista, "trackName": faixa, "albumName": album, "duration": duracao,
            "instrumental": False, "syncedLyrics": sincronizada, "plainLyrics": plana}


def video(id_="abc", titulo="Banda Teste - Canção Teste", canal="Canal Qualquer", duracao=200):
    return {"id": id_, "title": titulo, "channel": canal, "duration": duracao}


class EscolherTest(unittest.TestCase):
    def test_prefere_menor_diferenca_de_duracao(self):
        # Cenário
        videos = [video("longe", duracao=203), video("perto", duracao=201)]

        # Ação
        _, escolhido, diferenca = m.escolher([letra()], videos, "Banda Teste", "Canção Teste")

        # Validação
        self.assertEqual(escolhido["id"], "perto")
        self.assertEqual(diferenca, 1.0)

    def test_ignora_versao_alterada_mesmo_com_duracao_exata(self):
        # Cenário
        videos = [video("karaoke", titulo="Banda Teste - Canção Teste (Karaoke)"),
                  video("lento", titulo="Banda Teste - Canção Teste [slowed + reverb]"),
                  video("certo", duracao=202)]

        # Ação
        _, escolhido, _ = m.escolher([letra()], videos, "Banda Teste", "Canção Teste")

        # Validação
        self.assertEqual(escolhido["id"], "certo")

    def test_prefere_audio_oficial_a_letra_com_duracao_exata(self):
        # Cenário
        videos = [video("letra", titulo="Banda Teste - Canção Teste (Lyrics)"),
                  video("oficial", titulo="Banda Teste - Canção Teste (Official Audio)", duracao=202)]

        # Ação
        _, escolhido, _ = m.escolher([letra()], videos, "Banda Teste", "Canção Teste")

        # Validação
        self.assertEqual(escolhido["id"], "oficial")

    def test_prefere_reupload_a_clipe_oficial(self):
        # Cenário
        videos = [video("clipe", titulo="Banda Teste - Canção Teste (Official Music Video)"),
                  video("reupload", titulo="Banda Teste - Canção Teste (Lyrics)", duracao=202)]

        # Ação
        _, escolhido, _ = m.escolher([letra()], videos, "Banda Teste", "Canção Teste")

        # Validação
        self.assertEqual(escolhido["id"], "reupload")

    def test_devolve_none_fora_da_tolerancia(self):
        # Cenário
        videos = [video(duracao=210)]

        # Ação
        resultado = m.escolher([letra()], videos, "Banda Teste", "Canção Teste")

        # Validação
        self.assertIsNone(resultado)

    def test_exige_artista_no_titulo_ou_no_canal(self):
        # Cenário
        videos = [video(titulo="Outra Pessoa - Canção Teste", canal="Outra Pessoa")]

        # Ação
        resultado = m.escolher([letra()], videos, "Banda Teste", "Canção Teste")

        # Validação
        self.assertIsNone(resultado)

    def test_aceita_artista_que_aparece_so_no_canal(self):
        # Cenário
        videos = [video(titulo="Canção Teste", canal="Banda Teste - Topic")]

        # Ação
        _, escolhido, _ = m.escolher([letra()], videos, "Banda Teste", "Canção Teste")

        # Validação
        self.assertEqual(escolhido["id"], "abc")

    def test_ignora_video_sem_duracao(self):
        # Cenário
        videos = [video(duracao=None)]

        # Ação
        resultado = m.escolher([letra()], videos, "Banda Teste", "Canção Teste")

        # Validação
        self.assertIsNone(resultado)


    def test_rejeita_video_de_outra_musica_que_comeca_igual(self):
        # Cenário
        videos = [video(titulo="Banda Teste - Canção Teste Longa (Official Audio)")]

        # Ação
        resultado = m.escolher([letra()], videos, "Banda Teste", "Canção Teste")

        # Validação
        self.assertIsNone(resultado)

    def test_aceita_titulo_separado_por_dois_pontos(self):
        # Cenário
        videos = [video(titulo="Banda Teste: Canção Teste")]

        # Ação
        _, escolhido, _ = m.escolher([letra()], videos, "Banda Teste", "Canção Teste")

        # Validação
        self.assertEqual(escolhido["id"], "abc")

    def test_aceita_artista_colaborativo_pelo_primeiro_credito(self):
        # Cenário
        videos = [video(titulo="Banda Teste - Canção Teste ft. Outra Pessoa")]

        # Ação
        _, escolhido, _ = m.escolher([letra()], videos, "Banda Teste, Outra Pessoa", "Canção Teste")

        # Validação
        self.assertEqual(escolhido["id"], "abc")

    def test_banda_com_nome_de_versao_nao_e_rejeitada(self):
        # Cenário
        videos = [video(titulo="Live - Canção Teste")]

        # Ação
        _, escolhido, _ = m.escolher([letra(artista="Live")], videos, "Live", "Canção Teste")

        # Validação
        self.assertEqual(escolhido["id"], "abc")
