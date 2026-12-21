import sys, os, math; sys.path.insert(0, os.path.dirname(__file__))
import importlib, lib; importlib.reload(lib)
from lib import *
s = reset((1280, 720))
world_color((0.9, 0.9, 0.92), 0.8)
fl = plane('floor', 80, 80, (0, 0, 0), mat('floor', (0.85, 0.85, 0.86), rough=0.8), rot=(0, 0, 0))
cast = [make_mc(), make_bf(), make_sarah(), make_kid(), make_double()]
mc = cast[0]
cast[0].root.location = (-8, 0, 0)
for i, c in enumerate(cast[1:]): c.root.location = (-3 + i * 4.5, 0, 0)
mc2 = make_mc('MCB'); mc2.root.location = (-12.5, 0, 0); mc2.root.rotation_euler = (0, 0, math.radians(180))
sun(3.5, (55, 0, 25)); area('key', (-6, -12, 10), (0, 0, 3), 2500, size=8)
camera('Cam', 30, (-3, -26, 6.5), (-3, 0, 3.2))
still(os.path.join(os.path.dirname(__file__), 'test_cast.png'))
