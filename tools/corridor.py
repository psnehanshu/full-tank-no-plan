"""Centre line of the highway median, the 50 m survey stations along it, and the service road offsets on both sides.
The mapped carriageways sit a few metres off the service roads, so the line follows the surveyed positions instead.
usage: python corridor.py <data dir> <stations.npy: x, y, heading per station, UTM 46N> <out.json>"""
import sys,json,math,numpy as np,networkx as nx,shapely,pyarrow.parquet as pq
from pyproj import Transformer
from scipy.ndimage import gaussian_filter1d as g1
D,PH,OUT=sys.argv[1:4];T=Transformer.from_crs(4326,32646,always_xy=True);PHO=np.load(PH);X=PHO[:,:2]
G=nx.DiGraph()
for r in pq.read_table(D+'/segment.parquet').to_pylist():
    if r['class']!='trunk' or r['subtype']!='road':continue
    xy=np.array(T.transform(*np.array(shapely.from_wkb(r['geometry']).coords)[:,:2].T)).T;k=[tuple(np.round(p,1)) for p in xy]
    ow=any((a.get('access_type')=='denied' and (a.get('when') or {}).get('heading')=='backward') for a in(r['access_restrictions'] or []));ramp='Ramp' in ((r['names'] or {}).get('primary') or '')
    for a,b in zip(k,k[1:]):
        w=math.dist(a,b)*(3 if ramp else 1);G.add_edge(a,b,w=w)
        if not ow:G.add_edge(b,a,w=w)
N=list(G);A=np.array(N);cand=lambda p,r:[N[i] for i in np.where(np.hypot(*(A-p).T)<r)[0]]
d0=X[0]-X[2];d0/=np.hypot(*d0);a=X[0]+d0*260;d1=X[-1]-X[-4];d1/=np.hypot(*d1);b=X[-1]+np.array([430.,-15.])
def path(P,Q,via):
    best=None
    for u in P:
        L,pt=nx.single_source_dijkstra(G,u,weight='w',cutoff=12000)
        for v in Q:
            if v in L:
                l=shapely.LineString(pt[v]);c=np.mean([l.distance(shapely.Point(p)) for p in via])
                if best is None or c<best[0]:best=(c,l)
    return best
s=path(cand(a,70),cand(b,70),X[::3]);n=path(cand(b,70),cand(a,70),X[::3]);print('fit to stations m: south %.1f north %.1f; lengths %d %d'%(s[0],n[0],s[1].length,n[1].length))
q=np.arange(0,s[1].length,4.);P=shapely.get_coordinates(shapely.line_interpolate_point(s[1],q));near=shapely.get_coordinates(shapely.line_interpolate_point(n[1],shapely.line_locate_point(n[1],shapely.points(P))))
gap=np.hypot(*(P-near).T);M=np.c_[g1((P[:,0]+near[:,0])/2,7,mode='nearest'),g1((P[:,1]+near[:,1])/2,7,mode='nearest')];ln=shapely.LineString(M);M=shapely.get_coordinates(shapely.line_interpolate_point(ln,np.arange(0,ln.length,4.)));ln=shapely.LineString(M)
st=shapely.line_locate_point(ln,shapely.points(X))
CAM=6.5   # the survey car drove about this far left of the median
def nrm(M):t=np.gradient(M,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];return np.c_[-t[:,1],t[:,0]]
s=np.arange(len(M))*4.;L=nrm(M);k=np.clip(np.round(st/4).astype(int),0,len(M)-1);off=((X-M[k])*L[k]).sum(1)-CAM;off=np.interp(s,st,g1(off,2.5,mode='nearest'))
M=M+L*g1(off,8,mode='nearest')[:,None];ln=shapely.LineString(M);st=shapely.line_locate_point(ln,shapely.points(X));a,b=st[0]-300,st[-1]+360
M=shapely.get_coordinates(shapely.line_interpolate_point(ln,np.arange(max(a,0),b,4.)));M=np.c_[g1(M[:,0],4,mode='nearest'),g1(M[:,1],4,mode='nearest')];ln=shapely.LineString(M);st=shapely.line_locate_point(ln,shapely.points(X))
print('length',round(ln.length),'stations',np.round(st[[0,1,8,21,90,108,139,148]]),'camera offset',np.round(np.percentile(shapely.distance(shapely.points(X),ln),[0,50,100]),1))
# mapped service roads that run alongside: signed offset from the median, left positive
L=nrm(M);T_=np.c_[L[:,1],-L[:,0]];lines=[]
for r in pq.read_table(D+'/segment.parquet').to_pylist():
    if r['class'] in('tertiary','residential','unclassified') and r['subtype']=='road':
        q=np.array(T.transform(*np.array(shapely.from_wkb(r['geometry']).coords)[:,:2].T)).T;l=shapely.LineString(q)
        if l.distance(ln)<40:lines.append(l)
tr=shapely.STRtree(lines);out={}
for sd in(1,-1):
    v=np.full(len(M),np.nan)
    for i in range(len(M)):
        pr=shapely.LineString([M[i]+L[i]*sd*13,M[i]+L[i]*sd*36])
        for j in tr.query(pr,predicate='intersects'):
            p=lines[j].intersection(pr);p=np.array((p.geoms[0] if hasattr(p,'geoms') else p).coords[0]);e=lines[j].project(shapely.Point(p));w=np.array(lines[j].interpolate(e+3).coords[0])-np.array(lines[j].interpolate(max(0,e-3)).coords[0])
            if abs(w@T_[i])/max(np.hypot(*w),1e-6)>.94:o=abs((p-M[i])@L[i]);v[i]=o if np.isnan(v[i]) else min(o,v[i])
    ok=~np.isnan(v);print('service','L' if sd>0 else 'R','found on %.0f%%'%(100*ok.mean()),'offsets',np.round(np.nanpercentile(v,[5,50,95]),1));out['LR'[sd<0]]=g1(np.interp(np.arange(len(v)),np.flatnonzero(ok),v[ok]),12,mode='nearest')
json.dump(dict(mid=np.round(M,2).tolist(),st=np.round(st,1).tolist(),svL=np.round(out['L'],2).tolist(),svR=np.round(out['R'],2).tolist()),open(OUT,'w'),separators=(',',':'))
