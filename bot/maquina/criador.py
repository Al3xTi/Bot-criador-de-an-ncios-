"""Cria roteiros novos: com a IA (Claude) ou, sem chave de API, por regras. Nunca repete o histórico."""
import json, random, datetime
from collections import Counter
from .config import CFG, ROTEIROS, ler_json, salvar_json
from . import ia
from .motor import sem_ponto_final, slug

ANGULOS = ["Lifestyle mar e tatame", "Oferta/data", "Raio X do produto (detalhes técnicos)", "Escolha a cor",
           "Origem e fábrica", "Narrativa de atleta/treino", "Prova de resistência (quedas e treino pesado)", "Pergunta e resposta"]


def catalogo():
    return [c for c in ler_json("cenas.json", []) if c.get("usar", True)]


def historico():
    return ler_json("historico.json", [])


def _bloco_historico(H):
    if not H:
        return ""
    uso = Counter(c for h in H for c in h.get("cenas", []))
    top = ", ".join(f"{c}({n}x)" for c, n in uso.most_common(20))
    ult = H[0]
    linhas = "\n".join(f'- "{h["nome"]}" | ângulo: {h.get("angulo", "?")} | gancho: {h.get("gancho", "")} | textos: {" / ".join(h.get("textos", []))} | trilha: {h.get("trilha")}' for h in H[:15])
    return f"""HISTÓRICO DE VÍDEOS JÁ CRIADOS (o novo TEM que ser diferente de todos)
{linhas}
Cenas mais usadas (evite): {top}
Regras de variedade: gancho e tipo de gancho diferentes de todos acima; não repita nenhuma frase; no máximo 2 cenas iguais às do último vídeo ({", ".join(ult.get("cenas", []))}); trilha diferente de "{ult.get("trilha")}"; ângulo diferente dos 3 últimos.

"""


def prompt(foco=None, ideia=None):
    P = CFG["produto"]; cat = catalogo(); H = historico(); refs = ler_json("referencias.json", [])[:8]
    linhas = "\n".join(f'{c["id"]}|{c["cat"]}|{c["dur"]}s|{c["desc"]}' for c in cat if c["cat"] != "ugc")
    ref_txt = "\n".join(f'- {r["nome"]}: {r["estilo"]}' for r in refs if r.get("estilo"))
    trilhas = "; ".join(f'"{k}" ({v.get("descricao", "")})' for k, v in CFG["trilhas"].items())
    return f"""Você monta vídeos verticais de 9 a 11 segundos para anúncios da Mormaii Jiu-Jitsu, usando SÓ cenas de um catálogo. Escreva um roteiro novo.

PEDIDO
- Produto: {P["nome"]}
- Diferenciais (únicas especificações permitidas): {P["diferenciais"]}
- Oferta vigente: {P.get("oferta") or "nenhuma"}
- Ideia/objetivo: {ideia or P.get("ideia") or "venda direta"}

{_bloco_historico(H)}{f"FOCO DESTE VÍDEO: use principalmente estas cenas recém-importadas: {', '.join(foco)}." + chr(10) + chr(10) if foco else ""}Escolha um ÂNGULO entre: {"; ".join(ANGULOS)}.

{f"REFERÊNCIAS NOVAS ENVIADAS PELA EQUIPE (inspiração de gancho, ritmo e fórmula de texto; nunca copie a frase igual){chr(10)}{ref_txt}{chr(10)}{chr(10)}" if ref_txt else ""}REGRAS
- 6 a 8 cenas de imagem + 1 card final. Soma das durações entre 9 e 11 s.
- Cena 1 é o gancho: frase curta e forte (pergunta ou provocação), "gancho": true, 1,2 a 1,6 s.
- Demais cenas: 0,7 a 1,5 s; texto curto (máx. 5 palavras), CAIXA ALTA, sem ponto final. Marque 1 palavra-chave com *asteriscos*.
- Uma ideia por cena; a imagem tem que combinar com o texto. Não repita a mesma cena.
- Use "lento": true em 1 ou 2 cenas de queda/projeção/ação.
- Oferta: só a informada, em no máximo 3 itens curtos. Sem oferta → card sem oferta.
- Nunca invente números, prêmios, depoimentos ou especificações. Não use cenas da categoria "fim" no meio do vídeo.
- Final: um card {{"card":true}} com titulo (pode quebrar com \\n e marcar *palavra*), oferta, cta e fundo (id de cena com produto ou atleta, nunca "fim"). OU use um card pronto da categoria "fim" como última cena.
- Trilhas: {trilhas}.

CATÁLOGO (id|categoria|duração máx|descrição)
{linhas}

RESPOSTA: só JSON válido:
{{"nome":"nome curto","angulo":"um dos ângulos","trilha":"{'|'.join(CFG['trilhas'])}","eyebrow":"sobretítulo curto","cenas":[{{"cena":"S123","inicio":0,"dur":1.4,"texto":"TEXTO COM *DESTAQUE*","gancho":true}},{{"cena":"S045","inicio":0,"dur":1.0,"texto":"...","lento":true}},{{"card":true,"dur":3.3,"fundo":"S139","eyebrow":"...","titulo":"SURF PRO","oferta":["..."],"cta":"Compre agora"}}]}}"""


def valida(j):
    idx = {c["id"]: c for c in ler_json("cenas.json", [])}
    ok = {"nome": str(j.get("nome") or "Vídeo gerado"), "angulo": str(j.get("angulo", "")),
          "trilha": j.get("trilha") if j.get("trilha") in CFG["trilhas"] else next(iter(CFG["trilhas"])),
          "eyebrow": str(j.get("eyebrow", "")), "cenas": []}
    for s in j.get("cenas", []):
        if s.get("card"):
            f = s.get("fundo") if s.get("fundo") in idx and idx[s.get("fundo")]["cat"] != "fim" else "S139"
            ok["cenas"].append({"card": True, "dur": min(4.0, max(2.5, float(s.get("dur", 3.3)))), "fundo": f, "eyebrow": str(s.get("eyebrow", "")),
                                "titulo": str(s.get("titulo", "SURF PRO")), "oferta": [str(o) for o in s.get("oferta", [])][:3], "cta": str(s.get("cta", "Compre agora"))})
            continue
        m = idx.get(s.get("cena"))
        if not m:
            continue
        c = {"cena": m["id"], "inicio": max(0.0, min(float(s.get("inicio", 0) or 0), m["dur"] - 0.5)), "dur": min(3.0, max(0.5, float(s.get("dur", 1)))),
             "texto": "" if m["cat"] == "fim" else str(s.get("texto", "")), "lento": bool(s.get("lento"))}
        if not ok["cenas"] and s.get("gancho"):
            c["gancho"] = True
        if s.get("eyebrow"):
            c["eyebrow"] = str(s["eyebrow"])
        ok["cenas"].append(c)
    if len(ok["cenas"]) < 3:
        raise ValueError("roteiro curto demais")
    return ok


# ---------------------------------------------------------------- sem IA (regras)
MODELOS = {
    "Prova de resistência (quedas e treino pesado)": (["AGUENTA *ISSO?*", "QUANTAS QUEDAS ELE *AGUENTA?*"], [("treino", "QUEDA APÓS *QUEDA*", True), ("close", "TRANÇADO *420 g/m²*", False), ("treino", "TREINO *PESADO*", True), ("close", "BORDADO NOS *OMBROS*", False), ("modelo", "FEITO PRA *DURAR*", False)]),
    "Escolha a cor": (["QUAL É A *SUA?*", "AZUL, BRANCO OU *PRETO?*"], [("modelo", "*AZUL*", False), ("modelo", "*BRANCO*", False), ("modelo", "*PRETO*", False), ("close", "MESMA *PERFORMANCE*", False), ("treino", "SEU *ESTILO*", True)]),
    "Origem e fábrica": (["DE ONDE VEM SEU *KIMONO?*", "QUEM FAZ SEU *KIMONO?*"], [("fabrica", "UM *FIO*", False), ("fabrica", "UM *CORTE*", False), ("fabrica", "UM *PONTO*", False), ("close", "FEITO NO *BRASIL*", False), ("treino", "PRONTO PRO *TATAME*", True)]),
    "Lifestyle mar e tatame": (["DO MAR AO *TATAME*", "SURFA? *TREINA?*"], [("surf", "NO *MAR*", False), ("treino", "NO *TATAME*", True), ("atleta", "A MESMA *ESSÊNCIA*", False), ("close", "GOLA EM *EVA*", False), ("modelo", "VIVA EM *MOVIMENTO*", False)]),
    "Raio X do produto (detalhes técnicos)": (["O QUE TEM NESSE *KIMONO?*", "OLHA OS *DETALHES*"], [("close", "TRANÇADO *420 g/m²*", False), ("close", "GOLA EM *EVA*", False), ("produto3d", "CALÇA *RIPSTOP*", False), ("close", "BORDADO NOS *OMBROS*", False), ("treino", "TESTADO NO *TATAME*", True)]),
    "Oferta/data": (["*GRADUOU?*", "FAIXA *NOVA?*"], [("close", "FAIXA NOVA PEDE *KIMONO NOVO*", False), ("treino", "*10X* SEM JUROS", True), ("treino", "*10%* NO PIX", False), ("modelo", "FRETE *GRÁTIS*", False), ("modelo", "ESCOLHA A SUA *COR*", False)]),
}


CORES = {"AZUL": "azul", "BRANCO": "branco", "PRETO": "preto"}


def sem_ia(foco=None):
    cat = [c for c in catalogo() if c["cat"] not in ("fim", "ugc")]; H = historico(); uso = Counter(c for h in H for c in h.get("cenas", []))
    ganchos_usados = {h.get("gancho") for h in H}; ultimos = [h.get("angulo") for h in H[:3]]
    angulo = random.choice([a for a in MODELOS if a not in ultimos] or list(MODELOS))
    ganchos, passos = MODELOS[angulo]
    gancho = next((g for g in ganchos if sem_ponto_final(g).replace("*", "") not in ganchos_usados), ganchos[0])
    usadas = set()

    def pega(categoria, texto=""):
        livres = [c for c in cat if c["id"] not in usadas]
        cor = next((v for k, v in CORES.items() if k in texto.upper()), None)
        if cor:   # o texto cita uma cor: a cena tem que mostrar essa cor
            op = [c for c in livres if cor in c["desc"].lower() and c["cat"] in ("modelo", "treino", "atleta", "estudio")] or [c for c in livres if cor in c["desc"].lower()]
        else:
            op = [c for c in livres if c["cat"] == categoria]
        op = op or livres
        outras = lambda c: sum(o in c["desc"].lower() for o in CORES.values() if o != cor) if cor else 0
        tipo = lambda c: (0 if c["cat"] == "modelo" else 1) if cor else 0
        op.sort(key=lambda c: (outras(c), 0 if foco and c["id"] in foco else 1, tipo(c), uso[c["id"]], 0 if c["id"].startswith("U") else 1, random.random()))
        c = op[0]; usadas.add(c["id"]); return c

    cenas = [{"cena": pega("treino" if "resist" in angulo.lower() else passos[0][0])["id"], "inicio": 0, "dur": 1.5, "texto": gancho, "gancho": True}]
    for categoria, texto, lento in passos:
        if "*10" in texto and "10x" not in CFG["produto"].get("oferta", "").lower() and "10%" not in CFG["produto"].get("oferta", ""):
            continue
        cenas.append({"cena": pega(categoria, texto)["id"], "inicio": 0, "dur": 1.1, "texto": texto, "lento": lento})
    fundo = next((c["id"] for c in cat if c["cat"] in ("produto3d", "modelo") and c["id"] not in usadas), "S139")
    oferta = [o.strip() for o in CFG["produto"].get("oferta", "").replace("·", ",").split(",") if o.strip()][:3]
    cenas.append({"card": True, "dur": 3.3, "fundo": fundo, "eyebrow": "Mormaii Jiu-Jitsu", "titulo": CFG["produto"].get("titulo_card", "SURF PRO"), "oferta": oferta, "cta": "Compre agora"})
    trilhas = [t for t in CFG["trilhas"] if not H or t != H[0].get("trilha")] or list(CFG["trilhas"])
    return valida({"nome": f"{angulo.split(' (')[0]} {datetime.datetime.now():%d-%m %H%M}", "angulo": angulo, "trilha": random.choice(trilhas), "eyebrow": CFG["produto"].get("sobretitulo", "Kimono Surf Pro"), "cenas": cenas})


def criar(foco=None, ideia=None, usar_ia=True, log=print):
    if usar_ia and ia.disponivel():
        log("Pedindo o roteiro para a IA…")
        R = valida(ia.so_json(ia.pedir(prompt(foco, ideia))))
    else:
        if usar_ia:
            log("Sem ANTHROPIC_API_KEY no .env: criando o roteiro por regras (sem IA).")
        R = sem_ia(foco)
    imagens = [s for s in R["cenas"] if not s.get("card")]
    H = historico()
    H.insert(0, {"nome": R["nome"], "angulo": R.get("angulo", ""), "trilha": R["trilha"],
                 "gancho": sem_ponto_final(imagens[0]["texto"]).replace("*", "") if imagens else "",
                 "textos": [sem_ponto_final(s["texto"]).replace("*", "") for s in imagens if s.get("texto")],
                 "cenas": [s.get("fundo") if s.get("card") else s["cena"] for s in R["cenas"]],
                 "criado": datetime.datetime.now().isoformat(timespec="seconds")})
    salvar_json("historico.json", H[:200])
    pasta = ROTEIROS / "gerados"; pasta.mkdir(parents=True, exist_ok=True)
    arq = pasta / f"{datetime.datetime.now():%Y%m%d-%H%M%S}-{slug(R['nome'])}.json"
    arq.write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f'Roteiro "{R["nome"]}" ({R.get("angulo", "")}) salvo em {arq}')
    return R, arq
