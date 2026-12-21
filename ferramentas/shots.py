"""Corta cada vídeo de referência em cenas (cortes de câmera) e gera folhas de contato para catalogar."""
import subprocess, pathlib, re, json, wave, webrtcvad
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path("/mnt/user-data/uploads")
OUT = pathlib.Path("/home/claude/maquina")
(OUT / "shots").mkdir(exist_ok=True)

def dur(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)]))

def cuts(f):
    r = subprocess.run(["ffmpeg", "-nostdin", "-i", str(f), "-vf", "select='gt(scene,0.28)',showinfo", "-an", "-f", "null", "-"],
                       capture_output=True, text=True)
    return [float(m) for m in re.findall(r"pts_time:([\d.]+)", r.stderr)]

def speech_ratio(f, a, b):
    wav = OUT / "tmp.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-nostdin", "-ss", str(a), "-t", str(b - a), "-i", str(f), "-vn", "-ac", "1", "-ar", "16000", str(wav)])
    try:
        w = wave.open(str(wav)); pcm = w.readframes(w.getnframes())
    except Exception:
        return 0.0
    v = webrtcvad.Vad(3); n = 480 * 2; fr = [pcm[i:i + n] for i in range(0, len(pcm) - n, n)]
    return round(sum(v.is_speech(x, 16000) for x in fr) / max(1, len(fr)), 2)

shots = []
for f in sorted(ROOT.rglob("*.mp4")):
    d = dur(f); cs = [0.0] + [c for c in cuts(f) if 0.35 < c < d - 0.35] + [d]
    # junta cortes muito próximos
    bounds = [cs[0]]
    for c in cs[1:]:
        if c - bounds[-1] >= 0.45 or c == d:
            bounds.append(c)
    for a, b in zip(bounds, bounds[1:]):
        if b - a < 0.3:
            continue
        sid = f"S{len(shots):03d}"
        mid = (a + b) / 2
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-nostdin", "-ss", f"{mid:.2f}", "-i", str(f), "-frames:v", "1",
                        "-vf", "scale=180:320:force_original_aspect_ratio=increase,crop=180:320", "-q:v", "5", str(OUT / "shots" / f"{sid}.jpg")])
        shots.append({"id": sid, "src": str(f.relative_to(ROOT)), "start": round(a, 2), "end": round(b, 2), "dur": round(b - a, 2)})
    print(f.name, len(bounds) - 1)

for s in shots:
    s["fala"] = speech_ratio(ROOT / s["src"], s["start"], s["end"])
json.dump(shots, open(OUT / "shots_raw.json", "w"), ensure_ascii=False, indent=1)

# folhas de contato de 40 cenas
font = ImageFont.truetype(str(OUT / "fonts/Inter-700-normal.ttf"), 15)
for p in range(0, len(shots), 40):
    page = shots[p:p + 40]; W, H = 180, 320
    g = Image.new("RGB", (W * 10, (H + 40) * 4), "white"); d = ImageDraw.Draw(g)
    for k, s in enumerate(page):
        x, y = (k % 10) * W, (k // 10) * (H + 40)
        g.paste(Image.open(OUT / "shots" / f"{s['id']}.jpg"), (x, y + 40))
        d.text((x + 3, y + 2), f"{s['id']} {s['dur']}s f{s['fala']}", fill="red", font=font)
        d.text((x + 3, y + 20), pathlib.Path(s["src"]).stem[:22], fill="black", font=font)
    g.save(OUT / f"sheet_{p // 40}.jpg", quality=85)
print(len(shots), "cenas")
