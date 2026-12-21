import subprocess, pathlib, re, json
from PIL import Image
root = pathlib.Path("/mnt/user-data/uploads")
app = pathlib.Path("/home/claude/app"); (app/"t").mkdir(parents=True, exist_ok=True); (app/"bg").mkdir(exist_ok=True)

def slug(p):
    return re.sub(r"[^a-z0-9]+", "-", str(p.relative_to(root).with_suffix("")).lower()).strip("-")

# thumbnails
thumbs = {}
for p in sorted(root.rglob("*")):
    if p.suffix.lower() in (".png", ".jpg"):
        im = Image.open(p).convert("RGB"); im.thumbnail((360, 640)); s = slug(p)
        im.save(app/"t"/f"{s}.jpg", quality=78); thumbs[str(p.relative_to(root))] = f"t/{s}.jpg"
    elif p.suffix == ".mp4":
        d = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(p)]))
        s = slug(p); out = app/"t"/f"{s}.jpg"
        subprocess.run(["ffmpeg","-v","error","-y","-nostdin","-ss",str(d*0.35),"-i",str(p),"-frames:v","1","-vf","scale=270:-2","-q:v","5",str(out)])
        thumbs[str(p.relative_to(root))] = f"t/{s}.jpg"

# clean backgrounds: (id, file, time, description)
BG = [
 ("surf-onda", "Surf Pro/video/surf e jiujitsu.mp4", 0.3, "surfista na onda, mar cinza"),
 ("surf-tubo", "Surf Pro/video/Surf e jiujitsu 2.mp4", 3.6, "surfista fazendo manobra na espuma"),
 ("tatame-queda", "Surf Pro/video/bonfante2.mp4", 11.4, "queda de judô/jiu-jitsu no tatame, kimono azul e branco"),
 ("tatame-pegada", "Surf Pro/video/surf pro fabrica 2.mp4", 6.8, "dois atletas em pegada no tatame da academia"),
 ("atleta-azul-caminhando", "Surf Pro/video/Surf e jiujitsu 2.mp4", 8.2, "atleta caminhando de kimono azul faixa preta, close tronco"),
 ("modelo-azul", "Surf Pro/video/qualcor.mp4", 0.4, "atleta em pé de kimono azul na academia"),
 ("modelo-branco", "Surf Pro/video/qualcor.mp4", 1.8, "atleta em pé de kimono branco na academia"),
 ("modelo-preto", "Surf Pro/video/qualcor.mp4", 3.6, "atleta em pé de kimono preto na academia"),
 ("treino-azul", "Surf Pro/video/qualcor.mp4", 4.8, "atleta de kimono azul montado no treino"),
 ("fabrica-galpao", "Surf Pro/video/surf pro fabrica 2.mp4", 1.2, "galpão da fábrica com costureiras"),
 ("fabrica-costura", "Surf Pro/video/surf pro fabrica 2.mp4", 5.6, "mãos costurando na máquina"),
 ("fabrica-linhas", "Surf Pro/video/surf pro fabrica.mp4", 2.6, "carretéis de linha roxa na fábrica"),
 ("close-bordado-azul", "Surf Pro/video/surf pro fabrica.mp4", 4.2, "close do bordado mormaii branco no ombro azul"),
 ("close-tecido", "Surf Pro/video/surf pro detalhes 3.mp4", 1.0, "close da trama do tecido trançado azul"),
 ("costas-logo", "Surf Pro/video/surf pro detalhes 3.mp4", 6.0, "costas do kimono azul com logo Mormaii, fundo escuro"),
 ("rayron-em-pe", "Rayron/Mormaii_06_Rayron_Da_Costura_ao_Tatame (2).mp4", 14.5, "Rayron Gracie em pé de kimono preto, estúdio"),
 ("rayron-rosto", "Rayron/Mormaii_05_Rayron_Mar_e_Tatame.mp4", 24.0, "close do rosto do Rayron Gracie"),
 ("close-bordado-branco", "Surf Pro/video/surf pro fabrica.mp4", 5.0, "close do bordado mormaii preto no kimono branco"),
 ("fabrica-bordadeiras", "Surf Pro/video/surf pro fabrica.mp4", 3.2, "máquinas de bordado industriais com kimonos brancos"),
 ("veterano-perfil", "Geral/Video/Mormaii_Antes_do_Podio.mp4", 0.2, "perfil de atleta veterano careca, kimono azul"),
 ("atleta-mulher", "Geral/Video/Mormaii_Antes_do_Podio.mp4", 3.8, "atleta mulher de rashguard ajustando a faixa"),
 ("medalhas", "Geral/Video/Mormaii_Antes_do_Podio.mp4", 10.2, "atleta sentado com medalhas no peito"),
 ("campeonato", "Geral/Video/Mormaii_Antes_do_Podio.mp4", 8.9, "ginásio de campeonato com público"),
 ("criancas-parque", "Surf Pro/video/SURF PRO INFANTIL.mp4", 10.2, "adolescentes treinando no tatame ao ar livre, kimono preto"),
 ("professor-ugc", "Surf Pro/video/Bonfante1.mp4", 0.5, "professor faixa preta sentado falando para a câmera"),
]
for i, f, t, desc in BG:
    out = app/"bg"/f"{i}.jpg"
    subprocess.run(["ffmpeg","-v","error","-y","-nostdin","-ss",str(t),"-i",str(root/f),"-frames:v","1",
                    "-vf","crop=iw*0.92:iw*1.15:(iw-ow)/2:ih*0.065,scale=600:750","-q:v","4",str(out)])
json.dump({"thumbs": thumbs, "bg": [{"id": i, "desc": d} for i, _, _, d in BG]}, open("/home/claude/work/assets.json","w"), ensure_ascii=False, indent=1)
print(len(thumbs), len(BG))
