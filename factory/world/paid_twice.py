# "Paid twice": why a retry can charge you again, and the number that stops it.
# One shop, two actors, nine shots, cut to the voice in stories/paid-twice.timeline.json.
import json, math, os
from toon import *
from rooms import area

HERE = os.path.dirname(os.path.abspath(__file__))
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


def plane():
    """The reply, folded into a paper plane."""
    r = empty('plane'); bm = bmesh.new()
    n, a, b, c, d = (bm.verts.new(v) for v in ((-.13, 0, 0), (.10, -.085, .018), (.10, -.012, .012), (.10, 0, -.045), (.10, .012, .012)))
    e = bm.verts.new((.10, .085, .018))
    for q in ((n, a, b), (n, b, c), (n, c, d), (n, d, e)): bm.faces.new(q)
    o = mesh_ob('plane', bm, plain('paper', (.90, .87, .79), .85), r); so = o.modifiers.new('so', 'SOLIDIFY'); so.thickness = .0015
    t = text('PAID', .036, plain('pi%s' % (GREEN,), GREEN, .7), r, (.045, -.050, .0165), FONT, extrude=.00005); t.rotation_euler = (.22, 0, 0)
    r.scale = (0, 0, 0)
    return r


def film():
    T = {l['id']: l for l in json.load(open(os.path.join(HERE, 'stories/paid-twice.timeline.json')))['lines']}
    at = lambda i, d=0: T[i]['start'] + d
    cuts = [0, at('again', -.06), at('oops', -.32), at('lost', -.20), at('blind', -.12), at('number', -.18), at('same', -.14), at('catch', -.18), at('name', -.16)]

    shop()
    kid = Actor(name='kid')
    clerk = Actor(name='clerk', hoodie=(.42, .07, .04), hair=(.16, .075, .030), strings=(.85, .72, .48), eye=(.10, .20, .08), glasses=True)
    lamp = lantern(None, .62, power=1.6)
    till = terminal(None, 'PAY')
    amount = next(o for o in till.children if o.type == 'FONT' and o.data.body == '$48')
    dots = text('. . .', .080, glow('tdots', (1, .72, .30), 2.4), till, (0, .070, .0655), FONT, extrude=.0004)

    red = slip2(None); red.scale = (0, 0, 0)
    order = [('ORDER', .045, INK, .60), ('1 x LAMP', .092, INK, .50), ('$48', .168, INK, 1.15)]
    one, two = card(order, .175, .262), card(order, .175, .262)
    paid = stamp('PAID', .040, GREEN, one, (.004, -.0125, -.216), .12)
    fly = plane()
    tags = [card([('ORDER', .050, INK, .72), ('1 x LAMP', .102, INK, .60), ('$48', .176, INK, 1.2)], .225, .310) for _ in range(3)]
    nums = [stamp('No. 8841', .052, ORNG, x, (0, -.0125, -.246), .05) for x in tags]
    back1 = card([('No. 8841', .050, ORNG, .78), ('$48', .140, INK, 1.25)], .215, .250)
    done = stamp('ALREADY PAID', .036, GREEN, back1, (0, -.0125, -.196), .06)
    cheat = card([('No. 8841', .050, ORNG, .78), ('$5', .140, INK, 1.25)], .215, .250)
    no = stamp('REFUSED', .050, REDP, cheat, (.004, -.0130, -.198), .10)
    big = card([('No. 8841', .052, ORNG, .84), ('IDEMPOTENCY', .118, INK, 1.02), ('KEY', .186, INK, 1.02)], .330, .225)
    props = [red, one, two, fly, back1, cheat, big] + tags
    aim = camera(40, 4.0)

    def pose(t):
        i = max(n for n, c in enumerate(cuts) if t >= c - 1e-6); u = t - cuts[i]
        for p in props: p.scale = (0, 0, 0)
        breathe = .006 * math.sin(t * 3.1)
        sway = .012 * math.sin(t * 1.7)
        kid_on, clerk_on = i not in (4,), i in (3, 4, 6, 7)
        put(lamp, (.30, -.20, .038)); put(till, (.035, -.455, -.035), (.42, 0, .05), 1.2)
        if not clerk_on: clerk.root.location = (3, 0, 0)
        if not kid_on: kid.root.location = (-3, 0, 0)
        # what the machine is saying
        paying = i in (0, 1) and t > .52
        amount.hide_render = paying; dots.hide_render = not paying
        dots.scale = (1, 1, 1) if int(t * 5) % 3 else (.7, .7, .7)

        if i in (0, 1):
            up, down, off = (.095, -.560, .260), (.085, -.655, .118), (.150, -.480, .190)
            taps = [(0, up, .01), (.28, down, .13, .4), (.62, off, .30)] if i == 0 else [(cuts[1], up, .01)]
            if i == 1:
                for n in range(3): taps += [(at('again', .10 + n * .27), down, .09, .2), (at('again', .23 + n * .27), up, .11, .5)]
            h = track(t, up, *taps); h = (h[0], h[1] + .055 * (i == 1), h[2])
            hit = 1 - min(1, abs(h[2] - down[2]) / .05)
            face = track(t, f('proud', gaze=(.15, -.55)), (.66, f('wait'), .25), (1.22, f('huh', gaze=(.05, .02)), .16), (cuts[1], f('busy', gaze=(.12, -.55)), .14))
            kid.set(blink(face, t, 1.02), dict(L=(-.20, -.34, .10), R=h, Rpose='point', Rrot=(2.35, 0, .10), Lrot=(.5, 0, .2)),
                    look=(track(t, .22, (1.22, .02, .2), (cuts[1], .26, .16)), 0, .06 + sway + track(t, 0, (1.22, -.10, .22), (cuts[1], 0, .15))),
                    loc=(0, .10 - .05 * (i == 1), -.04), rot=(.03 * hit + .06 * (i == 1), 0, 0), squash=breathe - .035 * hit)
            if i == 0: aim((-.10, -1.70 + .05 * u, .74), (0, -.18, .335), focus=1.42)
            else: aim((-.04, -1.58 + .10 * u, .80), (.03, -.22, .275), focus=1.33)

        elif i == 2:   # the slip comes up, he reads it, it lands
            t1 = at('oops', .30)
            y = track(t, -.12, (cuts[2] + .02, 0, .30, 1.6))
            face = track(t, f('wait', gaze=(.55, -.75)), (t1 - .10, f('huh', gaze=(.55, -.80)), .1), (t1 + .12, f('horror', gaze=(0, -.04)), .15, 2.2))
            g = track(t, 0, (t1 + .12, 1, .16, 2.0))
            shake = .010 * math.sin(t * 62) * max(0, 1 - max(0, t - t1 - .15) / .8) * (t > t1 + .12)
            kid.set(face, dict(L=lerp((-.21, -.16, .10), (-.175, -.110, .43), g), R=(.150, -.300, .20 + y), Lpose='open' if g > .3 else 'fist', Lrot=(0, .16 * g, .9 * g), Rrot=(.1, 0, 0)),
                    look=(track(t, .20, (t1 + .12, .02, .15, 2)), .04, -.10 + .08 * g + shake), loc=(shake * .5, 0, 0), rot=(0, 0, 0), squash=breathe + track(t, 0, (t1 + .02, -.05, .09), (t1 + .12, .05, .12, 2.5), (t1 + .30, 0, .3)))
            put(red, (.150, -.372, .245 + y), (-.10, .06, -.10 + .03 * math.sin(t * 9)), track(t, .02, (cuts[2] + .02, 1, .20, 1.4)))
            put(till, (0, 0, -5))
            z = ease(t, t1 + .08, t1 + .32)
            aim((.05, -1.80 + .26 * z + .03 * u, .56), (.02, 0, .40), focus=1.57 - .26 * z)

        elif i == 3:   # it worked; the reply sails off behind his head
            tp, tf = at('lost', .74), at('lost', 1.62)
            put(till, (-.20, -.50, -.045), (.12, 0, .35), .85); put(lamp, (.29, -.42, .038))
            kid.set(blink(track(t, f('wait', gaze=(-.05, -.70)), (tf + .62, f('huh', gaze=(-.55, .55)), .16)), t, cuts[3] + .9, tf + .62), dict(L=(-.17, -.30, .05), R=(.13, -.31, .05)),
                    look=(track(t, .22, (tf + .62, -.10, .22)), 0, .05 + sway + track(t, 0, (tf + .62, -.22, .22))), loc=(-.235, .02, -.01), rot=(0, 0, .10), squash=breathe)
            hand = track(t, (-.15, -.32, .20), (tp - .22, (-.13, -.32, .28), .16), (tp, (-.15, -.32, .19), .10, 2), (tf - .28, (.02, -.26, .40), .22), (tf, (-.24, -.30, .43), .16), (tf + .5, (-.20, -.20, .10), .4))
            clerk.set(blink(track(t, f('calm', smile=.016, gaze=(-.35, -.6)), (tp, f('grin', gaze=(-.2, -.4)), .15), (tf - .25, f('proud', gaze=(-.5, .15)), .18), (tf + .15, f('beam', gaze=(-.8, .3)), .18)), t, cuts[3] + .5), dict(L=hand, R=(.21, -.12, .07)),
                      look=(track(t, .16, (tf - .2, -.04, .2)), 0, track(t, -.12, (tf, -.32, .25))), loc=(.255, .10, .01), rot=(0, 0, -.12), squash=breathe + track(t, 0, (tp, -.03, .08), (tp + .1, 0, .2)))
            on = t < tf - .20
            put(one, (.105, -.262, .375), (-.08, 0, .04), track(t, 0, (cuts[3], 1, .2)) if on else 0)
            slam(paid, t, tp)
            if not on:
                x = max(0, (t - tf) / 1.35); p = lerp((.03, -.30, .47), (-.80, -.22, .92), x) if x else tuple(clerk.root.location[k] + hand[k] + (0, -.02, .05)[k] for k in range(3))
                put(fly, (p[0], p[1], p[2] + .22 * math.sin(min(1, x) ** .8 * math.pi) + .012 * math.sin(t * 11) * (x > 0)), (.5 * math.sin(x * 5), .30 - .85 * min(1, x), .12), .95)
            aim((0, -2.12 + .03 * u, .66), (.0, 0, .40), focus=1.86)

        elif i == 4:   # two slips, no difference
            ts = at('blind', 1.80)
            r = track(t, -.14, (ts - .16, 0, .24, 1.6)); l = track(t, -.14, (cuts[4], 0, .24, 1.6))
            face = track(t, f('proud', gaze=(-.85, -.45)), (ts, f('huh', gaze=(.85, -.45)), .12), (ts + .42, f('huh', gaze=(-.85, -.45)), .10), (ts + .74, f('grin', gaze=(0, 0), brow=.030, tilt=.18), .16))
            sh = track(t, 0, (ts + .74, .030, .16, 2.4))
            clerk.set(blink(face, t, at('blind', 1.05)), dict(L=(-.205, -.30, .150 + l + sh), R=(.205, -.30, .150 + r + sh)),
                      look=(.10 - sh * 2, 0, track(t, .20, (ts, -.20, .14), (ts + .42, .20, .12), (ts + .74, .0, .16))), loc=(0, .10, 0), rot=(0, 0, 0), squash=breathe + sh * .5)
            put(one, (-.195, -.262, .330 + l + sh), (-.10, .05, .06)); put(two, (.195, -.262, .330 + r + sh), (-.10, -.05, -.06), track(t, 0, (ts - .16, 1, .16))); paid.scale = (0, 0, 0)
            put(till, (0, 0, -5)); put(lamp, (.42, .30, .038))
            aim((0, -1.86 + .05 * u, .62), (0, 0, .385), focus=1.60, lens=42)

        elif i == 5:   # one number, on the order, on every copy
            tn, tb, tc = at('number', .62), at('number', 1.55), at('number', 2.95)
            y = track(t, -.14, (cuts[5], 0, .26, 1.4))
            face = track(t, f('busy', gaze=(0, -.8)), (tn, f('proud', gaze=(0, -.5)), .15), (tn + .55, f('sly', gaze=(0, 0)), .16), (tb, f('proud', gaze=(-.75, -.75)), .14), (tb + .70, f('proud', gaze=(0, 0)), .16), (tc, f('beam'), .16))
            s = back((t - tc) / .30, 1.5) if t > tc else 0; s2 = back((t - tc - .22) / .30, 1.5) if t > tc + .22 else 0
            kid.set(blink(face, t, tn + .52, tc + .9), dict(L=(-.125, -.330, .145 + y), R=(.125, -.330, .145 + y)),
                    look=(track(t, .22, (tn + .55, .02, .2), (tb, .16, .18), (tb + .70, .02, .18)), track(t, 0, (tn + .55, .10, .2), (tb, 0, .2), (tc, -.07, .2)), sway + track(t, 0, (tb, .20, .18), (tb + .7, 0, .2))),
                    loc=(0, .10, 0), rot=(0, 0, 0), squash=breathe + track(t, 0, (tn, -.03, .07), (tn + .08, 0, .2), (tc, .025, .14, 2), (tc + .3, 0, .3)))
            for n, (dx, k) in enumerate(((0, 1), (-1, s), (1, s2))):
                put(tags[n], (dx * .195 * k, -.290 + (.022 + .004 * n) * bool(dx), .395 + y - .020 * abs(dx) * k), (-.10, -dx * .16 * k, 0), 1 if not dx or k > 0 else 0)
                if n: nums[n].scale = (1, 1, 1)
            slam(nums[0], t, tn)
            put(till, (0, 0, -5)); put(lamp, (.44, .30, .038))
            aim((0, -1.72 - .16 * ease(t, tc - .1, tc + .4) + .03 * u, .54), (0, 0, .375), focus=1.40 + .16 * ease(t, tc - .1, tc + .4), lens=42)

        elif i == 6:   # same number: the first receipt comes back
            tq, tr = at('same', .74), at('same', 1.70)
            put(till, (-.20, -.50, -.045), (.12, 0, .35), .85); put(lamp, (.27, -.44, .038))
            y = track(t, -.14, (tr - .12, 0, .24, 1.5))
            kid.set(blink(track(t, f('caught', gaze=(.8, 0)), (tr + .10, f('huh', gaze=(.75, -.45)), .12), (tr + .55, f('beam', gaze=(.45, -.1)), .16)), t, tr + .5), dict(L=(-.20, -.10, .06), R=(.14, -.22, .10)),
                    look=(.04, 0, track(t, .18, (tr, .28, .2)) + sway), loc=(-.245, .02, 0), rot=(0, 0, .16), squash=breathe + track(t, 0, (tr + .55, .04, .14, 2.4), (tr + .8, 0, .3)))
            clerk.set(blink(track(t, f('stern', gaze=(-.2, -.75)), (at('same', .42), f('huh', gaze=(-.5, -.1)), .14), (tq, f('talk', gaze=(-.2, 0)), .12), (tr, f('proud', gaze=(-.8, -.1)), .16)), t, tr + .3), dict(L=(-.225, -.395, .150 + y), R=track(t, (.17, -.20, .10), (tq, (.145, -.32, .40), .16, 1.8), (tr - .1, (.21, -.12, .07), .25)), Rpose='point' if tq < t < tr else 'fist'),
                      look=(track(t, .22, (at('same', .42), .02, .2)), 0, track(t, -.05, (tq, -.12, .10), (tq + .16, .08, .10), (tq + .32, -.12, .10), (tq + .48, .04, .10), (tr, -.26, .2))), loc=(.265, .10, .015), rot=(0, 0, -.14), squash=breathe)
            put(back1, (.030, -.330, .345 + y), (-.10, 0, .05), track(t, 0, (tr - .12, 1, .18))); slam(done, t, tr + .22)
            aim((0, -2.05 + .04 * u, .62), (.01, 0, .36), focus=1.79)

        elif i == 7:   # same number, other amount
            ta, tr, tw = at('catch', .90), at('catch', 1.72), at('catch', 2.57)
            put(till, (-.20, -.50, -.045), (.12, 0, .35), .85); put(lamp, (.27, -.44, .038))
            y = track(t, -.14, (cuts[7] + .10, 0, .24, 1.6)); hit = track(t, 0, (tr, 1, .06), (tr + .10, 0, .3))
            kid.set(blink(track(t, f('sly', gaze=(.6, .1)), (ta, f('grin', gaze=(.8, 0), wink=0), .14), (tr + .05, f('caught', gaze=(.5, -.6)), .12, 2), (tw + .1, f('caught', gaze=(0, 0), smile=.008), .15)), t, cuts[7] + .7), dict(L=(-.20, -.10, .06), R=(.120, -.300, .125 + y - .02 * hit)),
                    look=(.03, track(t, .10, (tr, 0, .1)), track(t, .20, (tw + .1, .02, .2)) + sway), loc=(-.245, .02, 0), rot=(0, 0, .10), squash=breathe + track(t, 0, (tr + .04, -.05, .08), (tr + .16, .02, .15), (tr + .5, 0, .3)))
            clerk.set(blink(track(t, f('calm', gaze=(-.6, -.5)), (ta, f('huh', gaze=(-.55, -.6)), .13), (ta + .38, f('stern', gaze=(-.7, .1)), .14), (tr, f('stern', gaze=(-.6, -.5)), .08), (tw, f('talk', gaze=(-.15, 0)), .14), (tw + .75, f('stern', gaze=(-.75, .05)), .2)), t, ta + .3), dict(L=track(t, (-.18, -.22, .10), (tr - .30, (-.13, -.34, .50), .2), (tr, (-.285, -.44, .190), .07, .3), (tr + .22, (-.20, -.24, .12), .35)), R=(.21, -.12, .07)),
                      look=(track(t, .10, (ta, .20, .16), (ta + .38, .06, .18), (tr, .16, .1), (tw, .04, .16)), 0, track(t, -.22, (tw, -.06, .16), (tw + .75, -.26, .2))), loc=(.265, .10, .015), rot=(.05 * hit, 0, -.14), squash=breathe - .03 * hit)
            put(cheat, (-.045, -.318, .355 + y - .02 * hit), (-.10 - .05 * hit, 0, -.02), track(t, 0, (cuts[7] + .10, 1, .18))); slam(no, t, tr)
            aim((0, -2.05 + .03 * u, .62), (.01, 0, .36), focus=1.76)

        else:   # its name
            y = track(t, -.14, (cuts[8], 0, .26, 1.5)); tw = at('name', 1.95)
            face = track(t, f('proud', gaze=(0, -.7)), (at('name', .75), f('beam'), .18), (tw, f('proud', wink=1, smile=.028), .10), (tw + .55, f('grin'), .16))
            kid.set(blink(face, t, cuts[8] + .55), dict(L=(-.182, -.330, .135 + y), R=(.182, -.330, .135 + y)),
                    look=(track(t, .18, (at('name', .75), .0, .2)), track(t, .0, (tw, .12, .14), (tw + .55, .03, .25)), sway), loc=(0, .10, 0), rot=(0, 0, 0), squash=breathe + track(t, 0, (at('name', .75), .03, .14, 2.2), (at('name', 1.05), 0, .3)))
            put(big, (0, -.300, .335 + y), (-.10, 0, 0)); put(till, (0, 0, -5)); put(lamp, (.31, -.10, .038))
            aim((0, -1.62 + .05 * u, .57), (0, 0, .395), focus=1.29, lens=42)
    return pose


SHOTS = {'paid-twice': film}
