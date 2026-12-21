# The protagonist, built to match his reference sheet detail by detail:
# big wavy black hair with a fringe over the shades, black wrap shades, smirk,
# gold chain, cropped puffy SYLA bomber (funnel collar, zip, welt pockets, ribbed
# cuffs and hem, vertical SYLA, red 24, hem label, signature on the back), baggy
# stacked SYLA joggers (drawcords with red tips, vertical SYLA on the left leg,
# signature on the right hip, SYLA down the outer right leg, 24 on the back pocket),
# black chunky sneakers with grey soles, yellow blocky hands.
import bpy, math, random
from lib import (Char, empty, box, cyl, sphere, plane, mat, img_mat, assign, link, face, _decal_set,
                 TEX, YELLOW, RED)
import lib

def rib_mat(name, color):
    if name in lib._mats: return lib._mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; p = nt.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color, 1); p.inputs['Roughness'].default_value = 0.9
    try: p.inputs['Sheen Weight'].default_value = 0.1
    except Exception: pass
    w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'X'
    w.inputs['Scale'].default_value = 14
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.35
    nt.links.new(w.outputs['Fac'], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    lib._mats[name] = m; return m

def hair_mass(name, head, color, seed=7):
    """Metaball curls converted to a mesh, then roughened with a displace texture."""
    random.seed(seed)
    mb = bpy.data.metaballs.new(name + '_mb'); mb.resolution = 0.07; mb.render_resolution = 0.05; mb.threshold = 0.6
    ob = bpy.data.objects.new(name + '_mbo', mb); link(ob); ob.parent = head
    def ball(co, r, kind='BALL', size=None):
        e = mb.elements.new(); e.type = kind; e.co = co; e.radius = r * 1.75; e.stiffness = 2.0
        if size: e.size_x, e.size_y, e.size_z = size
    ball((0, 0.12, 0.42), 0.62, 'ELLIPSOID', (0.62, 0.58, 0.36))
    for i in range(16):  # top curls (the tall wavy mop)
        ball((random.uniform(-0.58, 0.58), random.uniform(-0.3, 0.6), random.uniform(0.74, 0.92)), random.uniform(0.3, 0.38))
    for sx in (-1, 1):   # sides above the ears
        for k in range(3):
            ball((sx * random.uniform(0.64, 0.7), random.uniform(0.0, 0.5), 0.22 + k * 0.18), random.uniform(0.26, 0.3))
    for i in range(7):   # back down to the nape
        ball((random.uniform(-0.6, 0.6), random.uniform(0.6, 0.72), random.uniform(-0.25, 0.55)), random.uniform(0.32, 0.4))
    # the fringe: sweeps from upper left across the forehead, ending over the right lens
    for i, (x, y, z, r) in enumerate(((-0.6, -0.42, 0.72, 0.3), (-0.4, -0.55, 0.64, 0.26), (-0.16, -0.6, 0.58, 0.24),
                                      (0.08, -0.61, 0.54, 0.22), (0.3, -0.6, 0.52, 0.2), (0.5, -0.54, 0.56, 0.2))):
        ball((x, y, z), r)
    dg = bpy.context.evaluated_depsgraph_get(); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob); bpy.data.metaballs.remove(mb)
    h = bpy.data.objects.new(name, me); link(h); h.parent = head
    for f in me.polygons: f.use_smooth = True
    tex = bpy.data.textures.new(name + '_curl', 'CLOUDS'); tex.noise_scale = 0.28; tex.noise_depth = 1
    d = h.modifiers.new('curl', 'DISPLACE'); d.texture = tex; d.strength = 0.1; d.mid_level = 0.5
    tex2 = bpy.data.textures.new(name + '_wave', 'MARBLE'); tex2.noise_scale = 0.35; tex2.turbulence = 6
    d2 = h.modifiers.new('wave', 'DISPLACE'); d2.texture = tex2; d2.strength = 0.07
    sm = h.modifiers.new('sm', 'SMOOTH'); sm.factor = 0.6; sm.iterations = 4
    m = mat(f'hair_{name}', color, rough=0.3, sheen=0.05, bump=0.05, spec=0.75)
    assign(h, m)
    # defined wavy locks scattered over the base mass, oriented along the surface
    from mathutils import Vector
    me.calc_normals_split() if hasattr(me, 'calc_normals_split') else None
    verts = [(v.co.copy(), v.normal.copy()) for v in me.vertices]
    random.seed(seed + 1)
    lock_me = bpy.data.meshes.new(name + '_lockm')
    import bmesh as _bm
    bm = _bm.new(); _bm.ops.create_icosphere(bm, subdivisions=2, radius=1.0); bm.to_mesh(lock_me); bm.free()
    for f in lock_me.polygons: f.use_smooth = True
    picks = random.sample(verts, min(len(verts), 150))
    for i, (co, nrm) in enumerate(picks):
        if co.y < -0.45 and co.z < 0.38: continue        # keep the face and the shades clear
        if co.z < -0.1 and co.y < 0.2: continue          # nothing over the cheeks
        o = bpy.data.objects.new(f'{name}_lock{i}', lock_me); link(o); o.parent = head
        o.location = co + nrm * 0.02
        tang = nrm.cross(Vector((0, 0, 1)))
        if tang.length < 0.1: tang = Vector((1, 0, 0))
        q = tang.to_track_quat('X', 'Z'); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q
        r = random.uniform(0.11, 0.17)
        o.scale = (r * random.uniform(1.6, 2.3), r, r * 0.9)
        assign(o, m)
    return h

def build_mc(name='MC', double=False):
    ch = Char(name)
    root = empty(f'{name}_root'); ch.root = root
    skin = (0.5, 0.42, 0.18) if double else YELLOW
    blk = (0.004, 0.004, 0.005) if double else (0.007, 0.007, 0.008)
    skin_m = mat(f'skin_{name}', skin, rough=0.38, spec=0.45)
    fab = mat(f'fab_{name}', blk, rough=0.8, bump=0.12, sheen=0.12)
    rib = rib_mat(f'rib_{name}', blk)
    red_m = mat('syla_red', RED, rough=0.6, sheen=0.3)
    zip_m = mat('zip', (0.12, 0.12, 0.13), rough=0.3, metal=0.9)
    hips = empty(f'{name}_hips', (0, 0, 2.0), root); ch.hips = hips
    torso = empty(f'{name}_torso', (0, 0, 0), hips); ch.torso = torso
    # --- cropped puffy bomber
    box(f'{name}_body', (2.3, 1.22, 1.62), (0, 0, 1.08), fab, 0.34, torso, seg=5)
    box(f'{name}_hem', (2.16, 1.14, 0.34), (0, 0, 0.2), rib, 0.13, torso, seg=3)
    # funnel collar: two halves leave a small V at the throat (the chain shows there)
    for sx in (-1, 1):
        box(f'{name}_collar{sx}', (0.8, 1.16, 0.62), (sx * 0.4, 0.02, 2.06), fab, 0.16, torso, rot=(0, 0, math.radians(sx * -5)))
    if not double:
        box(f'{name}_zip', (0.06, 0.04, 2.1), (0, -0.615, 1.12), zip_m, 0.0, torso)
        box(f'{name}_zippull', (0.1, 0.06, 0.2), (0.0, -0.64, 2.12), zip_m, 0.02, torso)
        for sx in (-1, 1):  # welt pockets
            box(f'{name}_pk{sx}', (0.06, 0.05, 0.6), (sx * 0.72, -0.612, 0.78), mat('welt', (0.004, 0.004, 0.004), rough=0.9), 0.0,
                torso, rot=(0, math.radians(sx * 18), 0))
        sy = img_mat('g_sylav', f'{TEX}/syla_vert.png', rough=0.6)
        plane(f'{name}_g_sylav', 0.6, 1.5, (-0.47, -0.618, 1.08), sy, torso, rot=(math.radians(90), math.radians(-6), 0))
        plane(f'{name}_g_24', 0.44, 0.5, (0.5, -0.618, 1.6), img_mat('g_24', f'{TEX}/num24.png'), torso)
        plane(f'{name}_g_label', 0.3, 0.12, (0.78, -0.58, 0.22), img_mat('g_label', f'{TEX}/label.png', alpha=False), torso)
        plane(f'{name}_g_sig', 1.6, 0.78, (0, 0.618, 1.4), img_mat('g_sig', f'{TEX}/sig.png'), torso,
              rot=(math.radians(90), 0, math.radians(180)))
        # gold chain in the collar opening
        g = mat('gold', (1.0, 0.7, 0.22), rough=0.22, metal=1.0)
        for i in range(9):
            a = math.radians(-60 + i * 15)
            sphere(f'{name}_chain{i}', 0.055, (math.sin(a) * 0.32, -0.42 - math.cos(a) * 0.12, 1.98 - math.cos(a) * 0.16), g, torso, sub=1)
    else:
        # the double: plain black hoodie, hood down, kangaroo pocket
        box(f'{name}_hood', (1.6, 0.6, 0.7), (0, 0.6, 1.95), fab, 0.25, torso)
        box(f'{name}_kpocket', (1.2, 0.06, 0.5), (0, -0.62, 0.6), fab, 0.05, torso)
    # --- neck + head
    neck = empty(f'{name}_neck', (0, 0, 1.95), torso); ch.neck = neck
    box(f'{name}_neckb', (0.6, 0.6, 0.35), (0, 0, 0.12), skin_m, 0.05, neck)
    head = empty(f'{name}_head', (0, 0, 0.74), neck); ch.head = head
    box(f'{name}_headb', (1.3, 1.15, 1.2), (0, 0, 0), skin_m, 0.3, head, seg=5)
    fy = -0.578
    if not double:
        gm = mat('shades', (0.003, 0.003, 0.004), rough=0.06, spec=1.0)
        box(f'{name}_gl', (1.34, 0.12, 0.42), (0, fy - 0.05, 0.0), gm, 0.06, head)
        box(f'{name}_glbr', (1.36, 0.14, 0.06), (0, fy - 0.06, 0.2), gm, 0.02, head)
        for sx in (-1, 1): box(f'{name}_gl{sx}', (0.08, 0.95, 0.09), (sx * 0.67, -0.12, 0.12), gm, 0.02, head)
    else:
        ch.eyes = _decal_set(ch, 'eyes', ['normal', 'side', 'wide', 'worried', 'narrow', 'angry', 'happy', 'blink', 'cold'], head, fy)
    ch.mouth = _decal_set(ch, 'mouth', ['smirk', 'smile', 'grin', 'neutral', 'tense', 'talk', 'talkwide', 'o', 'frown'], head, fy - 0.001, z=-0.09)
    hair_mass(f'{name}_hair', head, (0.004, 0.004, 0.005) if not double else (0.002, 0.002, 0.002), seed=7)
    # --- puffy sleeves with ribbed cuffs and yellow hands
    for side, sx in (('L', -1), ('R', 1)):
        sh = empty(f'{name}_sh{side}', (sx * 1.55, 0, 1.68), torso); setattr(ch, f'sh{side}', sh)
        box(f'{name}_slv{side}', (1.02, 1.12, 1.4), (0, 0, -0.52), fab, 0.36, sh, seg=5)
        box(f'{name}_cuff{side}', (0.84, 0.94, 0.34), (0, 0, -1.32), rib, 0.1, sh)
        box(f'{name}_hand{side}', (0.72, 0.74, 0.62), (0, 0, -1.74), skin_m, 0.13, sh)
    # --- baggy stacked joggers
    box(f'{name}_waist', (2.06, 1.12, 0.4), (0, 0, -0.04), rib, 0.1, hips)
    if not double:
        cord = mat('cord', (0.02, 0.02, 0.02), rough=0.7)
        for sx in (-0.16, 0.16):
            cyl(f'{name}_draw{sx}', 0.03, 0.5, (sx, -0.6, -0.36), cord, 8, hips)
            cyl(f'{name}_drawtip{sx}', 0.045, 0.12, (sx, -0.6, -0.66), red_m, 8, hips)
    for side, sx in (('L', -1), ('R', 1)):
        hp = empty(f'{name}_hip{side}', (sx * 0.56, 0, -0.05), hips); setattr(ch, f'hip{side}', hp)
        box(f'{name}_leg{side}', (1.12, 1.2, 1.15), (0, 0, -0.55), fab, 0.36, hp, seg=5)
        box(f'{name}_bunch1{side}', (1.16, 1.24, 0.5), (0, -0.01, -1.12), fab, 0.22, hp, seg=4, rot=(math.radians(4), 0, 0))
        box(f'{name}_bunch2{side}', (1.12, 1.22, 0.42), (0, 0.01, -1.4), fab, 0.2, hp, seg=4, rot=(math.radians(-5), 0, 0))
        box(f'{name}_ankle{side}', (0.98, 1.05, 0.24), (0, 0, -1.58), rib, 0.08, hp)
        box(f'{name}_shoe{side}', (1.02, 1.42, 0.42), (0, -0.14, -1.68), mat('shoe_blk', (0.012, 0.012, 0.013), rough=0.4), 0.15, hp)
        box(f'{name}_sole{side}', (1.08, 1.5, 0.2), (0, -0.14, -1.86), mat('sole_grey', (0.2, 0.2, 0.21), rough=0.75), 0.06, hp)
    if not double:
        sy = img_mat('g_sylav', f'{TEX}/syla_vert.png')
        plane(f'{name}_g_legsyla', 0.5, 1.3, (-0.08, -0.632, -0.8), sy, ch.hipL, rot=(math.radians(90), math.radians(-5), 0))
        plane(f'{name}_g_legsig', 0.62, 0.3, (0.12, -0.61, -0.3), img_mat('g_sig', f'{TEX}/sig.png'), ch.hipR)
        plane(f'{name}_g_side', 0.45, 1.2, (0.585, 0, -0.85), sy, ch.hipR, rot=(math.radians(90), 0, math.radians(90)))
        plane(f'{name}_g_sideL', 0.5, 0.25, (-0.585, 0, -0.3), img_mat('g_sig', f'{TEX}/sig.png'), ch.hipL,
              rot=(math.radians(90), 0, math.radians(-90)))
        box(f'{name}_bpocket', (0.62, 0.05, 0.58), (0.0, 0.6, -0.38), fab, 0.03, ch.hipL)
        box(f'{name}_bpocketR', (0.62, 0.05, 0.58), (0.0, 0.6, -0.38), fab, 0.03, ch.hipR)
        plane(f'{name}_g_pocket24', 0.34, 0.36, (0.0, 0.628, -0.4), img_mat('g_24', f'{TEX}/num24.png'), ch.hipL,
              rot=(math.radians(90), 0, math.radians(180)))
    ch.eyes_default = 'cold' if double else None
    ch.mouth_default = 'neutral' if double else 'smirk'
    face(ch, 1, ch.eyes_default, ch.mouth_default)
    return ch

def make_mc(name='MC'): return build_mc(name)
def make_double(name='DBL'): return build_mc(name, double=True)
