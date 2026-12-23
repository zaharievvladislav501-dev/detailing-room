# коли: една посока (+x), дължина 4.5 м, нощна светлина и сняг, общ атлас 3x2
import bpy,glob,math,os,numpy as np
from mathutils import Vector,Matrix
H=os.path.dirname(os.path.abspath(__file__)); R=512; A=np.zeros((1024,1536,3),np.float32); objs=[]
bpy.ops.wm.read_factory_settings(use_empty=True)
SET=[('ecc42a',math.pi/2,(.9,.95,1.05),4.5),('7558ef',-math.pi/2,(.30,.32,.42),4.35),('aec912',0,(.85,.7,.7),4.95),('d9b608',-math.pi/2,(.9,.9,.95),4.7),('201d05',-math.pi/2,(.9,.9,.9),4.45)]
for i,(k,rot,tint,L) in enumerate(SET):
    for o in list(bpy.data.objects): 
        if o not in objs: bpy.data.objects.remove(o,do_unlink=True)
    s=bpy.context.scene; bpy.ops.import_scene.gltf(filepath=glob.glob(f'{H}/sf/{k}/x/**/*.gltf',recursive=True)[0]); bpy.context.view_layer.update(); M=[o for o in s.objects if o.type=='MESH' and o not in objs]
    for o in M: o.data=o.data.copy(); m=o.matrix_world.copy(); o.parent=None; o.matrix_world=m
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in M]; bpy.context.view_layer.objects.active=M[0]
    if len(M)>1: bpy.ops.object.join()
    o=bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True,rotation=True,scale=True); o.data.transform(Matrix.Rotation(rot,4,'Z')); c=np.array([v.co for v in o.data.vertices]); lo,hi=c.min(0),c.max(0); f=L/(hi[0]-lo[0]); o.data.transform(Matrix.Scale(f,4)@Matrix.Translation(Vector((-(lo[0]+hi[0])/2,-(lo[1]+hi[1])/2,-lo[2])))); o.name=f'car{i}'
    me=o.data; me.uv_layers.active=me.uv_layers[0]; me.uv_layers[0].active_render=True; nu=me.uv_layers.new(name='AT'); me.uv_layers.active=me.uv_layers['AT']; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.1,island_margin=.006); bpy.ops.object.mode_set(mode='OBJECT')
    img=bpy.data.images.new('c',R,R,float_buffer=True); img.colorspace_settings.name='Non-Color'
    for m in me.materials:
        N=m.node_tree.nodes;Lk=m.node_tree.links; P=[n for n in N if n.type=='BSDF_PRINCIPLED'][0]; b=P.inputs['Base Color'].links; b=b[0].from_socket if b else None; out=[n for n in N if n.type=='OUTPUT_MATERIAL'][0]
        g=N.new('ShaderNodeNewGeometry'); sn=N.new('ShaderNodeSeparateXYZ'); Lk.new(g.outputs['Normal'],sn.inputs[0]); nz=N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=2.2; nz.inputs['Detail'].default_value=8; Lk.new(g.outputs['Position'],nz.inputs['Vector'])
        a=N.new('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; a.use_clamp=True; Lk.new(sn.outputs[2],a.inputs[0]); a.inputs[1].default_value=6; a.inputs[2].default_value=-4.6; q=N.new('ShaderNodeMath'); q.operation='MULTIPLY_ADD'; q.use_clamp=True; Lk.new(nz.outputs[0],q.inputs[0]); q.inputs[1].default_value=6; q.inputs[2].default_value=-2.5+(i%2)*.5; w=N.new('ShaderNodeMath'); w.operation='MULTIPLY'; Lk.new(a.outputs[0],w.inputs[0]); Lk.new(q.outputs[0],w.inputs[1])
        t=N.new('ShaderNodeMix'); t.data_type='RGBA'; t.blend_type='MULTIPLY'; t.inputs[0].default_value=1; t.inputs[7].default_value=(*[.55*x for x in tint],1); Lk.new(b,t.inputs[6]) if b else None
        u=N.new('ShaderNodeMix'); u.data_type='RGBA'; Lk.new(w.outputs[0],u.inputs[0]); Lk.new(t.outputs[2],u.inputs[6]); u.inputs[7].default_value=(.8,.84,.92,1); d=N.new('ShaderNodeBsdfDiffuse'); Lk.new(u.outputs[2],d.inputs[0]); Lk.new(d.outputs[0],out.inputs[0]); ti=N.new('ShaderNodeTexImage'); ti.image=img; N.active=ti
        for n in N: n.select=n==ti
    q=bpy.data.meshes.new('q'); q.from_pydata([(-9,-9,0),(9,-9,0),(9,9,0),(-9,9,0)],[],[(0,1,2,3)]); g=bpy.data.objects.new('q',q); s.collection.objects.link(g)
    for p,e in(((-4,5,5),700),((5,5,5),500),((1,-6,5),420)):
        l=bpy.data.lights.new('l','POINT'); l.energy=e; l.color=(1,.62,.34); l.shadow_soft_size=.3; x=bpy.data.objects.new('l',l); x.location=p; s.collection.objects.link(x)
    for ob in objs: ob.hide_render=True; w=bpy.data.worlds.get('w') or bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.22,.32,.62,1); w.node_tree.nodes['Background'].inputs[1].default_value=.25
    s.render.engine='CYCLES'; s.cycles.samples=96; s.cycles.max_bounces=2; s.render.threads_mode='FIXED'; s.render.threads=2; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.object.bake(type='COMBINED',margin=5)
    a=np.empty(R*R*4,np.float32); img.pixels.foreach_get(a); a=a.reshape(R,R,4)[::-1,:,:3]; cx,cy=i%3,i//3; A[cy*R:cy*R+R,cx*R:cx*R+R]=a
    me=o.data; [me.uv_layers.remove(me.uv_layers[n]) for n in [l.name for l in me.uv_layers if l.name!='AT']]
    for l in me.uv_layers['AT'].data: l.uv=((l.uv[0]+cx)/3,(l.uv[1]+1-cy)/2); me.materials.clear(); me.materials.append(bpy.data.materials.get('car') or bpy.data.materials.new('car')); objs.append(o); print('##car',i,[round(x*f,2) for x in hi-lo],len(me.polygons))
for o in list(bpy.data.objects):
    if o not in objs: bpy.data.objects.remove(o,do_unlink=True)
np.save(H+'/mesh/cars.npy',A); bpy.ops.wm.save_as_mainfile(filepath=H+'/city/cars.blend')
