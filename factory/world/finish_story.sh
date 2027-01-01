#!/bin/bash
# finish_story.sh frames.mp4 sound.wav "HOOK LINE" out.mp4 x.timeline.json: hook title, captions, light grade, 1080x1920, -14 LUFS
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); TMP=$(mktemp -d); trap 'rm -r "$TMP"' EXIT
python3 - "$HERE/../../assets/fonts/Anton-Regular.ttf" "$3" "$TMP/hook.png" <<'PY'
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
font, line, out = sys.argv[1:]
size = 118
while ImageFont.truetype(font, size).getlength(line) > 900: size -= 2
f = ImageFont.truetype(font, size); im = Image.new('RGBA', (1080, 1920)); sh = Image.new('RGBA', im.size)
at = (540, 250)
ImageDraw.Draw(sh).text((at[0], at[1] + 8), line, font=f, anchor='mm', fill=(10, 14, 12, 235), stroke_width=10, stroke_fill=(10, 14, 12, 235))
im = Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)), im)
ImageDraw.Draw(im).text(at, line, font=f, anchor='mm', fill=(255, 246, 226, 255))
im.save(out)
PY
python3 "$HERE/captions.py" "$5" "$TMP/words.mov"
GRADE="[0:v]scale=1080:1920:flags=lanczos:in_color_matrix=bt601,format=gbrp,split[a][b];
[b]curves=all='0/0 0.62/0 0.86/0.35 1/1',gblur=sigma=22,colorchannelmixer=rr=1:gg=0.80:bb=0.62[g];
[a][g]blend=all_mode=screen:all_opacity=0.40,unsharp=5:5:0.5,vignette=PI/11,curves=all='0/0 0.22/0.215 0.5/0.535 0.78/0.81 1/1',vibrance=intensity=0.10,noise=alls=2:allf=t,format=gbrp[p];"
# Drawn films arrive with their own light and colour: only a breath of paper grain.
[ "${LOOK:-}" = drawn ] && GRADE="[0:v]scale=1080:1920:flags=lanczos:in_color_matrix=bt601,format=gbrp,noise=alls=3:allf=t,format=gbrp[p];"
# Puppet films are photographs already: deeper colour and blacks, a soft vignette, a little film grain.
[ "${LOOK:-}" = puppet ] && GRADE="[0:v]scale=1080:1920:flags=lanczos,eq=saturation=1.22:contrast=1.07:brightness=-0.02,curves=all='0/0 0.25/0.225 0.6/0.61 1/0.985',vignette=PI/9,noise=alls=5:allf=t,format=gbrp[p];"
ffmpeg -v error -y -i "$1" -i "$2" -loop 1 -t 2.0 -framerate 24 -i "$TMP/hook.png" -i "$TMP/words.mov" -filter_complex "
$GRADE
[2:v]fade=out:st=1.75:d=0.2:alpha=1[h];[p][h]overlay=eof_action=pass:format=gbrp[q];[q][3:v]overlay=0:1360:eof_action=pass:format=gbrp,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v];
[1:a]loudnorm=I=-14:TP=-1.5:LRA=11[s]" -map '[v]' -map '[s]' -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -c:v libx264 -preset slow -crf 18 -maxrate 16M -bufsize 30M -profile:v high -c:a aac -b:a 256k -ar 48000 -movflags +faststart -shortest "$4"
