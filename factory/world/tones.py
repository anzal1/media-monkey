# tones.py: the little shop band, the prop sounds, and the final mix. Everything is synthesised here.
import wave, os
import numpy as np
SR = 48000


def start(duration, seed=8841):
    """Empty tape for a film this long. Call before anything else."""
    global N, R, mus, fx, voc, send
    N = int((duration + .05) * SR); R = np.random.default_rng(seed)
    mus, fx, voc, send = (np.zeros((2, N)) for _ in range(4))
    return mus, fx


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


# ---------- props ----------
def beep(f, d=.09): t = tt(d); return np.tanh(2 * np.sin(2 * np.pi * f * t)) * np.minimum(1, t / .003) * np.minimum(1, (d - t) / .01) * .6
def tick(): t = tt(.03); return norm(R.standard_normal(len(t)) * np.exp(-t / .002) + np.sin(2 * np.pi * 1900 * t) * np.exp(-t / .004))
def thump(f=95): t = tt(.35); return norm(np.sin(2 * np.pi * (f * t + 30 * .02 * (1 - np.exp(-t / .02)))) * np.exp(-t / .07) + .55 * band(R.standard_normal(len(t)), 200, 3800) * np.exp(-t / .012))
def rustle(d=.28):
    t = tt(d); g = np.repeat(R.uniform(.1, 1, int(d * 90) + 1), SR // 90)[:len(t)]; g = np.convolve(np.pad(g, (0, len(t) - len(g))), np.ones(300) / 300, 'same')
    return norm(band(R.standard_normal(len(t)), 1400, 9000) * g * np.sin(np.pi * np.minimum(1, t / d)) ** .7)
def whoosh(d, lo, hi):
    t = tt(d); return norm(band(R.standard_normal(len(t)), lo, hi) * np.sin(np.pi * t / d) ** 2)


def master(lines, vdir, out):
    room = [norm(band(R.standard_normal(N), 60, 500)) * .010 + norm(band(R.standard_normal(N), 2000, 6000)) * .0018 for _ in (0, 1)]

    # ---------- voice ----------
    for l in lines:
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
