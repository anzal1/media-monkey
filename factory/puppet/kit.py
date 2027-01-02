"""kit.py: the workshop. Materials, shapes, lights and a lens for sets that look photographed. One unit is about a centimetre,
the monkey is 3.3 tall, x goes right, y goes away from us, z goes up. Everything a set may use is listed in maker.md."""
import bpy, bmesh, math, os, random, re, sys
from mathutils import Vector as V, Matrix as M, Quaternion, noise

HERE = os.path.dirname(os.path.abspath(__file__)); FONTS = HERE + '/../../assets/fonts/'
SKIES = bpy.utils.resource_path('LOCAL') + '/datafiles/studiolights/world/'
R = random.Random(7); things, lights, flurries, actors = [], [], [], []; _mats = {}; sc = None; still = False      # no blinking while the stills are judged


def reset():
    global sc
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    for l in (things, lights, flurries, actors): l.clear()
    _mats.clear(); R.seed(7); return sc


# ---------- time: everything handmade moves twelve times a second ----------
def soft(x): x = max(0, min(1, x)); return x * x * x * (x * (6 * x - 15) + 10)
def pop(x): x = max(0, min(1, x)); return 1 + 2.4 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2 if x < 1 else 1
def drop(x):      # falls, then two small bounces
    x = max(0, min(1, x))
    if x < .62: return (x / .62) ** 2
    if x < .84: u = (x - .73) / .11; return 1 - .10 * (1 - u * u)
    u = (x - .92) / .08; return 1 - .025 * (1 - u * u)
EASE = {'soft': soft, 'pop': pop, 'drop': drop, 'even': lambda x: max(0, min(1, x)), 'cut': lambda x: float(x >= 1)}


def key(t, ks, ease='soft'):
    if t <= ks[0][0]: return ks[0][1]
    for a, b in zip(ks, ks[1:]):
        if t < b[0]:
            k = EASE[b[2] if len(b) > 2 else ease]((t - a[0]) / max(1e-6, b[0] - a[0])); u, v = a[1], b[1]
            return tuple(p + (q - p) * k for p, q in zip(u, v)) if isinstance(u, (tuple, list)) else u + (v - u) * k
    return ks[-1][1]


# ---------- materials ----------
def rgb(c):
    if not isinstance(c, str): return tuple(c)
    c = c.lstrip('#'); f = lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    return tuple(f(int(c[i:i + 2], 16) / 255) for i in (0, 2, 4))


class Nodes:
    """A principled material and the handful of node moves the recipes below are made of."""
    def __init__(s, name, **k):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree
        s.b = next(n for n in s.nt.nodes if n.type == 'BSDF_PRINCIPLED'); s.set(**k); s.r = R.uniform(0, 90)
    def set(s, **k):
        for a, v in k.items(): i = s.b.inputs[a.replace('_', ' ')]; i.default_value = (*v, 1) if i.type == 'RGBA' and len(v) == 3 else v
    def n(s, t, **k):
        n = s.nt.nodes.new('ShaderNode' + t)
        for a, v in k.items():
            if a in n.inputs: n.inputs[a].default_value = v
            else: setattr(n, a, v)
        return n
    def ln(s, a, b): s.nt.links.new(a, b)
    def co(s, scale=(1, 1, 1), own=True):
        """object coordinates, shifted for every copy so no two are alike"""
        o = s.n('ObjectInfo'); sh = s.n('VectorMath', operation='SCALE'); cx = s.n('CombineXYZ'); ad = s.n('VectorMath', operation='ADD'); mp = s.n('Mapping')
        for i in range(3): s.ln(o.outputs['Random'], cx.inputs[i])
        s.ln(cx.outputs[0], sh.inputs[0]); sh.inputs['Scale'].default_value = 37. if own else 0
        s.ln(s.n('TexCoord').outputs['Object'], ad.inputs[0]); s.ln(sh.outputs[0], ad.inputs[1]); s.ln(ad.outputs[0], mp.inputs[0])
        mp.inputs['Scale'].default_value = scale; mp.inputs['Location'].default_value = (s.r, s.r * .7, s.r * .3); return mp.outputs[0]
    def noise(s, scale, detail=8, rough=.6, vec=None):
        n = s.n('TexNoise', Scale=scale, Detail=detail, Roughness=rough); s.ln(vec or s.co(), n.inputs['Vector']); return n.outputs[0]
    def rng(s, f, a, b, c=0., d=1.):
        n = s.n('MapRange'); s.ln(f, n.inputs[0])
        for i, v in enumerate((a, b, c, d)): n.inputs[i + 1].default_value = v
        return n.outputs[0]
    def mul(s, a, b):
        n = s.n('Math', operation='MULTIPLY'); s.ln(a, n.inputs[0])
        if isinstance(b, (int, float)): n.inputs[1].default_value = b
        else: s.ln(b, n.inputs[1])
        return n.outputs[0]
    def mix(s, f, a, b):
        n = s.n('Mix', data_type='RGBA'); q = [i for i in n.inputs if i.type == 'RGBA']; s.ln(f, n.inputs[0])
        for i, v in zip(q, (a, b)):
            if isinstance(v, tuple): i.default_value = (*v, 1)
            else: s.ln(v, i)
        return [o for o in n.outputs if o.type == 'RGBA'][0]
    def bump(s, h, strength, dist):
        n = s.n('Bump', Strength=strength, Distance=dist); s.ln(h, n.inputs['Height']); at = s.b.inputs['Normal']
        if at.links: s.ln(at.links[0].from_socket, n.inputs['Normal'])
        s.ln(n.outputs[0], at)
    def rough(s, lo, hi, scale=2.2): s.ln(s.rng(s.noise(scale, 8, .7), .3, .7, max(0, lo), hi), s.b.inputs['Roughness'])
    def color(s, col, dust=.35):
        """the colour, with dust settled in patches on whatever looks up"""
        if dust:
            g = s.n('NewGeometry'); z = s.n('SeparateXYZ'); s.ln(g.outputs['Normal'], z.inputs[0]); w = g.outputs['Position']
            f = s.mul(s.mul(s.rng(s.noise(12, 10, .75, w), .42, .72), s.rng(s.noise(.9, 4, .6, w), .3, .7)), s.rng(z.outputs[2], .3, 1)); col = s.mix(s.mul(f, dust), col, (.36, .33, .29))
        if isinstance(col, tuple): s.set(Base_Color=col)
        else: s.ln(col, s.b.inputs['Base Color'])


k_ = lambda c, x: tuple(min(1, v * x) for v in c)
METALS = {'brass': ((.80, .50, .17), .30), 'gold': ((.96, .63, .22), .24), 'steel': ((.62, .62, .63), .26), 'tin': ((.72, .71, .69), .28), 'copper': ((.85, .36, .16), .22), 'iron': ((.10, .10, .105), .5), 'chrome': ((.85, .85, .86), .07)}


def _wood(n, c, k):
    g = n.noise(1., 9, .68, n.co((.9, 6, 11))); f = n.noise(1., 4, .7, n.co((5, 110, 130))); col = n.mix(n.rng(g, .34, .68), k_(c, .5), k_(c, 1.15)); col = n.mix(n.rng(f, .56, .74), col, k_(c, .16))
    col = n.mix(n.rng(n.n('ObjectInfo').outputs['Random'], 0, 1, 0, .4), col, k_(c, .42)); n.color(col, k.get('dust', .4)); n.bump(f, .22, .006); n.bump(g, .12, .02); n.ln(n.rng(g, .3, .7, .55, .36), n.b.inputs['Roughness']); n.set(Coat_Weight=.3, Coat_Roughness=.25)
def _metal(n, c, r, k):
    n.set(Metallic=1., Base_Color=c); n.rough(r - .09, r + .22, 3.4); n.bump(n.noise(1.2, 6, .7, n.co((2, 90, 90))), .09, .005); n.bump(n.noise(5, 3), .06, .03)
    if k.get('rust'):
        f = n.rng(n.noise(1.6, 12, .72), .62 - .35 * k['rust'], .72 - .35 * k['rust']); n.ln(n.mix(f, c, n.mix(n.noise(9, 8), (.10, .025, .008), (.42, .13, .03))), n.b.inputs['Base Color']); n.ln(n.rng(f, 0, 1, 1, .1), n.b.inputs['Metallic']); n.bump(f, .5, .02)
def _plain(n, c, k, r, grain, amt, var=.18, dust=.35, blotch=1.4):
    n.color(n.mix(n.rng(n.noise(blotch, 8, .65), .3, .7), k_(c, 1 - var), k_(c, 1 + var * .6)), k.get('dust', dust)); n.rough(r - .1, r + .14); n.bump(n.noise(grain, 4), amt, .008)
def _brick(n, c, k):
    t = n.n('TexBrick', Scale=1., offset=.5); t.inputs['Mortar Size'].default_value = .035; t.inputs['Mortar Smooth'].default_value = .25; t.inputs['Brick Width'].default_value = k.get('w', 1.1); t.inputs['Row Height'].default_value = k.get('h', .42)
    # walls stand in x and z, floors lie in x and y
    g = n.n('SeparateXYZ'); n.ln(n.n('TexCoord').outputs['Object'], g.inputs[0]); v = n.n('CombineXYZ'); n.ln(g.outputs[0], v.inputs[0]); n.ln(g.outputs[1 if k.get('floor') else 2], v.inputs[1]); n.ln(v.outputs[0], t.inputs['Vector'])
    for a, q in (('Color1', k_(c, 1.1)), ('Color2', k_(c, .55)), ('Mortar', rgb(k.get('mortar', '#a59a8a')))): t.inputs[a].default_value = (*q, 1)
    col = n.mix(n.rng(n.noise(3, 10, .75), .35, .8, 0, .5), t.outputs[0], k_(c, .3)); n.color(col, k.get('dust', .25)); n.bump(t.outputs[1], -.9, .05); n.bump(n.noise(16, 8, .7), .45, .03); n.set(Roughness=k.get('rough', .85))


def mat(kind, color=None, **k):
    """mat('wood', '#7a4a22'), mat('brass'), mat('steel', rust=.6), mat('brick', '#9c4a34', floor=True) ..."""
    idn = (kind, str(color), tuple(sorted(k.items())))
    if idn in _mats: return _mats[idn]
    n = Nodes(kind); c = rgb(color or {'wood': '#8a5a2e', 'paper': '#efe6d0', 'cardboard': '#b08a5b', 'stone': '#8d8a84', 'concrete': '#a19e98', 'brick': '#9c4a34', 'soil': '#4a3423', 'sand': '#d0ad75', 'snow': '#f2f5fa', 'wax': '#f0e2c0', 'leather': '#6b3a1e', 'plaster': '#ddd2bd', 'ink': '#16110d', 'rubber': '#1a1a1b', 'water': '#3e6a72'}.get(kind, '#c9c2b4'))
    if kind in METALS: q, r = METALS[kind]; _metal(n, rgb(color) if color else q, k.get('rough', r), k)
    elif kind == 'wood': _wood(n, c, k)
    elif kind in ('brick', 'tile'): _brick(n, c, {**({'w': 1., 'h': 1., 'rough': .25, 'mortar': '#6b655c'} if kind == 'tile' else {}), **k})
    elif kind == 'plastic': _plain(n, c, k, k.get('rough', .38), 60, .12, .06, .3); n.set(Coat_Weight=.15)
    elif kind == 'ceramic': _plain(n, c, k, .22, 7, .05, .08, .15); n.set(Coat_Weight=.9, Coat_Roughness=.05)
    elif kind == 'paint':       # old paint over wood or tin: chipped through to what is underneath
        u = rgb(k.get('under', '#5b4a3a')); f = n.rng(n.noise(2.6, 13, .78), .66 - .14 * k.get('worn', .5), .68 - .14 * k.get('worn', .5)); n.color(n.mix(f, n.mix(n.rng(n.noise(1.2, 6), .3, .7), k_(c, .86), k_(c, 1.08)), u), k.get('dust', .35)); n.ln(n.rng(f, 0, 1, .34, .8), n.b.inputs['Roughness']); n.bump(f, -.5, .02); n.bump(n.noise(26, 4), .1, .01)
    elif kind == 'glass': n.set(Base_Color=c if color else (1., 1., 1.), Roughness=k.get('rough', .0), IOR=1.45, Transmission_Weight=1.)
    elif kind == 'water': n.set(Base_Color=c, Roughness=.02, IOR=1.33, Transmission_Weight=.85); n.bump(n.noise(1.6, 4, .5), .35, .08)
    elif kind in ('paper', 'cardboard'): _plain(n, c, k, .82, 34, .18, .10, .2, 2.2); n.bump(n.noise(3, 5), .18, .04); n.set(Specular_IOR_Level=.2)
    elif kind == 'cloth':
        w1 = n.n('TexWave', Scale=14., bands_direction='X'); w2 = n.n('TexWave', Scale=14., bands_direction='Z'); [n.ln(n.co(), w.inputs['Vector']) for w in (w1, w2)]; _plain(n, c, k, .9, 9, .1, .15, .2); n.bump(w1.outputs[1], .25, .01); n.bump(w2.outputs[1], .25, .01); n.set(Sheen_Weight=.4)
    elif kind == 'leather': v = n.n('TexVoronoi', Scale=16.); n.ln(n.co(), v.inputs['Vector']); _plain(n, c, k, .48, 20, .1, .3); n.bump(v.outputs[0], .35, .012)
    elif kind in ('stone', 'concrete', 'plaster', 'soil', 'sand'):
        g, a, v = {'stone': (4.5, .6, .35), 'concrete': (11, .35, .18), 'plaster': (6, .28, .12), 'soil': (7, 1., .45), 'sand': (40, .6, .15)}[kind]; _plain(n, c, k, .9, g, a, v); n.bump(n.noise(g * 5, 6, .7), a * .6, .015); n.bump(n.noise(1.1, 9, .7), a, .09)
    elif kind == 'snow': _plain(n, c, k, .6, 22, .5, .02, 0); n.set(Subsurface_Weight=.5, Subsurface_Radius=(.3, .5, .9), Subsurface_Scale=.3)
    elif kind == 'wax': _plain(n, c, k, .42, 5, .12, .06, .15); n.set(Subsurface_Weight=.7, Subsurface_Radius=(.9, .45, .2), Subsurface_Scale=.35)
    elif kind == 'rubber': _plain(n, c, k, .62, 30, .12, .1, .4)
    elif kind == 'ink': n.set(Base_Color=c, Roughness=.6)
    elif kind == 'glow': n.set(Base_Color=(0., 0., 0.), Emission_Color=c, Emission_Strength=float(k.get('power', 12)))
    elif kind == 'wool':
        o = n.n('HairInfo'); n.set(Roughness=.95, Sheen_Weight=.35, Sheen_Roughness=.6, Specular_IOR_Level=.15); q = k.get('var', .35); n.ln(n.mix(o.outputs['Random'], k_(c, 1 - q), tuple(min(1, x * (1 + q) + .01) for x in c)), n.b.inputs['Base Color'])
    else: raise ValueError(f'there is no material called {kind}')
    _mats[idn] = n.m; return n.m


# ---------- things ----------
class Thing:
    """Anything placed on the set. at, turn and size return the thing, so they chain. keys makes it move."""
    def __init__(s, o):
        s.o = o; s.k = {}; s.held = None; s.line = 0; s.stamp = False; things.append(s); f = sys._getframe(1)
        while f:      # the line of the set it was made on, outermost last, so the maker can be told where it ended up
            if f.f_code.co_filename.startswith('scene-'): s.line = f.f_lineno
            f = f.f_back
    def at(s, x=0, y=0, z=0): s.o.location = (x, y, z); return s
    def turn(s, x=0, y=0, z=0): s.o.rotation_euler = tuple(map(math.radians, (x, y, z))); return s
    def size(s, k): s.o.scale = k if isinstance(k, (tuple, list)) else (k,) * 3; return s
    def keys(s, at=None, turn=None, size=None, show=None, ease='soft'):
        """each is [(seconds, value), ...]; a third item in a key names how it arrives: soft, pop, drop, even, cut"""
        for n, v in (('at', at), ('turn', turn), ('size', size), ('show', show)):
            if v: s.k[n] = (sorted(v, key=lambda q: q[0]), ease)
        return s
    def pose(s, t):
        for n, (ks, e) in s.k.items():
            v = key(t, ks, e)
            if n == 'at': s.o.location = v
            elif n == 'turn': s.o.rotation_euler = tuple(map(math.radians, v))
            elif n == 'size': s.o.scale = v if isinstance(v, tuple) else (max(v, 1e-4),) * 3
            else:
                for o in (s.o, *s.o.children_recursive): o.hide_render = v < .5


def _ob(name, bm, m=None, bev=0, smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    if m: me.materials.append(m)
    if bev: b = o.modifiers.new('b', 'BEVEL'); b.width, b.segments, b.limit_method = bev, 3, 'ANGLE'
    if smooth or bev: me.shade_smooth()
    return o
def real(o):
    """turns a curve or a modified mesh into a plain mesh of its own"""
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); n = bpy.data.objects.new(o.name, me); sc.collection.objects.link(n); n.matrix_world = o.matrix_world; bpy.data.objects.remove(o); return n
def group(*parts):
    e = bpy.data.objects.new('group', None); sc.collection.objects.link(e)
    for p in parts:
        for q in (p if isinstance(p, (list, tuple)) else [p]): q.o.parent = e
    return Thing(e)
def box(w, d, h, m, bevel=.03):
    """stands on its base: w along x, d along y, h up"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1, matrix=M.Translation((0, 0, h / 2)) @ M.Diagonal((w, d, h, 1))); return Thing(_ob('box', bm, m, min(bevel, w / 3, d / 3, h / 3)))
def _spin(pr, m, seg):
    bm = bmesh.new(); vs = [bm.verts.new((max(r, 0), 0, z)) for r, z in pr]; es = [bm.edges.new(p) for p in zip(vs, vs[1:])]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * math.pi, steps=seg); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return _ob('lathe', bm, m, .012, True)
def lathe(profile, m, seg=56):
    """turned on a wheel: profile is [(radius, height), ...] from the bottom up. Start and end at radius 0 to close it"""
    return Thing(_spin(profile, m, seg))
def rod(r, h, m, top=None): t = r if top is None else top; return Thing(_spin([(0, 0), (r, 0), (t, h), (0, h)], m, 40))
def ball(r, m, squash=(1, 1, 1)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=r, matrix=M.Diagonal((*squash, 1))); return Thing(_ob('ball', bm, m, 0, True))
def tube(points, r, m, radii=None, closed=False):
    """a bent rod, wire, branch or rope through the points; radii scales the thickness at each"""
    c = bpy.data.curves.new('tube', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 5; c.use_fill_caps = True; s = c.splines.new('BEZIER'); s.bezier_points.add(len(points) - 1); s.use_cyclic_u = closed
    for i, (p, q) in enumerate(zip(s.bezier_points, points)): p.co = q; p.handle_left_type = p.handle_right_type = 'AUTO'; p.radius = radii[i] if radii else 1
    if m: c.materials.append(m)
    o = bpy.data.objects.new('tube', c); sc.collection.objects.link(o); return Thing(o)
def cut(outline, depth, m, bevel=.03, smooth=False):
    """sawn from a board: outline is [(x, z), ...] seen from the front, depth goes away from us"""
    c = bpy.data.curves.new('cut', 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = max(.001, depth / 2 - bevel); c.bevel_depth = bevel; c.bevel_resolution = 2; c.offset = -bevel
    s = c.splines.new('BEZIER'); s.bezier_points.add(len(outline) - 1); s.use_cyclic_u = True
    for p, (x, z) in zip(s.bezier_points, outline): p.co = (x, z, 0); p.handle_left_type = p.handle_right_type = 'AUTO' if smooth else 'VECTOR'
    c.materials.append(m); o = bpy.data.objects.new('cut', c); sc.collection.objects.link(o); o.rotation_euler[0] = math.pi / 2; e = bpy.data.objects.new('cut', None); sc.collection.objects.link(e); o.parent = e; return Thing(e)
def blob(balls, m, lumps=.03, fine=.06):
    """clay: [((x, y, z), radius), ...] melted into one soft shape"""
    return Thing(_melt('blob', [(c, r, (1, 1, 1)) for c, r in balls], m, fine, 8, lumps))
def _melt(name, bl, m, vox=.03, it=8, lumps=.03):
    vox = max(vox, max(max(c[k] + r for c, r, _ in bl) - min(c[k] - r for c, r, _ in bl) for k in range(3)) / 110)      # as fine as its size needs: a chair at a crumb's detail takes minutes
    bm = bmesh.new()
    for c, r, s in bl: bmesh.ops.create_icosphere(bm, subdivisions=4, radius=r, matrix=M.Translation(c) @ M.Diagonal((*s, 1)))
    o = _ob(name, bm, m, 0, True); q = o.modifiers.new('r', 'REMESH'); q.mode, q.voxel_size, q.use_smooth_shade = 'VOXEL', vox, True; z = o.modifiers.new('s', 'SMOOTH'); z.iterations, z.factor = it, .6
    o = real(o)
    for v in o.data.vertices: v.co += v.normal * (noise.noise(v.co * 3.1) * lumps + noise.noise(v.co * 9) * lumps * .47)
    o.data.shade_smooth(); return o
def font(name='Jost'):
    for d in ('film/', ''):
        for f in sorted(os.listdir(FONTS + d)):
            if f.endswith('.ttf') and re.sub('[ -]', '', f.lower()).startswith(re.sub('[ -]', '', name.lower())): return bpy.data.fonts.load(FONTS + d + f, check_existing=True)
    raise ValueError(f'there is no font called {name}')
def text(words, high, m, fit=None, face='Jost', thick=.006):
    """writing that stands upright facing us, centred on its place; high is the height of a capital; fit is the widest it may be"""
    c = bpy.data.curves.new('text', 'FONT'); c.body = str(words); c.size = high / .7; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = thick / 2; c.font = font(face); c.materials.append(m)
    o = bpy.data.objects.new('text', c); sc.collection.objects.link(o); bpy.context.view_layer.update()
    if fit and o.dimensions.x > fit: c.size *= fit / o.dimensions.x
    o.rotation_euler[0] = math.pi / 2; e = bpy.data.objects.new('text', None); sc.collection.objects.link(e); o.parent = e; return Thing(e)
def sheet(w, h, m, curl=.08, lines=(), ink=None, face='Courier Prime', high=None):
    """a real sheet of paper standing up facing us, a little curled, with a few lines of writing. turn(-90) lays it flat, face up"""
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=14, y_segments=14, size=.5); a, b = R.uniform(-1, 1), R.uniform(-1, 1); bend = lambda x, z: -curl * min(w, h) * ((x * 2) ** 2 * .5 + a * x * z * 1.4 + b * z * z) - .004
    for v in bm.verts: x, z = v.co.x, v.co.y; v.co = (x * w, bend(x, z), z * h)
    o = _ob('sheet', bm, m, 0, True); q = o.modifiers.new('t', 'SOLIDIFY'); q.thickness = .012; parts = [Thing(o)]; n = len(lines); hi = high or min(h * .6 / max(n, 1) * .6, w * .16)
    for i, l in enumerate(lines): z = (h * .5 - h * .9 * (i + 1) / (n + 1) - h * .05) / h; parts.append(text(l, hi, ink or mat('ink'), w * .84, face, .002).at(0, bend(0, z) - .016, z * h))
    return group(parts)
def cloth(w, h, m, folds=6, deep=.25):
    """hangs from its top edge, z = 0 down to -h, in soft folds"""
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=150, y_segments=40, size=.5); p = R.uniform(0, 9)
    for v in bm.verts:
        x, z = v.co.x, v.co.y - .5; k = .35 + .65 * min(1, -z * 1.6); v.co = (x * w + .1 * math.sin(z * 5 + x * 9), deep * k * (math.sin(x * folds * 6.28 + .7 * math.sin(z * 3 + p)) + .5 * noise.noise(V((x * folds * 1.7, z * 2, p)))), z * h)
    o = _ob('cloth', bm, m, 0, True); o.modifiers.new('t', 'SOLIDIFY').thickness = .03; return Thing(o)
def ground(w, d, m, bumps=0, scale=.5):
    """the floor, its top at z = 0, with its middle at the origin; bumps raises hills that high, and leaves the middle flat"""
    bm = bmesh.new(); n = 120 if bumps else 1; bmesh.ops.create_grid(bm, x_segments=n, y_segments=n, size=.5)
    for v in bm.verts:
        x, y = v.co.x * w, v.co.y * d; f = soft((math.hypot(x, y) - 1.6) / 3.5); v.co = (x, y, bumps * f * (noise.noise(V((x * scale, y * scale, 3))) + .4 * noise.noise(V((x * scale * 3, y * scale * 3, 7)))) + (.1 * bumps * noise.noise(V((x * 1.3, y * 1.3, 1)))) * f)
    if not m.name.startswith(('water', 'glass')):      # a floor that mirrors the light behind him burns a white patch into the picture
        m = m.copy()
        for q in m.node_tree.nodes:
            if q.type == 'BSDF_PRINCIPLED': q.inputs['Specular IOR Level'].default_value = .16; q.inputs['Coat Weight'].default_value = 0
    return Thing(_ob('ground', bm, m, 0, bool(bumps)))
def book(w, d, h, color, title='', face='Jost', ink='#e8c677'):
    """lies flat, spine towards us; w is the length of the spine, h how thick it is"""
    c = mat('cloth', color, dust=.4); pg = mat('paper', '#e6d8b8'); p = [box(w, d, .07, c, .02), box(w, d, .07, c, .02).at(0, 0, h - .07), box(w, .08, h, c, .03).at(0, -d / 2, 0)]
    for i in range(max(3, int((h - .14) / .05))): p.append(box(w - .14 + R.uniform(-.02, .02), d - .12, .038, pg, .004).at(R.uniform(-.01, .01), R.uniform(.0, .03), .075 + i * (h - .15) / max(3, int((h - .14) / .05))))
    if title: p.append(text(title, h * .42, mat('ink', ink), w * .84, face, .004).at(0, -d / 2 - .045, h / 2))
    return group(p)
def screen(w, h, lines, color='#7dffb0', back='#04120a', power=5, face='JetBrains Mono', high=None):
    """a lit screen standing up facing us with writing on it, centred on its place"""
    p = [box(w, .04, h, mat('glow', back, power=1.5), .01).at(0, .025, -h / 2)]; n = len(lines); g = mat('glow', color, power=power); hi = high or min(h * .55 / max(n, 1), w * .16)
    for i, l in enumerate(lines): p.append(text(l, hi, g, w * .86, face, .003).at(0, -.006, h * .5 - h * (i + .5) / n))
    return group(p)
def fuzz(thing, color, long=.06, many=3000, curl=.03, thick=.0045):
    """covers a thing in wool"""
    for o in (thing.o, *thing.o.children_recursive):
        if o.type == 'CURVE': o.data.materials.clear(); n = real(o) if not o.parent else None; o = n or o; thing.o = n or thing.o
        if o.type == 'MESH': wool(o, many, long, mat('wool', color), curl, thick, R.randint(1, 999))
    return thing
def wool(o, count, ln, m, curl=.05, th=.0045, seed=1, kids=6, spread=.09):
    o.data.materials.append(m); p = o.modifiers.new('wool', 'PARTICLE_SYSTEM').particle_system; s = p.settings; p.seed = seed; s.type = 'HAIR'; s.count = int(count); s.hair_length = ln; s.hair_step = s.render_step = 4; s.use_advanced_hair = True
    q = spread / .09; s.normal_factor = .012; s.factor_random = .016 * q; s.tangent_factor = s.brownian_factor = 0; s.length_random = .7; s.material = len(o.data.materials); s.root_radius, s.tip_radius, s.radius_scale = 1., .35, th
    s.child_type = 'SIMPLE'; s.rendered_child_count = kids; s.child_length = 1; s.child_radius = spread; s.child_roundness = 1; s.roughness_1 = .05 * q; s.roughness_1_size = .25; s.roughness_2 = .06 * q; s.roughness_endpoint = .07 * q; s.kink = 'CURL'; s.kink_amplitude = curl; s.kink_frequency = 2.2; return o
def grass(w, d, color='#5d7a2c', high=.5, many=2500):
    """a patch of grass or moss, its middle at the origin, standing on z = 0"""
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=20, y_segments=20, size=.5)
    for v in bm.verts: v.co = (v.co.x * w, v.co.y * d, .01 + .04 * noise.noise(v.co * 7))
    o = _ob('grass', bm, mat('soil')); wool(o, many, high, mat('wool', color, var=.5), .02, .011, 3, 8); s = o.modifiers[0].particle_system.settings; s.child_radius = .22; s.kink = 'NO'; s.factor_random = .05; s.roughness_2 = .12; s.tip_radius = .05; return Thing(o)


def copy(thing, x=0, y=0, z=0, turn=0, size=1):
    """another one just like it"""
    def dup(o, parent):
        n = o.copy(); sc.collection.objects.link(n); n.parent = parent
        for c in o.children: dup(c, n)
        return n
    thing.stamp = True; n = dup(thing.o, thing.o.parent); n.location = (x, y, z); n.rotation_euler[2] += math.radians(turn); n.scale = [v * size for v in n.scale]; return Thing(n)
def scatter(thing, many, x, y, z=0, keep=1.3, turn=180, size=.25, seed=1, flat=True):
    """copies thrown about: x and y are (from, to); keep is the clear circle around the origin; size is how much they vary"""
    q = random.Random(seed); out, tries = [], 0
    while len(out) < many and tries < many * 30:
        tries += 1; a, b = q.uniform(*x), q.uniform(*y)
        if math.hypot(a, b) < keep: continue
        c = copy(thing, a, b, z if not isinstance(z, tuple) else q.uniform(*z), q.uniform(-turn, turn), 1 + q.uniform(-size, size)); out.append(c)
        if not flat: c.o.rotation_euler[0], c.o.rotation_euler[1] = q.uniform(0, 6.28), q.uniform(0, 6.28)
    return out
def flurry(thing, many, x, y, z, move=(0, 0, -1), sway=.2, spin=90, seed=1):
    """snow, rain, dust, sparks, confetti, falling papers: copies that drift through a box for ever. move is units a second"""
    q = random.Random(seed); lo = V((x[0], y[0], z[0])); wd = V((x[1] - x[0], y[1] - y[0], z[1] - z[0]))
    for _ in range(many): flurries.append((copy(thing, size=q.uniform(.7, 1.3)).o, V([q.random() * w for w in wd]), lo, wd, V(move) * q.uniform(.75, 1.25), sway, spin * q.uniform(-1, 1), V([q.uniform(0, 6.28) for _ in range(3)])))
    thing.o.hide_render = True
    for o in thing.o.children_recursive: o.hide_render = True
def move_flurries(t):
    for o, p, lo, wd, v, sway, spin, ph in flurries:
        q = p + v * t; o.location = lo + V([q[i] % wd[i] if wd[i] else 0 for i in range(3)]) + V((math.sin(t * 2 + ph.x), math.cos(t * 1.7 + ph.y), 0)) * sway
        o.rotation_euler = [ph[i] + math.radians(spin) * t * (1, .7, .4)[i] for i in range(3)]


# ---------- light ----------
def sky(name='interior', level=.4, turn=0):
    """a real place, photographed all round, lights the set and shows blurred behind it"""
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND'); e = nt.nodes.new('ShaderNodeTexEnvironment')
    if not os.path.exists(f'{SKIES}{name}.exr'): raise ValueError(f'there is no sky called {name}')
    e.image = bpy.data.images.load(f'{SKIES}{name}.exr'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = math.radians(turn); nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = level
WARMTH = {'candle': '#ff9b45', 'lamp': '#ffc07a', 'warm': '#ffdcb0', 'white': '#fff4e6', 'day': '#e8f0ff', 'moon': '#8fb4ff', 'neon': '#ff4fa0', 'screen': '#7ad0ff'}
class Lamp:
    def __init__(s, l, o, e): s.l, s.o, s.e, s.k, s.f = l, o, e, None, 0; lights.append(s)
    def keys(s, power): s.k = sorted(power, key=lambda q: q[0]); return s
    def flicker(s, much=.25): s.f = much; return s
    def pose(s, t): s.l.energy = s.e * (key(t, s.k) if s.k else 1) * (1 + s.f * noise.noise(V((t * 5, s.e, 0))) * 1.6)
def light(turn, up, power=1, color='warm', soft=.15, to=(0, 0, 1.8), far=14):
    """a lamp outside the picture. turn is degrees round from us (0 is over our shoulder, 90 is from the right, 180 from behind), up is how high; power 1 is a strong main light"""
    a, b = math.radians(turn), math.radians(up); d = V((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))) * far
    l = bpy.data.lights.new('a', 'AREA'); l.size = max(.1, soft * far); l.color = rgb(WARMTH.get(color, color)); o = bpy.data.objects.new('a', l); sc.collection.objects.link(o); o.location = V(to) + d; o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); return Lamp(l, o, 2300 * power * (far / 14) ** 2)
def bulb(x, y, z, power=1, color='lamp', size=.12):
    """a small light in the picture itself: a candle flame, a lamp, a screen's shine"""
    l = bpy.data.lights.new('p', 'POINT'); l.shadow_soft_size = size; l.color = rgb(WARMTH.get(color, color)); o = bpy.data.objects.new('p', l); sc.collection.objects.link(o); o.location = (x, y, z); return Lamp(l, o, 110 * power)
def sparkle(many=20, x=(-12, 12), y=(13, 26), z=(-.5, 10), colors=('#ffb060', '#ffd090', '#ff7a3a', '#9fc4ff'), power=90, seed=11):
    """far small lights that the lens turns into soft discs"""
    q = random.Random(seed)
    for _ in range(many): ball(q.uniform(.05, .12), mat('glow', q.choice(colors), power=power)).at(q.uniform(*x), q.uniform(*y), q.uniform(*z))


LOOK = 'AgX - Medium High Contrast'


# ---------- the lens ----------
class Lens:
    """Aimed the way a photographer thinks: what it looks at, how much height it takes in, from which side and how high up."""
    def __init__(s, keys, mm=50, blur=.06, focus='hero'):
        c = bpy.data.cameras.new('c'); s.o = bpy.data.objects.new('c', c); sc.collection.objects.link(s.o); sc.camera = s.o; s.c = c; c.sensor_fit = 'VERTICAL'; c.sensor_height = 36; c.lens = mm; c.clip_start = .02; c.dof.use_dof = True; c.dof.aperture_blades = 8; c.shift_y = -.065
        s.keys, s.blur, s.focus = [(k['t'], (*k['look'], k['high'], k.get('turn', 0), k.get('up', 8))) for k in keys], blur, focus; s.soft = {}
    def pose(s, t, eyes):
        ks = s.keys; n = len(ks)
        if n == 1: v = ks[0][1]
        else:
            i = max(0, min(n - 2, sum(t > k[0] for k in ks[1:]))); a, b = ks[i], ks[i + 1]; u = soft((t - a[0]) / (b[0] - a[0])) if n == 2 else max(0, min(1, (t - a[0]) / (b[0] - a[0]))); p0, p3 = ks[max(0, i - 1)][1], ks[min(n - 1, i + 2)][1]
            v = [.5 * (2 * q + (w - o) * u + (2 * o - 5 * q + 4 * w - x) * u * u + (3 * q - o - 3 * w + x) * u ** 3) for o, q, w, x in zip(p0, a[1], b[1], p3)]
        look, high, a, b = V(v[:3]), max(.3, v[3]), math.radians(v[4]), math.radians(max(-20, min(85, v[5]))); d = high * s.c.lens / 36
        at = look + V((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))) * d; s.o.location = at; s.o.rotation_euler = (look - at).to_track_quat('-Z', 'Y').to_euler(); ax = (look - at).normalized()
        f = key(t, s.focus) if isinstance(s.focus, list) else look if s.focus == 'look' else eyes; z = max(.2, (V(f) - at).dot(ax)); s.c.dof.focus_distance = z; s.c.dof.aperture_fstop = max(.005, (s.c.lens ** 2) * 1e-3 / (z * 36 * max(.002, s.blur)))


def develop(scale=100, samples=24, ev=0., most=0):
    """most: seconds a picture may take; the denoiser makes the best of what there is by then"""
    r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles
    if os.uname().sysname == 'Darwin':
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices(); cy.device = 'GPU'
        for d in pr.devices: d.use = d.type == 'METAL'
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, scale; cy.samples = samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 8; cy.time_limit = most; cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 6
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = LOOK; sc.view_settings.exposure = ev; r.image_settings.file_format = 'PNG'; r.use_persistent_data = True
