import sys,time,numpy as np,cv2,onnxruntime as ort
model,names=sys.argv[1],sys.argv[2:]
s=ort.InferenceSession(f'm/{model}.onnx',providers=['CPUExecutionProvider'])
inp=s.get_inputs()[0]; n=inp.shape[2] if isinstance(inp.shape[2],int) else 1024
for nm in names:
    t=time.time(); im=cv2.imread(f'src/{nm}.png')[:,:,::-1]; h,w=im.shape[:2]
    x=im.astype(np.float32)
    if nm[:3] in('jac','tra','loo','tee'): x=255*(x/255)**.55   # lift shadows for the network only
    x=cv2.resize(x,(n,n),interpolation=cv2.INTER_AREA)/255
    x=(x-0.5) if 'isnet' in model else (x-np.array([.485,.456,.406]))/np.array([.229,.224,.225])
    y=s.run(None,{inp.name:x.transpose(2,0,1)[None].astype(np.float32)})[0].squeeze()
    if y.min()<-.01 or y.max()>1.01: y=1/(1+np.exp(-y))
    y=(y-y.min())/(y.max()-y.min())
    cv2.imwrite(f'cut/{nm}_{model[:3]}.png',cv2.resize((y*255).astype(np.uint8),(w,h),interpolation=cv2.INTER_CUBIC)); print(nm,round(time.time()-t,1),flush=True)
