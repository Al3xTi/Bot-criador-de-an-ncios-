# Bot criador de anúncios — Máquina de criativos Mormaii

Sistema que **cria vídeos de anúncio novos (9:16, 10 a 11 s) só remontando cenas de vídeos de referência**. Ele escolhe as cenas, escreve os textos com IA, corta na batida da música, aplica a identidade visual da marca e entrega o MP4 pronto. Cada vídeo novo sai diferente dos anteriores.

## O que tem aqui

| Pasta | O que é |
| --- | --- |
| [`bot/`](bot/) | **O bot**, em Python, para rodar no computador (VS Code). Cria vídeos em 1080p, importa vídeos novos, tem modo automático pelo Agendador do Windows. Comece pelo [`bot/README.md`](bot/README.md). |
| [`estudio-web/`](estudio-web/) | O **Estúdio de vídeos**: site em que o vídeo é montado no navegador. Gera roteiro com IA, mostra a prévia, deixa editar e exporta. Também recebe vídeos novos de referência. |
| [`prototipo-briefings/`](prototipo-briefings/) | Primeiro protótipo: gera **briefings** de anúncios (estáticos e vídeos) a partir das referências. |
| [`ferramentas/`](ferramentas/) | Scripts usados para analisar as referências e evoluir o motor: corte em cenas, catálogo, detecção de logo, motor v1, v2 e v3, preparação das cenas para o site. |
| [`roteiros/`](roteiros/) | Roteiros dos vídeos gerados nas versões 1, 2 e 3. |
| [`docs/`](docs/) | [Análise das referências](docs/analise-das-referencias.md) (os 8 tipos de criativo, a identidade e as fórmulas de texto) e o [relatório do projeto](docs/relatorio.md). |


## Novidade: fotos → vídeo

O bot também transforma artes estáticas (feed 4:5 e stories 9:16) em vídeos verticais: a câmera passa pelos elementos de cada arte (rosto, título, produto, detalhes, oferta, botão) no ritmo da música, sem cortar o texto da arte, e fecha na arte inteira com o CTA. Comando: `python bot.py fotos criar`. Detalhes na seção 9 de `bot/README.md`.

## Como o motor funciona

```
29 vídeos de referência → 195 cenas (corte automático) → 130 no catálogo (tipo, descrição, onde fica o texto antigo)
      → roteiro (IA escolhe cenas + escreve textos, sem repetir o histórico)
      → motor: enquadramento sem o texto antigo e sem o logo antigo, cor padronizada,
        texto animado palavra a palavra (*palavra* em turquesa), gancho no centro,
        cortes na batida, câmera lenta, whoosh e impacto, card final com oferta
      → MP4 1080x1920
```

## Evolução dos vídeos

| Versão | O que mudou |
| --- | --- |
| v1 | Remontagem com texto novo e card final, com faixa escura cobrindo o texto antigo |
| v2 | Tela cheia (zoom tira o texto antigo do quadro), cortes na batida, texto animado, logo real, card animado |
| v3 | Gancho no centro, palavra-chave em turquesa, cor padronizada, câmera lenta, "soco" de zoom, efeitos sonoros e sombra no texto. Correções: sem ponto final, e logo antigo tirado do quadro por enquadramento, sem inpaint, que manchava rostos |

![v1 x v2](docs/v1-x-v2.jpg)

## O que NÃO está no repositório

- **Os vídeos de referência** (ficam em `C:/arquivos/projecto trafego`): são da marca e pesados.
- **A mídia derivada deles**, como as cenas do site (`estudio-web/clips/`), as miniaturas, as trilhas em MP3 e as imagens do protótipo. Elas são geradas a partir dos vídeos com `ferramentas/prep_web.py` e `ferramentas/assets.py`.
- **A chave da API** (`.env`).

## Requisitos rápidos (bot)

Python 3.11+, ffmpeg e uma chave da API do Claude (opcional: sem ela, o bot cria por regras). Detalhes em [`bot/README.md`](bot/README.md).
