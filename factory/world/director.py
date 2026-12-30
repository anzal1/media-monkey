# director.py: plays any story written in the format plan.py checks. Faces, gestures, props and
# camera all come from the story's data, on the clock of its recorded voice.
import json, math, os, random
from acting import *
import plan as P
from depth import Depth

HERE = os.path.dirname(os.path.abspath(__file__))
COLS = {'ink': INK, 'red': REDP, 'green': GREEN, 'orange': ORNG}
OUTFITS = {'red': (.42, .07, .04), 'teal': (.03, .22, .21), 'mustard': (.55, .27, .03), 'plum': (.17, .04, .13)}
TOP = -.055   # the counter


# ---------- things that can land on the counter, about a hand high ----------
def thing(kind, label=''):
    r = empty('thing-' + kind)
    if kind == 'box':
        c = plain('carton', (.50, .29, .13), .75)
        box((.105, .085, .085), (0, 0, .0425), c, r, bevel=.006); box((.024, .087, .087), (0, 0, .0425), plain('tape', (.80, .62, .36), .4), r, bevel=.002)
    elif kind == 'coin': lathe([(0, 0), (.040, 0), (.043, .004), (.043, .012), (.040, .016), (.034, .013), (0, .013)], metal('brass', .22), r, seg=48)
    elif kind == 'jar':
        lathe([(0, 0), (.036, 0), (.040, .008), (.040, .070), (.030, .082), (0, .082)], plain('jam', (.62, .07, .03), .12, coat=1), r, seg=40)
        lathe([(0, .080), (.033, .080), (.033, .098), (0, .098)], metal('brass', .3), r, seg=40)
    elif kind == 'book':
        col = (.05, .20, .20)
        box((.120, .085, .006), (0, 0, .003), plain('cover', col, .5), r, bevel=.002); box((.112, .080, .022), (.003, 0, .017), plain('leaf', (.85, .80, .68), .8), r, bevel=.002); box((.120, .085, .006), (0, 0, .031), plain('cover', col, .5), r, bevel=.002)
    elif kind == 'key':
        m = metal('brass', .22)
        tube([(.026 * math.cos(a / 16 * 2 * math.pi) - .045, 0, .048 + .026 * math.sin(a / 16 * 2 * math.pi)) for a in range(18)], .0075, m, r)
        tube([(-.020, 0, .048), (.075, 0, .048)], .0075, m, r)
        for x in (.045, .068): box((.012, .010, .026), (x, 0, .034), m, r, bevel=.002)
    elif kind == 'lock':
        m = metal('brass', .28)
        box((.092, .042, .070), (0, 0, .035), m, r, bevel=.012)
        tube([(-.028, 0, .062), (-.028, 0, .095)] + [(-.028 * math.cos(a / 10 * math.pi), 0, .095 + .028 * math.sin(a / 10 * math.pi)) for a in range(1, 10)] + [(.028, 0, .095), (.028, 0, .062)], .0085, plain('steel', (.55, .57, .60), .25, coat=.6), r)
        ball(.010, (0, -.021, .040), plain('ink', (.006, .005, .005), .25), r, (1, .3, 1), seg=20); box((.007, .004, .020), (0, -.021, .028), plain('ink', (.006, .005, .005), .25), r, bevel=0)
    elif kind == 'bulb':
        ball(.036, (0, 0, .070), glow('bulbg', (1, .74, .34), 5), r, (1, 1, 1.05), seg=36); lathe([(0, 0), (.015, .002), (.018, .008), (.018, .034), (.022, .040)], metal('brass', .35), r, seg=32)
    elif kind == 'bell':
        lathe([(0, .062), (.012, .061), (.034, .046), (.046, .018), (.052, .010), (.050, .006), (0, .006)], metal('brass', .16), r, seg=48); ball(.009, (0, 0, .068), metal('brass', .16), r, seg=20); lathe([(0, 0), (.050, 0), (.050, .007), (0, .007)], plain('ink', (.006, .005, .005), .25), r, seg=48)
    elif kind == 'clock':
        d = lathe([(0, 0), (.050, 0), (.056, .006), (.056, .026), (.050, .030), (.047, .024), (0, .024)], metal('brass', .25), r, (0, .012, .060), seg=48); d.rotation_euler = (math.pi / 2, 0, 0)
        f_ = lathe([(0, 0), (.047, 0)], plain('dial', (.92, .88, .78), .5), r, (0, -.0125, .060), seg=48); f_.rotation_euler = (math.pi / 2, 0, 0)
        k = plain('ink', (.006, .005, .005), .25)
        for a, n in ((.0, .034), (1.15, .024)): tube([(0, -.014, .060), (n * math.sin(a), -.014, .060 + n * math.cos(a))], .0030, k, r)
        for sx in (-1, 1): ball(.016, (sx * .034, 0, .118), metal('brass', .25), r, (1, 1, .8), seg=24); tube([(sx * .030, 0, .016), (sx * .040, 0, 0)], .005, metal('brass', .25), r)
    elif kind == 'cup':
        c = plain('china', (.88, .83, .72), .15, coat=1)
        lathe([(0, .004), (.024, .004), (.030, .012), (.042, .066), (.039, .066), (.026, .012), (0, .010)], c, r, seg=48); lathe([(0, .056), (.0375, .056)], plain('coffee', (.09, .032, .012), .12, coat=1), r, seg=40)
        tube([(.038 + .022 * math.sin(a / 8 * math.pi), 0, .054 - .034 * a / 8) for a in range(9)], .0050, c, r)
    elif kind == 'phone':
        b = box((.072, .010, .135), (0, 0, .0675), plain('phone', (.02, .02, .025), .2, coat=1), r, bevel=.010); box((.063, .002, .120), (0, -.0052, .0675), glow('phoneg', (.35, .75, 1), 1.4), r, bevel=0); r.rotation_euler = (-.12, 0, 0)
    elif kind == 'letter':
        box((.115, .008, .076), (0, 0, .038), plain('env', (.90, .86, .76), .8), r, bevel=.003)
        tube([(-.056, -.0052, .074), (0, -.0062, .034), (.056, -.0052, .074)], .0014, plain('fold', (.52, .42, .30), .8), r); ball(.010, (0, -.005, .036), plain('wax', (.60, .04, .03), .3, coat=.6), r, (1, .4, 1), seg=20)
    elif kind == 'server':
        box((.125, .085, .110), (0, 0, .055), plain('rackt', (.05, .06, .08), .3, coat=.6), r, bevel=.008)
        for j in range(3):
            box((.108, .004, .024), (0, -.0425, .024 + j * .032), plain('unit', (.12, .145, .18), .3, coat=.4), r, bevel=.002)
            for k in range(3): ball(.0042, (-.040 + k * .014, -.046, .024 + j * .032), glow('ledg', (.25, 1, .55), 9) if (j + k) % 3 else glow('ledo', (1, .45, .12), 9), r, seg=10)
    if label:
        w = {'box': .052, 'server': .110}.get(kind, .046); m = plain('pi%s' % (INK,), INK, .7)
        if kind in ('box', 'server'):
            y = -.0432 if kind == 'box' else -.0432; box((.096, .002, .044), (0, y, .048), plain('paper', (.90, .87, .79), .85), r, bevel=0)
            z = min(.036, .086 / width(label)); t = text(label, z, m, r, (0, y - .0014, .048 - z * .36), FONT, extrude=.0001); t.rotation_euler = (math.pi / 2, 0, 0)
        else:   # a little tag standing in front
            box((.092, .002, .040), (0, -.060, .020), plain('paper', (.90, .87, .79), .85), r, bevel=0); z = min(.033, .082 / width(label)); t = text(label, z, m, r, (0, -.0614, .020 - z * .36), FONT, extrude=.0001); t.rotation_euler = (math.pi / 2, 0, 0)
    return r


SIZE = dict(box=(.112, .086), coin=(.090, .017), jar=(.086, .098), book=(.125, .034), key=(.135, .080), lock=(.100, .125), bulb=(.080, .108), bell=(.108, .076), clock=(.122, .134), cup=(.100, .068), phone=(.082, .134), letter=(.120, .077), server=(.132, .111))


def spots(kind, n, layout, cx, cy, wide, rnd):
    """Where each of n things comes to rest."""
    w, h = SIZE[kind]
    if layout == 'tower': return [(cx + rnd.uniform(-.006, .006), cy, TOP + i * h, rnd.uniform(-.18, .18)) for i in range(n)]
    if layout == 'row':
        g = min(w * 1.12, wide / max(1, n)); return [(cx + (i - (n - 1) / 2) * g, cy + rnd.uniform(-.008, .008), TOP, rnd.uniform(-.12, .12)) for i in range(n)]
    out, row, z = [], max(1, min(5, int(wide / (w * .98)))), TOP    # a heap: wide at the foot, narrowing
    while len(out) < n and row > 0:
        for i in range(row):
            if len(out) < n: out.append((cx + (i - (row - 1) / 2) * w * .98 + rnd.uniform(-.008, .008), cy + rnd.uniform(-.018, .018), z, rnd.uniform(-.25, .25)))
        z += h * .97; row -= 1
    return out


# ---------- where hands go ----------
def hands_for(do, sx, both, t0, holds):
    """Keys (time, position, duration, overshoot), hand shape and turn, for the free hand or both."""
    o = {'cheeks': ((sx * .175, -.110, .43), 'open', (0, -sx * .16, -sx * .9)), 'shrug': ((sx * .27, -.17, .235), 'open', (-.3, sx * .85, 0)),
         'wag': ((sx * .145, -.32, .40), 'point', (0, 0, 0)), 'think': ((sx * .055, -.232, .335), 'fist', (0, 0, -sx * .4)),
         'stop': ((sx * .135, -.37, .335), 'open', (0, 0, 0)), 'point': ((sx * .13, -.30, .30), 'point', (0, sx * 1.25, 0))}
    return o.get(do)


GAZE = {'camera': ((0, 0), (0, 0, 0)), 'down': ((0, -.70), (.20, 0, 0)), 'up': ((0, .60), (-.14, 0, 0)), 'left': ((-.75, 0), (.02, 0, -.24)), 'right': ((.75, 0), (.02, 0, .24))}


def width(word, _c={}):
    """How wide a word is at size 1."""
    if word not in _c:
        t = text(word, 1, None, None, (0, 0, 0), FONT, extrude=0); bpy.context.view_layer.update()
        _c[word] = 2 * max(c[0] for c in t.bound_box); d = t.data; bpy.data.objects.remove(t); bpy.data.curves.remove(d)
    return _c[word]


def play(slug):
    story = json.load(open(os.path.join(HERE, 'stories', slug + '.json'))); tl = json.load(open(os.path.join(HERE, 'stories', slug + '.timeline.json')))
    pl = P.resolve(story, tl); S = pl['shots']; rnd = random.Random(slug)
    shop(rnd.randrange(99), pl['room'], deep=True)
    ot = pl['other']
    kid = Actor(name='kid')
    other = Actor(name='other', hoodie=OUTFITS.get(ot.get('hoodie'), OUTFITS['red']), hair=(.16, .075, .030), strings=(.85, .72, .48), eye=(.10, .20, .08), glasses=ot.get('wears', 'glasses') == 'glasses',
                  phones=ot.get('wears') == 'headphones')
    cast = {'kid': kid, 'other': other}
    lamp = lantern(None, .62, power=1.6)
    sc = bpy.context.scene

    # every prop is made once, shown only in its own shot
    for s in S:
        s['show'] = []
        both = s['frame'] == 'both'
        for c in s['cards']:
            n = c['copies']; big = not both and n == 1
            w, h = (.330, .250) if big else (.225, .300) if not both else (.175, .230) if len(s['cards']) > 1 else (.215, .250)
            rows = len(c['lines']) + bool(c['stamp'])
            c['obs'] = []
            # each line gets a share of the height by importance, then shrinks until it fits across
            share = [1.7 if q.get('size') == 'big' else 1 for q in c['lines']] + [1.55] * bool(c['stamp']); unit = h * .86 / sum(share)
            tops = [h * .07 + unit * sum(share[:j]) for j in range(rows)]
            for _ in range(n):
                L = []
                for j, q in enumerate(c['lines']):
                    z = min(unit * share[j] * .92, w * .84 / width(q['text']), .125)
                    L.append((q['text'], tops[j] + unit * share[j] * .5 + z * .37, COLS[q.get('colour', 'ink')], z / .062))
                o = card(L, w, h); m = c['stamp'] and stamp(c['stamp']['text'], min(unit * 1.55 * .62, w * .78 / (width(c['stamp']['text']) + .24)), COLS[c['stamp'].get('colour', 'red')], o, (0, -.0130, -tops[-1] - unit * .84), .05)
                c['obs'].append((o, m)); s['show'].append(o)
            c['size'] = (w, h, big)
        for h_ in s['things']:
            j = s['things'].index(h_); two = len(s['things']) > 1
            wide = .52 if s['cards'] or both else .60
            if both: cx, cy = (-.02 if not s['machine'] else .06) + (j * 2 - 1) * .15 * two, -.52
            elif s['cards']: cx, cy = (j * 2 - 1) * .16 * two, -.56
            else: cx, cy = (j * 2 - 1) * .17 * two, -.40
            h_['obs'] = [(thing(h_['kind'], h_.get('label', '') if (i == 0 or h_['layout'] == 'row') else ''), sp) for i, sp in enumerate(spots(h_['kind'], h_['n'], h_['layout'], cx, cy, wide / (1 + two), rnd))]
            s['show'] += [o for o, _ in h_['obs']]
        if s['machine']:
            m = s['machine']; till = terminal(None, m['button'], (.62, .05, .03) if m['button'] in ('DELETE', 'DROP', 'REMOVE', 'CANCEL', 'WIPE', 'ERASE') else (.05, .50, .20)); b_ = next(o for o in till.children if o.type == 'FONT' and o.data.body == m['button']); b_.data.size = min(.036, .145 / width(m['button'])); s['show'].append(till); m['ob'] = till
            old = next(o for o in till.children if o.type == 'FONT' and o.data.body == '$48'); bpy.data.objects.remove(old)
            def face_(w_, col): return text(w_, min(.062, .148 / width(w_)), glow('scr%s' % (col,), col, 1.8), till, (0, .058, .0655), FONT, extrude=.0004)
            m['screens'] = [(-1, face_(m['screen'], (1, .30, .16) if m.get('bad') else (.55, 1, .72)))] + [(c['t'], face_(c['screen'], (1, .30, .16) if c.get('bad') else (.55, 1, .72))) for c in m['changes']]
        if s['fly']:
            s['fly']['ob'] = plane(s['fly'].get('text') or 'OK'); s['show'].append(s['fly']['ob'])
    aim = camera(40, 4.0); deep = Depth(pl['room'], S, rnd.randrange(99)); turn = [0]
    blinks = {w: [] for w in cast}
    for w in cast:
        q = rnd.uniform(.8, 1.8)
        while q < pl['duration']: blinks[w].append(q); q += rnd.uniform(1.7, 3.6)

    def act(w, s, t):
        """One monkey, one moment."""
        both = s['frame'] == 'both'; me = cast[w]; left = both and w == 'kid'
        side = 0 if not both else (-1 if left else 1)
        mine = [c for c in s['cards'] if c['by'] == w]; B = [b for b in s['beats'] if b['who'] == w]
        toward = (.75, 0) if left else (-.75, 0)
        mach = s['machine'] if w == 'kid' else None
        def look_of(b):
            l = b.get('look', 'camera')
            if l == 'camera': return (turn[0] * 1.3, 0), (0, 0, turn[0] * .55)   # he keeps his eyes on you as you move
            if l == 'other': return toward, (.02, 0, .24 if left else -.24)
            if l == 'card':
                a = next((c for c in s['cards']), None); own = a and a['by'] == w
                if not both: return (0, -.72), (.17, 0, 0)
                return ((.55, -.62) if left else (-.55, -.62)), (.13, 0, .16 if left else -.16)
            if l == 'down' and mach and not both: return (.12, -.55), (.22, 0, .08)
            return GAZE[l]
        now = [b for b in B if b.get('face') or b.get('look')]
        cur_f, cur_l, fk, hk = 'calm', {}, [], []
        for b in now:
            cur_f = b.get('face', cur_f); cur_l = b if b.get('look') else cur_l
            g, h = look_of(cur_l); big = cur_f in ('horror', 'caught')
            fk.append((b['t'], f(cur_f, gaze=(g[0], g[1] if cur_f not in ('horror',) or g[1] else -.04)), .15 if big else .18, 2.2 if big else 1.3)); hk.append((b['t'] + .03, h, .20, 1.4))
        face = track(t, fk[0][1] if fk else f('calm'), *fk[1:]); hd = track(t, hk[0][1] if hk else (0, 0, 0), *hk[1:])
        sq, jolt = [], 0
        for b in now[1:] if now and now[0]['t'] <= s['t0'] else now:
            if b.get('face') == 'horror': sq += [(b['t'] - .10, -.05, .09), (b['t'], .055, .12, 2.5), (b['t'] + .18, 0, .3)]; jolt = .010 * math.sin(t * 62) * max(0, 1 - max(0, t - b['t'] - .03) / .8) * (t > b['t'])
            elif b.get('face') in ('beam', 'grin'): sq += [(b['t'], .035, .14, 2.3), (b['t'] + .25, 0, .3)]
            elif b.get('face') in ('stern', 'angry', 'caught'): sq += [(b['t'], -.03, .09), (b['t'] + .14, 0, .3)]
        # hands: low on the counter, unless holding something or making a point
        solo = not both
        R0 = {-1: (-.17, -.30, .05), 1: (.17, -.30, .05)} if both else {-1: (-.21, -.30, .06), 1: (.21, -.30, .06)}
        H, pose_, rot_ = {}, {-1: 'fist', 1: 'fist'}, {-1: (0, 0, 0), 1: (0, 0, 0)}
        y = {}
        for sx in (-1, 1): H[sx] = R0[sx]
        lift = track(t, 0, *[q for b in B if b.get('do') == 'shrug' for q in ((b['t'], .030, .16, 2.4), (b['t'] + 1.1, 0, .3))])
        hold = []
        if mine:
            c = mine[0]; n = c['copies']
            up = track(t, -.15, (c['t'], 0, .25, 1.5))
            hit = track(t, 0, *([(c['stamp']['t'], 1, .06), (c['stamp']['t'] + .1, 0, .3)] if c['stamp'] else []))
            up -= .022 * hit
            if both: hold = [1 if left else -1]; H[hold[0]] = lerp(R0[hold[0]], (hold[0] * (.135 if len(s['cards']) < 2 else .100), -.335, .135 + up), track(t, 0, (c['t'], 1, .2, .6)))
            else:
                hold = [-1, 1]; hx = .182 if c['size'][2] else .125
                if n == 2: hx = .205
                for sx in hold: H[sx] = lerp(R0[sx], (sx * hx, -.330, .140 + up), track(t, 0, (c['t'], 1, .2, .6)))
            y['up'], y['hit'] = up, hit
        for b in B:
            do = b.get('do')
            if not do or t < b['t']: continue
            if do in ('press', 'mash'): continue
            for sx in (-1, 1):
                if sx in hold: continue
                one = do in ('wag', 'think', 'stop', 'point')
                near = (1 if left else -1) if (both and do == 'point') else (-1 if left else 1)
                if hold and one and do != 'point': near = -hold[0]
                use = hands_for(do, sx, both, b['t'], hold) if (not one or sx == near) else None
                goal = use[0] if use else R0[sx]
                if do == 'wag' and use: goal = (goal[0], goal[1], goal[2])
                k = back((t - b['t']) / .19, 1.9)
                H[sx] = lerp(H[sx], goal, k)
                if use and k > .35: pose_[sx] = use[1]; rot_[sx] = tuple(q * min(1, k) for q in use[2])
                elif k > .35: pose_[sx], rot_[sx] = 'fist', (0, 0, 0)
                if do == 'wag' and use: rot_[sx] = (0, .22 * math.sin((t - b['t']) * 14) * max(0, 1 - (t - b['t']) / 1.6), 0)
        fl = s['fly']
        if fl and w == 'other':
            H[-1] = track(t, H[-1], (fl['t'] - .32, (.02 - .24, -.26, .40), .20), (fl['t'], (-.27, -.32, .43), .14), (fl['t'] + .5, R0[-1], .4))
        if fl and w == 'kid' and fl.get('caught'): H[1] = track(t, H[1], (fl['t'] + .34, (.105, -.335, .270), .22, 1.8))
        lean = 0
        if mach and solo:   # at the machine the right hand hovers over it and goes for the button
            u_, d_ = (.095, -.560, .260), (.085, -.655, .118); keys = []
            for b in B:
                if b.get('do') == 'press': keys += [(b['t'], d_, .13, .4), (b['t'] + .34, u_, .28)]
                if b.get('do') == 'mash':
                    for q in range(3): keys += [(b['t'] + q * .27, d_, .09, .2), (b['t'] + .13 + q * .27, u_, .11, .5)]
                if b.get('do') in ('cheeks', 'shrug', 'think', 'wag', 'stop') and t >= b['t']: keys = None; break
            if keys is not None:
                H[1] = track(t, u_, *keys); pose_[1], rot_[1] = 'point', (2.35, 0, .10); H[-1], rot_[-1] = (-.20, -.34, .10), (.5, 0, .2)
                lean = 1 - min(1, abs(H[1][2] - d_[2]) / .05)
        breathe = .006 * math.sin(t * 3.1 + side); sway = .012 * math.sin(t * 1.7 + side * 2)
        loc = (0, .10, -.04 if mach and solo else 0) if solo else ((-.245, .02, 0) if left else (.262, .10, .012))
        me.set(blink(face, t, *[x for x in blinks[w] if all(abs(x - b['t']) > .2 for b in now)]) if not (face.get('wink', 0) > .2) else face,
               dict(L=H[-1], R=H[1], Lpose=pose_[-1], Rpose=pose_[1], Lrot=rot_[-1], Rrot=rot_[1]),
               look=(hd[0] - lift * 2, hd[1] + .02 * math.sin(t * 1.1), hd[2] + sway + jolt), loc=(loc[0] + jolt * .5, loc[1], loc[2] + lift * .4),
               rot=(.03 * lean + .05 * y.get('hit', 0), 0, .10 if left else -.13 if both else 0), squash=breathe + track(t, 0, *sorted(sq)) - .035 * lean + lift * .5)
        # what is in those hands
        if mine:
            c = mine[0]; n = c['copies']; w_, h_, big = c['size']; up = y['up']
            for k, (o, m) in enumerate(c['obs']):
                q0 = c['t'] + (k * .22 if n > 1 else 0); g = track(t, 0, (q0, 1, .18, 1.6))
                if both: put(o, (loc[0] + hold[0] * (.165 if len(s['cards']) < 2 else .112), -.345, .245 + up + h_ * .40), (-.10, 0, .05 * -hold[0]), g)
                elif n == 1: put(o, (0, -.300, .175 + up + h_ * .68), (-.10, 0, 0), g)
                elif n == 2: put(o, ((k * 2 - 1) * .195, -.262, .345 + up), (-.10, -(k * 2 - 1) * .05, (k * 2 - 1) * -.06), g)
                else:
                    dx = (0, -1, 1)[k]; put(o, (dx * .195 * g, -.290 + (.022 + .004 * k) * bool(dx), .395 + up - .020 * abs(dx) * g), (-.10, -dx * .16 * g, 0), g)
                if m: slam(m, t, c['stamp']['t'] + k * .10)

    def pose(t):
        s = next((x for x in reversed(S) if t >= x['t0'] - 1e-6), S[0]); u = t - s['t0']; both = s['frame'] == 'both'; turn[0] = deep.angle(s, t)
        for x in S:
            if x is not s:
                for o in x['show']: o.scale = (0, 0, 0)
        for w, a in cast.items():
            if both or s['frame'] == w: act(w, s, t)
            else: a.root.location = (-3 if w == 'kid' else 3, 0, 0)
        for h in s['things']:
            for k, (o, (x, y_, z, yaw)) in enumerate(h['obs']):
                q = t - h['t'] - P.fall(k, h['n']); d = min(1, max(0, (q + .20) / .36)); b = max(0, 1 - max(0, q - .16) / .22)
                hop = .022 * abs(math.sin((q - .16) / .11 * math.pi)) * b if q > .16 else 0
                sd = 1 if x > .01 or (abs(x) <= .01 and k % 2) else -1; e = 1 - d    # thrown in from your side of the counter, past the lens
                put(o, (x + sd * .24 * e, y_ - .62 * e, z + (.42 * e + .55 * d * e) + hop), (e * 2.6, e * sd * 1.4, yaw), min(1, .2 + d * 3) if q > -.20 or h['t'] <= s['t0'] else 0)
                if h['t'] <= s['t0']: put(o, (x, y_, z), (0, 0, yaw))   # already there when the shot opens
        if s['machine']:
            m = s['machine']
            if both: put(m['ob'], (-.20, -.50, -.045), (.12, 0, .35), .85)
            else: put(m['ob'], (.035, -.455, -.035), (.42, 0, .05), 1.2)
            live = max((q for q in m['screens'] if t >= q[0]), key=lambda q: q[0])
            for q in m['screens']: q[1].hide_render = q is not live
        if s['fly']:
            fl = s['fly']; tf = fl['t']; q = (t - tf) / (.62 if fl.get('caught') else 1.35); x = max(0, q)
            a, z = (.03, -.30, .47), ((-.135, -.375, .335) if fl.get('caught') else (-.34, -1.95, .74))
            if fl.get('caught'): x = min(1, x)
            p = lerp(a, z, x); g = track(t, 0, (tf - .30, 1, .15))
            put(fl['ob'], (p[0], p[1], p[2] + (.10 if fl.get('caught') else .22) * math.sin(min(1, x) ** .8 * math.pi)), (.5 * math.sin(x * 5) * (x < 1), .30 - .85 * min(1, x) + (.75 * x if fl.get('caught') else 0), .12), (1.15 if fl.get('caught') else .95) * g)
        solo_things = s['things'] and not s['cards'] and not both
        put(lamp, (.30, -.20, .038) if s['machine'] and not both else (-.33, -.52, .038) if both and not s['machine'] and any(c['by'] == 'other' for c in s['cards']) else (.29, -.44, .038) if both and not s['things'] else (.42, .28, .038))
        z = ease(t, s['push'] - .05, s['push'] + .22) if s['push'] else 0
        def view(q, z=0):
            if both: v = (0, -2.08, .64), (.0, 0, .375 - .02 * bool(s['things'])), 1.80, 40
            elif s['machine']: v = (-.08, -1.86, .80), (.01, -.20, .285), 1.58, 40
            elif solo_things: v = (0, -1.92, .60), (0, 0, .335), 1.66, 42
            elif s['cards'] and s['things']: v = (0, -2.02, .62), (0, 0, .305), 1.72, 42   # the thing stands in front of the card: keep it above the captions
            else: v = (0, -1.80, .57), (0, 0, .385), 1.50, 42
            return deep.place(s, q, *v, z)
        deep.dress(s, t, view); pos, at, focus, lens = view(t, z); aim(pos, at, focus=focus, lens=lens)
    return pose
