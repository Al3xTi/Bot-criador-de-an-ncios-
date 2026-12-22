"""Modo automático: roda sem ninguém operando (chamado pelo Agendador de Tarefas do Windows).

- puxa o que for novo na pasta de referências do Google Drive (drive.link no config.yaml)
- importa vídeos novos colocados na pasta de "novos" (e cria 1 vídeo com eles)
- cria o lote do dia (uma vez por dia)
- copia os vídeos para a pasta de entrega (ex.: pasta do Google Drive/OneDrive)
- escreve um relatório e um log
"""
import datetime, json, pathlib, shutil, traceback
from .config import CFG, SAIDA, DADOS, ler_json, salvar_json
from . import catalogo, criador, motor, ia


def _log(msg):
    linha = f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}  {msg}"
    print(linha)
    with open(SAIDA / "automatico.log", "a", encoding="utf-8") as f:
        f.write(linha + "\n")


def _entrega(arquivo, pasta_dia):
    pasta_dia.mkdir(parents=True, exist_ok=True)
    destino = pasta_dia / arquivo.name
    shutil.move(str(arquivo), destino)
    leg = pathlib.Path(arquivo).with_suffix(".txt")
    if leg.exists():
        shutil.move(str(leg), destino.with_suffix(".txt"))
    extra = CFG.get("automatico", {}).get("pasta_entrega")
    if extra:
        alvo = pathlib.Path(extra) / pasta_dia.name
        alvo.mkdir(parents=True, exist_ok=True)
        shutil.copy2(destino, alvo / arquivo.name)
        if destino.with_suffix(".txt").exists():
            shutil.copy2(destino.with_suffix(".txt"), alvo / destino.with_suffix(".txt").name)
    return destino


def rodar(importar=True, lote=True, forcar_lote=False):
    A = CFG.get("automatico", {})
    SAIDA.mkdir(exist_ok=True)
    hoje = datetime.date.today().isoformat()
    pasta_dia = SAIDA / hoje
    estado = ler_json("automatico.json", {})
    feitos = []
    if not ia.disponivel():
        _log("Aviso: sem ANTHROPIC_API_KEY no .env, os roteiros saem por regras (menos variedade).")

    # 0) novidades da pasta de referência no Google Drive
    if importar:
        from . import drive, fotos
        f_novas, cenas = drive.atualizar(usar_ia=ia.disponivel(), log=_log)
        try:
            if len(f_novas) >= 2:
                R = fotos.criar_roteiro(fotos=[c for c in ler_json("fotos.json", []) if c["arquivo"] in {str(f) for f in f_novas}] or None)
                feitos.append(_entrega(fotos.render(R, log=lambda *_: None), pasta_dia))
                _log(f"Vídeo criado com as fotos novas do Drive: {feitos[-1].name}")
            boas = [c["id"] for c in ler_json("cenas.json", []) if c["id"] in cenas and c.get("usar", True) and c["cat"] not in ("fim", "ugc")]
            if ia.disponivel() and len(boas) >= 2:
                R, _ = criador.criar(foco=boas, log=_log)
                feitos.append(_entrega(motor.render(R, log=lambda *_: None), pasta_dia))
                _log(f"Vídeo criado com os vídeos novos do Drive: {feitos[-1].name}")
        except Exception as e:
            _log(f"ERRO ao criar com as novidades do Drive: {e}"); traceback.print_exc()

    # 0b) fotos trazidas do site (arquivo fotos-do-site*.json salvo na pasta de novos)
    if importar and A.get("pasta_novos") and pathlib.Path(A["pasta_novos"]).exists():
        from . import fotos as _f
        vistos = set(estado.get("importados", []))
        for j in sorted(pathlib.Path(A["pasta_novos"]).glob("fotos-do-site*.json")):
            if str(j) in vistos:
                continue
            try:
                _f.importar_do_site(j, log=_log); vistos.add(str(j)); estado["importados"] = sorted(vistos); salvar_json("automatico.json", estado)
            except Exception as e:
                _log(f"ERRO ao ler {j.name}: {e}")

    # 1) vídeos novos na pasta de entrada
    if importar and A.get("pasta_novos"):
        novos_dir = pathlib.Path(A["pasta_novos"])
        if novos_dir.exists():
            vistos = set(estado.get("importados", []))
            arquivos = [p for p in sorted(novos_dir.rglob("*")) if p.suffix.lower() in catalogo.EXTS and str(p) not in vistos]
            for f in arquivos:
                try:
                    _log(f"Importando {f.name}…")
                    ids = catalogo.importar(f, usar_ia=ia.disponivel(), log=_log)
                    vistos.add(str(f)); estado["importados"] = sorted(vistos); salvar_json("automatico.json", estado)
                    boas = [c["id"] for c in ler_json("cenas.json", []) if c["id"] in ids and c.get("usar", True) and c["cat"] not in ("fim", "ugc")]
                    if ia.disponivel() and len(boas) >= 2:
                        R, _ = criador.criar(foco=boas, log=_log)
                        feitos.append(_entrega(motor.render(R, log=lambda *_: None), pasta_dia))
                        _log(f"Vídeo criado com as cenas de {f.name}: {feitos[-1].name}")
                except Exception as e:
                    _log(f"ERRO ao importar {f.name}: {e}"); traceback.print_exc()
        else:
            _log(f"Pasta de novos não existe: {novos_dir}")

    # 2) lote do dia (uma vez por dia)
    if lote and (forcar_lote or (estado.get("ultimo_lote") != hoje and datetime.datetime.now().hour >= int(A.get("hora_do_lote", 7)))):
        n = int(A.get("videos_por_dia", 3))
        _log(f"Criando o lote do dia: {n} vídeos")
        for k in range(n):
            try:
                R, _ = criador.criar(ideia=A.get("ideia_do_dia") or None, log=_log)
                feitos.append(_entrega(motor.render(R, log=lambda *_: None), pasta_dia))
                _log(f"  {k + 1}/{n}: {feitos[-1].name}")
            except Exception as e:
                _log(f"ERRO no vídeo {k + 1}: {e}"); traceback.print_exc()
        estado["ultimo_lote"] = hoje; salvar_json("automatico.json", estado)

    # 3) relatório (com aviso de artes vencendo)
    if feitos:
        H = ler_json("historico.json", [])[:len(feitos)]
        rel = pasta_dia / f"relatorio-{datetime.datetime.now():%H%M}.txt"
        linhas = [f"Máquina de vídeos — {datetime.datetime.now():%d/%m/%Y %H:%M}", f"{len(feitos)} vídeo(s) novo(s):", ""]
        for arq, h in zip(feitos, reversed(H)):
            linhas.append(f"- {arq.name}\n  ângulo: {h.get('angulo', '')} | gancho: {h.get('gancho', '')} | trilha: {h.get('trilha', '')}\n  textos: {' / '.join(h.get('textos', []))}")
        from . import fotos as _fv
        av = _fv.aviso_validade(log=_log)
        if av:
            linhas += ["", "ATENÇÃO: " + av]
        rel.write_text("\n".join(linhas), encoding="utf-8")
        _log(f"Pronto: {len(feitos)} vídeo(s) em {pasta_dia}")
    else:
        _log("Nada novo para fazer agora.")
    return feitos
