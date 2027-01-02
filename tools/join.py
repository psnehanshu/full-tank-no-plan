"""Joins the two roads at Jalukbari: python join.py <out dir of world.py> [measure <godot> <game dir>] -> <out dir>/joined/{route.bin,service.bin,world.json}
The routes "east" and "west" along AT Road are made longer by the slip roads and ground roads of the interchange, so that one can drive from the Saraighat
bridge to Paltan Bazar and back without a break.  `measure` reads the height of the road along them out of the built world and keeps it in join.json."""
import sys,os,json,subprocess,tempfile,numpy as np
from scipy.ndimage import gaussian_filter1d
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE);import jalukbari as JB,seam
OUT=sys.argv[1];SP=4.;B=lambda p:np.fromfile(p,'<f4')
WN,WA=json.load(open(OUT+'/world.json')),json.load(open(OUT+'/world_at.json'))
def split(f,w):o=w['n']['south'];a=B(f).reshape(-1,7);return a[:o],a[o:]
NS_,NN=split(OUT+'/route.bin',WN);AE,AW=split(OUT+'/route_at.bin',WA)
sta=lambda w,k,n:np.interp(np.arange(n),np.arange(len(w['sta'][k]))*10,w['sta'][k])
P2=lambda a:np.c_[a[:,0],-a[:,2]].astype(float)
def lane(a,w,k,s0,s1,o=0.):   # the left lane of a carriageway between two stations
    X=P2(a);s=sta(w,k,len(a));T=np.gradient(X,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);L=np.c_[-T[:,1],T[:,0]];m=(s>=min(s0,s1))&(s<=max(s0,s1));return (X+L*(-(a[:,4])[:,None]+o))[m][::3]
def smooth(X,sm=1.5):
    X=np.array(X,float);d=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))];q=np.arange(0,d[-1]+.1,2.);Y=np.c_[np.interp(q,d,X[:,0]),np.interp(q,d,X[:,1])];Z=gaussian_filter1d(Y,sm,axis=0,mode='nearest');Z[0],Z[-1]=X[0],X[-1]
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(Z,axis=0).T))];n=max(2,round(d[-1]/SP));q=np.linspace(0,d[-1],n+1);return np.c_[np.interp(q,d,Z[:,0]),np.interp(q,d,Z[:,1])]
H_=lambda s,o:(lambda X,L,st:(lambda j:X[j]+L[j]*o)(int(np.argmin(abs(st-s)))))(*(lambda X:(X,(lambda T:np.c_[-T[:,1],T[:,0]]/np.linalg.norm(T,axis=1,keepdims=True))(np.gradient(X,axis=0)),sta(WN,'south',len(NS_))))(P2(NS_)+0))
def paths():
    R=JB.ROAD;PT=JB.PT['04'];r6=np.array([p for p in R['R06'] if p[0]>-5010]);r7=np.array([p for p in R['R07'] if p[0]>-5430]);r3=np.array([p for p in R['R03'] if p[0]!='H' and p[0]>-5412]);ss=sta(WN,'north',len(NN))
    side=[H_(v,o) for v,o in((.2,15.),(1.,14.6),(3.,14.7),(4.5,15.1),(5.8,15.2))]
    # past the buses at the stop, in the right lane
    e=np.vstack([lane(NS_,WN,'south',-3.3,-2.75),[H_(-2.35,6.9),H_(-2.,10.1),H_(-1.6,12.6),H_(-1.2,14.),H_(-.8,14.8),H_(-.4,15.)],side,[(-5159.5,3088),(-5150,3070),(-5144,3059.5),(-5136,3052.5),(-5122,3050.),(-5100,3052.4),(-5085,3054.2),(-5062,3057.)],r6]);m=np.argmin(np.hypot(*(P2(AW)-r7[0]).T))
    w=np.vstack([r7,[(-5441,3152.5),(-5452,3167),(-5460.5,3178),(-5466.5,3186.5),(-5469,3193.5),(-5466.5,3200),(-5459.5,3202.5),(-5450,3200.5),(-5437,3196.3),(-5424,3192.6)],r3[:],[H_(.98,-28.),H_(.72,-24.2),H_(.5,-20.9),H_(.3,-18.9)],lane(NN,WN,'north',.1,-.7)]);return smooth(e),smooth(w)
if len(sys.argv)>2 and sys.argv[2]=='measure':
    GD,GAME=sys.argv[3:5];e,w=paths();L={};D=tempfile.mkdtemp()
    for n,X in(('e',e),('w',w)):
        T=np.gradient(X,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);N=np.c_[-T[:,1],T[:,0]];i=0 if n=='e' else -1;r=(NS_ if n=='e' else NN);h=float(r[np.hypot(*(P2(r)-X[i]).T).argmin(),1]);o=1 if n=='e' else -1
        for k,u in(('0',0),('l',1.5),('r',-1.5)):Q=(X+N*u)[::o];L[n+k]=[[float(x),-float(y)]+([h+1.5] if j==0 else []) for j,(x,y) in enumerate(Q)]   # starts on the highway and follows the surface down
    json.dump(dict(secs=[9,10,11,12,59],lines=L),open(D+'/in.json','w'));open(D+'/scan.gd','w').write(open(HERE+'/scan.gd').read())
    subprocess.run([GD,'--headless','--path',GAME,'-s',D+'/scan.gd'],env=dict(os.environ,IN=D+'/in.json',OUT=D+'/out.json'),check=True,stdout=subprocess.DEVNULL,timeout=90);R=json.load(open(D+'/out.json'));J={}
    for n,X in(('e',e),('w',w)):
        o=1 if n=='e' else -1;z={k:np.array([np.nan if q[0] is None else q[0] for q in R[n+k]])[::o] for k in '0lr'};nm=[q[1] for q in R[n+'0']][::o];print(n,len(X),'points; surfaces',sorted(set(nm)),'steepest %.3f'%np.nanmax(np.abs(np.diff(z['0'])))," left/right higher than .2:",[(i,X[i].round().tolist(),[round(float(z[k][i]-z['0'][i]),2) for k in 'lr'],nm[i]) for i in range(len(X)) if max(abs(z['l'][i]-z['0'][i]),abs(z['r'][i]-z['0'][i]))>.2 or np.isnan(z['0'][i])][:20])
        h=np.nanmedian([z['0'],z['l'],z['r']],axis=0);J[n]=[[round(float(v),2) for v in(*x,y)] for x,y in zip(X,h)]
    json.dump(J,open(HERE+'/join.json','w'),separators=(',',':'));print('join.json written')
J=json.load(open(HERE+'/join.json'));E,W=np.array(J['e']),np.array(J['w'])
def ext(X,half):   # like route.bin: x, height, z, lift, three lane offsets
    n=len(X);u=np.clip((108-np.abs(X[:,0]+4985.))/78,0,1);u=u*u*(3-2*u);lo,hi=-half*.42,half*.42   # below the railway a pier stands in the middle of each road: everyone takes the opening on the left
    v=np.clip((34-np.abs(X[:,0]+5113.))/16,0,1)*(X[:,1]<3046);hi=hi*(1-v)-.9*v   # and a pole on the right
    return np.c_[X[:,0],X[:,2],-X[:,1],np.full(n,9.),lo*(1-u)-2.72*u,hi*(1-u)-2.52*u,hi*(1-u)-2.5*u]
he=np.interp(np.arange(len(E)),[0,10,30,108,128],[.2,.2,2.9,2.9,4.4]);hw=np.interp(np.arange(len(W))[::-1],[0,6,22,60,90],[.2,.2,3.2,3.2,4.4])
def resample(a):   # a point every 4 m all along
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a[:,[0,2]],axis=0),axis=1))];q=np.arange(0,d[-1],SP);return np.column_stack([np.interp(q,d,a[:,i]) for i in range(a.shape[1])])
se,sw=sta(WA,'south',len(AE)),sta(WA,'north',len(AW));de,dw=np.arange(len(E)-1)[::-1]*SP+SP,np.arange(1,len(W))*SP
ge,gw=AE,AW;east=resample(np.vstack([np.c_[ext(E,he)[:-1],1000-de/50],np.c_[ge,se]]));west=resample(np.vstack([np.c_[gw,sw],np.c_[ext(W,hw)[1:],1000-dw/50]]))
for n,a in(('east',east),('west',west)):
    X=a[:,[0,2]];s=np.linalg.norm(np.diff(X,axis=0),axis=1);T=np.diff(X,axis=0);b=np.abs(np.diff(np.unwrap(np.arctan2(*T.T))));print(n,len(a),'points, stations %.1f to %.1f, step %.2f-%.2f, tightest radius %.0f m at station %.1f, steepest %.3f'%(a[0,7],a[-1,7],s.min(),s.max(),4/b.max(),a[int(b.argmax()),7],np.abs(np.diff(a[:,1])).max()/SP))
near=lambda a,p:float(np.linalg.norm(a[:,[0,2]]-p[[0,2]],axis=1).argmin()*SP)
links=[dict(a='south',s=near(NS_,east[2]),b='east',t=8.),dict(a='west',s=(len(west)-4)*SP,b='north',t=near(NN,west[-4]))];print(links)
os.makedirs(OUT+'/joined',exist_ok=True);np.vstack([NS_,NN,east[:,:7],west[:,:7]]).astype('<f4').tofile(OUT+'/joined/route.bin')
sv,sa=B(OUT+'/service.bin').reshape(-1,4),B(OUT+'/service_at.bin').reshape(-1,4);near_=np.min([np.hypot(*(X[:,None,:2]-np.stack([sv[:,0],-sv[:,2]],1)[None]).transpose(2,0,1)).min(0) for X in(E,W)],0);sv=sv.copy();sv[near_<6.5,3]=0;np.vstack([sv,sa]).tofile(OUT+'/joined/service.bin')
K=seam.FIRST;c=np.array(WN['cen']);at=int(np.hypot(*(c-[-4847,-3069]).T).argmin())
json.dump(dict(WN,n=dict(WN['n'],east=len(east),west=len(west)),sta=dict(WN['sta'],east=[round(float(v),2) for v in east[::10,7]],west=[round(float(v),2) for v in west[::10,7]]),sections=K+WA['sections'],second=K,at=at,cen=WN['cen']+WA['cen']+[[round(float(v),1) for v in AE[-1,[0,2]]]]*(WA['sections']-len(WA['cen'])),service=[len(sv)//2,len(sa)//2],links=links),open(OUT+'/joined/world.json','w'),separators=(',',':'));print('sections',K+WA['sections'],'the roads meet at section',at)
# vehicles standing along the two routes of AT Road, for the traffic to steer round them: [distance, offset, length, width] in order, see game/roadside.gd
from scipy.spatial import cKDTree
SIZE={0:(1.75,3.9),1:(.7,1.9),2:(1.8,4.4),3:(1.8,5.),4:(1.37,2.8),5:(1.1,2.8),6:(1.75,4.6),7:(2.5,8.6),8:(2.5,10.2),9:(2.5,8.8),10:(1.37,2.9),11:(2.5,9.2),12:(1.35,2.6),13:(1.5,3.8),14:(1.37,2.9),15:(1.37,2.9)};PK=np.array([p[:5] for k in[*range(at-2,at+3),*range(K,K+WA['sections'])] for p in json.load(open(f'{OUT}/s{k:02d}.json'))['park']]);rows={}
for n,a in(('east',east),('west',west)):
    X=a[:,[0,2]];T=np.gradient(X,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);R=np.c_[-T[:,1],T[:,0]];i=cKDTree(X).query(PK[:,[0,2]])[1];d=PK[:,[0,2]]-X[i];o=(d*R[i]).sum(1);s=i*SP+(d*T[i]).sum(1);L=[]
    for q in np.flatnonzero((np.abs(PK[:,1]-a[i,1])<1.5)&(np.abs(o)<9)):
        w,l=SIZE.get(int(PK[q,4]),(2.5,9.));y=PK[q,3]-np.arctan2(-T[i[q],0],-T[i[q],1]);c,z=abs(np.cos(y)),abs(np.sin(y));wd,ln=w*c+l*z,l*c+w*z
        if o[q]+wd/2>a[i[q],4]-1.3 and o[q]-wd/2<a[i[q],6]+1.3:L.append([round(float(v),2) for v in(s[q],o[q],ln,wd)])
    rows[n]=sorted(L);print(n,len(L),'vehicles stand in the way')
json.dump(rows,open(OUT+'/joined/rows.json','w'),separators=(',',':'))
