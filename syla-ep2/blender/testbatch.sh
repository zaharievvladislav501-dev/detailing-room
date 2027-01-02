#!/bin/bash
# Quick low-res stills (first/middle/last frame) of the given shots, then a contact sheet.
cd "$(dirname "$0")"; mkdir -p tests logs
printf "%s\n" "$@" | xargs -P 3 -I{} bash -c 'SAMPLES=4 RES=270x480 blender -b --factory-startup -P shots.py -- {} test > logs/test_{}.log 2>&1 || echo FAIL {}; grep -m1 -A3 Traceback logs/test_{}.log'
python3 - "$@" <<'PY'
import sys, glob
from PIL import Image, ImageDraw
tiles = []
for s in sys.argv[1:]:
    for f in sorted(glob.glob(f'tests/{s}_*.png'), key=lambda x: int(x[-7:-4])):
        a = Image.open(f).convert('RGB').resize((180, 320)); ImageDraw.Draw(a).text((4, 4), f[6:-4], fill=(255, 255, 0)); tiles.append(a)
cols = 9; rows = max(1, (len(tiles) + cols - 1) // cols); im = Image.new('RGB', (180 * cols, 320 * rows))
for i, a in enumerate(tiles): im.paste(a, (i % cols * 180, i // cols * 320))
im.save('/tmp/claude-0/s/284280991203/scratchpad/ep2_batch.png'); print('tiles', len(tiles))
PY
