"""blender -b --factory-startup --python run.py -- <shot> [preview|full] [samples]"""
import sys, os, time, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
from lib import reset, build_town, HERE
import shots

argv = sys.argv[sys.argv.index("--") + 1:]
name = argv[0]
mode = argv[1] if len(argv) > 1 else "preview"
fn, setting, light = shots.SHOTS[name]
reset()
if setting == "town":
    build_town(light)
N = fn()
import json
meta_dir = os.path.join(HERE, "..", "renders", "meta"); os.makedirs(meta_dir, exist_ok=True)
json.dump({"N": N, "talks": lib.TALKS}, open(os.path.join(meta_dir, name + ".json"), "w"))
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, N
out_root = os.path.join(HERE, "..", "renders")
if mode == "preview":
    sc.render.resolution_x, sc.render.resolution_y = 360, 640
    sc.eevee.taa_render_samples = 4
    os.makedirs(os.path.join(out_root, "preview"), exist_ok=True)
    for f in sorted({1, N // 2, N}):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(out_root, "preview", f"{name}_{f:03d}.png")
        bpy.ops.render.render(write_still=True)
    print("PREVIEW", name, N)
else:
    samples = int(argv[2]) if len(argv) > 2 else 12
    cap = int(argv[3]) if len(argv) > 3 else N
    sc.frame_end = min(N, cap)
    d = os.path.join(out_root, name)
    os.makedirs(d, exist_ok=True)
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    sc.eevee.taa_render_samples = samples
    sc.render.filepath = os.path.join(d, "f_")
    sc.render.use_overwrite = False
    t = time.time()
    bpy.ops.render.render(animation=True)
    print("DONE", name, N, "frames", round(time.time() - t, 1), "s")
