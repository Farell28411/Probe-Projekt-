"""Kodiert die Filme der zusammenhängenden Fassung. Aufruf: filme.py <arbeitsordner mit Bildern und Ton> <clips.json> <ausgabeordner> <höhe> <crf>
Erwartet je einen Ordner mit fortlaufenden Bildern: k_film1, k_warten, k_film2 sowie ton1.wav und ton2.wav."""
import sys,json,os,subprocess,shutil
from concurrent.futures import ThreadPoolExecutor
S,cj,out,h,crf=sys.argv[1:6]; os.makedirs(out,exist_ok=True); X,RAUS=67.0,3.6; C=[c for c in json.load(open(cj)) if c['id'] in('i1','i2','i3')]
texte=[];t=X+RAUS
for c in C: texte.append(dict(von=round(t+.05,2),bis=round(t+c['n']/25-.05,2),who=c['who'],text=c['text'])); t+=c['n']/25
json.dump(dict(sprung=X,texte=texte),open(out+'/kino.json','w'),ensure_ascii=False)
def mach(a):
    n,ton,extra=a; o=f'{out}/{n}.mp4'
    subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate','25','-i',f'{S}/k_{n}/%05d.jpg',*(['-i',f'{S}/{ton}'] if ton else []),'-vf',f'scale=-2:{h}:flags=lanczos,format=yuv420p','-c:v','libx264','-preset','slow','-crf',crf,'-profile:v','high','-level','4.0','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',*extra,*(['-c:a','aac','-b:a','128k','-af','apad','-shortest'] if ton else ['-an']),'-movflags','+faststart','-threads','2',o],check=True)
with ThreadPoolExecutor(2) as p: list(p.map(mach,[('film1','ton1.wav',[]),('film2','ton2.wav',['-force_key_frames',f'{X},{X+RAUS},{t}']),('warten',None,[])]))
subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'{S}/k_warten/00000.jpg','-vf',f'scale=-2:{h}','-q:v','4',out+'/warten.jpg'],check=True)
for n in('film1','film2','warten'): print(n,'%.1f MB'%(os.path.getsize(f'{out}/{n}.mp4')/1e6))
