"""Eigene Texturen: Winterlandschaft fuer die LED-Wand, Parkett, Pultfront. python bilder.py ziel"""
import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
Z = sys.argv[1]; os.makedirs(Z, exist_ok=True); rng = np.random.default_rng(5)
FS = '/usr/share/fonts/truetype/'
def font(n, sz):
    for c in (n, 'dejavu/DejaVuSerif-Bold.ttf'):
        for d, _, f in os.walk('/usr/share/fonts'):
            if os.path.basename(c) in f: return ImageFont.truetype(os.path.join(d, os.path.basename(c)), sz)
W, H = 2400, 1000
y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None]
top, mid, bot = np.array([6,12,48]), np.array([38,52,120]), np.array([190,120,150])
g = np.where(y[..., None] < .6, top+(mid-top)*(y[..., None]/.6), mid+(bot-mid)*((y[..., None]-.6)/.4))*np.ones((1, W, 1))
for k, (a, c) in enumerate(((.30,(60,200,170)), (.22,(110,120,230)))):  # Nordlicht
    cy = a+.06*np.sin(x*9+k*2)+.03*np.sin(x*23+k); band = np.exp(-((y-cy)/.09)**2)*(.6+.4*np.sin(x*60+k)); g += band[..., None]*np.array(c)*.55
im = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
for _ in range(900): a, b, r = rng.integers(W), int(rng.random()**1.4*H*.7), rng.choice([1,1,1,2,3]); q = int(rng.uniform(120,255)); d.ellipse((a-r,b-r,a+r,b+r), fill=(q,q,min(255,q+15)))
def berge(base, amp, col, seed):
    r = np.random.default_rng(seed); xs = np.arange(W); h = sum(amp/(1+k)*np.abs(np.sin(xs/W*np.pi*(1.3+k*1.7)+r.random()*6)) for k in range(6)); p = [(int(a), int(base-b*.6)) for a, b in zip(xs, h)]; d.polygon(p+[(W,H),(0,H)], fill=col)
berge(800, 210, (40,52,104), 1); berge(880, 150, (62,78,140), 4); berge(950, 80, (112,130,186), 9)
for _ in range(90):
    a = rng.integers(W); s = rng.uniform(50, 170); b = 905+rng.integers(80)
    if W*.34 < a < W*.66: s *= .5
    for q in range(4): z = b-s*.24*q; w = s*.30*(1-q*.21); d.polygon([(a-w,z),(a+w,z),(a,z-s*.40)], fill=(14,38,52)); d.polygon([(a-w*.4,z-s*.22),(a+w*.4,z-s*.22),(a,z-s*.40)], fill=(120,140,176))
im = im.filter(ImageFilter.GaussianBlur(5)); bo = Image.new('RGB', (W, H)); db = ImageDraw.Draw(bo)
for _ in range(150):  # unscharfe Lichterketten
    a, b, r = rng.integers(W), 560+int(rng.beta(2, 1.6)*430), rng.uniform(7, 24); c = np.array([(255,176,84),(255,206,130),(255,110,80),(150,190,255)][rng.choice(4, p=[.42,.33,.12,.13])])*rng.uniform(.25, .75); db.ellipse((a-r,b-r,a+r,b+r), fill=tuple(int(q) for q in c))
im = Image.fromarray(np.clip(np.asarray(im, float)+np.asarray(bo.filter(ImageFilter.GaussianBlur(2.5)), float)*.85, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
gl = Image.new('RGB', (W, H)); dg = ImageDraw.Draw(gl); cx, cy = W//2, 215
f1, f2 = font('DejaVuSerif-Bold.ttf', 190), font('DejaVuSans.ttf', 46)
for dd, col in ((dg, (255,190,70)), (d, (255,240,205))):
    dd.text((cx, cy+110), 'WINTERGLANZ', font=f1, fill=col, anchor='mm'); dd.text((cx, cy+245), 'D I E   G R O S S E   W E I H N A C H T S - T A N Z G A L A', font=f2, fill=col, anchor='mm')
im = Image.fromarray(np.clip(np.asarray(im, float)+np.asarray(gl.filter(ImageFilter.GaussianBlur(28)), float)*1.1, 0, 255).astype(np.uint8)); im.save(f'{Z}/wand.png')
# Parkett mit Schneestern-Intarsie
n = 2048; Y, X = np.mgrid[0:n, 0:n]; u, v = (X/n-.5)*15.2, (Y/n-.5)*15.2; r = np.hypot(u, v); a = np.arctan2(v, u)
s = .16; L = .96; p, q = (u+v)/2**.5, (u-v)/2**.5; zz = np.floor(p/L).astype(int); par = zz % 2 == 0; brett = np.where(par, np.floor(q/s), np.floor((p % L)/s)+77).astype(int); idx = (brett*7919+zz*104729+np.where(par, 0, np.floor(q/L)).astype(int)*3571) % 997
ton = rng.uniform(.78, 1.12, 997)[idx]; korn = 1+.05*np.sin((np.where(par, q, p)*160)+3*np.sin(np.where(par, p, q)*2.3+idx))
f = np.stack([ton*korn*c for c in (112, 70, 42)], -1); fuge = np.where(par, np.minimum(q % s, s-q % s), np.minimum(p % s, s-p % s)) < .006; f[fuge] *= .5
stern = np.zeros_like(r, bool)
for k in range(6):
    b = a-k*np.pi/3; U, Vv = r*np.cos(b), r*np.sin(b); stern |= (U > 0) & (U < 3.1) & (np.abs(Vv) < .075)
    for m, l in ((.9,.55), (1.5,.75), (2.15,.6), (2.7,.32)): w = U-m; stern |= (w > 0) & (w < l) & (np.abs(np.abs(Vv)-w*1.1) < .055)
stern |= np.abs(r-.42) < .05; ring = (np.abs(r-6.95) < .09) | (np.abs(r-6.6) < .03) | (np.abs(r-3.55) < .03)
f[stern | ring] = f[stern | ring]*0+np.array([226, 196, 140]); Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).save(f'{Z}/parkett.png')
# Pultfront: Eisblumen
P = Image.new('RGB', (1800, 420), (10, 40, 62)); dp = ImageDraw.Draw(P)
for _ in range(46):
    cx, cy, R = rng.integers(1800), rng.integers(420), rng.uniform(25, 95); c = tuple(int(q) for q in (np.array([150,215,240])*rng.uniform(.45, 1)))
    for k in range(6):
        t = k*np.pi/3+.2; e = (cx+R*np.cos(t), cy+R*np.sin(t)); dp.line((cx, cy, *e), fill=c, width=4)
        for m in (.45, .7):
            for sg in (-1, 1): b = (cx+R*m*np.cos(t), cy+R*m*np.sin(t)); dp.line((*b, b[0]+R*.28*np.cos(t+sg*.9), b[1]+R*.28*np.sin(t+sg*.9)), fill=c, width=3)
P.save(f'{Z}/pult.png')
