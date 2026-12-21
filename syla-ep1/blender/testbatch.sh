#!/bin/bash
# usage: testbatch.sh shot:frame ...
cd "$(dirname "$0")"
for a in "$@"; do s=${a%%:*}; f=${a##*:}; S=$(date +%s); blender -b --factory-startup -P shots.py -- $s test $f 2>&1 | grep -E "Traceback|Error:|line [0-9]|rror"; echo "$s $(( $(date +%s)-S ))s"; done
python3 - "$@" <<'PY'
import sys
from PIL import Image
ims=[]
for a in sys.argv[1:]:
    s,f=a.split(':'); ims.append(Image.open(f'tests/{s}_{int(f.split(",")[0]):03d}.png'))
c=Image.new('RGB',(370*len(ims),650),'white')
for i,im in enumerate(ims): c.paste(im.resize((360,640)),(i*370,0))
c.save('/tmp/claude-0/s/284280991203/scratchpad/batch.png')
PY
