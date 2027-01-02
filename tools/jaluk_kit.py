"""Tools for building the Jalukbari interchange: places given as (road, photo number, metres to the left), walls and fences that follow a
road, painted walls, huts, signs, wrecks, rubbish.  Used by jaluk_scene.py."""
import math,numpy as np,shapely
from types import SimpleNamespace as NSp
import junctions as JX,hawkers,nh27 as NH
CREAM=(.93,.87,.68);OCHRE=(.80,.60,.27);WHITE=(.93,.93,.90);BLACK=(.055,.06,.06);RUST=(.44,.25,.15);MUD=(.56,.47,.38)
ROADS={'03':'R03','05':'R05','06':'R06','07':'R07','08':'R08','09':'R09','10':'R15','15':'R15','13':'R06','14':'R07','17':'R17','18':'R08'}
SIDE={'04':(1,1),'16':(1,1),'11':(-1,1),'12':(-1,-1)};DECK={'01':(-1,-1),'02':(1,1)}   # roads that run beside or on the highway: which side, which way
PC=lambda c:tuple(np.clip((1-(1-np.array(c,float))*.75)*(.90,.97,1.12),0,1))   # the dirt texture is brown by itself: tints for it are paler and cooler
def two(m,v,f,uv=None,c=(1,1,1)):   # faces seen from both sides, where the material has only one
    v=np.asarray(v,float).reshape(-1,3);f=np.asarray(f);n=len(v);m.add(np.r_[v,v],np.r_[f,f[:,::-1]+n],None if uv is None else np.r_[np.asarray(uv,float),np.asarray(uv,float)],np.r_[c,c] if np.ndim(c)==2 else c)
class Seg:   # one surveyed road
    def __init__(s,g,n):
        import jalukbari as JB;s.g=g;s.n=n;s.v=None;s.edge=n in('HE','HW','GE','GW','HM','GM')
        if s.edge and n[1]=='M':s.dr=1;s.P=g.H;s.key=g.sta;s.c=np.zeros(g.H.n);s.up=n[0]=='H';s.z=g.dz[1] if s.up else g.hz-.03;s.w=99.;s.lim=99.;return   # the middle of the road
        s.lim=1.3
        if s.edge:s.dr=sd=1 if n[1]=='E' else -1;s.P=g.H;s.key=g.sta;s.c=sd*g.ED[sd];s.up=n[0]=='H';s.z=g.dz[sd] if s.up else g.hz-.03;s.w=.9;return
        X=JB.PT[n];s.N=len(X)
        if n in SIDE or n in DECK:
            sd,s.dr=(SIDE if n in SIDE else DECK)[n];s.P=g.H;s.sd=sd;s.key=g.sta;s.c=sd*(g.SO[sd] if n in SIDE else g.mi[sd]+g.W_[sd]/2);s.z=g.hz-.03 if n in SIDE else g.dz[sd];s.w=g.SW+.25 if n in SIDE else 6.75;s.u=g.sta[g.lat(X)[0]].astype(float);s.up=n in DECK
        else:P=s.P=g.J[ROADS[n]];s.dr=1;s.key=P.s;s.c=np.zeros(P.n);s.z=P.z;s.w=P.w;s.u=P.s[P.K.query(X)[1]].astype(float);s.v=P.v;s.up=False
        if n=='04':   # its first part is the ramp that comes down from the highway
            Q=g.J['R04'];i,of,_=g.lat(Q.X);m=~Q.on&(Q.v>0);a=g.sta[i][m];o=np.argsort(a);f=lambda y:np.interp(g.sta,a[o],np.asarray(y)[m][o]);t=(g.sta>=a.min())&(g.sta<=a.max());s.c=np.where(t,f(of),s.c);s.z=np.where(t,f(Q.z),s.z);s.v=np.where(t,f(Q.v),0.);s.w=Q.w
        s.u=np.maximum.accumulate(s.u) if s.dr>0 else np.minimum.accumulate(s.u)
    def k_(s,n):   # photo number -> position along the road, also a little before the first and after the last one
        if s.edge:return float(n)
        u=s.u;N=s.N
        return float(u[0]+(n-1)*(u[1]-u[0]) if n<1 else u[-1]+(n-N)*(u[-1]-u[-2]) if n>N else np.interp(n-1,np.arange(N),u))
    def at(s,n,o=0.,d=0.,k=None):   # o metres to the left of the middle, d metres further on
        P=s.P;v=s.k_(n) if k is None else k;j=float(np.interp(v,s.key,np.arange(P.n)));j=float(np.interp(np.interp(j,np.arange(P.n),P.s)+d*s.dr,P.s,np.arange(P.n)));i=int(min(j,P.n-2));f=j-i;mix=lambda a:a[i]*(1-f)+a[i+1]*f;l=P.L[i]*(1-f)+P.L[i+1]*f
        p=mix(P.X)+l*(mix(s.c)+s.dr*o);t=(P.T[i]*(1-f)+P.T[i+1]*f)*s.dr;z=float(mix(s.z));high=s.up or s.v is not None and s.v[i]>.3
        if s.edge:z=z if s.up and o<s.lim else float(s.g.J['F'](p)[0])+.03
        elif abs(o)>s.w+.4 and not(high and abs(o)<s.w+1.3):
            b=getattr(P,'bank',{}).get(1 if o*s.dr>0 else -1);z=float(s.g.J['F'](p)[0])+.03
            if b is not None:
                o0,z0,o1,z1,m=b
                if m[i] and abs(o)<o1[i]:z=float(z0[i]+(z1[i]-z0[i])*max(0,abs(o)-o0)/max(.1,o1[i]-o0))
        return NSp(p=p,z=z,t=t,l=l*s.dr,yaw=math.atan2(t[1],t[0])-math.pi/2,k=min(int(s.g.KT.query(p)[1])//s.g.CH,s.g.NS-1),i=i)
    def rng(s,a,b):a,b=sorted((s.k_(a),s.k_(b)));return (s.key>=a-1e-6)&(s.key<=b+1e-6)
    def walk(s,a,b,gap,start=0.):   # positions every gap metres
        a,b=(b,a) if s.edge and s.dr<0 and a<b else (a,b);q=[float(np.interp(s.k_(n),s.key,s.P.s)) for n in(a,b)];return [float(np.interp(q[0]+s.dr*d,s.P.s,s.key)) for d in np.arange(start,abs(q[1]-q[0]),gap)]
class Kit:
    def __init__(s,g,LM):s.g=g;s.LM=LM;s.S={};s.r=np.random.default_rng(1947);s.used=[]
    def __getitem__(s,n):
        if n not in s.S:s.S[n]=Seg(s.g,n)
        return s.S[n]
    def way(s,nm,X,sm=1.5):   # a line of its own for kerbs, fences and walls: places on it go from 1 to 2
        import jalukbari as JB;g=s.g;P=g.Path(JB.dense([tuple(np.asarray(x,float)) for x in X],1.5,sm));P.sec=np.minimum(g.KT.query(P.X)[1]//g.CH,g.NS-1);q=Seg.__new__(Seg)
        q.g=g;q.n=nm;q.edge=False;q.up=False;q.v=None;q.lim=1.3;q.dr=1;q.P=P;q.key=P.s;q.c=np.zeros(P.n);q.z=g.J['F'](P.X)+.05;q.w=0.;q.N=2;q.u=P.s[[0,-1]].astype(float);P.z=q.z;s.S[nm]=q;return q
    # ---------- along a road; o: metres to the left
    def bar(s,e,a,b,o,h0,h1,th,mt='wash',c=WHITE,ob='rpj',z=None,vs=3.):q=s[e];s.g.prof(q.P,ob,mt,q.c+q.dr*o,q.z if z is None else z,[(th/2,h0),(th/2,h1),(-th/2,h1),(-th/2,h0)],q.rng(a,b),vs,c,1)
    def sheet(s,e,a,b,o,z0,z1,face,mt='wash',c=WHITE,ob='rpj',vs=3.,m=None):   # upright, face: +1 seen from the left, -1 from the right, 0 both (z0, z1: heights above the sea of the map)
        q=s[e];x=q.c+q.dr*o;m=q.rng(a,b) if m is None else m
        for f in((1,-1) if face==0 else (face,)):u,v=(z0,z1) if f*q.dr>0 else (z1,z0);s.g.rib(q.P,ob,mt,x,u,x,v,m,(0,1) if f*q.dr>0 else (1,0),vs,c,1)
    def flat(s,e,a,b,o1,o2,h,mt='dust',c=MUD,ob='rpj',h2=None,u=(0,1),vs=4.):
        c=PC(c) if mt=='dust' else c;q=s[e];x,y=q.c+q.dr*o1,q.c+q.dr*o2;zx,zy=q.z+h,q.z+(h if h2 is None else h2)
        if np.mean(x-y)<0:x,y,zx,zy=y,x,zy,zx
        s.g.rib(q.P,ob,mt,x,zx,y,zy,q.rng(a,b),u,vs,c,1)
    def jersey(s,e,a,b,o,pipe=True,c=(1,1,1)):q=s[e];s.g.prof(q.P,'rpj','jersey',q.c+q.dr*o,q.z,s.g.JB,q.rng(a,b),4.,c,1);pipe and s.pipe(e,a,b,o)
    def pipe(s,e,a,b,o,c=(.55,.48,.40)):   # the rail on top, with its orange reflectors
        q=s[e];x=q.c+q.dr*o;g=s.g;i,of,_=g.lat(q.P.X+q.P.L*np.reshape(x,(-1,1)));m=q.rng(a,b)&((np.abs(of)>g.pick(g.ED,i,of)+.15)|(np.abs(q.z-g.pick(g.dz,i,of))>2.))   # not across the highway where a ramp joins it
        if hasattr(q.P,'ins'):m&=~q.P.ins[1 if o>0 else -1]
        g.prof(q.P,'fc','steel',x,q.z+1.18,g.TUBE,m,4.,c,1)
        for i,k in enumerate(q.walk(a,b,4.)):
            if np.interp(k,q.key,m*1.)<.99:continue
            x=q.at(0,o,k=k);s.g.prop('stub',x.p,x.z+.86,x.yaw,k=x.k);i%2 or s.g.boxm(s.g.get('fc',x.k,'plain'),[*x.p,x.z+.97],(.13,.13,.20),x.yaw,(.88,.40,.10))
    def kerb(s,e,a,b,o,h=0.):q=s[e];s.g.prof(q.P,'rpj','kerb',q.c+q.dr*o,q.z+h,s.g.KB,q.rng(a,b),4.,(1,1,1),1)
    def wbeam(s,e,a,b,o,c=(.66,.65,.62),bent=0.):
        q=s[e];x=q.c+q.dr*o
        if bent:x=x+bent*np.sin(q.P.s*.9)*np.sin(q.P.s*.23+1)
        m=q.rng(a,b);m=m if q.v is None else m|(np.r_[False,m[:-1]]|np.r_[m[1:],False])&(q.v>.3)   # beside a drop it reaches to the next railing
        s.g.prof(q.P,'rpj','steel',x,q.z,s.g.WB,m,4.,c,1);sg=1 if o>0 else -1
        for i,k in enumerate(q.walk(a,b,3.)):
            y=q.at(0,o+.10*sg,k=k);s.g.prop('wpost',y.p,y.z if abs(o)<q.w+1.3 else y.z-.05,y.yaw,k=y.k)
            if i%3==0:
                for h,c_ in((.70,(.85,.60,.10)),(.58,(.08,.08,.08))):s.g.boxm(s.g.get('fc',y.k,'plain'),[*q.at(0,o-.06*sg,k=k).p,y.z+h],(.03,.34,.10),y.yaw,c_)
    def iron(s,e,a,b,o,h=1.35,gold=True,c=BLACK,ob='fw',h0=.14,z=None):   # ornamental iron fence; the gold squares are part of it
        q=s[e];x=q.c+q.dr*o;z=q.z if z is None else z;m=q.rng(a,b);s.g.rib(q.P,ob,'fence',x,z+h0,x,z+h,m,(0,1),2.4,c,1);s.g.prof(q.P,'fc','steel',x,z+h,[(.03,0),(.03,.05),(-.03,.05),(-.03,0)],m,4.,c,1)
        for i,k in enumerate(q.walk(a,b,2.4)):
            y=q.at(0,o,k=k);zz=float(np.interp(k,q.key,z));s.g.boxm(s.g.get('fc',y.k,'plain'),[*y.p,zz+h/2+.05],(.08,.08,h+.1),y.yaw,c)
            if gold and i%2==0 and min(a,b)<=float(np.interp(np.interp(k,q.key,q.P.s)+1.35*q.dr,q.P.s,q.key))<=max(a,b) if q.edge else gold and i%2==0:   # not beyond the last post
                w=q.at(0,o,1.2,k=k)
                for u in(.16,-.16):s.g.boxm(s.g.get('fc',y.k,'plain'),[*w.p,zz+h*.52+u],(.05,.22,.22),w.yaw+.0,(.62,.48,.16))
    def pales(s,e,a,b,o,h0,h1,gap=.34,c=WHITE,th=.035,rails=(.25,.75),post=0.):   # single upright bars
        q=s[e]
        for i,k in enumerate(q.walk(a,b,gap)):x=q.at(0,o,k=k);z=float(np.interp(k,q.key,q.z));p=post and i%int(post/gap)==0;s.g.boxm(s.g.get('fq',x.k,'plain'),[*x.p,z+(h0+h1)/2+.05*p],(th*(2.4 if p else 1),th*(2.4 if p else 1),h1-h0+.1*p),x.yaw,c)
        for f in rails:s.bar(e,a,b,o,h0+(h1-h0)*f-.02,h0+(h1-h0)*f+.02,.03,'plain',c,'fq')
        x=q.c+q.dr*o;s.g.rib(q.P,'xw','plain',x,q.z+h0,x,q.z+h1,q.rng(a,b),c=(1,1,1),step=1)   # one plain wall for collisions instead of hundreds of bars
    def chain(s,e,a,b,o,h0,h1,c=(.15,.16,.15)):
        q=s[e];x=q.c+q.dr*o;s.g.rib(q.P,'fw','mesh',x,q.z+h0,x,q.z+h1,q.rng(a,b),(0,2.6),.8,c,1)
        for k in q.walk(a,b,2.8):y=q.at(0,o,k=k);z=float(np.interp(k,q.key,q.z));s.g.boxm(s.g.get('fc',y.k,'plain'),[*y.p,z+(h0+h1)/2+.1],(.09,.09,h1-h0+.3),y.yaw,BLACK)
    def compound(s,e,a,b,o,kind):   # garden walls: 'ochre' with tile patterns, 'pink' with a white grille
        q=s[e];f=-1 if o>0 else 1;g=s.g;zz=g.J['F'](q.P.X+q.P.L*(q.c+q.dr*o)[:,None])
        if kind=='ochre':
            s.bar(e,a,b,o,-.3,1.62,.2,'wash',(.93,.84,.62),z=zz);s.bar(e,a,b,o,1.62,1.74,.3,'wash',(.86,.66,.30),z=zz)
            for i,k in enumerate(q.walk(a,b,3.3)):
                x=q.at(0,o,k=k);m=g.get('rpj',x.k,'wash');z=x.z;g.boxm(m,[*x.p,z+.9],(.38,.38,2.3),x.yaw,(.88,.60,.24));g.boxm(m,[*x.p,z+2.1],(.5,.5,.14),x.yaw,(.80,.52,.20));T=lambda u,h:[*(q.at(0,o+f*.115,1.65+u,k=k).p),z+h]
                P=lambda pts,c:s.fan([T(*w) for w in pts],c,x.k,x.l*f)
                for h,c in((.28,(.74,.40,.22)),(1.38,(.74,.40,.22))):P([(-1.35,h),(1.35,h),(1.35,h+.05),(-1.35,h+.05)],c)
                for u in np.arange(-1.2,1.3,.3):
                    for j,h in enumerate(np.arange(.48,1.3,.27)):v=u+(j%2)*.15;P([(v-.10,h),(v,h-.09),(v+.10,h),(v,h+.09)],((.36,.58,.52),(.78,.44,.24))[(i+j)%2])
        else:
            s.bar(e,a,b,o,-.3,.95,.22,'wash',(.93,.86,.76),z=zz);x=q.c+q.dr*o;m=q.rng(a,b);g.rib(q.P,'fw','fence',x,zz+.95,x,zz+1.86,m,(0,1),2.,(.95,.94,.91),1)
            for k in q.walk(a,b,3.2):
                x=q.at(0,o,k=k);m=g.get('rpj',x.k,'wash');z=x.z;g.boxm(m,[*x.p,z+.95],(.42,.42,2.2),x.yaw,(.90,.62,.50));g.boxm(m,[*x.p,z+2.12],(.54,.54,.16),x.yaw,(.93,.84,.76));y=q.at(0,o+f*.12,1.6,k=k);g.boxm(g.get('rpj',x.k,'plain'),[*y.p,z+.55],(.03,1.5,.34),y.yaw,(.89,.68,.55))
    # ---------- painted walls.  a wall: road, side (+1 left), offset, heights below and above
    def fan(s,V,c,k,n,mt='wash',ob='rpk',up=.0):   # flat convex shape that looks towards n
        V=np.array(V,float);V[:,:2]+=np.asarray(n)[:2]*up;a=V[1]-V[0];b=V[2]-V[0];N=np.cross(a,b);N3=np.array([*n,0.]) if len(n)==2 else np.array(n)
        if N@N3<0:V=V[::-1]
        s.g.get(ob,k,mt).add(V,[[0,i,i+1] for i in range(1,len(V)-1)],V[:,[0,2]]*.3,c)
    def wallmap(s,e,a,b,o,z0,z1,out,mask=None):   # (metres along, metres below the top) -> point; out: +1 when the wall looks to the left
        q=s[e];P=q.P;a,b=(b,a) if q.edge and q.dr<0 and a<b else (a,b);v0=float(np.interp(q.k_(a),q.key,P.s));v1=float(np.interp(q.k_(b),q.key,P.s));X=P.X+P.L*(q.c+q.dr*(o+out*.02))[:,None]
        def f(u,d,lift=0.):
            k=v0+q.dr*u;x=np.array([np.interp(k,P.s,X[:,c]) for c in(0,1)]);l=np.array([np.interp(k,P.s,P.L[:,c]) for c in(0,1)])*q.dr*out;return [*(x+l*lift),float(np.interp(k,P.s,z1))-d]
        def n(u):k=v0+q.dr*u;return np.array([np.interp(k,P.s,P.L[:,c]) for c in(0,1)])*q.dr*out
        H=lambda u:float(np.interp(v0+q.dr*u,P.s,z1-z0));K=lambda u:min(int(s.g.KT.query(f(u,0)[:2])[1])//s.g.CH,s.g.NS-1);return NSp(f=f,n=n,H=H,K=K,L=abs(v1-v0),M=lambda u:mask is None or float(np.interp(v0+q.dr*u,P.s,mask*1.))>.95)   # M: is there a wall at all
    def mural(s,W,c=1.28,seed=3):   # squares with circles, diamonds, triangles, stripes
        r=np.random.default_rng(seed);C=[(.82,.24,.22),(.93,.50,.27),(.94,.77,.36),(.36,.62,.66),(.67,.83,.88),(.95,.90,.80),(.25,.18,.29),(.32,.56,.38),(.94,.70,.67),(.95,.90,.80)];q=int(W.L/c);ang=np.linspace(0,math.tau,15)[:-1]
        for i in range(q):
            u0=i*c;um=u0+c/2;k=W.K(um);n=W.n(um)
            if not s.g.mine(k):continue
            for j in range(int(math.ceil((W.H(um)+.1)/c))):
                a,b,d=r.permutation(len(C))[:3];A,B,D=C[a],C[b],C[d];P=lambda pts,col,l=.01:s.fan([W.f(um+x*c,(j+.5-y)*c,l) for x,y in pts],col,k,n)
                P([(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)],A,0.);t=r.integers(12);R=lambda x,y,w,h:[(x-w/2,y-h/2),(x+w/2,y-h/2),(x+w/2,y+h/2),(x-w/2,y+h/2)];O=lambda w:[(w*math.cos(z),w*math.sin(z)) for z in ang]
                if t==0:P(O(.40),B);P(O(.20),A,.016)
                elif t==1:P(O(.38),B)
                elif t==2:P([(-.5,-.5),(.5,-.5),(0,0)],B);P([(-.5,.5),(.5,.5),(0,0)],B)
                elif t==3:P([(0,-.46),(.40,0),(0,.46),(-.40,0)],B);P([(0,-.2),(.18,0),(0,.2),(-.18,0)],D,.016)
                elif t==4:[P(R(0,y,1,.11),B) for y in(-.36,-.12,.12,.36)]
                elif t==5:P([(-.5,-.5),(.5,-.5),(.5,.5)],B)
                elif t==6:[P([(x0,y),(x0+.5,y),(x0+.25,y+.5)],(B,D)[h%2]) for h,(x0,y) in enumerate(((-.5,-.5),(0,-.5),(-.5,0),(0,0)))]
                elif t==7:P([(.5*math.cos(z),-.5+.62*math.sin(z)) for z in np.linspace(0,math.pi,9)],B);P([(.25*math.cos(z),-.5+.3*math.sin(z)) for z in np.linspace(0,math.pi,7)],D,.016)
                elif t==8:P([(-.5,.5),(-.1,.5),(.3,0),(-.1,0)],B);P([(-.1,0),(.3,0),(-.1,-.5),(-.5,-.5)],B)
                elif t==9:P(R(0,0,.62,.62),B);P(O(.2),D,.016)
                elif t==10:[P(R(x,y,.44,.44),(B,D)[(x*y)>0]) for x in(-.25,.25) for y in(-.25,.25)]
                else:P([(-.5,0),(0,.5),(.5,.5),(.5,0)],B);P([(-.5,0),(0,-.5),(0,0)],D)
    def stripes(s,W,w=1.7,gap=1.5,start=0,c0=0):   # the rainbow
        C=[(.80,.12,.16),(.91,.52,.10),(.96,.83,.12),(.30,.66,.24),(.22,.66,.80),(.16,.40,.72),(.42,.22,.58)];u=start;i=c0
        while u+w<W.L:
            k=W.K(u);n=W.n(u)
            if W.M(u) and W.M(u+w):s.fan([W.f(u,W.H(u)+.2,.01),W.f(u+w,W.H(u)+.2,.01),W.f(u+w*.92,.02,.01),W.f(u+w*.08,.02,.01)],C[i%7],k,n)
            u+=w+gap;i+=1
    def stones(s,W,c=(.92,.85,.64),d0=1.0,a=.44,b=.82,h=.96):   # large six-sided stones with deep joints, as cast into the wall panels
        st=a+b;n_=int(W.L/st)
        for i in range(n_):
            u=(i+.5)*st;k=W.K(u)
            if not s.g.mine(k):continue
            n=W.n(u);H=W.H(u)
            for j in range(int((H-d0)/h)+2):
                d=d0+h*(j+.5*(i%2));v=1+.07*math.sin(i*7.1+j*3.7);e=.06
                if d-h/2>H:continue
                P=[(-b+e*1.4,0),(-a+e*.5,-h/2+e),(a-e*.5,-h/2+e),(b-e*1.4,0),(a-e*.5,h/2-e),(-a+e*.5,h/2-e)];s.fan([W.f(u+x,min(H,max(d0,d+y)),.03) for x,y in P],tuple(np.clip(np.array(c)*v,0,1)),k,n)
    def swirls(s,W,h,seed=5,C=((.91,.45,.16),(.85,.28,.16),(.95,.66,.22),(.10,.36,.38))):   # flame-like shapes on the painted edge of the deck
        r=np.random.default_rng(seed);u=.5
        while u<W.L-3:
            k=W.K(u);n=W.n(u);l=r.uniform(1.4,3.4);c=C[r.integers(4)];a=np.linspace(0,math.tau,11)[:-1];d=r.uniform(.3,.7)*h;ph=r.uniform(0,6)
            s.fan([W.f(u+l/2+l/2*math.cos(t)*(1+.12*math.sin(2*t+ph)),d+h*.34*math.sin(t+.5*math.cos(t)),.012) for t in a],c,k,n);u+=l*r.uniform(.5,1.3)
    # ---------- single things
    def box(s,x,o,f,z,size,c,mt='plain',ob='lm',turn=0.,uv=1.):   # x: a place; o to its left, f forward
        p=x.p+x.l*o+x.t*f;s.g.boxm(s.g.get(ob,x.k,mt),[*p,x.z+z+size[2]/2],size,x.yaw+turn,c,uv);return p
    def board(s,x,o,f,z,w,h,mt,c=(1,1,1),uv=(0,0,1,1),back=None,turn=0.,ob='bb'):   # upright panel read by traffic coming along the road
        if mt in NH.ADS:mt,uv=NH.ad(mt)
        if back and back[0] in NH.ADS:m_,b_=NH.ad(back[0]);back=(m_,back[1],b_)
        p=x.p+x.l*o+x.t*f;a=x.yaw+turn;r=np.array([math.cos(a),math.sin(a)]);n=np.array([math.sin(a),-math.cos(a)]);V=lambda q,e:[[*(q-e*r*w/2),x.z+z],[*(q+e*r*w/2),x.z+z],[*(q+e*r*w/2),x.z+z+h],[*(q-e*r*w/2),x.z+z+h]];U=[[uv[0],uv[1]],[uv[2],uv[1]],[uv[2],uv[3]],[uv[0],uv[3]]]
        s.g.get(ob,x.k,mt).add(V(p,1),[[0,1,2],[0,2,3]],U,c)
        if back:s.g.get(ob,x.k,back[0]).add(V(p-n*.06,-1),[[0,1,2],[0,2,3]],(lambda u:[[u[0],u[1]],[u[2],u[1]],[u[2],u[3]],[u[0],u[3]]])(back[2] if len(back)>2 else (0,0,1,1)) if back[0]!='plain' else None,back[1])
    def shape(s,x,o,f,z,pts,c,turn=0.,lift=0.,ob='bb'):   # flat coloured outline in the plane of a board
        p=x.p+x.l*o+x.t*f;a=x.yaw+turn;r=np.array([math.cos(a),math.sin(a)]);n=np.array([math.sin(a),-math.cos(a)]);s.fan([[*(p+r*u+n*lift),x.z+z+v] for u,v in pts],c,x.k,n,'plain',ob)
    def chevron(s,e,n,o,right=True,w=.75):
        x=s[e].at(n,o);d=1 if right else -1;s.box(x,0,.05,0,(.08,.08,2.9),(.88,.88,.86),ob='fc');h=2.2
        for a in(.4,1.2,2.):s.box(x,0,.05,a,(.085,.085,.4),BLACK,ob='fc')
        s.shape(x,0,0,h,[(-w/2,0),(w/2,0),(w/2,w),(-w/2,w)],(.94,.66,.08));s.shape(x,0,.08,h,[(-w/2,0),(w/2,0),(w/2,w),(-w/2,w)],(.5,.5,.5),math.pi)
        for g_ in(1,-1):s.shape(x,0,-.01,h+w/2,[(.26*w*d,0),(-.02*w*d,0),(-.30*w*d,g_*.38*w),(-.02*w*d,g_*.38*w)],(.06,.06,.06))
    def sign(s,e,n,o,kind):   # round and triangular ones on a striped pole
        x=s[e].at(n,o)
        for i in range(6):s.box(x,0,.05,.5*i,(.08,.08,.5),(WHITE,BLACK)[i%2],ob='fc')
        a=np.linspace(0,math.tau,17)[:-1];O=lambda r:[(r*math.cos(t),r*math.sin(t)) for t in a];s.shape(x,0,.09,3.05,O(.42),(.55,.55,.55),math.pi)
        if kind=='nopark':
            s.shape(x,0,0,3.05,O(.42),(.75,.10,.12));s.shape(x,0,-.01,3.05,O(.33),(.10,.22,.60))
            for q in(1,-1):s.shape(x,0,-.02,3.05,[(-.27,-.21*q),(-.21,-.27*q),(.27,.21*q),(.21,.27*q)],(.75,.10,.12))
        elif kind=='warn':s.board(x,0,-.01,2.55,1.1,1.1,'sign_warn')
        else:s.board(x,0,-.01,2.6,.9,.9,kind)
    def green(s,x,o,f,z,w,h,mt,posts=(0,),c=(.40,.60,.72)):   # direction board
        s.board(x,o,f,z,w,h,mt,back=('plain',(.45,.47,.46)))
        for q in posts:s.box(x,o+q,f+.12,-.2,(.14,.14,z+h+.3),c,ob='lm')
    def gantry(s,x,posts,lo,hi,signs,z=6.1,h=1.55,c=(.42,.63,.74)):   # open box girder on round posts, green signs with a frame in front; lo, hi: where it starts and ends to the left
        for o in posts:s.LM.cone(s.g.get('lm',x.k,'plain'),x.p+x.l*o,[(.34,x.z-.3),(.34,x.z+.5),(.26,x.z+.6),(.26,x.z+z+h)],c,10)
        w=hi-lo;m=(lo+hi)/2;s.box(x,m,0,z,(w,.7,.12),(.52,.54,.53));s.box(x,m,0,z+h,(w,.7,.12),(.52,.54,.53));n=len(signs);B=min(w/n-.5,h*3.4);G=(.60,.62,.61);pt=lambda o,f,v:[*(x.p+x.l*o+x.t*f),x.z+v]
        for f in(.33,-.31):   # lattice on both sides
            Q=np.linspace(lo+.9,hi-.9,2*max(2,round((w-1.8)/3.2))+1)
            for q in np.arange(lo+.2,hi,.85) if f>0 else Q:s.box(x,q,f,z,(.07,.07,h),G,ob='fc')
            if f>0:[s.box(x,m,f,z+v,(w,.05,.07),G,ob='fc') for v in(.45,.95)]
            else:[s.g.beam(s.g.get('fc',x.k,'plain'),pt(a,f,z+(.1,h-.05)[i%2]),pt(b,f,z+(h-.05,.1)[i%2]),.06,.06,G) for i,(a,b) in enumerate(zip(Q,Q[1:]))]
        for i,mt in enumerate(signs):u=hi-(i+.5)*w/n;s.box(x,u,-.35,z-.02,(B+.16,.05,h+.12),(.80,.82,.80));s.board(x,u,-.40,z+.04,B,h,mt)
        for q in(lo+.45,hi-.45):s.box(x,q,-.38,z+.02,(.9,.06,h+.06),(.90,.55,.10),ob='fc')
    def mono(s,x,o,f,zb,w,h,mt,mt2=None,turn=0.,c=(.55,.58,.60)):   # hoarding on one thick post
        p=x.p+x.l*o+x.t*f;s.LM.cone(s.g.get('lm',x.k,'plain'),p,[(.32,x.z-.3),(.28,x.z+zb)],c,10)
        for d,t,q in((-.22,mt,0),(.22,mt2 or mt,math.pi)):a=np.array([math.cos(x.yaw+turn+math.pi/2),math.sin(x.yaw+turn+math.pi/2)]);y=NSp(p=p+a*d,l=x.l,t=x.t,z=x.z,yaw=x.yaw+turn,k=x.k);s.board(y,0,0,zb,w,h,t,(.55,.57,.56) if t=='plain' else (1,1,1),turn=q)
        y=NSp(p=p,l=x.l,t=x.t,z=x.z,yaw=x.yaw+turn,k=x.k)
        for v in(zb-.12,zb+h):s.box(y,0,0,v,(w+.1,.6,.14),(.35,.36,.36))
    def lamp(s,e,n,o,turn=math.pi,kind='lamp1'):x=s[e].at(n,o);s.g.prop(kind,x.p,x.z,x.yaw+(turn if o>0 else 0.),k=x.k)
    def hframe(s,x,o,f=0.,h=10.):   # two poles with cross arms and a transformer
        for q in(-1.3,1.3):s.box(x,o+q,f,-.3,(.24,.24,h),(.50,.50,.47))
        for v in(h-.6,h-1.7,h-3.):s.box(x,o,f,v,(3.6,.12,.14),(.42,.42,.40),ob='fc')
        s.box(x,o,f,h-5.6,(1.5,.9,1.3),(.45,.50,.50));s.box(x,o,f,h-5.9,(3.,1.1,.14),(.40,.40,.38))
    def poles(s,e,a,b,o,gap=34.,nm='J'):   # electricity line
        q=s[e];L=s.g.POLES.setdefault(nm+e,[])
        for k in q.walk(a,b,gap):x=q.at(0,o,k=k);s.g.prop('pole',x.p,x.z-.2,x.yaw,k=x.k);L.append((x.p[0],x.z-.2,-x.p[1],x.k))
    # ---------- vehicles and people
    WH=(0,1)
    PAL={8:((.93,.93,.90),(.88,.70,.16),(.10,.35,.62),(.92,.92,.92),(.75,.12,.10),(.10,.45,.30),(.90,.55,.12)),7:5,9:5,5:5,10:5}
    def car(s,e,n,o,kind,pal=None,turn=0.,col=None,d=0.,x=None):   # pal: which colours of the game's list will do (it picks by position)
        K=dict(hatch=0,bike=1,sedan=2,van=3,auto=12,green=4,erick=5,pickup=6,truck=7,bus=8,box=9,gogo=10,city=11);kd=K[kind];x=x or s[e].at(n,o,d);N={8:7,7:5,9:5,5:5,10:5}.get(kd,8);p=x.p.copy()
        if pal is not None:
            for i in range(90):
                q=x.p+x.t*(.05*(i//2+1)*(1 if i%2 else -1) if i else 0);q=np.round(q,2)
                if int(abs(q[0]*3.7-q[1]*1.3))%N in np.atleast_1d(pal) and int(abs((q[0]+.004)*3.7-q[1]*1.3))%N in np.atleast_1d(pal) and int(abs((q[0]-.004)*3.7-q[1]*1.3))%N in np.atleast_1d(pal):p=q;break
        col=(0 if s.r.random()<.72 else 1) if kd==11 and col is None else col;s.g.park(p,x.z+.01,x.yaw+turn+s.r.normal(0,.035),kd,col);s.used.append((*p,{0:1.9,1:.6,2:2.1,3:2.3,12:1.3,4:1.3,5:1.3,6:2.2,7:4.,8:5.,9:4.2,10:1.4,11:4.6}[kd]))
    def row(s,e,a,b,o,kinds,gap=(.6,2.2),pal=None,turn=0.,col=None,p=1.):
        LEN=dict(hatch=3.9,bike=.9,sedan=4.4,van=5.,auto=2.7,green=2.7,erick=2.8,pickup=4.6,truck=8.6,bus=10.2,box=8.8,gogo=2.9,city=9.2);q=s[e];u=0.;L=abs(np.interp(q.k_(b),q.key,q.P.s)-np.interp(q.k_(a),q.key,q.P.s));i=0
        while u<L:
            k=kinds[s.r.integers(len(kinds))];l=LEN[k]
            if s.r.random()<p:s.car(e,a,o+s.r.normal(0,.12),k,pal,turn,col,d=u+l/2)
            u+=l+s.r.uniform(*gap)
    def folk(s,e,a,b,o,p,n,look=None):
        for _ in range(n):
            x=s[e].at(s.r.uniform(min(a,b),max(a,b)),s.r.uniform(min(o,p),max(o,p)))
            if all((x.p[0]-u)**2+(x.p[1]-v)**2>(w*.62)**2 for u,v,w in s.used[-60:]):s.g.prop('ppl%d'%s.r.integers(6),x.p,x.z,s.r.uniform(0,6.3) if look is None else x.yaw+look+s.r.normal(0,.5),1.,k=x.k)
    def sell(s,e,n,o,what=None,d=0.,buyers=2):   # vendor with cart or cloth and parasol, customers on the road side
        x=s[e].at(n,o,d);a=x.yaw+(math.pi/2 if o<0 else -math.pi/2)+s.r.normal(0,.12);f=np.array([-math.sin(a),math.cos(a)]);t=np.array([f[1],-f[0]]);nm=what or hawkers.KINDS[s.r.choice(5,p=(.3,.26,.2,.14,.10))];s.g.prop(nm,x.p,x.z+.01,a,s.r.uniform(.95,1.05),k=x.k);s.g.prop('ppl%d'%s.r.integers(6),x.p-f*1.05,x.z,a,1.,k=x.k);s.used.append((*x.p,1.5))
        for _ in range(s.r.integers(buyers+1)):q=x.p+f*s.r.uniform(1.2,1.7)+t*s.r.uniform(-1,1);s.g.prop('ppl%d'%s.r.integers(6),q,x.z,a+math.pi+s.r.normal(0,.4),1.,k=x.k)
    def wreck(s,x,o,f,turn,col,crush=.5,long=3.7,tall=1.42,seed=1):   # a car that will not drive again: dented, dusty, no glass
        r=np.random.default_rng(seed);a=x.yaw+turn;t=np.array([-math.sin(a),math.cos(a)]);l=np.array([math.cos(a),math.sin(a)]);p=x.p+x.l*o+x.t*f;z=s.g.J['F'](p)[0]+.06;g=s.g;L=long;W=.81
        R=[(-.50,.70,.42,.80,.80,.6),(-.47,.78,.24,.92,.93,.68),(-.33,.81,.20,.94,tall*.98,.60),(-.05,.82,.20,.93,tall,.60),(.12,.82,.20,.92,tall*.97,.60),(.27,.82,.20,.90,.95,.72),(.42,.79,.22,.78,.80,.70),(.50,.66,.34,.62,.64,.58)];V=[];
        for i,(u,w,zl,zb,zr,wr) in enumerate(R):
            c=crush if i>5 else 0.;u=u*L-(c*.55 if i==7 else c*.25);j=lambda k:r.normal(0,.025+.07*c*k);V+=[[sx*ww+j(1),u+j(1),h+(c*.22 if i==6 and h>.5 else 0)+j(1)] for sx,ww,h in((-1,w,zl),(-1,w,zb),(-1,wr,zr),(1,wr,zr),(1,w,zb),(1,w,zl))]
        V=np.array(V);P=np.c_[p+V[:,:1]*l+V[:,1:2]*t,z+V[:,2]];F=[];C=[];dust=np.array([.50,.45,.38]);co=np.array(col)
        m=g.get('lm',x.k,'plain')
        for i in range(7):
            for j in range(5):
                q=[i*6+j,i*6+j+1,(i+1)*6+j+1,(i+1)*6+j];glass=j in(1,3) and 1<=i<=4 or j==2 and i in(1,4);c=np.array([.13,.145,.15]) if glass else np.clip(co*(1-.25*r.random())*.72+dust*.28*r.uniform(.4,1.3),0,1)
                if not glass and r.random()<.13:c=np.array(RUST)*r.uniform(.7,1.2)
                if i>=5 and crush>.5 and r.random()<.3:c=c*.5
                two(m,P[q],[[0,1,2],[0,2,3]],None,c)
        for i in(0,42):two(m,P[i:i+6],[[0,1,4],[0,4,5],[1,2,3],[1,3,4]],None,co*.45)
        for sx in(-1,1):
            for u in(-.30,.31):
                if r.random()<.2:continue
                c=p+l*sx*.74+t*u*L;n=9;q=np.linspace(0,math.tau,n+1)[:-1];A=[[*(c+t*math.cos(e)*.28+l*sx*h),z+.24+math.sin(e)*(.28 if math.sin(e)>0 else .2)] for h in(-.09,.09) for e in q];two(m,A,[[i,(i+1)%n,n+(i+1)%n] for i in range(n)]+[[i,n+(i+1)%n,n+i] for i in range(n)]+[[h*n,h*n+i,h*n+i+1] for h in(0,1) for i in range(1,n-1)],None,(.05,.05,.05))
        s.used.append((*p,2.))
    # ---------- ground, rubbish, heaps
    def spot(s,x,o,f,a,b,mt,c,h=.045,turn=0.,seed=0,ob='rpj',n=14):   # irregular patch lying on the ground
        c=PC(c) if mt=='dust' else c;r=np.random.default_rng(seed+int(abs(x.p[0]*10)));t=x.yaw+turn;u=np.array([math.cos(t),math.sin(t)]);v=np.array([-math.sin(t),math.cos(t)]);q=x.p+x.l*o+x.t*f;e=np.linspace(0,math.tau,n+1)[:-1];R=1+.16*np.sin(2*e+r.uniform(0,6))+.10*np.sin(5*e+r.uniform(0,6));XY=np.array([q]+[q+u*a/2*w*math.cos(k)+v*b/2*w*math.sin(k) for k,w in zip(e,R)]);s.g.get(ob,x.k,mt).add(np.c_[XY,s.g.J['F'](XY)+h],[[0,i+1,(i+1)%n+1] for i in range(n)],XY/4,c)
    def puddle(s,x,o,f,a,b,turn=0.,h=.062):s.spot(x,o,f,a*1.5,b*1.6,'dust',(.40,.33,.27),h-.006,turn,1,'dkm');s.spot(x,o,f,a,b,'water',(1,1,1),h,turn,1,'dkw')
    def mound(s,x,o,f,a,b,h,c,turn=0.,mt='dust',seed=0,rough=.12,ob='rpj'):
        c=PC(c) if mt=='dust' else c;r=np.random.default_rng(seed+int(abs(x.p[1]*10)));n=14;t=x.yaw+turn;u=np.array([math.cos(t),math.sin(t)]);v=np.array([-math.sin(t),math.cos(t)]);q=x.p+x.l*o+x.t*f;e=np.linspace(0,math.tau,n+1)[:-1];R=1+.2*np.sin(2*e+r.uniform(0,6))+.1*np.sin(3*e+r.uniform(0,6));V=[]
        for k in(1.,.8,.55,.28,0.):
            for i in range(n):w=q+u*a/2*k*R[i]*math.cos(e[i])+v*b/2*k*R[i]*math.sin(e[i]);V.append([*w,s.g.J['F'](w)[0]-.06+h*(1-k**1.5)*(1+rough*r.normal())])
        V=np.array(V);F=[[i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n] for i in range(3) for j in range(n)]+[[i*n+j,(i+1)*n+(j+1)%n,(i+1)*n+j] for i in range(3) for j in range(n)]+[[3*n+j,3*n+(j+1)%n,4*n] for j in range(n)];s.g.get(ob,x.k,mt).add(V,F,V[:,:2]*.25,c);return lambda w:h*max(0,1-min(1,math.hypot(*((w-q)@u/(a/2),(w-q)@v/(b/2))))**1.5)
    BITS=[(.90,.90,.88),(.90,.90,.88),(.62,.74,.86),(.86,.64,.66),(.12,.12,.13),(.45,.34,.24),(.35,.52,.36),(.80,.72,.52),(.25,.38,.66),(.78,.20,.18),(.70,.68,.64),(.93,.80,.30)]
    def trash(s,x,o,f,a,b,n,turn=0.,top=None,h=.05,big=1.):   # bags, wrappers, bottles, paper, cloth
        r=s.r;t=x.yaw+turn;u=np.array([math.cos(t),math.sin(t)]);v=np.array([-math.sin(t),math.cos(t)]);q=x.p+x.l*o+x.t*f
        if not s.g.mine(x.k):r.random(3);return
        m=s.g.get('dkt',x.k,'plain')
        for _ in range(n):
            w=q+u*a/2*np.clip(r.normal(0,.5),-1.2,1.2)+v*b/2*np.clip(r.normal(0,.5),-1.2,1.2);z=s.g.J['F'](w)[0]+h+(top(w) if top else 0.);c=np.array(s.BITS[r.integers(12)])*r.uniform(.62,1.);l=r.uniform(.05,.19)*big;k=r.uniform(0,6.3);e=np.array([math.cos(k),math.sin(k)])*l;g_=np.array([-e[1],e[0]])*r.uniform(.35,.9);y=r.uniform(.0,.35)*l
            if r.random()<.35:m.add([[*(w-e-g_),z],[*(w+e-g_),z],[*(w+e+g_),z],[*(w-e+g_),z],[*w,z+l*r.uniform(.5,.9)]],[[0,1,4],[1,2,4],[2,3,4],[3,0,4]],None,c)   # a full bag
            else:two(m,[[*(w-e-g_),z+y*r.random()],[*(w+e-g_),z+y*r.random()],[*(w+e+g_),z+y*r.random()],[*(w-e+g_),z+y*r.random()]],[[0,1,2],[0,2,3]],None,c)
        for _ in range(max(1,int(a*b/14))):JX.litter(s.g,q+u*a/2*r.uniform(-.8,.8)+v*b/2*r.uniform(-.8,.8),s.g.J['F'](q)[0]+h+.012+.002*r.random(),r,r.uniform(2.4,3.8))
    def dump(s,x,o,f,a,b,h,n,turn=0.):   # a heap of household waste
        top=s.mound(x,o,f,a,b,h,(.52,.47,.42),turn,rough=.3);s.trash(x,o,f,a*1.1,b*1.1,int(n*1.8),turn,top,.03)
    def pipes(s,x,o,f,turn,rows=(6,5,3,2),R=.48,L=2.5):   # stacked concrete pipes
        a=x.yaw+turn;t=np.array([-math.sin(a),math.cos(a)]);l=np.array([math.cos(a),math.sin(a)]);p=x.p+x.l*o+x.t*f;n=12;e=np.linspace(0,math.tau,n+1)[:-1];m=s.g.get('lm',x.k,'wash');z0=s.g.J['F'](p)[0]
        for j,c in enumerate(rows):
            for i in range(c):
                q=p+l*((i-(c-1)/2)*2.04*R)+t*s.r.normal(0,.18);z=z0+R+j*R*1.74;V=[[*(q+t*y*L/2+l*math.cos(k)*w),z+math.sin(k)*w] for y in(-1,1) for w in(R,R*.80) for k in e];F=[]
                for k in range(n):g_=(k+1)%n;F+=[[k,g_,2*n+g_],[k,2*n+g_,2*n+k],[n+k,3*n+g_,n+g_],[n+k,3*n+k,3*n+g_],[k,n+g_,g_],[k,n+k,n+g_],[2*n+k,2*n+g_,3*n+g_],[2*n+k,3*n+g_,3*n+k]]
                m.add(V,F,None,np.array([.66,.64,.59])*s.r.uniform(.85,1.05))
    def hut(s,x,o,f,w,d,h,wall,roof,shut=None,turn=0.,sgn=None,mt='plain',rf='tin',over=.9):   # shop or hut; its front looks to the right of the place (towards the road when it stands on the left)
        p=x.p+x.l*o+x.t*f;y=NSp(p=p,l=x.l,t=x.t,z=s.g.J['F'](p)[0],yaw=x.yaw+turn+math.pi/2,k=x.k);a=y.yaw;t=np.array([-math.sin(a),math.cos(a)]);l=np.array([-math.cos(a),-math.sin(a)]);y=NSp(p=p,l=l,t=t,z=y.z,yaw=a,k=x.k)   # now forward is away from the road... front at -d/2
        s.box(y,0,0,-.3,(w,d,h+.3),wall,mt);s.box(y,0,-d/2-.03,.1,(w*.86,.06,h*.72),shut or (.07,.07,.08),'tin' if shut else 'plain');c=lambda u,v,z:[*(p+l*u+t*v),y.z+z];q=[c(w/2+.3,-d/2-over,h-.25),c(-w/2-.3,-d/2-over,h-.25),c(-w/2-.3,d/2+.3,h+.55),c(w/2+.3,d/2+.3,h+.55)];k=w/2.4;m=s.g.get('lm',x.k,rf)
        m.add(q,[[0,1,2],[0,2,3]],[[0,0],[k,0],[k,1],[0,1]],roof);m.add([[*v[:2],v[2]-.05] for v in q],[[0,2,1],[0,3,2]],[[0,0],[k,0],[k,1],[0,1]],tuple(.55*np.array(roof)))
        s.box(y,w/2-.05,d/2-.1,h-.2,(.1,d*.9,.5),wall,mt);s.box(y,-w/2+.05,d/2-.1,h-.2,(.1,d*.9,.5),wall,mt);s.box(y,0,d/2-.05,h-.2,(w,.1,.7),wall,mt)
        if sgn:s.box(y,0,-d/2-.12,h*.76,(w*.9,.08,h*.22),sgn);s.box(y,w*.12,-d/2-.17,h*.84,(w*.5,.03,h*.07),WHITE,ob='fc')
        for u in(-w/2,w/2):s.box(y,u,-d/2-over+.1,-.2,(.07,.07,h-.05),(.40,.38,.35),ob='fc')
    def block(s,x,o,f,w,d,fl,col,mt='flats',turn=0.,fh=3.3,shop=True,band=None,cap=None):   # a house; front towards the road, windows from the texture
        p=x.p+x.l*o+x.t*f;a=x.yaw+turn;l=np.array([math.cos(a),math.sin(a)]);t=np.array([-math.sin(a),math.cos(a)]);z=s.g.J['F'](p)[0];C=[p+l*u*d/2+t*v*w/2 for u,v in((-1,-1),(1,-1),(1,1),(-1,1))];H=fl*fh
        for i in range(4):
            A,B=C[i],C[(i+1)%4];L=math.dist(A,B);n=max(1,round(L/3.2))
            for z0,z1,m in(((-.6,3.6,'shop'),(3.6,H,mt)) if shop else ((-.6,H,mt),)):
                un=n/4 if m!='shop' else max(1,round(L/4))/4;vh=1 if m=='shop' else (z1-z0)/(4*fh);s.g.get('lw',x.k,m).add([[*A,z+z0],[*B,z+z0],[*B,z+z1],[*A,z+z1]],[[0,1,2],[0,2,3]],[[0,0],[un,0],[un,vh],[0,vh]],col if m!='shop' else (1,1,1))
        y=NSp(p=p,l=l,t=t,z=z,yaw=a,k=x.k);s.box(y,0,0,H-.05,(d+.3,w+.3,.8),cap or col,'slab')
        if band:
            for k in range(1,fl+1):s.box(y,0,0,k*fh-.35,(d+1.5,w+1.5,.18),band,'slab');s.box(y,-d/2-.7,0,k*fh-.2,(.12,w+1.5,.95),band,'slab')
        return y,H
    # ---------- along two roads at once, lettering, free ground
    def num(s,e,k):q=s[e];u=q.u;return 1+(k-u[0])/(u[1]-u[0])
    def between(s,e1,a,b,o1,e2,o2,h,mt='dust',c=MUD,ob='rpj',wide=14.,out=None):   # the strip from one road to the next one beside it: median, divider
        c=PC(c) if mt=='dust' else c;q=s[e1];r=s[e2];F=s.g.J['F'];k=q.walk(a,b,4.);A=[];B=[];U=[]
        for v in k:x=q.at(0,o1,k=v);d,j=r.P.K.query(x.p);y=r.P.X[j]+r.P.L[j]*(r.dr*o2);A.append(x.p);B.append(y);U.append(x.k)
        A,B=np.array(A),np.array(B);zA,zB=F(A)+h,F(B)+h
        if ob:
            for i in range(len(A)-1):
                if max(math.dist(A[i],B[i]),math.dist(A[i+1],B[i+1]))>wide:continue
                V=np.array([[*A[i],zA[i]],[*A[i+1],zA[i+1]],[*B[i+1],zB[i+1]],[*B[i],zB[i]]]);N=np.cross(V[1]-V[0],V[3]-V[0])[2];s.g.get(ob,U[i],mt).add(V,[[0,1,2],[0,2,3]] if N>0 else [[0,2,1],[0,3,2]],V[:,:2]/4,c)
        return [NSp(p=(a_+b_)/2,w=math.dist(a_,b_),t=s[e1].at(0,0,k=v).t,l=s[e1].at(0,0,k=v).l,yaw=s[e1].at(0,0,k=v).yaw,z=float((m+n)/2),k=u) for a_,b_,m,n,u,v in zip(A,B,zA,zB,U,k)]
    def line(s,Q,z0,z1,mt,ob,c,us=(0,1),vs=2.4):   # upright sheet through a list of places, seen from both sides
        L=0.
        for a,b in zip(Q,Q[1:]):d=math.dist(a.p,b.p);m=s.g.get(ob,a.k,mt);V=[[*a.p,a.z+z0],[*b.p,b.z+z0],[*b.p,b.z+z1],[*a.p,a.z+z1]];U=[[us[0],L/vs],[us[0],(L+d)/vs],[us[1],(L+d)/vs],[us[1],L/vs]];L+=d;(m.add if mt in('fence','mesh','steel','wash','slab') else lambda *a:two(m,*a))(V,[[0,1,2],[0,2,3]],U,c)
    def rail(s,Q,h,th,c,ob='fc',mt='plain'):   # bar through a list of places
        for a,b in zip(Q,Q[1:]):s.g.beam(s.g.get(ob,a.k,mt),[*a.p,a.z+h],[*b.p,b.z+h],th,th,c)
    def words(s,x,o,f,z,w,id_,turn=0.,ob='bb'):
        import places;i,px=places.NAMES[id_];n=len(places.NAMES);h=w*96/(px+20);u=(1024-px-20)/2048;s.board(x,o,f,z,w,h,'names',(1,1,1),(u,1-(i+.99)/n,1-u,1-(i+.01)/n),turn=turn,ob=ob)
    def free(s,p,r,deck=1.5):   # no road, water or ramp within r metres
        p=np.atleast_2d(p);g=s.g;ok=np.ones(len(p),bool)
        for k,P in g.J.items():
            if hasattr(P,'K'):ok&=P.K.query(p)[0]>P.w+r
        i,of,_=g.lat(p);ok&=np.abs(of)>g.pick(g.ED,i,of)+deck;ok&=~(g.pick(g.SV,i,of)&(np.abs(np.abs(of)-g.pick(g.SO,i,of))<g.SW+min(r,1.6)+.6));return ok&~shapely.contains_xy(s.keep,*p.T)
    def house(s,x,o,f,w,d,fl,col,turn=0.,fh=3.3,shop=True,band=None,win=(1.5,1.35),sill=WHITE,glass=(.10,.12,.15),gap=3.,z0=0.):
        p=x.p+x.l*o+x.t*f;a=x.yaw+turn;l=np.array([math.cos(a),math.sin(a)]);t=np.array([-math.sin(a),math.cos(a)]);z=s.g.J['F'](p)[0]+z0;H=fl*fh;y=NSp(p=p,l=l,t=t,z=z,yaw=a,k=x.k);C=[p+l*u*d/2+t*v*w/2 for u,v in((-1,-1),(1,-1),(1,1),(-1,1))];s.g.boxm(s.g.get('lw',x.k,'wash'),[*p,z+H/2-.3],(d,w,H+.6),a,col);s.g.boxm(s.g.get('lw',x.k,'slab'),[*p,z+H+.2],(d+.3,w+.3,.5),a,tuple(.95*np.array(col)))
        for i in range(4):
            A,B=C[i],C[(i+1)%4];L=math.dist(A,B);n=(B-A)/L;q=np.array([n[1],-n[0]]);m=max(1,int(L/gap));yaw=math.atan2(n[1],n[0])
            if shop:s.g.get('lw',x.k,'shop').add([[*(A+q*.06),z-.2],[*(B+q*.06),z-.2],[*(B+q*.06),z+3.],[*(A+q*.06),z+3.]],[[0,1,2],[0,2,3]],[[0,0],[max(1,round(L/4))/4,0],[max(1,round(L/4))/4,1],[0,1]])
            for k in range(1 if shop else 0,fl):
                for j in range(m):
                    c=A+n*L*(j+.5)/m;h=z+k*fh+1.;P=lambda u0,u1,v0,v1,e:[[*(c+n*u0+q*e),h+v0],[*(c+n*u1+q*e),h+v0],[*(c+n*u1+q*e),h+v1],[*(c+n*u0+q*e),h+v1]];W,G=win;m_=s.g.get('bb',x.k,'plain');m_.add(P(-W/2-.1,W/2+.1,-.1,G+.1,.03),[[0,1,2],[0,2,3]],None,sill);m_.add(P(-W/2,W/2,0,G,.045),[[0,1,2],[0,2,3]],None,glass);m_.add(P(-.03,.03,0,G,.055),[[0,1,2],[0,2,3]],None,sill)
                    s.g.boxm(m_,[*(c+q*.22),h+G+.2],(W+.5,.45,.08),yaw,sill)
                if band:s.g.boxm(s.g.get('lw',x.k,'wash'),[*((A+B)/2+q*.6),z+k*fh],(L+1.2,1.2,.2),yaw,band);s.g.boxm(s.g.get('lw',x.k,'wash'),[*((A+B)/2+q*1.15),z+k*fh+.5],(L+1.2,.12,1.),yaw,band)
        return y,H
    def courses(s,P,sd,m,c=(.40,.36,.29),rows=7):   # joints between the stones of a pitched bank
        o0,z0,o1,z1,ok=P.bank[sd];r=np.random.default_rng(8)
        for j in range(1,rows):
            f=j/rows;o=o0+(o1-o0)*f;z=z0+(z1-z0)*f+.07;w=.06;a,b=(o+w,o) if sd>0 else (-o,-o-w);s.g.rib(P,'rpk','wash',a,z,b,z,m&ok,(0,1),4.,c,1)
        for i in np.flatnonzero(m&ok)[:-1]:
            for j in range(rows):
                for e in(.25,.75):
                    u=min(.98,max(.02,e+r.normal(0,.12)));g_=lambda A:A[i]*(1-u)+A[i+1]*u;f0,f1=j/rows,(j+1)/rows;X=g_(P.X);L=P.L[i]*sd;oo,oe=o0,g_(o1);za,zb=g_(z0),g_(z1);V=[[*(X+L*(oo+(oe-oo)*f)+P.T[i]*h),za+(zb-za)*f+.075] for f in(f0,f1) for h in(-.04,.04)];s.g.get('rpk',P.sec[i],'wash').add(V,[[0,1,3],[0,3,2]],None,c)
