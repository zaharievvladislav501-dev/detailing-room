# Environments for Episode 2. Every set is a function so each shot rebuilds the same place.
import bpy, math, random, os
from lib import *
from lib import _mats, _vis
from sets import _prism, ground, window, house, tree, street_lamp, car, road

def tex(n): return os.path.join(TEX, n)

def wave_mat(name, color, rough=0.5, metal=0.6, scale=6.0, strength=0.6, rust=None):
    """Corrugated metal: wave bands as bump, optional rust mixed by noise."""
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']
    p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    w = nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = scale; w.wave_profile = 'SIN'
    co = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(co.outputs['Object'], w.inputs['Vector'])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength
    nt.links.new(w.outputs['Fac'], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    if rust:
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3.0; n.inputs['Detail'].default_value = 8
        r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = 0.45; r.color_ramp.elements[1].position = 0.62
        r.color_ramp.elements[0].color = (*color, 1); r.color_ramp.elements[1].color = (*rust, 1)
        nt.links.new(n.outputs['Fac'], r.inputs['Fac']); nt.links.new(r.outputs['Color'], p.inputs['Base Color'])
    else:
        p.inputs['Base Color'].default_value = (*color, 1)
    _mats[name] = m; return m

def glass_mat(name='podglass', tint=(0.9, 0.5, 0.5)):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*tint, 1); p.inputs['Roughness'].default_value = 0.04
    p.inputs['Alpha'].default_value = 0.16
    try: p.inputs['Specular IOR Level'].default_value = 1.0
    except Exception: pass
    m.blend_method = 'BLEND'; m.shadow_method = 'NONE'; m.show_transparent_back = False
    _mats[name] = m; return m

# ============================================================ A — his bedroom, morning
def bedroom():
    world_color((0.55, 0.62, 0.75), 0.25)
    wall = mat('bed_wall', (0.62, 0.68, 0.76), rough=0.9, bump=0.05)
    wood = mat('floor_wood', (0.42, 0.27, 0.15), rough=0.45, bump=0.15)
    plane('bfloor', 30, 30, (0, 2, 0), wood, rot=(0, 0, 0))
    box('bwall_back', (20, 0.4, 11), (0, 9, 5.5), wall, 0.0)
    box('bwall_front', (20, 0.4, 11), (0, -12, 5.5), wall, 0.0)
    box('bwall_right', (0.4, 22, 11), (9, -1.5, 5.5), wall, 0.0)
    # left wall with a window opening (sun comes through it)
    box('bwl_a', (0.4, 8, 11), (-9, 5, 5.5), wall, 0.0); box('bwl_b', (0.4, 8, 11), (-9, -8.5, 5.5), wall, 0.0)
    box('bwl_low', (0.4, 6, 3.2), (-9, -1.5, 1.6), wall, 0.0); box('bwl_top', (0.4, 6, 2.6), (-9, -1.5, 9.7), wall, 0.0)
    fr = mat('winframe', (0.92, 0.92, 0.9), rough=0.6)
    for y in (-4.5, -1.5, 1.5): box(f'bwf{y}', (0.5, 0.25, 5.2), (-9, y, 5.8), fr, 0.02)
    box('bwf_mid', (0.5, 6, 0.25), (-9, -1.5, 5.8), fr, 0.02)
    box('bceil', (20, 22, 0.4), (0, -1.5, 11.2), mat('ceil', (0.85, 0.85, 0.85), rough=0.9), 0.0)
    # bed: pillow at +Y, his legs toward -Y
    bedw = mat('bedframe', (0.12, 0.09, 0.07), rough=0.6)
    box('bed_frame', (5.6, 9.6, 1.2), (0, 3.6, 0.9), bedw, 0.08)
    box('bed_head', (5.8, 0.5, 4.2), (0, 8.5, 2.1), bedw, 0.1)
    box('mattress', (5.2, 9.0, 0.8), (0, 3.6, 1.85), mat('sheet', (0.9, 0.9, 0.92), rough=0.9, bump=0.1), 0.25)
    box('pillow', (3.4, 1.6, 0.7), (0, 7.2, 2.55), mat('pillow', (0.95, 0.95, 0.97), rough=0.9, bump=0.1), 0.3)
    box('blanket', (5.4, 5.4, 0.55), (0, 0.9, 2.35), mat('blanket', (0.1, 0.16, 0.32), rough=0.95, bump=0.25, sheen=0.4), 0.22)
    # nightstand + the clock
    box('nstand', (2.4, 2.2, 2.4), (4.4, 7.0, 1.2), bedw, 0.06)
    box('clock_body', (1.6, 0.7, 0.8), (4.4, 6.6, 2.8), mat('clockb', (0.02, 0.02, 0.022), rough=0.3), 0.08)
    plane('clock_face', 1.4, 0.7, (4.4, 6.24, 2.82), img_mat('clockface', tex('clock824.png'), emit=3.0, alpha=False), rot=(math.radians(90), 0, 0))
    point('clock_glow', (4.4, 5.6, 2.9), 25, (1.0, 0.1, 0.05), 0.2)
    # desk, posters, rug
    box('desk', (5, 2.4, 0.25), (6.2, -5, 3.0), bedw, 0.03)
    for x in (4.0, 8.4): box(f'dleg{x}', (0.25, 2.2, 2.9), (x, -5, 1.45), bedw, 0.0)
    box('laptop', (2.0, 1.4, 0.1), (6.0, -5.0, 3.18), mat('lap', (0.3, 0.3, 0.32), rough=0.3, metal=0.6), 0.03)
    for i, (x, z, col) in enumerate(((-3.5, 6.2, (0.85, 0.2, 0.15)), (3.2, 6.6, (0.15, 0.3, 0.6)))):
        plane(f'poster{i}', 3.0, 4.0, (x, 8.78, z), mat(f'poster{i}', col, rough=0.7), rot=(math.radians(90), 0, 0))
    plane('rug', 7, 5, (-1.0, -4.0, 0.02), mat('rug', (0.55, 0.12, 0.1), rough=1.0, bump=0.4), rot=(0, 0, 0))
    # morning light: low sun through the window + cool sky fill
    sun(3.2, (62, 0, -62), (1.0, 0.84, 0.62), 1.2)
    area('win_sky', (-8.4, -1.5, 6), (0, 2, 2), 900, (0.65, 0.78, 1.0), 6)
    area('room_fill', (4, -9, 9), (0, 3, 2), 500, (1.0, 0.92, 0.85), 8)
    world_volume(0.006, (1.0, 0.95, 0.85))

# ============================================================ B — his street (day) and the warehouse lot (dusk)
def water_tower(loc, night=False):
    m = mat('tower', (0.55, 0.56, 0.58) if not night else (0.12, 0.12, 0.13), rough=0.6, metal=0.4)
    x, y = loc
    for dx, dy in ((-3, -3), (3, -3), (-3, 3), (3, 3)):
        cyl(f'tleg{dx}{dy}', 0.35, 24, (x + dx, y + dy, 12), m, 8)
    cyl('ttank', 6, 9, (x, y, 28), m, 24)
    cyl('troof', 6.4, 3, (x, y, 34), m, 24, r2=0.4)
    text_obj('ttxt', 'TOWN', 3.0, mat('tower_txt', (0.08, 0.08, 0.09)), (x, y - 6.05, 28.2))

def street_day():
    world_sky(18, 210, 0.22)
    sun(2.4, (58, 0, 215), (1.0, 0.86, 0.66), 1.5)
    ground(color=(0.2, 0.38, 0.12)); road(False)
    random.seed(5)
    # his house (front faces -Y, door at x≈-2.6, y≈14)
    house('home', (0, 19, 0), facing=-1, col=(0.86, 0.78, 0.62), seed=31)
    for i, x in enumerate((-38, -19, 19, 38, 57, -57)):
        house(f'nh{i}', (x, 19, 0), facing=-1, seed=40 + i)
        house(f'sh{i}', (x + 9, -19, 0), facing=1, seed=60 + i)
        tree(f'tr{i}', (x + 9.5, 11.5, 0), random.uniform(0.85, 1.1), seed=i)
    for x in range(-60, 70, 24): street_lamp(f'lamp{x}', (x, 8.6, 0), False, facing=1)
    car('car1', (-24, 3.0, 0), (0.6, 0.08, 0.06)); car('car2', (30, -3.0, 0), (0.15, 0.25, 0.5))
    plane('walk', 3.4, 7, (-2.6, 10.5, 0.03), mat('concrete', (0.6, 0.6, 0.58), rough=0.9), rot=(0, 0, 0))
    water_tower((-40, 80))

def warehouse_lot():
    """Dusk. The warehouse front faces -Y at y=0; its small door is at x=-6."""
    world_sky(2, 250, 0.10)
    sun(1.6, (86, 0, 250), (1.0, 0.45, 0.2), 2.0)
    world_volume(0.012, (0.9, 0.6, 0.45))
    ground(color=(0.08, 0.075, 0.06), rough=0.95, name='lot')
    plane('lot_asph', 120, 50, (0, -20, 0.01), mat('lot_asph', (0.07, 0.07, 0.075), rough=0.6, bump=0.3), rot=(0, 0, 0))
    metal = wave_mat('corr', (0.32, 0.33, 0.33), rough=0.55, metal=0.5, scale=5, strength=0.5, rust=(0.3, 0.12, 0.05))
    box('wh_body', (44, 30, 16), (0, 15, 8), metal, 0.0)
    _prism('wh_roof', 46, 31, 5, (0, 15, 16), wave_mat('corr_roof', (0.2, 0.2, 0.21), scale=5, rust=(0.25, 0.1, 0.04)))
    for i in range(8):  # high windows, some broken
        x = -18 + i * 5.2
        lit = i in (2, 5)
        window(f'whw{i}', (x, -0.05, 12.5), 3.2, 2.4, 0, lit=lit, night=True, glow=(1.0, 0.55, 0.25), broken=True)
    box('wh_bigdoor', (12, 0.4, 10), (8, -0.1, 5), wave_mat('corr_door', (0.24, 0.12, 0.06), scale=9, rust=(0.4, 0.15, 0.05)), 0.02)
    box('wh_door', (2.6, 0.3, 4.6), (-6, -0.15, 2.3), mat('door_metal', (0.18, 0.2, 0.2), rough=0.5, metal=0.7, bump=0.4), 0.02)
    plane('wh_sym', 2.2, 2.2, (-6, -0.32, 2.6), img_mat('sym_spray', tex('sym_spray.png'), rough=0.8), rot=(math.radians(90), 0, 0))
    plane('wh_sign', 3.2, 1.6, (-11, -0.3, 4.6), img_mat('sign', tex('sign_keep_out.png'), alpha=False, rough=0.8), rot=(math.radians(90), 0, 0))
    box('wh_lampbox', (1.2, 0.6, 0.5), (-6, -0.6, 5.6), mat('lampbox', (0.1, 0.1, 0.1), rough=0.5), 0.05)
    box('wh_bulb', (0.8, 0.1, 0.25), (-6, -0.92, 5.45), emissive('wh_bulb', (1.0, 0.6, 0.3), 30), 0.0)
    spot('wh_lamp', (-6, -1.5, 5.4), (-6, -3, 0), 2500, (1.0, 0.6, 0.3), 100, 0.7, 0.3)
    bar = mat('barrel', (0.35, 0.08, 0.05), rough=0.6, metal=0.3, bump=0.2)
    for i, (x, y) in enumerate(((-15, -3), (-16.4, -3.4), (-15.6, -4.8), (14, -4))): cyl(f'barrel{i}', 0.9, 2.6, (x, y, 1.3), bar, 16)
    # chain-link fence on posts
    fm = img_mat('chain', tex('chainlink.png'), rough=0.4, extend='REPEAT')
    for x0 in (-30, 18):
        plane(f'fence{x0}', 14, 5, (x0 + 7, -16, 2.5), fm)
        for k in range(3): cyl(f'fp{x0}{k}', 0.12, 5.4, (x0 + k * 7, -16, 2.7), mat('fpost', (0.3, 0.3, 0.3), metal=0.8), 8)
    street_lamp('lotlamp', (-24, -10, 0), True, (1.0, 0.6, 0.3), 1500, facing=-1)
    area('lot_fill', (10, -30, 12), (-4, 0, 4), 1500, (0.55, 0.6, 1.0), 16)
    for i in range(4): house(f'fh{i}', (-80 + i * 34, -70, 0), facing=1, seed=90 + i, night=True, lit_ratio=0.5)
    water_tower((60, 70), night=True)

# ============================================================ C — inside the warehouse
def warehouse_int():
    """Hall: x −20..20, y 0..40, roof 18. The old metal door to the elevator is at (0, 39.6)."""
    world_color((0.02, 0.02, 0.025), 1.0)
    world_volume(0.03, (0.9, 0.85, 0.75))
    conc = mat('wh_floor', (0.12, 0.115, 0.11), rough=0.45, bump=0.4)
    plane('whi_floor', 60, 60, (0, 20, 0), conc, rot=(0, 0, 0))
    wallm = wave_mat('corr_in', (0.16, 0.16, 0.16), rough=0.7, metal=0.4, scale=5, rust=(0.2, 0.08, 0.03))
    box('whi_L', (0.5, 44, 18), (-20, 20, 9), wallm, 0.0); box('whi_R', (0.5, 44, 18), (20, 20, 9), wallm, 0.0)
    box('whi_back', (40, 0.5, 18), (0, 40, 9), wallm, 0.0); box('whi_front', (40, 0.5, 18), (0, -0.5, 9), wallm, 0.0)
    box('whi_roof', (42, 44, 0.4), (0, 20, 18.3), wallm, 0.0)
    beam = mat('beam', (0.18, 0.08, 0.04), rough=0.6, metal=0.7, bump=0.3)
    for y in range(4, 40, 8):
        for x in (-10, 10): box(f'col{x}{y}', (0.8, 0.8, 18), (x, y, 9), beam, 0.02)
        box(f'truss{y}', (40, 0.6, 0.9), (0, y, 16.5), beam, 0.02)
        box(f'trussd{y}', (0.3, 0.3, 14), (0, y, 15.2), beam, 0.0, rot=(0, math.radians(72), 0))
    # broken windows high on the left wall: hard light shafts into the dust
    for i, y in enumerate((8, 18, 28)):
        box(f'whi_win{i}', (0.7, 5, 3), (-20, y, 13), emissive('daylight_win', (1.0, 0.75, 0.5), 3.0), 0.0)
        spot(f'shaft{i}', (-19.3, y, 13.5), (2, y + 2, 0), 14000, (1.0, 0.72, 0.45), 20, 0.25, 0.1)
    # machinery, crates, pipes, hanging chains
    mm = mat('machine', (0.2, 0.24, 0.22), rough=0.5, metal=0.6, bump=0.3)
    for i, (x, y, w, d, h) in enumerate(((-15, 10, 5, 4, 5), (-14, 24, 6, 5, 7), (15, 14, 5, 8, 4), (14, 30, 4, 4, 6))):
        box(f'mach{i}', (w, d, h), (x, y, h / 2), mm, 0.1)
        cyl(f'pipe{i}', 0.4, 10, (x, y, h + 3), mat('pipe', (0.3, 0.28, 0.25), rough=0.4, metal=0.8), 12)
    crate = mat('crate', (0.35, 0.24, 0.12), rough=0.85, bump=0.4)
    for i, (x, y, s) in enumerate(((6, 6, 2.4), (7.5, 8.5, 2.0), (-6, 30, 2.6), (-7, 33, 2.2), (6.5, 33, 2.0))):
        box(f'crate{i}', (s, s, s), (x, y, s / 2), crate, 0.05)
    for i, (x, y) in enumerate(((-4, 14), (3, 22), (-2, 30))): cyl(f'chain{i}', 0.06, 8, (x, y, 14), mat('chainm', (0.2, 0.2, 0.2), metal=0.9), 6)
    pl = mat('puddle', (0.03, 0.03, 0.035), rough=0.05)
    for i, (x, y, s) in enumerate(((-3, 10, 4), (4, 20, 3), (-1, 27, 5))): plane(f'puddle{i}', s, s * 0.6, (x, y, 0.02), pl, rot=(0, 0, 0))
    # the dark corridor at the back and the old door that hides the elevator
    box('corr_L', (0.4, 8, 10), (-4, 36, 5), wallm, 0.0); box('corr_R', (0.4, 8, 10), (4, 36, 5), wallm, 0.0)
    box('corr_top', (8.4, 8, 0.4), (0, 36, 10), wallm, 0.0)
    for i, y in enumerate((33, 37)):
        box(f'cl{i}', (1.6, 0.3, 0.1), (0, y, 9.7), emissive('cold_tube', (0.7, 0.85, 1.0), 6), 0.0)
        point(f'clp{i}', (0, y, 9.0), 160, (0.7, 0.85, 1.0), 0.3)
    area('whi_fill', (0, 2, 10), (0, 25, 2), 2600, (0.6, 0.7, 1.0), 14)
    for i, (x, y) in enumerate(((-5, 12), (6, 18), (-4, 26))):  # hanging work lamps
        cyl(f'hl{i}', 0.6, 0.5, (x, y, 9.5), mat('lampshade', (0.1, 0.1, 0.1), metal=0.7), 12, r2=0.2)
        sphere(f'hlb{i}', 0.25, (x, y, 9.15), emissive('hlbulb', (1.0, 0.7, 0.4), 30))
        point(f'hlp{i}', (x, y, 8.8), 700, (1.0, 0.65, 0.35), 0.3)

def elevator_door(x0=0, y0=39.6):
    dm = mat('olddoor', (0.22, 0.2, 0.18), rough=0.6, metal=0.7, bump=0.5)
    L = box('odoorL', (1.6, 0.3, 6), (x0 - 0.8, y0 - 0.3, 3), dm, 0.02)
    R = box('odoorR', (1.6, 0.3, 6), (x0 + 0.8, y0 - 0.3, 3), dm, 0.02)
    return L, R

# ============================================================ D — the elevator car
def elevator(shaft=True):
    """Car interior x −3..3, y 0..6, z 0..9; doors at y=0 (camera inside looks at +Y to see him, or -Y to see doors)."""
    world_color((0.0, 0.0, 0.0), 0.0)
    st = mat('steel', (0.5, 0.5, 0.52), rough=0.3, metal=0.9, bump=0.15)
    plane('el_floor', 6, 6, (0, 3, 0), mat('el_floorm', (0.1, 0.1, 0.11), rough=0.5, bump=0.5), rot=(0, 0, 0))
    box('el_back', (6.4, 0.3, 9), (0, 6.15, 4.5), st, 0.0)
    box('el_L', (0.3, 6.4, 9), (-3.15, 3, 4.5), st, 0.0); box('el_R', (0.3, 6.4, 9), (3.15, 3, 4.5), st, 0.0)
    box('el_ceil', (6.4, 6.4, 0.3), (0, 3, 9.15), st, 0.0)
    box('el_light', (4, 0.4, 0.05), (0, 3, 8.98), emissive('el_tube', (1.0, 0.95, 0.9), 5), 0.0)
    pt = point('el_lamp', (0, 3, 8.2), 600, (1.0, 0.95, 0.9), 1.5)
    box('el_rail', (0.15, 6, 0.15), (-2.95, 3, 3.6), st, 0.02)
    box('el_panel', (0.1, 1.0, 2.0), (2.98, 1.0, 4.4), mat('panel', (0.05, 0.05, 0.05), rough=0.3), 0.02)
    plane('el_lvl', 0.8, 0.2, (2.92, 1.0, 5.0), img_mat('lvl', tex('lvl.png'), emit=3, alpha=False), rot=(math.radians(90), 0, math.radians(-90)))
    dm = mat('el_doorm', (0.42, 0.42, 0.44), rough=0.25, metal=0.9)
    L = box('el_dL', (3.0, 0.2, 8.6), (-1.5, -0.35, 4.3), dm, 0.0)
    R = box('el_dR', (3.0, 0.2, 8.6), (1.5, -0.35, 4.3), dm, 0.0)
    box('el_frontL', (3, 0.3, 9), (-4.5, 0.0, 4.5), st, 0.0); box('el_frontR', (3, 0.3, 9), (4.5, 0.0, 4.5), st, 0.0)
    # the shaft wall outside the doors: light bands that slide up past the gap while the car descends
    bands = []
    if not shaft: return L, R, bands, pt
    for i in range(4):
        b = box(f'shaft_band{i}', (6, 0.2, 0.6), (0, -1.2, -6 + i * 7), emissive('band', (1.0, 0.25, 0.15), 8), 0.0)
        bands.append(b)
    box('shaft_wall', (8, 0.2, 40), (0, -1.6, 4.5), mat('shaftw', (0.03, 0.03, 0.03), rough=0.8), 0.0)
    return L, R, bands, pt

# ============================================================ E — the facility: memory chamber + the big screen
POD_X = (-9, -3, 3, 9)
POD_LABELS = ['19', '24-A', 'EMPTY', '07', '24-B', '31', '24-C', 'EMPTY']
POD_KIND = ['grey', 'copy', None, 'grey', 'copy', 'grey', 'copy', None]
def facility(screen_img='file24.png', feed=False):
    """Hall x −16..16, y −10..30. Pods in two rows (y=6 and y=14); the big screen on the back wall (y=29.6)."""
    world_color((0.0, 0.0, 0.0), 0.0)
    world_volume(0.03, (1.0, 0.4, 0.35))
    fl = mat('fac_floor', (0.02, 0.02, 0.022), rough=0.12, metal=0.3, bump=0.05)
    plane('fac_floor', 60, 60, (0, 10, 0), fl, rot=(0, 0, 0))
    wall = wave_mat('fac_wall', (0.06, 0.065, 0.07), rough=0.45, metal=0.8, scale=1.2, strength=0.3)
    box('fac_back', (34, 0.5, 16), (0, 30, 8), wall, 0.0)
    box('fac_frontL', (14, 0.5, 16), (-10, -10, 8), wall, 0.0); box('fac_frontR', (14, 0.5, 16), (10, -10, 8), wall, 0.0)
    box('fac_frontT', (6, 0.5, 8), (0, -10, 12), wall, 0.0)
    box('lift_glow', (8, 0.3, 9), (0, -16, 4.5), emissive('lift_white', (1.0, 0.96, 0.9), 4), 0.0)
    box('lift_L', (0.3, 6, 9), (-3, -13, 4.5), mat('steel', (0.5, 0.5, 0.52), rough=0.3, metal=0.9), 0.0)
    box('lift_R', (0.3, 6, 9), (3, -13, 4.5), mat('steel', (0.5, 0.5, 0.52), rough=0.3, metal=0.9), 0.0)
    plane('lift_floor', 6, 6, (0, -13, 0.01), mat('el_floorm', (0.1, 0.1, 0.11), rough=0.5), rot=(0, 0, 0))
    point('lift_lamp', (0, -13, 8), 900, (1.0, 0.96, 0.9), 1.0)
    box('fac_L', (0.5, 42, 16), (-16, 10, 8), wall, 0.0); box('fac_R', (0.5, 42, 16), (16, 10, 8), wall, 0.0)
    box('fac_ceil', (34, 42, 0.4), (0, 10, 16.2), wall, 0.0)
    for y in (-2, 10, 22):
        for x in (-15.6, 15.6): box(f'rib{x}{y}', (0.6, 1.0, 16), (x, y, 8), mat('rib', (0.03, 0.03, 0.035), metal=0.9, rough=0.4), 0.05)
    # pods
    gl = glass_mat(); ring = emissive('pod_ring', (1.0, 0.08, 0.05), 4); capm = mat('podcap', (0.05, 0.05, 0.055), rough=0.3, metal=0.9)
    pods = []
    k = 0
    for row, y in enumerate((6, 14)):
        for x in POD_X:
            cyl(f'pod_base{k}', 2.0, 1.0, (x, y, 0.5), capm, 32); cyl(f'pod_top{k}', 2.0, 1.0, (x, y, 9.5), capm, 32)
            cyl(f'pod_ring{k}', 2.05, 0.15, (x, y, 1.05), ring, 32); cyl(f'pod_ringt{k}', 2.05, 0.15, (x, y, 8.95), ring, 32)
            cyl(f'pod_glass{k}', 1.8, 8.0, (x, y, 5.0), gl, 32)
            point(f'pod_l{k}', (x, y - 0.6, 7.5), 260, (1.0, 0.12, 0.08), 0.6)
            plane(f'pod_lab{k}', 1.2, 0.3, (x, y - 2.06, 0.55), img_mat(f'podlab{k}', tex(f'pod_{POD_LABELS[k]}.png'), emit=2, alpha=False), rot=(math.radians(90), 0, 0))
            pods.append((x, y)); k += 1
    # big screen + side monitors + security cameras
    box('bigscr_frame', (15, 0.5, 8.8), (0, 29.5, 8.2), mat('bezel', (0.01, 0.01, 0.012), rough=0.3), 0.05)
    scr = plane('bigscr', 14, 7.9, (0, 29.2, 8.2), img_mat('bigscr_img', tex(screen_img), emit=2.4, alpha=False, rough=0.2), rot=(math.radians(90), 0, 0))
    for i, (x, z) in enumerate(((-11.5, 10.4), (-11.5, 6.6), (11.5, 10.4), (11.5, 6.6))):
        box(f'mon{i}', (4.6, 0.4, 3.0), (x, 29.6, z), mat('bezel', (0.01, 0.01, 0.012)), 0.05)
        plane(f'mscr{i}', 4.3, 2.6, (x, 29.35, z), img_mat(f'msc{i}', tex(f'screen{(i * 2) % 9}.png'), emit=1.6, alpha=False), rot=(math.radians(90), 0, 0))
    plane('fac_sym', 4, 4, (0, 29.2, 14.0), img_mat('symglow', tex('sym_glow.png'), emit=4), rot=(math.radians(90), 0, 0))
    for i, (x, y) in enumerate(((-15.4, 28), (15.4, 28), (-15.4, -8))):
        box(f'secam{i}', (0.9, 0.5, 0.5), (x - math.copysign(0.4, x), y, 14), mat('cam_body', (0.8, 0.8, 0.8), rough=0.4), 0.05)
        sphere(f'secled{i}', 0.07, (x - math.copysign(0.9, x), y - 0.2, 14), emissive('rec_led', (1, 0, 0), 30))
    box('console', (10, 2.4, 3.0), (0, 25.5, 1.5), mat('console', (0.04, 0.04, 0.045), rough=0.4, metal=0.6), 0.06)
    box('console_glow', (9, 0.1, 0.12), (0, 24.28, 2.9), emissive('cglow', (1.0, 0.2, 0.15), 6), 0.0)
    # electronic door behind him (he came through it) and emergency lights
    box('fac_door', (6.2, 0.4, 8), (0, -9.4, 4), mat('door_dark', (0.03, 0.03, 0.035), rough=0.4, metal=0.8), 0.05)
    for i, x in enumerate((-12, 12)):
        box(f'emer{i}', (1.0, 0.4, 0.5), (x, 29.4, 14.5), emissive('emer', (1.0, 0.05, 0.02), 20), 0.05)
        spot(f'emer_spot{i}', (x, 28.5, 14.5), (x * 0.3, 8, 0), 6000, (1.0, 0.06, 0.03), 70, 0.6, 0.4)
    area('fac_key', (0, -6, 14), (0, 14, 3), 600, (1.0, 0.25, 0.2), 20)
    area('scr_wash', (0, 27.5, 8), (0, 0, 3), 1100, (0.55, 0.65, 1.0), 12)
    return scr, pods

def pod_figure(name, x, y, kind):
    """kind: 'copy' (looks like him, eyes shut), 'grey' (an anonymous figure) or None (empty)."""
    if kind is None: return None
    if kind == 'copy':
        c = make_double(name); face(c, 1, 'blink', 'neutral')
    else:
        c = build_char(name, (0.55, 0.55, 0.57), (0.3, 0.3, 0.32), pants=(0.25, 0.25, 0.27), shoe=(0.3, 0.3, 0.3),
                       hair='curly', hair_col=(0.08, 0.08, 0.09), hair_seed=hash(name) % 50, mouth_default='neutral', eyes_default='blink')
    c.root.location = (x, y, 1.0); c.root.rotation_euler = (0, 0, 0)
    rot(c.neck, 1, (8, 0, 0))
    for o in (c.shL, c.shR): o.rotation_euler = (0, 0, 0)
    return c

# ============================================================ F — the lake at night
def lake():
    """Dock runs from the shore (y=−30) out to y=−4; its end platform is at y≈−2..−6. Moon toward +Y."""
    world_color((0.008, 0.012, 0.03), 1.0)
    world_volume(0.018, (0.55, 0.65, 1.0))
    sun(1.1, (75, 0, 180), (0.6, 0.7, 1.0), 0.8)   # moonlight from behind the lake
    wm = bpy.data.materials.new('water'); wm.use_nodes = True; p = wm.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (0.005, 0.012, 0.025, 1); p.inputs['Roughness'].default_value = 0.03
    p.inputs['Metallic'].default_value = 0.0
    try: p.inputs['Specular IOR Level'].default_value = 1.0
    except Exception: pass
    nt = wm.node_tree; n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.2; n.inputs['Detail'].default_value = 4
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.12
    nt.links.new(n.outputs['Fac'], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    plane('water', 600, 600, (0, 250, 0), wm, rot=(0, 0, 0))
    shore = mat('shore', (0.02, 0.03, 0.015), rough=0.95, bump=0.4)
    plane('shoreg', 400, 120, (0, -88, 0.25), shore, rot=(0, 0, 0))
    # moon + its glitter on the water
    sphere('moon', 9, (-30, 300, 70), emissive('moon', (0.9, 0.95, 1.0), 14), sub=3)
    plane('moonpath', 14, 240, (-12, 150, 0.02), emissive('moonpath', (0.35, 0.45, 0.7), 0.25), rot=(0, 0, 0))
    # pine forest around the lake
    pine = mat('pine', (0.01, 0.025, 0.018), rough=0.9, bump=0.3); trunk = mat('pinetrunk', (0.03, 0.02, 0.015), rough=0.9)
    random.seed(12)
    def pinetree(i, x, y, s):
        cyl(f'pt{i}', 0.5 * s, 4 * s, (x, y, 2 * s), trunk, 6)
        for k in range(3): cyl(f'pc{i}_{k}', (3.4 - k * 0.9) * s, (6 - k) * s, (x, y, (5 + k * 4) * s), pine, 8, r2=0.1)
    i = 0
    for x in range(-150, 151, 9):   # far shore
        pinetree(i, x + random.uniform(-3, 3), 230 + random.uniform(-10, 10), random.uniform(1.8, 2.8)); i += 1
    for side in (-1, 1):            # near shore, either side of the dock
        for k in range(14):
            pinetree(i, side * random.uniform(18, 80), random.uniform(-70, -32), random.uniform(1.2, 1.8)); i += 1
    for k in range(10):             # side shores
        for side in (-1, 1): pinetree(i, side * random.uniform(110, 150), random.uniform(-20, 200), random.uniform(1.6, 2.4)); i += 1
    # the dock
    wood = mat('dock_wood', (0.16, 0.11, 0.07), rough=0.8, bump=0.5)
    for k in range(26):
        box(f'plank{k}', (5.2, 0.92, 0.25), (0, -30 + k * 1.0, 1.0), wood, 0.03, rot=(0, 0, math.radians(random.uniform(-1.5, 1.5))))
    for y in range(-30, -3, 4):
        for x in (-2.4, 2.4): cyl(f'post{x}{y}', 0.25, 3.4, (x, y, 0.0), wood, 8)
    box('dock_end', (9, 5, 0.3), (0, -2.2, 1.0), wood, 0.03)
    for x in (-4.3, 4.3):
        for y in (-4.4, 0.2): cyl(f'epost{x}{y}', 0.3, 4.2, (x, y, 0.6), wood, 8)
    box('rowboat', (2.6, 6, 0.9), (7.5, -9, 0.35), mat('boat', (0.18, 0.08, 0.05), rough=0.7), 0.35, rot=(0, math.radians(6), math.radians(20)))
    # lantern on the dock post (warm practical)
    box('lantern', (0.4, 0.4, 0.6), (-4.3, 0.2, 3.0), emissive('lantern', (1.0, 0.6, 0.3), 6), 0.05)
    point('lantern_l', (-4.3, -0.2, 3.0), 120, (1.0, 0.6, 0.3), 0.3)
    # moon rim on the figures, a cool fill from the shore
    area('moon_rim', (-6, 30, 12), (0, -2, 4), 2200, (0.6, 0.72, 1.0), 10)
    area('shore_fill', (4, -22, 7), (0, -2, 4), 260, (0.4, 0.5, 0.9), 10)
