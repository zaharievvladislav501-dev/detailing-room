#!/bin/bash
cd "$(dirname "$0")"
while read s cap; do
  have=$(ls ../renders/$s/f_*.png 2>/dev/null | wc -l)
  if [ "$have" -ge "$cap" ]; then echo "SKIP $s"; continue; fi
  blender -b --factory-startup --python run.py -- $s full 12 $cap 2>&1 | grep -E "^DONE|Error:|Traceback" | grep -v EGL
done <<LIST
s03 32
s04 44
s05 58
s06 36
s08 28
s09 30
s10 28
s11 50
s12 46
s13 38
s15 48
s17 57
s18 48
s20 50
s22 55
s23 72
s24 52
s30 67
s31 63
s32 26
s33 32
s36 55
s37 38
s39 45
s40 43
s41 36
s43 30
s44 46
s46 76
s47 30
LIST
echo ALLDONE
