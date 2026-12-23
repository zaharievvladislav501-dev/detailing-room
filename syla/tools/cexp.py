# всички сгради, коли и лампа -> един glb
import bpy,glob,os,json,math,numpy as np
from mathutils import Vector,Matrix
H=os.path.dirname(os.path.abspath(__file__)); bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; IDS=['ff1','ff3','ff5','ff8','ff12','ff9','ff4','cl1','deco','cof','res3','tow','bof','shop']; meta={}
for n in IDS+['cars']:
    f=f'{H}/city/{n}.blend'
    if not os.path.exists(f): print('missing',n); continue
    with bpy.data.libraries.load(f) as (a,b): b.objects=[o for o in a.objects if o[:2] in('b_','i_','ca')]
    for o in b.objects: s.collection.objects.link(o); 
    if n!='cars': meta[n]=json.load(open(f'{H}/city/{n}.json'))
json.dump(meta,open(H+'/city/meta.json','w'))
have=set(s.objects); bpy.ops.import_scene.gltf(filepath=glob.glob(f'{H}/sf/4a362e/x/**/*.gltf',recursive=True)[0]); bpy.context.view_layer.update()
M=[o for o in s.objects if o.type=='MESH' and o not in have]
for o in M: m=o.matrix_world.copy(); o.parent=None; o.matrix_world=m
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in M]; bpy.context.view_layer.objects.active=M[0]; bpy.ops.object.join(); o=bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True,rotation=True,scale=True); o.name='lamp'
o.data.transform(Matrix.Scale(5.6/682,4)); d=o.modifiers.new('d','DECIMATE'); d.ratio=.05; bpy.ops.object.modifier_apply(modifier='d')
c=np.array([v.co for v in o.data.vertices]); print('lamp',len(o.data.polygons),c.min(0),c.max(0)); m=bpy.data.materials.new('lamp'); o.data.materials.clear(); o.data.materials.append(m)
bpy.ops.object.select_all(action='DESELECT')
for x in s.objects:
    if x.type=='MESH': x.select_set(True); x.data.shade_flat() if x.name[0]=='b' else None
bpy.ops.export_scene.gltf(filepath=H+'/mesh/city.glb',use_selection=True,export_materials='EXPORT',export_image_format='NONE',export_yup=True,export_normals=True,export_animations=False,export_lights=False,export_cameras=False)
print({x.name:len(x.data.polygons) for x in s.objects if x.type=='MESH'})
