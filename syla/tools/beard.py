import cv2,numpy as np
R='/home/user/detailing-room/syla/img/'
for n in('look1_f','look1_b','look2_f','look2_b'):
    i=cv2.imread(R+n+'.webp',-1).astype(np.float32); b,g,r=i[...,0],i[...,1],i[...,2]
    ex=g-np.maximum(r,b)*1.0; m=(ex>1)&(i[...,3]>40); print(n,m.sum(),ex.max(), i[m][:,:3].mean(0) if m.any() else '')
    # черното остава черно: зеленото не може да надвишава червеното и синьото
    k=np.maximum(r,b); i[...,1]=np.where(g>k,k,g); cv2.imwrite(R+n+'.webp',i.round().astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,92])
v=[cv2.imread(R+n+'.webp',-1)[:330] for n in('look1_f','look2_f')]
v=[(x[...,:3]*(x[...,3:]/255.)+90*(1-x[...,3:]/255.)).astype(np.uint8) for x in v]; h=[cv2.copyMakeBorder(x,0,0,0,620-x.shape[1],cv2.BORDER_CONSTANT) for x in v]; cv2.imwrite('s.png',np.hstack(h))
