"""monkey.py: the felt puppet. Wool over clay, glass eyes, jointed arms and legs, and a box of mouths to swap, as in real stop motion."""
import bpy, bmesh, math, random
from mathutils import Euler, Vector as V, Matrix as M
import kit
from kit import Thing, _melt, _ob, mat, wool, tube, real, key, soft, rgb

H = V((0, -.06, 2.42)); UP, LOW = .62, .70      # middle of the head; upper arm and forearm
# eyes: size, lid closed 0 to 1, brow height, brow slant (plus is worried, minus is cross), one brow higher, mouth
FACES = {'calm': (1, .06, 0, 0, 0, 'smile'), 'happy': (1.03, .05, .05, .1, 0, 'grin'), 'shock': (1.30, -.2, .15, .15, 0, 'o'), 'worry': (1.08, 0, .05, .55, 0, 'wobble'), 'sad': (1, .34, 0, .6, 0, 'sad'), 'smug': (1, .46, .02, -.1, .11, 'smirk'),
         'cross': (1, .26, -.06, -.5, 0, 'flat'), 'doubt': (1, .42, -.01, -.1, .09, 'flat'), 'asleep': (1, 1, -.02, .1, 0, 'flat'), 'shout': (1.12, -.1, .1, -.3, 0, 'big'), 'proud': (1, .30, .05, .15, 0, 'smile')}
HANDS = {'rest': (.80, -.28, .86), 'hip': (.74, -.30, .98), 'up': (1.30, -.25, 2.45), 'wave': (1.34, -.35, 2.15), 'out': (1.55, -.45, 1.55), 'point': (.95, -1.15, 1.75), 'chest': (.34, -.84, 1.30), 'chin': (.30, -1.10, 1.62), 'belly': (.30, -.86, .95), 'cheek': (.72, -.95, 1.98), 'offer': (.60, -1.20, 1.35), 'eyes': (.34, -1.16, 2.38), 'head': (1.02, -.50, 2.66), 'shrug': (1.25, -.55, 1.45)}
limb = lambda a, b, ra, rb, n=12: [(V(a).lerp(V(b), i / n), ra + (rb - ra) * i / n, (1, 1, 1)) for i in range(n + 1)]


class Monkey:
    def __init__(s, fur='#6d4526', skin='#cba985', tuft=True, thin=1., seed=3):
        s.k, s.held, s.hat = {}, [], False; j = random.Random(seed); s.wob = [(j.gauss(0, 1), j.gauss(0, 1), j.gauss(0, 1)) for _ in range(400)]; s.seed = seed
        BR, CR, DK = mat('wool', fur), mat('wool', skin), mat('wool', '#3a2418'); c = lambda n: n * thin
        e = lambda n, p, at: s._piv(n, p, at)
        s.root = e('monkey', None, (0, 0, 0)); s.neck = e('neck', s.root, (0, 0, 1.85)); s.parts = {'body': s.root, 'head': s.neck}
        put = lambda o, p, at=(0, 0, 0): (setattr(o, 'parent', p), setattr(o, 'location', V(at)))[0]
        def part(name, balls, m, n, ln, p, off=(0, 0, 0), vox=.03, it=8, lumps=.03, curl=.045, th=.0045, spread=.09):
            o = _melt(name, [(V(q) - V(off), r, z) for q, r, z in balls], m, vox, it, lumps); wool(o, c(n), ln, m, curl, th, n % 97, 6, spread); put(o, p); return o
        part('torso', [((0, 0, 1.05), .62, (1, .86, 1.1)), ((0, -.02, .75), .64, (1.02, .9, .85)), ((0, 0, 1.5), .42, (1, .85, 1)), ((-.40, 0, 1.46), .19, (1, 1, 1)), ((.40, 0, 1.46), .19, (1, 1, 1))], BR, 9000, .11, s.root)
        part('belly', [((0, -.30, 1.0), .42, (.95, .66, 1.15))], CR, 3000, .09, s.root, curl=.03)
        s.legs, s.arms, s.fore, s.grip = [], [], [], []
        for q in (-1, 1):
            g = e('leg', s.root, (q * .27, -.04, .50)); part('leg', limb((0, 0, 0), (q * .04, -.05, -.36), .25, .20) + [((q * .05, -.20, -.36), .20, (.95, 1.35, .7))], BR, 1800, .10, g); s.legs.append(g)
            u = e('up', s.root, (q * .42, -.02, 1.46)); part('up', limb((0, 0, 0), (0, 0, -UP), .19, .165), BR, 1700, .10, u); s.arms.append(u)
            f = e('fore', s.root, (q * .8, -.2, .9)); part('fore', limb((0, 0, 0), (0, 0, -LOW + .12), .165, .14), BR, 1500, .10, f); part('hand', [((0, 0, -LOW), .17, (1, .9, 1.05)), ((-q * .12, -.06, -LOW + .03), .075, (1, 1, 1.2))], CR, 1300, .065, f, curl=.03); s.fore.append(f)
            s.grip.append(V((q * .8, -.2, .9)))
        h = lambda l: [(H + V(p), r, z) for p, r, z in l]; N = s.neck.location
        part('head', h([((0, 0, 0), .80, (1.02, .92, .94)), ((-.34, -.12, -.18), .42, (1, 1, 1)), ((.34, -.12, -.18), .42, (1, 1, 1))]), BR, 13000, .12, s.neck, N)
        part('face', h([((-.25, -.52, .10), .31, (1, .62, 1.08)), ((.25, -.52, .10), .31, (1, .62, 1.08)), ((0, -.60, -.26), .40, (1.16, .72, .76)), ((0, -.58, -.05), .3, (1.2, .7, 1))]), CR, 6500, .045, s.neck, N, .025, curl=.03)
        part('ears', h([((q * .88, .02, .02), .33, (.62, .45, 1)) for q in (-1, 1)]), BR, 2600, .10, s.neck, N); part('earin', h([((q * .92, -.10, 0), .22, (.6, .34, 1)) for q in (-1, 1)]), CR, 1300, .07, s.neck, N, curl=.03)
        s.tail = e('tail', s.root, (0, .45, .55)); t = tube([(0, 0, 0), (.2, .45, -.20), (.75, .60, -.05), (1.05, .40, .45), (.95, .25, .90), (.65, .30, .95), (.62, .35, .65)], .115, BR).o; t = real(t); wool(t, c(3000), .09, BR, .045, seed=9); put(t, s.tail)
        if tuft:
            for i, (x, z, lean) in enumerate([(-.10, .26, -.16), (0, .38, .02), (.10, .30, .20)]):
                t = real(tube([H - N + V(p) for p in ((x, -.16, .66), (x + lean * .35, -.24, .74 + z * .45), (x + lean, -.36, .74 + z * .9), (x + lean * 1.5, -.50, .70 + z * .85))], .065, BR, [1, .9, .6, .15]).o); wool(t, c(320), .05, BR, .02, seed=40 + i); put(t, s.neck)
        part('nose', h([((0, -.925, -.10), .075, (1.35, .6, .8))]), DK, 250, .03, s.neck, N, .015, 3, curl=.01, th=.004)
        g = s._glass(); s.eyes, s.lids, s.brows = [], [], []
        for q in (-1, 1):
            bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=.225); o = _ob('eye', bm, g, 0, True); put(o, s.neck, H - N + V((q * .275, -.755, .12))); s.eyes.append(o)
            bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=.250); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, -1), clear_outer=True)      # a felt cap that rolls over the glass
            l = _ob('lid', bm, mat('cloth', fur, dust=0), 0, True); l.modifiers.new('t', 'SOLIDIFY').thickness = .018; l = real(l); wool(l, 900, .016, BR, .006, .0032, 60 + q, 6, .022); put(l, s.neck, o.location); s.lids.append(l)
            a = H + V((q * .31, -.75, .49)); b = part('brow', limb(H + V((q * .15, -.80, .50)), H + V((q * .47, -.69, .48)), .036, .020, 8), DK, 420, .030, s.neck, a, .018, 3, curl=.012, spread=.030); b.location = a - N; s.brows.append((b, b.location.copy()))
        s.mouths = s._mouths(H - N); s.face('calm'); kit.actors.append(s)

    def _piv(s, n, p, at): e = bpy.data.objects.new(n, None); kit.sc.collection.objects.link(e); e.parent = p; e.location = at; e.rotation_mode = 'XYZ'; return e

    def _glass(s):      # a black pupil in an amber iris, under a clear dome
        n = kit.Nodes('bead', Roughness=.03, IOR=1.52, Coat_Weight=1., Coat_Roughness=.01); g, v, l = n.n('SeparateXYZ'), n.n('CombineXYZ'), n.n('VectorMath', operation='LENGTH'); o = n.n('TexCoord').outputs['Object']
        n.ln(o, g.inputs[0]); n.ln(g.outputs[0], v.inputs[0]); n.ln(g.outputs[2], v.inputs[1]); n.ln(v.outputs[0], l.inputs[0]); d = l.outputs['Value']
        iris = n.mix(n.rng(d, .150, .185), n.mix(n.rng(n.noise(26, 4, .6, o), .35, .65), (.20, .060, .010), (.62, .26, .045)), (.03, .010, .004)); n.ln(n.mix(n.rng(d, .098, .112), (.002, .002, .002), iris), n.b.inputs['Base Color']); return n.m

    def _mouths(s, h):
        thr = mat('ink', '#2e1a12'); dark = mat('ink', '#2a0a0a'); tongue = mat('wool', '#c4584f'); out = {}
        lines = {'smile': [(-.25, -.90, -.25), (-.13, -.955, -.345), (.05, -.965, -.355), (.25, -.90, -.22)], 'flat': [(-.17, -.935, -.32), (0, -.97, -.315), (.17, -.935, -.32)], 'sad': [(-.23, -.89, -.43), (-.09, -.965, -.315), (.09, -.965, -.315), (.23, -.89, -.43)], 'smirk': [(-.15, -.935, -.345), (.04, -.965, -.35), (.20, -.925, -.29), (.27, -.88, -.20)], 'wobble': [(-.20, -.92, -.35), (-.11, -.955, -.30), (-.02, -.97, -.36), (.08, -.96, -.30), (.19, -.92, -.37)]}
        for k, p in lines.items(): o = tube([h + V(q) + V((0, -.012, 0)) for q in p], .030, thr).o; o.parent = s.neck; out[k] = [o]
        for k, (x, z, y) in {'o': (.105, .125, -.36), 'big': (.20, .19, -.36), 'grin': (.22, .12, -.31)}.items():
            f = lambda a: (math.cos(a) * x, math.sin(a) * z * (1 if k != 'grin' or math.sin(a) < 0 else .25)); ring = [f(i / 20 * 6.2832) for i in range(20)]; bulge = lambda u, w: -.985 + .50 * u * u + .4 * w * w      # follows the round of the muzzle
            bm = bmesh.new(); c0 = bm.verts.new(h + V((0, bulge(0, 0) - .012, y))); rows = [[bm.verts.new(h + V((a * q, bulge(a * q, b * q) - .012, y + b * q))) for a, b in ring] for q in (.35, .7, 1)]
            for i in range(20):
                bm.faces.new((c0, rows[0][i], rows[0][(i + 1) % 20]))
                for a, b in zip(rows, rows[1:]): bm.faces.new((a[i], b[i], b[(i + 1) % 20], a[(i + 1) % 20]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = _ob('mouth', bm, dark, 0, True); r = tube([h + V((a, bulge(a, b) - .012, y + b)) for a, b in ring], .030, thr, closed=True).o
            t = _melt('tongue', [(h + V((0, bulge(0, z * .6) - .004, y - z * .62)), x * .52, (1.15, .30, .50))], tongue, .010, 2, .003); wool(t, 400, .006, tongue, .002, .002, 5, 4, .008); out[k] = [o, r, t]
            for q in out[k]: q.parent = s.neck
        return out

    # ---------- acting: each takes [(seconds, value), ...] or a single value ----------
    def _k(s, n, v): s.k[n] = sorted(v, key=lambda q: q[0]) if isinstance(v, list) else [(0, v)]; return s
    def at(s, v): return s._k('at', v)
    def turn(s, v): return s._k('turn', v)
    def lean(s, v): return s._k('lean', v)
    def sit(s, v): return s._k('sit', v)
    def face(s, v): return s._k('face', v)
    def look(s, v): return s._k('look', v)
    def tilt(s, v): return s._k('tilt', v)
    def right(s, v): return s._k('right', v)
    def left(s, v): return s._k('left', v)
    def size(s, v): return s._k('size', v)
    def blink(s, times): s.k['blink'] = list(times); return s
    def hold(s, thing, hand='right', at=(0, 0, 0), turn=(0, 0, 0), frm=0, to=1e9):
        """the thing goes where the hand goes; at is how far its own origin sits from the middle of the hand"""
        s.held.append((thing, 0 if hand == 'left' else 1, V(at), tuple(map(math.radians, turn)), frm, to)); thing.held = True; return s
    worn = ()
    def wear(s, thing, on='head'):
        """on 'head' the origin is the middle of the head, on 'body' it is the ground between the feet"""
        thing.o.parent = s.parts[on]; s.worn = [*s.worn, *([thing.o] if on == 'head' else [])]
        if on == 'head': s.hat = True; thing.o.location = V(thing.o.location) + H - s.neck.location
        return s

    def eyes_at(s): return s.neck.matrix_world @ (H - s.neck.location + V((0, -.95, .12)))

    def pose(s, t, cam):
        k = int(t * 12 + 1e-6) / 12; w = s.wob[(int(k * 12) + s.seed * 31) % 400]; g = lambda n, d, e='soft': key(k, s.k[n], e) if n in s.k else d
        at, sit, size = V(g('at', (0, 0, 0))), g('sit', 0), g('size', 1.); gone = (V(at) - V(key(k - .09, s.k['at']))).length if 'at' in s.k else 0; step = 0
        if 'at' in s.k:      # he waddles when he is moved along the floor
            far = sum((V(key(i / 12, s.k['at'])).xy - V(key((i - 1) / 12, s.k['at'])).xy).length for i in range(1, int(k * 12) + 1)); step = math.sin(far * 4.2) * min(1, gone / .05)
        lean = g('lean', (0, 0)); lean = lean if isinstance(lean, (tuple, list)) else (lean, 0); breathe = math.sin(k * 2.2 + s.seed) * .006
        s.root.location = at + V((0, 0, (-.30 * sit + abs(step) * .05) * size)); s.root.scale = (size, size, size * (1 + breathe)); s.root.rotation_euler = (math.radians(lean[0]) + w[0] * .003, math.radians(lean[1]) + step * .07, math.radians(g('turn', 0)) + w[1] * .003)
        for q, l in zip((-1, 1), s.legs): l.location = (q * (.27 + .05 * sit), -.04 - .34 * sit, .50 - .02 * sit); l.rotation_euler = (-1.42 * sit + step * q * .45, 0, q * .22 * sit)
        s.tail.rotation_euler = (0, .10 * math.sin(k * 1.7 + s.seed), .16 * math.sin(k * 1.3)); bpy.context.view_layer.update(); inv = s.root.matrix_world.inverted()
        # head and eyes find what he is looking at
        ks = s.k.get('look', [(0, 'us')]); i = max(0, sum(k >= q[0] - 1e-6 for q in ks) - 1); aim = lambda v: s._angles(inv @ (cam if v == 'us' else V(v))); a, b = aim(ks[i][1]), None
        if i: b = aim(ks[i - 1][1]); u = soft((k - ks[i][0]) / .30); a = tuple(p + (q - p) * u for p, q in zip(b, a)); 
        fast = soft((k - ks[i][0]) / .12) if i else 1; yaw, pit = a; hy, hp = max(-1.15, min(1.15, yaw * .78)), max(-.6, min(.55, pit * .8))
        tl = g('tilt', 0); s.neck.rotation_euler = (hp + w[2] * .006, math.radians(tl) + .012 * math.sin(k * 1.1), hy); ey, ep = max(-.42, min(.42, yaw - hy)), max(-.35, min(.35, pit - hp)); turning = math.sin(math.pi * max(0, min(1, (k - ks[i][0]) / .30))) * .25 * (1 if i and aim(ks[i][1])[0] > b[0] else -1) if i else 0
        # the face is swapped behind a blink
        fs = s.k['face']; i = max(0, sum(k >= q[0] - 1e-6 for q in fs) - 1); es, lid, bz, bt, one, mouth = FACES[fs[i][1]]
        if i and k - fs[i][0] < .3: u = kit.pop((k - fs[i][0]) / .25); o = FACES[fs[i - 1][1]]; es, lid, bz, bt, one = (p + (q - p) * u for p, q in zip(o[:5], (es, lid, bz, bt, one)))
        for n, os_ in s.mouths.items():
            for o in os_: o.hide_render = o.hide_viewport = n != mouth
        bl = s.k.get('blink') or [.9 + 2.7 * n + (s.seed * .37 + n * .61) % 1.1 for n in range(12)]; shut = max([1 - abs(k - b) / .125 if abs(k - b) < .12 else 0 for b in [*bl, *[f[0] + .02 for f in fs[1:] if f[1] != 'shock']]] or [0]) * (not kit.still); q = max(lid, shut)
        for o in s.eyes: o.scale = (es, 1 + (es - 1) * .4, es); o.rotation_euler = (ep, 0, ey + turning)
        for i, o in enumerate(s.lids): o.scale = (es,) * 3; o.rotation_euler = (math.radians(-58 + 128 * q), (bt * .30 * (1 if i else -1)) * (1 - q), 0)
        for q, (o, l) in zip((-1, 1), s.brows): z = bz * .8 + (one if q > 0 else 0) + .30 * (es - 1) - .03 * shut; z = min(z * .4, .01) - .07 if s.hat else z; o.location = l + V((0, .45 * max(0, z), z)); o.rotation_euler = (0, bt * q * 1.15, 0)
        # two-bone arms: the hands go where they are told, the elbows find their own way
        for i, (q, n) in enumerate(((-1, 'left'), (1, 'right'))):
            v = lambda x: V((HANDS[x][0] * q, *HANDS[x][1:])) if isinstance(x, str) else V(x); ks = [(a[0], tuple(v(a[1])), *a[2:]) for a in s.k.get(n, [(0, 'rest')])]; to = V(key(k, ks, 'pop')) + V((w[i], w[2 - i], w[1])) * .006 + V((0, 0, .012 * math.sin(k * 2.2 + i)))
            sh = V((q * .42, -.02, 1.46)); d = to - sh; L = max(.25, min(UP + LOW - .02, d.length)); d.normalize(); to = sh + d * L; x = (UP * UP - LOW * LOW + L * L) / (2 * L); hgt = math.sqrt(max(0, UP * UP - x * x)); pole = V((q * .9, .35, -.55)); pole = (pole - d * pole.dot(d)).normalized(); el = sh + d * x + pole * hgt
            s.arms[i].rotation_mode = s.fore[i].rotation_mode = 'QUATERNION'; s.arms[i].rotation_quaternion = V((0, 0, -1)).rotation_difference(el - sh); s.fore[i].location = el; s.fore[i].rotation_quaternion = V((0, 0, -1)).rotation_difference(to - el); s.grip[i] = to
        bpy.context.view_layer.update()
        for thing, i, off, rot, a, b in s.held:
            if a <= k < b: m = s.root.matrix_world @ M.Translation(s.grip[i] + off) @ M.LocRotScale(None, Euler(rot), thing.o.scale); thing.o.location, thing.o.rotation_euler = m.to_translation(), m.to_euler()

    def _angles(s, p):
        d = p - (H + V((0, -.3, .1))); return math.atan2(d.x, -d.y), -math.atan2(d.z, math.hypot(d.x, d.y))


def knit(path, across, rows, step, color):
    """real stitches, each a pair of leaning loops of yarn"""
    bm = bmesh.new(); m = mat('wool', color, var=.25)
    for p, q in zip(path, path[1:]):
        p, q = V(p), V(q); t = (q - p).normalized(); w = across(p, t); n = t.cross(w).normalized()
        for r in range(rows):
            c = p.lerp(q, .5) + w * (r - (rows - 1) / 2) * step
            for s in (-1, 1): d = (t * .9 + w * s * .55).normalized(); y = n.cross(d); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1, matrix=M.Translation(c + w * s * step * .25 + n * .012) @ M((d, y, n)).transposed().to_4x4() @ M.Diagonal((step * .74, step * .21, step * .36, 1)))
    o = _ob('knit', bm, mat('cloth', color, dust=0), 0, True); wool(o, 2600, .016, m, .006, .0016, 8, 2); return Thing(o)
def scarf(color='#c8281e'):
    ring = [(math.cos(a) * (.62 + .03 * math.sin(3 * a)), math.sin(a) * .55 - .03, 1.72 + .05 * math.sin(a * 2 + 1)) for a in [i / 36 * 6.2832 for i in range(37)]]
    return kit.group(knit(ring, lambda p, t: V((p.x * .55, p.y * .55, 1)).normalized(), 3, .115, color), knit([(x * 1.06, y * 1.07 - .02, z + .13) for x, y, z in ring], lambda p, t: V((p.x * -.4, p.y * -.4, 1)).normalized(), 2, .115, color),
                     knit([(.26 + .005 * i + .02 * math.sin(i * .8), -.60 - .10 * math.sin(i / 8 * 2.2), 1.66 - i * .11) for i in range(9)], lambda p, t: V((1, -.15, 0)), 4, .11, color))
def beanie(color='#2f5d8a'):
    """a knitted hat for the head"""
    rows = []
    for j in range(8): a = .28 + j * .165; z, r = math.sin(a), math.cos(a); rows.append(knit([(math.cos(b) * .90 * r, math.sin(b) * .83 * r, .10 + z * .82) for b in [i / 40 * 6.2832 for i in range(41)]], lambda p, t, r=r: V((-p.x * .8 * (1 - r), -p.y * .8 * (1 - r), 1)).normalized(), 1, .135, color))
    return kit.group(rows, kit.fuzz(kit.ball(.17, mat('wool', color)).at(0, 0, .99), color, .12, 900, .03))
