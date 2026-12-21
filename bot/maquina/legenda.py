"""Legenda do post (Instagram/TikTok/Facebook) gerada junto com cada vídeo: salva um .txt ao lado do MP4."""
import pathlib, random, re
from .config import CFG
from . import ia


def _textos(R):
    out = []
    for c in R.get("cenas", []):
        for t in (c.get("texto"), c.get("titulo")):
            if t:
                out.append(re.sub(r"\s+", " ", re.sub(r"[*\n]", " ", t)).strip())
    return [t for t in out if t]


def por_regras(R):
    P = CFG.get("produto", {}); textos = _textos(R)
    abre = (textos[0].capitalize() + ".") if textos else random.choice(["Kimono novo pra temporada nova.", "Feito pro tatame.", "Não espere janeiro."])
    oferta = [o.strip() for o in str(P.get("oferta", "")).split(",") if o.strip()]
    linhas = [abre, "", f"{P.get('nome', 'Kimono Mormaii')}."]
    if oferta:
        linhas.append(" · ".join(oferta))
    linhas += ["", "Garanta o seu no site oficial Mormaii (link na bio).", "", "#jiujitsu #bjj #kimono #mormaii #mormaiijiujitsu"]
    return "\n".join(linhas)


def gerar(R, usar_ia=True):
    if usar_ia and ia.disponivel():
        P = CFG.get("produto", {})
        try:
            t = ia.pedir(f"""Escreva a legenda de um post de anúncio (Instagram/Reels) para este vídeo da Mormaii Jiu-Jitsu.
Textos que aparecem no vídeo: {' / '.join(_textos(R)) or '(o vídeo usa artes prontas)'}
Produto: {P.get('nome')}. Diferenciais permitidos: {P.get('diferenciais')}. Oferta: {P.get('oferta') or 'nenhuma'}.
Regras: português do Brasil; 1ª linha forte (gancho) com no máximo 8 palavras; depois 2 a 3 linhas curtas; a oferta só se existir;
chamada final "link na bio"; 4 a 6 hashtags no fim. Sem emojis em excesso (no máximo 2). Nunca invente números ou especificações.
Responda só com a legenda.""", max_tokens=600).strip()
            if t:
                return t
        except Exception:
            pass
    return por_regras(R)


def salvar(R, video, usar_ia=True):
    txt = pathlib.Path(video).with_suffix(".txt")
    txt.write_text(gerar(R, usar_ia) + "\n", encoding="utf-8")
    return txt
