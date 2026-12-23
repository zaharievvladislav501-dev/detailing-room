# Хората от снимките, разгънати обратно в пространството: всяка точка по лъча на камерата, стъпалата лягат върху пода.
import cv2,numpy as np,re
src=open('prep.py').read(); exec(src[src.index('import cv2'):src.index('# --- SYLA lettering')]); exec(src[src.index('def polys'):src.index('G={ # px->m')])
F=2130.; HC=1.75; out={}
def srgb2lin(x): return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
# стъпки по ред на стъпалото: (x на стъпалото, ред на подметката, x граница между краката, ред на чатала, ред на глезена)
C={'look1_f':dict(crot=905,split=[(905,366),(1190,372),(1384,360)],L=1376,R=1295,ank=1215,yh=363),
   'look1_b':dict(crot=850,split=[(850,696),(1030,700),(1160,700)],L=1123,R=1160,ank=1035,yh=363),
   'look2_f':dict(crot=985,split=[(985,308),(1260,322),(1450,322)],L=1449,R=1316,ank=1290,yh=395),
   'look2_b':dict(crot=905,split=[(905,690),(1120,700),(1300,703)],L=1280,R=1242,ank=1150,yh=395)}
for n in('look1','look2'):
    im=cv2.imread(f'src/{n}.png'); a=cv2.imread(f'cut/{n}_BiR.png',0).astype(np.float32)/255
    for side in 'fb':
        key=f'{n}_{side}'; c=C[key]
        if n=='look1':
            yy,xx=np.mgrid[:a.shape[0],:a.shape[1]]; split=np.where(yy<560,522,np.where(yy<690,522+(yy-560)*46/130,np.where(yy<706,568,545))); mk=(xx<split) if side=='f' else (xx>=split)
            if side=='b': mk&=~((yy>625)&(yy<706)&(xx<570))
        else: mk=np.arange(a.shape[1])[None]<520; mk=np.broadcast_to(mk if side=='f' else ~mk,a.shape)
        al=a*mk; lab,k=nd.label(al>.4); z=nd.sum(al>.4,lab,range(1,k+1)); al=al*nd.binary_dilation(lab==np.argmax(z)+1,iterations=6)
        ys,xs=np.where(al>.4); p=12; x0,x1,y0,y1=xs.min()-p,xs.max()+p,ys.min()-p,ys.max()+p; h,w=y1-y0,x1-x0
        r=im.copy(); r[...,1]=np.minimum(r[...,1],np.maximum(r[...,0],r[...,2])+2); r=bleed(r,al>.9,1)
        # проявяване: вдигаме сенките, топла светлина от огледалото, цветът остава на снимката
        L_=srgb2lin(r.astype(np.float32)/255); lum=L_@np.float32([.07,.72,.21]); gain=(3.0 if n=='look1' else 2.5)*(1+.9*np.exp(-lum/.03)); L2=L_*gain[...,None]; L2=L2/(1+.32*L2.max(2,keepdims=True)); g=L2.mean(2,keepdims=True); L2=np.clip(g+(L2-g)*1.12,0,1)*np.float32([.95,1.0,1.05]); s_=np.where(L2<=.0031308,L2*12.92,1.055*np.clip(L2,1e-6,None)**(1/2.4)-.055); r=(np.clip(s_,0,1)*255).astype(np.uint8)
        A=ss(.10,.92,al); r=np.dstack([r,(A*255).astype(np.uint8)])[y0:y1,x0:x1]; kk=1400/h; r=cv2.resize(r,None,fx=kk,fy=kk,interpolation=cv2.INTER_CUBIC); bl=cv2.GaussianBlur(r[...,:3],(0,0),1.6); r[...,:3]=cv2.addWeighted(r[...,:3],1.45,bl,-.45,0); cv2.imwrite(R+key+'.webp',r,[cv2.IMWRITE_WEBP_QUALITY,90])
        body=al[y0:y1,x0:x1]>.4; H=puff(body,4); P_,T=tri(polys(cv2.dilate(body.astype(np.uint8),np.ones((3,3)))),13); X,Y=P_[:,0]+x0,P_[:,1]+y0
        gz=lambda row: F*HC/(row-c['yh']); zl,zr=gz(c['L']),gz(c['R']); zt=(zl+zr)/2
        spx=np.interp(Y,[q[0] for q in c['split']],[q[1] for q in c['split']]); side_=ss(-10,10,X-spx); zfoot=zl*(1-side_)+zr*side_; k=ss(c['crot'],c['ank'],Y); Z=zt*(1-k)+zfoot*k
        relief=nd.map_coordinates(H,[P_[:,1],P_[:,0]],order=1,mode='nearest'); g=cv2.GaussianBlur(srgb2lin(im[y0:y1,x0:x1].max(2)/255.).astype(np.float32),(0,0),5); g=np.log(g+.004); g-=cv2.GaussianBlur(g,(0,0),26); fold=np.clip(nd.map_coordinates(g,[P_[:,1],P_[:,0]],order=1,mode='nearest'),-1,1)
        thick=.17*(1-.45*k)*(1-.25*ss(c['yh']+190,c['yh']+110,Y)); Z=Z-relief**.8*thick-fold*.012*np.minimum(1,relief*4)
        cx=(x0+x1)/2; V=np.c_[(X-cx)*Z/F,HC-(Y-c['yh'])*Z/F,zt-Z]   # +z към зрителя
        V[:,1]=np.maximum(V[:,1],0)
        sx=[np.interp(c[q],[0,3000],[0,3000]) for q in 'LR']; feet=[]
        for q,sg in(('L',0),('R',1)):
            m=(np.abs(Y-c[q])<34)&((side_>.5)==bool(sg)); feet.append([float(V[m,0].mean()),float(V[m,2].mean())])
        print(key,'verts',len(V),'height',round(V[:,1].max(),2),'feet',np.round(feet,2).tolist(),'min y',round(V[:,1].min(),3),'z',np.round([V[:,2].min(),V[:,2].max()],2),r.shape)
        out[key+'_v']=V; out[key+'_t']=T[:,::-1]; out[key+'_uv']=np.c_[P_[:,0]/w,1-P_[:,1]/h]; out[key+'_feet']=np.array(feet)
np.savez('mesh/people.npz',**out)
