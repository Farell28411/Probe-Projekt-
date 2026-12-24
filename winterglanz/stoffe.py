"""Materialien der Figuren."""
import bpy, warnings; warnings.filterwarnings('ignore')
def lin(h): c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]; return tuple(x/12.92 if x < .04045 else ((x+.055)/1.055)**2.4 for x in c)
FEST = {'zaehne': ('f4efe4', .25), 'mund': ('3a0a0c', .6), 'pupille': ('050505', .05), 'irisrand': ('1a1512', .06), 'auge': ('f1eeea', .12), 'schuh': ('0b0b0d', .12), 'hemd': ('f4f4f2', .6), 'knopf': ('d9d2c0', .2)}
ROUGH = {'haut': .46, 'haar': .42, 'iris': .06, 'lippen': .28, 'stoff': .75, 'revers': .32, 'fliege': .4, 'hose': .75, 'brille': .2, 'braue': .7, 'wimpern': .5}
_c = {}
def material(fig, teil, farben, zufall=None):
    k = (fig, teil)
    if k in _c: return _c[k]
    m = bpy.data.materials.new(f'{fig}_{teil}'); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; b = N['Principled BSDF']; I = b.inputs
    f = (farben or {}).get(teil); r = ROUGH.get(teil, .5)
    if f is None and teil in FEST: f, r = FEST[teil]
    if f is None: f = (farben or {}).get({'braue': 'haar', 'wimpern': 'haar', 'revers': 'stoff', 'fliege': 'stoff'}.get(teil, ''), '777777')
    if teil == 'wimpern': f = '0c0808'
    if teil.startswith('feder'): f, r = {'feder0': 'ff5a36', 'feder1': '18b6b0', 'feder2': 'f5b820'}[teil], .55
    if teil == 'schmuck': f, r = 'f5e9d0', .12; I['Metallic'].default_value = .9
    if teil == 'brille': I['Metallic'].default_value = .8
    if teil == 'schuh' and (farben or {}).get('schuh'): r = .2
    I['Base Color'].default_value = (*lin(f), 1); I['Roughness'].default_value = r
    if teil == 'haut':
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 14; mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; c = lin(f)
        mx.inputs[6].default_value = (*c, 1); mx.inputs[7].default_value = (min(1, c[0]*1.06), c[1]*.82, c[2]*.80, 1); L.new(n.outputs['Fac'], mx.inputs[0]); L.new(mx.outputs[2], I['Base Color'])
        I['Subsurface Weight'].default_value = .12; I['Subsurface Radius'].default_value = (.012, .005, .003); I['Subsurface Scale'].default_value = 1.; I['Specular IOR Level'].default_value = .35
    if teil in ('haar', 'braue'): I['Specular IOR Level'].default_value = .5; I['Sheen Weight'].default_value = .15
    if teil == 'stoff' and fig in ('jonas', 'valentin'): I['Sheen Weight'].default_value = .6; I['Sheen Roughness'].default_value = .35; I['Sheen Tint'].default_value = (*[min(1, x*3+.05) for x in lin(f)], 1)
    if teil == 'pailletten' or (teil == 'stoff' and fig in ('mila', 'rosalie', 'tf0', 'tf1', 'tf2')):
        c = lin((farben or {}).get('stoff', f)); v = N.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 130; t = N.new('ShaderNodeTexCoord'); L.new(t.outputs['UV' if False else 'Object'], v.inputs['Vector'])
        g = N.new('ShaderNodeNewGeometry'); s = N.new('ShaderNodeVectorMath'); s.operation = 'SUBTRACT'; s.inputs[1].default_value = (.5,)*3; L.new(v.outputs['Color'], s.inputs[0])
        sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs[3].default_value = .55; L.new(s.outputs[0], sc.inputs[0]); a = N.new('ShaderNodeVectorMath'); L.new(g.outputs['Normal'], a.inputs[0]); L.new(sc.outputs[0], a.inputs[1])
        n = N.new('ShaderNodeVectorMath'); n.operation = 'NORMALIZE'; L.new(a.outputs[0], n.inputs[0]); L.new(n.outputs[0], I['Normal']); I['Base Color'].default_value = (*c, 1); I['Metallic'].default_value = .65; I['Roughness'].default_value = .30
    _c[k] = m; return m
