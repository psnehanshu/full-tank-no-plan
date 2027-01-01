"""Bodies for vans: one outline seen from the side, rounded over into flat flanks.  Windows, seams, stripes and lamps are drawn as outlines and cut into the skin,
so they fit exactly.  The outline runs from the front edge of the floor over nose, windscreen and roof to the rear edge.  y forward, x right, z up, metres."""
import math,numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt as cdt
def fillet(P,n=4):   # corner points (y, z, radius) -> a line with rounded corners
    o=[]
    for i,p in enumerate(P):
        r=p[2] if len(p)>2 else 0;p=np.array(p[:2],float)
        if not r or i in(0,len(P)-1):o.append(p);continue
        a,b=np.array(P[i-1][:2],float)-p,np.array(P[i+1][:2],float)-p;a=p+a/np.linalg.norm(a)*min(r,np.linalg.norm(a)*.48);b=p+b/np.linalg.norm(b)*min(r,np.linalg.norm(b)*.48)
        for t in np.linspace(0,1,n+1):o.append((1-t)**2*a+2*t*(1-t)*p+t*t*b)
    return np.array(o)
def rrect(a0,a1,b0,b1,r,n=3):return fillet([((a0+a1)/2,b0),(a1,b0,r),(a1,b1,r),(a0,b1,r),(a0,b0,r),((a0+a1)/2,b0)],n)[:-1]
def rpoly(P,r,n=3):   # closed outline with rounded corners
    P=[tuple(p) for p in P];m=((P[0][0]+P[-1][0])/2,(P[0][1]+P[-1][1])/2);return fillet([m]+[(p[0],p[1],p[2] if len(p)>2 else r) for p in P]+[m],n)[:-1]
def grow(P,w):   # a closed outline made larger by w
    P=np.array(P,float);a=np.roll(P,1,0);b=np.roll(P,-1,0);u=P-a;v=b-P;u/=np.maximum(np.linalg.norm(u,axis=1,keepdims=True),1e-9);v/=np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9);n=np.stack([u[:,1]+v[:,1],-u[:,0]-v[:,0]],1);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9);x,y=P.T;s=1 if np.sum(x*np.roll(y,-1)-y*np.roll(x,-1))>0 else -1
    return P+n*s*w/np.maximum(np.abs((n*np.stack([u[:,1],-u[:,0]],1)).sum(1)),.5)[:,None]
def strip(P,w):   # an open line as a narrow closed outline
    P=np.array(P,float);d=np.gradient(P,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True);n=np.stack([-d[:,1],d[:,0]],1)*w/2;return np.r_[P+n,(P-n)[::-1]]
class Loaf:
    """prof: outline points (y, z, fillet); hw: half width; r: edge radius (number or function of y, z); arches: wheel openings (y, z, radius); warp: box -> real shape."""
    def __init__(s,bm,mats,prof,hw,r,arches,zb,warp,n=4,arc=4,uv=None,across=(-.5,0,.5)):
        s.across=across   # lines along the middle, for noses that are curved seen from above
        s.bm=bm;s.I={m:i for i,m in enumerate(mats)};s.P=fillet(prof,n);s.hw=hw;s.warp=warp;s.arches=arches;s.zb=zb;d=np.gradient(s.P,axis=0);s.L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(s.P,axis=0),axis=1))]
        e=np.diff(s.P,axis=0);e/=np.maximum(np.linalg.norm(e,axis=1,keepdims=True),1e-9);t=np.r_[e[:1],e[:-1]+e[1:],e[-1:]];t/=np.linalg.norm(t,axis=1,keepdims=True);s.T=t;s.N=np.stack([-t[:,1],t[:,0]],1);c=s.P.mean(0)   # inward
        if ((c-s.P)*s.N).sum()<0:s.N=-s.N
        s.r=np.array([r(*p) if callable(r) else r for p in s.P],float);s.arc=arc;s.F=[];s.S=[];s.uv=uv;s.top=s.P[:,1].max();s.mid=int(np.argmax(s.P[:,1]>s.top-.02)+np.sum(s.P[:,1]>s.top-.02)//2)
    def vert(s,p):return s.bm.verts.new(s.warp(*p))
    def s_of(s,z,back=False):   # height -> place along the outline, at the front or at the back
        k=s.mid;Z=s.P[:,1];L=s.L
        if back:return float(np.interp(-z,-Z[k:],L[k:]))
        q=np.maximum.accumulate(Z[:k+1]);return float(np.interp(z,q,L[:k+1]))
    def s_top(s,y):return float(np.interp(-y,-s.P[:,0],s.L))   # the same for a place on the roof or bonnet
    def t_of(s,x,l):   # metres from the middle -> 0..1 on the flat part, 1..2 round the edge
        r=float(np.interp(l,s.L,s.r));a=abs(x);f=s.hw-r;t=a/f if a<=f else 1+math.asin(min(1,(a-f)/r))/(math.pi/2);return math.copysign(t,x)
    def pos(s,t,l,o=0.):
        q=lambda A:np.stack([np.interp(l,s.L,A[:,0]),np.interp(l,s.L,A[:,1])],-1);p,n,r=q(s.P),q(s.N),float(np.interp(l,s.L,s.r));a=max(0,abs(t)-1)*math.pi/2;f=s.hw-r;x=min(1,abs(t))*f+(r+o)*math.sin(a);p=p+n*(r-(r+o)*math.cos(a) if a else -o);return (math.copysign(x,t),p[0],p[1])
    def end(s,P,mat,back=False,top=False,grown=0,frame=None):   # an outline (x, z) on the nose or the tail, or (x, y) from above
        P=np.array(P,float)
        if frame:s.end(grow(P,grown or .02),frame,back,top)
        Q=[]
        for x,z in P:l=s.s_top(z) if top else s.s_of(z,back);Q.append((s.t_of(x,l),l))
        s.F.append((np.array(Q),mat))
    def side(s,P,mat,frame=None,grown=.02,only=0):   # an outline (y, z) on the flank; mat None: a hole.  only: one side of the van (-1 left, 1 right)
        if frame:s.S.append((grow(P,grown),frame,only))
        s.S.append((np.array(P,float),mat,only))
    def fill(s,base,lines,feats,place,flip,mat0):   # triangles between the outlines
        ccw=lambda P:P if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(P,list(P[1:])+[P[0]]))>0 else P[::-1]
        base=ccw(base);V=[Vector(p) for p in base];F=[list(range(len(base)))];E=[];tag=[mat0]
        for a,b in lines:
            E.append((len(V),len(V)+1));V+=[Vector(a),Vector(b)]
        for P,m in feats:F.append(list(range(len(V),len(V)+len(P))));V+=[Vector(p) for p in ccw(P)];tag.append(m)
        ov,_,of,_,_,og=cdt(V,E,F,1,1e-5,True);R={};bm=s.bm
        for f,o in zip(of,og):
            if 0 not in o:continue
            m=tag[max(o)]
            if m is None:continue
            a=sum(ov[f[i-1]].x*ov[f[i]].y-ov[f[i]].x*ov[f[i-1]].y for i in range(len(f)))
            if (a<0)!=flip:f=f[::-1]
            for v in f:
                if v not in R:R[v]=bm.verts.new(s.warp(*place(ov[v].x,ov[v].y)))
            try:q=bm.faces.new([R[v] for v in f])
            except ValueError:continue
            q.material_index=s.I[m];q.smooth=True
    def build(s,mat='paint',belt=(),inner=None):
        K=s.arc;A=np.linspace(0,1,K+1)[1:];T=[-1-a for a in A[::-1]]+[-1,*s.across,1]+[1+a for a in A];E=s.L[-1];base=[(t,0) for t in T]+[(2,l) for l in s.L[1:-1]]+[(t,E) for t in T[::-1]]+[(-2,l) for l in s.L[-2:0:-1]]
        L=[((-2,l),(2,l)) for l in s.L[1:-1]]+[((t,0),(t,E)) for t in T[1:-1]]
        s.fill(base,L,s.F,lambda t,l:s.pos(t,l),True,mat)
        q=s.P+s.N*s.r[:,None];b=[tuple(p) for p in q];y0,y1=b[0][0],b[-1][0];low=[]
        for yc,zc,R in sorted(s.arches):   # along the floor from the back to the front
            a=math.asin(max(-1,min(1,(s.zb-zc)/R)));low+=[(yc-R*math.cos(t),zc+R*math.sin(t)) for t in np.linspace(a,math.pi-a,13)]
        loop=b+([(y1,s.zb)] if b[-1][1]>s.zb+.01 else [])+low+([(y0,s.zb)] if b[0][1]>s.zb+.01 else []);s.loop=loop;far=9
        for e in(-1,1):
            h=[((y0+far,z),(y1-far,z)) for z in belt];s.fill(loop,[] if not h else s.clip(h),[(P,m) for P,m,o in s.S if o in(0,e)],lambda y,z,e=e:(e*s.hw,y,z),e<0,mat)
            if inner:s.fill(loop,[] if not h else s.clip(h),[(P,None if m in(None,'clear') else inner) for P,m,o in s.S if o in(0,e) and m in(None,'clear')],lambda y,z,e=e:(e*(s.hw-.03),y,z),e>0,inner)
        for yc,zc,R in s.arches:   # the edge of the wheel opening
            a=math.asin(max(-1,min(1,(s.zb-zc)/R)));W=[(yc-R*math.cos(t),zc+R*math.sin(t)) for t in np.linspace(a,math.pi-a,13)]
            for e in(-1,1):
                R_=[[s.vert((e*x,y,z)) for y,z in W] for x in(s.hw,s.hw-.22)]
                for i in range(len(W)-1):f=s.bm.faces.new((R_[0][i],R_[0][i+1],R_[1][i+1],R_[1][i])[::e]);f.material_index=s.I['dark']
    def clip(s,H):   # level lines only where the flank is
        from shapely.geometry import Polygon,LineString
        g=Polygon(s.loop).buffer(-.004);o=[]
        for a,b in H:
            c=g.intersection(LineString([a,b]))
            for q in getattr(c,'geoms',[c]):
                if q.length>.02:x=list(q.coords);o.append((x[0],x[-1]))
        return o
    def sheet(s,V,mat,uv):   # a grid of points with a printed picture on it, rows from the bottom up
        R=[[s.bm.verts.new(s.warp(*p)) for p in r] for r in V];m,n=len(R)-1,len(R[0])-1
        for j in range(m):
            for i in range(n):
                f=s.bm.faces.new((R[j][i],R[j][i+1],R[j+1][i+1],R[j+1][i]));f.material_index=s.I[mat];f.smooth=True
                for l,(u,v) in zip(f.loops,((i,j),(i+1,j),(i+1,j+1),(i,j+1))):l[s.uv].uv=(uv[0]+(uv[2]-uv[0])*u/n,1-(uv[3]+(uv[1]-uv[3])*v/m))
    def decal(s,e,y0,y1,z0,z1,uv,mat='veh',o=.007,n=1,m=0,skew=None):   # a printed panel on the flank, readable from that side; uv: left, top, right, bottom in parts of the sheet
        Y=np.linspace(max(y0,y1),min(y0,y1),n+1) if e<0 else np.linspace(min(y0,y1),max(y0,y1),n+1);s.sheet([[(e*(s.hw+o),y+(skew(z) if skew else 0),z) for y in Y] for z in np.linspace(z0,z1,(m or math.ceil(abs(z1-z0)/.16))+1)],mat,uv)
    def face(s,x0,x1,z0,z1,uv,back=False,mat='veh',o=.007,n=1,m=0,top=False):   # the same on the nose, the tail or, from above, the roof
        X=np.linspace(x1,x0,n+1) if not back else np.linspace(x0,x1,n+1);g=(lambda q:s.s_top(q)) if top else (lambda q:s.s_of(q,back));L=np.linspace(g(z0),g(z1),(m or math.ceil(abs(z1-z0)/.16))+1);s.sheet([[s.pos(s.t_of(x,l),l,o) for x in X] for l in L],mat,uv)
    def at(s,x,z,back=False,o=0.):l=s.s_of(z,back);return Vector(s.warp(*s.pos(s.t_of(x,l),l,o)))
