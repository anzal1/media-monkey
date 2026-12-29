#!/bin/bash
# finish.sh frames_dir sound.wav out.mp4: lens glow, grain, vignette, 1080x1920, -14 LUFS
set -euo pipefail
ffmpeg -v error -y -framerate 24 -pattern_type glob -i "$1/*.png" -i "$2" -filter_complex "
[0:v]scale=1080:1920:flags=lanczos,format=gbrp,split[a][b];
[b]curves=all='0/0 0.55/0 0.8/0.35 1/1',gblur=sigma=26,colorchannelmixer=rr=1:gg=.72:bb=.5[g];
[a][g]blend=all_mode=screen:all_opacity=.55,unsharp=5:5:.45,vignette=PI/8,eq=gamma=1.22:contrast=1.04:saturation=1.08,noise=alls=3:allf=t,format=yuv420p[v];
[1:a]loudnorm=I=-14:TP=-1.5:LRA=11[s]" -map '[v]' -map '[s]' -c:v libx264 -preset slow -crf 20 -maxrate 18M -bufsize 30M -profile:v high -c:a aac -b:a 256k -ar 48000 -movflags +faststart -shortest "$3"
