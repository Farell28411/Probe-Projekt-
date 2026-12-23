"""Setzt Himmel, Szene, Schnee und Text zusammen.
Standbilder: python video.py PLATTEN SCHRIFT still ORDNER 0.5 3.6 ...
Video:       python video.py PLATTEN SCHRIFT video datei.mp4"""
import os, sys, subprocess
import numpy as np, cv2, OpenEXR
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
cv2.setNumThreads(1)
W, H, FPS, DUR = 1080, 1920, 30, 10
PW, PH = 1188, 2112          # Platte mit 10 % Rand fuer die Kamerafahrt
HOR = PH * (.5 + .23)        # Horizontlinie in der Platte
FOC = PH / 2 / np.tan(np.radians(29))
plates, fontfile, mode, target = sys.argv[1:5]
smooth = lambda a, b, x: (lambda t: t * t * t * (t * (6 * t - 15) + 10))(np.clip((x - a) / (b - a), 0, 1))
blur = lambda im, s: cv2.GaussianBlur(im, (0, 0), s)
def wide(im, s):             # grosser Weichzeichner, verkleinert gerechnet
    k = max(1, int(s / 4)); h, w = im.shape[:2]
    return cv2.resize(blur(cv2.resize(im, (w // k, h // k), interpolation=cv2.INTER_AREA), s / k), (w, h), interpolation=cv2.INTER_CUBIC)
def load(n):
    c = OpenEXR.File(f"{plates}/{n}.exr", separate_channels=True).channels()
    a = np.stack([c[k].pixels for k in "BGRA"], -1).astype(np.float32)
    return cv2.resize(a, (PW, PH), interpolation=cv2.INTER_CUBIC) if a.shape[1] != PW else a
P = {n: load(n) for n in ("nacht", "huette", "licht0", "licht1", "licht2", "tiefe")}
A = np.clip(P["nacht"][..., 3:4], 0, 1); DEPTH = np.where(A[..., 0] > .5, P["tiefe"][..., 0] / np.maximum(A[..., 0], .5), 1e4).astype(np.float32)
P = {k: np.maximum(v[..., :3], 0) for k, v in P.items() if k != "tiefe"}
def bloom(im):               # Streulicht der Linse
    c = np.minimum(im, 12.); return c * .86 + blur(c, 2.2) * .07 + wide(c, 9) * .045 + wide(c, 34) * .022 + wide(c, 110) * .012
GL = {k: bloom(v) for k, v in P.items() if k != "nacht"}

# ---------- Himmel ----------
rng = np.random.default_rng(12)
yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32); v = np.clip(yy / HOR, 0, 1)[..., None]
def bgr(*c): return np.array(c[::-1], np.float32)
sky = bgr(.0022, .0058, .021) * (1 - v)**1.0 + bgr(.0062, .0175, .052) * v + bgr(.010, .020, .040) * v**5
def cloud(seed, s0, oct=6):
    r = np.random.default_rng(seed); o = np.zeros((PH, PW), np.float32)
    for k in range(oct):
        n = max(3, int(s0 * 2**k)); o += cv2.resize(r.normal(size=(int(n * PH / PW) + 2, n)).astype(np.float32), (PW, PH), interpolation=cv2.INTER_CUBIC) / 1.75**k
    return o
c1, c2 = cloud(1, 3), cloud(2, 4)
d = ((xx - .22 * PW) * .80 - (yy - .05 * PH) * .42) / PW          # Milchstrassenband, schraeg
band = np.exp(-((d + .05 * c1) / .19)**2) * np.clip(.62 + .22 * c1, 0, 2) * (1 - .62 * np.clip(c2 * .8, 0, 1) * np.exp(-(d / .09)**2))
sky = sky + band[..., None] * bgr(.0105, .0125, .0205) * (1 - v)**.5
n = 5200; sx, sy = rng.uniform(0, PW, n), rng.uniform(0, HOR, n)
keep = rng.random(n) < .45 + .55 * band[sy.astype(int), sx.astype(int)]; sx, sy = sx[keep], sy[keep]; n = len(sx)
mag = .035 * rng.pareto(1.25, n) + .02; mag = np.minimum(mag, 2.6); temp = rng.normal(0, 1, n)
scol = np.stack([1 + .22 * temp, np.ones(n), 1 - .22 * temp], 1).clip(.6, 1.5); mag *= 1 - .75 * (sy / HOR)**3
fr = rng.uniform(.5, 2.8, (n, 3)); ph = rng.uniform(0, 6.28, (n, 3)); amp = rng.uniform(.18, .5, n)
def stars(t):
    tw = np.exp(amp * (np.sin(fr[:, 0] * 6.28 * t + ph[:, 0]) + .7 * np.sin(fr[:, 1] * 6.28 * t * 1.7 + ph[:, 1])) * 1.0)
    im = np.zeros((PH, PW, 3), np.float32); f = mag * tw; ix, iy = sx.astype(int), sy.astype(int); fx, fy = sx - ix, sy - iy
    for dx in (0, 1):
        for dy in (0, 1):
            w = (fx if dx else 1 - fx) * (fy if dy else 1 - fy); np.add.at(im, (np.minimum(iy + dy, PH - 1), np.minimum(ix + dx, PW - 1)), (w * f)[:, None] * scol)
    o = blur(im, .75) * 2.6
    b = f > .75
    for x, y, q, c in zip(sx[b], sy[b], f[b], scol[b]):           # helle Sterne: Hof + feine Beugungsstrahlen
        R = 26; x0, y0 = int(x), int(y)
        if not (R < x0 < PW - R - 1 and R < y0 < PH - R - 1): continue
        gy, gx = np.mgrid[-R:R + 1, -R:R + 1]; gx = gx - (x - x0); gy = gy - (y - y0); r2 = gx**2 + gy**2
        k = 1.0 * np.exp(-r2 / 2.6) + .05 * np.exp(-r2 / 40) + .13 * (np.exp(-np.abs(gx) / (2.2 + 2.2 * q)) * np.exp(-gy**2 / .5) + np.exp(-np.abs(gy) / (2.2 + 2.2 * q)) * np.exp(-gx**2 / .5))
        o[y0 - R:y0 + R + 1, x0 - R:x0 + R + 1] += (k * q)[..., None] * c * .8
    return o

# ---------- Schnee: Teilchen im echten 3D-Raum ----------
NF = 15000; r3 = np.random.default_rng(8)
fz = (r3.uniform(.55**1.6, 24**1.6, NF))**(1 / 1.6); half = fz * PW / 2 / FOC * 1.25 + .5
fx0 = r3.uniform(-1, 1, NF) * half; top = 1.75 + fz * HOR / FOC * 1.1 + .4; bot = 1.75 - np.minimum(fz * (PH - HOR) / FOC * 1.1 + .3, 1.75); span = top - bot
fy0 = r3.uniform(0, 1, NF) * span; vel = r3.normal(.95, .16, NF).clip(.55, 1.5); size = r3.lognormal(np.log(.0034), .33, NF)
a1, a2, w1, w2, p1, p2 = r3.uniform(.03, .14, NF), r3.uniform(.01, .05, NF), r3.uniform(.7, 1.9, NF), r3.uniform(2.5, 5, NF), *r3.uniform(0, 6.28, (2, NF))
def fpos(t):
    wind = .20 * t + .10 * np.sin(t * .7 + fz * .3)
    x = fx0 + wind + a1 * np.sin(w1 * t + p1) + a2 * np.sin(w2 * t + p2); x = (x + half) % (2 * half) - half
    yraw = fy0 - vel * t + a2 * .5 * np.sin(w2 * t * 1.3 + p1); return x, bot + yraw % span
def snow(t, light):
    sh = 1 / 160; xa, ya = fpos(t); xb, yb = fpos(t + sh); k = FOC / fz
    ua, va, ub, vb = PW / 2 + xa * k, HOR - (ya - 1.75) * k, PW / 2 + xb * k, HOR - (yb - 1.75) * k
    ok = (np.hypot(ub - ua, vb - va) < 160) & (va > -90) & (va < PH + 90) & (ua > -90) & (ua < PW + 90)
    rad = size * k; coc = FOC * .0052 * np.abs(1 / fz - 1 / 9.)       # Zerstreuungskreis, Fokus 9 m
    R = np.hypot(rad, coc); vis = ok.copy()
    iu, iv = np.clip(ua, 0, PW - 1).astype(int), np.clip(va, 0, PH - 1).astype(int); vis &= DEPTH[iv, iu] > fz
    L = light[iv // 4, iu // 4] * 1.0 + bgr(.10, .135, .21); cover = np.zeros((PH, PW, 4), np.float32)
    ln = np.hypot(ub - ua, vb - va); op = (rad / R)**2 * (2 * R) / (2 * R + ln) * .95
    for lo, hi in ((0, 1.2), (1.2, 2.2), (2.2, 4), (4, 8), (8, 99)):
        lay = np.zeros((PH, PW, 4), np.float32); idx = np.where(vis & (R >= lo) & (R < hi))[0]
        for i in idx:
            th = max(1, int(round(2 * R[i] * .8))); o = op[i] * min(1, (2 * R[i] / th)**2 if th == 1 else 1); c = (*(L[i] * o), o)
            pad = th + int(ln[i]) + 3; x0, y0 = int(min(ua[i], ub[i])) - pad, int(min(va[i], vb[i])) - pad; x1, y1 = x0 + 2 * pad + int(abs(ub[i] - ua[i])) + 1, y0 + 2 * pad + int(abs(vb[i] - va[i])) + 1
            x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, PW), min(y1, PH)
            if x1 - x0 < 2 or y1 - y0 < 2: continue
            m = np.zeros((y1 - y0, x1 - x0), np.uint8)
            cv2.line(m, (int((ua[i] - x0) * 16), int((va[i] - y0) * 16)), (int((ub[i] - x0) * 16), int((vb[i] - y0) * 16)), 255, th, cv2.LINE_AA, 4)
            lay[y0:y1, x0:x1] += (m / 255.)[..., None].astype(np.float32) * np.array(c, np.float32)
        s = {0: .6, 1.2: .8, 2.2: 1.1, 4: 2.4, 8: 5.}[lo]; cover += blur(lay, s)
    return cover

# ---------- Text ----------
def text():
    S = 2; im = Image.new("L", (W * S, H * S)); d = ImageDraw.Draw(im); y = 235 * S
    for line, sz, dx in (("Frohe", 192, -110), ("Weihnachten!", 192, 0)):
        f = ImageFont.truetype(fontfile, sz * S); b = d.textbbox((0, 0), line, font=f)
        d.text(((W * S - (b[2] - b[0])) / 2 - b[0] + dx * S, y), line, font=f, fill=255); y += int(sz * S * 1.02)
    return np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255
TX = text(); ys_ = np.where(TX.max(1) > .1)[0]; g = np.clip((np.arange(H) - ys_[0]) / (ys_[-1] - ys_[0]), 0, 1)[:, None, None]
TCOL = (bgr(1.0, .86, .62) * (1 - g) + bgr(1.0, .66, .32) * g).astype(np.float32) * 1.25
TG = [wide(TX, s) for s in (7, 24, 70)]

vig = 1 - .30 * np.clip((((np.mgrid[0:H, 0:W][1] - W / 2) / (W * .78))**2 + ((np.mgrid[0:H, 0:W][0] - H / 2) / (H * .72))**2), 0, 1)[..., None].astype(np.float32)
FOG = ((1 - np.exp(-np.maximum(DEPTH - 14, 0) / 75)) * A[..., 0])[..., None]
def warp(im, z, dy): # Zoom um einen Punkt am Horizont
    M = np.float32([[z, 0, W / 2 - z * PW / 2], [0, z, H * .72 - z * PH * .72 + dy]]); f = lambda k: cv2.warpAffine(im, M, (W, H), flags=k, borderMode=cv2.BORDER_REPLICATE)
    lin = f(cv2.INTER_LINEAR); return np.clip(f(cv2.INTER_CUBIC), lin * .85, lin * 1.25)   # keine dunklen Saeume um helle Lichter
def tonemap(x):
    x = x * 1.0; return np.clip((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0, 1)
def frame(i):
    t = i / FPS
    li = [1 + .16 * np.sin(2 * np.pi * t * f + p) + .05 * np.sin(2 * np.pi * t * f * 2.7 + p * 3) for f, p in ((.33, 0), (.41, 2.1), (.28, 4.2))]
    fl = 1 + .025 * np.sin(t * 9.1) * np.sin(t * 5.3) + .02 * np.sin(t * 2.3)
    lit = P["nacht"] + GL["huette"] * fl + sum(GL[f"licht{k}"] * li[k] for k in range(3))
    lit = lit * (1 - .8 * FOG) + FOG * bgr(.011, .024, .058) * .9
    s = sky + stars(t); img = s * (1 - A) + lit
    light = cv2.resize(wide(np.minimum(lit, 2), 22), (PW // 4, PH // 4), interpolation=cv2.INTER_AREA) * 1.6
    sn = snow(t, light)
    z = .925 + .055 * t / DUR
    out = np.maximum(warp(img, z, 0), 0); snw = np.clip(warp(sn, z, 0), 0, None); a = np.clip(snw[..., 3:], 0, 1)
    k = smooth(3.0, 5.0, t)
    if k > 0:
        soft = (1 - k) * 9; m = TX if soft < .4 else blur(TX, soft); m = (m * k)[..., None]
        out = out * (1 - m) + TCOL * m * .88
        out += (TG[0] * .07 + TG[1] * .07 + TG[2] * .07)[..., None] * k * bgr(1, .56, .22) * .8
    out = out * (1 - a) + snw[..., :3]
    out = tonemap(out * vig * 1.25)
    out = np.where(out <= .0031308, 12.92 * out, 1.055 * np.maximum(out, 1e-6)**(1 / 2.4) - .055)
    g = np.random.default_rng(i).normal(0, 1, (H, W, 1)).astype(np.float32); out = out + g * .0075   # feines Korn, verhindert Farbstufen
    return (np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)
if __name__ == "__main__":
    if mode == "still":
        os.makedirs(target, exist_ok=True)
        def one(t): cv2.imwrite(f"{target}/standbild_{float(t):04.1f}s.png", frame(round(float(t) * FPS)))
        with Pool(4) as p: p.map(one, sys.argv[5:])
    else:
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", target], stdin=subprocess.PIPE)
        with Pool(4) as p:
            for f in p.imap(frame, range(FPS * DUR)): ff.stdin.write(f.tobytes())
        ff.stdin.close(); sys.exit(ff.wait())
