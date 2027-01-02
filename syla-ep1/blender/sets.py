# Environments for Episode 1. Every set is a function so shots rebuild the same place.
import bpy, bmesh, math, random, os
from mathutils import Vector
from lib import *

def _prism(name, w, d, h, loc, m):
    """Gable roof: ridge along X."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    v = [bm.verts.new(c) for c in ((-w/2, -d/2, 0), (w/2, -d/2, 0), (w/2, d/2, 0), (-w/2, d/2, 0), (-w/2, 0, h), (w/2, 0, h))]
    for f in ((0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)): bm.faces.new([v[i] for i in f])
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); link(o); o.location = loc; assign(o, m); return o

def ground(size=600, color=(0.18, 0.35, 0.12), rough=0.9, name='grass'):
    g = plane(name, size, size, (0, 0, -0.01), mat(name, color, rough=rough, bump=0.3), rot=(0, 0, 0)); return g

def window(name, loc, w, h, rotz, lit=False, night=False, glow=(1.0, 0.75, 0.45), broken=False):
    frame_m = mat('winframe', (0.92, 0.92, 0.9), rough=0.6)
    if broken: frame_m = mat('winframe_old', (0.2, 0.18, 0.15), rough=0.9)
    if lit: g = emissive(f'glass_lit_{glow}', glow, 2.5 if night else 0.6)
    else: g = mat('glass_dark', (0.02, 0.03, 0.05), rough=0.05, spec=0.8)
    f = box(name, (w + 0.3, 0.25, h + 0.3), loc, frame_m, 0.04, rot=(0, 0, rotz))
    gl = box(name + 'g', (w, 0.3, h), loc, g, 0.0, rot=(0, 0, rotz))
    box(name + 'x', (0.12, 0.32, h), loc, frame_m, 0.0, rot=(0, 0, rotz))
    return f

HOUSE_COLS = [(0.86, 0.78, 0.62), (0.62, 0.74, 0.82), (0.66, 0.76, 0.6), (0.92, 0.88, 0.76), (0.88, 0.66, 0.52), (0.8, 0.8, 0.84)]
def house(name, loc, facing=-1, col=None, night=False, seed=0, lit_ratio=0.5, roof=(0.25, 0.18, 0.15)):
    """facing=-1: front faces -Y."""
    random.seed(seed)
    col = col or random.choice(HOUSE_COLS)
    x, y, _ = loc; W, D, H = random.uniform(11, 14), 10, random.choice((6.5, 7.5, 11))
    rz = 0 if facing == -1 else math.pi
    wall = mat(f'wall_{col}', col, rough=0.85, bump=0.08)
    body = box(name, (W, D, H), (x, y, H / 2), wall, 0.05)
    _prism(name + 'roof', W + 1.2, D + 1.4, 3.6, (x, y, H), mat(f'roof_{roof}', roof, rough=0.8, bump=0.2))
    fy = y + facing * (D / 2 + 0.02)
    door_c = random.choice(((0.55, 0.08, 0.06), (0.1, 0.18, 0.35), (0.12, 0.3, 0.2), (0.95, 0.95, 0.95)))
    box(name + 'door', (2.0, 0.3, 3.6), (x - W * 0.2, fy, 1.8), mat(f'door{door_c}', door_c, rough=0.5), 0.04)
    box(name + 'step', (3.4, 1.6, 0.4), (x - W * 0.2, fy + facing * 0.8, 0.2), mat('concrete', (0.6, 0.6, 0.58), rough=0.9), 0.03)
    floors = 2 if H > 9 else 1
    for fl in range(floors):
        for i, wx in enumerate((x + W * 0.18, x + W * 0.38) if fl == 0 else (x - W * 0.25, x + W * 0.05, x + W * 0.32)):
            lit = night and random.random() < lit_ratio
            window(f'{name}w{fl}{i}', (wx, fy, 3.0 + fl * 4.2), 2.2, 2.4, rz, lit, night)
    if random.random() < 0.5:
        box(name + 'chim', (1.2, 1.2, 4), (x + W * 0.3, y + 1.5, H + 2.5), mat('brick', (0.45, 0.18, 0.12), rough=0.9), 0.03)
    # picket fence along the front lawn
    pk = box(name + 'fence', (0.25, 0.15, 1.6), (x - W / 2, fy + facing * 6.0, 0.8), mat('picket', (0.95, 0.95, 0.93), rough=0.6), 0.03)
    a = pk.modifiers.new('arr', 'ARRAY'); a.count = int(W / 0.7); a.relative_offset_displace = (2.8, 0, 0)
    box(name + 'rail', (W, 0.12, 0.18), (x, fy + facing * 6.0, 1.1), mat('picket', (0.95, 0.95, 0.93)), 0.0)
    return body

def tree(name, loc, s=1.0, seed=0, dead=False):
    random.seed(seed)
    trunk_m = mat('trunk', (0.22, 0.14, 0.08), rough=0.9, bump=0.4)
    cyl(name, 0.45 * s, 5 * s, (loc[0], loc[1], 2.5 * s), trunk_m, 10, r2=0.3 * s)
    if dead:
        for i in range(5):
            a = random.uniform(0, 6.28)
            cyl(f'{name}b{i}', 0.15 * s, 3.5 * s, (loc[0] + math.cos(a) * 1.2 * s, loc[1] + math.sin(a) * 1.2 * s, 5.5 * s), trunk_m, 6,
                rot=(math.cos(a) * 0.8, math.sin(a) * -0.8, 0), r2=0.03)
        return
    lm = mat('leaves', (0.12, 0.32, 0.08), rough=0.8, bump=0.5)
    for i in range(6):
        sphere(f'{name}l{i}', random.uniform(1.8, 2.6) * s,
               (loc[0] + random.uniform(-1.5, 1.5) * s, loc[1] + random.uniform(-1.5, 1.5) * s, (6 + random.uniform(0, 2.5)) * s), lm, sub=2)

def street_lamp(name, loc, night=False, color=(1.0, 0.72, 0.4), energy=1800, facing=1):
    pm = mat('lamppole', (0.08, 0.08, 0.09), rough=0.4, metal=0.6)
    cyl(name, 0.18, 9, (loc[0], loc[1], 4.5), pm, 10)
    box(name + 'arm', (0.2, 2.4, 0.2), (loc[0], loc[1] - facing * 1.1, 9), pm, 0.0)
    head = box(name + 'head', (0.9, 1.2, 0.35), (loc[0], loc[1] - facing * 2.2, 8.85), pm, 0.08)
    if night:
        box(name + 'bulb', (0.7, 1.0, 0.08), (loc[0], loc[1] - facing * 2.2, 8.65), emissive(f'bulb{color}', color, 25), 0.0)
        spot(name + 'L', (loc[0], loc[1] - facing * 2.2, 8.5), (loc[0], loc[1] - facing * 2.2, 0), energy, color, 95, 0.8, 0.4)

def car(name, loc, col, rotz=0):
    cm = mat(f'car{col}', col, rough=0.25, metal=0.4)
    box(name, (7.5, 3.2, 1.6), (loc[0], loc[1], 1.2), cm, 0.35, rot=(0, 0, rotz))
    box(name + 'top', (4.0, 2.9, 1.3), (loc[0] - 0.3, loc[1], 2.5), mat('carglass', (0.03, 0.04, 0.06), rough=0.05), 0.3, rot=(0, 0, rotz))
    tm = mat('tire', (0.02, 0.02, 0.02), rough=0.8)
    for dx in (-2.4, 2.4):
        for dy in (-1.55, 1.55):
            cyl(f'{name}t{dx}{dy}', 0.65, 0.5, (loc[0] + dx, loc[1] + dy, 0.65), tm, 16, rot=(math.radians(90), 0, 0))

def road(night=False, length=400):
    wet = night
    asphalt = mat('asphalt_wet' if wet else 'asphalt', (0.05, 0.05, 0.055) if wet else (0.12, 0.12, 0.13), rough=0.25 if wet else 0.85, bump=0.15)
    plane('road', length, 9, (0, 0, 0.0), asphalt, rot=(0, 0, 0))
    dash = box('dash', (2.5, 0.25, 0.02), (-length / 2, 0, 0.01), mat('paint_y', (0.9, 0.7, 0.1), rough=0.6), 0.0)
    a = dash.modifiers.new('arr', 'ARRAY'); a.count = int(length / 6); a.relative_offset_displace = (2.4, 0, 0)
    side = mat('sidewalk', (0.55, 0.55, 0.53) if not wet else (0.2, 0.2, 0.21), rough=0.8 if not wet else 0.35, bump=0.1)
    for y in (-6.5, 6.5):
        box(f'sw{y}', (length, 3.6, 0.3), (0, y, 0.15), side, 0.02)
        box(f'curb{y}', (length, 0.3, 0.35), (0, y - math.copysign(1.85, y), 0.17), mat('curb', (0.7, 0.7, 0.68), rough=0.8), 0.02)

def town(night=False, seed=1, xr=(-110, 110)):
    if night:
        world_color((0.006, 0.010, 0.026), 1.0)
        sun(0.08, (40, 0, 150), (0.5, 0.6, 1.0), 1.0)
    else:
        world_sky(16, 210, 0.22)
        sun(2.4, (58, 0, 215), (1.0, 0.86, 0.66), 1.5)
    ground(color=(0.03, 0.06, 0.03) if night else (0.2, 0.38, 0.12))
    road(night)
    random.seed(seed); i = 0
    for side in (-1, 1):
        for x in range(xr[0], xr[1], 19):
            if side == 1 and -2 < x < 26: continue  # the store's lot
            house(f'h{i}', (x + random.uniform(-1, 1), side * 19, 0), facing=-side, night=night, seed=seed * 100 + i); i += 1
            tree(f't{i}', (x + 9.5, side * 11.5, 0), random.uniform(0.8, 1.1), seed=i)
    for x in range(xr[0], xr[1], 24):
        street_lamp(f'lamp{x}', (x, 8.6, 0), night, facing=1)
    car('car1', (-30, 3.0, 0), (0.6, 0.08, 0.06)); car('car2', (40, -3.0, 0), (0.15, 0.25, 0.5))
    store(night)

def store(night=False, x=12, y=17):
    wall = mat('store_wall', (0.85, 0.84, 0.8), rough=0.8)
    box('store', (22, 12, 7), (x, y, 3.5), wall, 0.05)
    red = mat('store_red', (0.55, 0.03, 0.03), rough=0.5)
    box('store_band', (22.4, 12.4, 1.4), (x, y, 7.4), red, 0.05)
    fy = y - 6.05
    interior = emissive('store_in', (1.0, 0.95, 0.85), 3.0 if night else 1.2)
    for i, wx in enumerate((x - 6.5, x + 5.5)):
        box(f'store_win{i}', (7.5, 0.2, 3.8), (wx, fy, 2.6), interior, 0.0)
        box(f'store_wf{i}', (7.9, 0.3, 4.2), (wx, fy + 0.05, 2.6), mat('alu', (0.5, 0.5, 0.52), rough=0.3, metal=0.8), 0.02)
        for k in range(4):  # shelves silhouettes
            box(f'store_sh{i}{k}', (1.0, 0.1, 2.8), (wx - 2.6 + k * 1.75, fy - 0.12, 2.2), mat('shelf', (0.25, 0.2, 0.18)), 0.0)
    box('store_door', (2.6, 0.2, 3.8), (x - 0.5, fy, 1.9), interior, 0.0)
    sign_m = emissive('sign_red', (1.0, 0.08, 0.06), 8.0 if night else 3.0)
    text_obj('store_sign', '24/7', 1.25, sign_m, (x, fy - 0.3, 7.45), font='anton-latin-400-normal.ttf', extrude=0.08)
    # awning stripes
    for i in range(10):
        c = (0.6, 0.04, 0.04) if i % 2 == 0 else (0.92, 0.92, 0.9)
        box(f'awn{i}', (2.2, 2.4, 0.15), (x - 9.9 + i * 2.2, fy - 1.1, 5.6), mat(f'awn{c}', c, rough=0.7), 0.0, rot=(math.radians(-18), 0, 0))
    if night: point('store_glow', (x, fy - 3, 3), 1500, (1.0, 0.9, 0.8), 2)
    plane('lot', 30, 14, (x, 7.6, 0.02), mat('lot', (0.3, 0.3, 0.31), rough=0.85), rot=(0, 0, 0))

def school_ext():
    world_sky(22, 200, 0.22)
    sun(2.4, (55, 0, 205), (1.0, 0.88, 0.7), 1.5)
    ground(color=(0.2, 0.38, 0.12))
    brick = mat('school_brick', (0.42, 0.17, 0.11), rough=0.9, bump=0.35)
    box('school', (70, 18, 16), (0, 20, 8), brick, 0.05)
    box('school_trim', (70.6, 18.6, 1.0), (0, 20, 16.2), mat('trim', (0.85, 0.83, 0.78), rough=0.7), 0.05)
    box('school_entry', (18, 4, 18), (0, 10.5, 9), mat('school_brick2', (0.5, 0.21, 0.14), rough=0.9, bump=0.3), 0.05)
    text_obj('school_sign', 'SCHOOL', 2.6, mat('sign_white', (0.95, 0.95, 0.92), rough=0.4), (0, 8.4, 14.5), font='anton-latin-400-normal.ttf', extrude=0.2)
    for i in range(3):
        box(f'sdoor{i}', (3.6, 0.3, 6), (-4.2 + i * 4.2, 8.45, 3), emissive('door_glass', (0.9, 0.85, 0.7), 0.5), 0.02)
    for fl in range(2):
        for k in range(-7, 8):
            if abs(k) < 2: continue
            window(f'sw{fl}{k}', (k * 4.4, 10.95, 4.5 + fl * 6.5), 2.8, 3.6, 0, lit=(k + fl) % 3 == 0)
    box('steps', (16, 5, 0.9), (0, 6.5, 0.45), mat('concrete', (0.6, 0.6, 0.58)), 0.02)
    plane('path', 10, 80, (0, -30, 0.02), mat('path', (0.62, 0.6, 0.56), rough=0.85), rot=(0, 0, 0))
    cyl('flagpole', 0.15, 20, (14, 2, 10), mat('alu', (0.5, 0.5, 0.52), rough=0.3, metal=0.8), 8)
    for i, x in enumerate((-30, -20, 20, 30)): tree(f'st{i}', (x, 0, 0), 1.0, seed=40 + i)
    car('bus', (-25, -14, 0), (0.95, 0.7, 0.05))

def hallway(length=70):
    world_color((0.02, 0.02, 0.025), 0.2)
    W, H = 11, 9
    nodes_m = bpy.data.materials.new('floor_check'); nodes_m.use_nodes = True
    nt = nodes_m.node_tree; p = nt.nodes['Principled BSDF']
    ck = nt.nodes.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value = 30
    ck.inputs['Color1'].default_value = (0.75, 0.75, 0.72, 1); ck.inputs['Color2'].default_value = (0.32, 0.32, 0.34, 1)
    nt.links.new(ck.outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.2
    fl = plane('hall_floor', W, length, (0, length / 2 - 10, 0), nodes_m, rot=(0, 0, 0))
    wall = mat('hall_wall', (0.78, 0.76, 0.7), rough=0.85)
    box('hall_wallL', (0.5, length, H), (-W / 2 - 0.25, length / 2 - 10, H / 2), wall, 0.0)
    box('hall_wallR', (0.5, length, H), (W / 2 + 0.25, length / 2 - 10, H / 2), wall, 0.0)
    box('hall_ceil', (W + 1, length, 0.4), (0, length / 2 - 10, H + 0.2), mat('ceil', (0.85, 0.85, 0.85), rough=0.9), 0.0)
    box('hall_end', (W, 0.5, H), (0, length - 10, H / 2), mat('hall_end', (0.6, 0.62, 0.66), rough=0.8), 0.0)
    lk = mat('locker', (0.16, 0.27, 0.42), rough=0.45, metal=0.3)
    vent = mat('vent', (0.05, 0.07, 0.1), rough=0.6)
    for side in (-1, 1):
        x = side * (W / 2 - 0.65)
        for i in range(int(length / 1.3)):
            y = -8 + i * 1.3
            if side == -1 and 8 < y < 14: continue  # wall space for the group photo
            box(f'lk{side}{i}', (1.2, 1.24, 6.0), (x, y, 3.0), lk, 0.03)
            box(f'lkv{side}{i}', (0.05, 0.7, 0.6), (x - side * 0.61, y, 5.2), vent, 0.0)
            box(f'lkh{side}{i}', (0.08, 0.12, 0.45), (x - side * 0.63, y + 0.35, 3.3), mat('alu', (0.5, 0.5, 0.52), rough=0.3, metal=0.8), 0.0)
    for i in range(int(length / 8)):
        y = -6 + i * 8
        box(f'cl{i}', (1.2, 4.0, 0.1), (0, y, H - 0.05), emissive('ceil_light', (1.0, 0.97, 0.9), 12), 0.0)
        area(f'cla{i}', (0, y, H - 0.3), (0, y, 0), 700, (1.0, 0.95, 0.88), 3)
    # the group photo on the left wall (texture made by make_photo.py)
    ph = os.path.join(HERE, 'tex', 'group_photo.png')
    fx = -W / 2 + 0.05
    box('photo_frame', (0.2, 4.6, 3.4), (fx, 11, 4.6), mat('frame', (0.12, 0.08, 0.05), rough=0.4), 0.04)
    plane('photo', 4.2, 3.0, (fx + 0.12, 11, 4.6), img_mat('group_photo', ph, alpha=False, rough=0.35, emit=0.15), rot=(math.radians(90), 0, math.radians(90)))
    text_obj('photo_cap', 'CLASS OF 2026', 0.28, mat('plaque', (0.85, 0.7, 0.3), rough=0.3, metal=0.9), (fx + 0.15, 11, 2.65),
             rot=(math.radians(90), 0, math.radians(90)), font='anton-latin-400-normal.ttf', extrude=0.01)
    box('board', (0.15, 5, 3.2), (fx, 18.5, 4.6), mat('cork', (0.55, 0.4, 0.25), rough=0.95, bump=0.4), 0.03)
    return fl

def court():
    world_color((0.012, 0.02, 0.05), 1.0)
    world_volume(0.012, (0.45, 0.55, 0.9))
    sun(0.06, (35, 0, 140), (0.45, 0.55, 1.0), 1.0)
    ground(color=(0.02, 0.035, 0.02))
    wet = bpy.data.materials.new('court_wet'); wet.use_nodes = True
    nt = wet.node_tree; p = nt.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (0.035, 0.045, 0.06, 1)
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 0.25; n.inputs['Detail'].default_value = 4
    r = nt.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = 0.42; r.inputs['From Max'].default_value = 0.6
    r.inputs['To Min'].default_value = 0.04; r.inputs['To Max'].default_value = 0.5
    nt.links.new(n.outputs['Fac'], r.inputs['Value']); nt.links.new(r.outputs['Result'], p.inputs['Roughness'])
    plane('court', 34, 50, (0, 0, 0.01), wet, rot=(0, 0, 0))
    lm = mat('court_line', (0.7, 0.7, 0.72), rough=0.4)
    for y in (-24, 24): box(f'bl{y}', (34, 0.25, 0.02), (0, y, 0.02), lm, 0.0)
    for x in (-16.9, 16.9): box(f'sl{x}', (0.25, 50, 0.02), (x, 0, 0.02), lm, 0.0)
    box('mid', (34, 0.25, 0.02), (0, 0, 0.02), lm, 0.0)
    cm = mat('court_red', (0.35, 0.03, 0.03), rough=0.3)
    cir = cyl('center', 4, 0.02, (0, 0, 0.02), cm, 40)
    for y, s in ((-24, 1), (24, -1)):
        box(f'key{y}', (8, 12, 0.02), (0, y + s * 6, 0.025), cm, 0.0)
        pole = mat('pole', (0.1, 0.1, 0.12), rough=0.4, metal=0.7)
        cyl(f'hp{y}', 0.25, 11, (0, y - s * 1.5, 5.5), pole, 10)
        box(f'bb{y}', (6, 0.2, 3.6), (0, y + s * 0.2, 10.5), mat('backboard', (0.85, 0.85, 0.86), rough=0.3), 0.05)
        box(f'bbr{y}', (2.2, 0.22, 1.6), (0, y + s * 0.25, 10.0), mat('bbred', (0.6, 0.05, 0.05), rough=0.3), 0.0)
        tor = bpy.data.meshes.new('rim'); bm = bmesh.new(); bmesh.ops.create_circle(bm, segments=24, radius=0.75); bm.to_mesh(tor); bm.free()
        ro = bpy.data.objects.new(f'rim{y}', tor); link(ro); ro.location = (0, y + s * 1.2, 9.2)
        ro.modifiers.new('sk', 'SKIN')
        for v in ro.data.skin_vertices[0].data: v.radius = (0.05, 0.05)
        assign(ro, mat('rim', (0.9, 0.3, 0.05), rough=0.4, metal=0.5))
    # chain-link fence via alpha texture
    from PIL import Image, ImageDraw
    fp = os.path.join(HERE, 'tex', 'chainlink.png')
    if not os.path.exists(fp):
        im = Image.new('RGBA', (256, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for k in range(-256, 512, 32):
            d.line((k, 0, k + 256, 256), fill=(150, 155, 165, 255), width=3); d.line((k, 256, k + 256, 0), fill=(150, 155, 165, 255), width=3)
        im.save(fp)
    fm = bpy.data.materials.new('chain'); fm.use_nodes = True; nt = fm.node_tree; p = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(fp)
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (30, 6, 1); tc = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
    nt.links.new(t.outputs['Color'], p.inputs['Base Color']); nt.links.new(t.outputs['Alpha'], p.inputs['Alpha'])
    p.inputs['Metallic'].default_value = 0.8; p.inputs['Roughness'].default_value = 0.4
    fm.blend_method = 'CLIP'; fm.shadow_method = 'CLIP'
    for i, (w, l, rz) in enumerate(((44, (0, 30, 6), 0), (64, (-21, 0, 6), 90), (64, (21, 0, 6), 90))):
        plane(f'fence{i}', w, 12, l, fm, rot=(math.radians(90), 0, math.radians(rz)))
    # bench
    wood = mat('bench_wood', (0.3, 0.18, 0.1), rough=0.6)
    box('bench', (6, 1.5, 0.3), (-12, -18, 1.8), wood, 0.05)
    spot('bench_light', (-10, -24, 13), (-11, -19.5, 2), 7000, (0.75, 0.85, 1.0), 45, 0.7, 0.5)
    area('bench_fill', (-6, -26, 5), (-11, -20, 3), 250, (0.5, 0.6, 1.0), 6)
    box('bench_back', (6, 0.3, 1.4), (-12, -17.3, 2.9), wood, 0.05)
    for x in (-14.5, -9.5): box(f'bl{x}', (0.3, 1.4, 1.8), (x, -18, 0.9), mat('pole', (0.1, 0.1, 0.12)), 0.02)
    # two tall court lights (cold) + a warm street lamp
    for i, (x, y) in enumerate(((-19, -14), (19, 14))):
        cyl(f'cpole{i}', 0.3, 16, (x, y, 8), mat('pole', (0.1, 0.1, 0.12)), 10)
        box(f'chead{i}', (2.5, 1.0, 0.6), (x, y, 16), emissive('court_lamp', (0.75, 0.85, 1.0), 30), 0.05)
        spot(f'cspot{i}', (x * 0.9, y * 0.9, 15.5), (x * 0.3, y * 0.4, 0), 9000, (0.7, 0.82, 1.0), 80, 0.6, 0.6)
    street_lamp('slamp', (-17, -24, 0), True, (1.0, 0.65, 0.35), 2500, facing=-1)
    for i in range(10):  # far houses with a few lit windows
        house(f'fh{i}', (-90 + i * 20, 62, 0), facing=-1, night=True, seed=300 + i, lit_ratio=0.35)
        tree(f'ft{i}', (-80 + i * 20, 45, 0), 1.2, seed=500 + i)

def abandoned_ext():
    world_color((0.01, 0.016, 0.04), 1.0)
    world_volume(0.02, (0.4, 0.5, 0.9))
    sun(0.5, (30, 0, 160), (0.5, 0.6, 1.0), 1.0)  # moon
    area('moon_fill', (6, -26, 9), (0, -6, 3), 1800, (0.45, 0.55, 1.0), 10)
    area('house_wash', (-8, -4, 14), (0, 12, 6), 2500, (0.35, 0.45, 0.9), 14)
    ground(color=(0.035, 0.04, 0.025))
    wood = mat('old_wood', (0.11, 0.09, 0.075), rough=0.95, bump=0.6)
    box('ahouse', (16, 12, 13), (0, 12, 6.5), wood, 0.03)
    _prism('aroof', 17.5, 13.5, 5, (0, 12, 13), mat('old_roof', (0.04, 0.04, 0.045), rough=0.9, bump=0.5))
    box('porch', (16, 4.5, 0.6), (0, 4, 0.6), wood, 0.03)
    for x in (-7.5, -2.5, 2.5, 7.5): cyl(f'pp{x}', 0.2, 5, (x, 2.2, 3.4), wood, 8)
    box('proof', (17, 5, 0.3), (0, 4, 5.9), wood, 0.03, rot=(math.radians(-8), 0, math.radians(1.5)))
    box('adoor', (2.6, 0.3, 4.3), (0, 5.95, 3.0), mat('door_dark', (0.03, 0.025, 0.02), rough=0.9), 0.02)
    for i, (x, z) in enumerate(((-5, 3.4), (5, 3.4), (-5, 9.5), (5, 9.5))):
        window(f'aw{i}', (x, 5.97, z), 2.4, 2.8, 0, lit=(i == 1), night=True, glow=(0.3, 0.55, 1.0), broken=True)
        for k in range(2):
            box(f'board{i}{k}', (3.2, 0.2, 0.35), (x, 5.8, z - 0.5 + k * 1.0), wood, 0.02, rot=(0, math.radians(10 - k * 22), 0))
    point('inside_glow', (5, 8, 3.4), 400, (0.3, 0.55, 1.0), 1)
    tree('dt1', (-14, 6, 0), 1.3, seed=7, dead=True); tree('dt2', (15, 10, 0), 1.1, seed=8, dead=True)
    # path + broken fence
    plane('apath', 4, 40, (0, -16, 0.02), mat('dirt', (0.06, 0.05, 0.04), rough=1.0, bump=0.4), rot=(0, 0, 0))
    for i in range(14):
        if i in (6, 7): continue
        box(f'af{i}', (0.3, 0.15, random.uniform(1.0, 1.8)), (-13 + i * 2, -5, 0.7), wood, 0.02, rot=(0, math.radians(random.uniform(-15, 15)), 0))
    street_lamp('alamp', (-10, -8, 0), True, (1.0, 0.6, 0.3), 1200, facing=-1)
    for i in range(6):
        house(f'nh{i}', (-70 + i * 28, 40, 0), facing=-1, night=True, seed=600 + i, lit_ratio=0.2)

def control_room(screens):
    """screens: list of 9 png paths for the 3x3 monitor wall (index 4 = his)."""
    world_color((0.002, 0.003, 0.006), 1.0)
    world_volume(0.035, (0.5, 0.6, 1.0))
    conc = mat('concrete_dark', (0.06, 0.065, 0.07), rough=0.9, bump=0.5)
    plane('cr_floor', 30, 30, (0, 0, 0), mat('cr_floor', (0.05, 0.05, 0.055), rough=0.35, bump=0.3), rot=(0, 0, 0))
    box('cr_back', (24, 0.5, 10), (0, 7, 5), conc, 0.0)
    box('cr_left', (0.5, 24, 10), (-10, 0, 5), conc, 0.0)
    box('cr_right', (0.5, 24, 10), (10, 0, 5), conc, 0.0)
    box('cr_ceil', (24, 24, 0.4), (0, 0, 10.2), conc, 0.0)
    # front wall with a doorway (the double stands in it)
    box('cr_frontL', (8, 0.5, 10), (-6, -9, 5), conc, 0.0); box('cr_frontR', (8, 0.5, 10), (6, -9, 5), conc, 0.0)
    box('cr_frontT', (4, 0.5, 3), (0, -9, 8.5), conc, 0.0)
    bezel = mat('bezel', (0.01, 0.01, 0.012), rough=0.3)
    k = 0
    for row in range(3):
        for col in range(3):
            x = (col - 1) * 4.6; z = 7.6 - row * 2.9
            box(f'mon{k}', (4.3, 0.4, 2.65), (x, 6.5, z), bezel, 0.05)
            plane(f'scr{k}', 4.0, 2.3, (x, 6.28, z), img_mat(f'scr{k}', screens[k], alpha=False, emit=2.2 if k != 4 else 2.8, rough=0.2))
            k += 1
    box('desk', (15, 3.4, 0.3), (0, 4.4, 2.9), mat('desk', (0.08, 0.075, 0.07), rough=0.5), 0.03)
    for x in (-7, 7): box(f'dl{x}', (0.3, 3, 2.8), (x, 4.4, 1.4), mat('desk', (0.08, 0.075, 0.07)), 0.02)
    box('kbd', (2.6, 0.9, 0.12), (0, 3.9, 3.1), mat('kbd', (0.03, 0.03, 0.03), rough=0.4), 0.03)
    box('chair', (2.2, 2.2, 0.4), (1.5, 1.2, 2.0), mat('chair', (0.03, 0.03, 0.035), rough=0.5), 0.1)
    box('chairb', (2.2, 0.35, 2.6), (1.5, 2.2, 3.4), mat('chair', (0.03, 0.03, 0.035)), 0.1)
    # cork board with red string on the left wall
    box('cork2', (0.2, 6, 3.6), (-9.7, 2, 5.5), mat('cork', (0.4, 0.28, 0.17), rough=0.95, bump=0.4), 0.02)
    random.seed(4)
    for i in range(8):
        box(f'pin{i}', (0.05, 0.9, 1.1), (-9.55, -0.5 + (i % 4) * 1.6, 4.5 + (i // 4) * 1.8), mat('paper', (0.85, 0.83, 0.76), rough=0.9), 0.0,
            rot=(math.radians(random.uniform(-8, 8)), 0, 0))
    area('mon_fill', (0, 2.5, 6), (0, -6, 3.5), 900, (0.35, 0.55, 1.0), 9)
    point('red_prac', (-8, -6, 8.5), 120, (1.0, 0.05, 0.03), 0.4)
