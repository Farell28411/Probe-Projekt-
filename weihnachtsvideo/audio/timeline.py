"""Zeitplan + Lippenbewegung: liest die eingesprochenen Zeilen und schreibt src/timeline.json. Aufruf: timeline.py <wav-ordner> [script.json] [timeline.json]"""
import json,sys,os,numpy as np,soundfile as sf
here=os.path.dirname(os.path.abspath(__file__)); A=sys.argv[1:]+[None]*2; S=json.load(open(here+'/'+(A[1] or 'script.json'))); d=A[0]
START={'d1':48.3,'v1':53.8,'d2':59.45,'v2':63.3,'v2n':71.2,'d3':83.0,'d3n':87.8,'v3':98.4,'v3n':103.8,'d4':110.6,'v4':118.0,'d5':123.1,'v5':126.9}
out=[]
for l in S:
    x,sr=sf.read(f"{d}/{l['id']}.wav"); n=int(sr*.04); hop=int(sr/50); w=np.hanning(n); fr=np.fft.rfftfreq(n,1/sr); o=[];wd=[]
    for i in range(0,len(x),hop):
        s=x[i:i+n]; s=np.pad(s,(0,n-len(s)))*w; m=np.abs(np.fft.rfft(s))**2; lo=m[(fr>250)&(fr<1100)].sum(); hi=m[(fr>1700)&(fr<3300)].sum(); sib=m[fr>4500].sum(); a=np.sqrt(lo+.5*hi)
        o.append(a*(.35 if sib>1.5*(lo+hi) else 1)); wd.append(hi/(lo+hi+1e-6))
    o=np.array(o); o=np.clip(o/np.percentile(o,92),0,1)**.8; k=np.array([.25,.5,.25]); o=np.convolve(o,k,'same'); wd=np.convolve(np.clip(np.array(wd)*3,0,1),[.2,.2,.2,.2,.2],'same')
    out.append(dict(id=l['id'],who=l['who'],t=l['t'] if 't' in l else START[l['id']],d=round(len(x)/sr,3),text=l.get('show',l['text'] if isinstance(l['text'],str) else ''),o=[round(float(v),2) for v in o],w=[round(float(v),2) for v in wd]))
for a,b in zip(out,out[1:]):
    print(a['id'],a['t'],round(a['t']+a['d'],2),'-> Pause',round(b['t']-a['t']-a['d'],2))
json.dump(out,open(here+'/../src/'+(A[2] or 'timeline.json'),'w'),ensure_ascii=False,separators=(',',':'))
