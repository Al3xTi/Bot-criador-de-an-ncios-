"""Importa vídeos novos de referência: corta em cenas, classifica (IA) e adiciona ao catálogo."""
import pathlib, re, subprocess, datetime
from PIL import Image, ImageDraw, ImageFont
from .config import FFMPEG, FFPROBE, REFERENCIAS, SAIDA, ASSETS, ler_json, salvar_json, caminho
from . import ia

CATEGORIAS = ["surf", "treino", "atleta", "modelo", "close", "fabrica", "produto3d", "infantil", "estudio", "ugc", "fim"]
EXTS = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}


def duracao(f):
    return float(subprocess.check_output([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)]).decode().strip())


def cortes(f, limiar=0.28):
    r = subprocess.run([FFMPEG, "-nostdin", "-i", str(f), "-vf", f"select='gt(scene,{limiar})',showinfo", "-an", "-f", "null", "-"], capture_output=True, text=True)
    d = duracao(f)
    cs = [0.0] + [float(x) for x in re.findall(r"pts_time:([\d.]+)", r.stderr) if 0.35 < float(x) < d - 0.35] + [d]
    pts = [cs[0]]
    for c in cs[1:]:
        if c - pts[-1] >= 0.45 or c == d:
            pts.append(c)
    return [(round(a, 2), round(b, 2)) for a, b in zip(pts, pts[1:]) if b - a >= 0.35]


def quadro_jpeg(f, t, w=360, h=640):
    return subprocess.run([FFMPEG, "-v", "error", "-nostdin", "-ss", f"{t:.2f}", "-i", str(f), "-frames:v", "1",
                           "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}", "-q:v", "4", "-f", "image2", "-c:v", "mjpeg", "-"],
                          capture_output=True).stdout


def classifica(imgs, ofs):
    txt = ia.pedir(f"""Estas {len(imgs)} imagens são o quadro do meio de cenas de um vídeo de anúncio de kimono de jiu-jitsu (imagem 1 = cena {ofs + 1}, e assim por diante). Para CADA imagem, responda:
- cat: uma de {', '.join(CATEGORIAS)} (fim = card final com logo/preço/botão; estudio = modelo em fundo liso colorido; produto3d = kimono sem pessoa)
- desc: descrição em até 8 palavras, em português, do que aparece (cor do kimono, ação, lugar)
- texto: altura onde COMEÇA texto ou grafismo sobreposto (legenda, título, botão), como fração de 0 a 1 de cima para baixo; 1 se não houver
- usar: false se o texto/grafismo ocupar mais da metade da tela ou a imagem for inútil
Responda só JSON: [{{"cat":"...","desc":"...","texto":0.7,"usar":true}}, ...] com {len(imgs)} itens na ordem.""", imgs)
    return ia.so_json(txt)


def estilo(imgs, nome):
    return ia.pedir(f'Estas imagens são quadros, em ordem, de um vídeo de anúncio ("{nome}") que a equipe da Mormaii quer usar como referência. Em até 3 frases curtas em português, diga: o gancho (como abre), as frases de texto na tela (copie as principais exatamente, separadas por " / ") e a estrutura/ritmo. Responda só o texto.', imgs).strip()[:600]


def importar(alvo, usar_ia=True, log=print):
    """alvo: arquivo de vídeo ou pasta. Devolve os ids das cenas novas."""
    alvo = pathlib.Path(alvo)
    arquivos = [p for p in (sorted(alvo.rglob("*")) if alvo.is_dir() else [alvo]) if p.suffix.lower() in EXTS]
    cenas = ler_json("cenas.json", []); refs = ler_json("referencias.json", [])
    ja = {(c["src"]) for c in cenas}
    novos = []
    n = max([int(c["id"][1:]) for c in cenas if c["id"].startswith("U")] + [0])
    for f in arquivos:
        f = f.resolve()
        try:
            src = str(f.relative_to(REFERENCIAS.resolve())).replace("\\", "/")
        except ValueError:
            src = str(f)
        if src in ja:
            log(f"- {f.name}: já está no catálogo, pulando"); continue
        cs = cortes(f); log(f"- {f.name}: {len(cs)} cenas")
        imgs = [quadro_jpeg(f, (a + b) / 2) for a, b in cs]
        cls = []
        if usar_ia and ia.disponivel():
            for i in range(0, len(cs), 6):
                log(f"  classificando com IA {min(i + 6, len(cs))}/{len(cs)}…")
                cls += classifica(imgs[i:i + 6], i)
            est = estilo(imgs[::max(1, len(imgs) // 6)][:6], f.name)
            refs.insert(0, {"nome": f.name, "src": src, "estilo": est, "criado": datetime.datetime.now().isoformat(timespec="seconds")})
            log(f"  estilo: {est}")
        else:
            log("  sem IA: as cenas entram DESATIVADAS (usar: false). Revise tipo, descrição e 'limpo' em dados/cenas.json e mude 'usar' para true.")
        for k, (a, b) in enumerate(cs):
            x = cls[k] if k < len(cls) else {}
            n += 1
            c = {"id": f"U{n:03d}", "src": src, "start": a, "end": b, "dur": round(min(b - a, 6), 2),
                 "cat": x.get("cat") if x.get("cat") in CATEGORIAS else "close", "desc": str(x.get("desc", f"cena de {f.stem}"))[:80],
                 "limpo": round(min(1.0, max(0.3, float(x.get("texto", 1) or 1))), 2), "usar": bool(cls) and x.get("usar", True) is not False,
                 "origem": "importado", "criado": datetime.datetime.now().isoformat(timespec="seconds")}
            cenas.append(c); novos.append(c["id"])
    salvar_json("cenas.json", cenas); salvar_json("referencias.json", refs[:50])
    log(f"✔ {len(novos)} cenas novas no catálogo (total {len(cenas)})")
    return novos


def folha(saida=None, so_ids=None, log=print):
    """Gera uma folha de contato (JPG) com uma miniatura por cena, para escolher cenas no olho."""
    cenas = [c for c in ler_json("cenas.json", []) if c.get("usar", True) and (not so_ids or c["id"] in so_ids)]
    tw, th, cols = 160, 284, 10
    rows = (len(cenas) + cols - 1) // cols
    img = Image.new("RGB", (tw * cols, (th + 36) * rows), "white"); d = ImageDraw.Draw(img)
    fnt = ImageFont.truetype(str(ASSETS / "fonts/Inter-700-normal.ttf"), 13)
    for k, c in enumerate(cenas):
        x, y = (k % cols) * tw, (k // cols) * (th + 36)
        jpg = quadro_jpeg(caminho(c["src"]), c["start"] + min(0.5, c["dur"] / 2), tw, th)
        if jpg:
            import io
            img.paste(Image.open(io.BytesIO(jpg)), (x, y + 36))
        d.text((x + 4, y + 2), f"{c['id']} · {c['cat']}", fill=(200, 0, 0), font=fnt)
        d.text((x + 4, y + 18), c["desc"][:24], fill=(30, 30, 30), font=fnt)
    SAIDA.mkdir(exist_ok=True)
    out = pathlib.Path(saida) if saida else SAIDA / "catalogo-cenas.jpg"
    img.save(out, quality=82); log(f"✔ {out}")
    return out
