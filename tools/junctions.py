"""Where other roads meet the highway: flared mouths at the service roads, the crossings under the flyovers, and what lies on the
ground down there (dust, litter, heaps of rubbish, waiting rickshaws).  Which road goes where comes from the mapped network."""
import hawkers
import math,numpy as np,shapely
from types import SimpleNamespace as NSp
import nh27 as N
R_=5.                       # corner radius of a mouth
def edge(g,i,sd):           # offset of the outer edge of the paved strip a side road runs into
    return np.where(np.where(sd>0,g.SV[1][i],g.SV[-1][i]),np.where(sd>0,g.SO[1][i],g.SO[-1][i])+g.SW,np.where(sd>0,g.ED[1][i],g.ED[-1][i])+.2)
def plan(G):
    """list of mouths and crossings, and the test for ground that has to stay free"""
    g=NSp(**G);out=[];cross=[];zone=[]
    for n,(X,ok,q,w,c) in enumerate(g.roads):
        i,of,_=g.lat(X);sd=np.where(of>0,1,-1);e=edge(g,i,sd);ins=np.abs(of)<e
        for a,b in g.runs(ok):
            seg=[];j=a                                   # cut into stretches outside and between the service roads
            while j<b:
                k=j
                while k<b and ins[k]==ins[j]:k+=1
                seg.append((j,k,bool(ins[j])));j=k
            for j,k,inner in seg:
                P=[*X[j:k]];jn=[False,False]
                if inner:
                    if j>a:P=[cut(g,X[j-1],X[j],e[j-1])]+P
                    if k<b:P=P+[cut(g,X[k],X[k-1],e[k])]
                    if len(P)>1:cross.append(dict(P=np.array(P),w=w,n=n,sta=float(g.sta[i[j+int(np.argmin(np.abs(of[j:k])))]])))
                    continue
                for z in(0,1):
                    t,nx=(j,j+1) if z==0 else (k-1,k-2)
                    if not j<=nx<k:
                        nb=t-1 if z==0 else t+1
                        if not 0<=nb<len(X):continue
                        u=X[t]-X[nb]
                    else:u=X[nx]-X[t]
                    u=u/max(np.linalg.norm(u),1e-6);co=float(u@g.H.L[i[t]])*sd[t];gap=(abs(of[t])-e[t])/max(co,.3)
                    if co<.42 or gap>13:continue
                    p=X[t]-u*gap;m=dict(p=p,u=u,sd=int(sd[t]),i=int(g.KT.query(p)[1]),w=w,sta=float(g.sta[i[t]]),n=n);out.append(m);jn[z]=True
                    v=np.array([-u[1],u[0]]);h=w/2+3.;zone.append(shapely.Polygon([p-v*(h+3)-u*2,p+v*(h+3)-u*2,p+v*h+u*16,p-v*h+u*16]))
                    if z==0:P=[p]+[x for x in P if (x-p)@u>.4]
                    else:P=[x for x in P if (x-p)@u>.4]+[p]
                if len(P)>1:cross.append(dict(P=np.array(P),w=w,n=n,ends=jn))
    u=shapely.union_all(zone) if zone else shapely.Polygon();shapely.prepare(u)
    gap={sd:np.zeros(g.H.n,bool) for sd in(1,-1)}
    for m in out:d=np.abs((g.H.X-m['p'])@g.H.T[m['i']]);gap[m['sd']]|=(d<m['w']/2+5)&(np.linalg.norm(g.H.X-m['p'],axis=1)<90)
    return NSp(mouths=out,ways=cross,free=lambda p:~shapely.contains_xy(u,*np.atleast_2d(p).T),gap=gap)
def cut(g,A,B,e):           # the point between A (outside) and B (inside) that lies on the edge
    fa,fb=abs(g.lat(A)[1][0])-e,abs(g.lat(B)[1][0])-e;return A+(B-A)*np.clip(fa/max(fa-fb,1e-6),0,1)
def ways(g,J,strip,side,Me,more):
    """all mapped roads, draped over the ground; at the service roads they spread and come up to the same height"""
    for W in J.ways:
        P=W['P'];w=W['w'];inner='ends' not in W;s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]
        if s[-1]<2:continue
        D=[np.arange(0,s[-1],6.),[s[-1]]];ends=W.get('ends',[False,False])
        if inner:D.append(np.arange(0,s[-1],1.5))
        for z in(0,1):
            if ends[z]:q=np.array([.5,1.1,1.9,2.9,4.,5.,7.,10.]);q=q[q<s[-1]];D.append(q if z==0 else s[-1]-q)
        q=np.unique(np.round(np.concatenate(D),2));X=np.c_[np.interp(q,s,P[:,0]),np.interp(q,s,P[:,1])];t=np.gradient(X,q,axis=0) if len(q)>2 else np.repeat((X[1:]-X[:1])/q[-1],2,0)
        t/=np.maximum(np.linalg.norm(t,axis=1),1e-6)[:,None];L=np.c_[-t[:,1],t[:,0]];i,of,_=g.lat(X);hw=np.full(len(q),w/2);lift=.10 if w<4.7 else .14
        flare=lambda d:R_*(1-np.sqrt(1-(1-np.clip(d/R_,0,1))**2))
        up=np.zeros(len(q));A_=L.copy()
        for z in(0,1):
            if not ends[z]:continue
            d=q if z==0 else q[-1]-q;hw=np.maximum(hw,w/2+flare(d));up=np.maximum(up,1-np.clip((d-1)/9,0,1))
            e=g.H.T[i];e=e*np.sign((e*L).sum(1))[:,None]/np.maximum(np.abs((e*L).sum(1)),.45)[:,None];b=np.clip(1-d/7,0,1)[:,None];A_=A_*(1-b)+e*b
        hzz=g.hz[i]
        if inner:
            sd=np.where(of>0,1,-1);sv=np.where(sd>0,g.SV[1][i],g.SV[-1][i]);io=np.where(sd>0,g.SO[1][i],g.SO[-1][i])-g.SW;d=np.where(sv,io-np.abs(of),99.);d=np.where((d<0)&sv,0,d);hw=w/2+np.where(sv,flare(d/1.5)*1.4,0);up=np.ones(len(q))
        A,B=X+A_*hw[:,None],X-A_*hw[:,None];z0=hzz+.004+.006*(W['n']%4);za,zb=(g.samp(g.ter,*Y.T)+lift for Y in(A,B));za,zb=z0*up+za*(1-up),z0*up+zb*(1-up)
        k=int(np.minimum(i[len(i)//2]//g.CH,g.NS-1))
        if g.mine(k):strip(side.setdefault(k,{'side':Me(),'lane':Me()})['side' if w>5 else 'lane'],np.c_[A,za],np.c_[B,zb],0,1,q,12)
        d=np.zeros(len(q))+(0 if inner else np.minimum(q if ends[0] else 1e9,q[-1]-q if ends[1] else 1e9));d=np.where(shapely.contains_xy(g.JK['roam'],*X.T),0,d) if 'roam' in g.JK else d;a,b=np.c_[A,za],np.c_[B,zb]   # the crossings, and the first metres of the roads that lead away, belong to the way one may drive
        for j in np.flatnonzero((d[:-1]<24)&(d[1:]<26)) if g.mine(k) else ():more.append((k,np.array([[a[j],b[j],b[j+1]],[a[j],b[j+1],a[j+1]]])))
# ---------- the ground under the flyovers
def under(g):               # openings with service roads on both sides, as sample masks
    return [] if g.AT else [(u,v,g.within([(u-.06,v+.06)])) for u,v in N.OPENINGS if not 0<u<9]   # Jalukbari has its own builder
def litter(g,p,z,r,s=None,k=None):   # one scatter of paper, plastic and leaves lying flat
    k=int(g.KT.query(p)[1])//g.CH if k is None else k
    if not g.mine(k):return
    s=r.uniform(2.6,4.6) if s is None else s;a=r.uniform(0,6.28);c,q=math.cos(a)*s/2,math.sin(a)*s/2;u,v=r.integers(2)*.5,r.integers(2)*.5;t=r.uniform(.72,1.)
    g.get('lt',k,'litter').add([[p[0]-c+q,p[1]-q-c,z],[p[0]+c+q,p[1]+q-c,z],[p[0]+c-q,p[1]+q+c,z],[p[0]-c-q,p[1]-q+c,z]],[[0,1,2],[0,2,3]],[[u,v],[u+.5,v],[u+.5,v+.5],[u,v+.5]],(t,t*.97,t*.92))
def rubbish(g,p,z,r,sc=1.):  # a heap of household waste
    k=int(g.KT.query(p)[1])//g.CH
    if not g.mine(k):return
    n=12;a=np.linspace(0,math.tau,n+1)[:-1];rr=1+.22*np.sin(a*2+r.uniform(0,6))+.12*np.sin(a*5+r.uniform(0,6));v=[]
    for f in(1.,.78,.5,.22,0):v+=[[p[0]+math.cos(t)*f*2.1*sc*w,p[1]+math.sin(t)*f*1.5*sc*w,z-.05+.75*sc*(1-f**1.6)*(1+.15*r.normal())] for t,w in zip(a,rr)]
    f=np.array([[i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j] for i in range(4) for j in range(n)]);v=np.array(v);u=(v[:,:2]-p)*.12/sc+.25+.5*r.integers(2)
    g.get('sv',k,'path').add(v,g.tri(f),v[:,:2]*.3,(.66,.61,.54));w=v+[0,0,.02];w[:,2]+=.01;g.get('lt',k,'litter').add(w,g.tri(f),u,(.9,.88,.84))
def dress(g,J):
    H=g.H;r=np.random.default_rng(77);n=H.n;sL,sR=g.SO[1]-g.SW-.1,-(g.SO[-1]-g.SW-.1);one=np.ones((n,1))
    dust=lambda c:np.array(c)*(one+.10*g.g1(r.normal(size=(n,1)),1.5,axis=0)*2)
    for u,v,m in under(g):
        ii=np.flatnonzero(m);c=ii[len(ii)//2];sv=g.SV[1][c] and g.SV[-1][c]
        a,b=(sL,sR) if sv else (g.ED[1]+2.4,-(g.ED[-1]+2.4));z=g.hz-.014
        if sv or g.lift[1][c]>3:
            zg=z if sv else None;st=[a,a*.75+(g.ED[1])*.25,g.mi[1]+g.W_[1]*.5,0*a,-(g.mi[-1]+g.W_[-1]*.5),b*.75-g.ED[-1]*.25,b];C=[dust(q) for q in((1.,.95,.86),(.98,.93,.85),(.90,.86,.80),(.86,.82,.77),(.90,.86,.80),(.98,.93,.85),(1.,.95,.86))]
            zz=[z if sv else g.g1(g.samp(g.ter,*(H.X+H.L*o[:,None]).T)+.05,1.5) for o in st]
            for q in range(6):g.rib(H,'sv','path',st[q],zz[q],st[q+1],zz[q+1],m,(0,1),4.,(C[q],C[q+1]),1)
        cr=[w for w in J.ways if 'ends' not in w and u-.3<g.sta[g.lat(w['P'][len(w['P'])//2])[0][0]]<v+.3]
        far=lambda p:min([float(shapely.LineString(w['P']).distance(shapely.Point(p))) for w in cr] or [99])
        at=lambda s,o:(lambda j:(H.X[j]+H.L[j]*o,j))(int(np.clip(np.searchsorted(g.sta,s),0,n-1)))
        L_=(v-u)*50
        for q in range(int(L_*1.15)):   # litter collects along the edges and around the piers
            s=r.uniform(u-.02,v+.02);k=r.random();j=at(s,0)[1];wd=(g.ED[1][j] if k<.5 else g.ED[-1][j]);o=(1 if k<.5 else -1)*(wd*r.random()**.6+r.normal(0,1.2));p,j=at(s,o);p=p+r.normal(0,.6,2);h=(z[j] if sv else g.samp(g.ter,*p)+.06)+.026+.0012*(q%16)
            if far(p)>3.2 or r.random()<.35:litter(g,p,h,r)
        for q in range(max(2,int(L_/22))):
            e=r.random()<.5;s=(u+r.uniform(.05,.18)) if e else (v-r.uniform(.05,.18));o=r.choice([-1,1])*r.uniform(3,g.ED[1][c]-1);p,j=at(s,o)
            if far(p)>5 and min(g.lift[1][j],g.lift[-1][j])>4.:rubbish(g,p,z[j] if sv else g.samp(g.ter,*p),r,r.uniform(.6,1.15));litter(g,p+r.normal(0,1.5,2),(z[j] if sv else g.samp(g.ter,*p)+.06)+.05,r,5.2)
        if sv and g.lift[1][c]>3:   # the car park of the neighbourhood: rows of cars, bikes and autos in the shade, some just left somewhere
            i0,i1=np.searchsorted(g.sta,[u,v]);piers=[H.X[i]+H.L[i]*sd*(g.ED[sd][i]+.6)*q for sd in(1,-1) for i in range(i0+5,i1-3,6) for q in(.28,.75)]
            def clear(p,e=1.2):   # really below the bridge: where only one half of the highway is raised, the other half runs right here
                j=int(g.KT.query(p)[1]);o=(p-H.X[j])@H.L[j]
                return all(g.lift[sd][j]>4. or not g.mi[sd][j]-1.-e<o*sd<g.ED[sd][j]+e for sd in(1,-1))
            def put(p,j,a,kd,rad):
                if clear(p,rad+.3) and far(p)>4.4+rad*.5 and all(np.hypot(*(p-x))>1.2+rad*.75 for x in piers) and not in_shops(p) and all(np.hypot(*(p-x))>(rad+y)*.86 for x,y in USED[-160:]):USED.append((p,rad));g.park(p,z[j],a,kd)
            in_shops=lambda p:False;wL,wR=g.ED[1][c],g.ED[-1][c];sold=0
            for w in cr:   # hawkers on both sides of the road that goes through
                P=np.array(w['P'],float);d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]
                for e in(-1,1):
                    for q in np.arange(r.uniform(0,2),d[-1],3.3):
                        m=np.array([np.interp(q,d,P[:,0]),np.interp(q,d,P[:,1])]);t=np.array([np.interp(q+.5,d,P[:,0]),np.interp(q+.5,d,P[:,1])])-np.array([np.interp(q-.5,d,P[:,0]),np.interp(q-.5,d,P[:,1])]);t/=max(np.hypot(*t),1e-6);nn=np.array([-t[1],t[0]])*e;p=m+nn*(w['w']/2+r.uniform(1.9,2.5));j=int(g.KT.query(p)[1]);o=(p-H.X[j])@H.L[j]
                        if u-.02<g.sta[j]<v+.02 and -wR-1.<o<wL+1. and r.random()<.74 and clear(p,2.6) and far(p)>w['w']/2+1.6 and all(np.hypot(*(p-x))>2.1 for x in piers) and all(np.hypot(*(p-x))>(1.7+y)*.9 for x,y in USED[-160:]):hawkers.place(g,p,z[j],-nn,r);USED.append((p,1.9));sold+=1
            for q in range(60):   # and along the service roads, in the shade
                if sold>5+L_/10:break
                sd=r.choice([-1,1]);s=r.uniform(u+.06,v-.06);j=at(s,0)[1];p=H.X[j]+H.L[j]*(sd*g.SO[sd][j]-sd*(g.SW+2.2)) if 0 else H.X[j]+H.L[j]*sd*(g.SO[sd][j]-g.SW-r.uniform(1.9,2.4))
                if clear(p,2.6) and far(p)>5 and all(np.hypot(*(p-x))>2.1 for x in piers) and all(np.hypot(*(p-x))>(1.7+y)*.9 for x,y in USED[-160:]):hawkers.place(g,p,z[j],H.L[j]*sd,r);USED.append((p,1.9));sold+=1
            for o in np.arange(-wR+1.6,wL-1.2,5.6):
                s=u+.07;kinds=[[0,2,0,3,6],[1],[0,2,2,0,6],[4,5,4,5,4],[6,0,3,2],[1],[5,4,5,5]][r.integers(7)];side=r.choice([0,math.pi])
                while s<v-.07:
                    kd=int(r.choice(kinds));w_={1:.82,4:1.75,5:1.55}.get(kd,2.35);p,j=at(s,o+r.normal(0,.22))
                    if r.random()<.86:put(p,j,g.yawT[j]+math.pi/2+side+r.normal(0,.09),kd,{1:.5,4:.95,5:.85}.get(kd,1.35))
                    s+=(w_+r.uniform(0,.35))/50
                    if r.random()<.05:s+=r.uniform(2,5)/50;kinds=[[0,2,0,3],[1],[4,5,5]][r.integers(3)]
            for q in range(int(L_*1.6)):   # whatever still fits
                s=r.uniform(u+.06,v-.06);o=r.uniform(-wR+1.3,wL-1.3);p,j=at(s,o);kd=int(r.choice([5,4,5,1,1,6,0,2,1,4,3]));put(p,j,g.yawT[j]+(r.uniform(0,6.28) if r.random()<.15 else math.pi/2*r.choice([1,-1,1,-1,0])+r.normal(0,.22)),kd,{1:.5,4:.95,5:.9}.get(kd,1.4))
            for q in range(3):
                sd=r.choice([-1,1]);s=r.uniform(u+.1,v-.1);o=sd*((g.SO[1][c] if sd>0 else g.SO[-1][c])-g.SW-1.6);p,j=at(s,o)
                if clear(p,2.) and far(p)>7:g.prop('stall',p,z[j],g.yawT[j]+(0 if sd>0 else math.pi))
            for q in range(14):
                p,j=at(r.uniform(u,v),r.uniform(-wR,wL));w_=r.integers(6);t=r.uniform(0,6.3)
                if clear(p):g.prop('ppl%d'%w_,p,z[j],t,1.,k=j//g.CH)
            for sd in(1,-1):   # and more of them along the foot of the approach walls
                for a,b in((u-2.6,u-.05),(v+.05,v+2.6)):
                    s=a
                    while s<b:
                        j=at(s,0)[1];room=g.SO[sd][j]-g.SW-g.ED[sd][j];kd=int(r.choice([0,2,1,1,4,5,3,0,6]));L2={1:.9,4:2.9,5:2.9}.get(kd,4.7)
                        if r.random()<.62 and g.lift[sd][j]>.8 and room>2.3 and not g.JN.gap[sd][j]:p,j=at(s+L2/100,sd*(g.ED[sd][j]+.9+.95));g.park(p,g.hz[j]+.0,g.yawT[j]+(math.pi if sd<0 else 0)+(math.pi/2+r.normal(0,.2) if kd==1 else r.normal(0,.07)),kd)
                        s+=(L2+r.uniform(.4,3.))/50
        for q in range(26):          # and along the foot of the walls on both sides of the opening
            s=(u-r.random()**1.6*1.6) if r.random()<.5 else (v+r.random()**1.6*1.6);sd=r.choice([-1,1]);j=at(s,0)[1]
            if g.lift[sd][j]>.8 and not g.BANK[sd][j] and not g.SPAN[sd][j]:p,j=at(s,sd*(g.ED[sd][j]+r.uniform(1.2,2.6)));litter(g,p,g.hz[j]+.012+.0012*(q%16),r)
    for m in J.mouths:               # a little at every side road
        if m['w']>4 and g.sta[m['i']]>5:
            v=np.array([-m['u'][1],m['u'][0]])
            for q in range(2):
                if r.random()<.6:p=m['p']+v*r.choice([-1,1])*(m['w']/2+r.uniform(3.5,8))+m['u']*r.uniform(1.4,2.6);litter(g,p,g.hz[m['i']]+.014,r,3.)
USED=[]
