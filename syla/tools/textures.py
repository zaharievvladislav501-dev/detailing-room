import cv2,numpy as np,json
from PIL import Image,ImageDraw,ImageFont
R='/home/user/detailing-room/syla/img/'; rng=np.random.default_rng(24)
def fbm(n,beta,seed,ax=1,ay=1,lo=0):
    r=np.random.default_rng(seed); f=np.fft.fftfreq(n)*n; fx,fy=np.meshgrid(f*ax,f*ay); k=np.hypot(fx,fy); k[0,0]=1
    F=np.fft.fft2(r.normal(size=(n,n)))*k**(-beta/2)*(k>lo); F[0,0]=0; x=np.fft.ifft2(F).real; return x/x.std()
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def save(n,x,q=84): cv2.imwrite(R+n,(np.clip(x,0,1)*255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,q]); cv2.imwrite('tex/'+n.replace('.webp','.png'),(np.clip(x,0,1)*255).astype(np.uint8))
N=1024
# concrete (greyscale around .5; tinted per material) 3 m tile
c=.5+.055*fbm(N,2.4,1)+.03*fbm(N,1.2,2)+.018*fbm(N,.3,3); st=fbm(N,2.2,4,ax=3,ay=.5); c-=.06*ss(.6,2,st)
p=np.random.default_rng(5)
for _ in range(260):
    x,y=p.integers(6,N-6,2); r=int(p.integers(1,4)); cv2.ellipse(c,(int(x),int(y)),(r,r+int(p.integers(0,2))),0,0,360,float(.22+.1*p.random()),-1)
for k in(0,N//2):
    c[:, max(k-1,0):k+2]*=.55; c[max(k-1,0):k+2,:]*=.55
for x in(N//8,3*N//8,5*N//8,7*N//8):
    for y in(N//8,3*N//8,5*N//8,7*N//8): cv2.circle(c,(x,y),7,.16,-1,cv2.LINE_AA); cv2.circle(c,(x,y+1),9,.62,1,cv2.LINE_AA)
save('concrete.webp',cv2.GaussianBlur(c,(0,0),.5))
# plaster, troweled
t=.5+.05*fbm(N,2.6,11)+.045*fbm(N,1.7,12,ax=.45,ay=1.5)+.012*fbm(N,.2,13); r=1-np.abs(fbm(N,2.2,14)); t+=.035*ss(.93,1,r)
save('plaster.webp',t)
# polished floor
f=.5+.07*fbm(N,2.7,21)+.03*fbm(N,1.1,22)+.02*fbm(N,.2,23); cr=1-np.abs(fbm(N,2.9,24)*7); f-=.16*ss(.75,1,cr)*ss(.2,1.2,fbm(N,3,25)); save('floor.webp',f)
# asphalt with thin snow
a=.33+.05*fbm(N,2,31)+.10*fbm(N,.1,32)*.6; sn=ss(.55,1.5,fbm(N,2.3,33)+.35*fbm(N,.6,34)); a=a*(1-sn*.75)+.85*sn*.75; save('asphalt.webp',a)
# black brick 2 m tile : 8 x 26
b=np.zeros((N,N)); rows=26; h=N/rows; w=N/8
for i in range(rows):
    for j in range(9):
        x0=(j-(i%2)*.5)*w; v=.42+.12*rng.normal(); 
        cv2.rectangle(b,(int(x0+3),int(i*h+3)),(int(x0+w-3),int((i+1)*h-3)),float(max(.15,v)),-1)
b[:, :3]=b[:, -3:]*0+b[:, :3]; mort=b==0; b=np.where(mort,.24,b*(1+.16*fbm(N,1.5,41)+.1*fbm(N,.3,42))); b+= .05*fbm(N,2.4,43); hl=np.roll(b,2,0)-b; b=np.clip(b-.35*hl,.05,1); save('brick.webp',cv2.GaussianBlur(b,(0,0),.7))
# --- decal atlas (alpha only)
A=np.zeros((2048,2048),np.float32); rect={}
def put(n,m,x,y): h_,w_=m.shape; A[y:y+h_,x:x+w_]=np.maximum(A[y:y+h_,x:x+w_],m); rect[n]=[x/2048,1-(y+h_)/2048,w_/2048,h_/2048,w_/h_]
S=cv2.imread('tex/syla.png',0)/255.; put('syla',cv2.resize(S,(1960,int(S.shape[0]*1960/S.shape[1])),interpolation=cv2.INTER_AREA),20,16)
s=cv2.resize(S,(1760,int(S.shape[0]*1760/S.shape[1])),interpolation=cv2.INTER_AREA).astype(np.float32); s=np.pad(s,((60,150),(100,100)))
d=s.copy(); pr=np.random.default_rng(7); ys,xs=np.where((s[:-1]>.8)&(s[1:]<.5)); 
for i in pr.choice(len(ys),46,replace=False):
    y,x=ys[i],xs[i]; L=int(pr.gamma(2,26))+12; wd=int(pr.integers(2,5)); cv2.line(d,(int(x),int(y)-4),(int(x),min(int(y)+L,d.shape[0]-8)),1.,wd,cv2.LINE_AA); cv2.circle(d,(int(x),min(int(y)+L,d.shape[0]-8)),wd//2+2,1.,-1,cv2.LINE_AA)
halo=cv2.GaussianBlur(s,(0,0),26)*.5; n=np.random.default_rng(8).random(s.shape); halo=halo*(.35+.9*(n>.45)); speck=(n>.9985)*(cv2.GaussianBlur(s,(0,0),45)>.05); speck=cv2.dilate(speck.astype(np.float32),np.ones((3,3)))
sp=np.clip(np.maximum(np.maximum(d*(.94+.06*n),cv2.GaussianBlur(halo.astype(np.float32),(0,0),1)),speck*.9),0,1); ed=np.minimum(np.minimum(np.arange(s.shape[1])[None],np.arange(s.shape[1])[::-1][None])/40,1)*np.minimum(np.minimum(np.arange(s.shape[0])[:,None],np.arange(s.shape[0])[::-1][:,None])/30,1); put('spray',(sp*ed).astype(np.float32),44,590)
y=590+s.shape[0]+20; g=cv2.imread('tex/sign.png',0)/255.; g=cv2.resize(g,(840,int(840*g.shape[0]/g.shape[1])),interpolation=cv2.INTER_AREA); put('sign',g,10,y)
l=cv2.imread('tex/logo.png',0)/255.; l=cv2.resize(l,(int(490*l.shape[1]/l.shape[0]),490),interpolation=cv2.INTER_AREA); put('logo',l,870,y)
F=ImageFont.truetype('tex/xc-it.ttf',190); F.set_variation_by_axes([900])
x0,yy=1250,y
for w_ in('T-SHIRTS','PANTS','TRACKSUITS'):
    im=Image.new('L',(1200,300),0); ImageDraw.Draw(im).text((20,20),w_,font=F,fill=255); m=np.asarray(im)/255.; q=np.where(m>.1); m=m[q[0].min()-4:q[0].max()+4,q[1].min()-4:q[1].max()+4]; print(w_,m.shape); put(w_,m.astype(np.float32),x0,yy); yy+=m.shape[0]+12
yy=y+g.shape[0]+20
print('end',yy,y)
save('decals.webp',A,88); z=np.dstack([np.full(A.shape,255.)]*3+[A*255]).astype(np.uint8); cv2.imwrite(R+'decals.webp',z,[cv2.IMWRITE_WEBP_QUALITY,88]); cv2.imwrite('tex/decals.png',z); json.dump(rect,open('mesh/decals.json','w'))
# --- fir branch card
im=np.zeros((512,256,4),np.float32); q=np.random.default_rng(3)
def ndl(x,y,a,L,c): cv2.line(im,(int(x),int(y)),(int(x+np.cos(a)*L),int(y+np.sin(a)*L)),c,3,cv2.LINE_AA)
def twig(x,y,a,L):
    for i in range(int(L*.42)):
        t=i/(L*.42); X,Y=x+np.cos(a)*L*t,y+np.sin(a)*L*t
        for sgn in(-1,1):
            v=.5+.5*q.random(); ndl(X,Y,a+sgn*(.75+.25*q.random()),(26 if L>150 else 20)*(1-.45*t),(.13*v,.22*v,.12*v,1))
twig(128,508,-np.pi/2,480)
for i in range(9):
    t=.06+.10*i
    for sgn in(-1,1): twig(128,508-480*t,-np.pi/2+sgn*.85,(118*(1-t)+14))
im[...,:3]=np.where(im[...,3:]>0,im[...,:3],(.07,.13,.07)); cv2.imwrite(R+'fir.webp',(im*255).clip(0,255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,85])
# --- city facades: 3 columns, each 1024 tall; rgb = lit night look
def facade(kind,seed,lit):
    r=np.random.default_rng(seed); W=H=512; n=4; im=np.zeros((H,W,3),np.float32); base={0:(.055,.05,.06),1:(.05,.035,.075),2:(.06,.058,.055)}[kind]
    im[:]=base; im*=1+.12*fbm(W,2,seed)[...,None]; s_=W//n
    for i in range(n):
        for j in range(n):
            x,y=j*s_,i*s_; wx0,wx1=(x+34,x+94) if kind!=2 else (x+10,x+118); wy0,wy1=y+26,y+(108 if kind==0 else 98)
            on=r.random()<lit; warm=np.array([(.30,.62,1.0),(.38,.70,1.0),(.55,.85,1.0),(.95,.85,.70)][r.choice(4,p=[.45,.3,.17,.08])])
            cv2.rectangle(im,(wx0-7,wy0-7),(wx1+7,wy1+7),tuple(float(v*1.9) for v in base),-1); cv2.rectangle(im,(wx0-10,wy1+7),(wx1+10,wy1+13),tuple(float(v*2.6) for v in base),-1)
            if kind==0: cv2.rectangle(im,(wx0-12,wy0-14),(wx1+12,wy0-8),tuple(float(v*2.4) for v in base),-1)
            hh=wy1-wy0; g=np.linspace(1,.55,hh)[:,None,None]*np.ones((hh,wx1-wx0,3))
            if on:
                v=warm*(.35+.65*r.random()); pane=g*v; cur=int((wx1-wx0)*r.choice([0,.18,.3])); 
                if cur: pane[:,:cur]*=.55;pane[:,-cur:]*=.55
            else: pane=np.linspace(.09,.03,hh)[:,None,None]*np.array([1.2,.95,.8])*np.ones_like(g)
            im[wy0:wy1,wx0:wx1]=pane; mx=(wx0+wx1)//2; im[wy0:wy1,mx-1:mx+2]*=.25; im[wy0+hh//3:wy0+hh//3+3,wx0:wx1]*=.25
        if kind==0: im[i*s_:i*s_+7]=np.array(base)*2.3; im[i*s_+7:i*s_+10]*=.4
    return im
C=np.vstack([np.hstack([facade(0,51,.42),facade(1,52,.34)]),np.hstack([facade(2,53,.5),facade(0,54,.2)])]); cv2.imwrite(R+'city.webp',(np.clip(C,0,1)**(1/1.6)*255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,82])
o=[cv2.resize(cv2.imread('tex/'+n+'.png'),(400,400)) for n in('concrete','plaster','floor','asphalt','brick')]+[cv2.resize((np.clip(C,0,1)**(1/1.6)*255).astype(np.uint8),(400,400))]
D=cv2.cvtColor(cv2.resize((A*255).astype(np.uint8),(1200,1200)),cv2.COLOR_GRAY2BGR); cv2.imwrite('s.png',np.vstack([np.hstack(o[:3]),np.hstack(o[3:]),D[:]]))
