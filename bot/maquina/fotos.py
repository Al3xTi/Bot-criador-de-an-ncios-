"""Fotos -> vídeo: transforma artes estáticas (feed 4:5 ou stories 9:16) num vídeo 1080x1920.

Cada foto vira uma ou mais "tomadas". Cada tomada enquadra um ELEMENTO da arte
(rosto, titulo, produto, detalhe, oferta, cta) usando a caixa dele, guardada em dados/fotos.json.
O zoom é calculado para o elemento caber inteiro na tela, então o texto da arte nunca é cortado.
Movimentos extras: "abre" (arte inteira com push-in, usado no final para mostrar o CTA),
"desce"/"sobe" (panorâmica vertical). Foto sem caixas recebe só movimentos seguros.
Os cortes caem na batida da trilha, com "soco" de zoom, desfoque de movimento e whoosh.
O texto já está na arte, então o motor não escreve texto por cima.

Roteiro:
{"tipo": "fotos", "nome": "...", "trilha": "fotos",
 "cenas": [{"foto": "Rayron/x.jpg", "elemento": "titulo", "caixa": [x0, y0, x1, y1], "dur": 1.2}, ...]}
"""
import json, pathlib, random, re, subprocess, wave, datetime
import numpy as np, cv2
from .config import SAIDA, FFMPEG, caminho, ler_json, salvar_json, ROTEIROS
from . import motor

W, H, FPS = motor.W, motor.H, motor.FPS
EXT = {".jpg", ".jpeg", ".png", ".webp"}

def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def lista_fotos(pasta):
    pasta = caminho(pasta)
    return sorted(p for p in pasta.rglob("*") if p.suffix.lower() in EXT)


def base_9x16(img):
    """Coloca a arte num quadro 1080x1920. 9:16 ocupa tudo; 4:5 fica centralizada sobre um fundo desfocado.
    Devolve (quadro, (y0, y1) da área da arte em pixels)."""
    h, w = img.shape[:2]
    esc = W / w; nh = int(round(h * esc))
    arte = cv2.resize(img, (W, nh), interpolation=cv2.INTER_LANCZOS4 if esc > 1 else cv2.INTER_AREA)
    if nh >= H:
        y = (nh - H) // 2
        return arte[y:y + H].copy(), (0, H)
    fundo = cv2.resize(img, (int(w * H / h), H), interpolation=cv2.INTER_AREA)
    x = (fundo.shape[1] - W) // 2; fundo = fundo[:, x:x + W] if x >= 0 else cv2.resize(fundo, (W, H))
    pq = cv2.resize(fundo, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    pq = cv2.GaussianBlur(pq, (0, 0), 6)
    fundo = cv2.resize(pq, (W, H), interpolation=cv2.INTER_LINEAR)
    fundo = cv2.addWeighted(fundo, 0.55, np.full_like(fundo, (36, 24, 7)), 0.45, 0)
    y0 = (H - nh) // 2
    fundo[y0:y0 + nh] = arte
    # sombra suave nas bordas da arte
    for i in range(18):
        a = 0.35 * (1 - i / 18)
        for yy in (y0 - 1 - i, y0 + nh + i):
            if 0 <= yy < H:
                fundo[yy] = (fundo[yy] * (1 - a)).astype(np.uint8)
    return fundo, (y0, y0 + nh)


def quadro(base, area, s, cx, cy):
    """Janela de câmera: zoom s centrado em (cx, cy) relativos (cy relativo à área da arte)."""
    y0, y1 = area
    py = y0 + cy * (y1 - y0); px = cx * W
    # não deixa sair da arte quando há zoom (evita mostrar o fundo desfocado em close)
    meia_w, meia_h = W / (2 * s), H / (2 * s)
    px = min(max(px, meia_w), W - meia_w)
    lo, hi = (y0 + meia_h, y1 - meia_h) if (y1 - y0) >= 2 * meia_h else ((y0 + y1) / 2,) * 2
    lo, hi = max(lo, meia_h), min(hi, H - meia_h)
    py = min(max(py, lo), hi) if lo <= hi else (lo + hi) / 2
    M = np.float32([[s, 0, W / 2 - s * px], [0, s, H / 2 - s * py]])
    return cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


def borrao(fr, forca, vertical=True):
    k = int(forca)
    if k < 3:
        return fr
    ker = np.zeros((k, k), np.float32)
    if vertical:
        ker[:, k // 2] = 1.0 / k
    else:
        ker[k // 2, :] = 1.0 / k
    return cv2.filter2D(fr, -1, ker)


TEXTOS = ("titulo", "oferta", "cta", "detalhe")


def _janela(area, s, cx, cy):
    """Retângulo visível [x0, y0, x1, y1] em coordenadas da arte, já com o mesmo limite de quadro()."""
    y0, y1 = area; ah = y1 - y0
    mw, mh = W / (2 * s), H / (2 * s)
    px = min(max(cx * W, mw), W - mw)
    py = y0 + cy * ah
    lo, hi = (y0 + mh, y1 - mh) if ah >= 2 * mh else ((y0 + y1) / 2,) * 2
    lo, hi = max(lo, mh), min(hi, H - mh)
    py = min(max(py, lo), hi) if lo <= hi else (lo + hi) / 2
    return ((px - mw) / W, (py - mh - y0) / ah, (px + mw) / W, (py + mh - y0) / ah), px / W, (py - y0) / ah


def _corte(jan, cx_):
    """Quanto de uma caixa de texto fica cortado pela janela (0 = inteira dentro ou inteira fora)."""
    x0, y0, x1, y1 = cx_; a = max(1e-6, (x1 - x0) * (y1 - y0))
    ix = max(0.0, min(x1, jan[2]) - max(x0, jan[0])); iy = max(0.0, min(y1, jan[3]) - max(y0, jan[1]))
    f = ix * iy / a
    return 0.0 if f < 0.04 or f > 0.97 else min(f, 1 - f) + 0.2


def janela_da_caixa(area, caixa, outras=None, folga=1.12, smax=1.75):
    """Zoom e centro que mostram a caixa [x0, y0, x1, y1] inteira e, se possível, sem cortar outros textos
    da arte pela metade (ex.: close no rosto que pegaria só "ENTE DE" do título)."""
    y0, y1 = area; ah = y1 - y0
    x0, cy0, x1, cy1 = caixa
    bw = max((x1 - x0) * W, 40); bh = max((cy1 - cy0) * ah, 40)
    s_fit = max(1.0, min(W / (bw * folga), H / (bh * folga), smax))
    alvo = ((x0 + x1) / 2, (cy0 + cy1) / 2)
    melhor = None
    for s in np.linspace(1.0, smax, 23):
        if s < min(s_fit, 1.0) or abs(np.log(s / s_fit)) > 0.45:
            continue
        for dx in np.linspace(-0.3, 0.3, 13):
            for dy in np.linspace(-0.3, 0.3, 13):
                jan, rx, ry = _janela(area, s, alvo[0] + dx, alvo[1] + dy)
                if jan[0] > x0 + 0.005 or jan[2] < x1 - 0.005 or jan[1] > cy0 + 0.005 or jan[3] < cy1 - 0.005:
                    continue                                    # o elemento precisa caber inteiro
                cortes = sum(_corte(jan, b) for b in (outras or []))
                custo = cortes * 3 + abs(np.log(s / s_fit)) + 0.3 * (abs(rx - alvo[0]) + abs(ry - alvo[1]))
                if melhor is None or custo < melhor[0]:
                    melhor = (custo, s, rx, ry)
    if melhor is None:
        return s_fit, alvo[0], alvo[1]
    return melhor[1], melhor[2], melhor[3]


def esconde_texto(fr, area, s, cx, cy, caixas):
    """No close do rosto, título/oferta da arte aparecem cortados: desfoca e escurece esses pedaços."""
    (j0, j1, j2, j3), _, _ = _janela(area, s, cx, cy)
    for b in caixas:
        x0 = int(max(0, (b[0] - j0) / (j2 - j0) * W - 30)); x1 = int(min(W, (b[2] - j0) / (j2 - j0) * W + 30))
        y0 = int(max(0, (b[1] - j1) / (j3 - j1) * H - 30)); y1 = int(min(H, (b[3] - j1) / (j3 - j1) * H + 30))
        if x1 - x0 < 20 or y1 - y0 < 20:
            continue
        pedaco = cv2.GaussianBlur(fr[y0:y1, x0:x1], (0, 0), 18)
        fr[y0:y1, x0:x1] = cv2.addWeighted(pedaco, 0.45, np.full_like(pedaco, (36, 24, 7)), 0.55, 0)
    return fr


def aviso_validade(cat=None, log=print):
    """Avisa quando há poucas artes válidas ou artes vencendo em 7 dias. Devolve o texto (ou "")."""
    cat = cat if cat is not None else ler_json("fotos.json", [])
    hoje = datetime.date.today(); em7 = (hoje + datetime.timedelta(days=7)).isoformat()
    ok = [c for c in cat if vigente(c)]
    vencendo = [c for c in ok if c.get("valido_ate") and c["valido_ate"] <= em7]
    msgs = []
    if len(ok) < 4:
        msgs.append(f"Só {len(ok)} arte(s) válida(s) hoje: adicione fotos novas para os vídeos não ficarem repetidos.")
    if vencendo:
        msgs.append(f"{len(vencendo)} arte(s) vencem nos próximos 7 dias: " + ", ".join(f"{pathlib.Path(c['arquivo']).name} ({c['valido_ate'][8:]}/{c['valido_ate'][5:7]})" for c in vencendo))
    t = " ".join(msgs)
    if t:
        log("⚠ " + t)
    return t


def plano(c, area, i):
    """Devolve função p -> (s, cx, cy) para a tomada."""
    mov = "abre" if c.get("card") else c.get("mov", "abre")
    cx_lado = 0.012 if i % 2 else -0.012
    if c.get("caixa"):
        rosto = c.get("elemento") == "rosto"     # no gancho vale um close de verdade, mesmo cortando texto da arte
        outras = [] if rosto else [b for k, b in (c.get("textos") or {}).items() if k != c.get("elemento")]
        s, cx, cy = janela_da_caixa(area, c["caixa"], outras, folga=1.3 if rosto else 1.12)
        if mov in ("desce", "sobe"):
            a, b = (0.22, 0.78) if mov == "desce" else (0.78, 0.22)
            return lambda p: (s, cx, a + (b - a) * p)
        return lambda p: (s * (0.95 + 0.05 * p), cx + cx_lado * p * (s > 1.15), cy)
    if mov in ("desce", "sobe") and (area[1] - area[0]) < H:
        s = H / (area[1] - area[0]); a, b = (0.0, 1.0) if mov == "desce" else (1.0, 0.0)
        return lambda p: (s, 0.5, a + (b - a) * p)
    # sem caixas conhecidas: movimento seguro, sem cortar texto da arte
    s0, s1 = (1.10, 1.0) if mov == "abre" else (1.0, 1.07)
    return lambda p: (s0 + (s1 - s0) * p, 0.5, 0.5)


def para_4x5(video, log=print, logo=True):
    """Recorta o vídeo 9:16 para 4:5 (feed): corta 300 px em cima e 270 embaixo e repõe o logo no topo."""
    from .config import ASSETS
    v = pathlib.Path(video); out = v.with_name(v.stem + "-4x5.mp4")
    lg = ASSETS / "logo_mormaii.png" if logo else pathlib.Path("/nao-existe")
    filtro = f"[0:v]crop=1080:1350:0:300[b];[1:v]scale=150:-1[l];[b][l]overlay=62:44" if lg.exists() else "crop=1080:1350:0:300"
    cmd = [FFMPEG, "-v", "error", "-y", "-nostdin", "-i", str(v)] + (["-i", str(lg)] if lg.exists() else []) + \
          ["-filter_complex", filtro, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    if v.with_suffix(".txt").exists():
        out.with_suffix(".txt").write_text(v.with_suffix(".txt").read_text(encoding="utf-8"), encoding="utf-8")
    log(f"✔ {out}  (4:5)")
    return out


def render(R, saida=None, log=print, legenda=True):
    tr = motor.trilha(R.get("trilha", "fotos"))
    grade_b, mdur = motor.batidas(tr["arquivo"], tr.get("inicio", 0))
    duracoes = motor.ajusta_na_batida([float(c.get("dur", 1.2)) for c in R["cenas"]], grade_b, mdur - 0.05)
    SAIDA.mkdir(exist_ok=True)
    out = pathlib.Path(saida) if saida else SAIDA / f"{motor.slug(R.get('nome', 'video'))}-{datetime.datetime.now():%Y%m%d-%H%M%S}.mp4"
    mudo = SAIDA / "_mudo.mp4"
    enc = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-nostdin", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(mudo)], stdin=subprocess.PIPE)
    cache, t_acc, cortes, t_card, foto_ant = {}, 0.0, [], None, None
    for i, (c, dur) in enumerate(zip(R["cenas"], duracoes)):
        n = int(round(dur * FPS))
        foto_i = c.get("foto") or c.get("fundo_foto")
        if i and foto_i != foto_ant and (not cortes or t_acc - cortes[-1] >= 1.6):   # whoosh só ao trocar de arte, com espaço
            cortes.append(t_acc)
        foto_ant = foto_i
        if c.get("final") or c.get("card"):
            t_card = t_acc
        f = str(c.get("foto") or c.get("fundo_foto"))
        if f not in cache:
            img = cv2.imread(str(caminho(f)), cv2.IMREAD_COLOR)
            if img is None:
                raise FileNotFoundError(f"não abri a foto {caminho(f)}")
            cache[f] = base_9x16(img)
        base, area = cache[f]
        cam = plano(c, area, i)
        log(f"  tomada {i + 1}/{len(duracoes)}: {pathlib.Path(f).name} · {'card final' if c.get('card') else c.get('elemento') or c.get('mov', 'abre')} ({dur:.2f} s)")
        gancho = bool(c.get("gancho")) and i == 0
        if c.get("card"):
            sps, grad = motor.card_sprites(c), "card"
        elif c.get("texto"):
            sps, grad = [motor.logo()] + motor.bloco_texto(c["texto"], c.get("eyebrow", R.get("eyebrow", "")), 1420, 0.05, gancho), ("gancho" if gancho else "leve")
        else:
            sps, grad = [], None
        for k in range(n):
            t = k / FPS; s, cx, cy = cam(ease(k / max(n - 1, 1)))
            soco = 1 + (0.06 * (1 - ease(t / 0.2)) if i else 0)
            fr = quadro(base, area, s * soco, cx, cy)
            if c.get("elemento") == "rosto" and c.get("textos"):
                fr = esconde_texto(fr, area, s * soco, cx, cy, c["textos"].values())
            if s * soco > 1.2:
                fr = motor.nitidez(fr, 0.4)
            if i and t < 0.1:                        # desfoque de movimento na entrada
                fr = borrao(fr, 30 * (1 - t / 0.1), vertical=(i % 2 == 0))
            if i == 0 and t < 0.25:                   # abre do preto
                fr = cv2.convertScaleAbs(fr, alpha=0.35 + 0.65 * ease(t / 0.25))
            if grad:
                fr = motor.aplica_grad(fr, grad)
            for sp in sps:
                sp.draw(fr, t)
            enc.stdin.write(fr.tobytes())
        t_acc += dur
    enc.stdin.close(); enc.wait()
    total = sum(duracoes)
    audio = motor.mixa(motor.ler_audio(tr["arquivo"], tr.get("inicio", 0), total), cortes, t_card)
    wav = SAIDA / "_mix.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(motor.SR)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
    subprocess.run([FFMPEG, "-v", "error", "-y", "-nostdin", "-i", str(mudo), "-i", str(wav), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.2f}", "-movflags", "+faststart", str(out)], check=True)
    mudo.unlink(missing_ok=True); wav.unlink(missing_ok=True)
    if legenda:
        from . import legenda as lg
        lg.salvar(R, out)
    log(f"✔ {out}  ({total:.1f} s)")
    return out


# ------------------------------------------------------------------ catálogo de fotos
ELEMENTOS = ["rosto", "titulo", "produto", "detalhe", "oferta", "cta"]

PROMPT_FOTO = """Esta é uma arte de anúncio (Mormaii, kimono de Jiu-Jitsu). Ache os elementos visuais e devolva
SÓ um JSON assim (coordenadas de 0 a 1, relativas à imagem inteira, [x0, y0, x1, y1]):
{"desc": "frase curta do que a arte mostra", "serie": "nome-curto-do-desenho", "valido_ate": "AAAA-MM-DD ou vazio", "cor": "azul|branco|preto|varias|nenhuma",
 "caixas": {"rosto": [...], "titulo": [...], "produto": [...], "detalhe": [...], "oferta": [...], "cta": [...]}}
- rosto: o rosto da pessoa (cabeça inteira). titulo: o bloco da frase principal inteiro (todas as linhas).
- produto: o kimono/pessoa de corpo inteiro ou a peça. detalhe: closes ou destaques do produto, se houver.
- oferta: preços, parcelas, frete, % off. cta: o botão ou chamada final ("compre no site").
- serie: um nome curto para o DESENHO da arte (artes iguais com outra cor ou outro formato têm a mesma serie).
- valido_ate: se a arte fala de uma data ou época (Natal, "não espere janeiro", "ano novo", Black Friday…), o último dia em que ela
  faz sentido; senão vazio. Hoje é {hoje}.
- A caixa deve conter o elemento INTEIRO, com todas as letras; omita elementos que não existem."""


def analisa_foto(arquivo):
    from . import ia
    img = cv2.imread(str(caminho(arquivo)))
    h, w = img.shape[:2]; esc = 900 / max(h, w)
    ok, jpg = cv2.imencode(".jpg", cv2.resize(img, (int(w * esc), int(h * esc))), [cv2.IMWRITE_JPEG_QUALITY, 85])
    r = ia.so_json(ia.pedir(PROMPT_FOTO.replace("{hoje}", datetime.date.today().isoformat()), [jpg.tobytes()], 1200))
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(r.get("valido_ate") or "")):
        r["valido_ate"] = ""
    r["caixas"] = {k: [round(float(v), 3) for v in b] for k, b in (r.get("caixas") or {}).items() if k in ELEMENTOS and len(b) == 4}
    return r


def importar_fotos(pasta, usar_ia=True, log=print):
    """Adiciona ao catálogo dados/fotos.json as fotos de uma pasta (ou de uma lista de arquivos),
    com as caixas dos elementos se houver IA."""
    from . import ia
    cat = ler_json("fotos.json", []); ja = {c["arquivo"] for c in cat}
    arquivos = [pathlib.Path(f) for f in pasta] if isinstance(pasta, (list, tuple)) else lista_fotos(pasta)
    novas = [f for f in arquivos if str(f) not in ja]
    for f in novas:
        item = {"arquivo": str(f), "desc": f.stem, "cor": "nenhuma", "caixas": {}}
        if usar_ia and ia.disponivel():
            try:
                item.update(analisa_foto(f)); log(f"  {f.name}: {item['desc']} · {', '.join(item['caixas'])}")
            except Exception as e:
                log(f"  {f.name}: IA falhou ({e}); entra sem caixas (só movimentos seguros)")
        else:
            log(f"  {f.name}: sem IA, entra sem caixas (só movimentos seguros)")
        cat.append(item)
    salvar_json("fotos.json", cat)
    log(f"✔ {len(novas)} foto(s) nova(s) · catálogo com {len(cat)}")
    return novas


# ------------------------------------------------------------------ roteiro automático (sem IA)
TAMANHOS = {"curto": dict(n=3, el=1, d=(1.2, 1.5), fim=2.4, card=2.8),
            "medio": dict(n=4, el=2, d=(0.8, 1.3), fim=2.3, card=3.2),
            "longo": dict(n=6, el=3, d=(1.1, 1.5), fim=2.8, card=3.6)}


def vigente(c, hoje=None):
    return not c.get("valido_ate") or c["valido_ate"] >= (hoje or datetime.date.today().isoformat())


def criar_roteiro(n_fotos=None, seed=None, trilha=None, nome=None, fotos=None, salvar=True, tamanho="medio"):
    """Monta um roteiro com fotos do catálogo: gancho (rosto ou título) -> produto/detalhes/títulos ->
    oferta -> arte inteira no fim. Evita repetir a mesma combinação das últimas 10 vezes."""
    rng = random.Random(seed)
    tm = TAMANHOS.get(tamanho, TAMANHOS["medio"]); n_fotos = n_fotos or tm["n"]
    todas = fotos or ler_json("fotos.json", [])
    cat = [c for c in todas if vigente(c)]
    if len(cat) < 2:
        raise SystemExit("Fotos insuficientes: " + ("as artes do catálogo passaram da validade (valido_ate)." if len(todas) >= 2 else "rode  python bot.py fotos importar <pasta>"))
    hist = ler_json("historico_fotos.json", [])
    usadas = {tuple(h.get("fotos", [])) for h in hist[-10:]}
    def desenho(c):                       # mesma arte em outra cor/formato conta como repetida
        return c.get("serie") or re.sub(r"\(.*?\)|azul|preto|branco|feed|stories", "", c.get("desc", c["arquivo"]).lower()).strip()

    for _ in range(30):
        pool = cat[:]; rng.shuffle(pool); escolha, vistos = [], set()
        for c in pool:
            if desenho(c) not in vistos:
                escolha.append(c); vistos.add(desenho(c))
            if len(escolha) == n_fotos:
                break
        if tuple(sorted(c["arquivo"] for c in escolha)) not in usadas:
            break
    # gancho: a foto com rosto vai primeiro
    def area_rosto(c):
        b = c["caixas"].get("rosto"); return (b[2] - b[0]) * (b[3] - b[1]) if b else 0
    escolha.sort(key=area_rosto, reverse=True)
    fim = next((c for c in escolha[1:] if "cta" in c["caixas"]), escolha[-1])
    meio = [c for c in escolha[1:] if c is not fim]
    rng.shuffle(meio)
    cenas = []

    def tomada(c, el, dur, mov=None):
        t = {"foto": c["arquivo"], "dur": round(dur, 2)}
        if el and el in c["caixas"]:
            t.update(elemento=el, caixa=c["caixas"][el],
                     textos={k: v for k, v in c["caixas"].items() if k in TEXTOS})
        if mov:
            t["mov"] = mov
        cenas.append(t)

    P = motor.CFG.get("produto", {})
    frases = [f.strip() for f in re.split(r"[,.;]", P.get("diferenciais", "")) if 1 <= len(f.split()) <= 5]
    rng.shuffle(frases)

    def destaque(f):
        ws = [w if re.search(r"\d", w) or w in ("g/m²",) else w.upper() for w in f.split()]
        if len(ws) > 1 and re.search(r"\d", ws[-2]) and not re.search(r"\d", ws[-1]):   # "TRANÇADO *420 g/m²*"
            ws[-2] = "*" + ws[-2]; ws[-1] += "*"
        else:
            ws[-1] = f"*{ws[-1]}*"
        return " ".join(ws)
    ganchos = ["NÃO ESPERE *JANEIRO*", "FAIXA NOVA PEDE *KIMONO NOVO*", "FEITO PRO *TATAME*", "TREINO PESADO PEDE *KIMONO BOM*"]

    def limpa(c):
        return not any(k in c["caixas"] for k in ("titulo", "oferta", "cta"))

    g = escolha[0]
    tomada(g, "rosto" if "rosto" in g["caixas"] else "titulo", rng.uniform(1.2, 1.5))
    if limpa(g):
        cenas[-1].update(texto=rng.choice(ganchos), gancho=True)
    if "titulo" in g["caixas"] and tm["el"] > 1:
        tomada(g, "titulo", rng.uniform(0.9, 1.2))
    for c in meio:
        opcoes = [e for e in ("titulo", "produto", "detalhe") if e in c["caixas"]]
        qtd = {1: 1, 3: 3}.get(tm["el"], rng.choice([1, 2]))
        for el in rng.sample(opcoes, min(len(opcoes), qtd)) or [None]:
            tomada(c, el, rng.uniform(*tm["d"]), None if el else "desce")
            if limpa(c) and frases:
                cenas[-1]["texto"] = destaque(frases.pop())
    if "oferta" in fim["caixas"] and tm["el"] > 1:
        tomada(fim, "oferta", rng.uniform(1.0, 1.3))
    if "cta" in fim["caixas"]:
        tomada(fim, None, tm["fim"], "abre"); cenas[-1]["final"] = True
    else:                                    # foto sem botão: fecha com o card da marca por cima da foto
        oferta = [o.strip() for o in str(P.get("oferta", "")).split(",") if o.strip()][:3]
        cenas.append({"card": True, "fundo_foto": fim["arquivo"], "dur": tm["card"], "titulo": P.get("titulo_card", "SURF PRO"),
                      "eyebrow": P.get("sobretitulo", ""), "oferta": oferta, "cta": "Compre no site"})
    trilhas = list(motor.CFG["trilhas"].keys())
    R = {"tipo": "fotos", "nome": nome or f"fotos-{datetime.datetime.now():%m%d-%H%M%S}",
         "trilha": trilha or rng.choice(trilhas), "cenas": cenas}
    if salvar:
        hist.append({"nome": R["nome"], "fotos": sorted(c["arquivo"] for c in escolha), "data": datetime.datetime.now().isoformat(timespec="seconds")})
        salvar_json("historico_fotos.json", hist)
        (ROTEIROS / "gerados").mkdir(parents=True, exist_ok=True)
        (ROTEIROS / "gerados" / f"{motor.slug(R['nome'])}.json").write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding="utf-8")
    return R


def importar_do_site(arquivo, log=print):
    """Lê o arquivo baixado no site ("Levar fotos para o bot") e coloca as fotos no catálogo do bot,
    com as caixas que a IA do site já marcou."""
    import base64
    from .config import DADOS
    d = json.loads(pathlib.Path(arquivo).read_text(encoding="utf-8"))
    pasta = DADOS / "fotos-site"; pasta.mkdir(parents=True, exist_ok=True)
    cat = ler_json("fotos.json", []); por_arq = {c["arquivo"]: c for c in cat}; n = 0
    for f in d.get("fotos", []):
        fid = re.sub(r"[^A-Za-z0-9_-]", "", str(f.get("id", "")))
        if not fid or not f.get("imagem"):
            continue
        dest = pasta / f"{fid}.jpg"
        dest.write_bytes(base64.b64decode(f["imagem"].split(",")[-1]))
        item = {"arquivo": str(dest), "desc": str(f.get("desc", fid)), "serie": str(f.get("serie", "")), "cor": str(f.get("cor", "")),
                "caixas": {k: [float(v) for v in b] for k, b in (f.get("caixas") or {}).items() if k in ELEMENTOS and len(b) == 4}, "origem": "site"}
        if str(dest) not in por_arq:
            n += 1
        por_arq[str(dest)] = item
    aj = 0
    for a in d.get("ajustes", []):            # caixas/validade corrigidas no site para as artes que o bot já tem
        alvo = por_arq.get(str(a.get("arquivo", "")))
        if alvo:
            alvo["caixas"] = {k: [float(v) for v in b] for k, b in (a.get("caixas") or {}).items() if k in ELEMENTOS and len(b) == 4}
            alvo["valido_ate"] = str(a.get("valido_ate") or ""); aj += 1
    salvar_json("fotos.json", list(por_arq.values()))
    log(f"✔ {n} foto(s) nova(s) do site, {aj} ajuste(s) · catálogo com {len(por_arq)}")
    return n
