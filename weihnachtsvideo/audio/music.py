"""Komponiert die Originalmusik (kein Fremdmaterial) als MIDI, rendert sie mit FluidSynth und mischt Sprache, Applaus und Effekte.
Aufruf: music.py <wav-ordner der sprache> <arbeitsordner> <ausgabe.wav> [1|2]   (Nummer des Films)"""
import sys,os,json,subprocess,random,numpy as np,soundfile as sf,mido
from scipy.signal import butter,sosfilt,fftconvolve,resample_poly
vox,wd,outf=sys.argv[1:4]; FILM=int((sys.argv+['1'])[4]) if len(sys.argv)>4 else 1; os.makedirs(wd,exist_ok=True); SR=44100; DUR=142.4 if FILM==1 else 70.0; here=os.path.dirname(os.path.abspath(__file__)); rnd=random.Random(4); rng=np.random.default_rng(5)
SF='/usr/share/sounds/sf2/FluidR3_GM.sf2'; TPB=480; BPM=120
N={'C':0,'Db':1,'D':2,'Eb':3,'E':4,'F':5,'Gb':6,'G':7,'Ab':8,'A':9,'Bb':10,'B':11}
def chord(s):
    r=s[:2] if len(s)>1 and s[1]=='b' else s[0]; q=s[len(r):]; return N[r],{'':[0,4,7],'6':[0,4,7,9],'m':[0,3,7],'m7':[0,3,7,10],'7':[0,4,7,10],'maj7':[0,4,7,11],'dim':[0,3,6,9],'9':[0,4,7,10,14],'m6':[0,3,7,9]}[q]
class Song:
    def __init__(s): s.ev=[]
    def prog(s,ch,p,vol=100,pan=64,rev=60): s.ev+= [(0,0,mido.Message('program_change',channel=ch,program=p)),(0,0,mido.Message('control_change',channel=ch,control=7,value=vol)),(0,0,mido.Message('control_change',channel=ch,control=10,value=pan)),(0,0,mido.Message('control_change',channel=ch,control=91,value=rev))]
    def n(s,ch,b,p,d,v=90):
        b=max(0,b+rnd.uniform(-.008,.008)); v=int(max(1,min(127,v+rnd.uniform(-5,5)))); s.ev+=[(b,2,mido.Message('note_on',channel=ch,note=int(p),velocity=v)),(b+d,1,mido.Message('note_off',channel=ch,note=int(p),velocity=0))]
    def render(s,name,bpm=BPM,gain=.55):
        m=mido.MidiFile(ticks_per_beat=TPB); t=mido.MidiTrack(); m.tracks.append(t); t.append(mido.MetaMessage('set_tempo',tempo=mido.bpm2tempo(bpm))); last=0
        for b,_,msg in sorted(s.ev,key=lambda e:(e[0],e[1])): k=int(round(b*TPB)); t.append(msg.copy(time=max(0,k-last))); last=max(last,k)
        f=f'{wd}/{name}'; m.save(f+'.mid'); subprocess.run(['fluidsynth','-ni','-g',str(gain),'-r',str(SR),'-F',f+'.wav',SF,f+'.mid'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); x,_=sf.read(f+'.wav'); return x
sw=lambda b:int(b)+(.64 if abs(b-int(b)-.5)<.01 else b-int(b))   # Swing
def setup(s):
    s.prog(0,0,88,54); s.prog(1,32,112,64,30); s.prog(2,61,98,80,60); s.prog(3,48,80,50,90); s.prog(4,9,96,70,90); s.prog(5,56,100,84,60); s.prog(6,66,92,44,60); s.prog(7,14,90,60,100); s.prog(8,57,88,40,60); s.prog(10,46,84,58,90); s.prog(11,47,110,64,80)
def drums(s,b0,bars,lvl=1,fill=True):
    for k in range(bars):
        b=b0+k*4
        for i in range(4):
            s.n(9,b+i,51 if lvl>.8 else 42,.2,62*lvl+20); s.n(9,b+i,36,.2,(78 if i%2==0 else 60)*lvl)
            if i%2: s.n(9,b+i+.64,51 if lvl>.8 else 42,.2,48*lvl); s.n(9,b+i,38,.2,92*lvl); s.n(9,b+i,44,.1,60*lvl)
        for i in range(8): s.n(9,sw(b+i*.5),83 if i%2==0 else 83,.2,(74 if i%2==0 else 44)*lvl)   # Schellen
        if fill and k%4==3:
            for i,(x,p) in enumerate([(2.64,38),(3,45),(3.33,43),(3.64,41)]): s.n(9,b+x,p,.2,92*lvl)
def comp(s,b0,ch,lvl=1,strings=True):
    prev=None
    for k,c in enumerate(ch):
        r,q=chord(c); b=b0+k*2; nr=chord(ch[(k+1)%len(ch)])[0]; base=36+r if r<8 else 24+r; s.n(1,b,base,.9,100*lvl); nx=36+nr if nr<8 else 24+nr; s.n(1,b+1,base+(7 if base<43 else -5) if nr==r else nx+(1 if rnd.random()<.5 else -1),.9,92*lvl)
        v=[60+((r+i)%12) for i in q]; v=[x-12 if x>70 else x for x in v]
        for x in v: s.n(0,sw(b+.5),x,.25,62*lvl); s.n(0,b+1,x,.3,50*lvl)
        if strings:
            for x in v: s.n(3,b,x+12,1.95,54*lvl)
def mel(s,ch,b0,notes,vel=96,oct=0,harm=None):
    b=b0
    for p,d in notes:
        if p is not None:
            bb=sw(b); s.n(ch,bb,p+oct,max(.12,(sw(b+d)-bb)*.88),vel)
            if harm: [s.n(ch,bb,p+oct+h,max(.12,(sw(b+d)-bb)*.88),vel-14) for h in harm]
        b+=d
def stab(s,b,c,d=.3,v=112):
    r,q=chord(c)
    for x in q: s.n(2,b,60+(r+x)%12,d,v); s.n(5,b,72+(r+x)%12,d,v-8)
    s.n(8,b,48+r%12,d,v); s.n(1,b,36+r%12,d,v); s.n(9,b,49,1.5,v-10); s.n(9,b,36,.2,v)
A8=['F6','D7','Gm7','C7','F6','F7','Bb6','Bbm6','F6','D7','Gm7','C7','F6','Dm7','Gm7','C7']
# eigene Melodie (F-Dur, 8 Takte)
M1=[(72,.5),(69,.5),(72,1),(74,.5),(72,.5),(69,1),(70,.5),(74,.5),(77,1),(76,.5),(74,.5),(72,1),(77,1.5),(76,.5),(75,1),(72,1),(74,.5),(77,.5),(79,1),(77,.5),(73,.5),(74,1),(72,.5),(69,.5),(72,1),(74,.5),(72,.5),(69,1),(70,.5),(72,.5),(74,.5),(76,.5),(79,1),(76,1),(77,1),(None,.5),(74,.5),(77,1),(74,1),(79,.5),(77,.5),(76,.5),(74,.5),(76,2)]
M2=[(77,1.5),(74,.5),(70,2),(76,1.5),(72,.5),(69,2),(74,.5),(75,.5),(76,.5),(79,.5),(82,1),(79,1),(81,3),(None,1)]
def main_song():
    s=Song(); setup(s)
    # 0–32 Schläge: Flug – Glockenspiel, Harfe, Streicher, Aufbau
    pad=['F','F','Dm','Dm','Bb','Bb','C7','C7','F','A7','Dm','F7','Bb','Gm7','C7','C7']
    for k,c in enumerate(pad):
        r,q=chord(c); b=k*2
        for x in q: s.n(3,b,60+(r+x)%12,2.05,54+k*2.2); s.n(3,b,48+(r+x)%12,2.05,44+k*2)
        s.n(1,b,36+r if r<8 else 24+r,1.8,60+k*2)
        ar=[60+r+x for x in q]+[72+r+q[0]]
        for i in range(4): s.n(10,b+i*.5,ar[i%len(ar)]+(12 if k>=8 else 0),.6,62+k)
        if k>=4:
            for i in range(4): s.n(9,b+i*.5,83,.2,(34+k*2.4) if i%2==0 else 26+k)
        if k>=8:
            s.n(9,b,36,.2,60+k*2); s.n(9,b+1,38,.2,30+k*3)
    mel(s,4,0,[(None,4),(84,1),(81,1),(84,2),(82,1),(86,1),(89,2),(88,2),(84,2)],82); mel(s,4,16,[(84,1),(86,1),(88,1),(85,1),(86,2),(84,1),(81,1),(82,1),(86,1),(89,1),(91,1),(88,2),(91,1),(94,1)],92); mel(s,3,16,[(72,2),(73,2),(74,2),(75,2),(77,2),(79,2),(82,2),(84,2)],90)
    for i in range(16): s.n(9,30+i*.125,38,.1,40+i*5)
    for i in range(8): s.n(11,30+i*.25,41,.3,50+i*8)
    s.n(9,28,55,3,60); 
    # Tanz: 56 Schläge
    o=32; stab(s,o,'F6',.5,122); drums(s,o,14,1); comp(s,o,A8,1); mel(s,2,o,M1,100); mel(s,4,o,M1,64,12); mel(s,6,o,M1,70,-12)          # 8 Takte = 16 Schl. je 4 Takte
    for b,c in [(6.64,'C7'),(14.64,'F6'),(15.33,'F6')]: stab(s,o+b,c,.2,104)
    # Teil B (Paartanz) ab Schlag 32: Streicher/Sax lyrisch
    B=['Bb6','Bb6','F6','F6','Gm7','C7','F6','F7']; comp(s,o+32,B,.92); mel(s,3,o+32,M2,112,0,[-4]); mel(s,6,o+32,M2,96,-12); 
    for i in range(16): s.n(10,o+32+i,[82,77,74,70,81,77,72,69,82,79,76,72,81,77,75,72][i],.6,72)
    # Finale: 8 Schläge, eine Terz-Rückung nach G
    C=['G6','E7','Am7','D7']; comp(s,o+48,C,1.05); f=[(74,.5),(71,.5),(74,1),(76,.5),(74,.5),(71,1),(72,.5),(74,.5),(76,.5),(78,.5),(81,1),(78,1)]; mel(s,5,o+48,f,112,0,[-5]); mel(s,2,o+48,f,108,-12); mel(s,4,o+48,f,84,12)
    for i in range(12): s.n(9,o+54.5+i*.125,38,.1,60+i*5)
    stab(s,o+56,'G6',3.2,124); s.n(9,o+56,57,3,120); s.n(11,o+56,43,1,120); s.n(11,o+56,31,1,120)
    for i,p in enumerate([67,71,74,79,83,86,91]): s.n(10,o+56+i*.09,p,2.5,100); s.n(4,o+56+i*.09,p+12,2,80)
    return s.render('main')
def bed(name,beats,style,bpm):
    """Einzugsmusik je Jurymitglied"""
    s=Song(); setup(s); n=beats//2
    if style=='jorge':   # Latin-Cha-Cha mit Schellen
        c=['Am7','D7','G','E7']; s.prog(0,0,100,54)
        for k in range(n):
            r,q=chord(c[k//2%4]); b=k*2; v=[60+(r+x)%12 for x in q]
            for t in (0,.75,1.5): [s.n(0,b+t,x,.2,86) for x in v]+[s.n(0,b+t,x+12,.2,76) for x in v]
            s.n(1,b,36+r if r<8 else 24+r,.6,108); s.n(1,b+.75,43+r if r<5 else 31+r,.4,94); s.n(1,b+1.5,36+r if r<8 else 24+r,.4,98)
            for i in range(4): s.n(9,b+i*.5,70,.1,70 if i%2==0 else 50); s.n(9,b+i*.5,83,.1,60 if i%2==0 else 36)
            s.n(9,b,56,.1,84); s.n(9,b+1,56,.1,70); s.n(9,b,36,.1,96); s.n(9,b+1.5,63,.1,86); s.n(9,b+1.75,64,.1,86); s.n(9,b+1,62,.1,80)
        m=[(76,.75),(76,.75),(74,.5),(72,.75),(74,.75),(76,.5),(78,1.5),(76,.25),(74,.25),(72,2),(74,.75),(74,.75),(72,.5),(71,.75),(72,.75),(74,.5),(76,1.5),(80,.5),(76,2)]; [ (s.n(5,b,p,d*.8,104),s.n(5,b,p-3 if p in(72,76,80) else p-4,d*.8,88)) for b,p,d in _seq(m,2)]
    if style=='motsi':   # Gospel-Swing
        c=['C6','C7','F6','F6','C6','G7','C6','G7']; drums(s,0,beats//4,1.05); comp(s,0,[c[i%8] for i in range(n)],1.08,False)
        m=[(None,.5),(67,.5),(72,.5),(76,.5),(79,1),(76,1),(81,1),(79,.5),(76,.5),(81,1.5),(None,.5),(79,.5),(76,.5),(72,.5),(74,.5),(76,1),(74,1),(72,1.5),(67,.5),(72,.5),(76,.5),(79,1)]; mel(s,6,0,m,112,-12); mel(s,2,0,m,100)
        for k in range(beats): 
            if k%2: s.n(9,k,39,.1,112)
    if style=='llambi':  # strenger Tango-Marsch
        c=['Dm','Dm','A7','A7','Dm','Gm7','A7','Dm']
        for k in range(n):
            r,q=chord(c[k%8]); b=k*2; v=[60+(r+x)%12 for x in q]
            for t in (0,.5,1,1.5): [s.n(3,b+t,x,.2,104 if t in(0,1) else 70) for x in v]; s.n(0,b+t,36+r if r<8 else 24+r,.2,100 if t in(0,1) else 60)
            for t in (0,1): s.n(1,b+t,36+r if r<8 else 24+r,.4,112); s.n(11,b+t,38 if r!=9 else 33,.4,84)
            for i in range(4): s.n(9,b+1.5+i*.125,38,.1,40+i*14)
            s.n(9,b,83,.1,56); s.n(9,b+1,83,.1,46)
        m=[(69,.75),(68,.25),(69,1),(74,.75),(73,.25),(74,1),(76,.75),(74,.25),(73,.5),(74,.5),(69,2),(77,.75),(76,.25),(74,1),(79,.75),(77,.25),(76,1),(73,1),(74,2)]; [s.n(3,b,p+12,d*.8,120) for b,p,d in _seq(m,0)]; [s.n(8,b,p-12,d*.7,96) for b,p,d in _seq(m,0)]
    return s.render(name,bpm)
def _seq(m,b):
    for p,d in m:
        if p is not None: yield b,p,d
        b+=d
def sting(name,c,bpm=120):
    s=Song(); setup(s); r,q=chord(c)
    for i in range(10): s.n(9,i*.1,38,.1,50+i*6)
    stab(s,1,c,1.2,118); [s.n(4,1+i*.1,72+r+x,1,96) for i,x in enumerate(q)]; return s.render(name,bpm)
def outro():
    """Quiz-Spannung unter dem Schwenk, löst sich am Ende auf"""
    s=Song(); setup(s); s.prog(3,48,96,50,90); s.prog(12,45,112,64,70); c=['Dm','Dm','Bb','Bb','Gm7','Gm7','A7','A7','Dm','Dm','Bb','Bb','Gm7','C7']
    for k,x in enumerate(c):
        r,q=chord(x); b=k*2
        for i in range(4): s.n(12,b+i*.5,48+(r+q[i%len(q)])%12,.2,(84 if i==0 else 62)); s.n(9,b+i*.5,83,.1,46 if i%2==0 else 28)
        s.n(12,b,36+r if r<8 else 24+r,.4,94); s.n(9,b+1,37,.1,50)
        for y in q: s.n(3,b,60+(r+y)%12,2,30+k*3)
    m=[(None,.5),(81,.5),(77,.5),(74,.5),(None,2),(None,.5),(82,.5),(77,.5),(74,.5),(None,2),(None,.5),(82,.5),(79,.5),(74,.5),(None,2),(None,.5),(81,.5),(76,.5),(73,.5),(None,2),(None,.5),(81,.5),(77,.5),(74,.5),(86,2),(None,.5),(82,.5),(77,.5),(74,.5),(86,2),(82,1),(86,1),(88,1),(91,1)]; [s.n(4,b,p,d,92) for b,p,d in _seq(m,0)]
    stab(s,28,'F6',2.5,112); [s.n(4,28+i*.1,p,2,100) for i,p in enumerate([77,81,84,89])]; [s.n(10,28+i*.08,p,2,96) for i,p in enumerate([65,69,72,77,81,84])]; return s.render('outro',118)
def walkon():
    """Film 2: Showthema auf dem Weg zur Tanzfläche"""
    s=Song(); setup(s); drums(s,0,6,.95); comp(s,0,A8[:12],.95); mel(s,2,0,M1[:36],98); mel(s,4,0,M1[:36],62,12); mel(s,6,0,M1[:36],70,-12)
    for i in range(12): s.n(9,24.5+i*.125,38,.1,50+i*5)
    s.n(1,24,41,.9,96); stab(s,26,'F6',1.6,116); [s.n(4,26+i*.1,p,2,92) for i,p in enumerate([77,81,84,89])]; return s.render('walkon')
def suspense(beats):
    """Film 2: leise Erwartung zu Beginn"""
    s=Song(); setup(s); s.prog(12,45,108,64,70); c=['Dm','Bb','Gm7','A7']
    for k in range(beats//2):
        r,q=chord(c[k%4]); b=k*2
        for i in range(4): s.n(12,b+i*.5,48+(r+q[i%len(q)])%12,.2,80 if i==0 else 60); s.n(9,b+i*.5,83,.1,40 if i%2==0 else 24)
        for y in q: s.n(3,b,60+(r+y)%12,2,44)
    return s.render('suspense',118)
def rimshot():
    s=Song(); setup(s); s.n(9,0,38,.1,108); s.n(9,.33,45,.1,112); s.n(9,.75,49,1.2,112); s.n(9,.75,36,.2,112); return s.render('rim',126)
def quiz():
    """Film 2: Trommelwirbel, Fanfare und kurze Quiz-Erkennungsmelodie"""
    s=Song(); setup(s)
    for i in range(64): s.n(9,i*.125,38,.1,26+i*1.3)
    for i in range(32): s.n(11,i*.25,41 if i<16 else 43,.3,40+i*2.2)
    for k,x in enumerate(['Dm','Bb','Gm7','C7']):
        r,q=chord(x)
        for y in q: s.n(3,k*2,60+(r+y)%12,2.05,56+k*14); s.n(3,k*2,72+(r+y)%12,2.05,40+k*14)
    [s.n(10,6+i*.125,p,.5,64+i*3) for i,p in enumerate([60,64,67,70,72,76,79,82,84,88,91,94,96,100,103,106])]
    o=8; stab(s,o,'F6',.6,124); s.n(9,o,57,3,116); s.n(11,o,41,1,120); drums(s,o,3,.95); comp(s,o,['F6','D7','Gm7','C7','F6','D7'],.95)
    f=[(None,1),(77,.5),(81,.5),(84,1),(81,.5),(84,.5),(86,1.5),(84,.5),(82,1),(79,1),(77,.5),(81,.5),(84,1),(86,.5),(84,.5),(81,1)]; mel(s,5,o,f,108,0,[-5]); mel(s,2,o,f,100,-12); mel(s,4,o,f,84,12)
    s.n(1,o+12,43,.9,96); s.n(1,o+13,36,.9,96); [s.n(3,o+12,p,1.9,70) for p in (70,74,77,76)]
    for i in range(8): s.n(9,o+13+i*.125,38,.1,60+i*6)
    stab(s,o+14,'F6',2.4,122); [s.n(4,o+14+i*.09,p,2,96) for i,p in enumerate([77,81,84,89,93])]; [s.n(10,o+14+i*.07,p,2,92) for i,p in enumerate([65,69,72,77,81,84,89])]; return s.render('quiz')
# ---------- Mischung ----------
n=int(DUR*SR); mus=np.zeros((n,2)); fx=np.zeros((n,2)); vo=np.zeros((n,2))
def put(dst,x,t,g=1,fi=0,end=None,fo=.5):
    if x.ndim==1: x=np.stack([x,x],1)
    x=x.copy()*g
    if end is not None: L=int((end-t)*SR); x=x[:L]; k=min(len(x),int(fo*SR)); x[-k:]*=np.linspace(1,0,k)[:,None]**1.5
    if fi: k=int(fi*SR); x[:k]*=np.linspace(0,1,k)[:,None]
    a=int(t*SR); L=min(len(x),n-a); dst[a:a+L]+=x[:L]
bp=lambda lo,hi:butter(2,[lo,hi],'band',fs=SR,output='sos')
def norm(x,r=.12): return x*r/np.sqrt((x**2).mean()+1e-12)
if FILM==1:
    main=main_song(); main=norm(main[:int(48*SR)],.135); put(mus,main,0,1,.4,48.0,1.6)
    put(mus,norm(sting('st1','C7'),.10),72.0,.9,0,74.0,.7); put(mus,norm(bed('jorge',36,'jorge',122),.105),73.0,1,.05,83.2,1.2)
    put(mus,norm(sting('st2','G7'),.10),88.85,.9,0,90.6,.7); put(mus,norm(bed('motsi',36,'motsi',126),.10),89.7,1,.05,98.7,1.2)
    put(mus,norm(sting('st3','A7'),.10),104.7,.9,0,106.4,.7); put(mus,norm(bed('llambi',36,'llambi',112),.105),105.5,1,.05,118.0,1.4)
    put(mus,norm(outro(),.10),127.75,1,.3,142.2,.9)
else:
    put(mus,norm(suspense(12),.075),0,1,.3,5.5,.5); put(mus,norm(walkon(),.115),12.0,1,.1,27.0,1.0)
    put(mus,norm(bed('llambi',8,'llambi',112),.09),54.0,1,.02,55.75,.25); put(mus,norm(rimshot(),.10),55.85,1)
    put(mus,norm(quiz(),.105),57.9,1,.3)
# Applaus: viele einzelne Klatscher
def clap_bank():
    B=[]
    for i in range(40):
        L=int(.05*SR); e=np.exp(-np.arange(L)/SR/rng.uniform(.004,.011)); f=rng.uniform(850,2300); B.append(sosfilt(bp(f*.6,min(f*1.8,15000)),rng.normal(size=L)*e)); B[-1]/=np.abs(B[-1]).max()
    return B
BK=clap_bank()
def applause(L,people=110,rate=4.2,rise=.5,fall=1.2,sync=None):
    N0=int(L*SR); y=np.zeros((N0+4000,2))
    for p in range(people):
        t=rng.uniform(0,.3)+rng.exponential(.15); r=rate*rng.uniform(.82,1.2); pan=rng.uniform(.1,.9); g=rng.uniform(.15,1)**1.6; stop=L-rng.uniform(0,fall)
        if sync: t=rng.uniform(0,.02)
        k=0
        while t<stop:
            q=int((t+(rng.normal(0,.018) if sync else rng.normal(0,.012)))*SR); q=max(0,q); b=BK[rng.integers(40)]; y[q:q+len(b),0]+=b*g*np.sqrt(1-pan); y[q:q+len(b),1]+=b*g*np.sqrt(pan); t+=(sync or 1/r)
    y=y[:N0]; k=int(rise*SR); y[:k]*=np.linspace(0,1,k)[:,None]; k=int(fall*SR); y[-k:]*=np.linspace(1,0,k)[:,None]; return y
def cheer(L,voices=26):
    """Jubel: viele leicht verstimmte 'Wuuh'-Stimmen aus Formant-gefiltertem Sägezahn"""
    N0=int(L*SR); y=np.zeros((N0,2)); t=np.arange(N0)/SR
    for v in range(voices):
        st=rng.uniform(0,L*.45); d=rng.uniform(.6,1.5); m=(t>=st)&(t<st+d); u=(t[m]-st)/d; f0=rng.uniform(190,480); f=f0*(1+.35*np.sin(np.pi*u**.8))*(1+.012*np.sin(2*np.pi*5.5*t[m]+v)); ph=np.cumsum(f)/SR; x=2*(ph%1)-1+rng.normal(size=len(u))*.25; F1=rng.uniform(380,720); x=sosfilt(bp(F1*.7,F1*1.4),x)+.5*sosfilt(bp(F1*1.9,F1*2.9),x); x*=np.sin(np.pi*u)**.7; pan=rng.uniform(.1,.9); g=rng.uniform(.3,1); y[m,0]+=x*g*np.sqrt(1-pan); y[m,1]+=x*g*np.sqrt(pan)
    return y
ir=rng.normal(size=(int(1.5*SR),2))*np.exp(-np.arange(int(1.5*SR))/SR/.32)[:,None]; ir=sosfilt(butter(1,5200,'low',fs=SR,output='sos'),ir,axis=0); ir/=np.sqrt((ir**2).sum(0))
rev=lambda x,w:(1-w)*x+w*np.stack([fftconvolve(x[:,i],ir[:,i])[:len(x)] for i in (0,1)],1)
def ap(t,L,g,people=110,ch=0,**k): x=norm(applause(L,people,**k),.07)*g; put(fx,rev(x,.35),t); 
def cz(t,L,g,v=26): put(fx,rev(norm(cheer(L,v),.05)*g,.5),t)
if FILM==1:
    ap(0,16.2,.34,70,sync=1.0,rise=3,fall=.3); ap(16.5,27.4,.30,60,sync=1.0,rise=1,fall=.4); cz(15.9,2.4,.7); cz(31.9,2.2,.45); cz(41.0,2.4,.55)
    ap(43.8,5.3,.80,170,rise=.35,fall=1.6); cz(43.9,3.4,.85,36); ap(52.9,1.4,.4,50,rise=.2,fall=.6); ap(56.3,1.3,.3,45,rise=.2,fall=.6)
    ap(72.7,10.1,.8,130,rise=.5,fall=1.6); cz(72.9,2.8,1.1,32); cz(79.4,2.2,.6); ap(89.3,9.0,.85,130,rise=.5,fall=1.6); cz(89.6,2.8,1.15,34); cz(95.2,2.0,.6); ap(105.2,12.5,.72,120,rise=.5,fall=1.6); cz(105.6,2.0,.5,18); 
else:
    cz(1.4,1.6,.35,10); ap(5.1,1.2,.20,50,rise=.2,fall=.9); ap(7.75,1.6,.30,60,rise=.2,fall=1.0); ap(14.4,11.2,.72,150,rise=.8,fall=1.6); cz(15.2,2.4,.8); cz(20.0,2.2,.6); cz(23.4,1.8,.5)
    ap(33.5,1.3,.36,60,rise=.15,fall=.7); cz(33.5,1.1,.3,10); cz(36.9,1.0,.28,8); ap(40.3,2.8,.85,160,rise=.3,fall=1.1); cz(40.4,2.2,.9,32)
    ap(47.0,.9,.22,30,rise=.1,fall=.5); ap(56.1,1.5,.45,70,rise=.15,fall=.8); cz(56.1,1.0,.3,10); ap(59.4,8.2,.75,150,rise=.8,fall=2.2); cz(61.8,2.8,1.0,34)
def tone(f,d,a=.2): t=np.arange(int(d*SR))/SR; return a*np.sin(2*np.pi*f*t)*np.exp(-t/(d*.25))
for t0 in (.75,1.05,1.3) if FILM==1 else (61.95,62.25,62.5): [put(fx,tone(f*2,1.2,.035),t0+i*.05) for i,f in enumerate((1318,1568,2093,2637))]
air=sosfilt(bp(200,1400),rng.normal(size=(n,2)),axis=0); fx+=air/np.sqrt((air**2).mean())*.0035      # Saalrauschen
w=rng.normal(size=(int(1.4*SR),2))*np.hanning(int(1.4*SR))[:,None]; put(fx,norm(sosfilt(bp(900,5000),w,axis=0),.05),43.6 if FILM==1 else 61.2)
# Sprache
pan={'daniel':.44,'victoria':.56,'nicola':.5}; act=np.zeros(n)
for l in json.load(open(here+'/../src/'+('timeline.json' if FILM==1 else 'timeline2.json'))):
    x,sr=sf.read(f"{vox}/{l['id']}.wav"); x=resample_poly(x,SR,sr) if SR%sr else resample_poly(x,SR//sr,1); x=sosfilt(butter(2,85,'high',fs=SR,output='sos'),x)
    x=x+.35*sosfilt(bp(2200,5500),x); e=np.sqrt(np.convolve(x**2,np.ones(882)/882,'same'))+1e-4; x=x*(np.maximum(e,.03)/.12)**-.35; x=x/np.sqrt((x[np.abs(x)>.02]**2).mean())*.17
    p=pan[l['who']]; y=np.stack([x*np.sqrt(1-p),x*np.sqrt(p)],1)*1.35; y=np.concatenate([y,np.zeros((SR,2))]); y=rev(y,.0)+.10*np.stack([fftconvolve(y[:,i],ir[:,i])[:len(y)] for i in (0,1)],1); put(vo,y,l['t']); a=int((l['t']-.15)*SR); act[a:int((l['t']+l['d']+.2)*SR)]=1
k=int(.25*SR); duck=np.clip(fftconvolve(act,np.hanning(k)/np.hanning(k).sum(),'same'),0,1)[:,None]
mix=mus*(1-.72*duck)+fx*(1-.70*duck)+vo; f=np.ones(n); f[-int(.8*SR):]=np.linspace(1,0,int(.8*SR)); mix*=f[:,None]
pk=np.abs(mix).max(); mix=np.tanh(mix*1.55)/np.tanh(1.55*max(1,pk))*.93 if pk>0 else mix; sf.write(outf,mix,SR,subtype='PCM_16')
rm=lambda x,a,b:20*np.log10(np.sqrt((x[int(a*SR):int(b*SR)]**2).mean())+1e-9)
print('Spitze vor Begrenzung %.2f'%pk); [print(f'{nm:14} {rm(mix,a,b):6.1f} dB') for nm,a,b in [('Flug',2,15),('Tanz',17,43),('Applaus',44.5,47),('Begrüßung',48.5,53),('Jorge',74,79),('Motsi',90.5,95),('Llambi',107,110),('Frage',123.2,126),('Schwenk',129,140)] if FILM==1]
if FILM==2: [print(f'{nm:14} {rm(mix,a,b):6.1f} dB') for nm,a,b in [('Beginn',.5,1.8),('Nicola ruft',2,5),('Begleitung',18.5,25),('Vorstellung',29.5,33),('Daniel',43,51),('Llambi',54,55.7),('Fanfare',62,68),('Schluss',69,70)]]
