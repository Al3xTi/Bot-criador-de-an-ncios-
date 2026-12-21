"""Configuração do bot: lê config.yaml e .env da pasta do projeto."""
import json, os, pathlib, shutil
import yaml

RAIZ_PROJETO = pathlib.Path(__file__).resolve().parent.parent
DADOS = RAIZ_PROJETO / "dados"
ASSETS = RAIZ_PROJETO / "assets"
SAIDA = RAIZ_PROJETO / "saida"
ROTEIROS = RAIZ_PROJETO / "roteiros"


def _carrega_env():
    env = RAIZ_PROJETO / ".env"
    if env.exists():
        for linha in env.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                k, v = linha.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_carrega_env()
CFG = yaml.safe_load((RAIZ_PROJETO / "config.yaml").read_text(encoding="utf-8"))

REFERENCIAS = pathlib.Path(os.path.expanduser(os.environ.get("MAQUINA_REFERENCIAS") or CFG["pasta_referencias"]))
FFMPEG = CFG.get("ffmpeg") or shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = CFG.get("ffprobe") or shutil.which("ffprobe") or "ffprobe"


def caminho(src):
    """Cena com caminho relativo -> dentro da pasta de referências; absoluto -> como está."""
    p = pathlib.Path(src)
    return p if p.is_absolute() else REFERENCIAS / p


def ler_json(nome, padrao):
    f = DADOS / nome
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else padrao


def salvar_json(nome, dado):
    DADOS.mkdir(exist_ok=True)
    (DADOS / nome).write_text(json.dumps(dado, ensure_ascii=False, indent=1), encoding="utf-8")
