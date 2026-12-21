"""SYLA: In This Town - Blender building blocks.

World units: a character is ~5.6 units tall. Characters face -Y at heading 0.
Every shot script imports this module, builds the town and its cast, then
keys the action and camera for its own frame range.
"""
import bpy, bmesh, math, os, random, wave, struct
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex")
VO = os.path.join(HERE, "..", "video", "assets", "vo")
FPS = 24
TALKS = []

# ------------------------------------------------------------------ basics

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.render.engine = "BLENDER_EEVEE"
    ee = sc.eevee
    ee.taa_render_samples = 16
    ee.use_gtao = True
    ee.gtao_distance = 1.5
    ee.gtao_factor = 1.2
    ee.use_soft_shadows = True
    ee.shadow_cube_size = "1024"
    ee.shadow_cascade_size = "2048"
    ee.use_bloom = False
    ee.use_ssr = False
    sc.render.resolution_x = 720
    sc.render.resolution_y = 1280
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"
    try:
        sc.view_settings.look = "None"
    except Exception:
        pass
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    return sc


_mats = {}


def mat(name, color, rough=0.55, metal=0.0, emit=None, spec=0.3):
    key = name
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb(color), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    try:
        b.inputs["Specular IOR Level"].default_value = spec
    except KeyError:
        pass
    if emit:
        b.inputs["Emission Color"].default_value = (*srgb(emit[0]), 1)
        b.inputs["Emission Strength"].default_value = emit[1]
    m.diffuse_color = (*srgb(color), 1)
    _mats[key] = m
    return m


def srgb(c):
    """hex or 0-1 tuple (sRGB) -> linear tuple"""
    if isinstance(c, str):
        c = c.lstrip("#")
        c = tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(f(v) for v in c)


_imgmats = {}


def img_mat(path, color=None, rough=0.6, emit=0.0):
    """Alpha-clipped image material. color tints (for logos) else uses the image."""
    key = (path, color, emit)
    if key in _imgmats:
        return _imgmats[key]
    m = bpy.data.materials.new(os.path.basename(path))
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(path, check_existing=True)
    t.interpolation = "Cubic"
    if color:
        b.inputs["Base Color"].default_value = (*srgb(color), 1)
    else:
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = rough
    if emit:
        nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
    m.blend_method = "CLIP"
    m.alpha_threshold = 0.5
    m.shadow_method = "CLIP"
    _imgmats[key] = m
    return m


def link(ob, parent=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent:
        ob.parent = parent
    return ob


def box(name, size, loc=(0, 0, 0), material=None, parent=None, bevel=0.0, seg=3, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.rotation_euler = rot
    if material:
        me.materials.append(material)
    link(ob, parent)
    if bevel > 0:
        md = ob.modifiers.new("bev", "BEVEL")
        md.width = bevel; md.segments = seg; md.limit_method = "NONE"
        md.harden_normals = False
    for p in me.polygons:
        p.use_smooth = bevel > 0
    return ob


def cyl(name, r, h, loc=(0, 0, 0), material=None, parent=None, verts=16, rot=(0, 0, 0), r2=None):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=h)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc; ob.rotation_euler = rot
    if material:
        me.materials.append(material)
    link(ob, parent)
    return ob


def sphere(name, r, loc=(0, 0, 0), material=None, parent=None, sub=2, scale=(1, 1, 1), smooth=True):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc; ob.scale = scale
    if material:
        me.materials.append(material)
    for p in me.polygons:
        p.use_smooth = smooth
    link(ob, parent)
    return ob


def plane(name, w, h, loc=(0, 0, 0), rot=(0, 0, 0), material=None, parent=None):
    me = bpy.data.meshes.new(name)
    hw, hh = w / 2, h / 2
    me.from_pydata([(-hw, -hh, 0), (hw, -hh, 0), (hw, hh, 0), (-hw, hh, 0)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UV")
    uv = me.uv_layers[0].data
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv[i].uv = c
    ob = bpy.data.objects.new(name, me)
    ob.location = loc; ob.rotation_euler = rot
    if material:
        me.materials.append(material)
    link(ob, parent)
    return ob


def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    ob = bpy.data.objects.new(name, None)
    ob.location = loc; ob.rotation_euler = rot
    ob.empty_display_size = 0.3
    link(ob, parent)
    return ob


def text(name, body, size, loc, rot=(math.radians(90), 0, 0), material=None, parent=None, extrude=0.08, align="CENTER", font=None):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body; cu.size = size; cu.extrude = extrude
    cu.align_x = align; cu.align_y = "CENTER"
    if font:
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    ob = bpy.data.objects.new(name, cu)
    ob.location = loc; ob.rotation_euler = rot
    if material:
        cu.materials.append(material)
    link(ob, parent)
    return ob


BOLD_FONT = None
for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
          "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
    if os.path.exists(f):
        BOLD_FONT = f
        break

# ------------------------------------------------------------------ world

def sky(kind="day"):
    w = bpy.data.worlds.new("sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    # Generated coords on world are the view direction (0..1); use Z
    tc2 = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc2.outputs["Window"], sep.inputs[0])
    vec = nt.nodes.new("ShaderNodeVectorMath")
    dirn = nt.nodes.new("ShaderNodeSeparateXYZ")
    # use the normalised view vector's z
    nt.links.new(tc.outputs["Generated"], vec.inputs[0]); vec.operation = "NORMALIZE"
    nt.links.new(vec.outputs[0], dirn.inputs[0])
    nt.links.new(dirn.outputs["Z"], ramp.inputs["Fac"])
    cr = ramp.color_ramp
    if kind == "day":
        stops = [(0.0, "#cfe8ff"), (0.08, "#a9d4ff"), (0.35, "#5aa8f5"), (1.0, "#2f7fe0")]
        strength = 1.0
    elif kind == "sunset":
        stops = [(0.0, "#ffb36b"), (0.06, "#ff8f5e"), (0.2, "#e9607a"), (0.45, "#6c4fa8"), (1.0, "#2d2f6e")]
        strength = 0.9
    else:  # interior bounce
        stops = [(0.0, "#fff3e0"), (1.0, "#fff3e0")]
        strength = 0.6
    cr.elements[0].position = stops[0][0]; cr.elements[0].color = (*srgb(stops[0][1]), 1)
    cr.elements[1].position = stops[-1][0]; cr.elements[1].color = (*srgb(stops[-1][1]), 1)
    for p, c in stops[1:-1]:
        e = cr.elements.new(p); e.color = (*srgb(c), 1)
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    return w


def sun(kind="day"):
    d = bpy.data.lights.new("sun", "SUN")
    if kind == "day":
        d.energy = 4.2; d.color = srgb("#fff1d6"); rot = (math.radians(48), 0, math.radians(35))
    elif kind == "sunset":
        d.energy = 3.6; d.color = srgb("#ffa257"); rot = (math.radians(76), 0, math.radians(-60))
    else:
        d.energy = 2.0; d.color = srgb("#fff1d6"); rot = (math.radians(30), 0, math.radians(20))
    d.angle = math.radians(3)
    try:
        d.shadow_cascade_max_distance = 120
    except Exception:
        pass
    ob = bpy.data.objects.new("sun", d)
    ob.rotation_euler = rot
    link(ob)
    return ob


def area_light(name, loc, rot, size, energy, color="#fff4e0"):
    d = bpy.data.lights.new(name, "AREA")
    d.size = size; d.energy = energy; d.color = srgb(color)
    ob = bpy.data.objects.new(name, d)
    ob.location = loc; ob.rotation_euler = rot
    link(ob)
    return ob


def point_light(name, loc, energy, color="#fff4e0", radius=0.5):
    d = bpy.data.lights.new(name, "POINT")
    d.energy = energy; d.color = srgb(color); d.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, d)
    ob.location = loc
    link(ob)
    return ob


HOUSE_COLS = ["#c94b3b", "#f2c14e", "#5b8fd6", "#f7f1e3", "#7cc46f", "#f28fb1", "#3c4a5e", "#e8874a"]


def house(x, y, facing, col, w=12, d=10, h=8, roof="#5a3a2e", seed=0, door="#2f6fb3"):
    """facing: +1 front toward -Y (house on +Y side of street), -1 front toward +Y."""
    r = random.Random(seed)
    g = empty(f"house_{x}_{y}", (x, y, 0))
    g.rotation_euler.z = 0 if facing == 1 else math.pi
    wall = mat("wall_" + col, col, 0.8)
    box("walls", (w, d, h), (0, 0, h / 2), wall, g, bevel=0.06)
    # gable roof
    me = bpy.data.meshes.new("roof")
    hw, hd = w / 2 + 0.6, d / 2 + 0.6
    rh = 3.6
    vs = [(-hw, -hd, h), (hw, -hd, h), (hw, hd, h), (-hw, hd, h), (-hw, 0, h + rh), (hw, 0, h + rh)]
    fs = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]
    me.from_pydata(vs, [], fs)
    me.materials.append(mat("roof_" + roof, roof, 0.7))
    link(bpy.data.objects.new("roof", me), g)
    # trim
    trim = mat("trim", "#f4f1ea", 0.6)
    box("trim", (w + 0.3, d + 0.3, 0.35), (0, 0, h), trim, g)
    # door + windows on the front (-Y local)
    fy = -d / 2 - 0.06
    box("door", (2.0, 0.2, 3.8), (-w * 0.22, fy, 1.9), mat("door_" + door, door, 0.5), g, bevel=0.04)
    box("doorframe", (2.6, 0.12, 4.3), (-w * 0.22, fy + 0.04, 2.1), trim, g)
    glass = mat("glass", "#9fd3f2", 0.08, spec=0.8)
    for wx, wz in [(w * 0.2, 2.6), (w * 0.2, h * 0.72), (-w * 0.22, h * 0.72)]:
        if wz > h - 1.5 and h < 6:
            continue
        box("winframe", (2.8, 0.14, 2.4), (wx, fy + 0.02, wz), trim, g)
        box("win", (2.3, 0.18, 1.9), (wx, fy - 0.01, wz), glass, g)
        box("wincross", (0.14, 0.2, 1.9), (wx, fy - 0.03, wz), trim, g)
        # flower box
        if r.random() < 0.6:
            box("fbox", (2.6, 0.5, 0.35), (wx, fy - 0.25, wz - 1.35), mat("fbox", "#6b4630"), g)
            for i in range(5):
                sphere("flower", 0.22, (wx - 1.0 + i * 0.5, fy - 0.3, wz - 1.05),
                       mat("fl" + str(i % 3), ["#ff5a7a", "#ffd23f", "#ffffff"][i % 3], 0.6), g, sub=1)
    # porch step
    box("step", (3.2, 1.2, 0.3), (-w * 0.22, fy - 0.6, 0.15), mat("concrete", "#c9c4bb", 0.9), g)
    return g


def tree(x, y, s=1.0, seed=0, col=None):
    r = random.Random(seed)
    g = empty("tree", (x, y, 0))
    trunk = mat("trunk", "#7a5234", 0.9)
    cyl("trunk", 0.35 * s, 3.2 * s, (0, 0, 1.6 * s), trunk, g, verts=8)
    leafc = col or r.choice(["#4caf3f", "#5cbf48", "#3e9a35", "#6ccb4e"])
    leaf = mat("leaf_" + leafc, leafc, 0.75)
    for i in range(4):
        sphere("leaf", (1.5 + r.random() * 0.7) * s,
               (r.uniform(-0.9, 0.9) * s, r.uniform(-0.9, 0.9) * s, (3.6 + r.uniform(0, 1.6)) * s), leaf, g, sub=2)
    return g


def pine(x, y, s=1.0):
    g = empty("pine", (x, y, 0))
    cyl("trunk", 0.3 * s, 1.6 * s, (0, 0, 0.8 * s), mat("trunk", "#7a5234", 0.9), g, verts=8)
    lf = mat("pine", "#2f7d3a", 0.8)
    for i, (r_, z) in enumerate([(2.2, 2.4), (1.7, 3.8), (1.1, 5.1)]):
        cyl("cone", r_ * s, 2.2 * s, (0, 0, z * s), lf, g, verts=10, r2=0.05)
    return g


def lamp_post(x, y):
    g = empty("lamp", (x, y, 0))
    m = mat("lampmetal", "#2b2f36", 0.4, 0.6)
    cyl("pole", 0.15, 9, (0, 0, 4.5), m, g, verts=8)
    box("arm", (1.8, 0.25, 0.25), (0.8, 0, 8.9), m, g)
    box("head", (1.2, 0.7, 0.35), (1.6, 0, 8.7), m, g)
    return g


def car(name, x, y, heading=0.0, col="#2c6fd1", kind="sedan", parent=None):
    """Blocky car, front toward +X at heading 0. Returns root empty."""
    g = empty(name, (x, y, 0), parent)
    g.rotation_euler.z = heading
    body = mat("car_" + col, col, 0.25, 0.2, spec=0.7)
    dark = mat("tyre", "#1b1b1d", 0.8)
    rim = mat("rim", "#b8bcc4", 0.3, 0.8)
    glass = mat("carglass", "#1d2833", 0.05, spec=0.9)
    if kind == "suv":
        L, W, H = 10.5, 4.6, 2.6
        box("body", (L, W, H), (0, 0, 1.2 + H / 2), body, g, bevel=0.25)
        box("cabin", (6.8, 4.3, 2.4), (-0.8, 0, 1.2 + H + 1.1), body, g, bevel=0.25)
        box("glass", (6.9, 4.4, 1.6), (-0.8, 0, 1.2 + H + 1.25), glass, g, bevel=0.15)
        box("grill", (0.2, 3.4, 1.1), (L / 2 + 0.02, 0, 2.6), mat("chrome", "#d9dde3", 0.15, 1.0), g)
        wr = 1.25
    elif kind == "lux":
        L, W, H = 11, 4.6, 1.9
        box("body", (L, W, H), (0, 0, 0.9 + H / 2), body, g, bevel=0.35)
        box("cabin", (5.2, 4.1, 1.8), (-0.6, 0, 0.9 + H + 0.7), body, g, bevel=0.4)
        box("glass", (5.3, 4.2, 1.2), (-0.6, 0, 0.9 + H + 0.85), glass, g, bevel=0.25)
        wr = 1.0
    elif kind == "bus":
        L, W, H = 22, 5.2, 6
        box("body", (L, W, H), (0, 0, 1.0 + H / 2), body, g, bevel=0.3)
        for i in range(6):
            box("bw", (2.4, W + 0.1, 1.6), (-8 + i * 3.2, 0, 5.2), glass, g)
        wr = 1.2
    else:
        L, W, H = 9, 4.2, 1.9
        box("body", (L, W, H), (0, 0, 0.9 + H / 2), body, g, bevel=0.3)
        box("cabin", (4.8, 3.9, 1.8), (-0.5, 0, 0.9 + H + 0.75), body, g, bevel=0.3)
        box("glass", (4.9, 4.0, 1.2), (-0.5, 0, 0.9 + H + 0.9), glass, g, bevel=0.2)
        wr = 0.95
    lights = mat("headlight", "#fff6d8", 0.2, emit=("#fff6d8", 1.5))
    for s in (-1, 1):
        box("hl", (0.15, 0.9, 0.5), (L / 2 + 0.03, s * (W / 2 - 0.8), 2.0 if kind != "lux" else 1.6), lights, g)
        box("tl", (0.15, 0.9, 0.4), (-L / 2 - 0.03, s * (W / 2 - 0.8), 2.0 if kind != "lux" else 1.6),
            mat("taillight", "#d0202a", 0.3, emit=("#ff2a2a", 0.8)), g)
    wheels = []
    for wx in (L / 2 - 2.2, -L / 2 + 2.2):
        for s in (-1, 1):
            wh = empty("wheel", (wx, s * (W / 2 - 0.2), wr), g)
            cyl("tyre", wr, 0.8, (0, 0, 0), dark, wh, rot=(math.radians(90), 0, 0), verts=20)
            cyl("rim", wr * 0.6, 0.85, (0, 0, 0), rim, wh, rot=(math.radians(90), 0, 0), verts=12)
            box("spoke", (wr * 1.0, 0.86, 0.18), (0, 0, 0), dark, wh)
            wheels.append(wh)
    g["wheels"] = [w.name for w in wheels]
    g["wr"] = wr
    return g


def drive(car_ob, f0, f1, p0, p1, ease="LINEAR"):
    """Move a car from p0 to p1 between frames, spinning wheels."""
    car_ob.location = (*p0, 0); car_ob.keyframe_insert("location", frame=f0)
    car_ob.location = (*p1, 0); car_ob.keyframe_insert("location", frame=f1)
    set_interp(car_ob, ease)
    dist = (Vector(p1) - Vector(p0)).length
    ang = dist / car_ob["wr"]
    for n in car_ob["wheels"]:
        w = bpy.data.objects[n]
        w.rotation_euler.y = 0; w.keyframe_insert("rotation_euler", index=1, frame=f0)
        w.rotation_euler.y = ang; w.keyframe_insert("rotation_euler", index=1, frame=f1)
        set_interp(w, ease)


def set_interp(ob, mode="LINEAR"):
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                if mode == "LINEAR":
                    k.interpolation = "LINEAR"
                elif mode == "EASE_OUT":
                    k.interpolation = "SINE"; k.easing = "EASE_OUT"
                elif mode == "EASE_IN":
                    k.interpolation = "SINE"; k.easing = "EASE_IN"
                elif mode == "EASE":
                    k.interpolation = "SINE"; k.easing = "EASE_IN_OUT"
                elif mode == "CONST":
                    k.interpolation = "CONSTANT"


def build_town(kind="day", dense=True):
    """The street runs along X. Road y in [-7, 7]; sidewalks to |y| = 10.5."""
    sky(kind); sun(kind)
    grass = mat("grass", "#58b947", 0.9)
    box("ground", (900, 900, 1), (0, 0, -0.5), grass)
    road = mat("road", "#3b4150", 0.85)
    box("road", (700, 14, 0.1), (0, 0, 0.02), road)
    box("crossroad", (14, 400, 0.1), (-60, 0, 0.025), road)
    walk = mat("sidewalk", "#d2d0cb", 0.9)
    curb = mat("curb", "#b4b1aa", 0.9)
    for s in (-1, 1):
        box("walk", (700, 3.5, 0.35), (0, s * 8.75, 0.17), walk)
        box("curb", (700, 0.3, 0.42), (0, s * 7.05, 0.2), curb)
    dash = mat("dash", "#f3f0e6", 0.8)
    for i in range(-60, 60):
        box("dash", (3, 0.35, 0.02), (i * 6, 0, 0.08), dash)
    # crosswalk
    for i in range(7):
        box("zebra", (1.1, 12, 0.02), (40 + i * 1.8, 0, 0.081), dash)
    # houses on both sides, skipping the shop and gym lots
    r = random.Random(7)
    lots = [x for x in range(-144, 176, 16)]
    for i, x in enumerate(lots):
        if x in (-32, 32, 0, 64):
            continue
        for side in (1, -1):
            col = HOUSE_COLS[(i * 3 + (side > 0)) % len(HOUSE_COLS)]
            h = r.choice([7, 8, 11])
            house(x, side * 19, side, col, w=12, d=10, h=h, roof=r.choice(["#5a3a2e", "#3f4756", "#8a3b2f"]),
                  seed=i * 2 + side, door=r.choice(["#2f6fb3", "#c93a3a", "#2f8f5b", "#f2c14e"]))
            if dense:
                tree(x + 8, side * 14, 0.85, seed=i * 7 + side)
                # fence
                fen = mat("fence", "#f7f5ef", 0.7)
                for k in range(6):
                    box("picket", (0.25, 0.2, 1.5), (x - 6 + k * 0.9, side * 12.2, 0.75), fen)
                box("rail", (5.2, 0.15, 0.2), (x - 3.75, side * 12.2, 1.0), fen)
    for x in range(-150, 170, 24):
        lamp_post(x + 4, 10.4)
        lamp_post(x - 8, -10.0).rotation_euler.z = math.pi
    # distant hills + pines like a backdrop
    hill = mat("hill", "#4e9e48", 0.95)
    for i in range(14):
        sphere("hill", 45 + r.random() * 25, (-260 + i * 45, 170 + r.random() * 30, -18), hill, sub=2,
               scale=(1.4, 0.7, 0.55))
        sphere("hill", 45 + r.random() * 25, (-260 + i * 45, -175 - r.random() * 30, -18), hill, sub=2,
               scale=(1.4, 0.7, 0.55))
    for i in range(60):
        pine(r.uniform(-200, 200), r.choice([1, -1]) * r.uniform(34, 70), r.uniform(1.0, 1.8))
    candy_shop_ext(32, 19)
    gym_ext(-32, 19)
    court(0, -24)


def sign_board(name, body, loc, w, h, bg, fg, parent=None, size=1.6, rot_z=0.0):
    g = empty(name, loc, parent)
    g.rotation_euler.z = rot_z
    box("board", (w, 0.4, h), (0, 0, 0), mat("sb_" + bg, bg, 0.5), g, bevel=0.1)
    t = text("txt", body, size, (0, -0.25, -size * 0.05), material=mat("st_" + fg, fg, 0.4, emit=(fg, 0.3)),
             parent=g, font=BOLD_FONT, extrude=0.06)
    return g


def candy_shop_ext(x, y):
    g = empty("shop_ext", (x, y, 0))
    w, d, h = 14, 10, 9
    box("walls", (w, d, h), (0, 0, h / 2), mat("shopwall", "#ffd1e3", 0.8), g, bevel=0.06)
    box("roofline", (w + 0.6, d + 0.6, 0.8), (0, 0, h + 0.4), mat("shoptrim", "#ff4f8b", 0.5), g)
    # striped awning
    for i in range(10):
        c = "#ff4f8b" if i % 2 == 0 else "#ffffff"
        box("awn", (1.4, 2.6, 0.25), (-6.3 + i * 1.4, -d / 2 - 1.2, 5.6), mat("awn" + c, c, 0.6), g,
            rot=(math.radians(-18), 0, 0))
    box("shopwin", (9, 0.2, 3.6), (-1.6, -d / 2 - 0.05, 2.7), mat("glass", "#9fd3f2", 0.08, spec=0.8), g)
    box("shopdoor", (2.4, 0.2, 4.2), (5.0, -d / 2 - 0.05, 2.1), mat("door_#2f6fb3", "#2f6fb3", 0.5), g)
    # candy in the window
    r = random.Random(3)
    for i in range(16):
        sphere("candy", 0.35, (-5.6 + (i % 8) * 1.1, -d / 2 + 0.2, 1.6 + (i // 8) * 1.4),
               mat("cand" + str(i % 5), ["#ff4f8b", "#ffd23f", "#4fc3ff", "#7ed957", "#b46bff"][i % 5], 0.3), g, sub=1)
    sign_board("shopsign", "SWEETS", (0, -d / 2 - 0.3, 7.6), 10, 2.2, "#ffffff", "#ff2f6d", g, size=1.7)
    return g


def gym_ext(x, y):
    g = empty("gym_ext", (x, y, 0))
    w, d, h = 16, 12, 10
    box("walls", (w, d, h), (0, 0, h / 2), mat("brick", "#9b4a3a", 0.9), g, bevel=0.05)
    box("roofline", (w + 0.6, d + 0.6, 0.8), (0, 0, h + 0.4), mat("gymtrim", "#2b2f36", 0.5), g)
    box("gymwin", (11, 0.2, 3.8), (-1.5, -d / 2 - 0.05, 3.0), mat("glass", "#9fd3f2", 0.08, spec=0.8), g)
    box("gymdoor", (2.6, 0.2, 4.4), (5.8, -d / 2 - 0.05, 2.2), mat("gymdoorm", "#1d1f24", 0.4), g)
    sign_board("gymsign", "IRON GYM", (0, -d / 2 - 0.3, 8.2), 11, 2.2, "#1d1f24", "#ffd23f", g, size=1.5)
    return g


def court(x, y):
    g = empty("court", (x, y, 0))
    box("courtfloor", (26, 16, 0.2), (0, -4, 0.1), mat("courtc", "#3d7fd6", 0.7), g)
    box("courtkey", (8, 6, 0.21), (0, -9, 0.1), mat("courtk", "#e8874a", 0.7), g)
    m = mat("lampmetal", "#2b2f36", 0.4, 0.6)
    cyl("hoopole", 0.2, 7, (0, -13.5, 3.5), m, g)
    box("backboard", (4, 0.2, 2.6), (0, -12.6, 7.2), mat("bb", "#ffffff", 0.4), g)
    cyl("rim", 0.9, 0.12, (0, -11.6, 6.3), mat("rimo", "#ff6a1a", 0.4), g, verts=16)
    return g


# ------------------------------------------------------------------ interiors

def candy_interior(ox=0, oy=300):
    """A room 24 wide (x), 18 deep (y), back wall at y=oy+9, counter mid-room."""
    sky("interior")
    sun("interior")
    g = empty("candyroom", (ox, oy, 0))
    box("floor", (30, 24, 0.2), (0, 0, -0.1), mat("checker", "#f6e7ef", 0.6), g)
    for i in range(-7, 8):
        for j in range(-6, 6):
            if (i + j) % 2 == 0:
                box("tile", (2, 2, 0.02), (i * 2, j * 2, 0.01), mat("tilepink", "#ff9cc2", 0.6), g)
    wallm = mat("candywall", "#ffe0ee", 0.85)
    box("backwall", (30, 0.4, 14), (0, 9.2, 7), wallm, g)
    box("lwall", (0.4, 24, 14), (-12.2, 0, 7), wallm, g)
    box("rwall", (0.4, 24, 14), (12.2, 0, 7), wallm, g)
    box("ceil", (30, 24, 0.3), (0, 0, 13), mat("ceil", "#fff7fb", 0.9), g)
    # stripes on the back wall
    for i in range(-7, 8):
        box("stripe", (0.9, 0.05, 14), (i * 2, 8.98, 7), mat("wstripe", "#ffc7dd", 0.85), g)
    # shelves full of jars
    r = random.Random(11)
    shelf = mat("shelf", "#ffd23f", 0.5)
    cols = ["#ff4f8b", "#ffd23f", "#4fc3ff", "#7ed957", "#b46bff", "#ff8a3d", "#ffffff"]
    jar = mat("jarglass", "#e8f6ff", 0.05, spec=0.9)
    for row in range(4):
        z = 1.6 + row * 2.4
        box("shelfboard", (22, 2.2, 0.3), (0, 8, z), shelf, g)
        for k in range(14):
            jx = -10 + k * 1.55
            c = cols[r.randrange(len(cols))]
            cyl("jar", 0.55, 1.4, (jx, 7.9, z + 0.85), mat("jc" + c, c, 0.3), g, verts=12)
            cyl("lid", 0.6, 0.25, (jx, 7.9, z + 1.65), mat("lid", "#f0f0f0", 0.3, 0.5), g, verts=12)
    sign_board("insign", "SWEETS", (0, 8.6, 11.4), 12, 2.0, "#ff2f6d", "#ffffff", g, size=1.5)
    # side shelves with lollipops
    for i in range(6):
        for s in (-1, 1):
            c = cols[(i * 2 + (s > 0)) % len(cols)]
            cyl("lollistick", 0.08, 3, (s * 11.2, -6 + i * 2.4, 4.5), mat("stick", "#ffffff", 0.5), g, verts=6)
            cyl("lolli", 0.9, 0.3, (s * 11.2, -6 + i * 2.4, 6.4), mat("lol" + c, c, 0.3), g, verts=18,
                rot=(0, math.radians(90), 0))
    # counter
    box("counter", (12, 3, 4), (0, 2.5, 2), mat("countc", "#ff4f8b", 0.5), g, bevel=0.15)
    box("countertop", (12.6, 3.4, 0.35), (0, 2.5, 4.1), mat("ctop", "#ffffff", 0.3), g, bevel=0.08)
    box("register", (2, 1.6, 1.4), (3.5, 2.5, 5.0), mat("reg", "#4fc3ff", 0.4), g, bevel=0.1)
    for i in range(5):
        c = cols[i]
        sphere("bowlcandy", 0.4, (-3 + i * 0.7, 2.2, 4.6), mat("cand" + c, c, 0.3), g, sub=1)
    # lights
    for x in (-6, 6):
        point_light("lamp", (ox + x, oy, 11.5), 900, "#fff1e0", 2)
    area_light("fill", (ox, oy - 14, 9), (math.radians(70), 0, 0), 20, 1800, "#ffe7f1")
    # the "24" sign for the montage (hidden until keyed)
    s24 = sign_board("sign24", "24", (ox - 6.5, oy + 8.7, 11.4), 3, 2.2, "#111111", "#d4141c", None, size=1.6)
    return g, s24


def gym_interior(ox=300, oy=300):
    sky("interior")
    sun("interior")
    g = empty("gymroom", (ox, oy, 0))
    box("floor", (36, 26, 0.2), (0, 0, -0.1), mat("gymfloor", "#3a3f48", 0.8), g)
    box("mat", (16, 10, 0.05), (0, 0, 0.02), mat("gymmat", "#2f6fb3", 0.85), g)
    wallm = mat("gymwall", "#e9e4da", 0.85)
    box("backwall", (36, 0.4, 14), (0, 10, 7), wallm, g)
    box("lwall", (0.4, 26, 14), (-15, 0, 7), wallm, g)
    box("rwall", (0.4, 26, 14), (15, 0, 7), wallm, g)
    box("stripe", (36, 0.1, 1.2), (0, 9.75, 4), mat("gymstripe", "#ffd23f", 0.6), g)
    box("ceil", (36, 26, 0.3), (0, 0, 13.5), mat("ceil2", "#d8d4cc", 0.9), g)
    # mirror on the back wall
    box("mirror", (12, 0.1, 6), (6, 9.7, 6.5), mat("mirror", "#dfe9f2", 0.02, 1.0, spec=1.0), g)
    box("mirrorframe", (12.5, 0.08, 6.5), (6, 9.76, 6.5), mat("mframe", "#2b2f36", 0.4), g)
    text("gymtext", "NO PAIN NO GAIN", 1.1, (ox - 8, oy + 9.7, 9.5), material=mat("gt", "#1d1f24", 0.5),
         font=BOLD_FONT, extrude=0.02)
    iron = mat("iron", "#1d1f24", 0.35, 0.7)
    chrome = mat("chrome", "#d9dde3", 0.15, 1.0)
    # dumbbell rack
    box("rack", (8, 2, 2), (-8, 7.5, 1), mat("rackm", "#2b2f36", 0.5), g)
    for i in range(6):
        db = empty("db", (-11 + i * 1.3, 7.2, 2.4), g)
        cyl("bar", 0.12, 1.2, (0, 0, 0), chrome, db, rot=(math.radians(90), 0, 0), verts=8)
        for s in (-1, 1):
            cyl("plate", 0.45, 0.3, (0, s * 0.5, 0), iron, db, rot=(math.radians(90), 0, 0), verts=12)
    # bench press
    box("bench", (2, 6, 0.6), (8, -1, 1.8), mat("benchpad", "#c93a3a", 0.6), g, bevel=0.15)
    for s in (-1, 1):
        box("benchleg", (0.4, 0.4, 1.5), (8, -1 + s * 2.4, 0.75), iron, g)
        box("upright", (0.35, 0.35, 5), (8 + s * 2.8, 1.5, 2.5), iron, g)
    bb = empty("barbell", (8, 1.5, 4.6), g)
    cyl("bbbar", 0.12, 9, (0, 0, 0), chrome, bb, rot=(0, math.radians(90), 0), verts=8)
    for s in (-1, 1):
        cyl("bbplate", 1.3, 0.5, (s * 3.6, 0, 0), iron, bb, rot=(0, math.radians(90), 0), verts=16)
    # punching bag
    cyl("bag", 1.1, 5, (-10, -4, 6.5), mat("bagm", "#c93a3a", 0.5), g, verts=16)
    cyl("chain", 0.06, 4, (-10, -4, 11), iron, g, verts=6)
    for x in (-8, 0, 8):
        point_light("glamp", (ox + x, oy, 12.5), 1100, "#fff6e6", 2.5)
    area_light("gfill", (ox, oy - 16, 9), (math.radians(70), 0, 0), 24, 2200, "#fff6e6")
    return g


# ------------------------------------------------------------------ characters

FACE = os.path.join(TEX, "face")


class Rig:
    pass


def make_char(name, spec, loc=(0, 0, 0), heading=0.0):
    """spec keys: skin, shirt, pants, shoes, hair ('curly','short','cap','pony','bald','slick'),
    hair_col, female, scale, extras(list), outfit ('syla' for the hero), chain, glasses, crown,
    muscle (torso width multiplier)."""
    s = spec
    R = Rig(); R.name = name; R.spec = s
    root = empty(name, loc); root.rotation_euler.z = heading
    sc = s.get("scale", 1.0); root.scale = (sc, sc, sc)
    R.root = root
    skin = mat("skin_" + s.get("skin", "#f6cf2e"), s.get("skin", "#f6cf2e"), 0.45)
    muscle = s.get("muscle", 1.0)
    hero = s.get("outfit") == "syla"
    black = mat("syla_black", "#141416", 0.78)
    shirt = black if hero else mat("shirt_" + s.get("shirt", "#e8742a"), s.get("shirt", "#e8742a"), 0.75)
    pants = black if hero else mat("pants_" + s.get("pants", "#2f4f8f"), s.get("pants", "#2f4f8f"), 0.8)
    shoes = mat("shoe_" + s.get("shoes", "#1a1a1a"), s.get("shoes", "#1a1a1a"), 0.5)
    sole = mat("sole", "#4a4d55" if hero else "#f2f2f2", 0.7)

    hips = empty("hips", (0, 0, 2.3), root); R.hips = hips
    torso = empty("torso", (0, 0, 0), hips); R.torso = torso
    tw = 2.2 * muscle
    if hero:
        box("jacket", (2.5, 1.35, 2.45), (0, 0, 1.25), shirt, torso, bevel=0.32, seg=4)
        box("hem", (2.45, 1.32, 0.4), (0, 0, 0.12), mat("syla_rib", "#0d0d0f", 0.9), torso, bevel=0.12)
        box("collar", (1.6, 1.25, 0.75), (0, 0.05, 2.55), shirt, torso, bevel=0.2, seg=3)
        box("zip", (0.07, 0.05, 2.6), (0, -0.69, 1.35), mat("zip", "#3a3c42", 0.3, 0.8), torso)
        box("zippull", (0.14, 0.06, 0.28), (0, -0.72, 2.45), mat("zip", "#3a3c42", 0.3, 0.8), torso)
        # gold chain peeking from the collar
        ch = bpy.data.objects.new("chain", bpy.data.meshes.new("chain"))
        bm = bmesh.new(); bmesh.ops.create_circle(bm, segments=20, radius=0.42); bm.to_mesh(ch.data); bm.free()
        link(ch, torso); ch.location = (0, -0.5, 2.62); ch.rotation_euler.x = math.radians(70)
        md = ch.modifiers.new("sk", "SKIN")
        for v in ch.data.skin_vertices[0].data:
            v.radius = (0.05, 0.05)
        ch.data.materials.append(mat("gold", "#f2b632", 0.3, 0.55))
        decals_hero_torso(torso)
    else:
        box("shirt", (tw, 1.2, 2.3), (0, 0, 1.15), shirt, torso, bevel=0.15)
        for e in s.get("shirt_extras", []):
            e(torso)
    # head
    neck = empty("neck", (0, 0, 2.45), torso); R.neck = neck
    head = empty("head", (0, 0, 0.12), neck); R.head = head
    box("head", (1.45, 1.3, 1.35), (0, 0, 0.75), skin, head, bevel=0.3, seg=4)
    box("neckpeg", (0.7, 0.7, 0.3), (0, 0, 0.05), skin, head, bevel=0.08)
    R.faces = {}
    fem = "_f" if s.get("female") else ""
    for k in ("normal", "blink", "wide", "angry", "happy", "side"):
        p = plane("eyes_" + k, 1.3, 1.3, (0, -0.66, 0.78), (math.radians(90), 0, 0),
                  img_mat(os.path.join(FACE, f"eyes_{k}{fem}.png"), rough=0.4), head)
        R.faces["eyes_" + k] = p
    for k in ("smile", "smirk", "grin", "talk", "o", "flat", "frown", "yell"):
        p = plane("mouth_" + k, 1.3, 1.3, (0, -0.665, 0.62), (math.radians(90), 0, 0),
                  img_mat(os.path.join(FACE, f"mouth_{k}.png"), rough=0.4), head)
        R.faces["mouth_" + k] = p
    if s.get("mustache"):
        plane("mustache", 1.3, 1.3, (0, -0.67, 0.62), (math.radians(90), 0, 0),
              img_mat(os.path.join(FACE, "mustache.png"), rough=0.7), head)
    if s.get("glasses") or hero:
        gl = mat("shades", "#08080a", 0.08, 0.3, spec=1.0)
        box("lens", (1.3, 0.12, 0.38), (0, -0.72, 0.95), gl, head, bevel=0.06)
        box("bridge", (1.5, 0.1, 0.1), (0, -0.72, 1.12), gl, head)
        for sx in (-1, 1):
            box("temple", (0.08, 1.0, 0.1), (sx * 0.74, -0.25, 1.08), gl, head)
    hair(head, s.get("hair", "short"), s.get("hair_col", "#1a1410"), seed=hash(name) % 1000)
    if s.get("crown"):
        gold = mat("gold", "#f2b632", 0.3, 0.55)
        c = cyl("crown", 0.62, 0.45, (0, 0.05, 1.85), gold, head, verts=10)
        for i in range(5):
            a = i / 5 * math.tau
            cyl("spike", 0.15, 0.4, (math.cos(a) * 0.55, 0.05 + math.sin(a) * 0.55, 2.22), gold, head, verts=4, r2=0.01)
    # arms: pivot at the shoulder
    R.arms = []
    for sx, nm in ((-1, "arm_R"), (1, "arm_L")):  # character's right is screen-left at heading 0
        a = empty(nm, (sx * (tw / 2 + 0.55 + (0.12 if hero else 0)), 0, 2.15), torso)
        if hero:
            box("sleeve", (1.0, 1.15, 1.85), (0, 0, -0.75), shirt, a, bevel=0.3, seg=4)
            box("cuff", (0.92, 1.05, 0.35), (0, 0, -1.72), mat("syla_rib", "#0d0d0f", 0.9), a, bevel=0.12)
            box("hand", (0.78, 0.9, 0.6), (0, 0, -2.1), skin, a, bevel=0.12)
        else:
            sl = s.get("sleeves", "long")
            if sl == "short":
                box("sleeve", (0.95, 1.05, 0.8), (0, 0, -0.3), shirt, a, bevel=0.12)
                box("arm", (0.85, 0.95, 1.2), (0, 0, -1.25), skin, a, bevel=0.12)
            else:
                box("sleeve", (0.95 * muscle ** 0.5, 1.05, 1.75), (0, 0, -0.75), shirt, a, bevel=0.15)
                box("hand", (0.8, 0.9, 0.55), (0, 0, -1.9), skin, a, bevel=0.12)
        R.arms.append(a)
    R.arm_R, R.arm_L = R.arms
    # legs: pivot at the hip
    R.legs = []
    for sx, nm in ((-1, "leg_R"), (1, "leg_L")):
        l = empty(nm, (sx * 0.58, 0, 0.05), hips)
        if hero:
            box("pant", (1.25, 1.35, 2.0), (0, 0, -0.95), pants, l, bevel=0.32, seg=4)
            box("cuffp", (1.15, 1.25, 0.35), (0, 0, -1.95), mat("syla_rib", "#0d0d0f", 0.9), l, bevel=0.12)
        else:
            if s.get("shorts"):
                box("pant", (1.08, 1.15, 0.9), (0, 0, -0.45), pants, l, bevel=0.1)
                box("leg", (0.95, 1.0, 1.2), (0, 0, -1.45), skin, l, bevel=0.1)
            elif s.get("skirt") and False:
                pass
            else:
                box("pant", (1.08, 1.15, 2.1), (0, 0, -1.0), pants, l, bevel=0.12)
        box("shoe", (1.15, 1.6, 0.5), (0, -0.18, -2.15), shoes, l, bevel=0.15)
        box("sole", (1.2, 1.65, 0.18), (0, -0.18, -2.38), sole, l, bevel=0.05)
        R.legs.append(l)
    R.leg_R, R.leg_L = R.legs
    if hero:
        decals_hero_legs(R.leg_R, R.leg_L)
    if s.get("skirt"):
        box("skirt", (2.5, 1.5, 1.0), (0, 0, -0.35), mat("skirt_" + s["skirt"], s["skirt"], 0.7), hips, bevel=0.2)
    for e in s.get("extras", []):
        e(R)
    set_face(R, 1, "normal", s.get("mouth", "smile"))
    R.mouth_default = s.get("mouth", "smile")
    R.eyes_default = "normal"
    return R


def decal(name, img, w, h, loc, rot, parent, color="#d4141c"):
    return plane(name, w, h, loc, rot, img_mat(os.path.join(TEX, img), color=color, rough=0.75), parent)


def decals_hero_torso(torso):
    X = math.radians(90)
    # vertical SYLA on the wearer's right front panel (screen-left in front view)
    decal("d_syla", "syla_vert.png", 0.62 * 0.31, 0.62, (0, 0, 0), (0, 0, 0), None)  # warm the cache
    bpy.data.objects.remove(bpy.data.objects["d_syla"])
    decal("d_syla_front", "syla_vert.png", 2.15 * 325 / 1054, 2.15, (-0.66, -0.685, 1.3), (X, 0, math.radians(-6)), torso)
    decal("d_24", "n24.png", 0.5 * 327 / 404, 0.5, (0.62, -0.685, 2.0), (X, 0, 0), torso)
    decal("d_sig_back", "sig.png", 1.9, 1.9 * 543 / 943, (0, 0.685, 1.65), (X, 0, math.pi), torso)
    # little woven label at the hem
    box("hemlabel", (0.38, 0.04, 0.18), (0.75, -0.67, 0.2), mat("lbl", "#1d1d20", 0.6), torso)


def decals_hero_legs(leg_R, leg_L):
    X = math.radians(90)
    decal("d_pants_syla", "syla_vert.png", 1.75 * 325 / 1054, 1.75, (0.0, -0.685, -0.95), (X, 0, math.radians(-4)), leg_R)
    decal("d_pants_syla_side", "syla_vert.png", 1.7 * 325 / 1054, 1.7, (-0.635, 0.0, -0.95), (X, 0, math.radians(-90)), leg_R)
    decal("d_pants_sig", "sig.png", 0.75, 0.75 * 543 / 943, (0.05, -0.685, -0.35), (X, 0, 0), leg_L)
    # back pocket with 24 on the wearer's right
    box("pocket", (0.8, 0.05, 0.8), (0.0, 0.69, -0.45), mat("syla_pocket", "#18181b", 0.85), leg_R, bevel=0.03)
    decal("d_pocket24", "n24.png", 0.5 * 327 / 404, 0.5, (0.0, 0.72, -0.45), (X, 0, math.pi), leg_R)


def hair(head, kind, col, seed=0):
    r = random.Random(seed)
    hm = mat("hair_" + col, col, 0.55)
    if kind == "curly":
        # big curly volume like the reference: top, sides, back; forehead fringe
        pts = []
        for i in range(46):
            a = r.uniform(0, math.tau)
            el = r.uniform(0.15, 1.0)
            rr = 0.85
            x = math.cos(a) * rr * (1 - el * 0.55)
            y = math.sin(a) * rr * (1 - el * 0.55) + 0.12
            z = 1.35 + el * 0.75
            pts.append((x, y, z))
        for i in range(18):  # back and sides lower
            a = r.uniform(math.radians(-10), math.radians(190))
            pts.append((math.cos(a) * 0.82, 0.15 + abs(math.sin(a)) * 0.6, r.uniform(0.85, 1.4)))
        for i in range(7):   # fringe over the forehead
            pts.append((-0.55 + i * 0.18, -0.48, 1.42 + r.uniform(-0.03, 0.08)))
        for p in pts:
            sphere("curl", r.uniform(0.26, 0.38), p, hm, head, sub=2)
    elif kind == "short":
        box("hair", (1.55, 1.42, 0.45), (0, 0.04, 1.5), hm, head, bevel=0.18)
        box("hairback", (1.55, 0.35, 0.9), (0, 0.55, 1.15), hm, head, bevel=0.12)
    elif kind == "cap":
        c = r.choice(["#d23b3b", "#2f6fb3"])
        cm = mat("cap_" + c, c, 0.6)
        box("cap", (1.6, 1.45, 0.55), (0, 0.04, 1.55), cm, head, bevel=0.22)
        box("brim", (1.2, 0.9, 0.12), (0, 0.95, 1.35), cm, head, bevel=0.05)  # backwards cap
    elif kind == "cap_front":
        cm = mat("capg", "#2f8f5b", 0.6)
        box("cap", (1.6, 1.45, 0.55), (0, 0.04, 1.55), cm, head, bevel=0.22)
        box("brim", (1.2, 0.9, 0.12), (0, -0.95, 1.35), cm, head, bevel=0.05)
    elif kind == "pony":
        box("hair", (1.6, 1.45, 0.5), (0, 0.05, 1.5), hm, head, bevel=0.2)
        box("hairsides", (1.62, 0.9, 1.1), (0, 0.3, 1.0), hm, head, bevel=0.2)
        sphere("bun", 0.45, (0, 0.85, 1.3), hm, head)
        box("pony", (0.5, 0.5, 1.4), (0, 0.95, 0.6), hm, head, bevel=0.2)
        box("bangs", (1.5, 0.25, 0.3), (0, -0.62, 1.38), hm, head, bevel=0.1)
    elif kind == "slick":
        box("hair", (1.55, 1.45, 0.4), (0, 0.1, 1.52), hm, head, bevel=0.18)
        box("quiff", (1.2, 0.7, 0.45), (0, -0.35, 1.75), hm, head, bevel=0.2, rot=(math.radians(-15), 0, 0))
    elif kind == "chef":
        wm = mat("chefhat", "#ffffff", 0.7)
        cyl("hatband", 0.72, 0.5, (0, 0, 1.6), wm, head, verts=16)
        sphere("puff", 0.85, (0, 0, 2.25), wm, head, scale=(1, 1, 0.75))
    elif kind == "bald":
        pass


# ------------------------------------------------------------------ animation

def key(ob, path, frame, value=None, index=-1):
    if value is not None:
        setattr(ob, path, value)
    ob.keyframe_insert(path, frame=frame, index=index)


def set_face(R, frame, eyes=None, mouth=None):
    """Switch which eye/mouth planes render from this frame on (constant keys)."""
    for k, p in R.faces.items():
        kind, name = k.split("_", 1)
        if kind == "eyes" and eyes is None:
            continue
        if kind == "mouth" and mouth is None:
            continue
        want = name == (eyes if kind == "eyes" else mouth)
        p.hide_render = not want
        p.keyframe_insert("hide_render", frame=frame)
        p.hide_viewport = not want
        p.keyframe_insert("hide_viewport", frame=frame)
        fc = p.animation_data.action.fcurves
        for c in fc:
            for kp in c.keyframe_points:
                kp.interpolation = "CONSTANT"


def blink(R, frames, eyes_after=None):
    for f in frames:
        set_face(R, f, "blink")
        set_face(R, f + 3, eyes_after or R.eyes_default)


def wav_env(path, fps=FPS):
    w = wave.open(path, "rb")
    n = w.getnframes(); sr = w.getframerate(); ch = w.getnchannels(); sw = w.getsampwidth()
    raw = w.readframes(n); w.close()
    fmt = {2: "h", 4: "i"}[sw]
    data = struct.unpack("<" + fmt * (n * ch), raw)
    peak = float(2 ** (8 * sw - 1))
    hop = sr // fps
    env = []
    for i in range(0, n, hop):
        seg = data[i * ch:(i + hop) * ch:ch]
        if not seg:
            break
        env.append((sum(x * x for x in seg) / len(seg)) ** 0.5 / peak)
    m = max(env) or 1
    return [e / m for e in env], n / sr


def talk(R, line_id, f0, mouth_rest=None, open_shape="talk", head_bob=True, gesture=None):
    """Lip flap from the voice file's envelope, starting at frame f0. Returns end frame."""
    env, dur = wav_env(os.path.join(VO, line_id + ".wav"))
    TALKS.append((line_id, f0, R.name))
    rest = mouth_rest or R.mouth_default
    state = None
    for i, e in enumerate(env):
        f = f0 + i
        if e > 0.55:
            want = open_shape
        elif e > 0.22:
            want = "o" if open_shape == "talk" else open_shape
        else:
            want = rest
        if want != state:
            set_face(R, f, mouth=want); state = want
    f_end = f0 + len(env)
    set_face(R, f_end, mouth=rest)
    if head_bob:
        for i in range(0, len(env), 4):
            e = env[i]
            R.head.rotation_euler.x = math.radians(-4 * e + 1.5 * math.sin(i * 0.7))
            R.head.keyframe_insert("rotation_euler", index=0, frame=f0 + i)
        R.head.rotation_euler.x = 0
        R.head.keyframe_insert("rotation_euler", index=0, frame=f_end + 4)
    if gesture:
        gesture(R, f0, f_end)
    return f_end


def gesture_point(R, f0, f1, arm="R"):
    a = R.arm_R if arm == "R" else R.arm_L
    key(a, "rotation_euler", f0, Euler((0, 0, 0)))
    key(a, "rotation_euler", f0 + 5, Euler((math.radians(-80), 0, math.radians(10 if arm == "R" else -10))))
    key(a, "rotation_euler", max(f1, f0 + 10), Euler((math.radians(-75), 0, math.radians(10 if arm == "R" else -10))))
    key(a, "rotation_euler", max(f1, f0 + 10) + 6, Euler((0, 0, 0)))


def gesture_shrug(R, f0, f1):
    for a, s in ((R.arm_R, -1), (R.arm_L, 1)):
        key(a, "rotation_euler", f0, Euler((0, 0, 0)))
        key(a, "rotation_euler", f0 + 5, Euler((math.radians(-35), -s * math.radians(35), 0)))
        key(a, "rotation_euler", max(f1, f0 + 10), Euler((math.radians(-35), -s * math.radians(35), 0)))
        key(a, "rotation_euler", max(f1, f0 + 10) + 6, Euler((0, 0, 0)))


def gesture_wave(R, f0, f1, arm="L"):
    a = R.arm_L if arm == "L" else R.arm_R
    s = 1 if arm == "L" else -1
    key(a, "rotation_euler", f0, Euler((0, 0, 0)))
    f = f0 + 4
    up = True
    while f < f1 + 4:
        key(a, "rotation_euler", f, Euler((0, -s * math.radians(150 if up else 120), 0)))
        up = not up; f += 4
    key(a, "rotation_euler", f + 6, Euler((0, 0, 0)))


def gesture_both_up(R, f0, f1):
    for a, s in ((R.arm_R, -1), (R.arm_L, 1)):
        key(a, "rotation_euler", f0, Euler((0, 0, 0)))
        key(a, "rotation_euler", f0 + 4, Euler((math.radians(-20), -s * math.radians(130), 0)))
        key(a, "rotation_euler", max(f1, f0 + 8), Euler((math.radians(-20), -s * math.radians(120), 0)))
        key(a, "rotation_euler", max(f1, f0 + 8) + 6, Euler((0, 0, 0)))


def heading_to(p0, p1):
    d = Vector(p1) - Vector(p0)
    return math.atan2(d.x, -d.y)


def place(R, f, loc, heading=None):
    R.root.location = (loc[0], loc[1], loc[2] if len(loc) > 2 else 0)
    R.root.keyframe_insert("location", frame=f)
    if heading is not None:
        R.root.rotation_euler.z = heading
        R.root.keyframe_insert("rotation_euler", index=2, frame=f)


def turn(R, f0, f1, h0, h1):
    R.root.rotation_euler.z = h0; R.root.keyframe_insert("rotation_euler", index=2, frame=f0)
    R.root.rotation_euler.z = h1; R.root.keyframe_insert("rotation_euler", index=2, frame=f1)


def walk(R, f0, f1, p0, p1, stride=2.8, swing=32, swagger=0.0, arms=True, face_dir=True, ease_in=False):
    """Walk in a straight line, keying root, limbs and a bob every frame."""
    p0 = Vector((*p0[:2], 0)); p1 = Vector((*p1[:2], 0))
    h = heading_to(p0, p1)
    n = f1 - f0
    dist = (p1 - p0).length
    for i in range(n + 1):
        t = i / n
        if ease_in:
            t = t * t * (3 - 2 * t)
        p = p0.lerp(p1, t)
        f = f0 + i
        R.root.location = p; R.root.keyframe_insert("location", frame=f)
        if face_dir:
            R.root.rotation_euler.z = h; R.root.keyframe_insert("rotation_euler", index=2, frame=f)
        ph = (dist * t) / stride * math.tau
        sw = math.radians(swing) * math.sin(ph)
        R.leg_R.rotation_euler.x = sw; R.leg_R.keyframe_insert("rotation_euler", index=0, frame=f)
        R.leg_L.rotation_euler.x = -sw; R.leg_L.keyframe_insert("rotation_euler", index=0, frame=f)
        if arms:
            R.arm_R.rotation_euler.x = -sw * 0.8; R.arm_R.keyframe_insert("rotation_euler", index=0, frame=f)
            R.arm_L.rotation_euler.x = sw * 0.8; R.arm_L.keyframe_insert("rotation_euler", index=0, frame=f)
        R.hips.location.z = 2.3 + 0.12 * abs(math.sin(ph)); R.hips.keyframe_insert("location", index=2, frame=f)
        R.torso.rotation_euler.z = math.radians(5 + swagger * 6) * math.sin(ph)
        R.torso.keyframe_insert("rotation_euler", index=2, frame=f)
        R.head.rotation_euler.z = -math.radians(3 + swagger * 3) * math.sin(ph)
        R.head.keyframe_insert("rotation_euler", index=2, frame=f)
    # settle the limbs at the end
    f = f1 + 5
    for part in (R.leg_R, R.leg_L, R.arm_R, R.arm_L):
        part.rotation_euler.x = 0; part.keyframe_insert("rotation_euler", index=0, frame=f)
    R.hips.location.z = 2.3; R.hips.keyframe_insert("location", index=2, frame=f)
    R.torso.rotation_euler.z = 0; R.torso.keyframe_insert("rotation_euler", index=2, frame=f)
    R.head.rotation_euler.z = 0; R.head.keyframe_insert("rotation_euler", index=2, frame=f)
    return f1


def idle(R, f0, f1, amp=1.0, seed=0):
    """Breathing and a slight weight shift so nobody freezes."""
    r = random.Random(seed)
    off = r.uniform(0, 6)
    for f in range(f0, f1 + 1, 6):
        t = (f + off * 10) / FPS
        R.torso.scale.z = 1 + 0.012 * amp * math.sin(t * 2.2)
        R.torso.keyframe_insert("scale", index=2, frame=f)
        R.hips.rotation_euler.y = math.radians(1.2 * amp * math.sin(t * 0.9 + off))
        R.hips.keyframe_insert("rotation_euler", index=1, frame=f)


def look(R, f, yaw_deg, pitch_deg=0, dur=5):
    """Head turn arriving at frame f+dur."""
    R.head.keyframe_insert("rotation_euler", frame=f)
    R.head.rotation_euler.z = math.radians(yaw_deg)
    R.head.rotation_euler.x = math.radians(pitch_deg)
    R.head.keyframe_insert("rotation_euler", frame=f + dur)


def pose_arm(R, side, f, rot_deg, hold_from=None):
    a = R.arm_R if side == "R" else R.arm_L
    if hold_from is not None:
        a.keyframe_insert("rotation_euler", frame=hold_from)
    a.rotation_euler = Euler([math.radians(v) for v in rot_deg])
    a.keyframe_insert("rotation_euler", frame=f)


def jump(R, f, h=1.2, dur=10):
    z0 = R.root.location.z
    R.root.keyframe_insert("location", index=2, frame=f)
    R.root.location.z = z0 + h; R.root.keyframe_insert("location", index=2, frame=f + dur // 2)
    R.root.location.z = z0; R.root.keyframe_insert("location", index=2, frame=f + dur)


# ------------------------------------------------------------------ camera

class Cam:
    def __init__(self, lens=30):
        cd = bpy.data.cameras.new("cam"); cd.lens = lens; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24
        cd.clip_start = 0.1; cd.clip_end = 1500
        self.ob = bpy.data.objects.new("cam", cd); link(self.ob)
        self.tgt = empty("camtgt")
        c = self.ob.constraints.new("TRACK_TO"); c.target = self.tgt
        c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
        bpy.context.scene.camera = self.ob
        self.data = cd

    def at(self, f, pos, target, lens=None, interp="EASE"):
        self.ob.location = pos; self.ob.keyframe_insert("location", frame=f)
        self.tgt.location = target; self.tgt.keyframe_insert("location", frame=f)
        if lens:
            self.data.lens = lens; self.data.keyframe_insert("lens", frame=f)
        for o in (self.ob, self.tgt, self.data):
            set_interp(o, interp)

    def roll(self, f, deg):
        # roll via a child-free approach: rotate the up axis by keying a Z offset constraint influence
        pass

    def shake(self, f0, f1, amp=0.15, seed=1):
        r = random.Random(seed)
        base = {}
        fc = self.ob.animation_data.action.fcurves
        for f in range(f0, f1 + 1, 2):
            bpy.context.scene.frame_set(f)
            loc = self.ob.matrix_world.translation.copy()
            k = (f1 - f) / max(1, f1 - f0)
            self.ob.location = loc + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))) * amp * k
            self.ob.keyframe_insert("location", frame=f)


def render_range(out_dir, f0, f1, res=(720, 1280), samples=16):
    sc = bpy.context.scene
    sc.frame_start = f0; sc.frame_end = f1
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.eevee.taa_render_samples = samples
    os.makedirs(out_dir, exist_ok=True)
    sc.render.filepath = os.path.join(out_dir, "f_")
    bpy.ops.render.render(animation=True)
