# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Tela em Astro, escolha do usuário para manter a página leve. Backend em Python, que reaproveita a análise de áudio da skill `musica-para-anki`. Tudo sobe com Docker em um comando. Hoje roda só na máquina do usuário; um site público fica para depois e a hospedagem não foi decidida.

## Users

Brasileiros estudando inglês com música. O primeiro usuário é o próprio autor, que escolhe uma música e a escuta umas 10 vezes seguidas acompanhando a tradução.

## Product Purpose

Tirar o trabalho de acompanhar a letra. Hoje a pessoa abre o letras.mus.br e vai scrollando a tradução enquanto a música toca, o que cansa e desvia a atenção. Aqui ela entrega o MP3 ou o nome da música e fica só ouvindo e lendo a frase daquele momento. Dá certo quando a pessoa ouve a música inteira várias vezes sem tocar na tela.

## Positioning

O tempo de cada palavra é medido na voz da própria gravação, em vez de confiar em marcações de terceiros, que vieram erradas nos testes.

## Operating Context

Estudo individual e repetido no computador, com a mesma música em sequência. A pessoa olha para a tela de relance enquanto ouve, muitas vezes por longos períodos. Qualquer elemento além da frase compete com o que ela está tentando aprender.

## Capabilities and Constraints

- Entrada: arrastar um MP3 ou digitar o nome da música. As 5 últimas tocadas ficam na tela inicial e abrem sem processar de novo.
- Reconhecimento pelo arquivo: lê as etiquetas e o nome do arquivo, mostra a música encontrada e espera a pessoa confirmar ou corrigir, porque a análise leva alguns minutos.
- A letra vem do LRCLIB. O letras.mus.br bloqueia acesso automático e esse bloqueio não deve ser contornado.
- Com só o nome da música, o áudio vem do YouTube, como na skill. Isso vale para o uso local; a origem do áudio num site público está em aberto.
- Análise: voz isolada com Demucs, alinhamento forçado da letra sobre a voz e conferência com Whisper. Roda em CPU e só em inglês.
- Tela de estudo: somente a frase do momento, com as letras preenchendo conforme são cantadas, e o áudio tocando.
- Duas disposições à escolha: inglês grande com a tradução menor embaixo, ou tradução grande com o inglês menor embaixo. A linha de cima é sempre a que preenche e tem cursor. Na tradução, o tempo é estimado pelo ritmo do inglês cantado, em proporção de letras.
- Tela em português, músicas em inglês, tradução para português.
- Toda linha preenche e tem cursor. Se o Whisper não confirmar a linha, vale o tempo medido pelo alinhamento forçado, ou uma divisão do vão entre as vizinhas quando não houver medida. Nesses casos o tempo pode ser menos preciso.
- Em aberto: nome definitivo (Verso é provisório), hospedagem e conta de usuário no site futuro.
- Tradução sem configuração, pelo serviço gratuito do Google Tradutor. Com um token do Claude, ela segue o sentido da música inteira.
- Em aberto: o serviço gratuito do Google não é oficial. Um site público precisa de uma API de tradução contratada.
- As paletas de temas vêm do Monkeytype, que é GPL-3.0. Por isso o Verso inteiro é distribuído sob a GPL-3.0 desde que o repositório ficou público, em 2026-12-07.

## Brand Commitments

Minimalista, amigável e confortável de usar por muito tempo, sem distrações. Esses termos vêm do usuário. O estilo e os 187 temas seguem o Monkeytype, por pedido explícito do usuário. O produto continua com nome próprio, sem o nome nem o logotipo daquele site.

## Evidence on Hand

Nenhum depoimento, métrica ou cliente. Não inventar. Músicas e letras têm direitos de terceiros, então exemplos públicos devem usar conteúdo autoral ou marcado como fictício.

## Product Principles

1. A frase é a tela. O que não ajuda a ler e ouvir aquela frase sai de cena.
2. Pouco esforço para começar: arrastar ou digitar, confirmar, e pronto.
3. Confirmar antes de fazer a pessoa esperar.
4. A frase sempre acompanha a música. O que não foi confirmado no áudio fica marcado internamente como estimado.
