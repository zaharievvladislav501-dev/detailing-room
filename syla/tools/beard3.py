import cv2,numpy as np
p='/home/user/detailing-room/syla/img/look1_f.webp'; i=cv2.imread(p,-1).astype(np.float32); h,w=i.shape[:2]; Y,X=np.mgrid[:h,:w]
e=np.exp(-(((X-292)/85.)**2+((Y-205)/42.)**2)**3); lum=cv2.GaussianBlur(i[...,:3].mean(2),(0,0),2); d=cv2.GaussianBlur(i[...,2]-i[...,1],(0,0),3)
m=e*np.clip((62-lum)/18,0,1)*np.clip((40-d)/16,0,1); m=cv2.GaussianBlur(m,(0,0),2.5)*(i[...,3]>40); l=i[...,:3].mean(2)
for c,k in((2,.66),(1,.40),(0,.40)): i[...,c]+=m*(l*k-i[...,c])
q=(i[...,0]>i[...,1]+40)&(i[...,2]>i[...,1]+20)&(Y<330)&(X>300); i[q,0]=i[q,1]*.8; i[q,2]=i[q,1]*1.1
im=i.clip(0,255).round().astype(np.uint8); cv2.imwrite(p,im,[cv2.IMWRITE_WEBP_QUALITY,94]); x=im[60:330,180:420]; cv2.imwrite('s.png',cv2.resize((x[...,:3]*(x[...,3:]/255.)+90*(1-x[...,3:]/255.)).astype(np.uint8),None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC))
