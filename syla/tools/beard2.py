import cv2,numpy as np
p='/home/user/detailing-room/syla/img/look1_f.webp'; i=cv2.imread(p,-1).astype(np.float32); h,w=i.shape[:2]; Y,X=np.mgrid[:h,:w]
m=np.exp(-(((X-288)/75.)**2+((Y-195)/50.)**2)**2); m*=(i[...,3]>40); lum=i[...,:3].mean(2); m*=np.clip((120-lum)/40,0,1); r=i[...,2]+3
g=np.minimum(i[...,1],r*.78); b=np.minimum(i[...,0],r*.74); i[...,1]+=m*(g-i[...,1]); i[...,0]+=m*(b-i[...,0]); im=i.round().astype(np.uint8); cv2.imwrite(p,im,[cv2.IMWRITE_WEBP_QUALITY,94])
x=cv2.imread(p,-1)[60:330,180:420]; cv2.imwrite('s.png',cv2.resize((x[...,:3]*(x[...,3:]/255.)+90*(1-x[...,3:]/255.)).astype(np.uint8),None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC))
