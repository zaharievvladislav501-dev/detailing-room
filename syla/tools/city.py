# Нощно изпичане на сградите (Cycles): прозорци, сняг, улични лампи, коледни гирлянди -> един атлас на сграда.
import bpy,bmesh,sys,glob,math,os,re,json,numpy as np
from mathutils import Vector
H=os.path.dirname(os.path.abspath(__file__)); ID,RES,SPP,TH=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4])
B={ # id: (set, name, garland colour, seed, wall gain)
 'ff1':('b15e63','Brownstone_FlatFacade_1','w',1,1.25),'ff3':('b15e63','Brownstone_FlatFacade_3','r',2,1.5),'ff5':('b15e63','Brownstone_FlatFacade_5','w',3,1.4),'ff8':('b15e63','Brownstone_FlatFacade_8','r',4,1.),
 'ff12':('b15e63','Brownstone_FlatFacade_12_C','w',5,1.),'ff9':('b15e63','Brownstone_FlatFacade_9','r',6,.8),'ff4':('b15e63','Brownstone_FlatFacade_4','w',7,1.2),'cl1':('b15e63','Brownstone_Classic_1','w',8,1.7),
 'deco':('7378e7','Downtown_ArtDeco_1','w',9,1.),'cof':('7378e7','Downtown_ClassicOffice_1','r',10,1.),'res3':('7378e7','Downtown_Residential_3','w',11,1.2),'tow':('7378e7','Downtown_ModernOffice_5','w',12,1.),
 'bof':('7378e7','Downtown_BrownstoneOffice_1','w',13,1.2),'shop':('b15e63','Brownstone_FlatFacade_4','r',14,1.3)}
S_,NAME,GAR,SEED,GAIN=B[ID]
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; bpy.ops.import_scene.gltf(filepath=glob.glob(f'{H}/sf/{S_}/x/**/*.gltf',recursive=True)[0])
bpy.context.view_layer.update(); keep=[]
for o in list(s.objects):
    if o.type!='MESH': continue
    if re.match(r'(.*?_\d+(_[A-Z](?=_))?)',o.name).group(1)==NAME: keep.append(o)
for o in keep: o.data=o.data.copy(); m=o.matrix_world.copy(); o.parent=None; o.matrix_world=m
for o in list(s.objects):
    if o not in keep: bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.object.select_all(action='SELECT'); bpy.context.view_layer.objects.active=keep[0]; bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
wall=[o for o in keep if 'Masked' not in o.data.materials[0].name]; iron=[o for o in keep if o not in wall]
def join(L,n):
    if not L: return None
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in L]; bpy.context.view_layer.objects.active=L[0]
    if len(L)>1: bpy.ops.object.join()
    o=bpy.context.view_layer.objects.active; o.name=n; return o
W=join(wall,'b_'+ID); I=join(iron,'i_'+ID)
co=np.array([v.co for v in W.data.vertices]); lo,hi=co.min(0),co.max(0); 
off=Vector((-(lo[0]+hi[0])/2,-lo[1] if True else 0,-max(lo[2],-.05)))
for o in(W,I):
    if o: o.data.transform(__import__('mathutils').Matrix.Translation(off)); o.data.update()
if ID=='shop': # горните етажи стъпват върху витрината на магазина
    for o in(W,I):
        if not o: continue
        bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,4.35),plane_no=(0,0,1),clear_inner=True); bmesh.ops.translate(bm,verts=bm.verts,vec=(0,0,5.82-4.35)); bm.to_mesh(o.data); bm.free()
co=np.array([v.co for v in W.data.vertices]); lo,hi=co.min(0),co.max(0); X=hi[0]; Hh=hi[2]
# --- уникални UV: проекция по оси, фасадата получава повече пиксели
me=W.data; bm=bmesh.new(); bm.from_mesh(me)
bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.normal.z<-.9 and f.calc_center_median().z<.6],context='FACES'); bm.to_mesh(me); bm.free()
[me.uv_layers.remove(me.uv_layers[n]) for n in [l.name for l in me.uv_layers][1:]]; me.uv_layers.active=me.uv_layers[0]; old=me.uv_layers[0].name; nu=me.uv_layers.new(name='AT'); 
tall=Hh>30
for p in me.polygons:
    n=p.normal; a=max(range(3),key=lambda i:abs(n[i])); c=p.center
    k=(1. if n.y<0 else .28) if a==1 else (.5 if a==0 else (.30 if c.z>Hh*.5 and p.area>6 else .7))
    if tall and a==0: k=.72
    if tall and a==1 and n.y>0: k=.45
    if a==0 and abs(c.x)<X-1.5: k=.9
    for l in p.loop_indices:
        q=me.vertices[me.loops[l].vertex_index].co; nu.data[l].uv=((q.x,q.z) if a==1 else (q.y+200*(1 if n.x>0 else 2),q.z) if a==0 else (q.x+700,q.y)); nu.data[l].uv=[v*k*.01 for v in nu.data[l].uv]
me.uv_layers.active=nu; bpy.ops.object.select_all(action='DESELECT'); W.select_set(True); bpy.context.view_layer.objects.active=W
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); s.tool_settings.use_uv_select_sync=True; bpy.ops.uv.pack_islands(margin=2.2/RES,margin_method='ADD',rotate=True,scale=True); bpy.ops.object.mode_set(mode='OBJECT')
# --- материали
img=bpy.data.images.new('AT',RES,RES,float_buffer=True); img.colorspace_settings.name='Non-Color'
warm=[(1,.52,.20),(1,.62,.30),(1,.74,.45),(1,.44,.14)]
for i,m in enumerate(me.materials):
    N=m.node_tree.nodes;L=m.node_tree.links; P=[n for n in N if n.type=='BSDF_PRINCIPLED'][0]
    src=P.inputs['Base Color'].links; base=src[0].from_socket if src else None; rs=P.inputs['Roughness'].links; rough=rs[0].from_socket if rs else None
    out=[n for n in N if n.type=='OUTPUT_MATERIAL'][0]
    def math_(op,a,b=None,c=None,cl=False):
        n=N.new('ShaderNodeMath'); n.operation=op; n.use_clamp=cl
        for j,v in enumerate((a,b,c)):
            if v is None: continue
            if isinstance(v,(int,float)): n.inputs[j].default_value=v
            else: L.new(v,n.inputs[j])
        return n.outputs[0]
    def mix(f,a,b,mode='MIX'):
        n=N.new('ShaderNodeMix'); n.data_type='RGBA'; n.blend_type=mode
        for j,v in((0,f),(6,a),(7,b)):
            if isinstance(v,(int,float)): n.inputs[j].default_value=v
            elif isinstance(v,tuple): n.inputs[j].default_value=(*v,1)
            else: L.new(v,n.inputs[j])
        return n.outputs[2]
    geo=N.new('ShaderNodeNewGeometry'); sp=N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'],sp.inputs[0]); sn=N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'],sn.inputs[0]); x,y,z=sp.outputs
    base=base or mix(0,(.4,.38,.36),(0,0,0)); b2=mix(1.,base,(GAIN,GAIN,GAIN),'MULTIPLY')
    nz=N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=1.1; nz.inputs['Detail'].default_value=6; L.new(geo.outputs['Position'],nz.inputs['Vector'])
    snow=math_('MULTIPLY',math_('SUBTRACT',sn.outputs[2],.45,cl=True),6,cl=True); snow=math_('MULTIPLY',snow,math_('MULTIPLY_ADD',nz.outputs[0],5,-1.3,cl=True),cl=True)
    col=mix(snow,b2,(.80,.84,.92)); D=N.new('ShaderNodeBsdfDiffuse'); L.new(col,D.inputs[0]); final=D.outputs[0]
    if rough:
        win=math_('LESS_THAN',rough,.42); win=math_('MULTIPLY',win,math_('LESS_THAN',math_('ABSOLUTE',sn.outputs[2]),.3))
        cx=math_('FLOOR',math_('DIVIDE',math_('ADD',x,math_('MULTIPLY',y,.31)),1.65)); cz=math_('FLOOR',math_('DIVIDE',z,3.25)); cb=N.new('ShaderNodeCombineXYZ'); L.new(cx,cb.inputs[0]);L.new(cz,cb.inputs[1]);cb.inputs[2].default_value=SEED
        wn=N.new('ShaderNodeTexWhiteNoise'); L.new(cb.outputs[0],wn.inputs['Vector']); r=wn.outputs['Value']; wc=N.new('ShaderNodeSeparateColor'); L.new(wn.outputs['Color'],wc.inputs[0])
        ground=math_('LESS_THAN',z,4.3); lit=math_('GREATER_THAN',math_('ADD',r,math_('MULTIPLY',ground,.45)),.47 if not tall else .52)
        lum=N.new('ShaderNodeRGBToBW'); L.new(base,lum.inputs[0]); n2=N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=2.3; n2.inputs['Detail'].default_value=3; L.new(geo.outputs['Position'],n2.inputs['Vector'])
        st=math_('MULTIPLY',math_('MULTIPLY_ADD',lum.outputs[0],3.0,.16),math_('MULTIPLY_ADD',wc.outputs[1],1.3,.45)); st=math_('MULTIPLY',st,math_('MULTIPLY_ADD',n2.outputs[0],3.2,-.75,cl=False)); st=math_('MULTIPLY',st,math_('MULTIPLY_ADD',ground,.7,1.0)); st=math_('MAXIMUM',st,.05)
        wcol=mix(wc.outputs[2],(1,.36,.08),(1,.62,.27)); E=N.new('ShaderNodeEmission'); L.new(wcol,E.inputs[0]); L.new(math_('MULTIPLY',st,1.35),E.inputs[1])
        dark=N.new('ShaderNodeBsdfDiffuse'); L.new(mix(.75,base,(.02,.03,.05)),dark.inputs[0]); de=N.new('ShaderNodeEmission'); de.inputs[0].default_value=(.10,.16,.30,1); de.inputs[1].default_value=.12; ad=N.new('ShaderNodeAddShader'); L.new(dark.outputs[0],ad.inputs[0]);L.new(de.outputs[0],ad.inputs[1])
        a=N.new('ShaderNodeMixShader'); L.new(lit,a.inputs[0]); L.new(ad.outputs[0],a.inputs[1]); L.new(E.outputs[0],a.inputs[2]); f=N.new('ShaderNodeMixShader'); L.new(win,f.inputs[0]); L.new(D.outputs[0],f.inputs[1]); L.new(a.outputs[0],f.inputs[2]); final=f.outputs[0]
    L.new(final,out.inputs['Surface']); t=N.new('ShaderNodeTexImage'); t.image=img; t.select=True; N.active=t
    for n in N:
        if n!=t: n.select=False
# --- среда: каньонът на улицата
def simple(n,c,e=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; N=m.node_tree.nodes; N.clear(); o=N.new('ShaderNodeOutputMaterial'); d=N.new('ShaderNodeEmission' if e else 'ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(*c,1)
    if e: d.inputs[1].default_value=e
    m.node_tree.links.new(d.outputs[0],o.inputs[0]); return m
def quad(v,m):
    q=bpy.data.meshes.new('q'); q.from_pydata(v,[],[(0,1,2,3)]); q.materials.append(m); o=bpy.data.objects.new('q',q); s.collection.objects.link(o); return o
quad([(-90,-60,-.02),(90,-60,-.02),(90,60,-.02),(-90,60,-.02)],simple('gr',(.30,.30,.33)))
op=quad([(-60,-19.5,0),(60,-19.5,0),(60,-19.5,20),(-60,-19.5,20)],simple('op',(1,.55,.28),.045))
def strip(a,b,r,c,e):
    a,b=Vector(a),Vector(b); d=(b-a).normalized(); u=d.orthogonal().normalized(); w=d.cross(u); v=[]
    for p in(a,b): v+=[p+u*r,p+w*r,p-u*r,p-w*r]
    q=bpy.data.meshes.new('s'); q.from_pydata([tuple(x) for x in v],[],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]); q.materials.append(simple('st',c,e)); o=bpy.data.objects.new('s',q); s.collection.objects.link(o); return o
def light(k,p,t,w,col,**a):
    l=bpy.data.lights.new('l',k); l.energy=w; l.color=col; [setattr(l,q,v) for q,v in a.items()]; o=bpy.data.objects.new('l',l); s.collection.objects.link(o); o.location=p; o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
n=max(1,round(2*X/9)); 
for i in range(n):
    x=-X+(i+.5)*2*X/n; light('SPOT',(x,-4.4,5.3),(x,-1.2,0),1500,(1,.58,.28),spot_size=2.7,spot_blend=.8,shadow_soft_size=.18)
    light('SPOT',(x,-1.6,.4),(x,.6,12),900 if not tall else 2600,(1,.66,.38),spot_size=1.0,spot_blend=1.,shadow_soft_size=.2)
for sx in(-1,1): light('SPOT',(sx*(X+4.5),6,.5),(sx*X,8,12),900,(1,.55,.3),spot_size=1.5,spot_blend=1.)
light('SUN',(0,0,50),(12,18,0),.10,(.45,.62,1),angle=.3)
GC=(1,.62,.28) if GAR=='w' else (1,.05,.04); LN=[]
def garland(a,b,e=34): strip(a,b,.022,GC,e); LN.append([[round(v,2) for v in a],[round(v,2) for v in b],0 if GAR=='w' else 1])
zt=Hh-.45 if not tall else None
if ID=='shop': garland((-4.9,-.45,10.2),(4.9,-.45,10.2)); garland((-4.9,-.45,14.4),(4.9,-.45,14.4)); garland((-4.9,-.75,Hh-.5),(4.9,-.75,Hh-.5)); light('AREA',(0,-.7,5.6),(0,.4,9),70,(1,.03,.04),shape='RECTANGLE',size=8,size_y=.3)
elif not tall:
    garland((-X+.2,-.65,4.55),(X-.2,-.65,4.55)); garland((-X+.1,-.6,zt),(X-.1,-.6,zt))
    if SEED%3==0:
        for sx in(-1,1): garland((sx*(X-.15),-.35,4.6),(sx*(X-.15),-.35,zt))
else:
    garland((-X+.3,-.5,6.2),(X-.3,-.5,6.2))
    for f in((.36,.985) if ID=='tow' else (.42,.93)): 
        light('AREA',(0,-1.5,Hh*f-6),(0,1.5,Hh*f+3),900,(1,.12,.08) if GAR=='r' else (1,.7,.4),shape='RECTANGLE',size=2*X*.8,size_y=.5)
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.20,.30,.62,1); w.node_tree.nodes['Background'].inputs[1].default_value=.20
s.render.engine='CYCLES'; c=s.cycles; c.samples=SPP; c.use_denoising=False; c.max_bounces=3; c.diffuse_bounces=3; c.sample_clamp_indirect=2; c.sample_clamp_direct=8; s.render.threads_mode='FIXED'; s.render.threads=TH
bpy.ops.object.select_all(action='DESELECT'); W.select_set(True); bpy.context.view_layer.objects.active=W
s.render.bake.use_pass_glossy=False; s.render.bake.margin=4; import time; t0=time.time(); bpy.ops.object.bake(type='COMBINED',margin=4); print('##bake',ID,round(time.time()-t0),'s faces',len(me.polygons),'X',X,'H',Hh)
a=np.empty(RES*RES*4,np.float32); img.pixels.foreach_get(a); np.save(f'{H}/mesh/lm_c_{ID}.npy',a.reshape(RES,RES,4)[::-1,:,:3].astype(np.float16))
# --- износ: само атласните UV
for o in list(s.objects):
    if o not in(W,I): bpy.data.objects.remove(o,do_unlink=True)
for l in [l.name for l in me.uv_layers if l.name!='AT']: me.uv_layers.remove(me.uv_layers[l])
W.data.materials.clear(); W.data.materials.append(simple('m_'+ID,(1,1,1)))
if I: I.data.materials.clear(); I.data.materials.append(simple('iron',(1,1,1)))
bpy.ops.wm.save_as_mainfile(filepath=f'{H}/city/{ID}.blend'); json.dump(dict(w=2*float(X),h=float(Hh),d=float(hi[1]),lines=LN),open(f'{H}/city/{ID}.json','w'),default=float)
