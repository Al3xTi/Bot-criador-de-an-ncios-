"""Prepara as cenas do catálogo para o site de testes (estúdio no navegador).
Cada cena vira um MP4 720x1280 já enquadrado (logo antigo fora do quadro), com cor padronizada,
nitidez e a faixa escura/gradiente aplicados. O navegador só faz zoom, texto, logo, card e áudio."""
import json, subprocess, sys, pathlib
import numpy as np, cv2
from PIL import Image
import render2 as R2
import render3 as R3

OUT = pathlib.Path("/home/claude/estudio"); (OUT / "clips").mkdir(parents=True, exist_ok=True)
cenas = json.load(open(R2.BASE / "cenas.json"))
meta = []
for i, c in enumerate(cenas):
    dest = OUT / "clips" / f"{c['id']}.mp4"
    nome = pathlib.Path(c["src"]).stem
    dur = round(min(c["dur"], 3.0), 2)
    frames = R2.ler_frames(c["src"], c["start"], dur)
    limpo = R2.LIMPO.get(nome, .6)
    fim = c["cat"] == "fim"
    if fim:
        modo, s0, topo = "fim", 1.0, False
    elif 1 / (limpo - 0.02) <= R2.ZOOM_MAX:
        modo, s0, topo = "leve", (1 / (limpo - 0.02) if limpo < 0.98 else 1.0), True
    else:
        modo, s0, topo = "cobre", 1.0, False
    box = None if fim else R3.acha_logo(frames[0])
    ganho = R3.ganho_exposicao(frames[len(frames) // 2])
    if not dest.exists() or "--refazer" in sys.argv:
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-nostdin", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{R2.W}x{R2.H}", "-r", "30", "-i", "-",
                                "-vf", "scale=720:1280:flags=lanczos", "-c:v", "libx264", "-preset", "veryfast", "-crf", "25", "-g", "10",
                                "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", str(dest)], stdin=subprocess.PIPE)
        for f in frames:
            if fim:
                fr = f
            else:
                fr = R3.enquadra(f, s0, topo, box)
                fr = R3.grade(fr, ganho)
                if max(s0, 1.0 if box is None else R2.W / (R2.W - box[2] - 4)) > 1.15:
                    fr = R3.nitidez(fr)
                fr = R2.aplica_grad(fr, modo)
            enc.stdin.write(fr.tobytes())
        enc.stdin.close(); enc.wait()
    meta.append({"id": c["id"], "cat": c["cat"], "desc": c["desc"], "dur": dur, "modo": modo})
    print(i + 1, len(cenas), c["id"], modo, flush=True)

json.dump(meta, open(OUT / "cenas.json", "w"), ensure_ascii=False)

# folha de miniaturas (sprite) 108x192 por cena, 13 colunas
TW, TH, COLS = 108, 192, 13
rows = (len(meta) + COLS - 1) // COLS
sheet = Image.new("RGB", (TW * COLS, TH * rows))
for k, m in enumerate(meta):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-nostdin", "-ss", f"{min(0.5, m['dur'] / 2):.2f}", "-i", str(OUT / "clips" / f"{m['id']}.mp4"),
                    "-frames:v", "1", "-vf", f"scale={TW}:{TH}", "/tmp/th.png"])
    sheet.paste(Image.open("/tmp/th.png").convert("RGB"), ((k % COLS) * TW, (k // COLS) * TH))
sheet.save(OUT / "miniaturas.jpg", quality=80)
print("FIM")
