import sys, os, math; sys.path.insert(0, os.path.dirname(__file__))
from lib import *
s = reset((1600, 800))
world_color((1, 1, 1), 0.35)
plane('floor', 80, 80, (0, 0, 0), mat('floor', (0.92, 0.92, 0.92), rough=0.7), rot=(0, 0, 0))
for i, a in enumerate((0, -25, 180, 0)):
    c = (make_double if i == 3 else make_mc)(f'M{i}'); c.root.location = (-7.5 + i * 5, 0, 0); c.root.rotation_euler = (0, 0, math.radians(a))
sun(2.5, (50, 0, 20)); area('key', (-4, -16, 12), (0, 0, 3), 3500, size=14); area('rim', (0, 14, 8), (0, 0, 3), 1500, size=12)
camera('Cam', 85, (0, -26, 6.2), (0, 0, 5.4))
still(os.path.join(os.path.dirname(__file__), 'test_head.png'))
