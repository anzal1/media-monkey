# Sound for the opening shot, made from what is on screen: hall air, the lantern, the gate,
# the signs catching, his double's steps. python sound.py out.wav
import sys, wave
import numpy as np
SR, DUR = 48000, 9.5
N = int(SR * DUR); T = np.arange(N) / SR; R = np.random.default_rng(8841)

def band(x, lo, hi, p=3):
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-9
    return np.fft.irfft(F / np.sqrt(1 + (lo / f) ** (2 * p)) / np.sqrt(1 + (f / hi) ** (2 * p)), len(x))
def curve(*pts): return np.interp(T, *zip(*pts))
def norm(x): return x / (np.abs(x).max() + 1e-9)
dry, wet = np.zeros((2, N)), np.zeros((2, N))
def put(x, t, g, pan=0, w=.5):
    i = int(t * SR); x = x[:max(0, N - i)]
    a = (pan + 1) * np.pi / 4
    for c, k in ((0, np.cos(a)), (1, np.sin(a))):
        dry[c, i:i + len(x)] += x * g * k * (1 - w); wet[c, i:i + len(x)] += x * g * k * w
def env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / d)

# hall air, wider and lower as the room is revealed
for c in (0, 1):
    n = norm(band(R.standard_normal(N), 45, 220)); hi = norm(band(R.standard_normal(N), 900, 4200))
    dry[c] += n * curve((0, .05), (1.4, .09), (2.8, .13), (6, .12), (7.4, .05), (9.5, .03)) + hi * curve((0, .012), (2.6, .022), (6.4, .035), (7.3, .02), (9.5, .01))
# lantern: small flame flutter, close and dry, passing from right to left as we go round him
fl = norm(band(R.standard_normal(N), 250, 1900)) * (.5 + .5 * norm(band(R.standard_normal(N), 3, 11)))
pan = curve((0, .5), (1.4, 0), (2.8, -.6), (9.5, -.6)); lv = curve((0, .15), (1.6, .15), (3.2, .03), (5.2, .0), (9.5, 0))
dry[0] += fl * lv * np.cos((pan + 1) * np.pi / 4); dry[1] += fl * lv * np.sin((pan + 1) * np.pi / 4)
# gate wheel: ratchet clicks slowing down, then the bolts
t = .35
for i in range(13):
    n = int(.12 * SR); tt = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * (1 + R.uniform(-.01, .01)) * tt) * np.exp(-tt / d) for f, d in ((410, .03), (1130, .018), (2270, .009))) + R.standard_normal(n) * np.exp(-tt / .003)
    put(norm(x), t, .06 + .008 * i, R.uniform(-.1, .1), .8); t += .11 + .012 * i
def slam(f0, d, seed):
    r = np.random.default_rng(seed); n = int(3 * SR); tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * (f0 * tt + 26 * (1 - np.exp(-tt / .035)) * .035)) * np.exp(-tt / d)
    for k in (3.1, 5.43, 7.9, 11.2, 14.7): x += .20 * np.sin(2 * np.pi * f0 * k * tt + r.uniform(0, 6)) * np.exp(-tt / (d * 1.6 / k ** .5))
    return norm(x + .5 * band(r.standard_normal(n), 120, 2600) * np.exp(-tt / .03))
put(slam(48, .5, 1), 1.28, .55, 0, .55); put(slam(56, .35, 2), 1.52, .30, .1, .65)
# hinge: stick-slip groan through iron resonances, following the door's speed
v = np.exp(-((T - 3.9) / 1.25) ** 2)
ph = np.cumsum(27 + 15 * v + 3 * norm(band(R.standard_normal(N), .5, 4))) / SR
saw = 2 * (ph % 1) - 1; g = sum(band(saw, f * .94, f * 1.06, 2) * a for f, a in ((92, 1), (163, .8), (287, .55), (455, .35), (810, .2), (1390, .1)))
g = norm(g) * v * .34 * (.7 + .3 * norm(band(R.standard_normal(N), 2, 9)))
for c, k in ((0, .8), (1, .6)): dry[c] += g * k * .4; wet[c] += g * k * .6
# signs catching: mains buzz with the same false starts as the picture, then a held note each
def sign(t0, root, amp, pan, w=.55):
    n = N - int(t0 * SR); tt = np.arange(n) / SR
    gate = np.where(tt < .06, .7, np.where(tt < .14, .05, np.where(tt < .20, .9, np.where(tt < .30, .2, 1))))
    gate = np.convolve(gate, np.ones(96) / 96, 'same')
    bz = np.tanh(3 * np.sin(2 * np.pi * 100 * tt)) * .4 + .3 * np.sin(2 * np.pi * 300 * tt) + .12 * np.sin(2 * np.pi * 1500 * tt)
    put(bz * gate * np.exp(-tt / .7), t0, amp * .22, pan, .35)
    tone = sum(np.sin(2 * np.pi * root * m * (1 + dt) * tt) / (m ** 1.25) for m in range(1, 9) for dt in (-.0016, .0019))
    put(norm(tone) * np.minimum(1, tt / .02) * np.exp(-tt / 1.5), t0 + .30, amp * .30, pan, w)
    put(slam(root / 4, .25, int(root)), t0 + .30, amp * .42, pan, w)
sign(2.35, 220.0, .75, -.1); sign(3.25, 207.65, .9, .1)          # the second sits a half step under
sign(7.20, 220.0, 1.0, 0, .35); sign(7.90, 207.65, 1.25, 0, .4)  # the same pair, close up: it happened twice
# his double's steps, walking away
for k in range(12):
    t = 2.45 + k / 1.9 * .98
    if t > 6.4: break
    n = int(.2 * SR); tt = np.arange(n) / SR
    put(norm(band(R.standard_normal(n), 140, 1500 + R.uniform(-200, 300)) * np.exp(-tt / .018) + .6 * np.sin(2 * np.pi * R.uniform(84, 98) * tt) * np.exp(-tt / .04)), t, .10 * (1 - k * .06), .25, .85)
# going through the gate: air rushing past, cut off by the drier room inside
r = norm(band(R.standard_normal(N), 180, 1500)) * np.exp(-np.abs(T - 6.75) / np.where(T < 6.75, .85, .20)) * .30
dry[0] += r; dry[1] += np.roll(r, 260)

# the hall: 5 s of stone, darker as it fades. Its tail closes when we enter the vault
n = int(5 * SR); tt = np.arange(n) / SR
send = curve((0, 1), (6.6, 1), (7.0, .35), (9.5, .35)); out = np.zeros((2, N))
for c in (0, 1):
    ir = band(R.standard_normal(n), 90, 5200, 1) * np.exp(-tt / .95) + band(R.standard_normal(n), 70, 700, 1) * np.exp(-tt / 1.7)
    ir[:int(.018 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum())
    L = 2 ** int(np.ceil(np.log2(N + n)))
    out[c] = dry[c] + .9 * np.fft.irfft(np.fft.rfft(wet[c] * send, L) * np.fft.rfft(ir, L), L)[:N]
# phone speakers: less weight at the bottom, more edge on the clicks, buzz and groan
f = np.fft.rfftfreq(N, 1 / SR)
eq = 10 ** (np.interp(np.log10(f + 1), np.log10([1, 40, 150, 400, 1200, 6000, 24000]), [-18, -8, -6, -1, 6, 9, 6]) / 20)
out = np.fft.irfft(np.fft.rfft(out) * eq, N)
out *= np.minimum(1, T / .04) * np.minimum(1, (DUR - T) / .35)
out = np.tanh(out / np.abs(out).max() * 1.6) * .8
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out.T * 32767).astype('<i2').tobytes())
