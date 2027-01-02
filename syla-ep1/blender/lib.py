# Shared Blender library for "In This Town: The City Forgot Him" — Episode 1.
# Builds blocky Roblox-style characters, sets and lights procedurally, so every
# shot draws the same characters from the same code (continuity by construction).
import bpy, bmesh, math, random, os, wave, struct
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, 'tex')
ROOT = os.path.dirname(HERE)
FPS = 24

# ------------------------------------------------------------------ scene
def reset(res=(720, 1280), engine='BLENDER_EEVEE'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    s = bpy.context.scene
    s.render.engine = engine
    s.render.resolution_x, s.render.resolution_y = res
    s.render.resolution_percentage = 100
    s.render.fps = FPS
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'
    try:
        s.view_settings.view_transform = 'Standard'
        s.view_settings.look = 'Medium High Contrast'
    except Exception:
        s.view_settings.view_transform = 'Filmic'
    e = s.eevee
    e.taa_render_samples = int(os.environ.get('SAMPLES', '10'))
    e.use_gtao = True; e.gtao_distance = 1.2; e.gtao_factor = 1.2
    e.use_bloom = True; e.bloom_intensity = 0.04; e.bloom_threshold = 0.9
    e.use_ssr = True; e.use_ssr_refraction = False; e.ssr_quality = 0.5
    e.use_soft_shadows = True
    e.shadow_cube_size = '1024'; e.shadow_cascade_size = '2048'
    e.use_motion_blur = True; e.motion_blur_shutter = 0.5
    e.volumetric_tile_size = '16'; e.volumetric_samples = 24
    w = bpy.data.worlds.new('World'); s.world = w
    w.use_nodes = True
    return s

def world_color(col, strength=1.0):
    w = bpy.context.scene.world; nt = w.node_tree
    bg = nt.nodes['Background']; bg.inputs[0].default_value = (*col, 1); bg.inputs[1].default_value = strength

def world_sky(sun_elev=18, sun_rot=40, strength=0.6):
    w = bpy.context.scene.world; nt = w.node_tree
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'
    sky.sun_elevation = math.radians(sun_elev); sky.sun_rotation = math.radians(sun_rot)
    sky.air_density = 1.2; sky.dust_density = 1.5
    nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0])
    nt.nodes['Background'].inputs[1].default_value = strength

def world_volume(density=0.01, color=(0.5, 0.6, 0.8)):
    w = bpy.context.scene.world; nt = w.node_tree
    v = nt.nodes.new('ShaderNodeVolumeScatter'); v.inputs['Density'].default_value = density
    v.inputs['Color'].default_value = (*color, 1)
    nt.links.new(v.outputs[0], nt.nodes['World Output'].inputs['Volume'])
    bpy.context.scene.eevee.volumetric_end = 80

# ------------------------------------------------------------------ materials
_mats = {}
def mat(name, color=(0.8, 0.8, 0.8), rough=0.6, metal=0.0, emit=None, emit_str=0.0, bump=0.0, sheen=0.0, spec=0.5):
    key = name
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    try: p.inputs['Specular IOR Level'].default_value = spec
    except Exception: pass
    if sheen:
        try: p.inputs['Sheen Weight'].default_value = sheen
        except Exception: pass
    if emit:
        p.inputs['Emission Color'].default_value = (*emit, 1)
        p.inputs['Emission Strength'].default_value = emit_str
    if bump:
        nt = m.node_tree
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 60; n.inputs['Detail'].default_value = 6
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump
        nt.links.new(n.outputs['Fac'], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    _mats[key] = m
    return m

def emissive(name, color, strength):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*color, 1); e.inputs[1].default_value = strength
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
    _mats[name] = m; return m

def img_mat(name, path, emit=0.0, alpha=True, rough=0.7, extend='CLIP'):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; p = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True)
    t.extension = extend; t.interpolation = 'Smart'
    nt.links.new(t.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = rough
    if alpha:
        nt.links.new(t.outputs['Alpha'], p.inputs['Alpha'])
        m.blend_method = 'CLIP'; m.shadow_method = 'CLIP'; m.alpha_threshold = 0.4
    if emit:
        nt.links.new(t.outputs['Color'], p.inputs['Emission Color'])
        p.inputs['Emission Strength'].default_value = emit
    _mats[name] = m; return m

def assign(o, m):
    o.data.materials.clear(); o.data.materials.append(m); return o

# ------------------------------------------------------------------ primitives
def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o); return o

def box(name, size, loc=(0, 0, 0), m=None, bevel=0.06, parent=None, seg=3, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); link(o)
    o.location = loc; o.rotation_euler = rot
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'
    for f in me.polygons: f.use_smooth = True
    if bevel:
        try: me.use_auto_smooth = True; me.auto_smooth_angle = math.radians(40)
        except Exception: pass
    if m: assign(o, m)
    if parent: o.parent = parent
    return o

def cyl(name, r, h, loc=(0, 0, 0), m=None, verts=24, parent=None, rot=(0, 0, 0), r2=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=h)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); link(o); o.location = loc; o.rotation_euler = rot
    for f in me.polygons: f.use_smooth = True
    if m: assign(o, m)
    if parent: o.parent = parent
    return o

def sphere(name, r, loc=(0, 0, 0), m=None, parent=None, scale=(1, 1, 1), sub=2):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); link(o); o.location = loc; o.scale = scale
    for f in me.polygons: f.use_smooth = True
    if m: assign(o, m)
    if parent: o.parent = parent
    return o

def plane(name, w, h, loc=(0, 0, 0), m=None, parent=None, rot=(math.radians(90), 0, 0)):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    for v in bm.verts: v.co = Vector((v.co.x * w, v.co.y * h, 0))
    uv = bm.loops.layers.uv.new()
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x / w + 0.5, l.vert.co.y / h + 0.5)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); link(o); o.location = loc; o.rotation_euler = rot
    if m: assign(o, m)
    if parent: o.parent = parent
    return o

def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); link(o); o.location = loc
    if parent: o.parent = parent
    return o

def text_obj(name, txt, size, m, loc, rot=(math.radians(90), 0, 0), font=None, extrude=0.02, align='CENTER'):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = txt; cu.size = size; cu.extrude = extrude
    cu.align_x = align; cu.align_y = 'CENTER'
    if font: cu.font = bpy.data.fonts.load(os.path.join(ROOT, 'assets', 'fonts', font), check_existing=True)
    o = bpy.data.objects.new(name, cu); link(o); o.location = loc; o.rotation_euler = rot
    o.data.materials.append(m); return o

# ------------------------------------------------------------------ palette
YELLOW = (0.9, 0.58, 0.02)
SKIN = (0.86, 0.60, 0.42)
BLACK_FAB = (0.018, 0.018, 0.02)
RED = (0.62, 0.02, 0.025)

# ------------------------------------------------------------------ characters
class Char:
    """Handles: root (move/turn), hips, neck (head turn/nod), shL/shR (arms), hipL/hipR (legs),
    face layers: eyes/mouth dicts of name -> decal object."""
    def __init__(self, name):
        self.name = name; self.eyes = {}; self.mouth = {}; self.state_keys = {}

def _decal_set(ch, kind, names, head, y, size=1.0, z=0.0):
    d = {}
    for n in names:
        p = plane(f'{ch.name}_{kind}_{n}', size, size, (0, y, z), img_mat(f'face_{kind}_{n}', f'{TEX}/{kind}_{n}.png', rough=0.5), head)
        p.hide_render = True
        d[n] = p
    return d

def hair_curly(ch, head, color, seed=1, fringe=True, volume=1.0, back_long=0.0):
    random.seed(seed)
    m = mat(f'hair_{ch.name}', color, rough=0.55, sheen=0.3, bump=0.25)
    sphere(f'{ch.name}_haircap', 0.78, (0, 0.06, 0.32), m, head, scale=(1.0, 0.92, 0.62), sub=3)
    n = int(70 * volume)
    for i in range(n):
        th = random.uniform(0, 2 * math.pi); ph = random.uniform(0.0, 1.25)
        r = 0.74 * volume ** 0.3
        x = r * math.sin(ph) * math.cos(th) * 1.02; y = r * math.sin(ph) * math.sin(th) * 0.95 + 0.06
        z = 0.30 + r * math.cos(ph) * 0.62
        if y < -0.25 and z < 0.42 and not fringe: continue
        if y < -0.35 and z < 0.30: continue  # keep the face clear
        sphere(f'{ch.name}_curl{i}', random.uniform(0.17, 0.27) * volume ** 0.2, (x, y, z), m, head, sub=2)
    if fringe:  # wavy fringe over the forehead
        for i, x in enumerate((-0.42, -0.18, 0.06, 0.3, 0.48)):
            sphere(f'{ch.name}_fr{i}', 0.2, (x, -0.5, 0.36 + 0.04 * math.sin(i * 2)), m, head, scale=(1.2, 0.7, 0.8))
    if back_long:
        for i in range(int(40 * back_long)):
            x = random.uniform(-0.75, 0.75); z = random.uniform(-0.9 * back_long, 0.3); y = random.uniform(0.15, 0.55)
            if abs(x) < 0.5 and y < 0.2: continue
            sphere(f'{ch.name}_long{i}', random.uniform(0.2, 0.3), (x * 1.05, y, z), m, head, sub=2)

def hair_swept(ch, head, color):
    m = mat(f'hair_{ch.name}', color, rough=0.5, sheen=0.3, bump=0.2)
    sphere(f'{ch.name}_haircap', 0.8, (0, 0.05, 0.35), m, head, scale=(1.0, 0.95, 0.6), sub=3)
    b = box(f'{ch.name}_quiff', (1.2, 0.6, 0.4), (0.1, -0.25, 0.62), m, 0.18, head, rot=(math.radians(-15), 0, math.radians(-8)))
    box(f'{ch.name}_side', (1.32, 1.0, 0.5), (0, 0.1, 0.25), m, 0.2, head)

def build_char(name, skin=YELLOW, top=(0.2, 0.2, 0.2), sleeve=None, pants=(0.1, 0.1, 0.15), shoe=(0.9, 0.9, 0.9),
               sole=(0.5, 0.5, 0.5), hair='curly', hair_col=(0.01, 0.01, 0.01), glasses=False, syla=False,
               tee=None, backpack=False, apron=None, coat=None, long_hair=0.0, puffy=1.0, height=1.0, hair_seed=1,
               eyes_default='normal', mouth_default='smile', chain=False, hoodie=False, shorts=False, cap_hood=False):
    ch = Char(name)
    root = empty(f'{name}_root'); ch.root = root
    sc = 0.82 if height < 1 else 1.0
    root.scale = (sc, sc, sc)
    skin_m = mat(f'skin_{name}', skin, rough=0.42, spec=0.4)
    top_m = mat(f'top_{name}', top, rough=0.85, bump=0.12, sheen=0.4)
    slv_m = mat(f'slv_{name}', sleeve, rough=0.85, bump=0.12, sheen=0.4) if sleeve else top_m
    pan_m = mat(f'pan_{name}', pants, rough=0.85, bump=0.12, sheen=0.3)
    sho_m = mat(f'sho_{name}', shoe, rough=0.45); sol_m = mat(f'sol_{name}', sole, rough=0.7)
    red_m = mat('syla_red', RED, rough=0.6, sheen=0.3)
    hips = empty(f'{name}_hips', (0, 0, 2.0), root); ch.hips = hips
    torso = empty(f'{name}_torso', (0, 0, 0), hips); ch.torso = torso
    P = puffy
    # torso / jacket
    box(f'{name}_body', (2.1 * P, 1.08 * P, 1.85), (0, 0, 0.98), top_m, 0.14, torso)
    box(f'{name}_hem', (2.14 * P, 1.12 * P, 0.24), (0, 0, 0.12), top_m, 0.08, torso)
    if tee:  # open jacket showing a tee
        box(f'{name}_tee', (0.7, 0.05, 1.5), (0, -0.53 * P, 1.05), mat(f'tee_{name}', tee, rough=0.9), 0.02, torso)
    if syla:
        # stand-up collar, zipper, graphics
        for i, (sx, sy, x, y) in enumerate(((1.5, 0.14, 0, 0.5), (1.5, 0.14, 0, -0.5), (0.14, 1.1, 0.72, 0), (0.14, 1.1, -0.72, 0))):
            box(f'{name}_collar{i}', (sx, sy, 0.5), (x, y * 1.0, 2.02), top_m, 0.05, torso)
        zm = mat('zip', (0.25, 0.25, 0.27), rough=0.3, metal=0.9)
        box(f'{name}_zip', (0.05, 0.03, 2.25), (0, -0.56 * P, 1.15), zm, 0.0, torso)
        box(f'{name}_zippull', (0.08, 0.05, 0.16), (0.0, -0.58 * P, 2.05), zm, 0.01, torso)
        plane(f'{name}_g_sylav', 0.62, 1.55, (-0.55, -0.548 * P, 1.05), img_mat('g_sylav', f'{TEX}/syla_vert.png', rough=0.6), torso)
        plane(f'{name}_g_24', 0.48, 0.46, (0.55, -0.548 * P, 1.55), img_mat('g_24', f'{TEX}/num24.png', rough=0.6), torso)
        plane(f'{name}_g_label', 0.3, 0.12, (0.62, -0.567 * P, 0.14), img_mat('g_label', f'{TEX}/label.png', alpha=False), torso)
        plane(f'{name}_g_sig', 1.55, 0.75, (0, 0.548 * P, 1.35), img_mat('g_sig', f'{TEX}/sig.png', rough=0.6), torso,
              rot=(math.radians(90), 0, math.radians(180)))
    if hoodie:
        hm = top_m
        box(f'{name}_hood', (1.5, 0.5, 0.6), (0, 0.55, 1.85), hm, 0.2, torso)
        for sx in (-0.22, 0.22):
            cyl(f'{name}_string{sx}', 0.03, 0.55, (sx, -0.56, 1.5), mat('string', (0.85, 0.85, 0.85)), 8, torso)
        box(f'{name}_pocket', (1.1, 0.05, 0.45), (0, -0.55, 0.5), hm, 0.05, torso)
    if coat:
        cm = mat(f'coat_{name}', coat, rough=0.8, bump=0.1, sheen=0.3)
        box(f'{name}_coat', (2.2, 1.15, 2.1), (0, 0, 0.9), cm, 0.1, torso)
        box(f'{name}_coatL', (0.85, 1.12, 1.4), (-0.62, 0, -0.65), cm, 0.08, torso)
        box(f'{name}_coatR', (0.85, 1.12, 1.4), (0.62, 0, -0.65), cm, 0.08, torso)
        box(f'{name}_shirt', (0.55, 0.05, 1.6), (0, -0.58, 1.1), mat('white_shirt', (0.9, 0.9, 0.88), rough=0.7), 0.02, torso)
    if apron:
        am = mat(f'apron_{name}', apron, rough=0.9, bump=0.1)
        box(f'{name}_apron', (1.7, 0.06, 2.6), (0, -0.58, 0.3), am, 0.03, torso)
    if backpack:
        bpm = mat('backpack', (0.03, 0.03, 0.035), rough=0.6)
        box(f'{name}_bp', (1.5, 0.6, 1.6), (0, 0.8, 1.0), bpm, 0.15, torso)
    if chain:
        g = mat('gold', (1.0, 0.72, 0.25), rough=0.25, metal=1.0)
        tor = bpy.data.meshes.new('chain'); bm = bmesh.new()
        bmesh.ops.create_circle(bm, segments=20, radius=0.38); bm.to_mesh(tor); bm.free()
        co = bpy.data.objects.new(f'{name}_chain', tor); link(co); co.parent = torso; co.location = (0, -0.12, 1.92)
        co.rotation_euler = (math.radians(20), 0, 0)
        sk = co.modifiers.new('sk', 'SKIN'); co.modifiers.new('ss', 'SUBSURF')
        for v in co.data.skin_vertices[0].data: v.radius = (0.045, 0.045)
        assign(co, g)
    # neck + head
    neck = empty(f'{name}_neck', (0, 0, 1.95), torso); ch.neck = neck
    box(f'{name}_neckb', (0.6, 0.6, 0.3), (0, 0, 0.12), skin_m, 0.05, neck)
    head = empty(f'{name}_head', (0, 0, 0.72), neck); ch.head = head
    box(f'{name}_headb', (1.3, 1.15, 1.2), (0, 0, 0), skin_m, 0.3, head, seg=5)
    fy = -0.578
    if glasses:
        gm = mat('shades', (0.005, 0.005, 0.006), rough=0.08, spec=1.0)
        box(f'{name}_gl', (1.3, 0.1, 0.34), (0, fy - 0.04, 0.05), gm, 0.05, head)
        box(f'{name}_glL', (0.08, 0.9, 0.08), (-0.66, -0.15, 0.1), gm, 0.02, head)
        box(f'{name}_glR', (0.08, 0.9, 0.08), (0.66, -0.15, 0.1), gm, 0.02, head)
    else:
        ch.eyes = _decal_set(ch, 'eyes', ['normal', 'side', 'wide', 'worried', 'narrow', 'angry', 'happy', 'blink', 'cold'], head, fy)
    ch.mouth = _decal_set(ch, 'mouth', ['smirk', 'smile', 'grin', 'neutral', 'tense', 'talk', 'talkwide', 'o', 'frown'], head, fy - 0.001)
    if hair == 'curly': hair_curly(ch, head, hair_col, hair_seed, long_hair == 0, 1.0, long_hair)
    elif hair == 'swept': hair_swept(ch, head, hair_col)
    elif hair == 'messy': hair_curly(ch, head, hair_col, hair_seed, True, 0.85)
    if cap_hood:  # hood up over the hair (the double, the kid at night)
        hm = top_m
        sphere(f'{name}_hoodup', 0.95, (0, 0.12, 0.18), hm, head, scale=(0.95, 0.9, 0.85), sub=3)
    # arms
    for side, sx in (('L', -1), ('R', 1)):
        sh = empty(f'{name}_sh{side}', (sx * 1.48 * P, 0, 1.72), torso)
        setattr(ch, f'sh{side}', sh)
        box(f'{name}_slv{side}', (0.9 * P, 1.0 * P, 1.55), (0, 0, -0.62), slv_m, 0.14, sh)
        box(f'{name}_cuff{side}', (0.86, 0.94, 0.22), (0, 0, -1.45), slv_m, 0.06, sh)
        box(f'{name}_hand{side}', (0.72, 0.74, 0.6), (0, 0, -1.8), skin_m, 0.12, sh)
    # legs
    box(f'{name}_waist', (2.0 * P, 1.06 * P, 0.4), (0, 0, -0.05), pan_m, 0.08, hips)
    if syla:
        for sx in (-0.2, 0.2):
            cyl(f'{name}_draw{sx}', 0.025, 0.42, (sx, -0.56, -0.3), mat('cord', (0.03, 0.03, 0.03)), 8, hips)
            cyl(f'{name}_drawtip{sx}', 0.04, 0.1, (sx, -0.56, -0.55), red_m, 8, hips)
    for side, sx in (('L', -1), ('R', 1)):
        hp = empty(f'{name}_hip{side}', (sx * 0.52 * P, 0, -0.05), hips)
        setattr(ch, f'hip{side}', hp)
        if shorts:
            box(f'{name}_leg{side}', (0.98, 1.04, 0.85), (0, 0, -0.45), pan_m, 0.1, hp)
            box(f'{name}_shin{side}', (0.8, 0.85, 0.95), (0, 0, -1.3), skin_m, 0.1, hp)
        else:
            box(f'{name}_leg{side}', (1.0 * P, 1.08 * P, 1.75), (0, 0, -0.9), pan_m, 0.14, hp)
            box(f'{name}_lcuff{side}', (0.98 * P, 1.05 * P, 0.25), (0, 0, -1.68), pan_m, 0.08, hp)
        box(f'{name}_shoe{side}', (0.96, 1.3, 0.38), (0, -0.12, -1.83), sho_m, 0.12, hp)
        box(f'{name}_sole{side}', (1.0, 1.36, 0.14), (0, -0.12, -1.98), sol_m, 0.05, hp)
    if syla:
        plane(f'{name}_g_legsyla', 0.48, 1.25, (-0.1, -0.545 * P, -0.95), img_mat('g_sylav', f'{TEX}/syla_vert.png'), ch.hipL)
        plane(f'{name}_g_legsig', 0.6, 0.3, (0.12, -0.545 * P, -0.35), img_mat('g_sig', f'{TEX}/sig.png'), ch.hipR)
        plane(f'{name}_g_side', 0.42, 1.1, (0.505 * P, 0, -1.0), img_mat('g_sylav', f'{TEX}/syla_vert.png'), ch.hipR,
              rot=(math.radians(90), 0, math.radians(90)))
        plane(f'{name}_g_pocket24', 0.32, 0.3, (0.0, 0.545 * P, -0.4), img_mat('g_24', f'{TEX}/num24.png'), ch.hipL,
              rot=(math.radians(90), 0, math.radians(180)))
    ch.eyes_default = eyes_default; ch.mouth_default = mouth_default
    face(ch, 1, eyes_default, mouth_default)
    return ch

# ---- character presets (one source of truth for every shot) ----
def make_mc_old(name='MC'):
    return build_char(name, YELLOW, BLACK_FAB, pants=BLACK_FAB, shoe=(0.02, 0.02, 0.022), sole=(0.25, 0.25, 0.26),
                      hair='curly', hair_col=(0.006, 0.006, 0.007), glasses=True, syla=True, puffy=1.06,
                      mouth_default='smirk', chain=True, hair_seed=7)

def make_double_old(name='DBL'):
    return build_char(name, (0.62, 0.55, 0.30), (0.012, 0.012, 0.014), pants=(0.012, 0.012, 0.014),
                      shoe=(0.01, 0.01, 0.01), sole=(0.12, 0.12, 0.12), hair='curly', hair_col=(0.004, 0.004, 0.004),
                      glasses=False, syla=False, puffy=1.06, eyes_default='cold', mouth_default='neutral', hoodie=True, hair_seed=7)

def make_bf(name='BF'):
    return build_char(name, SKIN, (0.05, 0.22, 0.18), sleeve=(0.86, 0.80, 0.66), pants=(0.06, 0.065, 0.075),
                      shoe=(0.92, 0.92, 0.9), sole=(0.85, 0.85, 0.85), hair='messy', hair_col=(0.16, 0.07, 0.03),
                      tee=(0.86, 0.80, 0.68), mouth_default='grin', eyes_default='happy', hair_seed=3)

def make_sarah(name='SARAH'):
    return build_char(name, SKIN, (0.55, 0.42, 0.72), pants=(0.04, 0.04, 0.045), shoe=(0.92, 0.92, 0.9),
                      sole=(0.85, 0.85, 0.85), hair='curly', hair_col=(0.30, 0.06, 0.025), long_hair=1.2,
                      tee=(0.92, 0.92, 0.9), mouth_default='smile', hair_seed=11)

def make_kid(name='KID'):
    return build_char(name, SKIN, (0.95, 0.68, 0.04), pants=(0.12, 0.2, 0.36), shoe=(0.9, 0.9, 0.9),
                      sole=(0.6, 0.1, 0.1), hair='messy', hair_col=(0.03, 0.02, 0.02), backpack=True, height=0.8,
                      hoodie=True, shorts=True, mouth_default='neutral', hair_seed=5)

def make_rich(name='RICH'):
    return build_char(name, SKIN, (0.03, 0.05, 0.12), pants=(0.03, 0.04, 0.09), shoe=(0.02, 0.02, 0.02),
                      sole=(0.02, 0.02, 0.02), hair='swept', hair_col=(0.75, 0.55, 0.25), coat=(0.03, 0.05, 0.12),
                      mouth_default='smirk')

# ------------------------------------------------------------------ animation helpers
def key(o, path, frame, value, interp='BEZIER'):
    setattr(o, path, value) if not isinstance(value, tuple) else setattr(o, path, value)
    o.keyframe_insert(path, frame=frame)
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            if fc.data_path == path:
                for kp in fc.keyframe_points:
                    if int(round(kp.co[0])) == int(frame): kp.interpolation = interp

def rot(o, frame, deg, interp='BEZIER'):
    key(o, 'rotation_euler', frame, tuple(math.radians(a) for a in deg), interp)

def loc(o, frame, xyz, interp='BEZIER'):
    key(o, 'location', frame, tuple(xyz), interp)

def _vis(o, frame, show):
    o.hide_render = not show; o.keyframe_insert('hide_render', frame=frame)
    o.hide_viewport = not show; o.keyframe_insert('hide_viewport', frame=frame)

def face(ch, frame, eyes=None, mouth=None):
    if eyes and ch.eyes:
        for n, o in ch.eyes.items(): _vis(o, frame, n == eyes)
    if mouth:
        for n, o in ch.mouth.items(): _vis(o, frame, n == mouth)
    for d in (ch.eyes, ch.mouth):
        for o in d.values():
            if o.animation_data and o.animation_data.action:
                for fc in o.animation_data.action.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

def blinks(ch, f0, f1, eyes='normal', every=70, seed=0):
    if not ch.eyes: return
    random.seed(seed); f = f0 + random.randint(10, 40)
    while f < f1 - 4:
        face(ch, f, 'blink'); face(ch, f + 3, eyes); f += every + random.randint(-20, 25)

def vo_env(vo_id):
    path = os.path.join(ROOT, 'assets', 'vo', f'{vo_id}.wav')
    w = wave.open(path); n = w.getnframes(); sr = w.getframerate(); raw = w.readframes(n); w.close()
    smp = struct.unpack(f'<{n}h', raw); hop = sr // FPS; env = []
    for i in range(0, n, hop):
        seg = smp[i:i + hop]
        env.append((sum(x * x for x in seg) / max(1, len(seg))) ** 0.5 / 32768)
    return env

def lipsync(ch, vo_id, start_frame, rest=None, seed=0):
    """Open/close the mouth decal from the voice line's loudness, 24 fps."""
    env = vo_env(vo_id); rest = rest or ch.mouth_default; random.seed(seed)
    prev = None
    for i, a in enumerate(env):
        st = 'talkwide' if a > 0.13 else ('talk' if a > 0.045 else ('o' if a > 0.02 else rest))
        if st == prev and st != rest and i % 3 == 2:  # break long vowels so lips flap naturally
            st = 'talk' if st == 'talkwide' else 'o'
        if st != prev: face(ch, start_frame + i, mouth=st)
        prev = st
    face(ch, start_frame + len(env), mouth=rest)
    # small head emphasis while speaking
    return len(env)

def walk(ch, f0, f1, p0, p1, heading=0.0, stride=10, swing=28, bob=0.08):
    """Walk the root from p0 to p1 between frames f0..f1 with leg/arm swing."""
    r = ch.root
    rot(r, f0, (0, 0, heading)); loc(r, f0, p0, 'LINEAR'); loc(r, f1, p1, 'LINEAR')
    f = f0; i = 0
    while f <= f1:
        s = 1 if i % 2 == 0 else -1
        rot(ch.hipL, f, (s * swing, 0, 0)); rot(ch.hipR, f, (-s * swing, 0, 0))
        rot(ch.shL, f, (-s * swing * 0.8, 0, -4)); rot(ch.shR, f, (s * swing * 0.8, 0, 4))
        loc(ch.hips, f, (0, 0, 2.0)); loc(ch.hips, f + stride // 2, (0, 0, 2.0 + bob))
        f += stride; i += 1
    for o in (ch.hipL, ch.hipR, ch.shL, ch.shR): rot(o, f1 + 6, (0, 0, 0))
    loc(ch.hips, f1 + 6, (0, 0, 2.0))

def idle(ch, f0, f1, seed=0, amt=1.0):
    """Subtle breathing and weight shifts so nobody freezes."""
    random.seed(seed)
    f = f0
    while f <= f1:
        loc(ch.torso, f, (0, 0, 0)); loc(ch.torso, f + 24, (0, 0, 0.03 * amt))
        rot(ch.shL, f, (random.uniform(-3, 3) * amt, 0, -3)); rot(ch.shR, f, (random.uniform(-3, 3) * amt, 0, 3))
        f += 48

# ------------------------------------------------------------------ cameras & lights
def camera(name='Cam', lens=35, loc_=(0, -10, 3), target=None, dof=None, fstop=2.0, sensor=36):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = sensor
    cd.clip_end = 600
    c = bpy.data.objects.new(name, cd); link(c); c.location = loc_
    bpy.context.scene.camera = c
    if target is not None:
        t = target if isinstance(target, bpy.types.Object) else empty(name + '_tgt', target)
        tr = c.constraints.new('TRACK_TO'); tr.target = t; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
        c['tgt'] = t.name
    if dof is not None:
        cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
        if isinstance(dof, bpy.types.Object): cd.dof.focus_object = dof
        else: cd.dof.focus_distance = dof
    return c

def cam_target(c):
    return bpy.data.objects[c['tgt']]

def sun(energy=3.0, rot_=(50, 0, 30), color=(1, 0.95, 0.85), angle=2.0):
    d = bpy.data.lights.new('Sun', 'SUN'); d.energy = energy; d.color = color; d.angle = math.radians(angle)
    o = bpy.data.objects.new('Sun', d); link(o); o.rotation_euler = tuple(math.radians(a) for a in rot_); return o

def point(name, loc_, energy=500, color=(1, 1, 1), radius=0.3):
    d = bpy.data.lights.new(name, 'POINT'); d.energy = energy; d.color = color; d.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d); link(o); o.location = loc_; return o

def spot(name, loc_, target, energy=1000, color=(1, 1, 1), size=50, blend=0.5, radius=0.2):
    d = bpy.data.lights.new(name, 'SPOT'); d.energy = energy; d.color = color; d.spot_size = math.radians(size)
    d.spot_blend = blend; d.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d); link(o); o.location = loc_
    t = target if isinstance(target, bpy.types.Object) else empty(name + '_t', target)
    tr = o.constraints.new('TRACK_TO'); tr.target = t; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
    return o

def area(name, loc_, target, energy=300, color=(1, 1, 1), size=4):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.color = color; d.size = size
    o = bpy.data.objects.new(name, d); link(o); o.location = loc_
    t = target if isinstance(target, bpy.types.Object) else empty(name + '_t', target)
    tr = o.constraints.new('TRACK_TO'); tr.target = t; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
    return o

# ------------------------------------------------------------------ render
def render(shot, f0, f1, out_dir=None, step=1):
    s = bpy.context.scene; s.frame_start = f0; s.frame_end = f1; s.frame_step = step
    out = out_dir or os.path.join(ROOT, 'blender', 'frames', shot)
    os.makedirs(out, exist_ok=True)
    s.render.filepath = os.path.join(out, 'f_')
    bpy.ops.render.render(animation=True)

def still(path, frame=1):
    s = bpy.context.scene; s.frame_set(frame); s.render.filepath = path
    bpy.ops.render.render(write_still=True)

from mc import make_mc, make_double
