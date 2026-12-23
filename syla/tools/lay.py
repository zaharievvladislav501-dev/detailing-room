# Дреха, хвърлена на плота: платът тръгва леко свит от плоския си вид и под тежестта прави истински гънки.
import bpy,numpy as np,os,sys,math
H=os.path.dirname(os.path.abspath(__file__)); A=np.load(H+'/mesh/garments.npz'); out={}
def noise(p,f,seed):
    r=np.random.default_rng(seed); o=0
    for i in range(7): k=r.normal(size=2)*f; o=o+np.sin(p@k+r.random()*6.28)
    return o/3
for n,seed in(('tee',3),('sweat',5),('jacket',8),('track',11)):
    v,t,uv=A[f'{n}_f_v'],A[f'{n}_f_t'],A[f'{n}_f_uv']; bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene
    cy=(v[:,1].min()+v[:,1].max())/2; flat=np.c_[v[:,0],v[:,1]-cy,np.full(len(v),.03)]; p=flat[:,:2]
    q=p.copy(); a=.035
    q[:,0]=p[:,0]*(1-a)+  .010*noise(p,7,seed)+  .0035*noise(p,18,seed+1); q[:,1]=p[:,1]*(1-a*.8)+  .010*noise(p,7,seed+2)+  .0035*noise(p,18,seed+3)
    th=.07*noise(p,3.2,seed+7); c,s_=np.cos(th),np.sin(th); q=np.c_[q[:,0]*c-q[:,1]*s_,q[:,0]*s_+q[:,1]*c]
    if n in('tee','jacket'): # единият ръкав се подгъва навътре
        w=np.clip((p[:,0]-.27)/.18,0,1); q[:,0]-=.10*w; q[:,1]-=.13*w; w2=np.clip((-p[:,0]-.27)/.18,0,1); q[:,1]-=.06*w2
    else: w=np.clip((-p[:,1]-.05)/.4,0,1); q[:,0]+=w*.07*np.sign(p[:,0]+.001)*-.6+.05*w*np.sin(p[:,1]*9)
    z=.035+.016*noise(p,10,seed+4)+.007*noise(p,24,seed+5)
    me=bpy.data.meshes.new(n); me.from_pydata(flat.tolist(),[],t[:,::-1].tolist() if False else t.tolist()); o=bpy.data.objects.new(n,me); s.collection.objects.link(o)
    o.shape_key_add(name='Basis'); k=o.shape_key_add(name='c'); k.data.foreach_set('co',np.c_[q,z].astype(np.float32).ravel()); k.value=1
    m=o.modifiers.new('Cloth','CLOTH'); S=m.settings; S.quality=8; S.mass=.35; S.tension_stiffness=26; S.compression_stiffness=26; S.shear_stiffness=12; S.bending_stiffness=.9 if n!='tee' else .6; S.tension_damping=14; S.compression_damping=14; S.bending_damping=1.; S.air_damping=3; S.rest_shape_key=o.data.shape_keys.key_blocks['Basis']
    C=m.collision_settings; C.use_collision=True; C.distance_min=.006; C.collision_quality=4; C.use_self_collision=True; C.self_distance_min=.005
    g=bpy.data.meshes.new('g'); g.from_pydata([(-3,-3,0),(3,-3,0),(3,3,0),(-3,3,0)],[],[(0,1,2,3)]); go=bpy.data.objects.new('g',g); s.collection.objects.link(go); go.modifiers.new('c','COLLISION'); go.collision.thickness_outer=.006; go.collision.cloth_friction=30
    s.frame_start=1; s.frame_end=46; m.point_cache.frame_end=46
    for f in range(1,47): s.frame_set(f); bpy.context.view_layer.update()
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); r=np.empty(len(v)*3,np.float32); e.data.vertices.foreach_get('co',r); r=r.reshape(-1,3); print('##',n,len(v),len(t),'z',r[:,2].min(),np.percentile(r[:,2],[50,95,100]),'span',np.ptp(r,axis=0),'was',np.ptp(flat,axis=0))
    import collections; E=np.unique(np.sort(np.vstack([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1),axis=0); cnt=collections.Counter(map(tuple,np.sort(np.vstack([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1).tolist())); Bd=np.array([e for e,k_ in cnt.items() if k_==1])
    def lap(d,E_,it,lam):
        for _ in range(it):
            u=np.zeros_like(d); c_=np.zeros(len(d)); np.add.at(u,E_[:,0],d[E_[:,1]]); np.add.at(u,E_[:,1],d[E_[:,0]]); np.add.at(c_,E_[:,0],1); np.add.at(c_,E_[:,1],1); ok=c_>0; d[ok]+=lam*(u[ok]/c_[ok,None]-d[ok])
        return d
    d=(r-flat).astype(float); on=np.zeros(len(d),bool); on[Bd.ravel()]=1; e_=lap(d.copy(),Bd,26,.5); d[on]=e_[on]; d=lap(d,E,1,.5); r=(flat+d).astype(np.float32); r[:,2]=np.maximum(r[:,2],.006)
    # засенчване в гънките: колко под околните точки е всяка точка
    from mathutils.kdtree import KDTree
    kd=KDTree(len(r)); [kd.insert(x,i) for i,x in enumerate(r)]; kd.balance(); ao=np.array([np.mean([r[i,2] for _,i,_ in kd.find_range((*x[:2],x[2]),.07)])-x[2] for x in r]); 
    out[n+'_flat']=np.c_[flat[:,:2],v[:,2]*.35+.02]; out[n+'_lay']=r; out[n+'_t']=t; out[n+'_uv']=uv; out[n+'_ao']=np.clip(1-ao*34,.35,1.15)
np.savez(H+'/mesh/lay.npz',**out)
