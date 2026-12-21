# Shot list for Episode 2 — The Replacement. Usage: blender -b -P shots.py -- <shot> [test [frames]]
# Each shot builds its set, cast, animation and camera, and returns its frame count.
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from lib import _mats, _vis
from sets2 import *

def F(sec): return int(round(sec * FPS)) + 1   # seconds inside the shot -> frame (1-based)

# voice line start times on the film's timeline (seconds); audio/make_audio.py uses the same table
VO_AT = {'01': 3.0, '02': 8.5, '03': 10.6, '04': 13.1, '05': 26.1, '06': 49.6, '07': 52.8, '08': 56.2, '09': 60.9, '10': 63.3}
SHOT_AT = {}
def at(shot_start, vo): return F(VO_AT[vo] - shot_start)

def H(deg): return (math.sin(math.radians(deg)), -math.cos(math.radians(deg)))   # heading -> facing vector
def around(pos, heading, dist, off=0.0, z=5.0):
    """A point `dist` in front of a character facing `heading`, swung `off` degrees around him."""
    hx, hy = H(heading + off); return (pos[0] + hx * dist, pos[1] + hy * dist, z)

def sit(ch, f, seat_z=1.95):
    loc(ch.root, f, (ch.root.location.x, ch.root.location.y, seat_z - 1.75))
    rot(ch.hipL, f, (-88, 0, -4)); rot(ch.hipR, f, (-88, 0, 4))

def cam_move(c, f0, f1, p0, p1, t0=None, t1=None, interp='BEZIER'):
    loc(c, f0, p0, interp); loc(c, f1, p1, interp)
    if t0 is not None:
        t = cam_target(c); loc(t, f0, t0, interp); loc(t, f1, t1, interp)

def shake(c, f0, f1, amt=0.04, every=2, seed=3):
    import random; random.seed(seed); b = c.location.copy(); f = f0
    while f <= f1:
        loc(c, f, (b.x + random.uniform(-amt, amt), b.y, b.z + random.uniform(-amt, amt)), 'LINEAR'); f += every

def hide_char(prefix, frame, show):
    for o in bpy.data.objects:
        if o.name.startswith(prefix) and o.type in ('MESH', 'META', 'FONT') and not ('_eyes_' in o.name or '_mouth_' in o.name):
            o.hide_render = not show; o.keyframe_insert('hide_render', frame=frame)
            if o.animation_data and o.animation_data.action:
                for fc in o.animation_data.action.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

def dof(c, obj, f=2.0):
    c.data.dof.use_dof = True; c.data.dof.focus_object = obj; c.data.dof.aperture_fstop = f

# ============================================================ SCENE 1 — the reset (0.0–8.2); 0.0–1.6 is Episode 1's last shot
def in_bed(mc):
    mc.root.location = (0, 4.2, 0); mc.root.rotation_euler = (0, 0, 0)
    sit(mc, 1, 2.2)

def sh02():  # he jolts awake and sits up: "Was that real?" (1.6–4.4)
    bedroom(); n = F(2.8)
    mc = make_mc(); in_bed(mc)
    rot(mc.torso, 1, (-78, 0, 0)); rot(mc.torso, F(0.12), (-74, 0, 0)); rot(mc.torso, F(0.42), (4, 0, 0)); rot(mc.torso, F(0.6), (-2, 0, 0))
    rot(mc.shL, 1, (-10, 0, -6)); rot(mc.shR, 1, (-10, 0, 6)); rot(mc.shL, F(0.45), (-30, 0, -14)); rot(mc.shR, F(0.45), (-30, 0, 14))
    rot(mc.neck, 1, (0, 0, 0)); rot(mc.neck, F(0.7), (0, 0, -30)); rot(mc.neck, F(1.2), (0, 0, 26)); rot(mc.neck, n, (4, 0, 8))
    face(mc, 1, None, 'neutral'); face(mc, F(0.3), None, 'o'); face(mc, F(0.6), None, 'tense')
    lipsync(mc, '01', at(1.6, '01'), rest='tense')
    c = camera('Cam', 30, (4.2, -4.2, 6.0), (0, 4.4, 3.6)); dof(c, mc.head, 2.8)
    cam_move(c, 1, n, (4.4, -4.6, 6.1), (3.4, -2.8, 5.7), (0, 4.6, 3.4), (0, 4.4, 4.4))
    shake(c, F(0.15), F(0.5), 0.05)
    return n

def sh03():  # close: he looks around the room (4.4–5.6)
    bedroom(); n = F(1.2)
    mc = make_mc(); in_bed(mc); rot(mc.torso, 1, (-2, 0, 0)); rot(mc.shL, 1, (-30, 0, -14)); rot(mc.shR, 1, (-30, 0, 14))
    face(mc, 1, None, 'tense')
    rot(mc.neck, 1, (2, 0, -24)); rot(mc.neck, F(0.6), (2, 0, 30)); rot(mc.neck, n, (-4, 0, 58))
    c = camera('Cam', 50, (1.6, -1.6, 5.4), mc.head); dof(c, mc.head, 1.8)
    cam_move(c, 1, n, (1.8, -1.7, 5.4), (1.3, -0.8, 5.3))
    return n

def sh04():  # the bedside clock: 8:24 (5.6–7.0)
    bedroom(); n = F(1.4)
    mc = make_mc(); in_bed(mc); rot(mc.torso, 1, (-2, 0, 0)); rot(mc.neck, 1, (-4, 0, 58))
    c = camera('Cam', 50, (3.3, 3.7, 3.3), (4.4, 6.24, 2.82))
    c.data.dof.use_dof = True; c.data.dof.focus_distance = 2.6; c.data.dof.aperture_fstop = 1.6
    cam_move(c, 1, n, (3.3, 3.6, 3.3), (3.9, 4.8, 3.05))
    return n

def sh05():  # back on him, the room hums wrong (7.0–8.2)
    bedroom(); n = F(1.2)
    mc = make_mc(); in_bed(mc); rot(mc.torso, 1, (-2, 0, 0)); rot(mc.shL, 1, (-30, 0, -14)); rot(mc.shR, 1, (-30, 0, 14))
    face(mc, 1, None, 'tense'); rot(mc.neck, 1, (-4, 0, 40)); rot(mc.neck, n, (-6, 0, 6))
    c = camera('Cam', 50, (-0.6, -0.9, 5.3), mc.head); dof(c, mc.head, 1.8)
    cam_move(c, 1, n, (-0.7, -1.2, 5.3), (-0.4, -0.2, 5.25))
    return n

# ============================================================ SCENE 2 — back to normal? (8.2–18.2)
MC_ST = (-2.6, 9.6, 0); BF_ST = (0.9, 8.7, 0); MC_HD = 75; BF_HD = -105
def street_pair():
    street_day()
    mc = make_mc(); mc.root.location = MC_ST; mc.root.rotation_euler = (0, 0, math.radians(MC_HD))
    bf = make_bf(); bf.root.location = BF_ST; bf.root.rotation_euler = (0, 0, math.radians(BF_HD))
    return mc, bf

def sh06():  # he steps out of his house; his best friend jogs up: "Yo! Where have you been?" (8.2–10.4)
    street_day(); n = F(2.2)
    mc = make_mc(); walk(mc, 1, F(1.1), (-2.6, 13.4, 0), (-2.6, 9.6, 0), heading=0, stride=11); idle(mc, F(1.2), n)
    rot(mc.root, F(1.1), (0, 0, 0)); rot(mc.root, F(1.5), (0, 0, MC_HD)); face(mc, 1, None, 'neutral')
    bf = make_bf(); walk(bf, 1, F(1.3), (9.0, 7.6, 0), (0.9, 8.7, 0), heading=-98, stride=8, swing=34, bob=0.14)
    rot(bf.root, F(1.3), (0, 0, -98)); rot(bf.root, F(1.6), (0, 0, BF_HD))
    rot(bf.shR, F(0.1), (-165, 0, 10)); rot(bf.shR, F(0.4), (-165, 0, -20)); rot(bf.shR, F(0.7), (-165, 0, 14)); rot(bf.shR, F(1.0), (-165, 0, -16)); rot(bf.shR, F(1.4), (0, 0, 4))
    face(bf, 1, 'happy', 'grin'); lipsync(bf, '02', at(8.2, '02'), rest='grin')
    c = camera('Cam', 28, (5.5, -5.5, 5.6), (-0.6, 10.5, 4.0)); dof(c, mc.head, 4.0)
    cam_move(c, 1, n, (6.0, -6.0, 5.8), (4.0, -3.0, 5.2), (-0.8, 11.0, 4.2), (-0.8, 9.4, 4.4))
    return n

def sh07():  # him: "Do you remember last night?" (10.4–12.9)
    mc, bf = street_pair(); n = F(2.5)
    idle(mc, 1, n); idle(bf, 1, n, seed=2); face(mc, 1, None, 'neutral'); face(bf, 1, 'happy', 'grin')
    lipsync(mc, '03', at(10.4, '03'), rest='neutral'); rot(mc.neck, 1, (0, 0, 0)); rot(mc.neck, n, (-3, 0, 4))
    c = camera('Cam', 50, around(MC_ST, MC_HD, 6.2, -24, 5.0), mc.head); dof(c, mc.head, 1.8)
    cam_move(c, 1, n, around(MC_ST, MC_HD, 6.4, -24, 5.0), around(MC_ST, MC_HD, 5.4, -20, 4.95))
    return n

def sh08():  # him: the friend's smile slips: "What happened last night?" (12.9–14.8)
    mc, bf = street_pair(); n = F(1.9)
    idle(bf, 1, n, seed=2)
    face(bf, 1, 'happy', 'grin'); face(bf, F(0.15), 'normal', 'neutral')
    lipsync(bf, '04', at(12.9, '04'), rest='neutral'); face(bf, F(1.5), 'narrow', 'smirk')
    rot(bf.neck, 1, (0, 0, 0)); rot(bf.neck, F(1.2), (-4, 0, -6)); rot(bf.neck, n, (-6, 4, -10))
    c = camera('Cam', 50, around(BF_ST, BF_HD, 6.0, 42, 4.9), bf.head); dof(c, bf.head, 1.8)
    cam_move(c, 1, n, around(BF_ST, BF_HD, 6.2, 44, 4.9), around(BF_ST, BF_HD, 5.2, 40, 4.85))
    return n

def wrist_mark(bf):
    return plane('BF_mark', 0.42, 0.42, (0, -0.39, -1.62), img_mat('mark', tex('sym_ink.png'), rough=0.6), bf.shR)

def sh09():  # insert: the mark on his wrist (14.8–16.4)
    mc, bf = street_pair(); n = F(1.6)
    wrist_mark(bf); face(bf, 1, 'narrow', 'neutral')
    rot(bf.shR, 1, (-28, 0, 10)); rot(bf.shR, n, (-34, 0, 12))
    bpy.context.view_layer.update(); bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
    m = bpy.data.objects['BF_mark']; p = m.matrix_world.translation.copy()
    nrm = (m.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    c = camera('Cam', 50, tuple(p + nrm * 2.6 + Vector((0.3, 0, 0.5))), m)
    c.data.dof.use_dof = True; c.data.dof.focus_object = m; c.data.dof.aperture_fstop = 1.4
    cam_move(c, 1, n, tuple(p + nrm * 2.8 + Vector((0.4, 0, 0.55))), tuple(p + nrm * 1.9 + Vector((0.2, 0, 0.35))))
    return n

def sh10():  # he notices; the friend covers the mark and smiles too long (16.4–18.2)
    mc, bf = street_pair(); n = F(1.8)
    wrist_mark(bf); idle(mc, 1, n)
    rot(bf.shR, 1, (-30, 0, 10)); rot(bf.shR, F(0.4), (-38, 0, -28))
    rot(bf.shL, 1, (0, 0, -4)); rot(bf.shL, F(0.4), (-44, 0, 34))
    face(bf, 1, 'wide', 'neutral'); face(bf, F(0.5), 'happy', 'grin'); face(bf, F(1.2), 'narrow', 'smirk')
    rot(mc.neck, 1, (8, 0, 0)); rot(mc.neck, F(0.6), (0, 0, 0))
    c = camera('Cam', 40, around(MC_ST, MC_HD, -5.2, 34, 6.0), bf.head); dof(c, bf.head, 2.2)
    cam_move(c, 1, n, around(MC_ST, MC_HD, -5.4, 36, 6.0), around(MC_ST, MC_HD, -4.6, 32, 5.9))
    return n

# ============================================================ SCENE 3 — the clue (18.2–28.2)
def sh11():  # he follows him down the street, keeping his distance (18.2–20.6)
    street_day(); n = F(2.4)
    bf = make_bf(); walk(bf, 1, n, (-22, -6.5, 0.3), (-31, -6.5, 0.3), heading=-90, stride=12)
    mc = make_mc(); walk(mc, 1, n, (2, 6.6, 0.3), (-7.5, 6.6, 0.3), heading=-90, stride=12)
    face(mc, 1, None, 'neutral')
    c = camera('Cam', 32, (10.5, 3.4, 6.6), bf.head); dof(c, mc.head, 3.2)
    cam_move(c, 1, n, (10.5, 3.4, 6.6), (1.2, 3.6, 6.4))
    return n

def sh12():  # dusk, the warehouse: the friend slips inside; he watches from behind the barrels (20.6–22.6)
    warehouse_lot(); n = F(2.0)
    bf = make_bf(); walk(bf, 1, F(1.5), (-6, -12, 0), (-6, -1.2, 0), heading=180, stride=12)
    hide_char('BF', 1, True); hide_char('BF', F(1.55), False)
    mc = make_mc(); mc.root.location = (-17.6, -7.6, 0); mc.root.rotation_euler = (0, 0, math.radians(124)); idle(mc, 1, n)
    rot(mc.neck, 1, (6, 0, -10)); rot(mc.neck, n, (4, 0, 6))
    c = camera('Cam', 30, (-24.0, -16.4, 5.6), (-8, 0, 3.4)); dof(c, mc.head, 4.0)
    cam_move(c, 1, n, (-24.4, -16.9, 5.7), (-23.0, -15.2, 5.4))
    return n

def sh13():  # he crosses the lot to the door (22.6–24.6)
    warehouse_lot(); n = F(2.0)
    mc = make_mc(); walk(mc, 1, F(1.8), (-14, -11, 0), (-6.4, -3.4, 0), heading=135, stride=12, swing=22); idle(mc, F(1.85), n)
    face(mc, 1, None, 'neutral')
    c = camera('Cam', 35, (4, -14, 5), (-9, -6, 3.6)); dof(c, mc.head, 2.8)
    cam_move(c, 1, n, (4, -14, 5), (1, -10.5, 4.6), (-10, -7, 4), (-6.4, -2.6, 4))
    return n

def sh14():  # close: the same mark, sprayed on the door (24.6–25.9)
    warehouse_lot(); n = F(1.3)
    c = camera('Cam', 40, (-5.4, -4.4, 2.9), (-6, -0.32, 2.6))
    c.data.dof.use_dof = True; c.data.dof.focus_distance = 4.0; c.data.dof.aperture_fstop = 2.4
    cam_move(c, 1, n, (-5.3, -4.6, 2.9), (-5.8, -2.4, 2.75))
    return n

def sh15():  # him: "What is this place?" — and he pushes the door (25.9–28.2)
    warehouse_lot(); n = F(2.3)
    mc = make_mc(); mc.root.location = (-6, -3.0, 0); mc.root.rotation_euler = (0, 0, math.radians(180)); idle(mc, 1, n)
    rot(mc.neck, 1, (-6, 0, -22)); rot(mc.neck, F(0.4), (-4, 0, -16)); rot(mc.neck, F(1.7), (0, 0, 0))
    lipsync(mc, '05', at(25.9, '05'), rest='neutral')
    rot(mc.shR, F(1.6), (0, 0, 4)); rot(mc.shR, F(2.0), (-78, 0, 6))
    door = bpy.data.objects['wh_door']; rot(door, 1, (0, 0, 0)); rot(door, F(1.9), (0, 0, 0)); rot(door, n, (0, 0, -24))
    c = camera('Cam', 40, (-2.0, -1.3, 5.0), mc.head); dof(c, mc.head, 1.8)
    cam_move(c, 1, n, (-1.8, -1.4, 5.0), (-2.6, -1.2, 4.9))
    return n

# ============================================================ SCENE 4 — the warehouse (28.2–40.4)
def sh16():  # inside: dust, light shafts, the size of the place (28.2–30.8)
    warehouse_int(); n = F(2.6)
    mc = make_mc(); walk(mc, 1, n, (0.5, 1.2, 0), (0.8, 7.5, 0), heading=180, stride=13, swing=20)
    c = camera('Cam', 24, (13, 30, 12), (1, 6, 2.5)); dof(c, mc.head, 4.0)
    cam_move(c, 1, n, (13, 31, 12.5), (11, 26, 10.5), (1, 5, 2.5), (1, 9, 3.0))
    return n

def sh17():  # tracking beside him toward the dark corridor (30.8–32.8)
    warehouse_int(); n = F(2.0)
    mc = make_mc(); walk(mc, 1, n, (2, 19, 0), (1.4, 27, 0), heading=180, stride=12, swing=20)
    face(mc, 1, None, 'neutral'); rot(mc.neck, 1, (0, 0, -20)); rot(mc.neck, n, (0, 0, 10))
    c = camera('Cam', 35, (8.2, 15.4, 5.2), mc.head); dof(c, mc.head, 2.4)
    cam_move(c, 1, n, (8.2, 15.4, 5.2), (7.4, 23.6, 5.0))
    return n

def sh18():  # the old metal door slides open: a lit elevator behind it (32.8–34.8)
    warehouse_int(); n = F(2.0)
    L, R = elevator_door()
    box('lift_light', (3.4, 0.2, 6), (0, 39.62, 3), emissive('lift_white', (1.0, 0.96, 0.9), 5), 0.0)
    point('lift_pt', (0, 38.8, 3.2), 0, (1.0, 0.96, 0.9), 1.0)
    pt = bpy.data.objects['lift_pt']; pt.data.energy = 0; pt.data.keyframe_insert('energy', frame=F(0.4))
    pt.data.energy = 900; pt.data.keyframe_insert('energy', frame=F(1.3))
    loc(L, F(0.4), (-0.8, 39.3, 3)); loc(L, F(1.4), (-2.4, 39.3, 3)); loc(R, F(0.4), (0.8, 39.3, 3)); loc(R, F(1.4), (2.4, 39.3, 3))
    mc = make_mc(); mc.root.location = (0, 34.4, 0); mc.root.rotation_euler = (0, 0, math.radians(180)); idle(mc, 1, n)
    c = camera('Cam', 35, (3.6, 29.4, 5.4), (0, 39.4, 3.8)); dof(c, mc.head, 2.8)
    cam_move(c, 1, n, (3.7, 29.0, 5.4), (3.1, 30.4, 5.2))
    return n

def sh19():  # in the elevator: he turns to face out; the doors close on him (34.8–37.0)
    L, R, bands, pt = elevator(shaft=False); n = F(2.2)
    box('corridor_dark', (14, 0.3, 12), (0, -9, 5), mat('cd', (0.02, 0.02, 0.02), rough=0.9), 0.0)
    mc = make_mc(); mc.root.location = (0, 3.2, 0)
    rot(mc.root, 1, (0, 0, 180)); rot(mc.root, F(0.2), (0, 0, 180)); rot(mc.root, F(0.8), (0, 0, 0)); idle(mc, F(0.8), n)
    area('el_front_fill', (0, 0.6, 8.0), (0, 3.2, 4.5), 400, (1.0, 0.95, 0.9), 3)
    point('corr_lamp', (0, -4, 8), 300, (0.6, 0.7, 1.0), 0.5)
    face(mc, 1, None, 'neutral'); face(mc, F(1.2), None, 'tense')
    loc(L, 1, (-4.4, -0.35, 4.3)); loc(L, F(1.2), (-4.4, -0.35, 4.3)); loc(L, F(2.05), (-1.5, -0.35, 4.3))
    loc(R, 1, (4.4, -0.35, 4.3)); loc(R, F(1.2), (4.4, -0.35, 4.3)); loc(R, F(2.05), (1.5, -0.35, 4.3))
    c = camera('Cam', 35, (0.4, -6.0, 4.9), mc.head); dof(c, mc.head, 2.4)
    cam_move(c, 1, n, (0.5, -6.6, 4.9), (0.2, -5.0, 4.85))
    return n

def sh20():  # going down: red light sweeps over him, the car shudders (37.0–38.8)
    L, R, bands, pt = elevator(shaft=False); n = F(1.8)
    mc = make_mc(); mc.root.location = (0, 3.2, 0); mc.root.rotation_euler = (0, 0, 0); idle(mc, 1, n)
    face(mc, 1, None, 'tense'); rot(mc.neck, 1, (4, 0, -6)); rot(mc.neck, n, (-8, 0, 4))
    sw = point('sweep', (0, 0.6, 11), 450, (1.0, 0.1, 0.05), 0.6)
    for k in range(3): loc(sw, 1 + k * 15, (0, 0.6, 11), 'LINEAR'); loc(sw, 14 + k * 15, (0, 0.6, -2), 'LINEAR')
    for f, e in ((1, 600), (F(0.7), 600), (F(0.75), 80), (F(0.85), 600), (F(1.3), 600), (F(1.35), 120), (F(1.4), 500)):
        pt.data.energy = e; pt.data.keyframe_insert('energy', frame=f)
    area('el_front_fill', (0, 0.6, 8.0), (0, 3.2, 4.5), 250, (1.0, 0.95, 0.9), 3)
    c = camera('Cam', 28, (0.8, 0.2, 4.7), mc.head); dof(c, mc.head, 1.8)
    shake(c, 1, n, 0.03, 2)
    return n

def sh21():  # the doors open onto the facility; he steps out (38.8–40.4)
    scr, pods = facility(); n = F(1.6)
    door = bpy.data.objects['fac_door']; loc(door, 1, (0, -9.4, 4)); loc(door, F(0.15), (0, -9.4, 4)); loc(door, F(0.9), (0, -9.4, 12.2))
    mc = make_mc(); walk(mc, F(0.5), n, (0, -13, 0), (0, -9.6, 0), heading=180, stride=12, swing=20)
    rot(mc.root, 1, (0, 0, 180)); loc(mc.root, 1, (0, -13, 0))
    c = camera('Cam', 30, (2.6, 2.0, 4.4), (0, -11, 4.4)); dof(c, mc.head, 4.0)
    cam_move(c, 1, n, (2.8, 2.6, 4.2), (2.0, 0.6, 4.6))
    return n

# ============================================================ SCENE 5 — the truth (40.4–52.4)
def fill_pods(pods):
    figs = []
    for k, (x, y) in enumerate(pods): figs.append(pod_figure(f'POD{k}', x, y, POD_KIND[k]))
    return figs

def sh22():  # the memory chamber: rows of glass pods (40.4–43.2)
    scr, pods = facility(); fill_pods(pods); n = F(2.8)
    mc = make_mc(); walk(mc, 1, n, (0, -7, 0), (0, 2.5, 0), heading=180, stride=14, swing=18)
    c = camera('Cam', 24, (13, -8.5, 13), (0, 8, 3.5)); dof(c, mc.head, 5.0)
    cam_move(c, 1, n, (13.5, -9, 13.5), (11, -5, 11), (0, 6, 3.5), (0, 10, 4))
    return n

def sh23():  # close on a pod: the face inside is his (43.2–45.2)
    scr, pods = facility(); fill_pods(pods); n = F(2.0)
    x, y = pods[1]
    c = camera('Cam', 45, (x - 1.4, y - 5.6, 5.8), (x, y, 5.6))
    c.data.dof.use_dof = True; c.data.dof.focus_object = bpy.data.objects['POD1_head']; c.data.dof.aperture_fstop = 2.0
    cam_move(c, 1, n, (x - 1.6, y - 6.2, 5.9), (x - 0.6, y - 4.4, 5.7))
    return n

def sh24():  # over his shoulder, he walks to the big screen (45.2–47.2)
    scr, pods = facility(); fill_pods(pods); n = F(2.0)
    mc = make_mc(); walk(mc, 1, F(1.8), (-0.5, 17, 0), (-0.3, 22.6, 0), heading=180, stride=13, swing=18); idle(mc, F(1.85), n)
    c = camera('Cam', 32, (0.7, 10.6, 6.0), (0, 29, 8)); dof(c, mc.head, 3.2)
    cam_move(c, 1, n, (0.7, 10.4, 6.0), (0.7, 16.2, 6.4), (0, 29, 8), (0, 29, 8.2))
    return n

def sh25():  # the file: SUBJECT 24 — ROLE: REPLACEMENT (47.2–49.4)
    scr, pods = facility(); n = F(2.2)
    c = camera('Cam', 30, (-2.6, 19.4, 8.2), (-3.2, 29.2, 8.6))
    cam_move(c, 1, n, (-2.4, 19.4, 8.3), (1.4, 21.0, 8.0), (-3.4, 29.2, 8.8), (2.6, 29.2, 7.2))
    return n

def sh26():  # slow push on his face: "Replacement...?" (49.4–52.4)
    scr, pods = facility(); n = F(3.0)
    mc = make_mc(); mc.root.location = (0, 22.6, 0); mc.root.rotation_euler = (0, 0, math.radians(180)); idle(mc, 1, n, amt=0.4)
    face(mc, 1, None, 'tense'); lipsync(mc, '06', at(49.4, '06'), rest='tense')
    rot(mc.neck, 1, (-6, 0, 0)); rot(mc.neck, n, (-9, 0, -3))
    c = camera('Cam', 50, (0.7, 28.4, 5.6), mc.head); dof(c, mc.head, 1.6)
    cam_move(c, 1, n, (0.8, 28.6, 5.6), (0.4, 26.6, 5.3))
    return n

def feed_plane():
    return plane('bigscr_feed', 14, 7.9, (0, 29.15, 8.2), img_mat('feed_img', tex('dbl_feed.png'), emit=2.4, alpha=False, rough=0.2), rot=(math.radians(90), 0, 0))

def sh27():  # the screen flips to a recording: the double: "You finally found it." (52.4–55.4)
    scr, pods = facility(); n = F(3.0)
    fp = feed_plane(); _vis(fp, 1, False); _vis(fp, F(0.12), True); _vis(fp, F(0.18), False); _vis(fp, F(0.25), True)
    for o in (fp,):
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    mc = make_mc(); mc.root.location = (0, 22.6, 0); mc.root.rotation_euler = (0, 0, math.radians(180)); idle(mc, 1, n, amt=0.4)
    c = camera('Cam', 32, (2.4, 18.6, 6.2), (0, 29.2, 8.0)); dof(c, scr, 3.0)
    cam_move(c, 1, n, (2.4, 18.4, 6.2), (1.4, 20.4, 6.6), (0, 29.2, 8.0), (0, 29.2, 8.6))
    return n

def sh28():  # he steps back: "Who am I?" (55.4–57.8)
    scr, pods = facility(); n = F(2.4)
    fp = feed_plane()
    mc = make_mc(); walk(mc, F(0.2), F(1.0), (0, 22.6, 0), (0, 21.4, 0), heading=180, stride=10, swing=14); idle(mc, F(1.1), n)
    face(mc, 1, None, 'tense'); lipsync(mc, '08', at(55.4, '08'), rest='tense')
    rot(mc.neck, 1, (-6, 0, 0)); rot(mc.neck, n, (2, 0, 0))
    c = camera('Cam', 40, (1.2, 27.6, 5.4), mc.head); dof(c, mc.head, 2.0)
    cam_move(c, 1, n, (1.3, 27.8, 5.4), (1.0, 26.8, 5.2))
    return n

def sh29():  # the monitor dies to black (57.8–60.0)
    scr, pods = facility(); fill_pods(pods); n = F(2.2)
    fp = feed_plane()
    for o in (fp, scr):
        mt = o.active_material; p = mt.node_tree.nodes['Principled BSDF']
        for f, e in ((1, 2.4), (F(0.5), 2.4), (F(0.55), 0.6), (F(0.62), 2.4), (F(0.75), 0.0)):
            p.inputs['Emission Strength'].default_value = e; p.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
        p.inputs['Base Color'].default_value = (0, 0, 0, 1)
    sw = bpy.data.objects['scr_wash']
    for f, e in ((1, 1100), (F(0.62), 1100), (F(0.75), 0)): sw.data.energy = e; sw.data.keyframe_insert('energy', frame=f)
    mc = make_mc(); mc.root.location = (0, 21.4, 0); mc.root.rotation_euler = (0, 0, math.radians(180)); idle(mc, 1, n, amt=0.4)
    c = camera('Cam', 28, (0.6, 10.4, 7.2), (0, 27, 6.5)); dof(c, mc.head, 3.0)
    cam_move(c, 1, n, (0.6, 10.4, 7.2), (0.4, 12.6, 6.8))
    return n

# ============================================================ SCENE 6 — the choice, at the lake (60.0–67.8)
MC_DK = (0.9, -2.6, 1.15); DB_DK = (-2.1, -2.3, 1.15)
def lake_pair(red=True):
    lake()
    mc = make_mc(); mc.root.location = MC_DK; mc.root.rotation_euler = (0, 0, math.radians(180))
    d = make_double(); d.root.location = DB_DK; d.root.rotation_euler = (0, 0, math.radians(180))
    if red:
        spot('dbl_red', (-6, 4, 7), (-2.1, -2.3, 4.5), 2600, (1.0, 0.06, 0.04), 40, 0.6, 0.3)
        point('dbl_red2', (-4.5, -5.5, 3.0), 90, (1.0, 0.08, 0.05), 0.4)
    return mc, d

def sh30():  # wide from the shore: he stands on the dock; the double is suddenly beside him: "Keep living this life..." (60.0–63.0)
    mc, d = lake_pair(); n = F(3.0)
    idle(mc, 1, n, amt=0.5); idle(d, 1, n, seed=4, amt=0.3)
    hide_char('DBL', 1, False); hide_char('DBL', F(0.55), True)
    lipsync(d, '09', at(60.0, '09'), rest='neutral')
    c = camera('Cam', 30, (2.6, -21, 6.2), (0, 8, 5.0))
    c.data.dof.use_dof = True; c.data.dof.focus_distance = 18.5; c.data.dof.aperture_fstop = 4.0
    cam_move(c, 1, n, (2.6, -22, 6.4), (1.8, -16.5, 5.6), (0, 8, 5.0), (-0.4, 8, 5.4))
    return n

def sh31():  # the double, red at the edge: "...or find out what really happened to the original you." (63.0–66.0)
    mc, d = lake_pair(); n = F(3.0)
    idle(d, 1, n, seed=4, amt=0.3); face(d, 1, 'cold', 'neutral')
    lipsync(d, '10', at(63.0, '10'), rest='neutral')
    rot(d.neck, 1, (0, 0, -6)); rot(d.neck, F(1.4), (0, 0, -16)); rot(d.neck, n, (-3, 0, -22))
    c = camera('Cam', 50, (-4.6, 3.4, 6.3), d.head); dof(c, d.head, 1.6)
    cam_move(c, 1, n, (-4.8, 3.6, 6.3), (-4.0, 2.4, 6.2))
    return n

def sh32():  # silence; he slowly turns his head toward him (66.0–67.8)
    mc, d = lake_pair(); n = F(1.8)
    idle(mc, 1, n, amt=0.3); face(mc, 1, None, 'tense')
    rot(mc.neck, 1, (0, 0, 0)); rot(mc.neck, F(0.3), (0, 0, 0)); rot(mc.neck, n, (-2, 0, 48))
    c = camera('Cam', 50, (3.4, 3.2, 6.3), mc.head); dof(c, mc.head, 1.6)
    cam_move(c, 1, n, (3.5, 3.4, 6.3), (3.0, 2.4, 6.2))
    return n

SHOTS = {k: v for k, v in globals().items() if k.startswith('sh') and k[2:].isdigit() and callable(v)}

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    name = args[0]
    res = tuple(int(x) for x in os.environ.get('RES', '540x960').split('x'))
    reset(res)
    n = SHOTS[name]()
    s = bpy.context.scene
    if len(args) > 1 and args[1] == 'test':
        fr = [int(x) for x in args[2].split(',')] if len(args) > 2 else [1, n // 2, n]
        for f in fr: still(os.path.join(HERE, 'tests', f'{name}_{f:03d}.png'), f)
    else:
        s.render.use_overwrite = False; s.render.use_placeholder = True
        render(name, 1, n)
