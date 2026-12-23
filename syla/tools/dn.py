import bpy,numpy as np,sys,os
H=os.path.dirname(os.path.abspath(__file__)); bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene
for n in sys.argv[1:]:
    a=np.load(f'{H}/mesh/lm_{n}.npy').astype(np.float32)[::-1]; h,w,_=a.shape; a=np.minimum(a,3.)
    im=bpy.data.images.new(n,w,h,float_buffer=True); im.colorspace_settings.name='Non-Color'; b=np.ones((h,w,4),np.float32); b[...,:3]=a; im.pixels.foreach_set(b.ravel()); im.filepath_raw=f'{H}/mesh/in_{n}.exr'; im.file_format='OPEN_EXR'; im.save(); im=bpy.data.images.load(f'{H}/mesh/in_{n}.exr'); im.colorspace_settings.name='Non-Color'
    g=bpy.data.node_groups.new('c'+n,'CompositorNodeTree'); g.interface.new_socket('Image',in_out='OUTPUT',socket_type='NodeSocketColor'); i=g.nodes.new('CompositorNodeImage'); i.image=im; d=g.nodes.new('CompositorNodeDenoise'); o=g.nodes.new('NodeGroupOutput'); g.links.new(i.outputs[0],d.inputs[0]); g.links.new(d.outputs[0],o.inputs[0])
    for k in d.inputs: print(k.name,getattr(k,'default_value',None))
    s.compositing_node_group=g; s.render.use_compositing=True; s.render.resolution_x=w; s.render.resolution_y=h; s.render.resolution_percentage=100; s.render.engine='CYCLES'; s.cycles.samples=1; s.view_settings.view_transform='Raw'
    if not s.camera: c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); s.collection.objects.link(c); s.camera=c
    s.render.image_settings.file_format='OPEN_EXR'; s.render.image_settings.color_depth='16'; s.render.filepath=f'{H}/mesh/out_{n}.exr'; bpy.ops.render.render(write_still=True)
    r=bpy.data.images.load(s.render.filepath); r.colorspace_settings.name='Non-Color'; q=np.empty(w*h*4,np.float32); r.pixels.foreach_get(q); q=q.reshape(h,w,4)[::-1,:,:3]; print(n,'mean',a.mean(),q.mean(),'std diff',np.abs(q-a[::-1]).mean()); np.save(f'{H}/mesh/dn_{n}.npy',q.astype(np.float16))
