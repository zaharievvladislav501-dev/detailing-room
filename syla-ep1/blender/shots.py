# Shot list for Episode 1. Usage: blender -b -P shots.py -- <shot> [test]
# Each shot is a function that builds its set, cast, animation and camera, and returns its frame count.
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from sets import *

def F(sec): return int(round(sec * FPS)) + 1   # seconds inside the shot -> frame (1-based)

def scr_paths(): return [os.path.join(TEX, f'screen{i}.png') for i in range(9)]

def sit(ch, f, seat_z=1.95):
    loc(ch.root, f, (ch.root.location.x, ch.root.location.y, seat_z - 1.75))
    rot(ch.hipL, f, (-88, 0, -4)); rot(ch.hipR, f, (-88, 0, 4))
    rot(ch.shL, f, (-25, 0, -3)); rot(ch.shR, f, (-25, 0, 3))

def phone_in_hand(ch):
    ph = box(f'{ch.name}_phone', (0.12, 0.5, 0.95), (-0.42, 0.0, -1.95), mat('phone', (0.02, 0.02, 0.02), rough=0.2), 0.05, ch.shR)
    plane(f'{ch.name}_phonescr', 0.42, 0.85, (-0.35, 0.0, -1.95), emissive('phone_scr', (0.6, 0.8, 1.0), 2.0), ch.shR, rot=(math.radians(90), 0, math.radians(90)))
    return ph

def cam_move(c, f0, f1, p0, p1, t0=None, t1=None, interp='BEZIER'):
    loc(c, f0, p0, interp); loc(c, f1, p1, interp)
    if t0 is not None:
        t = cam_target(c); loc(t, f0, t0, interp); loc(t, f1, t1, interp)

# ============================================================ SCENE 1 — the normal morning
def sh01():  # aerial establishing push over the town (0.0–2.6)
    town(False); n = F(2.6)
    mc = make_mc(); walk(mc, 1, n, (-34, 6.5, 0), (-28, 6.5, 0), heading=90, stride=11)
    bf = make_bf(); bf.root.location = (7, 9.6, 0); bf.root.rotation_euler = (0, 0, math.radians(-110)); idle(bf, 1, n)
    c = camera('Cam', 24, (-95, -48, 62), (-20, 6, 0))
    cam_move(c, 1, n, (-95, -48, 62), (-52, -26, 19), (-20, 6, 0), (-14, 8, 2))
    return n

def sh02():  # tracking front 3/4 on him walking; "Yo, bro!" + a wave (2.6–4.8)
    town(False); n = F(2.2)
    mc = make_mc(); walk(mc, 1, n - 14, (-9, 6.4, 0), (-3.4, 6.4, 0), heading=90, stride=11, swing=24)
    idle(mc, n - 14, n)
    vo = F(1.0)
    lipsync(mc, '01', vo)
    rot(mc.shR, vo - 4, (0, 0, 4)); rot(mc.shR, vo + 3, (0, 150, 0)); rot(mc.shR, vo + 8, (0, 160, 15)); rot(mc.shR, vo + 13, (0, 150, -10)); rot(mc.shR, n, (0, 0, 4))
    rot(mc.neck, 1, (0, 0, 0)); rot(mc.neck, vo - 2, (0, 0, 14))
    bf = make_bf(); bf.root.location = (7, 9.6, 0); bf.root.rotation_euler = (0, 0, math.radians(-100)); idle(bf, 1, n)
    c = camera('Cam', 35, (1.0, 1.0, 3.2), (-6, 6.4, 4.4), dof=None)
    c.data.dof.use_dof = True; c.data.dof.focus_object = mc.head; c.data.dof.aperture_fstop = 2.2
    cam_move(c, 1, n, (1.5, 0.8, 3.0), (5.2, 1.6, 3.6), (-7.5, 6.4, 4.2), (-2.5, 6.4, 4.6))
    return n

def sh03():  # OTS behind him toward his best friend outside the 24/7 store (4.8–7.7)
    town(False); n = F(2.9)
    mc = make_mc(); mc.root.location = (3.2, 7.8, 0); mc.root.rotation_euler = (0, 0, math.radians(76)); idle(mc, 1, n)
    bf = make_bf(); bf.root.location = (9.6, 6.2, 0); bf.root.rotation_euler = (0, 0, math.radians(-104)); idle(bf, 1, n, seed=3)
    face(bf, 1, 'happy', 'grin')
    lipsync(bf, '02', F(0.1), rest='grin')
    lipsync(mc, '03', F(0.95))
    rot(bf.neck, 1, (0, 0, 0)); rot(bf.neck, F(1.0), (0, 0, -6)); rot(bf.neck, F(2.6), (-6, 8, 4))
    face(bf, F(2.3), 'side', 'neutral'); blinks(bf, F(0.5), F(2.2), 'happy')
    rot(bf.shR, 1, (0, 0, 4)); rot(bf.shR, F(0.15), (0, 140, 0)); rot(bf.shR, F(0.55), (0, 0, 4))
    c = camera('Cam', 35, (-0.4, 6.55, 4.4), (9.6, 6.2, 4.4))
    c.data.dof.use_dof = True; c.data.dof.focus_object = bf.head; c.data.dof.aperture_fstop = 2.0
    cam_move(c, 1, n, (-0.6, 6.5, 4.4), (0.2, 6.55, 4.5), (9.6, 6.2, 4.4), (9.6, 6.2, 4.6))
    return n

def sh04():  # best friend CU, confused: "Going where?" (7.7–8.9)
    town(False); n = F(1.2)
    bf = make_bf(); bf.root.location = (9.6, 6.2, 0); bf.root.rotation_euler = (0, 0, math.radians(-104)); idle(bf, 1, n)
    face(bf, 1, 'worried', 'neutral')
    lipsync(bf, '04', F(0.1), rest='neutral')
    rot(bf.neck, 1, (-4, 6, 4)); rot(bf.neck, n, (-6, 12, 10))
    c = camera('Cam', 50, (2.0, 8.2, 4.95), (9.6, 6.2, 4.75))
    c.data.dof.use_dof = True; c.data.dof.focus_object = bf.head; c.data.dof.aperture_fstop = 1.8
    cam_move(c, 1, n, (2.0, 8.4, 4.95), (2.8, 8.2, 4.92))
    return n

def sh05():  # his CU, the smile fades (8.9–10.0)
    town(False); n = F(1.1)
    mc = make_mc(); mc.root.location = (3.2, 7.8, 0); mc.root.rotation_euler = (0, 0, math.radians(76)); idle(mc, 1, n)
    face(mc, 1, None, 'smirk'); face(mc, F(0.45), None, 'neutral'); face(mc, F(0.8), None, 'tense')
    rot(mc.neck, 1, (0, 0, 0)); rot(mc.neck, n, (4, -4, 0))
    c = camera('Cam', 50, (10.0, 6.0, 5.0), mc.head)
    c.data.dof.use_dof = True; c.data.dof.focus_object = mc.head; c.data.dof.aperture_fstop = 1.8
    cam_move(c, 1, n, (10.6, 5.8, 4.9), (8.8, 6.3, 4.9))
    return n

# ============================================================ SCENE 2 — nobody knows him
def sh06():  # school exterior, he walks up to the doors (10.0–11.4)
    school_ext(); n = F(1.4)
    mc = make_mc(); walk(mc, 1, n, (2, -6, 0), (1.2, -1, 0), heading=180, stride=11)
    for i, (x, y, h) in enumerate(((-6, 2, 180), (7, 1, 160))):
        e = make_bf(f'E{i}') if i == 0 else make_sarah(f'E{i}')
        walk(e, 1, n, (x, y - 3, 0), (x, y, 0), heading=h, stride=12)
    c = camera('Cam', 24, (4, -22, 2.0), (0, 8, 9))
    cam_move(c, 1, n, (4.5, -22, 1.6), (3.2, -17.5, 2.6), (0, 8, 8.5), (0, 8, 10))
    return n

def hall_cast():
    hallway()
    sa = make_sarah(); sa.root.location = (3.6, 6, 0); sa.root.rotation_euler = (0, 0, math.radians(90))
    return sa

def sh07():  # hallway: he walks toward Sarah at her locker: "Hey, Sarah." (11.4–14.2)
    sa = hall_cast(); n = F(2.8)
    idle(sa, 1, n); blinks(sa, 1, n)
    mc = make_mc(); walk(mc, 1, F(1.35), (1.0, 22, 0), (1.0, 11.5, 0), heading=0, stride=11); idle(mc, F(1.5), n)
    lipsync(mc, '05', F(1.4))
    rot(mc.neck, F(1.0), (0, 0, 0)); rot(mc.neck, F(1.5), (0, 0, 28))
    ex = make_rich('EX'); walk(ex, 1, n, (-2.6, 40, 0), (-2.6, 30, 0), heading=0, stride=12)
    c = camera('Cam', 35, (3.0, -1.5, 5.0), (1.0, 12, 4.4))
    c.data.dof.use_dof = True; c.data.dof.focus_object = mc.head; c.data.dof.aperture_fstop = 2.4
    cam_move(c, 1, n, (3.1, -2.0, 5.0), (2.9, 0.5, 4.9), (1.0, 14, 4.4), (1.2, 11.5, 4.6))
    return n

def sh08():  # Sarah CU: she turns: "Sorry... do I know you?" (14.2–16.4)
    sa = hall_cast(); n = F(2.2)
    idle(sa, 1, n)
    rot(sa.root, 1, (0, 0, 120)); rot(sa.root, F(0.35), (0, 0, 205))
    rot(sa.neck, 1, (0, 0, 0)); rot(sa.neck, F(0.3), (0, 0, 8)); rot(sa.neck, F(1.6), (-4, 8, 12))
    face(sa, 1, 'normal', 'smile'); face(sa, F(0.25), 'narrow', 'neutral'); blinks(sa, F(0.8), n, 'narrow', 40)
    lipsync(sa, '06', F(0.25), rest='neutral')
    mc = make_mc(); mc.root.location = (1.0, 11.5, 0); mc.root.rotation_euler = (0, 0, math.radians(25))
    c = camera('Cam', 50, (-1.2, 10.8, 5.0), (3.6, 6.0, 4.6))
    c.data.dof.use_dof = True; c.data.dof.focus_object = sa.head; c.data.dof.aperture_fstop = 1.8
    cam_move(c, 1, n, (-1.3, 10.9, 5.0), (-0.8, 10.4, 4.95))
    return n

def sh09():  # his reaction (16.4–18.0)
    sa = hall_cast(); n = F(1.6)
    sa.root.rotation_euler = (0, 0, math.radians(150))
    mc = make_mc(); mc.root.location = (1.0, 11.5, 0); mc.root.rotation_euler = (0, 0, math.radians(25)); idle(mc, 1, n)
    face(mc, 1, None, 'neutral'); face(mc, F(0.5), None, 'tense')
    rot(mc.neck, 1, (0, 0, 10)); rot(mc.neck, F(0.9), (-3, 8, 8)); rot(mc.neck, n, (-3, 8, 6))
    c = camera('Cam', 50, (1.4, 5.0, 4.9), mc.head)
    c.data.dof.use_dof = True; c.data.dof.focus_object = mc.head; c.data.dof.aperture_fstop = 1.8
    cam_move(c, 1, n, (1.4, 5.0, 4.9), (1.3, 5.9, 4.85))
    return n

def sh10():  # he notices the group photo on the wall; rack focus to it (18.0–20.0)
    sa = hall_cast(); n = F(2.0)
    walk(sa, F(0.2), n, (3.6, 6, 0), (3.0, -2, 0), heading=0, stride=12)
    mc = make_mc(); mc.root.location = (1.0, 11.5, 0); mc.root.rotation_euler = (0, 0, math.radians(25))
    rot(mc.root, 1, (0, 0, 25)); rot(mc.root, F(0.9), (0, 0, -85))
    rot(mc.neck, 1, (0, 0, 0)); rot(mc.neck, F(0.7), (0, 0, 10))
    c = camera('Cam', 35, (4.0, 15.5, 5.0), (-5.4, 8.5, 4.4))
    c.data.dof.use_dof = True; c.data.dof.aperture_fstop = 2.0
    c.data.dof.focus_distance = 5.0; c.data.dof.keyframe_insert('focus_distance', frame=1)
    c.data.dof.focus_distance = 5.0; c.data.dof.keyframe_insert('focus_distance', frame=F(0.9))
    c.data.dof.focus_distance = 9.8; c.data.dof.keyframe_insert('focus_distance', frame=F(1.5))
    cam_move(c, 1, n, (4.0, 15.5, 5.0), (3.6, 14.6, 4.9), (-5.4, 8.5, 4.4), (-5.4, 9.6, 4.5))
    return n

# ============================================================ SCENE 3 — the forgotten photo
def sh11():  # slow push into the photograph to his blurred face (20.0–25.4)
    hall_cast(); n = F(5.4)
    fx = -11 / 2 + 0.2
    # photo is 4.2 wide x 3.0 tall at (fx, 11, 4.6); his face is at group_face.json
    import json; fj = json.load(open(os.path.join(TEX, 'group_face.json')))
    fy_ = 11 + (fj['x'] - 0.5) * 4.2 * -1 * -1  # plane rot z=-90: image x runs along -Y? resolved by test
    fz = 4.6 + (0.5 - fj['y']) * 3.0
    c = camera('Cam', 50, (2.2, 11, 4.6), (fx, 11, 4.6))
    c.data.dof.use_dof = True; c.data.dof.focus_distance = 7.0; c.data.dof.aperture_fstop = 4
    face_y = 11 + (fj['x'] - 0.5) * 4.2
    cam_move(c, 1, F(3.6), (2.6, 11, 4.6), (-2.6, face_y, fz), (fx, 11, 4.6), (fx, face_y, fz))
    cam_move(c, F(3.6), n, (-2.6, face_y, fz), (-4.4, face_y, fz), (fx, face_y, fz), (fx, face_y, fz))
    c.data.dof.keyframe_insert('focus_distance', frame=1)
    c.data.dof.focus_distance = 2.8; c.data.dof.keyframe_insert('focus_distance', frame=F(3.6))
    c.data.dof.focus_distance = 1.0; c.data.dof.keyframe_insert('focus_distance', frame=n)
    # a ceiling light flickers
    L = bpy.data.objects['cla2'].data
    for f, e in ((F(2.0), 700), (F(2.05), 40), (F(2.15), 700), (F(4.4), 700), (F(4.45), 0), (F(4.6), 700)):
        L.energy = e; L.keyframe_insert('energy', frame=f)
    return n

def sh13():  # his reaction: "What the hell...?" (25.4–28.8); the lights die at the end
    hall_cast(); n = F(3.4)
    mc = make_mc(); mc.root.location = (0.6, 11.0, 0); mc.root.rotation_euler = (0, 0, math.radians(-90)); idle(mc, 1, n)
    face(mc, 1, None, 'tense')
    lipsync(mc, '07', F(0.6), rest='tense')
    rot(mc.neck, 1, (0, 0, 0)); rot(mc.neck, F(0.5), (6, 0, 0)); rot(mc.neck, F(2.0), (-8, 0, 6)); rot(mc.neck, n, (-10, 0, 10))
    c = camera('Cam', 50, (-3.6, 8.2, 4.4), mc.head)
    c.data.dof.use_dof = True; c.data.dof.focus_object = mc.head; c.data.dof.aperture_fstop = 1.8
    cam_move(c, 1, n, (-3.6, 8.0, 4.4), (-3.4, 8.9, 4.6))
    for o in bpy.data.objects:
        if o.name.startswith('cla') and o.type == 'LIGHT':
            o.data.energy = 700; o.data.keyframe_insert('energy', frame=F(2.6))
            o.data.energy = 30; o.data.keyframe_insert('energy', frame=F(2.7))
            o.data.energy = 700; o.data.keyframe_insert('energy', frame=F(2.8))
            o.data.energy = 0; o.data.keyframe_insert('energy', frame=F(3.1))
    return n

def sh14():  # the town at night, streetlights snap on (28.8–30.4)
    town(True); n = F(1.6)
    c = camera('Cam', 24, (-40, -28, 26), (5, 10, 4))
    cam_move(c, 1, n, (-40, -28, 26), (-30, -22, 18), (5, 10, 4), (8, 10, 3))
    return n

# ============================================================ SCENE 4 — the kid who remembers
def court_mc():
    court()
    mc = make_mc(); mc.root.location = (-12, -18.4, 0); mc.root.rotation_euler = (0, 0, 0)
    return mc

def sh15():  # wide: he sits alone on the bench (30.4–32.4)
    mc = court_mc(); n = F(2.0)
    sit(mc, 1); rot(mc.neck, 1, (14, 0, 0)); rot(mc.neck, n, (16, 0, -6))
    face(mc, 1, None, 'neutral')
    c = camera('Cam', 28, (6, -40, 13), (-10, -16, 2.5))
    cam_move(c, 1, n, (6, -40, 13), (2, -35, 10), (-10, -16, 2.5), (-11, -17, 2.5))
    return n

def kid_in(f0, f1, p0, p1, n):
    kid = make_kid(); walk(kid, f0, f1, p0, p1, heading=math.degrees(math.atan2(p1[0] - p0[0], -(p1[1] - p0[1]))) if False else 0, stride=12, swing=20)
    return kid

def sh16():  # the kid steps out of the dark: "You're him, right?" (32.4–34.8)
    mc = court_mc(); n = F(2.4)
    sit(mc, 1); rot(mc.neck, 1, (14, 0, 0)); rot(mc.neck, n, (4, 0, 10))
    kid = make_kid(); walk(kid, 1, F(1.6), (-2.5, -26, 0), (-8.4, -21.8, 0), heading=-125, stride=12, swing=20)
    rot(kid.root, F(1.6), (0, 0, -130)); idle(kid, F(1.7), n)
    face(kid, 1, 'narrow', 'neutral')
    lipsync(kid, '08', F(0.3), rest='neutral')
    c = camera('Cam', 35, (-9.5, -32, 2.2), (-9.5, -21, 3.2))
    c.data.dof.use_dof = True; c.data.dof.focus_object = kid.head; c.data.dof.aperture_fstop = 2.0
    cam_move(c, 1, n, (-9.0, -32.5, 2.0), (-9.6, -30.5, 2.4), (-6.0, -24, 3.2), (-9.6, -20.6, 3.4))
    return n

def court_pair():
    mc = court_mc(); area('pair_key', (-5, -26, 7), (-9.5, -20, 4), 900, (0.6, 0.7, 1.0), 4); area('pair_rim', (-14, -24, 7), (-9, -21, 4), 500, (1.0, 0.7, 0.45), 3); kid = make_kid(); kid.root.location = (-8.4, -21.8, 0); kid.root.rotation_euler = (0, 0, math.radians(-130))
    return mc, kid

def sh17():  # he looks up: "Who?" (34.8–35.9)
    mc, kid = court_pair(); n = F(1.1)
    sit(mc, 1); rot(mc.neck, 1, (8, 0, 18)); rot(mc.neck, F(0.4), (-6, 0, 36))
    face(mc, 1, None, 'neutral'); lipsync(mc, '09', F(0.1), rest='neutral')
    c = camera('Cam', 50, (-8.4, -24.6, 4.4), mc.head)
    c.data.dof.use_dof = True; c.data.dof.focus_object = mc.head; c.data.dof.aperture_fstop = 1.8
    cam_move(c, 1, n, (-8.2, -24.9, 4.3), (-8.6, -24.3, 4.4))
    return n

def sh18():  # the kid: "The guy nobody remembers." (35.9–38.6)
    mc, kid = court_pair(); n = F(2.7)
    sit(mc, 1); idle(kid, 1, n)
    face(kid, 1, 'narrow', 'neutral'); lipsync(kid, '10', F(0.1), rest='neutral'); blinks(kid, F(1.8), n, 'narrow')
    rot(kid.neck, 1, (6, 0, 0)); rot(kid.neck, n, (10, 0, -6))
    c = camera('Cam', 50, (-11.0, -18.6, 4.3), kid.head)
    c.data.dof.use_dof = True; c.data.dof.focus_object = kid.head; c.data.dof.aperture_fstop = 1.8
    cam_move(c, 1, n, (-11.2, -18.3, 4.3), (-10.6, -18.9, 4.2))
    return n

def sh19():  # OTS from behind the kid; he stands up: "What are you talking about?" (38.6–40.5)
    mc, kid = court_pair(); n = F(1.9)
    sit(mc, 1); rot(mc.neck, 1, (-6, 0, 30))
    # stand up
    loc(mc.root, F(0.9), (-12, -18.4, 0)); rot(mc.hipL, F(0.9), (0, 0, 0)); rot(mc.hipR, F(0.9), (0, 0, 0))
    rot(mc.shL, F(0.9), (0, 0, -3)); rot(mc.shR, F(0.9), (0, 0, 3))
    rot(mc.root, F(0.9), (0, 0, 0)); rot(mc.root, F(1.4), (0, 0, 49)); rot(mc.neck, F(1.4), (-4, 0, 0))
    face(mc, 1, None, 'tense'); lipsync(mc, '11', F(0.1), rest='tense')
    c = camera('Cam', 40, (-4.2, -24.8, 5.4), (-12, -18.4, 3.8))
    c.data.dof.use_dof = True; c.data.dof.focus_object = mc.head; c.data.dof.aperture_fstop = 2.0
    cam_move(c, 1, n, (-4.0, -25.0, 5.2), (-4.4, -24.6, 5.8), (-12, -18.4, 3.6), (-12, -18.4, 4.6))
    return n

def sh20():  # the kid, closer and darker: "My brother disappeared yesterday..." (40.5–42.3)
    mc, kid = court_pair(); n = F(1.8)
    mc.root.rotation_euler = (0, 0, math.radians(49))
    face(kid, 1, 'worried', 'neutral'); lipsync(kid, '12', F(0.05), rest='neutral')
    rot(kid.neck, 1, (10, 0, -4)); rot(kid.neck, n, (14, 0, -8))
    for o in bpy.data.objects:
        if o.name.startswith('cspot') and o.type == 'LIGHT': o.data.energy = 4000
    c = camera('Cam', 45, (-11.4, -18.8, 4.4), kid.head)
    c.data.dof.use_dof = True; c.data.dof.focus_object = kid.head; c.data.dof.aperture_fstop = 1.6
    cam_move(c, 1, n, (-11.0, -19.6, 4.4), (-10.6, -19.9, 4.2))
    return n

# ============================================================ SCENE 5 — the discovery
def sh22():  # the abandoned house; he walks up the path (44.3–46.3)
    abandoned_ext(); n = F(2.0)
    mc = make_mc(); walk(mc, 1, n, (0.4, -14, 0), (0.2, -6, 0), heading=180, stride=12, swing=22)
    fl = spot('flash', (1.2, -14.3, 3.4), (0.2, 6, 2), 900, (0.85, 0.9, 1.0), 30, 0.3, 0.05)
    fl.parent = mc.shR; fl.location = (0, -0.4, -1.9); fl.constraints.clear(); fl.rotation_euler = (math.radians(95), 0, 0)
    c = camera('Cam', 28, (2.6, -26, 2.0), (0, 8, 5))
    cam_move(c, 1, n, (2.6, -26, 1.6), (1.6, -19, 2.6), (0, 8, 5), (0, 8, 5.5))
    return n

def room_mc(screens=None):
    control_room(screens or scr_paths())
    mc = make_mc(); mc.root.location = (0, 0.5, 0); mc.root.rotation_euler = (0, 0, math.radians(180))
    return mc

def sh23():  # through the doorway: the monitor wall (46.3–48.6)
    control_room(scr_paths()); n = F(2.3)
    mc = make_mc(); walk(mc, 1, n - 6, (0.4, -11, 0), (0.2, -1.5, 0), heading=180, stride=12, swing=20)
    c = camera('Cam', 24, (1.6, -15.5, 4.2), (0, 6, 5))
    c.data.dof.use_dof = True; c.data.dof.focus_distance = 14; c.data.dof.aperture_fstop = 2.8
    cam_move(c, 1, n, (1.6, -16.5, 4.0), (1.0, -8.5, 4.8), (0, 6, 5.0), (0, 6, 5.6))
    return n

def sh24():  # pan across the monitors and push into his (48.6–51.2)
    control_room(scr_paths()); n = F(2.6)
    c = camera('Cam', 35, (-6, 0.5, 6.8), (-4.6, 6.3, 7.6))
    cam_move(c, 1, F(1.1), (-5.5, 0.4, 7.4), (2.0, 0.6, 5.4), (-4.6, 6.3, 7.6), (4.6, 6.3, 4.7))
    cam_move(c, F(1.1), n, (2.0, 0.6, 5.4), (0, 3.2, 4.75), (4.6, 6.3, 4.7), (0, 6.3, 4.75))
    return n

def sh25():  # his face in the blue glow; the phone starts to ring (51.2–52.0)
    mc = room_mc(); n = F(0.8)
    face(mc, 1, None, 'tense'); rot(mc.neck, 1, (6, 0, 0)); rot(mc.neck, n, (2, 0, -10))
    c = camera('Cam', 50, (-4.2, 3.2, 4.8), mc.head)
    c.data.dof.use_dof = True; c.data.dof.focus_object = mc.head; c.data.dof.aperture_fstop = 1.8
    cam_move(c, 1, n, (-4.3, 3.3, 4.8), (-4.0, 3.0, 4.8))
    return n

def sh26():  # he answers; the unknown voice (52.0–55.6)
    mc = room_mc(); n = F(3.6)
    phone_in_hand(mc); face(mc, 1, None, 'tense')
    rot(mc.shR, 1, (-35, 0, 6)); rot(mc.shR, F(0.5), (-8, 122, -6)); rot(mc.shR, n, (-8, 124, -6))
    rot(mc.neck, 1, (6, 0, -10)); rot(mc.neck, F(0.6), (0, -8, -14)); rot(mc.neck, n, (4, -8, -18))
    c = camera('Cam', 50, (4.4, 2.6, 5.2), mc.head)
    c.data.dof.use_dof = True; c.data.dof.focus_object = mc.head; c.data.dof.aperture_fstop = 2.0
    cam_move(c, 1, n, (4.6, 2.8, 5.2), (3.8, 2.0, 5.0))
    return n

def sh27():  # "Who is this?" (55.6–57.0)
    mc = room_mc(); n = F(1.4)
    phone_in_hand(mc); rot(mc.shR, 1, (-8, 124, -6)); rot(mc.neck, 1, (4, -8, -18))
    face(mc, 1, None, 'tense'); lipsync(mc, '14', F(0.05), rest='tense')
    c = camera('Cam', 45, (-1.4, 5.2, 4.8), mc.head)
    c.data.dof.use_dof = True; c.data.dof.focus_object = mc.head; c.data.dof.aperture_fstop = 1.8
    cam_move(c, 1, n, (-1.6, 5.4, 4.8), (-1.2, 4.9, 4.8))
    return n

def sh28():  # over his shoulder, push to his own monitor: "I'm the reason you still exist." (57.0–59.9)
    mc = room_mc(); n = F(2.9)
    phone_in_hand(mc); rot(mc.shR, 1, (-8, 124, -6)); rot(mc.neck, 1, (-4, 0, 0))
    c = camera('Cam', 35, (1.6, -3.6, 5.4), (0, 6.3, 4.75))
    c.data.dof.use_dof = True; c.data.dof.focus_distance = 9.5; c.data.dof.aperture_fstop = 2.8
    cam_move(c, 1, n, (1.8, -4.2, 5.4), (1.3, 1.6, 5.4))
    return n

# ============================================================ SCENE 6 — the double
def room_double():
    mc = room_mc()
    d = make_double(); d.root.location = (0, -9.6, 0); d.root.rotation_euler = (0, 0, math.radians(180))
    area('dbl_fill', (0, -5, 6), (0, -9.6, 4.5), 260, (0.35, 0.5, 1.0), 3)
    # red rim light from the corridor behind him, and a cold top light
    spot('red_rim', (0, -15, 7), (0, -9.6, 3), 6000, (1.0, 0.04, 0.03), 60, 0.4, 0.3)
    spot('red_rim2', (-3, -13, 3), (0, -9.6, 4), 2500, (1.0, 0.06, 0.04), 50, 0.5, 0.3)
    return mc, d

def sh29():  # he lowers the phone and slowly turns around (59.9–61.8)
    mc, d = room_double(); n = F(1.9)
    phone_in_hand(mc)
    rot(mc.shR, 1, (-8, 124, -6)); rot(mc.shR, F(0.5), (-10, 0, 4))
    rot(mc.root, 1, (0, 0, 180)); rot(mc.root, F(0.6), (0, 0, 180)); rot(mc.root, n, (0, 0, 20))
    rot(mc.neck, 1, (0, 0, 0)); rot(mc.neck, F(0.6), (0, 0, -30)); rot(mc.neck, n, (0, 0, 0))
    face(mc, 1, None, 'tense')
    for o in bpy.data.objects:  # the double is only a dark shape here
        if o.name.startswith('red_rim') and o.type == 'LIGHT':
            o.data.energy = 0; o.data.keyframe_insert('energy', frame=1)
            o.data.energy = 0; o.data.keyframe_insert('energy', frame=F(1.2))
            o.data.energy = 4000; o.data.keyframe_insert('energy', frame=n)
    c = camera('Cam', 30, (-1.6, 4.0, 5.0), (0, -4.0, 4.0))
    c.data.dof.use_dof = True; c.data.dof.focus_object = mc.head; c.data.dof.aperture_fstop = 2.2
    cam_move(c, 1, n, (-1.7, 4.2, 5.0), (-1.3, 3.6, 4.9))
    return n

def sh30():  # the reveal: the double in the doorway (61.8–63.4)
    mc, d = room_double(); n = F(1.6)
    mc.root.rotation_euler = (0, 0, 0)
    face(d, 1, 'cold', 'neutral'); rot(d.neck, 1, (0, 0, 0)); rot(d.neck, n, (0, 8, 0))
    c = camera('Cam', 40, (2.4, 3.0, 4.3), d.head)
    c.data.dof.use_dof = True; c.data.dof.focus_object = d.head; c.data.dof.aperture_fstop = 2.0
    cam_move(c, 1, n, (2.5, 3.4, 4.3), (1.9, 1.2, 4.4))
    return n

def sh31():  # "Who the hell are you?" (63.4–65.0)
    mc, d = room_double(); n = F(1.6)
    mc.root.rotation_euler = (0, 0, 0)
    face(mc, 1, None, 'tense'); lipsync(mc, '16', F(0.05), rest='tense')
    rot(mc.neck, 1, (2, 0, 0)); rot(mc.neck, n, (-2, 0, 0))
    c = camera('Cam', 50, (-0.6, -4.4, 4.85), mc.head)
    c.data.dof.use_dof = True; c.data.dof.focus_object = mc.head; c.data.dof.aperture_fstop = 1.8
    cam_move(c, 1, n, (-0.7, -4.8, 4.85), (-0.5, -3.9, 4.85))
    return n

def sh32():  # the double: "I'm you." then his smirk (65.0–66.6)
    mc, d = room_double(); n = F(1.6)
    mc.root.rotation_euler = (0, 0, 0)
    face(d, 1, 'cold', 'neutral'); lipsync(d, '17', F(0.15), rest='neutral')
    face(d, F(1.15), 'cold', 'smirk')
    rot(d.neck, 1, (0, 6, 0)); rot(d.neck, n, (-3, 10, 0))
    c = camera('Cam', 50, (0.5, -5.2, 4.85), d.head)
    c.data.dof.use_dof = True; c.data.dof.focus_object = d.head; c.data.dof.aperture_fstop = 1.6
    cam_move(c, 1, n, (0.5, -4.6, 4.85), (0.35, -5.6, 4.8))
    return n

SHOTS = {k: v for k, v in globals().items() if k.startswith('sh') and callable(v)}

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
