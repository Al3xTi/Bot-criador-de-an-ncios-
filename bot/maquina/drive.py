"""Sincroniza a pasta de referências do Google Drive (link "qualquer pessoa com o link").

Baixa só o que ainda não foi baixado para drive.pasta_local e devolve os arquivos novos.
Fotos novas entram no catálogo de fotos; vídeos novos são cortados em cenas (como em "importar").
Não precisa de login: usa o link compartilhado. Limite do Google: até 50 arquivos por subpasta
listados de uma vez (o resto entra nas próximas sincronizações ou separando em subpastas).
"""
import pathlib, re
from .config import CFG, ler_json, salvar_json

FOTOS = {".jpg", ".jpeg", ".png", ".webp"}
VIDEOS = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}


def config():
    D = CFG.get("drive") or {}
    return D if D.get("link") else None


def _id(link):
    m = re.search(r"/folders/([A-Za-z0-9_-]+)", link) or re.search(r"[?&]id=([A-Za-z0-9_-]+)", link)
    return m.group(1) if m else link


def sincronizar(log=print, baixar=True):
    """Lista a pasta do Drive e baixa os arquivos novos. Devolve lista de Paths novos."""
    D = config()
    if not D:
        return []
    import gdown
    destino = pathlib.Path(D.get("pasta_local") or "drive")
    destino.mkdir(parents=True, exist_ok=True)
    so = [s.lower() for s in (D.get("subpastas") or [])]
    max_mb = float(D.get("video_max_mb") or 0)
    log(f"Drive: lendo a pasta {D['link']}")
    itens = gdown.download_folder(id=_id(D["link"]), output=str(destino), quiet=True, skip_download=True, remaining_ok=True)
    estado = ler_json("drive.json", {})
    novos = []
    for it in itens:
        local = pathlib.Path(it.local_path)
        rel = local.relative_to(destino).as_posix() if local.is_relative_to(destino) else local.name
        ext = local.suffix.lower()
        if ext not in FOTOS | VIDEOS:
            continue
        if so and not any(s in rel.lower().split("/")[:2] for s in so):     # aceita "Mormaii/..." ou "FOTOS/Mormaii/..."
            continue
        if estado.get(it.id) and local.exists():
            continue
        if not baixar:
            novos.append(local); continue
        log(f"  baixando {rel}…")
        try:
            local.parent.mkdir(parents=True, exist_ok=True)
            gdown.download(id=it.id, output=str(local), quiet=True, resume=True)
            if max_mb and ext in VIDEOS and local.stat().st_size > max_mb * 1048576:
                log(f"    (vídeo grande: {local.stat().st_size / 1048576:.0f} MB; o corte em cenas pode demorar)")
            estado[it.id] = rel; salvar_json("drive.json", estado); novos.append(local)
        except Exception as e:
            log(f"    não consegui baixar {rel}: {e}")
    log(f"Drive: {len(novos)} arquivo(s) novo(s) · {len(estado)} no total")
    return novos


def processar(novos, usar_ia=True, log=print):
    """Coloca o que chegou do Drive nos catálogos. Devolve (fotos_novas, ids_de_cenas_novas)."""
    from . import fotos, catalogo
    imgs = [p for p in novos if p.suffix.lower() in FOTOS]
    vids = [p for p in novos if p.suffix.lower() in VIDEOS]
    f_novas, cenas = [], []
    if imgs:
        f_novas = fotos.importar_fotos(imgs, usar_ia=usar_ia, log=log)
    for v in vids:
        try:
            log(f"Cortando em cenas: {v.name}")
            cenas += catalogo.importar(v, usar_ia=usar_ia, log=log) or []
        except Exception as e:
            log(f"  erro ao importar {v.name}: {e}")
    return f_novas, cenas


def atualizar(usar_ia=True, log=print):
    """Sincroniza e processa. Se o Drive estiver fora do ar, segue com o que já tem."""
    if not config():
        return [], []
    try:
        return processar(sincronizar(log=log), usar_ia=usar_ia, log=log)
    except Exception as e:
        log(f"Drive indisponível agora ({e}); seguindo com o catálogo atual.")
        return [], []
