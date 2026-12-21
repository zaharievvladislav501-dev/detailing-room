import sys, os; sys.path.insert(0, os.path.dirname(__file__))
import shots
from lib import *
reset(); n = shots.sh29(); s = bpy.context.scene
for f in (1, 20, 40):
    s.frame_set(f)
    print('F', f, 'cam', tuple(round(x,2) for x in bpy.data.objects['Cam'].matrix_world.translation), 'head', tuple(round(x,2) for x in bpy.data.objects['MC_head'].matrix_world.translation), 'dbl', tuple(round(x,2) for x in bpy.data.objects['DBL_head'].matrix_world.translation))
