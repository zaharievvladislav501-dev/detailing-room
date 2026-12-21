import sys, os, math, json; sys.path.insert(0, os.path.dirname(__file__))
from lib import *
from bpy_extras.object_utils import world_to_camera_view
T = os.path.join(HERE, 'tex')
def extra(name, seed):
    import random; random.seed(seed)
    tops = [(0.6, 0.1, 0.1), (0.1, 0.3, 0.6), (0.2, 0.2, 0.22), (0.9, 0.5, 0.1), (0.3, 0.5, 0.3)]
    hairs = [(0.02, 0.015, 0.01), (0.35, 0.2, 0.08), (0.7, 0.5, 0.2), (0.1, 0.05, 0.02)]
    return build_char(name, random.choice([SKIN, YELLOW, (0.55, 0.36, 0.22)]), random.choice(tops), pants=(0.1, 0.12, 0.2),
                      hair=random.choice(['curly', 'messy', 'swept']), hair_col=random.choice(hairs), hair_seed=seed, mouth_default='smile')
# ---------- portraits (one scene, move each into frame) ----------
reset((640, 640))
world_color((0.5, 0.52, 0.55), 0.5)
plane('bg', 40, 40, (0, 6, 5), mat('bg', (0.45, 0.47, 0.5), rough=1.0))
area('key', (-4, -9, 9), (0, 0, 4.6), 1300, size=6); area('fill', (5, -8, 6), (0, 0, 4.6), 450, size=6)
cam = camera('Cam', 85, (0, -15, 6.6), (0, 0, 6.5))
people = [('p_mc', make_mc), ('p_bf', make_bf), ('p_sarah', make_sarah), ('p_kid', make_kid), ('p_rich', make_rich),
          ('p_x1', lambda: extra('X1', 21)), ('p_x2', lambda: extra('X2', 22)), ('p_x3', lambda: extra('X3', 23)), ('p_x4', lambda: extra('X4', 24))]
built = []
for i, (n, f) in enumerate(people):
    c = f(); c.root.location = (i * 20, 0, 0); built.append((n, c))
for i, (n, c) in enumerate(built):
    for L in ('key', 'fill'): bpy.data.objects[L].location.x = i * 20 + (-4 if L == 'key' else 5); bpy.data.objects[L + '_t'].location = (i * 20, 0, 4.6)
    bpy.data.objects['bg'].location.x = i * 20
    hz = 4.75 if n != 'p_kid' else 3.95
    cam.location = (i * 20, -13, hz + 0.3); cam_target(cam).location = (i * 20, 0, hz)
    if n == 'p_kid':  # the kid's missing brother looks like him: keep, it's used as "MISSING"
        pass
    face(c, 1, 'normal' if c.eyes else None, 'neutral')
    still(f'{T}/{n}.png')
# ---------- group photo: class of 2026 ----------
reset((1200, 860))
world_color((0.55, 0.6, 0.7), 0.35)
school_bg = plane('wall', 60, 30, (0, 6, 8), mat('brick_ph', (0.45, 0.2, 0.13), rough=0.9, bump=0.4))
plane('gnd', 60, 30, (0, 0, 0), mat('gnd', (0.55, 0.55, 0.52), rough=0.9), rot=(0, 0, 0))
sun(1.6, (50, 0, 20)); area('key', (0, -14, 10), (0, 0, 4), 1100, size=10)
row = [make_bf('gBF'), make_mc('gMC'), make_sarah('gSA'), make_rich('gRI'), extra('gX1', 21), extra('gX2', 22)]
xs = [-6.6, -2.2, 2.2, 6.6, -4.4, 4.4]; ys = [0, 0, 0, 0, 2.2, 2.2]; zs = [0, 0, 0, 0, 0.9, 0.9]
for c, x, y, z in zip(row, xs, ys, zs):
    c.root.location = (x, y, z); face(c, 1, 'happy' if c.eyes else None, 'grin' if c.name != 'gMC' else 'smirk')
box('riser', (12, 2.2, 0.9), (0, 2.2, 0.45), mat('riser', (0.3, 0.3, 0.32)), 0.05)
row[0].shR.rotation_euler = (0, 0, math.radians(35))  # arm around his friend
cam = camera('Cam', 60, (0, -24, 4.8), (0, 1, 4.3))
still(f'{T}/group_raw.png')
s = bpy.context.scene; bpy.context.view_layer.update()
hp = row[1].head.matrix_world.translation
v = world_to_camera_view(s, cam, hp)
json.dump({'x': v.x, 'y': 1 - v.y, 'r': 0.05}, open(f'{T}/group_face.json', 'w'))
