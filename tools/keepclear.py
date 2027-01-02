"""Nobody stands, sells or parks where roads meet: the mouths of the side roads, the crossings below the flyovers, the ramps and ground roads at
Jalukbari, the arm to Pandu and a lane's width of the service roads stay free.  world.py asks here just before it writes a section, so whatever
placed a thing, it goes.  The vehicles the game itself adds along the highway get the stations to keep clear of in world.json ('keep')."""
import math,numpy as np
from types import SimpleNamespace as NSp
from scipy.spatial import cKDTree
IN=25.      # so far into a side road
CORNER=2.;TURN=5.5   # free round the corner of a mouth, and round the place where two roads cross
GROWS=('tree','shrub','lamp')   # trees, bushes and lamp posts: not in the middle of a side road
CARTS=('thela','chana','mat','stall','rick')
HALF=dict(ppl=(.25,.25),chana=(.8,.5),thela=(1.,.6),mat=(.9,.7),stall=(1.3,1.),rick=(1.2,.55),brolly=(.2,.2))
SIZE=[(1.75,3.9),(.7,1.9),(1.8,4.4),(1.8,5.),(1.37,2.8),(1.1,2.8),(1.75,4.6),(2.5,8.6),(2.5,10.2),(2.5,8.8),(1.37,2.9),(2.5,9.2),(1.35,2.6),(1.5,3.8)]   # width and length by kind, see main.PARK
def plan(G):
    g=NSp(**G);P,R,Z,D,T,N=[],[],[],[],[],[]
    def add(X,r,z,dz=1.6):   # a strip r to both sides of the line X, at height z
        X=np.asarray(X,float);s=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))]
        if s[-1]<.5:return
        u=np.linspace(0,s[-1],int(s[-1]/.5)+2);f=lambda v:np.interp(u,s,np.broadcast_to(np.asarray(v,float),(len(X),)));P.append(np.c_[f(X[:,0]),f(X[:,1])]);R.append(f(r));Z.append(f(z));D.append(np.full(len(u),dz));t=np.gradient(P[-1],axis=0);T.append(t/np.maximum(np.hypot(*t.T),1e-9)[:,None]);N.append(np.full(len(u),len(N)))
    def on(X,a,b):   # the line with a metres more before its start and b behind its end
        return np.vstack([X[:1]+(X[0]-X[1])/max(math.dist(X[0],X[1]),1e-6)*a,X,X[-1:]+(X[-1]-X[-2])/max(math.dist(X[-1],X[-2]),1e-6)*b])
    for m in g.JN.mouths:            # from the far side of the service road, or from the edge of the carriageway, and a little wider at the corner
        i=m['i'];back=2*g.SW if g.SV[m['sd']][i] else 1.5;p,u=m['p'],m['u'];add([p-u*back,p+u*3.5],m['w']/2+.6,g.hz[i]);add([p-u*.3,p+u*.3],m['w']/2+CORNER,g.hz[i])
    for W in g.JN.ways:
        X=np.asarray(W['P'],float);z=np.maximum(g.samp(g.ter,*X.T),-1e3)
        if 'ends' not in W:add(X,W['w']/2+.1,g.hz[g.KT.query(X)[1]]);continue
        s=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))]
        for e in(0,1):
            if not W['ends'][e]:continue
            t=s if e==0 else s[-1]-s;q=np.unique(np.r_[s[t<IN],min(IN,s[-1]) if e==0 else max(0,s[-1]-IN)]);f=lambda v:np.interp(q,s,v);add(np.c_[f(X[:,0]),f(X[:,1])],W['w']/2+.1,f(z),2.5)
    K=g.JK
    for k,edge in dict(R17=.5,RAT=.4,R03=1.1,R05=1.1,R06=1.2,R07=1.2,R08=1.1,R09=1.2,R15=1.1,R16=1.,loop=.9,pandu=.6).items():   # how much of the edge may be used
        if k in K:
            q=K[k];on_=np.broadcast_to(getattr(q,'on',False),(q.n,)).astype(bool)
            z=np.broadcast_to(q.z,(q.n,))
            for a,b in g.runs(~on_):
                add(q.X[a:b],q.w-edge,z[a:b])
                if k in('R16','R17','RAT','R06','R07','R08','R09'):
                    for e,c in((a,a+1),(b-1,b-2)):add([q.X[e],q.X[e]+(q.X[e]-q.X[c])/max(math.dist(q.X[e],q.X[c]),1e-6)*9],q.w-.6,z[e])   # as far as the road it comes to
    for sd in(1,-1):
        for a,b in g.runs(np.asarray(g.SV[sd],bool)):X=(g.H.X+g.H.L*(sd*g.SO[sd])[:,None])[a:b];add(X,g.SW-1.1,g.hz[a:b]);Y=on(X,20.,20.);add(Y[:2],g.SW,g.hz[a]);add(Y[-2:],g.SW,g.hz[b-1])   # all of it where it ends at another road
    P,T,R,Z,D,N=np.vstack(P),np.vstack(T),*map(np.concatenate,(R,Z,D,N));J=[]   # room to turn where two of them cross
    for a,b in cKDTree(P).query_pairs(.6):
        if N[a]!=N[b] and abs(T[a]@T[b])<.9 and abs(Z[a]-Z[b])<1.5:J.append((*(P[a]+P[b])/2,(Z[a]+Z[b])/2))
    if J:J=np.array(J);J=J[np.unique(np.round(J[:,:2]/1.5),axis=0,return_index=True)[1]];P=np.vstack([P,J[:,:2]]);Z=np.r_[Z,J[:,2]];R=np.r_[R,np.full(len(J),TURN)];D=np.r_[D,np.full(len(J),1.6)]
    return NSp(P=P,R=R,Z=Z,D=D,T=cKDTree(P),top=float(R.max()),M=[(m['p'],m['u'],m['w']/2,float(g.hz[m['i']])) for m in g.JN.mouths])
def hit(C,x,y,z,l,w,an):   # does the footprint (half length, half width, angle of its length) reach into the strips?
    a=np.linspace(-l,l,max(2,int(l*2/.8)+1));b=np.linspace(-w,w,max(2,int(w*2/.8)+1));a,b=(v.ravel() for v in np.meshgrid(a,b));Q=np.c_[x+a*math.cos(an)-b*math.sin(an),y+a*math.sin(an)+b*math.cos(an)]
    for p,J in zip(Q,C.T.query_ball_point(Q,C.top)):
        J=np.array(J,int)
        if len(J) and ((np.hypot(*(C.P[J]-p).T)<C.R[J])&(np.abs(C.Z[J]-z)<C.D[J])).any():return True
    return False
def vehicle(C,p):w,l=SIZE[min(int(p[5]),13)];return hit(C,p[1],-p[3],p[2],l/2,w/2,p[4]+math.pi/2)   # an entry of PK_ in world.py
def sweep(C,I):   # I: what stands in one section, name -> list of (east, height, -north, angle, sizes).  A cart goes together with its umbrella and its customers
    kind=lambda n:n.rstrip('0123456789');gone=[];stay=[];n0=sum(map(len,I.values()));far=lambda q,L:min((math.hypot(q[0]-a[0],q[2]-a[2]) for a in L),default=99.)
    for n in [n for n in I if n.startswith(GROWS)]:
        for p,u,w,z in C.M:I[n]=[q for q in I[n] if not(abs(q[0]-p[0])<20 and abs(-q[2]-p[1])<20 and abs(q[1]-z)<3 and -1<(q[0]-p[0])*u[0]+(-q[2]-p[1])*u[1]<12 and abs((-q[2]-p[1])*u[0]-(q[0]-p[0])*u[1])<w)]
    for n in [n for n in I if kind(n) in CARTS]:
        k=[hit(C,q[0],-q[2],q[1],*HALF[kind(n)],q[3]) for q in I[n]];gone+=[q for q,h in zip(I[n],k) if h];I[n]=[q for q,h in zip(I[n],k) if not h];stay+=I[n]
    for n in [n for n in I if kind(n) in('ppl','brolly')]:I[n]=[q for q in I[n] if not(far(q,gone)<2.4 and far(q,gone)<far(q,stay)) and not hit(C,q[0],-q[2],q[1],*HALF[kind(n)],q[3])]
    for n in [n for n in I if not I[n]]:del I[n]
    return n0-sum(map(len,I.values()))
def stations(G,C):   # where the game must not leave vehicles at the edge of the highway: {'south':[[from,to],...],'north':...}
    g=NSp(**G);i,of,_=g.lat(C.P);ok=np.abs(C.Z-np.where(of>0,g.dz[1][i],g.dz[-1][i]))<2.;out={}
    for sd,n in((1,'south'),(-1,'north')):
        o=of*sd-g.ED[sd][i];m=np.zeros(g.H.n,bool)
        for j,r in zip(i[ok&(o-C.R<.8)&(o+C.R>-2.8)&(of*sd>0)],C.R[ok&(o-C.R<.8)&(o+C.R>-2.8)&(of*sd>0)]):m[max(0,j-int(r/g.SP)-1):j+int(r/g.SP)+2]=1
        out[n]=[[round(float(g.sta[a]),3),round(float(g.sta[b-1]),3)] for a,b in g.runs(m)]
    return out
