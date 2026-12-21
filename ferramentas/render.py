"""Renderizador da máquina de criativos.

Uso:  python3 render.py roteiros/meu-video.json
Lê um roteiro (cenas do catálogo + textos novos) e gera um MP4 9:16 1080x1920 em saida/.
"""
import json, subprocess, sys, pathlib, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

BASE = pathlib.Path(__file__).resolve().parent
REFS = pathlib.Path("/mnt/user-data/uploads")
W, H, FPS = 1080, 1920, 30
NAVY = (7, 24, 36); TEAL = (47, 224, 204); TEAL_INK = (6, 48, 43); WHITE = (255, 255, 255)
F_HL = str(BASE / "fonts/BarlowCondensed-800-italic.ttf")
F_HL2 = str(BASE / "fonts/BarlowCondensed-700-italic.ttf")
F_UI = str(BASE / "fonts/Inter-700-normal.ttf")
CENAS = {c["id"]: c for c in json.load(open(BASE / "cenas.json"))}


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-1500:])


def gradiente(path):
    """Escurece o rodapé (esconde o texto antigo das referências) e um pouco o topo."""
    y = np.arange(H)[:, None] / H
    a = np.interp(y, [0, 0.10, 0.22, 0.38, 0.50, 0.56, 1.0], [0.55, 0.25, 0, 0, 0.86, 0.985, 1.0])
    img = np.zeros((H, W, 4), np.uint8); img[..., :3] = NAVY; img[..., 3] = (a * 255).astype(np.uint8)
    Image.fromarray(np.repeat(img, 1, axis=1)).save(path)


def quebra(draw, texto, fonte, largura):
    linhas, atual = [], ""
    for p in texto.split():
        t = (atual + " " + p).strip()
        if draw.textlength(t, font=fonte) <= largura or not atual:
            atual = t
        else:
            linhas.append(atual); atual = p
    return linhas + [atual] if atual else linhas


def camada_texto(path, texto, eyebrow="", destaque=None):
    """Headline condensada itálica (linha de destaque em turquesa) + sobretítulo com traço."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    for tam in (132, 116, 100, 88):
        f = ImageFont.truetype(F_HL, tam)
        linhas = [l for parte in texto.split("\n") for l in quebra(d, parte, f, 940)]
        if len(linhas) <= 3:
            break
    alt = int(tam * 0.96); base = 1400; topo = base - alt * len(linhas)
    if eyebrow:
        fe = ImageFont.truetype(F_UI, 30)
        d.rectangle([70, topo - 52, 122, topo - 48], fill=TEAL)
        d.text((136, topo - 68), eyebrow.upper(), font=fe, fill=TEAL)
    for i, l in enumerate(linhas):
        cor = TEAL if destaque is not None and i == destaque else WHITE
        d.text((66, topo + i * alt - int(tam * 0.18)), l, font=f, fill=cor)
    img.save(path)


def frame_de(cena, t_rel, path):
    c = CENAS[cena]
    run(["ffmpeg", "-v", "error", "-y", "-nostdin", "-ss", f"{c['start'] + t_rel:.2f}", "-i", str(REFS / c["src"]), "-frames:v", "1",
         "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}", str(path)])


def card_final(tmp, c):
    """Card final novo: fundo de uma cena do catálogo + nome do produto, oferta e botão."""
    bg = tmp / "card_bg.png"; frame_de(c.get("fundo", "S139"), c.get("fundo_t", 0.5), bg)
    im = Image.open(bg).convert("RGB")
    y = np.arange(H)[:, None] / H
    a = np.interp(y, [0, 0.34, 0.45, 0.52, 1], [0.15, 0.22, 0.96, 1.0, 1.0])[..., None]
    arr = (np.asarray(im) * (1 - a) + np.array(NAVY) * a).astype(np.uint8)
    Image.fromarray(arr).save(bg)
    txt = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(txt)
    f = ImageFont.truetype(F_HL, 150 if len(c.get("titulo", "")) < 12 else 118)
    linhas = [l for parte in c.get("titulo", "SURF PRO").split("\n") for l in quebra(d, parte, f, 940)]
    y0 = 930
    if c.get("eyebrow"):
        fe = ImageFont.truetype(F_UI, 30)
        d.rectangle([70, y0 - 36, 122, y0 - 32], fill=TEAL); d.text((136, y0 - 52), c["eyebrow"].upper(), font=fe, fill=TEAL)
    for i, l in enumerate(linhas):
        d.text((66, y0 + i * int(f.size * 0.96) - int(f.size * 0.18)), l, font=f, fill=TEAL if i == c.get("destaque") else WHITE)
    y = y0 + len(linhas) * int(f.size * 0.96) + 40
    oferta = c.get("oferta", [])[:3]
    if oferta:
        d.line([70, y, W - 70, y], fill=(255, 255, 255, 170), width=3)
        fo = ImageFont.truetype(F_HL, 66); col = (W - 140) / len(oferta)
        for i, o in enumerate(oferta):
            ls = quebra(d, o.upper(), fo, col - 24)
            for k, l in enumerate(ls[:2]):
                d.text((70 + i * col, y + 26 + k * 62), l, font=fo, fill=TEAL if i == 1 else WHITE)
        y += 26 + 62 * max(len(quebra(d, o.upper(), fo, col - 24)[:2]) for o in oferta) + 24
        d.line([70, y, W - 70, y], fill=(255, 255, 255, 170), width=3)
        y += 56
    fb = ImageFont.truetype(F_UI, 40); cta = c.get("cta", "Compre agora").upper()
    tw = d.textlength(cta, font=fb)
    d.rounded_rectangle([70, y, 70 + tw + 150, y + 104], radius=14, fill=TEAL)
    d.text((118, y + 28), cta, font=fb, fill=TEAL_INK)
    ax = 118 + tw + 26; ay = y + 52
    d.line([ax, ay, ax + 40, ay], fill=TEAL_INK, width=6); d.line([ax + 24, ay - 16, ax + 42, ay], fill=TEAL_INK, width=6); d.line([ax + 24, ay + 16, ax + 42, ay], fill=TEAL_INK, width=6)
    fl = ImageFont.truetype(F_HL, 64)
    if c.get("logo", True): d.text((W - 70 - d.textlength("mormaii", font=fl), 92), "mormaii", font=fl, fill=WHITE)
    txt.save(tmp / "card_txt.png")
    return bg, tmp / "card_txt.png"


def render(roteiro_path):
    R = json.load(open(roteiro_path))
    out_dir = BASE / "saida"; out_dir.mkdir(exist_ok=True)
    tmp = pathlib.Path(tempfile.mkdtemp())
    grad = tmp / "grad.png"; gradiente(grad)
    segs, total = [], 0.0
    enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-r", str(FPS), "-an"]
    fade = "format=rgba,fade=t=in:st=0.08:d=0.22:alpha=1"
    for i, s in enumerate(R["cenas"]):
        seg = tmp / f"seg{i:02d}.mp4"; dur = float(s["dur"])
        if s.get("card"):
            bg, tx = card_final(tmp, s)
            run(["ffmpeg", "-v", "error", "-y", "-nostdin", "-loop", "1", "-t", str(dur), "-i", str(bg), "-loop", "1", "-t", str(dur), "-i", str(tx),
                 "-filter_complex", f"[0:v]scale={W}:{H},zoompan=z='min(zoom+0.0007,1.06)':d={int(dur * FPS)}:s={W}x{H}:fps={FPS}[b];[1:v]{fade}[t];[b][t]overlay=0:0,format=yuv420p",
                 "-t", str(dur), *enc, str(seg)])
        else:
            c = CENAS[s["cena"]]; ini = float(s.get("inicio", 0))
            disp = c["dur"] - ini
            lento = max(1.0, min(1.6, dur / disp)) if disp > 0 else 1.0
            vf = f"setpts={lento:.3f}*PTS,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={FPS}"
            entradas = ["-ss", f"{c['start'] + ini:.2f}", "-t", f"{dur / lento + 0.05:.2f}", "-i", str(REFS / c["src"])]
            if c["cat"] == "fim" or s.get("sem_texto"):
                run(["ffmpeg", "-v", "error", "-y", "-nostdin", *entradas, "-vf", vf + ",tpad=stop_mode=clone:stop_duration=2", "-t", str(dur), *enc, str(seg)])
            else:
                tx = tmp / f"txt{i:02d}.png"
                camada_texto(tx, s.get("texto", ""), s.get("eyebrow", R.get("eyebrow", "")), s.get("destaque"))
                run(["ffmpeg", "-v", "error", "-y", "-nostdin", *entradas, "-loop", "1", "-i", str(grad), "-loop", "1", "-t", str(dur), "-i", str(tx),
                     "-filter_complex", f"[0:v]{vf},tpad=stop_mode=clone:stop_duration=2[v];[2:v]{fade}[t];[v][1:v]overlay=0:0[g];[g][t]overlay=0:0,format=yuv420p",
                     "-t", str(dur), *enc, str(seg)])
        segs.append(seg); total += dur
    lista = tmp / "lista.txt"; lista.write_text("".join(f"file '{p}'\n" for p in segs))
    mudo = tmp / "mudo.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-nostdin", "-f", "concat", "-safe", "0", "-i", str(lista), "-c", "copy", str(mudo)])
    m = R.get("musica", {"src": "Geral/Video/Sinta o Jiu-Jitsu.mp4", "inicio": 0})
    final = out_dir / f"{R['nome']}.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-nostdin", "-i", str(mudo), "-ss", str(m.get("inicio", 0)), "-i", str(REFS / m["src"]),
         "-filter_complex", f"[1:a]afade=t=in:d=0.3,afade=t=out:st={max(0, total - 1.2):.2f}:d=1.2,apad[a]",
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-t", f"{total:.2f}", "-movflags", "+faststart", str(final)])
    print(f"{final}  ({total:.1f} s, {len(segs)} cenas)")
    return final


if __name__ == "__main__":
    for p in sys.argv[1:]:
        render(p)
