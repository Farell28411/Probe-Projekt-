"""Eigenes Weihnachts-Tanzstudio in Blender: Parkett, Treppe, LED-Wand, Tannen, Raenge, Jurypult, Licht."""
import bpy, bmesh, math, numpy as np
from mathutils import Matrix, Vector
from stoffe import lin
TR = math.radians; PULT = (-8.0, 1.3); STUFE = .36; Y0 = 10.4; HOEHE = .96
def boden(x, y):
    if abs(x) > 2.9 or y < 8.24: return 0.
    return HOEHE if y >= Y0 else max(0., HOEHE-.16*(math.floor((Y0-y)/STUFE)+1))
def mat(n, farbe='808080', rough=.5, metal=0., em=0., coat=0., sample=False):
    m = bpy.data.materials.new(n); m.use_nodes = True; I = m.node_tree.nodes['Principled BSDF'].inputs; c = (*lin(farbe), 1)
    I['Base Color'].default_value = c; I['Roughness'].default_value = rough; I['Metallic'].default_value = metal; I['Coat Weight'].default_value = coat
    if em: I['Emission Color'].default_value = c; I['Emission Strength'].default_value = em; I['Base Color'].default_value = (0, 0, 0, 1)
    if not sample:
        try: m.cycles.emission_sampling = 'NONE'
        except Exception: pass
    return m
def bild(m, pfad, em=0.):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(pfad); nt.links.new(t.outputs[0], b.inputs['Emission Color' if em else 'Base Color'])
    if em: b.inputs['Emission Strength'].default_value = em; b.inputs['Base Color'].default_value = (0, 0, 0, 1)
    return m
def netz(n, v, f, m, glatt=False, loc=(0,0,0), uv=None, col=None):
    me = bpy.data.meshes.new(n); me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(map(int, q)) for q in f]); me.materials.append(m)
    if glatt: me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    if uv is not None: l = me.uv_layers.new(); idx = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', idx); l.data.foreach_set('uv', np.asarray(uv, np.float32)[idx].ravel())
    o = bpy.data.objects.new(n, me); o.location = loc; (col or bpy.context.scene.collection).objects.link(o); return o
def kopie(o, loc, rot=0., sc=1.):
    c = bpy.data.objects.new(o.name, o.data); c.location = loc; c.rotation_euler = (0, 0, rot); c.scale = (sc,)*3 if np.isscalar(sc) else sc; bpy.context.scene.collection.objects.link(c); return c
def kasten(n, s, loc, m, rot=0.):
    x, y, z = [q/2 for q in s]; v = [(a, b, c) for c in (-z, z) for a, b in ((-x,-y),(x,-y),(x,y),(-x,y))]; o = netz(n, v, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], m, loc=loc); o.rotation_euler = (0, 0, rot); return o
_ico = {}
def ico(sub):
    if sub not in _ico:
        b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1); b.verts.ensure_lookup_table(); _ico[sub] = (np.array([v.co[:] for v in b.verts]), np.array([[v.index for v in f.verts] for f in b.faces])); b.free()
    return _ico[sub]
def kugeln(n, P, r, m, sub=1, glatt=True):
    V, F = ico(sub); P = np.asarray(P, float); r = np.broadcast_to(r, len(P)); v = (V[None]*r[:, None, None]+P[:, None]).reshape(-1, 3); f = (F[None]+np.arange(len(P))[:, None, None]*len(V)).reshape(-1, 3); return netz(n, v, f, m, glatt)
def rohr(n, pts, r, m, zu=False, k=8):
    P = np.asarray(pts, float); N = len(P); T = np.roll(P, -1, 0)-np.roll(P, 1, 0) if zu else np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)+1e-9
    up = np.where(np.abs(T[:, 2:]) > .9, [[1., 0, 0]], [[0, 0, 1.]]); a = np.cross(T, up); a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(T, a); t = np.arange(k)/k*2*np.pi
    v = (P[:, None]+r*(np.cos(t)[None, :, None]*a[:, None]+np.sin(t)[None, :, None]*b[:, None])).reshape(-1, 3); f = [(i*k+j, i*k+(j+1) % k, ((i+1) % N)*k+(j+1) % k, ((i+1) % N)*k+j) for i in range(N if zu else N-1) for j in range(k)]; return netz(n, v, f, m, True)
def bogen(n, r0, r1, a0, a1, z0, z1, m, seg=96, c=(0, 0)):
    a = np.linspace(a0, a1, seg+1); v = [(c[0]+r*math.cos(t), c[1]+r*math.sin(t), z) for t in a for r, z in ((r0, z0), (r0, z1), (r1, z1), (r1, z0))]; f = []
    for i in range(seg): p, q = i*4, i*4+4; f += [(p, p+1, q+1, q), (p+1, p+2, q+2, q+1), (p+2, p+3, q+3, q+2)]
    return netz(n, v, f+[(3, 2, 1, 0), (seg*4, seg*4+1, seg*4+2, seg*4+3)], m)

def tanne(rng, M, hoehe=3.4, n=5200):
    """Tannenbaum aus Zweigen mit Nadelfaechern."""
    V, F = [], []; k = 0; t = rng.random(n)**.75; a = rng.random(n)*2*np.pi; z = hoehe*(.08+.90*(1-t)); R = hoehe*.36*t**.9+.03; lag = .78+.22*np.abs(np.sin(z*9.5)); r = R*lag*(.72+.28*rng.random(n))
    for i in range(n):
        o = np.array([math.cos(a[i]), math.sin(a[i]), 0]); p = o*r[i]*.55+(0, 0, z[i]+.03); q = o*r[i]+(0, 0, z[i]-.10*t[i]-.02); s = np.array([-o[1], o[0], 0])*(.030+.05*t[i]); h = np.array([0, 0, .035])
        V += [p, (p+q)/2+s, q, (p+q)/2-s, (p+q)/2+h]; F += [(k, k+1, k+4), (k+1, k+2, k+4), (k+2, k+3, k+4), (k+3, k, k+4)]; k += 5
    b = netz('tanne', V, F, M['nadel']); hi = lambda m, f: [(R_*math.cos(w)*f, R_*math.sin(w)*f, hoehe*(.08+.90*(1-u))-.07*u) for u, w in zip(rng.random(m)**.7, rng.random(m)*6.283) for R_ in [hoehe*.36*u**.9*.98+.03]]
    L = kugeln('lichter', hi(210, .97), .017, M['licht'], 1); teile = [b, L]
    for f, m in (('rot', 34), ('gold', 34)): teile.append(kugeln('kugel_'+f, hi(m, .96), rng.uniform(.045, .075, m), M['kugel_'+f], 2))
    st = [(math.cos(i*math.pi/5+math.pi/2)*(.20 if i % 2 == 0 else .085), 0, math.sin(i*math.pi/5+math.pi/2)*(.20 if i % 2 == 0 else .085)) for i in range(10)]; v = [(x, 0, z+hoehe*1.02) for x, _, z in st]+[(0, -.05, hoehe*1.02), (0, .05, hoehe*1.02)]
    teile.append(netz('spitze', v, [(i, (i+1) % 10, 10) for i in range(10)]+[((i+1) % 10, i, 11) for i in range(10)], M['stern'])); teile.append(rohr('stamm', [(0, 0, 0), (0, 0, .4)], .07, M['holz'])); return teile
def girlande(pts, M, rng, dicke=.12, dichte=150, licht=11):
    P = np.asarray(pts, float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); ges = L[-1]; ort = lambda s: np.stack([np.interp(s, L, P[:, i]) for i in range(3)], -1)
    n = int(ges*dichte); c = ort(rng.random(n)*ges); d = rng.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); s = np.cross(d, rng.normal(size=(n, 3))); s /= np.linalg.norm(s, axis=1, keepdims=True); e = c+d*dicke*rng.uniform(.7, 1.25, n)[:, None]; w = s*dicke*.20
    netz('girlande', np.stack([c-w, c+w, e], 1).reshape(-1, 3), np.arange(3*n).reshape(-1, 3), M['nadel']); m = int(ges*licht); q = rng.normal(size=(m, 3)); q /= np.linalg.norm(q, axis=1, keepdims=True); kugeln('gl', ort(np.linspace(0, ges, m))+q*dicke*.95, .016, M['licht'])
    m = max(3, int(ges*2.4)); q = rng.normal(size=(m, 3)); q /= np.linalg.norm(q, axis=1, keepdims=True); kugeln('gk', ort((np.arange(m)+.5)/m*ges)+q*dicke*.8, .055, M['kugel_rot'], 2)

def studio(tex, rng=np.random.default_rng(11)):
    s = bpy.context.scene; M = dict(nadel=mat('nadel', '1d4a26', .6), licht=mat('licht', 'ffc672', em=9), kugel_rot=mat('kr', 'b30f1e', .12, .55), kugel_gold=mat('kg', 'e0a83a', .14, .9), stern=mat('stern', 'ffd98a', em=6), holz=mat('holz', '4a2d18', .6),
        schwarz=mat('schwarz', '0a0b10', .13, coat=.4), dunkel=mat('dunkel', '12131c', .5), kante=mat('kante', 'ffd9a0', em=5), kante_b=mat('kante_b', '7fc4ff', em=4), truss=mat('truss', '3a3d45', .35, .9), gold=mat('gold', 'd9a441', .22, .95), sitz=mat('sitz', '6e0f1f', .8), weiss=mat('weiss', 'f3f1ec', .4), schnee=mat('schnee', 'ffffff', .6, em=.9), kerze=mat('kerze', 'fff0c8', em=14))
    # Boden
    n = 128; a = np.arange(n)/n*2*np.pi; v = [(0, 0, .012)]+[(7.4*math.cos(t), 7.4*math.sin(t), .012) for t in a]; p = bild(mat('parkett', rough=.16, coat=.5), f'{tex}/parkett.png'); p.node_tree.nodes['Principled BSDF'].inputs['Coat Roughness'].default_value = .06
    netz('parkett', v, [(0, i+1, (i+1) % n+1) for i in range(n)], p, uv=[(x/15.2+.5, .5-y/15.2) for x, y, _ in v]); kasten('boden', (46, 46, .1), (0, 0, -.05), M['schwarz']); rohr('ring', [(7.46*math.cos(t), 7.46*math.sin(t), .02) for t in a], .022, M['kante'], True)
    # Treppe + Podest
    for i in range(6):
        y1 = Y0-STUFE*i; h = HOEHE-.16*(i+1)
        if i == 0: kasten('podest', (18, 4.2, HOEHE), (0, Y0+2.1, HOEHE/2), M['schwarz']); kasten('kp', (6.0, .02, .03), (0, Y0-.012, HOEHE-.02), M['kante'])
        if h > 0: kasten('stufe', (6.0, STUFE*(1), h), (0, y1-STUFE/2, h/2), M['schwarz']); kasten('ks', (6.0, .02, .03), (0, y1-STUFE-.012, h-.02), M['kante'])
    for x in (-3.25, 3.25):
        girlande([(x, Y0+.3, 1.85), (x, Y0-.6, 1.65), (x, 8.3, .92)], M, rng, .10); 
        for y, z in ((Y0+.3, 1.8), (8.3, .9)): rohr('pf', [(x, y, 0), (x, y, z)], .035, M['gold'])
    # LED-Wand
    b = np.linspace(-1, 1, 41); v = [(8.6*t, 14.1-1.1*t*t, z) for t in b for z in (.95, 7.9)]; netz('wand', v, [(2*i+2, 2*i, 2*i+1, 2*i+3) for i in range(40)], bild(mat('wandm', em=1, sample=True), f'{tex}/wand.png', 1.15), uv=[((t+1)/2, z) for t in b for z in (0, 1)])
    # Lichterbogen
    for r, dk in ((2.75, .16),): girlande([(r*math.cos(t), 11.3, HOEHE+1.55+r*math.sin(t)*.92) for t in np.linspace(0, math.pi, 30)][::-1]+[(r, 11.3, HOEHE)], M, rng, dk, 260, 16); girlande([(-r, 11.3, HOEHE), (-r, 11.3, HOEHE+1.55)], M, rng, dk, 260, 16)
    rohr('neon', [(2.42*math.cos(t), 11.25, HOEHE+1.55+2.42*math.sin(t)*.92) for t in np.linspace(0, math.pi, 40)], .03, M['kante'])
    # Tannen und Geschenke
    T = tanne(rng, M); erste = True
    for x, y, z, sc in ((-4.6,9.2,0,1.12), (4.6,9.2,0,1.12), (-6.7,8.3,0,.86), (6.7,8.3,0,.86), (-6.2,11.4,HOEHE,1.2), (6.2,11.4,HOEHE,1.2), (-10.6,4.4,0,1.15), (9.0,6.6,0,1.0), (-10.3,-1.5,0,.9)):
        w = rng.random()*6
        for o in T:
            if erste: o.location = (x, y, z); o.rotation_euler = (0, 0, w); o.scale = (sc,)*3
            else: kopie(o, (x, y, z), w, sc)
        erste = False
    far = [mat('g%d' % i, c, .35) for i, c in enumerate(('a8142a', '14603a', 'd8b04a', 'e9e4da', '22508a'))]
    for cx, cy in ((-4.4,7.9), (4.5,7.9), (-6.4,7.2), (6.4,7.2), (-9.6,3.9)):
        for _ in range(5):
            g = rng.uniform(.18, .42, 3); x, y, w = cx+rng.normal()*.45, cy+rng.normal()*.18, rng.random()*3; k = rng.integers(5); kasten('ge', g, (x, y, g[2]/2), far[k], w); kasten('gb', (g[0]*1.01, .035, g[2]*1.01), (x, y, g[2]/2), far[(k+2) % 5], w); kasten('gb', (.035, g[1]*1.01, g[2]*1.01), (x, y, g[2]/2), far[(k+2) % 5], w)
    # Raenge
    A0, A1 = TR(200), TR(376)
    for i in range(7):
        r = 9.1+i*1.0; h = .22+i*.36; bogen('rang', r, r+1.02, A0, A1, 0, h, M['dunkel']); rohr('rk', [(r-.004)*np.array([math.cos(t), math.sin(t), 0])+(0, 0, h-.03) for t in np.linspace(A0, A1, 90)], .012, M['kante_b' if i % 2 else 'kante'], k=5)
    lehne = netz('lehne', *(lambda P: (P[0], P[1]))(([(x, y, z) for z in (.42, .95) for x, y in ((-.25,.16),(.25,.16),(.25,.23),(-.25,.23))]+[(x, y, z) for z in (.34, .44) for x, y in ((-.25,-.28),(.25,-.28),(.25,.2),(-.25,.2))], [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(11,10,9,8),(12,13,14,15),(8,9,13,12),(9,10,14,13),(10,11,15,14),(11,8,12,15)])), M['sitz']); lehne.location = (0, 0, -50)
    plaetze = []
    for i in range(7):
        r = 9.72+i*1.0; h = .22+i*.36; m = int((A1-A0-.06)*r/.66)
        for j in range(m):
            t = A0+.03+(j+.5+(.5 if i % 2 else 0))/(m+.5)*(A1-A0-.06)
            if any(abs(t-TR(g))*r < .55 for g in (236, 288, 340)): continue
            p = (r*math.cos(t), r*math.sin(t), h); w = t-math.pi/2; kopie(lehne, p, w); plaetze.append((*p, w))
    # Vorhang und Sternenhimmel
    a = np.linspace(TR(150), TR(395), 700); r = 18.2+.16*np.sin(a*150)+.06*np.sin(a*317); v = [(q*math.cos(t), q*math.sin(t), z) for t, q in zip(a, r) for z in (0, 9.5)]; netz('vorhang', v, [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(699)], mat('vorhang', '16245c', .7), True)
    t = rng.uniform(TR(152), TR(393), 1500); kugeln('sterne', np.stack([17.85*np.cos(t), 17.85*np.sin(t), rng.uniform(1.5, 9.2, 1500)], 1), rng.uniform(.012, .035, 1500), mat('sterne', 'ffe2b0', em=7), 1)
    for g in range(200, 380, 15):
        p, q = TR(g), TR(g+15); pts = [(17.6*math.cos(w), 17.6*math.sin(w), 7.4-1.1*math.sin(math.pi*k/14)) for k, w in enumerate(np.linspace(p, q, 15))]; girlande(pts, M, rng, .20, 90, 7)
    for x in (-1, 1): kasten('seite', (5.5, .2, 9), (x*12.0, 11.0, 4.5), mat('seite', '1a1030', .7), x*-.55)
    kasten('decke', (46, 46, .2), (0, 0, 10.2), mat('decke', '07070b', .9))
    # Traversen, Scheinwerfer, Leuchtstern
    for r, z in ((7.2, 7.6), (7.2, 7.95), (6.85, 7.77)): rohr('trav', [(r*math.cos(t), r*math.sin(t), z) for t in np.linspace(0, 2*np.pi, 97)[:-1]], .028, M['truss'], True)
    rohr('zz', [((7.2 if k % 2 else 6.85)*math.cos(k*np.pi/60), (7.2 if k % 2 else 6.85)*math.sin(k*np.pi/60), 7.95 if k % 4 < 2 else 7.62) for k in range(120)], .012, M['truss'], True, 5)
    V, F = ico(2); c = V[F].mean(1); c /= np.linalg.norm(c, axis=1, keepdims=True); sp, sf, k = [], [], 0
    for i in range(0, len(F)): L = 1.05 if i % 4 == 0 else .72; sp += [*(V[F[i]]*.32), c[i]*L]; sf += [(k, k+1, k+3), (k+1, k+2, k+3), (k+2, k, k+3)]; k += 4
    ls = netz('leuchtstern', sp, sf, mat('ls', 'ffcf7a', em=2.6), loc=(0, .8, 6.3)); rohr('kabel', [(0, .8, 6.9), (0, .8, 10)], .012, M['truss'])
    for i in range(10): t = i/10*2*np.pi+.2; kopie(ls, (5.2*math.cos(t), 5.2*math.sin(t)+.4, 6.6+.5*math.sin(i*2.3)), t, .34); rohr('kab', [(5.2*math.cos(t), 5.2*math.sin(t)+.4, 6.7+.5*math.sin(i*2.3)), (5.2*math.cos(t), 5.2*math.sin(t)+.4, 10)], .006, M['truss'], k=4)
    # Jurypult (Blick nach +X)
    px, py = PULT; W = 4.4; kasten('pult', (.62, W, .06), (px, py, .80), M['gold']); kasten('pk', (.50, W-.1, .76), (px-.02, py, .39), M['schwarz']); v = [(px+.262, py+q*(W/2-.12), z) for z in (.08, .74) for q in (-1, 1)]
    netz('pf', v, [(0, 1, 3, 2)], bild(mat('pfm', em=1), f'{tex}/pult.png', 1.5), uv=[(0,0),(1,0),(0,1),(1,1)]); girlande([(px+.31, py-W/2+k*W/36, .74-.13*abs(math.sin(k*math.pi/12))) for k in range(37)], M, rng, .07, 230, 14)
    kasten('pl', (.03, W, .025), (px+.29, py, .05), M['kante'])
    for q in (-1.42, 0, 1.42):
        y = py+q; kasten('jl', (.10, .56, .72), (px-1.12, y, .86), M['sitz']); kasten('js', (.52, .56, .10), (px-.86, y, .44), M['sitz']); rohr('jf', [(px-.86, y, 0), (px-.86, y, .42)], .04, M['gold'])
        rohr('glas', [(px-.02, y+.33, .83), (px-.02, y+.33, .95)], .032, M['weiss']); 
    for q in (-.71, .71, -2.05, 2.05): rohr('ke', [(px+.05, py+q, .83), (px+.05, py+q, .83+.16)], .035, M['kugel_rot']); kugeln('fl', [(px+.05, py+q, 1.02)], .018, M['kerze'], 2)
    return M, plaetze

def licht(name, art, loc, ziel, e, farbe, size=1., spot=.8, blend=.6):
    l = bpy.data.lights.new(name, art); l.energy = e; l.color = lin(farbe)
    if art == 'AREA': l.shape = 'DISK'; l.size = size
    if art == 'SPOT': l.spot_size = spot; l.spot_blend = blend; l.shadow_soft_size = size
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(ziel)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def strahl(farbe, st):
    """Lichtkegel als durchsichtige Huelle, nur fuer die Kamera sichtbar."""
    m = bpy.data.materials.new('strahl'); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; N.clear(); o = N.new('ShaderNodeOutputMaterial'); a = N.new('ShaderNodeAddShader'); t = N.new('ShaderNodeBsdfTransparent'); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*lin(farbe), 1)
    g = N.new('ShaderNodeTexCoord'); x = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['UV'], x.inputs[0]); w = N.new('ShaderNodeLayerWeight'); w.inputs[0].default_value = .5; inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; L.new(w.outputs['Facing'], inv.inputs[1]); p = N.new('ShaderNodeMath'); p.operation = 'POWER'; p.inputs[1].default_value = 2.2; L.new(inv.outputs[0], p.inputs[0])
    q = N.new('ShaderNodeMath'); q.operation = 'POWER'; q.inputs[1].default_value = 1.6; L.new(x.outputs['Y'], q.inputs[0]); mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L.new(p.outputs[0], mu.inputs[0]); L.new(q.outputs[0], mu.inputs[1]); m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = st; L.new(mu.outputs[0], m2.inputs[0]); L.new(m2.outputs[0], e.inputs[1]); L.new(t.outputs[0], a.inputs[0]); L.new(e.outputs[0], a.inputs[1]); L.new(a.outputs[0], o.inputs[0]); m.cycles.emission_sampling = 'NONE'
    k = 28; v = [(r*math.cos(i/k*2*math.pi), r*math.sin(i/k*2*math.pi), z) for r, z in ((.09, 0), (.95, -9.)) for i in range(k)]; ob = netz('strahl', v, [(i, (i+1) % k, k+(i+1) % k, k+i) for i in range(k)], m, True, uv=[(0, 1)]*k+[(0, 0)]*k)
    for a_ in ('visible_shadow', 'visible_diffuse', 'visible_glossy', 'visible_transmission'): setattr(ob, a_, False)
    return ob
