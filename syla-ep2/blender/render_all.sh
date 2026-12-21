#!/bin/bash
# Renders every shot (resumable: existing frames are skipped), two workers, then encodes each to MP4.
cd "$(dirname "$0")"
SHOTS="sh02 sh03 sh04 sh05 sh06 sh07 sh08 sh09 sh10 sh11 sh12 sh13 sh14 sh15 sh16 sh17 sh18 sh19 sh20 sh21 sh22 sh23 sh24 sh25 sh26 sh27 sh28 sh29 sh30 sh31 sh32"
mkdir -p clips logs
run() {
  s=$1
  [ -f clips/$s.mp4 ] && return
  SAMPLES=8 RES=540x960 blender -b --factory-startup -P shots.py -- $s > logs/$s.log 2>&1
  ffmpeg -nostdin -v error -y -framerate 24 -i frames/$s/f_%04d.png -vf "scale=1080:1920:flags=lanczos,unsharp=5:5:0.6" -c:v libx264 -pix_fmt yuv420p -crf 15 -preset medium -r 24 clips/$s.mp4 && echo "DONE $s $(date +%T)"
}
export -f run
printf "%s\n" $SHOTS | xargs -P 1 -I{} bash -c 'run {}'
echo ALLDONE
