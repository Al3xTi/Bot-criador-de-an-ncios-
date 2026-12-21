"""Chamadas à API do Claude (precisa de ANTHROPIC_API_KEY no arquivo .env)."""
import base64, json, os, re
from .config import CFG


def disponivel():
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def pedir(texto, imagens=None, max_tokens=4000):
    """imagens: lista de bytes JPEG."""
    import anthropic
    cli = anthropic.Anthropic()
    conteudo = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(b).decode()}} for b in (imagens or [])]
    conteudo.append({"type": "text", "text": texto})
    r = cli.messages.create(model=CFG.get("modelo_ia", "claude-sonnet-5-5"), max_tokens=max_tokens, messages=[{"role": "user", "content": conteudo}])
    return "".join(b.text for b in r.content if getattr(b, "type", "") == "text")


def so_json(texto):
    a = re.search(r"[\[{]", texto)
    if not a:
        raise ValueError("a IA não devolveu JSON")
    z = max(texto.rfind("}"), texto.rfind("]"))
    return json.loads(texto[a.start():z + 1])
