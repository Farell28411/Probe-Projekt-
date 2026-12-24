"""Nachbearbeitung: Zwischenbilder, Lichtstrahlen, Gluehen, Bauchbinden, Ton. python nachbearbeitung.py <arbeitsordner> <bilder> <ziel.mp4> [start-ende]"""
import sys, os, json, math, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
W0, IMG, ZIEL = sys.argv[1:4]; Z = json.load(open(f'{W0}/ton/zeiten.json')); T, SPR = Z['T'], Z['sprache']; FPS = 25; N = int(T['ende']*FPS)
a_, b_ = map(int, sys.argv[4].split('-')) if len(sys.argv) > 4 else (0, N); BW, BH = 1920, 1080
da = sorted(int(f[:5]) for f in os.listdir(IMG) if f.endswith('.png') and '.tmp' not in f); dset = set(da)
SCHN = [14.0, T['gruss'], T['j1'], T['j2'], T['j3'], T['pult'], T['frage'], SPR[6]['start']-.12, T['publikum']]
seg = lambda n: sum(n/FPS >= s for s in SCHN)
def lies(n): return cv2.imread(f'{IMG}/{n:05d}.png')
_dis = None
def zwischen(a, b, u):
    """Bewegungskompensiertes Zwischenbild."""
    global _dis
    _dis = _dis or cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); g0, g1 = cv2.cvtColor(a, 6), cv2.cvtColor(b, 6); f, r = _dis.calc(g0, g1, None), _dis.calc(g1, g0, None); h, w = g0.shape; y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    p = cv2.remap(a, x-f[..., 0]*u, y-f[..., 1]*u, 1, borderMode=1).astype(np.float32); q = cv2.remap(b, x-r[..., 0]*(1-u), y-r[..., 1]*(1-u), 1, borderMode=1).astype(np.float32); return np.clip(p*(1-u)+q*u, 0, 255).astype(np.uint8)
def hole(n):
    if n in dset: return lies(n)
    v = max((k for k in da if k < n and seg(k) == seg(n)), default=None); h = min((k for k in da if k > n and seg(k) == seg(n)), default=None)
    if v is None: return lies(h)
    if h is None: return lies(v)
    return zwischen(lies(v), lies(h), (n-v)/(h-v))
def rotm(q): w, x, y, z = q; return np.array([[1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)], [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)], [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]])
FA = np.array([(90,190,255), (80,95,255), (255,175,110), (190,245,130)], float)/255  # BGR
def strahlen(n, w, h):
    m = n if n in dset else max((k for k in da if k < n), default=da[0]); d = json.load(open(f'{IMG}/{m:05d}.json')); R = rotm(d['cam']['q']); c = np.array(d['cam']['p']); fo = d['cam']['f']/36*w; out = np.zeros((h, w, 3), np.float32); s = seg(n)
    st = {0: .34, 1: .30}.get(s, .13)
    def pr(p):
        q = R.T@(p-c); return None if q[2] > -.25 else np.array([w/2+fo*q[0]/-q[2], h/2-fo*q[1]/-q[2]])
    for b in d['str']:
        P = np.array(b['p']); D = -rotm(b['q'])[:, 2]; la = np.zeros((h, w), np.float32); L = 8.6; K = 14; sicht = nrm(np.cross(D, P-c))
        for i in range(K):
            z0, z1 = i/K*L, (i+1)/K*L; I = (1-(i+.5)/K)**1.25; pt = [pr(P+D*z+sicht*s_*(.08+.10*z)) for z, s_ in ((z0, -1), (z1, -1), (z1, 1), (z0, 1))]
            if any(q is None for q in pt) or max(np.abs(q).max() for q in pt) > 6000: continue
            for br in (1., .72, .46, .22):
                m0, m1 = (pt[0]+pt[3])/2, (pt[1]+pt[2])/2; poly = np.array([m0+(pt[0]-m0)*br, m1+(pt[1]-m1)*br, m1+(pt[2]-m1)*br, m0+(pt[3]-m0)*br]); ma = np.zeros((h, w), np.uint8); cv2.fillConvexPoly(ma, np.round(poly*16).astype(np.int32), 255, cv2.LINE_AA, 4); la = np.maximum(la, 0)+ma.astype(np.float32)/255*I*.25 if br == 1. else la+ma.astype(np.float32)/255*I*.25
        out += la[..., None]*FA[b['c']]*st
    return cv2.GaussianBlur(out, (0, 0), w/150)
def nrm(v): return v/(np.linalg.norm(v)+1e-9)
def font(k, s): return ImageFont.truetype({'t': '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', 's': '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'}[k], s)
def binde(name, zeile):
    im = Image.new('RGBA', (1300, 190), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f1, f2 = font('t', 50), font('s', 31); w = int(max(d.textlength(name, f1), d.textlength(zeile, f2)))+120
    d.rounded_rectangle((8, 20, w, 160), 18, fill=(12, 24, 58, 222), outline=(222, 176, 92, 255), width=3); d.line((86, 100, w-30, 100), fill=(222, 176, 92, 255), width=2); d.text((86, 62), name, font=f1, fill=(255, 246, 226, 255), anchor='lm'); d.text((86, 128), zeile, font=f2, fill=(236, 200, 132, 255), anchor='lm')
    for k in range(6): a = k*math.pi/3+math.pi/6; d.line((48, 90, 48+24*math.cos(a), 90+24*math.sin(a)), fill=(255, 246, 226, 255), width=4)
    return np.asarray(im).astype(np.float32)
BI = [(SPR[0]['start']+.6, 4.4, binde('Mila Sternberg & Jonas Lindgrün', 'Moderation')), (T['j1']+1.9, 5., binde('Valentin Papagallo', 'Jury · Der Paradiesvogel')), (T['j2']+1.7, 4.7, binde('Rosalie Feuerstein', 'Jury · Temperament und Herz')), (T['j3']+1.9, 5.6, binde('Konrad Adlerhorst', 'Jury · Der Perfektionist'))]
ss = lambda a, b, x: (lambda t: t*t*(3-2*t))(min(1, max(0, (x-a)/(b-a))))
rng = np.random.default_rng(1); KORN = [cv2.GaussianBlur(rng.normal(0, 1, (BH, BW)).astype(np.float32), (0, 0), .8)*3.2 for _ in range(5)]; yy, xx = np.mgrid[-1:1:BH*1j, -1:1:BW*1j]; VIG = (1-.20*np.clip(xx**2*.75+yy**2*.6-.25, 0, 1)).astype(np.float32)[..., None]
def bild(n):
    im = hole(n); h, w = im.shape[:2]; alt = [k for k in (n-1, n+1) if 0 <= k < N and seg(k) == seg(n)]
    f = im.astype(np.float32)
    for k in alt:  # sanfter zeitlicher Filter, nur wo sich kaum etwas bewegt
        g = hole(k).astype(np.float32); d = cv2.GaussianBlur(np.abs(g-im).max(2), (0, 0), 1.6); wgt = np.clip(1-d/14, 0, 1)[..., None]*.42; f = f*(1-wgt)+g*wgt
    f = f/255; f = 1-(1-f)*(1-np.clip(strahlen(n, w, h), 0, .8)); f = cv2.resize(f, (BW, BH), interpolation=cv2.INTER_CUBIC); f = f+.55*(f-cv2.GaussianBlur(f, (0, 0), 1.6)); f = np.clip(f, 0, 1)
    hell = np.clip(f-.74, 0, 1)*(f.max(2, keepdims=True) > .80); kl = cv2.resize(hell, (BW//4, BH//4), interpolation=cv2.INTER_AREA); gl = sum(g*cv2.GaussianBlur(kl, (0, 0), s) for s, g in ((2.5, 1.0), (8, .75), (24, .55))); f = 1-(1-f)*(1-np.clip(cv2.resize(gl, (BW, BH))*np.array([.85, .95, 1.05], np.float32), 0, .9))
    f = f*VIG*255+KORN[n % 5][..., None]*.8; t = n/FPS
    for t0, l, b in BI:
        u = ss(t0, t0+.5, t)*(1-ss(t0+l-.4, t0+l, t))
        if u > 0: a = b[..., 3:]/255*u; x0 = int(90-70*(1-u)); y0 = 810; r = f[y0:y0+190, x0:x0+1300]; r[:] = r*(1-a)+b[..., 2::-1]*a
    return np.clip(f*ss(0, .8, t)*(1-ss(T['ende']-1.0, T['ende']-.08, t)), 0, 255).astype(np.uint8)
if __name__ == '__main__':
    from multiprocessing import Pool
    cv2.setNumThreads(1); teil = ['-ss', str(a_/FPS)]
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{BW}x{BH}', '-r', str(FPS), '-i', '-', *teil, '-i', f'{W0}/ton/ton.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', ZIEL], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for f in pool.imap(bild, range(a_, b_), 4): p.stdin.write(f.tobytes())
    p.stdin.close(); sys.exit(p.wait())
