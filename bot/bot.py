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

  FOTOS -> VÍDEO (artes estáticas viram vídeo com movimento de câmera):
  python bot.py fotos criar [-n 3]    cria vídeos novos com as fotos do catálogo
  python bot.py fotos importar "C:/pasta/com/fotos"   adiciona fotos ao catálogo (a IA marca rosto, título, oferta…)
  python bot.py fotos lista           mostra as fotos do catálogo
  python bot.py fotos importar-site fotos-do-site.json   traz as fotos enviadas no site (com as marcações da IA)

  GOOGLE DRIVE (pasta de referência em drive.link no config.yaml):
  python bot.py drive                 baixa o que for novo e coloca nos catálogos
  (criar e fotos criar já fazem isso sozinhos antes de criar; use --sem-drive para pular)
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
    c.add_argument("--sem-drive", action="store_true", help="não procura novidades no Google Drive antes")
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
    fo = sub.add_parser("fotos", help="fotos/artes estáticas -> vídeo")
    fsub = fo.add_subparsers(dest="acao", required=True)
    fc = fsub.add_parser("criar", help="cria vídeos novos com as fotos do catálogo")
    fc.add_argument("-n", "--quantidade", type=int, default=1)
    fc.add_argument("--fotos-por-video", type=int, help="padrão: 3 (curto), 4 (médio), 6 (longo)")
    fc.add_argument("--duracao", choices=["curto", "medio", "longo"], default="medio", help="curto ~6 s, médio ~10 s, longo ~15 s")
    fc.add_argument("--formato", choices=["9x16", "4x5", "os-dois"], default="9x16", help="4x5 = feed")
    fc.add_argument("--trilha", help="momento, fotos ou sinta (padrão: varia)")
    fc.add_argument("--so-roteiro", action="store_true")
    fc.add_argument("--sem-drive", action="store_true", help="não procura novidades no Google Drive antes")
    fi = fsub.add_parser("importar", help="adiciona as fotos de uma pasta ao catálogo")
    fi.add_argument("pasta"); fi.add_argument("--sem-ia", action="store_true")
    fsub.add_parser("lista", help="fotos do catálogo")
    fs_ = fsub.add_parser("importar-site", help="importa o arquivo baixado no site (Levar fotos para o bot)")
    fs_.add_argument("arquivo")
    dr = sub.add_parser("drive", help="baixa as novidades da pasta do Google Drive e coloca nos catálogos")
    dr.add_argument("--so-listar", action="store_true", help="só mostra o que seria baixado")
    dr.add_argument("--sem-ia", action="store_true")
    a = ap.parse_args()
    from maquina import drive, ia
    if a.cmd in ("criar", "fotos") and getattr(a, "acao", "criar") == "criar" and not a.sem_drive and drive.config():
        drive.atualizar(usar_ia=ia.disponivel())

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
    elif a.cmd == "drive":
        if not drive.config():
            print("Preencha drive.link no config.yaml.")
        elif a.so_listar:
            for p in drive.sincronizar(baixar=False):
                print("  novo:", p)
        else:
            drive.atualizar(usar_ia=not a.sem_ia and ia.disponivel())
    elif a.cmd == "fotos":
        from maquina import fotos
        if a.acao == "criar":
            fotos.aviso_validade()
            for k in range(a.quantidade):
                t = time.time(); print(f"\n=== Vídeo de fotos {k + 1} de {a.quantidade} ===")
                R = fotos.criar_roteiro(n_fotos=a.fotos_por_video, trilha=a.trilha, tamanho=a.duracao)
                print("  " + " → ".join(f"{c['foto'].split('/')[-1][-10:]}:{c.get('elemento') or c.get('mov')}" for c in R["cenas"]))
                if not a.so_roteiro:
                    v = fotos.render(R)
                    if a.formato != "9x16":
                        cat = {c["arquivo"]: c for c in ler_json("fotos.json", [])}
                        limpa = any(c.get("card") or not any(k in cat.get(c.get("foto"), {}).get("caixas", {}) for k in ("titulo", "oferta", "cta")) for c in R["cenas"])
                        fotos.para_4x5(v, logo=limpa)   # artes prontas já têm o logo delas
                        if a.formato == "4x5":
                            v.unlink(); v.with_suffix(".txt").unlink(missing_ok=True)
                print(f"({time.time() - t:.0f} s)")
        elif a.acao == "importar":
            fotos.importar_fotos(a.pasta, usar_ia=not a.sem_ia)
        elif a.acao == "importar-site":
            fotos.importar_do_site(a.arquivo)
        else:
            for c in ler_json("fotos.json", []):
                print(f'{c.get("serie", ""):<18} {", ".join(c["caixas"]) or "(sem caixas)":<42} {c["arquivo"]}')
    elif a.cmd == "historico":
        for h in ler_json("historico.json", []):
            print(f'{h["criado"]}  {h["nome"]}  [{h.get("angulo", "")}]  gancho: {h.get("gancho", "")}')


if __name__ == "__main__":
    main()
