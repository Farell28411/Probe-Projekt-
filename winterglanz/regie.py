"""Regie: Zeitplan, Choreografie, Kamera, Rendern.
python regie.py <arbeitsordner> <ausgabe> <bildliste|start-ende> [breite] [samples]"""
import sys, os, json, math, time, warnings; warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
import figuren as fg, besetzung as bs, studio as st
from figuren import A, rz, ss, nrm
from stoffe import material, lin
FPS = 25; TAU = 2*np.pi
W0, OUT, SEL = sys.argv[1:4]; BR = int(sys.argv[4]) if len(sys.argv) > 4 else 1024; SAM = int(sys.argv[5]) if len(sys.argv) > 5 else 8
Z = json.load(open(f'{W0}/ton/zeiten.json')); T, SPR = Z['T'], Z['sprache']
if '-' in SEL: a, b = SEL.split('-'); BILDER = range(int(a), min(int(b), int(T['ende']*FPS)))
else: BILDER = [int(float(x)*FPS) for x in SEL.split(',')]
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; COL = S.collection
M, PLAETZE = st.studio(f'{W0}/tex')

# ---------- Darsteller ----------
class Akteur:
    def __init__(s, rolle, name, rock=None):
        s.n = name; s.d = dict(np.load(f'{W0}/figk/{name}.npz')); s.J, s.s = s.d['J'], float(s.d['s']); me = bpy.data.meshes.new(rolle); me.from_pydata(s.d['v'].tolist(), [], s.d['f'].tolist())
        me.polygons.foreach_set('material_index', s.d['m']); me.polygons.foreach_set('use_smooth', np.ones(len(s.d['f']), bool)); far = bs.C[name][1]
        for m in s.d['mats']: me.materials.append(material(name, str(m), far) if far else publikumsstoff(str(m)))
        s.me = me; s.o = bpy.data.objects.new(rolle, me); COL.objects.link(s.o); s.rock = None; s.seed = abs(hash(rolle)) % 1000 if False else sum(map(ord, rolle)); s.yaw0 = None
        if rock:
            s.rock = fg.Rock(*rock[0], **rock[1]); s.rock.anker = A(0, .008, 1.0)*s.s; rm = bpy.data.meshes.new(rolle+'_rock'); rm.from_pydata(np.zeros((s.rock.nu*s.rock.nv, 3)).tolist(), [], s.rock.f.tolist()); rm.polygons.foreach_set('use_smooth', np.ones(len(s.rock.f), bool)); rm.materials.append(material(name, 'stoff', far)); s.rm = rm; s.ro = bpy.data.objects.new(rolle+'_rock', rm); COL.objects.link(s.ro)
    def zeige(s, an):
        s.o.hide_render = bool(not an)
        if s.rock: s.ro.hide_render = not an
    def setze(s, P, neu=False):
        Mx = fg.pose(s.J, s.s, **P); s.Mx = Mx; s.me.vertices.foreach_set('co', fg.haut(s.d, Mx).astype(np.float32).ravel()); s.me.update()
        if s.rock:
            xy = np.array(P['root'][:2], float); om = 0. if neu or s.yaw0 is None else np.angle(np.exp(1j*(P['yaw']-s.yaw0)))*FPS; ve = np.zeros(2) if neu or s.yaw0 is None else (xy-s.xy0)*FPS; s.yaw0, s.xy0 = P['yaw'], xy
            if neu: s.rock.flug = s.rock.dreh = 0.; s.rock.vz[:] = 0
            B = fg.BI; kn = [(Mx[B['sh'+q]][:, :3]@s.J[B['sh'+q]]+Mx[B['sh'+q]][:, 3], .095) for q in 'LR']
            if s.rock.L > .8: kn += [(Mx[B['fo'+q]][:, :3]@(s.J[B['fo'+q]]+A(0,-.10,-.04))+Mx[B['fo'+q]][:, 3], .07) for q in 'LR']
            s.rm.vertices.foreach_set('co', s.rock.netz(Mx[0], om, ve, 1/FPS, kn).ravel()); s.rm.update()
    def kopfpos(s): return s.Mx[fg.BI['head']][:, :3]@(s.J[fg.BI['head']]+A(0,0,.06))+s.Mx[fg.BI['head']][:, 3]
    def lid(s, t, extra=0.):
        p = 2.6+(s.seed % 7)*.31; u = (t+s.seed*.37) % p; b = max(0, 1-abs(u-.09)/.09); return (.95*b+extra,)*2
_pm = {}
def publikumsstoff(teil):
    """Publikum: Farben wechseln je Instanz ueber Objektfarbe/Zufall."""
    if teil in _pm: return _pm[teil]
    if teil in ('auge','pupille','irisrand','zaehne','mund','wimpern','schuh','hemd','knopf','brille','iris'): _pm[teil] = material('pub', teil, {'iris': '4a3a28', 'brille': '18181a'}); return _pm[teil]
    m = st.mat('pub_'+teil, rough={'haut': .5, 'haar': .5}.get(teil, .8)); nt = m.node_tree; o = nt.nodes.new('ShaderNodeObjectInfo'); I = nt.nodes['Principled BSDF'].inputs
    if teil in ('haut', 'haar', 'braue', 'lippen'):
        r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'; pal = {'haut': ['f0c6a8','c68a62','e5b190','8a5a3c','f2ccb2','5d3a26','dda583'], 'lippen': ['c4585a','8e4038','b84a50','6e2e2c','c05a5c','4e2420','b04c4c']}.get(teil, ['2a1a10','15100e','8a5a2c','0e0b0a','c9a25a','120d0b','6a6a70'])
        for i, c in enumerate(pal): e = r.color_ramp.elements[i] if i < 2 else r.color_ramp.elements.new(i/7); e.position = i/7; e.color = (*lin(c), 1)
        nt.links.new(o.outputs['Random'], r.inputs[0]); nt.links.new(r.outputs[0], I['Base Color'])
    elif teil in ('hose', 'revers', 'fliege'): h = nt.nodes.new('ShaderNodeHueSaturation'); h.inputs['Value'].default_value = .35 if teil != 'fliege' else 1.4; nt.links.new(o.outputs['Color'], h.inputs['Color']); nt.links.new(h.outputs[0], I['Base Color'])
    else: nt.links.new(o.outputs['Color'], I['Base Color'])
    _pm[teil] = m; return m
ROCK_T = ((.60, .135, .36, 9), dict(nu=80, nv=12, stufen=1)); ROCK_R = lambda s_: ((1.0*s_, .150, .37, 7), dict(nu=88, nv=22))
TANZ = [(Akteur(f'tm{i}', f'tm{i%3}'), Akteur(f'tf{i}', f'tf{i%3}', ROCK_T)) for i in range(6)]
MOD = dict(mila=Akteur('mila', 'mila', ROCK_R(.965)), jonas=Akteur('jonas', 'jonas')); JURY = dict(valentin=Akteur('valentin', 'valentin'), rosalie=Akteur('rosalie', 'rosalie', ((.935, .172, .40, 8), dict(nu=88, nv=22))), konrad=Akteur('konrad', 'konrad'))
PUB = [Akteur(f'pub{i}', f'p{i}') for i in range(14)]
for p in PUB: p.o.location = (0, 0, -40)
rg = np.random.default_rng(21); PAL = ['a01c2c','1f5a3a','e8e2d4','24365e','6b1f3f','c79a3a','2a2c34','d9dde4','7a2a1a','3c6a78','b8342e','4a3566']; pf = np.array([p[:3] for p in PLAETZE]); v0 = -1; PUBO = []
for x, y, z, w in PLAETZE:
    k = rg.integers(14); k = (k+1) % 14 if k == v0 else k; v0 = k; o = bpy.data.objects.new('gast', PUB[k].me); COL.objects.link(o); o.location = (x, y, z); o.rotation_euler = (0, 0, w+rg.normal()*.10); q = rg.uniform(.95, 1.05); o.scale = (q,)*3; o.color = (*lin(PAL[rg.integers(12)]), 1); PUBO.append(o)
LEHNEN = [o for o in COL.objects if o.data and o.data.name == 'lehne' and o.location[2] > -10]
def mikro():
    a = st.rohr('mik', [(0, 0, -.10), (0, 0, .07)], .013, M['schwarz']); b = st.kugeln('mk', [(0, 0, .092)], .025, M['truss'], 2); a.parent = b; return b
MIK = dict(mila=mikro(), jonas=mikro()); KARTE = {k: st.kasten('karte', (.11, .006, .16), (0, 0, 0), M['weiss']) for k in MOD}

# ---------- Schritte ----------
class Gang:
    """Setzt Fuesse nacheinander auf und verhindert so rutschende Schritte."""
    def __init__(s, pfad, t0, t1, takt, breite=.10, hub=.07, huefte=None, raster=None):
        s.p, s.t0, s.k, s.hub = pfad, t0, takt, hub; n = int((t1-t0)/takt)+3; s.pl = []; cur = [None, None]
        def ziel(t, i):
            x, y, w = pfad(t); q = rz(w)@A((breite if i == 0 else -breite), 0, 0); y = y if raster is None else raster(y); return A(x+q[0], y+q[1], st.boden(x+q[0], y+q[1])), w
        cur = [ziel(t0, 0), ziel(t0, 1)]
        for j in range(n):
            i = j % 2; z = ziel(t0+(j+1.15)*takt, i); s.pl.append((i, cur[i], z, cur[1-i])); cur = list(cur); cur[i] = z
    def __call__(s, t):
        j = int(np.clip((t-s.t0)/s.k, 0, len(s.pl)-1)); u = np.clip((t-s.t0)/s.k-j, 0, 1); i, a, b, st_ = s.pl[j]; e = ss(.08, .92, u); d = np.linalg.norm((b[0]-a[0])[:2]); dz = abs(b[0][2]-a[0][2])
        h = np.sin(np.pi*u)*min(1, d/.18+.15)*(s.hub+dz*.6) if d > .02 or dz > .01 else 0; w = a[1]+np.angle(np.exp(1j*(b[1]-a[1])))*e; ft = [None, None]
        ft[i] = (a[0]+(b[0]-a[0])*e+A(0, 0, h), w, (.45*np.sin(np.pi*min(1, u*1.6))-.22*np.sin(np.pi*max(0, u-.4)/.6))*min(1, d/.3)); ft[1-i] = (st_[0], st_[1], 0.); return ft, (1 if i else -1)*np.sin(np.pi*u), u
def welt(x, y, w, p, s_=1.): return A(x, y, 0)+rz(w)@(A(*p)*A(1, 1, 1))
hz_auf = lambda ft, x, y, basis_=0.: min(ft[0][0][2], ft[1][0][2])

# ---------- Gruppentanz ----------
SCHNITT = 14.0; B_ = .5
def bahn(i, r, t, akt=None):
    """Pfad (x, y, blick) je Paar i, Rolle r (0 = fuehrend, 1 = folgend)."""
    if akt == 0 or (akt is None and t < SCHNITT):
        ph = i*TAU/6+.30*t; R = 3.3+.35*np.sin(t*.5+i*np.pi); cx, cy = R*np.cos(ph), R*np.sin(ph)+.2; w = ph+t*TAU/4.; off = .20
        sp = np.clip((t-6)/.6, 0, 1)*np.clip((11.5-t)/.6, 0, 1); off += .20*sp; q = rz(w)@A(0, off, 0); s_ = 1 if r == 0 else -1; x, y = cx+q[0]*s_, cy+q[1]*s_; bl = w if r == 0 else w+np.pi
        if r == 1: bl = bl+TAU*ss(7, 9, t)-TAU*ss(9.4, 11.4, t)*-1
        return x, y, bl
    u = t-SCHNITT; X = (i-2.5)*1.45; x = X; y = -1.0 if r else .55
    d = lambda a: ss(a, a+1.5, u)-ss(a+2., a+3.5, u); seit = .75*d(0)*(1 if r else -1); fin = ss(6.2, 8.4, u)
    x = X+seit*(1-fin); x = x*(1-fin)+fin*(X*.80); y = y*(1-fin)+fin*((-.75 if r else -.15)+.16*abs(i-2.5)**1.35); bl = TAU*ss(4., 5.8, u)*(1 if r else -1)
    return x, y, bl
GA = {}
for i in range(6):
    for r in (0, 1):
        GA[i, r, 0] = Gang(lambda t, i=i, r=r: bahn(i, r, t, 0), 0, SCHNITT, B_/(2 if r and False else 1), .085, .05)
        GA[i, r, 1] = Gang(lambda t, i=i, r=r: bahn(i, r, t, 1), SCHNITT, 23.6, B_/2 if False else B_, .095, .06)
def tanz(t, neu):
    akt = 0 if t < SCHNITT else 1; takt = t/B_
    for i, paar in enumerate(TANZ):
        F = []; pos = [bahn(i, r, min(t, 23.4)) for r in (0, 1)]; bb = .018*np.cos(TAU*takt); sp = np.clip((t-6)/.6, 0, 1)*np.clip((11.7-t)/.6, 0, 1) if not akt else 0
        for r in (0, 1):
            x, y, w = pos[r]; ft, last, u = GA[i, r, akt](min(t, 23.5)); a = paar[r]; sc = a.s; other = pos[1-r]; P = dict(root=(x, y, 0), yaw=w, hz=-.035+bb*.8, fuesse=ft, kipp=(.0, .05*last, 0), wirbel=(0, -.04*last, 0), kiefer=.05, lid=a.lid(t))
            if not akt:
                m0 = bahn(i, 0, t); f0 = bahn(i, 1, t); L0 = lambda p: welt(*m0, p); g = L0((.52, -.24, 1.36+.03*np.sin(takt*np.pi))); oben = L0((.10, -.34, 1.86)); c = g*(1-sp)+oben*sp  # gefasste Haende
                if r == 0: P['haende'] = [c+rz(m0[2])@A(-.02, .05, -.03), L0((-.13, -.46, 1.16))*(1-sp)+L0((-.62, .10, 1.10))*sp]; P['pole'] = [(.8, .5, -.4), (-1, .2, -.1)]; P['kopfr'] = (0, 0, .25*(1-sp))
                else: P['haende'] = [L0((-.20, -.10, 1.40))*(1-sp)+welt(x, y, w, (.62, -.12, 1.18))*sp, c+rz(m0[2])@A(.02, -.05, .03)]; P['pole'] = [(1, .2, -.2), (-.8, .5, -.4)]; P['kopfr'] = (-.10, .10, .35*(1-sp)); P['brust'] = (-.10*(1-sp), 0, 0)
                if r == 1: P['haende'][1] = c
            else:
                u8 = (t-SCHNITT); q = np.sin(np.pi*takt/1.); fl = .5+.5*np.cos(np.pi*takt); sgn = 1 if r else -1; fin = ss(6.6, 8.6, u8); dr = ss(3.8, 4.3, u8)*(1-ss(5.7, 6.2, u8)); h = lambda px, py, pz: welt(x, y, w, (px*sc, py*sc, pz*sc))
                gl = (.30+.42*fl, -.35+.1*fl, 1.18+.42*fl); gr = (-.30-.42*(1-fl), -.35+.1*(1-fl), 1.18+.42*(1-fl)); ob1, ob2 = (.26, -.10, 2.02), (-.26, -.10, 2.02)
                e1, e2 = ((.40, -.02, 2.00), (-.27, -.04, 1.05)) if r else ((.62, -.08, 1.82), (-.62, -.08, 1.82)); mix = lambda a_, b_, c_: tuple((np.array(a_)*(1-dr)+np.array(b_)*dr)*(1-fin)+np.array(c_)*fin)
                P['haende'] = [h(*mix(gl, ob1, e1)), h(*mix(gr, ob2, e2))]; P['pole'] = [(1, .3, -.3), (-1, .3, -.3)]; P['kipp'] = (0, .09*last*(1-fin)+.05*fin*(1 if r else 0), 0); P['wirbel'] = (-.05*fin, -.10*last*(1-fin), .10*q*(1-fin)); P['kopfr'] = (-.10*fin, 0, .12*q*(1-fin))
                for b0 in (3, 7):  # Kick auf Schlag 4 und 8
                    ku = (u8/B_-b0)
                    if 0 < ku < 1: j = 0 if (b0 == 3) == bool(r) else 1; k_ = np.sin(np.pi*ku); f_ = list(ft); f0 = f_[j]; f_[j] = (f0[0]*(1-k_)+k_*h((.10 if j == 0 else -.10)+.0, -.62, .55), f0[1], .5*k_); P['fuesse'] = f_; P['knie'] = [(.1, -1, .3)]*2
            a.setze(P, neu); a.zeige(True)

# ---------- Moderation ----------
def huelle(wer, t):
    for s_ in SPR:
        if s_['wer'] == wer and s_['start']-.1 <= t <= s_['start']+s_['dauer']+.1:
            h = s_['huelle']; k = (t-s_['start'])*FPS; i = int(np.clip(k, 0, len(h)-1)); j = min(i+1, len(h)-1); return (h[i]*(1-(k % 1))+h[j]*(k % 1) if k > 0 else 0), True
    return 0., False
def anteil(wer, t): return max(ss(q['start']-.55, q['start']-.05, t)*(1-ss(q['start']+q['dauer']+.05, q['start']+q['dauer']+.6, t)) for q in SPR if q['wer'] == wer)
MP = dict(mila=(-.46, 5.2, .13), jonas=(.46, 5.25, -.13)); GM = {k: Gang(lambda t, p=p: (p[0]+.02*np.sin(t*.8+p[0]*9), p[1], p[2]+.05*np.sin(t*.5+p[0]*5)), 24, T['ende'], 1.6, .095 if k == 'jonas' else .07, .012) for k, p in MP.items()}
def moderation(t, neu, publikum=False):
    for k, a in MOD.items():
        x, y, w = MP[k]; x += .02*np.sin(t*.8+x*9); env, dran = huelle(k, t); dr = anteil(k, t); od = anteil('jonas' if k == 'mila' else 'mila', t)*(1-dr); x_ = 1 if k == 'mila' else -1; ft = [(A(x+q*(.09 if k == 'jonas' else .07), y+(.05 if q == x_ else -.03), 0), w+q*.16) for q in (1, -1)]; sc = a.s
        kr = (.05*env*np.sin(t*7.3)+.02*dr+.03*np.sin(t*1.7+x), .05*np.sin(t*1.3+x*4), .10*np.sin(t*1.1+x*3)*(.3+.7*dr)*(1-od)+.50*x_*od)
        mi = 0 if k == 'mila' else 1  # Mikrofonhand (innen)
        g = lambda f_, p_: .5+.5*np.sin(t*f_+p_); r_ = rz(w); inn = 1 if k == 'mila' else -1; frei = 0 if mi == 1 else 1; s2 = 1 if frei == 0 else -1
        zeig = max([ss(0, .5, t-s0)*(1-ss(0, .5, t-s1)) for wr, s0, s1 in (('mila', SPR[2]['start']+SPR[2]['dauer']-1.6, T['j2']), ('mila', SPR[0]['start']+2.2, SPR[0]['start']+4.4), ('jonas', SPR[1]['start']+1.4, T['j1']+.2), ('mila', SPR[6]['start']+.2, SPR[6]['start']+3.6)) if wr == k] or [0])
        ruhe = A(s2*.17, -.25, 1.10); redet = A(s2*(.26+.10*g(2.3, 1)), -.34-.05*g(3.1, 2), 1.16+.12*g(2.7, 0)); weit = A(s2*.58, -.36, 1.34+.05*g(3, 0)); weit = A(s2*.30, -.52, 1.30+.04*g(3, 0)) if t > T['frage'] else weit; hf = (ruhe*(1-dr)+redet*dr)*(1-zeig)+weit*zeig; mh = A((-1 if mi == 1 else 1)*.055, -.215, 1.415)
        mh = mh+A(0, -.05, -.17)*(1-dr)
        hh = [None, None]; hh[mi] = A(x, y, 0)+r_@(mh*sc); hh[frei] = A(x, y, 0)+r_@(hf*sc); br = .006*np.sin(t*1.9+x)
        a.setze(dict(root=(x, y, 0), yaw=w, hz=-.012+br, kipp=(0, .035*x_, 0), wirbel=(.02, -.03*x_, .05*np.sin(t*.9+x)), brust=(-.02+br*2, 0, 0), kopfr=kr, haende=hh, pole=[(.5, .6, -.8), (-.5, .6, -.8)], fuesse=ft, kiefer=.02+.17*min(1, env*1.25), lid=a.lid(t)), neu); a.zeige(True)
        hp = a.Mx[fg.BI['haR' if mi else 'haL']]; c = hp[:, :3]@a.J[fg.BI['haR' if mi else 'haL']]+hp[:, 3]; ko = a.kopfpos()+rz(w+kr[2])@A(0, -.115, -.055)*1.; d = nrm(ko-c); b = MIK[k]; b.hide_render = b.children[0].hide_render = False; b.location = c+d*.075; b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = Vector(d).to_track_quat('Z', 'Y')
        fh = a.Mx[fg.BI['haL' if mi else 'haR']]; c = fh[:, :3]@(a.J[fg.BI['haL' if mi else 'haR']])+fh[:, 3]; o = KARTE[k]; o.hide_render = False; o.location = c+r_@A(0, -.06, .05); o.rotation_euler = (-.5, 0, w)

# ---------- Jury ----------
def auftritt(k, t0):
    v = .9; ys, ye = 11.45, 6.35; y = lambda t: max(ye, ys-v*max(0, t-t0-.15))
    def pfad(t):
        yy = y(t); w = 0.
        if k == 'valentin': u = ss(3.0, 4.6, t-t0); w = TAU*u
        return (.0, yy, w)
    ras = lambda yy: (Y_ - st.STUFE*(math.floor((Y_-yy)/st.STUFE)+.60)) if (Y_ := st.Y0) and 8.24 < yy < st.Y0+.02 else yy
    return pfad, Gang(pfad, t0+.15, t0+9, .4, .075, .05, raster=ras)
AU = {k: (T[j], *auftritt(k, T[j])) for k, j in (('valentin', 'j1'), ('rosalie', 'j2'), ('konrad', 'j3'))}
def auftritte(k, t, neu):
    t0, pf, G = AU[k]; a = JURY[k]; u = t-t0; x, y, w = pf(t); ft, last, s_ = G(t); geht = 1-ss(5.4, 5.9, u); z = st.boden(x, y); zl = np.interp(y, [8.24-.05, st.Y0-.18], [0, st.HOEHE]); sc = a.s; q = np.sin(np.pi*(t-t0-.15)/.4); h = lambda p: A(x, y, zl)+rz(w)@(A(*p)*sc); g = lambda f_, p_=0: np.sin(t*f_+p_)
    P = dict(root=(x, y, zl), yaw=w, hz=-.045+.012*abs(q)*geht, fuesse=ft, lid=a.lid(t), kiefer=.03, kipp=(.02, .05*last*geht, 0), wirbel=(0, -.05*last*geht, 0))
    if k == 'valentin':
        fl = ss(.5, 1.1, u); po = ss(4.6, 5.2, u); auf = h((.72, -.18, 1.55+.14*g(5))); P['haende'] = [auf*(1-po)+po*h((.50, -.16, 1.80+.03*g(4))), h((-.72, -.18, 1.55-.14*g(5)))*(1-po)+po*h((-.30, .02, 1.04))]; P['pole'] = [(1, .3, -.4), (-1, .3, -.4)]; P['kipp'] = (.0, .10*last*geht+.12*po, 0); P['wirbel'] = (-.04, -.12*last*geht-.12*po, .10*q*geht); P['kopfr'] = (-.10, .12*g(3)*(1-po)-.12*po, .15*g(2.2)); P['kiefer'] = .10+.03*g(6); P['handrot'] = [(0, 0, .5*g(7)), (0, 0, .5*g(7, 1))]
    elif k == 'rosalie':
        wi = ss(.4, 1., u)*(1-ss(3.6, 4., u)); ku = ss(3.7, 4.2, u)*(1-ss(4.35, 4.8, u)); he = ss(4.9, 5.4, u); hb = lambda s2: A(s2*(.42+.10*g(11, s2)), -.14, 1.88+.05*g(5.5, s2)); an = lambda s2: A(s2*.30, -.06-.12*q*s2*geht, .925); ks = lambda s2: A(s2*.075, -.25, 1.37); hz_ = lambda s2: A(s2*.03, -.155, 1.29) if s2 < 0 else A(.62, -.30, 1.22+.03*g(3))
        P['haende'] = [h(tuple((an(s2)*(1-wi)+hb(s2)*wi)*(1-ku)*(1-he)+ks(s2)*ku+hz_(s2)*he*(1-ku))) for s2 in (1, -1)]; P['pole'] = [(1-.7*ku, .3, -.6-.5*ku), (-1+.7*ku, .3, -.6-.5*ku)]; P['kipp'] = (.0, .09*last*geht+.03*g(6)*(1-geht), 0); P['wirbel'] = (0, -.10*last*geht, .08*q*geht); P['kopfr'] = (-.06+.10*he, .10*g(3.3), .20*g(1.9)*(1-he)); P['kiefer'] = .11+.05*g(7)*(1-he); P['hz'] = -.05+.02*abs(g(6.3))
    else:
        kn = ss(4.3, 4.8, u)*(1-ss(5.4, 5.8, u)); ni = max(0, math.sin((u-5.9)*4.5))*(5.9 < u < 6.6); P['haende'] = [h((.05, .19, 1.0)) if False else h(tuple(A(.27, -.03-.16*q*geht, .885)*(1-kn)+A(.075, -.225, 1.27)*kn)), h(tuple(A(-.27, -.03+.16*q*geht, .885)*(1-kn)+A(-.075, -.225, 1.27)*kn))]; P['pole'] = [(.45, 1-.7*kn, -.1-1.*kn), (-.45, 1-.7*kn, -.1-1.*kn)]; P['kopfr'] = (.04+.22*ni, 0, .16*g(1.1)*geht); P['kiefer'] = 0.; P['kipp'] = (.0, .018*last*geht, 0); P['wirbel'] = (0, -.02*last, .05*q*geht); P['lid'] = a.lid(t, .10)
    a.setze(P, neu); a.zeige(True)
SITZ = {'valentin': 1.42, 'rosalie': 0., 'konrad': -1.42}
SG = {}
for k, q in SITZ.items():
    x0, y0 = st.PULT[0]-.60, st.PULT[1]+q; t0 = T['pult']-.4
    def pf(t, x0=x0, y0=y0, t0=t0): d = 1-np.clip((t-t0)/1.5, 0, 1); return (x0, y0+1.25*d, (np.pi/2)*ss(1.2, 1.9, t-t0)*1.+0.)
    SG[k] = (pf, Gang(pf, t0, t0+2.6, .42, .08, .05))
def am_pult(t, neu):
    for k, a in JURY.items():
        pf, G = SG[k]; x, y, w = pf(t); ft, last, _ = G(min(t, T['pult']+2.1)); u = t-T['pult']; si = ss(1.65, 2.55, u); sc = a.s; g = lambda f_, p_=0: np.sin(t*f_+p_+a.seed); geht = 1-ss(.9, 1.2, u); xr = x-.26*si; vor = np.sin(np.pi*si)*.45; hz = -.03-(.97*sc-.60)*si
        if si > 0: ft = [(f_[0]*(1-si)+si*A(x+.16, y+q*.12, 0), f_[1], 0) for f_, q in zip(ft, (1, -1))]
        h = lambda p: A(xr, y, 0)+rz(w)@A(*p); nah = lambda s2: A(s2*.24, -.44, .875); steh = lambda s2: A(s2*.27, -.05, .89*sc); be = {'valentin': (A(.50, -.30, 1.42+.10*g(6)), A(-.20, -.44, .88)), 'rosalie': (A(.12, -.36, 1.16+.0*g(9)), A(-.06+.05*abs(g(9)), -.36, 1.16)), 'konrad': (A(.13, -.46, .90), A(-.13, -.46, .90))}[k]
        if k == 'rosalie': be = (A(.06+.09*abs(g(8)), -.38, 1.00), A(-.06-.09*abs(g(8)), -.38, 1.00))
        e = ss(2.5, 3.1, u); ha = [h(tuple((steh(s2)*(1-si)+nah(s2)*si)*(1-e)+be[j]*e)) for j, s2 in enumerate((1, -1))]
        P = dict(root=(xr, y, 0), yaw=w, hz=hz, fuesse=ft, kipp=(vor*.6+.04*si, .04*last*geht, 0), wirbel=(vor*.4+.03*si, 0, .06*g(1.3)*si), kopfr=(-vor*.7+(.06 if k == 'konrad' else -.03)*si, .08*g(2)*(k != 'konrad'), .22*g(1.1)*(.4 if k == 'konrad' else 1)), haende=ha, pole=[(1-.7*e, .4, -.4-.6*e), (-1+.7*e, .4, -.4-.6*e)] if k == 'rosalie' else [(1, .4, -.4), (-1, .4, -.4)], lid=a.lid(t, .10 if k == 'konrad' else 0), kiefer=0 if k == 'konrad' else .06+.05*max(0, g(5))); a.setze(P, neu); a.zeige(True)

# ---------- Publikum ----------
def publikum(t, neu, art):
    for i, a in enumerate(PUB):
        if art != 2 and not neu and (int(round(t*FPS))+i) % 2: continue
        sc = a.s; f_ = 4.0+.23*(i % 7); c = np.sin(TAU*f_*.55*t+i*1.9); g = lambda q, p=0: np.sin(t*q+i*2.1+p); hz = -(.97*sc-.56); H = lambda *p: A(*p); auf = max(0, g(2.1)); typ = i % 7
        klatsch = [H(s2*(.062+.085*(1+c)*.5), -.37, 1.0+.03*g(1.1)) for s2 in (1, -1)]; ha = klatsch; kf = (0, .06*g(1.6), .22*g(.9)); kj = .06+.05*max(0, g(2.4)); wi = (0, .03*g(1.3), .06*g(1.0)); hr = None
        if art == 2:
            if typ == 1: ha = [H(.24, -.10, 1.62+.05*g(6)), H(-.20, -.36, .66)]; hz += .02*g(6); kj = .12
            elif typ == 3: ha = [H(.34+.07*g(9), -.12, 1.58), H(-.34+.07*g(9), -.12, 1.58)]; kj = .16
            elif typ == 5: ha = [H(.20, -.38, .66), H(-.20, -.38, .66)]; kf = (.0, .08*g(1.2), .55*(1 if i > 6 else -1)+.1*g(1.4)); kj = .05+.09*max(0, g(8))
            elif typ == 6: ha = [H(.20, -.34, .68), H(-.27, -.08, 1.60+.03*g(7))]; kj = .10
        elif typ == 4: ha = [H(.32+.08*g(7), -.16, 1.45), H(-.32+.08*g(7), -.16, 1.45)]
        P = dict(root=(0, 0, 0), yaw=0, hz=hz, fuesse=[(A(s2*.12, -.44, 0), s2*.12) for s2 in (1, -1)], haende=ha, pole=[(.35, .15, -1), (-.35, .15, -1)] if ha is klatsch else [(.7, .3, -.8), (-.7, .3, -.8)], wirbel=wi, kipp=(-.02, 0, 0), kopfr=kf, kiefer=kj, lid=a.lid(t)); a.setze(P, neu)

# ---------- Licht, Schnee, Konfetti ----------
st.licht('haupt', 'AREA', (0, -6.5, 8.2), (0, 2.5, 1), 1500, 'ffe6c4', 3.5); st.licht('fuell', 'AREA', (-7, -1.5, 7), (0, 3, 1), 480, 'ffd2a0', 3); st.licht('kalt', 'AREA', (7.5, 0, 7), (0, 3, 1), 420, 'b8ccff', 3); st.licht('gegen', 'AREA', (0, 9.5, 7.6), (0, 2.5, .8), 1100, 'ffc890', 3.)
st.licht('pult', 'AREA', (-3.6, .4, 5.2), (-8.6, 1.3, 1), 420, 'ffe4c6', 1.6); st.licht('treppe', 'AREA', (0, 4.2, 6.6), (0, 10.4, 1.8), 520, 'ffe8cc', 1.8)
for g_, f_ in ((215, 'ffd9b0'), (262, 'ffc8c0'), (314, 'd8dcff'), (360, 'ffdcb4')): a_ = math.radians(g_); st.licht('pub', 'AREA', (4.6*math.cos(a_), 4.6*math.sin(a_), 7.2), (12.2*math.cos(a_), 12.2*math.sin(a_), 1.6), 620, f_, 2.6)
for o in COL.objects:
    if o.name.split('.')[0] in ('gegen', 'treppe', 'fuell', 'kalt', 'pub'): o.visible_glossy = o.name.split('.')[0] in ('fuell', 'kalt')
FARB = ['ffd27a', 'ff6a5a', '7ab8ff', '8affc0']; STR = []
for i in range(14):
    w_ = i/14*TAU+.15; o = bpy.data.objects.new('strahl', None); COL.objects.link(o); o.location = (6.95*math.cos(w_), 6.95*math.sin(w_), 7.5); STR.append((o, w_)); h_ = st.kasten('kopf', (.22, .22, .30), (6.95*math.cos(w_), 6.95*math.sin(w_), 7.55), M['schwarz'])
rs = np.random.default_rng(8); NS = 1500; SP = rs.uniform((-15, -15, 0), (15, 13.6, 9), (NS, 3)); SV = rs.uniform(.35, .75, NS); SPH = rs.random(NS)*6; SR_ = rs.uniform(.007, .014, NS); VO, FO = np.array([(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)], float), np.array([(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)])
SCH = st.netz('schnee', (VO[None]*SR_[:, None, None]+SP[:, None]).reshape(-1, 3), (FO[None]+np.arange(NS)[:, None, None]*6).reshape(-1, 3), M['schnee'])
NK = 900; KP = rs.uniform((-7, -4.5, 5.5), (7, 5, 8.5), (NK, 3)); KV = rs.uniform(.9, 1.7, NK); KW = rs.uniform(3, 9, (NK, 3)); KF = st.netz('konfetti', np.zeros((NK*4, 3)), np.arange(NK*4).reshape(-1, 4), st.mat('konf', 'f2b93c', .2, .9))
def effekte(t):
    p = SP.copy(); p[:, 2] = (SP[:, 2]-SV*t) % 9; p[:, 0] += .25*np.sin(t*.8+SPH); p[:, 1] += .2*np.cos(t*.6+SPH); d = np.linalg.norm(p-np.array(KAM.location), axis=1); p[d < 2.4, 2] = -20
    SCH.data.vertices.foreach_set('co', (VO[None]*SR_[:, None, None]+p[:, None]).astype(np.float32).ravel()); SCH.data.update(); u = t-22.9; KF.hide_render = bool(not 0 < u < 14)
    if 0 < u < 14:
        p = KP+np.stack([.3*np.sin(t*1.4+KW[:, 0]), .3*np.cos(t*1.2+KW[:, 1]), -KV*u], 1); p[:, 2] = np.maximum(p[:, 2], .02); li = p[:, 2] < .03; an = KW*t; a1 = np.stack([np.cos(an[:, 0]), np.sin(an[:, 0]), .5*np.sin(an[:, 1])], 1); a2 = np.stack([-np.sin(an[:, 0]), np.cos(an[:, 0])*np.cos(an[:, 1]), np.sin(an[:, 1])], 1); a1[li], a2[li] = (1, 0, 0), (0, 1, 0)
        q = np.stack([p-a1*.022-a2*.014, p+a1*.022-a2*.014, p+a1*.022+a2*.014, p-a1*.022+a2*.014], 1); KF.data.vertices.foreach_set('co', q.astype(np.float32).ravel()); KF.data.update()
    for i, (o, w_) in enumerate(STR):
        b = .8 if t < T['tanz_ende'] else .35; zx, zy = 3.2*math.cos(w_+b*t*.5+i), 3.2*math.sin(w_+b*t*.4+i*1.7)+1; d = Vector((zx, zy, 0))-o.location; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (-d).to_track_quat('Z', 'Y')

# ---------- Kamera ----------
kd = bpy.data.cameras.new('kam'); KAM = bpy.data.objects.new('kam', kd); COL.objects.link(KAM); S.camera = KAM; kd.sensor_width = 36; kd.clip_start = .05
def spline(keys, t):
    ts = np.array([k[0] for k in keys]); V = np.array([k[1] for k in keys], float); t = np.clip(t, ts[0], ts[-1]); i = int(np.clip(np.searchsorted(ts, t)-1, 0, len(ts)-2)); mm = np.gradient(V, ts, axis=0); mm[0] = mm[-1] = 0; h = ts[i+1]-ts[i]; u = (t-ts[i])/h
    return (2*u**3-3*u**2+1)*V[i]+(u**3-2*u**2+u)*h*mm[i]+(-2*u**3+3*u**2)*V[i+1]+(u**3-u**2)*h*mm[i+1]
def blick(p, z, f, blende=0., fok=None):
    KAM.location = p; KAM.rotation_mode = 'QUATERNION'; KAM.rotation_quaternion = (Vector(z)-Vector(p)).to_track_quat('-Z', 'Y'); kd.lens = f; kd.dof.use_dof = blende > 0
    if blende: kd.dof.aperture_fstop = blende; kd.dof.focus_distance = float(np.linalg.norm(np.array(fok if fok is not None else z)-np.array(p)))
FLUG = [(0, (4.8,-15.4,7.6, -1,4,2.6, 22)), (3.2, (2.2,-12.4,6.0, -.5,4,2.0, 23)), (6.0, (-1.4,-8.4,3.6, 0,2,1.4, 25)), (8.4, (-4.2,-5.4,1.9, .2,.8,1.15, 27)), (11.2, (-6.0,-1.2,1.35, .4,1.0,1.15, 29)), (14.0, (-5.2,3.4,1.55, .6,.2,1.1, 30))]
def einstellung(t):
    if t < SCHNITT: return 0
    if t < T['gruss']: return 1
    if t < T['j1']: return 2
    if t < T['j2']: return 3
    if t < T['j3']: return 4
    if t < T['pult']: return 5
    if t < T['frage']: return 6
    if t < SPR[6]['start']-.12: return 7
    return 8 if t < T['publikum'] else 9
ALLE = [a for p in TANZ for a in p]+list(MOD.values())+list(JURY.values())
def bild_(t, neu):
    e = einstellung(t)
    if neu:
        for a in ALLE: a.zeige(False)
        for k in MIK: MIK[k].hide_render = MIK[k].children[0].hide_render = KARTE[k].hide_render = True
    if e == 0: k = spline(FLUG, t); blick(k[:3], k[3:6], k[6]); tanz(t, neu)
    elif e == 1: u = ss(14, 24.4, t); blick((2.4-2.4*u, -8.3+1.2*u, 1.25+1.0*u), (.2-.2*u, .6, 1.12), 30); tanz(t, neu)
    elif e == 2: u = (t-T['gruss'])/(T['j1']-T['gruss']); blick((-.9+.9*u, .6+1.0*u, 1.62), (0, 5.2, 1.36+.06*u), 46+9*u, 2.8, (0, 5.05, 1.5)); moderation(t, neu)
    elif e in (3, 4, 5):
        k = {3: 'valentin', 4: 'rosalie', 5: 'konrad'}[e]; auftritte(k, t, neu); a = JURY[k]; hp = a.kopfpos(); u = t-AU[k][0]; q = ss(0, 5.6, u); s_ = {3: 1, 4: -1, 5: .25}[e]; blick((s_*(2.3-1.6*q), hp[1]-5.6+2.75*q, 1.25+.25*q), (0, hp[1], hp[2]*(.62+.18*q)-.02), 34+7*q, 3.2, hp)
    elif e == 6: u = ss(0, 4.6, t-T['pult']); blick((-2.7-.9*u, 3.4-2.9*u, 1.62-.12*u), (-8.75, 1.3, 1.08+.04*u), 33+11*u, 4., (-8.7, 1.3, 1.2)); am_pult(t, neu)
    elif e == 7: u = t-T['frage']; blick((1.5-.10*u, 1.7+.05*u, 1.55), (.12, 5.2, 1.36), 45, 2.5, MP['jonas'][:2]+(1.55,)); moderation(t, neu)
    elif e == 8: u = t-SPR[6]['start']; blick((-.95+.04*u, 2.55+.07*u, 1.50), (-.30, 5.2, 1.36), 45, 2.5, MP['mila'][:2]+(1.5,)); moderation(t, neu)
    else:
        u = np.clip((t-T['publikum'])/(T['ende']-T['publikum']-.3), 0, 1); u = u+.0*u; e_ = .35*u+.65*ss(0, 1, u); w = math.radians(207+158*e_); c = A(2.6*math.cos(w), 2.6*math.sin(w), 2.15+.15*math.sin(math.pi*e_)); blick(c, c+A(math.cos(w)*8, math.sin(w)*8, -.42), 31)
    da = e in (0, 9)
    if neu:
        for o in PUBO: o.hide_render = not da
        for o in LEHNEN: o.hide_render = not da
    if neu:
        for o in COL.objects:
            if o.data and o.type == 'LIGHT': n_ = o.name.split('.')[0]; o.hide_render = bool((n_ == 'pub' and not da) or (n_ == 'pult' and e not in (0, 6, 9)) or (n_ == 'treppe' and e in (6, 9)) or (n_ == 'gegen' and e == 9))
    if da: publikum(t, neu, 2 if e == 9 else 1)
    effekte(t)

# ---------- Rendern ----------
S.render.engine = 'CYCLES'; C = S.cycles; C.device = 'CPU'; C.samples = SAM; C.use_adaptive_sampling = False; C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'; C.max_bounces = 2; C.diffuse_bounces = 1; C.glossy_bounces = 1; C.transparent_max_bounces = 4; C.caustics_reflective = C.caustics_refractive = False; C.sample_clamp_indirect = 2.5; C.sample_clamp_direct = 12; C.blur_glossy = 1.; C.use_light_tree = os.environ.get('LT', '1') == '1'; C.use_denoising = os.environ.get('DN', '1') == '1'
try: C.denoising_quality = 'BALANCED'; C.denoising_prefilter = 'FAST'
except Exception as ex: print(ex)
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.045, .05, .10, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .9
S.render.resolution_x, S.render.resolution_y = BR, BR*9//16; S.render.use_persistent_data = True; S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = float(os.environ.get('BEL', '0.0')); S.render.image_settings.file_format = 'PNG'; S.render.image_settings.compression = 20; S.render.use_motion_blur = False
os.makedirs(OUT, exist_ok=True); letzte = None
for n in BILDER:
    ziel = f'{OUT}/{n:05d}.png'
    if os.path.exists(ziel) and '-' in SEL and os.path.getsize(ziel) > 1000: letzte = None; continue
    t = n/FPS; e = einstellung(t); neu = letzte != e or '-' not in SEL; t1 = time.time()
    if neu and '-' in SEL:  # Rock-Vorlauf, damit Bloecke nahtlos anschliessen
        for m in range(max(0, n-12), n):
            if einstellung(m/FPS) == e: bild_(m/FPS, letzte != e); letzte = e
        neu = letzte != e
    bild_(t, neu); letzte = e; t2 = time.time()
    if '-' in SEL and not os.environ.get('VOLL') and e in (2, 6, 7, 8) and n % 2 and einstellung((n-1)/FPS) == e == einstellung((n+1)/FPS): continue
    C.seed = n; C.samples = SAM+(1 if e == 0 else 0); S.render.filepath = ziel[:-4]+f'.tmp{os.getpid()}.png'; bpy.ops.render.render(write_still=True); os.replace(S.render.filepath, ziel); json.dump(dict(cam=[list(q) for q in KAM.matrix_world.inverted()] if False else dict(p=list(KAM.location), q=list(KAM.rotation_quaternion), f=kd.lens), str=[dict(p=list(o.location), q=list(o.rotation_quaternion), c=i % 4) for i, (o, _) in enumerate(STR)]), open(ziel[:-4]+'.json', 'w')); print(f'BILD {n} pose {t2-t1:.2f}s render {time.time()-t2:.2f}s', flush=True)
