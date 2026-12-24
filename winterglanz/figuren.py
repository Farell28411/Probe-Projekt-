"""Prozedurale Figuren: Distanzfelder -> Marching Cubes -> weiche Skelettbindung (reines NumPy)."""
import numpy as np
from skimage.measure import marching_cubes
A = lambda *v: np.array(v, float)
B = ['pelvis','spine','chest','neck','head','jaw','uaL','faL','haL','uaR','faR','haR','thL','shL','foL','thR','shR','foR','lidL','lidR']
BI = {b: i for i, b in enumerate(B)}
def nrm(v): return v/(np.linalg.norm(v, axis=-1, keepdims=True)+1e-9)
def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)

# ---- Grundkoerper: (typ, bone, daten) ----
def cap(bone, a, b, r1, r2=None, sq=(1,1,1)): return ('c', bone, A(*a), A(*b), r1, r1 if r2 is None else r2, A(*sq))
def ell(bone, c, r): return ('e', bone, A(*c), A(*r))
def dist(pr, p):
    if pr[0] == 'c':
        _, _, a, b, r1, r2, sq = pr; q = (p-a)/sq; ba = (b-a)/sq
        h = np.clip(q@ba/max(ba@ba, 1e-9), 0, 1)
        return (np.linalg.norm(q-h[..., None]*ba, axis=-1)-(r1+(r2-r1)*h))*sq.min()
    _, _, c, r = pr; q = (p-c)/r; k0 = np.linalg.norm(q, axis=-1); k1 = np.linalg.norm(q/r, axis=-1)
    return k0*(k0-1)/(k1+1e-9)
def bbox(pr):
    if pr[0] == 'c':
        a, b = pr[2], pr[3]; r = max(pr[4], pr[5])*pr[6]; return np.minimum(a, b)-r, np.maximum(a, b)+r
    return pr[2]-pr[3], pr[2]+pr[3]
def smin(a, b, k): h = np.maximum(k-np.abs(a-b), 0)/k; return np.minimum(a, b)-h*h*k*.25
class Grid:
    def __init__(s, lo, hi, h):
        s.lo, s.h = np.array(lo, float), h; s.n = np.ceil((np.array(hi)-s.lo)/h).astype(int)+1
        s.d = np.full(s.n, .06, np.float32)
    def _box(s, lo, hi, pad):
        i0 = np.clip(np.floor((lo-pad-s.lo)/s.h).astype(int), 0, s.n); i1 = np.clip(np.ceil((hi+pad-s.lo)/s.h).astype(int)+1, 0, s.n)
        sl = tuple(slice(a, b) for a, b in zip(i0, i1))
        g = np.stack(np.meshgrid(*[s.lo[i]+s.h*np.arange(i0[i], i1[i]) for i in range(3)], indexing='ij'), -1)
        return sl, g
    def add(s, prims, k, off=0.):
        for pr in prims:
            sl, g = s._box(*bbox(pr), .05+off)
            if g.size: s.d[sl] = smin(s.d[sl], dist(pr, g)-off, k)
        return s
    def sub(s, prims, k):
        for pr in prims:
            sl, g = s._box(*bbox(pr), .05)
            if g.size: s.d[sl] = -smin(-s.d[sl], dist(pr, g), k)
        return s
    def clip(s, f):
        g = np.stack(np.meshgrid(*[s.lo[i]+s.h*np.arange(s.n[i]) for i in range(3)], indexing='ij'), -1)
        s.d = np.maximum(s.d, f(g).astype(np.float32)); return s
    def mesh(s):
        d = np.pad(s.d, 1, constant_values=.06); v, f, _, _ = marching_cubes(d, 0)
        return (v-1)*s.h+s.lo, f[:, ::-1]
def weights(prims, v, tau=.016):
    W = np.zeros((len(v), len(B)))
    D = np.stack([dist(p, v) for p in prims], 1); D -= D.min(1, keepdims=True)
    e = np.exp(-D/tau)
    for i, p in enumerate(prims): W[:, BI[p[1]]] += e[:, i]
    W[W < .02] = 0; return W/W.sum(1, keepdims=True)
def rigid(v, bone): W = np.zeros((len(v), len(B))); W[:, BI[bone]] = 1; return W

def skelett(sp):
    s = sp.get('h', 1.8)/1.8; f = sp.get('f', False); sw = (.165 if f else .19)*sp.get('schulter', 1); hw = .088 if f else .092
    J = {'pelvis': A(0,0,.97), 'spine': A(0,0,1.07), 'chest': A(0,0,1.24), 'neck': A(0,.012,1.475), 'head': A(0,-.005,1.575)}
    ad = nrm(A(.62,0,-.78))
    for S, x in (('L', 1), ('R', -1)):
        m = A(x,1,1); J['ua'+S] = A(sw,.01,1.42)*m; J['fa'+S] = J['ua'+S]+ad*m*.285; J['ha'+S] = J['fa'+S]+ad*m*.255
        J['th'+S] = A(hw,0,.93)*m; J['sh'+S] = A(hw+.004,0,.50)*m; J['fo'+S] = A(hw+.006,.012,.085)*m
    J = {k: v*s for k, v in J.items()}; J['jaw'] = J['head']+A(0,.004,.045)
    for S, x in (('L', 1), ('R', -1)): J['lid'+S] = J['head']+A(0,-.012,.060)+A(.0325*x,-.0715,.0025)*sp.get('kopf', 1.1)
    return J, s

def koerper(sp, J, s):
    f = sp.get('f', False); fat = sp.get('fuelle', 1.); u = s; P = []
    z = lambda *v: A(*v)*u
    if f:
        P += [ell('pelvis', z(0,.012,.95), A(.158,.118,.125)*u*fat), cap('spine', z(0,0,1.03), z(0,0,1.14), .118*u*fat, .108*u*fat, (1,.76,1)),
              cap('chest', z(0,.0,1.18), z(0,.004,1.33), .112*u*fat, .130*u, (1,.72,1)), ell('chest', z(.066,-.072,1.268), A(.062,.058,.062)*u*fat), ell('chest', z(-.066,-.072,1.268), A(.062,.058,.062)*u*fat),
              cap('chest', z(-.125,.012,1.408), z(.125,.012,1.408), .044*u)]
    else:
        P += [ell('pelvis', z(0,.008,.955), A(.150,.112,.12)*u*fat), cap('spine', z(0,0,1.0), z(0,-.004*fat,1.14), .134*u*fat, .134*u*fat, (1,.78,1)),
              cap('chest', z(0,0,1.17), z(0,.002,1.34), .142*u*fat, .160*u, (1,.70,1)), cap('chest', z(-.142,.012,1.408), z(.142,.012,1.408), .056*u)]
    P += [cap('neck', z(0,.018,1.42), z(0,.002,1.56), (.047 if f else .057)*u, (.044 if f else .054)*u)]
    for S in 'LR':
        ua, fa, ha, th, sh, fo = [J[b+S] for b in ('ua','fa','ha','th','sh','fo')]; r = (.74 if f else 1.)*u*(.55+.45*fat)
        P += [cap('ua'+S, ua, fa, .053*r, .040*r), cap('fa'+S, fa, fa+(ha-fa)*.35, .040*r, .040*r), cap('fa'+S, fa+(ha-fa)*.35, ha, .040*r, .027*r)]
        r = (1.0 if f else 1.)*u*(.5+.5*fat)
        P += [cap('th'+S, th, sh, .080*r, .052*r), cap('sh'+S, sh, sh+(fo-sh)*.3+A(0,.012,0), .050*r, .050*r), cap('sh'+S, sh+(fo-sh)*.3+A(0,.012,0), fo, .050*r, .034*r)]
    return P

def hand(J, S, s, f, h=.0052):
    ha, fa = J['ha'+S], J['fa'+S]; d = nrm(ha-fa); x = 1 if S == 'L' else -1
    side = A(0,-1,0); palm = np.cross(d, side)*x; palm = palm if palm[0]*x < 0 else -palm; u = s*(.88 if f else 1.); b = 'ha'+S
    P = [cap(b, ha-d*.03*u, ha+d*.03*u, .026*u, .028*u), cap(b, ha+d*.035*u-side*.016*u, ha+d*.075*u-side*.024*u, .0165*u), cap(b, ha+d*.035*u+side*.014*u, ha+d*.080*u+side*.022*u, .0165*u)]
    for i, (o, l) in enumerate(((.029,.066),(.010,.076),(-.010,.070),(-.028,.054))):
        a = ha+d*.082*u+side*o*u; m = a+d*l*.55*u+palm*.007*u; P += [cap(b, a, m, .0098*u, .0088*u), cap(b, m, m+d*l*.42*u+palm*.018*u, .0088*u, .0072*u)]
    a = ha+d*.025*u+side*.022*u; m = a+d*.030*u+side*.028*u+palm*.008*u; P += [cap(b, a, m, .0135*u, .0112*u), cap(b, m, m+d*.030*u+side*.007*u, .0108*u, .0088*u)]
    lo = np.min([bbox(p)[0] for p in P], 0)-.01; hi = np.max([bbox(p)[1] for p in P], 0)+.01
    v, F = Grid(lo, hi, h).add(P, .010).mesh(); W = rigid(v, b); t = ss(.03, -.03, (v-ha)@d)[:, None]*.5
    return v, F, W*(1-t)+rigid(v, 'fa'+S)*t

# ---- Kopf ----
def kopf(sp, h):
    """Kopfkoordinaten: Ursprung zwischen den Ohren, Blick nach -Y. Gibt Teile (name, v, f, Knochen/Gewichte)."""
    f = sp.get('f', False); g = sp.get('gesicht', {}); jw = g.get('kiefer', .90 if f else 1.06); nb = g.get('nase', .88 if f else 1.08); lae = g.get('laenge', 0.); T = []
    P = [ell('head', (0,.014,.046), (.0775,.096,.084)), ell('head', (0,-.018,-.022), (.063*jw**.5,.074,.082+lae*.5)), ell('head', (0,-.055,.045), (.056,.040,.045))]
    for x in (1, -1):
        P += [cap('head', (x*.050*jw,.012,-.050), (x*.020*jw,-.062,-.094-lae), .020, .0175), ell('head', (x*.040,-.054,-.024), (.025*g.get('wange',1),.026,.024)), cap('head', (x*.014,-.082,.026), (x*.046,-.066,.026), .0125 if f else .0150)]
    P += [ell('head', (0,-.074,-.098-lae), (.019*jw,.018,.0155)), ell('head', (0,-.074,-.060), (.031,.021,.024))]
    G = Grid((-.112,-.145,-.150), (.112,.125,.150), h).add(P, .024)
    G.sub([ell('head', (x*.0325,-.105,.002), (.0235,.022,.0175)) for x in (1,-1)], .014)
    N = [cap('head', (0,-.082,.014), (0,-.108*(.9+.1*nb),-.026), .0072*nb, .0098*nb), ell('head', (0,-.110*(.92+.08*nb),-.029), (.0112*nb,.0105*nb,.0098*nb))]+[ell('head', (x*.0118*nb,-.096,-.0325), (.0082*nb,.0105,.0072)) for x in (1,-1)]
    G.add(N, .010)
    G.add([ell('head', (x*.0815,.014,-.004), (.0095,.0195,.0320)) for x in (1,-1)], .008); G.sub([ell('head', (x*.0935,.008,.002), (.0075,.0115,.0200)) for x in (1,-1)], .006)
    sm = g.get('laecheln', .5); mz = lambda x: -.0605+sm*.0065*(np.abs(x)/.027)**2
    slit = lambda p: np.maximum(np.maximum(np.abs(p[...,2]-mz(p[...,0]))-.0024, np.abs(p[...,0])-.0225), p[...,1]+.066)
    q = np.stack(np.meshgrid(*[G.lo[i]+G.h*np.arange(G.n[i]) for i in range(3)], indexing='ij'), -1); G.d = np.maximum(G.d, -slit(q).astype(np.float32))
    v, F = G.mesh()
    def kieferw(v):
        x, y, z = v.T; c = ss(.040, .017, np.abs(x)); d = z-mz(np.clip(x, -.03, .03))
        w = c*(d < 0)+(1-c)*ss(.022, -.034, d); w = w*ss(.028, -.030, y); return np.where((y < -.066) & (np.abs(x) < .0222), (d < 0)*ss(.028,-.030,y), w)*ss(-.150, -.118, z)**.3
    w = kieferw(v); W = rigid(v, 'head'); W[:, BI['jaw']] = w; W[:, BI['head']] = 1-w
    cen = v[F].mean(1); inn = (np.abs(slit(cen)) < .0022) & (cen[:, 1] > -.0945) & (np.abs(cen[:, 0]) < .027)
    T += [('haut', v, F[~inn], W), ('mund', v, F[inn], W)]
    # Zaehne
    for up in (1, 0):
        z0 = -.0565 if up else -.0675; Gz = Grid((-.026,-.095,z0-.008), (.026,-.055,z0+.008), .0022).add([cap('head', (x,-.0865+22*x*x,z0+sm*.004*(x/.02)**2), (x+.0045,-.0865+22*(x+.0045)**2,z0+sm*.004*((x+.0045)/.02)**2), .0036) for x in np.arange(-.021,.018,.0045)], .001)
        vz, Fz = Gz.mesh(); T.append(('zaehne', vz, Fz, rigid(vz, 'head' if up else 'jaw')))
    # Lippen
    for up in (1, 0):
        xs = np.linspace(-.0265, .0265, 11); vol = g.get('lippen', 1.25 if f else .85)
        zz = lambda x: mz(x)+(1 if up else -1)*(.0038*vol)*(1-(x/.0275)**2)**.7+(up*(-.0012)*np.exp(-(x/.005)**2)); yy = lambda x: -.0930-.0040*(vol-.8)-(.0005 if up else -.001)+18.*x*x
        P2 = [cap('head', (a,yy(a),zz(a)), (b,yy(b),zz(b)), (.0022+.0026*vol*(1-(a/.0275)**2)), (.0022+.0026*vol*(1-(b/.0275)**2)), (1,1.2,1)) for a, b in zip(xs[:-1], xs[1:])]
        vl, Fl = Grid((-.034,-.112,-.085), (.034,-.068,-.045), .0019).add(P2, .004).mesh()
        w = ss(.029, .020, np.abs(vl[:, 0]))*(0. if up else 1.)+(1-ss(.029, .020, np.abs(vl[:, 0])))*.5; Wl = rigid(vl, 'head'); Wl[:, BI['jaw']] = w; Wl[:, BI['head']] = 1-w; T.append(('lippen', vl, Fl, Wl))
    # Augen + Lider
    for S, x in (('L', 1), ('R', -1)):
        c = A(x*.0325,-.0715,.0025); nu, nv = 32, 20; th = np.linspace(0, np.pi, nv+1); ph = np.arange(nu)/nu*2*np.pi
        r = .0176; bul = np.exp(-(th/.42)**4)*.0009; a = r+bul
        ve = np.stack([(a*np.sin(th))[:, None]*np.cos(ph), (-a*np.cos(th))[:, None]*np.ones(nu), (a*np.sin(th))[:, None]*np.sin(ph)], -1)
        yaw = -x*.02; ve = ve@np.array([[np.cos(yaw),np.sin(yaw),0],[-np.sin(yaw),np.cos(yaw),0],[0,0,1]])+c
        i, j = np.meshgrid(np.arange(nv), np.arange(nu), indexing='ij'); q = np.stack([i*nu+j, i*nu+(j+1)%nu, (i+1)*nu+(j+1)%nu, (i+1)*nu+j], -1).reshape(-1, 4); tri = np.concatenate([q[:, [0,2,1]], q[:, [0,3,2]]]); ring = np.concatenate([i.ravel()]*2); tm = (th[ring]+th[ring+1])/2; vv = ve.reshape(-1, 3)
        for nm, m in (('pupille', tm < .19), ('iris', (tm >= .19) & (tm < .43)), ('irisrand', (tm >= .43) & (tm < .50)), ('auge', tm >= .50)): T.append((nm, vv, tri[m], rigid(vv, 'head')))
        for up in (1, 0):
            gl = Grid(c-.0225, c+.0225, .0021).add([ell('head', c, (.0194,)*3)], .001); op = g.get('auge', 1.)
            tl = A(-x*.10, 0, 1.)
            v2, F2 = gl.clip(lambda p: (.0100*op-(p-c)@tl) if up else ((p-c)@tl+.0098*op)).mesh(); T.append(('haut', v2, F2, rigid(v2, ('lid'+S) if up else 'head')))
            if up:
                an = np.linspace(-1.0, 1.0, 9); rr = np.sqrt(.0196**2-(.0100*op)**2); pts = [c+A(rr*np.sin(t), -rr*np.cos(t), .0097*op+x*rr*np.sin(t)*.10) for t in an]; tk = .0014 if f else .0008
                v3, F3 = Grid(c-.026, c+.026, .0013).add([cap('head', a, b+A(0,-.0022 if f else 0,.0012 if f else 0)*0, tk) for a, b in zip(pts[:-1], pts[1:])], .001).mesh(); T.append(('wimpern', v3, F3, rigid(v3, 'lid'+S)))
        bz, dk = g.get('braue', 0.), g.get('brauendicke', .8 if f else 1.3)
        def auf(px, pz):
            i, k_ = int(round((px-G.lo[0])/G.h)), int(round((pz-G.lo[2])/G.h)); j_ = np.argmax(G.d[i, :, k_] < 0); return A(px, G.lo[1]+j_*G.h-.0008, pz)
        pts = [auf(x*px, pz) for px, pz in ((.0125,.0255-bz*.006), (.020,.0290-bz*.003), (.028,.0318), (.037,.0330), (.046,.0310+bz*.001), (.053,.0265+bz*.002))]
        v3, F3 = Grid((min(p[0] for p in pts)-.01,-.112,.006), (max(p[0] for p in pts)+.01,-.040,.048), .0018).add([cap('head', a, b, .0034*dk, .0030*dk, (1,.9,1)) for a, b in zip(pts[:-1], pts[1:])], .002).mesh(); T.append(('braue', v3, F3, rigid(v3, 'head')))
    if g.get('brille'):
        P3 = []
        for x in (1, -1):
            an = np.linspace(0, 2*np.pi, 25); R = g.get('brillen_r', .0245); pts = [A(x*.0335+R*np.cos(t), -.1035+.010*(np.abs(R*np.cos(t)*x+.0335-.02)/.03)**2, .001+R*.92*np.sin(t)) for t in an]
            P3 += [cap('head', a, b, .0019) for a, b in zip(pts[:-1], pts[1:])]+[cap('head', (x*(.0335+R),-.098,.006), (x*.0865,.008,.012), .0018)]
        P3 += [cap('head', (-.010,-.106,.004), (.010,-.106,.004), .0018)]
        v3, F3 = Grid((-.095,-.118,-.030), (.095,.020,.034), .0016).add(P3, .001).mesh(); T.append(('brille', v3, F3, rigid(v3, 'head')))
    if g.get('schnauzer'):
        P3 = []; 
        for x in (1, -1):
            for q in range(9): t = q/8; P3 += [cap('head', (x*(.002+t*.018),-.1035+t*.008,-.0440-.002*t), (x*(.008+t*.030),-.1025+t*.018,-.0535+.0035*t), .0042, .0020)]
        v3, F3 = Grid((-.05,-.118,-.07), (.05,-.06,-.03), .0017).add(P3, .0015).mesh(); T.append(('haar', v3, F3, rigid(v3, 'head')))
    return T, kieferw

def straehnen(stil, sp, rng, h):
    """Haar aus vielen geformten Straehnen entlang eines Stroemungsfelds ueber der Kopfhaut."""
    c0, r0 = A(0,.014,.046), A(.0775,.096,.084); P = []; n = 420; i = np.arange(n)+.5
    ph = np.pi*(1+5**.5)*i; ct = 1-2*i/n; st = np.sqrt(1-ct*ct); R = np.stack([st*np.cos(ph), st*np.sin(ph), ct], 1)
    haft = stil in ('scheitel', 'kurz', 'dutt', 'zopf')
    def raus(p, off):
        if haft:
            q = (p-c0)/(r0+off); a = c0+q/np.linalg.norm(q)*(r0+off); q = (p-A(0,.004,-.03))/(A(.069,.075,.10)+off); b = A(0,.004,-.03)+q/np.linalg.norm(q)*(A(.069,.075,.10)+off); t = ss(.0, .05, p[2]); return a*t+b*(1-t)
        q = (p-c0)/(r0+off); l = np.linalg.norm(q); p = p if l >= 1 else c0+q/l*(r0+off)
        if p[2] < .03:
            q = (p-A(0,.0,-.03))/(A(.066,.070,.10)+off); l = np.linalg.norm(q); p = p if l >= 1 else A(0,.0,-.03)+q/l*(A(.066,.070,.10)+off)
        return p
    linie = lambda d: d[2] > .30-.10*ss(0,.6,d[1]) if d[1] < -.55 else (d[2] > -.05 if d[1] < .05 else d[2] > -.72)
    for d in R:
        if not linie(d): continue
        p = c0+d*r0; j = rng.normal(size=3)*.12; x = np.sign(d[0]-(.35 if stil in ('scheitel','bob') else 0)+1e-4)
        if stil in ('scheitel', 'kurz'):
            top = ss(.3, .9, d[2]); fl = nrm(A(x*(.9*top+.1), .55+.3*top, -.10-(1-top)*.9)+j); L, k, off, r1 = .050+.028*top, 4, .006+.010*top, .0095
        elif stil == 'tolle':
            top = ss(.45, .9, d[2])*ss(.75, -.4, d[1]); fl = nrm(A(-d[0]*.35, -.10+1.1*(1-top), .95*top-.35*(1-top))+j*.7); L, k, off, r1 = .045+.075*top, 5, .006+.008*top, .0110
        elif stil == 'bob':
            fl = nrm(A(x*.85, .12, -.45)+j*.4); L, k, off, r1 = .155+.02*d[2], 8, .014, .0110
        elif stil in ('lang',):
            fl = nrm(A(x*.75, .50, -.4)+j*.5); L, k, off, r1 = .27+.03*d[2], 10, .014, .0115
        elif stil in ('dutt', 'zopf'):
            fl = nrm(A(0,.115,.075)-p+j*.02); L, k, off, r1 = min(.13, np.linalg.norm(A(0,.115,.075)-p)), 5, .005, .0085
        else:  # locken
            for q in range(2):
                o = nrm(d+rng.normal(size=3)*.25+A(0,.12,-.25*q)); a = c0+o*(r0+.006+.030*rng.random()+.014*q); a = a+A(0,.01,-.035*q); r = .016+.011*rng.random(); u = nrm(np.cross(o, rng.normal(size=3))); w = np.cross(o, u)
                pts = [a+u*np.cos(t)*r+w*np.sin(t)*r+o*t*.0035 for t in np.linspace(0, 5.6, 9)]
                if a[1] < -.040 and a[2] < .075: continue
                P += [cap('head', s, e, .0062, .0056) for s, e in zip(pts[:-1], pts[1:])]
            continue
        pts = [p]; v = fl
        for q in range(k):
            if stil in ('bob','lang'): v = nrm(v+A(0,0,-.42)+(A(-x*.35,-.1,0) if stil == 'bob' and q > k-3 else 0)+(A(.25*np.sin(q*1.4+d[0]*3), .10*np.cos(q*1.4), 0) if stil == 'lang' else 0))
            if stil == 'tolle': v = nrm(v+A(0,.42,-.10*(q > 2)))
            np_ = raus(pts[-1]+v*L/k, off*(.6+.4*rng.random()))
            if stil in ('bob', 'lang') and np_[1] < -.035 and np_[2] < .055: np_ = np_+A(x*.010, (-.035-np_[1])*.8, 0)
            pts.append(np_)
        rr = np.linspace(1, .35, k+1)*r1*(.8+.4*rng.random())
        P += [cap('head', a, b, u, w) for a, b, u, w in zip(pts[:-1], pts[1:], rr[:-1], rr[1:])]
    if stil == 'dutt': P += [cap('head', A(0,.135,.085)+A(.021*np.cos(t),.004,.021*np.sin(t)), A(0,.135,.085)+A(.021*np.cos(t+.8),.004,.021*np.sin(t+.8)), .0165) for t in np.arange(0, 6.3, .7)]
    if stil == 'zopf':
        q = [A(0,.115,.075), A(0,.155,.070), A(0,.175,.02), A(0,.170,-.05), A(0,.160,-.12)]; P += [cap('head', a, b, u, w) for a, b, u, w in zip(q[:-1], q[1:], (.016,.026,.028,.022), (.026,.028,.022,.007))]
    if stil != 'locken': P.append(ell('head', c0+A(0,.006,.003), r0+.001))
    G = Grid((-.16,-.16,-.27), (.16,.24,.24), h)
    if stil != 'locken':
        G.add(P[-1:], .001); hl = G.clip(lambda p: np.where(p[...,1] < -.045, .078-p[...,2]+.25*(p[...,1]+.045), np.where(p[...,1] < .02, .022-p[...,2]+.6*(.02-p[...,1]), -.055-p[...,2]-(p[...,1]-.02)*.0)))
        P = P[:-1]
    v, F = G.add(P, .0035).mesh(); return v, F

def bart(kw, rng, h):
    P = []
    for _ in range(330):
        x = rng.uniform(-1, 1); a = x*1.45; t = rng.random(); y, z = -.071*np.cos(a)-.019, -.050-.056*t
        if abs(x) < .36 and z > -.073: y, z = -.071*np.cos(a)-.021, -.076-.028*t
        p = A(.066*np.sin(a)*(1-.28*t), y+.016*t*np.cos(a)*.3, z); P.append(cap('head', p, p+A(.006*np.sin(a)*1., -.004*np.cos(a), -.018), .0062, .0028))
    for x in (1, -1):
        for q in range(8): t = q/7; P.append(cap('head', (x*(.002+t*.020),-.1015+t*.008,-.0445-.002*t), (x*(.005+t*.026),-.1000+t*.014,-.0520-.003*t), .0034, .0022))
    v, F = Grid((-.09,-.13,-.145), (.09,.03,-.02), h).add(P, .004).mesh(); w = kw(v); W = rigid(v, 'head'); W[:, BI['jaw']] = w; W[:, BI['head']] = 1-w; return v, F, W

# ---- Ganze Figur ----
def figur(sp, seed=0, grob=False):
    rng = np.random.default_rng(seed); J, s = skelett(sp); f = sp.get('f', False); P = koerper(sp, J, s); kl = sp['kleid']; T = []
    hk = .0046 if grob else .0028; hb = .015 if grob else .0095; u = s; ks = sp.get('kopf', 1.1)
    lo, hi = A(-.75,-.30,-.02)*u, A(.75,.30,1.62)*u
    K, kw = kopf(sp, hk); hs = J['head']+A(0,-.012,.060)
    for nm, v, F, W in K: T.append((nm, v*ks+hs, F, W))
    hv, hF = straehnen(sp['haar'], sp, rng, .0052 if grob else .0036); T.append(('haar', hv*ks+hs, hF, rigid(hv, 'head')))
    if sp.get('bart'): v, F, W = bart(kw, rng, .0045 if grob else .0026); T.append(('haar', v*ks+hs, F, W))
    for S in 'LR': v, F, W = hand(J, S, s, f, .0075 if grob else .0050); T.append(('haut', v, F, W))
    arme = [p for p in P if p[1][:2] in ('ua','fa')]; beine = [p for p in P if p[1][:2] in ('th','sh')]; rumpf = [p for p in P if p[1][:2] not in ('ua','fa','th','sh')]; hals = [p for p in P if p[1] == 'neck']
    def teil(nm, prims, k=.035, off=0., clip=None, h=hb, wp=None):
        G = Grid(lo, hi, h).add(prims, k, off)
        if clip: G.clip(clip)
        v, F = G.mesh(); 
        if len(v): T.append((nm, v, F, weights(wp or prims, v)))
    def wulst(bone, a, b, r1, r2): return cap(bone, a, b, r1, r2)
    if kl in ('anzug', 'frack', 'pulli', 'hemd'):
        ve = .010 if kl != 'hemd' else .004; teil('haut', hals, .02, 0, None, hb*.8)
        aerm = []
        for S in 'LR':
            ua, fa, ha = [J[b+S] for b in ('ua','fa','ha')]; r = u*(.55+.45*sp.get('fuelle', 1.))*(.86 if f else 1); aerm += [cap('ua'+S, ua, fa, .058*r, .047*r), cap('fa'+S, fa, ha-(ha-fa)*.05, .047*r, .038*r)]
        jack = [p for p in rumpf if p[1] != 'neck']+aerm
        if kl in ('anzug', 'frack'):
            jack = jack+[cap('pelvis', A(0,.004,1.0)*u, A(0,.008,.875)*u, .152*u*sp.get('fuelle',1), .196*u*sp.get('fuelle',1), (1,.84,1))]
            if kl == 'frack': jack += [cap('pelvis', A(x*.075,.085,.95)*u, A(x*.082,.125,.60)*u, .060*u, .046*u, (1,.35,1)) for x in (1,-1)]
            z0, z1 = 1.10*u, 1.47*u; kante = lambda p: .004+(np.clip(p[...,2], z0-.1, z1)-z0)*.26
            aus = lambda p: np.where(p[...,1] < .0, np.minimum(kante(p)-np.abs(p[...,0]), p[...,2]-z0+.02), -.05)
            schlitz = lambda p: np.where((p[...,1] < 0) & (p[...,2] < z0+.02), np.minimum(.003+(z0+.02-p[...,2])*.16*(p[...,2] < .95*u)-np.abs(p[...,0]), .05), -.05)
            teil(sp.get('stoff', 'stoff'), jack, .030, ve, lambda p: np.maximum(np.maximum(aus(p), schlitz(p)), p[...,2]-1.52*u))
            u_ = lambda p: np.abs(p[...,0])-kante(p)-.017*u; teil('revers', [p for p in jack if p[1] in ('chest','spine','pelvis')], .030, ve+.0075, lambda p: np.maximum(np.maximum(np.abs(u_(p))-.019*u*np.clip((p[...,2]-z0+.03)/.16, .15, 1), z0-.015-p[...,2]), np.maximum(p[...,1]+.012, p[...,2]-1.462*u)), h=.0062)
            teil('hemd', [p for p in rumpf], .030, .003, lambda p: np.maximum(np.maximum(p[...,1]-.02, np.abs(p[...,0])-.115*u), np.maximum(1.02*u-p[...,2], p[...,2]-1.50*u)), h=.0085)
            kr = [cap('neck', A(.052*np.sin(a),-.012-.050*np.cos(a)+.028,1.468)*u, A(.052*np.sin(a+.32),-.012-.050*np.cos(a+.32)+.028,1.468)*u, .0085*u, None, (1,1,2.4)) for a in np.arange(0, 6.28, .32)]
            teil('hemd', kr, .010, .004, None, .0065)
            if sp.get('fliege', True):
                c = A(0,-.094,1.447)*u; teil('fliege', [ell('chest', c, A(.011,.010,.011))]+[cap('chest', c+A(x*.008,0,0), c+A(x*.040,.002,0), .007, .0185, (1,.45,1)) for x in (1,-1)], .004, 0, None, .0042)
            for z in (1.075, .985): teil('knopf', [ell('spine', A(.0,-.1215*sp.get('fuelle',1)-.006,z)*u, A(.009,.006,.009))], .001, 0, None, .003)
            for S in 'LR': d = nrm(J['ha'+S]-J['fa'+S]); teil('hemd', [cap('fa'+S, J['ha'+S]-d*.03, J['ha'+S]+d*.006, .036*u*(.86 if f else 1))], .004, 0, None, .0065)
        else:
            teil(sp.get('stoff', 'stoff'), jack, .030, ve+.004, lambda p: p[...,2]-1.462*u-.2*np.abs(p[...,0])*0)
            if kl == 'pulli': kr = [cap('neck', A(.056*np.sin(a),.016-.052*np.cos(a),1.462)*u, A(.056*np.sin(a+.35),.016-.052*np.cos(a+.35),1.462)*u, .013*u) for a in np.arange(0, 6.28, .35)]; teil('revers', kr, .01, 0, None, .008)
        teil('hose', beine+[p for p in rumpf if p[1] == 'pelvis'], .025, .004 if kl in ('anzug','frack') else .010, lambda p: np.maximum(p[...,2]-(np.where((p[...,1] < 0) & (np.abs(p[...,0]) < .075*u), 1.02, .915) if kl in ('anzug', 'frack') else 1.02)*u, .055*u-p[...,2]))
    else:  # Kleider: schulterfrei oder mit Aermeln
        teil('haut', rumpf+arme if kl != 'robe_lang' else [p for p in rumpf], .032, 0, lambda p: np.where(np.abs(p[...,0]) > .215*u, -.05, 1.05*u-p[...,2]), hb*.85)
        nl = lambda p: 1.325*u+.022*np.cos(np.clip(p[...,0]/(.07*u), -3.1, 3.1)*np.pi)*-1*(p[...,1] < 0)-.05*(p[...,1] >= 0)*ss(0,.08,p[...,1])
        teil(sp.get('stoff', 'pailletten'), [p for p in rumpf if p[1] != 'neck'], .032, .0055, lambda p: np.maximum(p[...,2]-nl(p), .90*u-p[...,2]), hb*.85)
        for x in (1, -1): teil(sp.get('stoff', 'pailletten'), [cap('chest', A(x*.075,-.105,1.315)*u, A(x*.098,-.030,1.448)*u, .0085*u), cap('chest', A(x*.098,-.030,1.448)*u, A(x*.085,.075,1.33)*u, .0085*u)], .01, .001, None, .006)
        if kl == 'robe_lang': teil(sp.get('stoff', 'pailletten'), arme+[cap('chest', A(-.150,.012,1.412)*u, A(.150,.012,1.412)*u, .046*u)], .03, .006)
        teil('haut', beine, .025, 0, lambda p: np.maximum(p[...,2]-.96*u, .05*u-p[...,2]))
    # Schuhe
    for S, x in (('L', 1), ('R', -1)):
        fo = J['fo'+S]; b = 'fo'+S; q = A(fo[0], fo[1], 0)
        if f and kl not in ('pulli', 'hemd', 'anzug'):
            teil('schuh', [cap(b, q+A(0,.022,.058)*u, q+A(0,-.085,.022)*u, .027*u, .030*u, (1,1,.75)), cap(b, q+A(0,-.085,.022)*u, q+A(0,-.140,.018)*u, .030*u, .018*u, (1,1,.7)), cap(b, q+A(0,.040,.055)*u, q+A(0,.046,.004)*u, .010*u, .0055*u)], .012, 0, lambda p: -p[...,2], .0065)
        else:
            teil('schuh', [cap(b, q+A(0,.030,.042)*u, q+A(0,-.070,.036)*u, .040*u, .042*u, (1,1,.85)), cap(b, q+A(0,-.070,.036)*u, q+A(0,-.165,.028)*u, .042*u, .032*u, (1,1,.75)), cap('sh'+S, q+A(0,.012,.075)*u, q+A(0,.012,.11)*u, .042*u, .040*u)], .014, 0, lambda p: -p[...,2], .0075)
    if sp.get('federn'):
        V, Fs, Ws = [], [], []; k0 = 0
        for ring, (n, L, z, tilt) in enumerate(((22,.21,1.455,.35), (20,.17,1.468,.75), (16,.12,1.478,1.15))):
            for q in range(n):
                a = q/n*2*np.pi+ring*.17
                if np.cos(a) > .80: continue
                o = A(np.sin(a), -np.cos(a)*.8, 0); base = A(0,.012,z)*u+o*.070*u; d = nrm(o+A(0,0,tilt-.55*(np.abs(np.sin(a)))+rng.normal()*.08)); sd = nrm(np.cross(d, A(0,0,1))); l = L*(.8+.35*rng.random()); m = 7
                t = np.linspace(0, 1, m); wd = .026*np.sin(np.pi*np.clip(t*.92+.06, 0, 1))**.7; ce = base+d*(t*l)[:, None]+A(0,0,-1)*(t**2.2*l*.35)[:, None]
                v = np.concatenate([ce+sd*wd[:, None]+A(0,0,-.004), ce+A(0,0,.004), ce-sd*wd[:, None]+A(0,0,-.004)]); fs = []
                for i in range(m-1):
                    for r in (0, 1): a0 = r*m+i; fs += [(a0, a0+1, a0+m+1), (a0, a0+m+1, a0+m)]
                T.append(('feder%d' % ((q+ring) % 3), v, np.array(fs), rigid(v, 'chest')))
    if sp.get('schmuck'):
        c = [A(.078*np.sin(a), -.058*np.cos(a)-.012, 1.425-.030*np.cos(a)+.012)*u for a in np.linspace(-1.9, 1.9, 23)]; teil('schmuck', [ell('chest', p, (.0062,)*3) for p in c], .001, 0, None, .0032)
        for x in (1, -1): p = hs+A(x*.092,.008,-.045)*ks; T.append(('schmuck', *(lambda m: (m[0], m[1], rigid(m[0], 'head')))(Grid(p-.024, p+.012, .0032).add([ell('head', p, (.006,)*3), ell('head', p+A(0,0,-.014), (.0045,.0045,.009))], .002).mesh())))
    if sp.get('stern'):
        p = hs+A(.045,.070,.120)*ks; T.append(('schmuck', *(lambda m: (m[0], m[1], rigid(m[0], 'head')))(Grid(p-.03, p+.03, .0032).add([cap('head', p, p+A(np.cos(a)*.022, .004, np.sin(a)*.022), .006, .0018) for a in np.arange(5)*2*np.pi/5+.3], .002).mesh())))
    # zusammenfassen
    mats = []; VV, FF, WW, MM = [], [], [], []; n = 0
    for nm, v, F, W in T:
        used, inv = np.unique(F, return_inverse=True); 
        if not len(used): continue
        if nm not in mats: mats.append(nm)
        VV.append(v[used]); FF.append(inv.reshape(-1, 3)+n); WW.append(W[used]); MM.append(np.full(len(F), mats.index(nm))); n += len(used)
    out = dict(v=np.concatenate(VV).astype(np.float32), f=np.concatenate(FF).astype(np.int32), w=np.concatenate(WW).astype(np.float32), m=np.concatenate(MM).astype(np.int32), mats=np.array(mats), J=np.array([J[b] for b in B]), s=s)
    return out

# ---- Posen ----
def basis(d, n):
    y = nrm(d); x = nrm(n-(n@y)*y); return np.stack([x, y, np.cross(x, y)], 1)
def rot(ax, a):
    ax = nrm(np.array(ax, float)); K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
rz = lambda a: rot((0,0,1), a); rx = lambda a: rot((1,0,0), a); ry = lambda a: rot((0,1,0), a)
def ik(a, t, l1, l2, pole):
    d = t-a; L = np.linalg.norm(d); L2 = np.clip(L, abs(l1-l2)+.02, (l1+l2)*.998); d = d/(L+1e-9); ca = np.clip((l1*l1+L2*L2-l2*l2)/(2*l1*L2), -1, 1)
    p = pole-(pole@d)*d; p = nrm(p); m = a+d*l1*ca+p*l1*np.sqrt(1-ca*ca); return m, a+d*L2, np.cross(d, p)
def pose(J, s, root, yaw, hz=0., kipp=(0,0,0), wirbel=(0,0,0), brust=(0,0,0), kopfr=(0,0,0), haende=None, fuesse=None, pole=None, handrot=None, kiefer=0., lid=(0.,0.), knie=None):
    """Liefert 4x4-Matrizen je Knochen. Winkel = (vor, seite, drehung); haende/fuesse in Weltkoordinaten."""
    J = {b: J[i] for i, b in enumerate(B)}; M = np.zeros((len(B), 3, 4))
    R3 = lambda k: rz(k[2])@ry(k[1])@rx(-k[0]); R = rz(yaw)
    def setz(b, pos, rot_): M[BI[b], :, :3] = rot_; M[BI[b], :, 3] = pos-rot_@J[b]
    Rp = R@R3(kipp); pp = np.array([root[0], root[1], (root[2] if len(root) > 2 else 0)+J['pelvis'][2]+hz]); setz('pelvis', pp, Rp)
    Rs = Rp@R3(wirbel); ps = pp+Rp@(J['spine']-J['pelvis']); setz('spine', ps, Rs); Rc = Rs@R3(brust); pc = ps+Rs@(J['chest']-J['spine']); setz('chest', pc, Rc)
    k = np.array(kopfr); Rn = Rc@R3(k*.4); pn = pc+Rc@(J['neck']-J['chest']); setz('neck', pn, Rn); Rh = Rn@R3(k*.6); ph = pn+Rn@(J['head']-J['neck']); setz('head', ph, Rh)
    setz('jaw', ph+Rh@(J['jaw']-J['head']), Rh@rx(-kiefer))
    for i, S in enumerate('LR'):
        setz('lid'+S, ph+Rh@(J['lid'+S]-J['head']), Rh@rx(lid[i])); x = 1 if S == 'L' else -1
        ua, fa, ha = J['ua'+S], J['fa'+S], J['ha'+S]; a = pc+Rc@(ua-J['chest']); l1, l2 = np.linalg.norm(fa-ua), np.linalg.norm(ha-fa)
        t = haende[i] if haende is not None and haende[i] is not None else a+R@(A(x*.10,-.10,-.50)*s); po = R@A(*(pole[i] if pole is not None and pole[i] is not None else (x*.45,.6,-.55)))
        m, e, n = ik(a, np.asarray(t, float), l1, l2, po); d0 = nrm(ha-ua); n0 = np.cross(d0, nrm(A(x*.0,1.,0))); B0 = basis(d0, n0)
        setz('ua'+S, a, basis(m-a, n)@B0.T); Rf = basis(e-m, n)@B0.T; setz('fa'+S, m, Rf); hr = handrot[i] if handrot is not None and handrot[i] is not None else (0,0,0)
        Rha = Rf@B0@rot((0,1,0), hr[2])@rot((1,0,0), hr[0])@rot((0,0,1), hr[1])@B0.T; setz('ha'+S, e, Rha)
        th, sh, fo = J['th'+S], J['sh'+S], J['fo'+S]; a = pp+Rp@(th-J['pelvis']); l1, l2 = np.linalg.norm(sh-th), np.linalg.norm(fo-sh); ft = fuesse[i]
        fy = ft[1]; pos = np.asarray(ft[0], float)+A(0,0,fo[2]); kp = rz(fy)@A(x*.12,-1.,0) if knie is None or knie[i] is None else R@A(*knie[i])
        m, e, n = ik(a, pos, l1, l2, kp); d0 = nrm(fo-th); n0 = np.cross(d0, A(0,-1,0)); B1, B2 = basis(sh-th, n0), basis(fo-sh, n0)
        setz('th'+S, a, basis(m-a, n)@B1.T); setz('sh'+S, m, basis(e-m, n)@B2.T); setz('fo'+S, e, rz(fy)@rx(ft[2] if len(ft) > 2 else 0.))
    return M
def haut(fg, M):
    v = fg['v']; return np.einsum('nb,bij,nj->ni', fg['w'], M[:, :, :3], v, optimize=True)+fg['w']@M[:, :, 3]
# ---- Rock: Netz, das jedes Bild neu berechnet wird ----
class Rock:
    def __init__(s, laenge, r0, r1, wellen, nu=72, nv=16, stufen=0, z0=.02):
        s.L, s.r0, s.r1, s.w, s.nu, s.nv, s.st, s.z0 = laenge, r0, r1, wellen, nu, nv, stufen, z0
        i, j = np.meshgrid(np.arange(nv-1), np.arange(nu), indexing='ij'); q = np.stack([i*nu+j, i*nu+(j+1)%nu, (i+1)*nu+(j+1)%nu, (i+1)*nu+j], -1).reshape(-1, 4)
        s.f = np.concatenate([q[:, [0,2,1]], q[:, [0,3,2]]]); s.dreh = 0.; s.vz = np.zeros(2); s.flug = 0.
    def netz(s, Mp, omega=0., vel=(0,0), dt=.04, knie=()):
        k = 1-np.exp(-dt*7); s.flug += (min(1.15, abs(omega)*.17)-s.flug)*k; s.dreh += (np.clip(omega*.10, -.9, .9)-s.dreh)*k; s.vz += (np.array(vel)-s.vz)*k
        t = np.linspace(0, 1, s.nv)[:, None]; a = np.arange(s.nu)[None]/s.nu*2*np.pi; R, o = Mp[:, :3], Mp[:, 3]
        r = s.r0+(s.r1-s.r0)*t**.85; r = r*(1+s.flug*.75*t)+.016*np.sin(a*s.w)*t**.8*(1+.5*s.flug); r = r+(.012*np.sin(a*s.w*2+1.3)*(t > .55)*t if s.st else 0)
        fall = s.L*np.sqrt(np.clip(1-(.62*min(1, s.flug)*t)**2, .2, 1))*t; aw = a+s.dreh*t**1.3*1.1
        ell = 1-.22*(1-t)**2; x, y, z = r*np.cos(aw), r*np.sin(aw)*ell, s.z0-fall
        c = np.stack([x, y, z*np.ones_like(x)], -1)
        yaw = np.arctan2(R[1, 0], R[0, 0]); up = R[:, 2]*.6+A(0,0,1)*.4; up = nrm(up); X_ = basis(up, R[:, 0])[:, 0]; Rr = np.stack([X_, np.cross(up, X_), up], 1)
        hip = o+R@s.anker; w = c@Rr.T+hip; w[..., :2] -= s.vz*t[..., None]**1.6*.16*s.L
        for kn in knie:  # Stoff weicht Knien und Schuhen aus
            d = w-kn[0]; l = np.linalg.norm(d[..., :2], axis=-1); g = np.exp(-((w[..., 2]-kn[0][2])/.22)**2); aus = np.linalg.norm(kn[0][:2]-hip[:2]); ri = (kn[0][:2]-hip[:2])/(aus+1e-6)
            pr = (w[..., :2]-hip[:2])@ri; b = np.clip(aus+kn[1]-pr, 0, .4)*g*np.clip(pr/(np.linalg.norm(w[..., :2]-hip[:2], axis=-1)+1e-6), 0, 1)**2; w[..., :2] += b[..., None]*ri
        w[..., 2] = np.maximum(w[..., 2], .012); return w.reshape(-1, 3).astype(np.float32)
