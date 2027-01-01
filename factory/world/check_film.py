# check_film.py film.mp4 x.timeline.json: is the finished file fit to post? Exit 1 with the reasons if not.
import os, sys, json, re, subprocess
import numpy as np
film, tl = sys.argv[1], json.load(open(sys.argv[2])); bad = []
run = lambda *c: subprocess.run(c, capture_output=True, check=True)
info = json.loads(run('ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', film).stdout)
v = next(s for s in info['streams'] if s['codec_type'] == 'video'); dur = float(info['format']['duration'])
if (v['width'], v['height']) != (1080, 1920): bad.append(f"size is {v['width']}x{v['height']}")
if not any(s['codec_type'] == 'audio' for s in info['streams']): bad.append('no sound')
if abs(dur - tl['duration']) > .3: bad.append(f"{dur:.2f} s long, the story is {tl['duration']:.2f} s")
if not 18 <= dur <= 45: bad.append(f'{dur:.1f} s is outside 18 to 45 s')
heard = run('ffmpeg', '-hide_banner', '-nostats', '-i', film, '-af', 'ebur128=peak=true', '-f', 'null', '-').stderr.decode().split('Summary:')[-1]
loud = float(re.search(r'I:\s+(-?[\d.]+)', heard)[1]); peak = float(re.search(r'Peak:\s+(-?[\d.]+)', heard)[1])
if not -15.5 <= loud <= -12.5 or peak > -.5: bad.append(f'loudness {loud} LUFS, peak {peak} dBFS')
w, h = 135, 240
f = np.frombuffer(run('ffmpeg', '-v', 'error', '-i', film, '-vf', f'scale={w}:{h}:flags=area,format=gray', '-f', 'rawvideo', '-').stdout, np.uint8).reshape(-1, h, w).astype(float)
n = len(f); d = np.abs(np.diff(f, axis=0)).mean((1, 2)); s = np.abs(f[2:] - f[:-2]).mean((1, 2)); light = f.mean((1, 2))
odd = [i + 1 for i in range(n - 2) if min(d[i], d[i + 1]) > 6 and s[i] < .4 * min(d[i], d[i + 1])]
if odd: bad.append(f'one-frame glitches at {odd[:5]}')
lo, hi = (22, 228) if os.environ.get('LOOK') in ('drawn', 'puppet') else (35, 200)      # a drawn night or a field of snow is fine
if light.min() < lo or light.max() > hi: bad.append(f'a frame is nearly black or white ({light.min():.0f} to {light.max():.0f})')
if abs(n - tl['duration'] * 24) > 4: bad.append(f'{n} frames')
print(f'{n} frames, {dur:.2f} s, {loud} LUFS, peak {peak} dBFS, light {light.min():.0f} to {light.max():.0f}')
print('\n'.join('PROBLEM: ' + b for b in bad) or 'film ok'); sys.exit(bool(bad))
