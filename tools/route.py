import pyarrow.parquet as pq,shapely,networkx as nx,numpy as np,json
from pyproj import Transformer
from PIL import Image
import math
T=Transformer.from_crs(4326,32646,always_xy=True);I=Transformer.from_crs(32646,4326,always_xy=True)
G=nx.DiGraph();P={}
for r in pq.read_table('data/segment.parquet').to_pylist():
    if r['class'] not in('trunk','trunk_link','motorway','primary') or r['subtype']!='road':continue
    g=shapely.from_wkb(r['geometry']);xy=[T.transform(*c[:2]) for c in g.coords]
    lv=max([x['value'] for x in(r['level_rules'] or []) if x.get('value') is not None] or [0])
    ow=any((a.get('access_type')=='denied' and (a.get('when') or {}).get('heading')=='backward') for a in(r['access_restrictions'] or []))
    k=[(round(x,1),round(y,1)) for x,y in xy]
    n=(r['names'] or {}).get('primary')
    for a,b in zip(k,k[1:]):
        w=math.dist(a,b)
        G.add_edge(a,b,w=w,lv=lv,n=n)
        if not ow:G.add_edge(b,a,w=w,lv=lv,n=n)
N=list(G);A=np.array(N)
def near(lo,la):
    p=T.transform(lo,la);return N[np.argmin(np.hypot(*(A-p).T))]
def rt(a,b):
    p=nx.shortest_path(G,a,b,weight='w');e=[G[u][v] for u,v in zip(p,p[1:])]
    return p,sum(x['w'] for x in e),sum(x['w'] for x in e if x['lv']>0),{x['n'] for x in e}

def cand(lo,la,r):
    p=T.transform(lo,la);d=np.hypot(*(A-p).T);return [N[k] for k in np.where(d<r)[0]]
J=cand(91.6757,26.1560,60);K=cand(91.7077,26.1159,60)
out={}
for nm,(a,b) in{'south':(J,K),'north':(K,J)}.items():
    best=None
    for u in a:
        L,Pt=nx.single_source_dijkstra(G,u,weight='w',cutoff=9000)
        for v in b:
            if v in L and (best is None or L[v]<best[0]) :best=(L[v],Pt[v])
    l,p=best;e=[G[u][v] for u,v in zip(p,p[1:])]
    out[nm]={'xy':p,'lv':[x['lv'] for x in e]}
    print(nm,round(l),'m, elevated',round(sum(x['w'] for x in e if x['lv']>0)),'m',len(p),'pts')
a,b=(shapely.LineString(out[k]['xy']) for k in('south','north'))
d=[b.distance(a.interpolate(t)) for t in range(0,int(a.length),50)]
print('gap between carriageways m: median',round(np.median(d),1),'max',round(max(d),1))
json.dump(out,open('data/route.json','w'))
# ground height along route
Z={}
def h(x,y):
    lo,la=I.transform(x,y);n=2**14*256;px=(lo+180)/360*n;py=(1-math.asinh(math.tan(math.radians(la)))/math.pi)/2*n
    k=(int(px)//256,int(py)//256)
    if k not in Z:Z[k]=np.array(Image.open(f'terrain/{k[0]}_{k[1]}.png').convert('RGB')).astype(float)
    r,g,bb=Z[k][int(py)%256,int(px)%256];return r*256+g+bb/256-32768
print('ground height m every 500 m:',[round(h(*a.interpolate(t).coords[0])) for t in range(0,int(a.length),500)])
B=[shapely.from_wkb(w).centroid for w in pq.read_table('data/building.parquet',columns=['geometry'])['geometry'].to_pylist()]
bx=np.array(T.transform([c.x for c in B],[c.y for c in B])).T
dd=shapely.distance(shapely.points(bx),a)
print('buildings within 150/300/600 m:',[int((dd<r).sum()) for r in(150,300,600)])
