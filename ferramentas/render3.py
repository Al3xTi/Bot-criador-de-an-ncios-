"""Renderizador v3 da máquina de criativos (acabamento).

Uso:  python3 render3.py roteiros/v3-xxx.json [...]
Sobre a v2 (render2.py), acrescenta:
- Gancho: 1ª cena com frase grande no centro, palavras entrando com "pop"
- Destaque por palavra: *palavra* no roteiro sai em turquesa
- Cor padronizada: exposição igualada entre cenas + contraste e saturação da marca
- Transição: "soco" de zoom em cada corte (no lugar do flash)
- Câmera lenta por cena ("velocidade": 0.5)
- Nitidez nas cenas com zoom
- Efeitos sonoros sintetizados: whoosh nos cortes, impacto grave no card final
"""
import json, subprocess, sys, pathlib
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import render2 as R2
from render2 import (W, H, FPS, TEAL, WHITE, F_HL, F_UI, CENAS, LIMPO, ZOOM_MAX, REFS, BASE,
                     Sprite, sprite_txt, quebra, aplica_grad, zoom, batidas, ajusta_na_batida, card_sprites, logo, ease)

SR = 48000

# ---------- logo da referência: só apaga onde o logo existe ----------
_LG = np.asarray(Image.open(BASE / "logo_mormaii.png"))[..., 3]


def acha_logo(frame, limite=0.6):
    """Procura o logo Mormaii no canto superior esquerdo. Retorna (x0, y0, x1, y1) ou None."""
    g = cv2.cvtColor(frame[:int(.2 * H), :int(.3 * W)], cv2.COLOR_BGR2GRAY)
    best, box = 0.0, None
    for w in range(110, 260, 8):
        t = cv2.resize(_LG, (w, int(w * _LG.shape[0] / _LG.shape[1])))
        if t.shape[0] >= g.shape[0] or t.shape[1] >= g.shape[1]:
            continue
        r = cv2.matchTemplate(g, t, cv2.TM_CCOEFF_NORMED)
        _, v, _, p = cv2.minMaxLoc(r)
        if v > best:
            best, box = v, (p[0], p[1], p[0] + t.shape[1], p[1] + t.shape[0])
    if best < limite:
        return None
    m = 14
    return (max(0, box[0] - m), max(0, box[1] - m), box[2] + m, box[3] + m)


def sem_logo(frame, box):
    if box is None:
        return frame
    x0, y0, x1, y1 = box
    X1, Y1 = min(W, x1 + 30), min(H, y1 + 30)
    roi = np.ascontiguousarray(frame[:Y1, :X1]); mask = np.zeros(roi.shape[:2], np.uint8); mask[y0:y1, x0:x1] = 255
    out = frame.copy(); out[:Y1, :X1] = cv2.inpaint(roi, mask, 5, cv2.INPAINT_TELEA)
    return out


def enquadra(frame, s, topo, logo_box):
    """Zoom s com janela escolhida: ancorada no topo (ou centro) e, se houver logo antigo,
    deslocada para a direita até o logo ficar fora do quadro. Não inventa pixels."""
    if logo_box is not None:
        s = max(s, W / (W - logo_box[2] - 4))
    vw, vh = W / s, H / s
    vx0 = (W - vw) / 2
    if logo_box is not None:
        vx0 = min(max(vx0, logo_box[2] + 2), W - vw)
    vy0 = 0.0 if topo else (H - vh) / 2
    M = np.float32([[s, 0, -s * vx0], [0, s, -s * vy0]])
    return cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


# ---------- cor ----------
_x = np.arange(256, dtype=np.float32) / 255
# S-curve suave (contraste) + pretos levemente levantados
_S = 1 / (1 + np.exp(-(_x - 0.5) * 6.0)); _S = (_S - _S.min()) / (_S.max() - _S.min())
_LUT = np.clip(255 * (0.035 + 0.965 * (0.55 * _S + 0.45 * _x)), 0, 255).astype(np.uint8)


def ganho_exposicao(frame):
    l = cv2.cvtColor(cv2.resize(frame, (108, 192)), cv2.COLOR_BGR2GRAY).mean() / 255
    return float(np.clip(0.46 / max(l, 0.05), 0.85, 1.3))


def grade(frame, ganho, sat=1.18):
    f = cv2.convertScaleAbs(frame, alpha=ganho, beta=0)
    f = cv2.LUT(f, _LUT)
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    hsv[..., 1] = cv2.convertScaleAbs(hsv[..., 1], alpha=sat)
    f = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    # leve tom frio nas sombras (marca: azul-marinho/turquesa)
    return cv2.addWeighted(f, 0.94, np.full_like(f, (40, 26, 8)), 0.06, 0)


def nitidez(frame, k=0.55):
    return cv2.addWeighted(frame, 1 + k, cv2.GaussianBlur(frame, (0, 0), 2.0), -k, 0)


# ---------- texto ----------
def sprite_txt(texto, fonte, cor, sombra=True):
    """Como no render2, mas com sombra suave para ler em qualquer fundo."""
    f = ImageFont.truetype(fonte[0], fonte[1])
    l, t, r, b = f.getbbox(texto); m = 22
    im = Image.new("RGBA", (r - l + 2 * m, b - t + 2 * m), (0, 0, 0, 0))
    if sombra:
        sh = Image.new("L", im.size, 0); ImageDraw.Draw(sh).text((m - l + 3, m - t + 5), texto, font=f, fill=150)
        sh = np.asarray(sh, np.float32); sh = cv2.GaussianBlur(sh, (0, 0), 7)
        base = np.zeros((im.size[1], im.size[0], 4), np.uint8); base[..., 3] = np.clip(sh, 0, 255).astype(np.uint8)
        im = Image.fromarray(base, "RGBA")
    ImageDraw.Draw(im).text((m - l, m - t), texto, font=f, fill=cor)
    return im, l - m + 6, t - m + 6

def sem_ponto_final(texto):
    """Padroniza a pontuação: tira o ponto final de cada frase (mantém ? e !)."""
    out = []
    for parte in texto.split("\n"):
        p = parte.rstrip()
        while p.endswith(".") or p.endswith(".*"):
            p = p[:-1] if p.endswith(".") else p[:-2] + "*"
        out.append(p)
    return "\n".join(out)


def _tokens(texto):
    """'AGUENTA O *MAR.*' -> [(palavra, destaque)]"""
    out = []
    for p in texto.replace("\n", " \n ").split(" "):
        if not p:
            continue
        if p == "\n":
            out.append(("\n", False)); continue
        out.append((p.replace("*", ""), p.startswith("*") or p.endswith("*")))
    return out


def bloco_texto(texto, eyebrow, base_y, t0=0.0, gancho=False):
    d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    toks = _tokens(sem_ponto_final(texto))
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
        if len(linhas) <= 3:
            break
    alt = int(tam * 0.94)
    topo = (H // 2 - alt * len(linhas) // 2 - 40) if gancho else base_y - alt * len(linhas)
    sps = []; k = 0
    if eyebrow and not gancho:
        im, _, _ = sprite_txt(eyebrow.upper(), (F_UI, 31), TEAL)
        sps += [Sprite(Image.new("RGBA", (52, 5), TEAL + (255,)), 70, topo - 40, t0, dy=0, dur=0.2), Sprite(im, 136, topo - 56, t0 + 0.03, dy=14)]
    for i, linha in enumerate(linhas):
        x = 66
        if gancho:   # centralizado
            x = (W - (sum(d.textlength(p, font=f) for p, _ in linha) + esp * (len(linha) - 1))) / 2
        for p, h in linha:
            im, l, t = sprite_txt(p, (F_HL, tam), TEAL if h else WHITE)
            if gancho:
                sps.append(Sprite(im, x + l - 6, topo + i * alt + t - 6 - int(tam * 0.16), t0 + 0.11 * k, pop=True, dur=0.16))
            else:
                sps.append(Sprite(im, x + l - 6, topo + i * alt + t - 6 - int(tam * 0.16), t0 + 0.06 + 0.075 * k))
            x += d.textlength(p, font=f) + esp; k += 1
    return sps


def grad_gancho():
    y = np.arange(H, dtype=np.float32)[:, None] / H
    a = np.interp(y, [0, .055, .13, .3, .5, .7, .85, 1], [.88, .72, .3, .12, .22, .12, .4, .7])
    return np.repeat(a, W, axis=1)[..., None].astype(np.float32)


_GG = None


def aplica_gancho(frame):
    global _GG
    if _GG is None:
        _GG = grad_gancho()
    return (frame.astype(np.float32) * (1 - _GG) + R2.NAVY * _GG).astype(np.uint8)


# ---------- áudio ----------
def ler_audio(src, ini, dur):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", str(ini), "-t", f"{dur + 0.5:.2f}", "-i", str(REFS / src),
                          "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
    n = int(dur * SR)
    return np.pad(a, ((0, max(0, n - len(a))), (0, 0)))[:n]


def whoosh(dur=0.32, seed=0):
    rng = np.random.default_rng(seed); n = int(dur * SR); t = np.arange(n) / SR
    ruido = rng.standard_normal(n).astype(np.float32)
    # filtro passa-banda que sobe (varredura) via diferenças + suavização variável
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2
    lp = np.zeros(n, np.float32); a = 0.0; y = 0.0
    for i in range(n):
        a = 0.02 + 0.5 * (i / n) ** 1.5
        y += a * (ruido[i] - y); lp[i] = y
    hp = np.diff(lp, prepend=0)
    s = (0.6 * lp + 0.8 * hp) * env
    s /= np.abs(s).max() + 1e-6
    return np.stack([s * 0.9, s], 1).astype(np.float32)


def impacto(dur=0.9):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 62 * np.exp(-t * 3) + 38
    corpo = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.5)
    clique = np.random.default_rng(3).standard_normal(n) * np.exp(-t * 60) * 0.35
    s = (corpo + clique).astype(np.float32); s /= np.abs(s).max()
    return np.stack([s, s], 1)


def mixa(trilha, cortes, t_card, total):
    out = trilha.copy() * 0.85
    W_ = whoosh()
    for i, c in enumerate(cortes):
        p = int((c - 0.2) * SR)
        if p < 0:
            continue
        seg = W_[:max(0, min(len(W_), len(out) - p))]
        out[p:p + len(seg)] += seg * 0.22
    if t_card is not None:
        I = impacto(); p = int(t_card * SR); seg = I[:max(0, min(len(I), len(out) - p))]
        out[p:p + len(seg)] += seg * 0.5
    # fade out final e limitador simples
    nf = int(0.8 * SR); out[-nf:] *= np.linspace(1, 0, nf)[:, None]
    pico = np.abs(out).max()
    if pico > 0.97:
        out *= 0.97 / pico
    return out


# ---------- render ----------
def render(path):
    R = json.load(open(path))
    m = R.get("musica", {"src": "Geral/Video/Para cada MOMENTO.mp4", "inicio": 0})
    grade_b, mdur = batidas(m)
    duracoes = ajusta_na_batida([float(s["dur"]) for s in R["cenas"]], grade_b, mdur - 0.05)
    out = BASE / "saida" / f"{R['nome']}.mp4"
    mudo = pathlib.Path("/tmp/mudo3.mp4")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-nostdin", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(mudo)], stdin=subprocess.PIPE)
    t_acc, cortes, t_card = 0.0, [], None
    for idx, (s, dur) in enumerate(zip(R["cenas"], duracoes)):
        n = int(round(dur * FPS))
        if idx > 0:
            cortes.append(t_acc)
        if s.get("card"):
            t_card = t_acc
            c = CENAS[s.get("fundo", "S139")]
            fundo = R2.ler_frames(c["src"], c["start"] + s.get("fundo_t", 0.4), 0.04)[0]
            caixa_card = acha_logo(fundo)
            fundo = grade(fundo, ganho_exposicao(fundo))
            y = np.arange(H, dtype=np.float32)[:, None] / H
            a = np.repeat(np.interp(y, [0, .055, .13, .2, .30, .44, .50, 1], [.88, .72, .3, .1, .2, .95, 1, 1]), W, 1)[..., None]
            fundo = (fundo.astype(np.float32) * (1 - a) + R2.NAVY * a).astype(np.uint8)
            sps = card_sprites({**s, "titulo": sem_ponto_final(s.get("titulo", "SURF PRO"))})
            for f in range(n):
                t = f / FPS
                soco = 1 + 0.08 * (1 - ease(t / 0.22))
                fr = enquadra(fundo, (1.0 + 0.05 * t / max(dur, 1)) * soco, True, caixa_card)
                for sp in sps:
                    sp.draw(fr, t)
                enc.stdin.write(fr.tobytes())
            t_acc += dur
            continue
        c = CENAS[s["cena"]]; nome = pathlib.Path(c["src"]).stem
        ini = float(s.get("inicio", 0)); vel = float(s.get("velocidade", 1.0))
        disp = max(0.2, c["dur"] - ini)
        lento = max(1.0 / vel, min(1.6 / vel, dur / disp * 1.0))
        frames = R2.ler_frames(c["src"], c["start"] + ini, dur, lento)
        limpo = LIMPO.get(nome, .6)
        fim_pronto = c["cat"] == "fim" or s.get("sem_texto")
        gancho = bool(s.get("gancho"))
        if fim_pronto:
            modo, s0, topo = None, 1.0, False
        elif gancho or 1 / (limpo - 0.02) <= ZOOM_MAX:
            s0 = 1 / (limpo - 0.02) if limpo < 0.98 else 1.0
            if s0 > ZOOM_MAX:
                s0 = ZOOM_MAX
            modo, topo = ("gancho" if gancho else "leve"), True
        else:
            modo, s0, topo = "cobre", 1.0, False
        ganho = ganho_exposicao(frames[len(frames) // 2])
        caixa_logo = acha_logo(frames[0])
        extra = 0.0
        if gancho:   # gancho em fundo claro: escurece o miolo para o texto ler
            meio = cv2.cvtColor(frames[0][int(.35 * H):int(.65 * H)], cv2.COLOR_BGR2GRAY).mean() / 255
            extra = float(np.clip((meio - 0.42) * 1.6, 0, 0.45))
        sps = [] if fim_pronto else [logo()] + bloco_texto(s.get("texto", ""), s.get("eyebrow", R.get("eyebrow", "")),
                                                          1420 if modo != "cobre" else 1390, 0.05, gancho)
        for f in range(n):
            t = f / FPS
            if fim_pronto:
                fr = frames[f].copy()
            else:
                soco = 1 + (0.09 * (1 - ease(t / 0.2)) if idx > 0 else 0)
                fr = enquadra(frames[f], s0 * (1.0 + 0.07 * t / max(dur, 0.5)) * soco, topo, caixa_logo)
                fr = grade(fr, ganho)
                if s0 > 1.15:
                    fr = nitidez(fr)
                if modo == "gancho":
                    fr = aplica_gancho(fr)
                    if extra:
                        fr = cv2.addWeighted(fr, 1 - extra, np.full_like(fr, (36, 24, 7)), extra, 0)
                elif modo:
                    fr = aplica_grad(fr, modo)
            for sp in sps:
                sp.draw(fr, t)
            enc.stdin.write(fr.tobytes())
        t_acc += dur
    enc.stdin.close(); enc.wait()
    total = sum(duracoes)
    trilha = ler_audio(m["src"], m.get("inicio", 0), total)
    audio = mixa(trilha, cortes, t_card, total)
    wav = pathlib.Path("/tmp/mix3.wav")
    import wave
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-nostdin", "-i", str(mudo), "-i", str(wav), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.2f}", "-movflags", "+faststart", str(out)], check=True)
    print(f"{out}  {total:.1f}s  cortes: {[round(x, 2) for x in duracoes]}")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        render(p)
