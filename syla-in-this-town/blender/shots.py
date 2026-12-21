"""Every shot of the episode. Each shot builds its set and cast, keys the action
and camera on frames 1..N (24 fps), and returns N.

Street: runs along X. North sidewalk y 7..10.5 (top z 0.35). Candy shop door
(37, 14). Gym door (-26, 13). Interiors: candy room at (0, 300), gym at (300, 300).
Heading 0 faces -Y; +X is pi/2; -X is -pi/2; +Y is pi.
"""
import math, random, bpy
from math import pi, radians as rad
from mathutils import Euler, Vector
import lib
from lib import *
import cast as C

SHOTS = {}
SW = 0.35  # sidewalk top


def shot(name, setting="town", light="day"):
    def deco(fn):
        SHOTS[name] = (fn, setting, light)
        return fn
    return deco


def frames_of(line):
    import wave
    w = wave.open(os.path.join(VO, line + ".wav"))
    n = w.getnframes() / w.getframerate(); w.close()
    return int(math.ceil(n * FPS))


def life(R, f0, f1, seed=0, blinks=True):
    idle(R, f0, f1, seed=seed)
    if blinks:
        r = random.Random(seed + 5)
        f = f0 + r.randint(10, 30)
        while f < f1 - 4:
            blink(R, [f]); f += r.randint(40, 70)


# shot sizes: (frame height in units, centre height above the ground)
SIZES = {"CU": (3.0, 5.6), "MCU": (4.4, 5.2), "MS": (6.0, 4.6), "FS": (9.0, 3.7), "WS": (13.0, 4.6)}


def front(h_deg, off=0.0):
    """World angle (deg) of the point straight in front of someone with heading h."""
    return h_deg - 90 + off


def shoot(cam, f, subj, ang, size="MS", lens=30, g=SW, up=0.3, dx=0.0, interp="EASE", k=1.0):
    h, c = SIZES[size] if isinstance(size, str) else size
    h *= k; c *= k
    d = h * lens / 24
    a = math.radians(ang)
    zc = g + c
    cam.at(f, (subj[0] + d * math.cos(a), subj[1] + d * math.sin(a), zc + up),
           (subj[0] + dx, subj[1], zc), lens=lens, interp=interp)


def townsfolk(n, xs, seed=3, y=9.0, heading=0.0, walking=False, f1=60):
    r = random.Random(seed)
    out = []
    for i in range(n):
        spec = C.TOWN[(i + seed) % len(C.TOWN)]
        R = make_char(f"town{i}", spec, (xs[i], y + r.uniform(-0.8, 0.8), SW), heading + r.uniform(-0.4, 0.4))
        if walking:
            d = r.choice([-1, 1])
            walk(R, 1, f1, (xs[i], y), (xs[i] + d * f1 / 24 * 3.2, y))
        else:
            life(R, 1, f1, seed=i)
        out.append(R)
    return out


def bike(name, loc, heading):
    g = empty(name, loc); g.rotation_euler.z = heading
    fr = mat("bikeframe", "#e8442e", 0.4, 0.3)
    tyre = mat("tyre", "#1b1b1d", 0.8)
    for x in (-1.6, 1.6):
        cyl("bw", 1.1, 0.25, (x, 0, 1.1), tyre, g, rot=(rad(90), 0, 0), verts=20)
        cyl("bwr", 0.8, 0.28, (x, 0, 1.1), mat("rim", "#b8bcc4", 0.3, 0.8), g, rot=(rad(90), 0, 0), verts=14)
    box("bf1", (3.2, 0.2, 0.2), (0, 0, 1.9), fr, g)
    box("bf2", (0.2, 0.2, 1.4), (-0.5, 0, 1.9), fr, g, rot=(0, rad(-20), 0))
    box("seat", (0.9, 0.5, 0.2), (-0.7, 0, 2.6), tyre, g)
    box("bar", (0.2, 1.6, 0.2), (1.3, 0, 2.9), tyre, g)
    return g


# ===================================================================== SCENE 1

@shot("s01")
def s01():
    """Aerial over the town: fly down the street. Bike, cars, people."""
    N = 84
    c1 = car("c1", -40, -3.5, 0, "#2c6fd1"); drive(c1, 1, N, (-60, -3.5), (10, -3.5))
    c2 = car("c2", 60, 3.5, pi, "#e8442e"); drive(c2, 1, N, (80, 3.5), (0, 3.5))
    c3 = car("bus", 0, -3.5, 0, "#f2b01e", "bus"); drive(c3, 1, N, (-110, -3.5), (-60, -3.5))
    b = bike("bike", (0, -9, SW), 0)
    rider = make_char("rider", C.TOWN[2], (0, 0, 0), 0)
    rider.root.parent = b; rider.root.location = (-0.6, 0, 0.6); rider.root.rotation_euler.z = -pi / 2 + pi / 2
    rider.root.rotation_euler.z = pi / 2 * 0  # aligned with the bike via parent
    rider.root.rotation_euler.z = -pi / 2 + pi  # face +X locally
    for f in range(1, N + 1, 3):
        a = f * 0.35
        rider.leg_R.rotation_euler.x = rad(-60 + 30 * math.sin(a)); rider.leg_R.keyframe_insert("rotation_euler", index=0, frame=f)
        rider.leg_L.rotation_euler.x = rad(-60 - 30 * math.sin(a)); rider.leg_L.keyframe_insert("rotation_euler", index=0, frame=f)
    pose_arm(rider, "R", 1, (-70, 0, 0)); pose_arm(rider, "L", 1, (-70, 0, 0))
    b.location = (-20, -9, SW); b.keyframe_insert("location", frame=1)
    b.location = (12, -9, SW); b.keyframe_insert("location", frame=N); set_interp(b)
    townsfolk(5, [-6, 4, 14, 22, 30], seed=1, y=9.2, walking=True, f1=N)
    two = townsfolk(2, [26, 28], seed=4, y=-9.0, heading=0)
    two[0].root.rotation_euler.z = -pi / 2; two[1].root.rotation_euler.z = pi / 2
    talk(two[0], "n1", 10, head_bob=True)
    cam = Cam(24)
    cam.at(1, (-30, -30, 48), (10, 4, 0))
    cam.at(N, (-8, -22, 18), (18, 6, 2))
    return N


@shot("s02")
def s02():
    """'Some were rich.' Rich guy leaning on his gold car, crown, smirk."""
    N = 40
    car_ = car("lux", 8, 4.4, 0, "#e6b33a", "lux")
    R = make_char("rich", C.RICH, (8.5, 1.3, 0), rad(12))
    R.root.rotation_euler.x = rad(7)
    pose_arm(R, "R", 1, (0, 0, rad(0)))
    life(R, 1, N, seed=2)
    pose_arm(R, "L", 1, (-10, 0, 40)); pose_arm(R, "L", 12, (-150, 0, 20)); pose_arm(R, "L", 20, (-150, 0, 20))
    pose_arm(R, "L", 28, (-10, 0, 40))
    set_face(R, 1, "normal", "smirk"); set_face(R, 16, "blink"); set_face(R, 19, "normal")
    cam = Cam(30)
    shoot(cam, 1, (8.5, 1.3), front(12, 18), "MS", 30, g=0)
    shoot(cam, N, (8.5, 1.3), front(12, 10), "MCU", 30, g=0)
    return N


@shot("s03")
def s03():
    """'Some were popular.' The girl laughing with two friends."""
    N = 40
    G = make_char("girl", C.GIRL, (60, 9.0, SW), rad(-10))
    F1 = make_char("f1", C.TOWN[1], (57.5, 9.6, SW), rad(-60))
    F2 = make_char("f2", C.TOWN[3], (62.6, 9.4, SW), rad(50))
    for R, s in ((G, 1), (F1, 2), (F2, 3)):
        life(R, 1, N, seed=s)
    set_face(G, 1, "happy", "grin"); set_face(F1, 1, "happy", "grin"); set_face(F2, 1, "normal", "talk")
    gesture_wave(G, 6, 26, "L")
    jump(F2, 14, 0.6, 8)
    cam = Cam(26)
    shoot(cam, 1, (60, 9.2), -92, "FS", 26)
    shoot(cam, N, (60, 9.2), -90, (7.5, 4.2), 26)
    return N


@shot("s04")
def s04():
    """'Some thought they were legends.' Dunk on the court and a flex."""
    N = 52
    R = make_char("baller", C.GYM1, (0, -30, 0.2), pi)
    ball = sphere("ball", 0.75, (0, 0, 0), mat("ballm", "#ff6a1a", 0.6))
    # run up and jump to the rim at (0, -35.6, 6.3)
    walk(R, 1, 16, (0, -26), (0, -32), stride=3.4)
    R.root.location = (0, -32, 0.2); R.root.keyframe_insert("location", frame=17)
    R.root.location = (0, -34.4, 4.4); R.root.keyframe_insert("location", frame=26)
    R.root.location = (0, -33.5, 0.2); R.root.keyframe_insert("location", frame=34)
    pose_arm(R, "R", 18, (-170, 0, 0)); pose_arm(R, "L", 18, (-170, 0, 0))
    pose_arm(R, "R", 30, (-30, 0, 0)); pose_arm(R, "L", 30, (-30, 0, 0))
    # ball follows the hand then drops through the rim
    ball.parent = None
    for f, p in [(1, (0.9, -28.6, 2.2)), (16, (0.9, -32.6, 2.4)), (24, (0, -34.8, 8.0)), (27, (0, -35.6, 6.8)),
                 (31, (0, -35.6, 4.0)), (37, (0.6, -35.0, 0.9)), (43, (1.2, -34.0, 2.2)), (50, (1.6, -33.0, 0.9))]:
        ball.location = p; ball.keyframe_insert("location", frame=f)
    # flex at the end, facing camera
    turn(R, 34, 40, 0, rad(136))
    for a, s in ((R.arm_R, -1), (R.arm_L, 1)):
        key(a, "rotation_euler", 38, Euler((0, 0, 0)))
        key(a, "rotation_euler", 44, Euler((0, -s * rad(95), 0)))
    set_face(R, 1, "angry", "yell"); set_face(R, 34, "angry", "grin")
    cam = Cam(22)
    cam.at(1, (7.5, -17.0, 4.2), (0, -30, 4.4))
    cam.at(N, (6.5, -18.0, 4.4), (0, -32.5, 4.6))
    return N


@shot("s05")
def s05():
    """'But nobody knew what was coming.' Low on the road, a black SUV far away."""
    N = 60
    suv = car("suv", 0, 3.5, 0, "#0c0c0e", "suv")
    drive(suv, 1, N, (-160, 3.5), (-95, 3.5))
    townsfolk(2, [-30, -24], seed=6, y=9.3)
    cam = Cam(55)
    cam.at(1, (-40, 1.5, 1.0), (-120, 3.5, 2.6))
    cam.at(N, (-42, 1.5, 0.9), (-110, 3.5, 2.6))
    return N


# ===================================================================== SCENE 2

@shot("s06")
def s06():
    """The SUV rolls past low and stops: wheels close-up."""
    N = 48
    suv = car("suv", 0, 3.5, 0, "#0c0c0e", "suv")
    drive(suv, 1, 30, (-30, 3.5), (8, 3.5), ease="EASE_OUT")
    suv.keyframe_insert("location", frame=N)
    cam = Cam(26)
    cam.at(1, (-4, -5.5, 1.6), (-16, 3.5, 1.8))
    cam.at(30, (3.0, -8.0, 1.7), (7.5, 3.5, 1.9))
    cam.at(N, (3.3, -7.4, 1.65), (7.5, 3.5, 1.9))
    return N


def suv_with_door(x=8):
    suv = car("suv", x, 3.5, 0, "#0c0c0e", "suv")
    hinge = empty("hinge", (1.8, 2.32, 0), suv)
    box("door", (3.2, 0.2, 3.6), (-1.6, 0, 3.1), mat("car_#0c0c0e", "#0c0c0e", 0.25, 0.2, spec=0.7), hinge, bevel=0.1)
    box("doorglass", (2.6, 0.22, 1.3), (-1.6, 0, 4.7), mat("carglass", "#1d2833", 0.05, spec=0.9), hinge)
    box("handle", (0.6, 0.1, 0.15), (-2.6, 0.12, 3.6), mat("chrome", "#d9dde3", 0.15, 1.0), hinge)
    box("dark", (3.0, 0.1, 3.0), (x + 0.2, 3.5 + 2.28, 3.4), mat("interior", "#050506", 0.9))
    return suv, hinge


@shot("s07")
def s07():
    """The door opens (from the sidewalk side)."""
    N = 32
    suv, hinge = suv_with_door()
    hinge.rotation_euler.z = 0; hinge.keyframe_insert("rotation_euler", index=2, frame=6)
    hinge.rotation_euler.z = rad(-62); hinge.keyframe_insert("rotation_euler", index=2, frame=16)
    set_interp(hinge, "EASE_OUT")
    cam = Cam(28)
    cam.at(1, (3.0, 16.0, 4.6), (8.4, 5.8, 3.2))
    cam.at(N, (3.6, 15.2, 4.4), (8.4, 5.8, 3.2))
    return N


def hero_out_of_car(f_step=8):
    """Hero standing by the open door; right foot lands on the sidewalk at f_step."""
    suv, hinge = suv_with_door()
    hinge.rotation_euler.z = rad(-62)
    H = C.hero((7.4, 7.9, SW), pi * 0.92)
    return suv, H


@shot("s08")
def s08():
    """Black sneaker touches the ground."""
    N = 34
    suv, H = hero_out_of_car()
    H.root.location = (7.4, 6.6, 0.9); H.root.keyframe_insert("location", frame=1)
    H.root.location = (7.4, 7.9, SW); H.root.keyframe_insert("location", frame=12)
    set_interp(H.root, "EASE_OUT")
    key(H.leg_R, "rotation_euler", 1, Euler((rad(-35), 0, 0)))
    key(H.leg_R, "rotation_euler", 12, Euler((0, 0, 0)))
    key(H.leg_L, "rotation_euler", 1, Euler((rad(10), 0, 0)))
    key(H.leg_L, "rotation_euler", 18, Euler((0, 0, 0)))
    cam = Cam(38)
    cam.at(1, (5.2, 11.6, 0.55), (7.3, 8.6, 0.7))
    cam.at(N, (5.0, 11.4, 0.5), (7.3, 8.6, 0.7))
    return N


@shot("s09")
def s09():
    """Tilt up the trousers: the red vertical SYLA."""
    N = 40
    suv, H = hero_out_of_car()
    H.root.rotation_euler.z = pi
    life(H, 1, N, seed=1, blinks=False)
    cam = Cam(35)
    cam.at(1, (7.8, 13.3, 1.4), (7.75, 7.9, 1.3))
    cam.at(N, (7.8, 13.0, 2.8), (7.75, 7.9, 2.6))
    return N


@shot("s10")
def s10():
    """Jacket zipper and the red 24 on the chest, slow push."""
    N = 34
    suv, H = hero_out_of_car()
    H.root.rotation_euler.z = rad(180)
    life(H, 1, N, seed=1, blinks=False)
    cam = Cam(40)
    cam.at(1, (7.1, 13.6, 4.4), (7.1, 7.9, 4.1))
    cam.at(N, (7.1, 12.8, 4.5), (7.1, 7.9, 4.2))
    return N


@shot("s11")
def s11():
    """Full reveal from a low angle. He adjusts the jacket and steps forward."""
    N = 60
    suv, H = hero_out_of_car()
    H.root.rotation_euler.z = pi
    life(H, 1, N, seed=1)
    # both hands tug the collar
    for a, s in ((H.arm_R, -1), (H.arm_L, 1)):
        key(a, "rotation_euler", 10, Euler((0, 0, 0)))
        key(a, "rotation_euler", 18, Euler((rad(-125), -s * rad(25), 0)))
        key(a, "rotation_euler", 26, Euler((rad(-118), -s * rad(22), 0)))
        key(a, "rotation_euler", 34, Euler((0, 0, 0)))
    key(H.head, "rotation_euler", 18, Euler((0, 0, 0)))
    key(H.head, "rotation_euler", 24, Euler((rad(-6), 0, rad(8))))
    key(H.head, "rotation_euler", 34, Euler((0, 0, 0)))
    walk(H, 38, N, (7.4, 7.9), (7.4, 9.6), stride=3.0, swagger=1)
    cam = Cam(22)
    cam.at(1, (7.6, 15.6, 1.2), (7.4, 7.9, 4.4))
    cam.at(N, (7.6, 15.0, 1.2), (7.4, 8.2, 4.4))
    return N


@shot("s12")
def s12():
    """Best friend runs in waving: 'Yo! You're finally here!'"""
    N = 14 + frames_of("bf1") + 10
    H = C.hero((7.4, 9.0, SW), pi / 2 - 0.2)
    B = make_char("bf", C.BF, (20, 9.4, SW), -pi / 2)
    life(H, 1, N, seed=1)
    walk(B, 1, 14, (20, 9.4), (11.0, 9.4), stride=3.6, swing=45)
    turn(B, 14, 18, -pi / 2, -pi / 2 - 0.2)
    life(B, 15, N, seed=3)
    talk(B, "bf1", 12, open_shape="talk", gesture=lambda R, a, b: gesture_wave(R, a - 8, b, "R"))
    set_face(B, 1, "happy", "grin")
    cam = Cam(26)
    cam.at(1, (9.5, -2.5, 4.4), (10.5, 9.2, 3.8))
    cam.at(N, (9.0, -1.0, 4.4), (9.5, 9.2, 4.0))
    return N


@shot("s13")
def s13():
    """Hero close-up: 'What's good?' Small nod."""
    N = 8 + frames_of("p1") + 14
    H = C.hero((7.4, 9.0, SW), pi / 2 - 0.25)
    B = make_char("bf", C.BF, (11.0, 9.4, SW), -pi / 2 - 0.2)
    life(H, 1, N, seed=1); life(B, 1, N, seed=3)
    set_face(B, 1, "happy", "grin")
    talk(H, "p1", 8, mouth_rest="smile", open_shape="talk")
    key(H.head, "rotation_euler", 8, Euler((0, 0, 0)))
    key(H.head, "rotation_euler", 12, Euler((rad(8), 0, 0)))
    key(H.head, "rotation_euler", 18, Euler((0, 0, 0)))
    # fist bump at the end
    pose_arm(B, "R", N - 12, (0, 0, 0)); pose_arm(B, "R", N - 4, (-85, 0, 10))
    pose_arm(H, "L", N - 12, (0, 0, 0)); pose_arm(H, "L", N - 4, (-85, 0, -10))
    cam = Cam(42)
    cam.at(1, (10.6, 3.0, 5.0), (7.4, 9.0, 4.9))
    cam.at(N, (10.2, 3.6, 5.0), (7.4, 9.0, 5.0))
    return N


@shot("s14")
def s14():
    """'Come on. I'll show you around.' They start walking along the street."""
    N = 4 + frames_of("bf2") + 30
    H = C.hero((7.4, 9.0, SW), pi / 2 - 0.25)
    B = make_char("bf", C.BF, (11.0, 9.4, SW), -pi / 2 - 0.2)
    set_face(B, 1, "happy", "grin")
    life(H, 1, 24, seed=1)
    talk(B, "bf2", 4, gesture=lambda R, a, b: gesture_point(R, a, b, "L"))
    walk(B, 22, N, (11.0, 9.4), (11.0 + 16, 9.4), stride=3.0)
    walk(H, 28, N, (7.4, 9.0), (7.4 + 13, 9.0), stride=3.0, swagger=1)
    cam = Cam(24)
    cam.at(1, (14, -1.0, 5.0), (10, 9.2, 3.8))
    cam.at(N, (22, -0.5, 5.0), (19, 9.2, 3.8), interp="EASE_IN")
    return N


@shot("s15")
def s15():
    """Leo by the fence, side-eye: 'Wait... who's that guy?'"""
    N = 6 + frames_of("r1") + 12
    L = make_char("leo", C.LEO, (23.5, 11.4, 0), rad(24))
    can = cyl("soda", 0.28, 0.75, (0, -0.45, -2.25), mat("soda", "#d4141c", 0.3, 0.5), L.arm_L, verts=12)
    pose_arm(L, "L", 1, (-70, 0, 0))
    H = C.hero((14, 9.0, SW), pi / 2)
    B = make_char("bf", C.BF, (17.5, 9.4, SW), pi / 2)
    walk(H, 1, N, (14, 9.0), (21, 9.0), stride=3.0, swagger=1)
    walk(B, 1, N, (17.5, 9.4), (25.0, 9.4), stride=3.0)
    life(L, 1, N, seed=4)
    set_face(L, 1, "side", "flat")
    look(L, 1, -40, 0, 8)
    talk(L, "r1", 6, mouth_rest="flat")
    set_face(L, 6 + frames_of("r1"), "wide")
    cam = Cam(34)
    cam.at(1, (27.5, 2.5, 4.6), (22.5, 10.0, 4.0), lens=26)
    cam.at(N, (27.2, 3.0, 4.6), (22.3, 10.0, 4.2), lens=26)
    return N


# ===================================================================== SCENE 3 (candy shop)

@shot("s16")
def s16():
    """Exterior of the candy shop; the two walk in."""
    N = 40
    H = C.hero((30, 9.0, SW), pi / 2)
    B = make_char("bf", C.BF, (33, 9.6, SW), pi / 2)
    walk(B, 1, 24, (31.5, 9.6), (37.0, 13.0), stride=3.0)
    walk(H, 1, 34, (28.0, 9.0), (36.0, 12.6), stride=3.0, swagger=1)
    townsfolk(2, [22, 44], seed=8, y=9.6)
    cam = Cam(24)
    cam.at(1, (31, -5, 5.5), (34, 14, 5.0))
    cam.at(N, (33, -3, 5.5), (35, 14, 5.0))
    return N


def candy_set():
    room, s24 = candy_interior(0, 300)
    s24.hide_render = True
    O = make_char("shop", C.SHOP, (0, 305.0, 0), 0)
    return room, s24, O


@shot("s17", "candy")
def s17():
    """Interior wide. Owner: 'Welcome! What can I get you?'"""
    N = 8 + frames_of("so1") + 10
    room, s24, O = candy_set()
    H = C.hero((-1.6, 296.6, 0), pi)
    B = make_char("bf", C.BF, (2.2, 296.0, 0), pi - 0.3)
    walk(H, 1, 12, (-1.6, 293.0), (-1.6, 296.6), stride=3, swagger=1)
    walk(B, 1, 12, (2.6, 292.4), (2.2, 296.0), stride=3)
    life(O, 1, N, seed=7)
    talk(O, "so1", 8, mouth_rest="grin", gesture=gesture_both_up)
    cam = Cam(22)
    cam.at(1, (0, 286.5, 7.5), (0, 302, 4.5))
    cam.at(N, (0, 288.5, 7.0), (0, 302, 4.8))
    return N


@shot("s18", "candy")
def s18():
    """Hero close-up: 'Whatever you got.'"""
    N = 6 + frames_of("p2") + 12
    room, s24, O = candy_set()
    H = C.hero((-1.6, 296.6, 0), pi)
    life(H, 1, N, seed=1)
    talk(H, "p2", 6, mouth_rest="smile")
    cam = Cam(38)
    cam.at(1, (-2.3, 302.6, 5.7), (-1.6, 296.6, 5.5))
    cam.at(N, (-2.2, 302.1, 5.7), (-1.6, 296.6, 5.6))
    return N


@shot("s19", "candy")
def s19():
    """Owner's reaction: eyes go wide, then he shoves the whole candy bowl forward."""
    N = 30
    room, s24, O = candy_set()
    life(O, 1, N, seed=7)
    set_face(O, 1, "normal", "grin"); set_face(O, 4, "wide", "o"); set_face(O, 14, "happy", "grin")
    jump(O, 4, 0.5, 6)
    bowl = empty("bowl", (0, 302.2, 4.4))
    cyl("bowlm", 1.3, 0.6, (0, 0, 0.3), mat("bowl", "#4fc3ff", 0.3), bowl, verts=18, r2=0.9)
    for i in range(9):
        sphere("bc", 0.38, (math.cos(i) * 0.7, math.sin(i) * 0.7, 0.75), mat("cand" + str(i % 5), ["#ff4f8b", "#ffd23f", "#4fc3ff", "#7ed957", "#b46bff"][i % 5], 0.3), bowl, sub=1)
    key(bowl, "location", 14, Vector((0, 303.0, 4.4)))
    key(bowl, "location", 20, Vector((0, 300.9, 4.4)))
    pose_arm(O, "R", 14, (0, 0, 0)); pose_arm(O, "R", 20, (-80, 0, 0))
    pose_arm(O, "L", 14, (0, 0, 0)); pose_arm(O, "L", 20, (-80, 0, 0))
    cam = Cam(36)
    cam.at(1, (0.6, 295.0, 5.6), (0, 305, 5.6))
    cam.at(N, (0.5, 296.0, 5.6), (0, 305, 5.6))
    return N


@shot("s20", "candy")
def s20():
    """The kid tugs his mom and points: 'Mom... I want that outfit.'"""
    N = 8 + frames_of("k1") + 12
    room, s24, O = candy_set()
    K = make_char("kid", C.KID, (-8.0, 296.0, 0), rad(90))
    M = make_char("mom", C.TOWN[3], (-10.6, 298.8, 0), rad(110))
    H = C.hero((-1.6, 296.6, 0), pi)
    life(K, 1, N, seed=9); life(M, 1, N, seed=10); life(H, 1, N, seed=1, blinks=False)
    set_face(K, 1, "wide", "o")
    pose_arm(K, "L", 6, (0, 0, 0)); pose_arm(K, "L", 10, (-90, 0, -20))
    pose_arm(K, "R", 1, (-40, 0, -30))
    talk(K, "k1", 8, mouth_rest="o")
    set_face(M, 1, "normal", "smile"); look(M, 20, -30, 0, 6); set_face(M, 26, "side", "flat")
    cam = Cam(30)
    shoot(cam, 1, (-8.0, 296.0), -32, "MS", 30, g=0, k=0.8)
    shoot(cam, N, (-8.0, 296.0), -30, "MCU", 30, g=0, k=0.8)
    return N


@shot("s21", "candy")
def s21():
    """He takes a lollipop and walks out; the friend laughs."""
    N = 44
    room, s24, O = candy_set()
    H = C.hero((-1.6, 296.6, 0), pi)
    B = make_char("bf", C.BF, (2.2, 296.0, 0), pi - 0.3)
    lol = empty("lolli", (0, -0.1, -2.3), H.arm_R)
    cyl("st", 0.06, 1.4, (0, 0, 0.5), mat("stick", "#ffffff", 0.5), lol, verts=6)
    cyl("lp", 0.55, 0.2, (0, 0, 1.3), mat("lol#ff4f8b", "#ff4f8b", 0.3), lol, verts=18, rot=(rad(90), 0, 0))
    lol.scale = (0.001, 0.001, 0.001); lol.keyframe_insert("scale", frame=8)
    lol.scale = (1, 1, 1); lol.keyframe_insert("scale", frame=12)
    pose_arm(H, "R", 6, (-70, 0, 0), hold_from=1); pose_arm(H, "R", 14, (-110, 0, 0))
    pose_arm(H, "R", 20, (-110, 0, 0))
    life(O, 1, N, seed=7); set_face(O, 1, "happy", "grin")
    gesture_wave(O, 24, 40, "L")
    walk(H, 20, N, (-1.6, 296.6), (-1.6, 288.0), stride=3, swagger=1, arms=False)
    life(B, 1, N, seed=3); set_face(B, 1, "happy", "grin")
    cam = Cam(24)
    cam.at(1, (6.0, 290.5, 6.4), (-1.0, 298.0, 4.6))
    cam.at(N, (5.0, 289.0, 6.4), (-1.6, 293.0, 4.0))
    return N


@shot("s22")
def s22():
    """Outside the shop, the friend: 'Bro. You've been here for five minutes.'"""
    N = 6 + frames_of("bf3") + 12
    H = C.hero((40, 9.0, SW), pi / 2)
    B = make_char("bf", C.BF, (37, 9.6, SW), pi / 2)
    walk(H, 1, N, (38, 9.0), (47, 9.0), stride=3, swagger=1)
    walk(B, 1, N, (34.5, 9.6), (42, 9.6), stride=3, arms=False)
    set_face(B, 1, "happy", "grin")
    talk(B, "bf3", 6, gesture=gesture_shrug)
    cam = Cam(28)
    cam.at(1, (40.5, 1.6, 5.0), (36.0, 9.6, 4.6))
    cam.at(N, (48.0, 1.6, 5.0), (43.5, 9.6, 4.6), interp="LINEAR")
    return N


# ===================================================================== the girl

@shot("s23")
def s23():
    """She steps in front of them: 'Nice jacket. What does twenty-four mean?'"""
    N = 10 + frames_of("g1") + 8
    G = make_char("girl", C.GIRL, (54, 9.2, SW), -pi / 2)
    H = C.hero((48, 9.0, SW), pi / 2)
    B = make_char("bf", C.BF, (46, 9.8, SW), pi / 2)
    walk(G, 1, 10, (58, 9.6), (53.5, 9.2), stride=3)
    life(G, 10, N, seed=12); life(H, 1, N, seed=1); life(B, 1, N, seed=3)
    set_face(B, 1, "wide", "o")
    G.root.keyframe_insert("rotation_euler", index=2, frame=12)
    turn(G, 12, 16, -pi / 2, -pi / 2 + 0.25)
    talk(G, "g1", 10, mouth_rest="smirk")
    key(G.head, "rotation_euler", 30, Euler((0, rad(8), 0)))
    pose_arm(G, "R", 10, (0, 0, 0)); pose_arm(G, "R", 16, (0, 25, 0))  # hand on hip
    cam = Cam(18)
    cam.at(1, (50.8, -0.6, 4.6), (50.8, 9.2, 4.0))
    cam.at(N, (50.8, 0.4, 4.6), (50.8, 9.2, 4.2))
    return N


@shot("s24")
def s24():
    """Hero: 'Depends who's asking.' Small head tilt, then walks on past her."""
    N = 6 + frames_of("p3") + 30
    G = make_char("girl", C.GIRL, (53.5, 9.2, SW), -pi / 2 + 0.25)
    H = C.hero((48, 9.0, SW), pi / 2)
    life(G, 1, N, seed=12, blinks=False); set_face(G, 1, "normal", "smirk")
    life(H, 1, 40, seed=1)
    e = talk(H, "p3", 6, mouth_rest="smirk")
    key(H.head, "rotation_euler", 6, Euler((0, 0, 0)))
    key(H.head, "rotation_euler", 14, Euler((0, rad(-10), 0)))
    key(H.head, "rotation_euler", e + 2, Euler((0, 0, 0)))
    walk(H, e + 6, N, (48, 9.0), (54, 7.6), stride=3, swagger=1)
    cam = Cam(38)
    shoot(cam, 1, (48, 9.0), -35, "CU", 38)
    shoot(cam, N, (49.5, 8.6), -38, "MCU", 38)
    return N


@shot("s25")
def s25():
    """She's left talking to air: 'I'm... asking?'"""
    N = 8 + frames_of("g2") + 12
    G = make_char("girl", C.GIRL, (53.5, 9.2, SW), -pi / 2 + 0.25)
    H = C.hero((55, 7.6, SW), pi / 2)
    walk(H, 1, N, (55, 7.6), (64, 7.6), stride=3, swagger=1)
    life(G, 1, N, seed=12)
    set_face(G, 1, "wide", "o")
    look(G, 2, 60, 0, 6)
    talk(G, "g2", 8, mouth_rest="flat")
    gesture_shrug(G, 8, 8 + frames_of("g2"))
    cam = Cam(34)
    shoot(cam, 1, (53.5, 9.2), front(-76, -10), "MCU", 34)
    shoot(cam, N, (53.5, 9.2), front(-76, -12), "CU", 34)
    return N


@shot("s26")
def s26():
    """Friend jogs past her: 'Yeah, he does that.'"""
    N = 4 + frames_of("bf4") + 14
    G = make_char("girl", C.GIRL, (53.5, 9.2, SW), -pi / 2 + 0.25)
    B = make_char("bf", C.BF, (49, 9.8, SW), pi / 2)
    life(G, 1, N, seed=12); set_face(G, 1, "normal", "flat")
    walk(B, 1, N, (49, 10.0), (58, 10.2), stride=3.4, swing=40)
    set_face(B, 1, "happy", "grin")
    talk(B, "bf4", 4, gesture=lambda R, a, b: None)
    pose_arm(B, "L", 4, (0, 0, 0)); pose_arm(B, "L", 10, (-20, -70, 0))
    cam = Cam(26)
    cam.at(1, (51.5, 0.5, 4.4), (51.5, 9.6, 3.9))
    cam.at(N, (56.5, 0.5, 4.4), (56.5, 9.6, 3.9), interp="LINEAR")
    return N


# ===================================================================== SCENE 4 (rich guy)

def rich_set():
    car("lux", 76, 4.4, 0, "#e6b33a", "lux")
    R = make_char("rich", C.RICH, (80.5, 7.7, SW), rad(-15))
    L = make_char("leo", C.LEO, (84.5, 8.4, SW), rad(-40))
    return R, L


@shot("s27")
def s27():
    """Rich guy by his gold car watches people stare: 'Who does this guy think he is?'"""
    N = 10 + frames_of("rg1") + 10
    R, L = rich_set()
    life(R, 1, N, seed=2); life(L, 1, N, seed=4)
    set_face(R, 1, "normal", "smirk"); set_face(R, 8, "angry", "frown"); set_face(L, 1, "normal", "flat")
    look(R, 2, -30, 0, 6)
    for a, s in ((R.arm_R, -1), (R.arm_L, 1)):  # arms crossed-ish
        key(a, "rotation_euler", 1, Euler((rad(-60), s * rad(40), 0)))
    talk(R, "rg1", 10, mouth_rest="frown")
    cam = Cam(32)
    shoot(cam, 1, (80.5, 7.7), -85, "MS", 32)
    shoot(cam, N, (80.5, 7.7), -88, "MCU", 32)
    return N


@shot("s28")
def s28():
    """Leo: 'That's the new guy.'"""
    N = 4 + frames_of("r2") + 8
    R, L = rich_set()
    life(R, 1, N, seed=2); life(L, 1, N, seed=4)
    set_face(R, 1, "angry", "frown"); set_face(L, 1, "normal", "flat")
    talk(L, "r2", 4, mouth_rest="flat", gesture=lambda Rr, a, b: gesture_point(Rr, a, b, "R"))
    cam = Cam(34)
    shoot(cam, 1, (84.5, 8.4), -105, "MCU", 34)
    shoot(cam, N, (84.5, 8.4), -102, (3.8, 5.3), 34)
    return N


@shot("s29")
def s29():
    """'Tell him this town already has a king.' Taps the crown."""
    N = 6 + frames_of("rg2") + 10
    R, L = rich_set()
    life(R, 1, N, seed=2); life(L, 1, N, seed=4)
    set_face(R, 1, "angry", "smirk"); set_face(L, 1, "side", "flat")
    talk(R, "rg2", 6, mouth_rest="smirk")
    pose_arm(R, "L", 20, (0, 0, 0)); pose_arm(R, "L", 28, (-160, 0, -35)); pose_arm(R, "L", 44, (-160, 0, -35))
    pose_arm(R, "L", 52, (0, 0, 0))
    cam = Cam(44)
    shoot(cam, 1, (80.5, 7.7), -92, "MCU", 44)
    shoot(cam, N, (80.5, 7.7), -90, "CU", 44)
    return N


@shot("s30")
def s30():
    """Hero walks right past him. 'HEY! I'm talking to you!'"""
    N = 30 + frames_of("rg3") + 6
    R, L = rich_set()
    H = C.hero((70, 10.0, SW), pi / 2)
    walk(H, 1, N, (71, 10.0), (87, 10.0), stride=3, swagger=1)
    life(L, 1, N, seed=4); set_face(L, 1, "wide", "o")
    life(R, 1, N, seed=2)
    set_face(R, 1, "angry", "frown")
    look(R, 8, 45, 0, 10)
    turn(R, 26, 30, rad(-15), rad(75))
    talk(R, "rg3", 28, mouth_rest="frown", open_shape="yell", gesture=gesture_both_up)
    cam = Cam(24)
    cam.at(1, (94, 9.2, 4.8), (79, 9.0, 4.0))
    cam.at(N, (92, 9.0, 4.8), (81, 9.0, 4.2), interp="LINEAR")
    return N


@shot("s31")
def s31():
    """He stops. Head turns a little. Beat. 'That's crazy.' Walks on."""
    p = frames_of("p4")
    N = 24 + p + 30
    H = C.hero((87, 10.0, SW), pi / 2)
    life(H, 1, N, seed=1, blinks=False)
    look(H, 8, -28, 0, 8)
    talk(H, "p4", 24, mouth_rest="smile")
    look(H, 24 + p + 2, 0, 0, 6)
    walk(H, 24 + p + 6, N, (87, 10.0), (95, 10.0), stride=3, swagger=1)
    cam = Cam(50)
    shoot(cam, 1, (87, 10.0), -30, "CU", 50)
    shoot(cam, N, (87, 10.0), -28, (3.3, 5.5), 50)
    return N


@shot("s32")
def s32():
    """Rich guy frozen, jaw open; his crown slides crooked."""
    N = 34
    R, L = rich_set()
    R.root.rotation_euler.z = rad(60)
    life(R, 1, N, seed=2, blinks=False)
    set_face(R, 1, "wide", "o")
    for a, s in ((R.arm_R, -1), (R.arm_L, 1)):
        key(a, "rotation_euler", 1, Euler((rad(-20), -s * rad(110), 0)))
        key(a, "rotation_euler", 10, Euler((rad(-20), -s * rad(115), 0)))
        key(a, "rotation_euler", 20, Euler((0, -s * rad(10), 0)))
    crown = [o for o in bpy.data.objects if (o.name.startswith("crown") or o.name.startswith("spike")) and o.parent == R.head]
    piv = empty("crownpiv", (0.5, 0, 1.6), R.head)
    for o in crown:
        o.parent = piv; o.location = (o.location.x - 0.5, o.location.y, o.location.z - 1.6)
    key(piv, "rotation_euler", 8, Euler((0, 0, 0)))
    key(piv, "rotation_euler", 18, Euler((0, rad(-28), 0)))
    set_interp(piv, "EASE_IN")
    set_face(L, 1, "side", "grin"); life(L, 1, N, seed=4)
    cam = Cam(48)
    shoot(cam, 1, (80.5, 7.7), -30, "MCU", 48)
    shoot(cam, N, (80.5, 7.7), -30, "CU", 48)
    return N


# ===================================================================== SCENE 5 (gym)

def gym_cast():
    gym_interior(300, 300)
    g1 = make_char("gym1", C.GYM1, (309, 305, 0), rad(-30))
    g2 = make_char("gym2", C.GYM2, (291, 303.5, 0), rad(25))
    R = make_char("rich", C.RICH, (301.6, 299.2, 0), pi + rad(10))
    return g1, g2, R


@shot("s33", "gym")
def s33():
    """Gym wide: bros lifting; he walks in and everyone stops."""
    N = 54
    g1, g2, R = gym_cast()
    H = C.hero((300, 291, 0), pi)
    walk(H, 1, 30, (300, 291), (300, 296.0), stride=3, swagger=1)
    life(H, 30, N, seed=1)
    life(g1, 1, N, seed=20); life(g2, 1, N, seed=21); life(R, 1, N, seed=2)
    # g2 curls a dumbbell, g1 hits the bag
    db = empty("db2", (0, -0.2, -2.1), g2.arm_R)
    cyl("dbb", 0.1, 1.0, (0, 0, 0), mat("chrome", "#d9dde3", 0.15, 1.0), db, rot=(0, rad(90), 0))
    for s in (-1, 1):
        cyl("dbp", 0.38, 0.25, (s * 0.45, 0, 0), mat("iron", "#1d1f24", 0.35, 0.7), db, rot=(0, rad(90), 0))
    for f in range(1, 30, 8):
        key(g2.arm_R, "rotation_euler", f, Euler((rad(-20), 0, 0)))
        key(g2.arm_R, "rotation_euler", f + 4, Euler((rad(-120), 0, 0)))
    key(g2.arm_R, "rotation_euler", 34, Euler((rad(-120), 0, 0)))
    for f in range(1, 28, 6):
        key(g1.arm_L, "rotation_euler", f, Euler((rad(-90), 0, 0)))
        key(g1.arm_L, "rotation_euler", f + 3, Euler((rad(-60), 0, 0)))
    set_face(g1, 1, "angry", "flat"); set_face(g2, 1, "angry", "flat")
    look(g1, 30, 35, 0, 5); look(g2, 34, -30, 0, 5)
    set_face(g1, 34, "wide", "o"); set_face(g2, 37, "wide", "o")
    R.root.rotation_euler.z = rad(30)
    set_face(R, 1, "normal", "smirk"); set_face(R, 34, "angry", "frown")
    turn(R, 36, 42, rad(30), pi + rad(10) - 2 * pi)
    cam = Cam(22)
    cam.at(1, (301.5, 282.5, 7.8), (300.5, 302, 4.2))
    cam.at(N, (301.5, 284.5, 7.4), (300.5, 300, 4.4))
    return N


@shot("s34", "gym")
def s34():
    """Rich guy steps up: 'You think you're better than everybody?'"""
    N = 6 + frames_of("rg4") + 8
    g1, g2, R = gym_cast()
    H = C.hero((300, 296.0, 0), pi)
    walk(R, 1, 6, (301.6, 300.4), (301.4, 299.2), stride=3)
    R.root.rotation_euler.z = rad(10); R.root.keyframe_insert("rotation_euler", index=2, frame=7)
    life(H, 1, N, seed=1); life(R, 6, N, seed=2); life(g1, 1, N, seed=20); life(g2, 1, N, seed=21)
    set_face(g1, 1, "wide", "o"); set_face(g2, 1, "wide", "o")
    set_face(R, 1, "angry", "frown")
    talk(R, "rg4", 6, mouth_rest="frown", gesture=lambda Rr, a, b: gesture_point(Rr, a, b, "R"))
    cam = Cam(40)
    cam.at(1, (304.6, 294.0, 5.9), (301.4, 299.2, 5.3))
    cam.at(N, (304.4, 294.5, 5.9), (301.4, 299.2, 5.5))
    return N


def gym_duel(cam_on="hero"):
    g1, g2, R = gym_cast()
    R.root.rotation_euler.z = rad(10)
    H = C.hero((300, 296.0, 0), pi)
    return g1, g2, R, H


def cam_on_hero(N, lens=48):
    cam = Cam(lens)
    cam.at(1, (297.2, 301.8, 5.9), (300, 296, 5.5))
    cam.at(N, (297.4, 301.4, 5.9), (300, 296, 5.6))
    return cam


@shot("s35", "gym")
def s35():
    """Hero: 'Nah.'"""
    N = 8 + frames_of("p5") + 14
    g1, g2, R, H = gym_duel()
    life(H, 1, N, seed=1, blinks=False); life(R, 1, N, seed=2)
    talk(H, "p5", 8, mouth_rest="smile")
    cam_on_hero(N)
    return N


@shot("s36", "gym")
def s36():
    """'Then what's so special about you?'"""
    N = 4 + frames_of("rg5") + 8
    g1, g2, R, H = gym_duel()
    life(H, 1, N, seed=1); life(R, 1, N, seed=2)
    set_face(R, 1, "angry", "frown")
    talk(R, "rg5", 4, mouth_rest="frown", gesture=gesture_shrug)
    cam = Cam(44)
    cam.at(1, (304.6, 294.2, 5.9), (301.6, 299.2, 5.4))
    cam.at(N, (304.4, 294.7, 5.9), (301.6, 299.2, 5.6))
    return N


@shot("s37", "gym")
def s37():
    """'Nothing.' Then a silent beat."""
    N = 6 + frames_of("p6") + 24
    g1, g2, R, H = gym_duel()
    life(H, 1, N, seed=1, blinks=False); life(R, 1, N, seed=2)
    talk(H, "p6", 6, mouth_rest="smile")
    cam_on_hero(N, lens=52)
    return N


@shot("s38", "gym")
def s38():
    """The beat: rich guy confused, the two gym guys look at each other."""
    N = 30
    g1, g2, R, H = gym_duel()
    life(R, 1, N, seed=2, blinks=False); life(g1, 1, N, seed=20); life(g2, 1, N, seed=21)
    set_face(R, 1, "normal", "flat"); set_face(R, 12, "blink"); set_face(R, 15, "side", "flat")
    look(R, 15, 15, 0, 4)
    g1.root.rotation_euler.z = rad(-60); g2.root.rotation_euler.z = rad(60)
    set_face(g1, 1, "side", "flat"); set_face(g2, 1, "side", "flat")
    look(g1, 6, 30, 0, 6); look(g2, 10, -30, 0, 6)
    cam = Cam(24)
    cam.at(1, (304.6, 292.4, 6.4), (302.5, 301.5, 4.8))
    cam.at(N, (304.4, 293.0, 6.4), (302.5, 301.5, 4.9))
    return N


@shot("s39", "gym")
def s39():
    """'That's the point.' Smirk, slow push."""
    N = 8 + frames_of("p7") + 18
    g1, g2, R, H = gym_duel()
    life(H, 1, N, seed=1, blinks=False)
    talk(H, "p7", 8, mouth_rest="smirk")
    cam = Cam(50)
    cam.at(1, (297.2, 301.8, 5.9), (300, 296, 5.6))
    cam.at(N, (298.0, 300.2, 5.8), (300, 296, 5.6))
    return N


@shot("s40", "gym")
def s40():
    """Friend loses it: 'Ha ha ha! He's done, bro!' Gym guy drops the dumbbell."""
    N = 4 + frames_of("bf5") + 16
    g1, g2, R, H = gym_duel()
    B = make_char("bf", C.BF, (297.0, 293.0, 0), rad(143))
    life(B, 1, N, seed=3); life(R, 1, N, seed=2)
    set_face(B, 1, "happy", "grin"); set_face(R, 1, "wide", "frown")
    talk(B, "bf5", 4, open_shape="grin", gesture=lambda Rr, a, b: gesture_point(Rr, a, b, "L"))
    for f in range(4, N, 6):
        key(B.torso, "rotation_euler", f, Euler((rad(18), 0, 0)))
        key(B.torso, "rotation_euler", f + 3, Euler((rad(10), 0, 0)))
    key(B.torso, "rotation_euler", N, Euler((0, 0, 0)))
    cam = Cam(30)
    shoot(cam, 1, (297.0, 293.0), front(143, 30), "MS", 30, g=0)
    shoot(cam, N, (297.0, 293.0), front(143, 28), (5.2, 4.8), 30, g=0)
    return N


# ===================================================================== SCENE 6 (montage)

@shot("s41")
def s41():
    """The kid, now in all black with shades, swaggering down the sidewalk."""
    N = 44
    K = make_char("kid", C.KID_BLACK, (10, 9.0, SW), pi / 2)
    walk(K, 1, N, (4, 9.0), (12, 9.0), stride=2.4, swagger=1.5)
    cam = Cam(26)
    cam.at(1, (8.0, 1.0, 2.4), (5.5, 9.0, 2.9))
    cam.at(N, (14.5, 1.0, 2.4), (11.5, 9.0, 2.9), interp="LINEAR")
    return N


BLACK_FIT = dict(shirt="#141416", pants="#141416", shoes="#16161a", glasses=True, mouth="smirk")


@shot("s42")
def s42():
    """Two townsfolk in black outfits copying his pose by the fence."""
    N = 44
    A = make_char("copy1", dict(C.TOWN[0], **BLACK_FIT), (20, 9.4, SW), rad(-15))
    Bc = make_char("copy2", dict(C.TOWN[4], **BLACK_FIT), (23.6, 9.6, SW), rad(15))
    for R, s in ((A, 1), (Bc, -1)):
        life(R, 1, N, seed=s + 30)
        key(R.arm_R, "rotation_euler", 6, Euler((0, 0, 0)))
        key(R.arm_L, "rotation_euler", 6, Euler((0, 0, 0)))
        key(R.arm_R, "rotation_euler", 12, Euler((rad(-125), rad(25), 0)))
        key(R.arm_L, "rotation_euler", 12, Euler((rad(-125), rad(-25), 0)))
        key(R.head, "rotation_euler", 12, Euler((rad(-8), 0, s * rad(10))))
    set_face(A, 24, "normal", "grin")
    cam = Cam(26)
    shoot(cam, 1, (21.8, 9.5), -90, (10.5, 4.4), 26)
    shoot(cam, N, (21.8, 9.5), -90, (9.0, 4.4), 26)
    return N


@shot("s43", "candy")
def s43():
    """The shop owner proudly shows off the new '24' sign."""
    N = 44
    room, s24, O = candy_set()
    s24.hide_render = False
    O.root.location = (-3.0, 305.0, 0); O.root.rotation_euler.z = rad(-20)
    life(O, 1, N, seed=7)
    set_face(O, 1, "happy", "grin")
    pose_arm(O, "L", 4, (0, 0, 0)); pose_arm(O, "L", 12, (-150, 0, -30))
    pose_arm(O, "R", 1, (-40, 0, 0))
    cam = Cam(26)
    cam.at(1, (-2.0, 295.5, 6.5), (-4.5, 306.5, 8.0))
    cam.at(N, (-2.6, 297.0, 6.8), (-5.0, 306.5, 8.6))
    return N


@shot("s44", "gym")
def s44():
    """Rich guy at the gym mirror in a black tee and shades, trying the pose."""
    N = 52
    gym_interior(300, 300)
    spec = dict(C.RICH, shirt="#141416", glasses=True, shirt_extras=[], crown=True, pants="#141416")
    R = make_char("rich", spec, (306, 303.0, 0), pi)
    life(R, 1, N, seed=2)
    set_face(R, 1, "normal", "smirk")
    for a, s in ((R.arm_R, -1), (R.arm_L, 1)):
        key(a, "rotation_euler", 8, Euler((0, 0, 0)))
        key(a, "rotation_euler", 16, Euler((rad(-125), -s * rad(25), 0)))
    key(R.head, "rotation_euler", 16, Euler((0, 0, 0)))
    key(R.head, "rotation_euler", 24, Euler((rad(-8), 0, rad(10))))
    # it doesn't work: crown falls into frame
    key(R.torso, "rotation_euler", 30, Euler((0, 0, 0)))
    key(R.torso, "rotation_euler", 36, Euler((rad(8), 0, 0)))
    set_face(R, 34, "wide", "o")
    cam = Cam(36)
    cam.at(1, (306.2, 309.4, 5.6), (306, 303.0, 5.0))
    cam.at(N, (306.1, 309.4, 5.7), (306, 303.0, 5.3))
    return N


@shot("s45", "town", "sunset")
def s45():
    """Townsfolk gather at dusk, looking down the street toward him."""
    N = 60
    crowd = []
    xs = [-6, -3, 0, 3, 6, -4.5, 1.5, 4.5]
    for i, x in enumerate(xs):
        spec = C.TOWN[i % len(C.TOWN)]
        if i == 2:
            spec = C.KID_BLACK
        R = make_char(f"c{i}", spec, (x + 30, 9.0 if i < 5 else 6.0, SW if i < 5 else 0), rad(90) + rad(random.Random(i).uniform(-15, 15)))
        life(R, 1, N, seed=i)
        look(R, 8 + i * 2, -10, 0, 6)
        crowd.append(R)
    G = make_char("girl", C.GIRL, (36, 9.4, SW), rad(80)); life(G, 1, N, seed=12)
    O = make_char("shop", C.SHOP, (24, 9.4, SW), rad(100)); life(O, 1, N, seed=7)
    H = C.hero((70, 0, 0), -pi / 2)
    cam = Cam(30)
    cam.at(1, (13, 2.0, 6.2), (45, 4.5, 3.4))
    cam.at(N, (15, 2.0, 6.0), (50, 4.0, 3.4))
    return N


# ===================================================================== SCENE 7 (final)

@shot("s46", "town", "sunset")
def s46():
    """Sunset. He stands in the middle of the street; the camera circles him."""
    N = 76
    H = C.hero((70, 0, 0), -pi / 2)
    life(H, 1, N, seed=1, blinks=False)
    set_face(H, 1, "normal", "smile")
    cam = Cam(32)
    r = 11.0
    for i, f in enumerate(range(1, N + 1, 6)):
        t = (f - 1) / (N - 1)
        a = rad(-180) + t * rad(330)   # start in front (he faces -X), go round
        x = 70 + r * math.cos(a); y = r * math.sin(a)
        z = 3.2 + 1.4 * math.sin(t * pi)
        cam.ob.location = (x, y, z); cam.ob.keyframe_insert("location", frame=f)
        cam.tgt.location = (70, 0, 3.6); cam.tgt.keyframe_insert("location", frame=f)
    set_interp(cam.ob, "LINEAR")
    return N


@shot("s47", "town", "sunset")
def s47():
    """Push in on the red signature on his back, then the vertical SYLA."""
    N = 52
    H = C.hero((70, 0, 0), -pi / 2)
    life(H, 1, N, seed=1, blinks=False)
    cam = Cam(50)
    cam.at(1, (80, 0.0, 4.4), (70, 0, 4.0))
    cam.at(N, (75.5, 0.0, 4.2), (70, 0, 4.0))
    return N
