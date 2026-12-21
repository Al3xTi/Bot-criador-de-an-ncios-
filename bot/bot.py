"""Máquina de vídeos Mormaii — bot de linha de comando.

  python bot.py criar                 cria 1 vídeo novo (diferente dos anteriores)
  python bot.py criar -n 3            cria 3 vídeos novos
  python bot.py criar --ideia "volta às aulas, foco em crianças"
  python bot.py importar "C:/pasta/com/videos"   adiciona vídeos novos ao catálogo (e já cria 1 vídeo com eles)
  python bot.py render roteiros/exemplos/v3-aguenta.json
  python bot.py cenas [--cat treino]  lista o catálogo
  python bot.py folha                 gera uma imagem com todas as cenas (saida/catalogo-cenas.jpg)
  python bot.py historico             lista os vídeos já criados
  python bot.py automatico            modo sem operador: importa a pasta de novos e cria o lote do dia
"""
import argparse, sys, time

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from maquina import criador, motor, catalogo
from maquina.config import ler_json


def main():
    ap = argparse.ArgumentParser(description="Máquina de vídeos Mormaii")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("criar", help="cria vídeos novos automaticamente")
    c.add_argument("-n", "--quantidade", type=int, default=1)
    c.add_argument("--ideia", help="ideia ou objetivo deste lote")
    c.add_argument("--foco", nargs="*", help="ids de cenas para priorizar (ex.: U001 U002)")
    c.add_argument("--sem-ia", action="store_true", help="cria por regras, sem chamar a IA")
    c.add_argument("--so-roteiro", action="store_true", help="só escreve o roteiro, sem renderizar")
    r = sub.add_parser("render", help="renderiza roteiros JSON em MP4")
    r.add_argument("roteiros", nargs="+")
    i = sub.add_parser("importar", help="adiciona vídeos de referência ao catálogo")
    i.add_argument("alvo", help="arquivo de vídeo ou pasta")
    i.add_argument("--sem-ia", action="store_true")
    i.add_argument("--sem-video", action="store_true", help="não criar um vídeo novo depois de importar")
    l = sub.add_parser("cenas", help="lista o catálogo"); l.add_argument("--cat")
    sub.add_parser("folha", help="imagem com as miniaturas de todas as cenas")
    sub.add_parser("historico", help="vídeos já criados")
    au = sub.add_parser("automatico", help="modo sem operador (usado pelo Agendador do Windows)")
    au.add_argument("--so-novos", action="store_true", help="só importa a pasta de novos")
    au.add_argument("--so-lote", action="store_true", help="só cria o lote do dia")
    au.add_argument("--forcar-lote", action="store_true", help="cria o lote mesmo que já tenha sido feito hoje")
    a = ap.parse_args()

    if a.cmd == "criar":
        for k in range(a.quantidade):
            t = time.time(); print(f"\n=== Vídeo {k + 1} de {a.quantidade} ===")
            R, arq = criador.criar(foco=a.foco, ideia=a.ideia, usar_ia=not a.sem_ia)
            if not a.so_roteiro:
                motor.render(R)
            print(f"({time.time() - t:.0f} s)")
    elif a.cmd == "render":
        for p in a.roteiros:
            motor.render(p)
    elif a.cmd == "importar":
        novos = catalogo.importar(a.alvo, usar_ia=not a.sem_ia)
        boas = [c["id"] for c in ler_json("cenas.json", []) if c["id"] in novos and c.get("usar", True) and c["cat"] not in ("fim", "ugc")]
        if a.sem_ia:
            print("\nImportado sem IA: revise tipo, descrição e 'limpo' das cenas novas em dados/cenas.json antes de usá-las.")
        elif len(boas) >= 2 and not a.sem_video:
            print("\nCriando um vídeo novo com as cenas importadas…")
            R, _ = criador.criar(foco=boas, usar_ia=not a.sem_ia); motor.render(R)
    elif a.cmd == "cenas":
        for c in ler_json("cenas.json", []):
            if (not a.cat or c["cat"] == a.cat) and c.get("usar", True):
                print(f'{c["id"]}  {c["cat"]:<10} {c["dur"]:>4}s  {c["desc"]}')
    elif a.cmd == "folha":
        catalogo.folha()
    elif a.cmd == "automatico":
        from maquina import automatico
        automatico.rodar(importar=not a.so_lote, lote=not a.so_novos, forcar_lote=a.forcar_lote)
    elif a.cmd == "historico":
        for h in ler_json("historico.json", []):
            print(f'{h["criado"]}  {h["nome"]}  [{h.get("angulo", "")}]  gancho: {h.get("gancho", "")}')


if __name__ == "__main__":
    main()
