import numpy as np,cv2,sys
R='/home/user/detailing-room/syla/img/city/'; import os; os.makedirs(R,exist_ok=True)
for n in sys.argv[1:]:
    a=np.load(f'mesh/dn_c_{n}.npy').astype(np.float32); a=np.clip(a/2.5,0,1); s=np.where(a<=.0031308,a*12.92,1.055*a**(1/2.4)-.055)*255
    im=np.clip(s+np.random.default_rng(1).random(s.shape)-.5,0,255).round().astype(np.uint8)[...,::-1]; q=[cv2.IMWRITE_WEBP_QUALITY,80]; cv2.imwrite(R+n+'.webp',im,q); cv2.imwrite(R+n+'_s.webp',cv2.resize(im,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA),q); print(n,os.path.getsize(R+n+'.webp')//1024,'KB')
