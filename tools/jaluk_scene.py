"""Everything that stands, lies or is parked at the Jalukbari interchange, road by road, as the survey photos show it.
Places: (road, photo number, metres to the left of the direction the photos were taken in); HE/HW: the edge of the highway's deck at a
station, GE/GW: the ground beside it.  Tools in jaluk_kit.py, roads and heights in jalukbari.py."""
import json,os,math,numpy as np,shapely
from types import SimpleNamespace as NSp
import nh27 as NH,adabari
from jaluk_kit import CREAM,OCHRE,WHITE,BLACK,RUST,MUD,PC,two
TEAL=(.16,.52,.50);BROWN=(.50,.34,.22);RED=(.66,.17,.13);PI=math.pi
def build(g,K):
    from jalukbari import PLOTS,LAKES
    R7=g.J['R07'];R6=g.J['R06'];K.keep=shapely.union_all([shapely.Polygon(q).buffer(1.) for q in PLOTS]+[shapely.Polygon(q).buffer(-1) for q,_ in LAKES.values()]+[shapely.Polygon(b['c']).buffer(1.5) for b in g.P_['blds'] if -5750<np.mean(b['c'],0)[0]<-4800])
    for f in(paint,edges,deck,junction,rail,memorial,park,houses,east,west,signs,rubbish,traffic,people,green,adabari.build):f(g,K)
# ---------- white lines
def paint(g,K):
    J=g.J;W=(.80,.80,.76)
    for k,P in J.items():
        if not hasattr(P,'K'):continue
        up=P.v>.06;F=J['F'];lift=.088
        for sd in(1,-1):
            e_=.42*((P.X[:,0]>adabari.X0-4)&(sd<0)) if k in('R06','R07') else 0.;a,b=sd*(P.w-.30-e_),sd*(P.w-.42-e_);a,b=(a,b) if np.mean(a)>np.mean(b) else (b,a);X=lambda o:P.X+P.L*np.reshape(np.broadcast_to(o,(P.n,)),(-1,1));za,zb=(np.where(up,P.z+.02,F(X(o))+lift) for o in(a,b));m=~P.on&(P.K.query(P.X)[0]<1)
            for q,Q in J.items():   # not across another road
                if Q is not P and hasattr(Q,'K'):d,n=Q.K.query(X(a));m&=(d>Q.w+.3)|(np.abs(Q.z[n]-P.z)>2)
            if k not in('RAT','R17') or sd>0:g.rib(P,'dkp','plain',a,za,b,zb,m,(0,1),4.,W,1)
        if k in('R06','R07','R09','R17','RAT','R16','R05','R03','R04'):
            for s0 in np.arange(22. if k=='R17' else 4.,P.s[-1]-5,9.):
                i=int(np.searchsorted(P.s,s0))
                if (up[min(i,P.n-1)] or P.on[min(i,P.n-1)]) and k!='R04' or P.on[min(i+4,P.n-1)]:continue
                V=[]
                for s_ in(s0,s0+3.):c=np.array([np.interp(s_,P.s,P.X[:,q]) for q in(0,1)]);V+=[c+P.L[i]*.06,c-P.L[i]*.06]
                V=np.array(V);h=np.interp(np.repeat([s0,s0+3.],2),P.s,P.z)+.02 if up[min(i,P.n-1)] else F(V)+lift;g.get('dkp',P.sec[i],'plain').add(np.c_[V,h],[[0,1,3],[0,3,2]],None,W)
# ---------- railings, medians, fences
def edges(g,K):
    for a,b,o in((2.5,3.6,3.6),(7.7,10.6,3.6),(2.6,3.7,-3.6),(7.5,10.6,-3.6)):K.pipe('03',a,b,o)
    for a,b,o in((.5,2.5,6.7),(3.6,7.7,3.75),(1.6,2.6,-3.75),(3.7,7.5,-3.75)):K.wbeam('03',a,b,o)
    for o in(3.7,-3.7):K.pipe('05',-.6,2.7 if o>0 else 3.,o)
    [g.prop('shrub',x.p,x.z-.15,i*1.9,1.15+.2*(i%3),.85+.12*(i%4),x.k) for i,x in enumerate(K['05'].at(0,4.35+.25*(i%2),k=k) for i,k in enumerate(K['05'].walk(2.7,5.7,.8)))];K.kerb('05',2.7,5.7,3.75);K.wbeam('05',3.,7.2,-3.8);K.chain('05',5.7,7.2,4.7,0,1.7);K.kerb('05',5.7,7.2,4.)
    q=K['08'];n0=1+(K['18'].k_(1.6)-q.u[0])/(q.u[1]-q.u[0])
    for o in(4.05,-4.05):K.pipe('08',n0,10.4,o)
    K.pipe('10',1,4.2,3.7);K.pipe('10',1,4.2,-3.7);K.pipe('15',3.7,6,-3.7);n1=1+(K['15'].k_(6)-K['10'].u[0])/(K['10'].u[1]-K['10'].u[0]);K.pipe('10',n1,1,-3.7);K.pipe('10',n1,1,3.7)
    K.chain('15',.8,6.,3.7,.86,2.3);K.wbeam('15',.8,3.7,-3.85,(.52,.43,.36),.16)
    # road 09
    K.kerb('09',4.2,15.3,4.);K.kerb('09',1,15.4,-4.);K.flat('09',5.,11.9,4.15,5.5,.10,'dust',(.72,.64,.52));K.compound('09',1.,5.4,-6.4,'ochre');K.iron('09',11.7,15.4,-5.3,1.5);K.jersey('09',9.5,10.7,-4.5,False)
    q=K['09'];R=K['15'].P;d,j=R.K.query(q.P.X);lim=d-4.2;up=R.z[j]-q.z;c=PC((.66,.58,.48))   # garden steps, only as far as the guard rail of ramp 15 and no higher than that ramp
    for i in range(4):
        o,h=5.+1.35*i,np.minimum(.75+.55*i,up);m=q.rng(9.6,11.4)&(lim>o+.1)&(h>.3+.55*i);x,y=q.c-o*q.dr,q.c-np.minimum(o+1.5,lim)*q.dr;x,y=(x,y) if q.dr>0 else (y,x);g.rib(q.P,'rpj','dust',x,q.z+h,y,q.z+h,m,(0,1),4.,c,1);K.sheet('09',9.6,11.4,-o,q.z+.15+.55*i,q.z+h+.01,1,'slab',(.62,.54,.44),m=m)
    for k in K['09'].walk(5.5,15.,13.):x=K['09'].at(0,4.9,k=k);bollard(g,K,x)
    # raised strip with waiting people between 08 and 09
    Q=K.between('08',10.5,15.1,-3.9,'09',3.95,.20,'dust',(.80,.72,.60),wide=12.);K.kerb('08',10.5,15.1,-4.)
    # median of the trunk road: earth, kerbs, and what stands on it
    M=K.between('13',.8,13.5,-4.55,'07',-4.55,.19,'dust',(.60,.50,.40),wide=24.);K.kerb('13',.8,13.5,-4.5);K.kerb('14',2.,8.6,-4.5);sec(K,M,0,len(M),lambda q:iron(g,K,q))
    K.kerb('07',-5.,.3,-4.5);M6=[x for a,b in((-6.,4.15),(5.35,10.4)) for x in K.between('06',a,b,-4.5,'07',-4.5,.19,'dust',(.56,.45,.34),wide=9.)];K.kerb('06',-6.,4.15,-4.45);K.kerb('06',5.35,7.6,-4.45);K.kerb('06',9.4,11.,-4.45);K.kerb('07',5.2,8.7,-4.45);K.kerb('07',9.85,18.,-4.45)   # the gap: here the way from AT Road turns up to the bridge
    K.iron('07',.9,3.9,-5.2);K.jersey('06',7.6,9.4,-4.5,False);K.jersey('07',3.9,5.2,-4.5,False)
    k=int(len(M6)*.63)
    for a,b in((a,b) for a,b in zip(M6[:k],M6[1:k]) if math.dist(a.p,b.p)<8):   # white rails on crooked posts on both sides
        for e in(.62,-.62):
            p=[NSp(p=x.p+x.l*e*min(1.,x.w/1.6),z=x.z,k=x.k) for x in(a,b)];K.rail(p,.80,.055,(.90,.89,.84));K.rail(p,.45,.05,(.88,.87,.82));g.boxm(g.get('fc',p[0].k,'plain'),[*p[0].p,p[0].z+.45],(.08,.08,.95),a.yaw,(.86,.85,.80))
    for i,x in enumerate(M6):
        if i%2==0 and i<k+2:g.prop('tree4',x.p,x.z-.1,i*1.7,.62+.1*(i%3),.66+.12*(i%4),x.k)
        elif i>=k+6:g.prop('shrub',x.p,x.z,i*2.1,1.5,2.,x.k)
        if i%9==4:g.prop('lamp',x.p,x.z,x.yaw,k=x.k)
    for i,x in enumerate(M):
        if x.w>2.4 or True:
            j,of,_=g.lat(x.p);low=abs(of[0])<g.pick(g.ED,j,of)[0]+3.   # below the flyover
            if i%8==4 and not low:g.prop('lamp',x.p,x.z,x.yaw,k=x.k)
            if low:continue
            if i<30 and i%2==0:g.prop(('tree2','tree4','shrub')[(i//2)%3],x.p+x.l*.7,x.z-.1,i*1.3,.5 if (i//2)%3==0 else .7,.55,x.k)
    K.J=NSp(M=M,M6=M6);g.J['med']=np.array([(*x.p,max(x.w/2+.6,2.3)) for x in [*Q,*M,*M6]])   # raised strips between the lanes: lamps and trees may stand there
    # left sides
    K.iron('13',-.6,3.6,8.1,1.5);K.kerb('13',-.6,3.6,7.8);K.wbeam('06',-3.,4.3,7.3);K.wbeam('06',5.3,7.4,7.3);K.jersey('06',7.5,8.6,4.9);K.kerb('06',9.4,11.2,4.7)
    K.wbeam('07',5.5,16.,8.6,(.20,.21,.21));K.kerb('07',4.,8.6,8.35);K.iron('07',.4,1.42,13.5,1.7,False);K.iron('07',2.12,3.9,13.5,1.7,False)   # open where the road to the west leaves
    [(K.kerb('14',a,b,7.7),K.iron('14',a,b,8.1,1.25,False)) for a,b in((3.,6.2),)];K.compound('14',3.2,6.4,11.,'pink')   # from the corner of road 17 on
    K.iron('14',8.7,9.9,9.6,1.5);K.iron('07',-2.5,.3,9.6,1.5)
    P=g.J['R08'];K.courses(P,-1,(P.v>.5)&(P.s>K['08'].k_(3.2)))
    # road 17 and road 16
    K.kerb('17',1.5,4.6,-3.6);K.compound('17',2.,4.4,-4.9,'pink');K.compound('16',1.5,4.75,5.3,'pink');K.kerb('17',2.4,4.,3.6);mouth(g,K)
    K.bar('GE',8.08,9.3,1.5,-.1,.75,.2,'slab',(.90,.89,.85));K.pales('GE',8.08,9.3,1.5,.75,2.,.30,BLACK,.03,(.1,.85),3.)
    # 08 from where it is at ground level
    K.iron('08',9.4,13.2,7.5,1.6,False);K.kerb('08',10.4,15.3,7.1);K.iron('08',13.3,15.3,9.,1.7,False)
def bollard(g,K,x):
    for i in range(5):g.boxm(g.get('fc',x.k,'plain'),[*x.p,x.z+.12+.22*i],(.11,.11,.22),x.yaw,(WHITE,BLACK)[i%2])
def sec(K,M,a,b,f):f(M[a:b])
def iron(g,K,Q):   # black fence with gold squares down the middle of the median
    P=[NSp(p=x.p-x.l*min(.5,x.w*.2),z=x.z,k=x.k) for x in Q];run=[[]]
    for a,b,w in zip(P,P[1:],Q):
        if w.w<22:run[-1]+=[a,b] if not run[-1] else [b]
        elif run[-1]:run.append([])
    for L in run:
        if len(L)<2:continue
        K.line(L,.10,1.3,'fence','fw',BLACK,(0,1));K.line(L[::-1],.10,1.3,'fence','fw',BLACK,(0,1));K.rail(L,1.32,.05,BLACK)
        for i,(a,b) in enumerate(zip(L,L[1:])):
            y=math.atan2(*(b.p-a.p)[::-1])-PI/2;g.boxm(g.get('fc',a.k,'plain'),[*a.p,a.z+.7],(.09,.09,1.45),y,BLACK)
            for u in(.22,.72):
                for h in(.52,.82):g.boxm(g.get('fc',a.k,'plain'),[*(a.p*(1-u)+b.p*u),a.z+h],(.06,.22,.22),y,(.62,.48,.16))
# ---------- the painted edges and walls of the flyover
def deck(g,K):
    H,sta,dz,hz,ED=g.H,g.sta,g.dz,g.hz,g.ED;gap=g.J['gap']
    def skin(e,a,b,deep,c,mt='wash',o=.70):   # outside of the parapet and what is below it: 'wall' down to the ground, or just the edge of the deck
        q=K[e];sd=q.dr;m=q.rng(a,b);m=(m|np.r_[False,m[:-1]])&~gap[sd];z1=dz[sd]+.93;z0=hz-.45 if deep=='wall' else dz[sd]-deep;K.sheet(e,a,b,o,z0,z1,0 if mt=='plain' else 1,mt,c,'rpd',3.,m);x,y=q.c+sd*.43,q.c+sd*o;za=dz[sd]+.90,z1
        g.rib(H,'rpd','slab',*((y,z1,x,za[0]) if sd>0 else (x,za[0],y,z1)),m,(0,1),4.,tuple(.9*np.array(c)),1);return K.wallmap(e,a,b,o,z0*np.ones(H.n),z1,1)
    C2=(.90,.84,.66)
    W=skin('HE',-1.,1.34,'wall',C2);spots(g,K,W,11);W=skin('HE',1.34,3.3,'wall',(.74,.66,.47));K.stones(W,(.93,.86,.64));band(g,K,'HE',1.34,3.3)
    W=skin('HW',.98,3.3,'wall',(.66,.60,.48));K.stones(W,(.88,.83,.68));band(g,K,'HW',.98,3.3)
    skin('HE',3.3,5.3,1.55,C2);skin('HW',3.3,5.45,1.55,C2)
    for e,a,b in(('HE',5.3,7.1),('HE',7.88,8.06),('HW',5.45,6.85),('HW',7.62,8.05)):W=skin(e,a,b,1.55,TEAL);K.swirls(W,2.4,int(a*10))
    for e,a,b in(('HE',7.1,7.88),('HW',6.85,7.62)):   # the steel span: brown, with the road builders' motto
        W=skin(e,a,b,2.1,BROWN,'plain',.74);m=(a+b)/2;x=K[e].at(m,.78);x.z=float(np.interp(m,sta,dz[K[e].dr]));K.words(x,0,0,-1.45,13.,'nhai',turn=-PI/2)
        for d in np.arange(-.34,.36,.055):
            y=K[e].at(m+d,.77);g.boxm(g.get('bb',y.k,'plain'),[*y.p,float(np.interp(m+d,sta,dz[K[e].dr]))-1.2],(.10,.10,1.7),y.yaw,(.43,.29,.19)) if abs(d)>.15 else None
    # blue-grey steel girders below it
    for o in np.arange(-11.,11.1,2.75):g.rib(H,'hw','steel',o-.18,dz[1]-2.35,o+.18,dz[1]-2.35,(sta>6.8)&(sta<8.0),(0,1),4.,(.34,.47,.52),1);[g.rib(H,'hw','steel',o+e*.18,dz[1]-(2.35 if e>0 else 1.5),o+e*.18,dz[1]-(1.5 if e>0 else 2.35),(sta>6.8)&(sta<8.0),(0,1),4.,(.34,.47,.52),1) for e in(1,-1)]
    for a in np.arange(6.84,8.,.11):
        i=int(np.searchsorted(sta,a));g.boxm(g.get('hw',i//g.CH,'steel'),[*H.X[i],dz[1][i]-2.05],(23.,.16,.5),g.yawT[i],(.30,.42,.47))
    # walls of the ramp towards 18: rainbow on the side of road 16, black and white towards the highway
    W=skin('HE',8.06,9.14,'wall',(.92,.86,.66));K.stripes(W,1.75,1.5,.9,0)
    skin('HE',10.,13.2,'wall',C2);W=K.wallmap('HE',10.,13.2,.70,hz-.4,dz[1]+.93,1);spots(g,K,W,5)
    for i,k in enumerate(K['GE'].walk(10.1,12.6,1.9)):   # black patches along its foot
        if i%2:x=K['GE'].at(0,.74,k=k);g.boxm(g.get('rpd',x.k,'plain'),[*x.p,x.z+.5],(.03,1.3,.9),x.yaw,BLACK)
    for i,(u,c) in enumerate(((11.,RED),(11.35,(.85,.45,.2)),(11.5,(.88,.86,.80)),(12.1,(.2,.45,.6)))):x=K['GE'].at(u,.74);g.boxm(g.get('rpd',x.k,'plain'),[*x.p,x.z+1.7],(.03,2.2,1.5),x.yaw,c);g.boxm(g.get('rpd',x.k,'plain'),[*x.p,x.z+1.7],(.04,1.2,.7),x.yaw,WHITE)
    P=g.J['R08'];w=P.w+.64;a,b=K['18'].k_(-.5),K['18'].k_(3.25);z0,z1=P.F-.5,P.z+.95;m=(P.s>=a)&(P.s<=b)&~P.ins[1];K.sheet('18',-.5,3.3,w,z0,z1,1,'wash',(.92,.86,.66),'rpd',3.,m);W=K.wallmap('18',1.,3.25,w,z0,z1,1,m);K.stripes(W,1.75,1.5,1.,1)
    j,of,_=g.lat(P.X-P.L*w);m=(P.s>=a)&(P.s<=b)&(np.abs(of)>g.pick(g.ED,j,of)-.1);K.sheet('18',-.5,3.3,-w,z0,z1,-1,'wash',(.90,.90,.87),'rpd',3.,m);W=K.wallmap('18',1.,3.25,-w,z0,z1,-1,m);u=.3
    while u<W.L-1:
        k=W.K(u);n=W.n(u)
        if W.M(u) and W.M(u+.75):K.fan([W.f(u,-.0,.01),W.f(u+.75,0,.01),W.f(u+.75,W.H(u),.01),W.f(u,W.H(u),.01)],BLACK,k,n,'plain')
        u+=1.5
    # the big mural: outer side of 15, seen from 09
    P=g.J['R15'];w=P.w+.66;a,b=K['15'].k_(3.3),K['10'].k_(2.45);z0,z1=P.F-.5,P.z+.95;m=(P.s>=a)&(P.s<=b)&(P.v>.25);K.sheet('15',3.2,6,-w,z0,z1,-1,'wash',(.90,.86,.78),'rpd',3.,m);n1=1+(K['10'].k_(2.45)-K['15'].u[0])/(K['15'].u[1]-K['15'].u[0])
    W=K.wallmap('15',3.5,6,-w,z0,z1,-1);W.L=b-K['15'].k_(3.5);K.mural(W)
    # brown wall with picture panels, seen from 10
    W=skin('HW',8.05,8.33,'wall',(.50,.38,.30))
    for u in(3.,6.4,9.8):
        k=W.K(u);n=W.n(u);K.fan([W.f(u-1.3,2.,.02),W.f(u+1.3,2.,.02),W.f(u+1.3,4.2,.02),W.f(u-1.3,4.2,.02)],(.90,.90,.86),k,n,'plain')
        for a,c in((-.9,(.62,.22,.20)),(-.2,(.25,.42,.55)),(.5,(.80,.62,.30))):K.fan([W.f(u+a,2.5,.03),W.f(u+a+.5,2.5,.03),W.f(u+a+.5,3.9,.03),W.f(u+a,3.9,.03)],c,k,n,'plain')
def band(g,K,e,a,b):   # ochre ledge above the stones
    q=K[e];sd=q.dr;z=g.dz[sd];K.sheet(e,a,b,.86,z-.55,z-.20,1,'wash',OCHRE,'rpd',3.,q.rng(a,b)&~g.J['gap'][sd]);x,y=q.c+sd*.70,q.c+sd*.86;m=q.rng(a,b)&~g.J['gap'][sd]
    for h,f in((-.20,1),(-.55,-1)):A,B=(y,x) if (sd>0)==(f>0) else (x,y);g.rib(g.H,'rpd','slab',A,z+h,B,z+h,m,(0,1),4.,OCHRE,1)
def spots(g,K,W,seed):   # stains, weep holes, seams on a plain wall
    r=np.random.default_rng(seed)
    for u in np.arange(1.,W.L-2,2.7):
        k=W.K(u);n=W.n(u);d=r.uniform(1.6,2.6)
        if W.H(u)<d+.4:continue
        K.fan([W.f(u+.09*math.cos(t),d+.09*math.sin(t),.012) for t in np.linspace(0,math.tau,8)[:-1]],(.10,.09,.08),k,n,'plain')
        if r.random()<.6:l=r.uniform(.5,1.6);w=r.uniform(.08,.3);K.fan([W.f(u-w,d+.05,.008),W.f(u+w,d+.05,.008),W.f(u+w*.5,d+l,.008),W.f(u-w*.5,d+l,.008)],(.62,.56,.42),k,n)
        if r.random()<.5:w=r.uniform(.5,1.3);K.fan([W.f(u-w,W.H(u)+.1,.01),W.f(u+w,W.H(u)+.1,.01),W.f(u+w*.7,W.H(u)-r.uniform(.7,1.3),.01),W.f(u-w*.7,W.H(u)-r.uniform(.6,1.1),.01)],(.58,.52,.40),k,n)
    for u in np.arange(6.,W.L-2,12.):k=W.K(u);n=W.n(u);K.fan([W.f(u,0,.012),W.f(u+.05,0,.012),W.f(u+.05,W.H(u),.012),W.f(u,W.H(u),.012)],(.30,.27,.22),k,n)
# ---------- where the trunk road passes below the flyover
def junction(g,K):
    H,sta,dz,hz=g.H,g.sta,g.dz,g.hz;R6,R7=g.J['R06'],g.J['R07']
    def wall(P,side,d,id_=None):   # long pier beside the road, painted
        i,of,_=g.lat(P.X);m=np.flatnonzero((np.abs(of)<g.pick(g.ED,i,of)-.3)&(np.abs(sta[i]-7.4)<1.2));j_=int(i[m[len(m)//2]]);hT=H.T[j_];sl=side*(P.w+d)/float(hT@P.L[m[len(m)//2]]);a,b=(P.X[m[q]]+hT*sl for q in(0,-1));t=(b-a)/math.dist(a,b);c=(a+b)/2;L=math.dist(a,b);yaw=math.atan2(t[1],t[0])-PI/2;j=int(g.KT.query(c)[1]);k=j//g.CH
        if sta[j]>7.9:return
        z0=float(g.J['F'](c)[0])-.3;z1=float(dz[1][j])-2.3;h=z1-z0;g.boxm(g.get('hw',k,'slab'),[*c,z0+h/2],(1.5,L,h),yaw,(.63,.58,.50));g.boxm(g.get('hw',k,'slab'),[*c,z1-.35],(2.4,L+1.,.9),yaw,(.76,.74,.68));x=NSp(p=c,l=np.array([-t[1],t[0]])*side,t=t*side,z=z0+.3,yaw=yaw,k=k)
        for e in(1,-1):
            n=np.array([-t[1],t[0]])*e;B=lambda u,v,l,q,col,up=.01:K.fan([[*(c+t*(u+s_*l/2)+n*(.755+up)),z0+.3+v+w_*q] for s_,w_ in((-1,0),(1,0),(1,1),(-1,1))],col,k,n,'plain','hwq');B(0,0,L,2.7,RED,0);B(0,0,L,.55,(.33,.20,.17),.004)
            r=np.random.default_rng(3)
            for u in np.arange(-L/2+2,L/2-2,2.3):B(u,r.uniform(.7,1.1),r.uniform(1.,1.9),r.uniform(.6,1.1),[(.90,.88,.82),(.86,.66,.30),(.30,.48,.62),(.82,.80,.74),(.24,.20,.18)][r.integers(5)],.02)
            y=NSp(p=c+n*.80,l=-t*e,t=n,z=z0,yaw=math.atan2(n[1],n[0])+PI/2,k=k);K.words(y,0,0,2.1,6.5,'guwahati')
    wall(R6,1,9.3);wall(R7,1,7.)
    x=K['14'].at(7.9,11.5);
    # crossings, mud and sand below the deck
    for s,n,o,a,b in(('13',7,9,9,14),('13',8,10,8,12),('14',7.6,10,9,16),('13',6.2,11,7,10),('14',8.1,12,8,10)):K.spot(K[s].at(n,o),0,0,a,b,'dust',(.55,.49,.42),.064,ob='dkm')
    # billboards on single posts in the median, boards at the corners
    M=K.J.M;f=lambda p:min(M,key=lambda q:math.dist(q.p,p))
    for p,w,h,zb,mt,t in(((-5322,3037),8.4,5.25,10.,'rhino/net',0),((-5252,3038),7.2,4.8,7.,'legend',0),((-5218,3039),8,5.,8.6,'momo/matri',0),((-5133,3045),8,5.,13.2,'school/khorisa',0),((-5097,3050),7.5,5.,9.,'legend',0),((-5040,3056),7.2,4.5,8.,'astro/paan',0)):q=f(p);K.mono(q,0,0,zb,w,h,mt.split('/')[0],mt.split('/')[-1],t)
    q=f((-5275,3038));[K.box(q,o,0,8.6+h,(7.,.10,.10) if o==0 else (.1,.1,4.4),(.10,.10,.10),ob='bb') for o,h in((0,0),(0,4.3),(3.45,0),(-3.45,0))];K.board(q,0,-.07,8.66,6.9,4.3,'boat',back=('silk',(1,1,1)));K.LM.cone(g.get('lm',q.k,'plain'),q.p,[(.28,q.z-.2),(.24,q.z+8.6)],(.4,.42,.43),10)
    y=K['13'].at(5.2,18.);board(g,K,y,8.,5.,3.6,'tea',.0);y=K['13'].at(6.3,16.5);board(g,K,y,6.9,4.6,3.9,'legend',0.);
    K.hut(K['14'].at(4.,10.2),0,0,8.,2.2,3.,(.14,.14,.15),(.12,.12,.13),None,0.,None,over=1.2)
    # bamboo lying and standing on the median
    for p in((-5283,3038),(-5290,3037),(-5168,3040)):
        q=f(p);r=np.random.default_rng(int(-p[0]))
        for i in range(26):a=r.normal(0,.35);o=r.uniform(-1.3,1.3);u=np.array([-math.sin(q.yaw+a),math.cos(q.yaw+a)]);c=q.p+q.l*o+q.t*r.uniform(-1.5,1.5);l=r.uniform(2.,3.2);h=r.uniform(.05,.55);g.beam(g.get('fc',q.k,'plain'),[*(c-u*l),q.z+h],[*(c+u*l),q.z+h+r.uniform(-.05,.35)],.07,.07,(.66,.54,.34))
def board(g,K,x,w,h,zb,c,turn):   # large hoarding on a frame of pipes: an ad, or plain with c a colour
    for o in(-w*.42,0,w*.42):K.box(x,o,.25,-.2,(.16,.16,zb+h+.2),(.32,.33,.34));K.box(x,o,1.8,-.2,(.12,.12,zb),(.32,.33,.34))
    if isinstance(c,str):K.box(x,0,.12,zb,(w,.12,h),(.25,.25,.26));K.board(x,0,.05,zb,w,h,c);return
    K.box(x,0,.12,zb,(w,.12,h),tuple(.6*np.array(c)));K.board(x,0,.05,zb,w,h,'plain',c);r=np.random.default_rng(int(w*h*10)+int(abs(x.p[0])))
    for i in range(7):
        a=r.uniform(-.44,.1)*w;l=r.uniform(.12,.4)*w;v=(.1+.12*i)*h;K.shape(x,0,-.0,zb,[(a,v),(min(a+l,w*.46),v),(min(a+l,w*.46),v+.07*h),(a,v+.07*h)],(.92,.92,.90) if i%3 else (.95,.78,.20),0,.02)
# ---------- the railway: embankment (landmarks.py), underpass with four openings
def rail(g,K):   # the bridge under the two tracks: a slanted block with four openings, an ad across each face, posters all over the walls
    J=g.J['rail'];C,t,n,z0,top=J.C,J.t,J.n,J.z,J.top;k=int(g.KT.query(C)[1])//g.CH;yaw=math.atan2(t[1],t[0])-PI/2;x=NSp(p=C,l=n,t=t,z=z0,yaw=yaw,k=k);CON=(.68,.63,.54);o6,o7=J.o6,J.o7;e1,e2=o6+4.9,o7-4.9;mid=(o6+o7)/2;L=J.hl*2;hs=4.75;B=lambda o,f,z,s,c,mt='slab',ob='lm':K.box(x,o,f+J.m(o),z,s,c,mt,ob)
    for o,w in((e1+.5,1.),(o6,.55),(mid,.9),(o7,.55),(e2-.5,1.)):B(o,0,-.5,(w,L,hs+.5),CON);B(o,0,-.5,(w+.03,L+.03,1.3),(.50,.44,.37))
    V=np.array([[*J.at(u,J.m(u)+e*(J.hl-.1)),z0+h] for h in(hs,top-.45) for u,e in((e2-1.,-1),(e2-1.,1),(e1+1.,1),(e1+1.,-1))]);F=[[0,1,2],[0,2,3],[4,6,5],[4,7,6]]+[f for i in range(4) for f in([i,i+4,(i+1)%4],[(i+1)%4,i+4,(i+1)%4+4])];two(g.get('lm',k,'slab'),V,F,None,CON)
    for o in(e1,o6+.27,o6-.27,mid+.45,mid-.45,o7+.27,o7-.27,e2):   # haunches: the openings look arched
        s=1 if o in(o6+.27,mid+.45,o7+.27,e2) else -1;V=[]
        for f in(-1,1):V+=[[*J.at(o,J.m(o)+f*J.hl),z0+hs-.9],[*J.at(o+s*1.1,J.m(o+s*1.1)+f*J.hl),z0+hs+.01],[*J.at(o,J.m(o)+f*J.hl),z0+hs+.01]]
        g.get('lm',k,'slab').add(V,[[0,1,2],[3,5,4],[0,4,1],[0,3,4],[0,1,4],[0,4,3]],None,tuple(.94*np.array(CON)))
    w=(e1-e2+2.)/J.cos;rd=lambda p,d,h=0.:NSp(p=p,t=d,l=np.array([-d[1],d[0]]),z=z0+h,yaw=math.atan2(d[1],d[0])-PI/2,k=k)   # d: the way the reader looks
    for e,ad in((-1,'coaching'),(1,'chips')):
        y=rd(J.at(mid,J.m(mid)+e*(J.hl-.15)),-e*J.q);K.box(y,0,0,top-.5,(w,.32,1.5),(.60,.56,.48),'slab');fw,fh=19.4,1.94
        K.box(y,0,-.30,hs+.06,(fw+.3,.22,fh+.3),(.07,.07,.08),ob='bb');K.board(y,0,-.42,hs+.21,fw,fh,ad)
        for u in np.arange(-8,8.1,4.):K.box(y,u,-.75,hs+.21+fh+.22,(.05,.75,.05),(.12,.12,.13),ob='bb');K.box(y,u,-1.12,hs+.21+fh+.10,(.34,.16,.12),(.16,.16,.17),ob='bb')   # lamps on brackets
    # posters: along a wall from a to b (metres left and forward), rows of them, some torn off, some askew
    r=np.random.default_rng(11);FILM=[q for q in NH.ADS if q.startswith('film')];NOTE=[q for q in NH.ADS if q.startswith('note')]
    def paste(a,b,see,rows,kinds,gap=(0.,.5),miss=.15,off=.02,end=None):   # see: where the wall is seen from; end: height of the top of the wall at b
        A,E=J.at(*a),J.at(*b);d=(E-A)/math.dist(A,E);N=np.array([-d[1],d[0]]);N=N if N@(J.at(*see)-A)>0 else -N;R=np.array([-N[1],N[0]]);l=math.dist(A,E)
        for z,h in rows:
            s=r.uniform(.2,.9)
            while s<l-.6:
                nm=kinds[r.integers(len(kinds))];mt,uv=NH.ad(nm);hh=h*r.uniform(.92,1.06);ww=hh*NH.ADS[nm][5]
                if r.uniform()>miss and s+ww<l-.2 and(end is None or z+hh<top+(end-top)*(s+ww)/l-.1):
                    an=r.normal(0,.035);c_=A+d*(s+ww/2)+N*(off+r.uniform(0,.012));zc=z0+z+hh/2+r.normal(0,.05);co,si=math.cos(an),math.sin(an);V=[[*(c_+R*(u*co-v*si)),zc+u*si+v*co] for u,v in((-ww/2,-hh/2),(ww/2,-hh/2),(ww/2,hh/2),(-ww/2,hh/2))];f_=r.uniform(.78,1.);g.get('bb',k,mt).add(V,[[0,1,2],[0,2,3]],[[uv[0],uv[1]],[uv[2],uv[1]],[uv[2],uv[3]],[uv[0],uv[3]]],(f_,f_*.985,f_*.95))
                s+=ww+r.uniform(*gap)*(4 if r.uniform()<.12 else 1)
    f=lambda u,e:(u,J.m(u)+e*(J.hl-.3))
    for e in(-1,1):   # the slanted wing walls and the walls beside the road
        a,b=J.wing_(e);paste(a,b,(mid,J.m(mid)+e*40),((.5,1.0),(1.45,.95),(2.3,.8)),NOTE+FILM,(0.,.3),.22,.02,1.)
        u=e1+.5 if e<0 else e2-.5;s0=J.m(u)+e*J.hl;paste((u,s0+e*.1),(u,s0+e*8.5),(mid,s0+e*4),((.7,.95),(1.7,.8)),NOTE+FILM,(.1,1.2),.35,.03,1.2)
    for u,s_ in((e1,-1),(e2,1)):paste(f(u,-1),f(u,1),(u+s_*2,J.m(u)),((.95,1.25),(2.25,.85)),FILM,(0.,.12),.12,.02)
    for u,s_ in((mid+.45,1),(mid-.45,-1),(o6+.28,1),(o7-.28,-1)):paste(f(u,-1),f(u,1),(u+s_*2,J.m(u)),((1.,1.1),),FILM+NOTE,(.1,1.5),.45,.02)
    for u in(o6,mid,o7):   # one above the other on the fronts of the piers
        for e in(-1,1):
            w_=.5 if u!=mid else .8;s0=J.m(u)+e*J.hl
            for z in(.9,1.55,2.2):
                if r.uniform()<.8:paste((u-.62,s0),(u+.62,s0),(u,s0+e*5),((z,.55),),NOTE,(9,9),0.,.02)
    K.jersey('13',13.75,14.1,2.5,False,(1,1,1));K.spot(K['13'].at(15.,1.),0,0,6,14,'dust',(.47,.43,.38),.063,ob='dkm')
    for p in((-5031.,3077.),):   # an empty frame with torn cloth beside the bank
        y=NSp(p=np.array(p),l=n,t=t,z=float(g.J['F'](np.array(p))[0]),yaw=yaw+PI/2+.25,k=int(g.KT.query(p)[1])//g.CH)
        for u in(-5,-1.7,1.7,5):K.box(y,u,0,-.3,(.14,.14,9.3),(.42,.16,.13) if u in(-5,5) else (.5,.5,.48),ob='bb');K.box(y,u,2.,-.3,(.1,.1,6.),(.5,.5,.48),ob='bb')
        for h in(3.,5.,7.,9.):K.box(y,0,0,h,(10.1,.12,.12),(.42,.16,.13) if h in(3.,9.) else (.5,.5,.48),ob='bb')
        K.shape(y,2.2,-.1,5.,[(-1.3,3.8),(.9,3.9),(.5,1.6),(.9,.1),(-.2,-.9),(-.5,1.2)],(.82,.42,.10));K.shape(y,-3.,-.1,5.,[(-1.2,3.8),(1.,3.6),(.1,2.2),(-.6,2.6)],(.82,.42,.10))
def mouth(g,K):   # where road 17 leaves the trunk road beside the railway bridge: wide open, an iron fence along the swamp, a big tree, bamboo
    J=g.J['rail'];F=g.J['F'];k_=lambda p:int(g.KT.query(p)[1])//g.CH;at=lambda p,t:(lambda p,t:NSp(p=p,t=t,l=np.array([-t[1],t[0]]),z=float(F(p)[0]),yaw=math.atan2(t[1],t[0])-PI/2,k=k_(p)))(np.array(p,float),np.array(t,float)/np.hypot(*t))
    a,b,c=(K[s].at(n,o).p for s,n,o in(('14',3.,7.7),('17',1.5,-3.6),('17',2.,-4.9)));K.way('17k',[a,a+(3.6,-1.3),b+(-.9,2.9),b]);K.kerb('17k',1,2,0.)   # the corner of the garden
    K.way('17w',[K['14'].at(3.2,11.).p,(-5010.2,3038.2),c]);K.compound('17w',1,2,0.,'pink');K.way('17f',J.fence);K.kerb('17f',1,2,-.38);K.iron('17f',1,2,0.,1.25)
    r=np.random.default_rng(3);BAM=((.66,.56,.34),(.58,.50,.32),(.72,.64,.42));q=K['17f'];L=q.P.s[-1]
    for i,d in enumerate(np.arange(9.,L-3,1.15)):   # bamboo tied to the fence and lying against it
        u=q.at(1,-.10-.1*(i%2),d);w=q.at(1,-.55-.35*r.uniform(),min(L-.3,d+r.uniform(1.6,3.2)));v=q.at(1,.12,min(L-.3,d+r.uniform(2.6,3.6)))
        g.beam(g.get('fc',u.k,'plain'),[*w.p,w.z+.05],[*u.p,u.z+r.uniform(1.25,1.75)],.06,.06,BAM[i%3]);i%2==0 and g.beam(g.get('fc',u.k,'plain'),[*u.p,u.z+r.uniform(.5,1.3)],[*v.p,v.z+r.uniform(.6,1.4)],.055,.055,BAM[(i+1)%3])
    x=q.at(1,2.1,7.);B=lambda o,f,z,s,c,**w:K.box(x,o,f,z,s,c,**w)   # a stall frame under the tree with a black sheet round its top
    for o in(-1.1,1.1):
        for f in(-2.6,0.,2.6):B(o,f,-.2,(.07,.07,3.9),(.16,.15,.15),ob='bb')
    B(0,0,3.62,(2.4,5.5,.05),(.07,.07,.075),ob='bb');B(-1.16,0,2.45,(.05,5.5,1.2),(.06,.06,.065),ob='bb');B(-1.1,0,1.,(.05,5.4,.05),(.30,.14,.12),ob='bb')
    y=at(x.p-x.l*1.2+x.t*.9,x.l);K.board(y,0,0,2.55,1.15,1.,'note1')
    for p,nm,s in(((-4990.6,3036.2),'tree5',1.55),((-4996.3,3025.5),'tree6',.9),((-4999.5,3017.5),'tree0',.9)):g.prop(nm,np.array(p),float(F(p)[0])-.2,1.1,s,s*1.05,k_(p))
    y=at(J.at(*J.wing_(-1)[0])*.45+J.at(*J.wing_(-1)[1])*.55-J.d*3.6,(.93,-.37));z0=g.J['F'](J.at(*J.wing_(-1)[1]))[0]-y.z   # a hoarding on the bank behind the wing wall
    for o in(-2.1,0,2.1):K.box(y,o,.35,-.4,(.16,.16,z0+10.),(.34,.33,.32),ob='bb');K.box(y,o,1.5,-.4,(.10,.10,z0+6.4),(.34,.33,.32),ob='bb')
    K.box(y,0,.12,z0+4.1,(5.0,.18,6.1),(.10,.10,.10),ob='bb');K.board(y,0,0,z0+4.28,4.6,5.75,'tyre')
    for o in(-1.6,0,1.6):K.box(y,o,-.55,z0+10.35,(.05,1.2,.05),(.12,.12,.12),ob='bb');K.box(y,o,-1.1,z0+10.2,(.4,.2,.12),(.15,.15,.15),ob='bb')
    A,E=(J.at(*v) for v in J.wing_(-1));d=(E-A)/math.dist(A,E);K.car('17',1,0,'green',None,0.,None,0.,at(A+d*6.2+J.d*1.9,-d));K.car('17f',1.03,-1.7,'van',None,0.)   # an auto and a white van wait there
# ---------- the white spire, its garden wall, the golden dome, the bus stop park
def memorial(g,K):
    p=np.array([-5313.,2924.]);k=int(g.KT.query(p)[1])//g.CH;z=float(g.J['F'](p)[0]);m=g.get('lm',k,'slab');W=(.96,.95,.92);C=K.LM.cone;c=lambda pr,col=W,n=36,rib=0.,mt='wash',ob='lm':C(g.get(ob,k,mt),p,[(r,z+h) for r,h in pr],col,n,rib)
    c([(17.,-.6),(17.,1.3),(16.7,1.3),(16.6,.2)],(.62,.82,.76));c([(17.1,1.3),(17.1,1.6),(16.6,1.6),(16.6,1.3)],W);c([(15.8,-.5),(15.8,.6),(0.,.6)],(.80,.78,.73));c([(14.6,.4),(14.6,3.),(13.8,3.),(13.8,3.4),(10.,3.6)],(.93,.92,.88))
    c([(14.2,3.),(12.6,6.),(10.7,9.4),(8.6,13.),(6.4,16.6),(4.5,20.2),(3.,23.8),(2.,27.),(1.35,30.),(.85,33.),(.5,35.5),(.16,37.6),(0.,38.)],W,48,-.085)
    for i in range(24):   # raised seams between the folds
        a=i*math.tau/24;u=np.array([math.cos(a),math.sin(a)]);R=[(14.35,3.),(10.8,9.4),(6.45,16.6),(3.05,23.8),(1.37,30.),(.52,35.5)]
        for (r0,h0),(r1,h1) in zip(R,R[1:]):g.beam(g.get('bb',k,'wash'),[*(p+u*r0),z+h0],[*(p+u*r1),z+h1],.16,.16,(.84,.84,.82),(u[0],u[1],.3))
        if i%2==0:v=p+u*14.65;g.boxm(g.get('bb',k,'plain'),[*v,z+1.6],(1.5,.1,1.7),a+PI/2,(.14,.16,.18))
    c([(.5,34.9),(.66,35.3),(.5,35.7)],(.85,.70,.25),12,0,'plain','bb')
    # golden dome on a columned hall, blue and white sign on its mast
    p=np.array([-5277.,3006.5]);k=int(g.KT.query(p)[1])//g.CH;z=float(g.J['F'](p)[0]);G=(.86,.62,.16);m=g.get('lm',k,'plain')
    for i in range(12):a=i*math.tau/12;g.boxm(g.get('lm',k,'slab'),[*(p+5.*np.array([math.cos(a),math.sin(a)])),z+2.2],(.5,.5,4.8),a,(.93,.86,.70))
    C(g.get('lm',k,'slab'),p,[(6.4,z-.4),(6.4,z+.5),(0,z+.5)],(.82,.76,.66),24);C(g.get('lm',k,'slab'),p,[(5.8,z+4.5),(6.2,z+4.7),(6.2,z+5.2),(4.6,z+5.5),(4.6,z+6.3)],(.95,.88,.70),24);K.LM.dome(m,[*p],4.5,4.6,z+6.3,G,24);C(m,p,[(.9,z+10.7),(.5,z+11.2),(.9,z+11.7),(.3,z+12.2),(.0,z+13.6)],G,12)
    p=np.array([-5309.,3009.]);k=int(g.KT.query(p)[1])//g.CH;z=float(g.J['F'](p)[0]);C(g.get('lm',k,'plain'),p,[(.24,z-.3),(.18,z+12.)],(.80,.82,.84),8)
    for t in(0,PI/2):g.boxm(g.get('bb',k,'plain'),[*p,z+13.9],(3.1,.5,4.2),t+.6,(.16,.42,.74));g.boxm(g.get('bb',k,'plain'),[*p,z+14.5],(2.2,.56,.5),t+.6,WHITE);g.boxm(g.get('bb',k,'plain'),[*p,z+13.1],(1.5,.56,1.2),t+.6,WHITE)
def park(g,K):
    r=np.random.default_rng(31);A=shapely.Polygon([x.p+x.l*-6.5 for x in(K['09'].at(n) for n in(11.6,12,13,14,15.2))]+[K['07'].at(n,10.).p for n in(.2,-1)]+[(-5290,3020),(-5262,3019),(-5215,3019),(-5200,3018),(-5222,3006),(-5236,2996)]+[K['15'].at(4.1,-8).p,(-5252,2958)]);A=A.buffer(0);a,b,c,d=A.bounds;from jalukbari import PLOTS;plot=shapely.Polygon(PLOTS[1]).buffer(2);g.J['lawn']=A
    for i in range(60):
        p=np.array([r.uniform(a,c),r.uniform(b,d)])
        if not shapely.contains_xy(A,*p) or shapely.contains_xy(plot,*p) or g.J['asph'].distance(shapely.Point(p))<2.6:continue
        k=int(g.KT.query(p)[1])//g.CH;g.prop(('tree2','tree2','tree1','tree0','shrub','shrub')[i%6],p,float(g.J['F'](p)[0])-.1,r.uniform(0,6),r.uniform(.65,.95),None,k)
    for s,n0,n1,o in(('09',11.8,15.3,-6.6),('07',-2.,.3,10.8),('14',8.7,9.8,10.8)):
        for i,k in enumerate(K[s].walk(n0,n1,7.)):x=K[s].at(0,o,k=k);g.prop('tree2',x.p,x.z-.1,i*2.,.62+.12*(i%3),.66+.1*(i%3),x.k)
    for pts in(((-5300,3012),(-5290,3000),(-5284,2990),(-5272,2982),(-5262,2972)),((-5292,3014),(-5268,3016),(-5240,3012),(-5224,3008)),((-5268,3000),(-5256,2996),(-5246,2986))):path(g,K,pts,1.3,(.95,.80,.72))
    for p,t in(((-5259,2960),.7),((-5222,3014),.1)):   # red huts
        q=np.array(p,float);hut4(g,K,q,t,6.,5.,2.9,(.52,.16,.13),(.58,.20,.16))
    path(g,K,((-5196,3012),(-5204,2999),(-5200,2990),(-5188,2990),(-5184,2998),(-5192,3006)),1.1,(1.,.97,.88));hut4(g,K,np.array([-5192.,2999.]),.4,4.6,4.6,2.6,(.62,.50,.36),(.48,.38,.26));hut4(g,K,np.array([-5133.,2950.]),.8,5.,5.,2.4,(.58,.50,.40),(.40,.37,.34));path(g,K,((-5146,2944),(-5140,2952),(-5130,2957),(-5122,2952),(-5124,2943),(-5133,2940),(-5143,2942)),1.,(.95,.92,.80))
def hut4(g,K,q,t,w,d,h,c,rc):   # small house with a hipped roof
    k=int(g.KT.query(q)[1])//g.CH;z=float(g.J['F'](q)[0]);g.boxm(g.get('lm',k,'slab'),[*q,z+h/2-.2],(w,d,h+.4),t,c);u,v=np.array([math.cos(t),math.sin(t)]),np.array([-math.sin(t),math.cos(t)]);P=[q+u*a*(w/2+.7)+v*b*(d/2+.7) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
    for a,b in zip(P,P[1:]+P[:1]):g.get('lm',k,'tin').add([[*a,z+h],[*b,z+h],[*q,z+h+1.9]],[[0,1,2]],[[0,0],[math.dist(a,b)/2.4,0],[math.dist(a,b)/4.8,1]],rc)
    for e in(1,-1):g.boxm(g.get('bb',k,'plain'),[*(q+v*e*(d/2+.02)),z+1.1],(1.1,.05,2.),t,(.10,.09,.09));g.boxm(g.get('bb',k,'plain'),[*(q+v*e*(d/2+.02)+u*1.9),z+1.6],(1.1,.05,.9),t,(.85,.83,.78))
def path(g,K,pts,w,c):
    from jalukbari import drape
    drape(g,shapely.LineString(pts).buffer(w),'dust',.07,c,'dkm',4.,'xy')
# ---------- houses of our own
def houses(g,K):
    p=np.array([-5246.,3324.]);x=NSp(p=p,l=np.array([-1.,0]),t=np.array([0,-1.]),z=float(g.J['F'](p)[0]),yaw=0.,k=int(g.KT.query(p)[1])//g.CH);i=int(g.KT.query(p)[1]);x.yaw=g.yawT[i];x.l=g.H.L[i];x.t=g.H.T[i];P=(.92,.80,.76)
    y,H=K.house(x,0,0,24.,22.,4,P,0.,3.5,True,None)   # pink and white, its top floor only columns
    for e in(1,2,3,4):K.box(y,0,0,e*3.5-.2,(22.9,24.9,.5),(.96,.95,.93),'wash')
    for a in np.linspace(-10,10,5):
        for b in np.linspace(-11,11,5):K.box(y,a,b,H,(.5,.5,3.6),(.50,.46,.42),'slab');K.box(y,a+.1,b,H+3.9,(.06,.06,1.2),(.35,.20,.14),ob='bb')
    K.box(y,0,0,H+3.3,(21.6,23.6,.5),(.44,.40,.37),'slab')
    for a,b in((-6,-9),(2,5),(8,-3)):K.box(y,a,b,H+.5,(4.,.2,2.8),(.58,.24,.18),'slab')
    K.box(y,-11.6,0,3.1,(.2,24.,1.5),(.12,.24,.56),ob='bb')
    p=np.array([-5083.,3080.]);i=int(R6n(g,p));R=g.J['R06'];x=NSp(p=p,l=R.L[i],t=R.T[i],z=float(g.J['F'](p)[0]),yaw=math.atan2(R.T[i][1],R.T[i][0])-PI/2+PI,k=int(g.KT.query(p)[1])//g.CH)   # market with orange balconies
    y,H=K.house(x,0,0,22.,17.,4,(.95,.82,.50),PI,3.4,True,(.92,.60,.36));K.LM.cone(g.get('lm',x.k,'wash'),p-R.L[i]*7+R.T[i]*-9,[(3.,x.z+3.2),(3.,x.z+H+.9)],(.93,.55,.24),14)
    for h in range(1,5):K.LM.cone(g.get('lm',x.k,'wash'),p-R.L[i]*7+R.T[i]*-9,[(3.7,x.z+h*3.4-.5),(3.7,x.z+h*3.4+.6),(3.,x.z+h*3.4+.6)],(.95,.76,.30),16)
    for a,w,mt in((-6,7.,'cruise'),(5,7.,'hero')):z=NSp(p=p+R.T[i]*a-R.L[i]*6,l=R.L[i],t=R.T[i],z=x.z+H+.7,yaw=0,k=x.k);z.yaw=math.atan2(R.T[i][1],R.T[i][0])-PI/2;[K.box(z,o,0,0,(.12,.12,5.6),(.45,.45,.44),ob='bb') for o in(-w*.45,0,w*.45)];K.board(z,0,-.1,1.2,w,4.4,mt,back=(mt,(1,1,1)))
    q=np.array([-5118.,3081.]);i=int(R6n(g,q));x=NSp(p=q,l=R.L[i],t=R.T[i],z=float(g.J['F'](q)[0]),yaw=math.atan2(R.T[i][1],R.T[i][0])-PI/2+PI,k=int(g.KT.query(q)[1])//g.CH);y,H=K.house(x,0,0,24.,20.,8,(.95,.95,.94),0.,3.2,True,(.94,.94,.93),(1.6,1.5),(.90,.90,.88))   # the white eight-storey block
    for a in(-5,5):K.box(y,a,0,H,(3.,3.,2.6),(.92,.92,.90),'wash')
    # towers far to the east, unfinished slabs
    for px,py,n in((-4742,3402,14),(-4716,3378,14),(-4690,3352,13)):
        q=np.array([px,py],float);k=int(g.KT.query(q)[1])//g.CH;z=float(g.J['F'](q)[0])-1
        for f in range(n):g.boxm(g.get('bt',k,'slab'),[*q,z+f*3.1+2.9],(22,15,.35),.7,(.52,.51,.50))
        g.boxm(g.get('bt',k,'slab'),[*q,z+n*1.55],(19.5,12.5,n*3.1),.7,(.34,.34,.35))
R6n=lambda g,p:g.J['R06'].K.query(p)[1]
TIN=[(.16,.36,.60),(.55,.56,.57),(.20,.44,.34),(.62,.30,.22),(.38,.40,.42),(.16,.36,.60)];PNT=[(.80,.16,.14),(.95,.76,.14),(.12,.30,.62),(.10,.44,.30),(.90,.90,.86),(.88,.45,.12)]
def shops(g,K,s,a,b,o,d=3.6,p=1.,h=2.7,gap=(.1,.6),seed=0):   # a row of low shops with shutters, boards and awnings
    r=np.random.default_rng(seed+int(a*10));q=K[s];L=abs(np.interp(q.k_(b),q.key,q.P.s)-np.interp(q.k_(a),q.key,q.P.s));u=0.
    while u<L-2:
        w=r.uniform(2.8,5.2);hh=h*r.uniform(.92,1.12);c,sh,rf,sg,v=r.integers(6),r.random(),r.integers(6),r.integers(6),r.random()
        if v<p:x=q.at(a,o,u+w/2);K.hut(x,0,0,w,d,hh,[(.70,.67,.60),(.52,.50,.47),(.44,.60,.66),(.74,.70,.50),(.56,.40,.34),(.62,.64,.62)][c],tuple(np.array(TIN[rf])*r.uniform(.8,1.1)),(.14,.34,.62) if sh<.55 else None if sh<.85 else (.42,.43,.44),0. if o>0 else PI,PNT[sg] if r.random()<.75 else None)
        else:r.random(2)
        u+=w+r.uniform(*gap)
# ---------- the road along the east side: shops, footpath, tin and pales under the deck
def east(g,K):
    q=K['04'];K.sheet('04',2.7,6.6,7.25,g.hz-.5,q.z+.12,1,'slab',(.86,.84,.77));x=q.at(2.7,5.75);h=float(x.z-g.hz[x.i]);h>.3 and g.boxm(g.get('rpj',x.k,'slab'),[*x.p,x.z-h/2-.1],(3.2,.3,h+.4),x.yaw,(.86,.84,.77))   # what holds up the footpath beside the ramp
    K.flat('04',2.7,8.2,3.95,7.2,.10,'dust',(.70,.56,.48));K.kerb('04',2.7,8.2,7.1);K.bar('04',2.8,6.1,6.9,.98,1.04,.05,'plain',(.85,.85,.82),'fc');K.bar('04',2.8,6.1,6.9,.55,.60,.05,'plain',(.12,.12,.12),'fc')
    for i,k in enumerate(K['04'].walk(2.8,6.1,2.2)):x=K['04'].at(0,6.9,k=k);g.boxm(g.get('fc',x.k,'plain'),[*x.p,x.z+.55],(.07,.07,1.1),x.yaw,(WHITE,BLACK)[i%2])
    shops(g,K,'04',5.4,9.4,10.6,seed=1);shops(g,K,'04',9.5,13.2,9.6,3.2,.9,seed=2);shops(g,K,'04',1.2,2.4,9.,3.2,.8,2.4,seed=3)
    K.flat('04',8.2,12.4,3.9,8.,.075,'dust',(.44,.38,.31),'dkm')   # churned mud
    for n,o,a,b in((8.5,5.6,2.,6.),(9.3,6.4,1.6,5.),(10.2,5.2,1.8,4.5),(11.1,6.2,2.6,5.),(11.9,5.5,1.4,3.)):K.puddle(K['04'].at(n,o),0,0,a,b,h=.09)
    # under the edge of the deck
    K.sheet('GE',3.26,4.5,.9,g.hz-.3,g.hz+2.5,0,'tin',(.98,.80,.68),'fw');x=K['GE']
    for k in x.walk(3.26,4.5,2.6):y=x.at(0,.98,k=k);g.boxm(g.get('fc',y.k,'plain'),[*y.p,y.z+1.2],(.08,.08,2.9),y.yaw,RUST)
    K.pales('GE',3.9,4.55,1.45,0,1.75,.36,RUST,.03);K.bar('GE',4.55,6.75,1.4,-.2,.72,.22,'slab',(.90,.89,.85));K.pales('GE',4.55,6.75,1.4,.72,1.85,.33,(.90,.90,.88),.032,(.15,.8),2.6)
    for k in range(12):   # numbers and words painted on the low wall
        y=K['GE'].at(4.65+.012*k,1.53);K.box(y,0,0,.25+.05*(k%3),(.02,.13,.28),(.72,.14,.12),ob='fc')
def west(g,K):
    for sd,a,b in((1,-.8,8.0),(-1,.2,6.7)):   # bare trodden earth between the deck and the service roads, and right through below it
        H=g.H;m=(g.sta>a)&(g.sta<b)&g.SV[sd];o0,o1=sd*(g.ED[sd]+.5),sd*(g.SO[sd]-g.SW-.2);A,B=(o1,o0) if sd>0 else (o0,o1);g.rib(H,'rpj','dust',A,g.hz+.03,B,g.hz+.03,m,(0,1),4.,PC((.70,.62,.52)),1)
    m=(g.sta>3.28)&(g.sta<6.75)
    for a,b in zip(np.linspace(-1,1,7),np.linspace(-1,1,7)[1:]):g.rib(g.H,'rpj','dust',b*(g.ED[1]+.6),g.hz+.06,a*(g.ED[1]+.6),g.hz+.06,m,(0,1),4.,PC((.52,.44,.35)),1)
    H,sta,hz,dz,ED=g.H,g.sta,g.hz,g.dz,g.ED;q=K['GW']
    m=(sta>-1.7)&(sta<.25);lo=g.SO[-1]-g.SW-.9;c=np.repeat([[.40,.34,.22]],H.n,0)*(1+.12*np.random.default_rng(4).normal(size=(H.n,1)));g.rib(H,'rpd','ground',-(ED[-1]+.6),dz[-1]-.05,-lo,hz-.25,m,(0,1),4.,(c,c),1)   # the bank above the first bend, strewn with waste
    K.bar('11',.3,1.7,4.1,-.2,.55,.3,'slab',(.60,.52,.44));shops(g,K,'11',7.6,8.9,-7.4,3.,1.,2.3,(.0,.15),5)
    K.sheet('11',8.9,10.1,-7.,K['11'].z-.2,K['11'].z+2.,0,'tin',(.42,.95,.74),'fw');K.sheet('11',10.1,10.6,-7.4,K['11'].z-.2,K['11'].z+1.9,0,'tin',(.42,.62,1.),'fw')
    K.mound(K['11'].at(9.4,-15.),0,0,13,18,4.,(.72,.70,.66),0,'dust',3,.05,'rpj');K.mound(K['11'].at(10.5,-14.),0,0,9,11,2.6,(.66,.60,.50),0,'dust',4,.08)
    x=K['11'].at(11.35,-9.5);hut4(g,K,x.p,x.yaw,3.4,4.6,2.7,(.36,.68,.84),(.62,.16,.15));x=K['11'].at(11.05,-10.5)
    for a in(-.9,.9):
        for b in(-.9,.9):K.box(x,a,b,-.2,(.1,.1,4.4),(.40,.38,.36),ob='fc')
    K.LM.cone(g.get('lm',x.k,'plain'),x.p,[(.95,x.z+4.2),(.95,x.z+5.7),(.4,x.z+6.1),(.4,x.z+6.3),(0,x.z+6.3)],(.13,.50,.28),12)
    K.pipes(K['11'].at(7.35,-12.),0,0,.35);K.pipes(K['11'].at(7.0,-16.5),0,0,-.25,(4,3))
    K.pales('GW',5.,6.3,2.2,.0,1.7,.4,(.84,.82,.76),.04);K.bar('12',.4,2.4,7.8,-.3,1.7,.2,'slab',(.86,.78,.56));K.bar('12',.4,2.4,7.8,1.7,1.8,.32,'slab',(.66,.46,.26))
    for n,o,w in((1.2,-7.2,4.),(1.9,-7.4,4.6),(2.5,-7.6,4.)):tarp(g,K,K['12'].at(n,o),w,(.10,.22,.52));
    tarp(g,K,K['12'].at(1.55,-8.4),4.4,(.62,.60,.56))
    # the dark passage below road 03
    for n,o,a,b in((1.25,3.,1.2,2.6),(1.5,-3.6,2.2,3.4),(1.7,-4.6,1.2,2.),(4.9,1.,1.6,2.8),(5.35,-1.8,1.,3.2),(6.3,.6,.9,4.),(7.1,-4.2,2.,4.),(7.6,-1.8,1.1,4.6),(8.1,1.,1.,2.6)):K.puddle(K['11'].at(n,o),0,0,a,b,h=.10)
    for n in(1.,2.2,3.5,4.8,5.6,6.4,7.3,8.3,9.1):K.spot(K['11'].at(n,0),0,0,8.6,19,'dust',(.52,.44,.35),.05,0,3,'dkm')
    for n in(4.,5.,6.,7.,8.5,9.5,10.5):K.spot(K['11'].at(n,6.),0,0,6.,24,'dust',(.50,.42,.34),.045,0,7,'dkm')
    K.stones_=0
def tarp(g,K,x,w,c):   # market stall under a tarpaulin
    for a in(-w/2,w/2):
        for b,h in((-1.4,2.1),(1.4,2.5)):K.box(x,b,a,-.1,(.07,.07,h),(.50,.40,.26),ob='fc')
    z=x.z;V=[x.p+x.l*b+x.t*a for a in(-w/2-.3,0,w/2+.3) for b in(-1.8,1.8)];h=[2.05,2.5,1.85,2.3,2.05,2.5];P=[[*v,z+k] for v,k in zip(V,h)];g.get('lm',x.k,'plain').add(*(lambda v,f:(np.r_[v,v],np.r_[f,f[:,::-1]+6]))(np.array(P),np.array([[0,1,3],[0,3,2],[2,3,5],[2,5,4]])),None,c);K.box(x,0,0,.55,(1.2,w*.85,.08),(.48,.36,.22));r=np.random.default_rng(int(abs(x.p[0])))
    for i in range(14):K.box(x,r.uniform(-.5,.5),r.uniform(-.4,.4)*w,.63,(.26,.26,r.uniform(.1,.3)),[(.85,.55,.12),(.72,.16,.12),(.30,.50,.16),(.90,.86,.74),(.55,.34,.20)][r.integers(5)],ob='fc')
# ---------- signs, gantries, lamps, poles
def signs(g,K):
    E=float(np.interp(9.5,g.sta,g.ED[1]));c=float(np.interp(9.5,g.sta,g.mi[1]+g.W_[1]/2));K.gantry(K['02'].at(19,0,k=9.5),(-(c-.4),E-c+.35,E-c+7.6),-(c-.2),E-c+7.8,['sign_strip','sign_strip'])
    i=9.03;c=float(np.interp(i,g.sta,g.mi[-1]+g.W_[-1]/2));E=float(np.interp(i,g.sta,g.ED[-1]));K.gantry(K['01'].at(5,0,k=i),(-(c-.4),E-c+1.2),-(c-.2),E-c+1.4,['sign_strip'])
    i=-4.25;c=float(np.interp(i,g.sta,g.mi[1]+g.W_[1]/2));E=float(np.interp(i,g.sta,g.ED[1]));x=K['02'].at(1,E-c+4.7,k=i);z=3.0;K.board(x,0,0,z,8.,2.5,'plain',(.07,.66,.36),back=('plain',(.45,.47,.46)),turn=.08)   # the way to AT Road
    for p in(-2.8,2.8):K.box(x,p,.14,-.4,(.16,.16,z+2.8),(.45,.47,.46),ob='lm')
    NM=json.load(open(os.path.dirname(os.path.abspath(__file__))+'/names_at.json'))
    for d,y in(('toat',1.3),('toat2',.16)):j=[q[0] for q in NM].index(d);px=NM[j][4]+40;u=(1024-px)/2048;K.board(x,0,-.03,z+y,px*.0112,1.08,'names2',(1,1,1),(u,1-(j+.99)/len(NM),1-u,1-(j+.01)/len(NM)),turn=.08)
    x=K['08'].at(15.,0);K.gantry(x,(-15.2,-4.9,7.5),-15.6,7.9,['sign_strip','sign_strip'],6.2)
    for s,n,o,d in(('03',2.4,-4.6,0),('03',4.3,-4.6,0),('03',5.3,-4.6,0),('03',6.3,-4.6,0),('03',7.3,-4.6,0),('05',1.9,-4.7,0),('05',3.2,-4.8,0),('05',4.1,-4.8,0),('05',5.,-4.8,0),('05',6.1,-4.8,0),('05',7.,-4.8,0),('15',1.3,-5.,0),('15',4.,-4.7,0),('15',5.2,-4.7,0),('10',1.5,-4.7,0),('10',2.5,-4.7,0),('09',1.5,-5.3,0)):K.chevron(s,n,o,False)
    for s,n,o in(('18',2.2,4.9),('18',4.4,4.9),('18',5.2,4.9),('08',5.3,4.9),('08',6.4,4.9),('08',7.4,4.9),('08',8.4,4.9),('08',9.2,4.9),('09',6.6,5.6),('09',7.5,5.6),('09',8.5,5.6),('09',9.7,5.6)):K.chevron(s,n,o,True)
    K.sign('18',3.1,4.9,'sign_40');K.sign('08',12.,-5.,'sign_40');K.sign('08',11.6,7.9,'sign_40');K.sign('09',10.9,5.,'nopark');K.sign('09',14.,4.9,'nopark');K.sign('03',1.,7.3,'nopark');K.sign('07',2.2,11.,'nopark');K.sign('16',5.2,5.2,'nopark')
    K.sign('03',8.7,-4.7,'warn');K.sign('03',9.3,-4.7,'warn');K.sign('10',1.,-5.,'warn');K.sign('07',12.6,-5.,'warn')
    K.green(K['03'].at(1.7,-5.2),0,0,1.3,2.5,4.6,'sign_basistha',(-1.,1.));K.green(K['09'].at(2.,5.6),0,0,2.1,2.3,3.,'sign_airport',(0,));K.green(K['06'].at(1.9,8.),0,0,2.6,2.6,2.,'sign_jalukbari',(0,));K.green(K['06'].at(4.4,8.),-2.6,0,6.6,4.4,1.8,'sign_strip',(2.4,))
    x=K['HW'].at(4.5,.34);K.green(NSp(p=x.p,l=x.l,t=x.t,z=x.z+.6,yaw=x.yaw,k=x.k),0,0,1.7,2.,2.6,'sign_saraighat',(0,));K.green(K['14'].at(6.,9.4),0,0,2.4,2.4,1.9,'sign_jaluk_s',(0,));K.green(K['14'].at(8.4,-5.6),0,0,2.6,2.2,2.6,'sign_airport',(0,))
    nose(g,K)
    for s,a,b,o,gp in(('03',1.5,9.5,4.4,30.),('08',1.5,10.4,4.9,32.),('15',3.8,6.,-4.6,28.),('10',1.2,3.,-4.6,26.),('09',5.3,15.,4.7,34.),('05',1.5,6.9,4.9,34.)):
        for k in K[s].walk(a,b,gp):
            x=K[s].at(0,o,k=k);g.prop('lamp1',x.p,x.z,x.yaw+(PI if o>0 else 0),k=x.k)
    for e,n,o in(('HW',3.2,1.1),('HW',6.3,1.1),('HW',9.9,1.1),('GE',8.02,1.1),('HW',12.6,1.1),('HE',1.,1.4)):x=K[e].at(n,o);g.prop('mast',x.p,float(np.interp(n,g.sta,g.dz[x_sd(e)]))-.3 if o<2 else x.z,x.yaw,k=x.k)
    K.poles('03',.3,7.4,7.5);K.poles('08',5.4,9.,9.);K.poles('06',-5.,7.,9.5);K.poles('17',1.,5.,4.4,26.);K.poles('13',9.,13.,11.2);K.poles('16',1.,7.,7.2,36.)
    for s,n,o,h in(('03',8.9,15.,11.),('11',1.9,-9.,12.),('11',1.35,-11.5,12.),('09',13.2,20.,11.),('07',9.,16.,12.),('07',9.5,15.,12.),('08',9.1,12.,11.),('07',5.3,15.,10.),('17',2.95,9.,10.)):K.hframe(K[s].at(n,o),0,0,h)
    x=K['08'].at(14.6,-5.)   # traffic signal
    for i in range(9):K.box(x,0,0,.4*i,(.16,.16,.4),(WHITE,BLACK)[i%2],ob='fc')
    K.box(x,0,0,3.6,(.38,.3,1.1),(.07,.07,.07),ob='fc');K.box(x,0,-.17,4.2,(.2,.05,.2),(.75,.12,.10),ob='fc')
    K.mono(K['07'].at(2.35,16.),0,0,8.,8.,4.5,'plain');K.mono(K['07'].at(1.2,24.),0,0,9.,7.,4.,'dark')
    x=K['15'].at(2.4,-9.);y=NSp(p=x.p,l=x.t,t=-x.l,z=x.z,yaw=x.yaw-PI/2,k=x.k);board(g,K,y,21.,4.6,3.,(.34,.16,.50),0);[K.board(y,o,-.03,3.1,w,4.4,m) for o,w,m in((-7.,7.,'chilli'),(0,6.6,'legend'),(7.,7.,'bihu'))]   # the long purple hoarding, three ads on it
    x=K['06'].at(10.25,-5.6);K.board(x,0,0,1.6,4.2,2.3,'plain',(.10,.36,.56),back=('plain',(.3,.3,.3)));[K.shape(x,0,-.01,1.6,[(-1.7,v),(1.7-.5*(i%2),v),(1.7-.5*(i%2),v+.2),(-1.7,v+.2)],WHITE) for i,v in enumerate((.3,.7,1.15,1.7))]
    for o in(-1.9,1.9):K.box(x,o,.1,-.2,(.1,.1,3.9),(.4,.4,.4),ob='fc')
x_sd=lambda e:1 if e[1]=='E' else -1
def nose(g,K):   # where 18 leaves: hatching, and the yellow and black hazard mark
    W=(.82,.82,.78);H=g.H;q=K['02'];P=g.J['R08'];z=lambda i:g.dz[1][i]+.02;a,b=8.62,9.47;f=lambda s_,e:None
    def at(s_,u):   # u: 0 along the highway's outer lane, 1 along the ramp's inner edge
        i=int(np.searchsorted(g.sta,s_));A=H.X[i]+H.L[i]*(g.ED[1][i]-g.SH[1][i]-.2)
        d,j=P.K.query(H.X[i]+H.L[i]*(g.ED[1][i]));B=P.X[j]-P.L[j]*(P.w-.3);v=max(0,(B-A)@H.L[i]);p=A+H.L[i]*v*u;return [*p,z(i)],i//g.CH,v
    S=np.arange(a,b,.085)
    for s0,s1 in zip(S,S[1:]):
        (A,k,v0),(B,_,v1)=at(s0,0),at(s1,0);C,D=at(s0,1)[0],at(s1,1)[0]
        for p,r in((A,B),(C,D)):g.beam(g.get('dkp',k,'plain'),p,r,.16,.008,W)
    for s0 in np.arange(8.95,b-.05,.10):
        A,k,v=at(s0,0);B=at(s0+.07,1)[0]
        if v>.8:g.beam(g.get('dkp',k,'plain'),A,B,.3,.008,W)
    x,k,v=at(b-.02,.5);y=NSp(p=np.array(x[:2]),l=q.at(0,0,k=b).l,t=q.at(0,0,k=b).t,z=x[2],yaw=q.at(0,0,k=b).yaw,k=k)
    for i in range(5):K.box(y,0,0,.25*i,(.9,.35,.25),((.94,.72,.10),BLACK)[i%2],ob='lm')
    for i in range(3):K.shape(y,0,-.2,1.3,[(-.45,.28*i),(0,.28*i+.22),(.45,.28*i),(.45,.28*i+.14),(0,.28*i+.36),(-.45,.28*i+.14)],(BLACK,(.94,.72,.10))[i%2])
# ---------- rubbish, mud, wrecks
def rubbish(g,K):
    H,sta=g.H,g.sta;r=np.random.default_rng(12);D=lambda s,n,o,a,b,h,c,t=0.:K.dump(K[s].at(n,o),0,0,a,b,h,c,t)
    bk,b0=g.BKD[-1]
    def on(s_,u):   # a place on the bank above road 11: u=0 at its top, 1 at its foot
        i=int(np.searchsorted(sta,s_));h=float(g.dz[-1][i]-g.hz[i]);d=float(b0[i]+g.RUN*h*u);f=(s_-sta[i])*50
        return NSp(i=i,k=i//g.CH,ok=bool(bk[i]) and h>1.2,h=h,l=H.L[i],t=H.T[i],p=H.X[i]-H.L[i]*(g.ED[-1][i]+d)+H.T[i]*f,z=float(g.dz[-1][i])+.05-h*u)
    def slides(a,b,n,m,c,seed):   # waste tipped over the edge: dark streaks down the bank with bags, paper and plastic in them, and loose scraps between
        r=np.random.default_rng(seed);C=[(r.uniform(a,b),r.uniform(1.6,4.2),r.uniform(0,.3)) for _ in range(n)]
        for s_,w,u0 in C:
            N_=18;V=[];U=np.linspace(u0,1.06,N_);e=np.cumsum(r.normal(0,.10,(N_,2)),0)+r.normal(0,.10,(N_,2));e-=e.mean(0)
            for q,u in enumerate(U):
                o=w*(.35+.65*math.sin(math.pi*min(1,.12+.8*q/(N_-1))))*(.8+.5*u)
                for g_,v in((-1,0),(1,1)):x=on(s_+(g_*o*max(.15,1+e[q][v]))/50,u);V.append([*x.p,x.z+.055])
            x=on(s_,.5)
            if x.ok:F=[[2*q+a_,2*q+b_,2*q+c_] for q in range(N_-1) for a_,b_,c_ in((0,1,3),(0,3,2))];V=np.array(V);F=F if np.cross(V[1]-V[0],V[3]-V[0])[2]>0 else [[a_,c_,b_] for a_,b_,c_ in F];g.get('dkp',x.k,'dust').add(V,F,V[:,:2]/4,PC((.40,.35,.28) if r.random()<.4 else (.50,.42,.32)))
        for _ in range(m):
            if r.random()<.72:s_,w,u0=C[r.integers(n)];s_+=r.normal(0,w*.42)/50;u=u0+(1-u0)*r.beta(1.9,1.)
            else:s_=r.uniform(a,b);u=r.beta(2.2,1.)
            x=on(s_,min(u,1.));
            if not x.ok:continue
            q=np.array(K.BITS[(0,1,2,0,1,10,4,5,7,8,3,11,6,9)[min(13,int(r.exponential(4.2)))]])*r.uniform(.55,1.);l=(.04+.11*r.random()**1.6)*c;t=r.uniform(0,6.3);D=np.array([*(-x.l*g.RUN),-1.])/math.hypot(g.RUN,1);T=np.array([*x.t,0.]);nn=np.array([*(-x.l),g.RUN])/math.hypot(g.RUN,1);e=(D*math.cos(t)+T*math.sin(t))*l;y=(T*math.cos(t)-D*math.sin(t))*l*r.uniform(.4,.9);P=np.array([*x.p,x.z])+nn*.07;up=nn*r.uniform(0,.5)*l
            if r.random()<.22:g.get('dkt',x.k,'plain').add([P-e-y,P+e-y,P+e+y,P-e+y,P+nn*l*r.uniform(.5,.9)],[[0,1,4],[1,2,4],[2,3,4],[3,0,4]] if np.cross(e,y)@nn>0 else [[1,0,4],[2,1,4],[3,2,4],[0,3,4]],None,q)
            else:two(g.get('dkt',x.k,'plain'),[P-e-y,P+e-y+up,P+e+y+up*.5,P-e+y],[[0,1,2],[0,2,3]],None,q)
        for _ in range(m//14):   # and the small stuff as flat pictures
            s_,w,u0=C[r.integers(n)];x=on(s_+r.normal(0,w*.4)/50,u0+(1-u0)*r.beta(1.7,1.1))
            if not x.ok:continue
            D=np.array([*(-x.l*g.RUN),-1.])/math.hypot(g.RUN,1);T=np.array([*x.t,0.]);nn=np.array([*(-x.l),g.RUN])/math.hypot(g.RUN,1);t=r.uniform(0,6.3);l=r.uniform(1.2,2.);e=(D*math.cos(t)+T*math.sin(t))*l;y=np.cross(nn,e);P=np.array([*x.p,x.z])+nn*.09;u,v=r.integers(2)*.5,r.integers(2)*.5;c_=r.uniform(.7,.95)
            g.get('lt',x.k,'litter').add([P-e-y,P+e-y,P+e+y,P-e+y],[[0,1,2],[0,2,3]],[[u,v],[u+.5,v],[u+.5,v+.5],[u,v+.5]],(c_,c_*.97,c_*.92))
    slides(-1.6,.22,15,2300,1.,12);slides(-5.5,-1.6,13,1000,1.,13)
    for a,b,n in((-5.5,-1.5,120),(-1.5,.2,110)):   # dry scrub and bushes
        for _ in range(n):
            x=on(r.uniform(a,b),r.beta(1.3,1.1));q=r.integers(5)
            if x.ok:g.prop('shrub' if q>2 else 'tuft',x.p,x.z-.12,r.uniform(0,6),r.uniform(.5,1.25) if q>2 else r.uniform(.7,1.3),None,x.k)
    for s_,u,z in((-1.05,.45,.55),(-1.9,.6,.7),(-2.5,.35,.5),(-3.6,.55,.65),(-4.7,.5,.6)):
        x=on(s_,u)
        if x.ok:g.prop('tree0',x.p,x.z-.3,s_*7,z,None,x.k)
    for a,b,n in((-9.,-1.2,260),(-1.2,1.5,90)):   # scraps swept to the edge of the carriageway above
        for _ in range(n):
            s_=r.uniform(a,b);i=int(np.searchsorted(sta,s_));o=float(g.ED[-1][i])-abs(r.normal(0,.35))-.15;bit(g,K,NSp(p=H.X[i]-H.L[i]*o+H.T[i]*(s_-sta[i])*50,z=float(g.dz[-1][i])-.01,k=i//g.CH),r)
    # west side: long heaps beside the road, in the passage, by the ponds
    for n,o,a,b,h,c in((5.6,-6.2,3.4,11,.7,170),(6.1,-6.6,3.8,13,.9,230),(6.6,-6.3,3.2,10,.7,170),(7.9,-6.,2.6,8,.55,110),(8.3,-5.6,2.,7,.4,70),(1.3,5.2,2.6,9,.6,120),(2.1,5.,2.2,10,.5,100),(1.2,-8.6,4.,9,.7,130),(-.2,-6.8,4.4,12,.9,200),(.4,-6.2,3.6,10,.7,150),(3.1,-5.4,2.2,8,.4,60),(10.1,-6.2,2.2,5,.4,60),(12.4,6.4,2.,6,.35,60)):D('11',n,o,a,b,h,c)
    for s,n,o,a,b,h,c in(('17',2.6,6.5,6.,9,1.1,210),('17',3.3,6.,5.,8,1.,150),('17',1.9,5.8,3.4,5,.6,80),('06',7.5,8.6,2.,6,.35,60),('07',9.,9.8,1.8,7,.4,70),('07',11.5,9.9,1.8,6,.35,50),('09',3.6,6.4,4.,8,.5,80),('04',9.,9.,1.6,3,.4,40),('04',12.,8.4,1.6,3,.35,40),('13',12.6,10.,2.,4,.4,60),('13',9.5,10.,1.6,3,.3,30),('GE',6.,6.,2.,4,.4,50),('03',8.1,6.5,3.,8,.5,80),('15',1.6,-6.2,2.2,12,.35,90),('15',2.8,-6.,2.2,10,.35,80),('16',6.2,8.,3.,5,.5,70)):D(s,n,o,a,b,h,c)
    for n,o,a,b,h,t in((2.7,9.5,7.,5.,1.8,.3),(3.4,9.,6.,4.5,1.5,1.),(2.1,10.,5.,4.,1.3,2.)):K.mound(K['17'].at(n,o),0,0,a,b,h,(.42,.36,.28),t,'dust',7,.12,'rpj')   # dug mud
    # loose scraps along kerbs and under the deck
    for s,a,b,o,w,n in(('04',8,14,5.,3.,230),('04',1.4,8,-3.2,.35,150),('04',2.8,8,3.5,.5,110),('11',4,13,4.6,2.4,260),('11',4,13,-4.6,1.8,300),('08',10.5,15,-5.,1.6,150),('08',10.5,15,6.3,1.,90),('09',13,15.3,3.6,.7,90),('07',1,8.4,7.6,1.4,200),('06',1,10,6.4,1.,120),('03',2,10,3.2,.5,90),('13',6,13,7.,1.6,210),('14',2,8,7.,1.2,160),('18',1,5,3.4,.5,70),('15',1,6,-3.5,.5,110),('16',1,7,4.5,.8,90),('16',1,7,-4.6,.8,80),('17',.6,3.6,3.3,1.,110),('GE',3.4,6.4,-4.,5.,200),('GW',3.4,6.4,-3.,5.,260),('HW',5.,8.4,-.8,.6,80),('HE',1.,8.,-.8,.5,70),('09',1.2,5.,4.6,1.2,80),('12',12.6,14.4,-5.,1.2,90)):
        q=K[s]
        for _ in range(n):x=q.at(r.uniform(a,b),o+r.normal(0,w*.5));bit(g,K,x,r)
    for s,a,b,o,w,n in(('04',8,14,6,3,16),('11',1,13,5,3,30),('11',1,13,-5.5,2,26),('08',11,15,-5,1.5,14),('07',1,8,7.5,1.5,18),('13',6,13,8,3,24),('14',5,8.4,9,4,18),('GE',3.4,6.5,-7,6,24),('GW',3.4,6.5,-5,6,24),('17',1,3.5,4.5,2,12)):
        for _ in range(n):import junctions;x=K[s].at(r.uniform(a,b),o+r.uniform(-w,w));junctions.litter(g,x.p,x.z+(.07 if s[0]!='H' else .02),r,r.uniform(2.2,3.6))
    # earth heaped up under the deck
    for a,o,w,l,h in((3.7,-3.5,7,12,1.5),(4.1,-4.5,8,14,1.7),(4.55,-3.6,7,13,1.5),(5.0,-4.,7,12,1.3),(5.5,-4.4,8,14,1.5),(6.,-3.8,7,11,1.2)):K.mound(K['GE'].at(a,o),0,0,w,l,h,(.44,.35,.26),0,'dust',int(a*10),.1,'rpj')
    # scrapped cars
    for s,n,o,t,c,cr,l,h,sd in(('11',4.85,-6.6,.5,(.86,.86,.84),.45,3.6,1.5,1),('11',5.35,-6.9,2.5,(.66,.67,.66),.5,3.8,1.48,2),('12',7.9,7.,.3,(.86,.86,.84),.55,3.6,1.5,3),('11',10.05,-6.6,3.35,(.90,.90,.88),1.,4.3,1.65,4),('12',3.6,6.4,.1,(.50,.52,.50),.7,3.7,1.45,5),('11',4.55,-8.6,1.3,(.30,.20,.16),.9,3.6,1.3,6)):K.wreck(K[s].at(n,o),0,0,t,c,cr,l,h,sd)
    carrier(g,K,K['11'].at(10.4,-6.4),.8,(.88,.62,.10));carrier(g,K,K['11'].at(10.95,-7.3),2.9,(.12,.20,.48),False)
def bit(g,K,x,r):   # one scrap
    c=np.array(K.BITS[r.integers(12)])*r.uniform(.62,1.);l=r.uniform(.05,.17);t=r.uniform(0,6.3);e=np.array([math.cos(t),math.sin(t)])*l;q=np.array([-e[1],e[0]])*r.uniform(.4,.9);z=x.z+.045;y=r.uniform(0,.3)*l;g.get('dkt',x.k,'plain').add([[*(x.p-e-q),z],[*(x.p+e-q),z+y],[*(x.p+e+q),z+y*.4],[*(x.p-e+q),z+y*r.random()]],[[0,1,2],[0,2,3]],None,c)
def carrier(g,K,x,t,c,cage=True):   # crushed three-wheeled goods carrier
    b=lambda o,f,z,s,col,dt=0.:K.box(x,o,f,z,s,col,'plain','lm',t+dt);d=np.array(c);D=np.array([.5,.45,.38])
    a=x.yaw+t;u=np.array([math.cos(a),math.sin(a)]);v=np.array([-math.sin(a),math.cos(a)]);B=lambda o,f,z,s,col,dt=0.:g.boxm(g.get('lm',x.k,'plain'),[*(x.p+u*o+v*f),x.z+z+s[2]/2],s,a+dt,tuple(np.clip(col,0,1)))
    B(0,1.,.35,(1.3,1.1,.85),d*.75+D*.2,.12);B(.05,1.05,1.2,(1.15,.85,.55),(.06,.06,.07),.16);B(.08,1.05,1.72,(1.2,.95,.07),d*.6+D*.3,.2);B(0,-.6,.5,(1.4,2.1,.1),d*.6+D*.25)
    if cage:
        for o in(-.68,.68):
            for f in np.arange(-1.6,.5,.35):B(o,f,.6,(.05,.05,1.1),d*.7+D*.2,.05)
            for h in(.9,1.3,1.68):B(o,-.58,h,(.05,2.1,.05),d*.7+D*.2)
    else:B(0,-.5,.6,(1.25,1.7,.9),d*.6+D*.25,.08)
    for o,f in((-.62,-.9),(.62,-.9),(.1,1.55)):B(o,f,.0,(.14,.5,.5),(.05,.05,.05),.1)
# ---------- parked and waiting vehicles
def traffic(g,K):
    C,R=K.car,K.row;BUS=(0,3)
    # on the shoulder of the northbound deck
    R('HW',8.3,7.1,-1.45,['bus','bus','van','auto'],(1.5,5.),BUS);R('HW',7.0,5.6,-1.4,['van','gogo','auto','gogo','van','pickup'],(2.,7.))
    for n,k in((6.05,'bus'),(5.72,'auto'),(5.66,'van')):pass
    # 03
    for n,k in((.9,'auto'),(1.45,'auto'),(1.95,'auto'),(2.2,'auto')):C('03',n,5.3,k)
    R('03',.7,1.5,-7.2,['bike'],(.2,.6));C('03',1.9,-9.,'van')
    # 04: left side
    for n,o,k,t in((3.3,5.4,'green',0),(5.1,5.6,'erick',0),(5.9,5.8,'hatch',.1),(6.9,5.6,'sedan',0),(7.5,5.7,'auto',0),(7.7,5.6,'auto',0),(8.1,5.5,'auto',.05),(9.2,5.6,'pickup',.1),(10.1,5.4,'hatch',0),(10.5,5.7,'auto',0),(11.05,5.7,'pickup',0),(11.6,5.6,'auto',0),(12.2,5.4,'sedan',.06),(12.6,5.6,'auto',0),(13.,5.6,'van',0),(13.4,6.,'van',0),(13.75,6.,'auto',.1),(14.1,6.,'gogo',0)):C('04',n,o,k,None,t)
    for a,b,o in((5.,5.5,8.3),(10.6,11.2,7.3),(11.7,12.4,7.2),(12.8,13.4,7.6)):R('04',a,b,o,['bike'],(.15,.5),None,.6)
    # 05 and the merge with the trunk road
    C('05',6.3,3.7,'bus',BUS)
    # 06: white vans, jeeps and blue autos on the shoulder, green buses
    R('06',1.,6.9,5.75,['van','van','gogo','van','pickup'],(1.,6.));C('06',4.3,5.9,'city',None,0,0);C('06',5.6,5.9,'city',None,0,0);R('06',9.,11.,5.5,['van','hatch','van'],(3.,8.))
    # 07: rows of buses
    R('07',2.5,8.7,6.9,['bus','bus','bus','bus','van'],(.9,2.6),BUS);R('07',9.,13.,7.3,['van','gogo','gogo','van','gogo'],(2.,8.));R('07',.4,2.3,10.3,['auto','gogo','hatch','auto','van'],(.6,2.))
    for n,o in((1.4,8.),(1.7,6.8)):C('07',n,o,'gogo')
    # 08 and 09 towards the junction
    R('08',10.9,15.2,5.5,['bus','van','van','sedan','bus','hatch','van'],(1.5,6.),BUS);R('09',12.4,15.,2.2,['bus','van','gogo','van'],(5.,14.),BUS,p=.7);C('09',3.,5.4,'truck');C('09',1.15,4.6,'gogo')
    # west side: trucks and buses against the wall, autos near the junction
    for n,o,k,t,pl in((4.7,5.4,'truck',0,None),(5.25,5.5,'bus',0,BUS),(5.75,5.6,'truck',0,None),(6.25,5.6,'truck',.04,None),(6.75,5.5,'bus',PI,BUS),(7.2,5.,'hatch',0,None),(7.45,5.,'sedan',0,None),(1.9,5.3,'truck',0,None),(2.45,5.3,'truck',0,None),(2.9,5.2,'pickup',.05,None),(8.,5.6,'hatch',.1,None),(8.9,6.,'box',PI,None),(9.35,6.,'truck',PI,None),(9.75,5.9,'pickup',PI,None),(10.3,5.7,'van',0,None),(11.,5.5,'bus',PI,BUS),(11.5,5.3,'hatch',0,None),(11.75,5.4,'auto',0,None)):C('11',n,o,k,pl,t)
    for n,o,k in((9.05,-5.4,'hatch'),(9.6,-5.2,'sedan'),(10.75,-5.3,'hatch'),(11.3,-5.4,'hatch'),(11.85,-5.2,'auto'),(12.,-5.3,'auto'),(12.13,-5.2,'auto'),(12.26,-5.3,'auto'),(12.4,-5.3,'auto'),(12.55,-5.2,'hatch'),(12.75,-5.5,'green'),(12.9,-5.4,'erick')):C('11',n,o,k)
    for n,o,k in((12.0,5.2,'auto'),(12.15,5.3,'auto'),(12.3,5.2,'erick'),(12.5,5.3,'auto'),(12.7,5.2,'erick'),(12.9,5.4,'green')):C('11',n,o,k)
    # under the flyover and along the trunk road
    R('13',5.4,6.9,13.5,['bike'],(.15,.6),None,1.5);R('13',6.6,7.6,11.2,['bike','bike','auto'],(.2,1.),None,.5);R('13',5.,6.6,9.2,['auto','auto','gogo','erick'],(.4,1.6));R('13',2.,5.,5.9,['city','city','gogo','city'],(1.5,6.),None,0,0)
    R('13',8.7,12.6,5.9,['bus','city','city','gogo','van','city'],(1.5,7.),None);R('13',11.,13.2,8.8,['bike','bike','auto'],(.3,2.),None,1.2)
    R('14',5.2,7.6,5.8,['auto','auto','van','gogo'],(.5,4.));R('14',6.7,7.9,10.2,['auto'],(.4,1.2),None,.3);R('14',6.9,8.2,13.2,['auto','bike','auto','van'],(.5,1.6),None,.2);R('14',8.3,9.8,6.,['van','van','gogo','bus'],(1.5,5.),BUS);R('14',2.2,4.8,5.9,['van','gogo','hatch'],(6.,18.))
    C('14',6.9,5.8,'city',None,0,0);C('13',4.45,8.8,'hatch',None,.3)
    # 16: a long row of white vans along the painted wall, cars further on
    R('16',1.,3.1,-5.6,['van'],(.5,2.),None,0.,0);R('16',5.3,7.4,-4.9,['hatch','sedan','van','hatch'],(1.5,6.),None,.15);C('16',1.15,6.5,'van',None,.3,0);C('16',2.3,4.1,'van',None,0.,0);C('16',6.35,7.5,'pickup',None,.1);C('16',6.6,10.,'pickup',None,.6)
    C('17',2.75,-1.8,'auto');R('14',3.1,3.4,6.9,['bike'],(.2,.5))
    for a,o,k,t in((3.6,-9.,'truck',.3),(4.3,-9.5,'pickup',0),(5.3,-9.,'auto',0),(5.5,-9.3,'auto',.1),(5.7,-9.1,'auto',0),(5.9,-9.,'erick',0),(6.1,-9.3,'auto',0)):C('GW',a,o,k,None,t)
# ---------- people
def people(g,K):
    F,S=K.folk,K.sell
    F('HW',8.2,6.9,-.5,-2.4,16);F('HW',6.8,5.5,-.5,-2.,14)
    F('03',1,3.,2.2,3.4,6);F('03',4.5,9.5,2.4,3.4,16);F('03',1.,2.,-5.,-8.,9)
    for n,w in((4.4,'mat0'),(5.3,'thela1'),(5.9,'thela0'),(6.3,'mat1'),(7.2,'thela0'),(7.9,'thela1'),(8.3,'thela0')):S('03',n,2.95,w,buyers=1)
    for n in(1.,1.6,2.2,2.6,4.1,4.6,5.1,5.5,6.1):S('04',n,5.9 if n>2.7 else 3.4,None)
    for n in(8.6,9.6,10.3,11.3,11.55,11.9,12.15,12.5,12.8,13.2,13.6,13.9):S('04',n,7.4,None)
    F('04',.5,2.6,2.6,3.8,12);F('04',.6,1.6,-2.9,-3.6,6);F('04',5,14,4.4,7.,26)
    S('06',4.9,6.9,'chana');S('06',6.,6.9,'thela0');S('06',3.3,6.9,'mat0');F('06',2.,7.,5.2,7.,18);F('06',9.2,11.,4.,5.6,7)
    F('07',.6,2.4,5.,12.,34);F('07',2.5,8.5,4.8,5.4,12);F('07',5.5,13.,7.7,8.4,18);S('07',9.3,8.,'chana');S('07',1.1,11.,'thela1');S('07',1.5,11.3,'chana');S('07',.7,10.8,'thela0')
    F('08',10.6,15.2,-4.3,-6.3,58);F('08',11.2,15.2,4.,6.9,20);S('08',14.6,-5.6,'thela0');S('08',14.9,-5.8,'chana');S('08',13.5,-5.7,'mat1');S('08',12.5,-5.6,'mat0');S('08',14.,7.,'thela1');S('08',15.1,-5.4,'thela1');F('08',13.,15.,-1.,2.,5)
    F('09',5.2,6.4,2.9,3.5,4);F('09',13.,15.3,2.7,3.4,7)
    F('11',1.,2.5,2.6,4.4,5);F('11',4.5,9.5,3.,4.6,10);F('11',8.8,12.9,-3.9,4.4,18);S('12',1.35,-5.,'thela0');S('12',2.,-5.2,'chana');S('11',.9,1.6,'thela0');S('11',9.2,7.,'chana')
    F('13',5.6,8.2,8.,14.,34);F('13',8.6,13.,7.8,9.6,26);F('13',3.6,5.2,7.6,9.5,9)
    for n in(5.3,5.7,6.1,9.4,9.7,10.,10.3,11.5,11.8,12.1,12.4,12.7):S('13',n,9.6,None)
    F('14',6.3,8.2,7.,14.,28);F('14',2.2,5.5,6.,7.4,14);F('14',3.6,4.4,8.3,9.6,8);S('14',6.,8.6,'thela0');S('14',6.9,9.,'thela1');S('14',7.5,8.6,'chana')
    F('16',1.,5.,-2.9,-3.8,13);F('16',5.,7.2,-4.,4.,8);S('16',1.2,5.6,'chana')
    for n in(6.1,6.35,6.6,6.85):S('16',n,6.2,None)
    F('17',1.8,4.,2.4,3.3,6);F('14',3.05,3.35,8.7,10.2,3)
# ---------- what grows there
def green(g,K):
    r=np.random.default_rng(99);from jalukbari import BOX,at_;F=g.J['F'];put=lambda nm,p,s,sy=None,dz=-.1:g.prop(nm,p,float(F(p)[0])+dz,r.uniform(0,6.3),s,sy,int(g.KT.query(p)[1])//g.CH);lawn=g.J['lawn'];P=np.vstack([[at_(s,n) for n in np.arange(1,N+.1,.5)] for s,N in(('03',11),('05',7),('18',5),('08',11),('15',6),('10',4),('09',12),('17',3),('11',10),('06',10),('07',12))]);T=K.J
    def bush(s,a,b,o,p,n,kinds=('shrub',),sc=(.8,1.7),sy=1.):
        for _ in range(n):
            x=K[s].at(r.uniform(a,b),r.uniform(min(o,p),max(o,p)));k=kinds[r.integers(len(kinds))];f=r.uniform(*sc)
            if k.startswith('tree') and not K.free(x.p,1.8)[0]:continue
            g.prop(k,x.p,x.z-.12,r.uniform(0,6.3),f,f*sy*r.uniform(.85,1.2),x.k)
    # banks of the ramps
    bush('03',3.5,7.8,4.5,10.,130,sc=(1.2,2.6));bush('03',3.5,7.8,-4.5,-10.,130,sc=(1.2,2.6));bush('03',1.6,3.,-4.6,-9.,40,sc=(1.2,2.4));bush('03',.3,2.6,8.,13.,40,sc=(1.2,2.4));bush('03',3.6,7.6,4.6,9.,120,('tuft',),(.8,1.6),1.2);bush('03',3.6,7.6,-4.6,-9.,120,('tuft',),(.8,1.6),1.2)
    bush('05',2.8,6.9,5.2,11.,120,sc=(1.2,2.6));bush('05',3.,6.,-4.8,-10.,100,sc=(1.1,2.4));bush('08',4.,9.5,4.9,11.,120,sc=(1.,2.4));bush('08',5.3,9.5,-5.,-9.,46,('tuft','shrub','tuft'),(.5,.9));bush('15',.8,6.,4.4,11.,170,('tuft',),(.9,1.6),2.5);bush('15',1.,6.,4.6,11.,34);bush('15',1.,3.5,-5.,-9.,40)
    bush('09',5.,9.6,-5.,-6.4,22,('shrub',),(.6,1.2));bush('09',1.,4.,6.5,16.,110,sc=(1.2,2.6));bush('09',5.,11.5,6.,9.,30,('tuft',),(.5,.9));bush('06',-4.,10.5,8.3,15.,190,sc=(1.2,2.6));bush('07',5.6,15.,9.2,12.5,110,sc=(1.1,2.2))
    bush('GE',3.5,6.,-.6,1.,26,('shrub',),(1.,2.2),1.5);bush('GW',3.4,6.4,.5,2.4,22,('shrub',),(.7,1.5));bush('11',2.6,9.,-8.5,-15.,150,sc=(1.2,2.6));bush('12',12.8,14.6,6.,12.,40);bush('11',4.,6.5,8.4,8.8,10,('shrub',),(.5,.9));bush('17',.8,4.,8.,16.,70)
    for s,n,o,nm,f in(('03',2.,-8.5,'tree5',1.1),('03',5.2,-11.,'tree6',.95),('03',6.1,9.5,'tree6',.8),('03',4.4,9.,'tree0',.85),('05',2.8,-9.,'tree5',1.15),('05',4.3,-8.,'tree6',.85),('05',4.6,8.,'tree0',.9),('05',5.4,8.,'tree0',1.),('05',6.1,7.5,'tree3',.9),('05',6.8,7.8,'tree3',.85),('05',5.2,-9.,'tree6',.95),('09',1.3,8.,'tree0',.95),('09',2.1,6.8,'tree5',1.1),('09',2.8,6.6,'tree6',.9),('09',4.2,5.9,'tree4',1.2),('09',1.5,-9.,'tree6',.95),('09',2.2,-9.5,'tree0',1.),('09',3.,-9.,'tree2',.95),('09',3.6,-9.,'tree2',1.),('09',4.3,-8.6,'tree2',.9),('09',2.6,-12.,'tree1',1.),('09',10.5,-12.,'tree6',.9),('09',11.3,-8.5,'tree0',.9),('09',12.,-8.,'tree6',.95),
        ('08',4.2,-7.,'tree5',.95),('08',5.,-7.6,'tree4',1.2),('08',5.5,-6.6,'tree4',1.1),('08',6.4,-7.5,'tree4',1.4),('08',7.3,-7.5,'tree5',.9),('08',8.4,-6.,'tree4',1.5),('08',8.7,-6.5,'tree4',1.4),('08',4.1,8.,'tree5',.9),('08',5.2,8.5,'tree0',.9),('08',6.,8.5,'tree5',1.),('08',6.8,8.5,'tree4',1.4),('08',7.6,8.5,'tree0',.85),('08',8.4,9.,'tree2',1.),('08',11.,10.5,'tree6',.8),('08',12.2,11.5,'tree0',.9),('08',13.,12.,'tree0',.85),('08',14.,13.,'tree6',.9),('08',14.9,12.5,'tree0',.9),
        ('15',1.6,-12.,'tree6',.75),('15',2.,-10.5,'tree5',1.1),('15',2.6,-11.,'tree2',.9),('15',3.3,-9.,'tree5',1.1),('15',3.7,-9.5,'tree6',.8),('18',3.,13.,'tree6',.9),('18',4.5,12.,'tree0',.95),('11',4.8,-9.5,'tree3',.8),('11',5.2,-10.5,'tree3',.9),('11',8.7,-9.,'tree0',.7),('11',10.2,-10.,'tree6',.8),('11',11.6,-12.,'tree0',.95),('11',12.3,-9.5,'tree0',1.),('12',1.,10.5,'tree0',1.),('12',1.7,10.,'tree3',.9),('12',2.5,11.,'tree3',.85),('12',7.4,10.,'tree0',.75),('12',8.2,11.,'tree0',.8),
        ('06',.5,11.,'tree5',1.),('06',1.6,13.,'tree6',.9),('06',2.4,13.,'tree6',.85),('06',5.,12.,'tree6',.8),('06',7.,12.,'tree4',1.3),('06',8.,11.,'tree0',.9),('06',8.6,10.,'tree6',.9),('06',9.4,8.,'tree6',.95),('06',10.1,8.,'tree0',.95),('06',10.7,8.5,'tree6',.9),('07',.2,13.,'tree0',1.1),('07',2.6,12.,'tree5',1.),('07',3.2,12.5,'tree5',1.1),('07',3.8,12.,'tree6',.8),('07',7.5,10.8,'tree0',.85),('07',9.7,11.,'tree0',.8),('07',10.5,11.5,'tree0',.9),('07',12.2,10.8,'tree6',.9),('07',13.5,11.,'tree0',.9),
        ('13',2.3,11.5,'tree0',1.),('13',2.9,12.,'tree6',1.),('13',3.6,12.,'tree0',1.1),('13',4.2,12.5,'tree0',.9),('14',2.6,13.5,'tree4',1.3),('14',3.3,13.5,'tree0',.9),('14',3.9,14.,'tree0',1.),('14',4.6,13.5,'tree6',.9),('14',8.9,15.,'tree0',1.1),('14',9.2,16.,'tree6',1.),('14',9.6,14.,'tree0',1.),('07',-.6,14.,'tree0',1.1),('07',-1.4,13.5,'tree6',1.),('07',-2.2,14.5,'tree0',1.1),('14',5.3,13.5,'tree0',1.1),('14',6.1,14.,'tree0',1.),('16',1.5,9.,'tree0',1.),('16',2.1,9.5,'tree6',.9),('16',2.8,9.,'tree0',1.),('16',3.4,9.5,'tree0',1.1),('16',4.,9.,'tree0',.9),('17',1.6,-8.,'tree4',1.3),('17',2.5,-7.5,'tree4',1.2),('17',3.3,-8.,'tree0',.8),('04',5.5,14.,'tree1',.9),('04',6.1,14.5,'tree1',1.),('04',7.4,15.,'tree1',.95)):
        x=K[s].at(n,o)
        if K.free(x.p,1.3)[0]:g.prop(nm,x.p,x.z-.2,r.uniform(0,6.3),f,f*r.uniform(.95,1.15),x.k)
    from jalukbari import LAKES   # water hyacinth on the two marshes, reeds round the pond
    for nm,n in(('reeds',150),('marsh',90),('pond',34)):
        q=shapely.Polygon(LAKES[nm][0]);a,b,c,d=q.bounds;z=g.P_['pools'][nm]
        for _ in range(n*3):
            p=np.array([r.uniform(a,c),r.uniform(b,d)]);e=q.exterior.distance(shapely.Point(p))
            if not shapely.contains_xy(q,*p) or nm=='pond' and e>5:continue
            g.prop('shrub',p,z-.12,r.uniform(0,6),r.uniform(1.6,2.8),r.uniform(.28,.5),int(g.KT.query(p)[1])//g.CH);n-=1
            if n<1:break
    # scrub inside the loops and round the water
    M=P[r.integers(len(P),size=5600)]+r.normal(0,1,(5600,2))*26;ok=K.free(M,2.2)&~shapely.contains_xy(lawn,*M.T)&(M[:,0]>BOX[0])&(M[:,0]<BOX[1]);i,of,_=g.lat(M);ok&=~((g.sta[i]>7.)&(g.sta[i]<8.6)&(of<0)&(np.abs(of)<60));M=M[ok]
    for p,v in zip(M,r.random(len(M))):
        if v<.40:put('shrub',p,r.uniform(.8,2.),None,-.15)
        elif v<.86:put('tuft',p,r.uniform(.9,1.9),r.uniform(1.,2.2),-.1)
        elif v<.915 and K.free(p,4.5,5.)[0]:put(('tree0','tree4','tree5','tree6','tree3','tree4')[r.integers(6)],p,r.uniform(.6,1.),None,-.2)
