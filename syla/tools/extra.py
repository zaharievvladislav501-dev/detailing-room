# хората от съблекалнята и хвърлените дрехи -> един компактен файл (int16)
import numpy as np,json,struct
P=np.load('mesh/people.npz'); L=np.load('mesh/lay.npz'); H={}; B=b''
def put(a,t):
    global B
    B+=b'\0'*(-len(B)%4); o=len(B); a=np.ascontiguousarray(a,dtype=t); B+=a.tobytes(); return [o,int(a.size)]
q=lambda v:np.round(np.asarray(v)*16000).clip(-32767,32767)
for n in('look1_f','look1_b','look2_f','look2_b'): H[n]={'p':put(q(P[n+'_v']),'<i2'),'uv':put(np.round(P[n+'_uv']*65535),'<u2'),'i':put(P[n+'_t'],'<u2'),'feet':P[n+'_feet'].tolist()}
for n in('tee','sweat','jacket','track'): H['lay_'+n]={'p':put(q(L[n+'_lay']),'<i2'),'f':put(q(L[n+'_flat']),'<i2'),'uv':put(np.round(L[n+'_uv']*65535),'<u2'),'ao':put(np.round(np.clip(L[n+'_ao'],0,1.25)*200),'u1'),'i':put(L[n+'_t'],'<u2')}
h=json.dumps(H).encode(); h+=b' '*(-(len(h)+4)%4); open('/home/user/detailing-room/syla/models/extra.bin','wb').write(struct.pack('<I',len(h))+h+B); print(len(h)+len(B))
