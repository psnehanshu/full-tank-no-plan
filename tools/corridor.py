"""Centre line of the highway from the Amingaon flyover over the Saraighat bridges, Jalukbari, Garchuk and ISBT to Khanapara:
the middle between the two carriageways, how far they are apart, the 50 m survey stations and the service road offsets.
The mapped carriageways sit a few metres off where they are, so wherever the road was surveyed the line follows the survey.
usage: python corridor.py <data dir> <points.npz: J, K (driven towards Khanapara) and B (bridge, driven north), UTM 46N> <out.json> [<earlier.json>: stays as it is south of the bridge's north end, only the part before that is new]"""
import sys,json,math,numpy as np,networkx as nx,shapely,pyarrow.parquet as pq
from pyproj import Transformer
from scipy.ndimage import gaussian_filter1d as g1
D,PT,OUT=sys.argv[1:4];T=Transformer.from_crs(4326,32646,always_xy=True);z=np.load(PT);B=z['B'];X=np.vstack([z['J'],z['K'][1:]])   # station n = X[n-1]
A0,A1=(367069.,2898036.),(382900.,2889392.);CAM=6.5   # ends of the line; the survey car drove about CAM left of the median
SEG=[r for r in pq.read_table(D+'/segment.parquet').to_pylist() if r['subtype']=='road'];XY=lambda r:np.array(T.transform(*np.array(shapely.from_wkb(r['geometry']).coords)[:,:2].T)).T
via=shapely.LineString(np.vstack([[A0],B[::-1],X,[A1]]));G=nx.DiGraph()
for r in SEG:
    if r['class']!='trunk':continue
    xy=XY(r);nm=(r['names'] or {}).get('primary') or '';fl=[v for x in(r['road_flags'] or []) for v in x['values']];lv=max([x['value'] for x in(r['level_rules'] or []) if x.get('value') is not None] or [0])
    ow=any((a.get('access_type')=='denied' and (a.get('when') or {}).get('heading')=='backward') for a in(r['access_restrictions'] or []))
    k=(6 if 'Ramp' in nm else 1)*(3 if 'is_link' in fl else 1)*(1 if lv>0 else 1.35)
    for a,b in zip(xy,xy[1:]):
        w=math.dist(a,b)*k*(1+(via.distance(shapely.Point((a+b)/2))/40)**2);a,b=tuple(np.round(a,1)),tuple(np.round(b,1));G.add_edge(a,b,w=w)
        if not ow:G.add_edge(b,a,w=w)
N=list(G);A=np.array(N)
def path(p,q):
    c=lambda p:[N[i] for i in np.where(np.hypot(*(A-p).T)<130)[0]];best=None;Q=c(q)
    for u in c(p):
        L,pt=nx.single_source_dijkstra(G,u,weight='w')
        for v in Q:
            if v in L:
                e=L[v]+2*math.dist(u,p)+2*math.dist(v,q)
                if best is None or e<best[0]:best=(e,pt[v])
    return shapely.LineString(best[1])
s,n=path(A0,A1),path(A1,A0);print('carriageways %d and %d m'%(s.length,n.length))
q=np.arange(0,s.length,4.);P=shapely.get_coordinates(shapely.line_interpolate_point(s,q));near=shapely.get_coordinates(shapely.line_interpolate_point(n,shapely.line_locate_point(n,shapely.points(P))))
M=(P+near)/2;M=np.c_[g1(M[:,0],6,mode='nearest'),g1(M[:,1],6,mode='nearest')]
def even(M,st=4.):l=shapely.LineString(M);return shapely.get_coordinates(shapely.line_interpolate_point(l,np.arange(0,l.length,st)))
def nrm(M):t=np.gradient(M,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];return np.c_[-t[:,1],t[:,0]]
M=even(M)
for it in range(3):   # pull the line sideways onto the surveyed positions; beyond them the correction fades out
    ln=shapely.LineString(M);st=shapely.line_locate_point(ln,shapely.points(X));s_=np.arange(len(M))*4.;L=nrm(M);k=np.clip(np.round(st/4).astype(int),0,len(M)-1)
    off=((X-M[k])*L[k]).sum(1)-CAM;off=g1(off,2.2,mode='nearest') if it==0 else g1(off,3.5,mode='nearest')
    o=np.interp(s_,np.r_[st[0]-330,st,st[-1]+420],np.r_[0,off,0]);M=even(M+L*g1(o,8,mode='nearest')[:,None])
if 'A' in z:   # Amingaon: 1 and 11-24 taken from the road towards Khanapara, 2-10 from the one-way flyover beside it, about 1.8 m from the middle of its deck
    A_,ap_=z['A'],np.array([(-76,9.8),(-71.4,10.2),(-70,10.6),(-67,10.8),(-65.5,11.8),(-64,12.6),(-62.6,11.6),(-61.8,11.)])
    for it in range(3):
        ln=shapely.LineString(M);ss=shapely.line_locate_point(ln,shapely.points(A_));s1=shapely.line_locate_point(ln,shapely.Point(X[0]));k=(ss/4).astype(int);a_=1+(ss-s1)/50;L=nrm(M);want=np.interp(a_,[-73,-71.9,-71.8,-63.3,-63.2,-61.8,-60.9,-59,-57,-55,-50],[5.4,5.4,-3.6,-4.4,6.4,6.4,7.2,7.8,8.6,9.1,8.]);dv=((A_-M[k])*L[k]).sum(1)-want
        if it==0:print('Amingaon photos off by',np.round(dv,1))
        o=np.interp(np.arange(len(M))*4.,np.r_[0,ss[0]-200,ss[:-3],ss[-1]],np.r_[0,0,dv[:-3],0]);M=even(M+L*g1(o,7,mode='nearest')[:,None])
M=np.c_[g1(M[:,0],3,mode='nearest'),g1(M[:,1],3,mode='nearest')];M=even(M);ln=shapely.LineString(M);st=shapely.line_locate_point(ln,shapely.points(X));bs=shapely.line_locate_point(ln,shapely.points(B));L=nrm(M)
print('line %.0f m, photo offset p5/50/95'%ln.length,np.round(np.percentile(((X-M[(st/4).astype(int)])*L[(st/4).astype(int)]).sum(1),[5,50,95]),1),'bridge photos at stations',np.round(1+(bs[[0,16,33]]-st[0])/50,2))
R=1/np.maximum(np.abs(np.gradient(np.unwrap(np.arctan2(*np.gradient(M,axis=0)[:,::-1].T)))/4),1e-6);i=np.argsort(R)[:1];print('tightest curve %.0f m at %d'%(R[i][0],i[0]*4))
# distance between the mapped carriageways
def cross(l,i,r=45):
    pr=shapely.LineString([M[i]-L[i]*r,M[i]+L[i]*r]);x=l.intersection(pr)
    if x.is_empty:return np.nan
    c=((shapely.get_coordinates(x)-M[i])@L[i]);return c[np.argmin(np.abs(c))]
a=np.array([cross(s,i) for i in range(len(M))]);b=np.array([cross(n,i) for i in range(len(M))]);cc=a-b;ok=~np.isnan(cc);cc=np.interp(np.arange(len(M)),np.flatnonzero(ok),cc[ok]);cc=g1(cc,3,mode='nearest')
if 'A' in z:a_=1+(np.arange(len(M))*4.-st[0])/50;cc=np.where(a_<-61.8,np.interp(a_,*ap_.T),cc);cc=g1(cc,2,mode='nearest')
# mapped service roads that run alongside: signed offset from the median, left positive
T_=np.c_[L[:,1],-L[:,0]];lines=[]
for r in SEG:
    if r['class'] in('tertiary','residential','unclassified'):
        l=shapely.LineString(XY(r))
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
if len(sys.argv)>4:
    J=json.load(open(sys.argv[4]));o=np.array(J['mid']);so=np.r_[0,np.cumsum(np.hypot(*np.diff(o,axis=0).T))];c=J['bridge'][-1]-60;i=int(np.searchsorted(so,c))   # join 60 m before the last bridge photo
    b=np.linspace(0,1,40)[:,None];b=b*b*(3-2*b);j=np.array([o[i+q] for q in range(-20,20)]);w=np.array([(lambda a:[a.x,a.y])(ln.interpolate(ln.project(shapely.Point(p)))) for p in j]);print('largest step at the join %.2f m'%np.hypot(*(w-j).T).max())
    q=shapely.LineString(np.vstack([M[:int(ln.project(shapely.Point(o[i-20]))//4)-1],w*(1-b)+j*b,o[i+20:i+22]]));L0=q.project(shapely.Point(o[i+20]));m=int(L0//4);A=np.array([q.interpolate(L0-4*(m-u)).coords[0] for u in range(m)]);d=4.*(m-(i+20))   # 4 m steps that end exactly on the old line
    t=np.array([ln.project(shapely.Point(p)) for p in A])/4;f=lambda new,old:np.r_[np.interp(t,np.arange(len(new)),new),np.array(old)[i+20:]]
    print('added %.0f m'%d);J.update(mid=np.round(np.vstack([A,o[i+20:]]),2).tolist(),st=np.round(np.array(J['st'])+d,1).tolist(),bridge=np.round(np.array(J['bridge'])+d,1).tolist(),apart=np.round(f(cc,J['apart']),2).tolist(),svL=np.round(f(out['L'],J['svL']),2).tolist(),svR=np.round(f(out['R'],J['svR']),2).tolist());json.dump(J,open(OUT,'w'),separators=(',',':'));sys.exit()
json.dump(dict(mid=np.round(M,2).tolist(),st=np.round(st,1).tolist(),bridge=np.round(bs,1).tolist(),apart=np.round(cc,2).tolist(),svL=np.round(out['L'],2).tolist(),svR=np.round(out['R'],2).tolist()),open(OUT,'w'),separators=(',',':'))
