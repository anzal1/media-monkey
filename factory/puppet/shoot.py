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


def feet(sc, hero, t):
    """how far his feet are above what is under them, and what that is"""
    sit = kit.key(t, hero.k['sit']) if 'sit' in hero.k else 0; f = hero.root.location + V((0, 0, .30 * sit * hero.root.scale.z)); held = {id(y) for q in hero.held for y in (q[0].o, *q[0].o.children_recursive)}
    o, z = ray(sc, f + V((0, 0, .5)), f - V((0, 0, 60)), lambda o: own(o, hero) or id(o) in held or o.hide_render); return z - .5, o
def where(hero, cam):
    """his eyes in the picture (1080 by 1920), how wide his head is there, and how far away"""
    p = cam.o.matrix_world.inverted() @ hero.eyes_at(); h = 36 / cam.c.lens; z = -p.z
    return (540 + (p.x / z / h - cam.c.shift_x) * 1920, 960 - (p.y / z / h - cam.c.shift_y) * 1920, 1.7 * hero.root.scale.x / z / h * 1920, z) if z > .05 else None
over = lambda e: e if e > 800 else 30 * math.log1p(math.exp(e / 30))      # 0 below the edge, e beyond it, and no corner between
def reframe(hero, cam, move=True):
    """the camera operator: slides the picture so his whole head stays in it, and keeps him sharp. Says how far it has to slide"""
    cam.c.shift_x, cam.c.shift_y = 0, -.065; w = where(hero, cam)
    if not w: return 9e9
    x, y, size, z = w; m = min(540, .40 * size + 24); dx, dy = over(m - x) - over(x - 1080 + m), over(210 - y) - over(y - 1290)
    if move: cam.c.shift_x -= dx / 1920; cam.c.shift_y += dy / 1920
    f = cam.c.dof.focus_distance; most = 7 * z / max(.002, cam.blur) / 1920; g = max(z - most, min(z + most, f))
    if g != f: cam.c.dof.aperture_fstop *= f / g; cam.c.dof.focus_distance = g
    return max(abs(dx), abs(dy))
class Fill:
    """a reflector held near his face, as on any film set. It lights him and nothing else"""
    def __init__(s, sc, hero):
        l = bpy.data.lights.new('fill', 'AREA'); l.size = 1.6; l.color = (1, .86, .70); l.use_shadow = False; s.l, s.keys = l, []; s.o = bpy.data.objects.new('fill', l); sc.collection.objects.link(s.o)
        c = bpy.data.collections.new('hero'); s.o.light_linking.receiver_collection = c
        for o in (hero.root, *hero.root.children_recursive):
            if o.type != 'EMPTY': c.objects.link(o)
    def pose(s, t, hero, cam):
        k = s.keys; s.l.energy = 0 if not k else 60 * float(np.interp(t, [a for a, _ in k], [b for _, b in k])); s.o.hide_render = not s.l.energy
        e = hero.eyes_at(); f = hero.neck.matrix_world.to_quaternion() @ V((0, -1, 0)); n = (f + (cam.o.location - e).normalized() * .8 + V((0, 0, .35))).normalized(); s.o.location = e + n * 2.6 * hero.root.scale.x; s.o.rotation_euler = (-n).to_track_quat('-Z', 'Y').to_euler()


def build(i, d, fill=()):
    sc = kit.reset(); space = {'__builtins__': BUILTINS, 'pi': math.pi, 'sin': math.sin, 'cos': math.cos, 'rnd': random.Random(i + 1), 'd': d, 'Monkey': monkey.Monkey, 'scarf': monkey.scarf, 'beanie': monkey.beanie, **{k: getattr(kit, k) for k in NAMES}}
    run('hero.py', space); hero = space['hero'] = monkey.Monkey(tuft=space.get('tuft', True)); space['dress'](hero); run(f'scene-{i + 1}.py', space); cam = space.get('camera')
    if not isinstance(cam, kit.Lens): raise Wrong('the scene sets no camera')
    if not sc.world: raise Wrong('the scene has no sky()')
    if len(sc.objects) > 14000: raise Wrong(f'{len(sc.objects)} things is too many, stay under 14000')
    for x in kit.things:      # what was only made to be copied is not left standing in the middle of the set, where he is
        if x.stamp and not x.k and not x.held and not x.o.parent and x.o.location.length < 1e-4:
            for o in (x.o, *x.o.children_recursive): o.hide_render = True
    lift, slide = [0.], [True]; lamp = Fill(sc, hero); lamp.keys = list(fill); space['fill'] = lamp
    def pose(t):
        two = int(t * 12 + 1e-6) / 12; kit.move_flurries(two); cam.pose(t, V((0, -1, 2.5)))
        for x in kit.things:
            if x.k and not x.held: x.pose(two)
        bpy.context.view_layer.update()
        for a in kit.actors: a.pose(t, cam.o.location.copy())
        hero.root.location.z += lift[0]
        for x in kit.things:
            if x.held and ('size' in x.k or 'show' in x.k): x.pose(two)
        for l in kit.lights: l.pose(two)
        bpy.context.view_layer.update(); cam.pose(t, hero.eyes_at()); bpy.context.view_layer.update(); reframe(hero, cam, slide[0]); lamp.pose(t, hero, cam); bpy.context.view_layer.update()
    # small slips are put right here, the same way on every machine: feet a little in or over the floor, his head partly out of the picture
    far, off = [], []
    for k in (.02, .25, .5, .75, .98): pose(d * k); z, o = feet(sc, hero, d * k); off.append(z if o else 99); far.append(reframe(hero, cam, False))
    if max(off) - min(off) < .1 and .06 < abs(sum(off) / 5) < .8: lift[0] = -sum(off) / 5
    slide[0] = max(far) < 460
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
    bad, c = [], cam.o; eye = hero.eyes_at(); w = where(hero, cam); h = 36 / cam.c.lens
    if not w: return f'{t:.1f} s: the monkey is behind the camera', ['the monkey is behind the camera']
    x, y, size, far = w
    say = f'{t:.1f} s: his head is {size:.0f} px tall with the eyes at ({x:.0f}, {y:.0f})'
    f = hero.neck.matrix_world.to_quaternion() @ V((0, -1, 0)); away = math.degrees(f.angle(c.location - eye)); say += f', his face turned {away:.0f} degrees from the lens'
    if not (60 < x < 1020 and 120 < y < 1380): bad.append(f'at {t:.1f} s his face is out of the picture or under the captions, at ({x:.0f}, {y:.0f})')
    elif x - .36 * size < 0 or x + .36 * size > 1080: bad.append(f'at {t:.1f} s part of his head is cut off at the {"left" if x < 540 else "right"} edge: his eyes are at x {x:.0f} and his head is {size:.0f} wide')
    soft = c.data.dof.focus_distance; soft = cam.blur * abs(far - soft) / far * 1920
    say += f', out of focus by {soft:.0f} px'
    if soft > 15: bad.append(f'at {t:.1f} s he is out of focus by {soft:.0f} px: keep the focus on him')
    near = n = 0; m = c.matrix_world
    for u in range(8):
        for v in range(14):
            q = m @ V(((((u + .5) / 8 - .5) * 1080 / 1920 + cam.c.shift_x) * h * far, (.5 - (v + .5) / 14 + cam.c.shift_y) * h * far, -far)); o, z = ray(sc, c.location, q, clear); n += 1
            if o and not own(o, hero) and not o.name.startswith('ground') and z < .6 * (q - c.location).length: near += 1
    if near > .3 * n: bad.append(f'at {t:.1f} s things very close to the lens cover {near * 100 // n} percent of the picture: one edge only, at most 20 percent')
    turn = c.matrix_world.to_quaternion(); k = hero.root.scale.x; hits = [o for a in (-.4, 0, .4) for b in (-.45, -.1, .15) for o in [ray(sc, c.location, eye + turn @ V((a * k, b * k, 0)), lambda o: own(o, hero) or clear(o))[0]] if o]
    if len(hits) > 3: o = max(hits, key=hits.count); bad.append(f'at {t:.1f} s his face is hidden behind a {o.name.split(".")[0]} ({o.data.materials[0].name.split(".")[0] if getattr(o.data, "materials", None) and o.data.materials and o.data.materials[0] else "plain"})')
    hat = lambda o: any(o == q or o in q.children_recursive[:] for q in hero.worn) and not clear(o); m = hero.neck.matrix_world; e = [m @ (m.inverted() @ eye + V((a, -.02, b))) for a in (-.36, -.26, .26, .36) for b in (-.06, .08)]
    if sum(ray(sc, c.location, q, lambda o: not hat(o))[0] is not None for q in e) > 6: bad.append(f'at {t:.1f} s what he wears on his head hides his eyes from the lens: have him look higher, tilt his head less, or lower the camera')
    fwd = c.matrix_world.to_quaternion() @ V((0, 0, -1)); o, z = ray(sc, c.location, c.location + fwd * 400, lambda o: clear(o) or o.type != 'MESH')
    if o and not own(o, hero) and z < .12 * far: bad.append(f'at {t:.1f} s the camera is jammed against a {o.name.split(".")[0]}')
    z, o = feet(sc, hero, t); say += f', feet {z:.2f} above {"nothing" if not o else "a " + o.name.split(".")[0]}'
    if not o or abs(z) > .16: bad.append(f'at {t:.1f} s his feet are {"over nothing" if not o else f"{z:+.2f} from the {o.name.split(chr(46))[0]} under them"}')
    return say, bad


def crop(w, k): x, y, z = (v * k for v in w[:3]); return slice(int(max(0, y - .15 * z)), int(max(1, y + .35 * z))), slice(int(max(0, x - .3 * z)), int(max(1, x + .3 * z)))
def burnt(rep, name, t, hero, cam):
    im = bpy.data.images.load(name); a = np.empty(len(im.pixels), 'f'); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], -1)[::-1, :, :3]; bpy.data.images.remove(im); light = a @ np.array([.21, .72, .07], 'f'); a = a.min(2); white = a > .90
    w = where(hero, cam)
    if w:
        face = light[crop(w, a.shape[1] / 1080)]
        if face.size: lit = float(np.percentile(face, 75)); rep['say'].append(f'{t:.1f} s: the light parts of his face come out at {lit:.2f} (0 black, 1 white)')
        if face.size and lit < .12: rep['bad'].append(f'at {t:.1f} s his face is in the dark, {lit:.2f} where .2 to .4 is good: bring the main light round to the side he looks towards, or stand a warm bulb near his face')
    if white.mean() > .05: ys, xs = np.nonzero(white); k = 1080 / a.shape[1]; rep['bad'].append(f'at {t:.1f} s {white.mean() * 100:.0f} percent of the picture is burnt white, around x {np.median(xs) * k:.0f}, y {np.median(ys) * k:.0f}: darken that colour or turn the light away')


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
                xs, ys = [540 + (p.x / -p.z / h - cam.c.shift_x) * 1920 for p in q], [960 - p.y / -p.z / h * 1920 + cam.c.shift_y * 1920 for p in q]; a, b, e, f = max(-400, min(xs)), min(1480, max(xs)), max(-400, min(ys)), min(2320, max(ys))
                if b < 0 or a > 1080 or f < 0 or e > 1920: continue
                area = (min(b, 1080) - max(a, 0)) * (min(f, 1920) - max(e, 0)); k = seen.setdefault(line, {}); old = k.get(n)
                if not old or area > old[0]: k[n] = (area, f'x {a:.0f} to {b:.0f}, y {e:.0f} to {f:.0f}')
    big = sorted(seen, key=lambda l: -max(v[0] for v in seen[l].values()))[:26]; when = ('start', 'middle', 'end')
    return [f'line {l}: ' + '; '.join(f'{when[n]} {v[1]}' for n, v in sorted(seen[l].items())) for l in sorted(big)], [l for l in sorted(tops) if l not in seen]


def expose(sc, pose, ts, mood, hero, cam, fill):
    """meters the light like a camera would, so no set comes out too dark or washed out. When his face is darker than it should be, says how strong the reflector must be at each moment"""
    want = {'day': .33, 'evening': .26, 'night': .18}.get(mood, .28); r = sc.render; kit.develop(10, 16, 0, 8); png = f'{D}/meter-{os.getpid()}.png'; exr = png[:-3] + 'exr'; LUM = np.array((.21, .72, .07), 'f')
    def take(t):
        pose(t); r.image_settings.file_format = 'OPEN_EXR'; r.filepath = exr; bpy.ops.render.render(write_still=True); r.image_settings.file_format = 'PNG'; im = bpy.data.images.load(exr); a = np.empty(len(im.pixels), 'f'); im.pixels.foreach_get(a); return im, a, where(hero, cam)
    def seen(im, a):
        im.pixels.foreach_set(a); im.update(); im.save_render(png, scene=sc); q = bpy.data.images.load(png); b = np.empty(len(q.pixels), 'f'); q.pixels.foreach_get(b); b = (b.reshape(q.size[1], q.size[0], -1)[::-1, :, :3] @ LUM); bpy.data.images.remove(q); return b
    shots = [take(t) for t in ts]; ev = 0
    for _ in range(6):
        sc.view_settings.exposure = ev; got = [.7 * b.mean() + .3 * np.percentile(b, 85) * .75 for b in (seen(im, a) for im, a, _ in shots)]
        if abs(float(np.mean(got)) - want) < .012: break
        ev = max(-5, min(5, ev + (want - float(np.mean(got))) * 5.5))
    face = lambda im, a, w: float(np.percentile(seen(im, a)[crop(w, .1)], 75)); good = .19 if mood == 'night' else .23; keys = []
    dark = [w and face(im, a, w) < good for im, a, w in shots]
    if any(dark):
        sc.view_settings.exposure = 0; fill.keys = [(0, 1)]
        for t, (im, a, w), no in zip(ts, shots, dark):
            k = 0
            if no:
                _, b, _ = take(t); b = np.maximum(b - a, 0); lo, hi = 0., 12.; sc.view_settings.exposure = ev
                for _ in range(9): k = (lo + hi) / 2; lo, hi = (k, hi) if face(im, a + k * b, w) < good else (lo, k)
                sc.view_settings.exposure = 0
            keys.append((round(t, 3), round(k, 3)))
    fill.keys = keys; os.remove(exr); os.remove(png); return round(ev, 2), keys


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
        kit.still = True; rep['ev'], rep['fill'] = expose(sc, pose, ts, space.get('mood', 'evening'), hero, cam, space['fill']); kit.develop(*((40, 20) if fast else (34, 14)), rep['ev'], 30)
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
        rep = load(f'scene-{i + 1}.report.json'); sc, hero, cam, pose, _ = build(i, (cut[i + 1] - cut[i]) / FPS, rep.get('fill') or ()); kit.develop(scale, samples, ev=rep['ev'], most=240)
        for f in mine:
            pose((f - cut[i]) / FPS); sc.render.filepath = os.path.abspath(f'{out}/{f:05}.png'); q = time.time(); bpy.ops.render.render(write_still=True); print(f'FRAME {f} {time.time() - q:.1f}s', flush=True)
