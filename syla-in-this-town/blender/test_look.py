import sys, os, time, math, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, cast
from lib import *

reset()
build_town("day")
H = cast.hero((20, 8.75, 0.35), 0)
B = make_char("bf", cast.BF, (14, 8.75, 0.35), 0.3)
Rr = make_char("rich", cast.RICH, (26, 8.75, 0.35), -0.3)
G = make_char("girl", cast.GIRL, (31, 8.75, 0.35), -0.2)
K = make_char("kid", cast.KID, (17, 5.5, 0.0), 0.2)
S = make_char("shop", cast.SHOP, (10, 8.75, 0.35), 0.5)
cam = Cam(32)
cam.at(1, (20, -6, 6.5), (20, 9, 3.2), lens=18)
mode = sys.argv[-1]
out = os.path.join(HERE, "..", "renders", "test")
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 720, 1280
sc.render.filepath = os.path.join(out, "wide.png")
t = time.time(); bpy.ops.render.render(write_still=True); print("TIME wide", time.time() - t)
# hero close-ups: front, back
cam.at(1, (20, -5, 4.6), (20, 8.75, 3.4), lens=40)
sc.render.filepath = os.path.join(out, "hero_front.png")
t = time.time(); bpy.ops.render.render(write_still=True); print("TIME front", time.time() - t)
H.root.rotation_euler.z = math.pi
sc.render.filepath = os.path.join(out, "hero_back.png")
bpy.ops.render.render(write_still=True)
H.root.rotation_euler.z = -math.pi / 2
sc.render.filepath = os.path.join(out, "hero_side.png")
bpy.ops.render.render(write_still=True)
