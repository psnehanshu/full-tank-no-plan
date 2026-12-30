"""Finds the kerbs next to both carriageways in the finished road sections, so that the game knows where they are: python tools/kerbs.py game/assets
-> kerbs.bin: for south, then north, every 4 m along: offset of the left kerb's face, its height, the same on the right (int16, centimetres; 32767 = no kerb)"""
import sys,json,glob,struct,numpy as np
from scipy.spatial import cKDTree
A=sys.argv[1];W=json.load(open(f'{A}/world.json'));b=np.fromfile(f'{A}/route.bin','<f4').reshape(-1,7);R={};o=0
for k in('south','north'):n=int(W['n'][k]);R[k]=b[o:o+n];o+=n
P=[]
for f in sorted(glob.glob(f'{A}/sec/s*.glb')):
    d=open(f,'rb').read();n=struct.unpack('<I',d[12:16])[0];j=json.loads(d[20:20+n]);B=d[28+n:]
    for q in j['nodes']:
        if 'mesh' not in q or not q['name'].startswith('kb'):continue
        assert not {'matrix','rotation','scale','translation'}&set(q),q['name']
        for p in j['meshes'][q['mesh']]['primitives']:
            if j['materials'][p['material']]['name']!='kerb':continue
            a=j['accessors'][p['attributes']['POSITION']];v=j['bufferViews'][a['bufferView']];assert a['componentType']==5126 and 'extensions' not in v
            V=np.ndarray((a['count'],3),'<f4',B,v.get('byteOffset',0)+a.get('byteOffset',0),(v.get('byteStride',12),4)).astype(float);P.append(V)
            a=j['accessors'][p['indices']];v=j['bufferViews'][a['bufferView']];F=np.frombuffer(B,{5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']],a['count'],v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,3)
            E=np.unique(np.sort(np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),axis=1),axis=0);a_,b_=V[E[:,0]],V[E[:,1]];L=np.linalg.norm(b_-a_,axis=1)   # long pieces: points along the way
            for n in range(2,60):
                q=(L>1.5*(n-1))&(L<=1.5*n)
                for t in np.arange(1,n)/n:P.append(a_[q]+(b_[q]-a_[q])*t)
P=np.unique(np.round(np.vstack(P),3),axis=0);out=[]
for k,r in R.items():
    X=r[:,:3].astype(float);T=np.gradient(X,axis=0)[:,[0,2]];T/=np.linalg.norm(T,axis=1,keepdims=True);N=np.c_[-T[:,1],T[:,0]]   # to the right of travel
    i=cKDTree(X[:,[0,2]]).query(P[:,[0,2]])[1];off=((P[:,[0,2]]-X[i][:,[0,2]])*N[i]).sum(1);h=P[:,1]-X[i,1];ok=np.abs(h)<.8;res=np.full((len(X),4),32767,int)
    for c,sg,lane in((0,-1,r[:,4]),(2,1,r[:,6])):
        d=(off-lane[i])*sg;m=ok&(d>1)&(d<5.5)
        order=np.argsort(i[m]);I=i[m][order];O=off[m][order];Hh=h[m][order];st=np.searchsorted(I,np.arange(len(X)+1))
        for s in range(len(X)):
            a,b_=st[s],st[s+1]
            if b_>a:
                w=O[a:b_]*sg;w0=w.min();near=w<w0+.3
                if Hh[a:b_][near].max()-Hh[a:b_][near].min()>.1:res[s,c]=round(w0*sg*100);res[s,c+1]=round(Hh[a:b_][near].max()*100)
        g=res[:,c]<32767;print(k,'left' if c==0 else 'right','%d%% has a kerb; beyond the lane by'%(100*g.mean()),np.percentile((res[g,c]/100-lane[g])*sg,[1,25,50,75,99]).round(2),'top',np.percentile(res[g,c+1],[1,50,99]))
    out.append(res)
np.vstack(out).astype('<i2').tofile(f'{A}/kerbs.bin')
