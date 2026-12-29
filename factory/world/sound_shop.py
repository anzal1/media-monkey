# Sound for "Paid twice", placed by hand. Other stories use sound_story.py.
# python sound_shop.py stories/paid-twice.timeline.json voice_dir out.wav
import sys, json
from tones import *
import tones
tl, vdir, out = sys.argv[1:4]
J = json.load(open(tl)); L = {l['id']: l for l in J['lines']}
at = lambda i, d=0: L[i]['start'] + d
mus, fx = start(J['duration']); R = tones.R

# F major, 126 bpm, a tiptoe that stops whenever he gets a shock
F_, Dm, Gm, C_, Bb = (41, 57, 60), (38, 57, 53), (43, 58, 62), (36, 52, 55), (46, 58, 62)
shock, lost, blind, num, same, catch, name = at('oops', .42), at('lost', -.20), at('blind', -.12), at('number', -.18), at('same', -.14), at('catch', -.18), at('name', -.16)
groove(.05, at('oops', -.32), [F_, Dm], [(0, 72), (.5, 69), (1, 65), (2, 67), (2.5, 69), (4, 72), (4.5, 69), (5, 65), (6, 62), (6.5, 60)])
for k in range(7): put(mus, marimba(76 - k * 3, .5), shock + .02 + k * .055, .30, -.4 + k * .12, .5)         # the floor goes
put(mus, pluck(29, .5, 2.0), shock, .85, 0, .4); put(mus, pluck(30, .5, 2.0), shock, .55, .1, .4)
groove(lost + .1, blind, [Gm, C_], [(0, 74), (1, 70), (1.5, 72), (2, 74), (3, 77), (3.5, 79), (4, 81), (4.5, 82), (5, 84)], g=.85)
twin = [(0, 69), (.5, 72), (1, 69), (1.5, 65)]                                                              # same phrase, twice, like the slips
groove(blind, num, [Dm, Dm], twin + [(b + (at('blind', 1.64) - blind) / B, m) for b, m in twin], g=.75, hats=False)
groove(num, same, [F_, Bb, Gm, C_], [(1.5, 72), (2, 77), (3, 76), (3.5, 72), (4, 74), (5.5, 70), (6, 72), (6.5, 77), (7, 81), (8, 79), (8.5, 77), (9, 81)], g=.95)
groove(same, at('same', 1.55), [Dm], [(0, 69), (1, 65), (2, 62)], g=.65, hats=False)
groove(at('same', 1.70), catch, [F_, C_], [(0, 77), (.5, 81), (1, 84), (2, 81), (2.5, 77)], g=.95)
groove(catch, at('catch', 1.70), [Dm, Gm], [(.5, 62), (1, 65), (1.5, 68), (2.5, 62), (3, 65), (3.5, 68)], g=.8)
groove(at('catch', 2.40), name, [Gm, C_], [(0, 70), (1, 67), (2, 64)], g=.7, hats=False)
groove(name, at('name', 1.85), [F_, Bb], [(0, 72), (.5, 74), (1, 77), (1.5, 81), (2, 79), (3, 76)], g=1.0)
end = at('name', 1.95)
for m, k in ((29, .8), (41, .5), (57, .3), (60, .3), (65, .3)): put(mus, pluck(m, .5, 1.6), end, k * .7, 0, .4)
put(mus, bell(89, 1.4), end + .02, .16, .3, .6)


# the props, on the same clock as the picture
for t in (.40, at('again', .19), at('again', .46), at('again', .73)): put(fx, tick(), t - .01, .26, .2, .15); put(fx, beep(1318), t, .085, .2, .15)
for k in range(5): put(fx, beep(740, .05), .82 + k * .28, .022, .2, .15)                                     # still waiting
put(fx, rustle(.34), at('oops', -.30), .22, .3); put(fx, whoosh(.30, 300, 2200), shock - .06, .30, 0, .4)
put(fx, rustle(.22), lost + .02, .13, .3); put(fx, thump(), at('lost', .74), .55, .3, .3)
put(fx, rustle(.26), at('lost', 1.28), .15, .3)
for c, pan in ((0, .5), (1, -.8)): put(fx, whoosh(1.1, 700, 3600), at('lost', 1.60) + c * .28, .13, pan, .4)
put(fx, rustle(.22), blind, .15, -.4); put(fx, rustle(.22), at('blind', 1.62), .15, .4)
put(fx, rustle(.24), num, .15, 0); put(fx, thump(), at('number', .62), .62, 0, .3)
for d, pan in ((0, -.5), (.22, .5)): put(fx, rustle(.20), at('number', 2.93 + d), .17, pan)
put(fx, rustle(.24), at('same', 1.58), .15, .1); put(fx, thump(110), at('same', 1.92), .45, .1, .3)
put(fx, rustle(.24), catch + .08, .15, -.1); put(fx, thump(78), at('catch', 1.72), .85, 0, .45)
put(fx, rustle(.24), name, .15, 0)
master(J['lines'], vdir, out)
