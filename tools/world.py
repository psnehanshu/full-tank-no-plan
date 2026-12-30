"""Builds the Jalukbari-Garchuk world from Overture roads/buildings + terrain tiles, exports GLB via Blender.
usage: python world.py <data dir> <terrain dir> <out dir>"""
import sys,json,math,numpy as np,shapely,pyarrow.parquet as pq,bpy
from pyproj import Transformer
from PIL import Image
from scipy.ndimage import gaussian_filter,gaussian_filter1d,map_coordinates
from scipy.spatial import cKDTree
D,TD,OUT=sys.argv[1:4];rng=np.random.default_rng(27)
T=Transformer.from_crs(4326,32646,always_xy=True)
R=json.load(open(D+'/route.json'))
O=np.mean(R['south']['xy'],0)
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
# ---------- the two highway carriageways
SP=4.
road={}
for k,r in R.items():
    P=np.array(r['xy'])-O;lv=np.array(r['lv']);s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]
    q=np.arange(0,s[-1],SP);X=np.c_[np.interp(q,s,P[:,0]),np.interp(q,s,P[:,1])]
    X=gaussian_filter1d(X,3,axis=0,mode='nearest')
    e=(lv[np.clip(np.searchsorted(s,q,side='right')-1,0,len(lv)-1)]>0).astype(float)
    lift=6.8*gaussian_filter1d(e,10,mode='nearest');lift[lift<.15]=0
    z=gaussian_filter1d(samp(base,*X.T),25,mode='nearest')
    t=np.gradient(X,axis=0);t/=np.linalg.norm(t,axis=1)[:,None]
    road[k]=dict(X=X,z=z,lift=lift,L=np.c_[-t[:,1],t[:,0]])
allX=np.vstack([road[k]['X'] for k in road]);allz=np.r_[road['south']['z'],road['north']['z']];allL=np.r_[road['south']['lift'],road['north']['lift']]
KT=cKDTree(allX)
d,ix=KT.query(np.c_[XX.ravel(),YY.ravel()],k=6);w=1/(d+2)**2
rz=((allz[ix]*w).sum(1)/w.sum(1)).reshape(XX.shape);d=d[:,0].reshape(XX.shape)
f=np.clip((d-20)/70,0,1);f=f*f*(3-2*f)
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
fine=np.array([.36,.52,.22]);dry=np.array([.50,.56,.30]);forest=np.array([.20,.34,.16]);dirt=np.array([.50,.50,.34])
k1=np.clip(.5+noise*.35,0,1)[...,None];col=fine*(1-k1)+dry*k1
k2=np.clip((slope-.10)/.12,0,1)[...,None];col=col*(1-k2)+forest*k2*(1+.12*noise[...,None])
k3=np.clip(1-(d-8)/22,0,1)[...,None]*.8;col=np.clip(col*(1-k3)+dirt*k3,0,1)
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
# ---------- highway
W=9.4
def strip(m,A,B,uA,uB,s,vs,c=(1,1,1),flip=False):
    n=len(A);v=np.stack([A,B],1).reshape(-1,3);i=np.arange(n-1)*2
    q=np.c_[i,i+1,i+3,i+2]
    if flip:q=q[:,::-1]
    m.add(v,tri(q),np.stack([np.c_[np.full(n,uA),s/vs],np.c_[np.full(n,uB),s/vs]],1),c)
def runs(b):
    e=np.flatnonzero(np.diff(np.r_[0,b.astype(int),0]));return [(a,z) for a,z in zip(e[::2],e[1::2]) if z-a>1]
for k,r in road.items():
    X,L,z,lf=r['X'],r['L'],r['z']+r['lift'],r['lift'];s=np.arange(len(X))*SP
    oth=cKDTree(road['north' if k=='south' else 'south']['X']);gap=oth.query(X)[0]
    P=lambda o,h=0:np.c_[X+L*o,z+h]
    for c in range(0,len(X)-1,100):
        a=slice(c,min(c+101,len(X)));rd=Me();con=Me();kb=Me()
        strip(rd,P(W/2)[a],P(-W/2)[a],0,1,s[a],12)
        for i,j in runs(lf[a]>.8):
            g=slice(c+i,c+j)
            for sd in(1,-1):
                e=sd*W/2;o=e+sd*.3
                for A,B in((P(e,.95),P(e,0)),(P(o,.95),P(e,.95)),(P(o,-1.1),P(o,.95))):strip(con,A[g],B[g],0,1,s[g],4,(.74,.73,.70),sd<0)
        for i,j in runs(lf[a]>.8):
            g=slice(c+i,c+j);strip(con,P(-W/2-.3,-1.1)[g],P(W/2+.3,-1.1)[g],0,2,s[g],4,(.5,.5,.48))
        for i,j in runs((lf[a]>.1)&(lf[a]<4.2)):
            g=slice(c+i,c+j)
            for sd in(1,-1):
                o=sd*(W/2+.28);A=P(o,-.05);B=A.copy();B[:,2]=r['z']-.6
                strip(con,B[g],A[g],0,1,s[g],4,(.66,.65,.61),sd<0)
        for i in range(a.start,a.stop-1):
            if lf[i]>=4.2 and i%7==0:
                h=z[i]-1.1;b=r['z'][i]-1;
                for hw,hd,zz0,zz1 in((1.0,.8,b,h-.9),(4.2,.9,h-.9,h)):
                    t=np.array([L[i][1],-L[i][0]]);cs=[X[i]+L[i]*p*hw+t*q*hd for p,q in((1,1),(1,-1),(-1,-1),(-1,1))]
                    v=[[*q,zz0] for q in cs]+[[*q,zz1] for q in cs]
                    con.add(v,tri([[1,0,4,5],[2,1,5,6],[3,2,6,7],[0,3,7,4]]),None,(.68,.67,.64))
        for i,j in runs((lf[a]<=.1)&(gap[a]<19)&(gap[a]>10.6)):
            g=slice(c+i,c+j);e=-W/2-.1
            strip(kb,P(e,0)[g],P(e,.28)[g],0,1,s[g],2,flip=False);strip(kb,P(e,.28)[g],P(e-.3,.28)[g],1,1,s[g],2)
            strip(kb,P(e-.3,.28)[g],P(e-.3,-.2)[g],1,0,s[g],2)
        emit(f'hw_{k}_{c}-col',{'road':rd,'concrete':con});emit(f'kerb_{k}_{c}',{'kerb':kb})
# ---------- all other roads, draped
WD=dict(trunk=8.6,trunk_link=6,primary=8,primary_link=6,secondary=7,secondary_link=6,tertiary=6,residential=4.6,unclassified=4.6,living_street=4,service=3.6)
side={};RT=[]
for r in pq.read_table(D+'/segment.parquet').to_pylist():
    c=r['class'];lv=max([x['value'] for x in(r['level_rules'] or []) if x.get('value') is not None] or [0])
    g=shapely.from_wkb(r['geometry']);X=np.array(T.transform(*np.array(g.coords)[:,:2].T)).T-O
    if r['subtype']=='rail' and KT.query(X)[0].min()<450:c='rail'
    elif c not in WD:continue
    if lv>0:continue
    s=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))]
    if s[-1]<6:continue
    q=np.linspace(0,s[-1],max(2,int(s[-1]/6)));X=np.c_[np.interp(q,s,X[:,0]),np.interp(q,s,X[:,1])]
    dd,ii=KT.query(X);ok=dd<450
    if c in('trunk','trunk_link'):ok&=~((dd<4.5)&(allL[ii]<.3))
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
walls=np.array([[.93,.88,.76],[.88,.80,.66],[.95,.94,.90],[.80,.86,.84],[.93,.76,.66],[.86,.86,.86],[.96,.86,.60],[.74,.82,.90],[.86,.72,.72],[.80,.88,.74]])
tins=np.array([[.62,.27,.22],[.66,.66,.66],[.30,.46,.38],[.55,.40,.33],[.36,.46,.60],[.72,.70,.66]])
B={};cent=[];nb=0
for w in pq.read_table(D+'/building.parquet',columns=['geometry','num_floors']).to_pylist():
    g=shapely.from_wkb(w['geometry'])
    if g.geom_type=='MultiPolygon':g=max(g.geoms,key=lambda q:q.area)
    c=np.array(g.exterior.coords)[:-1,:2];c=np.array(T.transform(*c.T)).T-O
    pc=c.mean(0);dc,ic=KT.query(pc)
    if dc>420 or len(c)<3:continue
    pg=shapely.Polygon(c)
    if not pg.is_valid:continue
    pg=pg.simplify(.6);c=np.array(shapely.geometry.polygon.orient(pg).exterior.coords)[:-1];ar=pg.area
    near=KT.query(shapely.get_coordinates(shapely.segmentize(pg.exterior,3)))[0].min()
    if near<W/2+2.2 or ar<14:continue
    h=rng.random();small=ar<190
    fl=w['num_floors'] or (1 if small and h<.78 else 2 if small else int(rng.choice([1,2,3,4,5],p=[.2,.25,.25,.2,.1])) if near<90 else int(rng.choice([1,2,3,4],p=[.35,.3,.25,.1])))
    fl=int(min(fl,12));H=3.2*fl;b=samp(ter,*c.T).min()-.4;zt=samp(ter,*pc)+H
    ch=B.setdefault((int(pc[0]//500),int(pc[1]//500),near<70),{k:Me() for k in('house','flats','shop','tin','slab','plain')})
    tc=walls[rng.integers(len(walls))]*rng.uniform(.88,1.02);n=len(c);nx=np.roll(c,-1,0);l=np.hypot(*(nx-c).T);u0=0
    shop=near<45 and dc<75;mat='flats' if fl>=3 else 'house'
    for i in range(n):
        if l[i]<.2:continue
        nw=max(1,round(l[i]/3.2));zs=[(b,zt,mat)]
        if shop:zs=[(b,b+3.6,'shop')]+([(b+3.6,zt,mat)] if zt>b+3.7 else [])
        for za,zb,mm in zs:
            o=rng.integers(4)/4;vh=1 if mm=='shop' else (zb-za)/12.8
            un=nw/4 if mm!='shop' else max(1,round(l[i]/4))/4
            ch[mm].add([[*c[i],za],[*nx[i],za],[*nx[i],zb],[*c[i],zb]],[[0,1,2],[0,2,3]],[[o,0],[o+un,0],[o+un,vh],[o,vh]],tc if mm!='shop' else (1,1,1))
    top=max(zt,b+3.6) if shop else zt
    rect=pg.minimum_rotated_rectangle
    if fl<=2 and ar<420 and rect.area and ar/rect.area>.8:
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
            if l[i]>.3:ch['slab'].add([[*c[i],top],[*nx[i],top],[*nx[i],top+.8],[*c[i],top+.8]],[[0,1,2],[0,2,3],[2,1,0],[3,2,0]],None,tc)
        if fl>=3:  # rooftop water tank, very common here
            o=np.array(pg.representative_point().coords[0]);a=np.linspace(0,2*np.pi,9)[:-1];ring=o+np.c_[np.cos(a),np.sin(a)]*.9
            v=np.vstack([np.c_[ring,np.full(8,top)],np.c_[ring,np.full(8,top+1.8)]]);i=np.arange(8);j=(i+1)%8
            ch['plain'].add(v,np.vstack([tri(np.c_[i,j,j+8,i+8]),np.c_[np.full(6,8),np.arange(9,15),np.arange(10,16)]]),None,(.12,.12,.13))
    cent.append(np.r_[pc,math.sqrt(ar)*.7]);nb+=1
for k,m in B.items():emit(f"bld_{k[0]}_{k[1]}_{'n-col' if k[2] else 'f'}",m)
cent=np.array(cent);BK=cKDTree(cent[:,:2])
# ---------- trees & lamps
tr=[]
c=np.c_[rng.uniform(x0+50,x1-50,170000),rng.uniform(y0+50,y1-50,170000)];dc=KT.query(c)[0];c=c[(dc>9.5)&(dc<600)];dc=KT.query(c)[0]
sl=samp(slope,*c.T);db,ib=BK.query(c);ds=SK.query(c)[0]
ok=(db>cent[ib,2]+2)&(ds>5.5);p=np.where(sl>.16,.8,np.where(dc<30,.30,.24));ok&=rng.random(len(c))<p
c=c[ok];sl=sl[ok];kd=np.where(sl>.16,0,rng.choice(3,len(c),p=[.45,.35,.2]))
for q,k in zip(c,kd):tr.append([round(float(v),2) for v in(q[0],samp(ter,*q)-.15,-q[1],rng.uniform(.75,1.35))]+[int(k)])
tf=[]
for k,rr in road.items():
    m=60000;i=rng.integers(5,len(rr['X'])-5,m);o=rng.choice([-1,1],m)*(W/2+.35+rng.gamma(1.3,2.6,m));p=rr['X'][i]+rr['L'][i]*o[:,None]+rng.normal(0,1.5,(m,2));dd,jj=KT.query(p)
    ok=(dd>W/2+.45)&(rr['lift'][i]<.1)&(SK.query(p)[0]>4.6)&(rng.random(m)<np.clip(.5+samp(noise,*p.T)*.5,.12,1));b,bi=BK.query(p);ok&=b>cent[bi,2]+1
    tf+=[[round(float(a),2) for a in(q[0],z,-q[1])] for q,z in zip(p[ok],samp(ter,*p[ok].T))]
print('grass tufts',len(tf))
def ex(r):return [[round(float(v),2) for v in(x[0],z+l,-x[1],l)] for x,z,l in zip(r['X'],r['z'],r['lift'])]
json.dump(dict(south=ex(road['south']),north=ex(road['north']),trees=tr,tufts=tf,step=SP),open(OUT+'/world.json','w'),separators=(',',':'))
bpy.ops.export_scene.gltf(filepath=OUT+'/world.glb',export_format='GLB',export_yup=True,export_vertex_color='ACTIVE',export_materials='EXPORT',export_tangents=False)
print('buildings',nb,'trees',len(tr),'objects',len(bpy.data.objects),'tris',sum(len(o.data.polygons) for o in bpy.data.objects))
print('lift max',allL.max(),'grade max',max(np.abs(np.gradient(r['z']+r['lift'],SP)).max() for r in road.values()),'terrain range',ter.min(),ter.max())
