"""The railway lines round Jalukbari, for the builders of both roads: one height for all tracks, earth banks, rails.
From the old Saraighat bridge the line comes down to the plain, climbs to the bridge over AT Road (Adabari), and runs through the Kamakhya
yard; the line that crosses the highway south of Jalukbari (plate girder bridge) joins it there.  rail.json: both lines and their bridges.
usage: python tools/railway.py <prep.pkl>   writes rail.json"""
import json,os,math,numpy as np
from scipy.spatial import cKDTree
import seam
HERE=os.path.dirname(os.path.abspath(__file__));F=HERE+'/rail.json'
HALF=2.35;SLOPE=1.5;TOP=(.50,.47,.42);SIDE=(.34,.42,.22);CON=(.62,.58,.50)
def _lines():
    if not _lines.c:
        for v in json.load(open(F)).values():
            X=np.array(v['xy']);s=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))];q=np.arange(0,s[-1],2.);x=np.c_[np.interp(q,s,X[:,0]),np.interp(q,s,X[:,1])];K=cKDTree(x);_lines.c.append((K,q-q[K.query(v['at'])[1]],v['top'],v['flat'],v['fall']))
    return _lines.c
_lines.c=[]
def level(g,P,gz,sm=3):   # top of the rails: on the ground, or coming down from one of the two bridges
    z=gz+.4
    for K,q,top,flat,fall in _lines():d,n=K.query(P.X);z=np.maximum(z,top-np.maximum(np.abs(q[n])+d-flat,0)*fall)
    return g.g1(z,sm)
def grow(m):return m|np.r_[m[1:],False]|np.r_[False,m[:-1]]
def mine(P,at):   # the part that belongs to this builder; both reach a little over the seam
    o=seam.at(P.X);return grow(o) if at else ~o
def others(g,step=3.):   # where the neighbouring tracks are
    A=[];I=[]
    for n,X in enumerate(g.P_['tracks']):
        s=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))];q=np.arange(0,s[-1],step);A.append(np.c_[np.interp(q,s,X[:,0]),np.interp(q,s,X[:,1])]);I.append(np.full(len(q),n))
    return cKDTree(np.vstack(A)),np.concatenate(I)
def cut(T,n,d):   # triangles (k,3,3): the part with n.p >= d
    out=[]
    for t in T:
        h=t[:,:2]@n-d
        if (h>=0).all():out.append(t);continue
        if (h<0).all():continue
        p=[]
        for i in range(3):
            j=(i+1)%3
            if h[i]>=0:p.append(t[i])
            if (h[i]>=0)!=(h[j]>=0):p.append(t[i]+(t[j]-t[i])*h[i]/(h[i]-h[j]))
        out+=[np.array([p[0],p[k],p[k+1]]) for k in range(1,len(p)-1)]
    return out
def put(g,ob,k,mt,T,c,up=None):   # triangles, seen from above or from the side of up
    if not len(T):return
    T=np.array(T,float);N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);ok=np.linalg.norm(N,axis=1)>1e-4;T,N=T[ok],N[ok];u=np.array([0,0,1.]) if up is None else np.array(up,float);f=N@u<0;T[f]=T[f][:,::-1];V=T.reshape(-1,3)
    g.get(ob,k,mt).add(V,np.arange(len(V)).reshape(-1,3),V[:,:2]/4 if up is None else np.c_[V[:,:2]@np.array([-u[1],u[0]]),V[:,2]]/4,c)
def line(g,P,z,gz,keep,near=None,me=-1,gate=None,solid='rl',h0=HALF,sl=SLOPE):
    """One track: rails on ballast, and an earth bank below it where it is high up.  gate: (C,n,u0,u1), the bridge block over AT Road."""
    v=z-gz;half={};open_={};sl=np.broadcast_to(sl,(P.n,))
    for sd in(1,-1):
        h=np.broadcast_to(h0,(P.n,)).astype(float);o=np.ones(P.n,bool)
        if near is not None:
            K,I=near
            for i in np.flatnonzero(keep):
                j=[a for a in K.query_ball_point(P.X[i],6.6) if I[a]!=me]
                if j:
                    of=(K.data[j]-P.X[i])@P.L[i]*sd;of=of[of>.05]
                    if len(of):h[i]=of.min()/2+.06;o[i]=False
        half[sd]=h;open_[sd]=o
    hi=grow(v>.75)&keep;z_=z-.3
    for a in np.flatnonzero(keep[:-1]&keep[1:]):
        b=a+1;k=P.sec[a]
        if not g.mine(k):continue
        p=lambda i,o,h:np.array([*(P.X[i]+P.L[i]*o),h]);Q=lambda A,B,C_,D:[np.array([A,B,C_]),np.array([A,C_,D])];top=Q(p(a,half[1][a],z_[a]),p(a,-half[-1][a],z_[a]),p(b,-half[-1][b],z_[b]),p(b,half[1][b],z_[b]));side=[];lo=[]
        for sd in(1,-1):
            if hi[a] and hi[b]:
                if open_[sd][a] or open_[sd][b]:side+=Q(*(p(i,sd*o,h) for i,o,h in((a,half[sd][a],z_[a]),(b,half[sd][b],z_[b]),(b,half[sd][b]+sl[b]*max(v[b],0)+.4,gz[b]-.5),(a,half[sd][a]+sl[a]*max(v[a],0)+.4,gz[a]-.5))))
            else:lo+=Q(*(p(i,sd*o,h) for i,o,h in((a,1.6,z[a]-.01),(b,1.6,z[b]-.01),(b,3.,gz[b]-.2),(a,3.,gz[a]-.2))))
        if gate is not None and np.hypot(*(P.X[a]-gate.C))<60:   # the bank ends at the bridge block, and at two corners already at the wing wall, which stands square to the tracks
            G=gate;c0=G.C@G.n;top=cut(top,G.n,c0+G.u[1]-.3)+cut(top,-G.n,-c0-G.u[0]-.3);S=[];m_=len(side)//max(1,sum(bool(open_[q][a] or open_[q][b]) for q in(1,-1))) if side else 0
            for i,sd in enumerate(q for q in(1,-1) if hi[a] and hi[b] and(open_[q][a] or open_[q][b])):
                T=side[i*m_:(i+1)*m_];east=P.L[a]@G.q*sd>0;(u0,s0),(u1,s1)=G.wing_(-1)[0],G.wing_(1)[0]
                S+=cut(T,G.d,G.d@G.at(u1,s1)+.2) if east else cut(T,G.n,c0+G.u[1]-.3)
                S+=cut(T,-G.n,-c0-G.u[0]-.3) if east else cut(T,-G.d,-(G.d@G.at(u0,s0))+.2)
            side=S
        if hi[a] and hi[b]:put(g,solid,k,'ground',top,TOP);put(g,solid,k,'ground',side,SIDE)
        else:put(g,'rb',k,'path',lo,(.62,.58,.54))
    g.rib(P,'rb','rail',1.5,z,-1.5,z,keep,(0,1),3.)
    return half
def abutment(g,J,tracks):
    """The walls that hold the earth at the bridge over AT Road.  It is built along the tracks, which cross at a slant: at two corners the wall
    runs beside the road, at the two others a wing wall stands square to the tracks, away from the road."""
    C,t,n=J.C,J.t,J.n;k=int(g.KT.query(C)[1])//g.CH;top=J.z+J.top+.05;W=lambda u,s,h:np.array([*J.at(u,s),h]);F=lambda u,s:float(g.samp(g.ter,*J.at(u,s)[:,None])[0])+.2
    def wall(A,B,ha,hb,th,inn):   # a wall from A to B (u,s), its top from ha to hb; inn: to which side it is thick
        a0,b0=A,B;a1,b1=(A[0]+inn[0]*th,A[1]+inn[1]*th),(B[0]+inn[0]*th,B[1]+inn[1]*th);lo=min(F(*A),F(*B))-.8;V={(q,h):W(*p_,z_) for q,p_,hh in(('a0',a0,ha),('b0',b0,hb),('a1',a1,ha),('b1',b1,hb)) for h,z_ in((0,lo),(1,hh))};quad=lambda *q:[np.array([V[q[0]],V[q[1]],V[q[2]]]),np.array([V[q[0]],V[q[2]],V[q[3]]])]
        o=-(n*inn[0]+t*inn[1]);d=n*(B[0]-A[0])+t*(B[1]-A[1]);d/=np.hypot(*d)
        for q,up in((quad(('a0',0),('b0',0),('b0',1),('a0',1)),(*o,0)),(quad(('a1',0),('b1',0),('b1',1),('a1',1)),(*-o,0)),(quad(('b0',0),('b1',0),('b1',1),('b0',1)),(*d,0)),(quad(('a0',0),('a1',0),('a1',1),('a0',1)),(*-d,0))):put(g,'rl',k,'slab',q,CON,up)
        put(g,'rl',k,'slab',quad(('a0',1),('b0',1),('b1',1),('a1',1)),CON)
    if not g.mine(k):return
    at=lambda P,u:float(np.interp(u,*(lambda q:(q[:,0],q[:,1]) if q[0,0]<q[-1,0] else (q[::-1,0],q[::-1,1]))((lambda q:q[np.abs(q).max(1)<70])(np.c_[(P.X-C)@n,(P.X-C)@t]))))
    for e in(-1,1):   # west, east
        sg=-e;u=J.u[1] if sg>0 else J.u[0];s_=[at(P,u) for P in tracks];ed=(min(s_) if e<0 else max(s_))+e*HALF/J.cos;gr=F(u,ed+e*8);run=(top-gr)*SLOPE/J.cos;a=J.m(u)+e*(J.hl-.3)   # beside the road: level as far as the edge of the bank, then down with its slope
        h=lambda s:min(top,top-(s-ed)*e*J.cos/SLOPE);b=ed+e*(run-1.);wall((u,a),(u,b),h(a)+.35,h(b)+.35,.5,(-sg,0))
        A,B=J.wing_(e);d0=e*((J.at(*A)-J.at(u_:=A[0],at(tracks[int(np.argmax([e*at(P,A[0]) for P in tracks]))],A[0])))@J.q);z=lambda d:top-max(0.,d0+d-HALF)/SLOPE;l=float(np.hypot(B[0]-A[0],B[1]-A[1]));inn=(float(e*(J.d@n)),float(e*(J.d@t)))
        wall(A,B,z(0)+.4,max(z(l)+.4,gr+.7),.5,inn)
        c=at(tracks[int(np.argmax([e*at(P,u_) for P in tracks]))],u_);E=(u_,c+e*HALF/J.cos);put(g,'rl',k,'ground',[np.array([W(*A,z(0)),W(*E,top),W(E[0]+e*(J.d@n)*4,E[1]+e*(J.d@t)*4,top)]),np.array([W(*A,z(0)),W(E[0]+e*(J.d@n)*4,E[1]+e*(J.d@t)*4,top),W(A[0]+e*(J.d@n)*4,A[1]+e*(J.d@t)*4,z(0))])],SIDE)   # earth up to the corner
        print('abutment',e,'tracks at',np.round(s_,1),'wall beside the road from %.1f to %.1f'%(a,b),'wing from',np.round(A,1),'to',np.round(B,1),'top %.1f to %.1f, ground %.1f'%(z(0)+.4,max(z(l)+.4,gr+.7),gr))
    u0,u1=J.u;w=J.hl-.3;q=[W(u,J.m(u)+e*w,top) for u,e in((u0,-1),(u1,-1),(u1,1),(u0,1))];put(g,'rl',k,'ground',[np.array([q[0],q[1],q[2]]),np.array([q[0],q[2],q[3]])],TOP)   # ballast across the block
if __name__=='__main__':
    import pickle,sys
    T=pickle.load(open(sys.argv[1],'rb'))['tracks'];A=np.array([-4985.6,3063.7]);N=np.array([-4803.,2422.]);near=lambda p,w:max((X for X in T if cKDTree(X).query(p)[0]<80),key=len)
    a,b=near(A,0),near(N,1);json.dump(dict(adabari=dict(xy=np.round(a,1).tolist(),at=A.tolist(),top=8.88,flat=40,fall=.012),highway=dict(xy=np.round(b,1).tolist(),at=N.tolist(),top=6.8,flat=60,fall=.011)),open(F,'w'));print(len(a),len(b))
