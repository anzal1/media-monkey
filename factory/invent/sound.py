# sound.py dir out.wav: a small band under the voice, the one the story asks for, one key per scene, and every event in sounds.json.
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../world'))
from tones import *
import tones
d, out = sys.argv[1:3]
story = json.load(open(f'{d}/story.json')); tl = json.load(open(f'{d}/story.timeline.json')); ev = json.load(open(f'{d}/sounds.json'))
seed = sum(map(ord, story['slug'])); mus, fx = start(tl['duration'], seed); R = tones.R; L = tl['lines']
cut = [0] + [l['start'] - .12 for l in L[1:]] + [tl['duration']]
base = seed % 5 - 2; walk = [0, 5, 3, -2, 0, 5, 0]          # home, away, further, dark, then the turn, hope, home again
C = lambda k, r, a, b: tuple(x + base + k for x in (r, a, b))
rnd = np.random.default_rng(seed); step = [int(x) for x in rnd.choice([1, 1, -1, 2, -2], 4)]
def tune(k, minor, bars):
    S = [0, 2, 3, 5, 7, 8, 11] if minor else [0, 2, 4, 5, 7, 9, 11]; g, n = 7, []
    for b in range(bars):
        for q, s in zip((0, .75, 1, 2), step):
            g = max(4, min(12, g + (s if b % 2 == 0 else -s)))
            if b % 4 != 3: n.append((b * 4 + q, 60 + base + k + S[g % 7] + 12 * (g // 7) - 12))
    return n
# ---------- the bands ----------
def reed(m, d=.42):      # a squeezebox: two reeds a hair apart
    f, t = hz(m), tt(d); x = sum(np.sin(2 * np.pi * f * c * k * t) / k ** 1.3 for c in (1, 1.006) for k in (1, 2, 3, 4, 5, 6))
    return norm(x * np.minimum(1, t / .025) * np.minimum(1, (d - t) / .06))
def mute(m, d=.5):       # a horn with a hat over it
    f, t = hz(m), tt(d); v = f * t + .006 * f / 5.2 * np.sin(2 * np.pi * 5.2 * t) * np.minimum(1, t / .25)
    x = band(sum(np.sin(2 * np.pi * k * v) / k ** .8 for k in range(1, 12)), 500, 2200); return norm(x * np.minimum(1, t / .03) * np.exp(-t / .35) * np.minimum(1, (d - t) / .05))
def box(m): return bell(m + 12, 1.5)
def flute(m, d=.42):
    f, t = hz(m), tt(d); return norm((np.sin(2 * np.pi * f * t) + .18 * np.sin(4 * np.pi * f * t) + .05 * band(R.standard_normal(len(t)), 1500, 6000)) * np.minimum(1, t / .05) * np.minimum(1, (d - t) / .09))
def chip(m, d=.16):
    t = tt(d); return band(np.sign(np.sin(2 * np.pi * hz(m) * t) - .35), 120, 5200, 1) * np.exp(-t / .11) * np.minimum(1, (d - t) / .01) * .6
# beats per minute, beats in a bar, bass [(beat, root or fifth, gain)], chord beats, brush beats, lead, its rhythm, its level, chord sound
low = lambda m: pluck(m, .22, 1.0)
BANDS = {
    'waltz': (152, 3, [(0, 0, .5)], [1, 2], [1, 2], reed, (0, 1.5, 2), .20, lambda m: reed(m, .2)),
    'noir': (104, 4, [(0, 0, .5), (1, 1, .38), (2, 2, .42), (3, 1, .38)], [1.66], [0, 1, 1.66, 2, 3, 3.66], mute, (.66, 1.66, 2), .24, lambda m: pluck(m, .3, .9)),
    'musicbox': (84, 4, [(0, 0, .34)], [0, .5, 1, 1.5, 2, 2.5, 3, 3.5], [], box, (0, 1.5, 2), .20, None),
    'bossa': (132, 4, [(0, 0, .5), (1.5, 2, .36), (2, 2, .44), (3.5, 0, .36)], [0, 1.5, 3], [k / 2 for k in range(8)], flute, (.5, 1, 2.5), .24, lambda m: pluck(m, .5, .5)),
    'arcade': (138, 4, [(k / 2, (k % 2) * 3, .34) for k in range(8)], [k / 2 for k in range(8)], [1, 3], chip, (0, .75, 1.5, 2), .28, None),
}
which = story.get('music', 'march')
def play(a, stop, ch, k, minor, g):
    if which not in BANDS: return groove(a, stop, ch, tune(k, minor, 6), g=g, hats=not minor)
    bpm, per, bass, comp, brushes, lead, rhythm, lg, chord = BANDS[which]; beat = 60 / bpm; S = [0, 2, 3, 5, 7, 8, 11] if minor else [0, 2, 4, 5, 7, 9, 11]; deg = 7; bar = 0
    at = lambda q: a + (bar * per + q) * beat + R.uniform(-.006, .006)
    while a + bar * per * beat < stop - .1:
        r, t3, t5 = ch[bar % len(ch)]; notes = (r + 24, t3 + 12, t5 + 12, r + 36)
        for q, w, v in bass:
            if at(q) < stop: put(mus, chip(r + 12 * (w == 3), .18) if which == 'arcade' else low((r, t5 - 12, t3 - 12, r + 12)[w]), at(q), v * g, -.1, .1)
        for n, q in enumerate(comp):
            if at(q) >= stop: continue
            if chord is None: put(mus, (chip if which == 'arcade' else box)(notes[(0, 1, 2, 3, 2, 1, 2, 1)[n % 8]]), at(q), (.15 if which == 'arcade' else .15) * g, .35, .3)
            else:
                for h, m in enumerate(notes[1:3]): put(mus, chord(m), at(q) + h * .008, .17 * g, .35, .25)
        for q in brushes:
            if at(q) < stop: put(mus, brush(.09), at(q), .034 * g, .5, .15)
        for q, s in zip(rhythm, step):
            deg = max(4, min(12, deg + (s if bar % 2 == 0 else -s)))
            if bar % 4 != 3 and at(q) < stop - .04: put(mus, lead(60 + base + k + S[deg % 7] + 12 * (deg // 7) - 12), at(q), lg * g, -.35, .4)
        bar += 1
turn = len(L) - 3        # the scene where it becomes about you: the band stops to listen
for i in range(len(L)):
    a, b = cut[i] + (.05 if i == 0 else 0), cut[i + 1]; k = walk[i % 7]; minor = i in (0, 3, turn)
    q = (0, 3, 7) if minor else (0, 4, 7); ch = [C(k, 41 + q[0], 53 + q[1], 53 + q[2]), C(k, 36 + q[0], 48 + q[1], 48 + q[2])]
    if i == turn:
        t = a
        while t < L[i]['end'] - .9: put(mus, pluck(29 + base + k, .2, 1.4), t, .5, 0, .3); t += 4 * B
        continue
    stop = L[-1]['end'] - .55 if i == len(L) - 1 else b
    play(a, stop, ch, k, minor, .62 if minor else .8)
end = L[-1]['end'] + .15      # the payoff: silence, then one small button
for m, g in ((29, .8), (41, .5), (57, .3), (60, .3), (65, .3)): put(mus, pluck(m + base, .5, 1.6), tl['duration'] - .75, g * .7, 0, .4)
bed = lambda n, lo, hi, wob: norm(band(R.standard_normal(n), lo, hi)) * (1 - wob + wob * np.interp(np.arange(n), np.linspace(0, n, 9), R.uniform(.3, 1, 9)))
BED = {'rain': (900, 7000, .1, .075), 'wind': (120, 700, .8, .16), 'crowd': (250, 1400, .5, .07), 'hum': (70, 190, .1, .06)}
for i, kind in enumerate(ev.get('beds', [])):
    if kind not in BED: continue
    lo, hi, w, g = BED[kind]; n = int((cut[i + 1] - cut[i]) * SR); x = bed(n, lo, hi, w); f = int(.15 * SR); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f); put(fx, x, cut[i], g, 0, .05)
for e in ev['events']:
    t, k, pan = e['t'], e['kind'], max(-.7, min(.7, e.get('pan', 0)))
    if k == 'stamp': put(fx, thump(85), t, .62, pan, .35)
    elif k == 'press': put(fx, rustle(.12), t - .05, .14, pan); put(fx, thump(190), t, .28, pan, .2)
    elif k == 'paper': put(fx, rustle(.28), t, .17, pan)
    elif k == 'flutter':
        for q in range(5): put(fx, rustle(.16), t + q * .13, .10, pan + (q - 2) * .15)
    elif k == 'click': put(fx, tick(), t, .30, pan, .15)
    elif k == 'type':
        for q in range(9): put(fx, tick(), t + q * .085 + R.uniform(-.012, .012), .16, pan, .1)
    elif k == 'whoosh': put(fx, whoosh(.5, 500, 3000), t - .2, .20, pan, .4)
    elif k == 'thud': put(fx, thump(62), t, .8, pan, .5)
    elif k == 'radio':
        for q in range(4): put(fx, beep(700 + 90 * (q % 2), .07), t + q * .13, .06, pan, .4)
    elif k == 'fireworks':
        for q in range(5): put(fx, thump(R.uniform(60, 110)), t + q * .23 + R.uniform(0, .1), .30, R.uniform(-.6, .6), .8); put(fx, whoosh(.35, 2500, 9000), t + q * .23 + .08, .08, R.uniform(-.6, .6), .6)
    elif k == 'crack': put(fx, tick(), t, .5, pan, .3); put(fx, rustle(.2), t + .01, .20, pan)
    elif k == 'bell': put(fx, bell(84, 1.4), t, .14, pan, .6)
master(L, d + '/voice', out)
