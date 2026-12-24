"""Ton fuer "Winterglanz": Sprache (Piper, CC0-Stimmen), eigene Musik, Applaus.
Aufruf: python ton.py <stimmen-ordner> <ausgabe-ordner>
Schreibt ton.wav und zeiten.json (gibt der Regie das Timing vor)."""
import sys, json, subprocess, os
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
V, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
SR = 44100; rng = np.random.default_rng(7)
F, M = 'kerstin', 'thorsten'
TEXT = [
 ('mila',  F, "Guten Abend, meine Damen und Herren! Herzlich willkommen zu Winterglanz, der großen Weihnachts-Tanzgala!"),
 ('jonas', M, "Was für ein Auftakt! Und jetzt begrüßen wir unsere Jury."),
 ('mila',  F, "Er ist schrill, er ist schräg, und er ist unser Paradiesvogel: Valentin Papagallo!"),
 ('jonas', M, "Sie hat Temperament, Lebensfreude und ein riesengroßes Herz: Rosalie Feuerstein!"),
 ('mila',  F, "Und er ist streng, ehrlich, direkt, und durch und durch Perfektionist: Konrad Adlerhorst!"),
 ('jonas', M, "Die Jury sitzt! Und jetzt eine Frage an Sie, liebes Publikum."),
 ('mila',  F, "Wer von Ihnen macht freiwillig bei unserem großen Tanz-Quiz mit?"),
]
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, min(hi, SR*.49)], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)

ps = []
for i, (_, v, t) in enumerate(TEXT):
    p = subprocess.Popen([sys.executable, '-m', 'piper', '-m', f'{V}/{v}-low/de-{v}-low.onnx', '-c', f'{V}/{v}-low/de-{v}-low.onnx.json',
        '--length-scale', '1.04' if v == F else '1.06', '-f', f'{OUT}/s{i}.wav'], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    p.stdin.write(t.encode()); p.stdin.close(); ps.append(p)
for p in ps: assert p.wait() == 0
speech = []
for i in range(len(TEXT)):
    x, sr = sf.read(f'{OUT}/s{i}.wav'); x = resample_poly(x, SR, sr)
    nz = np.where(np.abs(x) > .01)[0]; x = x[max(0, nz[0]-800):nz[-1]+3000]
    x = hp(x, 90); x = x + .5*bp(x, 2500, 6500); x = np.tanh(x/np.abs(x).max()*1.8)*.8
    speech.append(x)
d = [len(x)/SR for x in speech]

# ---------- Zeitplan ----------
T = {}; beat = .5
T['tanz_ende'] = 24.0
T['gruss'] = 24.6; s = [0]*7
s[0] = T['gruss']+1.1; s[1] = s[0]+d[0]+.35
T['j1'] = s[1]+d[1]+.35;  s[2] = T['j1']+.15
T['j2'] = s[2]+d[2]+1.7;  s[3] = T['j2']+.15
T['j3'] = s[3]+d[3]+1.7;  s[4] = T['j3']+.15
T['pult'] = s[4]+d[4]+1.7
T['frage'] = T['pult']+4.6; s[5] = T['frage']+.4; s[6] = s[5]+d[5]+.35
T['publikum'] = s[6]+d[6]+.45; T['ende'] = T['publikum']+10.0
N = int(T['ende']*SR)+1
env = []
for x in speech:
    n = SR//25; m = len(x)//n
    e = np.sqrt((x[:m*n].reshape(m, n)**2).mean(1)); env.append((e/e.max()).round(3).tolist())
json.dump(dict(T=T, sprache=[dict(wer=w, start=a, dauer=b, huelle=e, text=t) for (w, _, t), a, b, e in zip(TEXT, s, d, env)]),
          open(f'{OUT}/zeiten.json', 'w'), indent=1, ensure_ascii=False)

# ---------- Musik (Eigenkomposition) ----------
L = np.zeros(N); R = np.zeros(N)
def add(x, t, g=1, pan=0.):
    i = int(t*SR); x = x[:max(0, N-i)]
    if len(x): L[i:i+len(x)] += x*g*np.sqrt((1-pan)/2); R[i:i+len(x)] += x*g*np.sqrt((1+pan)/2)
def tt(l): return np.arange(int(l*SR))/SR
hz = lambda m: 440*2**((m-69)/12)
def bell(m, l=1.4):
    t = tt(l); f = hz(m); return (np.sin(2*np.pi*f*t)*np.exp(-t*4)+.45*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*8)+.2*np.sin(2*np.pi*f*5.4*t)*np.exp(-t*16))
def brass(m, l):
    t = tt(l); x = 0; f = hz(m)
    for det in (-.004, 0, .005):
        ph = 2*np.pi*f*(1+det)*t+.02*np.sin(2*np.pi*5.2*t)*np.clip(t*4-1, 0, 1)*8
        for h in range(1, 11):
            if f*h < 9000: x = x+np.sin(ph*h)/h*np.clip(t/(.012*h**.7), 0, 1)
    return x*np.minimum(1, t/.015)*np.minimum(1, (l-t)/.06)*(.6+.4*np.exp(-t*7))/3
def strings(ms, l):
    t = tt(l); x = 0
    for m in ms:
        for det in (-.005, .0, .004):
            ph = hz(m)*(1+det)*t+rng.random(); x = x+2*(ph % 1)-1
    return lp(x, 2200)*np.minimum(1, t/.25)*np.minimum(1, (l-t)/.3)/8
def bass(m, l=.48):
    t = tt(l); f = hz(m); return (np.sin(2*np.pi*f*t)+.5*np.sin(4*np.pi*f*t)*np.exp(-t*9)+.2*np.sin(6*np.pi*f*t)*np.exp(-t*14))*np.exp(-t*3.2)*np.minimum(1, t/.006)*np.minimum(1, (l-t)/.03)
def sleigh(): 
    t = tt(.16); return sum(np.sin(2*np.pi*f*t+rng.random()*6) for f in (5100, 6350, 7480, 8900, 10400))*np.exp(-t*30)*.2+hp(rng.normal(size=len(t)), 7000)*np.exp(-t*42)*.2
def kick(): t = tt(.22); return np.sin(2*np.pi*(48*t+5*(1-np.exp(-t*30))))*np.exp(-t*17)
def snare(): t = tt(.2); return bp(rng.normal(size=len(t)), 900, 7000)*np.exp(-t*24)+.5*np.sin(2*np.pi*195*t)*np.exp(-t*30)
def cym(l=2.2): t = tt(l); return hp(rng.normal(size=len(t)), 5000)*np.exp(-t*2.2)*.5
CH = {'F':(41,[65,69,72]), 'Dm':(38,[65,69,74]), 'Bb':(46,[65,70,74]), 'C':(36,[64,67,72]), 'Am':(45,[64,69,72]), 'Gm':(43,[67,70,74]), 'C7':(36,[64,70,72]), 'Db':(37,[65,68,73])}
MEL = [ # (Schlag, Ton, Laenge) pro Zweitakter, eigene Melodie
 [(0,77,1),(1,76,.67),(1.67,74,.33),(2,72,1.5),(4,69,.67),(4.67,72,.33),(5,74,1),(6,70,1.5)],
 [(0,74,.67),(.67,77,.33),(1,79,1),(2.67,81,.33),(3,79,1),(4,76,1),(5,72,.67),(5.67,74,.33),(6,76,1.5)],
 [(0,81,1),(1,79,.67),(1.67,77,.33),(2,74,1.5),(4,77,.67),(4.67,79,.33),(5,82,1),(6,81,1.5)],
 [(0,79,.67),(.67,77,.33),(1,74,1),(2,76,.67),(2.67,79,.33),(3,84,1),(4,82,1),(5,79,.67),(5.67,76,.33),(6,77,1.5)]]
PRG = [['F','Dm','Gm','Bb'], ['Bb','C','Am','C7'], ['F','Dm','Bb','Gm'], ['Gm','C','C7','F']]
def swing(t0, blocks, g=1., full=True):
    for b, k in enumerate(blocks):
        o = t0+b*4
        for j, c in enumerate(PRG[k % 4]):
            root, ch = CH[c]
            walk = [root, ch[0]-24, ch[1]-24, root+(11 if j % 2 else 2)]
            for q in range(2):
                tq = o+(j*2+q)*beat
                add(bass(walk[q if j % 2 == 0 else q+2]+(12 if walk[0] < 38 else 0)), tq, .33*g)
                if full: add(kick(), tq, .32*g); 
                if q: add(snare(), tq, .15*g, .1)
                add(sleigh(), tq, .34*g, -.35); add(sleigh(), tq+beat*.67, .18*g, -.35)
            add(strings([m for m in ch], 1.05), o+j*2*beat, .20*g, .25)
            if full:
                for off in ((.67, .25), (1.67, .25)) if j % 2 else ((0, .5), (1.67, .22)):
                    for z, m in enumerate(ch): add(brass(m-0, off[1]), o+(j*2+off[0])*beat, .13*g, .4-.3*z)
        for (p, m, l) in MEL[k % 4]:
            add(bell(m+12), o+p*beat, .10*g, -.15); 
            if full: add(brass(m, l*beat*.92), o+p*beat, .20*g, -.1)
add(cym(), 0, .3); swing(0, [0, 1, 2, 3, 0, 3]); 
for z, m in enumerate((53, 65, 69, 72, 77, 81)): add(brass(m, .9), 23.5, .17, .5-.2*z)
add(cym(3), 23.5, .5); add(kick(), 23.5, .6)
def stinger(t, k):
    for z, (q, c) in enumerate(((0, 'Db'), (.25, 'C7'), (.5, 'F'))):
        for m in CH[c][1]: add(brass(m, .2 if z < 2 else 1.2), t+q, .13)
    add(cym(), t+.5, .35); add(kick(), t+.5, .4)
    for z, m in enumerate((77, 81, 84, 89)): add(bell(m), t+.5+z*.08+k*.0, .10, -.4+.25*z)
for k, i in enumerate((2, 3, 4)): stinger(s[i]+d[i]+.05, k)
t0 = T['j1']; k = 0
while t0 < T['frage']-4: swing(t0, [k], .27 if t0 < T['pult']-2 else .6, False); t0 += 4; k += 1
swing(T['publikum'], [0, 1, 3], .75)
music = np.stack([L, R], 1)

# ---------- Publikum ----------
L = np.zeros(N); R = np.zeros(N)
claps = []
for _ in range(40):
    n = int(.035*SR); f = rng.uniform(900, 2300); x = bp(rng.normal(size=n), f*.6, f*1.7)*np.exp(-np.arange(n)/SR*rng.uniform(110, 220)); claps.append(x/np.abs(x).max())
def applaus(a, b, g=1., n=90, up=.4, down=1.2):
    for p in range(n):
        t = a+rng.random()*.4; r = rng.uniform(3.6, 5.4); c = claps[rng.integers(40)]; pan = rng.uniform(-.9, .9); v = rng.uniform(.3, 1)
        while t < b:
            e = min(1, (t-a)/up+.05)*min(1, (b-t)/down); add(c, t, .085*g*v*e, pan); t += (1/r)*rng.uniform(.88, 1.12)
def jubel(t, g=1., n=14):
    for _ in range(n):
        l = rng.uniform(.6, 1.5); x = tt(l); f0 = rng.uniform(260, 620)*(1+.25*np.sin(np.pi*x/l)); ph = np.cumsum(f0)/SR
        v = sum(np.sin(2*np.pi*ph*h)/h for h in range(1, 9))+.3*rng.normal(size=len(x)); f = rng.uniform(650, 950)
        v = bp(v, f*.7, f*1.5)+.4*bp(v, 1100, 1500)
        add(v*np.sin(np.pi*x/l)**.7, t+rng.random()*.7, .05*g, rng.uniform(-.9, .9))
applaus(3, 8, .25, 60); applaus(14, 17, .3, 60); jubel(8, .4, 6); jubel(15, .5, 7)
applaus(23.7, s[0]+.6, 1.1); jubel(23.8, 1.1, 22); applaus(s[0]+3, s[0]+4.6, .35, 50)
for i, g in ((2, 1.), (3, 1.1), (4, .85)): applaus(s[i]+d[i], s[i]+d[i]+2.3, g, 80); jubel(s[i]+d[i]+.1, g, 16)
applaus(T['pult']+.3, T['frage']+.5, .8, 80); jubel(T['pult']+.5, .7, 8)
applaus(T['publikum']-.1, T['ende'], .9, 90, .5, 1.5)
for q in (0, 1.6, 3.4, 5.5, 7.): jubel(T['publikum']+q, 1., 9)
aud = np.stack([L, R], 1)
mur = lp(rng.normal(size=(N, 2)), 500)[:, :]; aud += .010*mur

voice = np.zeros(N)
for x, a in zip(speech, s): i = int(a*SR); voice[i:i+len(x)] += x[:N-i]
e = np.convolve(np.abs(voice)[::441], np.ones(35)/35, 'same'); duck = 1/(1+9*np.interp(np.arange(N), np.arange(len(e))*441, e))
t = tt(1.6); ir = rng.normal(size=(len(t), 2))*np.exp(-t*4.2)[:, None]; ir[:int(.018*SR)] *= 0; ir = np.stack([lp(ir[:, c], 5000) for c in (0, 1)], 1); ir /= np.sqrt((ir**2).sum(0))
rev = lambda x, g: np.stack([x[:, c]+g*fftconvolve(x[:, c], ir[:, c])[:N] for c in (0, 1)], 1)
norm = lambda x: x/np.percentile(np.abs(x), 99.8)
mix = rev(norm(music)*.42, .35)*duck[:, None]+rev(norm(aud)*.34, .5)*(.25+.75*duck[:, None])+rev(np.stack([voice]*2, 1)*.75, .14)
fo = np.clip((T['ende']-np.arange(N)/SR)/1.3, 0, 1); mix *= fo[:, None]
mix = np.tanh(mix*1.05); mix *= .93/np.abs(mix).max()
sf.write(f'{OUT}/ton.wav', mix, SR); print({k: round(v, 2) for k, v in T.items()}); print([round(x, 2) for x in s], [round(x, 2) for x in d])
