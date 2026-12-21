"""Detecta se a cena tem o logo Mormaii no canto superior esquerdo (template matching)."""
import json, numpy as np, cv2
from PIL import Image
import render2 as R2
lg = np.asarray(Image.open("logo_mormaii.png"))[..., 3]  # alpha = forma do logo
def tem_logo(frame):
    g = cv2.cvtColor(frame[:int(.2 * R2.H), :int(.3 * R2.W)], cv2.COLOR_BGR2GRAY)
    best = 0
    for w in range(110, 260, 12):
        t = cv2.resize(lg, (w, int(w * lg.shape[0] / lg.shape[1])))
        if t.shape[0] >= g.shape[0] or t.shape[1] >= g.shape[1]:
            continue
        r = cv2.matchTemplate(g, t, cv2.TM_CCOEFF_NORMED); best = max(best, float(r.max()))
    return best
if __name__ == "__main__":
    cen = json.load(open("cenas.json")); res = {}
    for c in cen:
        fr = R2.ler_frames(c["src"], c["start"] + min(0.3, c["dur"] / 2), 0.04)[0]
        res[c["id"]] = round(tem_logo(fr), 3)
    json.dump(res, open("logo_score.json", "w"), indent=0)
    for k in ["S122", "S121", "S169", "S183", "S002", "S028", "S156", "S157", "S158", "S187", "S182", "S188", "S189", "S143", "S179", "S117", "S138", "S139", "S132", "S159"]:
        print(k, res[k], next(c["src"] for c in cen if c["id"] == k).split("/")[-1])
