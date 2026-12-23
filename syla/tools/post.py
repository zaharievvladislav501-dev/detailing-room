import numpy as np,cv2,sys
R='/home/user/detailing-room/syla/img/'; RANGE=3.
for n in sys.argv[1:]:
    a=np.load(f'mesh/dn_{n}.npy').astype(np.float32); print(n,a.max(),[round(float(np.percentile(a.max(2),p)),3) for p in(5,25,50,75,95,99)])
    if n=='shell':
        w=(a.max(2)>1e-4).astype(np.float32); G=lambda x,k:cv2.GaussianBlur(x,(0,0),k); W=G(w,4)+1e-4; mu=G(a.mean(2),4)/W; sd=np.sqrt(np.maximum(G(a.mean(2)**2,4)/W-mu**2,0)); hf=np.abs(a.mean(2)-G(a.mean(2),1.2)/(G(w,1.2)+1e-4)); k=np.clip((G(hf,4)/W/(mu+.02)-.05)/.05,0,1)*w
        b=G(a,5)/(G(w,5)+1e-4)[...,None]; a=a*(1-k[...,None])+b*k[...,None]; print('smoothed',k.mean())
    a=np.clip(a/RANGE,0,1); s=np.where(a<=.0031308,a*12.92,1.055*a**(1/2.4)-.055); s=s*255+np.random.default_rng(1).random(s.shape)-.5
    im=np.clip(s,0,255).round().astype(np.uint8)[...,::-1]; cv2.imwrite(R+f'lm_{n}.webp',im,[cv2.IMWRITE_WEBP_QUALITY,90]); cv2.imwrite(f's_{n}.png',cv2.resize(im,(900,900),interpolation=cv2.INTER_AREA))
