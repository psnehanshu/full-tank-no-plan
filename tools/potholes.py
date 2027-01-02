"""Potholes, cracks and repair patches on every road, and litter along their edges.
python tools/potholes.py paint game/assets/holes.png         the sixteen pictures, 4 x 4 cells: potholes, cracked asphalt, patches, trenches and tar seams.
                                                             red = how pale, green = height (.5 = the road), blue = soil, alpha = where the picture covers the road
python tools/potholes.py place game/assets [first-last]      where they lie, one file per section (sNNh.bin, and sNNt.bin for the litter), worked out from the finished sections; run it after world.py and cut.py"""
import sys,os,glob,json,struct,zlib,math,numpy as np
C=256;S=2;N=C*S
# ---------- the pictures
def noise(r,f,p=1.6,n=N):   # soft random field, about f bumps across
    k=np.hypot(*np.meshgrid(np.fft.fftfreq(n)*n,np.fft.fftfreq(n)*n));a=np.where(k<f*.5,1,(np.maximum(k,1e-3)/(f*.5))**-p)*(k>0);v=np.fft.ifft2(np.fft.fft2(r.normal(size=(n,n)))*a).real;return v/v.std()
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
Y,X=np.mgrid[0:N,0:N];X=(X+.5)/N*2-1;Y=(Y+.5)/N*2-1
def blank():return [np.full((N,N),.5),np.full((N,N),.5),np.zeros((N,N)),np.zeros((N,N))]
def over(p,q):   # q on top of p
    a=q[3]>.5
    for i in range(3):p[i]=np.where(a,q[i],p[i])
    p[3]=np.maximum(p[3],q[3]);return p
def hole(r,parts,soil=.5,deep=1.,stones=70):
    s=np.full((N,N),9.)
    for x,y,a,b,t in parts:
        u=(X-x)*math.cos(t)+(Y-y)*math.sin(t);v=-(X-x)*math.sin(t)+(Y-y)*math.cos(t);s=np.minimum(s,(np.hypot(u/a,v/b)-1)*min(a,b))
    n1,n2,n3=noise(r,5),noise(r,16),noise(r,60,1.);s=s+.055*n1+.022*n2+.008*n3;d=sm(.0,.20,-s)*deep;g=noise(r,90,.9);p=blank()
    p[1]=np.clip(.5-.40*d*(1+.10*n2)+.045*g*(s<-.03),0,1);p[0]=np.clip(.52+.11*n2+.10*g-.34*sm(.10,.0,-s)*(s<0),0,1);p[2]=np.clip(sm(.05,.34,-s)*soil*(1+.35*n1)+.25*soil*(s>0),0,1);p[3]=(s<.022+.012*n3).astype(float)
    for _ in range(stones):   # crumbs around it
        x,y,a,b,t=parts[r.integers(len(parts))];e=r.uniform(0,6.3);f=1.08+abs(r.normal(0,.28));u,v=a*f*math.cos(e),b*f*math.sin(e);q=np.hypot(X-x-u*math.cos(t)+v*math.sin(t),Y-y-u*math.sin(t)-v*math.cos(t));z=r.uniform(.010,.026);m=(q<z)&(p[3]<.5)
        p[0][m]=r.uniform(.5,.95);p[1][m]=.5+.3*(1-(q[m]/z)**2);p[3][m]=1
    return p
def cracks(r,n,a=.8,b=.8,w=.0075,seed=0):   # cracked like a dried pond
    P=r.uniform(-1,1,(n,2));x,y=X+.025*noise(r,9),Y+.025*noise(r,9);D=np.sort(np.stack([np.hypot(x-q[0],y-q[1]) for q in P]),0)[:3];e=D[1]-D[0];env=np.hypot(X/a,Y/b)+.16*noise(r,5);l=w*(1.25-env)*2.2*(1+.35*noise(r,20));m=(e<np.maximum(l,0))&(env<1.05);p=blank();p[0]=np.where(m,.10,.5);p[1]=np.where(m,.30,.5);p[3]=m.astype(float);return p
def patch(r,x,y,a,b,t=0.,tone=.34,round_=.06,wob=.012,rim=.03,mott=.07,up=.06):   # laid later: another black, a seam around it
    u=(X-x)*math.cos(t)+(Y-y)*math.sin(t);v=-(X-x)*math.sin(t)+(Y-y)*math.cos(t);qx,qy=np.abs(u)-a+round_,np.abs(v)-b+round_;s=np.hypot(np.maximum(qx,0),np.maximum(qy,0))+np.minimum(np.maximum(qx,qy),0)-round_+wob*noise(r,6)+wob*.35*noise(r,30)
    p=blank();n=noise(r,7);p[0]=np.clip(tone+mott*n+.04*noise(r,50,1.),0,1);k=(s>-rim*(1+.5*noise(r,14)))&(noise(r,5)>-.7);p[0]=np.where(k,np.minimum(p[0],tone*.42),p[0]);p[1]=.5+up*sm(0,.05,-s);p[3]=(s<0).astype(float);return p
def strip(r):   # a trench filled up again; the picture gets stretched ten times along it
    e=.03*noise(r,5)[:,:1]+.018*noise(r,60,.6)[:,:1];f=.03*noise(r,5)[:,:1]+.018*noise(r,60,.6)[:,:1];s=np.maximum(np.maximum(X-.82-e,-X-.82-f),np.abs(Y)-.965);n=noise(r,6);p=blank();p[0]=np.clip(.36+.07*n+.05*noise(r,50,1.),0,1);k=np.maximum(X-.82-e,-X-.82-f)>-.13*(1+.5*noise(r,20)[:,:1]);p[0]=np.where(k|(np.abs(Y)>.955),.15,p[0]);p[1]=.5+.05*sm(0,.1,-s);p[3]=(s<0).astype(float);return p
def seam(r,w=.075,side=None):   # a crack filled with tar, running along
    a=np.cumsum(r.normal(size=N));from_=np.linspace(0,1,N);a=a-a[0]-(a[-1]-a[0])*from_;k=np.exp(-np.linspace(-3,3,61)**2);a=np.convolve(np.pad(a,30,'edge'),k/k.sum(),'valid');a=a/np.abs(a).max()*.55;d=np.abs(X-a[:,None]);l=w*(1+.28*noise(r,9))*sm(1.,.82,np.abs(Y));m=d<l
    if side is not None:
        i=int(N*side);b=a[i]+(np.arange(N)-i)/N*1.5*(1 if a[i]<0 else -1);m|=(np.abs(X-(b+.05*a)[:,None])<l*.8)&(np.arange(N)[:,None]>i)&(np.arange(N)[:,None]<i+N*.26)
    p=blank();p[0]=np.where(m,.05,.5);p[1]=np.where(m,.56,.5);p[3]=m.astype(float);return p
def paint(out):
    from PIL import Image
    R=np.random.default_rng;c=[]
    c.append(hole(R(1),[(0,0,.52,.46,.2)],.35));c.append(hole(R(2),[(-.05,-.1,.34,.62,.25),(.15,.3,.30,.34,0)],.55))
    c.append(hole(R(3),[(-.38,-.34,.26,.30,.3),(.30,-.05,.33,.28,1.),(-.15,.45,.22,.26,0),(.48,.56,.13,.15,0)],.3,.8,60));c.append(hole(R(4),[(0,0,.66,.55,.5),(-.3,.3,.35,.3,0)],.95,.8,110))
    c.append(over(cracks(R(5),85,.92,.92),hole(R(6),[(.05,-.05,.36,.40,.3)],.45,.9,40)));c.append(cracks(R(7),95,.9,.95));c.append(over(cracks(R(8),70,.95,.85,.009),hole(R(9),[(-.3,.25,.20,.17,0),(.35,-.2,.15,.20,.5)],.3,.5,90)));c.append(hole(R(10),[(-.02,.0,.40,.78,.06),(.1,-.4,.42,.3,.4)],.7,.7,80))
    c.append(patch(R(11),0,0,.88,.90));c.append(patch(R(12),0,0,.80,.84,.1,.30,.55,.05,.02));c.append(over(patch(R(13),-.22,-.18,.66,.70,0,.44),patch(R(14),.32,.42,.52,.46,.03,.27)));c.append(patch(R(15),0,0,.86,.88,.02,.60,.12,.015,.075,.09))
    c.append(strip(R(16)));c.append(seam(R(18)));c.append(seam(R(21),.065,.38));c.append(over(patch(R(20),0,0,.86,.88,0,.33,.08,.02),hole(R(22),[(.3,-.42,.30,.26,.4),(-.45,.5,.18,.22,0)],.35,.55,50)))
    A=np.zeros((4*C,4*C,4),np.uint8)
    for i,p in enumerate(c):
        q=np.stack(p,-1);m=q[...,3:];q[...,:3]=q[...,:3]*m+.5*(1-m)*np.array([1,1,0]);q=q.reshape(C,S,C,S,4).mean((1,3));a=np.maximum(q[...,3:],1e-3);q[...,:3]=(q[...,:3]-(1-a)*np.array([.5,.5,0]))/a;e=np.minimum.reduce([np.arange(C),C-1-np.arange(C)]);q[...,3]*=(e[:,None]>1)&(e[None]>1);y,x=divmod(i,4);A[y*C:y*C+C,x*C:x*C+C]=np.clip(q*255+.5,0,255)
    Image.fromarray(A,'RGBA').save(out,optimize=True)
# ---------- where they lie
ROAD=('road','road2','road3','roadt','side')
def glb(f):   # node name, material name, points, pictures' places, triangles
    b=open(f,'rb').read();n=struct.unpack('<I',b[12:16])[0];J=json.loads(b[20:20+n]);B=b[28+n:]
    def acc(i):
        a=J['accessors'][i];v=J['bufferViews'][a['bufferView']];t={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4',5120:'i1',5122:'<i2'}[a['componentType']];w={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];o=v.get('byteOffset',0)+a.get('byteOffset',0);z=np.dtype(t).itemsize*w;s=v.get('byteStride',z)
        if s==z:return np.frombuffer(B,t,a['count']*w,o).reshape(-1,w)
        return np.lib.stride_tricks.as_strided(np.frombuffer(B,np.uint8,(a['count']-1)*s+z,o),(a['count'],z),(s,1)).copy().view(t).reshape(-1,w)
    for q in J['nodes']:
        if 'mesh' not in q:continue
        for p in J['meshes'][q['mesh']]['primitives']:
            P=acc(p['attributes']['POSITION']).astype(float)*np.array(q.get('scale',[1,1,1]))+np.array(q.get('translation',[0,0,0]));yield q.get('name',''),J['materials'][p['material']]['name'].split('.')[0] if 'material' in p else '',np.c_[P[:,0],-P[:,2],P[:,1]],acc(p['attributes']['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in p['attributes'] else None,acc(p['indices']).reshape(-1,3).astype(int)
def ground(f):   # height of the land, from the tiles of way.py
    b=open(f,'rb').read();D={}
    if len(b)<5:return lambda p:0.
    b=zlib.decompress(b[4:])
    for o in range(0,len(b),6+50+65*65):i,j,_=struct.unpack('<hhh',b[o:o+6]);D[i,j]=np.frombuffer(b,'<i2',25,o+6).reshape(5,5)*.02
    def z(p):
        i,j=int(p[0]//64),int(p[1]//64)
        return float(D[i,j][min(4,round((p[1]-j*64)/16)),min(4,round((p[0]-i*64)/16))]) if (i,j) in D else float(p[2])
    return z
# per 1000 m2: groups of potholes, patches, cracked spots, tar seams
MAIN=(1.5,2.9,1.0,1.5);TOWN=(2.2,3.6,1.5,1.1);SIDE=(6.,5.,4.5,.5);DECK=(.25,1.5,.3,.9)
def place(A,k,RT):
    import shapely
    r=np.random.default_rng(9000+k);T=[];U=[];M=[];O=[];L=[]
    for f in sorted(glob.glob(f'{A}/sec/s{k:02d}[abc]*.glb')):
        for n,m,P,uv,F in glb(f):
            t=P[F];c=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);l=np.linalg.norm(c,axis=1);ok=(l>1e-3)&(np.abs(c[:,2])>.80*l)
            if not ok.any():continue
            T.append(t[ok]);U.append(uv[F][ok] if uv is not None else np.zeros((ok.sum(),3,2)));M+=[m]*int(ok.sum());O+=[n[:2]]*int(ok.sum());L.append(l[ok]/2)
    out=open(f'{A}/sec/s{k:02d}h.bin','wb')
    if not T:
        out.write(struct.pack('<I',0));open(f'{A}/sec/s{k:02d}t.bin','wb').write(struct.pack('<I',0));return k,0,0
    T=np.vstack(T);U=np.vstack(U);M=np.array(M);O=np.array(O);L=np.concatenate(L);road=np.isin(M,ROAD);tree=shapely.STRtree(shapely.polygons(T[:,:,:2]));gz=ground(f'{A}/sec/s{k:02d}r.bin')
    E1,E2=T[:,1]-T[:,0],T[:,2]-T[:,0];D_=E1[:,0]*E2[:,1]-E1[:,1]*E2[:,0]
    def look(p):   # surfaces above and below places (x, y): place number, triangle, height
        i,j=tree.query(shapely.points(p),predicate='intersects');d=p[i]-T[j,0,:2];a=(d[:,0]*E2[j,1]-d[:,1]*E2[j,0])/D_[j];b=(E1[j,0]*d[:,1]-E1[j,1]*d[:,0])/D_[j];return i,j,T[j,0,2]+a*E1[j,2]+b*E2[j,2]
    ids=np.flatnonzero(road);w=L[ids];cls=np.where(O[ids]=='hw',0,1);h=np.array([t[:,2].mean()-gz(t.mean(0)) for t in T[ids]]);I=[]
    def along(j,p):   # which way the road runs there
        a,b=U[j,1]-U[j,0],U[j,2]-U[j,0];d=a[0]*b[1]-a[1]*b[0]
        if abs(d)>1e-9:
            u=(E1[j]*b[1]-E2[j]*a[1])/d;v=(E2[j]*a[0]-E1[j]*b[0])/d;v=v[:2]/max(1e-9,np.hypot(*v[:2]));u=u[:2]/max(1e-9,np.hypot(*u[:2]))
            if abs(v@np.array([0,1.]))<.9995 or abs(u@np.array([1.,0]))<.9995:return v
        i=int(np.hypot(RT[:,0]-p[0],RT[:,1]-p[1]).argmin());d=RT[min(i+1,len(RT)-1)]-RT[i];return d/max(1e-6,np.hypot(*d)) if 0<np.hypot(*d)<50 else np.array([0,1.])
    def put(j,p,z,cell,a,b,turn=0.,tone=1.,wet=0,tight=.75):   # a metres across, b along; only if all of it lies flat on the road and nothing covers it
        v=along(j,p);c,s=math.cos(turn),math.sin(turn);v=np.array([v[0]*c-v[1]*s,v[0]*s+v[1]*c]);u=np.array([v[1],-v[0]]);G=np.array([(x,y) for y in(-.5,-.17,.17,.5) for x in(-.5,0,.5)]) if b>2.5 else np.array([(x,y) for y in(-.5,0,.5) for x in(-.5,0,.5)]);Q=p+G[:,:1]*a*u+G[:,1:]*b*v;i,t,q=look(Q);zs=np.full(len(Q),np.nan)
        for n in range(len(Q)):
            e=i==n;e_=e&road[t]&(np.abs(q-z)<.12*max(a,b)+.05)
            if not e_.any():return False
            zs[n]=q[e_].max()
            if (e&(q>zs[n]+.10)&(q<zs[n]+1.6)).any():return False
        N_=np.linalg.lstsq(np.c_[G[:,0]*a,G[:,1]*b,np.ones(len(G))],zs,rcond=None);g=N_[0]
        if np.abs(np.c_[G[:,0]*a,G[:,1]*b,np.ones(len(G))]@g-zs).max()>.022:return False
        R=max(a,b)*.5
        for o in I:
            if abs(o[0]-p[0])+abs(o[1]-p[1])>18 or abs(o[2]-z)>1.5:continue
            # distance along and across, both taken as boxes
            d=p-o[:2];x,y=abs(d@o[4]),abs(d@o[3]);x2,y2=abs(d@u),abs(d@v)
            if x<(o[5]+a)*.5*tight+.05 and y<(o[6]+b)*.5*tight+.05 or x2<(o[5]+a)*.5*tight and y2<(o[6]+b)*.5*tight:return False
        I.append((p[0],p[1],g[2],v,u,a,b,g[0],g[1],cell,tone,wet));return True
    def spot(c,up):
        m=(cls==c)&((h>3.)==up);q=w*m
        if not q.sum():return None
        j=ids[r.choice(len(ids),p=q/q.sum())];a,b=r.random(2)
        if a+b>1:a,b=1-a,1-b
        p=T[j,0]+a*E1[j]+b*E2[j];return j,p[:2],p[2]
    for c in(0,1):
        for up in(False,True):
            ar=w[(cls==c)&((h>3.)==up)].sum()/1000;n=DECK if up else SIDE if c else TOWN if k>=59 else MAIN
            if not ar:continue
            for _ in range(r.poisson(n[0]*ar)):   # potholes, often several in a row
                for _ in range(4):
                    s=spot(c,up);j,p,z=s;v=along(j,p);ok=False
                    for q in range(1+min(5,int(r.exponential(1.3 if c else 1.)))):
                        o=v*r.normal(0,1.9)*(q>0)+np.array([v[1],-v[0]])*r.normal(0,.8)*(q>0);e=r.uniform(.55,1.5)*(1.1 if c else .95);kind=int(r.choice([0,1,2,3,4,7],p=[.24,.20,.16,.14,.16,.10]));e*=1.45 if kind in(2,3,4) else 1.
                        ok|=put(j,p+o,z,kind,e*r.uniform(.85,1.15),e*r.uniform(.85,1.25),r.normal(0,.35),r.uniform(.85,1.12),int(kind in(0,1,3,7) and r.random()<(.20 if c else .10)))
                    if ok:break
            for _ in range(r.poisson(n[1]*ar)):   # patches: squares cut out neatly, blobs thrown in, trenches for pipes and cables
                for _ in range(5):
                    j,p,z=spot(c,up);q=r.random();tone=r.uniform(.80,1.25)
                    if q<.66:kind=int(r.choice([8,9,10,11,15],p=[.34,.20,.16,.20,.10]));a=r.uniform(.8,3.);ok=put(j,p,z,kind,a,a*r.uniform(.8,2.4),r.normal(0,.03) if kind!=9 else r.normal(0,.4),tone)
                    elif q<.80:ok=put(j,p,z,12,r.uniform(.35,.7),r.uniform(5,11),r.normal(0,.01),tone)   # along the road
                    else:ok=put(j,p,z,12,r.uniform(.35,.8),r.uniform(2.6,7.),math.pi/2+r.normal(0,.05),tone)   # across it
                    if ok:break
            for _ in range(r.poisson(n[2]*ar)):
                for _ in range(4):
                    j,p,z=spot(c,up);a=r.uniform(1.1,2.6)
                    if put(j,p,z,int(r.choice([5,5,6])),a,a*r.uniform(1.,1.9),r.normal(0,.2)):break
            for _ in range(r.poisson(n[3]*ar)):
                for _ in range(4):
                    j,p,z=spot(c,up)
                    if put(j,p,z,int(r.choice([13,14])),r.uniform(.8,1.5),r.uniform(5,12),r.normal(0,.06)+(math.pi/2 if r.random()<.2 else 0)):break
    trash(A,k,r,T,road,O,L,look,along,h,ids,cls)
    B=np.zeros((len(I),16),np.float32)
    for i,(x,y,z,v,u,a,b,gx,gy,cell,tone,wet) in enumerate(I):   # columns of the matrix in the game's axes: across, up, back
        X_=np.array([u[0]*a,gx*a,-u[1]*a]);Z_=-np.array([v[0]*b,gy*b,-v[1]*b]);N_=np.cross(Z_/b,X_/a);N_/=np.linalg.norm(N_);B[i,:12]=np.c_[X_,N_,Z_,[x,z,-y]].ravel();B[i,12:]=(tone,tone,tone,(cell+.5+16*wet)/32)
    b=B.tobytes();out.write(struct.pack('<I',len(b))+zlib.compress(b,9));return k,len(I),sum(1 for o in I if o[9]<8 and o[9] not in(5,6))
# litter: how many scatters and dumps along 1000 m2 of road
FLAT=dict(main=5.,town=13.,side=13.,deck=1.6);DUMP=dict(main=0.,town=.9,side=.9,deck=0.)
def trash(A,k,r,T,road,O,L,look,along,h,ids,cls):   # two lists of places: flat pictures of scattered scraps (game/assets/litter.png), and loose handfuls of bags, bottles and paper
    w=L[ids];a,b=[],[];E1,E2=T[:,1]-T[:,0],T[:,2]-T[:,0]
    def edge(m):   # a place at the edge of the tarmac, the way the road runs there and the way out
        q=w*m;j=ids[r.choice(len(ids),p=q/q.sum())];s,t=r.random(2)
        if s+t>1:s,t=1-s,1-t
        p=T[j,0]+s*E1[j]+t*E2[j];v=along(j,p[:2]);u=np.array([v[1],-v[0]])*(1 if r.random()<.5 else -1);d=np.arange(.3,13,.3);i,c,z=look(p[:2]+u*d[:,None]);ok=np.zeros(len(d),bool);ok[i[road[c]&(np.abs(z-p[2])<.9)]]=1;n=int(np.argmin(ok)) if not ok.all() else -1
        return None if n<0 else (p[:2]+u*d[n],v,u,p[2])
    def lie(p,v,u,z,s,dev,top=.5):   # flat on whatever is uppermost there
        G=np.array([(0,0),(-.4,-.4),(.4,-.4),(-.4,.4),(.4,.4)])*s;i,c,q=look(p+G[:,:1]*u+G[:,1:]*v);zs=np.full(5,np.nan)
        for n in range(5):
            e=q[(i==n)&(np.abs(q-z)<top)]
            if len(e):zs[n]=e.max()
        if np.isnan(zs).any() or (q[np.isin(i,[0])]>zs[0]+.05).any() and q[i==0].max()<zs[0]+2.:return None
        g=np.linalg.lstsq(np.c_[G,np.ones(5)],zs,rcond=None)[0];return None if np.abs(np.c_[G,np.ones(5)]@g-zs).max()>dev else g
    def add(l,p,v,u,g,s,col=None):
        t=r.uniform(0,6.28);c,q=math.cos(t),math.sin(t);e=u*c+v*q;f=v*c-u*q;ge,gf=g[0]*c+g[1]*q,g[1]*c-g[0]*q;X_=np.array([e[0],ge,-e[1]])*s;Z_=-np.array([f[0],gf,-f[1]])*s;N_=np.cross(Z_,X_);N_/=np.linalg.norm(N_);l.append([*np.c_[X_,N_*(s if col is None else 1.),Z_,[p[0],g[2],-p[1]]].ravel(),*(col or ())])
    for c in(0,1):
        for up in(False,True):
            m=(cls==c)&((h>3.)==up);ar=w[m].sum()/1000;n='deck' if up else 'side' if c else 'town' if k>=59 else 'main'
            if ar<=0:continue
            for _ in range(r.poisson(FLAT[n]*ar)):
                for _ in range(4):
                    e=edge(m)
                    if not e:continue
                    p,v,u,z=e;p=p+u*r.normal(-.1 if n=='main' else .35,.5 if n=='main' else .9);s=r.uniform(1.5,2.7);g=lie(p,v,u,z,s,.05)
                    if g is None:continue
                    t=r.uniform(.72,1.);add(a,p,v,u,g,s,(t,t*.97,t*.92,(r.integers(4)+.5)/8));
                    if r.random()<.30:
                        q=p+v*r.normal(0,.6)+u*r.normal(0,.3);g=lie(q,v,u,z,.9,.06)
                        if g is not None:add(b,q,v,u,g,r.uniform(.7,1.1))
                    break
            for _ in range(r.poisson(DUMP[n]*ar)):   # where people leave their rubbish
                for _ in range(8):
                    e=edge(m)
                    if not e:continue
                    p,v,u,z=e;p=p+u*r.uniform(.5,1.6);g=lie(p,v,u,z,1.6,.09)
                    if g is None:continue
                    for _ in range(r.integers(4,9)):
                        q=p+v*r.normal(0,1.1)+u*r.normal(0,.45);g=lie(q,v,u,z,.9,.09)
                        if g is not None:add(b,q,v,u,g,r.uniform(.8,1.35))
                    for _ in range(3):
                        q=p+v*r.normal(0,.8)+u*r.normal(0,.3);s=r.uniform(1.8,2.6);g=lie(q,v,u,z,s,.07)
                        if g is not None:t=r.uniform(.7,.95);add(a,q,v,u,g,s,(t,t*.97,t*.92,(r.integers(4)+.5)/8))
                    break
    f=np.r_[len(a),np.array(a).ravel(),np.array(b).ravel()].astype(np.float32).tobytes();open(f'{A}/sec/s{k:02d}t.bin','wb').write(struct.pack('<I',len(f))+zlib.compress(f,9))
def job(a):return place(*a)
if __name__=='__main__':
    if sys.argv[1]=='paint':paint(sys.argv[2])
    else:
        from multiprocessing import Pool
        A=sys.argv[2];a,b=map(int,sys.argv[3].split('-')) if len(sys.argv)>3 else (0,999);RT=np.fromfile(A+'/route.bin','<f4').reshape(-1,7)[:,[0,2]].astype(float)*[1,-1];ks=[k for k in range(a,b+1) if glob.glob(f'{A}/sec/s{k:02d}a*.glb')]
        with Pool(4) as p:L=p.map(job,[(A,k,RT) for k in ks],1)
        print('sections',len(L),'things on the road',sum(l[1] for l in L),'of them potholes',sum(l[2] for l in L),'most in one section',max(l[1] for l in L),'bytes',sum(os.path.getsize(f'{A}/sec/s{k:02d}{e}.bin') for k in ks for e in 'ht'))
