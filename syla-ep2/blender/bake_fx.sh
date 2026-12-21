#!/bin/bash
# Copies the finished shots into assets/clips and bakes the glitches into the footage (ffmpeg, not CSS).
cd "$(dirname "$0")/.."
mkdir -p assets/clips
G="rgbashift=rh=-16:bh=16:gv=5,noise=alls=30:allf=t,eq=saturation=0.5:contrast=1.3"
glitch() { # src dst "enable-expression"
  ffmpeg -nostdin -v error -y -i "$1" -filter_complex "[0:v]split[a][b];[b]$G[g];[a][g]overlay=enable='$3'[o]" \
    -map "[o]" -c:v libx264 -pix_fmt yuv420p -crf 15 -r 24 "$2"; }
for f in blender/clips/sh*.mp4; do
  n=$(basename $f .mp4); d=assets/clips/$n.mp4
  [ -f "$d" ] && [ "$d" -nt "$f" ] && continue
  case $n in
    sh04) glitch $f $d "gte(t,1.0)*lt(mod(t*24,4),3)" ;;
    sh05) glitch $f $d "lt(t,0.42)*lt(mod(t*24,4),3)" ;;
    sh27) glitch $f $d "lt(t,0.3)" ;;
    sh29) glitch $f $d "between(t,0.62,0.85)*lt(mod(t*24,3),2)" ;;
    sh30) glitch $f $d "between(t,0.45,0.62)" ;;
    *) cp $f $d ;;
  esac
done
# the opening: Episode 1's last shot, breaking up as he wakes
s=../syla-ep1/blender/clips/sh32.mp4
[ assets/clips/sh01.mp4 -nt $s ] || glitch $s assets/clips/sh01.mp4 "gte(t,1.25)"
ls assets/clips | wc -l
