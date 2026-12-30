"""Builds the Jalukbari-Garchuk world from the surveyed corridor (corridor.json + nh27.py), Overture roads/buildings and
terrain tiles, exports GLB via Blender.   usage: python world.py <data dir> <terrain dir> <out dir>"""
import os,sys,json,math,numpy as np,shapely,pyarrow.parquet as pq,bpy
from pyproj import Transformer
from PIL import Image
from scipy.ndimage import gaussian_filter,gaussian_filter1d,map_coordinates
from scipy.spatial import cKDTree
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import nh27 as N
D,TD,OUT=sys.argv[1:4];rng=np.random.default_rng(27)
T=Transformer.from_crs(4326,32646,always_xy=True)
J=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'corridor.json')))
O=np.mean(J['mid'],0)
# ---------- terrain raster, resampled on a 10 m local grid
x0,x1,y0,y1=-2900,2900,-3600,3600;ST=10.
gx=np.arange(x0,x1+1,ST);gy=np.arange(y0,y1+1,ST)
tx=range(12363,12367);ty=range(6957,6962)
M=np.vstack([np.hstack([np.asarray(Image.open(f'{TD}/{a}_{b}.png').convert('RGB')).astype(float) for a in tx]) for b in ty])
M=M[...,0]*256+M[...,1]+M[...,2]/256-32768
from scipy.ndimage import median_filter,distance_transform_edt
bad=(M<35)|(M>450)|(np.abs(M-median_filter(M,15))>40)  # voids and spikes in the elevation tiles
print('bad elevation pixels',int(bad.sum()),'of',bad.size);M=M[tuple(distance_transform_edt(bad,return_distances=False,return_indices=True))]
inv=Transformer.from_crs(32646,4326,always_xy=True)
XX,YY=np.meshgrid(gx,gy);lo,la=inv.transform(XX+O[0],YY+O[1]);n=2**14*256
px=(lo+180)/360*n-12363*256;py=(1-np.arcsinh(np.tan(np.radians(la)))/math.pi)/2*n-6957*256
dem=map_coordinates(M,[py,px],order=1,mode='nearest')
nat=gaussian_filter(dem,3);base=gaussian_filter(dem,8);Z0=float(np.median(base));nat-=Z0;base-=Z0
def samp(F,x,y):
    x=np.asarray(x,float);r=map_coordinates(F,[(np.atleast_1d(y)-y0)/ST,(np.atleast_1d(x)-x0)/ST],order=1,mode='nearest')
    return r if x.ndim else float(r[0])
# ---------- the corridor: everything is measured from the middle of the median, left (towards Garchuk) positive
SP=4.;W=13.5;SW=3.1                       # sample step, carriageway width (3 lanes + shoulders), half width of a service road
g1=gaussian_filter1d
class Path:
    def __init__(s,X):
        s.X=np.asarray(X,float);s.n=len(s.X);s.s=np.r_[0,np.cumsum(np.hypot(*np.diff(s.X,axis=0).T))];t=np.gradient(s.X,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];s.T=t;s.L=np.c_[-t[:,1],t[:,0]]
H=Path(np.array(J['mid'])-O);st=np.array(J['st']);sta=1+np.interp(H.s,st,np.arange(len(st)))
sta=np.where(H.s<st[0],1+(H.s-st[0])/50,np.where(H.s>st[-1],len(st)+(H.s-st[-1])/50,sta))
within=lambda r:np.any([(sta>=a[0])&(sta<=a[1]) for a in r],0) if len(r) else np.zeros(H.n,bool)
lerp=lambda q:np.interp(sta,*np.array(q,float).T)
hz=g1(samp(base,*H.X.T),25,mode='nearest');lift=g1(lerp(N.LIFT),6,mode='nearest');lift[lift<.12]=0;dz=hz+lift
mw=g1(lerp(N.MEDIAN),3,mode='nearest');ed=mw+W                          # half median, outer edge of the carriageways
svL,svR=within(N.SERVICE_L),within(N.SERVICE_R)
SL=np.maximum(g1(np.where(svL,np.maximum(np.array(J['svL']),ed+7.2),ed+7.2),8,mode='nearest'),ed+6.6);SR_=np.maximum(g1(np.maximum(np.array(J['svR']),ed+7.2),8,mode='nearest'),ed+6.6)
KT=cKDTree(H.X)
def lat(p):   # nearest sample and signed distance from the median
    p=np.atleast_2d(p);d,i=KT.query(p);return i,((p-H.X[i])*H.L[i]).sum(1),d
allz=hz;d,ix=KT.query(np.c_[XX.ravel(),YY.ravel()],k=6);w=1/(d+2)**2
rz=((allz[ix]*w).sum(1)/w.sum(1)).reshape(XX.shape);ii,oo,_=lat(np.c_[XX.ravel(),YY.ravel()]);d=d[:,0].reshape(XX.shape)
hill=within([a[:2] for a in N.FOREST if a[2]=='L'])[ii]&(oo>0);n0,n1=np.where(hill,22,33).reshape(XX.shape),np.where(hill,34,75).reshape(XX.shape)
f=np.clip((d-n0)/n1,0,1);f=f*f*(3-2*f)
ter=(rz-.22)*(1-f)+nat*f
slope=np.hypot(*np.gradient(nat,ST))
# ---------- mesh helper
class Me:
    def __init__(s):s.v=[];s.f=[];s.uv=[];s.c=[];s.n=0
    def add(s,v,f,uv=None,c=(1,1,1)):
        v=np.asarray(v,float).reshape(-1,3);f=np.asarray(f,int);m=len(v)
        s.v.append(v);s.f.append(f+s.n);s.n+=m
        s.uv.append(np.zeros((m,2)) if uv is None else np.asarray(uv,float).reshape(-1,2))
        c=np.asarray(c,float);s.c.append(np.broadcast_to(c,(m,3)) if c.ndim==1 else c)
def tri(q):q=np.asarray(q);return np.vstack([q[:,[0,1,2]],q[:,[0,2,3]]])
def emit(name,parts,smooth=False):
    """parts: {material:Me}"""
    parts={k:m for k,m in parts.items() if m.n}
    if not parts:return
    V=[];F=[];U=[];C=[];MI=[];o=0;me=bpy.data.meshes.new(name)
    for i,(k,m) in enumerate(parts.items()):
        me.materials.append(bpy.data.materials.get(k) or bpy.data.materials.new(k))
        V+=m.v;ff=np.vstack(m.f)+o;F.append(ff);U+=m.uv;C+=m.c;MI.append(np.full(len(ff),i));o+=m.n
    V=np.vstack(V);F=np.vstack(F);U=np.vstack(U);C=np.vstack(C);MI=np.concatenate(MI);N=len(F)
    me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel().astype('f4'))
    me.loops.add(3*N);me.loops.foreach_set('vertex_index',F.ravel().astype('i4'))
    me.polygons.add(N);me.polygons.foreach_set('loop_start',(np.arange(N)*3).astype('i4'))
    me.polygons.foreach_set('material_index',MI.astype('i4'));me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth',np.full(N,smooth))
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',U[F.ravel()].ravel().astype('f4'))
    a=me.color_attributes.new('Col','BYTE_COLOR','CORNER');a.data.foreach_set('color_srgb',np.c_[C[F.ravel()],np.ones(3*N)].ravel().astype('f4'))
    ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob);return ob
bpy.ops.wm.read_factory_settings(use_empty=True)
# ---------- terrain meshes
noise=gaussian_filter(rng.normal(size=ter.shape),4);noise/=noise.std()
fine=np.array([.40,.50,.24]);dry=np.array([.53,.54,.32]);forest=np.array([.24,.34,.17]);dirt=np.array([.50,.50,.34])
k1=np.clip(.5+noise*.35,0,1)[...,None];col=fine*(1-k1)+dry*k1
k2=np.clip((slope-.10)/.12,0,1)[...,None];col=col*(1-k2)+forest*k2*(1+.12*noise[...,None])
k3=np.clip(1-(d-20)/45,0,1)[...,None]*.85;col=np.clip(col*(1-k3)+dirt*k3,0,1)
wood=np.clip(gaussian_filter((hill.reshape(XX.shape)&(d<230)).astype(float),1.5),0,1)[...,None];col=col*(1-wood)+np.array([.17,.27,.12])*wood
fl_=np.clip((d-60)/80,0,1)[...,None];col=np.clip(col*(1-.45*fl_)+np.array([.34,.46,.21])*.45*fl_,0,1)
def grid(step,mask,name,ch,dz=0,sfx=''):
    I=np.arange(0,len(gy)-step,step);J=np.arange(0,len(gx)-step,step)
    cells={}
    for i in I:
        for j in J:
            if mask(d[i,j]):cells.setdefault((i//ch,j//ch),[]).append((i,j))
    for (a,b),q in cells.items():
        q=np.array(q);c=np.stack([q,q+[0,step],q+[step,step],q+[step,0]],1).reshape(-1,2)
        u,iv=np.unique(c,axis=0,return_inverse=True);iv=iv.reshape(-1,4);y,x=u.T
        m=Me();m.add(np.c_[gx[x],gy[y],ter[y,x]+dz],tri(iv),np.c_[gx[x],gy[y]]/12,col[y,x]);emit(f'{name}_{a}_{b}{sfx}',{'ground':m},True)
grid(1,lambda v:v<480,'terrain',50,sfx='-col');grid(4,lambda v:v>=445,'far',200,-1.5)
# ---------- ribbons along a path.  a point is (offset, absolute height); walking left to right over the top gives outward normals
def strip(m,A,B,uA,uB,s,vs,c=(1,1,1)):
    n=len(A);v=np.stack([A,B],1).reshape(-1,3);i=np.arange(n-1)*2
    if isinstance(c,tuple) and len(c)==2:c=np.stack(c,1).reshape(-1,3)
    m.add(v,tri(np.c_[i,i+1,i+3,i+2]),np.stack([np.c_[np.full(n,uA),s/vs],np.c_[np.full(n,uB),s/vs]],1),c)
def runs(b):
    e=np.flatnonzero(np.diff(np.r_[0,b.astype(int),0]));return [(a,z) for a,z in zip(e[::2],e[1::2]) if z-a>1]
OB={};CH=100
def rib(P,ob,mt,o1,z1,o2,z2,mask=None,u=(0,1),vs=4.,c=(1,1,1),step=2):
    full=lambda a:np.broadcast_to(np.asarray(a,float),(P.n,));o1,z1,o2,z2=map(full,(o1,z1,o2,z2));mask=np.ones(P.n,bool) if mask is None else mask
    for a,b in runs(mask):
        for k in range(a//CH,(b-2)//CH+1):
            i0,i1=max(a,k*CH),min(b-1,(k+1)*CH)
            if i1<=i0:continue
            I=np.unique(np.r_[np.arange(i0,i1,step),i1]);m=OB.setdefault((ob,k),{}).setdefault(mt,Me())
            cc=tuple(x[I] for x in c) if isinstance(c,tuple) and isinstance(c[0],np.ndarray) else c
            strip(m,np.c_[P.X[I]+P.L[I]*o1[I,None],z1[I]],np.c_[P.X[I]+P.L[I]*o2[I,None],z2[I]],u[0],u[1],P.s[I],vs,cc)
def prof(P,ob,mt,ctr,z,pts,mask=None,vs=4.,c=(1,1,1),step=2):
    l=np.r_[0,np.cumsum(np.hypot(*np.diff(np.array(pts,float),axis=0).T))];l/=l[-1]
    for i in range(len(pts)-1):rib(P,ob,mt,ctr+pts[i][0],z+pts[i][1],ctr+pts[i+1][0],z+pts[i+1][1],mask,(l[i],l[i+1]),vs,c,step)
def boxm(m,c,s,yaw=0.,col=(1,1,1),uv=1.):
    x,y,z=np.array(s)/2;ca,sa=math.cos(yaw),math.sin(yaw);q=np.array([[a*x,b*y,e*z] for e in(-1,1) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))])
    v=np.c_[q[:,0]*ca-q[:,1]*sa+c[0],q[:,0]*sa+q[:,1]*ca+c[1],q[:,2]+c[2]]
    F=[[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],[4,5,6,7],[3,2,1,0]];D_=[(s[0],s[2]),(s[1],s[2]),(s[0],s[2]),(s[1],s[2]),(s[0],s[1]),(s[0],s[1])]
    for f,(a,b) in zip(F,D_):m.add(v[f],[[0,1,2],[0,2,3]],np.array([[0,0],[a,0],[a,b],[0,b]])*uv,col)
def get(ob,k,mt):return OB.setdefault((ob,k),{}).setdefault(mt,Me())
PROP={}
def prop(n,p,z,yaw,sc=1.):PROP.setdefault(n,[]).append([round(float(v),2) for v in(p[0],z,-p[1],yaw,sc)])
yawT=np.arctan2(H.T[:,1],H.T[:,0])-math.pi/2      # turn about the vertical so that a model's +Y (forward) follows the road
def every(gap,mask,off,z,name,jit=0.,p=1.,flip=0.,start=0.,sc=None):
    off=np.broadcast_to(np.asarray(off,float),(H.n,));
    for q in np.arange(start,H.s[-1],gap):
        q=q+rng.uniform(-jit,jit);i=int(np.clip(np.searchsorted(H.s,q),0,H.n-1))
        if mask[i] and rng.random()<p:prop(name,H.X[i]+H.T[i]*(q-H.s[i])+H.L[i]*(off[i]+rng.uniform(-jit,jit)*.12),z[i],yawT[i]+flip+rng.uniform(-jit,jit)*.05,1. if sc is None else rng.uniform(*sc))
JB=[(.30,0),(.27,.10),(.15,.34),(.10,.88),(-.10,.88),(-.15,.34),(-.27,.10),(-.30,0)]
KB=[(.16,-.02),(.15,.20),(-.15,.20),(-.16,-.02)]
openg=within(N.OPENINGS);up=lift>.3
has=lambda R,w:within([a[:2] for a in R if w in a[2].split()])
# ---------- carriageways.  vertex colour: red = standing water, green = clean dark deck, blue = 1
wet=g1(within(N.WATER).astype(float),2);wetin=g1(within([(144.6,146.3)]).astype(float),2);deck=g1((lift>.6).astype(float),4)
C3=lambda r:np.c_[np.clip(r,0,1)*np.ones(H.n),deck,np.ones(H.n)]
for sd in(1,-1):
    cols=[(0,wet if sd>0 else 0),(1.3,wet*.9 if sd>0 else 0),(3.4,0),(W-4.4,0),(W-2.2,wetin*.8 if sd>0 else 0),(W,0)]
    for (a,ca),(b,cb) in zip(cols,cols[1:]):
        A,B=(ed-a,ed-b) if sd>0 else (-(ed-b),-(ed-a));ua,ub=a/W,b/W;ca,cb=C3(ca),C3(cb)
        rib(H,'hw','road',A,dz,B,dz,None,(ua,ub) if sd>0 else (ub,ua),12.,(ca,cb) if sd>0 else (cb,ca),1)
    E=sd*ed;R=N.LEFT if sd>0 else N.RIGHT;S,sv=(SL,svL) if sd>0 else (-SR_,svR);sg=lambda a,b:(a,b) if sd>0 else (b,a)
    def rb(ob,mt,o1,z1,o2,z2,*k,**q):(rib(H,ob,mt,o1,z1,o2,z2,*k,**q) if sd>0 else rib(H,ob,mt,o2,z2,o1,z1,*k,**q))      # outer point first
    jb=has(R,'jersey')|(up&~has(R,'jersey'));kb=has(R,'kerb')&~jb;prof(H,'hw','jersey',E+sd*.34,dz,JB,jb)
    prof(H,'kb','kerb',E+sd*.16,dz,KB,kb,vs=4.)
    # raised deck: retaining wall, or an open span over a cross road
    o=E+sd*.66;rb('kb','slab',o,dz+.02,E+sd*.6,dz+.02,up);wall=up&~openg
    for zt,zb,mk in((dz+.02,hz-.4,wall),(dz+.02,dz-1.5,up&openg)):
        if sd>0:rib(H,'hw','wall',o,zb,o,zt,mk,(0,1),3.,(.80,.79,.75))
        else:rib(H,'hw','wall',o,zt,o,zb,mk,(0,1),3.,(.80,.79,.75))
    # verge, service road and its outer edge
    si,so=S-sd*(SW+.25),S+sd*(SW+.25);gnd=hz-.03;vz=np.where(kb,hz+.15,hz-.02);vi=np.where(kb,E+sd*.30,np.where(up,E+sd*.6,E+sd*.6))
    ap=~(kb|jb)&~up;dry=np.array([.50,.47,.31]);mix_=np.repeat((dry*np.ones(3))[None],H.n,0)*(1+.10*rng.normal(size=(H.n,1)));mix_=g1(mix_,2,axis=0)
    vend=np.where(sv,si,E+sd*8.);rb('vg','ground',vend,vz-.02,vi,vz,~ap,(0,1),4.,(mix_,mix_))
    rb('sv','side',vend,gnd+.02,E,dz,ap,(.1,.9),12.)                       # paved mouth where the kerb is broken
    prof(H,'kb','kerb',S-sd*(SW+.12),hz-.02,[(.12,-.04),(.12,.17),(-.12,.17),(-.12,-.04)],sv&kb,vs=4.)
    rb('sv','side',so,gnd,si,gnd,sv,(0,1),12.)
    rb('sv','path',S+sd*(SW+3.6),gnd-.10,so,gnd+.02,sv,(0,1),4.,(.86,.80,.70));rb('sv','path',S+sd*(SW+6.5),gnd-.55,S+sd*(SW+3.6),gnd-.10,sv,(0,1),4.,(.86,.80,.70))
    # what stands on the edge
    m=has(R,'panel');rb('fc','panel',E+sd*.36,dz+.84,E+sd*.36,dz+2.25,m,(0,1),4.)
    m=has(R,'pipe')|(jb&up&~has(R,'panel'));prof(H,'fc','steel',E+sd*.34,dz+1.18,[(.05,0),(0,.05),(-.05,0),(0,-.05),(.05,0)],m,c=(.62,.63,.62));every(4.,m,E+sd*.34,dz+.86,'stub')
    m=has(R,'wbeam');prof(H,'hw','steel',E+sd*.62,dz,[(.04,.86),(-.03,.80),(-.03,.72),(.04,.68),(-.03,.62),(-.03,.54),(.04,.48)][::1],m,c=(.74,.74,.72));every(3.,m,E+sd*.70,dz,'wpost')
    m=has(R,'hoard');rb('fc','tin',E+sd*.75,dz,E+sd*.72,dz+2.3,m,(0,1),2.4,(.22,.42,.80))
# underside and piers of the open spans
rib(H,'hw','slab',-(ed+.6),dz-1.5,ed+.6,dz-1.5,up&openg,(0,6),4.,(.55,.55,.53))
for a,b in N.OPENINGS:
    i0,i1=np.searchsorted(sta,[a,b])
    for i in(i0,i1):
        if lift[i]<2:continue
        for k in(1,-1):   # abutment wall across the road
            q=H.X[i];y=yawT[i];boxm(get('hw',i//CH,'slab'),[*(q-H.T[i]*(-.4 if i==i1 else .4)),(hz[i]+dz[i])/2-.3],(2*ed[i]+1.2,.8,lift[i]+.4),y,(.74,.73,.69))
    for i in range(i0+5,i1-3,6):
        if lift[i]<2:continue
        for o in(-10.5,-3.8,3.8,10.5):boxm(get('hw',i//CH,'slab'),[*(H.X[i]+H.L[i]*o),(hz[i]+dz[i])/2-1.2],(1.3,1.5,lift[i]-2.1),yawT[i],(.76,.75,.71))
        boxm(get('hw',i//CH,'slab'),[*H.X[i],dz[i]-1.95],(2*ed[i]-1,1.9,.9),yawT[i],(.76,.75,.71))
# ---------- median
M_=N.MID;none=np.zeros(H.n)
pl=has(M_,'planted');jm=has(M_,'jersey');fd=has(M_,'faded');pn=has(M_,'plain');flat=~(pl|jm|fd|pn)
rib(H,'vg','path',mw,dz+.01,-mw,dz+.01,~pl,(0,1),4.,(.86,.82,.74))
prof(H,'hw','jersey',none,dz,JB,jm);prof(H,'hw','jersey',none,dz,JB,fd,c=(.80,.79,.76));prof(H,'hw','slab',none,dz,JB,pn,c=(.82,.81,.78))
for sd in(1,-1):prof(H,'kb','kerb',sd*(mw-.16),dz,KB,pl|(flat&(mw>.7)))
soil=np.repeat(np.array([[.52,.44,.30]]),H.n,0)*(1+.08*rng.normal(size=(H.n,1)));rib(H,'vg','ground',mw-.3,dz+.16,-(mw-.3),dz+.16,pl,(0,1),4.,(soil,soil));rib(H,'vg','path',mw-.3,dz+.18,-(mw-.3),dz+.18,flat&(mw>.7),(0,1),4.,(.8,.78,.72))
prof(H,'fc','steel',none,dz+1.18,[(.05,0),(0,.05),(-.05,0),(0,-.05),(.05,0)],has(M_,'pipe'),c=(.62,.63,.62));every(4.,has(M_,'pipe'),0,dz+.86,'stub')
for k,c in(('tan',(.50,.40,.29)),('brown',(.33,.24,.18)),('dark',(.13,.15,.13))):
    m=has(M_,k);rib(H,'fc','fence',0,dz+.90,0,dz+1.98,m,(0,1),2.4,c);prof(H,'fc','steel',none,dz+1.98,[(.045,0),(.045,.06),(-.045,.06),(-.045,0)],m,c=c);every(2.4,m,0,dz+.88,'fpost_'+k)
m=has(M_,'fence');rib(H,'fc','fence',0,dz+.16,0,dz+1.3,m,(0,1),2.4,(.5,.5,.48))
m=has(M_,'wbeamR');prof(H,'hw','steel',-(mw-.35),dz+.16,[(.04,.70),(-.03,.64),(-.03,.56),(.04,.52),(-.03,.46),(-.03,.38),(.04,.32)],m,c=(.74,.74,.72));every(3.,m,-(mw-.28),dz+.1,'wpost')
every(9.,has(M_,'posts'),0,dz+np.where(jm,.86,.1),'dpost')
every(3.4,has(M_,'guards'),.6,dz+.16,'guard',1.,.75,sc=(.8,1.1));every(2.6,pl&~has(M_,'trees'),-.3,dz+.14,'shrub',1.,.5,sc=(.6,1.2))
# ---------- road paint laid just above the asphalt
def decal(mt,a,b,o1,o2,vs,u=(0,1),h=.018,c=(1,1,1)):
    i0,i1=np.searchsorted(sta,[a,b]);m=np.zeros(H.n,bool);m[i0:max(i1,i0+2)]=1;s0=H.s[i0];k=H.s.copy();H.s=H.s-s0;rib(H,'dk',mt,o1,dz+h,o2,dz+h,m,u,vs,c,1);H.s=k
for a,k in N.RED:   # red speed patches with lettering
    ln=5.4 if k=='goslow' else 3.2;s0=float(np.interp(a,sta,H.s));q=np.linspace(s0,s0+ln,4);at_=lambda v:np.interp(q,H.s,v);X=np.c_[at_(H.X[:,0]),at_(H.X[:,1])];Lq=np.c_[at_(H.L[:,0]),at_(H.L[:,1])];e_,m_,z_=at_(ed),at_(mw),at_(dz)+.03
    strip(get('dk',int(np.searchsorted(H.s,s0))//CH,'slow' if k=='goslow' else 'slow1'),np.c_[X+Lq*(e_-2.)[:,None],z_],np.c_[X+Lq*(m_+.5)[:,None],z_],0,1,q-s0,ln)
decal('bars',*N.BARS,ed-1.9,mw+.5,4.);decal('hatch',*N.HATCH,ed-.4,ed-5.4,6.);decal('gore',*N.GORE,ed-.3,ed-4.2,6.)
# ---------- things that repeat along the road
gl=lift<.3;fly=has(N.LEFT,'panel')
every(30.,gl&(sta>9.5)&~((sta>14.8)&(sta<15.9))&(~pl|(mw>1)),0,dz+.1,'lamp',start=6.)
for sd,S,sv in((1,SL,svL),(-1,-SR_,svR)):
    every(32.,fly,sd*(ed+.75),dz,'lamp1',flip=math.pi if sd>0 else 0.,start=11.)
    every(34.,gl&sv&(sta>20),S-sd*(SW+.9),hz,'lamp1s',flip=0. if sd>0 else math.pi,start=17.)
    every(90.,(sta<9),sd*(ed+1.3),hz,'mast',start=20.+40*(sd<0))
for a,b,dn in N.GUARDS:
    for q in(1.0,2.3):every(2.9,within([(a,b)])&has(N.LEFT,'kerb'),ed+q,hz+.13,'guard',.8,.86*dn,sc=(.8,1.15))
every(3.4,within([(36.5,89,),(111,137.5)])&has(N.RIGHT,'kerb'),-(ed+1.5),hz+.13,'guard',.9,.55,sc=(.8,1.1))
every(4.,has(N.LEFT,'kerb'),ed+1.7,hz+.12,'shrub',1.6,.35,sc=(.5,1.1));every(5.,has(N.RIGHT,'kerb'),-(ed+1.6),hz+.12,'shrub',1.6,.4,sc=(.5,1.1))
for sd,S,sv in((1,SL,svL),(-1,-SR_,svR)):   # parked along the service roads
    for q in np.arange(40.,H.s[-1]-40,17.):
        i=int(np.searchsorted(H.s,q))
        if sv[i] and sta[i]>16.5 and rng.random()<.36 and not 21<sta[i]<24:p=H.X[i]+H.L[i]*(S[i]+sd*(SW+1.1+rng.uniform(-.2,.5)));PROP.setdefault('park',[]).append([round(float(v),2) for v in(p[0],hz[i]-.02,-p[1],yawT[i]+(math.pi if sd<0 else 0)+rng.normal(0,.06))]+[int(rng.choice(8,p=[.22,.16,.14,.12,.14,.08,.07,.07]))])
POLES={}
for nm,sd,S in(('L',1,SL),('R',-1,SR_)):
    for q in np.arange(12.,H.s[-1],38.):
        i=int(np.searchsorted(H.s,q));o=sd*(S[i]+SW+2.4+rng.uniform(-.3,.6))
        if 9<sta[i]<13.6 or 21.6<sta[i]<22.9 or(sd>0 and 59<sta[i]<62.5):POLES.setdefault(nm,[]).append(None);continue
        p=H.X[i]+H.L[i]*o;prop('pole',p,hz[i]-.2,yawT[i]+rng.uniform(-.06,.06));POLES.setdefault(nm,[]).append([round(float(v),2) for v in(p[0],hz[i]-.2,-p[1])])
# ---------- billboards, gantries, signs
def pbox(i,o,h,c,s,mt='steel',col=(.42,.43,.44),ob='bb',fw=0.):boxm(get(ob,i//CH,mt),[*(H.X[i]+H.L[i]*(o+c[0])+H.T[i]*(fw+c[1])),h+c[2]],s,yawT[i],col)
def face(i,o,z,w,h,mt,to=-1,fw=0.,uv=(0,0,1,1),col=(1,1,1),ob='bb'):   # upright panel; to=-1 faces traffic heading for Garchuk
    c=H.X[i]+H.L[i]*o+H.T[i]*fw;r=-H.L[i]*(1 if to<0 else -1);v=[[*(c-r*w/2),z],[*(c+r*w/2),z],[*(c+r*w/2),z+h],[*(c-r*w/2),z+h]]
    get(ob,i//CH,mt).add(v,[[0,1,2],[0,2,3]],[[uv[0],uv[1]],[uv[2],uv[1]],[uv[2],uv[3]],[uv[0],uv[3]]],col)
for a,sd,o,w_,h_,b,k in N.BILL:
    i=int(np.searchsorted(sta,a));z=hz[i]-.2;o={'L':max(o,SL[i]+SW+2.5+w_/2) if o else 0,'R':-max(o,SR_[i]+SW+2.5+w_/2),'M':0}[sd]
    if sd=='M':pbox(i,0,z,(0,.4,b/2),(.5,.5,b));legs=[0]
    else:
        for x in np.linspace(-w_*.42,w_*.42,3):
            for y in(.35,2.3):pbox(i,o,z,(x,y,(b+h_)/2),(.18,.18,b+h_))
            for zz in np.arange(2.,b,3.):pbox(i,o,z,(x,1.3,zz),(.09,2.,.09))
        for zz in np.arange(2.,b,3.):pbox(i,o,z,(0,.35,zz),(w_*.84,.09,.09))
    if k=='lattice':
        for x in np.linspace(-w_/2,w_/2,max(3,int(w_/1.5))):pbox(i,o,z,(x,0,b+h_/2),(.08,.08,h_),col=(.50,.50,.49))
        for zz in np.linspace(b,b+h_,max(3,int(h_/1.5))):pbox(i,o,z,(0,0,zz),(w_,.08,.08),col=(.50,.50,.49))
    else:
        face(i,o,z+b,w_,h_,'dark' if k=='black' else k);face(i,o,z+b,w_,h_,'dark' if k=='black' else k,1,.12)
        pbox(i,o,z,(0,.3,b),(w_,.12,.16));pbox(i,o,z,(0,.3,b+h_),(w_,.12,.16))
for a,sd,cl,bd in N.GANTRY:
    i=int(np.searchsorted(sta,a));k=1 if sd=='S' else -1;c={'green':(.10,.34,.20),'blue':(.12,.25,.48)}[cl];a0,a1=k*(mw[i]-.1 if mw[i]>.9 else 0),k*(ed[i]+1.1);mid,wd=(a0+a1)/2,abs(a1-a0);z=dz[i]
    for o in(a0,a1):
        for y in(-.35,.35):pbox(i,o,z,(0,y,3.9),(.24,.24,7.8),col=c)
    for y in(-.35,.35):
        for zz in(6.3,7.7):pbox(i,mid,z,(0,y,zz),(wd,.14,.14),col=c)
    for x in np.linspace(-wd/2,wd/2,9):pbox(i,mid,z,(x,-.35,7.),(.09,.09,1.4),col=c)
    for q,s_ in enumerate(bd):face(i,mid+(q-(len(bd)-1)/2)*-6.6*k,z+5.9,6.1,1.92*1.12,s_,-1 if k>0 else 1,-.5*k)
for a,sd,k in N.SIGNS:
    i=int(np.searchsorted(sta,a));o=0 if sd=='M' else ed[i]+.9;z=dz[i]+.1
    if k in('board','blue'):
        for x in(-1.2,1.2):pbox(i,o,z,(x,.1,1.9),(.12,.12,3.8))
        face(i,o,z+2.,3.2,1.9,'sign_garchuk' if k=='board' else 'sign_stop',-1)
    else:pbox(i,o,z,(0,.08,1.5),(.09,.09,3.));face(i,o,z+2.3,1.,1.,'sign_80' if k=='s80' else 'sign_40',-1)
SHC={'red':((.62,.17,.13),'tin'),'blue':((.16,.30,.62),'tin'),'ads':((1,1,1),'adwall')}
for a,b,sd,k in N.SHEDWALL:
    c,mt=SHC[k];o=(SL if sd=='L' else -SR_)+(1 if sd=='L' else -1)*(SW+3.9);m=within([(a,b)]);rib(H,'sw',mt,o,hz-.3,o,hz+2.2,m,(0,1),8. if mt=='adwall' else 2.4,c)
wl=np.zeros((2,H.n),bool)
for j,(S,sd) in enumerate(((SL,1),(SR_,-1))):   # plain compound walls between the plots
    i=60
    while i<H.n-20:
        l=int(rng.integers(8,26))
        if rng.random()<.42 and sta[i]>16.5 and not(j==0 and(118<sta[i]<126 or 58<sta[i]<63 or 74.8<sta[i]<76)) and not 21.3<sta[i]<23.4:
            m=np.zeros(H.n,bool);m[i:i+l]=1;wl[j]|=m;o=sd*(S+SW+4.4);c=[(.78,.72,.60),(.80,.79,.75),(.70,.62,.52),(.86,.80,.55),(.62,.60,.56)][rng.integers(5)];rib(H,'sw','slab',o,hz-.4,o,hz+rng.uniform(1.6,2.3),m,(0,1),3.,c)
        i+=l+int(rng.integers(3,16))
# ---------- ramps, loops and the railway bridge that pass over or join the highway
def flyover(P,z,gz,w,fas,joined=(False,False),seed=0):
    v=z-gz;hi=v>.5;o=w/2+.55;ob='rp%d'%seed;rib(P,ob,'side',w/2,z,-w/2,z,None,(0,1),12.,step=1)
    for sd in(1,-1):
        i,off,_=lat(P.X+P.L*sd*(w/2+.3));q=hi&~((np.abs(off)<ed[i]+.7)&(np.abs(z-dz[i])<2.5));prof(P,ob,'jersey',sd*(w/2+.3)*np.ones(P.n),z,JB,q)
        for za,zb,m,c,mt in((z-1.7,z+.02,hi&(v>4.4),fas,'tin'),(gz-.5,z+.02,hi&(v<=4.6),(.80,.79,.75),'wall')):
            if sd>0:rib(P,ob,mt,o,za,o,zb,m,(0,1),3.,c)
            else:rib(P,ob,mt,-o,zb,-o,za,m,(0,1),3.,c)
    rib(P,ob,'slab',-o,z-1.7,o,z-1.7,hi&(v>4.4),(0,2),4.,(.5,.5,.48));last=-99
    for j in range(P.n):
        i,off,_=lat(P.X[j]);
        if v[j]>4.4 and P.s[j]-last>24 and(abs(off[0])>ed[i[0]]+2 or abs(off[0])<max(.4,mw[i[0]]-1)):
            last=P.s[j];y=math.atan2(P.T[j][1],P.T[j][0])-math.pi/2;boxm(get(ob,0,'slab'),[*P.X[j],(gz[j]+z[j])/2-1.4],(1.7,1.7,v[j]-2.4),y,(.78,.77,.73));boxm(get(ob,0,'slab'),[*P.X[j],z[j]-2.15],(w*.8,1.9,.9),y,(.78,.77,.73))
RP=[]
for r in pq.read_table(D+'/segment.parquet').to_pylist():
    if 'Ramp' not in ((r['names'] or {}).get('primary') or ''):continue
    RP.append(shapely.LineString(np.array(T.transform(*np.array(shapely.from_wkb(r['geometry']).coords)[:,:2].T)).T-O))
g=RP
for j,l in enumerate(sorted(g,key=lambda l:-l.length)):
    P=Path(shapely.get_coordinates(shapely.line_interpolate_point(l,np.linspace(0,l.length,max(8,int(l.length/5))))));P=Path(np.c_[g1(P.X[:,0],2,mode='nearest'),g1(P.X[:,1],2,mode='nearest')]);gz=g1(samp(ter,*P.X.T)+.1,4,mode='nearest');i,off,dd=lat(P.X)
    pin=[0.,0.];ex=[0.,0.];on=np.zeros(P.n,bool)   # a ramp stays level with the deck until it has left the carriageway
    for e in(0,1):
        k=0 if e==0 else -1
        if dd[k]<24 and lift[i[k]]>1.2:
            o=np.abs(off) if e==0 else np.abs(off)[::-1];q=int(np.argmax(o>ed[i[k]]+3.9));r=np.arange(P.n)<q;r=r if e==0 else r[::-1];on|=r;m_=q if e==0 else P.n-1-q;pin[e]=lift[i[m_]];ex[e]=P.s[m_] if e==0 else P.s[-1]-P.s[m_]
    v=np.minimum(7.6,np.minimum(pin[0]+.062*np.maximum(P.s-ex[0],0),pin[1]+.062*np.maximum(P.s[-1]-P.s-ex[1],0)));z=np.where(on,dz[i]-.05,g1(np.maximum(gz+v,gz+.05),3,mode='nearest'));cr=(np.abs(off)<ed[i])&~on&(lift[i]<4)
    if cr.any():print('  crosses the highway at station %.1f, clearance %.1f m'%(sta[i[cr]].mean(),(z-1.7-dz[i])[cr].min()))
    print('ramp',j,'%.0f m'%l.length,'pins',np.round(pin,1),'max %.1f'%v.max());flyover(P,z,gz,6.5,(.44,.24,.17),seed=j)
RL=None
for r in pq.read_table(D+'/segment.parquet').to_pylist():
    if r['subtype']!='rail':continue
    X=np.array(T.transform(*np.array(shapely.from_wkb(r['geometry']).coords)[:,:2].T)).T-O;l=shapely.LineString(X);x=l.intersection(shapely.LineString(H.X))
    if x.is_empty:continue
    x=np.array((x.geoms[0] if hasattr(x,'geoms') else x).coords[0]);i=KT.query(x)[1]
    if abs(sta[i]-22.3)<1.5:RL=(l,l.project(shapely.Point(x)),i)
l,q0,i=RL;q=np.arange(max(0,q0-620),min(l.length,q0+620),5.);P=Path(shapely.get_coordinates(shapely.line_interpolate_point(l,q)));gz=g1(samp(ter,*P.X.T),4,mode='nearest');q=q-q0;top=hz[i]+6.9;z=np.maximum(top-np.maximum(np.abs(q)-60,0)*.011,gz+.4);z=g1(z,5,mode='nearest');ii_,off,_=lat(P.X);span=np.abs(off)<SL[ii_]+SW+2;v=z-gz
print('railway bridge at station %.1f, span %d m'%(sta[i],5*span.sum()));RAIL=P.X
for sd in(1,-1):
    a,b=((sd*2.6,z-.3),(sd*(2.6+1.6*v),gz-.5));a,b=(b,a) if sd>0 else (a,b);rib(P,'rl','ground',*a,*b,~span,(0,1),4.,(.30,.40,.19))
rib(P,'rl','ground',2.6,z-.3,-2.6,z-.3,~span,(0,1),4.,(.50,.47,.42));rib(P,'rl','rail',1.5,z,-1.5,z,None,(0,1),3.);rib(P,'rl','slab',-2.6,z-1.,2.6,z-1.,span,(0,2),4.,(.5,.5,.5))
for sd in(1,-1):   # plate girders with stiffeners
    prof(P,'rl','steel',sd*2.75*np.ones(P.n),z-1.,[(.12,0),(.12,2.5),(-.12,2.5),(-.12,0)],span,vs=5.,c=(.70,.71,.69),step=1)
    for k in np.flatnonzero(span):
        for e in(0,2.5):
            if k<P.n-1:boxm(get('rl',k//CH,'steel'),[*(P.X[k]+P.T[k]*e+P.L[k]*sd*2.95),z[k]+.25],(.12,.12,2.4),math.atan2(P.T[k][1],P.T[k][0])-math.pi/2,(.60,.61,.60))
sk=np.flatnonzero(span)
for o in(0.,1.,-1.):
    k=sk[np.argmin(np.abs(off[sk]-o*(ed[i]+1.4)))];y=math.atan2(P.T[k][1],P.T[k][0])-math.pi/2;h=z[k]-1.-hz[i]
    for c,e in(((.62,.16,.13),0),((.86,.85,.82),1),((.62,.16,.13),2)):boxm(get('rl',k//CH,'slab'),[*P.X[k],hz[i]+h*(e+.5)/3],(4.6,1.3,h/3),y,c)
for k in(sk[0],sk[-1]):boxm(get('rl',k//CH,'slab'),[*P.X[k],(gz[k]+z[k])/2-.6],(7.5,2.,z[k]-gz[k]+.6),math.atan2(P.T[k][1],P.T[k][0])-math.pi/2,(.74,.73,.69))
RK=cKDTree(RAIL);RPX=np.vstack([shapely.get_coordinates(shapely.segmentize(l,6)) for l in g]);PK=cKDTree(RPX)
for (ob,k),m in OB.items():emit(f"{ob}_{k}{'-col' if ob in('hw','sv','sw','rl') or ob[:2]=='rp' or ob=='vg' else ''}",m,True)
# ---------- all other roads, draped
WD=dict(trunk=8.6,trunk_link=6,primary=8,primary_link=6,secondary=7,secondary_link=6,tertiary=6,residential=4.6,unclassified=4.6,living_street=4,service=3.6)
side={};RT=[]
for r in pq.read_table(D+'/segment.parquet').to_pylist():
    c=r['class'];lv=max([x['value'] for x in(r['level_rules'] or []) if x.get('value') is not None] or [0])
    g=shapely.from_wkb(r['geometry']);X=np.array(T.transform(*np.array(g.coords)[:,:2].T)).T-O
    if r['subtype']=='rail' and KT.query(X)[0].min()<450:c='rail'
    elif c=='trunk_link' or c=='trunk':c='trunk_link'
    elif c not in WD:continue
    if lv>0:continue
    s=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))]
    if s[-1]<6:continue
    q=np.linspace(0,s[-1],max(2,int(s[-1]/6)));X=np.c_[np.interp(q,s,X[:,0]),np.interp(q,s,X[:,1])]
    dd,ii=KT.query(X);ok=dd<450
    _,of,_=lat(X);edge=np.where(of>0,np.where(svL[ii],SL[ii]+SW+.5,ed[ii]+1),np.where(svR[ii],SR_[ii]+SW+.5,ed[ii]+1));ok&=(np.abs(of)>edge)|(openg[ii]&(c!='trunk_link'))
    if c=='rail':ok&=RK.query(X)[0]>6
    t=np.gradient(X,axis=0);t/=np.maximum(np.linalg.norm(t,axis=1),1e-6)[:,None];L=np.c_[-t[:,1],t[:,0]]
    w=WD.get(c,3.);RT.append((X[ok],w))
    h=.10 if c in('service','residential','unclassified','living_street') else .14
    A=X+L*w/2;B=X-L*w/2;zz=lambda p:samp(ter,*p.T)+h
    for i,j in runs(ok):
        m=side.setdefault((int(X[i][0]//600),int(X[i][1]//600)),{'side':Me(),'lane':Me(),'rail':Me()})
        g=slice(i,j);a=np.c_[A[g],zz(A[g])];b=np.c_[B[g],zz(B[g])]
        strip(m['rail' if c=='rail' else 'side' if w>5 else 'lane'],a,b,0,1,q[g],3 if c=='rail' else 12)
for k,m in side.items():emit(f'side_{k[0]}_{k[1]}',m)
SR=np.vstack([x for x,w in RT if len(x)]);SK=cKDTree(SR)
# ---------- buildings
import shapely.affinity
def frame(ch,pg,c,nx,l,b,fl,tc):   # building under construction: slabs, columns, some brick infill, green netting
    for k in range(1,fl+1):
        z=b+k*3.2
        for t in shapely.constrained_delaunay_triangles(pg).geoms:
            v=np.array(shapely.geometry.polygon.orient(t).exterior.coords)[:3];ch['slab'].add(np.c_[v,np.full(3,z)],[[0,1,2]],None,(.70,.69,.66));ch['slab'].add(np.c_[v[::-1],np.full(3,z-.25)],[[0,1,2]],None,(.45,.45,.43))
        for i in range(len(c)):
            if l[i]>.3:ch['slab'].add([[*c[i],z-.45],[*nx[i],z-.45],[*nx[i],z],[*c[i],z]],[[0,1,2],[0,2,3]],None,(.66,.65,.62))
    for i in range(len(c)):
        m=max(1,int(round(l[i]/4.2)));y=math.atan2(*(nx[i]-c[i])[::-1])
        for j in range(m):
            q=c[i]+(nx[i]-c[i])*(j/m)+(pg.centroid.coords[0]-c[i])*.02;boxm(ch['slab'],[*q,b+fl*1.6+.5],(.42,.42,fl*3.2+1.),y,(.62,.61,.58))
            for k in range(fl):
                r=rng.random();A,B_=c[i]+(nx[i]-c[i])*(j/m),c[i]+(nx[i]-c[i])*((j+1)/m);z=b+k*3.2
                if r<.42 or k==0 and r<.6:hh=rng.choice([1.,2.75,2.75]);ch['brick'].add([[*A,z],[*B_,z],[*B_,z+hh],[*A,z+hh]],[[0,1,2],[0,2,3]],[[0,0],[2,0],[2,hh/2],[0,hh/2]])
        if rng.random()<.35:
            o=np.array([(nx[i]-c[i])[1],-(nx[i]-c[i])[0]])/max(l[i],.1)*.6;z=b+3.2*rng.integers(1,max(2,fl-1));ch['net'].add([[*(c[i]+o),z],[*(nx[i]+o),z],[*(nx[i]+o),b+fl*3.2],[*(c[i]+o),b+fl*3.2]],[[0,1,2],[0,2,3]],[[0,0],[l[i]/3,0],[l[i]/3,fl],[0,fl]])
walls=np.array([[.93,.90,.82],[.90,.85,.75],[.96,.95,.92],[.86,.89,.88],[.92,.82,.75],[.88,.88,.87],[.95,.89,.72],[.82,.87,.92],[.88,.80,.78],[.86,.90,.82],[.95,.94,.92],[.80,.79,.76]])
tins=np.array([[.58,.34,.28],[.72,.72,.71],[.68,.67,.65],[.58,.50,.44],[.48,.56,.64],[.78,.76,.72],[.44,.54,.48]])
LD=np.array([[a[0]-O[0],a[1]-O[1]] for a in J['land']]);LK=cKDTree(LD);used=set();FAC=('house','flats','shop','tin','slab','plain','glassw','net','brick')
B={};cent=[];nb=0;moved=0
for w in pq.read_table(D+'/building.parquet',columns=['geometry','num_floors']).to_pylist():
    g=shapely.from_wkb(w['geometry'])
    if g.geom_type=='MultiPolygon':g=max(g.geoms,key=lambda q:q.area)
    c=np.array(g.exterior.coords)[:-1,:2];c=np.array(T.transform(*c.T)).T-O
    pc=c.mean(0);pr=(c.sum(0)+c[0])/(len(c)+1);dc,ic=KT.query(pc)
    if dc>420 or len(c)<3:continue
    pg=shapely.Polygon(c)
    if not pg.is_valid:continue
    pg=pg.simplify(.6);c=np.array(shapely.geometry.polygon.orient(pg).exterior.coords)[:-1];ar=pg.area
    q=shapely.get_coordinates(shapely.segmentize(pg.exterior,3));ii,of,_=lat(q);i0,o0,_=lat(pc);i0=i0[0];sd=1 if o0[0]>0 else -1;lim=((SL if sd>0 else SR_)[i0]+SW+1.6) if (svL if sd>0 else svR)[i0] else ed[i0]+3.5
    lo=(of*sd).min()
    if ar<14 or abs(o0[0])<lim-4 or lim-lo>9:continue
    if lo<lim:m=H.L[i0]*sd*(lim-lo);c=c+m;pc=pc+m;pg=shapely.affinity.translate(pg,*m);q=q+m;moved+=1
    if RK.query(q)[0].min()<9 or PK.query(q)[0].min()<6:continue
    near=max(lo,lim)-lim+8
    lk=LK.query(pr);land=J['land'][lk[1]] if lk[0]<.4 and lk[1] not in used else None
    h=rng.random();small=ar<190
    fl=w['num_floors'] or (1 if small and h<.78 else 2 if small else int(rng.choice([1,2,3,4,5],p=[.2,.25,.25,.2,.1])) if near<90 else int(rng.choice([1,2,3,4],p=[.35,.3,.25,.1])))
    fl=int(min(fl,12))
    if land:used.add(lk[1]);fl=land[2]
    elif near<60 and fl>5:fl=int(rng.choice([3,4,5]))
    Hh=3.2*fl;b=samp(ter,*c.T).min()-.4;zt=samp(ter,*pc)+Hh
    ch=B.setdefault((int(pc[0]//500),int(pc[1]//500),near<70),{k:Me() for k in FAC})
    tc=walls[rng.integers(len(walls))]*rng.uniform(.88,1.02);n=len(c);nx=np.roll(c,-1,0);l=np.hypot(*(nx-c).T);u0=0
    shop=near<26 and rng.random()<.72;mat='flats' if fl>=3 else 'house'
    if not land and near<60 and fl>=3 and rng.random()<.12:land=[0,0,fl,'frame',[.66,.66,.65]]
    if not land and near<40 and fl>=3 and rng.random()<.14:land=[0,0,fl,'glass',list(rng.choice([[.62,.70,.72],[.35,.36,.38],[.55,.40,.34],[.80,.82,.80]]))]
    ty=land[3] if land else None
    if land:tc=np.array(land[4]);tc=.12+.88*tc if ty not in('glass','show') else .45+.55*tc;shop=ty=='flats' and near<30;mat={'glass':'glassw','show':'glassw','shed':'slab'}.get(ty,'flats' if fl>=3 else 'house')
    if ty=='frame':frame(ch,pg,c,nx,l,b,fl,tc)
    for i in range(n):
        if l[i]<.2 or ty=='frame':continue
        nw=max(1,round(l[i]/3.2));zs=[(b,zt,mat)] if ty!='show' else [(b,b+3.6,'shop'),(b+3.6,b+4.6,'slab'),(b+4.6,zt-.9,'glassw'),(zt-.9,zt,'slab')]
        if shop:zs=[(b,b+3.6,'shop')]+([(b+3.6,zt,mat)] if zt>b+3.7 else [])
        for za,zb,mm in zs:
            o=rng.integers(4)/4;vh=1 if mm=='shop' else (zb-za)/12.8
            un=nw/4 if mm!='shop' else max(1,round(l[i]/4))/4
            ch[mm].add([[*c[i],za],[*nx[i],za],[*nx[i],zb],[*c[i],zb]],[[0,1,2],[0,2,3]],[[o,0],[o+un,0],[o+un,vh],[o,vh]],tc if mm!='shop' else (1,1,1))
    top=max(zt,b+3.6) if shop else zt
    rect=pg.minimum_rotated_rectangle
    if ty=='frame':cent.append(np.r_[pc,math.sqrt(ar)*.7]);nb+=1;continue
    if (fl<=2 or ty=='shed') and (ar<420 or ty=='shed') and rect.area and ar/rect.area>.8:
        q=np.array(shapely.geometry.polygon.orient(rect).exterior.coords)[:4]
        if np.hypot(*(q[1]-q[0]))<np.hypot(*(q[2]-q[1])):q=np.roll(q,-1,0)
        m0=q.mean(0);e=q-m0;q=m0+e*(1+.7/np.maximum(np.linalg.norm(e,axis=1),1)[:,None]);wd=np.hypot(*(q[2]-q[1]))
        r0=(q[3]+q[0])/2;r1=(q[1]+q[2])/2;rh=min(2.6,wd*.24);t=top-.1;tc2=tins[rng.integers(len(tins))]*rng.uniform(.8,1.05)
        v=[[*q[0],t],[*q[1],t],[*q[2],t],[*q[3],t],[*r0,t+rh],[*r1,t+rh]]
        ln=np.hypot(*(q[1]-q[0]))/2.4;sl=math.hypot(wd/2,rh)/4.8;o=rng.random()
        ch['tin'].add([v[i] for i in(0,1,5,4)],[[0,1,2],[0,2,3]],[[o,0],[o+ln,0],[o+ln,sl],[o,sl]],tc2);ch['tin'].add([v[i] for i in(2,3,4,5)],[[0,1,2],[0,2,3]],[[o,0],[o+ln,0],[o+ln,sl],[o,sl]],tc2)
        ch['slab'].add([v[i] for i in(3,0,4,1,2,5)],[[0,1,2],[3,4,5]],None,tc)
    else:
        for t in shapely.constrained_delaunay_triangles(pg).geoms:
            v=np.array(shapely.geometry.polygon.orient(t).exterior.coords)[:3];ch['slab'].add(np.c_[v,np.full(3,top)],[[0,1,2]],None,(.72,.70,.66))
        for i in range(n):  # parapet
            if l[i]>.3 and near<150:ch['slab'].add([[*c[i],top],[*nx[i],top],[*nx[i],top+.8],[*c[i],top+.8]],[[0,1,2],[0,2,3]],None,tc)
        if ty=='show' and near<45:   # name board across the front
            i=int(np.argmin(np.abs(((c+nx)/2-H.X[i0])@H.L[i0])-l*.05));k_=min(.46,5.5/l[i]);a_=c[i]+(nx[i]-c[i])*(.5-k_);b_=c[i]+(nx[i]-c[i])*(.5+k_);nn=np.array([(nx[i]-c[i])[1],-(nx[i]-c[i])[0]])/l[i]*.25;o=int(rng.integers(4))/4
            ch['shop'].add([[*(a_+nn),b+4.8],[*(b_+nn),b+4.8],[*(b_+nn),b+6.4],[*(a_+nn),b+6.4]],[[0,1,2],[0,2,3]],[[o+.01,.73],[o+.24,.73],[o+.24,.96],[o+.01,.96]])
        if fl>=3:  # rooftop water tank, very common here
            o=np.array(pg.representative_point().coords[0]);a=np.linspace(0,2*np.pi,9)[:-1];ring=o+np.c_[np.cos(a),np.sin(a)]*.9
            v=np.vstack([np.c_[ring,np.full(8,top)],np.c_[ring,np.full(8,top+1.8)]]);i=np.arange(8);j=(i+1)%8
            ch['plain'].add(v,np.vstack([tri(np.c_[i,j,j+8,i+8]),np.c_[np.full(6,8),np.arange(9,15),np.arange(10,16)]]),None,(.12,.12,.13))
    cent.append(np.r_[pc,math.sqrt(ar)*.7]);nb+=1
for k,m in B.items():emit(f"bld_{k[0]}_{k[1]}_{'n-col' if k[2] else 'f'}",m)
cent=np.array(cent);BK=cKDTree(cent[:,:2])
print('buildings moved off the service road',moved,'landmarks placed',len(used),'of',len(LD))
# ---------- trees and planting
tr=[];M=230000;c=np.c_[rng.uniform(x0+50,x1-50,M),rng.uniform(y0+50,y1-50,M)];dc=KT.query(c)[0];c=c[(dc>15)&(dc<650)]
c=np.r_[c,np.vstack([H.X[i]+H.L[i]*(16.5+158*rng.random((40,1))**1.5)*k+H.T[i]*rng.uniform(-3,3,(40,1)) for a,b,s_ in N.FOREST for k in((1,) if s_=='L' else (-1,)) for i in range(*np.searchsorted(sta,[a,b]),2)])];ii,of,dc=lat(c)
fL=within([a[:2] for a in N.FOREST if a[2]=='L'])[ii]&(of>0);fR=within([a[:2] for a in N.FOREST if a[2]=='R'])[ii]&(of<0);wood=(fL|fR)&(dc<170)
edge=np.where(of>0,np.where(svL[ii],SL[ii]+SW+3.6,ed[ii]+2.2),np.where(svR[ii],SR_[ii]+SW+3.6,ed[ii]+2.2));sl=samp(slope,*c.T);db,ib=BK.query(c);ds=SK.query(c)[0]
ok=(np.abs(of)>edge)&(db>cent[ib,2]+2)&(ds>5.)&(RK.query(c)[0]>13)&(PK.query(c)[0]>7);ok&=(np.abs(of)>45)|(sta[ii]<151)
p=np.where(wood,.95,np.where(sl>.16,.75,np.where(np.abs(of)-edge<30,.55,np.where(dc<190,.34,.20))));ok&=rng.random(len(c))<p;c=c[ok];sl=sl[ok];wood=wood[ok]
kd=np.where((sl>.16)|wood,np.where(rng.random(len(c))<.93,3,1),rng.choice([0,1,2,3,4],len(c),p=[.34,.26,.12,.10,.18]))
for q,k,w_ in zip(c,kd,wood):tr.append([round(float(v),2) for v in(q[0],samp(ter,*q)-.15,-q[1],rng.uniform(.8,1.35)*(1.1 if w_ else 1))]+[int(k)])
m=has(N.MID,'trees')
for i in np.flatnonzero(m)[::2]:q=H.X[i]+H.L[i]*rng.uniform(-.8,.8);tr.append([round(float(v),2) for v in(q[0],dz[i],-q[1],rng.uniform(.6,.85))]+[0])
tf=[]
for sd,S,sv,R_ in((1,SL,svL,N.LEFT),(-1,SR_,svR,N.RIGHT)):
    n_=46000;i=rng.integers(5,H.n-5,n_);kb=has(R_,'kerb');a=rng.random(n_)<.40;lo=np.where(a,ed[i]+.5,S[i]+SW+2.8);hi_=np.where(a,S[i]-SW-.5,S[i]+SW+15);o=lo+(hi_-lo)*rng.random(n_);p=H.X[i]+H.L[i]*(sd*o)[:,None]+H.T[i]*rng.uniform(-2,2,n_)[:,None]
    ok=(np.where(a,kb[i]|~sv[i],True))&(rng.random(n_)<np.clip(.45+samp(noise,*p.T)*.45,.1,1));b,bi=BK.query(p);ok&=b>cent[bi,2]*.9;z=np.where(a,hz[i]+np.where(kb[i],.12,-.04),samp(ter,*p.T))
    tf+=[[round(float(v),2) for v in(q[0],h,-q[1])] for q,h in zip(p[ok],z[ok])]
n_=9000;i=rng.integers(5,H.n-5,n_);ok=pl[i]&(rng.random(n_)<.8);p=H.X[i]+H.L[i]*(rng.uniform(-1,1,n_)*(mw[i]-.45))[:,None];tf+=[[round(float(v),2) for v in(q[0],h,-q[1])] for q,h in zip(p[ok],dz[i][ok]+.14)]
print('grass tufts',len(tf),'props',{k:len(v) for k,v in PROP.items()})
def route(sd):
    X=H.X+H.L*(sd*(mw+W/2))[:,None];k=slice(None,None,1 if sd>0 else -1);X=X[k];s=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))];q=np.arange(0,s[-1],SP);return [[round(float(v),2) for v in a] for a in zip(np.interp(q,s,X[:,0]),np.interp(q,s,dz[k]),-np.interp(q,s,X[:,1]),np.interp(q,s,lift[k]))],[round(float(np.interp(v,H.s[::-1].max()-H.s[::-1] if sd<0 else H.s,s)),1) for v in((st[0],st[-1]) if sd>0 else (H.s[-1]-st[-1],H.s[-1]-st[0]))]
(so,sm),(no,nm)=route(1),route(-1)
json.dump(dict(south=so,north=no,marks=dict(south=sm,north=nm),stations=[round(float(v),1) for v in np.interp(st,H.s,np.linspace(0,1,H.n)*len(so)*SP)],trees=tr,tufts=tf,props=PROP,poles=POLES,step=SP),open(OUT+'/world.json','w'),separators=(',',':'))
bpy.ops.export_scene.gltf(filepath=OUT+'/world.glb',export_format='GLB',export_yup=True,export_vertex_color='ACTIVE',export_materials='EXPORT',export_tangents=False)
print('buildings',nb,'trees',len(tr),'objects',len(bpy.data.objects),'tris',sum(len(o.data.polygons) for o in bpy.data.objects))
print('marks',sm,nm,'grade max %.3f'%np.abs(np.gradient(dz,SP)).max(),'terrain range',ter.min(),ter.max())
