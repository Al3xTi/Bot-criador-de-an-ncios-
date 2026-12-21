import subprocess, sys, json
from PIL import Image
v=sys.argv[1]; ts=[float(x) for x in sys.argv[2].split(",")]
W=270;H=480; g=Image.new("RGB",(W*len(ts),H))
for i,t in enumerate(ts):
    subprocess.run(["ffmpeg","-v","error","-y","-nostdin","-ss",str(t),"-i",v,"-frames:v","1","-vf",f"scale={W}:{H}","/tmp/c.jpg"])
    g.paste(Image.open("/tmp/c.jpg"),(i*W,0))
g.save(sys.argv[3])
