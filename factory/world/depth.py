# Depth around the counter: things close to the lens, a long room behind, dust in between, and a camera
# that circles so near and far slide against each other. Near pieces are hung in the frame of each shot's
# own camera and turned to face it, so they always dress the edges and never cover a face.
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from kit import link, empty, plain, glow, metal, mesh_ob, box, ball, tube
from rooms import area, ease
FAR = 2.3    # how much further back the end wall stands


def lengthen(back, room, q):
    """Push the wall back and run the same shelves down both sides to a lit window."""
    for o in back: o.location.y += FAR
    bays = [o for o in back if max(o.dimensions) < 6]
    for side in (-1, 1):
        e = empty('bay', (side * -1.30, 3.75, 0))   # the shelf fronts end up about .95 from the middle
        e.rotation_euler = (0, 0, math.pi / 2 if side < 0 else -math.pi / 2)
        for o in bays:
            c = o.copy(); bpy.context.scene.collection.objects.link(c); c.location.y -= FAR; c.parent = e
    box((.1, 9, 4), (2.6, 2, 1.2), bpy.data.materials['wall'], bevel=0)
    trim = plain('beam', tuple(x * .55 for x in q['panel']), .6)
    for y in (1.35, 2.3, 3.25, 4.1): box((2.6, .13, .13), (0, y, 1.86), trim, bevel=.02)
    cold = room == 'servers'
    y = 2.0 + FAR
    box((1.02, .06, 1.92), (0, y - .02, .72), trim, bevel=.02); 
    for k in range(48):     # the light outside: deep at the top, warm at the foot
        c = [a + (b - a) * (k / 47) ** 1.4 for a, b in (zip((.95, .50, .22), (.05, .13, .42)) if cold else zip((1, .78, .46), (.95, .40, .20)))]
        box((.88, .04, .0375), (0, y - .06, -.151 + k * .03708), glow('pane%d' % k, tuple(c), 1.7), bevel=0)
    for x in (-.15, .15): box((.030, .05, 1.78), (x, y - .09, .72), trim, bevel=0)
    for z in (.13, .72, 1.31): box((.88, .05, .030), (0, y - .09, z), trim, bevel=0)
    area((0, y - .3, 1.0), (0, 0, .5), .9, 46, (.45, .75, 1) if cold else (1, .76, .48), 'window', sizey=1.6)
    for i, (x, yy, z) in enumerate(((-.62, 2.2, 1.30), (.58, 2.9, 1.42), (-.40, 3.6, 1.36))):
        ball(.060, (x, yy, z), glow('lampw', (1, .72, .40), 14), seg=20); tube([(x, yy, z + .05), (x, yy, 2.4)], .006, trim)


def _leaf(L, w, mat, parent, bend, rot):
    bm = bmesh.new(); n, rows = 12, []
    for i in range(n + 1):
        k = i / n; hw = w * math.sin(math.pi * min(1, k * .97 + .03)) ** .75 * (1 - .35 * k)
        z, y = L * k * (1 - .22 * bend * k), -L * bend * k * k * .6
        rows.append([bm.verts.new((x * hw, y + abs(x) * hw * .28, z)) for x in (-1, -.5, 0, .5, 1)])
    for a, b in zip(rows, rows[1:]):
        for j in range(4): bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
    o = mesh_ob('leaf', bm, mat, parent, smooth=True); o.rotation_euler = rot; return o


def sprig(seed):
    """Leaves growing up from below the frame. Every room has a plant, monkeys would see to that."""
    r = random.Random(seed); e = empty('sprig')
    for i in range(8):
        a = -.95 + i * .27 + r.uniform(-.1, .1); L = r.uniform(.17, .28); g = r.choice([(.018, .075, .035), (.030, .11, .045), (.012, .055, .040)])
        _leaf(L, L * .17, plain('leaf%s' % (g,), g, .42, coat=.35), e, r.uniform(.2, .8), (r.uniform(-.2, .3), a, r.uniform(-.5, .5)))
    return e


def hanging(room, seed):
    """Coming down from above the frame: a vine, or loops of cable."""
    r = random.Random(seed); e = empty('hanging')
    for i in range(2):
        x, L = -.05 + i * .065, r.uniform(.10, .24)
        if room == 'servers':
            col = r.choice([(.16, .045, .012), (.014, .018, .028), (.012, .045, .080)])
            tube([(x, 0, .70), (x, 0, .12), (x + .01, 0, -L * .6), (x + .045, .01, -L), (x + .09, 0, -L * .55), (x + .10, 0, .12), (x + .10, 0, .70)], .0080, plain('cable%s' % (col,), col, .45, coat=.4), e)
        else:
            g = (.018, .075, .035); m = plain('leaf%s' % (g,), g, .42, coat=.35)
            tube([(x, 0, .70), (x, 0, .12), (x + .012, 0, -L * .4), (x - .006, 0, -L)], .0032, m, e)
            for k in range(6):
                l = _leaf(r.uniform(.045, .075), .016, m, e, .5, (r.uniform(-.3, .3), math.pi + (1 if k % 2 else -1) * r.uniform(.5, 1.1), 0)); l.location = (x, 0, .06 - (L + .06) * k / 6)
    return e


class Depth:
    def __init__(self, room, shots, seed):
        self.shots, r = shots, random.Random(seed)
        self.low = [sprig(seed + i) for i in range(3)]; self.high = [hanging(room, seed + 9 + i) for i in range(2)]
        m = glow('mote', (1, .82, .55) if room != 'servers' else (.62, .84, 1), 1.3)
        self.motes = [(ball(r.uniform(.0012, .0030), (0, 0, 0), m, seg=8), r.uniform(-.55, .55), r.uniform(.45, 2.2), r.uniform(.05, 1.1), r.uniform(0, 6)) for _ in range(26)]
        for o, *_ in self.motes: o.visible_shadow = False
        self.cam = bpy.context.scene.camera; self.cam.data.shift_y = -.088   # leaves the band under the counter's edge for the words
        self.flip, k = [], 1
        for s in shots:
            self.flip.append(k)
            if any(b.get('face') == 'horror' for b in s['beats']): k = -k     # the shock turns the room round

    def angle(self, s, t):
        """How far round the counter the camera is: one slow sweep a shot."""
        T = max(.5, s['t1'] - s['t0']); k = (t - s['t0']) / T; k = .55 * k + .45 * ease(k, 0, 1)
        return self.flip[s['i']] * (.15 if s['frame'] == 'both' else .20) * (2 * k - 1)

    def place(self, s, t, pos, at, focus, lens, z):
        """Base camera in, circling camera out. z is the push, 0 to 1."""
        pos, at = Vector(pos), Vector(at); d = pos - at; a = self.angle(s, t); u = t - s['t0']
        g = 1.13 - .05 * u / max(.5, s['t1'] - s['t0']) - .10 * z + (.26 * (1 - ease(u, 0, .80)) if s['i'] == 0 else 0)
        n = Matrix.Rotation(a, 3, 'Z') @ d * g; n.z += .012 * math.sin(t * 1.3); n.x += .008 * math.sin(t * .9 + 1)
        return at + n, at, focus + d.length * (g - 1), lens - 5 * z

    def dress(self, s, t, view):
        """Hang the near pieces at the edges of this shot's middle view, then let the camera slide past them."""
        r = random.Random(s['i'] * 7 + 3)
        def frame(q):
            pos, at, _, lens = view(q); f = (at - pos).normalized(); right = f.cross(Vector((0, 0, 1))).normalized(); up = right.cross(f); hy = 18 / lens
            return Matrix((right, f, up)).transposed(), lambda x, y, d: pos + d * (f + x * hy * .5625 * right + y * hy * up)
        (_, mid), (R, now) = frame((s['t0'] + s['t1']) / 2), frame(t); R = R.to_euler()
        side = r.choice((-1, 1))
        # corners only: (piece, across, up, how far from the lens, size)
        spots = [(self.low[0], -1.22, -1.22, .60, .95), (self.low[1], 1.30, -1.20, .74, 1.1), (self.low[2], side * .92, -1.52, .50, .9),
                 (self.high[0], side * 1.05, 1.16, .70, .9), (self.high[1], -side * 1.20, 1.10, .92, 1.0)]
        for o, x, y, dist, size in spots:   # they half follow the lens: true parallax this close would carry them right across a face
            y -= .176; p = now(x, y, dist).lerp(mid(x, y, dist), .30)
            o.location, o.rotation_euler, o.scale = p, R, (size,) * 3
            o.rotation_euler.rotate_axis('Y', .05 * math.sin(t * 1.4 + x * 3))
        for o, x, y, h, ph in self.motes:
            o.location = (x + .05 * math.sin(t * .5 + ph), y + .04 * math.sin(t * .37 + ph * 2), (h + t * .022 + ph) % 1.15)
