# captions.py x.timeline.json out.mov [fps]: the spoken words, a short phrase at a time, the word being said lit up.
# They sit under the counter's edge, inside the part of a phone screen that Reels and Shorts leave clear.
import sys, json, os, re, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../assets/fonts/Anton-Regular.ttf')
W, TOP, H, MID = 1080, 1360, 260, 128      # the strip that is drawn, and the middle of the words in it
CREAM, LIT, DARK = (255, 247, 230), (255, 190, 72), (12, 12, 16)
WEAK = {'a', 'an', 'the', 'of', 'to', 'and', 'in', 'on', 'for', 'is', 'was', 'had', 'been', 'your', 'my', 'every', 'so', 'as', 'but', 'or', 'by', 'at', 'with', 'from', 'one', 'no', 'its', "it's", 'that', 'this', 'has', 'you', 'it', 'if'}


def phrases(line, most=4, wide=20):
    """Break where the voice breathes, else at four words, never leaving a small word hanging at the end."""
    out, cur = [], []
    for w in line['words']:
        if cur and (len(cur) >= most or len(' '.join(x[0] for x in cur + [w])) > wide):
            carry = []
            while len(cur) > 1 and re.sub(r"[^\w']", '', cur[-1][0]).lower() in WEAK and len(carry) < 2: carry.insert(0, cur.pop())
            out.append(cur); cur = carry
        cur.append(w)
        if w[0][-1] in '.,?!;:': out.append(cur); cur = []
    if cur: out.append(cur)
    k = 1
    while k < len(out):      # one short word alone reads as a flicker: join it to its neighbour
        a, b = out[k - 1], out[k]
        if min(len(a), len(b)) == 1 and a[-1][0][-1] not in '.,?!;:' and len(' '.join(x[0] for x in a + b)) <= wide + 7: out[k - 1:k + 1] = [a + b]
        else: k += 1
    return out


def cards(tl):
    out = []
    for l in tl['lines']:
        for p in phrases(l): out.append([p[0][1] - .05, p[-1][2], p])
    for a, b in zip(out, out[1:]): a[1] = b[0] if b[0] - a[1] < .45 else a[1] + .30
    out[-1][1] = tl['duration'] - .25
    return out


def draw(cs, t, _f={}):
    im = Image.new('RGBA', (W, H)); c = next((c for c in cs if c[0] <= t < c[1]), None)
    if not c: return im
    words = [re.sub(r'[.,;:]+$', '', w[0]).upper() for w in c[2]]
    font = lambda z: _f.setdefault(z, ImageFont.truetype(FONT, z))
    size = 96
    while font(size).getlength('  '.join(words)) > 800: size -= 2
    f = font(size); gap = f.getlength(' ') * 1.25; ww = [f.getlength(w) for w in words]; x = (W - sum(ww) - gap * (len(ww) - 1)) / 2
    rise = 1 - min(1, (t - c[0]) / .10); y = MID + 14 * rise ** 2
    said = max([i for i, w in enumerate(c[2]) if t >= w[1] - .03], default=0)
    ink, sh = Image.new('RGBA', im.size), Image.new('L', im.size); di, ds = ImageDraw.Draw(ink), ImageDraw.Draw(sh)
    for i, (w, a) in enumerate(zip(words, ww)):
        on = i == said; q = min(1, max(0, (t - c[2][i][1] + .03) / .10)) if on else 0
        z = int(size * (1 + .09 * q)) if on else size; at = (x + a / 2, y)
        di.text(at, w, font=font(z), anchor='mm', fill=(LIT if on else CREAM) + (255,), stroke_width=2, stroke_fill=DARK + (200,))
        ds.text((at[0], at[1] + 5), w, font=font(z), anchor='mm', fill=255, stroke_width=9, stroke_fill=255); x += a + gap
    soft = sh.filter(ImageFilter.GaussianBlur(13)).point(lambda v: int(v * .80))
    im = Image.alpha_composite(Image.merge('RGBA', [Image.new('L', im.size, v) for v in DARK] + [soft]), ink)
    if rise: im.putalpha(im.getchannel('A').point(lambda v: int(v * (1 - .6 * rise))))
    return im


if __name__ == '__main__':
    tl = json.load(open(sys.argv[1])); fps = int(sys.argv[3]) if len(sys.argv) > 3 else 24; cs = cards(tl)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-c:v', 'qtrle', sys.argv[2]], stdin=subprocess.PIPE)
    for k in range(round(tl['duration'] * fps)): p.stdin.write(draw(cs, k / fps).tobytes())
    p.stdin.close(); sys.exit(p.wait())
