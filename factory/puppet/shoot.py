"""shoot.py: builds the sets Claude wrote and photographs them.
  check dir scene [draft]     three stills (scene-N-0.png ...) and what a machine can see wrong, in scene-N.report.json
  frames dir part parts out   every frame of the film that falls to this machine, as out/00001.png ..."""
import sys, os, ast, json, math, time, random, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy, kit, monkey
from mathutils import Vector as V
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]; mode, D = args[0], args[1]; FPS = 24
load = lambda f: json.load(open(f'{D}/{f}'))
NAMES = 'mat group box lathe rod ball tube cut blob text sheet cloth ground book screen fuzz grass copy scatter flurry sky light bulb sparkle Lens'.split()
BUILTINS = {k: getattr(__import__('builtins'), k) for k in 'range len min max abs round enumerate zip list tuple dict set sum sorted reversed int float str bool map filter any all divmod'.split()}


class Wrong(Exception): pass
def run(file, space):
    """the sets are written by a model, so they get the workshop's own tools and nothing else: no files, no network, no Blender"""
    src = open(f'{D}/{file}').read(); tree = ast.parse(src, file)
    for n in ast.walk(tree):
        if isinstance(n, (ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal, ast.ClassDef, ast.AsyncFunctionDef, ast.With, ast.Try)): raise Wrong(f'line {n.lineno}: {type(n).__name__} is not allowed')
        if isinstance(n, ast.Attribute) and (n.attr.startswith('_') or n.attr in ('o', 'format', 'format_map', 'l', 'parts', 'root', 'neck')): raise Wrong(f'line {n.lineno}: .{n.attr} is not allowed')
        if isinstance(n, ast.Name) and n.id.startswith('__'): raise Wrong(f'line {n.lineno}: {n.id} is not allowed')
    exec(compile(tree, file, 'exec'), space)


def build(i, d):
    sc = kit.reset(); space = {'__builtins__': BUILTINS, 'pi': math.pi, 'sin': math.sin, 'cos': math.cos, 'rnd': random.Random(i + 1), 'd': d, 'Monkey': monkey.Monkey, 'scarf': monkey.scarf, 'beanie': monkey.beanie, **{k: getattr(kit, k) for k in NAMES}}
    run('hero.py', space); hero = space['hero'] = monkey.Monkey(tuft=space.get('tuft', True)); space['dress'](hero); run(f'scene-{i + 1}.py', space); cam = space.get('camera')
    if not isinstance(cam, kit.Lens): raise Wrong('the scene sets no camera')
    if not sc.world: raise Wrong('the scene has no sky()')
    if len(sc.objects) > 14000: raise Wrong(f'{len(sc.objects)} things is too many, stay under 14000')
    def pose(t):
        two = int(t * 12 + 1e-6) / 12; kit.move_flurries(two); cam.pose(t, V((0, -1, 2.5)))
        for x in kit.things:
            if x.k and not x.held: x.pose(two)
        bpy.context.view_layer.update()
        for a in kit.actors: a.pose(t, cam.o.location.copy())
        for x in kit.things:
            if x.held and ('size' in x.k or 'show' in x.k): x.pose(two)
        for l in kit.lights: l.pose(two)
        cam.pose(t, hero.eyes_at()); bpy.context.view_layer.update()
    return sc, hero, cam, pose, space


def own(o, a):
    while o: 
        if o == a.root: return True
        o = o.parent
    return False
def ray(sc, a, to, skip):
    """the first solid thing on the way, and how far off it is"""
    dg = bpy.context.evaluated_depsgraph_get(); a = V(a); dv = V(to) - a; left = dv.length; dv.normalize(); went = 0
    for _ in range(40):
        ok, at, _, _, o, _ = sc.ray_cast(dg, a, dv, distance=left)
        if not ok: return None, went + left
        k = (at - a).length + 1e-3; went += k; left -= k; a = at + dv * 1e-3
        if not skip(o): return o, went
    return None, went
clear = lambda o: o.hide_render or any(m and m.name.startswith(('glass', 'water')) for m in getattr(o.data, 'materials', []))


def look(sc, hero, cam, t):
    """what a machine can see: is he there, how big, is his face free, do his feet touch something"""
    bad, c = [], cam.o; eye = hero.eyes_at(); inv = c.matrix_world.inverted(); p = inv @ eye; h = 36 / cam.c.lens
    if p.z > -.05: return f'{t:.1f} s: the monkey is behind the camera', ['the monkey is behind the camera']
    px = lambda q: (540 + q.x / -q.z / h * 1920, 960 - q.y / -q.z / h * 1920 + cam.c.shift_y * 1920); x, y = px(p); size = 1.7 * hero.root.scale.x / -p.z / h * 1920
    say = f'{t:.1f} s: his head is {size:.0f} px tall with the eyes at ({x:.0f}, {y:.0f})'
    f = hero.neck.matrix_world.to_quaternion() @ V((0, -1, 0)); away = math.degrees(f.angle(c.location - eye)); say += f', his face turned {away:.0f} degrees from the lens'
    if not (60 < x < 1020 and 120 < y < 1380): bad.append(f'at {t:.1f} s his face is out of the picture or under the captions, at ({x:.0f}, {y:.0f})')
    elif x - .36 * size < 0 or x + .36 * size > 1080: bad.append(f'at {t:.1f} s part of his head is cut off at the {"left" if x < 540 else "right"} edge: his eyes are at x {x:.0f} and his head is {size:.0f} wide')
    soft = c.data.dof.focus_distance; soft = cam.blur * abs(-p.z - soft) / -p.z * 1920
    say += f', out of focus by {soft:.0f} px'
    if soft > 15: bad.append(f'at {t:.1f} s he is out of focus by {soft:.0f} px: keep the focus on him')
    near = n = 0; m = c.matrix_world
    for u in range(8):
        for w in range(14):
            q = m @ V((((u + .5) / 8 - .5) * h * 1080 / 1920 * -p.z, (.5 - (w + .5) / 14 + cam.c.shift_y) * h * -p.z, p.z)); o, z = ray(sc, c.location, q, clear); n += 1
            if o and not own(o, hero) and not o.name.startswith('ground') and z < .6 * (q - c.location).length: near += 1
    if near > .3 * n: bad.append(f'at {t:.1f} s things very close to the lens cover {near * 100 // n} percent of the picture: one edge only, at most 20 percent')
    o, _ = ray(sc, c.location, eye, lambda o: own(o, hero) or clear(o))
    if o: bad.append(f'at {t:.1f} s his face is hidden behind a {o.name.split(".")[0]} ({o.data.materials[0].name.split(".")[0] if getattr(o.data, "materials", None) and o.data.materials and o.data.materials[0] else "plain"})')
    fwd = c.matrix_world.to_quaternion() @ V((0, 0, -1)); o, z = ray(sc, c.location, c.location + fwd * 400, lambda o: clear(o) or o.type != 'MESH')
    if o and not own(o, hero) and z < .12 * -p.z: bad.append(f'at {t:.1f} s the camera is jammed against a {o.name.split(".")[0]}')
    sit = kit.key(t, hero.k['sit']) if 'sit' in hero.k else 0; f = hero.root.location + V((0, 0, .30 * sit * hero.root.scale.z)); held = {id(y) for q in hero.held for y in (q[0].o, *q[0].o.children_recursive)}
    o, z = ray(sc, f + V((0, 0, .5)), f - V((0, 0, 60)), lambda o: own(o, hero) or id(o) in held or o.hide_render)
    say += f', feet {z - .5:.2f} above {"nothing" if not o else "a " + o.name.split(".")[0]}'
    if not o or abs(z - .5) > .16: bad.append(f'at {t:.1f} s his feet are {"over nothing" if not o else f"{z - .5:+.2f} from the {o.name.split(chr(46))[0]} under them"}')
    return say, bad


def burnt(rep, name, t, hero, cam):
    im = bpy.data.images.load(name); a = np.empty(len(im.pixels), 'f'); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], -1)[::-1, :, :3]; bpy.data.images.remove(im); light = a @ np.array([.21, .72, .07], 'f'); a = a.min(2); w = a > .90
    c, h = cam.o, 36 / cam.c.lens; p = c.matrix_world.inverted() @ hero.eyes_at()
    if p.z < -.05:
        k = a.shape[1] / 1080; x, y, z = (540 + p.x / -p.z / h * 1920) * k, (960 - p.y / -p.z / h * 1920 + cam.c.shift_y * 1920) * k, 1.7 * hero.root.scale.x / -p.z / h * 1920 * k
        face = light[int(max(0, y - .15 * z)):int(max(1, y + .35 * z)), int(max(0, x - .3 * z)):int(max(1, x + .3 * z))]
        if face.size: lit = float(np.percentile(face, 75)); rep['say'].append(f'{t:.1f} s: the light parts of his face come out at {lit:.2f} (0 black, 1 white)')
        if face.size and lit < .12: rep['bad'].append(f'at {t:.1f} s his face is in the dark, {lit:.2f} where .2 to .4 is good: bring the main light round to the side he looks towards, or stand a warm bulb near his face')
    if w.mean() > .05: ys, xs = np.nonzero(w); k = 1080 / a.shape[1]; rep['bad'].append(f'at {t:.1f} s {w.mean() * 100:.0f} percent of the picture is burnt white, around x {np.median(xs) * k:.0f}, y {np.median(ys) * k:.0f}: darken that colour or turn the light away')


def chart(sc, cam, pose, ts):
    """where everything landed in the picture, by the line of code that made it"""
    tops = {}
    for x in kit.things:
        try:
            if x.line and not x.o.parent and x.o.name in sc.objects: tops.setdefault(x.line, []).append(x.o)
        except ReferenceError: pass      # was melted into something else
    seen, c, h = {}, cam.o, 36 / cam.c.lens
    for n, t in enumerate(ts):
        pose(t); inv = c.matrix_world.inverted()
        for line, os_ in tops.items():
            for o in os_[:40]:
                q = [inv @ m.matrix_world @ V(b) for m in (o, *o.children_recursive) if m.type in ('MESH', 'CURVE', 'FONT') and not m.hide_render for b in m.bound_box]; q = [p for p in q if p.z < -.05]
                if not q: continue
                xs, ys = [540 + p.x / -p.z / h * 1920 for p in q], [960 - p.y / -p.z / h * 1920 + cam.c.shift_y * 1920 for p in q]; a, b, e, f = max(-400, min(xs)), min(1480, max(xs)), max(-400, min(ys)), min(2320, max(ys))
                if b < 0 or a > 1080 or f < 0 or e > 1920: continue
                area = (min(b, 1080) - max(a, 0)) * (min(f, 1920) - max(e, 0)); k = seen.setdefault(line, {}); old = k.get(n)
                if not old or area > old[0]: k[n] = (area, f'x {a:.0f} to {b:.0f}, y {e:.0f} to {f:.0f}')
    big = sorted(seen, key=lambda l: -max(v[0] for v in seen[l].values()))[:26]; when = ('start', 'middle', 'end')
    return [f'line {l}: ' + '; '.join(f'{when[n]} {v[1]}' for n, v in sorted(seen[l].items())) for l in sorted(big)], [l for l in sorted(tops) if l not in seen]


def expose(sc, pose, ts, mood):
    """meters the light like a camera would, so no set comes out too dark or washed out"""
    import numpy as np
    want = {'day': .33, 'evening': .26, 'night': .18}.get(mood, .28); r = sc.render; kit.develop(10, 16, 0, 8); r.image_settings.file_format = 'OPEN_EXR'; ims = []
    for n, t in enumerate(ts): pose(t); r.filepath = f'{D}/meter-{os.getpid()}-{n}.exr'; bpy.ops.render.render(write_still=True); ims.append(bpy.data.images.load(r.filepath))
    ev = 0; r.image_settings.file_format = 'PNG'; png = f'{D}/meter-{os.getpid()}.png'
    for _ in range(6):
        sc.view_settings.exposure = ev; got = []
        for im in ims: im.save_render(png, scene=sc); q = bpy.data.images.load(png); a = np.array(q.pixels[:]).reshape(-1, q.channels)[:, :3] @ (.21, .72, .07); got.append(.7 * a.mean() + .3 * np.percentile(a, 85) * .75); bpy.data.images.remove(q)
        if abs(float(np.mean(got)) - want) < .012: break
        ev = max(-5, min(5, ev + (want - float(np.mean(got))) * 5.5))
    for im in ims: os.remove(bpy.path.abspath(im.filepath))
    os.remove(png); return round(ev, 2)


tl = load('story.timeline.json'); L = tl['lines']; cut = [0] + [round((l['start'] - .12) * FPS) for l in L[1:]] + [math.ceil(tl['duration'] * FPS)]
if mode == 'check':
    i = int(args[2]) - 1; d = (cut[i + 1] - cut[i]) / FPS; rep = {'bad': [], 'say': []}; t0 = time.time()
    try:
        sc, hero, cam, pose, space = build(i, d); ts = [min(.4, d * .12), d * .5, d * .94]
        for t in [d * k for k in (.02, .25, .5, .75, .98)]:
            pose(t); s, b = look(sc, hero, cam, t); rep['say'].append(s); rep['bad'] += b
        away = [float(s.split('turned ')[1].split()[0]) for s in rep['say'] if 'turned ' in s]
        if sum(a > 65 for a in away) > 2: rep['bad'].append('we hardly see his face: it is turned more than 65 degrees from the lens in most of the scene')
        if space.get('tiny'): rep['bad'] = [b for b in rep['bad'] if 'feet' in b]
        fast = os.uname().sysname == 'Darwin'; print(f'MEASURED {time.time() - t0:.0f}s', rep['bad'], flush=True)
        if rep['bad'] and 'photo' not in args:      # the faults are known: correcting them comes first, a picture costs minutes on a small machine
            rep['chart'], rep['unseen'] = chart(sc, cam, pose, ts); rep['blind'] = True; raise StopIteration
        kit.still = True; rep['ev'] = expose(sc, pose, [d * .3, d * .8], space.get('mood', 'evening')); kit.develop(*((40, 20) if fast else (34, 14)), rep['ev'], 30)
        for n, t in enumerate(ts): pose(t); sc.render.filepath = f'{D}/scene-{i + 1}-{n}.png'; bpy.ops.render.render(write_still=True); burnt(rep, sc.render.filepath, t, hero, cam)
        rep['things'] = len(sc.objects); rep['chart'], rep['unseen'] = chart(sc, cam, pose, ts)
    except StopIteration: pass
    except Exception as e:
        rep['error'] = f'{type(e).__name__}: {e}'; rows = [f for f in traceback.extract_tb(e.__traceback__) if f.filename.endswith('.py') and f.filename.split('/')[-1].startswith(('scene-', 'hero'))]
        if rows: rep['error'] += f' (line {rows[-1].lineno} of {rows[-1].filename.split("/")[-1]})'
    rep['seconds'] = round(time.time() - t0, 1); json.dump(rep, open(f'{D}/scene-{i + 1}.report.json', 'w'), indent=1); print('REPORT', json.dumps(rep))
else:
    part, parts, out = int(args[2]), int(args[3]), args[4]; os.makedirs(out, exist_ok=True); scale, samples = (int(x) for x in (args[5:7] or (100, 24)))
    for i in range(len(L)):
        mine = [f for f in range(cut[i], cut[i + 1]) if f % parts == part and not os.path.exists(f'{out}/{f:05}.png')]
        if not mine: continue
        sc, hero, cam, pose, _ = build(i, (cut[i + 1] - cut[i]) / FPS); kit.develop(scale, samples, ev=load(f'scene-{i + 1}.report.json')['ev'], most=240)
        for f in mine:
            pose((f - cut[i]) / FPS); sc.render.filepath = os.path.abspath(f'{out}/{f:05}.png'); q = time.time(); bpy.ops.render.render(write_still=True); print(f'FRAME {f} {time.time() - q:.1f}s', flush=True)
