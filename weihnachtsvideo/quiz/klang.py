"""Musik, Applaus und Stimmen für das Quiz als kleine MP3-Dateien. Nutzt die Instrumente aus audio/music.py.
Aufruf: klang.py <wav-ordner der sprache> <arbeitsordner> <ausgabeordner>"""
import sys,os,re,json,subprocess,numpy as np,soundfile as sf
here=os.path.dirname(os.path.abspath(__file__)); vox,wd,out=sys.argv[1:4]; os.makedirs(out,exist_ok=True)
src=open(here+'/../audio/music.py').read(); a=src.index('# ---------- Mischung ----------'); b=src.index('bp=lambda'); c=src.index('if FILM==1:\n    main='); d=src.index('# Applaus: viele'); e=src.index('if FILM==1:\n    ap(')
sys.argv=['music.py',vox,wd,wd+'/x.wav','2']; __file__=here+'/../audio/music.py'
exec(src[:a]+src[b:c]+src[d:e])     # nur die Bausteine, nicht die Filmmischung
LV={}
def mp3(name,x,rms=None,peak=.89,br='96k',fo=.0,fi=0):
    if x.ndim==1: x=np.stack([x,x],1)
    x=x.copy()
    if rms: x*=rms/np.sqrt((x**2).mean()+1e-12)
    m=np.abs(x).max(); 
    if m>peak: x=np.tanh(x/m*1.6)/np.tanh(1.6)*peak
    if fo: k=min(len(x),int(fo*SR)); x[-k:]*=np.linspace(1,0,k)[:,None]**1.4
    if fi: k=int(fi*SR); x[:k]*=np.linspace(0,1,k)[:,None]
    sf.write(f'{wd}/{name}.wav',x,SR); subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'{wd}/{name}.wav','-c:a','libmp3lame','-b:a',br,f'{out}/{name}.mp3'],check=True); LV[name]=round(len(x)/SR,2)
sec=lambda x,a,b:x[int(a*SR):int(b*SR)]
def denk():  # Fragen-Schleife: 32 Schläge bei 112, dreimal hintereinander, die mittlere wird geschleift
    s=Song(); setup(s); s.prog(3,48,80,50,90); s.prog(12,45,112,64,70); s.prog(13,11,84,76,80); ch=['Dm','Dm','Bb','Bb','Gm7','Gm7','A7','A7','Dm','F','Bb','Gm7','Gm7','A7','Dm','A7']
    m=[(2,74),(2.5,77),(3,81),(6,70),(6.5,74),(7,77),(10,70),(10.5,74),(11,79),(14,69),(14.5,73),(15,76),(18,74),(18.5,77),(19,81),(20.5,82),(22,86),(24.5,82),(25,79),(26.5,73),(27,76),(28,74),(29,69),(30,73),(31,76)]
    for r0 in range(3):
        o=r0*32
        for k,x in enumerate(ch):
            r,q=chord(x); b=o+k*2; s.n(12,b,36+r if r<8 else 24+r,.4,96); s.n(1,b,36+r if r<8 else 24+r,.5,58)
            for i in range(4): s.n(12,b+i*.5,48+(r+q[i%len(q)])%12,.2,78 if i==0 else 56); s.n(9,b+i*.5,83,.1,40 if i%2==0 else 24)
            s.n(9,b+1,37,.1,44)
            for y in q: s.n(3,b,60+(r+y)%12,2,38)
        for b,p in m: s.n(13,o+b,p,.5,70); s.n(4,o+b,p+12,.5,44)
    return s.render('denk',112)
L=32*60/112; x=denk(); mp3('denk',sec(x,L-1.0,2*L+1.5),.060,br='80k')        # Schleife liegt zwischen 1,0 s und 1,0 s + L
def wirbel():
    s=Song(); setup(s)
    for i in range(26): s.n(9,i*.125,38,.1,34+i*2.4); s.n(11,i*.125,41,.2,30+i*1.8)
    for i in range(6): s.n(3,i*.5,62+i,.5,50+i*8); s.n(3,i*.5,65+i,.5,46+i*8)
    return s.render('wirbel',140)
mp3('wirbel',sec(wirbel(),0,1.55),.10,fo=.18)
def richtig():
    s=Song(); setup(s); [s.n(5,i*.33,p,.3,112) for i,p in enumerate([65,69,72])]; [s.n(4,i*.33,p+12,.5,96) for i,p in enumerate([65,69,72])]; stab(s,1,'F6',.8,118); [s.n(10,1+i*.08,p,1.5,96) for i,p in enumerate([65,69,72,77,81,84,89])]; [s.n(4,1+i*.1,p,1.5,96) for i,p in enumerate([77,81,84,89])]; return s.render('richtig',150)
mp3('richtig',sec(richtig(),0,2.3),.12,fo=1.0)
def falsch():
    s=Song(); setup(s)
    for i,(p,dd) in enumerate([(58,.7),(57,.7),(56,.7),(55,2.0)]): s.n(8,i*.75,p,dd,108); s.n(8,i*.75,p-3,dd,88); s.n(1,i*.75,p-24,dd*.6,80)
    s.n(9,2.25,49,1,60); return s.render('falsch',118)
mp3('falsch',sec(falsch(),0,2.5),.095,fo=.7)
def fanf():
    s=Song(); setup(s); [s.n(9,i*.125,38,.1,40+i*6) for i in range(12)]; stab(s,1.5,'F',.4,112); stab(s,2,'F',.3,104); stab(s,2.5,'Bb',.4,112); stab(s,3,'C7',.4,114); stab(s,4,'F6',2,122); [s.n(4,4+i*.1,p,2,96) for i,p in enumerate([77,81,84,89])]; return s.render('fanf',126)
mp3('halbzeit',sec(fanf(),0,3.9),.12,fo=1.2)
def spann():
    s=Song(); setup(s)
    for i in range(80): s.n(9,i*.125,38,.1,26+abs((i%32)-16)*1.6+i*.35); s.n(11,i*.125,41,.2,24+i*.5)
    for k,c0 in enumerate(['Dm','Bb','Gm7','A7','A7']):
        r,q=chord(c0); [ (s.n(3,k*2,60+(r+y)%12,2,52+k*9)) for y in q]
    return s.render('spann',122)
mp3('spannung',sec(spann(),0,4.9),.095,fo=.25)
def kroen():  # feierliche Krönung, geht in das Showthema über
    s=Song(); setup(s)
    for i in range(16): s.n(11,i*.25,41,.3,60+i*3); s.n(9,i*.25,38,.1,40+i*3)
    f=[(0,'F'),(1.5,'F'),(2,'Bb'),(3,'C'),(4,'F'),(6,'Dm'),(7,'Bb'),(8,'C'),(10,'C7')]
    for b,x in f: stab(s,b,x,.9 if b not in(4,8) else 1.8,112)
    for b,p,dd in [(0,77,1.4),(1.5,77,.4),(2,82,1),(3,79,1),(4,84,2),(6,81,1),(7,82,1),(8,84,2),(10,82,.9),(11,79,.9)]: s.n(5,b,p,dd,116); s.n(2,b,p-12,dd,104)
    o=12; stab(s,o,'F6',.5,122); drums(s,o,8,1); comp(s,o,A8,1); mel(s,2,o,M1,102); mel(s,4,o,M1,66,12); mel(s,6,o,M1,72,-12); stab(s,o+32,'F6',2.5,124); [s.n(10,o+32+i*.08,p,2,96) for i,p in enumerate([65,69,72,77,81,84,89])]; return s.render('kroen')
x=kroen(); mp3('kroenung',sec(x,0,24.5),.115,fo=1.5)
def trost():
    s=Song(); setup(s); ch=['F6','Dm7','Gm7','C7','F6','F7','Bb6','C7']; comp(s,0,ch,.7); mel(s,4,0,M1[:22],72); mel(s,3,0,M1[:22],60); stab(s,16,'F6',2,84); return s.render('trost',104)
mp3('trost',sec(trost(),0,11.6),.085,fo=1.5)
def einzug(): 
    s=Song(); setup(s); drums(s,0,4,.95); comp(s,0,A8[:8],.95); mel(s,2,0,M1[:22],98); mel(s,4,0,M1[:22],62,12); stab(s,16,'F6',2,116); return s.render('einzug')
mp3('einzug',sec(einzug(),0,10.2),.10,fo=1.4)
rv=lambda x,w:rev(x,w)
mp3('applaus',rv(norm(applause(3.4,130,rise=.15,fall=1.8),.07),.35)+rv(np.pad(norm(cheer(2.2,18),.03),((0,int(3.4*SR)-int(2.2*SR)),(0,0))),.5),.075,fo=.5)
mp3('jubel',rv(norm(applause(8.5,190,rise=.2,fall=3.2),.08),.35)+rv(np.pad(norm(cheer(5.5,60),.06),((0,int(8.5*SR)-int(5.5*SR)),(0,0))),.5),.10,fo=1.0)
t=np.arange(int(.5*SR))/SR; mp3('tipp',.35*np.sin(2*np.pi*1318*t)*np.exp(-t/.05)+.22*np.sin(2*np.pi*1976*t)*np.exp(-t/.09),br='64k')
for l in json.load(open(here+'/../src/timeline_quiz.json')):
    x,sr=sf.read(f"{vox}/{l['id']}.wav"); x=resample_poly(x,SR,sr) if SR%sr else resample_poly(x,SR//sr,1); x=sosfilt(butter(2,85,'high',fs=SR,output='sos'),x); x=x+.35*sosfilt(bp(2200,5500),x)
    e=np.sqrt(np.convolve(x**2,np.ones(882)/882,'same'))+1e-4; x=x*(np.maximum(e,.03)/.12)**-.35; x=x/np.sqrt((x[np.abs(x)>.02]**2).mean())*.17; y=np.stack([x,x],1)*1.15; y=np.concatenate([y,np.zeros((int(.35*SR),2))]); y=y+.08*np.stack([fftconvolve(y[:,i],ir[:,i])[:len(y)] for i in (0,1)],1)
    m=y.mean(1); m=np.tanh(m/max(1e-9,np.abs(m).max())*1.5)/np.tanh(1.5)*.9; sf.write(f"{wd}/v.wav",m,SR); subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'{wd}/v.wav','-ar','24000','-ac','1','-c:a','libmp3lame','-b:a','48k',f"{out}/s_{l['id']}.mp3"],check=True)
json.dump(dict(schleife=[1.0,1.0+L],dauer=LV),open(out+'/klang.json','w')); print(LV)
