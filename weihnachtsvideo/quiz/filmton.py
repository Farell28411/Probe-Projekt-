"""Mischt den Ton für die zusammenhängende Fassung: Film 2 bis 67,0 s + Rückfahrt + i1 i2 i3 + Fahrt in die Tafel.
Aufruf: filmton.py <ton von film 2 (wav)> <klangordner> <clips.json> <ausgabe.wav>"""
import sys,json,subprocess,numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt,fftconvolve
q2,kd,cj,out=sys.argv[1:5]; SR=44100; X,RAUS,REIN=67.0,3.6,2.4; C=[c for c in json.load(open(cj)) if c['id'] in('i1','i2','i3')]
def lade(p):
    b=subprocess.run(['ffmpeg','-v','error','-i',p,'-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True,check=True).stdout; return np.frombuffer(b,np.float32).reshape(-1,2).astype(float)
D=X+RAUS+sum(c['n'] for c in C)/25+REIN; N=int(D*SR); mus=np.zeros((N,2)); vo=np.zeros((N,2)); act=np.zeros(N)
def leg(z,x,t,g=1.):
    a=int(t*SR); e=min(N,a+len(x)); z[a:e]+=x[:e-a]*g
def blende(x,ein=0,aus=0):
    x=x.copy(); k=int(ein*SR); m=int(aus*SR)
    if k: x[:k]*=np.linspace(0,1,k)[:,None]
    if m: x[-m:]*=np.linspace(1,0,m)[:,None]
    return x
film=lade(q2)[:int(70*SR)]; leg(vo,film,0)                       # läuft mit eigener Ausblende bis 70 s weiter
appl=lade(kd+'/applaus.mp3'); einz=lade(kd+'/einzug.mp3'); T=X+RAUS
for t,g in((67.4,.30),(69.0,.42)): leg(mus,blende(appl,.5,.8),t,g)
leg(mus,einz,T,.60); leg(mus,appl,T,.45)                          # Pegel wie im Spiel (Effektkanal .75 x .8 bzw. .6)
t=T
for c in C:
    s=lade(f"{kd}/s_{c['id']}.mp3"); leg(vo,s,t+c['lead']); a=int((t+c['lead']-.1)*SR); act[a:a+len(s)]=1; t+=c['n']/25
# Fahrt in die Tafel: leiser Applaus, Rauschen im Vorbeiflug, aufsteigende Glöckchen
leg(mus,blende(appl,.3,.9),t-.15,.62); r=np.random.default_rng(4); w=sosfilt(butter(2,(700,5200),'band',fs=SR,output='sos'),r.normal(size=(int(1.7*SR),2)),axis=0)*np.hanning(int(1.7*SR))[:,None]; leg(mus,w/np.abs(w).max(),t+.35,.13)
for i,f in enumerate((1046.5,1174.7,1318.5,1568,1760,2093,2349.3,2637)):
    u=np.arange(int(1.1*SR))/SR; y=(np.sin(2*np.pi*f*u)+.35*np.sin(2*np.pi*2.76*f*u)*np.exp(-9*u))*np.exp(-4.2*u)*np.minimum(1,u/.004); p=.35+.3*i/7; leg(mus,np.stack([y*np.sqrt(1-p),y*np.sqrt(p)],1),t+.95+i*.10,.065)
k=int(.25*SR); d=np.clip(fftconvolve(act,np.hanning(k)/np.hanning(k).sum(),'same'),0,1)[:,None]; mix=mus*(1-.72*d)+vo; m=int(.35*SR); mix[-m:]*=np.linspace(1,0,m)[:,None]
pk=np.abs(mix).max(); mix=np.where(np.abs(mix)>.8,np.sign(mix)*(.8+.18*np.tanh((np.abs(mix)-.8)/.18)),mix); sf.write(out,mix,SR,subtype='PCM_16')
print('Dauer %.2f s, Spitze %.2f'%(D,pk)); L=lambda a,b:20*np.log10(np.sqrt((mix[int(a*SR):int(b*SR)]**2).mean())+1e-9)
for n,a,b in(('Moderation Film 2',57,59),('Fanfare',62,66),('Rückfahrt Anfang',67,68.5),('Rückfahrt Ende',69,70.6),('i1 Stimme',T+.5,T+4.5),('i2 Stimme',T+5.7,T+10),('i3 Stimme',T+11,T+16.5),('in die Tafel',D-2.3,D-.4)): print(f'{n:18} {L(a,b):6.1f} dB')
