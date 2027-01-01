# words.py x.timeline.json voice_dir: writes when each word is said into the timeline.
# A speech model listens to the recording (mlx-whisper on a Mac, faster-whisper on Linux). Without one, or if it
# hears a different number of words, they are placed by the pauses in the voice and by syllables: up to 0.4 s out.
import sys, json, re, os, wave, subprocess
import numpy as np


def loud(path):
    w = wave.open(path); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float).reshape(-1, w.getnchannels()).mean(1) / 32768
    h = w.getframerate() // 100; n = len(a) // h
    return 20 * np.log10(np.sqrt((a[:n * h].reshape(n, h) ** 2).mean(1)) + 1e-6)     # one value every 10 ms


def weight(w):
    b = re.sub(r"[^a-z0-9']", '', w.lower()); syl = 2 * len(b) - 1 if any(c.isdigit() for c in b) else len(re.findall(r'[aeiouy]+', re.sub(r'e$', '', b))) or 1
    return syl + .10 * len(b) - .35 * (b in {'a', 'the', 'of', 'to', 'and', 'in', 'it', 'is', 'so', 'you', 'was', 'as', 'for'})


def listener():
    try:
        import mlx_whisper as m
        return lambda p: [(w['start'], w['end']) for s in m.transcribe(p, path_or_hf_repo='mlx-community/whisper-large-v3-turbo', word_timestamps=True)['segments'] for w in s['words']]
    except ImportError: pass
    try:
        from faster_whisper import WhisperModel
        m = WhisperModel('small.en', device='cpu', compute_type='int8')
        # handed the samples, not the file: its own file reader breaks with newer versions of PyAV
        pcm = lambda p: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
        return lambda p: [(w.start, w.end) for s in m.transcribe(pcm(p), word_timestamps=True)[0] for w in s.words]
    except ImportError: return None


def align(say, path):
    ws, db = say.split(), loud(path); n = len(db); quiet = db < max(-46, db.max() - 34)
    gaps, i = [], 0
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]: j += 1
            if i > 4 and j < n - 4 and j - i >= 7: gaps.append((i, j))
            i = j
        else: i += 1
    stops = [k for k, w in enumerate(ws[:-1]) if w[-1] in ',.?!;:']
    # each comma takes the longest pause near where the syllables put it; a pause elsewhere is only the voice breathing
    c = np.cumsum([weight(w) for w in ws]); pairs, last = [], 0
    for k in stops:
        near = [g for g in gaps if g[0] > last and abs((g[0] + g[1]) / 2 - n * c[k] / c[-1]) < 90]
        if near: g = min(near, key=lambda g: g[0] - g[1]); pairs.append((k, g)); last = g[1]
    stops, pins = [k for k, _ in pairs], [g for _, g in pairs]
    out, a, k0 = [], 0, 0
    for stop, (g0, g1) in list(zip(stops, pins)) + [(len(ws) - 1, (n, n))]:
        part = ws[k0:stop + 1]; c = np.cumsum([0] + [weight(w) for w in part]); e = a + (g0 - a) * c / c[-1]
        for q in range(1, len(part)):
            m = int(e[q]); lo, hi = max(int(e[q - 1]) + 5, m - 6), m + 7
            if hi - lo > 3 and hi < g0: e[q] = lo + int(np.argmin(np.convolve(np.pad(db, 1, 'edge'), [.25, .5, .25], 'valid')[lo:hi]))
        out += [[w, float(e[q]) / 100, float(e[q + 1]) / 100] for q, w in enumerate(part)]; a, k0 = g1, stop + 1
    return out


if __name__ == '__main__':
    f, d = sys.argv[1:]; J = json.load(open(f))
    hear, n = listener(), 0
    for l in J['lines']:
        p = os.path.join(d, l['wav']); got = hear(p) if hear else []; ws = l['say'].split()
        rows = align(l['say'], p)
        # the listener sometimes hangs on one word and crams the rest in at the end: far from the pauses, it is wrong
        if len(got) == len(ws) and max(abs(a - r[1]) for (a, _), r in zip(got, rows)) < 1: rows = [(w, a, b) for w, (a, b) in zip(ws, got)]; n += 1
        end = l['end'] - l['start']; starts = [min(a, end - .05 * (len(rows) - k)) for k, (_, a, _) in enumerate(rows)]
        l['words'] = [[w, round(l['start'] + a, 2), round(l['start'] + max(a + .04, min(b, end)), 2)] for (w, _, b), a in zip(rows, starts)]
    print(f'words: {n} of {len(J["lines"])} lines timed by ear')
    json.dump(J, open(f, 'w'), indent=1)
