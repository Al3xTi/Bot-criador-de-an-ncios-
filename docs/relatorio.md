# Relatório: máquina de criativos Mormaii

Dec 18, 2026 · @Alejandro Galerza

## Resumo

A máquina de criativos já gera vídeos novos de 10 a 11 segundos, no formato 9:16, só remontando cenas dos 29 vídeos de referência da Mormaii. Cada vídeo leva cerca de 35 segundos para renderizar. Antes de rodar em campanha, faltam três coisas: confirmar a oferta vigente, definir uma trilha licenciada e ligar o motor de vídeo ao protótipo, para que a equipe gere sem depender de mim.

- **Base analisada:** 62 criativos (33 estáticos e 29 vídeos), organizados em 8 tipos de anúncio.
- **Catálogo de cenas:** os 29 vídeos foram cortados em 195 cenas. Dessas, 130 podem ser reaproveitadas; as outras têm texto cobrindo a tela inteira.
- **Vídeos gerados:** 3 conceitos novos, cada um em três versões. A v2 corrigiu os problemas da v1: imagem espremida, texto parado e cortes fora do ritmo.
- **Direção combinada:** por enquanto o bot usa só os arquivos enviados e não gera imagens com IA.

## Entregas

| Entrega | O que faz | Onde está |
| --- | --- | --- |
| [Análise das referências](https://claude.ai/artifact/J8TAwwpC5knzmAHJWKhqph) | Os 8 tipos de criativo, a identidade visual, as fórmulas de texto, a estrutura dos vídeos e a receita do briefing | Doc no claude.ai |
| [Protótipo Máquina de criativos](https://claude.ai/artifact/DZCWFKE1tRv7HxCufg2Xmh) | Gera briefings com IA a partir de produto, oferta e objetivo, com prévia visual; tem biblioteca de referências e lista de salvos | Página no claude.ai |
| Catálogo de cenas | 195 cenas com tempo e vídeo de origem; 130 classificadas por tipo (close, treino, surf, fábrica, modelo, produto 3D, card final) | Arquivo cenas.json no ambiente de trabalho |
| Motor de vídeo v2 | Transforma um roteiro curto num MP4 1080x1920 pronto para Reels e TikTok | Script render2.py no ambiente de trabalho |
| 6 vídeos (3 conceitos × v1 e v2) | Exemplos gerados pelo motor | Enviados no chat |
| [Radar de concorrentes](https://claude.ai/artifact/HafxMt6GHwNZzBnHcQZR6U) | Ranking de anúncios de concorrentes por sinais públicos (protótipo com dados de exemplo, feito em outra conversa do projeto) | Página no claude.ai |

O catálogo e o motor ainda estão só no ambiente de trabalho desta conversa, que fica disponível por até 30 dias. Precisam ir para o seu computador ou para um repositório.

## Como o motor de vídeo funciona

O catálogo fica pronto uma vez só. Cada vídeo novo depende apenas de um roteiro curto.

*Diagram: Cada vídeo novo sai de cenas já prontas, sem gravar nada (fluxo do motor de vídeo · 6 etapas)*

Hoje eu escrevo o roteiro. O próximo passo é a página do protótipo escrever o roteiro com IA, escolhendo cenas do catálogo. As três primeiras etapas só rodam de novo quando entrarem vídeos de referência novos.

## Vídeos gerados: da v1 para a v2

Os 3 conceitos usam só cenas das referências. A v3 é a versão indicada para teste. Sobre a v2, ela acrescenta: gancho grande no centro, palavra-chave em turquesa, cor padronizada entre as cenas, câmera lenta nas quedas, soco de zoom no corte, efeitos sonoros e sombra no texto. Os ganchos da v3 são “Aguenta o mar.”, “De onde vem seu kimono?” e “Graduou?”

| Conceito | Tipo | v2: duração e cenas | Trilha da v2 |
| --- | --- | --- | --- |
| Aguenta o mar. Aguenta o tatame. | Raio X + mar e tatame | 11,1 s · 6 cenas + card | Para cada momento (112 BPM) |
| Um fio. Um corte. Um ponto. | Origem e fábrica + escolha a cor | 10,8 s · 8 cenas + card | Sequência de fotos (136 BPM) |
| Faixa nova pede kimono novo | Oferta sazonal | 10,3 s · 6 cenas + card | Para cada momento (112 BPM) |

| Problema na v1 | Solução na v2 |
| --- | --- |
| Quase metade da tela era uma faixa escura para cobrir o texto antigo | Zoom pela parte de cima tira o texto antigo do quadro; a imagem ocupa a tela toda |
| Texto entrava parado, só com fade | Palavras entram uma a uma, subindo; a frase em destaque fica toda em turquesa |
| Cortes fora do ritmo, trilha sem batida | Cortes de cerca de 1 s ajustados à batida da música |
| Cenas sem movimento | Zoom lento de aproximação e flash leve em cada corte |
| Logo da referência aparecendo cortado | Logo original apagado; logo real da Mormaii aplicado no canto |
| Card final era uma imagem fixa | Título, oferta e botão entram em sequência |

&#91;image: Frames do vídeo Aguenta o mar: v1 em cima, v2 embaixo\]

## Limitações e pendências

- **Oferta não confirmada.** Os vídeos usam a oferta das referências: 10x sem juros, 10% no Pix e frete grátis.
- **Trilha provisória.** A música vem dos próprios vídeos de referência. Não foi possível transcrever o áudio, então não dá para garantir que nenhuma trilha tenha narração, nem que a licença permita reaproveitar.
- **Nitidez nos zooms.** Para tirar o texto antigo do quadro, algumas cenas são ampliadas até 1,6x e ficam um pouco mais suaves que o original.
- **Cenas que ficam de fora.** As cenas do Rayron Gracie e do stop motion têm texto em quase metade da tela. Nelas o motor ainda precisa da faixa escura, ou não dá para usar.
- **Sem métricas.** Sem os resultados das campanhas, o bot não sabe qual tipo de anúncio vende mais.
- **Arquivos só no ambiente desta conversa.** O catálogo, os scripts e os vídeos precisam ser salvos fora daqui.

## Próximos passos

- [ ] Escolher o vídeo da v2 que vai para o primeiro teste e confirmar a oferta vigente
- [ ] Definir uma trilha licenciada ou um banco de músicas para o motor
- [ ] Salvar o catálogo, os scripts e os vídeos numa pasta do seu computador
- [ ] Ligar o motor ao protótipo: a página gera o roteiro escolhendo cenas do catálogo e o vídeo sai renderizado
- [ ] Pedir aos editores as versões dos vídeos sem texto, o que libera as 65 cenas excluídas e acaba com o zoom
- [ ] Rodar os 3 conceitos como teste A/B/C e trazer CTR, CPA e ROAS para o bot priorizar o que vende
