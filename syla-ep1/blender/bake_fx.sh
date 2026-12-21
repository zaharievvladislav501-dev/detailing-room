#!/bin/bash
# Bakes the glitch into sh11's last 1.8 s (the photo face smears out) — footage effects go to ffmpeg, not CSS.
cd "$(dirname "$0")/.."
rm -f assets/clips/sh11.mp4
ffmpeg -nostdin -v error -y -i blender/clips/sh11.mp4 -filter_complex "
[0:v]split[a][b];
[b]rgbashift=rh=-14:bh=14:gv=4,noise=alls=28:allf=t,eq=saturation=0.55:contrast=1.25[g];
[a][g]overlay=enable='gte(t,3.6)*lt(mod(t*24,5),3)'[o1];
[o1]crop=iw:ih-0:0:0,eq=brightness='if(gte(t,5.2),-0.2,0)':eval=frame[o]" -map "[o]" -c:v libx264 -pix_fmt yuv420p -crf 15 -r 24 assets/clips/sh11.mp4
echo baked
