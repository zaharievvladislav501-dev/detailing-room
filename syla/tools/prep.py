import cv2,numpy as np,json
from scipy import ndimage as nd, sparse as sp
from scipy.sparse.linalg import spsolve
from scipy.spatial import Delaunay
from shapely.geometry import Polygon,MultiPolygon,Point
from shapely import contains_xy
from shapely.ops import unary_union
R='/home/user/detailing-room/syla/img/'
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def up(m,k): 
    u=cv2.resize(m.astype(np.float32),None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC); return ss(.36,.64,cv2.GaussianBlur(u,(0,0),k*.42))
def trim(m,p=10):
    ys,xs=np.where(m>.3); m=m[max(0,ys.min()-p):ys.max()+p,max(0,xs.min()-p):xs.max()+p]; return cv2.copyMakeBorder(m,p,p,p,p,cv2.BORDER_CONSTANT,value=0)
# --- SYLA lettering: tee hem print, tips clipped by the shirt edge completed from the same print on the sweatpants
t=cv2.imread('src/tee_f.png').astype(np.float32)/255; c=t[850:1030,300:985]; m1=ss(.22,.62,c[...,1])
s=cv2.imread('src/sweat_f.png').astype(np.float32)/255; c2=s[440:500,625:793]; m2=ss(.2,.65,c2[...,1]); m2=cv2.resize(m2,None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC)
def core(m): return cv2.GaussianBlur(m.astype(np.float32),(0,0),3)
a=core(m1);b=core(m2); 
def bb(m): ys,xs=np.where(m>.5); return np.percentile(xs,[2,98]),np.percentile(ys,[2,98])
(ax,ay),(bx,by)=bb(m1),bb(m2); sx=(bx[1]-bx[0])/(ax[1]-ax[0]); sy=(by[1]-by[0])/(ay[1]-ay[0])
W=np.array([[sx,0,bx[0]-sx*ax[0]],[0,sy,by[0]-sy*ay[0]]],np.float32)
cc,W=cv2.findTransformECC(a,b,W,cv2.MOTION_AFFINE,(3,400,1e-7),None,5); print('ecc',cc)
P=60; m1p=np.pad(m1,((0,0),(P,P))); W2=W.copy(); W2[:,2]-=W[:,0]*P
m2w=cv2.warpAffine(m2,W2,(m1p.shape[1],m1p.shape[0]),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
xs=np.arange(m1p.shape[1]); k=np.clip(np.maximum((P+62-xs)/6,(xs-(P+620))/6),0,1)[None]
m=np.maximum(m1p*(1-0*k),m2w*k); syla=up(m,3.2); _l,_k=nd.label(syla>.35); _z=nd.sum(syla>.35,_l,range(1,_k+1)); syla=trim(syla*nd.binary_dilation(np.isin(_l,[i+1 for i,z in enumerate(_z) if z>900]),iterations=3)); cv2.imwrite('tex/syla.png',(syla*255).astype(np.uint8)); print('syla',syla.shape)
j=cv2.imread('src/jacket_b.png').astype(np.float32)/255; c=j[200:405,430:760]; sg=trim(up(ss(.25,.7,c[...,2]),4)); cv2.imwrite('tex/sign.png',(sg*255).astype(np.uint8))
l=cv2.imread('src/logo.jpg').astype(np.float32)/255; lg=trim(up(ss(.2,.42,l[...,2]),1.25)); cv2.imwrite('tex/logo.png',(lg*255).astype(np.uint8)); print('sign',sg.shape,'logo',lg.shape)
for n,mm in(('syla',syla),('sign',sg),('logo',lg)):
    rgba=np.dstack([np.full(mm.shape,255)]*3+[mm*255]).astype(np.uint8); cv2.imwrite(R+n+'.webp',rgba,[cv2.IMWRITE_WEBP_QUALITY,90])
# --- meshes
def polys(mask,eps=.45,minA=60):
    u=cv2.GaussianBlur(mask.astype(np.float32),(0,0),.8); k=2; u=cv2.resize(u,None,fx=k,fy=k,interpolation=cv2.INTER_LINEAR)
    cs,h=cv2.findContours((u>.5).astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); out=[]
    if h is None: return []
    def sm(c):
        c=c[:,0].astype(float); c=nd.gaussian_filter1d(c,1.6,axis=0,mode='wrap')/k; return c
    for i,(c,hh) in enumerate(zip(cs,h[0])):
        if hh[3]>=0 or len(c)<20: continue
        holes=[];q=hh[2]
        while q>=0:
            if len(cs[q])>20: holes.append(sm(cs[q]))
            q=h[0][q][0]
        p=Polygon(sm(c),holes).buffer(0).simplify(eps)
        for g in (p.geoms if hasattr(p,'geoms') else [p]):
            if g.area>minA: out.append(g)
    return out
def tri(ps,step):
    U=unary_union(ps); pts=[]
    for g in (U.geoms if hasattr(U,'geoms') else [U]):
        for r in [g.exterior,*g.interiors]:
            co=np.array(r.coords)[:-1]
            for a,b in zip(co,np.roll(co,-1,0)):
                n=max(1,int(np.ceil(np.linalg.norm(b-a)/(step*.6)))); pts+= [a+(b-a)*i/n for i in range(n)]
    x0,y0,x1,y1=U.bounds; gx,gy=np.meshgrid(np.arange(x0,x1,step),np.arange(y0,y1,step)); gx[::2]+=step/2
    g=np.c_[gx.ravel(),gy.ravel()]; g=g[contains_xy(U.buffer(-step*.45),g[:,0],g[:,1])]
    P=np.unique(np.round(np.vstack([np.array(pts),g]),2),axis=0); T=Delaunay(P).simplices; ce=P[T].mean(1)
    e1=P[T[:,1]]-P[T[:,0]];e2=P[T[:,2]]-P[T[:,0]];ar=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]; keep=contains_xy(U.buffer(.05),ce[:,0],ce[:,1])&(abs(ar)>1e-3)
    T=T[keep]; ar=ar[keep]; T[ar<0]=T[ar<0][:,::-1]; return P,T
def puff(mask,ds=6):
    h,w=mask.shape; s=cv2.resize(mask.astype(np.float32),(w//ds,h//ds),interpolation=cv2.INTER_AREA)>.5; s=np.pad(s,1)
    idx=-np.ones(s.shape,int); idx[s]=np.arange(s.sum()); n=s.sum(); ys,xs=np.where(s); r=[np.arange(n)];cc=[np.arange(n)];v=[np.full(n,4.)]
    for dy,dx in((0,1),(1,0),(0,-1),(-1,0)):
        q=idx[ys+dy,xs+dx]; o=q>=0; r.append(np.where(o)[0]);cc.append(q[o]);v.append(np.full(o.sum(),-1.))
    H=np.zeros(s.shape); H[s]=spsolve(sp.csc_matrix((np.concatenate(v),(np.concatenate(r),np.concatenate(cc)))),np.ones(n))
    H=np.sqrt(H)[1:-1,1:-1]; H/=H.max(); return cv2.resize(H.astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC).clip(0,1)
def bleed(im,mask,er=2):
    core=cv2.erode(mask.astype(np.uint8),np.ones((3,3)),iterations=er)>0
    i=nd.distance_transform_edt(~core,return_distances=False,return_indices=True); return im[i[0],i[1]]
G={ # px->m , thickness, y anchor
 'tee':(.00084,.075),'sweat':(.000755,.085),'jacket':(.00071,.10),'track':(.000815,.085),'beanie':(.00024,.085)}
info={};M={}
for n,(sc,D) in G.items():
    ref=None
    for side in ('f','b'):
        fn=n if n=='beanie' else f'{n}_{side}'
        im=cv2.imread(f'src/{fn}.png'); al=cv2.imread(f'cut/{fn}_isn.png',0)>110
        lab,k=nd.label(al); al=np.isin(lab,[i+1 for i,z in enumerate(nd.sum(al,lab,range(1,k+1))) if z>400])
        inv,k=nd.label(~al); sz=nd.sum(~al,inv,range(1,k+1)); bgl=inv[0,0]
        for i in range(k):
            ys,xs=np.where(inv==i+1)
            if i+1!=bgl and not (ys.mean()>al.shape[0]*.82 and n in('jacket','track')): al[ys,xs]=1
        thin=n in('jacket','track'); H=puff(cv2.morphologyEx(al.astype(np.uint8),cv2.MORPH_OPEN,np.ones((21,21))) if thin else al)
        P_,T=tri(polys(al),17); ys,xs=np.where(al if not thin else cv2.morphologyEx(al.astype(np.uint8),cv2.MORPH_OPEN,np.ones((21,21))))
        box=(xs.min(),xs.max(),ys.min(),ys.max())
        if side=='f' : ref=box
        cx=(box[0]+box[1])/2; kx=(ref[1]-ref[0])/(box[1]-box[0]); ky=(ref[3]-ref[2])/(box[3]-box[2])
        X=(P_[:,0]-cx)*sc*kx; Y=-(P_[:,1]-box[2])*sc*ky; Z=nd.map_coordinates(H,[P_[:,1],P_[:,0]],order=1,mode='nearest')**.85*D*(.5 if n!='beanie' else 1)
        # soft folds from the photo's own shading
        g=cv2.GaussianBlur(im.max(2).astype(np.float32),(0,0),9); g=(g-cv2.GaussianBlur(g,(0,0),45)); Z+=np.clip(nd.map_coordinates(g,[P_[:,1],P_[:,0]],order=1,mode='nearest'),-12,12)/12*.006*np.minimum(1,Z/(D*.2))
        h,w=al.shape; uv=np.c_[P_[:,0]/w,1-P_[:,1]/h]; T=T[:,::-1] # y flipped
        if side=='b': X=-X;Z=-Z
        M[f'{n}_{side}_v']=np.c_[X,Y,Z];M[f'{n}_{side}_t']=T;M[f'{n}_{side}_uv']=uv
        if not(n=='beanie' and side=='b'):
            t=bleed(im,al,3 if n in('sweat','beanie') else 2); cv2.imwrite(R+f'{fn}.webp',t,[cv2.IMWRITE_WEBP_QUALITY,92])
            # cut-out for UI thumbnails
            a=cv2.GaussianBlur(al.astype(np.float32),(0,0),.9)*255; r=np.dstack([t,a.astype(np.uint8)])[box[2]-4:box[3]+(70 if thin else 6),box[0]-4:box[1]+4]; k=360/max(r.shape[:2])
            cv2.imwrite(R+f'th_{fn}.webp',cv2.resize(r,None,fx=k,fy=k,interpolation=cv2.INTER_AREA),[cv2.IMWRITE_WEBP_QUALITY,88])
        print(n,side,len(P_),len(T),(ref[1]-ref[0])*sc,(ref[3]-ref[2])*sc)
# --- people
for n in('look1','look2'):
    im=cv2.imread(f'src/{n}.png'); a=cv2.imread(f'cut/{n}_BiR.png',0).astype(np.float32)/255
    for side in 'fb':
        if n=='look1':
            yy,xx=np.mgrid[:a.shape[0],:a.shape[1]]
            split=np.where(yy<560,522,np.where(yy<690,522+(yy-560)*46/130,np.where(yy<706,568,545))); mk=(xx<split) if side=='f' else (xx>=split)
            if side=='b': mk&=~((yy>625)&(yy<706)&(xx<570))
        else: mk=np.arange(a.shape[1])[None]<(520); mk=np.broadcast_to(mk if side=='f' else ~mk,a.shape)
        al=a*mk; lab,k=nd.label(al>.4); z=nd.sum(al>.4,lab,range(1,k+1)); al=al*nd.binary_dilation(lab==np.argmax(z)+1,iterations=6)
        ys,xs=np.where(al>.4); p=10; x0,x1,y0,y1=xs.min()-p,xs.max()+p,ys.min()-p,ys.max()+p
        r=im.copy(); r[...,1]=np.minimum(r[...,1],np.maximum(r[...,0],r[...,2])+2); r=bleed(r,al>.9,1); A=ss(.08,.95,al)
        r=np.dstack([r,(A*255).astype(np.uint8)])[y0:y1,x0:x1]; k=1100/(y1-y0); 
        r=cv2.resize(r,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC); cv2.imwrite(R+f'{n}_{side}.webp',r,[cv2.IMWRITE_WEBP_QUALITY,92])
        body=r[...,3]>100; H=puff(body); P_,T=tri(polys(cv2.dilate(body.astype(np.uint8),np.ones((5,5)))),24)
        sc=1.86/(1100-2*p*k); h,w=body.shape; X=(P_[:,0]-w/2)*sc; Y=(h-p*k-P_[:,1])*sc; Z=nd.map_coordinates(H,[P_[:,1],P_[:,0]],order=1,mode='nearest')*.15
        if side=='b':X=-X;Z=-Z
        M[f'{n}_{side}_v']=np.c_[X,Y,Z];M[f'{n}_{side}_t']=T[:,::-1];M[f'{n}_{side}_uv']=np.c_[P_[:,0]/w,1-P_[:,1]/h]; print(n,side,r.shape,len(T))
    cv2.imwrite(R+n+'.webp',cv2.resize(im,(800,1200),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_WEBP_QUALITY,84])
np.savez('mesh/garments.npz',**M)
# logo outline for the 3D sign
def rings(m,eps,minA):
    return [[list(map(list,np.array(g.exterior.coords)[:-1])),*[list(map(list,np.array(i.coords)[:-1])) for i in g.interiors]] for g in polys(m,eps,minA)]
json.dump({'logo':rings(lg,1.0,80),'size':lg.shape},open('mesh/logo.json','w'))
