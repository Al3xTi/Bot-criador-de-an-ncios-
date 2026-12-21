# Máquina de criativos: análise das referências Mormaii

Dec 18, 2026 · @Alejandro Galerza

## Resumo

Os 62 criativos de referência da Mormaii Jiu-Jitsu seguem 8 tipos de anúncio que se repetem, todos com a mesma identidade visual e a mesma fórmula de texto. Isso é bom para o bot: dá para transformar cada tipo num modelo e gerar variações novas trocando só foto, frase e oferta.

| Pasta | Estáticos (feed) | Vídeos 9:16 | Produto foco |
| --- | --- | --- | --- |
| Geral | 9 | 6 | Marca Mormaii Jiu-Jitsu (institucional) |
| Rayron | 10 | 6 | Kimono com oferta de Ano Novo (atleta Rayron Gracie) |
| Surf Pro | 14 | 17 | Kimono Surf Pro (azul, branco, preto) |

Os stories são as mesmas artes do feed adaptadas para 9:16, por isso foram analisados pela versão feed. Os vídeos têm entre 5 e 32 segundos; a maioria fica entre 10 e 16 segundos.

Principais conclusões:

- **Uma ideia se repete em tudo:** “do mar ao tatame”. A Mormaii nasceu no surf e leva essa essência para o jiu-jitsu.
- **O texto é sempre curto:** duas frases paralelas de 2 a 4 palavras cada (“Antes do pódio, muito treino.”, “O mundo vira. O foco fica.”).
- **A oferta vem sempre no mesmo trio:** 10x sem juros, 10% off no Pix e frete grátis.
- **Um roteiro, vários vídeos:** a narração do Rayron Gracie foi reaproveitada em 4 vídeos, trocando só as imagens de fundo. É o mecanismo mais fácil de automatizar.
- **Toda variação vira teste A/B:** a mesma arte aparece nas cores azul, branco e preto, e com duas chamadas diferentes (“Presente de campeão” e “Não espere janeiro”).

## Identidade visual e padrões de texto

Todo anúncio novo precisa seguir estas regras para parecer da mesma campanha.

**Visual**

| Elemento | Padrão |
| --- | --- |
| Cores | Azul-marinho quase preto no fundo, turquesa como destaque, branco nos títulos |
| Título | Fonte condensada, negrito, itálico, em caixa alta, 2 linhas |
| Sobretítulo | Pequeno, turquesa, com um traço antes: “— MORMAII / SURF PRO” |
| Logo | Mormaii no canto superior esquerdo (lifestyle) ou centralizado embaixo com “Sinta-se Mormaii” |
| Foto | Pessoa real de kimono com degradê escuro embaixo para o texto, ou kimono 3D sobre fundo liso |
| Botão | Retângulo turquesa com seta: “Compre agora →”, “Garanta o seu no site →” |
| Formatos | Feed 4:5 e stories/reels 9:16, sempre em par |

**Fórmulas de texto (headline)**

| Fórmula | Exemplos das referências |
| --- | --- |
| Duas frases paralelas | “Meu ritmo. Meu jiu-jitsu.” · “Três cores. Uma atitude.” |
| Contraste | “O mundo vira. O foco fica.” · “De longe, a marca. De perto, cada ponto.” |
| Origem → destino | “Do mar ao tatame.” · “Nascida no mar. Feita para ir além.” · “Do Brasil para o mundo.” |
| Antes de | “Antes do pódio, muito treino.” · “O treino começa antes do tatame.” · “Antes da pegada” |
| Pergunta de escolha | “Azul? Branco? Preto? Qual é a sua?” · “Bora treinar?” |
| Data / urgência | “Ano novo. Kimono novo.” · “Não espere janeiro.” · “Feche o ano de kimono novo.” |
| Identidade | “O jiu-jitsu vai com você.” · “Uma extensão do seu corpo.” · “Treinar é bom. Do seu jeito é melhor.” |

**Chamadas para ação, da mais suave à mais direta:** Viva em movimento → Conheça a Mormaii / a coleção → Escolha o seu → Garanta já o seu → Compre agora / Compre no site.

**Provas técnicas que se repetem:** trançado 420 g/m², 100% algodão, gola em EVA revestida de tecido trançado, calça ripstop de secagem rápida, bordado nos dois ombros, reforços nos pontos de tensão, costura inviolável, feito no Brasil.

## Os 8 tipos de criativo

Cada referência se encaixa em um destes 8 tipos. O bot vai escolher um tipo, preencher o modelo dele e gerar variações.

| # | Tipo | Objetivo | Como é | Exemplos (arquivos) |
| --- | --- | --- | --- | --- |
| 1 | Lifestyle “Mar e tatame” | Marca, topo de funil | Foto de pessoa (praia, surf, academia), frase de 2 linhas, CTA suave | Geral/Feed 01 a 12, Surf Pro feed-frase-1 a 4, feed-surfpro-1 a 4, Mar\_e\_Tatame\_Feed |
| 2 | Oferta sazonal | Venda | Atleta em estúdio ou close P&B, “Ano novo. Kimono novo.”, trio 10x + 10% Pix + frete, botão “Compre no site” | Rayron photo\_2026-12-17 (9 artes), ano\_novo\_kimono\_novo, STOPMOTIONRAYRON |
| 3 | Raio X do produto | Mostrar qualidade | Kimono 3D com linhas indicando cada detalhe técnico; nos vídeos, uma linha neon “escaneia” o kimono | Raio\_X\_Branco/Preto\_Feed, surf pro detalhes 1, 2 e 3, stopbranco e stoppreto (montagem peça a peça), Surf e jiujitsu 2 |
| 4 | Escolha a cor | Conversão, consideração | “Azul? Branco? Preto?”, troca de cor no mesmo modelo, card final com as 3 cores lado a lado | qualcor, trescores, Tres\_Cores\_Feed, Surf\_Pro\_05\_Black e 06\_White |
| 5 | Origem e fábrica | Confiança, “feito no Brasil” | Bastidor da fábrica (linha, corte, costura, bordado) terminando no tatame | surf pro fabrica 1 e 2, bordadopersonalidade |
| 6 | Narrativa de atleta | Autoridade + venda | Frases curtas na tela, uma por corte: “O jiu-jitsu me ensinou quem eu sou. Disciplina. Propósito… Eu sou o Rayron Gracie e agora sou Time Mormaii.” Termina na oferta | Rayron Mormaii\_03 a 07 (mesmo roteiro, imagens diferentes) |
| 7 | UGC / depoimento | Prova social, venda | Professor ou faixa preta falando para o celular, legenda palavra a palavra, cenas de treino, logo no final | Bonfante1 e 2, 0F19D2BF e 15FCB450, SURF PRO INFANTIL, surf e jiujitsu |
| 8 | Motion simples | Volume barato | Uma foto ou um loop curto com texto em caixa turquesa: “Para cada personalidade”, “Sinta o jiu-jitsu”, “Garanta já o seu” | Para cada MOMENTO, Para cada personalidade, Sinta o Jiu-Jitsu, seuqencia\_fotos |

Os tipos 2, 4 e 7 são os que mais pedem a compra de forma direta. O tipo 1 cria marca e o tipo 6 mistura as duas coisas.

## Estrutura padrão dos vídeos

Os 29 vídeos seguem a mesma sequência de 4 blocos, mudando só o conteúdo de cada um.

*Diagram: Todo vídeo termina num card de oferta de 2 a 4 segundos (estrutura dos vídeos · 4 blocos)*

Outras regras que valem para todos os vídeos:

- **Texto aparece antes do som.** Todo vídeo funciona sem áudio: nos de marca a frase está na tela, e nos UGC a fala vira legenda palavra a palavra.
- **Uma frase por corte.** A frase entra junto com a imagem e sai no próximo corte, sem parágrafo na tela.
- **O card final é fixo.** Nos de oferta: “Ano novo. Kimono novo. / 10% OFF no Pix / ou até 10x sem juros no cartão / Frete grátis / Garanta o seu no site”. Nos de produto: grade com as 3 cores + “Qual é a sua cor?” + “Compre agora”.
- **Roteiro modular.** O mesmo texto do Rayron roda sobre imagens de surf, fábrica, estúdio ou escolha de cor. O bot pode gerar um roteiro e montar 4 versões trocando só as imagens.
- **A narração ainda não foi analisada.** O áudio dos vídeos não pôde ser transcrito; a análise usa o texto na tela e as legendas.

## Receita do bot

Para cada anúncio novo, o bot preenche os campos abaixo usando os padrões das referências. Isso vira um briefing que um designer ou uma IA de imagem e vídeo consegue produzir.

| Campo | O que preencher | De onde vem |
| --- | --- | --- |
| Tipo | Um dos 8 tipos | Objetivo da campanha (marca, oferta, produto) |
| Referência | Arquivo(s) que inspiraram | Biblioteca de referências |
| Formato | Estático 4:5 + 9:16, ou vídeo 9:16 com duração | Tipo escolhido |
| Produto / cor | Ex.: Surf Pro azul | Catálogo |
| Gancho | Frase dos 2 primeiros segundos | Fórmulas de texto |
| Headline | 2 frases curtas | Fórmulas de texto |
| Roteiro | Lista de cortes: tempo, imagem, texto na tela | Estrutura padrão dos vídeos |
| Prova | 1 a 3 detalhes técnicos | Provas técnicas |
| Oferta | Ex.: 10x sem juros + 10% Pix + frete grátis | Oferta vigente (informada por você) |
| CTA | Texto do botão | Escada de CTAs |
| Legenda do post | Texto que vai abaixo do anúncio na Meta | Gerado pelo bot |
| Prompt visual | Descrição da foto ou cena para IA ou fotógrafo | Identidade visual |
| Variações A/B | O que muda entre as versões (cor, headline, gancho) | Regra: mudar 1 coisa por vez |

Assim fica um briefing no formato que o bot vai gerar:

```json
{
  "tipo": "Escolha a cor",
  "referencias": ["qualcor.mp4", "trescores.mp4"],
  "formato": "video 9:16, 10 s",
  "produto": "Kimono Surf Pro",
  "gancho": "Azul?",
  "roteiro": [
    {"t": "0-1s", "imagem": "atleta de kimono azul no tatame", "texto": "AZUL?"},
    {"t": "1-2s", "imagem": "mesmo atleta de branco", "texto": "BRANCO?"},
    {"t": "2-3s", "imagem": "mesmo atleta de preto", "texto": "PRETO?"},
    {"t": "3-6s", "imagem": "treino com pegada na gola", "texto": "QUAL É A SUA?"},
    {"t": "6-10s", "imagem": "card com as 3 cores", "texto": "SURF PRO / Qual é a sua cor?"}
  ],
  "oferta": "10x sem juros + frete grátis",
  "cta": "Compre agora",
  "variacoes_ab": ["gancho começando por PRETO?", "card final com oferta"]
}
```

## Exemplos de anúncios novos

Estes 5 anúncios foram montados com a receita acima, para o kimono Surf Pro, como amostra do que o bot vai entregar. A oferta usada é a das referências e precisa ser confirmada antes de rodar.

### 1. “Faixa nova pede kimono novo” (oferta sazonal, estático)

- **Referência:** artes P&B do Rayron (“Presente de campeão”, “Não espere janeiro”)
- **Imagem:** close P&B de mãos amarrando uma faixa nova sobre o kimono Surf Pro preto
- **Headline:** FAIXA NOVA / PEDE KIMONO NOVO. (segunda linha em turquesa)
- **Barra de oferta:** 10X sem juros · FRETE grátis · 10% no Pix
- **CTA:** Compre no site →
- **Teste A/B:** trocar a headline por “JANEIRO COMEÇA / NO TATAME.”

### 2. “Aguenta o mar. Aguenta o tatame.” (raio X + mar e tatame, vídeo 12 s)

| Tempo | Imagem | Texto na tela |
| --- | --- | --- |
| 0–2 s | Onda quebrando, surfista entrando no tubo | AGUENTA O MAR. |
| 2–4 s | Queda forte no tatame, kimono azul | AGUENTA O TATAME. |
| 4–6 s | Close do tecido com a linha neon passando | TRANÇADO 420 g/m² |
| 6–8 s | Close da gola | GOLA EM EVA |
| 8–12 s | Card com as 3 cores | SURF PRO · Compre agora |

### 3. Depoimento de atleta mulher (UGC, vídeo 15 s)

- **Por que:** nas referências, só homens dão depoimento. As mulheres aparecem apenas em foto.
- **Roteiro falado (legenda palavra a palavra):** “Oi, eu sou a \[nome\], faixa \[cor\]. Testei o Surf Pro da Mormaii: tecido 420 gramas, gola em EVA, calça ripstop. Modelagem certa, não fica grande nem pequeno. Tá com 10% no Pix e frete grátis no site. Aproveita.”
- **Cenas:** fala para o celular na academia, alternando com close do bordado e um rola de treino
- **Final:** logo Mormaii em fundo preto + “Compre agora”

### 4. “Branca. Azul. Roxa. Marrom. Preta.” (motion simples, vídeo 8 s)

- **Referência:** “Para cada personalidade” e “Para cada momento”
- **Imagem:** a mesma pessoa amarrando o Surf Pro, com a faixa trocando de cor a cada 1 segundo
- **Texto:** o nome de cada faixa na caixa turquesa e, no final, “O KIMONO ACOMPANHA.”
- **CTA:** Garanta já o seu

### 5. “O primeiro kimono a gente nunca esquece” (lifestyle infantil, estático)

- **Referência:** Mormaii\_08\_Jiu\_Jitsu\_Feed (criança no parque) e SURF PRO INFANTIL
- **Imagem:** professor ou pai ajustando a gola do kimono de uma criança faixa branca, luz de fim de tarde
- **Headline:** O PRIMEIRO KIMONO / A GENTE NUNCA ESQUECE.
- **CTA:** Conheça a coleção
- **Teste A/B:** versão com o trio de oferta na parte de baixo

## Lacunas e próximos passos

As referências cobrem bem marca, produto e oferta, mas deixam 5 espaços que o bot pode explorar:

- **Preço:** nenhum anúncio mostra o valor do kimono. Vale testar uma versão com o preço parcelado (“10x de R$ \_\_”).
- **Mulheres e crianças:** aparecem em foto, mas nunca falando. Os exemplos 3 e 5 cobrem isso.
- **Prova social em número:** faltam avaliações, estrelas ou “mais de X atletas”. É um teste barato de fazer.
- **Comparação:** não há “Surf Pro x kimono comum” nem um antes e depois de uso e lavagem.
- **Métricas:** sem os resultados das campanhas, não dá para saber qual dos 8 tipos vende mais. Hoje o bot trata todos com o mesmo peso.

Próximos passos:

1. Confirmar o produto, a oferta vigente e a meta de cada campanha.
2. Ligar os resultados (CTR, CPA, ROAS por criativo), para o bot priorizar o que performa melhor.
3. Transformar esta receita em código: entra a pasta de referências, sai uma planilha de briefings prontos, com roteiro, texto e prompt visual.
4. Decidir se o bot só escreve os briefings ou se também gera as imagens e vídeos com IA.
