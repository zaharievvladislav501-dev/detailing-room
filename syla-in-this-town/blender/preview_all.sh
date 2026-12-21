#!/bin/bash
cd "$(dirname "$0")"
for s in "$@"; do blender -b --factory-startup --python run.py -- $s preview 2>&1 | grep -E "PREVIEW|Error:|Traceback|line [0-9]+, in|Exception" | grep -v EGL; done
