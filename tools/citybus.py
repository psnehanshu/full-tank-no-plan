"""The green electric city bus of Guwahati (9 m, low black nose under a wrap-around windscreen, silver band, big battery box on the roof),
modelled after news photos of the state transport corporation's fleet.  models.py calls build(globals()).  y forward, x right, z up."""
import math,numpy as np
MATS=['paint','glass','dark','lamp','tail','chrome','amber','stripe','yellow','dgreen','bustext','busled','roofw','gsc'];I={n:i for i,n in enumerate(MATS)}
HW,YF,YR,ZT=1.23,4.60,-4.60,2.98
def build(M):
    bmesh,box,ball,tube,empty,obj=(M[k] for k in('bmesh','box','ball','tube','empty','obj'));bm=bmesh.new();uv=bm.loops.layers.uv.new('UVMap')
    q=np.linspace(0,math.pi/2,24);a=[(HW*math.sin(t)**(2/4.6),YF-.62+.62*math.cos(t)**(2/4.6)) for t in q];b=[(HW*math.sin(t)**(2/6),YR+.35-.35*math.cos(t)**(2/6)) for t in q[::-1]];L=np.array(a+b);d=np.r_[0,np.cumsum(np.hypot(*np.diff(L,axis=0).T))];TT=d[-1]
    base=lambda t:np.array([np.interp(abs(t),d,L[:,0])*(1 if t>=0 else -1),np.interp(abs(t),d,L[:,1])])
    ty=lambda y:float(np.interp(-y,-L[24:,1][:1].repeat(1),[0])) if 0 else d[23]+(L[23,1]-y)   # length along the outline at a place on the side
    def pt(t,z,o=0.):
        p=base(t);u,v=base(t-.01),base(t+.01);n=np.array([u[1]-v[1],v[0]-u[0]]) if 0 else np.array([-(v[1]-u[1]),v[0]-u[0]]);n/=np.hypot(*n)
        x=p[0]*(1-.040*max(0,(z-1.35)/1.65)**1.6);y=p[1];f=max(0,(y-(YF-.75))/.75);y+=f*(np.interp(z,[.3,.75,1.25,2.0,2.7,3.0],[-.09,.0,.0,-.06,-.17,-.27]));r=max(0,(YR+.4-y)/.4);y+=r*np.interp(z,[.3,1.6,3.0],[0,0,.10]);return (x+n[0]*o,y+n[1]*o,z)
    def skin(t0,t1,z0,z1,m,o=.008,n=12,k=3,uvs=None):   # a panel lying on the outside; z0, z1 may follow a curve
        T=np.linspace(t0,t1,n+1);f0=z0 if callable(z0) else (lambda t:z0);f1=z1 if callable(z1) else (lambda t:z1);R=[[bm.verts.new(pt(t,f0(t)+(f1(t)-f0(t))*j/k,o)) for t in T] for j in range(k+1)]
        for j in range(k):
            for i in range(n):
                f=bm.faces.new((R[j][i],R[j+1][i],R[j+1][i+1],R[j][i+1]));f.material_index=I[m];f.smooth=True
                if uvs:
                    u=[(uvs[0]+(uvs[1]-uvs[0])*a_/n,uvs[2]+(uvs[3]-uvs[2])*b_/k) for a_,b_ in((i,j),(i,j+1),(i+1,j+1),(i+1,j))]
                    for l,c in zip(f.loops,u):l[uv].uv=c
    def disc(t,z,r,m,o,n=14):
        c=bm.verts.new(pt(t,z,o));R=[bm.verts.new(pt(t+r*math.cos(w),z+r*math.sin(w),o)) for w in np.arange(n)*math.tau/n]
        for i in range(n):bm.faces.new((c,R[(i+1)%n],R[i])).material_index=I[m]
    AX=(2.02,-2.72);arch=lambda t:max(.34,max((.46+math.sqrt(max(0,.60**2-(base(t)[1]-y)**2)) if abs(base(t)[1]-y)<.60 else 0) for y in AX)) if abs(t)>d[23] else .30
    T=sorted({*np.r_[d[:47:3],d[23],d[24],np.arange(d[23],d[24],.55)],*[ty(y+e) for y in AX for e in(-.61,-.599,-.54,-.4,-.2,0,.2,.4,.54,.599,.61)],TT});T=[-t for t in T[:0:-1]]+T;Z=[0,.12,.3,.55,.8,1.]
    R=[[bm.verts.new(pt(t,arch(t)+(ZT-arch(t))*w)) for t in T] for w in Z]
    for z,k in((3.06,.985),(3.13,.94),(3.17,.80),(3.18,.45)):R.append([bm.verts.new((lambda p:(p[0]*k,p[1]*(1-(1-k)*.35),z))(pt(t,ZT))) for t in T])
    for A,B in zip(R,R[1:]):
        for i in range(len(T)-1):
            f=bm.faces.new((A[i],B[i],B[i+1],A[i+1]));f.material_index=0;f.smooth=True
    bm.faces.new(R[-1][:-1]).material_index=0
    # nose
    s=lambda t:min(1,max(0,(abs(t)-.30)/.88));low=lambda t:.80+.40*s(t)**2*(3-2*s(t))
    skin(-1.36,1.36,low,2.93,'glass',.010,26,8);skin(-1.24,1.24,lambda t:1.66+.05*(t/1.2)**2,lambda t:1.675+.05*(t/1.2)**2,'dark',.016,14,1)
    skin(-1.13,1.13,lambda t:1.08+.13*(t/1.13)**2,lambda t:1.235+.13*(t/1.13)**2-.03*(t/1.13)**4,'chrome',.024,18,2);skin(-.72,.72,1.37,1.53,'bustext',.018,10,1,(1,0,.5,1.));skin(-.74,.74,2.55,2.80,'busled',.018,10,1,(1,0,7/8,1))
    skin(-1.33,1.33,lambda t:.66+.055*(t/1.3)**2,lambda t:.715+.055*(t/1.3)**2,'stripe',.012,16,1);skin(-.62,-.12,.44,.565,'dgreen',.018,3,1)
    for e in(-1,1):
        for t,z,r in((.84,.90,.085),(1.05,.93,.085),(1.02,.45,.055)):disc(e*t,z,r,'chrome',.014);disc(e*t,z,r*.80,'lamp',.022)
        disc(e*1.235,.985,.050,'amber',.018);tube(bm,(e*1.12,4.36,2.86),(e*1.40,4.72,2.84),.022,2,6);tube(bm,(e*1.40,4.72,2.84),(e*1.44,4.78,2.60),.022,2,6);box(bm,(e*1.44,4.78,2.28),(.24,.11,.52),2);tube(bm,(e*.55,4.62,1.62),(e*.02,4.54,1.98),.010,2,5)
    # sides: door by the front corner on the kerb side, a dark ribbon of windows, thin yellow line
    fr=ty(3.93);bk=ty(-4.18);dr=ty(2.86)
    skin(-dr,-fr+.04,.36,2.88,'dark',.010,4,3);skin(-dr,-fr+.04,.345,.375,'chrome',.030,2,1);skin(-dr,-fr+.04,2.70,2.86,'dark',.055,2,1)
    for u,v in((.07,.47),(.53,.93)):w=dr-fr+.04;skin(-dr+w*u,-dr+w*v,.50,2.62,'glass',.022,2,2)
    skin(fr-.04,bk,1.52,2.86,'glass',.010,16,2);skin(-bk,-dr-.06,1.52,2.86,'glass',.010,14,2)
    for y in(2.72,1.42,.12,-1.18,-2.48,-3.60):
        for e in(-1,1):skin(e*ty(y)-.035,e*ty(y)+.035,1.52,2.86,'dark',.016,1,1)
    for e in(-1,1):
        a_,b_=(fr-.3,bk) if e>0 else (-bk,-dr-.06);skin(a_,b_,1.435,1.47,'yellow',.010,10,1);c_=ty(-.45);skin(e*c_-1.45,e*c_+1.45,2.63,2.81,'bustext',.024,4,1,(1,0,0,.5))
        for y,z,w,h in((-1.0,.80,1.5,.55),(.45,.80,1.0,.55),(-3.75,.85,.9,.6)):skin(e*ty(y)-w/2,e*ty(y)+w/2,z-h/2,z-h/2+.012,'dark',.006,1,1);skin(e*ty(y)-w/2,e*ty(y)+w/2,z+h/2,z+h/2+.012,'dark',.006,1,1)
        c_=ty(.52);skin(c_*e-.50,c_*e+.50,.515,1.375,'gsc',.020,3,1,(1,0,0,1))   # the smart city's panel
        disc(e*ty(3.05 if e>0 else 2.74),1.05,.035,'amber',.014,8);disc(e*ty(-4.0),.95,.03,'amber',.014,8)
        for y in AX:skin(e*ty(y)-.62,e*ty(y)+.62,lambda t,y=y,e=e:.46+math.sqrt(max(0,.60**2-min(.36,(base(t)[1]-y)**2)))-.005,lambda t,y=y,e=e:.50+math.sqrt(max(0,.64**2-(base(t)[1]-y)**2)),'dark',.018,14,1)
    # back
    skin(TT-.98,TT,1.75,2.72,'glass',.010,6,1);skin(-TT,-TT+.98,1.75,2.72,'glass',.010,6,1);skin(TT-.75,TT,.75,1.35,'dark',.010,4,1);skin(-TT,-TT+.75,.75,1.35,'dark',.010,4,1);skin(TT-.55,TT,2.76,2.92,'busled',.014,4,1,(1,.5,7/8,1))
    if 1:skin(-TT,-TT+.55,2.76,2.92,'busled',.014,4,1,(.5,0,7/8,1))
    for e in(-1,1):
        t=e*(TT-1.02)
        for z,m in((1.18,'tail'),(1.00,'amber'),(.84,'tail'),(2.88,'tail')):disc(t,z,.075,m,.014,12)
    box(bm,(0,YR-.02,.42),(2.2,.10,.16),I['dark']);box(bm,(0,YR-.02,.62),(.5,.05,.12),I['dgreen'])
    # roof: battery box with louvres, air conditioner further back
    def pod(y0,y1,w,h,z=3.13):
        S=[]
        for y,k,g in((y0,.93,.10),(y0-.10,.99,h*.75),(y0-.32,1.,h),(y1+.2,1.,h),(y1,.95,h*.55)):S.append([bm.verts.new((x*w*k,y,z+q_*g)) for x,q_ in((-1,-.4),(-.985,.6),(-.93,.92),(-.80,1.),(.80,1.),(.93,.92),(.985,.6),(1,-.4))])
        for A,B in zip(S,S[1:]):
            for i in range(7):bm.faces.new((A[i],A[i+1],B[i+1],B[i])).material_index=0
        bm.faces.new(S[0][::-1]).material_index=0;bm.faces.new(S[-1]).material_index=0
    pod(3.72,.55,1.06,.46);pod(-.9,-3.3,.86,.24)
    for x in(-.50,.50):box(bm,(x,3.665,3.36),(.86,.10,.20),I['dark'],.35 if 0 else 0)
    for e in(-1,1):
        for y in(3.0,2.2,1.35):box(bm,(e*1.050,y,3.36),(.03,.62,.20),I['dark'])
    box(bm,(0,-2.1,3.385),(1.2,1.5,.03),I['dark'])
    for y in AX:box(bm,(0,y,.70),(2.34,1.16,.72),I['dark'])
    box(bm,(0,-.3,.42),(2.2,8.2,.22),I['dark']);r=empty('cbus');obj('cbus_body',bm,MATS,r,angle=40,bevel=None)
    for i,(x,y) in enumerate(((-1,AX[0]),(1,AX[0]),(-1,AX[1]),(1,AX[1]))):M['wheel'](f'cbus_w{i}',r,x*1.05,y,.47,.30)
