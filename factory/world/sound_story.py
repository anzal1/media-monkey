# Sound for any story: the band follows each shot's mood and stops dead at the shock, and every
# prop is heard when plan.py says it moves.
#   python sound_story.py stories/x.json voice_dir out.wav
import sys, json
from tones import *
import tones, plan as P
src, vdir, out = sys.argv[1:4]
story = json.load(open(src)); tl = json.load(open(src.replace('.json', '.timeline.json')))
pl = P.resolve(story, tl); S = pl['shots']
seed = sum(map(ord, story['slug'])); mus, fx = start(tl['duration'], seed); R = tones.R
key = (0, -2, 2, -4, 3)[seed % 5]   # each story sits in its own key
rnd = np.random.default_rng(seed)

C = lambda *m: tuple(x + key for x in m)
F_, Dm, Gm, C_, Bb = C(41, 57, 60), C(38, 57, 53), C(43, 58, 62), C(36, 52, 55), C(46, 58, 62)
WAYS = {'bright': [[F_, Bb], [F_, C_], [Bb, F_]], 'tiptoe': [[F_, Dm], [Dm, Gm], [Gm, C_]], 'tense': [[Dm, Gm], [Gm, Dm], [Dm, Dm]]}
SCALE = [0, 2, 4, 5, 7, 9, 11]
motif = [int(x) for x in rnd.choice([-1, 1, 1, 2, -2], 4)]      # four steps that come back all through the film
beats = [(0, .5, 1, 2), (0, 1, 1.5, 2.5), (.5, 1, 2, 2.5), (0, .5, 1.5, 2)][seed % 4]


def tune(mood, bars, i):
    """The motif again, moved: up when things go well, down when they do not, bent at the ends of phrases."""
    deg, notes = {'bright': 9, 'tiptoe': 7, 'tense': 5}[mood] + (i % 3), []
    for b in range(bars):
        if b % 4 == 3: continue      # it breathes
        for q, st in zip(beats, motif):
            deg = max(3, min(14, deg + (st if mood != 'tense' else -st))); notes.append((b * 4 + q, 65 + key + SCALE[deg % 7] + 12 * (deg // 7) - 7))
        deg += {'bright': 1, 'tiptoe': 0, 'tense': -1}[mood]
    return notes


shocks = [t for t, k, _ in pl['sounds'] if k == 'shock']
for s in S:
    a, b = s['t0'] + (.05 if s['i'] == 0 else 0), s['t1']
    hit = next((t for t in shocks if a <= t < b), None); last = s['i'] == len(S) - 1
    stop = hit - .05 if hit else tl['lines'][-1]['end'] - .55 if last else b
    ch = WAYS[s['mood']][(s['i'] + seed) % 3]
    if stop - a > .4: groove(a, stop, ch, tune(s['mood'], 8, s['i']), g={'bright': .95, 'tiptoe': .80, 'tense': .72}[s['mood']], hats=s['mood'] != 'tense')
for t in shocks:   # the floor goes, then nothing until the next shot
    for k in range(7): put(mus, marimba(76 + key - k * 3, .5), t + .02 + k * .055, .30, -.4 + k * .12, .5)
    put(mus, pluck(29 + key, .5, 2.0), t, .85, 0, .4); put(mus, pluck(30 + key, .5, 2.0), t, .55, .1, .4); put(fx, whoosh(.30, 300, 2200), t - .06, .30, 0, .4)
end = tl['lines'][-1]['end'] - .50
for m, k in ((29, .8), (41, .5), (57, .3), (60, .3), (65, .3)): put(mus, pluck(m + key, .5, 1.6), end, k * .7, 0, .4)
put(mus, bell(89 + key, 1.4), end + .02, .16, .3, .6)

for n, (t, k, pan) in enumerate(pl['sounds']):
    if k == 'paper': put(fx, rustle(.24), t, .15, pan)
    elif k == 'stamp': put(fx, thump(R.uniform(80, 105)), t, .62, pan, .35)
    elif k == 'tap': put(fx, tick(), t - .01, .26, pan, .15); put(fx, beep(1318), t, .085, pan, .15)
    elif k == 'beep': put(fx, beep(620, .13), t, .10, pan, .2); put(fx, beep(520, .16), t + .16, .10, pan, .2)
    elif k == 'drop': put(fx, thump(R.uniform(150, 230)), t, .24, pan, .25)
    elif k == 'fly':
        put(fx, rustle(.26), t - .3, .15, pan)
        for c, q in ((0, .4), (1, -.6)): put(fx, whoosh(1.0, 700, 3600), t - .02 + c * .24, .13, q, .4)
master(tl['lines'], vdir, out)
