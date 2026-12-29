# The night world: shared materials, the prod monkey, his lantern, and the pieces
# the rooms are built from. Units are metres. The monkey is 1 m tall, rooms are 60 m.
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise

COL = {
    'stone': (0.115, 0.125, 0.135), 'stone2': (0.075, 0.085, 0.095), 'brass': (0.62, 0.36, 0.12),
    'iron': (0.05, 0.055, 0.06), 'hoodie': (0.030, 0.036, 0.050), 'fur': (0.018, 0.013, 0.011),
    'skin': (0.62, 0.33, 0.17), 'orange': (0.85, 0.20, 0.02),
}
WARM = (1.0, 0.50, 0.17)
COOL = (0.42, 0.62, 0.85)
RED = (1.0, 0.09, 0.035)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    return bpy.context.scene


def link(ob, parent=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent:
        ob.parent = parent
    return ob


def empty(name, loc=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, None)
    ob.location = loc
    return link(ob, parent)


# ---------- materials ----------
_mats = {}


def _nt(name):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    return m, nt, b


def _n(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        if k.startswith('_'):
            n.inputs[k[1:]].default_value = v
        else:
            setattr(n, k, v)
    return n


def _noise(nt, vec, scale, detail=6, rough=.6, stretch=None):
    if stretch:
        mp = _n(nt, 'ShaderNodeMapping')
        mp.inputs['Scale'].default_value = stretch
        nt.links.new(vec, mp.inputs['Vector'])
        vec = mp.outputs['Vector']
    n = _n(nt, 'ShaderNodeTexNoise', _Scale=scale, _Detail=detail, _Roughness=rough)
    nt.links.new(vec, n.inputs['Vector'])
    return n.outputs[0]


def _ramp(nt, fac, stops):
    r = _n(nt, 'ShaderNodeValToRGB')
    e = r.color_ramp.elements
    while len(e) < len(stops):
        e.new(.5)
    for i, (p, c) in enumerate(stops):
        e[i].position = p
        e[i].color = (*c, 1) if len(c) == 3 else c
    nt.links.new(fac, r.inputs['Fac'])
    return r.outputs['Color']


def _math(nt, op, a, b):
    m = _n(nt, 'ShaderNodeMath', operation=op)
    for i, v in enumerate((a, b)):
        if isinstance(v, (int, float)):
            m.inputs[i].default_value = v
        else:
            nt.links.new(v, m.inputs[i])
    return m.outputs[0]


def _bump(nt, b, h, strength, dist, prev=None):
    bp = _n(nt, 'ShaderNodeBump', _Strength=strength, _Distance=dist)
    nt.links.new(h, bp.inputs['Height'])
    if prev:
        nt.links.new(prev, bp.inputs['Normal'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return bp.outputs['Normal']


def stone(tint='stone', panel=6.0, wet=True):
    """Cast stone: poured in panels, rain-streaked, darker and shinier near the water."""
    key = ('stone', tint, panel, wet)
    if key in _mats:
        return _mats[key]
    m, nt, b = _nt('stone')
    geo = _n(nt, 'ShaderNodeNewGeometry')
    pos = geo.outputs['Position']
    big = _noise(nt, pos, .16, 8, .62)
    streak = _noise(nt, pos, .9, 7, .7, (1, 1, .045))
    fine = _noise(nt, pos, 5.5, 8, .7)
    c = COL[tint]
    base = _ramp(nt, big, [(.32, tuple(x * .5 for x in c)), (.68, tuple(x * 1.55 for x in c))])
    st = _ramp(nt, streak, [(.42, (.28, .28, .30)), (.62, (1, 1, 1))])
    mx = _n(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
    mx.inputs[0].default_value = .85
    nt.links.new(base, mx.inputs[6]); nt.links.new(st, mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    rough = _ramp(nt, fine, [(.35, (.42,) * 3), (.7, (.85,) * 3)])
    if wet:
        sep = _n(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(pos, sep.inputs[0])
        w = _n(nt, 'ShaderNodeMapRange'); w.inputs[1].default_value = .3; w.inputs[2].default_value = 7
        w.inputs[3].default_value = .28; w.inputs[4].default_value = 1
        nt.links.new(sep.outputs[2], w.inputs[0])
        rough = _math(nt, 'MULTIPLY', rough, w.outputs[0])
    nt.links.new(rough, b.inputs['Roughness'])
    n1 = _bump(nt, b, big, .5, .5)
    _bump(nt, b, fine, .35, .06, n1)
    _mats[key] = m
    return m


def metal(kind='brass', rough=.32, wear=True):
    key = ('metal', kind, rough)
    if key in _mats:
        return _mats[key]
    m, nt, b = _nt(kind)
    tc = _n(nt, 'ShaderNodeTexCoord').outputs['Object']
    g = _noise(nt, tc, 3.2, 8, .7)
    c = COL[kind]
    col = _ramp(nt, g, [(.35, tuple(x * .35 for x in c)), (.62, c)])
    nt.links.new(col, b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = 1
    r = _ramp(nt, g, [(.3, (min(1, rough * 2.1),) * 3), (.7, (rough,) * 3)])
    nt.links.new(r, b.inputs['Roughness'])
    _bump(nt, b, _noise(nt, tc, 22, 5, .6), .12, .02)
    _mats[key] = m
    return m


def cloth(kind='hoodie', scale=170, folds=True):
    key = ('cloth', kind)
    if key in _mats:
        return _mats[key]
    m, nt, b = _nt(kind)
    tc = _n(nt, 'ShaderNodeTexCoord').outputs['Object']
    b.inputs['Base Color'].default_value = (*COL[kind], 1)
    b.inputs['Roughness'].default_value = .92
    b.inputs['Sheen Weight'].default_value = .55
    b.inputs['Sheen Roughness'].default_value = .45
    b.inputs['Sheen Tint'].default_value = (.75, .82, 1, 1)
    n = _bump(nt, b, _noise(nt, tc, scale, 3, .6), .5, .004)
    if folds:
        _bump(nt, b, _noise(nt, tc, 9, 3, .5, (1, 1, .45)), .55, .03, n)
    _mats[key] = m
    return m


def plain(name, col, rough=.5, sss=0, coat=0):
    if name in _mats:
        return _mats[name]
    m, nt, b = _nt(name)
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Scale'].default_value = .02
    _mats[name] = m
    return m


def glow(name, col, strength):
    key = ('glow', name)
    if key in _mats:
        return _mats[key]
    m, nt, b = _nt('glow-' + name)
    b.inputs['Base Color'].default_value = (0, 0, 0, 1)
    b.inputs['Emission Color'].default_value = (*col, 1)
    b.inputs['Emission Strength'].default_value = strength
    _mats[key] = m
    return m


def water():
    if 'water' in _mats:
        return _mats['water']
    m, nt, b = _nt('water')
    pos = _n(nt, 'ShaderNodeNewGeometry').outputs['Position']
    b.inputs['Base Color'].default_value = (.004, .007, .009, 1)
    b.inputs['Roughness'].default_value = .035
    b.inputs['IOR'].default_value = 1.33
    b.inputs['Specular IOR Level'].default_value = .85
    mp = _n(nt, 'ShaderNodeMapping', name='drift'); nt.links.new(pos, mp.inputs[0])
    n = _bump(nt, b, _noise(nt, mp.outputs[0], .55, 3, .5, (1, .55, 1)), .10, .35)
    _bump(nt, b, _noise(nt, mp.outputs[0], 3.2, 2, .5), .018, .05, n)
    _mats['water'] = m
    return m


# ---------- geometry ----------
def mesh_ob(name, bm, mat=None, parent=None, smooth=False, bevel=0, seg=2):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    if mat:
        me.materials.append(mat)
    if smooth:
        me.shade_smooth()
    link(ob, parent)
    if bevel:
        md = ob.modifiers.new('bevel', 'BEVEL')
        md.width, md.segments, md.limit_method = bevel, seg, 'ANGLE'
    return ob


def box(size, loc, mat, parent=None, bevel=.06, rot=None, name='box'):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    ob = mesh_ob(name, bm, mat, parent, bevel=bevel)
    ob.location = loc
    if rot:
        ob.rotation_euler = rot
    return ob


def boxes(items, mat, parent=None, bevel=.05, name='boxes'):
    """Many boxes in one mesh: [(size, loc)]."""
    bm = bmesh.new()
    for s, l in items:
        bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(l) @ Matrix.Diagonal((*s, 1)))
    return mesh_ob(name, bm, mat, parent, bevel=bevel)


def ball(r, loc, mat, parent=None, scale=(1, 1, 1), rot=None, seg=40, name='ball'):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    ob = mesh_ob(name, bm, mat, parent, smooth=True)
    ob.location, ob.scale = loc, scale
    if rot:
        ob.rotation_euler = rot
    return ob


def lathe(profile, mat, parent=None, loc=(0, 0, 0), seg=48, axis='Z', smooth=True, name='lathe', bevel=0):
    """Spin [(r, z)] around z."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_ob(name, bm, mat, parent, smooth=smooth, bevel=bevel)
    ob.location = loc
    if axis == 'Y':
        ob.rotation_euler = (math.pi / 2, 0, 0)
    return ob


def tube(pts, r, mat, parent=None, radii=None, res=6, name='tube'):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = '3D', r, res, True
    sp = cu.splines.new('NURBS')
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
        sp.points[i].radius = radii[i] if radii else 1
    sp.use_endpoint_u, sp.order_u, sp.resolution_u = True, 4, 10
    cu.materials.append(mat)
    return link(bpy.data.objects.new(name, cu), parent)


def apply_mods(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    ob.data = me
    return ob


# ---------- lantern ----------
def lantern(parent, size=1.0, color=WARM, power=60, tag=None, font=None):
    """A brass storm lantern. It is the request, and the light in every room."""
    root = empty('lantern', parent=parent)
    root.scale = (size,) * 3
    br = metal('brass', .24)
    lathe([(0, -.150), (.078, -.150), (.082, -.140), (.082, -.122), (.066, -.112), (.066, -.098), (.052, -.092), (0, -.092)], br, root)
    lathe([(0, .160), (.016, .158), (.022, .146), (.030, .136), (.062, .112), (.070, .100), (.070, .090), (.052, .084), (0, .084)], br, root)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        x, y = .066 * math.cos(a), .066 * math.sin(a)
        tube([(x, y, -.11), (x * 1.12, y * 1.12, -.04), (x * 1.12, y * 1.12, .03), (x, y, .10)], .0042, br, root)
    tube([(.066, 0, .10), (.085, 0, .17), (.05, 0, .235), (0, 0, .25), (-.05, 0, .235), (-.085, 0, .17), (-.066, 0, .10)], .004, br, root)
    gl, nt, b = _nt('glass')
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    tr, gs, ly, mx = (_n(nt, t) for t in ('ShaderNodeBsdfTransparent', 'ShaderNodeBsdfAnisotropic', 'ShaderNodeLayerWeight', 'ShaderNodeMixShader'))
    tr.inputs[0].default_value = (1, .95, .86, 1); gs.inputs['Roughness'].default_value = .05; ly.inputs[0].default_value = .22
    nt.links.new(ly.outputs['Fresnel'], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gs.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    g = lathe([(.046, -.092), (.056, -.05), (.058, 0), (.052, .05), (.044, .084)], gl, root)
    g.visible_shadow = False
    f = lathe([(0, -.066), (.007, -.062), (.0125, -.048), (.0135, -.034), (.0115, -.014), (.0075, .008), (.0035, .028), (0, .044)], glow('flame' + str(color), color, 38), root, name='flame')
    f.visible_shadow = False
    li = bpy.data.lights.new('lantern', 'POINT')
    li.energy, li.color, li.shadow_soft_size = power, color, .035
    lo = link(bpy.data.objects.new('lantern-light', li), root)
    lo.location = (0, 0, -.02)
    if tag:
        box((.126, .003, .068), (0, -.0825, -.176), br, root, bevel=.002)
        box((.118, .004, .060), (0, -.0835, -.176), plain('enamel', (.78, .70, .54), .35, coat=.6), root, bevel=.002)
        t = text(tag, .046, plain('tagink', (.01, .008, .006), .6), root, (0, -.0862, -.1925), font, extrude=.0006)
        t.rotation_euler = (math.pi / 2, 0, 0)
    return root


def text(s, size, mat, parent=None, loc=(0, 0, 0), font=None, extrude=.02, align='CENTER', bevel=0, spacing=1):
    cu = bpy.data.curves.new('text', 'FONT')
    cu.body, cu.size, cu.extrude, cu.bevel_depth, cu.align_x, cu.space_character = s, size, extrude, bevel, align, spacing
    if font:
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.materials.append(mat)
    ob = link(bpy.data.objects.new('text', cu), parent)
    ob.location = loc
    return ob


# ---------- the prod monkey ----------
def fur(ob, count, length, group=None, seed=1):
    md = ob.modifiers.new('fur', 'PARTICLE_SYSTEM')
    ps = md.particle_system
    s = ps.settings
    s.type, s.count, s.hair_length, s.hair_step = 'HAIR', count, length, 3
    s.child_type, s.rendered_child_count, s.child_length = 'INTERPOLATED', 14, 1
    s.roughness_1, s.roughness_2, s.roughness_endpoint = .012, .02, .02
    s.clump_factor = .25
    s.root_radius, s.tip_radius, s.radius_scale = .55, .08, .0022
    s.tangent_factor = -.004
    ps.seed = seed
    if group:
        ps.vertex_group_density = group
    return s


def monkey(parent=None, fuzzy=True, lift=.15):
    """Hood up, ears out, lantern held forward. He faces -y. Returns named parts to animate."""
    root = empty('monkey', parent=parent)
    hood_m, skin, ink = cloth('hoodie'), plain('skin', COL['skin'], .48, sss=.35), plain('ink', (.006, .005, .005), .25)
    furm = plain('fur', COL['fur'], .55)
    orange = plain('orange', COL['orange'], .6)

    # body: hoodie, shoulders and sleeves fused into one soft form
    hand = Vector((.285, -.235, .47 + lift))
    bm = bmesh.new()
    def blob(c, r, sc=(1, 1, 1)):
        bmesh.ops.create_icosphere(bm, subdivisions=4, radius=r, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*sc, 1)))
    def limb(a, b, ra, rb, n=16):
        a, b = Vector(a), Vector(b)
        for i in range(n + 1):
            t = i / n
            blob(a.lerp(b, t), ra + (rb - ra) * t)
    blob((0, 0, .345), .195, (1, .86, 1.0)); blob((0, 0, .27), .200, (1, .9, .62)); blob((0, .01, .48), .150, (1.12, .86, .8))
    limb((.135, -.01, .505), (.235, -.10, .435), .070, .060); limb((.235, -.10, .435), hand + Vector((-.012, .035, -.035)), .060, .050)
    limb((-.135, -.01, .50), (-.212, -.015, .36), .070, .060); limb((-.212, -.015, .36), (-.175, -.115, .255), .060, .052)
    # rib hem and hood roll around the neck
    for i in range(40):
        a = i / 40 * 2 * math.pi
        blob((.150 * math.cos(a), .125 * math.sin(a) - .01, .565 + .02 * math.sin(a)), .046)
    body = mesh_ob('hoodie', bm, hood_m, root)
    r = body.modifiers.new('r', 'REMESH'); r.mode, r.voxel_size, r.use_smooth_shade = 'VOXEL', .0085, True
    s = body.modifiers.new('s', 'SMOOTH'); s.iterations, s.factor = 9, .6
    apply_mods(body)
    for v in body.data.vertices:   # hanging folds, strongest at the waist and elbows
        k = noise.noise(Vector((v.co.x * 9, v.co.y * 9, v.co.z * 4.2))) * .5 + noise.noise(Vector((v.co.x * 19 + 4, v.co.y * 19, v.co.z * 9))) * .25
        v.co += v.normal * k * .022
    body.data.shade_smooth()
    lathe([(.176, .150), (.192, .158), (.196, .178), (.190, .198), (.176, .204)], cloth('hoodie'), root, seg=64).scale = (1, .88, 1)
    # pocket seam and strings
    for sx in (-1, 1):
        tube([(sx * .045, -.150, .545), (sx * .050, -.180, .49), (sx * .046, -.186, .43), (sx * .050, -.194, .385)], .0070, orange, root)
        ball(.0115, (sx * .050, -.195, .378), metal('brass', .24), root, (1, 1, 1.5), seg=16)

    tube([(-.115, -.168, .235), (-.105, -.190, .30), (-.070, -.199, .345), (0, -.202, .350), (.070, -.199, .345), (.105, -.190, .30), (.115, -.168, .235)], .0062, hood_m, root)
    # legs and shoes, pivoted at the hip for the walk
    legs = []
    for sx in (-1, 1):
        hip = empty('hip', (sx * .082, 0, .20), root)
        tube([(0, 0, .02), (0, -.004, -.05), (0, 0, -.13)], .056, plain('trouser', (.045, .040, .036), .9), hip)
        ball(.066, (0, -.028, -.158), plain('shoe', (.55, .50, .42), .6), hip, (.86, 1.42, .66), seg=32)
        ball(.066, (0, -.028, -.180), plain('sole', (.75, .71, .64), .7), hip, (.90, 1.48, .34), seg=32)
        for k in range(3):
            tube([(-.030, -.072 - k * .018, -.128 - k * .006), (0, -.078 - k * .018, -.113 - k * .007), (.030, -.072 - k * .018, -.128 - k * .006)], .0045, orange, hip)
        legs.append(hip)

    # head
    head = empty('head', (0, -.012, .735), root)
    sk = ball(.175, (0, 0, 0), furm, head, (1.0, .94, .98), seg=64, name='skull')
    # face: brow lobes and muzzle fused, so it reads as one soft mask
    bm = bmesh.new()
    def fb(c, r, sc):
        bmesh.ops.create_icosphere(bm, subdivisions=4, radius=r, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*sc, 1)))
    for sx in (-1, 1):
        fb((sx * .062, -.112, .028), .076, (1, .74, 1.02))
        fb((sx * .072, -.112, -.030), .058, (1, .80, .9))
    fb((0, -.128, -.058), .090, (1.08, .74, .72)); fb((0, -.115, -.02), .075, (1.1, .75, 1))
    face = mesh_ob('face', bm, skin, head)
    r = face.modifiers.new('r', 'REMESH'); r.mode, r.voxel_size, r.use_smooth_shade = 'VOXEL', .0045, True
    s = face.modifiers.new('s', 'SMOOTH'); s.iterations, s.factor = 14, .6
    apply_mods(face); face.data.shade_smooth()
    eyes = []
    for sx in (-1, 1):
        e = empty('eye', (sx * .058, -.1575, .018), head); e.scale = (1.12,) * 3
        ball(.034, (0, 0, 0), plain('white', (.86, .83, .76), .12, coat=1), e, (1, .75, 1.12))
        ball(.0225, (-sx * .004, -.0145, .001), plain('iris', (.10, .035, .010), .08, coat=1), e, (1, .62, 1.05))
        ball(.0135, (-sx * .0045, -.0245, .001), ink, e, (1, .5, 1.05))
        lid = ball(.0368, (0, .001, .003), plain('lid', (.40, .19, .09), .5, sss=.2), e, (1.02, .80, 1.12), seg=40, name='lid')
        # keep the top cap only: relaxed, slightly tired lids
        bm = bmesh.new(); bm.from_mesh(lid.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < .0150], context='VERTS'); bm.to_mesh(lid.data); bm.free()
        tube([(sx * .022, -.172, .076), (sx * .054, -.178, .092), (sx * .092, -.150, .082)], .0074, furm, head, radii=[.7, 1.1, .5])
        ball(.0052, (sx * .011, -.1955, -.033), ink, head, (1.1, .5, .8), seg=16)
        eyes.append(e)
    tube([(-.036, -.182, -.083), (-.015, -.1935, -.092), (.012, -.194, -.092), (.040, -.181, -.079)], .0030, ink, head, radii=[.4, 1, 1, .4])
    for sx in (-1, 1):   # ears stand outside the hood
        ball(.070, (sx * .212, .012, -.004), furm, head, (.42, .72, 1), rot=(0, 0, sx * .5), name='ear')
        ball(.053, (sx * .222, -.012, -.006), skin, head, (.34, .60, 1), rot=(0, 0, sx * .5))
    # hood: open shell with a rolled edge
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=72, v_segments=48, radius=.208)
    ax = Vector((0, -1, -.10)).normalized()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.normalized().dot(ax) > .34], context='VERTS')
    for v in bm.verts:
        if v.co.y > 0:
            v.co.y *= 1.10; v.co.z += v.co.y * .10
    hood = mesh_ob('hood', bm, hood_m, head, smooth=True)
    hood.scale, hood.location = (.985, 1, 1.05), (0, .012, .004)
    so = hood.modifiers.new('so', 'SOLIDIFY'); so.thickness, so.offset = .020, 1
    sb = hood.modifiers.new('sb', 'SUBSURF'); sb.render_levels = sb.levels = 1
    apply_mods(hood)
    for v in hood.data.vertices:
        v.co += v.normal * noise.noise(v.co * 10) * .009
    hood.data.shade_smooth()
    pts = []
    for i in range(25):
        a = i / 24 * 2 * math.pi
        side = Vector((1, 0, 0)); up = ax.cross(side).normalized()
        p = ax * .076 + (side * math.cos(a) + up * math.sin(a)) * .204
        pts.append((p.x * .985, p.y + .012, p.z * 1.05 + .004))
    tube(pts, .0165, hood_m, head)
    # tuft
    for i, (x, l, bend) in enumerate([(-.026, .085, -.05), (-.008, .115, -.012), (.012, .100, .030), (.030, .070, .06)]):
        tube([(x, -.120, .128), (x + bend * .25, -.158, .155 + l * .25), (x + bend * .7, -.172, .140 + l * .55), (x + bend * 1.2, -.176, .118 + l * .62)], .017, furm, head, radii=[1, .95, .6, .05])
    # tail
    tail = empty('tail', (0, .15, .24), root)
    tube([(0, 0, 0), (0, .12, -.06), (.03, .27, -.03), (.06, .34, .12), (.05, .30, .26), (.0, .22, .29), (-.03, .19, .22), (-.01, .23, .17)], .024, furm, tail, radii=[1.2, 1.15, 1.05, 1, .95, .9, .8, .5], res=8)
    # hands
    for h, s in ((hand, 1), (Vector((-.165, -.155, .235)), -1)):
        for k in range(4):
            tube([h + Vector((-.030 + k * .019, .022, .020)), h + Vector((-.031 + k * .020, -.036, .020)), h + Vector((-.030 + k * .019, -.036, -.022)), h + Vector((-.028 + k * .018, .002, -.022))], .0118, furm, root, res=4)
        ball(.042, h + Vector((0, .020, 0)), furm, root, (1, .9, .8), seg=24)
    if fuzzy:
        vg = sk.vertex_groups.new(name='front')
        for v in sk.data.vertices:
            n = v.co.normalized()
            if n.y < .1 and not (n.y < -.52 and n.z < .52):
                vg.add([v.index], 1, 'REPLACE')
        fur(sk, 5200, .016, 'front')
        for ob in [o for o in head.children if o.name.startswith('ear')]:
            fur(ob, 1500, .014)
    grip = empty('grip', hand + Vector((0, -.012, -.006)), root)
    return {'root': root, 'head': head, 'legs': legs, 'tail': tail, 'grip': grip, 'eyes': eyes, 'body': body}
