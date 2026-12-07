# Contribuindo com o Verso

Obrigado pelo interesse. Este guia cobre o necessário para mandar uma mudança que dê para revisar e aceitar sem idas e vindas.

## Ambiente

Para rodar o app inteiro basta o Docker:

```bash
docker compose up --build -d
```

Para desenvolver e rodar os testes sem o container:

- Python 3.12 e [uv](https://docs.astral.sh/uv/) no backend
- Node 22.23.4 ou mais novo na tela (exigência do Astro)

```bash
cd backend && uv run --no-project --python 3.12 --with-requirements requirements.txt python -m pytest
cd web && npm install && npm test && npm run build
```

Os testes não precisam dos modelos de áudio nem de internet. Se um teste novo precisar de rede, troque a chamada por um dublê.

## Testes

Toda mudança de comportamento vem com teste. Os testes seguem o padrão Arrange, Act, Assert, com as etapas marcadas em português:

```python
from verso.letra import letra_colada


def test_letra_colada_ignora_linhas_vazias_e_marcacoes():
    # Cenário
    texto = "[Chorus]\nLa la la\n\n  Do do do  \n"

    # Ação
    linhas = letra_colada(texto)

    # Validação
    assert linhas == ["La la la", "Do do do"]
```

No TypeScript os comentários são os mesmos, com `//`.

## Conteúdo de terceiros

Músicas e letras têm dono. Não entram no repositório:

- arquivos de áudio de qualquer tipo
- letras reais, mesmo um verso, em testes, exemplos, capturas de tela ou issues

Use conteúdo fictício. Os testes já usam nomes como `Banda Teste - Canção Teste` e frases como `La la la`.

## Credenciais

O token opcional do Claude fica só no `.env`, que está no `.gitignore`. Nunca coloque token, chave ou senha em código, teste, log ou issue. Se um segredo for commitado por engano, avise antes de qualquer outra coisa: ele precisa ser revogado, e apagar o commit não basta.

## Commits

- Um commit por mudança lógica. Se a mensagem começa a listar coisas sem relação, divida.
- Assunto no formato `tipo(escopo): descrição`, em português, verbo no imperativo e sem ponto final. Exemplos do histórico: `fix(alinhamento): preserva linha curta com pausa real`, `feat(entrada): mostra as músicas tocadas recentemente`.
- Tipos usados: `feat`, `fix`, `refactor`, `test`, `style`, `docs`, `chore`.
- Quando a mudança não for trivial, escreva um corpo explicando o porquê.

## Interface

- Todo texto visível é em português, com acentuação.
- O [DESIGN.md](DESIGN.md) descreve o visual e o [PRODUCT.md](PRODUCT.md) descreve para quem o produto é feito. Leia os dois antes de mexer na tela.
- O princípio que decide as dúvidas: a frase é a tela. O que não ajuda a ler e ouvir a frase do momento fica de fora.
- O visual segue o Monkeytype, mas a marca é própria. Não use o nome nem o logotipo dele na interface.

## Pull requests

Descreva o problema, o que mudou e como você testou. Mudança visual vem com captura de tela, usando conteúdo fictício. Antes de abrir, rode as duas suítes de teste e o build da tela.

Ao contribuir, você concorda que o seu código seja distribuído sob a [GPL-3.0](LICENSE), a mesma licença do projeto.
