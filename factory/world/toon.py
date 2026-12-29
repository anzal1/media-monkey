# The acting world: bright rooms, close faces. The monkey's face is rebuilt from a few
# numbers every frame, so an expression is data: brows, lids, gaze, mouth.
import bpy, bmesh, math, random, os
import numpy as np
from mathutils import Vector, Matrix, noise
from kit import *
from kit import _nt, _n, _noise, _ramp, _bump, _mats
from rooms import camera, area, FONT, ease, mix

FACES = {
    'calm':   dict(w=.040, h=.004, smile=.010, brow=.0, tilt=.0, lid=.30, low=.0, gaze=(0, 0)),
    'sly':    dict(w=.046, h=.010, smile=.020, brow=.004, tilt=-.10, lid=.40, low=.16, gaze=(.35, -.35)),
    'grin':   dict(w=.056, h=.030, smile=.024, brow=.016, tilt=.10, lid=.12, low=.22, gaze=(0, 0)),
    'horror': dict(w=.044, h=.066, smile=-.004, brow=.036, tilt=.34, lid=-.25, low=-.1, gaze=(0, -.22), pupil=.80),
    'busy':   dict(w=.030, h=.003, smile=-.006, brow=-.006, tilt=-.22, lid=.34, low=.10, gaze=(0, -.55)),
}


def skin():
    """Warm skin with colour in the cheeks and nose, and light passing through it."""
    if 'toonskin' in _mats: return _mats['toonskin']
    m, nt, b = _nt('toonskin')
    tc = _n(nt, 'ShaderNodeTexCoord').outputs['Object']
    prev = None
    base = _n(nt, 'ShaderNodeRGB'); base.outputs[0].default_value = (.62, .29, .15, 1); prev = base.outputs[0]
    for c, r, col, k in (((.098, -.150, -.045), .058, (.74, .11, .07, 1), .8), ((-.098, -.150, -.045), .058, (.74, .11, .07, 1), .8), ((0, -.21, -.030), .036, (.66, .15, .09, 1), .5)):
        d = _n(nt, 'ShaderNodeVectorMath', operation='DISTANCE'); nt.links.new(tc, d.inputs[0]); d.inputs[1].default_value = c
        mr = _n(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); mr.inputs[1].default_value = 0; mr.inputs[2].default_value = r; mr.inputs[3].default_value = k; mr.inputs[4].default_value = 0
        nt.links.new(d.outputs['Value'], mr.inputs[0])
        mx = _n(nt, 'ShaderNodeMix', data_type='RGBA'); nt.links.new(mr.outputs[0], mx.inputs[0]); nt.links.new(prev, mx.inputs[6]); mx.inputs[7].default_value = col
        prev = mx.outputs[2]
    nt.links.new(prev, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .46
    b.inputs['Subsurface Weight'].default_value = .5
    b.inputs['Subsurface Radius'].default_value = (1, .35, .18)
    b.inputs['Subsurface Scale'].default_value = .022
    b.inputs['Coat Weight'].default_value = .12
    b.inputs['Coat Roughness'].default_value = .35
    _bump(nt, b, _noise(nt, tc, 130, 3, .6), .10, .002)
    _mats['toonskin'] = m
    return m


def iris(col=(.34, .13, .03)):
    k = 'iris%s' % (col,)
    if k in _mats: return _mats[k]
    m, nt, b = _nt('iris')
    tc = _n(nt, 'ShaderNodeTexCoord').outputs['Object']
    ln = _n(nt, 'ShaderNodeVectorMath', operation='LENGTH')
    sc = _n(nt, 'ShaderNodeVectorMath', operation='MULTIPLY'); sc.inputs[1].default_value = (1, 0, 1)
    nt.links.new(tc, sc.inputs[0]); nt.links.new(sc.outputs[0], ln.inputs[0])
    c = tuple(x * .25 for x in col)
    nt.links.new(_ramp(nt, ln.outputs['Value'], [(0, tuple(x * 1.6 for x in col)), (.015, col), (.0215, c), (.0245, (.01, .006, .004))]), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .25; b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .02
    _mats[k] = m
    return m


def fuzz(ob, count, length, keep=None, thick=.0024, seed=1, droop=0):
    vg = None
    if keep:
        vg = ob.vertex_groups.new(name='keep')
        idx = [v.index for v in ob.data.vertices if keep(v.co)]
        if idx: vg.add(idx, 1, 'REPLACE')
    s = fur(ob, count, length, 'keep' if keep else None, seed)
    s.radius_scale, s.rendered_child_count = thick, 22
    s.roughness_1, s.roughness_2 = .010, .012
    s.clump_factor, s.clump_shape = .35, .1
    s.effector_weights.gravity = 0
    s.normal_factor = .008; s.object_align_factor = (0, .006, -droop)
    return s


_icos = {}


def _ico(n):
    if n not in _icos:
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=n, radius=1); bm.verts.ensure_lookup_table()
        _icos[n] = (np.array([v.co for v in bm.verts]), np.array([[v.index for v in f.verts] for f in bm.faces])); bm.free()
    return _icos[n]


def fuse(name, blobs, mat, parent, voxel, smooth, cut=()):
    """Union of ellipsoids, minus others, melted into one soft surface."""
    def mk(n, items):   # straight into arrays: growing one bmesh sphere by sphere is very slow
        vs, fs, at = [], [], 0
        for c, r, sc in items:
            v, f = _ico(4 if r > .1 else 3 if r > .016 else 2)
            vs.append(v * (r * np.array(sc)) + np.array(c)); fs.append(f + at); at += len(v)
        vs, fs = np.concatenate(vs), np.concatenate(fs)
        me = bpy.data.meshes.new(n)
        me.from_pydata(vs, (), fs); me.update()
        if mat: me.materials.append(mat)
        return link(bpy.data.objects.new(n, me), parent)
    ob = mk(name, blobs)
    r = ob.modifiers.new('r', 'REMESH'); r.mode, r.voxel_size, r.use_smooth_shade = 'VOXEL', voxel, True
    s = ob.modifiers.new('s', 'SMOOTH'); s.iterations, s.factor = smooth, .6
    if cut:
        co = mk(name + '-cut', cut)
        r2 = co.modifiers.new('r', 'REMESH'); r2.mode, r2.voxel_size = 'VOXEL', voxel
        b = ob.modifiers.new('b', 'BOOLEAN'); b.operation, b.object, b.solver = 'DIFFERENCE', co, 'EXACT'
        r3 = ob.modifiers.new('r3', 'REMESH'); r3.mode, r3.voxel_size, r3.use_smooth_shade = 'VOXEL', voxel, True
        s3 = ob.modifiers.new('s3', 'SMOOTH'); s3.iterations, s3.factor = 5, .6
        bpy.context.view_layer.update()
        apply_mods(ob); bpy.data.objects.remove(co)
    else:
        apply_mods(ob)
    ob.data.shade_smooth()
    return ob


def _limb(a, b, ra, rb, n=14):
    a, b = Vector(a), Vector(b)
    return [(a.lerp(b, i / n), ra + (rb - ra) * i / n, (1, 1, 1)) for i in range(n + 1)]


class Actor:
    """Head and shoulders to the waist, built to be seen close. Faces -y, origin at the waist.
    Fur, eyes and hands are built once. set() rebuilds only the sleeves, mouth, lids and brows,
    and only when their numbers change, so it can be called on every frame."""
    REST = dict(L=(-.20, -.13, .06), R=(.20, -.13, .06), Lpose='fist', Rpose='fist', Lrot=(0, 0, 0), Rrot=(0, 0, 0))

    def __init__(self, name='a', hoodie=(.030, .036, .050), hair=(.055, .026, .014), strings=COL['orange'], eye=(.34, .13, .03), glasses=False, visor=None, phones=False):
        self.name, self.made, self.keys = name, {}, {}
        self.root = root = empty('actor-' + name)
        COL['h' + name] = hoodie
        self.hood = cloth('h' + name)
        furm = self.fur = plain('fur' + name, hair, .62)
        tuftm = plain('tuft' + name, tuple(x * .75 for x in hair), .85)
        ink = plain('ink', (.006, .005, .005), .25)
        sk = self.sk = skin()
        st = plain('string' + name, strings, .7)
        for sx in (-1, 1):
            tube([(sx * .042, -.128, .352), (sx * .050, -.158, .30), (sx * .046, -.166, .24), (sx * .052, -.164, .185)], .0068, st, root)
        self.hands = {}
        for sx, nm in ((-1, 'L'), (1, 'R')):
            hd = empty('hand', (0, 0, 0), root)
            self.hands[nm] = (hd, {p: self._hand(sx, p, hd) for p in ('fist', 'open', 'point')})
        head = self.head = empty('head', (0, -.004, .545), root)
        skull = ball(.178, (0, .012, .012), furm, head, (1.02, .96, 1.0), seg=72, name='skull')
        for sx in (-1, 1): ball(.0060, (sx * .0125, -.2215, -.024), ink, head, (1, .5, .72), seg=16)
        self.eyes = []
        for sx in (-1, 1):
            e = empty('eye', (sx * .055, -.150, .034), head)
            ball(.047, (0, 0, 0), plain('white', (.90, .88, .84), .10, coat=1), e, (.96, .80, 1.10), seg=48)
            g = empty('gaze', (0, 0, 0), e)
            ball(.0250, (0, -.0290, 0), iris(eye), g, (1, .46, 1), seg=48)
            pu = ball(.0125, (0, -.0378, 0), ink, g, (1, .42, 1), seg=32)
            ball(.0046, (.010, -.0418, .011), glow('catch', (1, 1, 1), 3), g, (1, .4, 1), seg=16)
            self.eyes.append((sx, e, g, pu))
        for sx in (-1, 1):   # ears
            ea = ball(.080, (sx * .200, .020, .010), furm, head, (.36, .72, 1), rot=(0, 0, sx * .55), name='ear')
            ball(.062, (sx * .207, -.004, .008), sk, head, (.30, .60, 1), rot=(0, 0, sx * .55), seg=40)
            fuzz(ea, 1700, .016, thick=.0020)
        fuzz(skull, 9000, .024, lambda c: not (c.normalized().y < -.60 and c.normalized().z < .60) and c.z > -.150, thick=.0022, droop=.004)
        # the tuft: a small mound with long fur swept up and to one side
        tf = ball(.052, (0, -.055, .172), tuftm, head, (1.15, 1.2, .55), seg=40, name='tuft')
        ts = fuzz(tf, 300, .026, lambda c: c.z > .002, thick=.0030, seed=5)
        ts.object_align_factor = (.016, -.014, .010); ts.normal_factor = .012; ts.factor_random = .012; ts.clump_factor, ts.clump_shape = .92, .35; ts.roughness_2 = .016; ts.child_length = 1
        if glasses:
            gm = metal('brass', .24)
            for sx in (-1, 1):
                c = Vector((sx * .057, -.203, .030))
                tube([c + Vector((.052 * math.cos(q / 20 * 2 * math.pi), .010 * abs(math.cos(q / 20 * 2 * math.pi)) , .050 * math.sin(q / 20 * 2 * math.pi))) for q in range(22)], .0034, gm, head)
            tube([(-.010, -.205, .034), (0, -.211, .040), (.010, -.205, .034)], .0034, gm, head)
            for sx in (-1, 1): tube([(sx * .108, -.196, .034), (sx * .17, -.12, .036), (sx * .195, -.01, .034)], .0034, gm, head)
        if phones:
            bandm, pad = plain('phoneband', (.90, .84, .70), .35, coat=.6), plain('phonepad', (.80, .22, .04), .4, coat=.5)
            tube([(.206 * math.sin(a), .010, .012 + .214 * math.cos(a)) for a in [(-1.45 + 2.9 * i / 18) for i in range(19)]], .0125, bandm, head)
            for sx in (-1, 1):
                ball(.066, (sx * .218, .004, .008), pad, head, (.46, .86, 1.05), seg=44); ball(.046, (sx * .240, .002, .008), bandm, head, (.34, .86, 1.05), seg=36)
        if visor:
            vm = plain('visor', visor, .25, coat=.8)
            band = lathe([(.187, -.012), (.192, 0), (.187, .012)], vm, head, (0, .004, .108), seg=80); band.rotation_euler = (.16, 0, 0)
            bm = bmesh.new(); n = 30; rows = []
            for j in range(6):
                q = j / 5
                rows.append([bm.verts.new(((.190 + q * .035) * math.sin((i / n * 2 - 1) * 1.15), -(.186 + q * .115) * math.cos((i / n * 2 - 1) * 1.15), .128 - q * .010 + .010 * math.cos((i / n * 2 - 1) * 1.5))) for i in range(n + 1)])
            for a, b in zip(rows, rows[1:]):
                for i in range(n): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
            br = mesh_ob('brim', bm, vm, head, smooth=True); so = br.modifiers.new('so', 'SOLIDIFY'); so.thickness = .005

    def _hand(self, sx, pose, hd):
        limb = _limb
        hs = [((0, 0, 0), .040, (1, .62, 1.05))]
        if pose == 'open':
            for k in range(4):
                x = -.030 + k * .020; ln = (.062, .074, .072, .056)[k]
                hs += limb((x, -.002, .024), (x * 1.35, -.012, .030 + ln), .0125, .0105, 8)
            hs += limb((-sx * .030, -.004, -.012), (-sx * .064, -.014, .026), .0130, .0110, 8)
        elif pose == 'point':
            hs += limb((-sx * .016, -.010, .020), (-sx * .018, -.030, .092), .0125, .0105, 8)
            for k in range(3):
                x = sx * (.002 + k * .017)
                hs += limb((x, -.014, .030), (x, -.042, .012), .0125, .0125, 6) + limb((x, -.042, .012), (x, -.030, -.012), .0125, .011, 5)
            hs += limb((-sx * .030, -.012, -.006), (-sx * .012, -.046, .006), .0130, .0115, 8)
        else:
            for k in range(4):
                x = -.028 + k * .019
                hs += limb((x, -.010, .026), (x, -.044, .018), .0130, .0130, 6) + limb((x, -.044, .018), (x, -.040, -.020), .0130, .0115, 6)
            hs += limb((-sx * .028, -.012, -.004), (-sx * .010, -.058, -.004), .0130, .0115, 8)
        return fuse('hand', hs, self.sk, hd, .0042, 5)

    def _swap(self, part, key, make):
        """Rebuild a part when its numbers change."""
        if self.keys.get(part) == key: return
        for o in self.made.get(part, ()):
            d = o.data; bpy.data.objects.remove(o)
            if d and not d.users: (bpy.data.curves if isinstance(d, bpy.types.Curve) else bpy.data.meshes).remove(d)
        before = set(bpy.context.scene.objects)
        make()
        self.made[part] = [o for o in bpy.context.scene.objects if o not in before]
        self.keys[part] = key

    def _body(self, L, R):
        root, limb = self.root, _limb
        bl = [((0, 0, .10), .185, (1, .82, 1.1)), ((0, .005, .26), .150, (1.12, .84, .86)), ((0, 0, -.05), .19, (1, .84, .8))]
        for sx, h in ((-1, Vector(L)), (1, Vector(R))):
            sh = Vector((sx * .142, 0, .275)); d = h - sh
            el = sh + d * .5 + Vector((sx * .085, .02, -.075))
            bl += limb(sh, el, .072, .062) + limb(el, h - (h - el).normalized() * .045, .062, .050)
        hood_m = self.hood
        for i in range(36):   # the hood, down, lying round the neck
            a = i / 36 * 2 * math.pi; back = max(0, math.sin(a))
            bl.append(((.132 * math.cos(a), .108 * math.sin(a) + .012 + back * .035, .372 + .018 * back), .040 + .026 * back, (1, 1, 1)))
        body = fuse('body', bl, hood_m, root, .0075, 8)
        # soft folds; normals are read first because touching a vertex recomputes them all
        me = body.data; n = len(me.vertices); co, no = np.empty(n * 3), np.empty(n * 3)
        me.vertices.foreach_get('co', co); me.vertices.foreach_get('normal', no)
        co, no = co.reshape(-1, 3), no.reshape(-1, 3)
        k = [noise.noise((x * 8, y * 8, z * 4)) * .5 + noise.noise((x * 21 + 4, y * 21, z * 10)) * .22 for x, y, z in co.tolist()]
        me.vertices.foreach_set('co', (co + no * (np.array(k)[:, None] * .020)).ravel()); me.update()

    def _face(self, w, h, sm):
        head, sk = self.head, self.sk
        drop = max(0, h - .02) * .9
        fb = [((sx * .060, -.112, .040), .080, (1, .74, 1.04)) for sx in (-1, 1)] + [((sx * .080, -.112, -.036), .066, (1, .86, .92)) for sx in (-1, 1)]
        fb += [((0, -.140, -.052 - drop * .15), .090, (1.12, .78, .74 + drop * 2)), ((0, -.128, -.098 - drop), .066, (1.05, .84, .72)), ((0, -.120, -.01), .078, (1.1, .80, 1))]
        fb += [((0, -.206, -.022), .021, (1.35, .8, .85))]
        cut = []
        mz = -.082 - drop * .55
        for i in range(17):   # mouth opening follows the smile curve
            u = i / 16 * 2 - 1
            cut.append(((u * w, -.205 + abs(u) ** 2 * .030, mz + sm * u * u), max(.0032, h * .62 * math.sqrt(max(0, 1 - u * u * .92))), (.55, 2.2, 1)))
        f = fuse('face', fb, sk, head, .0040, 12, cut)
        if h > .008:
            ball(1, (0, -.158, mz - h * .10), plain('mouth', (.10, .012, .012), .5), head, (w * 1.05, .040, h * .85), seg=32)
            ball(1, (0, -.178, mz - h * .42), plain('tongue', (.72, .12, .11), .3, sss=.3, coat=.5), head, (w * .62, .030, h * .30), seg=32)
            t = fuse('teeth', [((u / 5 * w * .66, -.186 + (u / 5) ** 2 * .018, mz + h * .50 + sm * (u / 5) ** 2 * .7), .0105, (1, .6, 1)) for u in range(-5, 6)], plain('teeth', (.93, .89, .80), .18, coat=1), head, .0022, 3)

    def _lids(self, F):
        head, sk, furm = self.head, self.sk, self.fur
        for sx, e, g, pu in self.eyes:
            lid, low = F['lid'], F['low']
            wk = F.get('wink', 0) if sx > 0 else 0
            lid, low = lid + (.62 - lid) * wk, low + (.39 - low) * wk
            for up, amt in ((1, lid), (-1, low)):
                bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=.0498)
                zc = (1 - amt * 2) * .0498 * up
                if abs(zc) >= .0497: bm.free(); continue
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, zc), plane_no=(0, 0, up), clear_inner=True)
                ld = mesh_ob('lid', bm, sk, e, smooth=True); ld.scale = (.985, .84, 1.10); ld.rotation_euler = (0, -sx * F['tilt'] * .5 * up, 0)
                so = ld.modifiers.new('so', 'SOLIDIFY'); so.thickness, so.offset = .0035, 1
                if up > 0 and lid + low > .97:   # a shut eye needs a lash line or it reads as a lump
                    ra = math.sqrt(.0535 ** 2 - zc * zc)
                    ls = tube([(ra * math.sin(q) * .985, -ra * math.cos(q) * .84, zc * 1.10) for q in (-1.25, -.8, -.4, 0, .4, .8, 1.25)], .0034, plain('lash', (.05, .018, .010), .6), e, radii=[.5, 1, 1.1, 1.1, 1.1, 1, .5])
                    ls.rotation_euler = ld.rotation_euler
            shut = lid + low > .97   # shut: no iris, and the lids lie flat instead of bulging
            g.scale = (0, 0, 0) if shut else (1, 1, 1); e.scale = (1, .62, 1) if shut else (1, 1, 1)
            bz = .104 + F['brow'] - .014 * wk; ti = F['tilt'] * .055
            p = [(sx * .020, -.166, bz + ti), (sx * .050, -.172, bz + .012 + ti * .3), (sx * .082, -.154, bz + .004 - ti * .5), (sx * .104, -.126, bz - .012 - ti)]
            tube(p, .0105, furm, head, radii=[.8, 1.2, 1.0, .35])

    def set(self, face='calm', hands=None, look=(0, 0, 0), loc=None, rot=None, squash=0, show=True):
        F = dict(FACES[face]) if isinstance(face, str) else dict(face)
        H = {**self.REST, **(hands or {})}
        r3 = lambda v, n=3: tuple(round(x, n) for x in v)
        self._swap('body', (r3(H['L']), r3(H['R'])), lambda: self._body(H['L'], H['R']))
        for nm, (hd, poses) in self.hands.items():
            hd.location, hd.rotation_euler = H[nm], H[nm + 'rot']
            for p, o in poses.items(): o.hide_render = p != H[nm + 'pose']
        k = r3((F['w'], max(.003, F['h']), F['smile']), 4)
        self._swap('face', k, lambda: self._face(*k))
        self._swap('lids', r3([F[x] for x in ('lid', 'low', 'tilt', 'brow')] + [F.get('wink', 0)]), lambda: self._lids(F))
        gx, gz = F['gaze']
        for sx, e, g, pu in self.eyes:
            g.rotation_euler = (gz * .55, 0, gx * .55 - sx * .05); q = F.get('pupil', 1); pu.scale = (q, .42, q)
        self.head.rotation_euler = look
        if loc: self.root.location = loc
        if rot: self.root.rotation_euler = rot
        self.root.scale = (1 - squash * .5, 1 - squash * .5, 1 + squash)
        return self


def actor(face='calm', look=(0, 0, 0), hands=None, **kw):
    a = Actor(**kw).set(face, hands, look)
    return {'root': a.root, 'head': a.head}


# ---------- the shop ----------
def wood(col=(.36, .17, .07), name='wood'):
    if name in _mats: return _mats[name]
    m, nt, b = _nt(name)
    tc = _n(nt, 'ShaderNodeTexCoord').outputs['Object']
    g = _noise(nt, tc, 5, 8, .62, (.5, 7, 7))
    nt.links.new(_ramp(nt, g, [(.30, tuple(x * .45 for x in col)), (.55, col), (.72, tuple(min(1, x * 1.45) for x in col))]), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .38; b.inputs['Coat Weight'].default_value = .35; b.inputs['Coat Roughness'].default_value = .22
    _bump(nt, b, g, .12, .01)
    _mats[name] = m
    return m


def paper(lines, w, h, parent=None, size=.05, name='slip'):
    """A till slip. lines: [(text, y from top, colour, size factor)]"""
    root = empty(name, parent=parent)
    bm = bmesh.new(); nx, ny = 8, 40; g = []
    for j in range(ny + 1):
        t = j / ny; g.append([bm.verts.new(((i / nx - .5) * w, -.010 * math.sin(t * 2.6), -t * h + (.004 if (j == ny and i % 2) else 0))) for i in range(nx + 1)])
    for a, b in zip(g, g[1:]):
        for i in range(nx): bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
    mesh_ob('paper', bm, plain('paper', (.90, .87, .79), .85), root, smooth=True)
    for s, y, col, k in lines:
        t = text(s, size * k, plain('pi%s' % (col,), col, .7), root, (0, -.010 * math.sin(y / h * 2.6) - .0009, -y), FONT, extrude=.00005)
        t.visible_shadow = False
        t.rotation_euler = (math.pi / 2 - math.atan(.010 * 2.6 / h * math.cos(y / h * 2.6)), 0, 0)
    return root


def terminal(parent=None, label='PAY', col=(.05, .50, .20)):
    """The card machine. Big, soft, and the button is the hero."""
    root = empty('terminal', parent=parent)
    body = plain('tbody', (.86, .80, .70), .32, coat=.5)
    box((.21, .30, .055), (0, 0, .028), body, root, bevel=.022)
    s = box((.165, .105, .012), (0, .078, .058), plain('tscreen', (.012, .03, .028), .12, coat=1), root, bevel=.006)
    t = text('$48', .062, glow('tamt', (.55, 1, .72), 1.6), root, (0, .058, .0655), FONT, extrude=.0004)
    for i in range(3):
        for j in range(2):
            box((.040, .028, .012), (-.055 + i * .055, -.010 - j * .040, .059), plain('tkey', (.55, .50, .43), .4, coat=.4), root, bevel=.006)
    b = box((.165, .054, .022), (0, -.106, .064), plain('tpay%s' % (col,), col, .28, coat=.8), root, bevel=.010)
    text(label, .036, plain('tink', (.97, .95, .88), .5), root, (0, -.120, .0755), FONT, extrude=.0006)
    return root


JAM = [(.75, .16, .07), (.85, .48, .10), (.10, .35, .33), (.80, .68, .46), (.30, .10, .07), (.55, .60, .30)]
# wall, counter wood, back panel, things on the shelf, sun, rims, how much daylight is left
ROOMS = {
    'shop':    dict(wall=(.13, .27, .24), top=(.42, .20, .08), panel=(.20, .085, .035), goods='jars', cols=JAM, sun=(1, .80, .56), rim=(1, .66, .36), rim2=(.65, .90, 1)),
    'library': dict(wall=(.26, .075, .050), top=(.30, .13, .055), panel=(.13, .050, .022), goods='books', cols=[(.05, .17, .16), (.62, .38, .11), (.70, .60, .42), (.07, .10, .22), (.40, .07, .04), (.16, .22, .09)], sun=(1, .74, .46), rim=(1, .60, .30), rim2=(1, .84, .62)),
    'post':    dict(wall=(.55, .33, .10), top=(.40, .21, .10), panel=(.045, .11, .17), goods='parcels', cols=[(.46, .27, .13), (.55, .35, .18), (.38, .21, .10), (.68, .55, .36), (.60, .12, .05), (.06, .17, .26)], sun=(1, .86, .66), rim=(1, .72, .42), rim2=(.60, .82, 1)),
    'cafe':    dict(wall=(.60, .30, .24), top=(.50, .30, .16), panel=(.10, .25, .23), goods='cups', cols=[(.82, .76, .64), (.10, .34, .32), (.80, .42, .10), (.70, .20, .12), (.75, .62, .40)], sun=(1, .88, .72), rim=(1, .74, .50), rim2=(.72, .92, 1)),
    'servers': dict(wall=(.025, .055, .105), top=(.17, .20, .25), panel=(.030, .045, .075), goods='racks', cols=[(.05, .06, .08)], sun=(1, .84, .66), rim=(1, .50, .20), rim2=(.30, .72, 1)),
}


def shop(seed=2, room='shop', deep=False):
    """One counter, five rooms: warm light in front, a full wall out of focus behind."""
    q = ROOMS[room]
    r = random.Random(seed)
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w
    try: w.use_nodes = True
    except Exception: pass
    next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (.30, .24, .20, 1)
    wall = plain('wall', q['wall'], .8)
    box((.1, 7, 4) if not deep else (.1, 9, 4), (-2.6, 0 if not deep else 2, 1.2), wall, bevel=0); had = set(bpy.data.objects)
    box((7, .1, 4), (0, 2.6, 1.2), wall, bevel=0)
    wd = wood() if room != 'servers' else plain('rail', (.09, .11, .14), .35, coat=.4)
    box((6, .06, 1.1), (0, 2.50, -.75), wood(q['panel'], 'panel'), bevel=.01)
    box((8, 12, .05), (0, 2, -1.30), wood(q['panel'], 'panel'), bevel=0)   # a floor, or the sky shows under the counter's edge
    if q['goods'] == 'racks':
        led = 9 if not deep else 5
        shell, face = plain('rack', (.035, .042, .055), .35, coat=.5), plain('unit', (.070, .085, .110), .30, coat=.4)
        for x in (-1.9, -1.1, -.3, .5, 1.3, 2.1):
            box((.74, .5, 2.6), (x, 2.34, .75), shell, bevel=.02)
            for j in range(13):
                z = -.38 + j * .185
                box((.64, .03, .145), (x, 2.08, z), face, bevel=.008)
                for k in range(5):
                    if r.random() < .8: ball(.016, (x - .24 + k * .060, 2.055, z + .025), r.choice([glow('ledg', (.25, 1, .55), led), glow('ledb', (.25, .65, 1), led), glow('ledo', (1, .45, .12), led)]), seg=10)
                if r.random() < .5: box((.20, .012, .040), (x + .17, 2.06, z), glow('strip', (.25, .60, 1), 2.2 if not deep else .8), bevel=0)
    else:
        for z in (-.05, .42, .89, 1.36):
            box((4.6, .30, .045), (.3, 2.36, z), wd, bevel=.008)
            x = -1.9
            while x < 2.5:
                k = r.random(); hh = r.uniform(.14, .30); ww = r.uniform(.07, .15)
                col = r.choice(q['cols'])
                m = plain('good%s' % (col,), col, .4, coat=.4)
                g, z0 = q['goods'], z + .023
                if g == 'jars' and k < .55 or g == 'cups' and k < .30: lathe([(0, 0), (ww * .5, 0), (ww * .5, hh * .75), (ww * .30, hh * .86), (ww * .30, hh), (0, hh)], m, None, (x, 2.32, z0), seg=28)
                elif g == 'cups':
                    ww = r.uniform(.10, .14); n = r.choice((1, 2, 3))
                    for c in range(n): lathe([(0, 0), (ww * .32, 0), (ww * .50, .085), (ww * .46, .085), (ww * .28, .01)], m, None, (x, 2.32, z0 + c * .060), seg=28)
                elif g == 'books':
                    ww = r.uniform(.035, .075); hh = r.uniform(.24, .36)
                    o = box((ww, .20, hh), (x, 2.30, z0 + hh / 2), m, bevel=.006)
                    if k < .10: o.rotation_euler = (0, .16, 0); x += .05
                    if k > .55: box((ww * 1.02, .19, .012), (x, 2.292, z0 + hh * .80), metal('brass', .35), bevel=0)
                elif g == 'parcels':
                    ww = r.uniform(.14, .27); hh = r.uniform(.12, .30)
                    box((ww, .22, hh), (x, 2.30, z0 + hh / 2), m, bevel=.010)
                    if k < .75: box((.022, .225, hh * 1.005), (x + ww * .12, 2.30, z0 + hh / 2), plain('tie', (.80, .68, .48), .7), bevel=0)
                else: box((ww, .16, hh), (x, 2.32, z0 + hh / 2), m, bevel=.008)
                x += ww + (r.uniform(.002, .008) if g == 'books' else r.uniform(.02, .09))
    if deep:
        import depth
        depth.lengthen([o for o in bpy.data.objects if o not in had and o.location.y > 2], room, q)
    for i, (x, y) in enumerate(((-1.1, 1.5), (.35, 1.75), (1.5, 1.4)) if not deep else ((-.66, 1.10), (.35, 1.75), (.74, 1.25))):
        ball(.085, (x, y, 1.42), glow('lampw', (1, .72, .40), 14), seg=24)
        lathe([(.03, .16), (.05, .12), (.20, .0), (.19, -.01), (.03, .10)], metal('brass', .30), None, (x, y, 1.45), seg=40)
    box((3.4, 1.5, .07), (0, -.79, -.09), wood(q['top'], 'counter'), bevel=.018)
    area((-2.3, -1.6, 2.1), (0, 0, .4), 1.1, 95, q['sun'], 'sun', spread=2.2)
    area((2.2, -2.0, 1.4), (0, 0, .4), 2.4, 26, (.72, .86, 1), 'sky')
    area((1.3, 1.5, 1.5), (0, 0, .5), .7, 60, q['rim'], 'rim')
    area((-1.3, 1.4, 1.4), (0, 0, .5), .7, 34, q['rim2'], 'rim2')
    area((0, 1.2 if not deep else 2.0, 2.2), (.2, 2.4 if not deep else 3.6, .6), 1.6, 42 if room != 'servers' else 26, (1, .74, .46) if room != 'servers' else (.55, .75, 1), 'shelves')


def shot_oops():
    """The payoff: he has seen the slip."""
    shop()
    actor('horror', name='kid', hands=dict(L=(-.158, -.120, .42), R=(.158, -.120, .42), Lpose='open', Rpose='open', Lrot=(0, .16, .9), Rrot=(0, -.16, -.9)), look=(.04, .05, .03))
    aim = camera(62, 3.2)
    def pose(t): aim((.04, -1.75, .60), (0, 0, .475), focus=1.60)
    return pose


def slip2(parent, red=True):
    ink, r = (.05, .045, .04), (.78, .04, .03)
    return paper([('CORNER SHOP', .035, ink, .52), ('1 x LAMP', .085, ink, .44), ('$48', .150, ink, 1.0), ('$48', .222, r, 1.0), ('CHARGED TWICE', .262, r, .42)], .165, .30, parent, .062)


def shot_tap():
    """The hook: no answer from the machine, so he goes for the button again."""
    shop()
    a = actor('busy', name='kid', hands=dict(L=(-.20, -.34, .10), R=(.085, -.655, .118), Lpose='fist', Rpose='point', Rrot=(2.35, 0, .10), Lrot=(.5, 0, .2)), look=(.20, 0, .06))
    a['root'].location = (0, .10, -.04)
    t = terminal(None, 'PAY'); t.location = (.035, -.455, -.035); t.rotation_euler = (.42, 0, .05); t.scale = (1.2,) * 3
    aim = camera(40, 4.0)
    def pose(t): aim((-.10, -1.70, .74), (.0, -.18, .335), focus=1.40)
    return pose


def shot_oops():
    """The slip comes out: two charges."""
    shop()
    a = actor('horror', name='kid', hands=dict(L=(-.175, -.110, .43), R=(.150, -.300, .20), Lpose='open', Rpose='fist', Lrot=(0, .16, .9), Rrot=(.1, 0, 0)), look=(.05, .04, -.02))
    s = slip2(a['root']); s.location = (.150, -.372, .245); s.rotation_euler = (-.10, .06, -.10)
    aim = camera(52, 4.5)
    def pose(t): aim((.05, -1.75, .56), (.02, 0, .40), focus=1.52)
    return pose


def shot_same():
    """The fix: the clerk knows the tag, and hands the first slip back."""
    shop(5)
    k = actor(dict(FACES['grin'], gaze=(.75, -.30)), name='kid', hands=dict(L=(-.20, -.10, .06), R=(.19, -.20, .16), Lpose='fist', Rpose='fist'), look=(.04, .0, .26))
    k['root'].location = (-.245, .02, 0); k['root'].rotation_euler = (0, 0, .16)
    c = actor(dict(FACES['calm'], smile=.018, gaze=(-.75, 0), lid=.16, brow=.012), name='clerk', hoodie=(.42, .07, .04), hair=(.16, .075, .030), strings=(.85, .72, .48), eye=(.10, .20, .08), glasses=True,
              hands=dict(L=(-.225, -.395, .150), R=(.21, -.10, .06), Lpose='fist', Rpose='fist'), look=(.04, 0, -.24))
    c['root'].location = (.265, .10, .015); c['root'].rotation_euler = (0, 0, -.14)
    ink, g = (.05, .045, .04), (.03, .34, .12)
    s = paper([('No. 8841', .048, ink, .72), ('$48', .138, ink, 1.25), ('ALREADY PAID', .194, g, .60)], .215, .235, None, .062); s.location = (.030, -.330, .335); s.rotation_euler = (-.10, 0, .05)
    t = terminal(None, 'PAY'); t.location = (-.20, -.50, -.045); t.rotation_euler = (.12, 0, .35); t.scale = (.85,) * 3
    l = lantern(None, .62, power=1.6); l.location = (.24, -.46, .038)
    aim = camera(48, 4.5)
    def pose(t): aim((0, -2.0, .62), (.01, 0, .345), focus=1.74)
    return pose


SHOTS = {'tap': shot_tap, 'oops': shot_oops, 'same': shot_same}
