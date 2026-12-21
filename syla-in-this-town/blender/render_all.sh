#!/bin/bash
# full renders, skipping shots already complete
cd "$(dirname "$0")"
for s in "$@"; do
  N=$(python3 -c "import json;print(json.load(open('../renders/meta/$s.json'))['N'])" 2>/dev/null || echo 0)
  have=$(ls ../renders/$s/f_*.png 2>/dev/null | wc -l)
  if [ "$N" != "0" ] && [ "$have" -ge "$N" ]; then echo "SKIP $s"; continue; fi
  blender -b --factory-startup --python run.py -- $s full 12 2>&1 | grep -E "^DONE|Error:|Traceback" | grep -v EGL
done
echo ALLDONE
