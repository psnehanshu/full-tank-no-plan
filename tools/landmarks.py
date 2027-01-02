"""The places that deserve more than the generic road builder: both Saraighat bridges, the Jalukbari interchange gardens, the
inter-state bus terminal with its surroundings, and the Khanapara junction.  Positions are (station, metres left of the middle).
Shapes were read off street-level photos; names of businesses are left out or invented."""
import json,os,math,sys,numpy as np,shapely
from types import SimpleNamespace as NSp
from nh27 import K,TRUSS,SPAN_L,SPAN_R
import places,temple,hubs,approach,amingaon,jalukbari
box=lambda a,b,o,p:[(a,o),(b,o),(b,p),(a,p)]
CLEAR=[box(K+24.3,K+30.4,23,128),box(K+30.7,K+35.6,23,78),box(K+34.6,K+36.2,-60,-24),box(4.,6.2,-70,-28)]+places.CLEAR+temple.CLEAR+hubs.CLEAR+approach.CLEAR+amingaon.CLEAR   # no generic buildings or trees here
NOWALL=[(K+24,K+35.6,1),(K+34.6,K+36,-1),(K+219.5,K+223,1),(K+216,K+223,-1),(309,310.6,-1),(316.4,319,1)]
GR=(.72,.73,.72);LACE=(.88,.86,.77);PALE=(.86,.87,.86);DUCT=(.80,.30,.10);MESH=(.66,.68,.66);RUST=(.44,.17,.11);CON=(.74,.73,.69);OLD=(.60,.57,.51)
def P(g,s,o):i=int(np.clip(np.searchsorted(g.sta,s),0,g.H.n-1));return g.H.X[i]+g.H.L[i]*o,i
def stadium(m,c,yaw,lx,ly,z0,z1,col,grow=0.):   # pier with rounded ends, lx across the road
    n=6;a=np.r_[np.linspace(-math.pi/2,math.pi/2,n),np.linspace(math.pi/2,math.pi*1.5,n)];ca,sa=math.cos(yaw),math.sin(yaw);R=[]
    for z,k in((z0,grow),(z1,0)):
        x=np.r_[np.full(n,lx/2-ly/2),np.full(n,-(lx/2-ly/2))]+np.cos(a)*(ly/2+k);y=np.sin(a)*(ly/2+k);R.append(np.c_[x*ca-y*sa+c[0],x*sa+y*ca+c[1],np.full(2*n,z)])
    N=2*n;j=np.arange(N);k=(j+1)%N;v=np.vstack(R);m.add(v,np.vstack([np.c_[j,k,k+N],np.c_[j,k+N,j+N]]),None,col);m.add(R[1],[[0,i,i+1] for i in range(1,N-1)],None,col)
# ---------- railways
def railways(G):
    g=NSp(**G);H=g.H
    for X in g.P_['tracks']:
        P_=g.along(X,5,3);i,off,dd=g.lat(P_.X);z=None;s=g.sta[i];gz=g.g1(g.samp(g.ter,*P_.X.T),4)
        br=(s>-47)&(s<-20)&(np.abs(off)<30)
        if br.sum()>60:   # under the road deck of the old bridge, then down its own embankments
            lo,hi=np.flatnonzero(br)[[0,-1]];top=g.dz[1][int(np.searchsorted(g.sta,-33))]-6.7;q=np.where(P_.s<P_.s[lo],P_.s[lo]-P_.s,np.where(P_.s>P_.s[hi],P_.s-P_.s[hi],0));z=g.g1(np.maximum(top-np.maximum(q-np.where(s<-40,340,120),0)*.0075,gz+.6),6);keep=(dd<900)&~((s>TRUSS[0]-.1)&(s<TRUSS[1]+.1)&(np.abs(off)<30))
            for sd in(1,-1):
                v=z-gz;a,b=((sd*2.8,z-.3),(sd*(2.8+1.6*v),gz-.6));a,b=(b,a) if sd>0 else (a,b);g.rib(P_,'rl','ground',*a,*b,keep,(0,1),4.,(.38,.42,.22))
            g.rib(P_,'rl','ground',2.8,z-.3,-2.8,z-.3,keep,(0,1),4.,(.50,.47,.42));g.rib(P_,'rb','rail',1.5,z,-1.5,z,keep,(0,1),3.);continue
        cr=np.flatnonzero((np.diff(np.sign(off))!=0)&(np.abs(s[1:]-22.3)<1.5))
        if len(cr):girder(g,P_,i,off,gz,int(cr[0]));continue
        if np.hypot(*(P_.X-g.JK['rail'].C).T).min()<30:over(g,P_,gz);continue
        k=(dd<450)&(np.abs(off)>24);g.rib(P_,'rb','rail',1.6,gz+.35,-1.6,gz+.35,k,(0,1),3.)
        for sd in(1,-1):a,b=((sd*3.,gz-.2),(sd*1.6,gz+.34));a,b=(a,b) if sd>0 else (b,a);g.rib(P_,'rb','path',*a,*b,k,(0,1),4.,(.62,.58,.54))
def girder(g,P,ii,off,gz,c):   # the plate girder bridge across the highway near station 22
    H,sta,hz=g.H,g.sta,g.hz;i=ii[c];q=P.s-P.s[c];kp=np.abs(q)<640;top=hz[i]+6.9;z=np.maximum(top-np.maximum(np.abs(q)-60,0)*.011,gz+.4);z=g.g1(z,5);span=(np.abs(off)<np.where(off>0,g.SL[ii],g.SR_[ii])+g.SW+2)&(np.abs(q)<120);v=z-gz
    sk=np.flatnonzero(span);W={}
    for e,bank in((sk[0],kp&(np.arange(P.n)<=sk[0])),(sk[-1],kp&(np.arange(P.n)>=sk[-1]))):   # the bank starts right at the abutment; beside the service roads (they pass at a slant) its foot is cut short by a wall
        for sd in(1,-1):
            run=1.6*v
            for o in np.arange(0,17,.5)[::-1]:
                j,of,_=g.lat(P.X+P.L*sd*(2.6+o));run=np.where(np.abs(of)<np.where(of>0,g.SL[j],g.SR_[j])+g.SW+1.2,np.minimum(run,np.maximum(o-.5,.9)),run)
            run=np.where(bank,run,1.6*v);tight=bank&(run<1.1*v);W[e,sd]=run[e]
            for m_,mt,c_ in((bank&~(tight&(np.r_[tight[1:],True]&np.r_[True,tight[:-1]])),'ground',(.30,.40,.19)),(tight,'slab',CON)):
                a,b=((sd*2.6,z-.3),(sd*(2.6+run),gz-.5));a,b=(b,a) if sd>0 else (a,b);g.rib(P,'rl',mt,*a,*b,m_,(0,1),4.,c_,1)
        g.rib(P,'rl','ground',2.6,z-.3,-2.6,z-.3,bank,(0,1),4.,(.50,.47,.42),1)
        m=g.get('rl',P.sec[e],'slab');X,T,L=P.X[e],P.T[e]*(1 if e==sk[0] else -1),P.L[e];h0,h1=gz[e]-.6,z[e]+.1   # wing walls: the cut through the bank, a little higher than the slope
        q=np.array([(-2.6-W[e,-1]-.5,h0),(-2.6-W[e,-1]-.5,h0+.9),(-2.9,h1),(2.9,h1),(2.6+W[e,1]+.5,h0+.9),(2.6+W[e,1]+.5,h0)]);R=[np.c_[X+T*d+L*q[:,:1],q[:,1]] for d in(.45,-.45)];F=np.array([[0,k,k+1] for k in range(1,5)]);uv=q*.25
        flip=np.dot(np.cross(R[0][2]-R[0][0],R[0][1]-R[0][0]),[*T,0])>0
        m.add(R[0],F[:,::-1] if flip else F,uv,CON);m.add(R[1],F if flip else F[:,::-1],uv,CON)
        for k in range(5):
            f=np.array([[0,1,2],[0,2,3]]);V=[R[0][k],R[0][k+1],R[1][k+1],R[1][k]];n_=np.cross(V[1]-V[0],V[2]-V[0]);out=np.array([*(L*(q[k,0]+q[k+1,0])),.5])
            m.add(V,f if n_@out>0 else f[:,::-1],None,CON)
        if g.mine(P.sec[e]):print('girder end',e,'v %.1f'%v[e],'runs',{s:round(float(W[e,s]),1) for s in(1,-1)},'at',X.round(1))
    g.rib(P,'rl','rail',1.5,z,-1.5,z,kp,(0,1),3.);g.rib(P,'rl','slab',-2.6,z-1.,2.6,z-1.,span,(0,2),4.,(.5,.5,.5))
    yaw=lambda k:math.atan2(P.T[k][1],P.T[k][0])-math.pi/2
    for sd in(1,-1):   # plate girders with stiffeners
        g.prof(P,'rl','steel',sd*2.75*np.ones(P.n),z-1.,[(.12,0),(.12,2.5),(-.12,2.5),(-.12,0)],span,vs=5.,c=(.70,.71,.69),step=1)
        for k in np.flatnonzero(span):
            for e in(0,2.5):
                if k<P.n-1:g.boxm(g.get('rl',P.sec[k],'steel'),[*(P.X[k]+P.T[k]*e+P.L[k]*sd*2.95),z[k]+.25],(.12,.12,2.4),yaw(k),(.60,.61,.60))
    for o in(0.,1.,-1.):
        k=sk[np.argmin(np.abs(off[sk]-o*(g.ED[1][i]+1.4)))];h=z[k]-1.-hz[i]
        for c_,e in(((.62,.16,.13),0),((.86,.85,.82),1),((.62,.16,.13),2)):g.boxm(g.get('rl',P.sec[k],'slab'),[*P.X[k],hz[i]+h*(e+.5)/3],(4.6,1.3,h/3),yaw(k),c_)
    for k in(sk[0],sk[-1]):g.boxm(g.get('rl',P.sec[k],'slab'),[*P.X[k],(gz[k]+z[k])/2-.6],(7.5,2.,z[k]-gz[k]+.6),yaw(k),CON)
def over(g,P,gz):   # the line on its embankment beside the Jalukbari interchange; the underpass itself is in jaluk_scene.py
    J=g.JK['rail'];j=int(np.hypot(*(P.X-J.C).T).argmin());q=np.abs(P.s-P.s[j]);top=J.z+J.top+.35;z=g.g1(np.maximum(top-np.maximum(q-40,0)*.012,gz+.35),4);z=np.where(q<20,top,z);v=z-gz;kp=q<620;run=1.45*v
    for k,R in g.JK.items():
        if k in('R06','R07','R17'):run=np.minimum(run,np.maximum(.5,R.K.query(P.X)[0]-R.w-3.6))
    bank=kp&(q>12.5);f=os.path.join(os.path.dirname(os.path.abspath(__file__)),'join.json')
    if os.path.exists(f):
        from scipy.spatial import cKDTree
        w=json.load(open(f));X=[]
        for n in'ew':x=np.array(w[n])[:,:2];t=np.gradient(x,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];X.append(x+np.c_[-t[:,1],t[:,0]]*2.6)   # the left opening, where everybody drives
        d=cKDTree(np.vstack(X)).query(P.X)[0];run=np.minimum(run,np.maximum(.3,d-4.9));bank&=d>4.6   # the bank stays off the lanes to AT Road
    for sd in(1,-1):a,b=((sd*2.6,z-.3),(sd*(2.6+run),gz-.6));a,b=(b,a) if sd>0 else (a,b);g.rib(P,'rl','ground',*a,*b,bank,(0,1),4.,(.34,.42,.22),1)
    g.rib(P,'rl','ground',2.6,z-.3,-2.6,z-.3,bank,(0,1),4.,(.50,.47,.42),1);g.rib(P,'rl','rail',1.5,z,-1.5,z,kp,(0,1),3.,step=1)
    if J.zr is None:J.zr=np.interp(J.P.s-J.s0,P.s-P.s[j],z)
# ---------- Saraighat
def saraighat(g):
    H,sta,CH=g.H,g.sta,g.CH;W=g.W_;oc=g.mi[1]+W[1]/2;OX=H.X+H.L*oc[:,None];js=np.linspace(TRUSS[0],TRUSS[1],TRUSS[2]+1);at=lambda s:np.array([np.interp(s,sta,OX[:,0]),np.interp(s,sta,OX[:,1])])
    zd=lambda s:float(np.interp(s,sta,g.dz[1]));bed=g.zw-5.5;hb=5.3;hu,hl=7.7,6.9
    laced=lambda u:(u%2==0) if u<10 else (u%2==1)
    for j in range(TRUSS[2]):   # ten spans of 123 m: a Warren truss as deep below the road as above it, trains run on the lower chord
        A,B=at(js[j]),at(js[j+1]);t=(B-A)/np.hypot(*(B-A));L=np.hypot(*(B-A))-2.;A=A+t;n=np.array([-t[1],t[0]]);zD=zd((js[j]+js[j+1])/2);yaw=math.atan2(t[1],t[0])-math.pi/2;p=L/10
        pt=lambda x,o,z:[*(A+t*x+n*o),zD+z];sec=lambda x:min(int(np.searchsorted(sta,js[j]+(js[j+1]-js[j])*x/L))//CH,g.NS-1)
        def bm(x0,o0,z0,x1,o1,z1,w,h,c=GR,mt='steel',ob='tr'):g.beam(g.get(ob,sec((x0+x1)/2),mt),pt(x0,o0,z0),pt(x1,o1,z1),w,h,c,face=mt=='lace')
        for sg in(1,-1):
            o=sg*hb
            for q in range(9):bm((q+.5)*p,o,hu,(q+1.5)*p,o,hu,.62,.74)
            for q in range(10):
                bm(q*p,o,-.45,(q+1)*p,o,-.45,.42,.62,(.55,.56,.55));bm(q*p,o,-hl,(q+1)*p,o,-hl,.62,.70,(.50,.51,.50))
                for u,(x0,z0,x1,z1) in enumerate(((q*p,-.2,(q+.5)*p,hu),((q+.5)*p,hu,(q+1)*p,-.2))):bm(x0,o,z0,x1,o,z1,.50,.56,*((LACE,'lace') if laced(2*q+u) else ((.62,.64,.63),)))
                for u,(x0,z0,x1,z1) in enumerate(((q*p,-.6,(q+.5)*p,-hl),((q+.5)*p,-hl,(q+1)*p,-.6))):bm(x0,o,z0,x1,o,z1,.46,.50,*(((.50,.51,.50),) if laced(2*q+u) else ((.74,.74,.70),'lace')))
            for x in(0,L):bm(x,o,-hl,x,o,-.4,.5,.5,(.52,.53,.52))
            for x in(p*.5,L-p*.5):   # paired columns below the ends of the top chord, tied together
                for e in(-.24,.24):bm(x+e,o,-.2,x+e,o,hu-.3,.18,.34,(.66,.68,.68))
                for z in np.arange(.9,hu-.6,1.15):bm(x-.24,o,z,x+.24,o,z,.30,.10,(.66,.68,.68))
            for x in np.arange(1,10)*p:   # the point where the floor beam hangs from the truss
                bm(x-.55,o,.05,x+.55,o,.05,.60,.70,(.56,.58,.57))
            for x in np.arange(p*.5,L-p*.5,2.46):g.prop('tstub',pt(x,o,0)[:2],zD+hu+.34,yaw,k=sec(x))
            bm(p*.5,o,hu+1.18,L-p*.5,o,hu+1.18,.03,.04,(.85,.85,.83))
            f=sg*(hb+1.35);g.boxm(g.get('tr',sec(L*.25),'slab'),pt(L*.25,f,.02),(2.,L/2,.14),yaw,(.42,.40,.38));g.boxm(g.get('tr',sec(L*.75),'slab'),pt(L*.75,f,.02),(2.,L/2,.14),yaw,(.42,.40,.38))   # footpath outside the truss
            for q in range(6):   # grey mesh fence along the outer edge of the footpath, orange cable ducts behind it
                x0,x1=L*q/6,L*(q+1)/6;m=g.get('tr',sec((x0+x1)/2),'mesh');a,b,c,d=(pt(x0,sg*(hb+2.3),.10),pt(x1,sg*(hb+2.3),.10),pt(x1,sg*(hb+2.3),2.12),pt(x0,sg*(hb+2.3),2.12));m.add([a,b,c,d],[[0,1,2],[0,2,3]],[[0,0],[(x1-x0)/.8,0],[(x1-x0)/.8,2.5],[0,2.5]],MESH)
                for z in(.14,1.15,2.14):bm(x0,sg*(hb+2.3),z,x1,sg*(hb+2.3),z,.05,.07,PALE)
                for z in(.12,.36,.60,.84):bm(x0,sg*(hb+2.46),z,x1,sg*(hb+2.46),z,.15,.15,DUCT)
            for x in np.arange(0,L,p/5):g.prop('mpost',pt(x,sg*(hb+2.3),0)[:2],zD,yaw,k=sec(x))
        for q in range(11):   # floor beams for the road and the rails
            x=q*p;bm(x,-hb-2.35,-.55,x,hb+2.35,-.55,.34,.62,(.40,.39,.37));xb=min(max((q-.5)*p,0),L);bm(xb,-hb,-hl,xb,hb,-hl,.40,.70,(.42,.42,.41))
        for q in range(10):   # frames across the road at every upper joint: a lattice strut, a lighter one below, braces between and knees at the sides
            x=(q+.5)*p;bm(x,-hb,hu-.1,x,hb,hu-.1,.30,.42)
            if 0<q<9:
                bm(x,-hb,hu-.75,x,hb,hu-.75,.10,.95,LACE,'lace');bm(x,-hb,hu-1.45,x,hb,hu-1.45,.16,.20)
                for e in(-1,1):bm(x,e*hb,hu-3.3,x,e*(hb-1.9),hu-1.45,.14,.18)
            if q<9:bm(x,-hb,hu,x+p,hb,hu,.13,.16);bm(x,hb,hu,x+p,-hb,hu,.13,.16)
        for x in(p*.5,L-p*.5):   # portals: a deep pale beam, crossed braces, a strut, knees; a railed perch on top
            bm(x,-hb-.3,hu+.05,x,hb+.3,hu+.05,.62,.95,PALE);bm(x,-hb,hu-2.5,x,hb,hu-2.5,.24,.42,PALE)
            for e in(-1,1):
                bm(x,e*hb,hu-.5,x,0,hu-2.4,.14,.18,PALE);bm(x,0,hu-.5,x,e*hb,hu-2.4,.14,.18,PALE);bm(x,e*hb,hu-4.5,x,e*(hb-2.1),hu-2.6,.20,.24,PALE)
                for v in(-.5,.5):
                    bm(x+v,e*2.1,hu+.5,x+v,e*2.1,hu+1.6,.05,.05,PALE)
                    if e>0:bm(x+v,-2.4,hu+1.58,x+v,2.4,hu+1.58,.05,.05,PALE);bm(x+v,-2.4,hu+1.1,x+v,2.4,hu+1.1,.04,.04,PALE)
        if j:
            for sg in(1,-1):bm(-p*.5-1,sg*hb,hu+.1,p*.5,sg*hb,hu+.1,.16,.2)
        for q in range(4):
            x=L*(q+.5)/4;g.boxm(g.get('tr',sec(x),'slab'),pt(x,0,-.32),(2*hb-.5,L/4+.02,.36),yaw,(.44,.43,.41))
            for o in(-1.6,1.6):g.boxm(g.get('tr',sec(x),'steel'),pt(x,o,-hl+.25),(.34,L/4,.8),yaw,(.36,.36,.35))
            m=g.get('tr',sec(x),'rail');a,b=A+t*(x-L/8),A+t*(x+L/8);v=[[*(q_+n*o),zD-hl+.72] for q_,o in((a,1.7),(a,-1.7),(b,-1.7),(b,1.7))];m.add(v,[[0,1,2],[0,2,3]],[[0,0],[1,0],[1,L/12],[0,L/12]]);m.add([[c[0],c[1],c[2]-.06] for c in v][::-1],[[0,1,2],[0,2,3]],[[0,0],[1,0],[1,L/12],[0,L/12]],(.4,.4,.4))
    rail=lambda o,h:g.boxm
    for sg in(1,-1):   # raised kerb and guard rail between the road and the truss
        c=oc+sg*4.35;m=g.SPAN[1];g.prof(H,'hw','slab',oc+sg*4.4,g.dz[1],[(.55,-.02),(.52,.20),(-.52,.20),(-.60,-.02)],m,c=(.66,.64,.59))
        g.rib(H,'hw','slab',oc+(5.72 if sg>0 else -4.9),g.dz[1]-.13,oc+(4.9 if sg>0 else -5.72),g.dz[1]-.13,m&(sta>TRUSS[0])&(sta<TRUSS[1]),(0,.2),4.,(.50,.48,.45))   # cover between kerb and footpath
        for h in(.46,.78,1.10):g.prof(H,'hw','steel',c,g.dz[1]+h,[(.045,-.055),(.045,.055),(-.045,.055),(-.045,-.055),(.045,-.055)],m,c=(.84,.81,.71))
        g.keep(2.46,m,c,g.dz[1]+.03,'cpost');g.keep(2.46,m&False,c,g.dz[1]+.16,'wpost')
    for s in js:   # piers on wells, and a joint across the road
        c=at(s);i=int(np.searchsorted(sta,s));yaw=g.yawT[i];z=zd(s)-hl-.4;k=min(i//CH,g.NS-1);m=g.get('tr',k,'slab');stadium(m,c,yaw,16,6.4,bed-1,g.zw+2.6,OLD,.8);stadium(m,c,yaw,13.4,3.8,g.zw+2.6,z-1.1,OLD,.35);stadium(m,c,yaw,14.6,4.8,z-1.1,z,(.66,.63,.57))
        w_=g.W_[1][i]-.1;mk=lambda wd,h,c_,mt='slab':g.boxm(g.get('hw',k,mt),[*c,zd(s)-.03+h/2],(w_,wd,.06+h),yaw,c_);mk(1.5,.004,(.70,.69,.65));mk(.34,.012,(.40,.40,.40),'steel');mk(.10,.018,(.05,.05,.05),'plain')   # joint renewed in 2026: concrete bands, steel edges
    for a,b in((SPAN_L[0],TRUSS[0]),(TRUSS[1],SPAN_L[1])):   # short shore spans on plate girders, and their abutments
        m=(sta>=a-.06)&(sta<=b+.06)&~((sta>TRUSS[0]+.06)&(sta<TRUSS[1]-.06))
        for o in(-3.4,0,3.4):g.prof(H,'tr','steel',oc+o,g.dz[1]-2.3,[(.22,0),(.05,.1),(.05,2.2),(-.05,2.2),(-.05,.1),(-.22,0)],m,c=(.46,.46,.45))
        g.rib(H,'hw','slab',oc+5.26,g.dz[1]-.02,oc-5.26,g.dz[1]-.02,(sta>=a-.1)&(sta<=b+.1)&~((sta>TRUSS[0]+.1)&(sta<TRUSS[1]-.1)),(0,2.6),4.,(.66,.64,.59),1)   # deck from rail to rail, just below the tarmac
        g.rib(H,'tr','slab',oc-5.2,g.dz[1]-.3,oc+5.2,g.dz[1]-.3,m,(0,2),4.,(.4,.4,.38));e=a if a==SPAN_L[0] else b;i=int(np.searchsorted(sta,e));z=g.dz[1][i]
        for sg in(1,-1):
            for h in(.12,.36,.60):g.prof(H,'tr','steel',oc+sg*5.32,g.dz[1]+h,[(.075,0),(0,.075),(-.075,0),(0,-.075),(.075,0)],m,c=DUCT)
            g.prof(H,'tr','steel',oc+sg*5.2,g.dz[1]-1.3,[(.06,0),(.06,1.35),(-.06,1.35),(-.06,0),(.06,0)],m,c=(.62,.63,.60))
            for j_ in np.flatnonzero(m)[:-1]:
                for f_ in(0,1.33,2.66):g.boxm(g.get('tr',j_//CH,'steel'),[*(H.X[j_]+H.T[j_]*f_+H.L[j_]*(oc[j_]+sg*5.30)),g.dz[1][j_]-.64],(.10,.09,1.2),g.yawT[j_],(.55,.56,.53))
        g.boxm(g.get('hw',min(i//CH,g.NS-1),'slab'),[*OX[i],z/2+g.hz[i]/2-1.],(13,2.4,z-g.hz[i]+1.2),g.yawT[i],OLD)
        if e!=a:   # steel trestles below the curve that leads off the bridge
            for s_ in(-20.78,-20.34):
                i=int(np.searchsorted(sta,s_));zt=g.dz[1][i]-2.3;zb=float(g.samp(g.ter,*OX[i]));k=i//CH;pq=lambda o,z_:[*(OX[i]+H.L[i]*o),z_];st_=g.get('lw',k,'steel');g.boxm(g.get('lw',k,'slab'),[*OX[i],zb+.4],(10.5,2.2,1.8),g.yawT[i],OLD)
                for o in(-4.3,0,4.3):g.boxm(st_,[*pq(o,(zt+zb)/2)],(.45,.5,zt-zb),g.yawT[i],(.50,.51,.49))
                g.boxm(st_,pq(0,zt-.3),(9.6,.6,.6),g.yawT[i],(.50,.51,.49));zm=(zt+zb)/2+.5
                for o in(-4.3,0):
                    for z0,z1 in((zb+1.2,zm),(zm,zt-.5)):g.beam(st_,pq(o,z0),pq(o+4.3,z1),.14,.14,(.46,.47,.45));g.beam(st_,pq(o,z1),pq(o+4.3,z0),.14,.14,(.46,.47,.45))
                g.beam(st_,pq(-4.3,zm),pq(4.3,zm),.16,.16,(.46,.47,.45))
    for s_,o,sz in((-19.72,-2.2,(4.6,5.2,3.2)),(-19.5,-1.6,(3.4,3.8,2.7)),(-20.35,34.,(3.6,4.2,3.)),(-47.6,oc[int(np.searchsorted(sta,-47.6))]-11.,(4.,4.6,3.))):   # small brick sentry huts at the bridge ends
        x_,i=P(g,s_,o);k=min(i//CH,g.NS-1);t_=float(g.samp(g.ter,*x_));z=t_ if o>20 else max(t_,min(g.dz[1][i],g.dz[-1][i])-1.2);a_,b_,h_=sz
        if z-t_>.6:g.boxm(g.get('lw',k,'slab'),[*x_,(z+t_)/2-.4],(a_+1.4,b_+1.4,z-t_+.8),g.yawT[i],OLD)
        g.boxm(g.get('lw',k,'brick'),[*x_,z+h_/2-.1],(a_,b_,h_+.2),g.yawT[i],(.92,.80,.76),.4);g.boxm(g.get('lw',k,'slab'),[*x_,z+h_+.09],(a_+.9,b_+.9,.18),g.yawT[i],(.60,.52,.46))
        for u,v,w_,d_,q_ in((0,-1,1.,.1,2.1),(.0,1,1.1,.1,1.),(1,.0,.1,1.2,1.),(-1,.0,.1,1.2,1.)):g.boxm(g.get('lw',k,'plain'),[*(x_+H.L[i]*u*(a_/2+.01)+H.T[i]*v*(b_/2+.01)),z+(q_/2 if q_>2 else 1.6)],(w_,d_,q_),g.yawT[i],(.10,.12,.13))
    # the new bridge: a haunched concrete box girder on the same pier lines
    cn=-(g.mi[-1]+W[-1]/2);pr=np.r_[js[0]-4.4,js[0]-2.46,js,js[-1]+1.6];hs=np.interp(pr,sta,H.s);m=g.SPAN[-1];dist=np.min(np.abs(H.s[:,None]-hs[None]),1);dep=3.1+3.3*np.clip(1-dist/61.5,0,1)**1.8;w=W[-1]/2+.72;z=g.dz[-1];c1,c2=(.80,.79,.75),(.66,.66,.63)
    def r(o1,z1,o2,z2,c,mt='wall'):g.rib(H,'br',mt,cn+o1,z+z1,cn+o2,z+z2,m,(0,1),4.,c,1)
    r(w,-.55,w,.03,c1);r(w,.03,w-.4,.03,c1);r(-w+.4,.03,-w,.03,c1);r(w-.4,.03,W[-1]/2-.06,-.012,c1);r(-W[-1]/2+.06,-.012,-w+.4,.03,c1);r(-w,.03,-w,-.55,c1);r(3.9,-1.0,w,-.55,c2);r(-w,-.55,-3.9,-1.0,c2);r(3.3,-dep,3.9,-1.0,c1);r(-3.9,-1.0,-3.3,-dep,c1);r(-3.3,-dep,3.3,-dep,(.5,.5,.48))
    CX=H.X+H.L*cn[:,None]
    for s in pr:
        i=int(np.searchsorted(sta,s));k=min(i//CH,g.NS-1);mm=g.get('br',k,'slab');lo=max(g.samp(g.ter,*CX[i])-1,bed-1);zt=z[i]-dep[i];wet=g.samp(g.river,*CX[i])>.4
        if wet:stadium(mm,CX[i],g.yawT[i],11.5,7.5,lo,g.zw+1.6,CON,.6)
        stadium(mm,CX[i],g.yawT[i],6.8,3.1,g.zw+1.6 if wet else lo,zt-.7,CON,.25);stadium(mm,CX[i],g.yawT[i],7.6,3.8,zt-.7,zt+.02,CON)
        p_=float(np.interp(s,sta,H.s));q=np.array([p_-.14,p_+.14]);at_=lambda v:np.interp(q,H.s,v);Y=np.c_[at_(CX[:,0]),at_(CX[:,1])];Lq=np.c_[at_(H.L[:,0]),at_(H.L[:,1])]*(W[-1][i]/2-.2);zq=at_(z)+.014;g.strip(g.get('dk',k,'dark'),np.c_[Y+Lq,zq],np.c_[Y-Lq,zq],0,1,q-p_,1.)   # the expansion joint, a hand wide
    for e in SPAN_R:i=int(np.searchsorted(sta,e));g.boxm(g.get('hw',min(i//CH,g.NS-1),'slab'),[*CX[i],z[i]/2+g.hz[i]/2-1.],(W[-1][i]+1.6,2.4,z[i]-g.hz[i]+1.),g.yawT[i],CON)
    for sg in(1,-1):g.every(34.,m,cn+sg*(W[-1]/2+.55),z+.3,'lamp1',flip=0. if sg<0 else math.pi,start=0. if sg>0 else 17.)
    r_=np.random.default_rng(9)
    for q in range(16):   # country boats, mostly near the banks
        s=r_.choice([r_.uniform(-44.8,-41.5),r_.uniform(-28,-24.5)]);p,i=P(g,s,r_.choice([-1,1])*r_.uniform(45,190))
        if g.samp(g.river,*p)>.8:g.prop('boat',p,g.zw,r_.uniform(0,6.3),r_.uniform(.8,1.25),k=min(i//CH,g.NS-1))
# ---------- helpers for yards and buildings
def pave(g,a,b,o,p,mt='side',h=.07,c=(1,1,1),st=7.,sd=0):   # draped yard; edges stay below the grass
    k=int(np.clip(np.searchsorted(g.sta,(a+b)/2),0,g.H.n-1))//g.CH
    S=np.linspace(a,b,max(2,int((b-a)*50/st)+1));Q=np.linspace(min(o,p),max(o,p),max(2,int(abs(p-o)/st)+1));v=[];uv=[]
    for s in S:
        i=np.interp(s,g.sta,np.arange(g.H.n));x=np.array([np.interp(i,np.arange(g.H.n),g.H.X[:,q]) for q in(0,1)]);n=g.H.L[int(i)]
        for q in Q:c_=x+n*q;v.append([*c_,g.samp(g.ter,*c_)+h]);uv.append([q/11,s*50/12])
    n=len(Q);f=[[i*n+j+1,i*n+j,(i+1)*n+j,(i+1)*n+j+1] for i in range(len(S)-1) for j in range(n-1)];g.get('sv',k,mt).add(v,g.tri(f),uv,c)
class Site:   # local frame: x along the road (towards Khanapara), y away from it, z up
    def __init__(s,g,a,o,yaw=0.,ob='lm',z=None):
        s.g=g;p,i=P(g,a,o);s.i=i;s.k=min(i//g.CH,g.NS-1);t=g.H.T[i];ca,sa=math.cos(yaw),math.sin(yaw);s.t=np.array([t[0]*ca-t[1]*sa,t[0]*sa+t[1]*ca]);s.n=np.array([-s.t[1],s.t[0]])*(1 if o>0 else -1);s.o=p;s.z=g.samp(g.ter,*p) if z is None else z;s.ob=ob;s.mt='slab';s.yaw=math.atan2(s.t[1],s.t[0])
    def w(s,x,y):return s.o+s.t*x+s.n*y
    def box(s,x,y,z,a,b,c,mt=None,col=(1,1,1),ob=None):s.g.boxm(s.g.get(ob or s.ob,s.k,mt or s.mt),[*s.w(x,y),s.z+z+c/2],(a,b,c),s.yaw,col)
    def quad(s,q,mt,uv=((0,0),(1,0),(1,1),(0,1)),col=(1,1,1),ob=None):   # corners (x, y, z) anticlockwise as seen from the road
        v=[[*s.w(x,y),s.z+z] for x,y,z in q];v=v if np.dot(np.cross([*s.t,0],[*s.n,0]),[0,0,1])<0 else v[::-1];uv=uv if v[0][0]==s.w(*q[0][:2])[0] and v[0][2]==s.z+q[0][2] else uv[::-1];s.g.get(ob or s.ob,s.k,mt).add(v,[[0,1,2],[0,2,3]],uv,col)
    def roof(s,q,mt,uv=((0,0),(1,0),(1,1),(0,1)),col=(1,1,1),up=True):   # sloping sheet with its face up, or down for the lining
        v=np.array([[*s.w(x,y),s.z+z] for x,y,z in q]);f=(np.cross(v[1]-v[0],v[2]-v[0])[2]>0)==up;s.g.get(s.ob,s.k,mt).add(v if f else v[::-1],[[0,1,2],[0,2,3]],uv if f else uv[::-1],col)
    def sign(s,x,y,z,w,h,mt):   # readable from the road
        r=s.g.H.L[s.i]*0+s.t*(1 if s.n@np.array([-s.t[1],s.t[0]])<0 else -1);c=s.w(x,y);a,b=c-r*w/2,c+r*w/2;s.g.get('bb',s.k,mt).add([[*b,s.z+z],[*a,s.z+z],[*a,s.z+z+h],[*b,s.z+z+h]],[[0,1,2],[0,2,3]],[[1,0],[0,0],[0,1],[1,1]][::1] if 0 else [[0,0],[1,0],[1,1],[0,1]])
    def wall(s,x0,x1,y0,y1,z0,z1,mt,col=(1,1,1),bay=3.2,fh=12.8):   # four facades with window textures
        for a,b in(((x0,y0),(x1,y0)),((x1,y0),(x1,y1)),((x1,y1),(x0,y1)),((x0,y1),(x0,y0))):
            n=max(1,round(math.dist(a,b)/bay))/4;s.quad([(*a,z0),(*b,z0),(*b,z1),(*a,z1)],mt,((0,0),(n,0),(n,(z1-z0)/fh),(0,(z1-z0)/fh)),col,ob='lw')
    def park(s,x,y,a,kind,col=None):p=s.w(x,y);s.g.park(p,s.g.samp(s.g.ter,*p)+.06,s.yaw-math.pi/2+a,kind,col)
def copy_site(s,x,y):import copy;q=copy.copy(s);q.o=s.w(x,y);q.z=float(s.g.samp(s.g.ter,*q.o));return q
def vault(s,x0,x1,y0,y1,z,rise,mt='tin',col=(.30,.46,.66),n=10):   # barrel roof along x
    a=np.linspace(0,math.pi,n+1);ym,hw=(y0+y1)/2,(y1-y0)/2;Q=[(ym-hw*math.cos(q),z+rise*math.sin(q)) for q in a];l=(x1-x0)/2.4;m=s.g.get(s.ob,s.k,mt)
    for (ya,za),(yb,zb) in zip(Q,Q[1:]):
        for dz,fl in((0,1),(-.08,-1)):
            v=[[*s.w(x0,ya),s.z+za+dz],[*s.w(x1,ya),s.z+za+dz],[*s.w(x1,yb),s.z+zb+dz],[*s.w(x0,yb),s.z+zb+dz]];nz=np.cross(np.subtract(v[1],v[0]),np.subtract(v[2],v[0]))[2]*fl;m.add(v,[[0,1,2],[0,2,3]] if nz>0 else [[0,2,1],[0,3,2]],[[0,0],[l,0],[l,.6],[0,.6]],col if fl>0 else (.5,.5,.5))
def dome(m,c,r,h,z,col,n=20,k=7,rib=0.):
    v=[];
    for i in range(k+1):
        a=math.pi/2*i/k
        for j in range(n):q=r*math.cos(a)*(1+rib*(j%2));v.append([c[0]+q*math.cos(j*math.tau/n),c[1]+q*math.sin(j*math.tau/n),z+h*math.sin(a)])
    m.add(v,[t for i in range(k) for j in range(n) for t in((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n),(i*n+j,(i+1)*n+(j+1)%n,(i+1)*n+j))],None,col)
def cone(m,c,prof,col,n=16,rib=0.):   # revolved profile of (radius, height)
    v=[[c[0]+r*(1+rib*(j%2))*math.cos(j*math.tau/n),c[1]+r*(1+rib*(j%2))*math.sin(j*math.tau/n),z] for r,z in prof for j in range(n)];k=len(prof)-1
    m.add(v,[t for i in range(k) for j in range(n) for t in((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n),(i*n+j,(i+1)*n+(j+1)%n,(i+1)*n+j))],None,col)
# ---------- the bus terminal and the flyover beside it
def isbt(g):
    r=np.random.default_rng(12);pave(g,K+24.5,K+30.3,24.6,62,'side',.05,(.96,.93,.88));pave(g,K+24.6,K+30.2,62,124,'side',.06,(.92,.90,.86))
    for a,b,o,p,n in((28.35,30.45,25.5,37,34),(24.4,25.3,27,60,12),(28.9,30.3,40,122,46),(24.4,30.4,126,150,70),(25.6,28.2,54,61,9),(32.6,34.3,70,84,18),(35.75,36.3,26,40,7)):   # big shade trees round the terminal
        for _ in range(n):
            c,i=P(g,K+r.uniform(a,b),r.uniform(o,p));g.prop('tree%d'%r.choice([0,3,0,1]),c,g.samp(g.ter,*c)-.1,r.uniform(0,6.3),r.uniform(1.,1.6),k=min(i//g.CH,g.NS-1))
    s=Site(g,K+27.3,72);w=(.93,.92,.88)   # main hall: two storeys, arcade, long blue vault
    s.wall(-62,62,0,26,0,8.6,'flats',w,4.2,12.8);s.box(0,13,8.5,125,27,.5,col=(.70,.69,.66));vault(s,-62.5,62.5,-1.5,27.5,9.,4.6);s.box(0,-3.5,4.6,126,7.4,.35,col=(.90,.89,.86));s.box(0,-7.1,4.3,126,.3,.95,col=(.13,.30,.56))
    for x in np.arange(-60,61,6.):s.box(x,-6.6,0,.5,.5,4.7,col=(.85,.83,.78))
    for x in(-62.4,62.4):   # gable ends under the vault
        a=np.linspace(0,math.pi,9);v=[[*s.w(x,13-14.4*math.cos(q)),s.z+9+4.5*math.sin(q)] for q in a];m=g.get('lm',s.k,'slab')
        for f in(1,-1):m.add(v if f>0 else v[::-1],[[0,i,i+1] for i in range(1,8)],None,w)
    s.box(0,2.5,8.6,26,9,8.,col=(.95,.94,.90));s.box(0,2.5,16.6,28,11,.5,col=(.13,.30,.56))   # raised centre with the name
    s.sign(0,-2.2,10.2,22,4.8,'sign_isbtbig');s.sign(-38,-7.3,4.35,12,.85,'sign_isbtin');s.sign(38,-7.3,4.35,12,.85,'sign_isbtin')
    for row,(y,yaw) in enumerate(((-20,0.),(38,math.pi/2),(58,math.pi/2),(78,math.pi/2))):   # buses in the forecourt and at the bays
        for q,x in enumerate(np.arange(-58,59,14 if row==0 else 5.4)):
            if r.random()<(.62 if row==0 else .85):s.park(x+r.uniform(-.4,.4),y+r.uniform(-.7,.7),yaw+math.pi/2*0+(math.pi if row==2 else 0)+r.normal(0,.02),8,int(r.integers(7)))
    for y in(48,68):   # bay canopies on Y columns
        s.box(0,y,4.7,118,3.4,.22,col=(.86,.87,.86));s.box(0,y,0,118,2.6,.22,col=(.70,.68,.64))
        for x in np.arange(-56,57,8.):s.box(x,y,0,.28,.28,4.8,col=(.35,.45,.55))
    f=Site(g,K+27.7,40);f.wall(-48,48,0,7,0,4.,'shop',(1,1,1),4.,4.);f.box(0,3.5,4.,97,9.5,.7,col=(.94,.93,.90))   # single-storey row with a white canopy along the road
    for x in np.arange(-46,47,8.):f.box(x,-1.,0,.3,.3,4.,col=(.9,.88,.84))
    for x in np.arange(-52,54,2.1):
        if r.random()<.75:f.park(x,-10.5+r.uniform(-.3,.3),math.pi/2*0+r.normal(0,.05),int(r.choice([4,4,4,5,1])))
    for x in np.arange(-70,60,7.):
        if r.random()<.5:f.park(x,-6.4,r.normal(0,.08),int(r.choice([0,2,3,3,6])))
    for x in np.arange(-66,40,6.5):   # tea stalls under parasols
        if r.random()<.6:g.prop('stall',f.w(x,-13.6),f.z,f.yaw+r.normal(0,.2),k=f.k)
    e=Site(g,K+24.9,36)   # entrance arch
    for x in(-9,9):e.box(x,0,0,1.6,1.6,7.6,col=(.90,.86,.76))
    e.box(0,0,7.2,20,1.8,2.2,col=(.13,.30,.56));e.sign(0,-.95,7.35,15,1.9,'sign_isbtin')
    # filling station: a red and white canopy without a brand
    pave(g,K+30.9,K+32.5,24.6,58,'side',.05,(1,.98,.94));s=Site(g,K+31.75,37);s.box(0,0,5.3,40,13,1.,col=(.93,.92,.90))
    for y in(-6.55,6.55):s.box(0,y,5.45,40.2,.12,.34,'plain',(.80,.12,.07));s.box(0,y,5.85,40.2,.10,.16,'plain',(.90,.45,.08))
    for x in(-20.05,20.05):s.box(x,0,5.45,.12,13.1,.34,'plain',(.80,.12,.07))
    for x in(-14,0,14):
        s.box(x,0,0,2.2,8.6,.2,col=(.8,.78,.72))
        for y in(-3.2,3.2):s.box(x,y,0,.55,.55,5.4,col=(.92,.91,.88));s.box(x,y*.45,.2,.7,1.1,1.75,'plain',(.75,.10,.07));s.box(x,y*.45,1.95,.72,1.12,.3,'plain',(.92,.92,.9))
    s.wall(-13,13,15,23,0,3.8,'shop',(1,1,1),4.,4.);s.box(0,19,3.8,27,9.4,.5,col=(.92,.91,.88));s.box(24,-9,0,.5,.5,8.,col=(.6,.6,.6));s.box(24,-9,4.4,2.6,.4,3.8,'plain',(.92,.92,.9));s.box(24,-9.22,6.6,2.4,.06,1.3,'plain',(.80,.12,.07))
    for x,y,a,k in((-14,-3,0,0),(-1,2.2,0,2),(13,-3.4,0,7),(7,4.6,math.pi,1),(-22,6,1.2,4),(18,9,.4,3)):s.park(x+2.2,y,a,k)
    # truck park
    pave(g,K+32.0,K+33.3,24.6,74,'path',.05,(.92,.82,.68));s=Site(g,K+32.6,45)
    for y in(-9,3,15):
        for x in np.arange(-27,29,4.4):
            if r.random()<.8:s.park(x,y+r.uniform(-1,1),math.pi/2*(1 if r.random()<.5 else -1)+r.normal(0,.05),int(r.choice([7,7,7,9,6])))
    # pale gateway of the campus across the road
    s=Site(g,K+35.35,-36)
    for x in(-5.2,5.2):s.box(x,0,0,1.7,1.7,6.2,'plain',(.86,.80,.70));s.box(x,0,6.2,2.1,2.1,.5,'plain',(.70,.48,.38))
    s.box(0,0,5.4,12.6,1.5,1.4,'plain',(.86,.80,.70));y=.8
    for sg in(1,-1):s.quad([(-6.6,sg*y,6.8),(6.6,sg*y,6.8),(2.,sg*y,9.0),(-2.,sg*y,9.0)] if sg<0 else [(6.6,sg*y,6.8),(-6.6,sg*y,6.8),(-2.,sg*y,9.0),(2.,sg*y,9.0)],'plain',col=(.86,.80,.70))
    s.quad([(-6.6,-y,6.8),(-2,-y,9.),(-2,y,9.),(-6.6,y,6.8)],'plain',col=(.62,.36,.28));s.quad([(6.6,y,6.8),(2,y,9.),(2,-y,9.),(6.6,-y,6.8)],'plain',col=(.62,.36,.28));s.quad([(-2,-y,9),(2,-y,9),(2,y,9),(-2,y,9)],'plain',col=(.62,.36,.28));places.label(s,'rgu_gate',0,-1.12,5.35,12.4)
# ---------- Khanapara
def khanapara(g):
    r=np.random.default_rng(21);pave(g,K+219.8,K+222.4,g.ED[1][int(np.searchsorted(g.sta,K+221))]+8.,42,'side',.04,(.97,.93,.88))
    s=Site(g,K+221.2,31)   # waiting cars, vans and autos on the left of the junction
    for y,ks in((-6,[4,4,5,3]),(0,[3,3,0,2]),(6.4,[0,2,3,6])):
        for x in np.arange(-58,48,2.6 if y else 2.2):
            if r.random()<.62:s.park(x,y+r.uniform(-.3,.3),math.pi/2+r.normal(0,.06),int(r.choice(ks)))
    for x in np.arange(-60,50,8.):
        if r.random()<.7:g.prop('stall',s.w(x,12.4),g.samp(g.ter,*s.w(x,12.4)),s.yaw+r.normal(0,.2),k=s.k)
    p=s.w(-30,9);g.prop('mast',p,g.samp(g.ter,*p)-.1,0.,1.1,k=s.k)
    s=Site(g,K+218.6,-31)   # two-wheelers and cars in front of the hospital
    for y,ks in((-4.5,[1]),(-1.6,[1]),(4.4,[0,2,4])):
        for x in np.arange(-70,75,1.05 if y<0 else 2.7):
            if r.random()<.6:s.park(x,y+r.uniform(-.2,.2),math.pi/2+r.normal(0,.08),int(r.choice(ks)))
    c,i=P(g,K+232.95,0);c=np.array([382271.-g.O[0],2889444.5-g.O[1]]);z=g.samp(g.ter,*c);k=min(i//g.CH,g.NS-1);m=g.get('lm',k,'slab');cone(m,c,[(18.6,z-.4),(18.6,z+.32),(18.2,z+.34),(0,z+.36)],(.80,.78,.72),40)   # the roundabout under the flyover
    for rr,gap in((16.8,1.1),(12.5,1.4)):
        for a in np.arange(0,math.tau,gap/rr):
            p=c+np.array([math.cos(a),math.sin(a)])*rr
            if abs(g.lat(p)[1][0])>9.6 or rr>14 and abs(g.lat(p)[1][0])>9.6:g.prop('shrub',p,z+.3,a,r.uniform(.7,1.),k=k)
    for a in(.9,4.1):p=c+np.array([math.cos(a),math.sin(a)])*14.6;g.prop('mast',p,z+.2,0.,1.05,k=k)
    for a in np.arange(K+214.6,K+216.4,.09):   # cars left under the trees on the verge
        if r.random()<.5:i=int(np.searchsorted(g.sta,a));g.park(g.H.X[i]+g.H.L[i]*(g.ED[1][i]+3.4),g.hz[i]+.02,g.yawT[i]+r.normal(0,.06),int(r.choice([0,2,3])))
def build(G):
    g=NSp(**G);g.G_=G;saraighat(g);jalukbari.build(g);isbt(g);khanapara(g);places.build(g,sys.modules[__name__]);temple.build(g,sys.modules[__name__]);hubs.build(g,sys.modules[__name__]);approach.build(g,sys.modules[__name__]);amingaon.build(g,sys.modules[__name__])
def keep_clear(G):
    g=NSp(**G);pg=[shapely.Polygon([P(g,a,o)[0] for a,o in q]) for q in CLEAR]+G.get('GARD',[])+[G['LOOP']]+[shapely.Point(382271.-g.O[0],2889444.5-g.O[1]).buffer(27)]
    s,e=np.searchsorted(g.sta,[K+219.6,K+222.6]);pg.append(shapely.Polygon([g.H.X[i]+g.H.L[i]*o for i,o in((s,12),(e,12),(e,46),(s,46))]));u=shapely.union_all(pg);shapely.prepare(u);return lambda p:shapely.contains_xy(u,*np.atleast_2d(p).T)
