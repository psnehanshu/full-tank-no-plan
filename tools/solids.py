# What can come between the camera and the player's vehicle: walls, railings, boards, buildings, pillars, posts, plants and people near the tarmac, as groups of upright boxes for game/glass.gd.
# usage: python tools/solids.py game/assets [first-last] [parts]   -> game/assets/sec/sNNv.bin, one per section, from the finished sections (after world.py and cut.py); parts: keep the boxes, only look up again what is in them
# A row has 10 numbers: group, m, i, x, y, z, yaw, half sizes.  m = -1: a box round a piece of the section's meshes, also met by the camera; -2: another part of the same thing that is out of reach;
# m >= 0: instance i of the entry m of "mm" in sNN.json.  All rows of a group turn transparent together.
import json,struct,zlib,glob,os,sys,math,numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import ConvexHull
from multiprocessing import Pool
A=sys.argv[1].rstrip('/')+'/';ROAD={'road','road2','road3','roadt','side','lane','dust'}
FLAT=ROAD|{'ground','path','water','kerb','litter','bars','barsw','hatch','gore','slow','slow1','slow60'}   # never in the way
SKIP=('te','vg','kb','dk','si','lt','wa')
REACH=10.5;LOW,HIGH=.5,4.8   # m from the tarmac, and above it
LONG=9.;WHOLE=26.
def glb(f):
    d=open(f,'rb').read();n=struct.unpack('<I',d[12:16])[0];return json.loads(d[20:20+n]),d[28+n:]
def acc(j,b,i):
    a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];o=v.get('byteOffset',0)+a.get('byteOffset',0);t={5126:np.float32,5123:np.uint16,5125:np.uint32,5121:np.uint8}[a['componentType']];c={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
    return np.frombuffer(b,t,a['count']*c,o).reshape(-1,c)
def tris(k):   # [(material, triangles)]
    out=[]
    for f in sorted(glob.glob(A+'sec/s%02d[abc]*.glb'%k)):
        j,b=glb(f)
        for nd in j['nodes']:
            if 'mesh' not in nd or nd['name'].endswith('-colonly'):continue   # walls that only stop a car are never seen
            off=np.array(nd.get('translation',[0,0,0]),float)
            for q in j['meshes'][nd['mesh']]['primitives']:
                m=j['materials'][q['material']]['name'] if 'material' in q else '';v=acc(j,b,q['attributes']['POSITION'])+off;out.append((nd['name'],m,v[acc(j,b,q['indices']).ravel().astype(int)].reshape(-1,3,3).astype(float)))
    return out
def roads(k):   # points on the tarmac, about a metre apart
    P=[]
    for n,m,t in tris(k):
        if m not in ROAD or n[:2] not in('hw','sv','rp','si'):continue
        for a,b,c in t:
            n_=int(min(14,max(1,np.ceil(max(np.linalg.norm((b-a)[[0,2]]),np.linalg.norm((c-a)[[0,2]]),np.linalg.norm((c-b)[[0,2]]))/1.3))));g=(np.arange(n_)+1/3)/n_;u,v=np.meshgrid(g,g);s=u+v<1;u,v=u[s][:,None],v[s][:,None]
            P.append(a+(b-a)*u+(c-a)*v)
    return np.vstack(P) if P else np.zeros((0,3))
def sample(t,d=.6):   # points all over some triangles, corners included
    P=[t.reshape(-1,3)];e=np.linalg.norm(t[:,[1,2,2]]-t[:,[0,0,1]],axis=2).max(1);n=np.clip(np.ceil(e/d),1,60).astype(int)
    for k in np.unique(n[n>1]):
        q=t[n==k];i,j=np.meshgrid(np.arange(k+1),np.arange(k+1));s=i+j<=k;u=(i[s]/k)[None,:,None];v=(j[s]/k)[None,:,None];P.append((q[:,:1]*(1-u-v)+q[:,1:2]*u+q[:,2:]*v).reshape(-1,3))
    return np.vstack(P)
ANG=np.arange(0,90,2.)*math.pi/180;CS=np.array([np.cos(ANG),np.sin(ANG)]);SC=np.array([-np.sin(ANG),np.cos(ANG)])
class Box:
    def __init__(s,P,yaw=None):
        s.P=P;q=P[:,[0,2]]
        if yaw is None:
            if len(q)>40:
                try:q=q[ConvexHull(q).vertices]
                except Exception:pass
            u=q@CS;v=q@SC;w=(np.ptp(u,axis=0)+.15)*(np.ptp(v,axis=0)+.15);i=int(np.argmin(w));yaw=ANG[i]
            if np.ptp(u[:,i])<np.ptp(v[:,i]):yaw+=math.pi/2
            q=P[:,[0,2]]
        s.yaw=yaw;s.c,s.n=math.cos(yaw),math.sin(yaw);u,v=q@[s.c,s.n],q@[-s.n,s.c];s.lo=np.array([u.min(),P[:,1].min(),v.min()]);s.hi=np.array([u.max(),P[:,1].max(),v.max()])
    def loc(s,X):return np.c_[X[:,0]*s.c+X[:,2]*s.n,X[:,1],-X[:,0]*s.n+X[:,2]*s.c]
    def size(s):return s.hi-s.lo
    def has(s,X,g=0.,gy=0.):q=s.loc(X);e=np.array([g,gy,g]);return ((q>s.lo-e)&(q<s.hi+e)).all(1)
    def row(s):
        m=(s.lo+s.hi)/2;h=np.maximum((s.hi-s.lo)/2,.04);return [m[0]*s.c-m[2]*s.n,m[1],m[0]*s.n+m[2]*s.c,s.yaw,*h]
def drives(b,R):   # does the road run through this box?
    if not len(R):return False
    m=b.row();R=R[RT[0].query_ball_point((m[0],m[2]),math.hypot(m[4],m[6]))]
    if not len(R):return False
    q=b.loc(R);s=b.size();e=np.array([min(.3,s[0]*.3),0,min(.3,s[2]*.3)]);return bool(((q[:,0]>b.lo[0]+e[0])&(q[:,0]<b.hi[0]-e[0])&(q[:,2]>b.lo[2]+e[2])&(q[:,2]<b.hi[2]-e[2])&(q[:,1]>b.lo[1]-.5)&(q[:,1]<b.hi[1]-.45)).any())
def split(P,R,far,depth=0):   # tight boxes round some points, none of them over the road
    b=Box(P);s=b.size();w=max(s[0],s[2])
    if depth>7 or len(P)<8 or w<1.6:return [] if drives(b,R) else [b]
    if w<=far and not drives(b,R):return [b]
    a=0 if s[0]>=s[2] else 2;q=b.loc(P)[:,a];m=(b.lo[a]+b.hi[a])/2;l,r=P[q<=m+.02],P[q>=m-.02]
    if len(l)==len(P) or len(r)==len(P) or not len(l) or not len(r):return [b] if not drives(b,R) else []
    return split(l,R,far,depth+1)+split(r,R,far,depth+1)
SIZE={};RT=[None]
def models():   # size of everything that is set up in numbers
    for f in('models.glb','people.glb'):
        if not os.path.exists(A+f):continue
        j,_=glb(A+f)
        for nd in j['nodes']:
            if 'mesh' not in nd:continue
            p=[j['accessors'][q['attributes']['POSITION']] for q in j['meshes'][nd['mesh']]['primitives']];SIZE[nd['name']]=(np.min([q['min'] for q in p],0),np.max([q['max'] for q in p],0))
def near(T,R,P):   # within reach of a wheel and as high as the line of sight
    if T is None:return False
    d,i=T.query(P[:,[0,2]],k=12,distance_upper_bound=REACH);ok=d<REACH
    if not ok.any():return False
    y=np.where(ok,R[np.minimum(i,len(R)-1)][:,:,1],1e9);h=P[:,1][:,None]-y
    if ((h>LOW)&(h<HIGH)).any():return True
    lo,hi=P[:,1].min(),P[:,1].max();return bool(((y<hi-LOW)&(y>lo-HIGH)&ok).any() and hi-lo>HIGH-LOW)
def store(k,a):   # column after column, rounded and deflated: size of the raw data, then the number of rows, of groups and of boxes to meet, the middle of the section, the columns, the first row of each group, the rows to meet, and for each group which surfaces of the section's meshes reach into its boxes, twenty bits to a number
    a=np.array(a,float);c=np.round(a[:,3:6].mean(0)) if len(a) else np.zeros(3);a[:,3:6]=np.round((a[:,3:6]-c)*64)/64;a[:,6]=np.round(a[:,6]*1024)/1024;a[:,7:]=np.round(a[:,7:]*64)/64;w=a.copy();w[:,3:6]+=c
    f=np.unique(a[:,0],return_index=True)[1];m=np.flatnonzero((a[:,1]>-1.5)&(a[:,7]>0));b=np.r_[len(a),len(f),len(m),c,a.T.ravel(),f,m,parts(k,w,len(f))].astype(np.float32).tobytes();open(A+'sec/s%02dv.bin'%k,'wb').write(struct.pack('<I',len(b))+zlib.compress(b,9))
def parts(k,a,ng):   # the surfaces in the order of glass.gd: by name of the mesh, without what is never in the way
    S=[]
    for n,m,q in sorted(tris(k),key=lambda x:x[0]):
        if n[:2] not in SKIP and m and m not in FLAT:S.append(q)
    W=(len(S)+19)//20;M=np.zeros((ng,W));L=[(q.min((0,1)),q.max((0,1)),q.min(1),q.max(1)) for q in S]
    for x in a[a[:,1]<0]:
        g=int(x[0]);p=x[3:6];c,s=math.cos(x[6]),math.sin(x[6]);h=x[7:]+.05;e=math.hypot(h[0],h[2]);lo,hi=p-[e,h[1],e],p+[e,h[1],e]
        for i,(l0,h0,l,u) in enumerate(L):
            if (l0>hi).any() or (h0<lo).any() or int(M[g,i//20])>>i%20&1:continue
            q=S[i][((l<hi)&(u>lo)).all(1)]-p
            if not len(q):continue
            q=np.stack([q[...,0]*c+q[...,2]*s,q[...,1],-q[...,0]*s+q[...,2]*c],2)
            if ((q.min(1)<h)&(q.max(1)>-h)).all(1).any():M[g,i//20]+=1<<i%20
    return M.ravel()
def again(k):
    b=open(A+'sec/s%02dv.bin'%k,'rb').read();r=np.frombuffer(zlib.decompress(b[4:]),np.float32).astype(float);n=int(r[0]);a=r[6:6+n*10].reshape(10,n).T.copy();a[:,3:6]+=r[3:6];store(k,a);return k,n
def section(k):
    R=np.vstack([roads(i) for i in range(max(0,k-1),k+2)]);R=R[np.unique(np.round(R/np.array([.8,.4,.8])).astype(int),axis=0,return_index=True)[1]] if len(R) else R
    T=cKDTree(R[:,[0,2]]) if len(R) else None;RT[0]=T;U=[]
    t=[q for n,m,q in tris(k) if m not in FLAT and n[:2] not in SKIP];t=np.vstack(t) if t else np.zeros((0,3,3))
    if len(t):
        v,i=np.unique(np.round(t.reshape(-1,3)/.02).astype(int),axis=0,return_inverse=True);i=i.reshape(-1,3);n=len(v);g=connected_components(coo_matrix((np.ones(len(i)*2),(np.r_[i[:,0],i[:,1]],np.r_[i[:,1],i[:,2]])),(n,n)),False)[1][i[:,0]];o=np.argsort(g,kind='stable');cut=np.flatnonzero(np.diff(g[o]))+1
        for c in np.split(t[o],cut):
            lo,hi=c.reshape(-1,3).min(0),c.reshape(-1,3).max(0)
            if T is None:continue
            e=np.maximum(0,(hi-lo)[[0,2]])/2;mid=(lo+hi)/2
            if T.query(mid[[0,2]])[0]>REACH+np.hypot(*e):continue
            P=sample(c);b=Box(P);s=b.size();w=max(s[0],s[2])
            if w>WHOLE or w>LONG and min(s[0],s[2])<2.5:     # a long wall, railing ...: fades piece by piece, everything that runs along the road in step
                i=WAY.query(P[:,[0,2]])[1]//2
                for n_ in np.unique(i):U+=[[x] for x in split(P[i==n_],R,LONG+2)]
            else:
                x=split(P,R,WHOLE)
                if x:U.append(x)
    U=[x for x in ([b for b in x if b.size()[1]>.6 or min(b.size()[0],b.size()[2])<(1. if b.size()[1]>.12 else .4)] for x in U) if x]   # no slabs
    U.sort(key=lambda x:-sum(float(np.prod(np.maximum(b.size(),.1))) for b in x));G=[]   # the largest first; small things join what they touch: posts a board, bars a railing, a sign the house it hangs on
    for x in U:
        P=np.vstack([b.P for b in x]);s=np.ptp(P,axis=0);home=None;pl,ph=P.min(0),P.max(0)
        if max(s[0],s[2])<LONG+3:
            best=.55
            for y in G:
                if y[2][0]>ph[0]+.5 or y[3][0]<pl[0]-.5 or y[2][2]>ph[2]+.5 or y[3][2]<pl[2]-.5:continue
                f=max(b.has(P,.35,.4).mean() for b in y[0]);h=0
                if f<.02:f=0
                flat=max(Q.has(np.c_[P[:,0],np.full(len(P),(Q.lo[1]+Q.hi[1])/2),P[:,2]],.35).mean() for Q in y[0])
                if f>0 and flat>best:best=flat;home=y
        if home is None:G.append([x,None,P.min(0),P.max(0)]);continue
        for b in x:
            for i,Q in enumerate(home[0]):   # one box for both if that stays tight
                if Q.has(np.c_[b.P[:,0],np.full(len(b.P),(Q.lo[1]+Q.hi[1])/2),b.P[:,2]],.35).mean()<.8:continue
                N=Box(np.vstack([Q.P,b.P]),Q.yaw)
                if not drives(N,R) and (np.prod(np.maximum(N.size(),.1))<1.6*np.prod(np.maximum(Q.size(),.1))+.6 or min(N.size()[0],N.size()[2])<.8):home[0][i]=N;break
            else:home[0].append(b)
        home[2]=np.minimum(home[2],P.min(0));home[3]=np.maximum(home[3],P.max(0))
    rows=[];box=[]
    for x,_,lo,hi in G:
        r=[near(T,R,b.P) for b in x]
        if any(r):
            o=sorted(zip(r,x),key=lambda q:(-q[0],-np.prod(q[1].size())))[:6];g=len(box);box.append([b for _,b in o]);rows+=[[g,-1 if q else -2,0,*b.row()] for q,b in o]
    j=json.load(open(A+'sec/s%02d.json'%k));B=np.fromfile(A+'sec/s%02d.bin'%k,np.float32);ng=len(box);LO=np.array([np.min([b.P.min(0) for b in x],0) for x in box]) if box else np.zeros((0,3));HI=np.array([np.max([b.P.max(0) for b in x],0) for x in box]) if box else np.zeros((0,3));cnt={}
    for m,(nm,o,c,w) in enumerate(j['mm']):
        if nm in('tuft','sprig','stub','tstub','boat','mat0','mat1','chana') or nm not in SIZE or T is None:continue
        lo,hi=SIZE[nm];X=B[o:o+c*w].reshape(c,w).astype(float);at=X[:,[3,7,11]];d=T.query(at[:,[0,2]])[0]
        for i in np.flatnonzero(d<REACH+4):
            M=X[i][:12].reshape(3,4);p=at[i]
            if ng and not nm.startswith(('tree','ppl','lamp','mast','pole')):   # a post of a railing, a plant in a bed
                q=np.flatnonzero(((p>LO-.4)&(p<HI+.4)).all(1)|((p[[0,2]]>LO[:,[0,2]]-.3)&(p[[0,2]]<HI[:,[0,2]]+.3)).all(1)&(np.abs(p[1]-LO[:,1])<1.2));z=[g for g in q if any(b.has(p[None]*1.,.35,1.3)[0] and min(b.size()[0],b.size()[2])<1.5 for b in box[g])]
                if z:rows.append([z[0],m,i,*p,0,0,0,0]);cnt['part']=cnt.get('part',0)+1;continue
            l,h=lo.copy(),hi.copy()
            if nm.startswith('tree'):e=(h-l)*np.array([.14,0,.14]);l+=e;h-=e
            if nm in('lamp','lamp1','lamp1s','pole'):l[[0,2]]=-.16;h[[0,2]]=.16
            s=np.array([np.linalg.norm(M[:,a]) for a in range(3)]);mid=M[:,:3]@((l+h)/2)+M[:,3];hs=(h-l)/2*s;yaw=math.atan2(M[2,0],M[0,0]);C=np.array([mid+np.array([math.cos(yaw)*a*hs[0]-math.sin(yaw)*b*hs[2],y*hs[1],math.sin(yaw)*a*hs[0]+math.cos(yaw)*b*hs[2]]) for a in(-1,0,1) for b in(-1,0,1) for y in(-1,-.3,.3,1)])
            if near(T,R,C):rows.append([len(box)+1000+len(rows),m,i,*mid,yaw,*hs]);cnt[nm]=cnt.get(nm,0)+1
    a=np.array(rows,np.float32).reshape(-1,10);_,a[:,0]=np.unique(a[:,0],return_inverse=True);a=a[np.argsort(a[:,0],kind='stable')];store(k,a)
    return k,len(a),ng,cnt
q_=np.fromfile(A+'route.bin',np.float32);WAY=json.load(open(A+'world.json'))['n'];q_=q_.reshape(-1,7);_e=WAY['south']+WAY['north'];WAY=cKDTree(np.vstack([q_[:WAY['south']],q_[_e:_e+WAY['east']]])[:,[0,2]])
models()
if __name__=='__main__':
    n=json.load(open(A+'world.json'))['sections'];a,b=map(int,sys.argv[2].split('-')) if len(sys.argv)>2 and '-' in sys.argv[2] else (0,n-1)
    with Pool(4) as p:
        for r in p.imap_unordered(again if 'parts' in sys.argv else section,range(a,b+1)):print(*r,flush=True)
