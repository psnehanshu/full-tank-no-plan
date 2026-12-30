"""The player's car: a Tata Indigo sedan. Its curves and outlines were measured on the real car (cameras of three photos solved,
then one smooth surface fitted to all three outlines, to about 3 mm). models.py calls build(globals()).  y is forward, x right, z up, metres."""
import bpy,math,numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from scipy.interpolate import PchipInterpolator as PI,CubicSpline as CS
MATS=['paint','glass','dark','lamp','tail','chrome','plate','amber'];PAINT,GLASS,DARK,LAMP,TAIL,CHROME,PLATE,AMBER=range(8)
FY,RY=1.285,-1.165;WR=.292
# ---- the surface: each curve is (positions, values)
K=dict(
 W=([-2.1,-1.9,-1.7,-1.4,-1.0,-.5,0,.5,.9,1.285,1.6,1.8,2.0,2.1],[.670,.719,.746,.758,.768,.781,.796,.806,.796,.778,.762,.750,.701,.671]),   # half width along the car
 B=([.2,.35,.5,.62,.75,.9,1.0,1.1],[.064,.034,.016,.0073,.0159,.0365,.050,.0643]),   # how the flank curves in with height
 T=([-2.1,-1.95,-1.8,-1.6,-1.4,-1.0,-.4,.3,.8,1.0,1.2,1.4,1.6,1.75,1.9,2.0,2.1],[1.0246,1.0773,1.0942,1.1089,1.1183,1.0742,1.041,1.0127,1.0196,1.0139,.9952,.9617,.9093,.8547,.7762,.7106,.6439]),   # boot, waist, bonnet
 C=([-2.1,-1.6,-1.3,-.5,.5,1.0,1.5,1.8,2.1],[.002,.0339,.0676,.0709,.1004,.1359,.1889,.2296,.2674]),   # their crown
 F=([.18,.26,.34,.42,.50,.56,.62,.70,.78,.88],[1.9938,2.0446,2.0687,2.0757,2.0829,2.0732,2.0402,2.0041,1.9718,1.9184]),f=([.2,.6,.9],[.4252,.4593,.4169]),   # nose, its curve in plan
 R=([.25,.33,.45,.56,.62,.68,.80,.92,1.02,1.1],[-1.9278,-1.9807,-2.0433,-2.0701,-2.0715,-2.0392,-2.0267,-2.0095,-1.9815,-1.9511]),r=([.3,.65,1.0],[.1869,.1987,.2129]),   # tail
 Z=([-2.1,-1.5,-1.2,1.0,1.4,1.75,2.1],[.3679,.3227,.2339,.2409,.2467,.2328,.2557]),   # underside
 c=([-1.7,-1.5,-1.35,-1.2,-1.05,-.9,-.7,-.45,-.15,.1,.3,.45,.6,.8,1.0,1.2,1.35],[.9366,1.0659,1.1748,1.3014,1.4136,1.466,1.4956,1.5036,1.4975,1.4858,1.4609,1.4099,1.3355,1.2131,1.084,.9366,.82]),k=([-1.4,-.9,-.3,.3,.7,1.1],[.0853,.0729,.0640,.0748,.0866,.0866]),   # screens and roof
 G=([-1.6,-1.2,-.8,-.3,.3,.8,1.2],[.728,.7475,.7455,.7302,.716,.7143,.7104]),S=([.98,1.1,1.25,1.4,1.55],[.0114,.0436,.0962,.1522,.2312]))   # cabin width, how it leans in
class Q:
    def __init__(s,k,v):s.a,s.b=k[0],k[-1];s.p=PI(k,v);s.q=s.p.derivative()
    def __call__(s,x):return s.p(np.clip(x,s.a,s.b))
    def d(s,x):return s.q(np.clip(x,s.a,s.b))
q={n:Q(*v) for n,v in K.items()}
def smax(a,b,k):h=np.maximum(k-np.abs(a-b),0)/k;return np.maximum(a,b)+h**3*k/6
CREASE=PI([.95,1.094,1.40,1.67,1.83,1.93],[.668,.653,.584,.507,.450,.405])
def g(P):   # below zero inside the body
    P=np.asarray(P,float);x,y,z=np.abs(P[...,0]),P[...,1],P[...,2];v=np.minimum(x,1.0)
    lip=.011*sum(np.exp(-((np.hypot(y-c,z-.30)-.352)/.036)**2) for c in(FY-.02,RY-.005))*(z>.1)   # rolled wheel-arch edges
    fl=x-(q['W'](y)-q['B'](z)+lip);cr=.0075*(np.tanh((CREASE(np.clip(y,.95,1.93))-x)/.012)*.5+.5)*np.clip((y-.98)/.12,0,1)   # bonnet creases
    tp=(z-(q['T'](y)-q['C'](y)*v**2*(.6+.8*v**2)+cr-.004))/np.sqrt(1+q['T'].d(y)**2);fr=(y-(q['F'](z)-q['f'](z)*v**2*(.7+.6*v**2)))/np.sqrt(1+q['F'].d(z)**2+(.8*v)**2);rr=(q['R'](z)+q['r'](z)*v**2*(.7+.6*v**2)-y)/np.sqrt(1+q['R'].d(z)**2+(.5*v)**2)
    bo=smax(smax(smax(smax(fl,fr,.22),rr,.176),tp,.13),(q['Z'](y)-z)/np.sqrt(1+q['Z'].d(y)**2),.07)
    cs=(x-(q['G'](y)-q['S'](z)))/np.sqrt(1+q['S'].d(z)**2);ct=(z-(q['c'](y)-q['k'](y)*v**2*(.6+1.2*v**2)))/np.sqrt(1+q['c'].d(y)**2)
    ca=np.maximum(np.maximum(smax(cs,ct,.16),.80-z),np.maximum(y-1.30-(1.05-z)*.5,-1.62-y));return -smax(-bo,-ca,.10)
def normal(P,h=.0015):
    P=np.asarray(P,float);N=np.stack([g(P+e)-g(P-e) for e in np.eye(3)*h],-1);N[np.abs(P[...,0])<1e-6,0]=0;return N/np.maximum(np.linalg.norm(N,axis=-1,keepdims=True),1e-9)
def cast(o,d,far=1.6,n=161):   # first point of the surface along rays from outside
    o=np.atleast_2d(np.asarray(o,float));d=np.broadcast_to(np.asarray(d,float),o.shape);t=np.linspace(0,far,n);G=g(o[:,None]+d[:,None]*t[None,:,None]);a=np.arange(len(o));i=np.where((G<0).any(1),(G<0).argmax(1),np.abs(G).argmin(1));lo,hi=t[np.maximum(i-1,0)],t[i]
    for _ in range(26):
        m=(lo+hi)/2;s=g(o+d*m[:,None])<0;hi=np.where(s,m,hi);lo=np.where(s,lo,m)
    return o+d*hi[:,None]
def side(l):return [tuple(p) for p in cast([(1.3,y,z) for y,z in l],(-1,0,0),1.2)]   # outlines given in one view, laid on the surface
def front(l):return [tuple(p) for p in cast([(x,2.6,z) for x,z in l],(0,-1,0))]
def back(l):return [tuple(p) for p in cast([(x,-2.6,z) for x,z in l],(0,1,0))]
def top(l):return [tuple(p) for p in cast([(x,y,1.7) for x,y in l],(0,0,-1),1.2)]
# ---- cutting outlines into the mesh
def curve(P,corners=(),closed=False,tol=.0009):   # smooth line through points, sharp only at the given corners
    P=np.array(P,float);n=len(P)
    if closed:
        s=corners[0] if corners else 0;P=np.r_[P[s:],P[:s+1]];co=sorted({(c-s)%n for c in corners}|{0,n})
    else:co=sorted({0,n-1,*corners})
    out=[]
    for a,b in zip(co,co[1:]):
        R=P[a:b+1];t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R,axis=0),axis=1)**.7)]
        if len(R)>2:D=CS(t,R,bc_type='periodic' if closed and not corners else 'natural')(np.linspace(0,t[-1],max(12,int(np.linalg.norm(np.diff(R,axis=0),axis=1).sum()/.008))))
        else:D=np.linspace(R[0],R[1],max(2,int(np.linalg.norm(R[1]-R[0])/.10)+1))
        keep=[0,len(D)-1];st=[(0,len(D)-1)]
        while st:
            i,j=st.pop()
            if j-i<2:continue
            u=D[j]-D[i];L=np.linalg.norm(u);X=D[i+1:j]-D[i];e=np.linalg.norm(X-np.outer(X@u,u)/max(L*L,1e-12),axis=1);k=e.argmax()
            if e[k]>tol or L>.16:k+=i+1;keep.append(k);st+=[(i,k),(k,j)]
        out+=[D[i] for i in sorted(keep)][:-1]
    return np.array(out if closed else out+[P[-1]])
def offset(p,w,closed=True):   # move a flat line sideways (to its left)
    a=np.roll(p,1,0) if closed else np.r_[p[:1]*2-p[1:2],p[:-1]];b=np.roll(p,-1,0) if closed else np.r_[p[1:],p[-1:]*2-p[-2:-1]];u=p-a;v=b-p;u/=np.linalg.norm(u,axis=1,keepdims=True);v/=np.linalg.norm(v,axis=1,keepdims=True);n=np.stack([-u[:,1]-v[:,1],u[:,0]+v[:,0]],1);n/=np.linalg.norm(n,axis=1,keepdims=True)
    return p+n*w/np.maximum(np.abs(n[:,0]*-u[:,1]+n[:,1]*u[:,0]),.35)[:,None]
def area(p):x,y=p[:,0],p[:,1];return .5*np.sum(x*np.roll(y,-1)-y*np.roll(x,-1))
class Shell:
    def __init__(s,V,F):s.V=np.array(V,float);s.F=F;s.m=[PAINT]*len(F);s.t=['']*len(F)
    def basis(s,d):d=np.array(d,float)/np.linalg.norm(d);u=np.cross([0,0,1] if abs(d[2])<.99 else [0,1,0],d);u/=np.linalg.norm(u);return d,np.stack([u,np.cross(d,u)],1)   # u x w = d
    def cut(s,d,feats,face=.12,only=None):   # feats: (points, material, tag, kind, width, corners); kinds: area, seam (a thin line), guide (only adds edges)
        d,B=s.basis(d);polys=[];meta=[]
        for P,mi,tag,kind,w,co in feats:
            cl=kind in('area','inset');p=curve(P,co,cl)@B
            if cl:
                if area(p)<0:p=p[::-1]
                if kind=='inset':p=offset(p,w)
                polys.append(p)
            else:
                a,b=offset(p,w/2,False),offset(p,-w/2,False);r=np.r_[b,a[::-1]];polys.append(r if area(r)>0 else r[::-1])
            meta.append((mi,tag))
        lo=np.min([p.min(0) for p in polys],0)-.10;hi=np.max([p.max(0) for p in polys],0)+.10;N=normal(s.V)
        idx=[i for i,f in enumerate(s.F) if (c:=s.V[f].mean(0)@B).min()>-9 and (c>lo).all() and (c<hi).all() and (N[f]@d).min()>face and (only is None or only(s.V[f].mean(0)))]
        vm={};vs=[];F2=[]
        for i in idx:
            for v in s.F[i]:
                if v not in vm:vm[v]=len(vs);vs.append(v)
            f=[vm[v] for v in s.F[i]];F2.append(f)
        P2=[s.V[v]@B for v in vs];nb=len(F2);nv=len(vs)
        for p in polys:F2.append(list(range(len(P2),len(P2)+len(p))));P2+=list(p)
        ov,_,of,oi,_,og=delaunay_2d_cdt([Vector(p) for p in P2],[],F2,1,1e-6,True);new=[None]*len(ov);home={}
        for f,o in zip(of,og):
            b=[k for k in o if k<nb]
            if b:
                for v in f:home.setdefault(v,b[0])
        add=[];rows=[]
        for v,o in enumerate(oi):
            b=[k for k in o if k<nv]
            if b:new[v]=vs[b[0]]
            elif v in home:
                f=s.V[s.F[idx[home[v]]]];n=np.cross(f[1]-f[0],f[2]-f[0]);n=n if n@d>1e-9 else d;p=B@np.array(ov[v]);new[v]=len(s.V)+len(rows);rows.append(p+d*((f[0]-p)@n/(d@n)));add.append(v)
        if rows:   # settle new points on the true surface
            R=np.array(rows)
            for _ in range(8):
                G=g(R);R=R-d*np.clip(G/np.maximum(normal(R)@d,.15),-.02,.02)[:,None]
            R[np.abs(R[:,0])<2e-5,0]=0;s.V=np.r_[s.V,R]
        dead=set(idx);F=[];M=[];T=[]
        for i,f in enumerate(s.F):
            if i not in dead:F.append(f);M.append(s.m[i]);T.append(s.t[i])
        for f,o in zip(of,og):
            b=[k for k in o if k<nb]
            if not b:continue
            m,t=s.m[idx[b[0]]],s.t[idx[b[0]]]
            for k in sorted(o):
                if k>=nb and meta[k-nb][0] is not None:m,t=meta[k-nb]
            F.append([new[v] for v in f]);M.append(m);T.append(t)
        s.F,s.m,s.t=F,M,T
    def drop(s,tag):k=[i for i,t in enumerate(s.t) if t!=tag];s.F=[s.F[i] for i in k];s.m=[s.m[i] for i in k];s.t=[s.t[i] for i in k]
    def mirror(s):   # the other half, welded along the middle
        n=len(s.V);mp=np.arange(n)+n;mid=np.abs(s.V[:,0])<1e-6;mp[mid]=np.arange(n)[mid];s.V=np.r_[s.V,s.V*[-1,1,1]];s.F=s.F+[[int(mp[v]) for v in f[::-1]] for f in s.F];s.m=s.m*2;s.t=s.t*2
def shell():
    zs=lambda y:.56+.06*np.clip((1.4-y)/2.8,0,1)
    def section(y,n,phi=0.,yc=None):   # points round half a section, evenly spaced along it and closer where it bends
        A=np.linspace(-np.pi/2,np.pi/2,361);d=np.stack([np.cos(A)*np.cos(phi),np.full_like(A,np.sin(phi)),np.sin(A)*np.cos(phi)],1);o=np.array([0,y,zs(y)]);P=out(o,d);return A,P
    def out(o,d):
        t=np.linspace(.05,1.5,59);G=g(o+d[:,None]*t[None,:,None])<0;i=len(t)-1-G[:,::-1].argmax(1);lo=t[i];hi=t[np.minimum(i+1,len(t)-1)]
        for _ in range(26):m=(lo+hi)/2;s=g(o+d*m[:,None])<0;lo=np.where(s,m,lo);hi=np.where(s,hi,m)
        return o+d*lo[:,None]
    def even(P,n):
        s=np.linalg.norm(np.diff(P,axis=0),axis=1);u=np.diff(P,axis=0)/np.maximum(s,1e-9)[:,None];b=np.r_[0,np.arccos(np.clip((u[1:]*u[:-1]).sum(1),-1,1))];w=np.r_[0,np.cumsum(s/s.sum()+.55*b/max(b.sum(),1e-9))];return np.interp(np.linspace(0,w[-1],n),w,np.arange(len(w)))
    n=33;E=1.40;Y=np.unique(np.r_[np.linspace(-E,E,45),np.linspace(.25,.55,8),np.linspace(-1.15,-.75,9)].round(4));Y=Y[np.r_[True,np.diff(Y)>.012]];S=[];AA=[]
    for y in Y:
        A,P=section(y,n);a=np.interp(even(P,n),np.arange(361),A);AA.append(a)
    AA=np.array(AA);AA[1:-1]=(AA[:-2]+2*AA[1:-1]+AA[2:])/4
    for y,a in zip(Y,AA):d=np.stack([np.cos(a),0*a,np.sin(a)],1);S.append(out(np.array([0,y,zs(y)]),d))
    def cap(y,a,sg,m=15):
        ph=np.linspace(0,np.pi/2,121);o=np.array([0,y,zs(y)]);D=np.stack([np.outer(np.cos(ph),np.cos(a)),sg*np.repeat(np.sin(ph)[:,None],len(a),1),np.outer(np.cos(ph),np.sin(a))],-1);P=out(o,D.reshape(-1,3)).reshape(121,len(a),3);I=np.mean([even(P[:,j],m) for j in range(len(a))],0);ph2=np.interp(I,np.arange(121),ph)
        D=np.stack([np.outer(np.cos(ph2),np.cos(a)),sg*np.repeat(np.sin(ph2)[:,None],len(a),1),np.outer(np.cos(ph2),np.sin(a))],-1);return list(out(o,D.reshape(-1,3)).reshape(m,len(a),3)[1:])
    rows=cap(Y[0],AA[0],-1)[::-1]+S+cap(Y[-1],AA[-1],1);V=np.array(rows);V[:,0,0]=V[:,-1,0]=0;h=len(rows);V=V.reshape(-1,3);V[np.abs(V[:,0])<1e-6,0]=0;F=[]
    first=np.arange(n);last=np.arange(n)+(h-1)*n;same={int(v):0 for v in first};same.update({int(v):int(last[0]) for v in last})   # the poles are single points
    for i in range(h-1):
        for j in range(n-1):
            f=[same.get(v,v) for v in(i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1)];f=[v for k,v in enumerate(f) if v!=f[k-1]]
            if len(f)>2:F.append(f[::-1])
    sh=Shell(V,F);c=sh.V[F[len(F)//2]];nn=np.cross(c[1]-c[0],c[2]-c[0])
    if nn@normal(c[:1])[0]<0:sh.F=[f[::-1] for f in F]
    return sh
# ---- the car's own lines, read off the photos (side: y,z   front and back: x,z   screens: x,y)
ARCHF=[(1.612,.20),(1.603,.30),(1.591,.352),(1.567,.447),(1.531,.525),(1.485,.582),(1.412,.626),(1.317,.652),(1.210,.656),(1.115,.632),(1.044,.585),(.975,.488),(.941,.404),(.918,.30),(.910,.20)]
ARCHR=[(-.800,.20),(-.803,.28),(-.812,.344),(-.839,.418),(-.912,.541),(-.985,.603),(-1.089,.641),(-1.196,.650),(-1.334,.636),(-1.422,.581),(-1.494,.485),(-1.523,.406),(-1.536,.311),(-1.538,.20)]
def body():
    s=shell();A,S,X='area','seam','inset';D=DARK
    s.cut((.6,0,.8),[([(.653,1.678,.791),(.667,1.509,.851),(.669,1.366,.895),(.670,1.222,.935),(.675,1.047,.985),(.674,1.022,.996)],D,'',S,.006,())]+[([(CREASE(y)+o,y,1) for y in np.linspace(1.02,1.90,9)],None,'','guide',.0004,()) for o in(-.024,-.008,.008,.024)],.3)
    el=lambda y,z,a,b,n=14:side([(y+a*math.cos(t),z+b*math.sin(t)) for t in np.arange(n)*math.tau/n])
    s.cut((1,0,0),[
        (side([(.891,.904),(.891,.720),(.880,.565),(.865,.449),(.849,.386),(.812,.351),(.749,.345),(.314,.349),(-.129,.360)]),D,'',S,.006,()),
        (side([(-.129,.360),(-.371,.360),(-.680,.364),(-.738,.380),(-.778,.422),(-.803,.480),(-.852,.581),(-.892,.650),(-.984,.766),(-1.024,.849),(-1.045,.938),(-1.063,1.019),(-1.076,1.111),(-1.063,1.192),(-1.003,1.286),(-.916,1.381),(-.836,1.438)]),D,'',S,.006,()),
        (side([(-.205,1.466),(-.185,1.31),(-.165,1.14),(-.148,.95),(-.142,.80),(-.135,.56),(-.131,.36)]),D,'',S,.006,()),
        (side([(.350,1.400),(.277,1.422),(.129,1.449),(-.087,1.466),(-.423,1.473),(-.652,1.463),(-.836,1.438)]),D,'',S,.007,()),
        (side([(1.75,.616),(1.623,.615),(1.483,.616),(1.40,.622)]),D,'',S,.006,()),(side([(-1.345,.648),(-1.375,.665),(-1.414,.673),(-1.641,.684),(-1.881,.692)]),D,'',S,.006,()),
        (side([(1.024,.712),(.934,.711),(.934,.681),(1.025,.678)]),LAMP,'',A,0,(0,1,2,3)),(el(.022,.852,.100,.030),PAINT,'hand',A,0,()),(el(-.855,.905,.100,.030),PAINT,'hand',A,0,()),
        (side([(.925,.935),(.915,.966),(.895,.988),(.800,1.067),(.699,1.139),(.607,1.198),(.507,1.257),(.396,1.323),(.283,1.373),(.181,1.398),(.037,1.416),(-.137,1.424),(-.072,.967),(.074,.956),(.312,.940),(.562,.929),(.731,.918),(.888,.905)]),D,'',A,0,(11,12)),
        (side([(-.233,1.423),(-.400,1.420),(-.598,1.417),(-.719,1.409),(-.795,1.385),(-.860,1.335),(-.925,1.260),(-.970,1.200),(-.988,1.146),(-.974,1.107),(-.932,1.068),(-.877,1.043),(-.780,1.018),(-.692,1.005),(-.494,.992),(-.213,.976)]),D,'',A,0,(0,15)),
        (side([(.672,1.135),(.600,1.183),(.500,1.243),(.390,1.307),(.280,1.356),(.180,1.382),(.037,1.401),(-.119,1.409),(-.090,.983),(.074,.972),(.312,.956),(.562,.945),(.655,.941)]),GLASS,'glass',A,0,(0,7,8,12)),
        (side([(-.249,1.408),(-.400,1.405),(-.598,1.402),(-.708,1.396),(-.720,1.249),(-.694,1.020),(-.494,1.007),(-.229,.992)]),GLASS,'glass',A,0,(0,3,5,7)),
        (side([(-.736,1.389),(-.785,1.370),(-.848,1.323),(-.912,1.250),(-.956,1.193),(-.972,1.146),(-.960,1.114),(-.924,1.081),(-.872,1.057),(-.780,1.033),(-.716,1.023),(-.742,1.249)]),GLASS,'glass',A,0,(0,10)),
        (side(ARCHF)+[(.76,.90,.02),(.76,1.62,.02)],D,'arch',A,0,(0,14,15,16)),(side(ARCHR)+[(.76,-1.55,.02),(.76,-.79,.02)],D,'arch',A,0,(0,13,14,15))],.02)
    lamp=[(.653,1.678,.791),(.686,1.683,.765),(.701,1.702,.732),(.709,1.740,.667),(.706,1.762,.634),(.685,1.800,.624),(.639,1.852,.620),(.575,1.903,.616),(.495,1.945,.615),(.432,1.970,.616),(.371,1.989,.617),(.385,1.956,.663),(.404,1.925,.700),(.440,1.887,.731),(.495,1.831,.762),(.559,1.769,.782),(.619,1.710,.791)]
    d=np.array([.55,.80,.20]);dn,B=s.basis(d);disc=lambda c,r,n=18:[tuple(np.array(c)+B@np.array([math.cos(t),math.sin(t)])*r) for t in np.arange(n)*math.tau/n]
    a,b=(.632,1.806,.702),(.468,1.907,.690);sel=lambda c:c[1]>1.55 and c[2]>.5
    s.cut(d,[(lamp,D,'lampgap',A,0,(0,10)),(lamp,CHROME,'lamp',X,.007,(0,10)),([(.682,1.712,.752),(.647,1.764,.741),(.587,1.821,.734),(.532,1.859,.731),(.479,1.887,.727),(.436,1.904,.722)],LAMP,'lamp',S,.007,())]+[(disc(c,r),m,'lamp',A,0,()) for c in(a,b) for r,m in((.054,D),(.047,LAMP),(.030,CHROME),(.018,LAMP))],.12,sel)
    s.cut((0,.94,.34),[([(.404,1.925,.700),(.398,1.912,.722),(.386,1.904,.7315)],D,'',S,.006,()),
        (front([(0,.7375),(.15,.736),(.30,.733),(.383,.730),(.386,.708),(.30,.7105),(.155,.713),(0,.716)]),CHROME,'',A,0,(0,3,4,7)),(front([(0,.716),(.155,.713),(.30,.7105),(.381,.707),(.366,.680),(.342,.650),(.298,.619),(.229,.600),(.118,.590),(0,.587)]),CHROME,'',A,0,(0,3,9)),
        (front([(0,.708),(.155,.706),(.30,.703),(.364,.699),(.350,.676),(.328,.652),(.288,.629),(.222,.612),(.115,.602),(0,.599)]),D,'grille',A,0,(0,3,9))],.12,lambda c:c[1]>1.6)
    s.cut((0,1,0),[(front([(0,.426),(.15,.426),(.30,.422),(.42,.417),(.50,.410),(.562,.395),(.600,.367),(.614,.338),(.600,.318),(.565,.309),(.488,.306),(.40,.309),(.30,.313),(.15,.3155),(0,.317)]),D,'dam',A,0,(0,14))],.12,lambda c:c[1]>1.6)
    s.cut((0,.55,.83),[(top([(0,.424),(.167,.420),(.35,.395),(.527,.347),(.551,.613),(.594,.814),(.645,.990),(.655,1.035),(.631,1.069),(.52,1.100),(.40,1.127),(.20,1.148),(0,1.158)]),D,'',A,0,(0,3,7,12)),
        (top([(0,.440),(.167,.437),(.34,.414),(.500,.372),(.526,.613),(.568,.800),(.612,.955),(.47,1.010),(.293,1.045),(0,1.062)]),GLASS,'glass',A,0,(0,3,6,9))],.12,lambda c:.2<c[1]<1.35)
    s.cut((0,-.62,.78),[(top([(0,-.985),(.15,-.988),(.318,-1.003),(.44,-1.018),(.500,-1.030),(.522,-1.060),(.540,-1.100),(.578,-1.190),(.614,-1.334),(.632,-1.425),(.58,-1.458),(.437,-1.487),(.25,-1.497),(0,-1.503)]),D,'',A,0,(0,9,13)),
        (top([(0,-1.003),(.15,-1.006),(.315,-1.021),(.43,-1.036),(.482,-1.048),(.500,-1.075),(.518,-1.115),(.553,-1.200),(.588,-1.335),(.602,-1.405),(.56,-1.435),(.43,-1.462),(.25,-1.475),(0,-1.481)]),GLASS,'glass',A,0,(0,9,13))],.12,lambda c:-1.75<c[1]<-.85)
    s.cut((.25,-.10,.96),[([(.622,-1.815,1.072),(.638,-1.667,1.087),(.637,-1.52,1.10),(.632,-1.43,1.106)],D,'',S,.006,())],.3)
    guide=lambda f,zs,w:[(f([(x,z) for x in np.linspace(0,w,6)]),None,'','guide',.0004,()) for z in zs]
    s.cut((0,1,0),guide(front,(.475,.505,.535,.565,.592),.56),.3,lambda c:c[1]>1.6);s.cut((0,-1,0),guide(back,(.565,.600,.630,.655,.680),.40),.3,lambda c:c[1]<-1.6)
    tail=[(.620,-1.822,1.072),(.591,-1.868,1.058),(.564,-1.918,1.012),(.530,-1.954,.940),(.489,-1.980,.840),(.431,-2.004,.710),(.574,-1.974,.704),(.699,-1.879,.693),(.707,-1.839,.763),(.708,-1.790,.835),(.703,-1.769,.888),(.693,-1.780,.953),(.671,-1.804,1.019),(.644,-1.816,1.058)]
    s.cut((.62,-.78,.10),[(tail,D,'',A,0,(5,7)),(tail,TAIL,'',X,.006,(5,7)),([(.548,-1.945,.955),(.664,-1.835,.950),(.688,-1.800,.885),(.676,-1.862,.850),(.505,-1.975,.848)],LAMP,'',A,0,(0,1,3,4))],.12,lambda c:c[1]<-1.5 and c[2]>.5)
    s.cut((0,-1,.05),[(back([(0,.970),(.25,.969),(.418,.965),(.395,.916),(.361,.826),(.340,.785),(.318,.764),(.280,.7485),(.145,.744),(0,.743)]),CHROME,'',A,0,(0,2,9)),(back([(0,.922),(.380,.918),(.350,.828),(.328,.790),(.305,.772),(.272,.760),(.145,.756),(0,.755)]),D,'plate',A,0,(0,1,7)),
        (back([(0,.732),(.15,.729),(.30,.721),(.431,.7085)]),D,'',S,.006,()),(back([(0,.436),(.30,.440),(.44,.446),(.50,.434),(.580,.392)]),D,'',S,.006,())],.12,lambda c:c[1]<-1.6)
    s.cut((0,0,-1),[([(x,y,.2) for x,y in((0,1.88),(.15,1.87),(.30,1.83),(.44,1.74),(.55,1.60),(.60,1.30),(.62,.90),(.62,-.80),(.60,-1.20),(.56,-1.50),(.45,-1.68),(.30,-1.76),(.15,-1.79),(0,-1.80))],D,'',A,0,(0,6,7,13))],.5)
    N0=normal(s.V);cen=[s.V[f].mean(0) for f in s.F]   # underneath: dark, and open above the wheels
    for i,f in enumerate(s.F):
        if N0[f].mean(0)[2]<-.975 and cen[i][0]>.44 and min(abs(cen[i][1]-1.26),abs(cen[i][1]+1.17))<.37:s.t[i]='gone'
        elif N0[f].mean(0)[2]<-.60 and min(abs(cen[i][1]-1.26),abs(cen[i][1]+1.17))<.34:s.t[i]='gone'
    s.drop('gone');return s
DEEP=dict(grille=.030,dam=.040,plate=.016,glass=.005,hand=.007)
def solid(s):   # recesses, wheel wells, then the mirrored half; returns vertices, faces, materials and a normal per corner
    V=[tuple(v) for v in s.V];N=[tuple(n) for n in normal(s.V)];F=[];M=[];C=[]
    def add(f,m,n=None):
        f=[v for k,v in enumerate(f) if v!=f[k-1]]
        if len(set(f))<3 or all(abs(V[v][0])<1e-6 for v in f):return
        F.append(list(f));M.append(m);C.append([N[v] for v in f] if n is None else [n]*len(f))
    def rim(tag):
        E={}
        for f,t in zip(s.F,s.t):
            if t==tag:
                for a,b in zip(f,f[1:]+f[:1]):E[(a,b)]=1
        return [(a,b) for a,b in E if (b,a) not in E and not(abs(V[a][0])<1e-6 and abs(V[b][0])<1e-6)]
    def wall(E,mp,mi):
        for a,b in E:
            f=[a,b,mp[b],mp[a]];p=[np.array(V[v]) for v in f];n=np.cross(p[2]-p[0],p[3]-p[1]);L=np.linalg.norm(n)
            if L>1e-10:add(f,mi,tuple(n/L))
    def copy(vs,fn):
        mp={}
        for v in vs:mp[v]=len(V);V.append(tuple(fn(np.array(V[v]),np.array(N[v]))));N.append(N[v])
        return mp
    for tag,h in DEEP.items():
        fs=[(f,m) for f,m,t in zip(s.F,s.m,s.t) if t==tag];mp=copy({v for f,_ in fs for v in f},lambda p,n:p-(n if tag!='dam' else np.array([0,1,0]))*h*([1,1,1] if abs(p[0])>1e-6 else [0,1,1]))
        for f,m in fs:add([mp[v] for v in f],m)
        wall(rim(tag),mp,PAINT if tag=='hand' else DARK)
    fs=[f for f,t in zip(s.F,s.t) if t=='arch'];E=rim('arch');vs={v for e in E for v in e};E=[e for e in E if max(V[e[0]][2],V[e[1]][2])>.235];lip=copy(vs,lambda p,n:p-[.016,0,0]);wall(E,lip,PAINT);deep=copy(vs,lambda p,n:np.array([.40,p[1],p[2]]));wall([(lip[a],lip[b]) for a,b in E],{lip[v]:deep[v] for v in vs},DARK)
    mp=copy({v for f in fs for v in f},lambda p,n:np.array([.40,p[1],p[2]]))
    for f in fs:add([mp[v] for v in f],DARK,(1,0,0))
    for f,m,t in zip(s.F,s.m,s.t):
        if t not in DEEP and t!='arch':add(f,m)
    V=np.array(V);n=len(V);mid=np.abs(V[:,0])<1e-6;mp=np.where(mid,np.arange(n),np.arange(n)+n);k=len(F)
    for i in range(k):F.append([int(mp[v]) for v in F[i][::-1]]);M.append(M[i]);C.append([(-c[0],c[1],c[2]) for c in C[i][::-1]])
    return np.r_[V,V*[-1,1,1]],F,M,C
def build(M):
    obj,box,ball,empty,mat=(M[k] for k in('obj','box','ball','empty','mat'));bmesh=M['bmesh'];r=empty('indigo');V,F,mi,C=solid(body())
    me=bpy.data.meshes.new('indigo_body');me.from_pydata(V.tolist(),[],F)
    for n in MATS:me.materials.append(mat(n))
    me.polygons.foreach_set('material_index',mi);me.shade_smooth();assert not me.validate();me.normals_split_custom_set([c for f in C for c in f]);assert len(me.polygons)==len(F);o=bpy.data.objects.new('indigo_body',me);bpy.context.scene.collection.objects.link(o);o.parent=r
    sx=lambda y,z:side([(y,z)])[0][0];fy=lambda x,z:front([(x,z)])[0][1];ry=lambda x,z:back([(x,z)])[0][1];tz=lambda x,y:top([(x,y)])[0][2]
    # ---- trim
    bm=bmesh.new()
    def sweep(rows,mi,close=False):   # rows of points -> a strip of faces
        R=[[bm.verts.new(p) for p in row] for row in rows]
        for a,b in zip(R,R[1:]):
            for i in range(len(a) if close else len(a)-1):bm.faces.new((a[i],a[(i+1)%len(a)],b[(i+1)%len(a)],b[i])).material_index=mi
        if close:
            for e in(R[0],R[-1]):bm.faces.new(e).material_index=mi
    def disc(c,R,mi,n,d=.012,k=20):   # a small round lamp facing along n
        n=Vector(n).normalized();g=bmesh.ops.create_cone(bm,cap_ends=True,segments=k,radius1=R,radius2=R*.94,depth=d,matrix=__import__('mathutils').Matrix.Translation(Vector(c))@n.to_track_quat('Z','Y').to_matrix().to_4x4())
        for f in {f for v in g['verts'] for f in v.link_faces}:f.material_index=mi
    for s in(-1,1):
        for y0,y1,z0,z1 in((.775,-.112,.565,.584),(-.170,-.722,.585,.599)):   # rubbing strips with a bright line
            ys=np.linspace(y0,y1,9);zz=np.linspace(z0,z1,9);X=[[side([(y,z+a)])[0][0] for a in(-.029,-.020,.020,.029)] for y,z in zip(ys,zz)];e=[.3]+[1]*7+[.3]
            sweep([[(s*(x[0]-.002),y,z-.029),(s*(x[1]+.013*k),y,z-.020),(s*(x[2]+.013*k),y,z+.020),(s*(x[3]-.002),y,z+.029)] for x,y,z,k in zip(X,ys,zz,e)],PAINT,True)
            sweep([[(s*(x[1]+x[2]+.028)/2,y,z-.0045),(s*(x[1]+x[2]+.028)/2,y,z+.0045)] for x,y,z in list(zip(X,ys,zz))[1:-1]],CHROME)
        for y,z in((.022,.853),(-.855,.906)):   # pull handles
            ys=np.linspace(-.088,.088,9);x=[sx(y+a,z) for a in ys];up=[max(.001,.020*(1-abs(a/.088)**3.5)) for a in ys];sweep([[(s*(b-.004),y+a,z-.013),(s*(b+u),y+a,z-.011),(s*(b+u*1.05),y+a,z+.004),(s*(b-.004),y+a,z+.013)] for a,b,u in zip(ys,x,up)],PAINT,True)
        # mirrors: a rounded shell on a black foot, glass behind
        n=12;R=[]
        for j,t in enumerate(np.linspace(0,1,7)):
            k=(1-t**2.6)**.5 if t<1 else .02;R.append([(s*(.848+.092*k*np.sign(c)*abs(c)**.75),.735+.085*t,1.012+.010*t+.068*k*np.sign(q_)*abs(q_)**.75*(1 if q_>0 else .85)) for c,q_ in((math.cos(a),math.sin(a)) for a in np.arange(n)*math.tau/n)])
        sweep(R,PAINT,True);bm.faces.new([bm.verts.new((s*(.848+(abs(p[0])-.848)*.90),.733,1.012+(p[2]-1.012)*.88)) for p in R[0]]).material_index=GLASS
        x=sx(.78,.955);sweep([[(s*(x-.03),.735,.935),(s*(x-.03),.835,.935),(s*(x-.03),.815,.985),(s*(x-.03),.735,.985)],[(s*(x+.06),.735,.955),(s*(x+.06),.800,.955),(s*(x+.06),.790,.992),(s*(x+.06),.735,.992)]],DARK,True)
        c=front([(s*.503,.362)])[0];disc((c[0],c[1]-.030,c[2]),.044,DARK,(s*.3,1,.05),.03);disc((c[0],c[1]-.016,c[2]),.036,CHROME,(s*.3,1,.05));disc((c[0],c[1]-.010,c[2]),.029,LAMP,(s*.3,1,.05))
        for x0,x1,y0,y1 in((.04,.52,1.075,1.03),(-.50,-.02,1.03,1.075)):   # wipers
            if s>0:sweep([[(x,y-.006,tz(x,y)+.006),(x,y+.006,tz(x,y)+.012),(x,y+.014,tz(x,y)+.004)] for x,y in zip(np.linspace(x0,x1,7),np.linspace(y0,y1,7))],DARK,True)
    for z,w in((.619,.235),(.638,.300),(.657,.322),(.676,.338),(.693,.352)):   # grille and air-dam bars follow the nose
        xs=np.linspace(-w,w,15);ys=[fy(x,z) for x in xs];sweep([[(x,y-.024,z-.005),(x,y-.010,z-.004),(x,y-.013,z+.003),(x,y-.024,z+.005)] for x,y in zip(xs,ys)],DARK,True)
    for z in(.345,.383):xs=np.linspace(-.42,.42,13);ys=[fy(x,z) for x in xs];sweep([[(x,y-.036,z-.008),(x,y-.014,z-.006),(x,y-.018,z+.004),(x,y-.036,z+.008)] for x,y in zip(xs,ys)],DARK,True)
    pf,pb=fy(0,.468)+.006,ry(0,.838)+.010;box(bm,(0,pf,.468),(.50,.012,.125),PLATE);box(bm,(0,pb,.838),(.52,.010,.130),PLATE)
    for y,z,sy in((fy(0,.655)-.004,.655,1),(ry(0,1.022),1.022,-1)):   # plain oval badge
        for (a,b,d),k in(((.050,.036,.010),CHROME),((.041,.028,.013),DARK)):ball(bm,(0,y+sy*.002,z),(a,d,b),k)
    y=-1.045;sweep([[(x,y-.004,tz(x,y)-.004),(x,y-.004,tz(x,y)+.012),(x,y-.030,tz(x,y-.03)+.006)] for x in np.linspace(-.13,.13,5)],TAIL,True)   # high brake lamp
    obj('indigo_trim',bm,MATS,r,angle=40)
    cu=bpy.data.curves.new('t','FONT');cu.body='INDIGO';cu.size=.050;cu.extrude=.003;cu.align_x='CENTER';cu.space_character=1.12;cu.resolution_u=2;t=bpy.data.objects.new('t',cu);bpy.context.scene.collection.objects.link(t);bpy.context.view_layer.update()
    me=bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(t);b2=bmesh.new();b2.from_mesh(me);bpy.data.meshes.remove(me);P=back([(v.co.x+.415,.990) for v in b2.verts])
    for v,p in zip(b2.verts,P):v.co=Vector((p[0],p[1]-.003-v.co.z,v.co.y+.978))
    obj('indigo_name',b2,['chrome'],r,bevel=None)
    for k,x,y in(('fl',-1,FY),('fr',1,FY),('rl',-1,RY),('rr',1,RY)):wheel(M,f'indigo_w{k}',r,x*.655,y)
    print('indigo plates: front y',round(pf+.008,3),'z .468  back y',round(pb-.007,3),'z .838  faces',len(F))
def wheel(M,name,par,x,y):   # 175/65 R14 with the full cover: fourteen flat spokes, small dark openings at the rim
    bmesh=M['bmesh'];s=1 if x>0 else -1;h=.0875;bm=bmesh.new();M['ring'](bm,[(-h*.6,.196),(-h*.92,.215),(-h,.245),(-h*.90,.278),(-h*.72,.289),(-h*.3,WR),(h*.3,WR),(h*.72,.289),(h*.90,.278),(h,.245),(h*.92,.215),(h*.6,.196)],0,32)
    R=[.012,.045,.052,.095,.130,.158,.180,.190,.200];n=14*4;Z=[.066,.066,.060,.062,.063,.062,.060,.068,.058];rows=[]
    for i,(q_,z) in enumerate(zip(R,Z)):rows.append([bm.verts.new((s*(z-(.012 if j%4==2 and 3<=i<=6 else .009 if j%4 in(1,3) and 4<=i<=6 else 0)),q_*math.cos((j+(.35 if j%4==1 else -.35 if j%4==3 else 0)*(1 if i>=3 else 0))*math.tau/n),q_*math.sin((j+(.35 if j%4==1 else -.35 if j%4==3 else 0)*(1 if i>=3 else 0))*math.tau/n))) for j in range(n)])
    for i,(a,b) in enumerate(zip(rows,rows[1:])):
        for j in range(n):bm.faces.new((a[j],a[(j+1)%n],b[(j+1)%n],b[j])).material_index=2 if i==5 and j%4 in(1,2) else 1
    bm.faces.new(rows[0]).material_index=1;M['ring'](bm,[(-s*h*.55,.196),(-s*h*.55,.02)],2,24);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);M['obj'](name,bm,['tyre','rim','dark'],par,(x,y,WR),angle=32)
