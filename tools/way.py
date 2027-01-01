"""Where one may drive: the distance to the edge of the tarmac on a 1 m grid, in tiles of 64 m, for game/way.gd.
Every part of the world build leaves its road surfaces behind (dump); when all are there, make() turns them into tiles per section.
Two layers where roads cross: 0 = on the ground, 1 = raised; on a ramp both hold for a while, so that one can change over."""
import os,struct,zlib,numpy as np,shapely
from multiprocessing import Pool
TILE=64;R=8.;UNIT=.064;LOW=2.2;HIGH=1.2      # metres, reach of the stored distance, its step, heights above the ground that count as low and as high
ROAD=('road','road2','road3','roadt','side')
def faces(m):
    v=np.vstack(m.v);f=np.vstack(m.f);t=v[f];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);l=np.linalg.norm(n,axis=1);return t[(l>2e-3)&(np.abs(n[:,2])>.7*l)]
def dump(OB,MORE,out):
    os.makedirs(out+'/way',exist_ok=True);D={}
    for (ob,k),q in OB.items():
        if ob in('hw','sv') or ob[:2]=='rp':
            for mt,m in q.items():
                if m.n and(mt in ROAD or ob=='hw' and mt=='path'):D.setdefault(k,[]).append(faces(m))
    for k,t in MORE:D.setdefault(k,[]).append(t)
    for k,t in D.items():np.save(f'{out}/way/r{k:02d}.npy',np.vstack(t).astype(np.float32))
G={}
def tiles(k):
    T=G['T'];tree=G['tree'];n=0;buf=[];tot=[0,0]
    for i,j in G['own'][k]:
        x0,y0=i*TILE,j*TILE;q=tree.query(shapely.box(x0-11,y0-11,x0+TILE+11,y0+TILE+11))
        if not len(q):continue
        t=T[q];c=t[:,:,2]-G['samp'](*t[:,:,:2].reshape(-1,2).T).reshape(-1,3);X,Y=np.meshgrid(np.arange(-2,TILE+3)+x0,np.arange(-2,TILE+3)+y0)
        ref=np.round(G['samp'](*(a.ravel() for a in np.meshgrid(x0+np.arange(5)*16.,y0+np.arange(5)*16.)))/.02).astype('<i2')
        for lay in(0,1):
            u=q[c.min(1)<LOW] if lay==0 else q[c.max(1)>HIGH]
            if not len(u):continue
            P=shapely.union_all(G['P'][u]).buffer(.32,join_style='mitre').buffer(-.32,join_style='mitre');P=shapely.union_all([shapely.Polygon(a.exterior,[h for h in a.interiors if shapely.Polygon(h).area>3]) for a in shapely.get_parts(P) if a.geom_type=='Polygon' and a.area>6]) if P.area else P
            if P.is_empty:continue
            p=shapely.points(X.ravel(),Y.ravel());shapely.prepare(P);e=P.boundary;shapely.prepare(e);d=np.minimum(shapely.distance(e,p),R+1)*np.where(shapely.contains_xy(P,X.ravel(),Y.ravel()),1,-1);d=d.reshape(X.shape)
            w=np.array([.25,.5,.25]);d=np.apply_along_axis(np.convolve,0,d,w,'same');d=np.apply_along_axis(np.convolve,1,d,w,'same')[2:-2,2:-2]
            if d.max()<-R+.2:continue
            a=np.clip(np.round(d/UNIT),-125,125).astype(np.int8);buf.append(struct.pack('<hhh',i,j,lay)+ref.tobytes()+a.tobytes());tot[lay]+=1
    b=b''.join(buf);open(f"{G['out']}/s{k:02d}r.bin",'wb').write(struct.pack('<I',len(b))+zlib.compress(b,9));return k,tot,os.path.getsize(f"{G['out']}/s{k:02d}r.bin")
def make(out,samp,owner,only=None):
    fs=sorted(f for f in os.listdir(out+'/way') if f[0]=='r');T=np.vstack([np.load(f'{out}/way/{f}') for f in fs]).astype(float);P=shapely.polygons(T[:,:,:2]);P=np.where(shapely.is_valid(P),P,shapely.buffer(P,0))
    a=np.floor(T[:,:,:2].min(1)/TILE-.12).astype(int);b=np.floor(T[:,:,:2].max(1)/TILE+.12).astype(int);S=set()
    for (i0,j0),(i1,j1) in zip(a,b):S|={(i,j) for i in range(i0,i1+1) for j in range(j0,j1+1)}
    S=sorted(S);k=owner(np.array(S)*TILE+TILE/2.);own={}
    for s,q in zip(S,k):own.setdefault(int(q),[]).append(s)
    G.update(T=T,P=P,tree=shapely.STRtree(P),own=own,out=out,samp=samp);ks=[q for q in sorted(own) if only is None or q in only]
    with Pool(4) as p:L=p.map(tiles,ks,1)
    print('way: faces',len(T),'tiles on the ground',sum(a[0] for _,a,_ in L),'raised',sum(a[1] for _,a,_ in L),'bytes',sum(b for *_,b in L))
