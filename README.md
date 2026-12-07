<p align="center">
  <img src="web/public/favicon.svg" alt="Verso" width="88">
</p>

<h1 align="center">Verso</h1>
<p align="center"><strong>Estude inglês ouvindo música: só a frase do momento na tela, com cada letra acendendo quando é cantada e a tradução logo abaixo.</strong></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licen%C3%A7a-GPL--3.0-blue" alt="Licença GPL-3.0"></a>
  <img src="https://img.shields.io/badge/docker-compose-2496ED?logo=docker&logoColor=white" alt="Docker Compose">
  <img src="https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white" alt="Python 3.12">
  <img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Astro-BC52EE?logo=astro&logoColor=white" alt="Astro">
</p>

<p align="center">
  <img src="docs/imagens/demo.gif" alt="Frase em inglês preenchendo letra por letra, com a tradução em português embaixo" width="800">
  <br>
  <sub>Frase fictícia, escrita para esta demonstração.</sub>
</p>

Quem estuda inglês com música costuma abrir a letra traduzida num site e ir rolando a página enquanto a faixa toca. Cansa, e o olho sai da frase que está sendo cantada. No Verso você arrasta o MP3 ou digita o nome da música e fica só ouvindo e lendo. O tempo de cada palavra é medido na voz da própria gravação, então a frase acompanha o cantor, até nas partes em que as marcações públicas de letra erram.

## Começo rápido

Só precisa do [Docker](https://docs.docker.com/get-docker/).

```bash
git clone https://github.com/LuisMIguelFurlanettoSousa/verso-synced-lyrics.git
cd verso-synced-lyrics
docker compose up --build -d
```

Abra <http://127.0.0.1:8317>. A primeira construção baixa cerca de 1 GB de modelos e leva alguns minutos. Para desligar, `docker compose down`. As músicas já preparadas ficam guardadas num volume e voltam na próxima vez.

## O que ele faz

- **Frase do momento** para ler sem caçar a linha certa numa página cheia de texto
- **Preenchimento letra por letra** para ver exatamente qual palavra está sendo cantada
- **Tempo medido na voz** (Demucs + alinhamento forçado) para a frase não adiantar nem atrasar
- **Conferência com o Whisper** para marcar as linhas cujo tempo não foi confirmado no áudio
- **Tradução para o português** junto de cada frase, sem precisar de conta nem de token
- **Ordem invertida** (tecla `T`) para treinar lendo o português e ouvindo o inglês
- **Repetição de 1 a 999 vezes, ou infinita** para ouvir a mesma música em sequência sem tocar na tela
- **Busca pelo nome** para quem não tem o MP3: o áudio vem do YouTube e a letra do LRCLIB
- **Letra colada à mão** para músicas que o LRCLIB não conhece
- **Tocadas recentemente** para reabrir as últimas 5 músicas na hora, sem analisar de novo
- **187 temas de cor** (`Ctrl + Shift + P`) para estudar horas seguidas com o visual que cansa menos a vista
- **Roda na sua máquina** para o MP3 nunca sair dela: só o texto da letra vai para o serviço de tradução

<p align="center">
  <img src="docs/imagens/tela-inicial.png" alt="Tela inicial do Verso: área para arrastar o MP3 e campo de busca pelo nome da música" width="800">
</p>

## Como usar

A primeira análise de cada música roda na CPU e leva alguns minutos. Depois ela fica guardada e abre na hora.

Na barra de cima você escolhe quantas vezes a música toca: uma só, 3x, 5x, 10x, infinito ou um número de 1 a 999. O número conta o total de vezes, incluindo a primeira.

| Tecla | O que faz |
|---|---|
| Espaço | Pausa e continua |
| ← → | Volta ou avança uma frase |
| T | Troca a ordem entre inglês e tradução |
| Esc | Sai da música |
| Ctrl + Shift + P | Abre a lista de temas |

Com a tradução em cima, o português vira a linha grande e preenche no ritmo do inglês cantado. Esse tempo é estimado, porque só o inglês é medido na voz.

## Como funciona

```text
MP3 ou nome da música
   │
   ├─ letra ............ LRCLIB (ou colada à mão)
   ├─ áudio ............ arquivo enviado ou YouTube (yt-dlp)
   │
   ├─ Demucs ........... separa a voz dos instrumentos
   ├─ Whisper .......... confere onde cada linha foi cantada
   ├─ alinhamento ...... mede o início e o fim de cada palavra na voz
   └─ tradução ......... Google Tradutor, Opus-MT local ou Claude
```

O backend é Python com FastAPI e a tela é uma página estática em Astro. Tudo roda em CPU dentro de um único container.

### Tradução

Por padrão a letra vai inteira para o serviço gratuito do Google Tradutor, de uma vez, para a tradução ter contexto. Esse serviço não é oficial: serve para uso local, mas um site público precisaria de uma API contratada.

Se o Google recusar o pedido (acontece quando ele acha que a rede faz consultas automáticas), o [Opus-MT](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-pt) traduz na própria máquina, com resultado mais literal.

Quem tem assinatura do Claude pode gerar um token com `claude setup-token` e colocá-lo num arquivo `.env`, copiado de [`.env.example`](.env.example). Com ele, a tradução segue o sentido da música inteira e entende melhor as gírias. O `.env` fica fora do Git.

### Precisão

Toda frase preenche no tempo medido na voz. Quando o Whisper não confirma uma linha, vale a medida do alinhamento forçado, ou uma divisão do intervalo entre as linhas vizinhas quando não há medida. Nesses trechos o preenchimento pode ficar menos preciso.

## Desenvolvimento

```bash
# backend: 165 testes
cd backend && uv run --no-project --python 3.12 --with-requirements requirements.txt python -m pytest

# tela: 51 testes + build (Node 22.23.4 ou mais novo)
cd web && npm install && npm test && npm run build
```

Os testes não precisam dos modelos de áudio nem de internet. Mudar só o código e reconstruir a imagem é rápido, porque os modelos ficam numa camada anterior do `Dockerfile`.

## Contribuindo

O [CONTRIBUTING.md](CONTRIBUTING.md) explica como rodar o projeto, o padrão de commits e o que não pode entrar no repositório.

## Licença e créditos

O Verso é distribuído sob a [GPL-3.0](LICENSE).

- Visual e os 187 temas: [Monkeytype](https://github.com/monkeytypegame/monkeytype) (GPL-3.0). As paletas em `web/public/temas.json` foram extraídas do commit `08fe15bc83a1`.
- Tradução local: [Opus-MT](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-pt), do Helsinki-NLP (CC-BY-4.0).
- Letras: [LRCLIB](https://lrclib.net).
- Separação de voz: [Demucs](https://github.com/facebookresearch/demucs). Transcrição: [faster-whisper](https://github.com/SYSTRAN/faster-whisper).

Músicas e letras pertencem aos seus autores. O Verso não distribui nenhuma: cada pessoa usa os próprios arquivos, e o que é preparado fica só na máquina dela.

---

<p align="center">
  Se o Verso te ajudou a entender uma música, deixe uma ⭐ no repositório. É o que faz outras pessoas o encontrarem.
</p>
