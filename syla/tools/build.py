import bpy,bmesh,math,json,sys,numpy as np,random
from mathutils import Vector,Matrix
import os; HERE=os.path.dirname(os.path.abspath(__file__)); args=sys.argv[1:]; MODE=args[0]
random.seed(24)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
bpy.ops.preferences.addon_enable(module='cycles')
RED=(.19,.006,.010); BONE=(.74,.61,.42)
MAT={ # name: rgb(linear, multiplies 2*tex), tex, tile metres, emission strength (bake)
 'floor':((.075,.066,.066),'floor',4),'wallL':((.115,.105,.105),'concrete',3.2),'wallR':((.17,.010,.014),'plaster',3),'ceil':((.018,.016,.017),'plaster',4),
 'panelBone':((.42,.36,.28),'plaster',2.4),'panelRed':((.23,.010,.016),'plaster',2.4),'booth':((.36,.32,.28),'concrete',3.2),
 'black':((.016,.015,.016),None,1),'steel':((.10,.097,.10),None,1),'curtain':((.20,.008,.014),None,1),'leather':((.028,.022,.022),'plaster',.8),
 'counter':((.20,.009,.013),'plaster',2),'top':((.05,.046,.046),'floor',2),'white':((.72,.66,.56),None,1),'ribbon':((.45,.012,.018),None,1),'kraft':((.02,.018,.018),None,1),
 'brick':((.085,.072,.075),'brick',2),'paving':((.20,.19,.20),'floor',3),'road':((.085,.085,.095),'asphalt',6),'snow':((.75,.77,.82),None,1),'facadeB':((.10,.095,.10),'concrete',3.2),
 'dBone':((.80,.66,.45),'D',0),'dRed':((.50,.010,.018),'D',0),'dBlack':((.012,.010,.011),'D',0),
 'eLed':((1,.82,.60),'E',42),'eRed':((1,.02,.03),'E',22),'eLamp':((1,.62,.30),'E',120),'eScreen':((.8,.35,.3),'E',2.5),'eBox':((.55,.5,.48),'E',2.2),'eWin':((1,.6,.3),'E',2.5)}
mats={}
def mat(n):
    if n in mats: return mats[n]
    rgb,tex,k=MAT[n]; m=bpy.data.materials.new(n); m.use_nodes=True; N=m.node_tree.nodes; L=m.node_tree.links; N.clear(); o=N.new('ShaderNodeOutputMaterial')
    if tex=='E':
        e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(*rgb,1); e.inputs[1].default_value=k; L.new(e.outputs[0],o.inputs[0])
    else:
        d=N.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(*rgb,1)
        if tex=='D':
            t=N.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(HERE+'/tex/decals.png',check_existing=True); tr=N.new('ShaderNodeBsdfTransparent'); mx=N.new('ShaderNodeMixShader'); L.new(t.outputs[1],mx.inputs[0]); L.new(tr.outputs[0],mx.inputs[1]); L.new(d.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],o.inputs[0])
        else:
            if tex:
                t=N.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(HERE+'/tex/'+tex+'.png',check_existing=True); t.image.colorspace_settings.name='Non-Color'; u=N.new('ShaderNodeUVMap');u.uv_map='UVMap';L.new(u.outputs[0],t.inputs[0]); mu=N.new('ShaderNodeMix');mu.data_type='RGBA';mu.blend_type='MULTIPLY';mu.inputs[0].default_value=1
                L.new(t.outputs[0],mu.inputs[6]);mu.inputs[7].default_value=(*[2*c for c in rgb],1);L.new(mu.outputs[2],d.inputs[0])
            L.new(d.outputs[0],o.inputs[0])
    b=N.new('ShaderNodeTexImage'); b.name='BAKE'
    mats[n]=m; return m
G={}
def reg(ob,g): G.setdefault(g,[]).append(ob); return ob
def obj(name,v,f,m,g,uv=None,smooth=False):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(map(float,x)) for x in v],[],[tuple(map(int,x)) for x in f]); me.update(); o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); me.materials.append(mat(m) if isinstance(m,str) else m)
    u=me.uv_layers.new(name='UVMap')
    if uv is not None:
        for l in me.loops: u.data[l.index].uv=uv[l.vertex_index]
    else: boxuv(o,m)
    if smooth: me.shade_smooth()
    if g: reg(o,g)
    return o
def boxuv(o,m):
    me=o.data; t=MAT[m][2] if MAT[m][1] not in('E','D') else 1; u=me.uv_layers['UVMap']; W=o.matrix_world
    for p in me.polygons:
        n=p.normal; a=max(range(3),key=lambda i:abs(n[i]))
        for l in p.loop_indices:
            c=me.vertices[me.loops[l].vertex_index].co; u.data[l].uv=((c.y/t,c.z/t) if a==0 else (c.x/t,c.z/t) if a==1 else (c.x/t,c.y/t))
def box(x0,x1,y0,y1,z0,z1,m,g,bev=0,rot=None):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); 
    for v in bm.verts: v.co=Vector((x0+(v.co.x+.5)*(x1-x0),y0+(v.co.y+.5)*(y1-y0),z0+(v.co.z+.5)*(z1-z0)))
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=2,affect='EDGES',profile=.7)
    if rot: c=Vector(((x0+x1)/2,(y0+y1)/2,z0)); bmesh.ops.rotate(bm,verts=bm.verts,cent=c,matrix=Matrix.Rotation(rot,3,'Z'))
    me=bpy.data.meshes.new('b'); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new('b',me); sc.collection.objects.link(o); me.materials.append(mat(m)); me.uv_layers.new(name='UVMap'); boxuv(o,m); return reg(o,g) if g else o
def tube(pts,r,m,g,n=8):
    pts=[Vector(p) for p in pts]; V=[];F=[]; prev=None
    for i,p in enumerate(pts):
        d=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized(); a=prev-d*prev.dot(d) if prev else d.orthogonal(); a.normalize(); prev=a; b=d.cross(a)
        V+=[p+(a*math.cos(2*math.pi*k/n)+b*math.sin(2*math.pi*k/n))*r for k in range(n)]
    for i in range(len(pts)-1):
        for k in range(n): F.append((i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k))
    F.append(tuple(range(n))[::-1]); F.append(tuple(range(len(V)-n,len(V)))); return obj('t',V,F,m,g,smooth=len(pts)>2)
def cyl(x,y,z0,z1,r,m,g,n=20): return tube([(x,y,z0),(x,y,z1)],r,m,g,n)
D=json.load(open(HERE+'/mesh/decals.json'))
def decal(k,c,right,up,w,m,g,rot=0):
    x,y,uw,uh,asp=D[k]; r=Vector(right);u=Vector(up); R_=r*math.cos(rot)+u*math.sin(rot); U_=u*math.cos(rot)-r*math.sin(rot); c=Vector(c); h=w/asp
    v=[c-R_*w/2-U_*h/2,c+R_*w/2-U_*h/2,c+R_*w/2+U_*h/2,c-R_*w/2+U_*h/2]
    return obj('d',v,[(0,1,2,3)],m,g,uv=[(x,y),(x+uw,y),(x+uw,y+uh),(x,y+uh)])
def grid(fn,nu,nv,m,g):
    V=[fn(i/nu,j/nv) for j in range(nv+1) for i in range(nu+1)]; F=[(j*(nu+1)+i,j*(nu+1)+i+1,(j+1)*(nu+1)+i+1,(j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)]; return obj('g',V,F,m,g,smooth=True)
X,LEN,H=4.,22.,3.8
# ---------------- shell
box(-X,X,0,LEN,-.1,0,'floor','shell'); box(-X,X,0,LEN,H,H+.1,'ceil','shell')
box(-X-.2,-X,0,LEN,0,H,'wallL','shell')
BY0,BY1=15.45,16.95 ; CY0,CY1=17.85,19.05; BH=2.45
for y0,y1,z0,z1 in((0,BY0,0,H),(BY1,CY0,0,H),(CY1,LEN,0,H),(BY0,BY1,BH,H),(CY0,CY1,BH,H)): box(X,X+.15,y0,y1,z0,z1,'wallR','shell')
box(-X,X,LEN,LEN+.2,0,H,'wallL','shell')
# partitions behind the rails
box(-3.72,-3.62,3.7,7.7,.12,2.75,'panelBone','shell'); box(3.62,3.72,8.4,12.4,.12,2.75,'panelRed','shell')
for s,y0,y1 in((-1,3.7,7.7),(1,8.4,12.4)):
    for y in(y0-.03,y1+.03): box(s*3.67-.08,s*3.67+.08,y-.03,y+.03,0,2.82,'black','fix')
    box(s*3.67-.08,s*3.67+.08,y0,y1,2.75,2.82,'black','fix'); box(s*3.67-.08,s*3.67+.08,y0,y1,.05,.12,'black','fix')
L=((0,1,0),(0,0,1)); Rr=((0,-1,0),(0,0,1)); Bk=((1,0,0),(0,0,1)); e=.006
xl,xr=-X+e,X-e
dc=[('spray',(-3.62+e,5.7,1.55),L,3.7,'dBlack',.05),('spray',(3.62-e,10.4,1.62),Rr,3.7,'dBone',-.04),
 ('spray',(xl,1.9,2.2),L,3.0,'dRed',.28),('syla',(xl,2.0,.7),L,1.6,'dBone',-.35),('sign',(xl,1.3,3.25),L,1.5,'dBone',.1),
 ('spray',(xl,9.7,2.0),L,3.6,'dBone',-.16),('syla',(xl,9.3,3.2),L,2.1,'dRed',.12),('syla',(xl,9.9,.65),L,1.7,'dRed',math.pi),('logo',(xl,11.55,1.6),L,.95,'dRed',.08),
 ('spray',(xl,12.75,2.8),L,2.3,'dBone',.22),('spray',(xl,17.55,2.75),L,2.4,'dRed',-.2),('syla',(xl,15.,3.35),L,1.8,'dBone',math.pi),('spray',(xl,12.7,1.0),L,1.8,'dRed',1.45),('syla',(xl,17.5,1.0),L,1.7,'dBone',-1.4),
 ('spray',(xl,20.2,1.9),L,3.3,'dBone',.3),('syla',(xl,20.1,.8),L,2.0,'dRed',-.12),('syla',(xl,19.6,3.2),L,1.7,'dRed',math.pi+.2),
 ('spray',(xr,2.1,2.5),Rr,3.2,'dBone',.2),('syla',(xr,1.7,1.1),Rr,2.0,'dBlack',-.3),('syla',(xr,5.9,3.35),Rr,2.5,'dBlack',.06),('spray',(xr,6.7,.95),Rr,2.6,'dBone',-.12),('spray',(xr,4.1,1.4),Rr,2.0,'dBlack',1.35),
 ('spray',(xr,14.,2.1),Rr,2.7,'dBone',.35),('syla',(xr,13.9,.8),Rr,1.8,'dBlack',-.25),('syla',(xr,14.2,3.35),Rr,1.9,'dBlack',math.pi),('syla',(xr,17.4,3.1),Rr,2.6,'dBone',-.06),('syla',(xr,17.4,1.2),Rr,1.6,'dBlack',1.57),
 ('spray',(xr,20.6,2.0),Rr,2.8,'dBone',-.3),('syla',(xr,20.6,.8),Rr,1.9,'dBlack',.2),
 ('spray',(-2.75,LEN-e,1.9),Bk,2.4,'dRed',.5),('spray',(2.75,LEN-e,1.9),Bk,2.4,'dRed',-.45),('syla',(-2.7,LEN-e,3.25),Bk,2.0,'dBone',-.08),('syla',(2.75,LEN-e,3.2),Bk,1.9,'dBone',math.pi-.1),('syla',(-2.6,LEN-e,.7),Bk,1.9,'dBone',.1),('syla',(2.6,LEN-e,.7),Bk,1.9,'dBone',-.1)]
for k,c,(r,u),w,m,ro in dc: decal(k,c,r,u,w,m,'decal',ro)
decal('T-SHIRTS',(-3.62+e*2,4.75,2.52),*L,1.45,'dRed','decal'); decal('PANTS',(3.62-e*2,11.45,2.52),*Rr,1.1,'dBone','decal')
# ---------------- ceiling
for y in(3.9,8.3,12.7,17.1): box(-X,X,y-.09,y+.09,H-.28,H,'black','fix')
for s in(-1,1):
    tube([(s*2.75,.3,3.42),(s*2.75,LEN-.3,3.42)],.17,'steel','fix',16)
    for y in range(2,22,3): tube([(s*2.75,y-.03,3.42),(s*2.75,y+.03,3.42)],.185,'black','fix',16)
def loop(cx,cy,w,l,z):
    a=.05
    for x0,x1,y0,y1 in((cx-w/2,cx+w/2,cy-l/2,cy-l/2+a),(cx-w/2,cx+w/2,cy+l/2-a,cy+l/2),(cx-w/2,cx-w/2+a,cy-l/2,cy+l/2),(cx+w/2-a,cx+w/2,cy-l/2,cy+l/2)):
        box(x0,x1,y0,y1,z,z+.035,'black','fix'); box(x0+.006,x1-.006,y0+.006,y1-.006,z-.022,z,'eLed','emit')
    for x in(cx-w/2+.02,cx+w/2-.02):
        for y in(cy-l/2+.3,cy+l/2-.3): tube([(x,y,z),(x,y,H)],.006,'black','fix',5)
loop(0,5.7,2.9,3.6,3.1);loop(0,10.5,2.9,3.6,3.1);loop(0,15.4,2.9,3.6,3.1)
LI=[]
def spot(p,t,w,ang=52,col=(1,.86,.70),r=.05,head=True,blend=.7):
    l=bpy.data.lights.new('s','SPOT'); l.energy=w; l.spot_size=math.radians(ang); l.spot_blend=blend; l.color=col; l.shadow_soft_size=r; o=bpy.data.objects.new('s',l); sc.collection.objects.link(o); d=(Vector(t)-Vector(p)); o.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); o.location=Vector(p); LI.append(o)
    if head: d.normalize(); q=Vector(p); tube([q-d*.16,q-d*.02],.045,'black','fix',12); tube([q-d*.02,q-d*.018],.036,'eLed','emit',12); tube([q-d*.12,Vector((p[0],p[1],p[2]+.22))],.01,'black','fix',5)
for x in(-1.75,1.75): box(x-.02,x+.02,1,21,3.52,3.56,'black','fix')
for y in(4.7,5.7,6.7): spot((-1.75,y,3.3),(-3.5,y,1.35),190)
for y in(9.1,10.4,11.7): spot((1.75,y,3.3),(3.5,y,1.2),230)
for y in(13.6,16.4): spot((-1.75,y-.35,3.3),(-3.3,y,1.1),230,46); spot((-1.75,y+.35,3.3),(-3.3,y,1.4),150,46)
spot((-.7,18.,3.3),(-.3,19.3,1),150,60); spot((.9,18.,3.3),(.5,19.3,1),150,60)
for y in(1.6,): spot((1.75,y,3.3),(3.9,y+.4,1.6),110); spot((-1.75,y,3.3),(-3.9,y+.3,1.6),110)
spot((-1.75,9.6,3.3),(-3.9,9.7,1.7),130,62); spot((1.75,6.2,3.3),(3.9,5.7,1.6),70,62); spot((1.75,14,3.3),(3.9,14,1.7),110,58); spot((1.75,20.4,3.3),(3.9,20.6,1.6),110,58); spot((-1.75,20.2,3.3),(-3.9,20.2,1.6),110,58)
spot((1.5,18.3,3.3),(3.9,18.35,1.4),170,58); spot((1.5,16.3,3.3),(3.95,16.2,2.3),110,75); spot((1.75,14.9,3.3),(3.9,14.9,1.3),60,50)
# red floor wash lines
for s in(-1,1):
    for y0,y1 in(((3.75,7.65),) if s<0 else ((8.45,12.35),)): box(s*3.80-.02,s*3.80+.02,y0,y1,2.70,2.73,'eRed','emit')
box(-X+.0,-X+.03,12.9,17.1,.02,.05,'eRed','emit')
# ---------------- rails
def rail(s,yc,l,z=1.92):
    x=s*3.12; tube([(x,yc-l/2,z),(x,yc+l/2,z)],.016,'steel','fix',10)
    for y in(yc-l/2+.06,yc+l/2-.06): tube([(x,y,z),(x,y,H)],.012,'black','fix',8); tube([(x,y,z),(s*3.62,y,z)],.012,'black','fix',8)
rail(-1,5.7,3.3);rail(1,10.4,3.6)
for s,yc in((-1,5.7),(1,10.4)): box(s*3.37-.27,s*3.37+.27,yc-1.7,yc+1.7,0,.12,'black','fix',.01)
# ---------------- tracksuits stage
box(-X,-2.55,12.85,17.15,0,.12,'black','fix',.012); box(-2.56,-2.535,12.9,17.1,.03,.055,'eLed','emit')
for y in(14.45,15.55):
    box(-X,-3.9,y-.52,y+.52,.86,2.44,'black','fix',.01); o=obj('p',[(-3.895,y-.49,.89),(-3.895,y+.49,.89),(-3.895,y+.49,2.36),(-3.895,y-.49,2.36)],[(0,1,2,3)],'eBox',None,uv=[(0,0),(1,0),(1,1),(0,1)]); o.name='poster%d'%(1 if y<15 else 2); reg(o,'poster')
decal('TRACKSUITS',(xl,15.,2.75),*L,1.9,'dBone','decal')
for y in(13.6,16.4):
    cyl(-3.42,y,.12,1.86,.013,'steel','fix',8); cyl(-3.42,y,.12,.135,.17,'steel','fix',24)
# ---------------- lounge, TV
box(3.88,4,4.6,7.0,1.35,2.75,'black','fix',.015); o=obj('tv',[(3.875,6.95,1.40),(3.875,4.65,1.40),(3.875,4.65,2.70),(3.875,6.95,2.70)],[(0,1,2,3)],'eScreen',None,uv=[(0,0),(1,0),(1,1),(0,1)]); reg(o,'poster')
box(3.0,3.75,4.7,6.9,.16,.42,'leather','fix',.05); box(3.62,3.9,4.7,6.9,.30,.82,'leather','fix',.06)
for y in(4.85,6.75):
    for x in(3.1,3.7): cyl(x,y,0,.17,.018,'steel','fix',8)
box(3.05,3.5,4.95,5.35,.42,.56,'panelRed','fix',.06,.25)
# speakers
for y in(3.6,): 
    box(3.45,3.9,y-.22,y+.22,0,1.15,'black','fix',.02); 
    for z,r in((.32,.17),(.72,.15),(1.0,.06)): tube([(3.45,y,z),(3.435,y,z)],r,'steel','fix',28); tube([(3.436,y,z),(3.43,y,z)],r*.8,'black','fix',28)
# ---------------- counter
box(-1.9,1.9,18.95,19.75,0,.96,'counter','fix',.01); box(-1.98,1.98,18.88,19.82,.96,1.02,'top','fix',.008)
for i in range(49): box(-1.88+i*.0767,-1.85+i*.0767,18.925,18.95,.1,.94,'counter','fix')
box(-1.9,1.9,18.90,18.945,0,.09,'black','fix'); box(-1.88,1.88,18.90,18.915,.925,.945,'eLed','emit')
decal('syla',(0,18.92,.52),*Bk,2.5,'dBone','decalfix')
# till
box(1.05,1.55,19.25,19.65,1.02,1.13,'black','fix',.012); cyl(1.3,19.5,1.13,1.32,.02,'steel','fix',12)
def quad4(cx,cy,cz,w,h,tilt): # faces -y, leaning back
    u=Vector((0,math.sin(tilt),math.cos(tilt))); r=Vector((1,0,0)); c=Vector((cx,cy,cz)); return [c-r*w/2-u*h/2,c+r*w/2-u*h/2,c+r*w/2+u*h/2,c-r*w/2+u*h/2],u.cross(r)
q,n=quad4(1.3,19.36,1.40,.46,.31,.28); n=Vector((0,-math.cos(.28),math.sin(.28)))
V=[p-n*.03 for p in q]+[p for p in q]; obj('till',V,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],'black','fix')
q2,_=quad4(1.3,19.36,1.40,.43,.28,.28); o=obj('screen',[p+n*.003 for p in q2],[(0,1,2,3)],'eScreen',None,uv=[(0,0),(1,0),(1,1),(0,1)]); reg(o,'poster')
box(.72,.82,19.18,19.34,1.02,1.045,'black','fix',.006); box(.735,.805,19.27,19.33,1.045,1.05,'white','fix')
# bags, bell
def bag(x,y,z,w,d,h,g='fix'):
    box(x-w/2,x+w/2,y-d/2,y+d/2,z,z+h,'kraft',g,.004)
    for yy in(y-d/2+.01,y+d/2-.01): tube([(x-w*.2,yy,z+h-.02),(x-w*.18,yy,z+h+.09),(x,yy,z+h+.13),(x+w*.18,yy,z+h+.09),(x+w*.2,yy,z+h-.02)],.005,'ribbon',g,6)
    decal('logo',(x,y-d/2-.003,z+h*.5),*Bk,w*.5,'dRed','decalfix')
bag(1.72,19.05,1.02,.24,.11,.30); bag(-1.62,19.55,1.02,.26,.12,.33)
cyl(-1.22,19.3,1.02,1.035,.11,'steel','fix',28); cyl(-1.22,19.3,1.03,1.10,.03,'steel','fix',12)
# back wall: shelves + neon backing
for s in(-1,1):
    for z in(.95,1.65,2.35):
        a,b=sorted((s*1.35,s*3.85)); box(a,b,LEN-.34,LEN,z,z+.035,'black','fix'); box(a,b,LEN-.05,LEN-.03,z-.02,z-.002,'eLed' if z>1 else 'eRed','emit')
        for i in range(5):
            x=s*(1.62+i*.5); k=random.random()
            if k<.45: h=random.uniform(.10,.17); box(x-.17,x+.17,LEN-.32,LEN-.08,z+.035,z+.035+h,random.choice(['black','panelRed','white']),'fix',.004); box(x-.15,x+.16,LEN-.31,LEN-.09,z+.035+h,z+.035+h*1.8,random.choice(['black','panelRed']),'fix',.004)
            elif k<.8: 
                for j in range(random.randint(3,5)): box(x-.17,x+.17,LEN-.32,LEN-.06,z+.037+j*.035,z+.068+j*.035,random.choice(['black','panelRed','black','leather']),'fix',.012)
            else: bag(x,LEN-.2,z+.035,.24,.12,.3)
box(-1.2,1.2,LEN-.06,LEN,1.35,3.45,'black','fix',.02)
LG=json.load(open(HERE+'/mesh/logo.json'))
def logo3d(cx,y,cz,h,name,ex):
    hh,ww=LG['size']; k=h/hh; cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'; cu.extrude=ex; cu.bevel_depth=.006 ; cu.bevel_resolution=1
    for g in LG['logo']:
        for r in g:
            s=cu.splines.new('POLY'); s.points.add(len(r)-1); s.use_cyclic_u=True
            for p,(a,b) in zip(s.points,r): p.co=((a-ww/2)*k,(hh/2-b)*k,0,1)
    t=bpy.data.objects.new(name,cu); sc.collection.objects.link(t); t.rotation_euler=(math.pi/2,0,0); t.location=(cx,y,cz); bpy.context.view_layer.update()
    me=bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.transform(t.matrix_world); bpy.data.objects.remove(t); o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); me.materials.clear(); me.materials.append(mat('eRed')); 
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name='UVMap'); return reg(o,'logo')
logo3d(0,LEN-.11,2.42,1.75,'logo_in',.02)
# ---------------- fitting booth + its mirrored twin behind the glass
M=6.25; Y0,Y1=15.1,17.3
def bx(a,b,*r): # box in both rooms
    box(a,b,*r); a2,b2=2*M-b,2*M-a; box(a2,b2,*r)
bx(X,M,Y0-.1,Y0,0,BH+.35,'booth','shell'); bx(X,M,Y1,Y1+.1,0,BH+.35,'booth','shell'); bx(X,M-.001,Y0,Y1,-.1,0,'floor','shell'); bx(X,M,Y0,Y1,BH+.25,BH+.35,'ceil','shell')
my0,my1=15.5,16.9
for y0,y1,z0,z1 in((Y0,my0,0,BH+.25),(my1,Y1,0,BH+.25),(my0,my1,0,.10),(my0,my1,2.38,BH+.25)): box(M-.02,M+.02,y0,y1,z0,z1,'booth','shell')
box(2*M-X,2*M-X+.1,Y0,Y1,0,BH+.25,'booth','shell')
for y0,y1,z0,z1 in((my0-.05,my0,.05,2.43),(my1,my1+.05,.05,2.43),(my0,my1,.05,.10),(my0,my1,2.38,2.43)): box(M-.05,M-.015,y0,y1,z0,z1,'black','fix')
for y in(my0-.075,my1+.05): box(M-.045,M-.03,y,y+.025,.1,2.38,'eLed','emit'); 
for y in(Y0+.02,Y1-.045): box(2*M-X-.3,2*M-X-.27,y,y+.025,.1,2.4,'eLed','emit')
decal('spray',(2*M-X-e,16.2,1.72),(0,1,0),(0,0,1),2.05,'dRed','decal',.12); decal('syla',(2*M-X-e,16.25,.6),(0,1,0),(0,0,1),1.3,'dBlack','decal',-.1)
decal('spray',(5.2,Y1-e,1.6),(1,0,0),(0,0,1),1.9,'dRed','decal',.3); decal('spray',(5.2,Y0+e,1.6),(-1,0,0),(0,0,1),1.9,'dBlack','decal',-.3); decal('spray',(2*M-5.2,Y1-e,1.6),(1,0,0),(0,0,1),1.9,'dRed','decal',.3); decal('spray',(2*M-5.2,Y0+e,1.6),(-1,0,0),(0,0,1),1.9,'dBlack','decal',-.3)
spot((5.3,16.2,BH+.2),(5.3,16.2,0),70,110,head=False,r=.2); spot((2*M-5.3,16.2,BH+.2),(2*M-4.7,16.2,.5),110,120,head=False,r=.2)
def curtain(y0,y1,x=X-.09,folds=7,amp=.05): 
    grid(lambda u,v:(x+amp*math.sin(u*folds*2*math.pi)+.012*math.sin(u*folds*4.3*math.pi+v*3),y0+(y1-y0)*u+.01*math.sin(v*5+u*20),.03+v*2.48),folds*12,8,'curtain','fix')
tube([(X-.09,15.0,2.53),(X-.09,17.3,2.53)],.014,'steel','fix'); tube([(X-.09,17.7,2.53),(X-.09,19.2,2.53)],.014,'steel','fix')
curtain(15.05,15.42,folds=5); curtain(17.0,17.35,folds=5); curtain(17.76,19.14,folds=11,amp=.045)
# ---------------- gifts near the tree (tree itself is added in the page)
for x,y,s,h,ro,a,b in((2.05,1.5,.42,.30,.3,'black','ribbon'),(2.6,.95,.34,.38,-.2,'panelRed','white'),(3.25,1.3,.5,.26,.1,'white','ribbon'),(2.35,2.55,.3,.22,.6,'panelRed','white'),(3.4,2.7,.36,.34,-.4,'black','ribbon'),(1.75,2.1,.24,.18,.9,'white','ribbon')):
    x-=5.75; y+=8.45
    box(x-s/2,x+s/2,y-s/2,y+s/2,0,h,a,'fix',.006,ro); box(x-.02,x+.02,y-s/2-.004,y+s/2+.004,0,h+.004,b,'fix',0,ro); box(x-s/2-.004,x+s/2+.004,y-.02,y+.02,0,h+.004,b,'fix',0,ro)
    for a_ in range(4):
        t=a_*math.pi/2+ro+.5; tube([(x,y,h),(x+.05*math.cos(t),y+.05*math.sin(t),h+.06),(x+.10*math.cos(t),y+.10*math.sin(t),h+.04),(x+.05*math.cos(t+.3),y+.05*math.sin(t+.3),h+.012),(x,y,h)],.009,b,'fix',5)
cyl(-3.0,10.4,0,.3,.05,'leather','fix',12); cyl(-3.0,10.4,0,.24,.24,'black','fix',28)
# floor mat + entrance
box(-1.0,1.0,.35,1.5,0,.012,'black','fix'); decal('logo',(0,.93,.016),(1,0,0),(0,1,0),.62,'dRed','decalfix')
# ---------------- facade
fz=5.6
def fb(x0,x1,z0,z1,m='facadeB',y0=-.25,y1=0,b=0): return box(x0,x1,y0,y1,z0,z1,m,'street',b)
fb(-5,-3.75,0,3.05); fb(3.75,5,0,3.05); fb(-1.45,-1.1,0,3.05,'black'); fb(1.1,1.45,0,3.05,'black'); fb(-3.75,-1.45,0,.45,'black'); fb(1.45,3.75,0,.45,'black'); fb(-3.75,-1.45,2.9,3.05,'black'); fb(1.45,3.75,2.9,3.05,'black'); fb(-1.1,1.1,2.72,3.05,'black')
fb(-5,5,3.05,fz,'facadeB'); fb(-5,5,fz,fz+.22,'black',-.42); fb(-5,5,fz+.22,12.6,'brick'); fb(-5.1,5.1,12.6,12.95,'facadeB',-.5); fb(-5.1,5.1,12.95,13.06,'snow',-.5); fb(-5,5,fz+.22,fz+.27,'snow',-.42)
fb(-1.25,1.25,3.22,5.45,'black',-.31,-.25,.01)
for x in(-3.4,0,3.4):
    for z in(6.6,9.6):
        fb(x-.62,x+.62,z,z+1.9,'black',-.29,-.25); box(x-.52,x+.52,-.31,-.29,z+.1,z+1.8,'eWin' if (x,z) in((-3.4,6.6),(3.4,9.6),(0,9.6)) else 'black','emit' if (x,z) in((-3.4,6.6),(3.4,9.6),(0,9.6)) else 'street'); fb(x-.02,x+.02,z,z+1.9,'black',-.33,-.25); fb(x-.6,x+.6,z+1.15,z+1.19,'black',-.33,-.25); fb(x-.75,x+.75,z-.12,z,'facadeB',-.42); fb(x-.75,x+.75,z,z+.05,'snow',-.42)
logo3d(0,-.40,4.34,1.95,'logo_out',.045)
F_=((1,0,0),(0,0,1)); decal('spray',(-3.1,-.256,4.25),*F_,3.0,'dBone','decalstreet',.06); decal('spray',(3.1,-.256,4.25),*F_,3.0,'dBone','decalstreet',-.06); decal('spray',(-4.4,-.256,1.6),*F_,2.3,'dRed','decalstreet',1.5); decal('spray',(4.4,-.256,1.6),*F_,2.3,'dRed','decalstreet',-1.5)
# window plinths
for s in(-1,1): box(s*2.6-.95,s*2.6+.95,.25,1.15,0,.5,'black','fix',.01)
for s in(-1,1): spot((s*2.6,-.0,2.95),(s*2.6,.85,1.4),120,75,head=False)
# ground
box(-40,40,-5,-.25,-.12,0,'paving','street'); box(-40,40,-5.15,-5,-.2,.01,'facadeB','street'); box(-40,40,-14,-5.15,-.3,-.14,'road','street'); box(-40,40,-19,-14,-.2,0,'paving','street')
rs=np.random.default_rng(2); ph=rs.random((6,3))*6.28
def bank(y,x0,x1,w,h):
    def f(u,v):
        x=x0+(x1-x0)*u; n=.55+.45*sum(math.sin(x*(.9+i*1.3)+ph[i,0])/(i+1.5) for i in range(5)); t=math.sin(math.pi*v); return(x,y+(v-.5)*w*(1+.25*math.sin(x*2.1+ph[5,1])),-.02+max(0,h*t*n))
    grid(f,int((x1-x0)*3),6,'snow','street')
bank(-4.6,-40,-2.6,.9,.30);bank(-4.6,2.6,40,.9,.30);bank(-14.6,-40,40,.9,.3);bank(-.55,-40,-5.2,.5,.16);bank(-.55,5.2,40,.5,.16);bank(-.42,1.5,4.9,.22,.07);bank(-.42,-4.9,-1.5,.22,.07)
for x in(-36,-24,-12.5,-6.6,6.6,12.5,24,36):
  for sy,dy in((-4.3,1),(-14.8,-1)):
    if abs(x)<7 and dy<0: continue
    cyl(x,sy,0,.5,.09,'black','street',10); cyl(x,sy,.5,4.6,.045,'black','street',8); tube([(x,sy,4.6),(x,sy-dy*.1,4.95),(x,sy-dy*.45,5.1),(x,sy-dy*.8,5.0)],.03,'black','street',6); cyl(x,sy-dy*.8,4.80,4.95,.12,'eLamp','emit',12); tube([(x,sy-dy*.8,4.94),(x,sy-dy*.8,5.06)],.17,'black','street',12)
    spot((x,sy-dy*.8,4.75),(x,sy-dy*.9,0),650,140,(1,.66,.36),.12,False,.9)
# ---- garments in place for shadows + export list
A=np.load(HERE+'/mesh/garments.npz')
def shell(n):
    o=[]
    for s in 'fb':
        v,t,uv=A[f'{n}_{s}_v'],A[f'{n}_{s}_t'],A[f'{n}_{s}_uv']; o.append((v,t,uv))
    return o
PL=[]
def place(n,x,y,z,yaw,**k): PL.append(dict(p=n,x=x,y=y,z=z,yaw=yaw,**k))
for i in range(4): place('tee',-3.12,4.65+i*.7,1.80,-math.pi/2,rail=1,i=i)
for i in range(6): place('track' if i%2 else 'sweat',3.12,8.95+i*.58,1.72,math.pi/2,rail=1,i=i)
place('tee',-3.36,13.6,1.93,-math.pi/2,set=1);place('sweat',-3.38,13.6,1.22,-math.pi/2,set=1);place('jacket',-3.36,16.4,1.95,-math.pi/2,set=2);place('track',-3.38,16.4,1.25,-math.pi/2,set=2)
place('tee',-2.6,.7,1.95,0,win=1);place('sweat',-2.6,.73,1.24+.33,0,win=1); PL[-2]['z']=2.28; place('jacket',2.6,.7,2.30,0,win=1);place('track',2.6,.73,1.60,0,win=1); place('beanie',-1.22,19.3,1.31,0)
json.dump(PL,open(HERE+'/mesh/place.json','w'))
occ={'tee':(.12,.003,.005)}; om={}
for n in('tee','x'):
    m=bpy.data.materials.new('occ'+n); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(*occ.get(n,(.012,.012,.012)),1); om[n]=m
for p in PL:
    yw=p['yaw']+(math.radians(48) if p.get('rail') else 0)
    for v,t,uv in shell(p['p']):
        me=bpy.data.meshes.new('oc'); q=np.c_[v[:,0],-v[:,2],v[:,1]]; me.from_pydata(q.tolist(),[],t.tolist()); me.materials.append(om['tee' if p['p']=='tee' else 'x']); o=bpy.data.objects.new('oc',me); sc.collection.objects.link(o); o.location=(p['x'],p['y'],p['z']); o.rotation_euler=(0,0,-yw if False else yw*-1); 
# world, moonlight
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.10,.16,.34,1); w.node_tree.nodes['Background'].inputs[1].default_value=.10
sc.render.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=6; c.diffuse_bounces=5; c.sample_clamp_indirect=3; c.sample_clamp_direct=5; c.caustics_reflective=False; sc.render.threads_mode='AUTO'
if MODE=='view':
    c.samples=int(args[1]); sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.6
    cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; cam.sensor_fit='VERTICAL'
    VS={'store':((0,-8.5,1.6),(0,0,2.6),62),'entry':((0,.8,1.65),(0,12,1.5),62),'tees':((1.6,5.7,1.55),(-3.3,5.7,1.4),58),'pants':((-1.6,10.4,1.5),(3.3,10.4,1.3),58),'sets':((1.9,15,1.5),(-3.3,15,1.3),58),'booth':((4.6,16.2,1.5),(7,16.2,1.25),62),'cash':((0,16.2,1.7),(0,19.6,1.55),60)}
    for n in args[2].split(','):
        a,b,f=VS[n]; co.location=a; co.rotation_euler=(Vector(b)-Vector(a)).to_track_quat('-Z','Y').to_euler(); cam.angle=math.radians(f); sc.render.resolution_x,sc.render.resolution_y=800,450; sc.render.filepath=HERE+f'/r_{n}.png'; bpy.ops.render.render(write_still=True)
    sys.exit()
def join(g):
    obs=G[g]; bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]
    if len(obs)>1: bpy.ops.object.join()
    o=bpy.context.view_layer.objects.active; o.name=g; G[g]=[o]; return o
# lightmap groups; decals get their own uv islands in the same atlas as their wall
ATL={'shell':['shell','decal'],'fix':['fix','decalfix'],'street':['street','decalstreet']}
RES={'shell':2048,'fix':2048,'street':2048}
for g in list(G):
    if g not in('poster','logo'): join(g)
for at,gs in ATL.items():
    obs=[G[g][0] for g in gs]; bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.data.uv_layers.new(name='LM'); o.data.uv_layers.active=o.data.uv_layers['LM']; o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(60),island_margin=.0012,area_weight=0,scale_to_bounds=False); bpy.ops.uv.select_all(action='SELECT')
    if at=='street': # spend texels near the shop door
        pass
    bpy.ops.uv.pack_islands(margin=.0015,rotate=True); bpy.ops.object.mode_set(mode='OBJECT')
if MODE=='bake':
    at=args[1]; c.samples=int(args[2]); gs=ATL[at]; img=bpy.data.images.new('LM_'+at,RES[at],RES[at],float_buffer=True); img.colorspace_settings.name='Non-Color'
    # decals must not block the light of the wall behind them, so the walls bake first with decals hidden
    for step,g in enumerate(gs):
        o=G[g][0]
        for d in('decal','decalfix','decalstreet'): G[d][0].hide_render= d!=g
        for s in o.material_slots: nt=s.material.node_tree; n=nt.nodes['BAKE']; n.image=img; nt.nodes.active=n; [setattr(k,'select',k==n) for k in nt.nodes]
        if g.startswith('decal'):
            for s in o.material_slots: # opaque while baking
                nt=s.material.node_tree; df=[k for k in nt.nodes if k.type=='BSDF_DIFFUSE'][0]; nt.links.new(df.outputs[0],[k for k in nt.nodes if k.type=='OUTPUT_MATERIAL'][0].inputs[0])
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
        b=sc.render.bake; b.use_pass_direct=True;b.use_pass_indirect=True;b.use_pass_color=False;b.margin=6;b.use_clear=step==0
        bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},margin=6,use_clear=step==0)
    a=np.empty(RES[at]**2*4,np.float32); img.pixels.foreach_get(a); np.save(HERE+f'/mesh/lm_{at}.npy',a.reshape(RES[at],RES[at],4)[::-1,:,:3].astype(np.float16)); print('BAKED',at)
if MODE=='export':
    for n in('tee','sweat','jacket','track','beanie','look1','look2'):
        for s,(v,t,uv) in zip('fb',shell(n)): obj(f'{n}_{s}',np.c_[v[:,0],-v[:,2],v[:,1]],t,'black','garm',uv=uv,smooth=True).name=f'{n}_{s}'
    bpy.ops.object.select_all(action='DESELECT')
    for g,os_ in G.items():
        for o in os_: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=HERE+'/mesh/store.glb',use_selection=True,export_materials='EXPORT',export_image_format='NONE',export_yup=True,export_normals=True,export_tangents=False,export_animations=False)
    # keep material names per primitive
    print({g:[(o.name,len(o.data.polygons),[s.name for s in o.data.materials]) for o in os_] for g,os_ in G.items()})
