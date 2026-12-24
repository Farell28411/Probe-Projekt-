"""Macht aus den gerenderten Einzelbildern je Szene ein kleines Video.
Aufruf: clips.py <clips.json> <bilderordner> <ausgabeordner> <mp4|webm> [nur-diese,ids]   (vorhandene Dateien werden übersprungen)"""
import sys,json,os,subprocess
from concurrent.futures import ThreadPoolExecutor
cj,fd,out,ext=sys.argv[1:5]; nur=sys.argv[5].split(',') if len(sys.argv)>5 else None; os.makedirs(out,exist_ok=True); C=json.load(open(cj))
def mach(c):
    o=f"{out}/{c['id']}.{ext}"; a=round(c['start']*25)
    if nur and c['id'] not in nur or os.path.exists(o): return
    if any(not os.path.exists(f'{fd}/{a+i:05d}.jpg') for i in range(c['n'])): return c['id']
    gross=c['id'] in('k2','k3','kz')
    v=['-vf','scale=1024:576' if not gross else 'null','-c:v','libx264','-preset','slow','-crf','27' if gross else '30','-pix_fmt','yuv420p','-movflags','+faststart'] if ext=='mp4' else ['-vf','scale=640:360','-c:v','libvpx','-b:v','900k','-deadline','realtime','-cpu-used','8']
    t=f'{out}/_{c["id"]}.{ext}'; subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate','25','-start_number',str(a),'-i',fd+'/%05d.jpg','-frames:v',str(c['n']),*v,'-an','-threads','2',t],check=True); os.replace(t,o)
with ThreadPoolExecutor(2) as p: fehlt=[x for x in p.map(mach,C) if x]
F=[f for f in os.listdir(out) if f.endswith(ext) and f[0]!='_']; print(len(F),'Videos, %.1f MB'%(sum(os.path.getsize(out+'/'+f) for f in F)/1e6),'| es fehlen Bilder für:',' '.join(fehlt) or '-')
