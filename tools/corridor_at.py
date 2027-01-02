"""Centre line of AT Road from Jalukbari over Adabari, Maligaon, Bharalumukh and Athgaon to Paltan Bazar: the middle between the two
carriageways every 4 m, and the station of every survey position.  The mapped carriageways give the line; where the road has no divider
it lies half way between the map and the lane the survey car drove in.
usage: python corridor_at.py <data dir> <points.csv of the survey> <out.json>"""
import sys,os,json,csv,math,numpy as np,shapely,pyarrow.parquet as pq
from pyproj import Transformer
from scipy.ndimage import gaussian_filter1d as g1
D,PT,OUT=sys.argv[1:4];T=Transformer.from_crs(4326,32646,always_xy=True);HERE=os.path.dirname(os.path.abspath(__file__));O=np.round(np.mean(json.load(open(HERE+'/corridor.json'))['mid'],0),1)
P=[(r['file'][:2]+'/'+str(int(r['file'][-7:-4])),np.array(T.transform(float(r['lng']),float(r['lat'])))-O,float(r['heading']),r['wrong_way']=='yes') for r in csv.DictReader(open(PT))]
R=[]
for r in pq.read_table(D+'/segment.parquet').to_pylist():
    if r['subtype']!='road' or r['class'] not in('primary','tertiary','trunk'):continue
    g=np.array(T.transform(*np.array(shapely.from_wkb(r['geometry']).coords)[:,:2].T)).T-O
    if g[:,0].max()<-5100 or g[:,0].min()>3400 or g[:,1].max()<2900:continue
    R.append((shapely.LineString(g),max([v.get('value') or 0 for v in(r['level_rules'] or [])]or[0]),any((a.get('access_type')=='denied' and (a.get('when') or {}).get('heading')=='backward') for a in(r['access_restrictions'] or []))))
def lines(x,h):   # mapped lines beside a position: metres to the left of it, raised or not, one-way, same direction
    p=shapely.Point(x);a=math.radians(90-h);t=np.array([math.cos(a),math.sin(a)]);n=np.array([-t[1],t[0]]);o=[]
    for l,lv,ow in R:
        if l.distance(p)>26:continue
        s=l.project(p);e=np.array(l.interpolate(min(s+2,l.length)).coords[0])-np.array(l.interpolate(max(s-2,0)).coords[0]);e/=max(np.hypot(*e),1e-6)
        if abs(e@t)<.8 or s<.1 or s>l.length-.1:continue
        o.append((float((np.array(l.interpolate(s).coords[0])-x)@n),lv,ow,e@t>0))
    return o,n
FIX={'06/23':-9.,'06/24':-6.,'06/25':-.7,'06/26':-2.9,'06/27':-3.4,'06/28':-2.9,'06/29':-2.4,'07/1':-6.2,'07/2':-9.,'07/3':-9.,'07/4':-9.,'07/5':-9.,'07/6':-7.4,'08/6':3.7}
M=[(-4847.,3069.)]
for k,x,h,w in P:
    f=k[:2]
    if f in('01','02','05','08','11') and k not in FIX or k in('03/1','03/2','03/3'):continue
    o,n=lines(x,h)
    if k in FIX:c=FIX[k]
    elif f in('03','06','04'):
        up=f=='04' or k in['03/%d'%i for i in range(28,38)];e=[q[0] for q in o if q[3] and q[2] and (q[1]>0)==up and abs(q[0])<8.5];v=[q[0] for q in o if not q[3] and q[2] and (q[1]>0)==up]
        if not e or not v:print('no pair at',k,o);continue
        c=(min(e,key=abs)+min(v,key=lambda q:abs(q-min(e,key=abs)+10)))/2
    else:
        q=[v[0] for v in o if (v[1]>0)==(f=='10' or k=='12/1')] or [v[0] for v in o]
        if k in('12/27','12/28'):c=-4.5
        elif not q:print('no line at',k);continue
        else:m=min(q,key=abs);c=m if f in('09','10') else .5*m+.5*(2.5 if w else -2.5)
    M.append(tuple(x+n*c))
M+=[(2770.,5247.),(2830.,5201.),(2920.,5134.),(3010.,5068.),(3100.,5002.)]   # G.S. Road beyond the last position
L=shapely.LineString(M);q=np.arange(0,L.length,4.);X=shapely.get_coordinates(shapely.line_interpolate_point(L,q))
sharp=np.exp(-((X-np.array([2596.,5541.]))**2).sum(1)/2/70.**2);Y=np.c_[g1(X[:,0],8,mode='nearest'),g1(X[:,1],8,mode='nearest')];Z=np.c_[g1(X[:,0],2.2,mode='nearest'),g1(X[:,1],2.2,mode='nearest')];X=Y*(1-sharp[:,None])+Z*sharp[:,None];X[0]=M[0]   # only the corner at the station stays tight
L=shapely.LineString(X);X=shapely.get_coordinates(shapely.line_interpolate_point(L,np.arange(0,L.length,4.)));L=shapely.LineString(X);ph={k:round(1000+L.project(shapely.Point(x))/50,3) for k,x,h,w in P if k[:2]!='01' and x[0]>-4850}
t=np.gradient(X,axis=0);a=np.unwrap(np.arctan2(t[:,1],t[:,0]));r=4/np.maximum(np.abs(np.gradient(a)),1e-6);print('line %.0f m, tightest curve %.0f m at station %.1f'%(L.length,r.min(),1000+r.argmin()*4/50))
json.dump(dict(O=O.tolist(),base=1000,mid=np.round(X+O,2).tolist(),photo=ph),open(OUT,'w'),separators=(',',':'))
for k in('03/3','03/31','03/37','04/1','04/34','06/1','06/22','07/1','07/6','09/1','10/1','10/6','12/1','12/22','12/28'):print(k,ph[k],end='  ')
print()
