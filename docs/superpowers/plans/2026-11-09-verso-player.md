# Verso: player local de letra sincronizada

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** a pessoa arrasta um MP3 ou digita o nome da música, confirma, espera o preparo e estuda vendo só a frase do momento, com as letras preenchendo e a tradução junto.

**Architecture:** backend FastAPI em Python, que reaproveita o alinhamento da skill `musica-para-anki`, roda uma música por vez e guarda tudo em disco. Página única em Astro, servida pelo próprio backend como arquivos estáticos. Um `docker compose up --build` sobe tudo em `127.0.0.1:8317`.

**Tech Stack:** Python 3.12, FastAPI, Demucs 4.0.1, torch/torchaudio 2.6.0 CPU, faster-whisper 1.2.1, yt-dlp, ffmpeg, Claude Code CLI, Astro 7, TypeScript, Docker.

**Spec:** `PRODUCT.md` e `.impeccable/surfaces/web-src-pages-index-astro.md`.

## Global Constraints

- Todo texto visível, comentário e commit em pt-br com acentuação correta. Nenhum caractere invisível.
- Testes em Triple A, com comentários `# Cenário`, `# Ação`, `# Validação` (Python) e `// Cenário`, `// Ação`, `// Validação` (TS).
- Commits atômicos na branch `feat/player-inicial`, autor `lfurlanettosousa@gmail.com`, sem co-autoria do Claude, assunto `tipo(escopo): descrição` e corpo com o porquê quando não for trivial.
- Letra só do LRCLIB ou colada pela pessoa. Nunca acessar o letras.mus.br.
- Versões fixas: `torch==2.6.0`, `torchaudio==2.6.0`, `faster-whisper==1.2.1`, `demucs==4.0.1`.
- Astro exige Node >= 22.23.4. O Node do sistema é 22.22.1, então builds locais usam `PATH=/home/luis/.local/opt/node24/bin:$PATH`.
- Porta publicada só em `127.0.0.1`.
- Sem Pydantic Settings, structlog, Prometheus ou conta de usuário.
- Código da skill é copiado para o repositório, porque o Docker não enxerga `~/.agents`.

## Contrato de dados

`dados/musicas/<id>/musica.json`, e o campo `musica` da API:

```json
{"id": "ravyn-lenae-love-me-not-a1b2c3d4", "artista": "...", "musica": "...", "duracao": 214.2,
 "linhas": [{"en": "...", "pt": "...", "ini": 12.3, "fim": 15.1, "sincronia": "palavras",
             "palavras": [{"texto": "Love", "ini": 12.3, "fim": 12.7}]}]}
```

`sincronia` é `"palavras"` (confirmada pelo Whisper, preenche palavra a palavra) ou `"aproximada"` (sem confirmação: a frase aparece acesa, sem preenchimento, com `ini` e `fim` das palavras em `null`).

Erros têm código: `SEM_LETRA`, `AUDIO_NAO_ENCONTRADO`, `ALINHAMENTO_RUIM`, `ANALISE`, `TRADUCAO`, `NAO_E_AUDIO`, `ARQUIVO_GRANDE`. Etapas, em ordem: `letra`, `voz`, `palavras`, `traducao`.

## Review Focus

1. Refrão repetido: cada repetição aparece no seu próprio tempo, com a mesma tradução. Teste na Task 2 e na Task 4.
2. Palavras que a normalização divide ou apaga (`rock-n-roll`, `&`, `1999`): o preenchimento não pode escorregar para a palavra errada. Teste na Task 2.
3. Linha sem confirmação no áudio: continua aparecendo, sem preenchimento e sem quebrar a ordem das frases. Teste na Task 2 e na Task 7.
4. Arquivo que não é áudio, id com `../` e MP3 sem etiquetas: resposta clara, sem acesso fora de `dados/`. Teste na Task 3 e na Task 6.
5. Token ausente ou tradução com número errado de linhas: erro legível, análise preservada, nova tentativa só traduz. Teste na Task 4 e na Task 5.

---

### Task 1: Letra e busca no LRCLIB

**Files:** Create `backend/verso/__init__.py`, `backend/verso/letra.py`, `backend/requirements.txt`, `backend/tests/test_letra.py`, `.gitignore`

**Interfaces:**
- Produces: `normalizar(texto)`, `slug(texto)`, `linhas_da_letra(registro) -> list[str]`, `filtrar_letras`, `preferir_artista_exato`, `letra_mais_proxima`, `versao_alterada`, `partes_do_titulo`, `artista_bate`, `eh_vocalizacao(texto) -> bool`, `chave_repeticao(texto) -> str`, `buscar_letras(musica, artista) -> list[dict]`, `buscar_candidatos(consulta) -> list[dict]`, `candidatos_de(resultados, consulta, limite=6) -> list[dict]`, `letra_colada(texto) -> list[str]`.

- [ ] **Step 1: Copiar os testes dessas funções de `~/.agents/skills/musica-para-anki/scripts/test_musica_anki.py` e acrescentar:**

```python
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

def test_letra_colada_ignora_linhas_vazias_e_marcacoes():
    # Cenário
    texto = "[Chorus]\nLove me not\n\n  Love me  \n"
    # Ação
    linhas = letra_colada(texto)
    # Validação
    assert linhas == ["Love me not", "Love me"]
```

- [ ] **Step 2: Rodar `cd backend && uv run --python 3.12 --with-requirements requirements.txt pytest tests/test_letra.py -v`.** Esperado: FALHA, módulo inexistente.
- [ ] **Step 3: Copiar as funções de `musica_anki.py:94-138, 251-258, 277-312, 338-340, 359-366` e implementar as novas.** `buscar_candidatos` chama `https://lrclib.net/api/search?q=`, User-Agent `verso/0.1`. `candidatos_de` ordena pelos mais repetidos no resultado. `requirements.txt`: `fastapi`, `uvicorn`, `python-multipart`, `httpx`, `pytest`. O `.gitignore` cobre `dados/`, `.env`, `web/dist/`, `web/node_modules/`, `web/.astro/`, `.venv/`, `__pycache__/` e `.pytest_cache/`.
- [ ] **Step 4: Rodar os testes.** Esperado: PASSA.
- [ ] **Step 5: Commit** `feat(letra): busca letra e candidatos no LRCLIB`

### Task 2: Alinhamento palavra a palavra

**Files:** Create `backend/verso/alinhamento.py`, `backend/verso/analise_audio.py`, `backend/requirements-audio.txt`, `backend/tests/test_alinhamento.py`

**Interfaces:**
- Consumes: `normalizar`, `eh_vocalizacao`.
- Produces: `alinhar_linhas`, `palavras_dica`, `proporcao_alinhada`, `ALINHAMENTO_MINIMO = 0.6`, `agrupar_por_linha(quadros: list[tuple[int, int]], presenca: list[list[bool]], segundos_por_quadro: float) -> list[dict | None]`, `palavras_de_exibicao(linha: str, tempos: list[list[float] | None] | None) -> list[dict]`, `montar_linhas(linhas: list[str], ouvidas: list[dict], precisos: list[dict | None], duracao: float) -> list[dict]`.
- `analise_audio.py <áudio> <pasta> <entrada.json> <saída.json>` imprime `ETAPA voz` e `ETAPA palavras` em stdout, com flush. Saída: `{"ouvidas": [...], "precisos": [{"ini", "fim", "palavras": [[ini, fim] | null, ...]} | null]}`, com `palavras` na ordem de `normalizar(linha).split()`.

- [ ] **Step 1: Copiar os testes de `alinhar_palavras`, `alinhar_linhas`, `aplicar_tempos_precisos` e acrescentar:**

```python
def test_token_sem_letras_nao_desloca_as_palavras_seguintes():
    # Cenário: "1999" não existe no vocabulário do alinhador
    quadros, presenca = [(0, 10), (20, 30)], [[True, False, True]]
    # Ação
    grupos = agrupar_por_linha(quadros, presenca, 0.1)
    # Validação
    assert grupos == [{"ini": 0.0, "fim": 3.0, "palavras": [[0.0, 1.0], None, [2.0, 3.0]]}]

def test_palavra_dividida_na_normalizacao_vira_um_trecho_so():
    # Cenário: "rock-n-roll" normaliza para três tokens e "&" para nenhum
    tempos = [[1.0, 1.2], [1.2, 1.3], [1.3, 1.6], [2.0, 2.5]]
    # Ação
    palavras = palavras_de_exibicao("rock-n-roll & baby,", tempos)
    # Validação
    assert palavras == [{"texto": "rock-n-roll", "ini": 1.0, "fim": 1.6},
                        {"texto": "&", "ini": 1.6, "fim": 1.6},
                        {"texto": "baby,", "ini": 2.0, "fim": 2.5}]

def test_linha_sem_confirmacao_fica_aproximada_no_vao_entre_vizinhas():
    # Cenário: o Whisper só ouviu a primeira e a última linha
    linhas = ["um dois", "tres quatro", "cinco seis"]
    ouvidas = [{"p": "um", "i": 1.0, "f": 1.5}, {"p": "dois", "i": 1.5, "f": 2.0},
               {"p": "cinco", "i": 8.0, "f": 8.5}, {"p": "seis", "i": 8.5, "f": 9.0}]
    precisos = [{"ini": 1.0, "fim": 2.0, "palavras": [[1.0, 1.5], [1.5, 2.0]]}, None,
                {"ini": 8.0, "fim": 9.0, "palavras": [[8.0, 8.5], [8.5, 9.0]]}]
    # Ação
    saida = montar_linhas(linhas, ouvidas, precisos, 10.0)
    # Validação
    assert [l["sincronia"] for l in saida] == ["palavras", "aproximada", "palavras"]
    assert 2.0 <= saida[1]["ini"] < saida[1]["fim"] <= 8.0
    assert saida[1]["palavras"][0]["ini"] is None

def test_refrao_repetido_aparece_nas_duas_vezes():
    # Cenário
    linhas = ["ola mundo", "ola mundo"]
    ouvidas = [{"p": "ola", "i": 1.0, "f": 1.5}, {"p": "mundo", "i": 1.5, "f": 2.0},
               {"p": "ola", "i": 5.0, "f": 5.5}, {"p": "mundo", "i": 5.5, "f": 6.0}]
    precisos = [{"ini": 1.0, "fim": 2.0, "palavras": [[1.0, 1.5], [1.5, 2.0]]},
                {"ini": 5.0, "fim": 6.0, "palavras": [[5.0, 5.5], [5.5, 6.0]]}]
    # Ação
    saida = montar_linhas(linhas, ouvidas, precisos, 10.0)
    # Validação
    assert [l["ini"] for l in saida] == [1.0, 5.0]
```

- [ ] **Step 2: Rodar os testes.** Esperado: FALHA.
- [ ] **Step 3: Implementar.** Copiar `musica_anki.py:143-225`. `montar_linhas`: confirma pela regra de `aplicar_tempos_precisos` e `confiavel`. Em linha sem confirmação, usar o tempo preciso se couber entre as vizinhas; senão dividir o vão em partes iguais entre as linhas seguidas sem confirmação. Copiar `analisar_audio.py` para `analise_audio.py`, importando torch só lá, trocando o corte final de `alinhar_letra` por `agrupar_por_linha` e mantendo um token por palavra, com `presenca[i][j] = False` quando não há letra reconhecível. `requirements-audio.txt` traz as versões fixas e `soundfile`.
- [ ] **Step 4: Rodar os testes.** Esperado: PASSA.
- [ ] **Step 5: Commit** `feat(alinhamento): mede o tempo de cada palavra`

### Task 3: Reconhecer o arquivo e achar o áudio pelo nome

**Files:** Create `backend/verso/identificar.py`, `backend/verso/youtube.py`, `backend/tests/test_identificar.py`, `backend/tests/test_youtube.py`

**Interfaces:**
- Produces: `e_audio(caminho) -> bool`, `descrever(caminho, nome_original) -> dict` (`artista`, `musica`, `duracao`), `adivinhar_do_nome(nome) -> tuple[str | None, str | None]`, `converter_para_mp3(origem, destino)` (MP3 CBR 192 kbps, para o navegador buscar posição com precisão), `duracao_audio(caminho) -> float`; `youtube.obter_audio(artista, musica, letras, pasta) -> tuple[Path, dict]`, que levanta `AudioNaoEncontrado`.

- [ ] **Step 1: Copiar os testes de `escolher`, `video_compativel` e `tipo_video` e acrescentar:**

```python
@pytest.mark.parametrize("nome, esperado", [
    ("Ravyn Lenae - Love Me Not.mp3", ("Ravyn Lenae", "Love Me Not")),
    ("03. Love Me Not (Official Video).mp3", (None, "Love Me Not")),
    ("track01.mp3", (None, None)),
])
def test_adivinhar_do_nome(nome, esperado):
    # Cenário e Ação
    resultado = adivinhar_do_nome(nome)
    # Validação
    assert resultado == esperado

def test_arquivo_de_texto_nao_e_audio(tmp_path):
    # Cenário
    falso = tmp_path / "musica.mp3"
    falso.write_text("não sou uma música", encoding="utf-8")
    # Ação e Validação
    assert e_audio(falso) is False
```

- [ ] **Step 2: Rodar os testes.** Esperado: FALHA.
- [ ] **Step 3: Implementar.** Etiquetas e duração via `ffprobe`. Copiar `musica_anki.py:283-287, 317-335, 343-354, 369-387`. `obter_audio` busca os vídeos, aplica `escolher` e baixa.
- [ ] **Step 4: Rodar os testes.** Esperado: PASSA.
- [ ] **Step 5: Commit** `feat(entrada): reconhece o arquivo e busca áudio pelo nome`

### Task 4: Tradução pelo sentido da música

**Files:** Create `backend/verso/traducao.py`, `backend/tests/test_traducao.py`

**Interfaces:**
- Consumes: `chave_repeticao`, `eh_vocalizacao`.
- Produces: `traduzir(linhas: list[str], artista: str, musica: str, executar=subprocess.run) -> list[str]`, `ErroTraducao`.

- [ ] **Step 1: Escrever os testes**

```python
def resposta(*traducoes):
    saida = json.dumps({"is_error": False, "structured_output": {"traducoes": list(traducoes)}})
    return lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout=saida, stderr="")

def test_refrao_recebe_a_mesma_traducao_e_vocalizacao_fica_vazia():
    # Cenário
    linhas = ["Love me", "Oh oh", "Love me."]
    # Ação
    saida = traduzir(linhas, "A", "B", executar=resposta("Me ame"))
    # Validação
    assert saida == ["Me ame", "", "Me ame"]

def test_numero_errado_de_traducoes_tenta_de_novo_e_desiste():
    # Cenário
    chamadas = []
    def executar(*a, **k):
        chamadas.append(a)
        return resposta("uma", "duas")(*a, **k)
    # Ação e Validação
    with pytest.raises(ErroTraducao):
        traduzir(["so uma linha"], "A", "B", executar=executar)
    assert len(chamadas) == 2
```

- [ ] **Step 2: Rodar os testes.** Esperado: FALHA.
- [ ] **Step 3: Implementar.** Comando já testado nesta máquina: `claude -p --model sonnet --output-format json --json-schema <schema> --tools "" --no-session-persistence --setting-sources "" --strict-mcp-config`, com o prompt na entrada padrão. Não usar `--bare`, que ignora login por token. O resultado vem em `structured_output.traducoes`. As instruções de tradução são o parágrafo "Antes de traduzir qualquer linha..." do `SKILL.md` da skill. Enviar a letra inteira para contexto e só as linhas únicas para traduzir. Timeout 300 s.
- [ ] **Step 4: Rodar os testes.** Esperado: PASSA.
- [ ] **Step 5: Commit** `feat(traducao): traduz a letra pelo sentido da música`

### Task 5: Preparo em etapas com cache

**Files:** Create `backend/verso/preparo.py`, `backend/tests/test_preparo.py`

**Interfaces:**
- Consumes: Tasks 1 a 4.
- Produces: `Servicos` (dataclass com `buscar_letras`, `obter_audio`, `analisar`, `traduzir`, `converter`, `duracao`), `Preparos(raiz: Path, servicos: Servicos, executor=None)`, com `salvar_envio(arquivo) -> str`, `caminho_envio(envio) -> Path | None`, `iniciar(artista, musica, envio=None, letra=None) -> str`, `situacao(id_) -> dict | None`, `caminho_audio(id_) -> Path | None`. `situacao` devolve `{"estado": "preparando", "etapa": ...}`, `{"estado": "erro", "erro": ...}` ou `{"estado": "pronta", "musica": {...}}`.

- [ ] **Step 1: Escrever os testes, com serviços falsos e um executor que roda na hora**

```python
def test_falha_na_traducao_preserva_a_analise_e_nova_tentativa_so_traduz(tmp_path, servicos):
    # Cenário
    servicos.traduzir = Mock(side_effect=[ErroTraducao("sem token"), ["tradução"]])
    preparos = Preparos(tmp_path, servicos, executor=ImediatoExecutor())
    # Ação
    id_ = preparos.iniciar("A", "B")
    primeira = preparos.situacao(id_)
    preparos.iniciar("A", "B")
    segunda = preparos.situacao(id_)
    # Validação
    assert primeira == {"estado": "erro", "erro": "TRADUCAO"}
    assert segunda["estado"] == "pronta"
    servicos.analisar.assert_called_once()

def test_musica_ja_pronta_nao_processa_de_novo(tmp_path, servicos):
    # Cenário
    preparos = Preparos(tmp_path, servicos, executor=ImediatoExecutor())
    preparos.iniciar("A", "B")
    # Ação
    preparos.iniciar("A", "B")
    # Validação
    servicos.analisar.assert_called_once()
```

Acrescentar testes para `SEM_LETRA`, `ALINHAMENTO_RUIM` e letra colada, que não chama `buscar_letras`.

- [ ] **Step 2: Rodar os testes.** Esperado: FALHA.
- [ ] **Step 3: Implementar.** Id: `{slug(artista)}-{slug(musica)}-{sha1(origem)[:8]}`, com `origem` igual aos bytes do envio ou à letra colada, ou `b"youtube"`. Em disco: `audio.mp3`, `letra.json`, `analise.json`, `traducao.json`, `musica.json`. Cada arquivo existente pula sua etapa. `musica.json` é gravado por arquivo temporário e renomeação. `ThreadPoolExecutor(max_workers=1)` e dicionário de estados protegido por `Lock`. `analisar` real roda `python -m verso.analise_audio` e repassa cada `ETAPA` para o estado.
- [ ] **Step 4: Rodar os testes.** Esperado: PASSA.
- [ ] **Step 5: Commit** `feat(preparo): executa as etapas com cache em disco`

### Task 6: API

**Files:** Create `backend/verso/app.py`, `backend/verso/__main__.py`, `backend/tests/test_app.py`

**Interfaces:** `criar_app(preparos, pasta_web=None) -> FastAPI`.

| Rota | Resposta |
|---|---|
| `POST /api/identificar` (multipart `arquivo`) | `{"envio", "artista", "musica", "candidatos": [{"artista", "musica", "duracao"}]}`, 415 `{"erro": "NAO_E_AUDIO"}`, 413 `{"erro": "ARQUIVO_GRANDE"}` acima de 50 MB |
| `GET /api/buscar?q=` | `{"candidatos": [...]}` |
| `POST /api/musicas` `{"artista", "musica", "envio", "letra"}` | 202 `{"id"}` |
| `GET /api/musicas/{id}` | `situacao`, ou 404 |
| `GET /api/musicas/{id}/audio` | `audio/mpeg` com suporte a Range |
| `/` | arquivos estáticos do build |

- [ ] **Step 1: Escrever os testes** com `TestClient`: 415 para arquivo de texto; 404 para `GET /api/musicas/..%2f..%2fetc` e para id fora de `^[a-z0-9-]{1,200}$`; 206 ao pedir `Range: bytes=0-99` do áudio; candidatos ordenados pela duração mais próxima do arquivo enviado; candidatos vindos da etiqueta quando o nome do arquivo não ajuda.
- [ ] **Step 2: Rodar os testes.** Esperado: FALHA.
- [ ] **Step 3: Implementar**, lendo o upload em blocos e parando em 50 MB. Em `verso/__main__.py`, montar os serviços reais e subir o uvicorn.
- [ ] **Step 4: Rodar a suíte inteira do backend.** Esperado: PASSA.
- [ ] **Step 5: Commit** `feat(api): expõe entrada, preparo e áudio`

### Task 7: Lógica da sessão de estudo

**Files:** Create `web/package.json`, `web/tsconfig.json`, `web/astro.config.mjs`, `web/src/scripts/sessao.ts`, `web/tests/sessao.test.ts`

**Interfaces:** `FANTASMA_S = 0.6`, `FOLGA_S = 0.8`, `VAO_MUSICA_S = 4`; `oQueMostrar(linhas: Linha[], t: number): {tipo: "frase", indice: number} | {tipo: "musica"} | {tipo: "nada"}`; `progressoPalavra(palavra: Palavra, t: number): number`; `tempoAoNavegar(linhas: Linha[], t: number, direcao: -1 | 1): number`.

- [ ] **Step 1: Escrever os testes com `node:test`**

```ts
test("mostra a frase como fantasma antes de ser cantada", () => {
  // Cenário
  const linhas = [linha(10, 12)];
  // Ação
  const antes = oQueMostrar(linhas, 9.5);
  // Validação
  assert.deepEqual(antes, { tipo: "frase", indice: 0 });
});

test("vão longo sem voz mostra a nota musical", () => {
  // Cenário
  const linhas = [linha(1, 2), linha(20, 22)];
  // Ação
  const meio = oQueMostrar(linhas, 10);
  // Validação
  assert.deepEqual(meio, { tipo: "musica" });
});

test("voltar no meio da frase repete ela, e logo no início vai para a anterior", () => {
  // Cenário
  const linhas = [linha(1, 2), linha(5, 9)];
  // Ação e Validação
  assert.equal(tempoAoNavegar(linhas, 7, -1), 4.85);
  assert.equal(tempoAoNavegar(linhas, 5.5, -1), 0.85);
});

test("linha aproximada não tem progresso por palavra", () => {
  // Cenário
  const palavra = { texto: "oi", ini: null, fim: null };
  // Ação e Validação
  assert.equal(progressoPalavra(palavra, 5), 1);
});
```

- [ ] **Step 2: Rodar `cd web && PATH=/home/luis/.local/opt/node24/bin:$PATH node --test tests/`.** Esperado: FALHA.
- [ ] **Step 3: Implementar.** Astro `output: "static"`, `tsconfig` com `allowImportingTsExtensions`. Saltos para `ini - 0.15`, limitado a 0.
- [ ] **Step 4: Rodar os testes.** Esperado: PASSA.
- [ ] **Step 5: Commit** `feat(sessao): decide a frase de cada instante`

### Task 8: A tela

**Files:** Create `web/src/pages/index.astro`, `web/src/styles/sala.css`, `web/src/scripts/api.ts`, `web/src/scripts/app.ts`

Antes de editar, ler `/home/luis/.claude/skills/impeccable/reference/craft-floor.md`. Seguir o direction contract do surface brief.

Regras de comportamento:

- Estados: `entrada`, `lendo`, `confirmar`, `sem_resultado`, `colar`, `preparo`, `pronta`, `sessao`, `erro`. Todos usam a mesma linha de base no terço inferior, e o texto cresce para cima, como legenda.
- A janela inteira aceita o arquivo, e clicar em "Arraste o MP3" abre o seletor. Arrastar e pausar acendem a sala.
- `location.hash` guarda o id: recarregar a página retoma o preparo ou a sessão.
- Preenchimento: `background-clip: text` com gradiente controlado por `--p` em cada `<span>`. Só a palavra ativa é atualizada, em `requestAnimationFrame`, lendo `audio.currentTime`. Com `prefers-reduced-motion`, a palavra acende sem a borda suave. Em `forced-colors`, sem recorte.
- Toda letra entra por `textContent`.
- Ordem salva em `localStorage` (`verso.ordem`), com `try/catch`. O inglês continua grande nas duas ordens, e a tradução continua menor.
- A música repete sozinha ao terminar. O cursor some após 2,5 s parado.
- Teclado: Espaço pausa, ← → mudam de frase, T troca a ordem, Esc sai. As dicas são botões reais, aparecem nos primeiros 4 s e quando o ponteiro se move.
- Preparo: contagem de película de 4 a 1, um número por etapa. O ponteiro gira sem porcentagem. O título da aba avisa quando ficar pronta.
- Enter confirma e ↑ ↓ escolhem na lista de candidatos.

Textos exatos:

| Onde | Texto |
|---|---|
| Entrada | `Arraste o MP3 da música` / `ou digite o nome da música` |
| Arrastando | `Pode soltar` |
| Confirmar | `É essa? Enter para confirmar` / `Não é essa` |
| Sem resultado | `Não achei essa música.` / `Tentar outro nome` / `Colar a letra` |
| Etapas | `Procurando a letra` / `Separando a voz da música` / `Encontrando cada palavra` / `Traduzindo pelo sentido da música` |
| Aviso do preparo | `Leva alguns minutos. Pode deixar esta aba aberta e fazer outra coisa.` |
| Pronta | `Espaço para começar` |
| Dicas | `Espaço pausa` / `← → muda de frase` / `T troca a ordem` / `Esc sai` |
| `SEM_LETRA` | `Não achei a letra dessa música.` |
| `AUDIO_NAO_ENCONTRADO` | `Não achei o áudio dessa música. Tente arrastar o MP3.` |
| `ALINHAMENTO_RUIM` | `A letra não bateu com esse áudio. Pode ser outra versão da música.` |
| `ANALISE` | `A análise do áudio falhou.` |
| `TRADUCAO` | `A tradução falhou. A análise ficou salva, então tentar de novo é rápido.` |
| `NAO_E_AUDIO` | `Esse arquivo não parece ser uma música.` |
| `ARQUIVO_GRANDE` | `Esse arquivo passa de 50 MB.` |

- [ ] **Step 1: Implementar a página**, com a fonte `@fontsource-variable/atkinson-hyperlegible-next`, hospedada no próprio build.
- [ ] **Step 2: Rodar `PATH=/home/luis/.local/opt/node24/bin:$PATH npm run build` em `web/`.** Esperado: `dist/index.html` gerado e sem erro.
- [ ] **Step 3: Commit** `feat(tela): cria a sessão legendada`

### Task 9: Docker e teste de ponta a ponta

**Files:** Create `Dockerfile`, `docker-compose.yml`, `.env.example`, `.dockerignore`, `README.md`

- [ ] **Step 1: Escrever o `Dockerfile`** em dois estágios. `node:24-slim` gera o build do Astro. `python:3.12-slim` instala `ffmpeg`, deno, torch CPU pelo índice `https://download.pytorch.org/whl/cpu`, dependências, `yt-dlp[default]` e o Claude Code `2.1.321`, baixa os modelos durante o build (`python -m verso.analise_audio --baixar-modelos`) e roda como usuário comum de uid 1000.
- [ ] **Step 2: Escrever o `docker-compose.yml`**: porta `127.0.0.1:8317:8000`, volume `./dados:/dados`, `env_file` opcional. `.env.example` traz `CLAUDE_CODE_OAUTH_TOKEN=`.
- [ ] **Step 3: Rodar `docker compose up --build -d` e `curl -s -o /dev/null -w '%{http_code}' 127.0.0.1:8317/`.** Esperado: `200`.
- [ ] **Step 4: Pedir à pessoa que rode `claude setup-token` e coloque o token no `.env`.** Reiniciar o serviço.
- [ ] **Step 5: Teste real pelo navegador**, com Playwright: buscar "Love Me Not" pelo nome e chegar à sessão. Depois arrastar um MP3 com etiquetas da mesma música e confirmar que é reconhecido. Conferir que frases aparecem no momento certo, que a ordem troca e que a pausa acende a sala.
- [ ] **Step 6: Escrever o `README.md`** com instalação em três comandos, e commitar em `chore(docker): sobe o app com um comando`

### Task 10: Fechamento visual

- [ ] **Step 1:** Capturar `.impeccable/review/desktop.png` e `mobile.png`, nos estados de entrada e de sessão, e rodar `impeccable detect --json web/src`. Corrigir o que for mecânico.
- [ ] **Step 2:** Rodar o agente `impeccable-finish-reviewer`, sem histórico, e agir conforme a decisão dele, no máximo em duas rodadas.
- [ ] **Step 3:** Rodar o agente `impeccable-documenter`. Esperado: `DESIGN.md` e `.impeccable/design.json` criados.
- [ ] **Step 4: Commit** `docs(design): registra o sistema visual`
