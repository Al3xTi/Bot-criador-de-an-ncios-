# Máquina de vídeos Mormaii

Bot que cria vídeos verticais (1080x1920, 10 a 11 s) **só remontando cenas dos vídeos de referência**. Ele escolhe as cenas, escreve os textos, ajusta os cortes na batida da música e entrega o MP4 pronto. Cada vídeo novo sai diferente dos anteriores.

Também transforma **fotos e artes estáticas** (feed 4:5 ou stories 9:16) em vídeo: a câmera passeia pelos elementos da arte (rosto, título, produto, detalhes, oferta, botão) no ritmo da música e fecha mostrando a arte inteira. Veja a seção 9.

---

## 1. Instalação (uma vez só)

1. **Python 3.11 ou mais novo:** baixe em python.org. Na instalação, marque **"Add python.exe to PATH"**.
2. **ffmpeg:** abra o PowerShell e rode:
   ```
   winget install Gyan.FFmpeg
   ```
   Depois feche e abra o VS Code de novo.
3. **Abra esta pasta no VS Code** (Arquivo > Abrir pasta). Se ele sugerir a extensão Python, instale.
4. No terminal do VS Code (Ctrl+'), rode:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
   Se o VS Code perguntar qual interpretador Python usar, escolha o da pasta `.venv`.
5. **Chave da IA:** copie `.env.exemplo` para `.env` e cole sua chave da API do Claude (console.anthropic.com).
   Sem a chave o bot também funciona, mas cria os roteiros por regras, com menos variedade.
6. Confira o `config.yaml`. A pasta das referências já está como `C:/arquivos/projecto trafego`.

## 2. Uso no dia a dia

Botão rápido: **Ctrl+Shift+B** cria um vídeo novo.

Os outros atalhos ficam em **Terminal > Executar Tarefa**:

| Tarefa | O que faz |
| --- | --- |
| ✨ Criar vídeo novo | Cria 1 vídeo novo, diferente de todos os anteriores |
| ✨ Criar 3 vídeos novos | Cria um lote de 3 |
| Criar vídeo com uma ideia… | Pergunta a ideia (ex.: "volta às aulas, foco em crianças") e cria |
| Importar vídeos de referência… | Pergunta a pasta, corta os vídeos em cenas, classifica com IA e já cria 1 vídeo com elas |
| Renderizar o roteiro aberto | Renderiza o roteiro .json aberto no editor (para quando você editar um roteiro) |
| Ver todas as cenas (imagem) | Gera `saida/catalogo-cenas.jpg` com a miniatura e o código de cada cena |

Os vídeos prontos ficam em **`saida/`**. Os roteiros ficam em **`roteiros/gerados/`**.

Pelo terminal, os mesmos comandos:
```
python bot.py criar
python bot.py criar -n 3 --ideia "foco em mulheres"
python bot.py importar "C:/arquivos/projecto trafego/Novos"
python bot.py render roteiros/gerados/ARQUIVO.json
python bot.py cenas --cat treino
python bot.py folha
python bot.py historico
```

## 3. Como ele evita repetir

Todo vídeo criado vai para `dados/historico.json`, com gancho, frases, cenas, trilha e ângulo. Para cada vídeo novo:
- o ângulo é diferente dos 3 últimos (prova de resistência, escolha a cor, raio X, fábrica, oferta, mar e tatame…);
- o gancho e as frases são novos;
- no máximo 2 cenas se repetem em relação ao vídeo anterior;
- a trilha é diferente da anterior;
- as cenas menos usadas, e as recém-importadas, têm preferência.

## 4. Adicionar vídeos novos

Coloque os vídeos numa pasta (ex.: `C:/arquivos/projecto trafego/Novos`) e rode a tarefa **Importar vídeos de referência…**. O bot:
1. corta cada vídeo nas mudanças de cena;
2. pede para a IA classificar cada cena: tipo, descrição, onde começa o texto queimado na imagem e se a cena serve;
3. lê o estilo do vídeo (gancho, frases, ritmo) e guarda em `dados/referencias.json` para inspirar os próximos roteiros;
4. cria 1 vídeo novo usando as cenas que acabaram de entrar.

As cenas novas ganham códigos U001, U002 e assim por diante. Vídeos que já foram importados são pulados.

## 5. Modo automático (sem ninguém operando)

O bot pode rodar sozinho pelo Agendador de Tarefas do Windows. Para ligar, dê dois cliques em **`ligar-automatico.bat`**, ou use a tarefa **⚙ Ligar o automático** no VS Code. Ele roda **a cada hora** enquanto o computador estiver ligado e faz:

1. **Vídeos novos:** importa tudo o que aparecer na pasta `pasta_novos` (padrão: `C:/arquivos/projecto trafego/Novos`) e cria 1 vídeo com as cenas novas.
2. **Lote do dia:** uma vez por dia, a partir de `hora_do_lote`, cria `videos_por_dia` vídeos novos, sempre diferentes dos anteriores. Se o computador estava desligado na hora, o lote sai na primeira rodada depois disso.
3. **Entrega:** os vídeos ficam em `saida/AAAA-MM-DD/`, com um `relatorio-HHMM.txt` (ângulo, gancho e textos de cada um). Se você preencher `pasta_entrega` com uma pasta do Google Drive ou do OneDrive, eles também são copiados para lá e a equipe recebe sem abrir o computador.
4. **Log:** tudo vai para `saida/automatico.log`.

Ajuste tudo na seção `automatico:` do `config.yaml`. Para desligar, use **`desligar-automatico.bat`**. Para testar na hora, use a tarefa **⚙ Rodar o modo automático agora**.

Importante: no automático, use a chave da IA no `.env`. Sem ela, os roteiros saem por regras e os vídeos importados entram **desativados** até alguém revisar `dados/cenas.json`, porque sem a IA o bot não sabe onde está o texto antigo nas cenas.

## 6. Editar um roteiro na mão

Abra um arquivo em `roteiros/gerados/`, mude o que quiser e rode a tarefa **Renderizar o roteiro aberto**.

```json
{
 "nome": "Graduou",
 "trilha": "momento",
 "eyebrow": "Oferta de fim de ano",
 "cenas": [
  {"cena": "S121", "inicio": 0, "dur": 1.3, "texto": "*GRADUOU?*", "gancho": true},
  {"cena": "S122", "inicio": 0, "dur": 1.4, "texto": "FAIXA NOVA PEDE *KIMONO NOVO*"},
  {"cena": "S002", "inicio": 1.0, "dur": 1.2, "texto": "*10X* SEM JUROS", "lento": true},
  {"card": true, "dur": 3.4, "fundo": "S158", "titulo": "FAIXA NOVA\nPEDE *KIMONO NOVO*",
   "oferta": ["10x sem juros", "Frete grátis", "10% no Pix"], "cta": "Compre no site"}
 ]
}
```

- **`*palavra*`** sai em turquesa; pode pegar mais de uma palavra (`*KIMONO NOVO*`). O ponto final é tirado automaticamente.
- **`gancho`** só vale na 1ª cena: frase grande no centro da tela.
- **`lento`** deixa a cena em câmera lenta.
- **`inicio`** é quantos segundos pular dentro da cena; **`dur`** é a duração. Os cortes se ajustam sozinhos à batida.
- **`trilha`**: `momento`, `fotos` ou `sinta` (definidas no `config.yaml`).
- **Card final:** use `{"card": true, …}`, ou termine com um card pronto do catálogo (tipo `fim`, ex.: `S162`).
- Para achar o código das cenas, use a tarefa **Ver todas as cenas (imagem)** ou `python bot.py cenas`.

## 7. Arquivos

| Pasta ou arquivo | O que é |
| --- | --- |
| `config.yaml` | Produto, oferta, pasta das referências, trilhas, modelo da IA |
| `dados/cenas.json` | Catálogo de cenas. Dá para corrigir `cat`, `desc`, `limpo` (altura onde começa o texto antigo, de 0 a 1) e `usar` |
| `dados/historico.json` | Vídeos já criados. Apague o conteúdo (deixe `[]`) para zerar |
| `dados/referencias.json` | Estilo lido dos vídeos importados |
| `maquina/motor.py` | Monta o vídeo: enquadramento, cor, texto, card e áudio |
| `maquina/criador.py` | Escreve os roteiros (com IA ou por regras) |
| `maquina/catalogo.py` | Importa vídeos e gera a folha de cenas |
| `roteiros/exemplos/` | Os 3 vídeos da versão 3, para testar a instalação |
| `maquina/automatico.py` | Modo sem operador (pasta de novos, lote do dia, entrega, relatório) |
| `ligar-automatico.bat` / `desligar-automatico.bat` | Ligam e desligam o agendamento no Windows |

## 8. Problemas comuns

- **"não consegui ler …mp4":** confira `pasta_referencias` no `config.yaml` e se o ffmpeg está instalado (`ffmpeg -version` no terminal).
- **"Sem ANTHROPIC_API_KEY":** falta o arquivo `.env` com a chave. Nesse caso o bot cria por regras.
- **Teste rápido da instalação:** `python bot.py render roteiros/exemplos/v3-faixa.json`
- **A música** vem dos vídeos de referência. Para trocar por trilhas licenciadas, aponte `arquivo` em `trilhas` (no `config.yaml`) para os seus MP3 ou MP4.

## 9. Fotos → vídeo

É o mesmo jeito que você monta os anúncios hoje: partir das fotos/artes e transformar em vídeo.

**Uso:** Terminal > Executar Tarefa > **🖼 Criar vídeo com as fotos**, ou:
```
python bot.py fotos criar          # 1 vídeo
python bot.py fotos criar -n 3     # 3 vídeos
python bot.py fotos lista          # fotos do catálogo
```

**Como monta cada vídeo (8 a 11 s):**
1. Abre com a arte que tem o rosto maior (gancho) e mostra o título dela.
2. Passa por outras artes: produto, detalhes, títulos.
3. Fecha na arte que tem o botão: oferta e depois a arte inteira, para o CTA ficar na tela.

Para variar: nunca usa duas versões da mesma arte no mesmo vídeo (mesma "serie", ex.: azul e preto do mesmo desenho), não repete a combinação dos últimos 10 vídeos (`dados/historico_fotos.json`) e varia trilha, ordem e elementos.

**O zoom nunca corta o texto da arte:** cada foto tem as caixas dos elementos em `dados/fotos.json`. O motor calcula um enquadramento que mostra o elemento inteiro e evita deixar outro texto pela metade na borda.

**Adicionar fotos novas:**
```
python bot.py fotos importar "C:/Projetos/projecto trafego/Fotos novas"
```
Com a chave da IA no `.env`, o Claude olha cada foto e marca as caixas (rosto, título, produto, detalhe, oferta, cta) e a série. Sem a chave, a foto entra sem caixas e recebe só movimentos que não cortam nada (push-in na arte inteira).

As 10 artes do Rayron já estão no catálogo, com as caixas marcadas.

**Música:** usa as mesmas trilhas do `config.yaml`. Para usar trilhas sem royalties, coloque os mp3 numa pasta e troque o `arquivo` de cada trilha (pode ser caminho completo). Confira a licença: algumas músicas da biblioteca do CapCut só podem ser usadas dentro do próprio CapCut.

## 10. Referências sempre do Google Drive

O bot usa como referência a pasta do Drive configurada em `config.yaml` → `drive.link`. Hoje ela aponta para a pasta **FOTOS**.

- **Antes de criar** (`criar`, `fotos criar` e o modo automático), ele confere a pasta e baixa só o que for novo para `drive.pasta_local`.
- **Fotos novas** entram no catálogo de fotos. Com a chave da IA, o Claude marca rosto, título, produto, oferta e botão de cada uma.
- **Vídeos novos** são cortados em cenas e entram no catálogo de cenas.
- No **modo automático**, se chegarem 2 ou mais fotos novas, ele já cria um vídeo com elas e entrega na pasta do dia.
- Se a internet ou o Drive cair, ele segue com o que já tem.

Comandos:
```
python bot.py drive               # baixa as novidades agora
python bot.py drive --so-listar   # só mostra o que é novo
python bot.py fotos criar --sem-drive   # cria sem olhar o Drive
```

Não precisa de login: a pasta precisa estar compartilhada como **"Qualquer pessoa com o link"**. Para baixar só uma parte, use `drive.subpastas`, ex.: `["Mormaii"]`.

Limites do Google: cada subpasta lista até 50 arquivos por vez, e arquivos muito baixados num dia podem ficar bloqueados por algumas horas (o bot tenta de novo na próxima rodada). Os vídeos brutos são grandes (até ~1 GB), então a primeira sincronização demora.

## 11. Texto nas fotos limpas, legenda e ponte com o site

- **Fotos limpas** (sem título, oferta ou botão na arte): o bot escreve o texto animado por cima, com a abertura no centro e frases tiradas dos `diferenciais` do `config.yaml`, e fecha com o card da marca (título, oferta e botão) sobre a foto. Nas artes prontas ele não escreve nada, porque o texto já está nelas.
- **Legenda do post**: todo vídeo sai com um `.txt` do mesmo nome, com gancho, oferta, "link na bio" e hashtags. Com a chave da IA, o Claude escreve a legenda; sem ela, é usado um modelo pronto. No modo automático, o `.txt` vai junto para a pasta do dia.
- **Do site para o bot**: no site, o botão "Levar fotos para o bot" baixa `fotos-do-site.json`, com as fotos e as marcações da IA. Coloque esse arquivo na pasta `Novos`, que o modo automático importa sozinho, ou rode:
  ```
  python bot.py fotos importar-site fotos-do-site.json
  ```

## 12. Validade das artes, tamanho, formato 4:5

- **Validade**: cada arte pode ter `valido_ate` em `dados/fotos.json`. Depois dessa data, o bot para de usar a arte. A IA preenche esse campo sozinha quando a arte fala de uma data ou época. As do Rayron ficaram assim: "Presente de campeão" até 25/12, "Não espere janeiro" até 31/12 e "Ano novo, kimono novo" até 31/01. Depois de 31/01, só sobra uma arte, e o bot avisa que faltam fotos.
- **Tamanho**: `python bot.py fotos criar --duracao curto|medio|longo`, com cerca de 6, 10 e 15 segundos.
- **Formato**: `--formato 4x5` gera para o feed e `--formato os-dois` gera 9:16 e 4:5 juntos. O 4:5 é um recorte do vertical com o logo reposto no topo. Nas artes prontas o logo não é reposto, porque elas já têm o delas.
- **Close no rosto**: a abertura agora é um close de verdade, mesmo que corte um pouco do texto da arte.
- **Drive**: por padrão só a pasta `Mormaii` (`drive.subpastas`).
- **Whoosh**: toca só quando troca de arte, com pelo menos 1,6 s entre um e outro.
- **Legenda sem IA**: varia a abertura, os diferenciais, a chamada e as hashtags.

## 13. Close sem texto cortado, ajustes do site, aviso de validade

- **Close no rosto**: os pedaços de título e oferta que ficariam cortados na borda são desfocados e escurecidos, deixando o rosto limpo.
- **Ajustes feitos no site** (caixas e validade, inclusive das 10 artes do Rayron) vêm junto no `fotos-do-site.json` e são aplicados pelo `fotos importar-site`.
- **Aviso de validade**: `fotos criar` e o relatório do modo automático avisam quando há menos de 4 artes válidas ou quando alguma vence nos próximos 7 dias.
