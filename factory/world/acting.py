# How the monkeys act: expressions, springy moves, blinks, and the paper props they use.
from toon import *
INK, GREEN, REDP, ORNG = (.05, .045, .04), (.03, .34, .12), (.78, .04, .03), (.80, .22, .02)


# ---------- acting ----------
def back(x, s=1.5):
    """Out fast, a little too far, and settle: how a cartoon arrives."""
    x = max(0, min(1, x)); y = x - 1
    return 1 + (s + 1) * y ** 3 + s * y * y


def lerp(a, b, k):
    if isinstance(a, dict): return {n: lerp(a.get(n, b[n] if n in b else 0), b.get(n, a.get(n, 0)), k) for n in {**a, **b}}
    if isinstance(a, (tuple, list)): return tuple(lerp(x, y, k) for x, y in zip(a, b))
    if isinstance(a, str): return b if k > .3 else a
    return a + (b - a) * k


def track(t, first, *keys):
    """keys: (time, value, duration, overshoot). Each one starts from wherever the last has got to."""
    v = first
    for k in keys:
        if t < k[0]: break
        v = lerp(v, k[1], back((t - k[0]) / (k[2] if len(k) > 2 else .22), k[3] if len(k) > 3 else 1.3))
    return v


F = {**FACES,
     'wait':  dict(w=.030, h=.003, smile=.000, brow=.010, tilt=.06, lid=.18, low=.0, gaze=(0, -.55)),
     'huh':   dict(w=.022, h=.012, smile=-.004, brow=.026, tilt=.16, lid=.06, low=.0, gaze=(0, 0)),
     'proud': dict(w=.050, h=.003, smile=.024, brow=.014, tilt=.04, lid=.26, low=.22, gaze=(0, 0)),
     'beam':  dict(w=.058, h=.040, smile=.024, brow=.024, tilt=.12, lid=.04, low=.24, gaze=(0, 0)),
     'stern': dict(w=.034, h=.003, smile=-.012, brow=-.004, tilt=-.20, lid=.30, low=.08, gaze=(0, 0)),
     'talk':  dict(w=.040, h=.026, smile=-.004, brow=-.002, tilt=-.16, lid=.22, low=.04, gaze=(0, 0)),
     'angry': dict(w=.040, h=.020, smile=-.018, brow=-.010, tilt=-.34, lid=.26, low=.16, gaze=(0, 0)),
     'sad':   dict(w=.032, h=.003, smile=-.020, brow=.018, tilt=.36, lid=.30, low=.0, gaze=(0, -.45)),
     'sleepy': dict(w=.026, h=.010, smile=.000, brow=.012, tilt=.10, lid=.52, low=.06, gaze=(0, -.35)),
     'wink':  dict(w=.050, h=.003, smile=.028, brow=.014, tilt=.04, lid=.26, low=.22, gaze=(0, 0), wink=1),
     'caught': dict(w=.046, h=.012, smile=-.002, brow=.034, tilt=.32, lid=-.2, low=-.05, gaze=(0, 0), pupil=.7)}


def f(name, **kw): return {'pupil': 1, 'wink': 0, **F[name], **kw}


def blink(face, t, *at):
    k = max([0] + [1 - abs(t - x) / .085 for x in at if abs(t - x) < .085])
    return {**face, 'lid': face['lid'] + (.64 - face['lid']) * k, 'low': face['low'] + (.37 - face['low']) * k}


# ---------- props ----------
def card(lines, w, h, size=.062, thick=False):
    r = paper(lines, w, h, None, size); r.scale = (0, 0, 0)
    return r


def put(ob, loc, rot=(0, 0, 0), k=1):
    ob.location, ob.rotation_euler = loc, rot
    ob.scale = (max(k, 0),) * 3 if k > .001 else (0, 0, 0)


def stamp(word, size, col, parent, loc, tilt=.16):
    """A rubber stamp mark: a word in a box, a hair above the paper."""
    r = empty('stamp', loc, parent); r.rotation_euler = (0, tilt, 0)
    m = plain('st%s' % (col,), col, .7)
    t = text(word, size, m, r, (0, 0, -size * .37), FONT, extrude=.00005); t.rotation_euler = (math.pi / 2, 0, 0); t.visible_shadow = False
    bpy.context.view_layer.update()
    w, h, b = max(c[0] for c in t.bound_box) + size * .24, size * .66, size * .075
    for sz, lo in (((2 * w, .0002, b), (0, 0, h)), ((2 * w, .0002, b), (0, 0, -h)), ((b, .0002, 2 * h + b), (w, 0, 0)), ((b, .0002, 2 * h + b), (-w, 0, 0))):
        o = box(sz, lo, m, r, bevel=0); o.visible_shadow = False
    r.scale = (0, 0, 0)
    return r


def slam(ob, t, t0):
    x = (t - t0) / .12
    ob.scale = (0, 0, 0) if x < 0 else (lerp(2.1, 1, min(1, x) ** 2),) * 3


def plane(word='PAID'):
    """The reply, folded into a paper plane."""
    r = empty('plane'); bm = bmesh.new()
    n, a, b, c, d = (bm.verts.new(v) for v in ((-.13, 0, 0), (.10, -.085, .018), (.10, -.012, .012), (.10, 0, -.045), (.10, .012, .012)))
    e = bm.verts.new((.10, .085, .018))
    for q in ((n, a, b), (n, b, c), (n, c, d), (n, d, e)): bm.faces.new(q)
    o = mesh_ob('plane', bm, plain('paper', (.90, .87, .79), .85), r); so = o.modifiers.new('so', 'SOLIDIFY'); so.thickness = .0015
    t = text(word, .036, plain('pi%s' % (GREEN,), GREEN, .7), r, (.045, -.050, .0165), FONT, extrude=.00005); t.rotation_euler = (.22, 0, 0)
    r.scale = (0, 0, 0)
    return r


