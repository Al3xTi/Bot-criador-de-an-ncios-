"""Renderizador v2 da máquina de criativos.

Uso:  python3 render2.py roteiros/v2-xxx.json [...]
- Cortes na batida da música
- Zoom que tira o texto antigo da referência do quadro (quando dá) em vez de cobrir com faixa escura
- Movimento de câmera (push-in) e flash leve em cada corte
- Texto cinético: palavra por palavra, subindo com fade
- Card final animado (título, oferta e botão entram em sequência)
"""
import json, subprocess, sys, pathlib, math
import numpy as np, cv2, librosa
from PIL import Image, ImageDraw, ImageFont

BASE = pathlib.Path(__file__).resolve().parent
REFS = pathlib.Path("/mnt/user-data/uploads")
W, H, FPS = 1080, 1920, 30
NAVY = np.array([36, 24, 7], np.float32)              # BGR
TEAL = (47, 224, 204); TEAL_INK = (6, 48, 43); WHITE = (255, 255, 255)
F_HL = str(BASE / "fonts/BarlowCondensed-800-italic.ttf")
F_UI = str(BASE / "fonts/Inter-700-normal.ttf")
CENAS = {c["id"]: c for c in json.load(open(BASE / "cenas.json"))}

# Onde começa o texto "queimado" em cada vídeo de referência (fração da altura).
LIMPO = {
 "Mormaii_Antes_do_Podio": .66, "mormaii geral": .66, "Para cada MOMENTO": .80, "Para cada personalidade": .83,
 "Sinta o Jiu-Jitsu": .70, "seuqencia_fotos": 1.0, "Mormaii_03_Tatame_10x": .60,
 "Mormaii_04_Rayron_Ofertas_no_Site": .57, "Mormaii_05_Rayron_Mar_e_Tatame": .57,
 "Mormaii_06_Rayron_Da_Costura_ao_Tatame (2)": .57, "Mormaii_07_Rayron_Tres_Cores": .57,
 "0F19D2BF-A463-476E-85A2-736D0ACBF68B": .76, "15FCB450-E73C-4293-86C5-A76A319FCFB2": .76,
 "Bonfante1": .73, "bonfante2": .73, "SURF PRO INFANTIL": .81, "Surf e jiujitsu 2": .67, "surf e jiujitsu": .79,
 "Surf pro detalhes2": .67, "bordadopersonalidade": .67, "qualcor": .67, "stopbranco": .68, "stoppreto": .68,
 "surf pro detalhes 1": .60, "surf pro detalhes 3": .78, "surf pro fabrica 2": .67, "surf pro fabrica": .67, "trescores": .60,
}
ZOOM_MAX = 1.6   # acima disso a imagem perde nitidez: usa faixa escura no lugar


def ease(x):
    x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3


def quebra(draw, texto, fonte, largura):
    linhas, atual = [], ""
    for p in texto.split():
        t = (atual + " " + p).strip()
        if draw.textlength(t, font=fonte) <= largura or not atual:
            atual = t
        else:
            linhas.append(atual); atual = p
    return linhas + [atual] if atual else linhas


class Sprite:
    """Pedaço de texto/forma RGBA com posição final e atraso de entrada."""
    def __init__(self, img, x, y, delay, dy=46, dur=0.22, pop=False):
        a = np.asarray(img).astype(np.float32)
        self.rgb = a[..., :3][..., ::-1].copy(); self.a = a[..., 3:] / 255.0
        self.x, self.y, self.delay, self.dy, self.dur, self.pop = int(x), int(y), delay, dy, dur, pop

    def draw(self, frame, t):
        k = (t - self.delay) / self.dur
        if k <= 0:
            return
        e = ease(k); alpha = self.a * min(1.0, k * 1.6)
        rgb = self.rgb
        if self.pop and e < 1:
            s = 0.82 + 0.18 * e
            h0, w0 = rgb.shape[:2]; nw, nh = max(1, int(w0 * s)), max(1, int(h0 * s))
            rgb = cv2.resize(rgb, (nw, nh)); alpha = cv2.resize(alpha, (nw, nh))[..., None]
            x, y = self.x + (w0 - nw) // 2, self.y + (h0 - nh) // 2
        else:
            x, y = self.x, self.y + int(self.dy * (1 - e))
        h0, w0 = rgb.shape[:2]
        x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w0), min(H, y + h0)
        if x1 <= x0 or y1 <= y0:
            return
        sr = rgb[y0 - y:y1 - y, x0 - x:x1 - x]; sa = alpha[y0 - y:y1 - y, x0 - x:x1 - x]
        roi = frame[y0:y1, x0:x1].astype(np.float32)
        frame[y0:y1, x0:x1] = (roi * (1 - sa) + sr * sa).astype(np.uint8)


def sprite_txt(texto, fonte, cor):
    f = ImageFont.truetype(fonte[0], fonte[1])
    l, t, r, b = f.getbbox(texto)
    im = Image.new("RGBA", (r - l + 12, b - t + 12), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((6 - l, 6 - t), texto, font=f, fill=cor)
    return im, l, t


def bloco_texto(texto, eyebrow, destaque, base_y, t0=0.0):
    """Headline palavra a palavra + sobretítulo. Retorna sprites."""
    d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    for tam in (138, 120, 104, 90):
        f = ImageFont.truetype(F_HL, tam)
        linhas = [(l, pi) for pi, parte in enumerate(texto.split("\n")) for l in quebra(d, parte, f, 930)]
        if len(linhas) <= 3:
            break
    alt = int(tam * 0.95); topo = base_y - alt * len(linhas)
    sps = []; k = 0
    if eyebrow:
        im, _, _ = sprite_txt(eyebrow.upper(), (F_UI, 31), TEAL)
        bar = Image.new("RGBA", (52, 5), TEAL + (255,))
        sps += [Sprite(bar, 70, topo - 40, t0, dy=0, dur=0.2), Sprite(im, 136, topo - 56, t0 + 0.03, dy=14)]
    for i, (linha, pi) in enumerate(linhas):
        x = 66; cor = TEAL if destaque is not None and pi == destaque else WHITE
        for p in linha.split():
            im, l, t = sprite_txt(p, (F_HL, tam), cor)
            sps.append(Sprite(im, x + l - 6, topo + i * alt + t - 6 - int(tam * 0.16), t0 + 0.06 + 0.075 * k))
            x += d.textlength(p + " ", font=f); k += 1
    return sps


def gradiente(modo):
    y = np.arange(H, dtype=np.float32)[:, None] / H
    if modo == "cobre":    # faixa escura que esconde o texto antigo
        a = np.interp(y, [0, .055, .13, .2, .40, .52, .575, 1], [.88, .72, .25, 0, 0, .88, 1, 1])
    else:                  # só para leitura do texto novo
        a = np.interp(y, [0, .055, .13, .2, .46, .62, .8, 1], [.88, .72, .25, 0, 0, .62, .82, .88])
    return np.repeat(a, W, axis=1)[..., None].astype(np.float32)


GRAD = {}
_logo = Image.open(BASE / "logo_mormaii.png"); _logo = _logo.resize((150, int(150 * _logo.height / _logo.width)), Image.LANCZOS)


def logo():
    return Sprite(_logo, 62, 64, -1.0, dy=0, dur=0.01)


def aplica_grad(frame, modo):
    if modo not in GRAD:
        GRAD[modo] = gradiente(modo)
    a = GRAD[modo]
    return (frame.astype(np.float32) * (1 - a) + NAVY * a).astype(np.uint8)


def ler_frames(src, ini, dur, lento=1.0):
    n = int(round(dur * FPS))
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{ini:.3f}", "-t", f"{dur / lento + 0.2:.3f}", "-i", str(REFS / src),
           "-vf", f"setpts={lento:.3f}*PTS,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}",
           "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    if len(fr) == 0:
        raise RuntimeError(f"sem frames: {src}")
    if len(fr) < n:
        fr = np.concatenate([fr, np.repeat(fr[-1:], n - len(fr), 0)])
    return fr[:n]


_MASK = np.zeros((H, W), np.uint8); _MASK[int(.012 * H):int(.168 * H), :int(.25 * W)] = 255


def sem_logo(frame):
    """Apaga o logo da referência no canto superior esquerdo (o nosso entra por cima)."""
    return cv2.inpaint(frame, _MASK, 6, cv2.INPAINT_TELEA)


def zoom(frame, s, ancora_topo):
    cx = W / 2; cy = 0 if ancora_topo else H / 2
    M = np.float32([[s, 0, cx - s * cx], [0, s, cy - s * cy]])
    return cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def batidas(musica):
    wav = "/tmp/musica.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-nostdin", "-ss", str(musica.get("inicio", 0)), "-i", str(REFS / musica["src"]),
                    "-vn", "-ac", "1", "-ar", "22050", wav])
    y, sr = librosa.load(wav, sr=None)
    _, b = librosa.beat.beat_track(y=y, sr=sr)
    bt = librosa.frames_to_time(b, sr=sr)
    meio = (bt[:-1] + bt[1:]) / 2  # permite cortes em meia batida
    return np.sort(np.concatenate([bt, meio])), len(y) / sr


def ajusta_na_batida(duracoes, grade, limite):
    cortes, acc = [], 0.0
    for d in duracoes[:-1]:
        acc += d
        c = grade[np.argmin(np.abs(grade - acc))] if len(grade) else acc
        if cortes and c - cortes[-1] < 0.5:
            c = acc
        cortes.append(float(c))
    total = min(limite, acc + duracoes[-1])
    pontos = [0.0] + cortes + [total]
    return [round(b - a, 3) for a, b in zip(pontos, pontos[1:])]


def card_sprites(c):
    """Card final novo: título, oferta em 3 colunas e botão, entrando em sequência."""
    sps = []; d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    tam = 150 if max(len(l) for l in c.get("titulo", "SURF PRO").split("\n")) < 12 else 116
    f = ImageFont.truetype(F_HL, tam)
    linhas = [l for parte in c.get("titulo", "SURF PRO").split("\n") for l in quebra(d, parte, f, 940)]
    y0 = 960; alt = int(tam * 0.95)
    if c.get("eyebrow"):
        im, _, _ = sprite_txt(c["eyebrow"].upper(), (F_UI, 31), TEAL)
        sps += [Sprite(Image.new("RGBA", (52, 5), TEAL + (255,)), 70, y0 - 40, 0.0, dy=0), Sprite(im, 136, y0 - 56, 0.03, dy=14)]
    k = 0
    for i, linha in enumerate(linhas):
        x = 66; cor = TEAL if i == c.get("destaque") else WHITE
        for p in linha.split():
            im, l, t = sprite_txt(p, (F_HL, tam), cor)
            sps.append(Sprite(im, x + l - 6, y0 + i * alt + t - 6 - int(tam * 0.16), 0.08 + 0.08 * k)); x += d.textlength(p + " ", font=f); k += 1
    y = y0 + len(linhas) * alt + 36; t_of = 0.1 + 0.08 * k
    oferta = c.get("oferta", [])[:3]
    if oferta:
        linha_img = Image.new("RGBA", (W - 140, 3), (255, 255, 255, 180))
        fo = ImageFont.truetype(F_HL, 68); col = (W - 140) / len(oferta)
        nl = max(len(quebra(d, o.upper(), fo, col - 24)[:2]) for o in oferta)
        sps.append(Sprite(linha_img, 70, y, t_of, dy=0, dur=0.3))
        for i, o in enumerate(oferta):
            for j, l in enumerate(quebra(d, o.upper(), fo, col - 24)[:2]):
                im, ll, tt = sprite_txt(l, (F_HL, 68), TEAL if i == 1 else WHITE)
                sps.append(Sprite(im, 70 + i * col + ll - 6, y + 24 + j * 64 + tt - 6 - 11, t_of + 0.08 + 0.09 * i, dy=30))
        y += 24 + 64 * nl + 22
        sps.append(Sprite(linha_img, 70, y, t_of + 0.05, dy=0, dur=0.3)); y += 52
    fb = ImageFont.truetype(F_UI, 42); cta = c.get("cta", "Compre agora").upper()
    tw = int(d.textlength(cta, font=fb)); bw, bh = tw + 160, 108
    bt = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); bd = ImageDraw.Draw(bt)
    bd.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=16, fill=TEAL)
    bd.text((48, 28), cta, font=fb, fill=TEAL_INK)
    ax, ay = 48 + tw + 26, bh // 2
    for seg in ([ax, ay, ax + 42, ay], [ax + 26, ay - 17, ax + 44, ay], [ax + 26, ay + 17, ax + 44, ay]):
        bd.line(seg, fill=TEAL_INK, width=6)
    sps.append(Sprite(bt, 70, y, t_of + 0.4, pop=True, dur=0.28))
    sps.append(logo())
    return sps


def render(path):
    R = json.load(open(path))
    m = R.get("musica", {"src": "Geral/Video/Para cada MOMENTO.mp4", "inicio": 0})
    grade, mdur = batidas(m)
    duracoes = ajusta_na_batida([float(s["dur"]) for s in R["cenas"]], grade, mdur - 0.05)
    out = BASE / "saida" / f"{R['nome']}.mp4"; out.parent.mkdir(exist_ok=True)
    mudo = pathlib.Path("/tmp/mudo.mp4")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-nostdin", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(mudo)], stdin=subprocess.PIPE)
    for idx, (s, dur) in enumerate(zip(R["cenas"], duracoes)):
        n = int(round(dur * FPS))
        if s.get("card"):
            c = CENAS[s.get("fundo", "S139")]
            frames = ler_frames(c["src"], c["start"] + s.get("fundo_t", 0.4), 0.04)
            fundo = sem_logo(frames[0])
            y = np.arange(H, dtype=np.float32)[:, None] / H
            a = np.repeat(np.interp(y, [0, .055, .13, .2, .30, .44, .50, 1], [.88, .72, .3, .1, .2, .95, 1, 1]), W, 1)[..., None]
            fundo = (fundo.astype(np.float32) * (1 - a) + NAVY * a).astype(np.uint8)
            sps = card_sprites(s)
            for f in range(n):
                t = f / FPS; fr = zoom(fundo, 1.0 + 0.05 * t / max(dur, 1), True)
                for sp in sps:
                    sp.draw(fr, t)
                enc.stdin.write(fr.tobytes())
            continue
        c = CENAS[s["cena"]]; nome = pathlib.Path(c["src"]).stem
        ini = float(s.get("inicio", 0)); disp = max(0.2, c["dur"] - ini)
        lento = max(1.0, min(1.6, dur / disp))
        frames = ler_frames(c["src"], c["start"] + ini, dur, lento)
        limpo = LIMPO.get(nome, .6)
        fim_pronto = c["cat"] == "fim" or s.get("sem_texto")
        if fim_pronto:
            modo, s0, topo = None, 1.0, False
        elif 1 / (limpo - 0.02) <= ZOOM_MAX:
            modo, s0, topo = "leve", 1 / (limpo - 0.02) if limpo < 0.98 else 1.0, True
        else:
            modo, s0, topo = "cobre", 1.0, False
        sps = [] if fim_pronto else [logo()] + bloco_texto(s.get("texto", ""), s.get("eyebrow", R.get("eyebrow", "")), s.get("destaque"),
                                               1420 if modo == "leve" else 1390, 0.04)
        for f in range(n):
            t = f / FPS
            fr = zoom(sem_logo(frames[f]), s0 * (1.0 + 0.07 * t / max(dur, 0.5)), topo) if not fim_pronto else frames[f].copy()
            if modo:
                fr = aplica_grad(fr, modo)
            if idx > 0 and f < 4 and not fim_pronto:          # flash curto no corte
                fr = cv2.addWeighted(fr, 1.0, np.full_like(fr, 255), 0.22 * (1 - f / 4), 0)
            for sp in sps:
                sp.draw(fr, t)
            enc.stdin.write(fr.tobytes())
    enc.stdin.close(); enc.wait()
    total = sum(duracoes)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-nostdin", "-i", str(mudo), "-ss", str(m.get("inicio", 0)), "-i", str(REFS / m["src"]),
                    "-filter_complex", f"[1:a]afade=t=out:st={max(0, total - 0.8):.2f}:d=0.8,apad[a]", "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-t", f"{total:.2f}", "-movflags", "+faststart", str(out)], check=True)
    print(f"{out}  {total:.1f}s  cortes: {duracoes}")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        render(p)
