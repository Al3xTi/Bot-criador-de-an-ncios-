"""Motor de vídeo: transforma um roteiro (JSON) num MP4 1080x1920.

O que ele faz em cada cena:
- tira o texto antigo do quadro com zoom ancorado no topo (até 1,6x; acima disso usa faixa escura)
- detecta o logo antigo e desloca o enquadramento até ele sair da tela (não apaga pixels)
- iguala a exposição entre cenas, contraste, saturação e um leve tom frio
- texto novo palavra a palavra, *palavra* em turquesa, sem ponto final, com sombra
- 1ª cena pode ser gancho (frase grande no centro)
- "soco" de zoom em cada corte, push-in, câmera lenta opcional
- cortes ajustados à batida da trilha, whoosh nos cortes e impacto no card final
"""
import json, subprocess, pathlib, wave, datetime, re
import numpy as np, cv2, librosa
from PIL import Image, ImageDraw, ImageFont
from .config import CFG, ASSETS, SAIDA, FFMPEG, caminho, ler_json

W, H, FPS, SR = 1080, 1920, 30, 48000
NAVY = np.array([36, 24, 7], np.float32)          # BGR
TEAL = (47, 224, 204); TEAL_INK = (6, 48, 43); WHITE = (255, 255, 255)
F_HL = str(ASSETS / "fonts/BarlowCondensed-800-italic.ttf")
F_UI = str(ASSETS / "fonts/Inter-700-normal.ttf")
ZOOM_MAX = 1.6


def cenas_por_id():
    return {c["id"]: c for c in ler_json("cenas.json", [])}


# ------------------------------------------------------------------ utilidades
def ease(x):
    x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3


def ler_frames(src, ini, dur, lento=1.0):
    n = max(1, int(round(dur * FPS)))
    cmd = [FFMPEG, "-v", "error", "-nostdin", "-ss", f"{ini:.3f}", "-t", f"{dur / lento + 0.2:.3f}", "-i", str(caminho(src)),
           "-vf", f"setpts={lento:.3f}*PTS,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}",
           "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    if len(fr) == 0:
        raise RuntimeError(f"não consegui ler {caminho(src)} (o arquivo existe? o ffmpeg está instalado?)")
    if len(fr) < n:
        fr = np.concatenate([fr, np.repeat(fr[-1:], n - len(fr), 0)])
    return fr[:n]


def quebra(draw, texto, fonte, largura):
    linhas, atual = [], ""
    for p in texto.split():
        t = (atual + " " + p).strip()
        if draw.textlength(t, font=fonte) <= largura or not atual:
            atual = t
        else:
            linhas.append(atual); atual = p
    return linhas + [atual] if atual else linhas


def sem_ponto_final(texto):
    out = []
    for parte in str(texto or "").split("\n"):
        p = parte.rstrip()
        while p.endswith(".") or p.endswith(".*"):
            p = p[:-1] if p.endswith(".") else p[:-2] + "*"
        out.append(p)
    return "\n".join(out)


def tokens(texto):
    """'FAIXA NOVA PEDE *KIMONO NOVO*' -> [(palavra, destaque)], '\\n' quebra linha."""
    out, on = [], False
    for i, linha in enumerate(sem_ponto_final(texto).split("\n")):
        if i:
            out.append(("\n", False))
        for p in linha.split():
            abre, fecha = p.startswith("*"), len(p) > 1 and p.endswith("*")
            out.append((p.replace("*", ""), on or abre))
            if abre and not fecha:
                on = True
            if fecha:
                on = False
    return out


# ------------------------------------------------------------------ sprites (texto animado)
class Sprite:
    def __init__(self, img, x, y, delay, dy=46, dur=0.22, pop=False):
        a = np.asarray(img).astype(np.float32)
        self.rgb = a[..., :3][..., ::-1].copy(); self.a = a[..., 3:] / 255.0
        self.x, self.y, self.delay, self.dy, self.dur, self.pop = int(x), int(y), delay, dy, dur, pop

    def draw(self, frame, t):
        k = (t - self.delay) / self.dur
        if k <= 0:
            return
        e = ease(k); alpha = self.a * min(1.0, k * 1.6); rgb = self.rgb
        if self.pop and e < 1:
            s = 0.82 + 0.18 * e; h0, w0 = rgb.shape[:2]; nw, nh = max(1, int(w0 * s)), max(1, int(h0 * s))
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


def sprite_txt(texto, fonte, cor, sombra=True):
    f = ImageFont.truetype(fonte[0], fonte[1])
    l, t, r, b = f.getbbox(texto); m = 22
    im = Image.new("RGBA", (r - l + 2 * m, b - t + 2 * m), (0, 0, 0, 0))
    if sombra:
        sh = Image.new("L", im.size, 0); ImageDraw.Draw(sh).text((m - l + 3, m - t + 5), texto, font=f, fill=150)
        sh = cv2.GaussianBlur(np.asarray(sh, np.float32), (0, 0), 7)
        base = np.zeros((im.size[1], im.size[0], 4), np.uint8); base[..., 3] = np.clip(sh, 0, 255).astype(np.uint8)
        im = Image.fromarray(base, "RGBA")
    ImageDraw.Draw(im).text((m - l, m - t), texto, font=f, fill=cor)
    return im, l - m + 6, t - m + 6


_LOGO = None


def logo():
    global _LOGO
    if _LOGO is None:
        lg = Image.open(ASSETS / "logo_mormaii.png"); _LOGO = lg.resize((150, int(150 * lg.height / lg.width)), Image.LANCZOS)
    return Sprite(_LOGO, 62, 64, -1.0, dy=0, dur=0.01)


def bloco_texto(texto, eyebrow, base_y, t0=0.0, gancho=False):
    d = ImageDraw.Draw(Image.new("RGB", (10, 10))); toks = tokens(texto)
    for tam in ((190, 168, 148, 128) if gancho else (138, 120, 104, 90)):
        f = ImageFont.truetype(F_HL, tam); esp = d.textlength(" ", font=f)
        linhas, atual, larg = [], [], 0
        for p, h in toks:
            if p == "\n":
                linhas.append(atual); atual, larg = [], 0; continue
            wl = d.textlength(p, font=f)
            if atual and larg + esp + wl > 940:
                linhas.append(atual); atual, larg = [], 0
            atual.append((p, h)); larg += (esp if larg else 0) + wl
        if atual:
            linhas.append(atual)
        linhas = [l for l in linhas if l]
        if len(linhas) <= 3:
            break
    if len(linhas) > 1 and len(linhas[-1]) == 1 and len(linhas[-2]) > 2:   # evita palavra sozinha
        linhas[-1].insert(0, linhas[-2].pop())
    alt = int(tam * 0.94)
    topo = (H // 2 - alt * len(linhas) // 2 - 40) if gancho else base_y - alt * len(linhas)
    sps = []; k = 0
    if eyebrow and not gancho:
        im, _, _ = sprite_txt(eyebrow.upper(), (F_UI, 31), TEAL)
        sps += [Sprite(Image.new("RGBA", (52, 5), TEAL + (255,)), 70, topo - 40, t0, dy=0, dur=0.2), Sprite(im, 136, topo - 56, t0 + 0.03, dy=14)]
    for i, linha in enumerate(linhas):
        x = (W - (sum(d.textlength(p, font=f) for p, _ in linha) + esp * (len(linha) - 1))) / 2 if gancho else 66
        for p, h in linha:
            im, l, t = sprite_txt(p, (F_HL, tam), TEAL if h else WHITE)
            y = topo + i * alt + t - 6 - int(tam * 0.16)
            sps.append(Sprite(im, x + l - 6, y, t0 + 0.11 * k, pop=True, dur=0.16) if gancho else Sprite(im, x + l - 6, y, t0 + 0.06 + 0.075 * k))
            x += d.textlength(p, font=f) + esp; k += 1
    return sps


def card_sprites(c):
    sps = []; d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    titulo = sem_ponto_final(c.get("titulo", "SURF PRO"))
    tam = 150 if max(len(l.replace("*", "")) for l in titulo.split("\n")) < 12 else 116
    f = ImageFont.truetype(F_HL, tam); esp = d.textlength(" ", font=f)
    linhas, atual = [], []
    for p, h in tokens(titulo):
        if p == "\n":
            linhas.append(atual); atual = []; continue
        if atual and d.textlength(" ".join(w for w, _ in atual + [(p, h)]), font=f) > 940:
            linhas.append(atual); atual = []
        atual.append((p, h))
    linhas.append(atual)
    y0 = 960; alt = int(tam * 0.95)
    if c.get("eyebrow"):
        im, _, _ = sprite_txt(c["eyebrow"].upper(), (F_UI, 31), TEAL, sombra=False)
        sps += [Sprite(Image.new("RGBA", (52, 5), TEAL + (255,)), 70, y0 - 40, 0.0, dy=0), Sprite(im, 136, y0 - 56, 0.03, dy=14)]
    k = 0
    for i, linha in enumerate(linhas):
        x = 66
        for p, h in linha:
            im, l, t = sprite_txt(p, (F_HL, tam), TEAL if h else WHITE, sombra=False)
            sps.append(Sprite(im, x + l - 6, y0 + i * alt + t - 6 - int(tam * 0.16), 0.08 + 0.08 * k)); x += d.textlength(p, font=f) + esp; k += 1
    y = y0 + len(linhas) * alt + 36; t_of = 0.1 + 0.08 * k
    oferta = [o for o in c.get("oferta", []) if o][:3]
    if oferta:
        linha_img = Image.new("RGBA", (W - 140, 3), (255, 255, 255, 180))
        fo = ImageFont.truetype(F_HL, 68); col = (W - 140) / len(oferta)
        nl = max(len(quebra(d, o.upper(), fo, col - 24)[:2]) for o in oferta)
        sps.append(Sprite(linha_img, 70, y, t_of, dy=0, dur=0.3))
        for i, o in enumerate(oferta):
            for j, l in enumerate(quebra(d, o.upper(), fo, col - 24)[:2]):
                im, ll, tt = sprite_txt(l, (F_HL, 68), TEAL if i == 1 else WHITE, sombra=False)
                sps.append(Sprite(im, 70 + i * col + ll - 6, y + 24 + j * 64 + tt - 6 - 11, t_of + 0.08 + 0.09 * i, dy=30))
        y += 24 + 64 * nl + 22
        sps.append(Sprite(linha_img, 70, y, t_of + 0.05, dy=0, dur=0.3)); y += 52
    fb = ImageFont.truetype(F_UI, 42); cta = c.get("cta", "Compre agora").upper()
    tw = int(d.textlength(cta, font=fb)); bw, bh = tw + 160, 108
    bt = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); bd = ImageDraw.Draw(bt)
    bd.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=16, fill=TEAL); bd.text((48, 28), cta, font=fb, fill=TEAL_INK)
    ax, ay = 48 + tw + 26, bh // 2
    for seg in ([ax, ay, ax + 42, ay], [ax + 26, ay - 17, ax + 44, ay], [ax + 26, ay + 17, ax + 44, ay]):
        bd.line(seg, fill=TEAL_INK, width=6)
    sps.append(Sprite(bt, 70, y, t_of + 0.4, pop=True, dur=0.28))
    sps.append(logo())
    return sps


# ------------------------------------------------------------------ imagem
def _grad(pontos, valores):
    y = np.arange(H, dtype=np.float32)[:, None] / H
    return np.repeat(np.interp(y, pontos, valores), W, axis=1)[..., None].astype(np.float32)


GRAD = {}


def aplica_grad(frame, modo):
    if modo not in GRAD:
        GRAD[modo] = {
            "cobre": _grad([0, .055, .13, .2, .40, .52, .575, 1], [.88, .72, .25, 0, 0, .88, 1, 1]),
            "leve": _grad([0, .055, .13, .2, .46, .62, .8, 1], [.88, .72, .25, 0, 0, .62, .82, .88]),
            "gancho": _grad([0, .055, .13, .3, .5, .7, .85, 1], [.88, .72, .3, .12, .22, .12, .4, .7]),
            "card": _grad([0, .055, .13, .2, .30, .44, .50, 1], [.88, .72, .3, .1, .2, .95, 1, 1]),
        }[modo]
    a = GRAD[modo]
    return (frame.astype(np.float32) * (1 - a) + NAVY * a).astype(np.uint8)


_LG = None


def acha_logo(frame, limite=0.6):
    """Procura o logo Mormaii sobreposto no canto superior esquerdo. Retorna (x0, y0, x1, y1) ou None."""
    global _LG
    if _LG is None:
        _LG = np.asarray(Image.open(ASSETS / "logo_mormaii.png"))[..., 3]
    g = cv2.cvtColor(frame[:int(.2 * H), :int(.3 * W)], cv2.COLOR_BGR2GRAY); best, box = 0.0, None
    for w in range(110, 260, 8):
        t = cv2.resize(_LG, (w, int(w * _LG.shape[0] / _LG.shape[1])))
        if t.shape[0] >= g.shape[0] or t.shape[1] >= g.shape[1]:
            continue
        _, v, _, p = cv2.minMaxLoc(cv2.matchTemplate(g, t, cv2.TM_CCOEFF_NORMED))
        if v > best:
            best, box = v, (p[0], p[1], p[0] + t.shape[1], p[1] + t.shape[0])
    if best < limite:
        return None
    return (max(0, box[0] - 14), max(0, box[1] - 14), box[2] + 14, box[3] + 14)


def enquadra(frame, s, topo, logo_box):
    if logo_box is not None:
        s = max(s, W / (W - logo_box[2] - 4))
    vw, vh = W / s, H / s; vx0 = (W - vw) / 2
    if logo_box is not None:
        vx0 = min(max(vx0, logo_box[2] + 2), W - vw)
    vy0 = 0.0 if topo else (H - vh) / 2
    M = np.float32([[s, 0, -s * vx0], [0, s, -s * vy0]])
    return cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


_x = np.arange(256, dtype=np.float32) / 255
_S = 1 / (1 + np.exp(-(_x - 0.5) * 6.0)); _S = (_S - _S.min()) / (_S.max() - _S.min())
_LUT = np.clip(255 * (0.035 + 0.965 * (0.55 * _S + 0.45 * _x)), 0, 255).astype(np.uint8)


def ganho_exposicao(frame):
    l = cv2.cvtColor(cv2.resize(frame, (108, 192)), cv2.COLOR_BGR2GRAY).mean() / 255
    return float(np.clip(0.46 / max(l, 0.05), 0.85, 1.3))


def grade(frame, ganho, sat=1.18):
    f = cv2.LUT(cv2.convertScaleAbs(frame, alpha=ganho, beta=0), _LUT)
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV); hsv[..., 1] = cv2.convertScaleAbs(hsv[..., 1], alpha=sat)
    f = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    return cv2.addWeighted(f, 0.94, np.full_like(f, (40, 26, 8)), 0.06, 0)


def nitidez(frame, k=0.55):
    return cv2.addWeighted(frame, 1 + k, cv2.GaussianBlur(frame, (0, 0), 2.0), -k, 0)


# ------------------------------------------------------------------ áudio
def trilha(trilha_id):
    t = CFG["trilhas"].get(trilha_id) or next(iter(CFG["trilhas"].values()))
    return t


def batidas(src, inicio=0.0):
    wav = SAIDA / "_musica.wav"; SAIDA.mkdir(exist_ok=True)
    subprocess.run([FFMPEG, "-v", "error", "-y", "-nostdin", "-ss", str(inicio), "-i", str(caminho(src)), "-vn", "-ac", "1", "-ar", "22050", str(wav)])
    y, sr = librosa.load(str(wav), sr=None)
    _, b = librosa.beat.beat_track(y=y, sr=sr); bt = librosa.frames_to_time(b, sr=sr)
    wav.unlink(missing_ok=True)
    return np.sort(np.concatenate([bt, (bt[:-1] + bt[1:]) / 2])), len(y) / sr


def ajusta_na_batida(duracoes, grade_b, limite):
    cortes, acc = [], 0.0
    for d in duracoes[:-1]:
        acc += d
        c = grade_b[np.argmin(np.abs(grade_b - acc))] if len(grade_b) else acc
        if (c - cortes[-1] if cortes else c) < 0.5:
            c = acc
        cortes.append(float(c))
    total = min(limite, acc + duracoes[-1])
    pts = [0.0] + cortes + [total]
    return [round(max(0.3, b - a), 3) for a, b in zip(pts, pts[1:])]


def ler_audio(src, ini, dur):
    raw = subprocess.run([FFMPEG, "-v", "error", "-nostdin", "-ss", str(ini), "-t", f"{dur + 0.5:.2f}", "-i", str(caminho(src)),
                          "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.float32).reshape(-1, 2).copy(); n = int(dur * SR)
    return np.pad(a, ((0, max(0, n - len(a))), (0, 0)))[:n]


def whoosh(dur=0.32):
    rng = np.random.default_rng(0); n = int(dur * SR); t = np.arange(n) / SR
    ruido = rng.standard_normal(n).astype(np.float32); env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2
    lp = np.zeros(n, np.float32); y = 0.0
    for i in range(n):
        y += (0.02 + 0.5 * (i / n) ** 1.5) * (ruido[i] - y); lp[i] = y
    s = (0.6 * lp + 0.8 * np.diff(lp, prepend=0)) * env; s /= np.abs(s).max() + 1e-6
    return np.stack([s * 0.9, s], 1).astype(np.float32)


def impacto(dur=0.9):
    n = int(dur * SR); t = np.arange(n) / SR; f = 62 * np.exp(-t * 3) + 38
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.5) + np.random.default_rng(3).standard_normal(n) * np.exp(-t * 60) * 0.35
    s = (s / np.abs(s).max()).astype(np.float32)
    return np.stack([s, s], 1)


def mixa(musica, cortes, t_card):
    out = musica.copy() * 0.85; wh = whoosh()
    for c in cortes:
        p = int((c - 0.2) * SR)
        if 0 <= p < len(out):
            seg = wh[:len(out) - p]; out[p:p + len(seg)] += seg * 0.22
    if t_card is not None:
        im = impacto(); p = int(t_card * SR); seg = im[:max(0, len(out) - p)]; out[p:p + len(seg)] += seg * 0.5
    nf = min(len(out), int(0.8 * SR)); out[-nf:] *= np.linspace(1, 0, nf)[:, None]
    pico = np.abs(out).max()
    return out * (0.97 / pico) if pico > 0.97 else out


# ------------------------------------------------------------------ render
def slug(t):
    import unicodedata
    t = unicodedata.normalize("NFD", str(t)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()[:60] or "video"


def render(roteiro, saida=None, log=print):
    R = json.loads(pathlib.Path(roteiro).read_text(encoding="utf-8")) if not isinstance(roteiro, dict) else roteiro
    if R.get("tipo") == "fotos":
        from . import fotos
        return fotos.render(R, saida, log)
    CENAS = cenas_por_id()
    tr = trilha(R.get("trilha", "momento"))
    grade_b, mdur = batidas(tr["arquivo"], tr.get("inicio", 0))
    duracoes = ajusta_na_batida([float(s.get("dur", 1)) for s in R["cenas"]], grade_b, mdur - 0.05)
    SAIDA.mkdir(exist_ok=True)
    out = pathlib.Path(saida) if saida else SAIDA / f"{slug(R.get('nome', 'video'))}-{datetime.datetime.now():%Y%m%d-%H%M%S}.mp4"
    mudo = SAIDA / "_mudo.mp4"
    enc = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-nostdin", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(mudo)], stdin=subprocess.PIPE)
    t_acc, cortes, t_card = 0.0, [], None
    for idx, (s, dur) in enumerate(zip(R["cenas"], duracoes)):
        n = int(round(dur * FPS))
        if idx > 0:
            cortes.append(t_acc)
        log(f"  cena {idx + 1}/{len(duracoes)}: {'card final' if s.get('card') else s.get('cena')} ({dur:.2f} s)")
        if s.get("card"):
            t_card = t_acc; c = CENAS[s.get("fundo", "S139")]
            fundo = ler_frames(c["src"], c["start"] + s.get("fundo_t", 0.4), 0.04)[0]
            caixa = acha_logo(fundo); fundo = aplica_grad(grade(fundo, ganho_exposicao(fundo)), "card")
            sps = card_sprites(s)
            for f in range(n):
                t = f / FPS; fr = enquadra(fundo, (1.0 + 0.05 * t / max(dur, 1)) * (1 + 0.08 * (1 - ease(t / 0.22))), True, caixa)
                for sp in sps:
                    sp.draw(fr, t)
                enc.stdin.write(fr.tobytes())
            t_acc += dur; continue
        c = CENAS[s["cena"]]
        ini = float(s.get("inicio", 0)); vel = 0.6 if s.get("lento") else float(s.get("velocidade", 1.0))
        disp = max(0.2, c["dur"] - ini); lento = max(1.0 / vel, min(1.6 / vel, dur / disp))
        frames = ler_frames(c["src"], c["start"] + ini, dur, lento)
        limpo = float(c.get("limpo", 1.0))
        pronto = c["cat"] == "fim" or s.get("sem_texto")
        gancho = bool(s.get("gancho")) and idx == 0
        if pronto:
            modo, s0, topo = None, 1.0, False
        elif gancho or (limpo >= 0.98 or 1 / (limpo - 0.02) <= ZOOM_MAX):
            s0 = min(ZOOM_MAX, 1 / (limpo - 0.02)) if limpo < 0.98 else 1.0
            modo, topo = ("gancho" if gancho else "leve"), True
        else:
            modo, s0, topo = "cobre", 1.0, False
        ganho = ganho_exposicao(frames[len(frames) // 2]); caixa = None if pronto else acha_logo(frames[0])
        extra = 0.0
        if gancho:
            meio = cv2.cvtColor(frames[0][int(.35 * H):int(.65 * H)], cv2.COLOR_BGR2GRAY).mean() / 255
            extra = float(np.clip((meio - 0.42) * 1.6, 0, 0.45))
        sps = [] if pronto else [logo()] + bloco_texto(s.get("texto", ""), s.get("eyebrow", R.get("eyebrow", "")), 1390 if modo == "cobre" else 1420, 0.05, gancho)
        for f in range(n):
            t = f / FPS
            if pronto:
                fr = frames[f].copy()
            else:
                soco = 1 + (0.09 * (1 - ease(t / 0.2)) if idx > 0 else 0)
                fr = enquadra(frames[f], s0 * (1.0 + 0.07 * t / max(dur, 0.5)) * soco, topo, caixa)
                fr = grade(fr, ganho)
                if s0 > 1.15 or caixa is not None:
                    fr = nitidez(fr)
                fr = aplica_grad(fr, modo)
                if extra:
                    fr = cv2.addWeighted(fr, 1 - extra, np.full_like(fr, (36, 24, 7)), extra, 0)
            for sp in sps:
                sp.draw(fr, t)
            enc.stdin.write(fr.tobytes())
        t_acc += dur
    enc.stdin.close(); enc.wait()
    total = sum(duracoes)
    audio = mixa(ler_audio(tr["arquivo"], tr.get("inicio", 0), total), cortes, t_card)
    wav = SAIDA / "_mix.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
    subprocess.run([FFMPEG, "-v", "error", "-y", "-nostdin", "-i", str(mudo), "-i", str(wav), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.2f}", "-movflags", "+faststart", str(out)], check=True)
    mudo.unlink(missing_ok=True); wav.unlink(missing_ok=True)
    try:
        from . import legenda as lg
        lg.salvar(R, out)
    except Exception as e:
        log(f"(legenda não gerada: {e})")
    log(f"✔ {out}  ({total:.1f} s)")
    return out
