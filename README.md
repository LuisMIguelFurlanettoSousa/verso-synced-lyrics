# Verso

Estude inglês ouvindo música. Você arrasta um MP3 ou digita o nome da música, e a tela mostra só a frase do momento, com cada palavra acendendo quando é cantada e a tradução junto.

Por enquanto roda só na sua máquina.

## Instalar

Só precisa do Docker.

```bash
docker compose up --build -d
```

Depois abra <http://127.0.0.1:8317>. A primeira construção baixa cerca de 1 GB de modelos e demora alguns minutos.

Para desligar: `docker compose down`. As músicas preparadas continuam guardadas.

## Usar

A primeira análise de cada música roda na CPU e leva alguns minutos. Depois ela fica guardada e abre na hora. As 5 últimas aparecem na tela inicial, em "tocadas recentemente".

Na barra de cima você escolhe quantas vezes a música toca: uma só, 3x, 5x, 10x, infinito ou um número de 1 a 999. O número conta o total de vezes, incluindo a primeira.

| Tecla | O que faz |
|---|---|
| Espaço | Pausa e continua |
| ← → | Volta ou avança uma frase |
| T | Troca a ordem entre inglês e tradução |
| Esc | Sai da música |
| Ctrl + Shift + P | Abre a lista de temas |

Toda frase preenche no tempo medido na voz. Em algumas, a conferência com o Whisper não confirma a medida, e o preenchimento dessas pode ficar menos preciso.

Com a tradução em cima, o português vira a linha grande e preenche no ritmo do inglês cantado. Esse tempo é estimado, porque só o inglês é medido na voz.

## Temas

O visual e os 187 temas vêm do [Monkeytype](https://github.com/monkeytypegame/monkeytype), que é GPL-3.0. As paletas estão em `web/public/temas.json`, extraídas do commit `08fe15bc83a1`.

## Como funciona

A letra vem do [LRCLIB](https://lrclib.net). Com o nome da música, o áudio vem do YouTube. O Demucs isola a voz, o Whisper confere onde cada linha foi cantada e um alinhamento forçado mede o tempo de cada palavra. 

A tradução usa o serviço gratuito do Google Tradutor, com a letra enviada de uma vez para dar contexto. Esse serviço não é oficial: funciona para uso local, mas um site público precisa de uma API contratada. Quando o Google recusa o pedido, o que acontece se ele achar que a sua rede faz consultas automáticas, um modelo na própria máquina ([Opus-MT](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-pt), CC-BY-4.0) traduz, com resultado mais literal. Quem tem assinatura do Claude pode gerar um token com `claude setup-token` e colocá-lo num arquivo `.env`, copiado de `.env.example`. Com ele, a tradução segue o sentido da música e entende melhor as gírias.

## Desenvolver

```bash
cd backend && uv run --no-project --python 3.12 --with-requirements requirements.txt python -m pytest
cd web && npm install && npm test && npm run build    # Node 22.23.4 ou mais novo
```
