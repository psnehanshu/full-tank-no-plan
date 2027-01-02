"""The Jalukbari interchange, road by road: the flyover's ramps and loops with their true heights, the roads on the ground between them,
walls, murals, fences, the memorial park, the pond, the railway bridge, shops - and the rubbish, mud and wrecks that lie about there.
Places are written as (road, photo number): jalukbari.json holds where each road was looked at, every 25 m.  Measurements and
descriptions only, no imagery.  world.py calls prep() once, plan() before the highway is drawn and build() after it."""
import json,math,os,numpy as np,shapely
from scipy.ndimage import gaussian_filter,gaussian_filter1d
from scipy.spatial import cKDTree
from types import SimpleNamespace as NSp
PT={k:np.array(v,float) for k,v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'jalukbari.json'))).items()}
BOX=(-5700,-4868,2770,3352)                     # the roads inside are all drawn here
# ---------- centre lines in the direction of travel (metres on the local map; 'H': station and offset on the highway)
H_=lambda a,o:('H',a,o)
ROAD=dict(
 R03=[(-5480,3207),(-5459,3200),(-5438,3193.5),(-5408,3190),(-5388,3192),(-5365,3203),(-5352,3219),(-5340,3245),(-5334,3271),(-5331,3296),H_(.95,-18),H_(.5,-12.5),H_(.1,-9)],
 R04=[H_(-3.1,8.6),H_(-2.6,9.6),H_(-2.1,12.3),H_(-1.6,15.6),H_(-1.2,17.8),H_(-.8,18.7),H_(-.3,18.85),H_(.5,18.9),H_(1.3,19.2),H_(2.,20.2),H_(2.6,21.1),H_(3.1,21.25)],   # down to the road to Maligaon and Paltan Bazar
 R05=[H_(5.75,-8.5),H_(5.3,-11),H_(4.85,-16),(-5250,3160),(-5264,3171),(-5275,3177),(-5287,3180),(-5300,3180),(-5313,3177),(-5327,3170),(-5339,3157),(-5348,3141),(-5351,3124),(-5350,3106),(-5345,3088),(-5337,3073),(-5329,3064),(-5317,3056),(-5300,3049),(-5280,3045)],
 R08=[H_(8.2,8.),H_(8.5,8.5),H_(9.,10.8),H_(9.45,14.8),H_(9.9,20.5),(-5036,2961),(-5026,2957.5),(-5005,2955.6),(-4986,2955.6),(-4974.5,2953),(-4963,2949),(-4953,2942.5),(-4943,2932.6),(-4937,2922),(-4933,2909.7),(-4931.5,2899),(-4932,2887.8),(-4935,2872.4),(-4944,2857),(-4956.4,2846),(-4968.3,2839.5),(-4982,2836.3),(-4998,2835.6),(-5059.5,2839.5),(-5086,2842.5),(-5107,2844.5),(-5138,2847),(-5160,2850),(-5179.4,2853),(-5195,2859),(-5211,2867.7),(-5232,2884),(-5257,2913.5),(-5279,2941),(-5313,2981),(-5343,3016),(-5353,3030)],
 R15=[(-5175,3036),(-5190,3029),(-5205,3023),(-5221.6,3014),(-5233,3003.5),(-5240,2990),(-5243.5,2977),(-5244,2959),(-5239,2941.6),(-5230,2926),(-5217,2910),(-5204,2899),(-5192,2892.4),(-5180,2889),(-5166.5,2887.5),(-5153,2888.5),(-5140,2892.8),(-5129,2900),(-5120,2909),(-5114,2920),(-5110,2932),(-5108,2945),(-5108,2956),(-5110.5,2968),H_(8.75,-15.8),H_(8.4,-12.5),H_(8.,-9.5)],
 R06=[(-5817,3326),(-5787,3329),(-5750,3330),(-5689,3326),(-5659,3321),(-5635,3315),(-5618,3309),(-5544,3266),(-5519,3247),(-5494,3224.5),(-5470,3201),(-5381.6,3106.5),(-5340,3056.5),(-5329,3047.5),(-5315,3043.2),(-5285,3042.8),(-5188.7,3047.2),(-5136,3050.4),(-5085,3056),(-5007,3062),(-4954,3066.2),(-4847,3074.4)],
 R07=[(-4847,3063.6),(-4900,3060.5),(-4985.7,3054.6),(-5010,3053.2),(-5125.7,3038.6),(-5183.4,3031.4),(-5279,3031.4),(-5311,3030.8),(-5330,3031),(-5344,3035),(-5356,3047),(-5367,3065.5),(-5382.5,3087),(-5475,3191.5),(-5523.5,3238.5),(-5555,3261.5),(-5624,3299.5),(-5647,3307.5),(-5693,3315.5),(-5721,3318),(-5781,3319.5),(-5817,3315)],
 R09=[H_(13.9,-9.5),H_(13.5,-13),H_(13.,-16.5),(-4975,2860),(-5002,2877),(-5014,2882),(-5031,2885),(-5062,2885),(-5110,2881),(-5159,2877.3),(-5183,2879.4),(-5205.6,2888),(-5222,2901.5),(-5241.5,2920.5),(-5273,2952),(-5314,2998),(-5332,3019),(-5346,3036)],
 R16=[H_(13.3,21.25),H_(13.9,21),H_(14.4,18.5),H_(14.9,13.5),H_(15.3,9.5)],
 R17=[(-4984,3054.7),(-4990,3050.6),(-4996,3044.3),(-5001.3,3036.3),(-5006,3027),(-5009.3,3017),(-5011.2,3006),(-5011.3,2993.5),(-5009.3,2980),(-5003,2950),(-4996,2932)],
 RAT=[(-5345,3035),(-5360,3033),(-5406,3028.5),(-5505.5,3017.2),(-5554,3005.4)])
HALF=dict(R03=3.3,R04=3.6,R05=3.4,R08=3.75,R15=3.4,R06=4.4,R07=4.4,R09=3.7,R16=3.3,R17=3.3,RAT=3.2)           # half width of the asphalt
RAMPS=('R03','R04','R05','R08','R15')
# height of a ramp above the ground at (road, photo); 'deck': it leaves or joins the highway at the deck's height there
RISE=dict(
 R03=[('03',2.2,0),('03',2.8,.8),('03',3.5,1.),('03',5,2.7),('03',6,3.8),('03',7,5.1),('03',8,6.1),'deck'],
 R04=['deck',('04',1,5.0),('04',2,4.3),('04',3,3.3),('04',4,2.1),('04',5,1.2),('04',6,.35),('04',6.5,0)],
 R05=['deck',('05',1,6.9),('05',2,5.7),('05',3,4.4),('05',4,2.5),('05',5,1.3),('05',5.9,.1),('05',6.6,0)],
 R08=['deck',('18',4,6.5),('18',5,6.9),(-4953,2942,7.3),(-4931,2899,7.6),(-4944,2857,7.4),(-4982,2836,7.2),('08',1,7.0),('08',2,6.6),('08',3,5.9),('08',4,5.),('08',5,4.3),('08',6,3.2),('08',7,2.3),('08',8,1.2),('08',9,.6),('08',10,.05),('08',10.6,0)],
 R15=[('15',3,0),('15',3.6,.15),('15',4,.6),('15',5,2.2),('15',6,3.5),(-5153,2888.5,4.9),('10',1,6.2),('10',2,6.9),('10',3,6.9),'deck'])
LAKES=dict(pond=([(-5199,3008),(-5216,2995),(-5228,2970),(-5222,2948),(-5197,2923),(-5180,2917),(-5163,2915),(-5144,2917),(-5147,2934),(-5154,2955),(-5162,2974),(-5177,2988)],1.5),
 marsh=([(-4994,3033),(-4999,2995),(-4981,2968),(-4951,2952),(-4936,2932),(-4929,2931),(-4929,2960),(-4934,2971)],.8),
 reeds=([(-5078,3029),(-5079,3021),(-5059,3008),(-5026,2992),(-5018,2996),(-5019,3023),(-5024,3034)],.8),
 south=([(-5068,2822),(-5120,2829),(-5180,2836),(-5212,2850),(-5240,2868),(-5262,2868),(-5258,2830),(-5225,2796),(-5170,2782),(-5105,2785),(-5070,2800)],1.2),
 west=([(-5470,3172),(-5493,3194),(-5528,3224),(-5560,3243),(-5600,3262),(-5625,3262),(-5622,3200),(-5580,3168),(-5520,3150),(-5480,3155)],1.1))
def dense(X,st,sg=2.5):
    l=shapely.LineString(X);n=max(8,int(l.length/st));q=shapely.get_coordinates(shapely.line_interpolate_point(l,np.linspace(0,l.length,n+1)));e=q[[0,-1]].copy();q=gaussian_filter1d(q,sg,axis=0,mode='nearest');q[0],q[-1]=e;return q
def spot(G,a,o):   # a place on the highway
    H=G['H'];j=float(np.interp(a,G['sta'],np.arange(H.n)));i=int(min(j,H.n-2));f=j-i;return H.X[i]*(1-f)+H.X[i+1]*f+H.L[i]*o
line=lambda G,k,st=4.:dense([spot(G,*p[1:]) if p[0]=='H' else p for p in ROAD[k]],st)
def box_(G,x,y,e=0.):return (x>BOX[0]-e)&(x<BOX[1]+e)&(y>BOX[2]-e)&(y<BOX[3]+e)
# ---------- once: the ground, and which mapped roads and houses give way
def prep(G):
    P_,ter,col,gx,gy=(G[k] for k in('P_','ter','col','gx','gy'));X,Y=np.meshgrid(gx,gy);ST=G['ST'];L={k:line(G,k) for k in ROAD};i,of,dd=G['lat'](np.c_[X.ravel(),Y.ravel()]);of=np.abs(of).reshape(X.shape);s=G['sta'][i].reshape(X.shape)
    w=np.clip(np.minimum(np.minimum(X-BOX[0]+60,BOX[1]+40-X),np.minimum(Y-BOX[2]+40,BOX[3]+20-Y))/40,0,1)*np.clip((of-22)/14,0,1)*(s>-.6)*(s<15.4);w=w*w*(3-2*w)
    K=cKDTree(np.vstack(list(L.values())));dr=K.query(np.c_[X.ravel(),Y.ravel()])[0].reshape(X.shape);t=gaussian_filter(np.maximum(ter,-1.1),2.6);ter[:]=ter*(1-w)+t*w
    for nm,(q,dz) in LAKES.items():   # dug out with soft banks, away from the roads
        pg=shapely.Polygon(q);m=(w>.01)&(shapely.distance(shapely.points(X,Y),pg)<30)|shapely.contains_xy(pg,X,Y);d=np.where(m,np.where(shapely.contains_xy(pg,X,Y),-1,1)*shapely.distance(shapely.points(X,Y),pg.exterior),99.)
        z=float(np.median(ter[m&(np.abs(d)<12)]))-dz;P_.setdefault('pools',{})[nm]=z;b=np.clip((4-d)/9,0,1);deep=np.minimum(ter,z-.95);ter[:]=ter*(1-b)+deep*b;mud=np.clip((9-d)/7,0,1)[...,None];col[:]=col*(1-mud*.8)+np.array([.33,.36,.22])*mud*.8
    k=np.clip((9-dr)/5,0,1)[...,None]*w[...,None];col[:]=col*(1-.75*k)+np.array([.50,.46,.33])*.75*k
    P_['ramps']=[L[k] for k in RAMPS];keep=[]
    for X_,ok,q,wd,c in P_['roads']:
        if c=='trunk_link' and shapely.LineString(L['R04']).distance(shapely.Point(X_.mean(0)))<20:continue   # the map's own line of that ramp
        inn=box_(G,*X_.T)
        if c in('trunk_link','primary','tertiary') and inn.any():
            ok=ok&~inn&~((X_[:,0]>-5830)&(X_[:,0]<BOX[0]+1)&(X_[:,1]>3250))
            if not ok.any():continue
        keep.append((X_,ok,q,wd,c))
    P_['roads']=keep;body=shapely.union_all([shapely.LineString(v).buffer(HALF[k]+4.5) for k,v in L.items()]+[shapely.Polygon(q).buffer(2) for q,_ in LAKES.values()]+[shapely.Polygon(q) for q in PLOTS]);shapely.prepare(body)
    n0=len(P_['blds']);P_['blds']=[b for b in P_['blds'] if not body.intersects(shapely.Polygon(b['c']))];restyle(G,P_['blds']);print('jalukbari: pools',{k:round(v,2) for k,v in P_['pools'].items()},'houses cleared',n0-len(P_['blds']),'roads left',len(keep))
sq=lambda x,y,a,b=None,t=0.:[(x+u*a/2*math.cos(t)-v*(b or a)/2*math.sin(t),y+u*a/2*math.sin(t)+v*(b or a)/2*math.cos(t)) for u,v in((-1,-1),(1,-1),(1,1),(-1,1))]
PLOTS=[sq(-5313,2924,34),sq(-5277,3006.5,15),sq(-5083,3080,24,20),sq(-5246,3324,26,24),sq(-5118,3081,26,24),sq(-5279,2912,10)]   # memorial, golden dome, market, unfinished house, kiosks: own buildings stand here
LOOK=[((-5334,2956),2,(.78,.90,.96),None),((-5052,3090),4,(.95,.80,.50),None),((-5072,3116),5,(.72,.74,.78),None),((-5143,3112),4,(.80,.52,.42),None),((-5163,3127),5,(.90,.90,.87),None),((-5170,3152),4,(.62,.70,.76),None),((-5194,3178),3,(.66,.76,.64),None),((-5231,3260),3,(.72,.72,.70),None),((-5370,2998),3,(.94,.94,.92),None),((-5438,3073),4,(.93,.92,.84),None),((-5461,3076),3,(.95,.95,.94),None),((-5482,3094),4,(.90,.88,.78),None),((-5418,3247),2,(.84,.80,.72),None)]
def restyle(G,BL):   # storeys and colours seen in the photos
    for p,fl,c,ty in LOOK:
        b=min(BL,key=lambda b:np.hypot(*(np.mean(b['c'],0)-p)))
        if np.hypot(*(np.mean(b['c'],0)-p))<14:b['fl']=fl;b['tc']=np.array(c);b['ty']=ty
# ---------- before the highway is drawn: paths, heights, where its barrier opens, what has to stay free
def plan(G,JN):
    Path,g1,lat,pick,sta,samp,ter=(G[k] for k in('Path','g1','lat','pick','sta','samp','ter'));J={};H=G['H']
    for k in ROAD:
        P=Path(line(G,k));P.sec=np.minimum(G['KT'].query(P.X)[1]//G['CH'],G['NS']-1);P.w=HALF[k];P.F=g1(samp(ter,*P.X.T)+.2,2)-(.055 if k=='R04' else 0);P.v=np.zeros(P.n);P.K=cKDTree(P.X);P.z=P.F+.05;P.on=np.zeros(P.n,bool);J[k]=P
        if k not in RISE:continue
        i,off,dd=lat(P.X);e=np.abs(off)-pick(G['ED'],i,off);q=[];R=RISE[k];hi=pick(G['dz'],i,off)
        for j,r in enumerate(R):
            if r=='deck':
                ok=np.flatnonzero(e>P.w+.6);m=ok[0] if j==0 else ok[-1];P.on[:m+1 if j==0 else None]=1
                if j:P.on[:m]=0;P.on[m:]=1
                q.append((P.s[m],hi[m]-.05))
            else:x,h=(PT[r[0]],r[2]) if isinstance(r[0],str) else (None,r[2]);p=np.array([np.interp(r[1]-1,np.arange(len(x)),x[:,c]) for c in(0,1)]) if x is not None else np.array(r[:2],float);n=int(P.K.query(p)[1]);q.append((P.s[n],P.F[n]+.05+h))
        q=np.array(sorted(q));z=g1(np.interp(P.s,q[:,0],q[:,1]),5. if k=='R08' else 3.);low=P.s<q[0,0] if R[0]!='deck' else P.s>q[-1,0];z=np.where(low,P.F+.05,z);z=np.where(P.on,hi-.05,z);t=np.clip(np.abs(np.arange(P.n)-(np.flatnonzero(P.on)[-1] if R[0]=='deck' else np.flatnonzero(P.on)[0]))/6,0,1);z=np.where(P.on,z,z*t+g1(z,2)*(1-t));P.z=np.where(P.on,z,np.maximum(z,P.F+.05));P.v=P.z-P.F-.05
        if G['PART']==0:print('ramp',k,'%.0f m'%P.s[-1],'highest %.1f'%P.v.max(),'steepest %.1f%%'%(100*np.abs(np.gradient(P.z,P.s)).max()),'at',np.round(P.X[np.abs(np.gradient(P.z,P.s)).argmax()]))
    gap={1:np.zeros(H.n,bool),-1:np.zeros(H.n,bool)}
    J['merge']={k:merge(G,J[k],k,gap) for k in RAMPS};import approach;L=J['loop']=approach.track(NSp(**G));J['merge']|={'loop%+d'%e:merge(G,L,'loop%+d'%e,gap,L.half[e]) for e in(1,-1)}
    for k in('R09','R16'):   # the barrier of the highway is open where a ramp crosses it
        P=J[k];i,off,_=lat(P.X);f=np.linspace(0,P.n-1,P.n*8);o=np.interp(f,np.arange(P.n),off);a=np.interp(f,np.arange(P.n),sta[i]);ii=np.searchsorted(sta,a).clip(0,H.n-1);ed=pick(G['ED'],ii,o);lev=np.abs(np.interp(f,np.arange(P.n),P.z)-pick(G['dz'],ii,o))<.8;m=lev&(np.abs(o)>ed-P.w+.3)&(np.abs(o)<ed+P.w-.2)
        for v in np.unique(ii[m]):gap[int(np.sign(o[m].mean()))][max(0,v-1):v+2]=1
    J['gap']=gap;J['F']=lambda p:samp(ter,*np.atleast_2d(p).T)+.2
    rail_(G,J)
    low=[shapely.LineString(P.X[~P.on&(P.v<5.)]).buffer(P.w+2.6) for k,P in J.items() if k in ROAD and (~P.on&(P.v<5.)).sum()>1]+[shapely.LineString(J['R04'].X).buffer(J['R04'].w+1.)];u=shapely.union_all(low+[shapely.Polygon(q) for q,_ in LAKES.values()]+[shapely.Polygon(q) for q in PLOTS]);shapely.prepare(u);J['body']=u;J['zone']=shapely.union_all([shapely.LineString(v).buffer(46) for v in PT.values()])
    f0=JN.free;JN.free=lambda p:f0(p)&~shapely.contains_xy(u,*np.atleast_2d(p).T)
    at=lambda sd:shapely.contains_xy(u,*(H.X+H.L*(sd*G['SO'][sd])[:,None]).T)
    for sd in(1,-1):JN.gap[sd]=JN.gap[sd]|at(sd)
    if G['PART']==0:print('highway barrier open',{sd:[tuple(np.round(sta[[a,b-1]],2)) for a,b in G['runs'](m)] for sd,m in gap.items()})
    return J
# ---------- where a ramp leaves or joins the highway: one paved surface between the two, with one barrier round its outside
GORE=1.7   # the wedge between both roads is paved until it is about twice as wide
def blend(G,P,sd):   # between the highway (side sd) and the road P
    H,lat,ED,dz=G['H'],G['lat'],G['ED'],G['dz']
    def over(p):   # distance outside the tarmac of the highway and of the ramp, height between both
        p=np.atleast_2d(p);j,of,_=lat(p);x=np.clip(j+((p-H.X[j])*H.T[j]).sum(1)/np.gradient(H.s)[j],0,H.n-1.001);at=lambda v,x:np.interp(x,np.arange(len(v)),v);m=P.K.query(p)[1];y=np.clip(m+((p-P.X[m])*P.T[m]).sum(1)/np.gradient(P.s)[m],0,P.n-1.001)
        dh=np.maximum(0,sd*of-at(ED[sd],x));dr=np.maximum(0,np.abs(((p-P.X[m])*P.L[m]).sum(1))-P.w);zh,zr=at(dz[sd],x),at(P.z,y);return dh,dr,np.where(dh+dr<1e-3,zh,(zh*dr+zr*dh)/np.maximum(dh+dr,1e-3)),x,y
    return over
def merge(G,P,k,gap,part=True):   # part: which end of a road that meets the highway twice
    H,lat,pick,ED,dz=G['H'],G['lat'],G['pick'],G['ED'],G['dz'];i,off,_=lat(P.X);on=P.on&part;sd=1 if np.median(off[on])>0 else -1;ed=pick(ED,i,off);near=((np.abs(off)-P.w-ed<6.5)&(np.abs(P.z-pick(dz,i,off))<(.3 if k=='R04' else 1.3))|on)&part
    a=b=int(np.flatnonzero(on).mean())
    while a>0 and near[a-1]:a-=1
    while b<P.n-1 and near[b+1]:b+=1
    I=np.arange(max(0,i[a:b+1].min()-8),min(H.n-1,i[a:b+1].max()+9));R=np.arange(a,b+1);side=lambda X,L,o:X+L*np.reshape(o,(-1,1));poly=lambda u,v:shapely.Polygon(np.r_[u,v[::-1]]).buffer(0)
    hw=lambda e:poly(H.X[I],side(H.X[I],H.L[I],sd*(ED[sd][I]+e)));rp=lambda e:poly(side(P.X[R],P.L[R],np.full(len(R),P.w+e)),side(P.X[R],P.L[R],np.full(len(R),-P.w-e)))
    U=shapely.union_all([hw(.66),rp(.62)]).buffer(GORE,quad_segs=12).buffer(-GORE,quad_segs=12);deep=lambda X:np.where(shapely.contains_xy(U,*X.T),shapely.distance(shapely.points(X),U.boundary),0)
    q=deep(side(H.X[I],H.L[I],sd*(ED[sd][I]+.34)))>.45;q[:3]=q[-3:]=0;gap[sd][I]|=q;ins={}
    for e in(1,-1):ins[e]=np.zeros(P.n,bool);ins[e][R]=deep(side(P.X[R],P.L[R],np.full(len(R),e*(P.w+.3))))>.45;ins[e]|=on&(np.abs(off)<ed)
    over=blend(G,P,sd)
    lip=[poly(side(H.X[c],H.L[c],sd*ED[sd][c]),side(H.X[c],H.L[c],sd*(ED[sd][c]+.66))) for c in(I[u:v] for u,v in G['runs'](~gap[sd][I])) if len(c)>1]
    if G['PART']==0:w=over(H.X[I]+H.L[I]*(sd*(ED[sd][I]+.3))[:,None]);print('merge',k,'highway open',np.round(G['sta'][I[q][[0,-1]]],2),'widest step between both %.2f m'%np.abs(w[2]-dz[sd][I])[q].max())
    return NSp(sd=sd,U=U,top=U.difference(shapely.union_all([hw(0),rp(0)]+lip)),ins=ins,over=over,R=R,zone=np.isin(np.arange(P.n),R),hop=~gap[sd])
def gore(g,P,k,M,bank=None):   # bank: earth slopes down to the ground instead of the side of a deck; with a concrete barrier or a steel rail
    F=lambda p:g.samp(g.ter,*np.atleast_2d(p).T)+.2
    for p in getattr(M.top,'geoms',[M.top]):   # the surface, and its underside where it is high up
        if p.geom_type!='Polygon' or p.area<.02:continue
        t=[shapely.get_coordinates(shapely.geometry.polygon.orient(z))[:3] for z in shapely.constrained_delaunay_triangles(shapely.segmentize(p,2.)).geoms]
        for v in t:
            kk=min(int(g.KT.query(v.mean(0))[1])//g.CH,g.NS-1)
            if not g.mine(kk):continue
            dh,dr,z,*_=M.over(v);z=z-.004;g.get('rp'+k,kk,'side').add(np.c_[v,z],[[0,1,2]],np.c_[.14+.06*np.minimum(dh,dr),v[:,1]/12])
            if bank is None and z.mean()-F(v).mean()>2.2:g.get('rp'+k,kk,'slab').add(np.c_[v,z-1.5],[[0,2,1]],v/4,(.5,.5,.48))
    B=M.U.buffer(-.32,quad_segs=12);B=max(getattr(B,'geoms',[B]),key=lambda a:a.area);B=shapely.geometry.polygon.orient(B).exterior;n=int(B.length);X=shapely.get_coordinates(shapely.line_interpolate_point(B,np.arange(n)*B.length/n))
    dh,dr,z,x,y=M.over(X);H=g.H;ok=(dh>.12)&(dr>.12);i,j=np.floor(x).astype(int),np.floor(y).astype(int);have=(np.abs(dh-.34)<.2)&M.hop[i]&M.hop[i+1]
    for e in(1,-1):have|=(np.abs(dr-.3)<.2)&(((X-P.X[j])*P.L[j]).sum(1)*e>0)&~M.ins[e][j]&~M.ins[e][np.minimum(j+1,P.n-1)]
    m=ok&~have;r=int(np.flatnonzero(~m)[0]);m=np.roll(m,-r);X,z,ok=(np.roll(a,-r,0) for a in(X,z,ok))   # start where nothing is missing
    for a,b in g.runs(m):
        if b-a<2:continue
        a,b=max(0,a-1),min(n,b+1);Q=g.Path(np.c_[g.g1(X[a:b,0],.8),g.g1(X[a:b,1],.8)]);Q.X[[0,-1]]=X[[a,b-1]];Q.sec=np.minimum(g.KT.query(Q.X)[1]//g.CH,g.NS-1);h=z[a:b];o=np.zeros(Q.n)
        if bank:
            v=np.maximum(h-F(Q.X)+.25,0);e=-1.15-1.6*v;c=(.46,.46,.27);g.rib(Q,'vg','ground',o-.28,h-.01,o-1.15,h+.03,None,(0,1),4.,c,1);g.rib(Q,'vg','ground',o-1.15,h+.03,e,F(Q.X+Q.L*e[:,None])-.55,None,(0,1),4.,c,1)
            for t in shapely.constrained_delaunay_triangles(shapely.segmentize(max(getattr(q:=shapely.LineString(Q.X).buffer(3.).difference(M.U.buffer(-.03)),'geoms',[q]),key=lambda p:p.area),1.)).geoms:   # soil inside the tip, where the two slopes meet
                w=shapely.get_coordinates(shapely.geometry.polygon.orient(t))[:3];kk=min(int(g.KT.query(w.mean(0))[1])//g.CH,g.NS-1);g.get('vg',kk,'ground').add(np.c_[w,M.over(w)[2]-.03-.62*np.maximum(0,shapely.distance(shapely.points(w),M.U)-.8)],[[0,1,2]],w/4,c)
            if bank=='jersey':g.prof(Q,'rpjw','jersey',o,h,g.JB,step=1)
            else:
                g.prof(Q,'rpjw','steel',o-.3,h,g.WB,c=(.70,.70,.67),step=1)
                for c in range(0,Q.n,3):g.prop('wpost',Q.X[c]-Q.L[c]*.38,h[c],math.atan2(Q.T[c][1],Q.T[c][0])-math.pi/2,k=Q.sec[c])
            continue
        g.prof(Q,'rp'+k,'jersey',o,h,g.JB,step=1);g.prof(Q,'fc','steel',o,h+1.18,g.TUBE,None,4.,(.58,.54,.48),1);g.rib(Q,'rp'+k,'slab',o-.34,h-1.55,o-.34,h+.03,None,(0,1),3.,(.84,.82,.75),step=1)
        for c in range(1,Q.n-1,4):g.prop('stub',Q.X[c],h[c]+.86,math.atan2(Q.T[c][1],Q.T[c][0])-math.pi/2,k=Q.sec[c])
def rail_(G,J):   # where the two railway tracks cross the trunk road: middle, level of the rails, how long the underpass is, its slant
    R6,R7=J['R06'],J['R07'];l=shapely.LineString(R6.X);T=G['P_']['tracks']
    for a,X in enumerate(T):   # the photos put the bridge a little further east than the mapped tracks
        q=l.intersection(shapely.LineString(X))
        if q.geom_type=='Point' and abs(q.x+4985)<40:
            L=shapely.LineString(X);s=np.unique(np.r_[shapely.line_locate_point(L,shapely.points(X)),np.arange(0,L.length,4.)]);V=shapely.get_coordinates(shapely.line_interpolate_point(L,s));d=np.hypot(*(V-[q.x,q.y]).T);i=int(R6.K.query([q.x,q.y])[1]);T[a]=V+R6.T[i]*(EAST*np.cos(np.minimum(d/80,1)*np.pi/2)**2)[:,None]
    Q=[(X,l.intersection(shapely.LineString(X))) for X in G['P_']['tracks']];Q=[(X,np.array(q.coords[0])) for X,q in Q if q.geom_type=='Point' and abs(q.x+4985)<40]
    c6=np.mean([q for _,q in Q],0);i=int(R6.K.query(c6)[1]);t,n=R6.T[i],R6.L[i];j=int(R7.K.query(c6)[1]);o7=float((R7.X[j]-c6)@n);C=c6+n*o7*.5-n*o7*.5;c7=np.mean([np.array(shapely.LineString(R7.X).intersection(shapely.LineString(X)).coords[0]) for X,_ in Q],0);sh=float((c7-c6)@t)/2;C=C+t*sh;z=float(R6.F[i])
    X=max(Q,key=lambda q:q[1]@t)[0];l_=shapely.LineString(X);q=shapely.get_coordinates(shapely.line_interpolate_point(l_,np.linspace(0,l_.length,max(8,int(l_.length/5)))));P=G['Path'](np.c_[G['g1'](q[:,0],3),G['g1'](q[:,1],3)]);s0=float(P.s[cKDTree(P.X).query(C)[1]]);J['rail']=NSp(C=C,t=t,n=n,z=z,o6=0.,o7=o7,top=5.85,P=P,s0=s0)
    r=J['rail'];U=[]   # the tracks cross at a slant and the bridge is built along them: m(u) is its middle at u metres to the left of the eastbound road
    for X,_ in Q:v=shapely.get_coordinates(shapely.segmentize(shapely.LineString(X),2.));v=np.c_[(v-C)@n,(v-C)@t];v=v[np.abs(v).max(1)<45];v=v[v[:,0].argsort()];U.append(v)
    a,b=o7-5.9,5.9;S=np.array([[np.interp(u,v[:,0],v[:,1]) for u in(a,b)] for v in U]);M=S.mean(0);k=float((M[1]-M[0])/(b-a));c=1/math.hypot(1,k);r.k=k;r.m=lambda u:float(M[0]+(u-a)*k);r.hl=float(np.ptp(S[:,0]))/2+2.35/c+.75;r.u=(a,b);r.d=(n+t*k)*c;r.q=(t-n*k)*c;r.cos=c;r.at=lambda u,s:C+n*u+t*s
    r.wing_=lambda e:(lambda u:((u,r.m(u)+e*r.hl),(u-e*k*c*WING,r.m(u)+e*(r.hl+c*WING))))(a if e<0 else b)   # the wing walls stand square to the tracks: south-west (-1) and north-east (1)
    w=r.at(a,r.m(a)-r.hl);e=w-r.q*WING;r.wing=e;r.fence=np.array([e-r.q*.4,(-4991.3,3041.3),(-4995.,3038.4),(-4998.2,3033.6),(-5001.2,3027.4),(-5004.2,3019.3)]);r.apron=shapely.Polygon([r.at(-8,r.m(-8)-r.hl+1),w,e,*r.fence[1:5],(-5006,3027),(-4996,3050)]).buffer(0)
    if G['PART']==0:print('railway bridge: middle',C.round(1),'slant %.0f deg'%math.degrees(math.atan(-k)),'length along the road %.1f'%(2*r.hl),'corner',w.round(1),'end of the wing wall',e.round(1))
EAST=3.5;WING=9.2   # metres
# ---------- shapes
def drape(g,pg,mt,h,c=(1,1,1),ob='rpg',cell=8.,uv='road'):   # a polygon laid over the ground, cut into squares
    if pg.is_empty:return
    a,b,c_,d=pg.bounds;F=g.J['F'];shapely.prepare(pg)
    for x in np.arange(math.floor(a/cell)*cell,c_,cell):
        for y in np.arange(math.floor(b/cell)*cell,d,cell):
            q=shapely.box(x,y,x+cell,y+cell)
            if not pg.intersects(q):continue
            k=min(int(g.KT.query((x+cell/2,y+cell/2))[1])//g.CH,g.NS-1)
            if not g.mine(k):continue
            r=q if pg.contains(q) else pg.intersection(q)
            for p in getattr(r,'geoms',[r]):
                if p.geom_type!='Polygon' or p.area<.02:continue
                if r is q:V=np.array([(x,y),(x+cell,y),(x+cell,y+cell),(x,y+cell)]);f=[[0,1,2],[0,2,3]]
                else:
                    t=[shapely.get_coordinates(shapely.geometry.polygon.orient(z))[:3] for z in shapely.constrained_delaunay_triangles(p).geoms]
                    if not t:continue
                    V=np.vstack(t);f=np.arange(len(V)).reshape(-1,3)
                u=.17+.28*np.abs((V[:,0]/16+.5)%1*2-1);g.get(ob,k,mt).add(np.c_[V,F(V)+h],f,np.c_[u,V[:,1]/12] if uv=='road' else V/4,c)
def rim(g,pg,mt,w,h,u=(0,.15),c=(1,1,1),ob='rpg'):   # dusty edge just inside a polygon
    F=g.J['F']
    for p in getattr(pg,'geoms',[pg]):
        for R in [p.exterior,*p.interiors]:
            q=shapely.get_coordinates(shapely.segmentize(R,4.))[:-1]
            if len(q)<6:continue
            ccw=R.is_ccw;t=np.roll(q,-1,0)-np.roll(q,1,0);t/=np.maximum(np.linalg.norm(t,axis=1),1e-6)[:,None];n=np.c_[-t[:,1],t[:,0]]*(1 if ccw==(R is p.exterior) else -1);e=q+n*w
            s=np.r_[0,np.cumsum(np.linalg.norm(np.roll(q,-1,0)-q,axis=1))];N=len(q);za,zb=F(q)+h,F(e)+h
            for i in range(N):
                j=(i+1)%N;k=min(int(g.KT.query(q[i])[1])//g.CH,g.NS-1)
                if not g.mine(k):continue
                v=[[*q[i],za[i]],[*q[j],za[j]],[*e[j],zb[j]],[*e[i],zb[i]]];f=[[0,1,2],[0,2,3]] if (q[j]-q[i])[0]*(e[i]-q[i])[1]-(q[j]-q[i])[1]*(e[i]-q[i])[0]>0 else [[0,2,1],[0,3,2]];g.get(ob,k,mt).add(v,f,[[u[0],s[i]/12],[u[0],s[i+1]/12],[u[1],s[i+1]/12],[u[1],s[i]/12]],c)
def carry(g,P,k,BR,side,jer):   # a ramp: asphalt, and what holds it up.  BR: the stretches on piers; side: wall, grass bank or stone-pitched bank; jer: where it has a concrete barrier
    z,w=P.z,P.w;up=P.v>.3;br=up&BR;o=w+.62;P.bank={};I,off,_=g.lat(P.X);M=g.J['merge'][k[:3]];gore(g,P,k,M,'jersey' if k=='R04' else None)
    low=lambda e:(lambda t:np.where(M.zone&(t[0]+t[1]<1e-3),np.minimum(z,t[2]-.03),z))(M.over(P.X+P.L*e*w));g.rib(P,'rp'+k,'side',w,low(1),-w,low(-1),P.v>.02,(.10,.90),12.,step=1)   # under the highway where both overlap
    for sd in(1,-1):
        ins=M.ins[sd];jer[sd]=jer[sd]|M.zone;rb=lambda ob,mt,o1,z1,o2,z2,*a,**q:g.rib(P,ob,mt,o1,z1,o2,z2,*a,**q) if sd>0 else g.rib(P,ob,mt,o2,z2,o1,z1,*a,**q)
        g.prof(P,'rp'+k,'jersey',sd*(w+.3)*np.ones(P.n),z,g.JB,jer[sd]&~ins,step=1);out=up&~ins;rb('rp'+k,'slab',sd*o,z-1.55,sd*o,z+.02,br&~ins,(0,1),3.,(.84,.82,.75),step=1)
        wl=np.zeros(P.n,bool)
        for knd,m in side[sd].items():
            m=m&out;q=m&~BR;m&=q|np.r_[False,q[:-1]]|np.r_[q[1:],False]   # up to the end wall of the bridge
            if knd=='wall':wl|=m;continue
            if knd=='fill':   # paved up to the wall of the highway
                f=np.maximum(np.abs(off)-g.pick(g.ED,I,off)-.64,w);rb('rp'+k,'dust',sd*f,z+.01,sd*w,z-.008,m|np.r_[False,m[:-1]]|np.r_[m[1:],False],(0,1),4.,(.86,.80,.70),step=1);continue
            lim=room(g,P,k,sd,o);sl=4. if knd=='pitch' else 1.5;run=np.clip(np.minimum(P.v*sl+.3,lim-(1.6 if knd=='pitch' else .3)),.2,None);run=g.g1(run,2);toe=o+run;zt=g.J['F'](P.X+P.L*(sd*toe)[:,None])-.35;one=np.ones((P.n,1));r=np.random.default_rng(7)
            c=np.array([.60,.55,.45])*one*(1+.10*r.normal(size=(P.n,1))) if knd=='pitch' else np.array([.33,.40,.19])*one*(1+.12*g.g1(r.normal(size=P.n),2)[:,None]);rb('rp'+k,'wash' if knd=='pitch' else 'ground',sd*toe,zt,sd*o,z+.02,m,(0,1),4.,(c*.9,c),step=1);P.bank[sd]=(o,z,toe,zt+.35,m)
            for q in(j for a,b in g.runs(m) for j in(a,b-1)):   # the open end of a bank: a wing wall
                if P.v[q]>.5:
                    V=[[*(P.X[q]+P.L[q]*sd*u),h] for u,h in((o-.5,P.F[q]-.6),(toe[q]+.25,zt[q]-.2),(toe[q]+.25,zt[q]+.5),(o+.3,z[q]+.08),(o-.5,z[q]+.01))];uv=np.array([[0,0],[toe[q]-o,0],[toe[q]-o,.5],[.8,P.v[q]],[0,P.v[q]]])*.25
                    for F in([[0,1,2],[0,2,3],[0,3,4]],[[2,1,0],[3,2,0],[4,3,0]]):g.get('rp'+k,P.sec[q],'slab').add(V,F,uv,(.66,.62,.54))
        rb('rp'+k,'slab',sd*o,P.F-.5,sd*o,z+.02,wl,(0,1),3.,(.86,.84,.77),step=1);rb('rp'+k,'slab',sd*(o+.02),z+.02,sd*(w-.04),z-.008,(out|np.r_[False,out[:-1]]|np.r_[out[1:],False])&~ins&(P.v>.02),(0,1),4.,(.62,.56,.46),step=1);P.ins=getattr(P,'ins',{});P.ins[sd]=ins
    g.rib(P,'rp'+k,'slab',-o,z-1.5,o,z-1.5,br,(0,2),4.,(.5,.5,.48),step=1);last=-99;e=np.flatnonzero(np.diff(br.astype(int)))
    for q in e:   # end walls of the bridge parts
        q=q+1;y=math.atan2(P.T[q][1],P.T[q][0])-math.pi/2;i,of=I[q],off[q]
        if P.v[q]>1.2 and abs(of)>g.pick(g.ED,i,of)+1:g.boxm(g.get('rp'+k,P.sec[q],'slab'),[*P.X[q],P.F[q]+P.v[q]/2-.7],(2*o-.1,.8,P.v[q]+.2),y,(.66,.62,.54))
    for j in range(P.n):
        i,of=I[j],off[j]
        if br[j] and P.v[j]>3.4 and P.s[j]-last>22 and abs(of)>g.pick(g.ED,i,of)+3.5 and not(j and not br[j-1]) and far_from_roads(g,P.X[j],k,2.2):
            last=P.s[j];y=math.atan2(P.T[j][1],P.T[j][0])-math.pi/2;m=g.get('rp'+k,P.sec[j],'slab');h=P.v[j];g.boxm(m,[*P.X[j],P.F[j]+h/2-1.35],(1.9,1.3,h-2.3),y,(.78,.77,.73));g.boxm(m,[*P.X[j],P.F[j]+.5],(1.94,1.34,1.2),y,(.58,.53,.45));g.boxm(m,[*P.X[j],z[j]-1.85],(w*1.75,1.5,.75),y,(.78,.77,.73));g.boxm(m,[*P.X[j],z[j]-2.35],(w*1.1,1.45,.5),y,(.76,.75,.71))
def room(g,P,but,sd,o):   # how far a bank may reach before it meets the next road or the highway's wall
    q=np.full(P.n,40.)
    for d in np.arange(30.,.4,-.8):
        x=P.X+P.L*sd*(o+d);hit=np.zeros(P.n,bool)
        for k,R in g.J.items():
            if k in ROAD and k!=but:e,n=R.K.query(x);hit|=(e<R.w+1.4)&(R.v[n]<3.5)
        i,of,_=g.lat(x);s=np.where(of>0,1,-1);hit|=np.abs(of)<g.pick(g.ED,i,of)+1.2;hit|=g.pick(g.SV,i,of)&(np.abs(np.abs(of)-g.pick(g.SO,i,of))<g.SW+1.2);q=np.where(hit,d,q)
    return q
def far_from_roads(g,p,but,e):
    for k,P in g.J.items():
        if k in ROAD and k!=but:
            d,n=P.K.query(p)
            if d<P.w+e and P.v[n]<4:return False
    i,of,_=g.lat(p);sd=1 if of[0]>0 else -1;return not(g.SV[sd][i[0]] and abs(abs(of[0])-g.SO[sd][i[0]])<g.SW+e)
# ---------- everything
APRON=[('16',.9,5.2,-6.6,-2.9),('07',.2,8.6,3.,8.3),('13',1.,13.2,3.,7.6),('13',5.4,9.3,3.,15.),('14',2.,6.5,3.,7.4),('14',6.3,8.4,3.,15.),('08',8.8,15.3,3.,7.),('06',1.,7.4,3.,7.),('03',.6,2.4,2.,6.4),('03',.6,1.6,-9.,-2.),('08',11.,15.3,-5.,-2.)]   # paved beside the lanes: road, from, to, metres to the left
def ground(g,K):
    J=g.J;L=[]
    for k,P in J.items():
        if k not in ROAD or k=='R04':continue
        for a,b in g.runs(P.v<.06):L.append(shapely.LineString(P.X[a:b]).buffer(P.w,cap_style='flat' if k in RAMPS else 'round'))
    for s,a,b,o1,o2 in APRON:q=[K[s].at(0,0,k=k) for k in K[s].walk(a,b,4.)];L.append(shapely.Polygon([x.p+x.l*o1 for x in q]+[x.p+x.l*o2 for x in q[::-1]]).buffer(0))
    L.append(shapely.LineString([(-5212.,3077.),(-5207.5,3062.),(-5203.,3046.)]).buffer(3.7,cap_style='flat'))   # the western service road comes out at the crossing
    L.append(J['rail'].apron)   # the wide mouth of road 17 beside the railway bridge
    A=shapely.union_all(L).buffer(3).buffer(-3);H=g.H;ed=shapely.Polygon([*[H.X[i]+H.L[i]*(g.ED[1][i]-.3) for i in range(H.n) if 8.1<g.sta[i]<17],*[H.X[i]-H.L[i]*(g.ED[-1][i]-.3) for i in range(H.n-1,0,-1) if 8.1<g.sta[i]<17]]).buffer(0);A=A.difference(ed);J['asph']=A
    sv=[]   # the service roads are drawn with the highway
    for sd in(1,-1):
        for a,b in g.runs(g.SV[sd]&(g.sta>-3)&(g.sta<17)):I=np.arange(a,b);sv.append(shapely.Polygon(np.r_[H.X[I]+H.L[I]*(sd*(g.SO[sd]-g.SW-.2))[I,None],(H.X[I]+H.L[I]*(sd*(g.SO[sd]+g.SW+.2))[I,None])[::-1]]).buffer(0))
    drape(g,A.buffer(2.6).difference(A.buffer(-.5)).difference(ed).difference(shapely.union_all(sv+[shapely.LineString(J[k].X[J[k].v>=.03]).buffer(J[k].w+.2,cap_style='flat') for k in RAMPS])),'dust',.035,(.88,.88,.90));drape(g,A,'side',.055);rim(g,A,'side',1.3,.067)
# what holds the ramps up and what stands on their edges, by photo: (road, from, to)
BRIDGE=dict(R03=[('03',2.7,3.4),('03',7.6,99)],R04=[],R05=[('05',-1,2.6)],R08=[('18',3.25,5),None,('08',1,3.3)],R15=[('10',2.6,99)])
SIDES=dict(R03={1:dict(bank=[]),-1:dict(bank=[])},R04={1:dict(bank=[('04',-1,.3)],wall=[('04',.3,2.7)]),-1:dict(fill=[])},R05={1:dict(bank=[]),-1:dict(bank=[])},R08={1:dict(wall=[('18',-1,3.3)],bank=[('08',3.2,11)]),-1:dict(wall=[('18',-1,3.3)],pitch=[('08',3.2,11)])},R15={1:dict(bank=[]),-1:dict(wall=[])})
JERSEY=dict(R03={1:[('03',2.5,3.6),('03',7.7,11)],-1:[('03',2.6,3.7),('03',7.5,11)]},R04={1:[('04',-1,2.7)],-1:[]},R05={1:[('05',-1,2.7)],-1:[('05',-1,3.0)]},R08={1:[('18',1,5),None,('08',1,10.4)],-1:[('18',1,5),None,('08',1,10.6)]},R15={1:[('15',.8,6),None,('10',1,4)],-1:[('15',3.7,6),None,('10',1,4)]})
def span(g,P,L):   # photo ranges -> samples; None between two: also what lies between them
    m=np.zeros(P.n,bool);I=[]
    for r in L:
        if r is None:continue
        a,b=sorted(int(P.K.query(at_(r[0],q))[1]) for q in(r[1],min(r[2],40)));a=0 if r[1]<0 else a;b=P.n-1 if r[2]>90 else b;m[a:b+1]=1;I.append((a,b))
    if None in L:m[min(a for a,b in I):max(b for a,b in I)+1]=1
    return m
def build(g):
    import jaluk_kit,jaluk_scene,landmarks
    g.J=g.JK;J=g.J
    for k in RAMPS:
        P=J[k];m=span(g,P,BRIDGE[k]);carry(g,P,k,m,{sd:{n:span(g,P,q) if q else np.ones(P.n,bool) for n,q in v.items()} for sd,v in SIDES[k].items()},{sd:span(g,P,v) for sd,v in JERSEY[k].items()})
    K=jaluk_kit.Kit(g,landmarks);ground(g,K)
    for nm,(q,_) in LAKES.items():
        z=g.P_['pools'][nm];pg=shapely.Polygon(q).buffer(1.5);k=int(g.KT.query(np.mean(q,0))[1])//g.CH;t=[shapely.get_coordinates(shapely.geometry.polygon.orient(v))[:3] for v in shapely.constrained_delaunay_triangles(pg).geoms];V=np.vstack(t);g.get('wa',k,'water').add(np.c_[V,np.full(len(V),z)],np.arange(len(V)).reshape(-1,3),V/12)
    jaluk_scene.build(g,K)
def at_(s,n):
    x=PT[s];N=len(x);return x[0]+(n-1)*(x[1]-x[0]) if n<1 else x[-1]+(n-N)*(x[-1]-x[-2]) if n>N else np.array([np.interp(n-1,np.arange(N),x[:,c]) for c in(0,1)])
