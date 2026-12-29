# Rooms and shots. A shot builds its room and returns pose(t), called for every frame.
import bpy, math, random, os
from mathutils import Vector
from kit import *

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, '../../assets/fonts/Anton-Regular.ttf')


def ease(t, a, b):
    x = max(0, min(1, (t - a) / (b - a)))
    return x * x * x * (x * (x * 6 - 15) + 10)


def mix(a, b, k):
    return a + (b - a) * k


def camera(lens=35, fstop=2.8):
    cd = bpy.data.cameras.new('cam')
    cd.sensor_fit, cd.sensor_height, cd.lens, cd.clip_end = 'VERTICAL', 36, lens, 600
    cd.dof.use_dof, cd.dof.aperture_fstop, cd.dof.aperture_blades = True, fstop, 0
    ob = link(bpy.data.objects.new('cam', cd))
    bpy.context.scene.camera = ob
    def aim(pos, at, focus=None, roll=0, lens=None, f=None):
        pos, at = Vector(pos), Vector(at)
        ob.location = pos
        q = (at - pos).to_track_quat('-Z', 'Y')
        e = q.to_euler(); e.rotate_axis('Z', roll); ob.rotation_euler = e
        cd.dof.focus_distance = focus if focus else (at - pos).length
        if lens: cd.lens = lens
        if f: cd.dof.aperture_fstop = f
    return aim


def area(loc, at, size, energy, col, name='area', spread=math.pi, sizey=None):
    li = bpy.data.lights.new(name, 'AREA')
    li.energy, li.color, li.size, li.spread = energy, col, size, spread
    if sizey:
        li.shape, li.size_y = 'RECTANGLE', sizey
    ob = link(bpy.data.objects.new(name, li))
    ob.visible_camera = False   # the lens passes close to these
    ob.location = loc
    ob.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return ob


def air(density=.012, aniso=.45, col=(.72, .82, 1)):
    """Real fog, so every light carves the room."""
    m = bpy.data.materials.new('air')
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    for n in list(nt.nodes):
        if n != out: nt.nodes.remove(n)
    v = nt.nodes.new('ShaderNodeVolumePrincipled')
    v.inputs['Density'].default_value, v.inputs['Anisotropy'].default_value = density, aniso
    v.inputs['Color'].default_value = (*col, 1)
    nt.links.new(v.outputs[0], out.inputs['Volume'])
    b = box((130, 160, 100), (0, -7, 49.5), m, bevel=0, name='air')   # fog stops at the gate
    b.visible_shadow = False
    return b


def world(col=(.006, .010, .016)):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w
    try: w.use_nodes = True
    except Exception: pass
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (*col, 1)


def vault_door(r=15.0, loc=(0, 70, 17)):
    """The gate: a machined disc, 30 m across. Returns the leaf (hinged) and the wheel."""
    st, br, ir = stone('stone2', wet=False), metal('brass', .30), metal('iron', .42)
    frame = empty('gate', loc)
    lathe([(r * 1.00, 2.5), (r * 1.00, -1.2), (r * 1.05, -1.8), (r * 1.17, -1.8), (r * 1.20, -1.3), (r * 1.20, 2.5)], ir, frame, seg=160, axis='Y', bevel=.12)
    for i in range(36):
        a = i / 36 * 2 * math.pi
        lathe([(0, 0), (.52, 0), (.52, .35), (.40, .55), (0, .55)], br, frame, (r * 1.11 * math.cos(a), -1.75, r * 1.11 * math.sin(a)), seg=6, axis='Y', smooth=False, bevel=.05)
    hinge = empty('hinge', (-r * 1.02, -.6, 0), frame)
    leaf = empty('leaf', (r * 1.02, .6, 0), hinge)
    R = r * .985
    prof = [(0, -2.6), (R * .16, -2.6), (R * .17, -2.2), (R * .30, -2.2), (R * .31, -1.7), (R * .52, -1.7), (R * .535, -2.05), (R * .60, -2.05), (R * .615, -1.7), (R * .80, -1.7), (R * .815, -2.2), (R * .95, -2.2), (R, -1.7), (R, 1.3), (R * .93, 1.3), (R * .93, 1.8), (0, 1.8)]
    lathe(prof, ir, leaf, seg=160, axis='Y', bevel=.10)
    for rr, n, s in ((.88, 30, .42), (.705, 20, .30)):
        for i in range(n):
            a = (i + .5) / n * 2 * math.pi
            y = -2.15 if rr > .8 else -1.65
            lathe([(0, 0), (s, 0), (s, .25), (s * .7, .45), (0, .48)], br, leaf, (R * rr * math.cos(a), y, R * rr * math.sin(a)), seg=20, axis='Y')
    lathe([(R * .535, -2.09), (R * .60, -2.09), (R * .60, -2.0), (R * .535, -2.0), (R * .535, -2.09)], br, leaf, seg=120, axis='Y')
    # bolt bars that slide into the frame
    for i in range(8):
        a = i / 8 * 2 * math.pi + math.pi / 8
        b = box((R * .52, .7, 1.05), (R * .56 * math.cos(a), -2.1, R * .56 * math.sin(a)), ir, leaf, bevel=.12)
        b.rotation_euler = (0, -a, 0)
        b2 = box((R * .10, .82, 1.3), (R * .56 * math.cos(a), -2.12, R * .56 * math.sin(a)), br, leaf, bevel=.12)
        b2.rotation_euler = (0, -a, 0)
    wheel = empty('wheel', (0, -3.4, 0), leaf)
    bm_pts = [(R * .25 * math.cos(i / 32 * 2 * math.pi), 0, R * .25 * math.sin(i / 32 * 2 * math.pi)) for i in range(33)]
    tube(bm_pts, .34, br, wheel)
    for i in range(5):
        a = i / 5 * 2 * math.pi + .3
        tube([(0, .2, 0), (R * .12 * math.cos(a), .05, R * .12 * math.sin(a)), (R * .25 * math.cos(a), 0, R * .25 * math.sin(a))], .24, br, wheel)
    ball(1.1, (0, 0, 0), br, wheel, (1, .8, 1))
    return hinge, wheel


def hall(seed=3):
    """The payment hall: colossal stone fins standing in black water, a causeway to the gate."""
    rnd = random.Random(seed)
    s1, s2, ir = stone('stone'), stone('stone2'), metal('iron', .45)
    fins, slots, ledges, lamps = [], [], [], []
    for i in range(-3, 9):
        y = 2 + i * 9.5
        for sx in (-1, 1):
            x = sx * 24
            fins += [((8, 4.2, 74), (x, y, 36)), ((1.6, 5.4, 74), (x - sx * 4.4, y, 36)), ((11, 5.6, 2.4), (x, y, 1.2)), ((10, 5.0, 1.6), (x, y, 20)), ((10, 5.0, 1.6), (x, y, 44))]
            slots += [((3, 5.3, 74), (x + sx * 6.5, y + 4.75, 36))]
            for z in range(4, 66, 4):
                if rnd.random() < .85: ledges.append(((.5, 3.6, .28), (x - sx * 5.3, y, z)))
    boxes(fins, s1, bevel=.16); boxes(slots, s2, bevel=.08); boxes(ledges, ir, bevel=.05)
    # back wall with a round opening faked by four deep reveals around the gate
    R, gy, gz = 18.2, 72, 17
    bm = bmesh.new(); n = 128; W2, H0, H1 = 40, -4, 78
    inner, outer = [], []
    for i in range(n):
        a = i / n * 2 * math.pi; c, s = math.cos(a), math.sin(a)
        inner.append(bm.verts.new((R * c, 0, gz + R * s)))
        k = min(W2 / abs(c) if abs(c) > 1e-6 else 1e9, ((H1 - gz) if s > 0 else (gz - H0)) / abs(s) if abs(s) > 1e-6 else 1e9)
        outer.append(bm.verts.new((k * c, 0, gz + k * s)))
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((inner[i], inner[j], outer[j], outer[i]))
    wall = mesh_ob('wall', bm, s2); wall.location = (0, gy - 1, 0)
    so = wall.modifiers.new('so', 'SOLIDIFY'); so.thickness, so.offset = 7, 0
    ribs = [((1.2, 1.6, 78), (sx * x, gy - 5.2, 35)) for sx in (-1, 1) for x in (20.5, 22.6)] + [((38, 1.8, 1.4), (0, gy - 5.2, z)) for z in (39.5, 42.5, 62)]
    boxes(ribs, s1, bevel=.12)
    # causeway: separate slabs, a hand's width of water between them
    slabs = []
    for i in range(44):
        y = -14 + i * 1.9
        slabs.append(((4.6 + rnd.uniform(-.05, .05), 1.78, .55), (rnd.uniform(-.03, .03), y, .10 + rnd.uniform(-.015, .015))))
    boxes(slabs, stone('stone', wet=True), bevel=.035)
    steps = [((9 + k * 1.6, 1.2, .5), (0, 67.5 - k * 1.2, .1 + (3 - k) * .4)) for k in range(4)]
    boxes(steps, s1, bevel=.05)
    # chains and hanging lamps, for scale
    bulbs = glow('bulb', (1, .62, .30), 26)
    for i in range(-2, 7):
        for sx in (-1, 1):
            y, z, x = 8 + i * 9.5, 11 + (i % 3) * 1.6, sx * (12.5 + (i % 2) * 1.6)
            tube([(x, y, z + .5), (x, y, 40), (x, y, 72)], .045, ir)
            lathe([(0, .9), (.12, .85), (.2, .6), (.95, .1), (1.0, 0), (.9, .02), (.16, .5)], metal('brass', .30), None, (x, y, z), seg=40)
            ball(.22, (x, y, z + .12), bulbs, seg=20)
            li = bpy.data.lights.new('lamp', 'SPOT'); li.energy, li.color, li.spot_size, li.spot_blend, li.shadow_soft_size = 1100, (1, .58, .26), 1.5, .8, .2
            lo = link(bpy.data.objects.new('lamp', li)); lo.location = (x, y, z)
    w = bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=160)
    mesh_ob('water', w, water()).location = (0, 40, 0)
    return gy, gz


def tunnel(y0=74, z=17, r=14.6, n=6, gap=5.2):
    """What the gate hides: ribbed rings running back into the light, with drawers between them."""
    ir, br, li = metal('iron', .42), metal('brass', .30), glow('strip', (1, .56, .20), 5)
    drawers, knobs = [], []
    for k in range(n):
        y = y0 + k * gap
        lathe([(r, -.7), (r - 1.2, -.5), (r - 1.2, .5), (r, .7)], br if k % 3 == 0 else ir, None, (0, y, z), seg=120, axis='Y', smooth=False)
        lathe([(r - .25, 1.0), (r - .25, 1.25)], li, None, (0, y, z), seg=120, axis='Y')
    shell = lathe([(r + .1, -.5 - n * gap), (r + .1, 1)], stone('stone2', wet=False), None, (0, y0, z), seg=120, axis='Y')
    box((13, n * gap, .5), (0, y0 + n * gap / 2 - 3, 1.9), stone('stone'), bevel=.1)
    for k in range(n - 1):
        y = y0 + (k + .5) * gap
        for i in range(28):
            a = -.95 + i / 27 * (math.pi + 1.9)
            b = box((1.5, 3.4, .5), (r * .955 * math.cos(a), y, z + r * .955 * math.sin(a)), br if (i * 7 + k * 5) % 6 == 0 else ir, bevel=.06)
            b.rotation_euler = (0, -a + math.pi / 2, 0)


def receipt(y=101.5, z=17):
    """The far wall of the vault: the same amount, taken twice."""
    ir, br = metal('iron', .42), metal('brass', .30)
    lathe([(0, 0), (15, 0), (15, 1)], stone('stone2', wet=False), None, (0, y + 1, z), seg=96, axis='Y')
    lathe([(12.6, .2), (12.6, -.5), (13.4, -.5), (13.4, .2)], br, None, (0, y + .6, z), seg=120, axis='Y')
    a, b = headline([('$48', None), ('$48', (1, .018, .008))], y - .4, z + 3.0, 10.4, gap=1.10, tilt=0, strength=0)
    for i in range(2):
        box((19, .5, .22), (0, y + .2, z + 1.9 - i * 11.44), br, bevel=.05)
    return a, b


def headline(lines, y, z, size, col=(1, .80, .56), strength=2.2, x=0, gap=1.16, tilt=.42):
    """Cast letters standing in the room. lines: [(text, colour or None)]"""
    obs = []
    for i, (s, c) in enumerate(lines):
        m = glow('sign-%s-%d-%d' % (s, i, y), c or col, strength)   # one lamp circuit per line
        t = text(s, size, m, None, (x, y, z - i * size * gap), FONT, extrude=.02, spacing=1.03)
        t.rotation_euler = (math.pi / 2 + tilt, 0, 0)
        t['mat'] = m.name
        obs.append(t)
    return obs


def pose_monkey(p, t, walk=0.0, look=0.0, nod=0.0):
    """walk = phase in steps; 0 stands still."""
    s = math.sin(walk * math.pi)
    amp = .55 if walk else 0
    p['legs'][0].rotation_euler.x, p['legs'][1].rotation_euler.x = s * amp, -s * amp
    p['root'].location.z = p.get('ground', 0) + (abs(math.cos(walk * math.pi)) * .022 if walk else 0) + math.sin(t * 1.7) * .002
    p['root'].rotation_euler.y = s * .035 if walk else 0
    p['head'].rotation_euler = (nod + math.sin(t * 1.3) * .012, 0, look)
    p['tail'].rotation_euler = (math.sin(t * 1.9) * .06, math.sin(t * 1.4 + 1) * .12, math.sin(t * 1.1) * .10)
    m = bpy.data.materials.get('water')
    if m: m.node_tree.nodes['drift'].inputs['Location'].default_value = (t * .10, t * .16, 0)
    p['grip'].rotation_euler = (math.sin(t * 2.6 + .6) * (.05 + .10 * bool(walk)), math.sin(t * 2.1) * .04, 0)


# ---------- shots ----------
def night(moon=13000, behind=30000, fog=.0058):
    world((.004, .008, .014)); hall()
    hinge, wheel = vault_door()
    tunnel(); back = area((0, 98, 17), (0, 30, 9), 24, behind, (1, .52, .19), 'behind'); back.visible_camera = back.visible_glossy = False
    inner = area((0, 76, 30), (0, 101, 15), 8, 5200, (1, .60, .28), 'inner'); inner.visible_camera = False
    area((-14, 34, 74), (3, 58, 14), 14, moon, COOL, 'moon', spread=1.0)
    area((16, 2, 60), (-10, 40, 4), 14, moon * .5, COOL, 'moon2', spread=1.0)
    area((-13, 36, 25), (0, 70, 16), 9, moon * .55, COOL, 'gatekey', spread=1.1)
    air(fog)
    return hinge, wheel, back


def bearer(y, x, turn, fuzzy, power, tag=None, size=.92):
    p = monkey(fuzzy=fuzzy); p['root'].location = (x, y, .372); p['ground'] = .372
    p['root'].rotation_euler.z = turn
    ln = lantern(p['grip'], size, power=power, tag=tag, font=FONT); ln.location = (0, 0, -.235)
    return p


def shot_gate(fuzzy=False):
    """One tap. Two charges. His double, with the same number, is already on its way in."""
    hinge, wheel, _ = night()
    hinge.rotation_euler.z = -.85
    p = bearer(2.7, .30, math.pi + .30, fuzzy, 26)
    q = bearer(17, -.1, math.pi, False, 80)
    headline([('ONE TAP.', None), ('TWO CHARGES.', (1, .018, .008))], 40, 37.5, 5.2)
    aim = camera(24, 5.6)
    def pose(t):
        pose_monkey(p, t); pose_monkey(q, t, walk=.4 + t * 1.6); aim((-.5, -2.6, 1.05), (.25, 30, 12.6), focus=7)
    return pose


def shot_face(fuzzy=True):
    """Close on him and the request he carries."""
    hinge, _, _ = night()
    area((-2.4, 2.0, 2.4), (0, 0, .75), 1.0, 90, COOL, 'rim')
    area((2.2, 2.4, 1.9), (0, 0, .75), .8, 60, (1, .50, .20), 'rim2')
    area((.9, -1.6, 1.0), (0, 0, 1.05), .7, 7, (1, .60, .30), 'face')
    p = bearer(0, 0, .10, fuzzy, 7, tag='8841')
    aim = camera(62, 2.8)
    def pose(t):
        pose_monkey(p, t, look=.10, nod=.02); aim((.30, -2.75, 1.02), (.075, 0, .87), focus=2.55)
    return pose


def set_glow(ob, k):
    m = bpy.data.materials[ob['mat']]
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Emission Strength'].default_value = k


def strike(t, t0):
    """A lamp catching: two false starts, then on."""
    x = t - t0
    if x < 0: return 0
    for a, b, v in ((0, .06, .7), (.06, .14, .08), (.14, .20, .9), (.20, .30, .25)):
        if a <= x < b: return v
    return 1


def shot_open(fuzzy=True):
    """One unbroken move: lantern, face, around him, the hall, the double, through the gate. 9 s."""
    hinge, wheel, back = night()
    fill = area((-1.4, 4.4, 1.5), (.3, 2.7, 1.1), .8, 15, (1, .62, .34), 'face')
    rim = area((1.9, 1.0, 2.6), (.3, 2.7, .9), 1.0, 60, COOL, 'rim')
    turn = math.pi + .30
    p = bearer(2.7, .30, turn, fuzzy, 14, tag='8841')
    q = bearer(10, .85, math.pi, False, 60, tag='8841')
    one, two = headline([('ONE TAP.', None), ('TWO CHARGES.', (1, .018, .008))], 40, 37.0, 5.6)
    first, second = receipt()
    bpy.context.view_layer.update()
    lamp = p['grip'].matrix_world.translation + Vector((0, 0, -.24))
    c = Vector((.30, 2.7, 0)); f0 = math.atan2(-math.cos(turn), math.sin(turn))
    f1 = f0 + math.radians(171)
    vista = Vector((.25, 30, 12.9))
    aim = camera(24, 2.8)
    def pose(t):
        hinge.rotation_euler.z = -mix(.10, 1.45, ease(t, 1.2, 6.6))
        wheel.rotation_euler.y = 3.2 * ease(t, .2, 2.6)
        pose_monkey(p, t, look=-.25 * (1 - ease(t, .8, 2.0)), nod=mix(.10, -.22, ease(t, 1.0, 2.6)))
        q['root'].location.y = 10 + t * 1.7
        pose_monkey(q, t, walk=.3 + t * 1.9)
        set_glow(one, 2.2 * strike(t, 2.35)); set_glow(two, 2.2 * strike(t, 3.25))
        o = ease(t, .15, 3.1); a = mix(f0 - .16, f1, o)
        r = mix(1.22, 5.35, ease(t, .9, 3.7))
        pos = c + Vector((math.cos(a) * r, math.sin(a) * r, mix(.90, 1.05, o)))
        near = lamp.lerp(Vector((.27, 2.66, 1.0)), mix(.42, 1, ease(t, .3, 1.7))); near.z = mix(.95, 1.08, ease(t, .2, 1.6))
        d = (near - pos).normalized().lerp((vista - pos).normalized(), ease(t, 1.7, 3.7)).normalized()
        back.data.energy = 30000 * mix(1, .16, ease(t, 5.2, 7.4))   # the eye adjusts as we go in
        set_glow(first, 2.4 * strike(t, 7.2)); set_glow(second, 2.4 * strike(t, 7.9))
        k = ease(t, 4.7, 9.1)   # then forward, over his shoulder and into the gate
        pos = pos.lerp(Vector((0, 73, 14.6)), k)
        d = d.lerp((Vector((0, 102, 15.2)) - pos).normalized(), ease(t, 4.7, 7.2)).normalized()
        focus = mix((lamp - pos).length, 11, ease(t, 1.2, 3.0)) if t < 4.7 else mix(11, 28, ease(t, 4.7, 6.2))
        aim(pos, pos + d, focus=focus, lens=mix(33, 24, ease(t, .8, 3.0)), f=mix(2.8, 9, ease(t, 1.0, 3.0)))
    return pose


SHOTS = {'gate': shot_gate, 'face': shot_face, 'open': shot_open}
