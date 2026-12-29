# Sound for the shop films: voice, a small plucked band that reacts to the acting, and the props.
# python sound_shop.py stories/paid-twice.timeline.json voice_dir out.wav
import sys, json, wave, os
import numpy as np
tl, vdir, out = sys.argv[1:4]
J = json.load(open(tl)); L = {l['id']: l for l in J['lines']}
at = lambda i, d=0: L[i]['start'] + d
SR = 48000; N = int((J['duration'] + .05) * SR); R = np.random.default_rng(8841)
mus, fx, voc, send = (np.zeros((2, N)) for _ in range(4))


def band(x, lo, hi, p=2):
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-9
    return np.fft.irfft(F / np.sqrt(1 + (lo / f) ** (2 * p)) / np.sqrt(1 + (f / hi) ** (2 * p)), len(x))
def norm(x): return x / (np.abs(x).max() + 1e-9)
def tt(d): return np.arange(int(d * SR)) / SR
def put(bus, x, t, g, pan=0, wet=.2):
    i = int(t * SR)
    if i >= N or i < 0: return
    x = x[:N - i]; a = (pan + 1) * np.pi / 4
    for c, k in ((0, np.cos(a)), (1, np.sin(a))):
        bus[c, i:i + len(x)] += x * g * k; send[c, i:i + len(x)] += x * g * k * wet


# ---------- instruments ----------
def hz(m): return 440 * 2 ** ((m - 69) / 12)
_c = {}
def pluck(m, bright=.5, d=1.1):
    """A plucked string: a burst of noise going round a loop that dulls it a little each time."""
    k = (m, bright, d)
    if k in _c: return _c[k]
    P = SR / hz(m); n = int(P); r = np.random.default_rng(m); buf = band(r.standard_normal(n * 4), 40, 900 + 6000 * bright)[:n]
    o = np.empty(int(d * SR)); o[:n] = buf; fr = P - n; loss = .5 ** (1 / (hz(m) * .34))
    for i in range(n, len(o), n):   # one period at a time
        prev = o[i - n:i]; a = np.concatenate(([o[i - n - 1] if i > n else 0], prev[:-1]))
        seg = loss * ((1 - .5 * (1 - bright * .6)) * prev + .5 * (1 - bright * .6) * a); o[i:i + n] = seg[:len(o) - i]
    real = n + .5 * (1 - bright * .6)   # the loop is a whole number of samples plus its filter: retune to the true pitch
    o = np.interp(np.arange(len(o)) * real / P, np.arange(len(o)), o)
    x = norm(o) * np.minimum(1, (tt(d)[-1] - tt(d)) / .08) * np.minimum(1, tt(d) / .002)
    # wooden body
    _c[k] = norm(x + .5 * band(x, 90, 240) + .35 * band(x, 380, 620)); return _c[k]
def marimba(m, d=.9):
    f, t = hz(m), tt(d)
    return norm(np.sin(2 * np.pi * f * t) * np.exp(-t / .26) + .30 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t / .055) + .10 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t / .018) + .06 * R.standard_normal(len(t)) * np.exp(-t / .003))
def bell(m, d=2.2):
    f, t = hz(m), tt(d)
    return norm(sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t / q) for k, a, q in ((1, 1, .8), (2.0, .4, .5), (3.01, .25, .3), (5.4, .12, .12))))
def brush(d=.16, lo=2500, hi=9000): return norm(band(R.standard_normal(int(d * SR)), lo, hi) * np.sin(np.pi * np.minimum(1, tt(d) / d)) ** 2)


# ---------- the band. F major, 126 bpm, a tiptoe that stops whenever he gets a shock ----------
B = 60 / 126
def groove(t0, t1, chords, tune=(), lead=marimba, g=1.0, hats=True):
    n = 0
    while t0 + n * B / 2 < t1 - .05:
        t = t0 + n * B / 2; root, third, fifth = chords[(n // 8) % len(chords)]
        j = R.uniform(-.006, .006)
        if n % 4 == 0: put(mus, pluck(root if n % 8 == 0 else fifth - 12, .22, 1.0), t + j, .50 * g, -.10, .10)
        if n % 4 == 2:
            for q, m in enumerate((third, fifth)): put(mus, pluck(m + 12, .55, .34), t + j + q * .006, .20 * g, .35, .25)
        if hats and n % 2 == 1: put(mus, brush(.07), t + .012, .030 * g, .5, .15)
        n += 1
    for b, m in tune:
        t = t0 + b * B
        if t < t1 - .04: put(mus, lead(m), t + R.uniform(-.005, .005), .34 * g, -.35, .35)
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


# ---------- the props, on the same clock as the picture ----------
def beep(f, d=.09): t = tt(d); return np.tanh(2 * np.sin(2 * np.pi * f * t)) * np.minimum(1, t / .003) * np.minimum(1, (d - t) / .01) * .6
def tick(): t = tt(.03); return norm(R.standard_normal(len(t)) * np.exp(-t / .002) + np.sin(2 * np.pi * 1900 * t) * np.exp(-t / .004))
def thump(f=95): t = tt(.35); return norm(np.sin(2 * np.pi * (f * t + 30 * .02 * (1 - np.exp(-t / .02)))) * np.exp(-t / .07) + .55 * band(R.standard_normal(len(t)), 200, 3800) * np.exp(-t / .012))
def rustle(d=.28):
    t = tt(d); g = np.repeat(R.uniform(.1, 1, int(d * 90) + 1), SR // 90)[:len(t)]; g = np.convolve(np.pad(g, (0, len(t) - len(g))), np.ones(300) / 300, 'same')
    return norm(band(R.standard_normal(len(t)), 1400, 9000) * g * np.sin(np.pi * np.minimum(1, t / d)) ** .7)
def whoosh(d, lo, hi):
    t = tt(d); return norm(band(R.standard_normal(len(t)), lo, hi) * np.sin(np.pi * t / d) ** 2)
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
room = [norm(band(R.standard_normal(N), 60, 500)) * .010 + norm(band(R.standard_normal(N), 2000, 6000)) * .0018 for _ in (0, 1)]

# ---------- voice ----------
for l in J['lines']:
    w = wave.open(os.path.join(vdir, l['wav'])); x = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
    if w.getnchannels() == 2: x = x[::2]
    x = band(x, 85, 15000, 1); rms = np.sqrt(np.mean(x[np.abs(x) > .02] ** 2)); x = np.tanh(x * (.17 / rms) * 1.15) / 1.05
    i = int(l['start'] * SR); x = x[:N - i]; voc[:, i:i + len(x)] += x * .80; send[:, i:i + len(x)] += x * .035

# music steps back while someone is talking
e = np.convolve(np.abs(voc[0]), np.ones(4800) / 4800, 'same'); e = np.minimum(1, e / .035); e = np.convolve(e, np.hanning(9600) / np.hanning(9600).sum(), 'same')
duck = 1 - .50 * e
# a small wooden room
n = int(.7 * SR); t = np.arange(n) / SR; wet = np.zeros((2, N)); K = 2 ** int(np.ceil(np.log2(N + n)))
for c in (0, 1):
    ir = band(np.random.default_rng(c).standard_normal(n), 180, 6500, 1) * np.exp(-t / .13); ir[:int(.006 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum())
    wet[c] = np.fft.irfft(np.fft.rfft(send[c], K) * np.fft.rfft(ir, K), K)[:N]
mix = mus * duck * .62 + fx * .9 + voc + wet * .55 + np.array(room)
mix *= np.minimum(1, (N - np.arange(N)) / (.12 * SR))
mix = np.tanh(mix / np.abs(mix).max() * 1.5) * .8
w = wave.open(out, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix.T * 32767).astype(np.int16).tobytes()); w.close()
r = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
v = e > .5; print('voice %.1f  music under voice %.1f  effects %.1f dB' % (r(voc[:, v]), r((mus * duck * .62)[:, v]), r(fx)))
