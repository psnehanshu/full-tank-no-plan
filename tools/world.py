"""Builds the world from the surveyed corridor (corridor.json + nh27.py), Overture roads/buildings and terrain tiles, and
exports it through Blender as one GLB plus one binary instance list per 400 m section.
usage: python world.py <data dir> <terrain dir> <out dir> prep          once: ground, building plots, side roads
       python world.py <data dir> <terrain dir> <out dir> <part> <parts>   every parts-th section; parts can run side by side
With ROAD=at in the environment the same is done for AT Road (corridor_at.json + atroad.py + at_scene.py), after the highway's prep."""
import cut,os,sys,json,math,pickle,numpy as np,shapely,shapely.affinity,shapely.ops,pyarrow.parquet as pq,pyarrow.compute as pc_
from pyproj import Transformer
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter,gaussian_filter1d,map_coordinates,median_filter,distance_transform_edt
from scipy.spatial import cKDTree
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE);import seam
AT=os.environ.get('ROAD')=='at'
if AT:import atroad as N
else:import nh27 as N
K0=seam.FIRST if AT else 0   # number of the first section in the files
D,TD,OUT=sys.argv[1:4];PREP=sys.argv[4]=='prep';WAY=sys.argv[4]=='way';PART,PARTS=(0,1) if PREP or WAY else (int(sys.argv[4]),int(sys.argv[5]))
rng=np.random.default_rng(27);T=Transformer.from_crs(4326,32646,always_xy=True);inv=Transformer.from_crs(32646,4326,always_xy=True)
J=json.load(open(HERE+('/corridor_at.json' if AT else '/corridor.json')));O=seam.O;Z0=52.;SP=4.;SW=3.1;CH=100   # sample step, half width of a service road, samples per section
g1=lambda a,s,**k:gaussian_filter1d(a,s,**{'mode':'nearest',**k})
utm=lambda c:np.array(T.transform(*np.asarray(c)[:,:2].T)).T-O
def table(f,cols=None):   # rows whose box touches the corridor
    t=pq.read_table(f'{D}/{f}.parquet',columns=cols);lo,la=inv.transform(np.array([X_[:,0].min()-900,X_[:,0].max()+900]),np.array([X_[:,1].min()-900,X_[:,1].max()+900]));b=t['bbox'].combine_chunks()
    return t.filter(pc_.and_(pc_.and_(pc_.less(b.field('xmin'),lo[1]),pc_.greater(b.field('xmax'),lo[0])),pc_.and_(pc_.less(b.field('ymin'),la[1]),pc_.greater(b.field('ymax'),la[0]))))
X_=np.array(J['mid'])
# ---------- the corridor: everything is measured from the middle between the carriageways, left (driving to Khanapara) positive
class Path:
    def __init__(s,X):
        s.X=np.asarray(X,float);s.n=len(s.X);s.s=np.r_[0,np.cumsum(np.hypot(*np.diff(s.X,axis=0).T))];t=np.gradient(s.X,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];s.T=t;s.L=np.c_[-t[:,1],t[:,0]]
H=Path(X_-O);st=np.array(J.get('st',[0,1]));sta=1+np.interp(H.s,st,np.arange(len(st)))
sta=J['base']+H.s/50 if AT else np.where(H.s<st[0],1+(H.s-st[0])/50,np.where(H.s>st[-1],len(st)+(H.s-st[-1])/50,sta))
within=lambda r:np.any([(sta>=a[0])&(sta<=a[1]) for a in r],0) if len(r) else np.zeros(H.n,bool)
has=lambda R,w:within([a[:2] for a in R if w in a[2].split()])
lerp=lambda q:np.interp(sta,*np.array(q,float).T)
KT=cKDTree(H.X)
def lat(p):   # nearest sample, signed distance from the middle, distance
    p=np.atleast_2d(p);d,i=KT.query(p);return i,((p-H.X[i])*H.L[i]).sum(1),d
# ---------- ground raster on a 10 m local grid
ST=10.;x0,x1=math.floor(seam.NX[:,0].min()/100-26)*100,math.ceil(seam.NX[:,0].max()/100+26)*100;y0,y1=math.floor(seam.NX[:,1].min()/100-26)*100,math.ceil(seam.NX[:,1].max()/100+26)*100
gx=np.arange(x0,x1+1,ST);gy=np.arange(y0,y1+1,ST)
def samp(F,x,y):
    x=np.asarray(x,float);r=map_coordinates(F,[(np.atleast_1d(y)-y0)/ST,(np.atleast_1d(x)-x0)/ST],order=1,mode='nearest')
    return r if x.ndim else float(r[0])
CACHE=OUT+('/prep_at.pkl' if AT else '/prep.pkl')
if PREP and AT:import at_ground;P_=at_ground.make(globals());hz=P_['hz']   # the highway's ground with a bed for this road
elif PREP:
    XX,YY=np.meshgrid(gx,gy);lo,la=inv.transform(XX+O[0],YY+O[1]);n=2**14*256;tx=(lo+180)/360*n;ty=(1-np.arcsinh(np.tan(np.radians(la)))/math.pi)/2*n;a0,a1,b0,b1=int(tx.min()//256),int(tx.max()//256),int(ty.min()//256),int(ty.max()//256)
    M=np.vstack([np.hstack([np.asarray(Image.open(f'{TD}/{a}_{b}.png').convert('RGB')).astype(np.float32) for a in range(a0,a1+1)]) for b in range(b0,b1+1)]);M=M[...,0]*256+M[...,1]+M[...,2]/256-32768
    lw=median_filter(M[::3,::3],7).repeat(3,0).repeat(3,1)[:M.shape[0],:M.shape[1]];bad=(M<36)|(M>520)|(np.abs(M-lw)>45);print('bad elevation pixels',int(bad.sum()),'of',bad.size);M=M[tuple(distance_transform_edt(bad,return_distances=False,return_indices=True))]
    dem=map_coordinates(M,[ty-b0*256,tx-a0*256],order=1,mode='nearest');nat=gaussian_filter(dem,3)-Z0;base=gaussian_filter(dem,8)-Z0
    # the river, cut below its water level
    im=Image.new('L',(len(gx),len(gy)));dr=ImageDraw.Draw(im)
    for r in pq.read_table(D+'/water.parquet').to_pylist():
        g=shapely.from_wkb(r['geometry'])
        if g.geom_type!='Polygon' or r['subtype'] not in('river','water','pond','reservoir','lake'):continue
        q=lambda c:[tuple(v) for v in (utm(c)-[x0,y0])/ST]
        if r['subtype']=='river':
            dr.polygon(q(g.exterior.coords),fill=255)
            for h in g.interiors:
                if shapely.Polygon(h).area*1.1e10>9000:dr.polygon(q(h.coords),fill=0)
    river=gaussian_filter((np.asarray(im)>0).astype(float),1.1);zw=N.WATERZ-Z0;im=Image.new('L',(len(gx),len(gy)));dr=ImageDraw.Draw(im)   # the lake at Amingaon lies higher than the river
    for r in pq.read_table(D+'/water.parquet').to_pylist():
        g=shapely.from_wkb(r['geometry'])
        if g.geom_type=='Polygon' and r['subtype']=='reservoir' and sta[KT.query(utm([g.centroid.coords[0]]))[1][0]]<-60:dr.polygon([tuple(v) for v in (utm(g.exterior.coords)-[x0,y0])/ST],fill=255)
    lake=gaussian_filter((np.asarray(im)>0).astype(float),.8);zl=N.LAKEZ-Z0
    G_=lerp(N.GROUND)-Z0;w=np.clip((1-sta)/4,0,1);hz=G_*w+g1(samp(base,*H.X.T),25)*(1-w)
    dist,ix=KT.query(np.c_[XX.ravel(),YY.ravel()],k=6,workers=-1);w=1/(dist+2)**2;rz=((hz[ix]*w).sum(1)/w.sum(1)).reshape(XX.shape);ii=ix[:,0];oo=((np.c_[XX.ravel(),YY.ravel()]-H.X[ii])*H.L[ii]).sum(1);d=dist[:,0].reshape(XX.shape);ii=ii.reshape(XX.shape);oo=oo.reshape(XX.shape)
    # the old bridge approaches show up as a wide bump in the elevation tiles: they are modelled separately
    near=np.clip((260-np.abs(oo))/90,0,1)*(sta[ii]<1);cap=(np.interp(sta[ii],*np.array(N.GROUND).T)-Z0)+3+np.clip(np.abs(oo)-60,0,400)*.02;nat=np.where(near>0,nat*(1-near)+np.minimum(nat,np.maximum(cap,-2.))*near,nat)
    b=np.clip(river*1.5-.25,0,1);nat=nat*(1-b)+(zw-5)*b;nat=np.where(river<.12,np.maximum(nat,zw+.6),nat)
    b=np.clip(lake*2-.5,0,1);far=gaussian_filter(lake,3);nat=np.where((lake<.25)&(far>.01),np.maximum(nat,zl+.5),nat);nat=nat*(1-b)+np.minimum(nat,zl-2)*b
    hill=within([a[:2] for a in N.FOREST if a[2]=='L'])[ii]&(oo>0)|within([a[:2] for a in N.FOREST if a[2]=='R'])[ii]&(oo<0)&(sta[ii]>200);n0,n1=np.where(hill,22,33),np.where(hill,34,75)
    f=np.clip((d-n0)/n1,0,1);f=f*f*(3-2*f);f=np.maximum(f,np.clip(lake*2-.6,0,1)*(d>45));span=(sta[ii]>-46.4)&(sta[ii]<-21.8);f=np.where(span,1,f);ter=(rz-.22)*(1-f)+nat*f;slope=np.hypot(*np.gradient(nat,ST))
    noise=gaussian_filter(rng.normal(size=ter.shape),4);noise/=noise.std()
    lo_=nat[::12,::12];valley=gaussian_filter(np.pad(lo_,0),1);from scipy.ndimage import minimum_filter,zoom;valley=gaussian_filter(minimum_filter(valley,13),6);valley=map_coordinates(valley,[np.arange(nat.shape[0])[:,None]/12+np.zeros((1,nat.shape[1])),np.arange(nat.shape[1])[None]/12+np.zeros((nat.shape[0],1))],order=1,mode='nearest');high=np.clip((nat-valley-13)/12,0,1)[...,None]
    fine=np.array([.30,.50,.20]);dry=np.array([.39,.50,.24]);forest=np.array([.24,.34,.17]);dirt=np.array([.47,.50,.32])
    k1=np.clip(.5+noise*.35,0,1)[...,None];col=fine*(1-k1)+dry*k1;k2=np.clip((slope-.10)/.12,0,1)[...,None];col=col*(1-k2)+forest*k2*(1+.12*noise[...,None])
    k3=np.clip(1-(d-20)/30,0,1)[...,None]*.75;col=np.clip(col*(1-k3)+dirt*k3,0,1);wood=np.clip(gaussian_filter((hill&(d<230)).astype(float),1.5),0,1)[...,None];col=col*(1-wood)+np.array([.17,.27,.12])*wood
    fl_=np.clip((d-60)/80,0,1)[...,None];col=np.clip(col*(1-.45*fl_)+np.array([.34,.46,.21])*.45*fl_,0,1);col=col*(1-high)+np.array([.055,.075,.03])*high;sand=np.maximum(np.clip(gaussian_filter(river,2)*3,0,1)*.7,np.clip(gaussian_filter(lake,1)*2.4,0,1)*.45)[...,None];col=col*(1-sand)+np.array([.60,.56,.42])*sand
    import hubs;hubs.level(ter,col,gx,gy,O,H,sta)
    P_={k:np.asarray(v,np.float32) for k,v in dict(ter=ter,d=d,col=col,slope=slope,noise=noise,river=np.maximum(river,lake),lake=lake).items()};P_|=dict(ii=ii.astype(np.int32),hz=hz);print('ground',ter.shape,'%.0f..%.0f m'%(ter.min()+Z0,ter.max()+Z0))
else:
    P_=pickle.load(open(CACHE,'rb'));hz=P_['hz']
    if not AT and os.path.exists(OUT+'/ground.npz'):   # what AT Road did to the ground; it also takes over the houses and side roads that are nearer to it
        q=np.load(OUT+'/ground.npz');P_['ter'],P_['col']=q['ter'],q['col'];P_['dall']=np.minimum(P_['d'],q['d']);P_['blds']=[b for b in P_['blds'] if not seam.at(b['pc'])[0]];P_['roads']=[(X,ok&~seam.at(X),*z) for X,ok,*z in P_['roads']]
ter,d,col,slope,noise,river,lake=(P_[k] for k in('ter','d','col','slope','noise','river','lake'));zw=N.WATERZ-Z0;zl=N.LAKEZ-Z0
# ---------- widths and heights of the two carriageways (index 1: L, -1: R)
W_={1:g1(lerp(N.WIDTH_L),5),-1:g1(lerp(N.WIDTH_R),5)};wb=np.clip((-.5-sta)/3,0,1);ap=np.array(J.get('apart',np.zeros(H.n)))
mi={sd:g1(lerp(N.MEDIAN),3)*(1-wb)+wb*np.maximum(.5,g1(ap,6)/2-W_[sd]/2) for sd in(1,-1)};SH={1:lerp(N.SHOULDER_L),-1:lerp(N.SHOULDER_R)};ED={sd:mi[sd]+W_[sd]+SH[sd] for sd in(1,-1)}   # ED: outer edge, shoulder included
lift={}
for sd,L_,DK in((1,N.LIFT_L,N.DECK_L),(-1,N.LIFT_R,N.DECK_R)):l=g1(np.where(sta<-5,np.maximum(lerp(DK)-Z0-hz,0),lerp(L_)),6);w=np.clip((-6-sta)/2,0,1);l=l*(1-w)+w*np.maximum(g1(lerp(DK),6)-Z0-hz,0);l[l<.12]=0;lift[sd]=l   # beside the river the deck is smoothed, not its height above the steep banks
dz={sd:hz+lift[sd] for sd in(1,-1)};up={sd:lift[sd]>.3 for sd in(1,-1)}
pick=lambda A,i,of:np.where(np.asarray(of)>0,A[1][i],A[-1][i])
svL,svR=within(N.SERVICE_L),within(N.SERVICE_R)
SL=np.maximum(g1(np.where(svL,np.maximum(np.array(J.get('svL',SH[1]*0)),ED[1]+7.2),ED[1]+7.2),8),ED[1]+6.6);SR_=np.maximum(g1(np.maximum(np.array(J.get('svR',SH[1]*0)),ED[-1]+7.2),8),ED[-1]+6.6)
for sd,q in N.SERVICE_AT:q=np.array(q);A=SL if sd>0 else SR_;m=(sta>=q[0,0])&(sta<=q[-1,0]);A[m]=np.interp(sta[m],*q.T)   # surveyed places
SV={1:svL,-1:svR};SO={1:SL,-1:SR_};BANK={1:within(N.BANK_L)&up[1],-1:within(N.BANK_R)&up[-1]};SPAN={1:within([N.SPAN_L]),-1:within([N.SPAN_R])};RUN=1.7   # embankments fall 1 in RUN
plot=lambda sd:np.where(SV[sd],SO[sd]+SW+1.6,ED[sd]+3.5+np.where(BANK[sd],lift[sd]*RUN+2,0))   # where building plots start
# ---------- mapped roads: ramps that leave the ground, the railway, everything else
WD=dict(trunk=8.6,trunk_link=6,primary=8,primary_link=6,secondary=7,secondary_link=6,tertiary=6,residential=4.6,unclassified=4.6,living_street=4,service=3.6)
JS=np.array([3.7,2.6])   # around Jalukbari the map sits this much south-west of the survey
if PREP:
    ramps=[];rails=[];roads=[];loop=[];water=samp;LM_EDGE=33.
    if AT:import at_scene as LM_
    for r in table('segment').to_pylist():
        c=r['class'];lv=max([x['value'] for x in(r['level_rules'] or []) if x.get('value') is not None] or [0]);nm=(r['names'] or {}).get('primary') or '';X=utm(shapely.from_wkb(r['geometry']).coords)
        if len(X)<2:continue
        ds,i=KT.query(X);jb=(sta[i].mean()<16)&(sta[i].mean()>-14)
        if r['subtype']=='rail':
            if ds.min()<700 and not(AT and c=='unknown'):rails.append((X,c))
            continue
        if r['subtype']!='road' or ds.min()>470:continue
        if AT and (not seam.at(X).any() or LM_.taken(X,c)):continue
        if c in('trunk','trunk_link') and lv>0:
            if 'Ramp' in nm or (jb and np.median(ds)>30):ramps.append(X+JS)
            continue
        if c not in WD or lv>0:continue
        if jb and c=='trunk':   # the U-turn below the highway just before Jalukbari has its own builder, see approach.py
            i,of,_=lat(X)
            if sta[i].min()>-11 and sta[i].max()<-5 and np.abs(of).max()>14:loop.append(shapely.LineString(X));continue
        if jb and c in('trunk','trunk_link','primary'):X=X+JS
        if c=='trunk' and -72.4<sta[i].mean()<-60.8:   # slip roads and crossings at Amingaon Chariali: only the road that leaves west is kept here, see amingaon.py
            i,of,_=lat(X)
            if of.min()>-30:continue
            X=X[of<-LM_EDGE] if (of<-LM_EDGE).sum()>1 else X[of<-LM_EDGE+12]
            if len(X)<2:continue
        ow=any((a.get('access_type')=='denied' and (a.get('when') or {}).get('heading')=='backward') for a in(r['access_restrictions'] or []));c='trunk_link' if c=='trunk' else c
        s=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))]
        if s[-1]<6:continue
        q=np.linspace(0,s[-1],max(2,int(s[-1]/6)));X=np.c_[np.interp(q,s,X[:,0]),np.interp(q,s,X[:,1])];i,of,dd=lat(X)
        og=within(N.OPENINGS)|SPAN[1]&SPAN[-1];edge=np.where(pick(SV,i,of),pick(SO,i,of)+SW+.5,pick(ED,i,of)+1);tx=np.gradient(X,axis=0);tx/=np.maximum(np.linalg.norm(tx,axis=1),1e-6)[:,None];ok=(dd<450)&((np.abs(of)>edge)|(og[i]&(np.abs((tx*H.L[i]).sum(1))>.62)))&(samp(river,*X.T)<.25)   # below the flyovers only what really crosses
        if AT:ok&=seam.at(X)
        if ok.any():roads.append((X,ok,q,WD[c],c))
    RP=[]
    m=shapely.ops.linemerge([shapely.LineString(x) for x in ramps]);RP=[shapely.get_coordinates(g) for g in(m.geoms if hasattr(m,'geoms') else [m])]
    real=[x for x,c_ in rails if c_!='unknown'];rails=[x for x,_ in rails];P_['tracks']=[shapely.get_coordinates(g) for g in (lambda m:m.geoms if hasattr(m,'geoms') else [m])(shapely.ops.linemerge([shapely.LineString(x) for x in real]))]   # metro lines are on the map, but not built yet
    RL=[shapely.get_coordinates(g) for g in (lambda m:m.geoms if hasattr(m,'geoms') else [m])(shapely.ops.linemerge([shapely.LineString(x) for x in rails]))]
    loop=shapely.LineString([(9e5,9e5),(9e5,9e5+9)]) if AT else shapely.ops.linemerge(loop);P_|=dict(ramps=RP,rails=RL,roads=roads,loop=shapely.get_coordinates(loop));print('loop',loop.geom_type,int(loop.length));print('ramps',[int(shapely.LineString(x).length) for x in RP],'rails',[int(shapely.LineString(x).length) for x in RL],'side roads',len(roads))
RP=[shapely.LineString(x) for x in P_['ramps']];roads=P_['roads'];PK=cKDTree(np.vstack([shapely.get_coordinates(shapely.segmentize(l,6)) for l in RP+[shapely.LineString(P_['loop'])]]));RK=cKDTree(np.vstack([shapely.get_coordinates(shapely.segmentize(shapely.LineString(x),6)) for x in P_['rails']]))
SK=cKDTree(np.vstack([x[ok] for x,ok,*_ in roads if ok.any()]))
# ---------- building plots: position (pushed clear of the service road), floors, look
walls=np.array([[.93,.90,.82],[.90,.85,.75],[.96,.95,.92],[.86,.89,.88],[.92,.82,.75],[.88,.88,.87],[.95,.89,.72],[.82,.87,.92],[.88,.80,.78],[.86,.90,.82],[.95,.94,.92],[.80,.79,.76]])
tins=np.array([[.58,.34,.28],[.72,.72,.71],[.68,.67,.65],[.58,.50,.44],[.48,.56,.64],[.78,.76,.72],[.44,.54,.48]])
if AT:import at_scene as LM
else:import landmarks as LM
if PREP:
    LD=np.array([[a[0]-O[0],a[1]-O[1]] for a in J.get('land',[])]).reshape(-1,2);LK=cKDTree(LD) if len(LD) else None;used=set();BL=[];moved=0
    cl=[shapely.Polygon([H.X[int(np.clip(np.searchsorted(sta,a),0,H.n-1))]+H.L[int(np.clip(np.searchsorted(sta,a),0,H.n-1))]*o for a,o in q]) for q in LM.CLEAR]
    for w in table('building',['geometry','num_floors','bbox']).to_pylist():
        g=shapely.from_wkb(w['geometry']);g=max(g.geoms,key=lambda q:q.area) if g.geom_type=='MultiPolygon' else g;c=utm(g.exterior.coords)[:-1];pc=c.mean(0);pr=(c.sum(0)+c[0])/(len(c)+1);dc,ic=KT.query(pc)
        if dc>430 or len(c)<3 or AT and not seam.at(pc)[0]:continue
        pg=shapely.Polygon(c)
        if not pg.is_valid:continue
        pg=pg.simplify(.6);c=np.array(shapely.geometry.polygon.orient(pg).exterior.coords)[:-1];ar=pg.area;q=shapely.get_coordinates(shapely.segmentize(pg.exterior,3));ii_,of,_=lat(q);i0,o0,_=lat(pc);i0=int(i0[0]);sd=1 if o0[0]>0 else -1;lim=plot(sd)[i0]
        lo=(of*sd).min()
        if ar<14 or abs(o0[0])<lim-4 or lim-lo>9 or samp(river,*pc)>.2 or any(k.contains(shapely.Point(pc)) for k in cl):continue
        if lo<lim:m=H.L[i0]*sd*(lim-lo);c=c+m;pc=pc+m;pg=shapely.affinity.translate(pg,*m);q=q+m;moved+=1
        if RK.query(q)[0].min()<9 or PK.query(q)[0].min()<6:continue
        near=max(lo,lim)-lim+8;lk=LK.query(pr) if LK else (9,0);land=J['land'][lk[1]] if lk[0]<.4 and lk[1] not in used else None;h=rng.random();small=ar<190
        fl=w['num_floors'] or (1 if small and h<.78 else 2 if small else int(rng.choice([1,2,3,4,5],p=[.2,.25,.25,.2,.1])) if near<90 else int(rng.choice([1,2,3,4],p=[.35,.3,.25,.1])));fl=int(min(fl,12))
        if land:used.add(lk[1]);fl=land[2]
        elif near<60 and fl>5:fl=int(rng.choice([3,4,5]))
        ty=land[3] if land else None;tc=walls[rng.integers(len(walls))]*rng.uniform(.88,1.02)
        for a_,b_,p_,q_,f_,c_,t_ in LM.places.FLATS:
            if not land and a_<sta[i0]<b_ and p_<o0[0]<q_ and ar>280:fl=max(fl,f_);ty=t_;tc=np.array(c_)*rng.uniform(.95,1.02)
        if not land and near<60 and fl>=3 and rng.random()<(.03 if AT else .12):ty,tc='frame',np.array([.66,.66,.65])
        elif not land and near<40 and fl>=3 and rng.random()<.14:ty='glass';tc=np.array([[.62,.70,.72],[.35,.36,.38],[.55,.40,.34],[.80,.82,.80]][rng.integers(4)])
        if land or ty in('frame','glass'):tc=np.array(land[4] if land else tc);tc=.12+.88*tc if ty not in('glass','show') else .45+.55*tc
        BL.append(dict(c=c,pc=pc,ar=ar,fl=fl,near=near,i0=i0,sd=sd,ty=ty,tc=tc,shop=(ty=='flats' and near<30) if ty else near<26 and rng.random()<.72,sec=i0//CH,seed=len(BL)))
    nob=[shapely.Polygon([H.X[int(np.searchsorted(sta,a))]+H.L[int(np.searchsorted(sta,a))]*o for a,o in q]).buffer(0) for q in LM.approach.NOBUILD+LM.amingaon.NOBUILD];BL=[b for b in BL if not any(k.intersects(shapely.Polygon(b['c']).buffer(0)) for k in nob)]
    print('buildings',len(BL),'moved off the service road',moved,'landmarks placed',len(used),'of',len(LD),'missing',[tuple(np.round(J['land'][k][:2])) for k in range(len(LD)) if k not in used][:12]);P_['blds']=BL
    if AT:LM.prep(globals())
    else:import jalukbari;jalukbari.prep(globals())
    pickle.dump(P_,open(CACHE,'wb'));print('marks',H.s[-1],'sections',(H.n-2)//CH+1);sys.exit()
BL=P_['blds'];cent=np.array([[*b['pc'],math.sqrt(b['ar'])*.7] for b in BL]);BK=cKDTree(cent[:,:2])
import bpy
NS=(H.n-2)//CH+1;SEC=[int(v) for v in sys.argv[6].split('-')] if len(sys.argv)>6 else [0,NS];mine=lambda k:0<=k<NS and k%PARTS==PART and SEC[0]<=k<=SEC[1]   # an extra argument such as 0-4 builds only those sections
# ---------- mesh helper
class Me:
    def __init__(s):s.v=[];s.f=[];s.uv=[];s.c=[];s.n=0
    def add(s,v,f,uv=None,c=(1,1,1)):
        v=np.asarray(v,float).reshape(-1,3);f=np.asarray(f,int);m=len(v)
        s.v.append(v);s.f.append(f+s.n);s.n+=m
        s.uv.append(np.zeros((m,2)) if uv is None else np.asarray(uv,float).reshape(-1,2))
        c=np.asarray(c,float);s.c.append(np.broadcast_to(c,(m,3)) if c.ndim==1 else c)
def tri(q):q=np.asarray(q);return np.vstack([q[:,[0,1,2]],q[:,[0,2,3]]])
import way
if WAY:   # where one may drive, once all parts are built
    from scipy.ndimage import gaussian_filter
    low=gaussian_filter(ter,10/ST);ka=seam.FIRST;way.make(OUT,lambda x,y:samp(low,x,y),lambda p:np.where(seam.at(p),ka+np.minimum(seam.KA.query(p)[1]//CH,(len(seam.AX)-2)//CH),np.minimum(KT.query(p)[1]//CH,NS-1)),[int(v) for v in sys.argv[7].split(',')] if len(sys.argv)>7 else None);sys.exit()
FILE={}
def emit(name,parts,smooth=False,file=0):
    """parts: {material:Me}; file: section number or 'base'"""
    parts={k:m for k,m in parts.items() if m.n}
    if not parts:return
    V=[];F=[];U=[];C=[];MI=[];o=0;me=bpy.data.meshes.new(name)
    for i,(k,m) in enumerate(parts.items()):
        me.materials.append(bpy.data.materials.get(k) or bpy.data.materials.new(k))
        V+=m.v;ff=np.vstack(m.f)+o;F.append(ff);U+=m.uv;C+=m.c;MI.append(np.full(len(ff),i));o+=m.n
    V=np.vstack(V);F=np.vstack(F);U=np.vstack(U);C=np.vstack(C);MI=np.concatenate(MI);k=len(F)
    me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel().astype('f4'));me.loops.add(3*k);me.loops.foreach_set('vertex_index',F.ravel().astype('i4'))
    me.polygons.add(k);me.polygons.foreach_set('loop_start',(np.arange(k)*3).astype('i4'));me.polygons.foreach_set('material_index',MI.astype('i4'));me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.full(k,smooth))
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',U[F.ravel()].ravel().astype('f4'));a=me.color_attributes.new('Col','BYTE_COLOR','CORNER');a.data.foreach_set('color_srgb',np.c_[C[F.ravel()],np.ones(3*k)].ravel().astype('f4'))
    ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob);FILE.setdefault(file,[]).append(ob);return ob
bpy.ops.wm.read_factory_settings(use_empty=True)
# ---------- ground meshes: fine near the road, coarse and always present for the hills
sec_of=P_['ii']//CH
def cells(I,Jx,step,dz_,m,c=None):
    q=np.array([(i,j) for i,j in zip(I,Jx)]);k=np.stack([q,q+[0,step],q+[step,step],q+[step,0]],1).reshape(-1,2);u,iv=np.unique(k,axis=0,return_inverse=True);y,x=u.T
    m.add(np.c_[gx[x],gy[y],ter[y,x]+(dz_[y,x] if isinstance(dz_,np.ndarray) else dz_)],tri(iv.reshape(-1,4)),np.c_[gx[x],gy[y]]/12,col[y,x])
e2=(np.array(d.shape)//2)*2;d2=d[:e2[0]:2,:e2[1]:2];s2=sec_of[:e2[0]:2,:e2[1]:2];lim2=np.where(within(N.WIDE if AT else [(-1.5,15)])[P_['ii'][:e2[0]:2,:e2[1]:2]],300.,150.)   # at Jalukbari one can drive further away from the highway
my2=seam.at(np.c_[np.meshgrid(gx[:e2[1]:2],gy[:e2[0]:2])[0].ravel(),np.meshgrid(gx[:e2[1]:2],gy[:e2[0]:2])[1].ravel()]).reshape(d2.shape)==AT;s2=np.where(my2,s2,-1)
for k in range(NS):   # 10 m cells with collisions beside the road, 20 m cells behind the houses
    if not mine(k):continue
    a,b=np.where((s2==k)&(d2<lim2));I=np.r_[a*2,a*2+1,a*2,a*2+1];Jx=np.r_[b*2,b*2,b*2+1,b*2+1];ok=(I<d.shape[0]-1)&(Jx<d.shape[1]-1);m=Me();cells(I[ok],Jx[ok],1,0,m);emit(f'terrain_{k}-col',{'ground':m},True,k)
    a,b=np.where((s2==k)&(d2>=lim2)&(d2<480));ok=(a*2+2<d.shape[0])&(b*2+2<d.shape[1]);m=Me();cells(a[ok]*2,b[ok]*2,2,0,m);emit(f'terrain_{k}b',{'ground':m},True,k)
if PART==0 and not AT:
    if os.path.isdir(TD+'11'):   # the ranges on the horizon, from coarse tiles, outside the area modelled above
        q=[tuple(map(int,f[:-4].split('_'))) for f in os.listdir(TD+'11') if f.endswith('.png')];a0,a1,b0,b1=min(a for a,b in q),max(a for a,b in q),min(b for a,b in q),max(b for a,b in q)
        E_=np.vstack([np.hstack([np.asarray(Image.open(f'{TD}11/{a}_{b}.png').convert('RGB')).astype(np.float32) for a in range(a0,a1+1)]) for b in range(b0,b1+1)]);E_=gaussian_filter(np.clip(E_[...,0]*256+E_[...,1]+E_[...,2]/256-32768,30,1800),1.2)
        hx,hy=np.arange(x0-13200,x1+13201,400.),np.arange(y0-13200,y1+13201,400.);XX,YY=np.meshgrid(hx,hy);lo,la=inv.transform(XX+O[0],YY+O[1]);n=2**11*256;z=map_coordinates(E_,[(1-np.arcsinh(np.tan(np.radians(la)))/math.pi)/2*n-b0*256,(lo+180)/360*n-a0*256],order=1,mode='nearest')-Z0
        ins=(XX>x0)&(XX<x1)&(YY>y0)&(YY<y1);I,Jx=np.where(~(ins[:-1,:-1]&ins[1:,1:]&ins[1:,:-1]&ins[:-1,1:]));q=np.c_[I,Jx];k=np.stack([q,q+[0,1],q+[1,1],q+[1,0]],1).reshape(-1,2);u,iv=np.unique(k,axis=0,return_inverse=True);y,x=u.T;zz=np.where(ins[y,x],-60,z[y,x]-6);h=np.clip((zz-20)/40,0,1)[:,None];m=Me()
        m.add(np.c_[hx[x],hy[y],zz],tri(iv.reshape(-1,4)),np.c_[hx[x],hy[y]]/12,np.array([.30,.42,.20])*(1-h)+np.array([.05,.07,.03])*h);emit('far_horizon',{'ground':m},True,'base')
    sp=6;I,Jx=np.mgrid[0:len(gy)-sp:sp,0:len(gx)-sp:sp];lowr=np.where(P_.get('dall',d)<430,-7.,-1.5);blk={}
    for i,j in zip(I.ravel(),Jx.ravel()):blk.setdefault((i//150,j//150),[]).append((i,j))
    for (a,b),q in blk.items():m=Me();q=np.array(q);cells(q[:,0],q[:,1],sp,lowr,m);emit(f'far_{a}_{b}',{'ground':m},True,'base')
    sp=12;I,Jx=np.mgrid[0:len(gy)-sp:sp,0:len(gx)-sp:sp];blk={}
    for i,j in zip(I.ravel(),Jx.ravel()):
        if (river-lake)[i:i+sp+1,j:j+sp+1].max()>.05:blk.setdefault((i//240,j//240),[]).append((i,j))
    for (a,b),q in blk.items():
        q=np.array(q);k=np.stack([q,q+[0,sp],q+[sp,sp],q+[sp,0]],1).reshape(-1,2);u,iv=np.unique(k,axis=0,return_inverse=True);y,x=u.T;m=Me();m.add(np.c_[gx[x],gy[y],np.full(len(x),zw)],tri(iv.reshape(-1,4)),np.c_[gx[x],gy[y]]/12);emit(f'water_{a}_{b}',{'water':m},True,'base')
    I,Jx=np.where(lake[:-1,:-1]>.02);q=np.c_[I,Jx];k=np.stack([q,q+[0,1],q+[1,1],q+[1,0]],1).reshape(-1,2);u,iv=np.unique(k,axis=0,return_inverse=True);y,x=u.T;m=Me();m.add(np.c_[gx[x],gy[y],np.full(len(x),N.LAKEZ-Z0)],tri(iv.reshape(-1,4)),np.c_[gx[x],gy[y]]/12);emit('water_lake',{'water':m},True,'base')
# ---------- ribbons along a path.  a point is (offset, absolute height); walking left to right over the top gives outward normals
def strip(m,A,B,uA,uB,s,vs,c=(1,1,1)):
    n=len(A);v=np.stack([A,B],1).reshape(-1,3);i=np.arange(n-1)*2
    if isinstance(c,tuple) and len(c)==2:c=np.stack(c,1).reshape(-1,3)
    m.add(v,tri(np.c_[i,i+1,i+3,i+2]),np.stack([np.c_[np.full(n,uA),s/vs],np.c_[np.full(n,uB),s/vs]],1),c)
def runs(b):
    e=np.flatnonzero(np.diff(np.r_[0,b.astype(int),0]));return [(a,z) for a,z in zip(e[::2],e[1::2]) if z-a>1]
import junctions;JN=junctions.plan(globals())
if AT:JK=LM.plan(globals(),JN)
else:import jalukbari;JK=jalukbari.plan(globals(),JN)
GARD=[JK['zone']]
if not AT:import adabari;GARD+=adabari.taken(JK)
OB={}
def get(ob,k,mt):return OB.setdefault((ob,k),{}).setdefault(mt,Me()) if mine(k) else Me()
def sec(P,i):return i//CH if P is H else P.sec[min(i,P.n-1)]   # a ramp or railway belongs to the nearest stretch of road
def rib(P,ob,mt,o1,z1,o2,z2,mask=None,u=(0,1),vs=4.,c=(1,1,1),step=2):
    full=lambda a:np.broadcast_to(np.asarray(a,float),(P.n,));o1,z1,o2,z2=map(full,(o1,z1,o2,z2));mask=np.ones(P.n,bool) if mask is None else mask
    for a,b in runs(mask):
        if P is H:cut=[(max(a,k*CH),min(b-1,(k+1)*CH),k) for k in range(a//CH,(b-2)//CH+1)]
        else:
            e=np.r_[a,a+1+np.flatnonzero(np.diff(P.sec[a:b])),b-1];cut=[(e[j],e[j+1],P.sec[min(e[j]+ (1 if j else 0),P.n-1)]) for j in range(len(e)-1)]
        for i0,i1,k in cut:
            if i1<=i0 or not mine(k):continue
            I=np.unique(np.r_[np.arange(i0,i1,step),i1]);m=get(ob,k,mt);cc=tuple(x[I] for x in c) if isinstance(c,tuple) and isinstance(c[0],np.ndarray) else c
            strip(m,np.c_[P.X[I]+P.L[I]*o1[I,None],z1[I]],np.c_[P.X[I]+P.L[I]*o2[I,None],z2[I]],u[0],u[1],P.s[I],vs,cc)
def prof(P,ob,mt,ctr,z,pts,mask=None,vs=4.,c=(1,1,1),step=2):
    l=np.r_[0,np.cumsum(np.hypot(*np.diff(np.array(pts,float),axis=0).T))];l/=l[-1]
    for i in range(len(pts)-1):rib(P,ob,mt,ctr+pts[i][0],z+pts[i][1],ctr+pts[i+1][0],z+pts[i+1][1],mask,(l[i],l[i+1]),vs,c,step)
def boxm(m,c,s,yaw=0.,col=(1,1,1),uv=1.):
    x,y,z=np.array(s)/2;ca,sa=math.cos(yaw),math.sin(yaw);q=np.array([[a*x,b*y,e*z] for e in(-1,1) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))])
    v=np.c_[q[:,0]*ca-q[:,1]*sa+c[0],q[:,0]*sa+q[:,1]*ca+c[1],q[:,2]+c[2]]
    F=[[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],[4,5,6,7],[3,2,1,0]];D_=[(s[0],s[2]),(s[1],s[2]),(s[0],s[2]),(s[1],s[2]),(s[0],s[1]),(s[0],s[1])]
    for f,(a,b) in zip(F,D_):m.add(v[f],[[0,1,2],[0,2,3]],np.array([[0,0],[a,0],[a,b],[0,b]])*uv,col)
def beam(m,a,b,w,h,col=(1,1,1),up_=(0,0,1),uv=.4,face=False):   # bar from a to b, w wide and h deep; face: the picture covers each side once
    a,b=np.array(a,float),np.array(b,float);t=(b-a)/np.linalg.norm(b-a);r=np.cross(t,up_ if abs(np.dot(t,up_))<.98 else (*H.T[KT.query(a[:2])[1]],0));r/=np.linalg.norm(r);n=np.cross(r,t);l=np.linalg.norm(b-a)
    v=[e+r*w/2*x+n*h/2*y for e in(a,b) for x,y in((-1,-1),(1,-1),(1,1),(-1,1))];k=[0,w,w+h,2*w+h,2*w+2*h]
    for i in range(4):j=(i+1)%4;m.add([v[i],v[j],v[j+4],v[i+4]],[[0,1,2],[0,2,3]],np.array([[0,0],[1,0],[1,l/(4*w)],[0,l/(4*w)]]) if face else np.array([[k[i],0],[k[i+1],0],[k[i+1],l],[k[i],l]])*uv,col)
    m.add([v[i] for i in(3,2,1,0)]+[v[i] for i in(4,5,6,7)],[[0,1,2],[0,2,3],[4,5,6],[4,6,7]],None,col)
INST={}   # section -> prop -> list of (x, height, -y, yaw, scale x/z, scale y)
def prop(n,p,z,yaw,sc=1.,sy=None,k=None):
    k=int(KT.query(p)[1])//CH if k is None else k
    if mine(k):INST.setdefault(k,{}).setdefault(n,[]).append((p[0],z,-p[1],yaw,sc,sc if sy is None else sy))
def keep(*a,**k):   # like every(), without moving the random numbers of everything that follows
    st_=rng.bit_generator.state;every(*a,**k);rng.bit_generator.state=st_
yawT=np.arctan2(H.T[:,1],H.T[:,0])-math.pi/2      # turn about the vertical so that a model's +Y (forward) follows the road
def every(gap,mask,off,z,name,jit=0.,p=1.,flip=0.,start=0.,sc=None):
    off=np.broadcast_to(np.asarray(off,float),(H.n,));z=np.broadcast_to(np.asarray(z,float),(H.n,))
    for q in np.arange(start,H.s[-1],gap):
        r=rng.random(5)*2-1;q=q+r[0]*jit;i=int(np.clip(np.searchsorted(H.s,q),0,H.n-1))
        if mask[i] and r[1]*.5+.5<p:prop(name,H.X[i]+H.T[i]*(q-H.s[i])+H.L[i]*(off[i]+r[2]*jit*.12),z[i],yawT[i]+flip+r[3]*jit*.05,1. if sc is None else sc[0]+(sc[1]-sc[0])*(r[4]*.5+.5),k=min(i//CH,NS-1))
JB=[(.30,0),(.27,.10),(.15,.34),(.10,.88),(-.10,.88),(-.15,.34),(-.27,.10),(-.30,0)]
KB=[(.16,-.02),(.15,.20),(-.15,.20),(-.16,-.02)];WB=[(.04,.86),(-.03,.80),(-.03,.72),(.04,.68),(-.03,.62),(-.03,.54),(.04,.48)];TUBE=[(.05,0),(0,.05),(-.05,0),(0,-.05),(.05,0)]
BKD={};openg=within(N.OPENINGS);OG={1:openg,-1:openg|within(N.OPEN_R)}
ex=lambda m:m|np.r_[False,m[:-1]]|np.r_[m[1:],False];near=~ex(ex(within(N.OWN))) if AT else np.ones(H.n,bool)   # near: where every joint between tarmac, railing, bank and median is closed (the flyovers of AT Road are built in at_scene.py); ex: one point further at both ends
# ---------- carriageways.  vertex colour: red = standing water, green = clean dark flyover deck (not on the Saraighat bridges: they look like the rest of the road), blue = 1, less where the asphalt is new
one=np.ones(H.n);wetin=g1(within([(144.6,146.3)]).astype(float),2);C3=lambda r,sd:np.c_[np.clip(r,0,1)*one,deck[sd],one];deck={sd:g1(((lift[sd]>.6)&~BANK[sd]&~SPAN[sd]).astype(float),4) for sd in(1,-1)}
side_={sd:np.zeros(H.n,bool) for sd in(1,-1)}         # AT Road: no kerb or footpath across the mouth of a side road
for m in JN.mouths if AT else ():side_[m['sd']]|=(np.abs((H.X-m['p'])@H.T[m['i']])<max(m['w']/2+1.2,2.2))&(np.linalg.norm(H.X-m['p'],axis=1)<30)
def edge(sd,E,out,R,sides=True):   # everything along one edge of a carriageway; out: +1 when outwards is to the left
    op=JK['gap'][sd]&(out==sd);hs=lambda w:has(R,w)&~op;o=lambda v:E+out*v;L,z=lift[sd],dz[sd];ow=hs('own');jb=(hs('jersey')|(up[sd]&~BANK[sd]&~SPAN[sd]&~op&~ow))&~((out==sd)&side_[sd]&(L<.6));kb=hs('kerb')&~jb&~((out==sd)&side_[sd])
    wb=hs('wbeam');ok=np.any([m[1:]&m[:-1] for m in(jb,wb,ow,hs('cream'),hs('tall'),hs('rail'),hs('mesh'),hs('hoard'),hs('truss'))],0)   # where one kind of railing ends and the next begins beside a drop: no piece missing between them
    for i in np.flatnonzero(~ok&(L[1:]>.6)&near[1:]&~ex(op)[1:]&(ok[np.minimum(np.arange(H.n-1)+1,H.n-2)]&ok[np.maximum(np.arange(H.n-1)-1,0)])):(jb if jb[i] or jb[i+1] else wb)[i:i+2]=1
    def rb(ob,mt,o1,z1,o2,z2,*k,**q):(rib(H,ob,mt,o1,z1,o2,z2,*k,**q) if out>0 else rib(H,ob,mt,o2,z2,o1,z1,*k,**q))      # outer point first
    def wall_(oo,zt,zb,mk,mt='wall',c=(.80,.79,.75)):rib(H,'hw',mt,*((oo,zb,oo,zt) if out>0 else (oo,zt,oo,zb)),mk,(0,1),3.,c)
    prof(H,'hw','jersey',o(.34),z,JB,jb);prof(H,'kb','kerb',o(.16),z,KB,kb)
    u_=up[sd]&~SPAN[sd];bk=(BANK[sd]&~OG[sd]&~within(N.WALLED)&~within(N.MOUTH[sd])) if out==sd else BANK[sd]&~OG[sd];b0=np.where(hs('mesh'),3.2,1.5);mo=within(N.MOUTH[sd])&(out==sd);ex_=lambda m:np.where(near,ex(m)&~mo&~op,m);cp=u_&~bk&~op&~ow
    rb('kb','slab',o(.66),z+.02,o(.6),z+.02,cp&~near);rb('hw','slab',o(.66),z+.02,o(-.06),z-.012,ex_(cp)&near,(0,.2),4.,(.74,.72,.67),1)      # near: the concrete of the deck reaches from the tarmac to its edge, below the barrier too
    wall_(o(.66),z+np.where(op,-.3,.02),hz-.4,ex_(u_&~OG[sd]&~bk&~ow&~mo));wall_(o(.66),z+np.where(op,-.3,.02),z-1.5,ex_(u_&OG[sd]&~ow));bk=ex_(bk)&(BANK[sd]|near);BKD[sd]=(bk,b0) if out==sd else BKD.get(sd);b1,z1=np.where(near,-.06,.1),z-np.where(near,.012,0)
    for e in (i+(not bk[i]) for i in np.flatnonzero(bk[1:]!=bk[:-1]) if near[i] and not mo[i] and not ex(op)[i]):   # the open end of a bank: a wing wall down to the ground
        if L[e]>.6:
            m=get('hw',min(e//CH,NS-1),'slab');q=[[*(H.X[e]+H.L[e]*o(v)[e]),h] for v,h in((.3,hz[e]-.6),(b0[e]+RUN*L[e],hz[e]-.6),(b0[e],z[e]+.05),(.3,z[e]-.02))];uv=np.array([[0,0],[b0[e]+RUN*L[e],0],[b0[e],L[e]],[0,L[e]]])*.25
            for F in([[0,1,2],[0,2,3]],[[2,1,0],[3,2,0]]):m.add(q,F,uv,(.62,.60,.55))
    soil=np.repeat(np.array([[.46,.46,.27]]),H.n,0)*(1+.10*g1(rng.normal(size=H.n),2)[:,None]);nb=ex(ex(np.r_[False,np.diff(b0)!=0]));[rb('vg','ground',o(b0+RUN*L),hz-.5,o(b0),z+.05,m,(0,1),4.,(soil,soil),st) for m,st in((bk&~(nb&np.roll(nb,1)&np.roll(nb,-1)),2),(bk&nb,1))];rb('vg','ground',o(b0),z+.05,o(b1),z1,bk&~near,(0,1),4.,(soil,soil));rb('vg','ground',o(b0),z+.05,o(b1),z1,bk&near,(0,1),4.,(soil,soil),1)
    m=hs('panel');rb('fc','panel',o(.36),z+.84,o(.36),z+2.25,m,(0,1),4.)
    m=hs('pipe')|(jb&~AT&~op&up[sd]&~hs('panel')&~hs('brack')&~hs('rail')&~(sta>300)&~(sta<-60));prof(H,'fc','steel',o(.34),z+1.18,TUBE,m,c=(.62,.63,.62));every(4.,m,o(.34),z+.86,'stub')
    m=hs('rail');prof(H,'fc','steel',o(.40),z+1.06,TUBE,m,c=(.16,.17,.16));every(2.6,m,o(.40),z+.80,'stub')
    m=hs('brack')
    for h,x in((1.42,.62),(1.12,.50)):prof(H,'fc','steel',o(x),z+h,[(a*1.35,b*1.35) for a,b in TUBE],m,c=(.63,.54,.44))
    every(2.4,m,o(.36),z+.84,'brack',flip=0. if out>0 else math.pi)
    m=hs('tall')
    for h in np.linspace(.35,2.15,7):x=.95 if h<1.85 else .95-(h-1.85)*.9;prof(H,'fc','steel',o(x),z+h,[(.012,-.03),(.012,.03),(-.012,.03),(-.012,-.03)],m,c=(.17,.17,.16) if h>1.8 else (.52,.50,.45))
    for q,nm in((0,'tpostb'),(2.4,'tpostw')):every(4.8,m,o(.95),z,nm,flip=0. if out>0 else math.pi,start=q)
    m=wb;prof(H,'hw','steel',o(.62),z,WB,m,c=(.74,.74,.72));every(3.,m,o(.70),z,'wpost')
    m=hs('cream')
    for h in(.42,.74,1.06):prof(H,'hw','steel',o(.42),z+h,[(.045,-.05),(.045,.05),(-.045,.05),(-.045,-.05),(.045,-.05)],m,c=(.84,.81,.71))
    keep(2.1,m,o(.42),z,'cpost')
    m=hs('mesh');rb('kb','slab',o(2.4),z+.19,o(.30),z+.19,m,(0,1),4.,(.78,.68,.60));prof(H,'hw','jersey',o(2.75),z,JB,m)   # brick footpath, tall green mesh fence leaning in at the top, an old barrier behind it
    rib(H,'fw','mesh',o(2.1),z+.24,o(2.1),z+2.6,m,(0,3),.8,(.13,.22,.16));rib(H,'fc','mesh',o(2.1),z+2.6,o(1.72),z+3.0,m,(0,.6),.8,(.13,.22,.16))
    for h in(.26,1.42,2.6):prof(H,'fc','steel',o(2.1),z+h,[(.025,-.025),(.025,.025),(-.025,.025),(-.025,-.025)],m,c=(.10,.19,.13))
    keep(2.5,m,o(2.14),z,'gpost',flip=0. if out>0 else math.pi)
    m=hs('hoard');rb('fc','tin',o(.75),z,o(.72),z+2.3,m,(0,1),2.4,(.22,.42,.80));return jb,kb,rb
PAV=(('road',13,99,13.5),('road3',11.8,13,12.6),('road2',8.3,11.8,10.),('roadt',0,8.3,7.6));grow=lambda m:m|np.r_[False,m[:-1]]
shm=lambda m,w:np.where(near,ex(w>.004),grow(w>.12))&m
for sd in(1,-1):
    E=sd*(ED[sd]-SH[sd]);wet=g1(within(N.WATER if sd>0 else N.WATER_R).astype(float),2);A,B_=(sd*ED[sd],E) if sd>0 else (E,sd*ED[sd])
    rib(H,'hw','side',A,dz[sd]-.004,B_,dz[sd]-.004,shm(sta>-48.3,SH[sd]),(.03,.44) if sd>0 else (.44,.03),12.,step=1);rib(H,'hw','path',A,dz[sd]-.006,B_,dz[sd]-.006,shm(sta<=-48.2,SH[sd]),(0,1),4.,(.92,.95,1.),step=1)   # sand and dust north of the river
    bare=within(N.SIDE_) if AT else np.zeros(H.n,bool)
    if AT:a_=(sd*mi[sd],E);u_=(.5,.985);rib(H,'hw','side',*(v for k in((1,0) if sd>0 else (0,1)) for v in(a_[k],dz[sd])),grow(bare),(u_[1],u_[0]) if sd>0 else u_,12.,step=1)   # narrow streets: one surface from side to side, a worn line in the middle
    for mt,lo,hi,rw in PAV:
        mk=grow((W_[sd]>=lo)&(W_[sd]<hi)&~bare)
        for (a,ca),(b,cb) in zip(*(lambda c:(c,c[1:]))([(0,wet),(.1,wet*.9),(.25,0*one),(.67,0*one),(.84,wetin*.8 if sd>0 else 0*one),(1,0*one)])):
            A,B_=(E-sd*a*W_[sd],E-sd*b*W_[sd]);A,B_,ua,ub,ca,cb=(A,B_,a,b,ca,cb) if sd>0 else (B_,A,b,a,cb,ca);rib(H,'hw',mt,A,dz[sd],B_,dz[sd],mk,(ua,ub),12.,(C3(ca,sd),C3(cb,sd)),1)
    E=sd*ED[sd];R=N.LEFT if sd>0 else N.RIGHT;S,sv=sd*SO[sd],SV[sd];jb,kb,rb=edge(sd,E,sd,R)
    # verge, service road and its outer edge
    dst=np.where((sta<-46)[:,None],np.array([[.92,.95,1.]]),np.array([[.92,.84,.72]]));si,so=S-sd*(SW+.25),S+sd*(SW+.25);gnd=hz-.03;flat=~BANK[sd]&~SPAN[sd];vz=np.where(kb,hz+.15,hz-.02);vi=np.where(kb,E+sd*.30,E+sd*.6);dt=has(R,'dirt')|has(R,'wbeam')&~kb&flat;wk=(has(R,'walk')|has(R,'own')&AT)&~(side_[sd]&has(R,'walk'))
    ap_=~(kb|jb|dt|wk)&~up[sd]&flat;ag_=ap_|np.r_[ap_[1:],False]|np.r_[False,ap_[:-1]];UG=(openg|(within([(379.6,382.3)])))&svL&svR;dry=np.array([.47,.49,.31]);mix_=np.where(((sta>185)&kb)[:,None],np.array([.40,.53,.27]),dry)*(1+.10*rng.normal(size=(H.n,1)));mix_=g1(mix_,2,axis=0)
    vend=np.where(sv,si,E+sd*8.);vg_=~ap_&~dt&flat&~UG&~wk;miss=~np.any([m[1:]&m[:-1] for m in(vg_,dt,ag_,wk,UG,~flat)],0)&near[1:];vg_|=np.r_[miss,False]|np.r_[False,miss];rb('vg','ground',vend,vz-.02,vi,vz,vg_,(0,1),4.,(mix_,mix_));rb('vg','path',vend,gnd+.02,E,dz[sd]-.01,dt,(0,1),4.,(dst,dst))
    rb('sv','side',vend,gnd+.02,E,dz[sd],ag_,(.1,.9),12.)                       # paved mouth where the kerb is broken
    prof(H,'kb','kerb',S-sd*(SW+.12),hz-.02,[(.12,-.04),(.12,.17),(-.12,.17),(-.12,-.04)],sv&kb);rb('sv','side',so,gnd,si,gnd,sv,(0,1),12.)
    rb('sv','path',S+sd*(SW+3.6),gnd-.10,so,gnd+.02,sv,(0,1),4.,(.86,.80,.70));rb('sv','path',S+sd*(SW+6.5),gnd-.55,S+sd*(SW+3.6),gnd-.10,sv,(0,1),4.,(.86,.80,.70))
# open spans over cross roads: underside, abutments, piers
free=has(N.MID,'open')
def across(i,d1,d2,t_,th,c):   # wall across the median at point i, its top in line with both carriageways (+t_), down to d1 on the left and d2 on the right
    i=int(i);y=H.T[i]*th/2;A,B_=H.X[i]+H.L[i]*(mi[1][i]-.02),H.X[i]+H.L[i]*(.02-mi[-1][i]);w=float(mi[1][i]+mi[-1][i]);zz=((d1,d2),(dz[1][i]+t_,dz[-1][i]+t_));v=[[*(p+q*y),z[j]] for z in zz for p,q,j in((A,-1,0),(B_,-1,1),(B_,1,1),(A,1,0))];h=dz[1][i]+t_-d1;m=get('hw',min(i//CH,NS-1),'slab')
    for F in([0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],[4,5,6,7],[3,2,1,0]):m.add([v[j] for j in F],[[0,1,2],[0,2,3]],np.array([[0,0],[w,0],[w,h],[0,h]])*.4,c)
for sd in(1,-1):
    a=np.where(free,mi[sd]-.6,0.);b=ED[sd]+.6;mk=up[sd]&OG[sd]&~SPAN[sd]&~(within(N.OWN) if AT else False);mk=mk|ex(mk)&near&up[sd];x,y=(a,b) if sd>0 else (-b,-a);rib(H,'hw','slab',x,dz[sd]-1.5,y,dz[sd]-1.5,mk,(0,3),4.,(.55,.55,.53))
    for u,v in N.OPENINGS+(N.OPEN_R if sd<0 else []):
        i0,i1=np.searchsorted(sta,[u,v]);cw=lambda i:sd*(a[i]+b[i])/2
        for i in(i0,i1):   # abutment wall across the road
            if lift[sd][i]>1.2:
                a0,mw=a[i],near[i] and not free[i]
                if mw:   # the decks differ in height: the wall below the median follows its slope
                    a[i]=mi[sd][i]-.3
                    if sd>0:across(i,hz[i]-.5,hz[i]-.5,-.12,.8,(.74,.73,.69))
                q=H.X[i]+H.L[i]*cw(i)
                for hh,cc in((.4,(.50,.44,.37)),(1.1,(.62,.57,.50))):boxm(get('hw',i//CH,'slab'),[*(q-H.T[i]*(-.4 if i==i1 else .4)),hz[i]+hh/2-.05],(b[i]-a[i]+.04,.86-hh*.03,hh),yawT[i],cc)
                boxm(get('hw',i//CH,'slab'),[*(q-H.T[i]*(-.4 if i==i1 else .4)),(hz[i]+dz[sd][i])/2-.3],(b[i]-a[i],.8,lift[sd][i]+.4),yawT[i],(.74,.73,.69));a[i]=a0
        if i1-i0<14 and not free[i0] or AT and within(N.OWN)[i0+2]:mids=[]
        else:mids=range(i0+5,i1-3,6)
        for i in mids:
            if lift[sd][i]<2 or 0<sta[i]<16 and not JN.free(H.X[i]+H.L[i]*cw(i))[0]:continue
            for q in(.28,.75):
                y=H.X[i]+H.L[i]*sd*(a[i]+(b[i]-a[i])*q);boxm(get('hw',i//CH,'slab'),[*y,(hz[i]+dz[sd][i])/2-1.2],(1.3,1.5,lift[sd][i]-2.1),yawT[i],(.70,.68,.63))
                for hh,cc in((.4,(.50,.44,.36)),(1.05,(.60,.56,.49))):boxm(get('hw',i//CH,'slab'),[*y,hz[i]+hh/2-.05],(1.34-hh*.02,1.54-hh*.02,hh),yawT[i],cc)   # splashed with mud
            boxm(get('hw',i//CH,'slab'),[*(H.X[i]+H.L[i]*cw(i)),dz[sd][i]-1.95],(b[i]-a[i]-.8,1.9,.9),yawT[i],(.76,.75,.71))
# ---------- between the carriageways
M_=N.MID;a_,b_=mi[1],-mi[-1];oc=(a_+b_)/2;at_o=lambda o:dz[1]+(dz[-1]-dz[1])*np.clip((a_-o)/(a_-b_),0,1);zc=at_o(oc);c0=oc*0+oc
pl=has(M_,'planted');jm=has(M_,'jersey');fd=has(M_,'faded');pn=has(M_,'plain');dbl=has(M_,'double');vgm=has(M_,'verge');pit=has(M_,'pitched');fls=has(M_,'flush');flat=~(pl|jm|fd|pn|dbl|vgm|pit|fls|free);wide=(a_-b_)>1.4;soft=has(M_,'soft');sa,sb=np.where(soft,1.7,.3),np.where(soft,1.5,.3)   # soft: a strip of sand instead of a kerb
rib(H,'vg','path',a_+.05,dz[1]+.004,a_-1.7,dz[1]+.16,soft,(0,1),4.,(.92,.95,1.));rib(H,'vg','path',b_+1.5,dz[-1]+.16,b_-.05,dz[-1]+.004,soft,(0,1),4.,(.92,.95,1.))
rib(H,'vg','path',a_,dz[1]+.01,b_,dz[-1]+.01,~pl&~free&~vgm&~pit,(0,1),4.,(*[np.where((sta<-46)[:,None],np.array([[.90,.93,.98]]),np.array([[.86,.82,.74]]))]*2,))
prof(H,'hw','jersey',c0,zc,JB,jm);prof(H,'hw','jersey',c0,zc,JB,fd,c=(.80,.79,.76));prof(H,'hw','slab',c0,zc,JB,pn,c=(.82,.81,.78))
for sd in(1,-1):
    e=sd*mi[sd];prof(H,'hw','jersey',e-sd*.28,dz[sd],JB,dbl,c=(.84,.83,.80));prof(H,'kb','kerb',e-sd*.16,dz[sd],KB,pl|(vgm&~soft)|(pit&(sd>0))|(flat&wide))

soil=np.repeat(np.array([[.52,.44,.30]]),H.n,0)*(1+.08*rng.normal(size=(H.n,1)));grs=np.repeat(np.array([[.44,.47,.27]]),H.n,0)*(1+.08*rng.normal(size=(H.n,1)))
rib(H,'vg','ground',a_-.3,dz[1]+.16,b_+.3,dz[-1]+.16,pl,(0,1),4.,(soil,soil));rib(H,'vg','ground',a_-sa,dz[1]+.16,b_+sb,dz[-1]+.16,vgm,(0,1),4.,(grs,grs));rib(H,'vg','path',a_-.3,dz[1]+.18,b_+.3,dz[-1]+.18,flat&wide,(0,1),4.,(.8,.78,.72));rib(H,'hw','slab',a_-.3,dz[1]+.16,b_+1.1,dz[-1]+.10,pit,(0,1),4.,(.66,.61,.52));rib(H,'hw','slab',b_+1.1,dz[-1]+.10,b_,dz[-1],pit,(0,1),4.,(.66,.61,.52))
# where one kind of median ends and the next begins: a dusty piece between them, and a concrete end wall where the ground drops away between the decks
cv=np.where(free,0,np.where(pl,1,np.where(vgm&soft,2,np.where(vgm,3,np.where(pit,4,5)))));hi=np.where(pl|vgm|(flat&wide),.13,np.where(pit,.07,0));dust=[np.where((sta<-46)[:,None],np.array([[.90,.93,.98]]),np.array([[.86,.82,.74]]))]*2
for i in np.flatnonzero((cv[1:]!=cv[:-1])&near[1:]):
    m=np.zeros(H.n,bool);m[i:i+2]=1;e=np.minimum(.3,(a_-b_)*.25)
    for o1,z1,o2,z2 in((a_+.06,dz[1]-.01,a_-e,dz[1]+hi+.005),(a_-e,dz[1]+hi+.005,b_+e,dz[-1]+hi+.005),(b_+e,dz[-1]+hi+.005,b_-.06,dz[-1]-.01)):rib(H,'vg','path',o1,z1,o2,z2,m,(0,1),4.,(*dust,),1)
    f=i if free[i] else i+1
    if free[f] and lift[1][f]>3:
        across(f,dz[1][f]-2.4,dz[-1][f]-2.4,.85 if OG[1][f] else .04,.32,(.78,.76,.71))
m=near&~free;rib(H,'vg','path',a_+.06,dz[1]-.014,a_-.34,dz[1]-.014,m,(0,.1),4.,(*dust,),1);rib(H,'vg','path',b_+.34,dz[-1]-.014,b_-.06,dz[-1]-.014,m,(0,.1),4.,(*dust,),1)   # below the kerbs of the median: no slit where the tarmac is laid in shorter pieces
mp=has(M_,'pipe');prof(H,'fc','steel',c0,zc+1.18,TUBE,mp,c=(.62,.63,.62));every(4.,mp,c0,zc+.86,'stub')
for k,c in(('tan',(.50,.40,.29)),('brown',(.33,.24,.18)),('dark',(.13,.15,.13))):
    m=has(M_,k);rib(H,'fc','fence',c0,zc+.90,c0,zc+1.98,m,(0,1),2.4,c);prof(H,'fc','steel',c0,zc+1.98,[(.045,0),(.045,.06),(-.045,.06),(-.045,0)],m,c=c);every(2.4,m,c0,zc+.88,'fpost_'+k)
m=has(M_,'fence');rib(H,'fc','fence',c0,zc+.16,c0,zc+1.3,m,(0,1),2.4,(.5,.5,.48))
m=has(M_,'wbeamL');prof(H,'hw','steel',a_-sa-.05,dz[1]+.16,[(-x,y-.16) for x,y in WB[::-1]],m,c=(.74,.74,.72));keep(3.,m,a_-sa+.02,dz[1]+.1,'wpost',flip=math.pi)
m=has(M_,'wbeamR');prof(H,'hw','steel',b_+sb+.05,dz[-1]+.16,[(x,y-.16) for x,y in WB],m,c=(.74,.74,.72));every(3.,m,b_+sb-.02,dz[-1]+.1,'wpost')
every(9.,has(M_,'posts'),c0,zc+np.where(jm,.86,.1),'dpost');every(3.4,has(M_,'guards'),c0+.6,zc+.16,'guard',1.,.75,sc=(.8,1.1));every(2.6,pl&~has(M_,'trees'),c0-.3,zc+.14,'shrub',1.,.5,sc=(.6,1.2))
# separate decks: each carriageway has its own inner edge, and there may be ground between them
for sd in(1,-1):
    zone=lambda R:[r for r in R];sv_=dict(up=up[sd].copy(),bank=BANK[sd].copy());up[sd]=up[sd]&free;BANK[sd]=BANK[sd]&free;edge(sd,sd*mi[sd],-sd,N.INNER_L if sd>0 else N.INNER_R);up[sd],BANK[sd]=sv_['up'],sv_['bank']
gm=free&~SPAN[1]&~SPAN[-1]&~BANK[1]&~BANK[-1];rib(H,'vg','ground',a_-.6,hz-.05,b_+.6,hz-.05,gm,(0,1),4.,(soil,soil))
# ---------- road paint laid just above the asphalt
def decal(mt,a,b,o1,o2,vs,sd=1,u=(0,1),h=.018,c=(1,1,1)):   # o1, o2: distance from the outer edge
    i0,i1=np.searchsorted(sta,[a,b]);m=np.zeros(H.n,bool);m[i0:max(i1,i0+2)]=1;k=H.s.copy();H.s=H.s-H.s[i0];A,B_=sd*(ED[sd]-SH[sd]-o1),sd*(ED[sd]-SH[sd]-o2);rib(H,'dk',mt,np.maximum(A,B_),dz[sd]+h,np.minimum(A,B_),dz[sd]+h,m,u,vs,c,1);H.s=k
for a,k in N.RED:   # red speed patches with lettering
    ln={'goslow':5.4}.get(k,3.2);mt={'goslow':'slow','go':'slow1','60':'slow60'}[k];s0=float(np.interp(a,sta,H.s));q=np.linspace(s0,s0+ln,4);at_=lambda v:np.interp(q,H.s,v);X=np.c_[at_(H.X[:,0]),at_(H.X[:,1])];Lq=np.c_[at_(H.L[:,0]),at_(H.L[:,1])];e_,m_,z_=at_(ED[1]),at_(mi[1]),at_(dz[1])+.03
    strip(get('dk',int(np.searchsorted(H.s,s0))//CH,mt),np.c_[X+Lq*(e_-2.)[:,None],z_],np.c_[X+Lq*(m_+.5)[:,None],z_],0,1,q-s0,ln)
for a,b,k in N.BARS:decal('bars' if k=='y' else 'barsw',a,b,1.9,13.,4.)
for a,b in N.HATCH:decal('hatch',a,b,.4,5.4,6.)
for a,b in N.GORE:decal('gore',a,b,.3,4.2,6.)
# ---------- things that repeat along the road
gl=(lift[1]<.3)&(lift[-1]<.3);fly=has(N.LEFT,'panel');on=(sta>-.5)
every(30.,gl&(sta>9.5)&~((sta>14.8)&(sta<15.9))&(~pl|wide)&~free&~pit&~within(N.NOLAMP if AT else []),c0,zc+.1,'lamp',start=6.)
if AT:
    for sd in(1,-1):every(44.,within(N.NOLAMP),sd*(ED[sd]+.6),hz,'lamp1',flip=math.pi if sd>0 else 0.,start=9.+22*(sd<0))   # no divider, so they stand on the footpaths
for sd,sv in((1,svL),(-1,svR)):
    S=sd*SO[sd];every(32.,fly|within([(341.6,352.4),(371.5,386)]),sd*(ED[sd]+.75),dz[sd],'lamp1',flip=math.pi if sd>0 else 0.,start=11.)
    every(34.,gl&sv&(sta>20)&~within([(359,365)]),S-sd*(SW+.9),hz,'lamp1s',flip=0. if sd>0 else math.pi,start=17.);every(90.,(sta<0)&(sta>9),sd*(ED[sd]+1.3),hz,'mast',start=20.+40*(sd<0))
    every(36.,within([(-17.3,-14.5)][:sd<0]),sd*(ED[sd]+1.),dz[sd],'lamp1',flip=math.pi if sd>0 else 0.,start=9.+18*(sd<0))
every(31.,within([(172.6,184.2)]),mi[1]-.75,dz[1],'lamp1',start=4.);every(36.,within([(-15.7,1.5)]),c0,zc+.1,'lamp',start=6.)
for a,b,dn in N.GUARDS:
    for q in(1.0,2.3):every(2.9,within([(a,b)])&has(N.LEFT,'kerb'),ED[1]+q,hz+.13,'guard',.8,.86*dn,sc=(.8,1.15))
every(3.4,within(N.GUARDS_R)&has(N.RIGHT,'kerb'),-(ED[-1]+1.5),hz+.13,'guard',.9,.55,sc=(.8,1.1))
okv=~BANK[1]&~SPAN[1]&(sta>-6);every(4.,has(N.LEFT,'kerb')&okv,ED[1]+1.7,hz+.12,'shrub',1.6,.35,sc=(.5,1.1));every(5.,has(N.RIGHT,'kerb')&okv,-(ED[-1]+1.6),hz+.12,'shrub',1.6,.4,sc=(.5,1.1))
for a,b in N.BAMBOO:
    m=within([(a,b)]);o=np.where(has(N.LEFT,'kerb'),ED[1]+.7,ED[1]+1.)
    for h in(.45,.95):prof(H,'fc','plain',o,hz+h,[(.035,0),(0,.035),(-.035,0)],m,c=(.62,.50,.30))
    every(2.2,m,o,hz,'bamboo',.5)
PK_=[]
def park(p,z,yaw,kind,col=None):PK_.append((int(KT.query(p)[1])//CH,p[0],z,-p[1],yaw,kind,col))
for sd,sv in((1,svL),(-1,svR)):   # parked along the service roads
    S=sd*SO[sd]
    for q in np.arange(40.,H.s[-1]-40,17.):
        i=int(np.searchsorted(H.s,q));r=rng.random(6)
        if sv[i] and sta[i]>16.5 and r[0]<.36 and not 21<sta[i]<24 and not SPAN[1][i] and not JN.gap[sd][i]:park(H.X[i]+H.L[i]*(S[i]+sd*(SW+1.1-.2+.7*r[1])),hz[i]-.02,yawT[i]+(math.pi if sd<0 else 0)+(r[2]-.5)*.2,int(np.searchsorted(np.cumsum([.22,.16,.14,.12,.14,.08,.07,.07]),r[3])) if r[3]<.999 else 0)
POLES={}
for nm,sd in(('L',1),('R',-1)):
    S=SO[sd]
    for q in np.arange(12.,H.s[-1],38.):
        i=int(np.searchsorted(H.s,q));r=rng.random(2)*2-1;i=next((j for j in(i,i+2,i-2,i+3,i-3,i+4,i-4) if 0<=j<H.n and not JN.gap[sd][j]),i);o=sd*(S[i]+SW+2.4+.45*r[0]);g=sta[i];L_=POLES.setdefault(nm,[])
        if g<(-1 if sd>0 else -7.2) or 9<g<13.6 or 21.6<g<22.9 or(sd>0 and 59<g<62.5):L_.append(None);continue
        p=H.X[i]+H.L[i]*o;prop('pole',p,hz[i]-.2,yawT[i]+.06*r[1],k=min(i//CH,NS-1));L_.append((p[0],hz[i]-.2,-p[1],min(i//CH,NS-1)))
# ---------- billboards, gantries, signs
def pbox(i,o,h,c,s,mt='steel',col=(.42,.43,.44),ob='bb',fw=0.):boxm(get(ob,i//CH,mt),[*(H.X[i]+H.L[i]*(o+c[0])+H.T[i]*(fw+c[1])),h+c[2]],s,yawT[i],col)
def face(i,o,z,w,h,mt,to=-1,fw=0.,uv=(0,0,1,1),col=(1,1,1),ob='bb'):   # upright panel; to=-1 faces traffic heading for Khanapara
    if mt in N.ADS:mt,uv=N.ad(mt)
    c=H.X[i]+H.L[i]*o+H.T[i]*fw;r=-H.L[i]*(1 if to<0 else -1);v=[[*(c-r*w/2),z],[*(c+r*w/2),z],[*(c+r*w/2),z+h],[*(c-r*w/2),z+h]]
    get(ob,i//CH,mt).add(v,[[0,1,2],[0,2,3]],[[uv[0],uv[1]],[uv[2],uv[1]],[uv[2],uv[3]],[uv[0],uv[3]]],col)
for a,sd,o,w_,h_,b,k,*one in N.BILL:
    i=int(np.searchsorted(sta,a));z=hz[i]-.2;o={'L':(max(o,SL[i]+SW+2.5+w_/2) if a>-20 else o) if o else 0,'R':-max(o,SR_[i]+SW+2.5+w_/2),'M':c0[i],'l':o,'r':-o}[sd]   # l, r: between the highway and the service road
    if sd=='M':pbox(i,o,z,(0,.4,b/2),(.5,.5,b),ob='lm')
    elif one:p=H.X[i]+H.L[i]*o+H.T[i]*.45;LM.cone(get('lm',i//CH,'steel'),p,[(.42,z-.5),(.36,z+b+h_*.6)],(.42,.43,.44),12);pbox(i,o,z,(0,.45,b+h_*.3),(w_*.9,.3,.3));pbox(i,o,z,(0,.45,b+h_*.7),(w_*.9,.3,.3))
    else:
        for x in np.linspace(-w_*.42,w_*.42,3):
            for y in(.35,2.3):pbox(i,o,z,(x,y,(b+h_)/2),(.18,.18,b+h_))
            for zz in np.arange(2.,b,3.):pbox(i,o,z,(x,1.3,zz),(.09,2.,.09))
        for zz in np.arange(2.,b,3.):pbox(i,o,z,(0,.35,zz),(w_*.84,.09,.09))
    e=.9 if one else .12;q=k.split('/');face(i,o,z+b,w_,h_,q[0]);face(i,o,z+b,w_,h_,q[-1],1,e);e==.12 or [pbox(i,o,z,(u*w_/2,.45,b+h_/2),(.1,.9,h_)) for u in(-1,1)];pbox(i,o,z,(0,.3,b),(w_,.12,.16));pbox(i,o,z,(0,.3,b+h_),(w_,.12,.16))
for a,s_,cl,bd in N.GANTRY:
    i=int(np.searchsorted(sta,a));k=1 if s_=='S' else -1;c={'green':(.10,.34,.20),'blue':(.12,.30,.50)}[cl];a0,a1=k*(mi[k][i]-.1 if mi[k][i]>.9 else 0),k*(ED[k][i]+1.1);mid,wd=(a0+a1)/2,abs(a1-a0);z=dz[k][i]
    for o in(a0,a1):
        for y in(-.35,.35):pbox(i,o,z,(0,y,3.9),(.24,.24,7.8),col=c)
    for y in(-.35,.35):
        for zz in(6.3,7.7):pbox(i,mid,z,(0,y,zz),(wd,.14,.14),col=c)
    for x in np.linspace(-wd/2,wd/2,9):pbox(i,mid,z,(x,-.35,7.),(.09,.09,1.4),col=c)
    gw=min(6.6,(wd-.6)/len(bd))
    for q,b in enumerate(bd):face(i,mid+(q-(len(bd)-1)/2)*-gw*k,z+5.9,gw-.4,1.92*1.12*min(1,(gw-.4)/6.1*1.25),b,-1 if k>0 else 1,-.5*k)
SG={'board':('sign_garchuk',3.2,1.9),'blue':('sign_stop',3.2,1.9),'khan':('sign_khanapara2',3.4,2.),'basistha':('sign_basistha',3.6,4.),'isbt':('sign_isbt',3.2,1.9),'sara':('sign_bridge',3.6,2.)}
for a,s_,k in N.SIGNS:
    i=int(np.searchsorted(sta,a));w=1 if s_!='R' else -1;o=c0[i] if s_=='M' else w*(ED[w][i]+(1.3 if BANK[w][i] else .9)+(a<-60)*4.);z=dz[w][i]+.1;to=-w
    if k in SG:
        t,ww,hh=SG[k]
        for x in(-ww*.38,ww*.38):pbox(i,o+w*.9,z,(x,.1*w,(2.+hh)/2),(.12,.12,2.+hh))
        face(i,o+w*.9,z+2.,ww,hh,t,to)
    elif k=='chev':pbox(i,o,z,(0,.08,.9),(.09,.09,1.8));face(i,o,z+.5,.75,1.9,'sign_chev',to)
    else:pbox(i,o,z,(0,.08*w,1.5),(.09,.09,3.));face(i,o,z+2.3,1.,1.,{'s80':'sign_80','s40':'sign_40','s60':'sign_60','warn':'sign_warn'}[k],to)
SHC={'red':((.62,.17,.13),'tin'),'blue':((.16,.30,.62),'tin'),'white':((.88,.89,.88),'tin'),'green':((.08,.34,.24),'tin'),'ads':((1,1,1),'adwall')};wl=np.zeros((2,H.n),bool)
for a,b,sd,k in N.SHEDWALL:c,mt=SHC[k];w=1 if sd=='L' else -1;o=w*(SO[w]+SW+3.9);m=within([(a,b)])&~JN.gap[w];wl[0 if w>0 else 1]|=m;rib(H,'sw',mt,o,hz-.3,o,hz+2.2,m,(0,1),8. if mt=='adwall' else 2.4,c)
for j,sd in enumerate((1,-1)):   # plain compound walls between the plots
    i=int(np.searchsorted(sta,1));S=SO[sd]
    while i<H.n-20:
        l=int(rng.integers(8,26));r=rng.random(3);g=sta[i]
        if r[0]<.42 and g>16.5 and not(j==0 and(118<g<126 or 58<g<63 or 74.8<g<76)) and not 21.3<g<23.4 and not wl[j][i:i+l].any() and not any(a<g+l*.08 and g<b and q==sd for a,b,q in LM.NOWALL):
            m=np.zeros(H.n,bool);m[i:i+l]=1;m&=~JN.gap[sd];wl[j]|=m;o=sd*(S+SW+4.4);c=[(.78,.72,.60),(.80,.79,.75),(.70,.62,.52),(.86,.80,.55),(.62,.60,.56)][int(r[1]*5)];rib(H,'sw','slab',o,hz-.4,o,hz+1.6+.7*r[2],m,(0,1),3.,c)
        i+=l+int(rng.integers(3,16))
def heap(p,z,k,sc,seed):   # dug earth
    q=np.random.default_rng(seed);R=np.linspace(0,1,6);a=np.linspace(0,2*np.pi,15)[:-1];rr=1+.25*gaussian_filter1d(q.normal(size=14),1,mode='wrap')*2;v=[];
    for r in R:v+=[[p[0]+np.cos(t)*r*4.2*sc*w,p[1]+np.sin(t)*r*3.*sc*w,z-.15+2.3*sc*(1-r**1.4)*(1+.12*q.normal())] for t,w in zip(a,rr)]
    f=[[i*14+j,(i+1)*14+j,(i+1)*14+(j+1)%14,i*14+(j+1)%14] for i in range(5) for j in range(14)];get('sv',k,'path').add(v,tri(f),np.array(v)[:,:2]*.2,(.86,.68,.48))
for n_,(a,s_,sc) in enumerate(N.HEAPS):i=int(np.searchsorted(sta,a));o={'L':ED[1][i]+3.2,'R':-(ED[-1][i]+3.2),'M':c0[i]}[s_];heap(H.X[i]+H.L[i]*o,hz[i],i//CH,sc,n_)
def along(X,step,sm=2):P=shapely.LineString(X);X=shapely.get_coordinates(shapely.line_interpolate_point(P,np.linspace(0,P.length,max(8,int(P.length/step)))));P=Path(np.c_[g1(X[:,0],sm),g1(X[:,1],sm)]);P.sec=np.minimum(KT.query(P.X)[1]//CH,NS-1);return P
G=dict(globals());LM.railways(G);LM.build(G);junctions.dress(junctions.NSp(**G),JN)
for (ob,k),m in list(OB.items()):emit(f"{ob}_{k}{'-col' if ob in('hw','sv','sw','rl','vg','lm','lw','fw','fc') or ob[:2]=='rp' else '-colonly' if ob=='xw' else ''}",m,True,k)
# ---------- all other roads, draped over the ground
side={}
MORE=[];junctions.ways(junctions.NSp(**G),JN,strip,side,Me,MORE);way.dump({(ob,k+K0):m for (ob,k),m in OB.items()},[(k+K0,t) for k,t in MORE],OUT)
for k,m in side.items():emit(f'side_{k}',m,False,k)
# ---------- buildings
def frame(ch,pg,c,nx,l,b,fl,tc,r_):   # building under construction: slabs, columns, some brick infill, green netting
    for k in range(1,fl+1):
        z=b+k*3.2
        for t in shapely.constrained_delaunay_triangles(pg).geoms:
            v=np.array(shapely.geometry.polygon.orient(t).exterior.coords)[:3];ch['slab'].add(np.c_[v,np.full(3,z)],[[0,1,2]],None,(.70,.69,.66));ch['slab'].add(np.c_[v[::-1],np.full(3,z-.25)],[[0,1,2]],None,(.45,.45,.43))
        for i in range(len(c)):
            if l[i]>.3:ch['slab'].add([[*c[i],z-.45],[*nx[i],z-.45],[*nx[i],z],[*c[i],z]],[[0,1,2],[0,2,3]],None,(.66,.65,.62))
    for i in range(len(c)):
        m=max(1,int(round(l[i]/4.2)));y=math.atan2(*(nx[i]-c[i])[::-1])
        for j in range(m):
            q=c[i]+(nx[i]-c[i])*(j/m)+(np.array(pg.centroid.coords[0])-c[i])*.02;boxm(ch['slab'],[*q,b+fl*1.6+.5],(.42,.42,fl*3.2+1.),y,(.62,.61,.58))
            for k in range(fl):
                r=r_.random();A,B_=c[i]+(nx[i]-c[i])*(j/m),c[i]+(nx[i]-c[i])*((j+1)/m);z=b+k*3.2
                if r<.42 or k==0 and r<.6:hh=r_.choice([1.,2.75,2.75]);ch['brick'].add([[*A,z],[*B_,z],[*B_,z+hh],[*A,z+hh]],[[0,1,2],[0,2,3]],[[0,0],[2,0],[2,hh/2],[0,hh/2]])
        if r_.random()<.35:
            o=np.array([(nx[i]-c[i])[1],-(nx[i]-c[i])[0]])/max(l[i],.1)*.6;z=b+3.2*r_.integers(1,max(2,fl-1));ch['net'].add([[*(c[i]+o),z],[*(nx[i]+o),z],[*(nx[i]+o),b+fl*3.2],[*(c[i]+o),b+fl*3.2]],[[0,1,2],[0,2,3]],[[0,0],[l[i]/3,0],[l[i]/3,fl],[0,fl]])
JOIN=None
if os.path.exists(HERE+'/join.json'):q=json.load(open(HERE+'/join.json'));JOIN=cKDTree(np.vstack([np.array(q['e'])[14:,:2],np.array(q['w'])[:-14,:2]]))
if JOIN is not None:
    n_=len(BL);BL=[w for w in BL if JOIN.query(w['pc'])[0]>150 or min(JOIN.query(shapely.get_coordinates(shapely.segmentize(shapely.Polygon(w['c']).exterior,3)))[0].min(),99 if not shapely.Polygon(w['c']).contains(shapely.Point(JOIN.data[JOIN.query(w['pc'])[1]])) else 0)>7];print('houses on the way between the roads:',n_-len(BL))
def off_way(p):   # is the whole vehicle clear of the lanes?
    w,l={0:(1.75,3.9),1:(.7,1.9),2:(1.8,4.4),3:(1.8,5.),4:(1.37,2.8),5:(1.1,2.8),6:(1.75,4.6),7:(2.5,8.6),8:(2.5,10.2),9:(2.5,8.8),11:(2.5,9.2),12:(1.35,2.6),13:(1.5,3.8)}.get(int(p[5]),(1.4,2.9));y=p[4]
    q=[[p[1]+a*w/2*math.cos(y)+b*l/2*math.sin(y),-(p[3]-a*w/2*math.sin(y)+b*l/2*math.cos(y))] for a in(-1,0,1) for b in np.linspace(-1,1,7)];return JOIN.query(q)[0].min()>2.95
FAC=('house','flats','office','shop','tin','slab','plain','glassw','net','brick','fronts');BB={};BX={}
import fronts
from types import SimpleNamespace as NSp
if AT:BL=[w for w in BL if not(w['ty']=='front' and w['kind']=='s' and w['sd']<0 and sta[w['i0']]<1001.9)]   # the wall and the sellers stand here, see adabari.py
else:BL=adabari.clear(NSp(J=JK),BL)   # see adabari.py
if AT:   # small houses of the map whose corner stands in a side road
    st_=shapely.STRtree([shapely.LineString([m['p'],m['p']+m['u']*14]).buffer(m['w']/2-.3,cap_style='flat') for m in JN.mouths]);n_=len(BL);BL=[w for w in BL if w['ar']>100 or sum(st_.geometries[i].intersection(shapely.Polygon(w['c'])).area for i in st_.query(shapely.Polygon(w['c'])))<1.];print('houses out of side roads',n_-len(BL))
for w in BL:
    if not mine(w['sec']):continue
    r_=np.random.default_rng(1000+w['seed']);c,pc,fl,near,ty,tc,shop,ar=(w[k] for k in('c','pc','fl','near','ty','tc','shop','ar'));pg=shapely.Polygon(c);mat={'glass':'glassw','show':'glassw','shed':'slab','office':'office'}.get(ty,'flats' if fl>=3 else 'house')
    b=samp(ter,*c.T).min()-.4;zt=samp(ter,*pc)+3.2*fl;ch=BB.setdefault((w['sec'],near<70),{k:Me() for k in FAC});n=len(c);nx=np.roll(c,-1,0);l=np.hypot(*(nx-c).T)
    if ty=='front':fronts.draw(globals(),BB.setdefault((w['sec'],'row'),{k:Me() for k in FAC}),BX.setdefault(w['sec'],Me()),w);continue
    if ty=='frame':frame(ch,pg,c,nx,l,b,fl,tc,r_);continue
    for i in range(n):
        if l[i]<.2:continue
        nw=max(1,round(l[i]/3.2));zs=[(b,zt,mat)] if ty!='show' else [(b,b+3.6,'shop'),(b+3.6,b+4.6,'slab'),(b+4.6,zt-.9,'glassw'),(zt-.9,zt,'slab')]
        if shop:zs=[(b,b+3.6,'shop')]+([(b+3.6,zt,mat)] if zt>b+3.7 else [])
        for za,zb,mm in zs:
            o=r_.integers(4)/4;vh=1 if mm=='shop' else (zb-za)/12.8;un=nw/4 if mm!='shop' else max(1,round(l[i]/4))/4
            ch[mm].add([[*c[i],za],[*nx[i],za],[*nx[i],zb],[*c[i],zb]],[[0,1,2],[0,2,3]],[[o,0],[o+un,0],[o+un,vh],[o,vh]],tc if mm!='shop' else (1,1,1))
    top=max(zt,b+3.6) if shop else zt;rect=pg.minimum_rotated_rectangle
    if (fl<=2 or ty=='shed') and (ar<420 or ty=='shed') and rect.area and ar/rect.area>.8:
        q=np.array(shapely.geometry.polygon.orient(rect).exterior.coords)[:4]
        if np.hypot(*(q[1]-q[0]))<np.hypot(*(q[2]-q[1])):q=np.roll(q,-1,0)
        m0=q.mean(0);e=q-m0;q=m0+e*(1+.7/np.maximum(np.linalg.norm(e,axis=1),1)[:,None]);wd=np.hypot(*(q[2]-q[1]));r0=(q[3]+q[0])/2;r1=(q[1]+q[2])/2;rh=min(2.6,wd*.24);t=top-.1;tc2=tins[r_.integers(len(tins))]*r_.uniform(.8,1.05)
        v=[[*q[0],t],[*q[1],t],[*q[2],t],[*q[3],t],[*r0,t+rh],[*r1,t+rh]];ln=np.hypot(*(q[1]-q[0]))/2.4;sl=math.hypot(wd/2,rh)/4.8;o=r_.random()
        for a in((0,1,5,4),(2,3,4,5)):ch['tin'].add([v[i] for i in a],[[0,1,2],[0,2,3]],[[o,0],[o+ln,0],[o+ln,sl],[o,sl]],tc2)
        ch['slab'].add([v[i] for i in(3,0,4,1,2,5)],[[0,1,2],[3,4,5]],None,tc)
    else:
        for t in shapely.constrained_delaunay_triangles(pg).geoms:v=np.array(shapely.geometry.polygon.orient(t).exterior.coords)[:3];ch['slab'].add(np.c_[v,np.full(3,top)],[[0,1,2]],None,(.72,.70,.66))
        for i in range(n):  # parapet
            if l[i]>.3 and near<150:ch['slab'].add([[*c[i],top],[*nx[i],top],[*nx[i],top+.8],[*c[i],top+.8]],[[0,1,2],[0,2,3]],None,tc)
        i0=w['i0']
        if ty=='show' and near<45:   # name board across the front
            i=int(np.argmin(np.abs(((c+nx)/2-H.X[i0])@H.L[i0])-l*.05));k_=min(.46,5.5/l[i]);a_1=c[i]+(nx[i]-c[i])*(.5-k_);b_1=c[i]+(nx[i]-c[i])*(.5+k_);nn=np.array([(nx[i]-c[i])[1],-(nx[i]-c[i])[0]])/l[i]*.25;o=int(r_.integers(4))/4
            ch['shop'].add([[*(a_1+nn),b+4.8],[*(b_1+nn),b+4.8],[*(b_1+nn),b+6.4],[*(a_1+nn),b+6.4]],[[0,1,2],[0,2,3]],[[o+.01,.73],[o+.24,.73],[o+.24,.96],[o+.01,.96]])
        if fl>=3:  # rooftop water tank, very common here
            o=np.array(pg.representative_point().coords[0]);a=np.linspace(0,2*np.pi,9)[:-1];ring=o+np.c_[np.cos(a),np.sin(a)]*.9;v=np.vstack([np.c_[ring,np.full(8,top)],np.c_[ring,np.full(8,top+1.8)]]);i=np.arange(8);j=(i+1)%8
            ch['plain'].add(v,np.vstack([tri(np.c_[i,j,j+8,i+8]),np.c_[np.full(6,8),np.arange(9,15),np.arange(10,16)]]),None,(.12,.12,.13))
for (k,nr),m in BB.items():emit(f"bld_{k}_{'row' if nr=='row' else 'n-col' if nr else 'f'}",m,False,k)
for k,m in BX.items():emit(f'xwr_{k}-colonly',{'plain':m},False,k)
# ---------- trees, bushes and grass, section by section
avoid=LM.keep_clear(G);city=within(fronts.CITY) if AT else np.zeros(H.n,bool);UGA=(openg|within([(379.6,382.3)]))
for k in range(NS):
    if not mine(k):continue
    r=np.random.default_rng(5000+k);i0,i1=k*CH,min((k+1)*CH,H.n-1);Q=H.X[i0:i1+1];a,b=Q.min(0)-650,Q.max(0)+650;M=int(np.prod(b-a)*5500e-6);c=a+(b-a)*r.random((M,2));dc,ii_=KT.query(c);c=c[(ii_//CH==k)&(dc>13)&(dc<650)]
    for a,b,s_ in N.FOREST+[(p,q,s_) for p,q in N.WOODS for s_ in()]:
        for i in range(max(i0,np.searchsorted(sta,a)),min(i1,np.searchsorted(sta,b)),2):sg=1 if s_=='L' else -1;c=np.r_[c,H.X[i]+H.L[i]*(16.5+158*r.random((40,1))**1.5)*sg+H.T[i]*r.uniform(-3,3,(40,1))]
    if not len(c):continue
    ii_,of,dc=lat(c);fL=within([a[:2] for a in N.FOREST if a[2]=='L'])[ii_]&(of>0);fR=within([a[:2] for a in N.FOREST if a[2]=='R'])[ii_]&(of<0);wood=(fL|fR)&(dc<170);bank=pick(BANK,ii_,of)
    ed=np.where(pick(SV,ii_,of),pick(SO,ii_,of)+SW+3.6,pick(ED,ii_,of)+np.where(bank,5.6,2.2));sl=samp(slope,*c.T);db,ib=BK.query(c);ds=SK.query(c)[0];ao=np.abs(of)
    ok=(ao>ed)&(db>cent[ib,2]+2)&(ds>5.)&(RK.query(c)[0]>9)&(PK.query(c)[0]>7)&(samp(river,*c.T)<.03)&~(SPAN[1][ii_]&SPAN[-1][ii_]&(ao<34))&~avoid(c)&JN.free(c)&(seam.at(c)==AT)
    p=np.where(wood,.95,np.where(bank&(ao<60),.8,np.where(sl>.16,.75,np.where(within(N.LUSH)[ii_]&(dc<420),.72,np.where(ao-ed<30,.60,np.where(dc<190,.50,.32))))));p=np.where(within(N.FIELDS)[ii_]&(of>24)&(of<330),.13,p);ok&=r.random(len(c))<p;c,sl,wood,ii_,of,bank=(x[ok] for x in(c,sl,wood,ii_,of,bank));ao=np.abs(of)
    kd=np.where((sl>.16)|wood,np.where(r.random(len(c))<.93,3,1),r.choice([0,1,2,3,4],len(c),p=[.34,.26,.12,.10,.18]))
    kd=np.where(((sta[ii_]>-21.5)&(sta[ii_]<14.5)|(sta[ii_]<-46.5))&((kd==1)|(kd==2)),r.choice([0,3,4,5,6],len(c),p=[.34,.14,.24,.12,.16]),kd)   # no palms beside this stretch
    zg=samp(ter,*c.T);e=pick(ED,ii_,of);zb_=pick(dz,ii_,of)-(ao-e-1.5)/RUN;zg=np.where(bank,np.maximum(zg,zb_),zg)
    for q,t,w_,z in zip(c,kd,wood,zg):prop('tree%d'%t,q,z-.15,r.uniform(0,6.28),r.uniform(.8,1.35)*(1.1 if w_ else 1),k=k)
    for i in range(i0,i1,2):
        if has(M_,'trees')[i]:q=H.X[i]+H.L[i]*(oc[i]+r.uniform(-.35,.35)*(a_[i]-b_[i]-1));prop('tree0',q,float(at_o(np.full(H.n,((q-H.X[i])@H.L[i])))[i]),r.uniform(0,6.28),r.uniform(.6,.85) if sta[i]>-5 else r.uniform(.8,1.2),k=k)
    for sd,sv,R_ in((1,svL,N.LEFT),(-1,svR,N.RIGHT)):
        S=SO[sd];kb=has(R_,'kerb');n_=2250;i=r.integers(max(5,i0),min(H.n-5,i1),n_);a=r.random(n_)<.40;bk=BANK[sd][i];lo=np.where(a,ED[sd][i]+.5,S[i]+SW+2.8);hi_=np.where(a,S[i]-SW-.5,S[i]+SW+15);hi_=np.where(bk,ED[sd][i]+lift[sd][i]*RUN+4,hi_);lo=np.where(bk,ED[sd][i]+.9,lo);o=lo+(hi_-lo)*r.random(n_);p=H.X[i]+H.L[i]*(sd*o)[:,None]+H.T[i]*r.uniform(-2,2,n_)[:,None]
        ok=(np.where(a,kb[i]|~sv[i],True))&(r.random(n_)<np.clip(.45+samp(noise,*p.T)*.45,.1,1))&~(SPAN[sd][i]);b,bi=BK.query(p);ok&=(b>cent[bi,2]*.9)&~avoid(p)&JN.free(p)&~(a&UGA[i])&(samp(river,*p.T)<.1)&~(city[i]&(r.random(n_)<.93));z=np.where(bk,np.maximum(dz[sd][i]-(o-ED[sd][i]-1.5)/RUN,hz[i]-.3)+.03,np.where(a,hz[i]+np.where(kb[i],.12,-.04),samp(ter,*p.T)))
        for q,h in zip(p[ok],z[ok]):v=r.random();prop('tuft',q,h,v*6.28,.7+v*.6,.35+v*.55,k=k)
    n_=430;i=r.integers(max(5,i0),min(H.n-5,i1),n_);ok=(pl|vgm)[i]&(r.random(n_)<.8);o=b_[i]+.45+(a_[i]-b_[i]-.9)*r.random(n_);p=H.X[i]+H.L[i]*o[:,None]
    for q,h in zip(p[ok],(dz[1]+(dz[-1]-dz[1])*.5)[i][ok]+.14):v=r.random();prop('tuft',q,h,v*6.28,.7+v*.6,.35+v*.55,k=k)
# ---------- write: instance transforms as ready-made buffers, grouped into cells
SIZE={'tree':130,'tuft':60};B32=lambda a:np.asarray(a,np.float32)
CROWN={'tree0':(8.9,3.7),'tree1':(9.2,3.),'tree2':(2.5,2.1),'tree3':(10.7,4.1),'tree4':(6.7,3.1),'tree5':(8.4,4.3),'tree6':(9.8,6.7)}   # height and reach of each kind
def pokes(nm,q):   # a tree far below a raised carriageway whose crown would come up through the tarmac
    p=np.array([q[0],-q[2]]);i=int(KT.query(p)[1]);o=float((p-H.X[i])@H.L[i]);h,r=CROWN[nm]
    return any(q[1]<dz[sd][i]-6 and q[1]+h*q[5]>dz[sd][i]-.5 and abs(o-sd*(mi[sd][i]+W_[sd][i]/2))<W_[sd][i]/2+r*q[4] for sd in(1,-1))
for k in INST:
    for nm in CROWN:
        if nm in INST[k]:INST[k][nm]=[q for q in INST[k][nm] if not pokes(nm,q)]
        if nm in INST[k] and not INST[k][nm]:del INST[k][nm]
import keepclear;KEEP=keepclear.plan(globals());swept=0;keepclear.wires(KEEP,POLES.values())
for k in range(NS):
    if not mine(k):continue
    buf=[];n=0;mm=[];keepclear.posts(KEEP,INST.get(k,{}),keepclear.tarmac(OB,k));swept+=keepclear.sweep(KEEP,INST.get(k,{}))
    def put(name,a,cols=None):
        global n
        a=np.asarray(a,float);c,s_=np.cos(a[:,3]),np.sin(a[:,3]);o=np.zeros(len(a));m=np.c_[c*a[:,4],o,s_*a[:,4],a[:,0],o,a[:,5],o,a[:,1],-s_*a[:,4],o,c*a[:,4],a[:,2]]
        if cols is not None:m=np.c_[m,cols]
        mm.append([name,n,len(a),m.shape[1]]);buf.append(B32(m).ravel());n+=m.size
    if 'guard' in INST.get(k,{}):INST[k]['sprig']=[q for q in INST[k]['guard'] if (abs(q[0])*7.7)%1<.7]   # saplings that have come up
    for name,L in sorted(INST.get(k,{}).items()):
        a=np.array(L)
        if JOIN is not None and not AT:a=a[JOIN.query(np.c_[a[:,0],-a[:,2]])[0]>(3.6 if name.startswith(('ppl','thela','mat','chana','brolly')) else 2.6)]   # nothing stands on the way to AT Road
        if not len(a):continue
        z=SIZE.get(name.rstrip('0123456789'),260);g=np.floor(a[:,[0,2]]/z).astype(int);_,iv=np.unique(g,axis=0,return_inverse=True)
        for v in range(iv.max()+1):put(name,a[iv.ravel()==v])
    pk=[p for p in PK_ if p[0]==k and (AT or JOIN is None or off_way(p))]   # nobody parks where the way to AT Road runs, see join.py
    n_=len(pk);pk=[p for p in pk if not keepclear.vehicle(KEEP,p)];swept+=n_-len(pk)   # nor at a junction
    wires=[]
    for L_ in POLES.values():wires+=[[*map(lambda v:round(float(v),2),a[:3]),*map(lambda v:round(float(v),2),b[:3])] for a,b in zip(L_,L_[1:]) if a and b and a[3]==k]
    json.dump(dict(mm=mm,park=[[*(round(float(v),2) for v in p[1:5]),p[5],-1 if p[6] is None else p[6]] for p in pk],wires=wires),open(f'{OUT}/s{k+K0:02d}.json','w'),separators=(',',':'))
    (np.concatenate(buf) if buf else B32([])).tofile(f'{OUT}/s{k+K0:02d}.bin')
if PART==0:   # the two routes: middle of the carriageway, deck height, where the three lanes run
    def lanes(w):t=np.clip((w-10.8)/1.2,0,1);u=np.clip((w-12.7)/.7,0,1);a=np.c_[np.full(len(w),-1.85),np.full(len(w),1.75),np.full(len(w),1.75)];b=np.array([-3.7,-.1,3.5]);c=np.array([-2.6,.9,4.4]);n=np.clip((4.8-w)/.6,0,1)[:,None];return ((a*(1-t)[:,None]+b*t[:,None])*(1-u)[:,None]+c*u[:,None])*(1-n)+np.array([-1.05,.75,.75])*n   # n: the narrow flyover at Athgaon
    def route(sd):
        X=H.X+H.L*(sd*(mi[sd]+W_[sd]/2))[:,None];k=slice(None,None,sd);X=X[k];s=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))];q=np.arange(0,s[-1],SP);ln=lanes(g1(W_[sd],4))[k];g=lambda v:np.interp(q,s,v)
        return np.c_[g(X[:,0]),g(dz[sd][k]),-g(X[:,1]),g(lift[sd][k]),g(ln[:,0]),g(ln[:,1]),g(ln[:,2])],g(sta[k])
    R={n_:route(sd) for n_,sd in(('south',1),('north',-1))};B32(np.vstack([R['south'][0],R['north'][0]])).tofile(OUT+('/route_at.bin' if AT else '/route.bin'))
    B32(np.vstack([np.c_[(H.X+H.L*(sd*SO[sd])[:,None])[:,0],hz-.02,-(H.X+H.L*(sd*SO[sd])[:,None])[:,1],np.asarray(sv,float)*(sta>-49)*(sta<388)] for sd,sv in((1,svL),(-1,svR))])).tofile(OUT+('/service_at.bin' if AT else '/service.bin'))   # middle of the service roads, for game/service.gd
    cen=[[round(float(v),1) for v in(H.X[i][0],-H.X[i][1])] for i in range(CH//2,H.n,CH)][:NS]
    json.dump(dict(step=SP,n=dict(south=len(R['south'][0]),north=len(R['north'][0])),sta={k:[round(float(v),2) for v in R[k][1][::10]] for k in R},sections=NS,ch=CH,cen=cen,water=round(zw,2),keep=keepclear.stations(globals(),KEEP)),open(OUT+('/world_at.json' if AT else '/world.json'),'w'),separators=(',',':'))
def export(f,obs):
    for o in bpy.data.objects:o.select_set(False)
    for o in obs:o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=f,export_format='GLB',export_yup=True,export_vertex_color='ACTIVE',export_materials='EXPORT',export_tangents=False,use_selection=True)
for k,obs in FILE.items():   # a: road and everything on it, b: buildings, c: ground and side roads
    if k=='base':export(OUT+'/base.glb',obs);continue
    k+=K0
    q=lambda o:'b' if o.name.startswith('bld') else 'c' if o.name.startswith(('terrain','side')) else 'a'
    for f in 'abc':
        if any(q(o)==f for o in obs):export(f'{OUT}/s{k:02d}{f}.glb',[o for o in obs if q(o)==f])
        elif os.path.exists(f'{OUT}/s{k:02d}{f}.glb'):os.remove(f'{OUT}/s{k:02d}{f}.glb')   # left over from an earlier build
    cut.section(OUT,k)
print('part',PART,'sections',sum(mine(k) for k in range(NS)),'tris',sum(len(o.data.polygons) for o in bpy.data.objects),'props',sum(len(v) for q in INST.values() for v in q.values()),'taken out of junctions',swept)
if PART==0:print('grade max',{sd:round(float(np.abs(np.gradient(dz[sd],SP)).max()),3) for sd in dz},'length',round(H.s[-1]))
