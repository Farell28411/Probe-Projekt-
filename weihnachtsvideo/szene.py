"""Baut die Winterszene in Blender und rendert je Lichtquelle ein lineares EXR.
Aufruf: python szene.py AUSGABEORDNER [skalierung] [samples]"""
import bpy, sys, math, time, numpy as np
from mathutils import Matrix, Vector, noise
out = sys.argv[1]; SCALE = float(sys.argv[2]) if len(sys.argv) > 2 else 1; SPP = int(sys.argv[3]) if len(sys.argv) > 3 else 96
rng = np.random.default_rng(24)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------- Hilfen ----------
def mesh(name, v, f, mat, smooth=True, col=None):
    me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); f = np.asarray(f, np.int32)
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel())
    n = f.shape[1]; me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(len(f), dtype=np.int32) * n)
    me.update(calc_edges=True); me.validate()
    me.polygons.foreach_set("use_smooth", np.full(len(me.polygons), smooth)); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); (col or sc.collection).objects.link(o); return o

def material(name, color, rough=.6, metal=0, noise_scale=None, color2=None, bump=0, bump_scale=60, stretch=(1, 1, 1), coat=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    if noise_scale or bump:
        tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = stretch; nt.links.new(tc.outputs["Object"], mp.inputs[0])
    if noise_scale:
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = noise_scale; n.inputs["Detail"].default_value = 6
        r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (*color, 1); r.color_ramp.elements[1].color = (*color2, 1)
        r.color_ramp.elements[0].position = .35; r.color_ramp.elements[1].position = .65
        nt.links.new(mp.outputs[0], n.inputs["Vector"]); nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Base Color"])
    if bump:
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = bump_scale; n.inputs["Detail"].default_value = 5
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .02
        nt.links.new(mp.outputs[0], n.inputs["Vector"]); nt.links.new(n.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m

GROUPS = {}
def emitter(name, color, strength, group):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); o = nt.nodes.new("ShaderNodeOutputMaterial")
    e.inputs[0].default_value = (*color, 1); nt.links.new(e.outputs[0], o.inputs[0])
    GROUPS.setdefault(group, []).append((e.inputs[1], strength)); return m

SNOW = material("schnee", (.86, .88, .92), .55, bump=.35, bump_scale=45)
SNOWG = material("schneeboden", (.86, .88, .92), .5, bump=.5, bump_scale=30)
NEEDLE = material("nadeln", (.012, .035, .016), .5, noise_scale=3, color2=(.03, .075, .03))
BARK = material("rinde", (.05, .03, .02), .9, bump=1, bump_scale=20)
LOG = material("balken", (.10, .045, .02), .75, noise_scale=5, color2=(.22, .11, .05), bump=.8, bump_scale=14, stretch=(.6, 8, 8))
DARKWOOD = material("holz", (.06, .03, .015), .7, bump=.6, bump_scale=25)
STONE = material("stein", (.13, .12, .12), .9, noise_scale=6, color2=(.26, .24, .22), bump=1, bump_scale=8)
RED = material("rot", (.45, .008, .012), .12, coat=1); GOLD = material("gold", (.95, .55, .16), .2, 1)

def ico(sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1); o = bpy.context.object
    v = np.array([p.co[:] for p in o.data.vertices]); f = np.array([p.vertices[:] for p in o.data.polygons])
    bpy.data.objects.remove(o); return v, f
ICO1, ICO2, ICO3 = ico(1), ico(2), ico(3)
def spheres(name, pos, rad, mat, base=ICO1, squash=1, col=None):
    v, f = base; pos = np.asarray(pos); rad = np.asarray(rad)
    vv = pos[:, None] + v[None] * rad[:, None, None] * np.array([1, 1, squash])
    ff = f[None] + (np.arange(len(pos)) * len(v))[:, None, None]
    return mesh(name, vv.reshape(-1, 3), ff.reshape(-1, 3), mat, col=col)
def remesh(o, voxel, disp=0, size=.3):
    m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = voxel; m.use_smooth_shade = True
    s = o.modifiers.new("s", "SMOOTH"); s.iterations = 4
    if disp:
        t = bpy.data.textures.new("t", "CLOUDS"); t.noise_scale = size; t.noise_depth = 3
        d = o.modifiers.new("d", "DISPLACE"); d.texture = t; d.strength = disp; d.texture_coords = "GLOBAL"
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.clear(); o.data = me; return o

# ---------- Fichtenzweige ----------
def branch(i, snow):
    r = np.random.default_rng(100 + i)
    tw = []  # Achsen als Polylinien
    x = np.linspace(0, 1, 24); wob = r.normal(0, .012, 24).cumsum() * .4
    spine = np.c_[x, wob, -.22 * x**2 + .12 * x**5]; tw.append(spine)
    for k, u in enumerate(np.linspace(.14, .95, 30)):
        s = 1 if k % 2 else -1; L = (.42 * (1 - u)**.75 + .07) * r.uniform(.75, 1.15); a = s * math.radians(r.uniform(42, 62))
        p0 = np.array([np.interp(u, x, spine[:, j]) for j in range(3)]); t = np.linspace(0, 1, 10)
        ang = a * (1 - .3 * t); st = np.c_[np.cos(ang), np.sin(ang), -.35 * t - .08] * L / 9; st[0] = 0
        line = p0 + st.cumsum(0); tw.append(line)
        if L > .16:
            for q in (3, 5, 7):
                s2 = r.choice([-1, 1]); a2 = a + s2 * math.radians(45); l2 = L * .32
                tw.append(line[q] + np.outer(t, [math.cos(a2) * l2, math.sin(a2) * l2, -.25 * l2]))
    P, D = [], []
    for l in tw:
        d = np.diff(l, axis=0); le = np.linalg.norm(d, axis=1); n = max(8, int(le.sum() / .0011))
        c = r.uniform(0, len(d), n); j = c.astype(int); P.append(l[j] + d[j] * (c - j)[:, None]); D.append(d[j] / le[j][:, None])
    P, D = np.concatenate(P), np.concatenate(D); n = len(P)
    R = r.normal(size=(n, 3)); R -= (R * D).sum(1)[:, None] * D; R /= np.linalg.norm(R, axis=1)[:, None]
    R[:, 2] = np.abs(R[:, 2]) * .6 + R[:, 2] * .4
    N = D * .75 + R * .75; N /= np.linalg.norm(N, axis=1)[:, None]; L = r.uniform(.022, .036, n)[:, None]
    W = np.cross(N, r.normal(size=(n, 3))); W /= np.linalg.norm(W, axis=1)[:, None]; W *= .0019
    V = np.stack([P - W, P + W, P + N * L], 1).reshape(-1, 3)
    c = bpy.data.collections.new(f"zweig{i}")
    mesh("nadeln", V, np.arange(len(V)).reshape(-1, 3), NEEDLE, False, c)
    B, Rr = [], []
    for l in tw:
        for p in l[::1]:
            if noise.noise(Vector(p * 6) + Vector((i * 9, 0, 0))) > snow and p[0] > .1:
                for _ in range(2):
                    B.append(p + r.normal(0, .008, 3) + [0, 0, .016]); Rr.append(r.uniform(.013, .032))
    if B:
        o = spheres("zs", B, Rr, SNOW, squash=.6, col=sc.collection); remesh(o, .008); sc.collection.objects.unlink(o); c.objects.link(o)
    return c
BR = [branch(i, -.12) for i in range(5)]; BRX = [branch(10 + i, .22) for i in range(4)]

def tree(name, h, rmax, brs, seed, dens=1.0):
    r = np.random.default_rng(seed); c = bpy.data.collections.new(name); info = []
    n = int(210 * dens); az = 0
    for k in range(n):
        t = (k / n)**1.0; t = .05 + .94 * t; az += 2.39996 + r.normal(0, .25)
        L = max(rmax * (1 - t)**.85 * r.uniform(.8, 1.12), .16); pitch = math.radians(-14 + 60 * t**2.2 + r.normal(0, 5))
        M = Matrix.Translation((0, 0, h * t)) @ Matrix.Rotation(az, 4, 'Z') @ Matrix.Rotation(-pitch, 4, 'Y') @ Matrix.Rotation(r.normal(0, .15), 4, 'X') @ Matrix.Scale(L, 4)
        e = bpy.data.objects.new("i", None); e.instance_type = "COLLECTION"; e.instance_collection = brs[k % len(brs)]; e.matrix_world = M; c.objects.link(e)
        info.append((M, t, az, L))
    a = np.linspace(0, 2 * np.pi, 13)[:-1]; ring = np.c_[np.cos(a), np.sin(a)]
    V = np.r_[np.c_[ring * h * .016, np.full(12, -.3)], np.c_[ring * .01, np.full(12, h * .98)]]
    mesh("stamm", V, [[i, (i + 1) % 12, 12 + (i + 1) % 12, 12 + i] for i in range(12)], BARK, col=c)
    return c, info
def place(c, x, y, z, s=1, rot=0):
    e = bpy.data.objects.new("baum", None); e.instance_type = "COLLECTION"; e.instance_collection = c
    e.location = (x, y, z); e.scale = (s, s, s); e.rotation_euler[2] = rot; sc.collection.objects.link(e)

# ---------- Gelaende ----------
CAB = Vector((-2.35, 19.5, 0)); CROT = math.radians(24); XM = (1.75, 11.2)
def pathx(y): return .15 - .95 * np.clip((y - 3) / 14, 0, 1)**1.3 + .3 * np.sin(y * .45)
def fbm(x, y, s, o=4):
    return sum(np.array([noise.noise(Vector((a * s * 2**k, b * s * 2**k, 7.3 * k))) for a, b in zip(x.ravel(), y.ravel())]).reshape(x.shape) / 2**k for k in range(o))
def ground(x, y, fine=True):
    z = .22 * fbm(x, y, .16, 3) + .018 * np.maximum(y - 22, 0)**1.25 * .6
    z = z * np.clip((y - 1) / 5, .25, 1)
    flat = np.exp(-(((x - CAB.x) / 4)**2 + ((y - CAB.y) / 4)**2)**2); z = z * (1 - flat)
    if fine:
        z = z + .012 * fbm(x, y, 2.2, 4)
        d = x - pathx(y); on = 1 / (1 + np.exp((y - 16.3) * 4))
        z = z - on * .13 * np.exp(-(d / .42)**4) + on * .05 * np.exp(-((np.abs(d) - .62) / .16)**2)
        r = np.random.default_rng(5)
        for k, yy in enumerate(np.arange(2.2, 16.2, .36)):
            for fx in (0, .2):
                cx = pathx(yy) + (.13 if k % 2 else -.13) + r.normal(0, .06) + (fx - .1); cy = yy + r.normal(0, .06) + fx
                q = ((x - cx) / .075)**2 + ((y - cy) / .16)**2; m = q < 9
                z[m] += -.055 * np.exp(-q[m]**2) + .015 * np.exp(-(np.sqrt(q[m]) - 1.4)**2 * 6)
    return z
def grid(xs, ys, f, mat):
    X, Y = np.meshgrid(xs, ys); Z = f(X, Y); a, b = X.shape; I = np.arange(a * b).reshape(a, b)
    return mesh("boden", np.c_[X.ravel(), Y.ravel(), Z.ravel()], np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4), mat)
ys = 1.5 * (24 / 1.5)**np.linspace(0, 1, 620)
X = np.linspace(-1, 1, 330)[None] * (ys[:, None] * .36 + .9); Y = np.repeat(ys[:, None], 330, 1); Z = ground(X, Y); I = np.arange(X.size).reshape(X.shape)
mesh("vorn", np.c_[X.ravel(), Y.ravel(), Z.ravel()], np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4), SNOWG)
grid(np.linspace(-70, 70, 160), np.linspace(-15, 120, 150), lambda x, y: ground(x, y, False) - .12 * (y < 23.5) - .02, SNOWG)
def gz(x, y): return float(ground(np.array([[x]]), np.array([[y]]), False)[0, 0])

# ---------- Wald ----------
TR = [tree(f"fichte{i}", 1.0 * h, r, BR, i, d)[0] for i, (h, r, d) in enumerate([(9, 2.0, 1.15), (11, 2.1, 1.3), (8, 1.9, 1.05), (12, 2.0, 1.4)])]
spots = [(-5.6, 14.5, 1, .8), (6.3, 17.5, 0, .95), (4.6, 22.5, 2, .9), (-8.2, 24, 1, 1), (2.3, 27, 0, .8), (-5.2, 27.5, 3, .85), (-1.5, 29, 2, .9)]
r = np.random.default_rng(3)
for _ in range(1500):
    if len(spots) > 105: break
    y = r.uniform(27, 72); x = r.uniform(-.36, .36) * y; 
    if all((x - a)**2 + (y - b)**2 > (2.1 + y * .012)**2 for a, b, _, _ in spots):
        spots.append((x, y, r.integers(4), r.uniform(.72, 1.05) * (1 + .15 * min(abs(x) / (y * .3), 1))))
for x, y, k, s in spots: place(TR[k], x, y, gz(x, y) - .1, s, r.uniform(0, 6.28))

# ---------- Weihnachtsbaum ----------
XT, info = tree("xmas", 4.7, 1.5, BRX, 77, 1.35); xz = gz(*XM) - .1; place(XT, *XM, xz)
base = Matrix.Translation((*XM, xz)); bulbs = [[], [], []]; balls = [[], []]
XC = [bpy.data.objects.new("x", None)]
for M, t, az, L in info:
    if t > .95: continue
    side = math.sin(az)  # nach vorn (-Y) dichter
    for _ in range(r.poisson((3.0 if side < .35 else 1) * min(1, L / 1.1))):
        u = r.uniform(.45, .98); w = r.uniform(-.3, .3) * (1.05 - u)
        p = base @ M @ Vector((u, w, -.22 * u * u + .12 * u**5)); bulbs[r.integers(3)].append(p + Vector((0, 0, .012)))
    if side < .3 and r.random() < .36:
        p = base @ M @ Vector((.93, 0, -.12)); q = r.uniform(.04, .062); balls[r.integers(2)].append((*(p - Vector((0, 0, q + .03))), q))
WARM = (1, .52, .17)
for g in range(3): spheres(f"lichter{g}", bulbs[g], np.full(len(bulbs[g]), .013), emitter(f"birne{g}", WARM, 170, f"licht{g}"))
for b, m in zip(balls, (RED, GOLD)): b = np.array(b); spheres("kugeln", b[:, :3], b[:, 3], m, ICO3)
top = np.array(base @ Vector((0, 0, 4.86))); pts = []
for k in range(10): a = math.pi / 2 + k * math.pi / 5; R = .2 if k % 2 == 0 else .085; pts.append([R * math.cos(a), 0, R * math.sin(a)])
sv = np.array(pts + [[0, -.05, 0], [0, .05, 0]]) + top
mesh("stern", sv, [[k, (k + 1) % 10, 10] for k in range(10)] + [[(k + 1) % 10, k, 11] for k in range(10)], emitter("stern", (1, .62, .25), 9, "licht0"), False)

# ---------- Huette ----------
cab = bpy.data.objects.new("huette", None); sc.collection.objects.link(cab); cab.location = (CAB.x, CAB.y, -.02); cab.rotation_euler[2] = CROT
def box(name, c, s, mat, rot=(0, 0, 0), bev=.012):
    v = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]) * s
    o = mesh(name, v, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]], mat, False)
    o.location = c; o.rotation_euler = rot; o.parent = cab
    if bev: b = o.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = 2
    return o
def log(c, L, axis, rad=.115):
    a = np.linspace(0, 2 * np.pi, 21)[:-1]; m = 14; xs = np.linspace(-L / 2, L / 2, m); V = []
    for x in xs: rr = rad * r.uniform(.96, 1.04); V += [[x, rr * math.cos(q), rr * math.sin(q)] for q in a]
    F = [[i * 20 + j, i * 20 + (j + 1) % 20, (i + 1) * 20 + (j + 1) % 20, (i + 1) * 20 + j] for i in range(m - 1) for j in range(20)]
    o = mesh("log", V, F, LOG); o.location = c; o.parent = cab; o.rotation_euler = (r.uniform(0, 6), 0, 0 if axis == "x" else math.pi / 2)
    for e in (-1, 1): # Stirnholz
        d = spheres("e", [[0, 0, 0]], [rad * .99], DARKWOOD, ICO2); d.scale = (.12, 1, 1); d.parent = o; d.location = (e * L / 2, 0, 0)
W, D, H, RH = 4.4, 4.6, 2.3, 2.0; EY = -D / 2
door = (-.95, .92, 2.02); win = [(.95, 1.35, 1.25, 1.0)]
nl = 11
for k in range(nl):
    z = .12 + k * .21
    cuts = []
    if z < door[2] + .05: cuts.append((door[0] - .5, door[0] + .5))
    for wx, wz, ww, wh in win:
        if abs(z - wz) < wh / 2 + .08: cuts.append((wx - ww / 2 - .04, wx + ww / 2 + .04))
    x0 = -W / 2 - .22
    for a, b in sorted(cuts) + [(W / 2 + .22, None)]:
        if a - x0 > .05: log(((a + x0) / 2, EY, z), a - x0, "x")
        x0 = b
    log((0, D / 2, z), W + .4, "x"); log((-W / 2, 0, z + .1), D + .44, "y")
    if abs(z + .1 - 1.35) < .55: log((W / 2, -1.75, z + .1), 1.5, "y"); log((W / 2, 1.3, z + .1), 2.4, "y")
    else: log((W / 2, 0, z + .1), D + .44, "y")
for k in range(9):
    z = H + .13 + k * .21; w = W * (1 - (z - H) / RH); 
    if w > .3: log((0, EY, z), w, "x"); log((0, D / 2, z), w, "x")
sl = math.atan2(RH, W / 2); RL = math.hypot(RH, W / 2) + .55
for s in (-1, 1):
    c = np.array([s * (RL / 2) * math.cos(sl), -.15, H + RH + .12 - (RL / 2) * math.sin(sl)])
    box("dach", c, (RL, D + 1.3, .07), DARKWOOD, (0, s * sl, 0))
    # Schneelage: ueberlappende Kugeln -> verschmolzen
    B = []
    for u in np.arange(.0, RL + .06, .11):
        for y in np.arange(-(D + 1.36) / 2, (D + 1.36) / 2 + .01, .11): B.append([s * u * math.cos(sl), y - .15, H + RH + .22 - u * math.sin(sl)])
    B = np.array(B) + r.normal(0, .012, (len(B), 3)); o = spheres("dachschnee", B, r.uniform(.15, .19, len(B)), SNOW); remesh(o, .045, .11, .5); o.parent = cab
# Eiszapfen
V, F = [], []
for s in (-1, 1):
    for y in np.arange(-(D + 1.2) / 2, (D + 1.2) / 2, .085):
        if r.random() < .7:
            L = r.uniform(.06, .34) * (.5 + abs(noise.noise(Vector((y * 1.7, s, 0))))); R = .009 + .03 * L; n = len(V); x = s * RL * math.cos(sl); z = H + RH + .06 - RL * math.sin(sl)
            V += [[x + R * math.cos(q), y - .15 + R * math.sin(q), z] for q in np.arange(6) * math.pi / 3] + [[x, y - .15, z - L]]; F += [[n + q, n + (q + 1) % 6, n + 6] for q in range(6)]
ICE = material("eis", (.8, .9, 1), .08); ICE.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = .8
mesh("zapfen", V, F, ICE).parent = cab
# Fenster: warm leuchtender Innenraum mit Helligkeitsverlauf
def glow(name, strength):
    m = emitter(name, (1, .5, .17), strength, "huette"); nt = m.node_tree; e = [n for n in nt.nodes if n.type == "EMISSION"][0]
    tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 2.2
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (.55, .17, .035, 1); cr.color_ramp.elements[1].color = (1, .62, .27, 1); cr.color_ramp.elements[0].position = .3; cr.color_ramp.elements[1].position = .68
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"]); nt.links.new(n.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], e.inputs[0]); return m
GL = glow("fensterlicht", 1.5); CUR = material("vorhang", (.6, .5, .4), .9)
def window(c, w, h, side):
    rot = (0, 0, 0) if side == "f" else (0, 0, math.pi / 2); g = bpy.data.objects.new("f", None); sc.collection.objects.link(g); g.parent = cab; g.location = c; g.rotation_euler = rot
    def b(*a, **k): o = box(*a, **k); o.parent = g; return o
    b("glas", (0, .06, 0), (w, .02, h), GL, bev=0)
    for s in (-1, 1): b("ra", (s * w / 2, -.08, 0), (.09, .16, h + .16), DARKWOOD); b("ra", (0, -.08, s * h / 2), (w + .16, .16, .09), DARKWOOD)
    b("sp", (0, -.04, 0), (.035, .05, h), DARKWOOD); 
    for q in (-1, 1): b("sp", (0, -.04, q * h / 6), (w, .05, .03), DARKWOOD)
    for s in (-1, 1): b("laden", (s * (w / 2 + .3), -.14, 0), (.46, .045, h + .1), material("laden", (.16, .02, .015), .6, bump=.5, bump_scale=18), bev=.01)
    b("bank", (0, -.17, -h / 2 - .05), (w + .24, .26, .05), DARKWOOD)
    P = [[x, -.18 + r.normal(0, .015), -h / 2 + .0] for x in np.arange(-w / 2 - .06, w / 2 + .07, .05)]; o = spheres("fs", P, r.uniform(.045, .075, len(P)), SNOW); remesh(o, .015); o.parent = g
for wx, wz, ww, wh in win: window((wx, EY, wz), ww, wh, "f")
window((W / 2, -.45, 1.35), 1.0, .95, "s")
box("tuer", (door[0], EY + .02, 1.0), (.98, .09, 2.0), material("tuer", (.2, .025, .018), .5, bump=.5, bump_scale=16, stretch=(8, 1, .6)))
for s in (-1, 1): box("z", (door[0] + s * .53, EY - .06, 1.02), (.1, .22, 2.08), DARKWOOD)
box("z", (door[0], EY - .06, 2.09), (1.2, .24, .11), DARKWOOD); box("tf", (door[0], EY - .035, 1.52), (.36, .03, .36), GL, bev=0)
box("sp", (door[0], EY - .055, 1.52), (.03, .03, .36), DARKWOOD); box("sp", (door[0], EY - .055, 1.52), (.36, .03, .03), DARKWOOD)
box("stufe", (door[0], EY - .4, .06), (1.3, .6, .14), STONE)
a = np.linspace(0, 2 * np.pi, 200) # Tuerkranz
kr = np.c_[door[0] + .27 * np.cos(a), EY - .1 + r.normal(0, .02, 200), 1.52 + .27 * np.sin(a)] + r.normal(0, .02, (200, 3))
N = r.normal(size=(9000, 3)); N /= np.linalg.norm(N, axis=1)[:, None]; P = kr[r.integers(0, 200, 9000)]; Wd = np.cross(N, [0, 1, 0]) * .003
mesh("kranz", np.stack([P - Wd, P + Wd, P + N * .06], 1).reshape(-1, 3), np.arange(27000).reshape(-1, 3), NEEDLE, False).parent = cab
q = kr[::17] - [0, .05, 0]; spheres("beeren", q, np.full(len(q), .024), RED, ICO2).parent = cab
box("kamin", (1.15, .4, H + 2.15), (.62, .62, 2.7), STONE, bev=.03); B = np.c_[1.15 + r.uniform(-.3, .3, 90), .4 + r.uniform(-.3, .3, 90), np.full(90, H + 3.53)]
o = spheres("ks", B, r.uniform(.09, .13, 90), SNOW); remesh(o, .03); o.parent = cab
# Wandlaterne + unsichtbare Lampen fuer Lichtkegel auf dem Schnee
def lamp(loc, energy, size, rot=None, parent=cab, color=(1, .5, .18)):
    l = bpy.data.lights.new("l", "AREA" if rot else "POINT"); l.color = color
    if rot: l.shape = "RECTANGLE"; l.size, l.size_y = size
    else: l.shadow_soft_size = size
    o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); o.location = loc; o.parent = parent; o.visible_camera = False
    if rot: o.rotation_euler = rot
    GROUPS.setdefault("huette", []).append((l, energy))
lamp((.95, EY - .32, 1.35), 75, (1.1, .9), (math.radians(70), 0, 0)); lamp((W / 2 + .32, -.45, 1.35), 60, (.9, .85), (math.radians(70), 0, math.pi / 2))
LX = (-.12, EY - .24, 1.78); lamp(LX, 14, .04)
spheres("flamme", [[*LX]], [.045], emitter("flamme", (1, .55, .2), 45, "huette"), ICO2).parent = cab
for s in ((-1, -1), (-1, 1), (1, -1), (1, 1)): box("la", (LX[0] + s[0] * .07, LX[1] + s[1] * .07, LX[2]), (.012, .012, .24), DARKWOOD, bev=0)
for z in (-.13, .13): box("la", (LX[0], LX[1], LX[2] + z), (.18, .18, .025), DARKWOOD)
box("la", (LX[0], EY - .14, LX[2] + .17), (.02, .26, .02), DARKWOOD, bev=0)

# ---------- Zaun ----------
def beam(p, q, rad):
    p, q = Vector(p), Vector(q); d = q - p; a = np.linspace(0, 2 * np.pi, 13)[:-1]; V = [[x * d.length, rad * math.cos(t) * r.uniform(.9, 1.1), rad * math.sin(t)] for x in np.linspace(0, 1, 6) for t in a]
    o = mesh("z", V, [[i * 12 + j, i * 12 + (j + 1) % 12, (i + 1) * 12 + (j + 1) % 12, (i + 1) * 12 + j] for i in range(5) for j in range(12)], DARKWOOD); o.location = p; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("X", "Z")
FP = [(-2.05 - .12 * k, 6.2 + 1.9 * k) for k in range(5)]; S, SR = [], []
for k, (x, y) in enumerate(FP):
    z = gz(x, y); beam((x, y, z - .3), (x + r.normal(0, .03), y, z + .95), .06)
    for _ in range(26): S.append([x + r.normal(0, .025), y + r.normal(0, .025), z + .95 + abs(r.normal(0, .022))]); SR.append(r.uniform(.036, .052))
    if k:
        x0, y0 = FP[k - 1]; z0 = gz(x0, y0)
        for h in (.4, .76):
            beam((x0, y0, z0 + h), (x, y, z + h + r.normal(0, .03)), .038)
            for t in np.linspace(0, 1, 60): 
                S.append([x0 + (x - x0) * t, y0 + (y - y0) * t, z0 + (z - z0) * t + h + .045]); SR.append(.037 + .016 * noise.noise(Vector((t * 5, k, h * 9))))
remesh(spheres("zs", S, SR, SNOW), .013)

# ---------- Mond, Himmelslicht, Kamera ----------
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (.10, .2, .5, 1); GROUPS["nacht"] = [(bg.inputs[1], .085)]
l = bpy.data.lights.new("mond", "SUN"); l.angle = math.radians(1.5); l.color = (.5, .68, 1); o = bpy.data.objects.new("mond", l); sc.collection.objects.link(o)
o.rotation_euler = (Vector((.62, .5, -.62))).to_track_quat("-Z", "Y").to_euler(); GROUPS["nacht"].append((l, .33))
cam = bpy.data.cameras.new("k"); co = bpy.data.objects.new("k", cam); sc.collection.objects.link(co); sc.camera = co
co.location = (0, 0, 1.75); co.rotation_euler = (math.pi / 2, 0, 0); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 24; cam.lens = 12 / math.tan(math.radians(29)); cam.shift_y = .23

sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SPP; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .03
sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"; sc.cycles.max_bounces = 5; sc.cycles.diffuse_bounces = 3; sc.cycles.sample_clamp_indirect = 3; sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
sc.render.film_transparent = True; sc.render.use_persistent_data = True
sc.render.resolution_x = int(1188 * SCALE) // 2 * 2; sc.render.resolution_y = int(2112 * SCALE) // 2 * 2; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "Raw"
im = sc.render.image_settings; im.file_format = "OPEN_EXR"; im.color_mode = "RGBA"; im.color_depth = "16"
def setv(k, on):
    for s, v in GROUPS[k]:
        if hasattr(s, "default_value"): s.default_value = v if on else 0
        else: s.energy = v if on else 0
for g in GROUPS:
    t = time.time()
    for k in GROUPS: setv(k, k == g)
    sc.cycles.samples = SPP
    sc.render.filepath = f"{out}/{g}.exr"; bpy.ops.render.render(write_still=True); print("PASS", g, round(time.time() - t), "s", flush=True)
# Tiefenkarte (1 Sample)
vl = sc.view_layers[0]; vl.material_override = emitter("t", (1, 1, 1), 1, "tiefe"); nt = vl.material_override.node_tree
cd = nt.nodes.new("ShaderNodeCameraData"); e = [n for n in nt.nodes if n.type == "EMISSION"][0]; e.inputs[1].default_value = 1; nt.links.new(cd.outputs["View Z Depth"], e.inputs[0])
for k in GROUPS: setv(k, k == "tiefe")
sc.cycles.samples = 16; sc.cycles.use_denoising = False; im.color_depth = "32"; sc.render.filepath = f"{out}/tiefe.exr"; bpy.ops.render.render(write_still=True)
