import cv2,numpy as np
from scipy import ndimage as nd
R='/home/user/detailing-room/syla/img/'
def srgb(a): a=np.clip(a,0,1); return np.where(a<=.0031308,a*12.92,1.055*a**(1/2.4)-.055)
def load(n,w): m=cv2.imread(f'tex/{n}.png',0).astype(np.float32)/255; return cv2.resize(m,(w,int(m.shape[0]*w/m.shape[1])),interpolation=cv2.INTER_AREA)
SP={k:load(k,w) for k,w in(('syla',1400),('sign',1000),('logo',560))}
def sprite(k,w,rot,rng,drips=True):
    m=SP[k]; s=w/m.shape[1]; m=cv2.resize(m,None,fx=s,fy=s,interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC); h,W=m.shape; p=int(np.hypot(h,W)/2)+6; c=np.zeros((2*p,2*p),np.float32); c[p-h//2:p-h//2+h,p-W//2:p-W//2+W]=m
    return cv2.warpAffine(c,cv2.getRotationMatrix2D((p,p),rot,1),(2*p,2*p),flags=cv2.INTER_LINEAR)
def wall(out,W,H,mpp,base,tint,pal,seed,wrap=True,op=1.,big=3.0,cov=.035,q=80):
    rng=np.random.default_rng(seed); b=cv2.imread(f'tex/{base}.png',0).astype(np.float32)/255; n=int(3.4/mpp); b=cv2.resize(b,(n,n),interpolation=cv2.INTER_AREA); b=np.tile(b,(H//n+1,W//n+1))[:H,:W]; g=b*2
    im=np.float32(tint)[None,None]*g[...,None]; occ=np.zeros((H,W),np.float32)
    yy,xx=np.mgrid[:H,:W]
    # едри размити петна боя за дълбочина
    for i in range(14):
        c=np.float32(pal[rng.integers(len(pal))][0]); x,y=rng.integers(0,W),rng.integers(0,H); dx=np.abs(xx-x); dx=np.minimum(dx,W-dx) if wrap else dx; r=(.25+.55*rng.random())/mpp; a=np.exp(-((dx/r)**2+((yy-y)/(r*.7))**2))*(.35+.65*(rng.random((H,W))>.5))*.45*op; im=im*(1-a[...,None])+c*a[...,None]*g[...,None]
    def stamp(k,wm,x,y,rot,col,a0,outline=None,halo=.35,drip=0):
        nonlocal im,occ
        s=sprite(k,int(wm/mpp),rot,rng); p=s.shape[0]//2; full=np.zeros((H,W),np.float32)
        for ox in((-W,0,W) if wrap else (0,)):
            x0,y0=x-p+ox,y-p; sx0,sy0=max(0,-x0),max(0,-y0); sx1,sy1=min(2*p,W-x0),min(2*p,H-y0)
            if sx1>sx0 and sy1>sy0: q_=full[y0+sy0:y0+sy1,x0+sx0:x0+sx1]; np.maximum(q_,s[sy0:sy1,sx0:sx1],out=q_)
        if drip:
            e=np.argwhere((full[:-1]>.7)&(full[1:]<.4)); 
            if len(e):
                for i in rng.choice(len(e),min(drip,len(e)),replace=False):
                    Y,X=e[i]; L=int(rng.gamma(2,.055)/mpp)+4; t=max(1,int(.004/mpp+rng.random()*2)); cv2.line(full,(int(X),int(Y)-3),(int(X),int(min(H-2,Y+L))),1.,t,cv2.LINE_AA); cv2.circle(full,(int(X),int(min(H-2,Y+L))),t,1.,-1,cv2.LINE_AA)
        mode='wrap' if wrap else 'nearest'
        if halo: h=cv2.GaussianBlur(full,(0,0),.05/mpp)*halo*(.3+1.0*(rng.random((H,W))>.5)); h=np.clip(h,0,1)*a0; im=im*(1-h[...,None])+np.float32(col)*h[...,None]*g[...,None]
        if outline is not None: k_=max(3,int(.028/mpp)|1); o=cv2.dilate(full,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k_,k_)))*a0; im=im*(1-o[...,None])+np.float32(outline)*o[...,None]*(.45+.55*g[...,None])
        a=full*a0*(.90+.10*rng.random((H,W))); im=im*(1-a[...,None])+np.float32(col)*a[...,None]*(.45+.55*g[...,None]); occ=np.maximum(occ,cv2.GaussianBlur(full,(0,0),.02/mpp))
    def spot(mind=0):
        o=np.concatenate([occ,occ,occ],1) if wrap else np.pad(occ,1,constant_values=1); d=cv2.distanceTransform((o<.18).astype(np.uint8),cv2.DIST_L2,5); d=d[:,W:2*W] if wrap else d[1:-1,1:-1]; d=d*(.75+.25*rng.random((H,W))); i=np.argmax(d); return i%W,i//W,d.flat[i]*mpp
    rots=[0,8,-12,18,-25,35,90,-90,180,172,-168,62,-60,145,-40]
    # заден слой: тъмни/малко контрастни, после едри, после запълване на всяка дупка
    for i in range(26): c=pal[rng.integers(len(pal))]; stamp('syla',.7+1.3*rng.random(),int(rng.integers(W)),int(rng.integers(H)),rots[rng.integers(len(rots))]+rng.normal()*6,np.float32(c[0])*.55,.55*op,halo=.2)
    occ[:]=0
    nb=max(2,round(W*mpp/2.5)); 
    for i in range(nb): c=pal[i%len(pal)]; stamp('syla',big*(.85+.3*rng.random()),int((i+.5)*W/nb+rng.normal()*.1/mpp),int(H*(.36+.28*(i%2))),[9,-14,24,-8,16][i%5],c[0],op,c[1],halo=.5,drip=26)
    j=0
    while j<170:
        x,y,d=spot()
        if d<cov: break
        k='syla' if rng.random()<.80 else ('sign' if rng.random()<.45 else 'logo'); c=pal[rng.integers(len(pal))]; w=np.clip(d*(4.4 if k!='logo' else 2.2)*(1+.4*rng.random()),.26,1.9); stamp(k,w,x,y,rots[rng.integers(len(rots))]+rng.normal()*7,c[0],op,c[1] if w>.8 and rng.random()<.6 else None,halo=.3,drip=int(w*7)); j+=1
    print(out,'tags',j,'covered',round(float((occ>.3).mean()),2))
    sp=(rng.random((H,W))>.9994).astype(np.float32); sp=cv2.dilate(sp,np.ones((3,3)))*.8*op; im=im*(1-sp[...,None])+np.float32(pal[0][0])*sp[...,None]
    im=(srgb(im)*255+rng.random((H,W,1))-.5).clip(0,255).astype(np.uint8)[...,::-1]; cv2.imwrite('tex/'+out+'.png',im); cv2.imwrite(R+out+'.webp',im,[cv2.IMWRITE_WEBP_QUALITY,q])
BN=(.72,.58,.38);RD=(.46,.010,.016);BK=(.010,.008,.009);DR=(.16,.004,.008);GY=(.20,.18,.17)
wall('gL',2048,1024,7.6/2048,'concrete',(.105,.095,.095),[(BN,BK),(RD,BK),(BK,RD),(BN,RD),(RD,BN),(DR,BN)],5)
wall('gR',2048,1024,7.6/2048,'plaster',(.17,.010,.014),[(BK,BN),(BN,BK),(BK,RD),(DR,BK),(BN,DR)],9)
wall('gP',1536,1024,4.0/1536,'plaster',(.42,.36,.28),[((.06,.05,.05),None),((.26,.21,.16),None),((.55,.47,.36),(.10,.08,.07)),((.13,.11,.10),None)],13,wrap=False,op=.62,big=2.6)
wall('gQ',1536,1024,4.0/1536,'plaster',(.23,.010,.016),[((.62,.50,.33),(.05,.004,.006)),((.42,.012,.02),(.05,.004,.006)),((.50,.40,.27),None),((.09,.004,.007),(.5,.4,.27))],17,wrap=False,op=.75,big=2.6)
