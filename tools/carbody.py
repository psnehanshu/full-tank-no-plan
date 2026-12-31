"""Car bodies from measurements. cars/<name>.json holds curves and outlines measured on real cars (cameras of two or three photos solved,
one smooth surface fitted to outlines and shared points); this file turns them into a mesh.  y is forward, x right, z up, metres."""
import json,math,os,numpy as np
from scipy.interpolate import PchipInterpolator as PI,CubicSpline as CS
MATS=['paint','glass','dark','lamp','tail','chrome','plate','amber'];PAINT,GLASS,DARK,LAMP,TAIL,CHROME,PLATE,AMBER=range(8)
RADII=dict(edge=.13,nose=.22,tail=.17,low=.07,roof=.16,join=.10,hatch=.10,cabback=.06)
def smax(a,b,k):h=np.maximum(k-np.abs(a-b),0)/k;return np.maximum(a,b)+h**3*k/6
def curves(K,values=None):   # name: smooth curve, name': its slope.  values: all numbers in one row (used while fitting)
    o={};i=0
    for n,(k,v) in K.items():
        if values is not None:v=values[i:i+len(k)];i+=len(k)
        f=PI(k,v);d=f.derivative();a,b=k[0],k[-1];o[n]=(lambda x,f=f,a=a,b=b:f(np.clip(x,a,b)));o[n+"'"]=(lambda x,f=d,a=a,b=b:f(np.clip(x,a,b)))
    return o
def surface(P,q,C):
    """Below zero inside the car. Curves: W half width along y, B how the flank curves in with z, T/C bonnet-waist-boot line and crown, F/f nose and its curve
    in plan, R/r tail, Z underside, c/k screens and roof, G/S cabin width and lean, E/e back of a pickup's cab. C: kind, radii, bumps, zcab, ycab, yback."""
    k_=C['radii'];P=np.asarray(P,float);x,y,z=np.abs(P[...,0]),P[...,1],P[...,2];v=np.minimum(x,1.0);v2=v*v;fl=x-(q['W'](y)-q['B'](z))
    for kind,yc,zc,r,w,h in C['bumps']:   # wheel arches: a rolled edge (ring) or a wide flare (disc)
        d=np.hypot(y-yc,z-zc)-r;fl=fl-h*(np.exp(-(d/w)**2) if kind=='ring' else .5-.5*np.tanh(d/w))*np.clip((z-.08)/.05,0,1)
    tp=(z-(q['T'](y)-q['C'](y)*v2*(.6+.8*v2)))/np.sqrt(1+q["T'"](y)**2)
    fr=(y-(q['F'](z)-q['f'](z)*v2*(.7+.6*v2)))/np.sqrt(1+q["F'"](z)**2+(.8*v)**2);rr=(q['R'](z)+q['r'](z)*v2*(.7+.6*v2)-y)/np.sqrt(1+q["R'"](z)**2+(.5*v)**2);bo=smax(fl,fr,k_['nose'])
    if C['kind']!='hatch':bo=smax(bo,rr,k_['tail'])
    bo=smax(smax(bo,tp,k_['edge']),(q['Z'](y)-z)/np.sqrt(1+q["Z'"](y)**2),k_['low'])
    cs=(x-(q['G'](y)-q['S'](z)))/np.sqrt(1+q["S'"](z)**2);ct=(z-(q['c'](y)-q['k'](y)*v2*(.6+1.2*v2)))/np.sqrt(1+q["c'"](y)**2);ca=smax(cs,ct,k_['roof'])
    if C['kind']=='pickup':ca=smax(ca,(q['E'](z)+q['e'](z)*v2-y)/np.sqrt(1+q["E'"](z)**2),k_['cabback'])
    ca=np.maximum(np.maximum(ca,(C['zcab']-z)*C.get('zsoft',1)),y-C['ycab']-(1.05-z)*.5)
    if C['kind']=='sedan':ca=np.maximum(ca,C['yback']-y)
    u=-smax(-bo,-ca,k_['join']);return smax(u,rr,k_['hatch']) if C['kind']=='hatch' else u
# ---- flat outlines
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
    a=np.roll(p,1,0) if closed else np.r_[p[:1]*2-p[1:2],p[:-1]];b=np.roll(p,-1,0) if closed else np.r_[p[1:],p[-1:]*2-p[-2:-1]];u=p-a;v=b-p;u/=np.linalg.norm(u,axis=1,keepdims=True);v/=np.linalg.norm(v,axis=1,keepdims=True);n=np.stack([-u[:,1]-v[:,1],u[:,0]+v[:,0]],1);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
    return p+n*w/np.maximum(np.abs(n[:,0]*-u[:,1]+n[:,1]*u[:,0]),.35)[:,None]
def area(p):x,y=p[:,0],p[:,1];return .5*np.sum(x*np.roll(y,-1)-y*np.roll(x,-1))
class Body:
    """Half a car (x >= 0) as a grid on the surface; cut() draws outlines into it, solid() makes the recesses and the other half."""
    def __init__(s,C):
        s.C={'radii':{**RADII,**C.get('radii',{})},'bumps':C.get('bumps',[]),'zcab':C.get('zcab',.80),'zsoft':C.get('zsoft',1),'ycab':C.get('ycab',1.3),'yback':C.get('yback',-1.62),'kind':C['kind']};s.K=C['curves'];s.q=curves(s.K);s.grid(C)
    def g(s,P):return surface(P,s.q,s.C)
    def normal(s,P,h=.0015):
        P=np.asarray(P,float);N=np.stack([s.g(P+e)-s.g(P-e) for e in np.eye(3)*h],-1);N[np.abs(P[...,0])<1e-6,0]=0;return N/np.maximum(np.linalg.norm(N,axis=-1,keepdims=True),1e-9)
    def cast(s,o,d,far=1.6,n=161):   # first point of the surface along rays from outside
        o=np.atleast_2d(np.asarray(o,float));d=np.broadcast_to(np.asarray(d,float),o.shape);t=np.linspace(0,far,n);G=s.g(o[:,None]+d[:,None]*t[None,:,None]);a=np.arange(len(o));i=np.where((G<0).any(1),(G<0).argmax(1),np.abs(G).argmin(1));lo,hi=t[np.maximum(i-1,0)],t[i]
        for _ in range(26):
            m=(lo+hi)/2;k=s.g(o+d*m[:,None])<0;hi=np.where(k,m,hi);lo=np.where(k,lo,m)
        return o+d*hi[:,None]
    def side(s,l):return [tuple(p) for p in s.cast([(1.4,y,z) for y,z in l],(-1,0,0),1.3)]   # outlines given in one view, laid on the surface
    def front(s,l):return [tuple(p) for p in s.cast([(x,3.4,z) for x,z in l],(0,-1,0),2.4,241)]
    def back(s,l):return [tuple(p) for p in s.cast([(x,-3.6,z) for x,z in l],(0,1,0),2.6,261)]
    def top(s,l):return [tuple(p) for p in s.cast([(x,y,2.2) for x,y in l],(0,0,-1),1.8,181)]
    def grid(s,C):
        y0,y1=C['core'];zs=lambda y:np.interp(y,*C.get('axis',([-1.4,1.4],[.62,.56])));wall=C.get('wall')
        def out(o,d):
            t=np.linspace(.05,1.9,75);G=s.g(o+d[:,None]*t[None,:,None])<0;i=len(t)-1-G[:,::-1].argmax(1);lo=t[i];hi=t[np.minimum(i+1,len(t)-1)]
            for _ in range(26):m=(lo+hi)/2;k=s.g(o+d*m[:,None])<0;lo=np.where(k,m,lo);hi=np.where(k,hi,m)
            return o+d*lo[:,None]
        def even(P,n):   # points evenly spaced along a section and closer where it bends
            l=np.linalg.norm(np.diff(P,axis=0),axis=1);u=np.diff(P,axis=0)/np.maximum(l,1e-9)[:,None];b=np.r_[0,np.arccos(np.clip((u[1:]*u[:-1]).sum(1),-1,1))];w=np.r_[0,np.cumsum(l/l.sum()+.55*b/max(b.sum(),1e-9))];return np.interp(np.linspace(0,w[-1],n),w,np.arange(len(w)))
        n=33;Y=np.r_[np.linspace(y0,y1,int((y1-y0)/.062)+1)]
        for a,b,c in C.get('dense',[]):Y=np.r_[Y,np.linspace(a,b,c)]
        Y=np.unique(Y.round(4))
        if wall is not None:Y=np.unique(np.r_[Y[abs(Y-wall)>.05],wall+.04,wall-.04])
        Y=Y[np.r_[True,np.diff(Y)>.012]];A=np.linspace(-np.pi/2,np.pi/2,361);D=np.stack([np.cos(A),0*A,np.sin(A)],1);AA=[];S=[]
        for y in Y:AA.append(np.interp(even(out(np.array([0,y,zs(y)]),D),n),np.arange(361),A))
        AA=np.array(AA);AA[1:-1]=(AA[:-2]+2*AA[1:-1]+AA[2:])/4
        for y,a in zip(Y,AA):
            R=out(np.array([0,y,zs(y)]),np.stack([np.cos(a),0*a,np.sin(a)],1))
            if wall is not None and S and abs(y-wall-.04)<1e-6:   # a pickup's upright cab wall: extra rows between the two sections
                for t in (.12,.3,.5,.7,.88):
                    M=S[-1]*(1-t)+R*t
                    for _ in range(12):N=s.normal(M);M=M-N*np.clip(s.g(M),-.03,.03)[:,None]*np.array([1,1,.15])
                    M[[0,-1],0]=0;S.append(M)
            S.append(R)
        def cap(y,a,sg,m=15):
            ph=np.linspace(0,np.pi/2,121);o=np.array([0,y,zs(y)]);mk=lambda ph:np.stack([np.outer(np.cos(ph),np.cos(a)),sg*np.repeat(np.sin(ph)[:,None],len(a),1),np.outer(np.cos(ph),np.sin(a))],-1);P=out(o,mk(ph).reshape(-1,3)).reshape(121,len(a),3)
            return list(out(o,mk(np.interp(np.mean([even(P[:,j],m) for j in range(len(a))],0),np.arange(121),ph)).reshape(-1,3)).reshape(m,len(a),3)[1:])
        rows=cap(Y[0],AA[0],-1)[::-1]+S+cap(Y[-1],AA[-1],1);V=np.array(rows);V[:,0,0]=V[:,-1,0]=0;h=len(rows);V=V.reshape(-1,3);V[np.abs(V[:,0])<1e-6,0]=0;F=[]
        same={int(v):0 for v in range(n)};same.update({v+(h-1)*n:(h-1)*n for v in range(n)})   # the poles are single points
        for i in range(h-1):
            for j in range(n-1):
                f=[same.get(v,v) for v in(i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1)];f=[v for k,v in enumerate(f) if v!=f[k-1]]
                if len(f)>2:F.append(f[::-1])
        c=V[F[len(F)//2]]
        if np.cross(c[1]-c[0],c[2]-c[0])@s.normal(c[:1])[0]<0:F=[f[::-1] for f in F]
        s.V,s.F,s.m,s.t=V,F,[PAINT]*len(F),['']*len(F)
    def basis(s,d):d=np.array(d,float)/np.linalg.norm(d);u=np.cross([0,0,1] if abs(d[2])<.99 else [0,1,0],d);u/=np.linalg.norm(u);return d,np.stack([u,np.cross(d,u)],1)   # u x w = d
    def cut(s,d,feats,face=.12,only=None):
        """Draw outlines seen along d. feats: (points, material, tag, kind, width, corners); kinds: area, inset (an area made smaller by width), seam (a thin line), guide (only adds edges)."""
        from mathutils import Vector
        from mathutils.geometry import delaunay_2d_cdt
        d,B=s.basis(d);polys=[];meta=[]
        for P,mi,tag,kind,w,co in feats:
            cl=kind in('area','inset');p=curve(P,tuple(co),cl)@B
            if cl:
                if area(p)<0:p=p[::-1]
                if kind=='inset':p=offset(p,w)
                polys.append(p)
            else:
                a,b=offset(p,w/2,False),offset(p,-w/2,False);r=np.r_[b,a[::-1]];polys.append(r if area(r)>0 else r[::-1])
            meta.append((mi,tag))
        lo=np.min([p.min(0) for p in polys],0)-.10;hi=np.max([p.max(0) for p in polys],0)+.10;N=s.normal(s.V)
        idx=[i for i,f in enumerate(s.F) if ((c:=s.V[f].mean(0)@B)>lo).all() and (c<hi).all() and (N[f]@d).min()>face and (only is None or only(s.V[f].mean(0)))];vm={};vs=[];F2=[]
        sg=1 if sum(area(s.V[s.F[i]]@B) for i in idx)>0 else -1
        def flat(f):   # leaves out faces seen so edge-on that they fold over themselves
            p=s.V[f]@B;return all(sg*area(p[list(t)])>1e-9 for t in ([(0,1,2)] if len(f)==3 else [(0,1,2),(0,2,3)] if len(f)==4 else [range(len(f))]))
        idx=[i for i in idx if flat(s.F[i])]
        for i in idx:
            for v in s.F[i]:
                if v not in vm:vm[v]=len(vs);vs.append(v)
            F2.append([vm[v] for v in s.F[i]])
        P2=[s.V[v]@B for v in vs];nb=len(F2);nv=len(vs)
        for p in polys:F2.append(list(range(len(P2),len(P2)+len(p))));P2+=list(p)
        ov,_,of,oi,_,og=delaunay_2d_cdt([Vector(p) for p in P2],[],F2,1,1e-6,True);new=[None]*len(ov);home={}
        for f,o in zip(of,og):
            b=[k for k in o if k<nb]
            if b:
                for v in f:home.setdefault(v,b[0])
        rows=[]
        for v,o in enumerate(oi):
            b=[k for k in o if k<nv]
            if b:new[v]=vs[b[0]]
            elif v in home:
                f=s.V[s.F[idx[home[v]]]];n=np.cross(f[1]-f[0],f[2]-f[0]);n=n if n@d>1e-9 else d;p=B@np.array(ov[v]);new[v]=len(s.V)+len(rows);rows.append(p+d*np.clip((f[0]-p)@n/(d@n),(f@d).min()-.02,(f@d).max()+.02))
        if rows:   # settle new points on the true surface
            R=np.array(rows);mid=np.abs(R[:,0])<2e-4;R[mid,0]=0;e=d*[0,1,1];D=np.where(mid[:,None],e/max(np.linalg.norm(e),1e-9),d)   # points on the middle line stay there
            for _ in range(8):R=R-D*np.clip(s.g(R)/np.maximum((s.normal(R)*D).sum(1),.15),-.02,.02)[:,None]
            s.V=np.r_[s.V,R]
        dead=set(idx);F=[];M=[];T=[]
        for i,f in enumerate(s.F):
            if i not in dead:F.append(f);M.append(s.m[i]);T.append(s.t[i])
        for f,o in zip(of,og):
            b=[k for k in o if k<nb]
            if not b:continue
            m,t=s.m[idx[b[0]]],s.t[idx[b[0]]]
            for k in sorted(o):
                if k>=nb and meta[k-nb][0] is not None:m,t=meta[k-nb][0],t if meta[k-nb][1] is None else meta[k-nb][1]
            F.append([new[v] for v in f]);M.append(m);T.append(t)
        s.F,s.m,s.t=F,M,T
    def floor(s,core,lim=.80):   # the flat bottom as one clean dark area: where the body has turned under, all the way round
        Y=np.arange(core[0]-.75,core[1]+.75,.03);X=np.linspace(0,1,51);G=np.array([(x,y,-.6) for y in Y for x in X]);P=s.cast(G,(0,0,1),1.2,121);N=s.normal(P);ok=((N[:,2]<-lim)&(np.abs(s.g(P))<.002)&(P[:,2]<.6)).reshape(len(Y),len(X));w=[]
        for y,o in zip(Y,ok):
            if o[0]:k=len(X) if o.all() else int(np.argmin(o));w.append((X[k-1],y))
        w=np.array(w);k=np.array([1,2,3,2,1])/9;x=np.convolve(np.pad(w[:,0],2,mode='edge'),k,'valid');w[2:-2,0]=x[2:-2];w=w[w[:,0]>.05];R=[(-.03,w[0,1]-.012)]+[tuple(a) for a in w[:-2:3]]+[tuple(w[-1]),(-.03,w[-1,1]+.012)]
        s.cut((0,0,-1),[([(a,b,0) for a,b in R],DARK,None,'area',0,(0,1,len(R)-2,len(R)-1))],lim*.45,lambda c:c[2]<.6)
    def underside(s,arches,x=.44):   # dark below, open above the wheels (arches: the wheel openings as y, z)
        N=s.normal(s.V);R=[(min(p[0] for p in a)+.015,max(p[0] for p in a)-.015) for a in arches]
        for i,f in enumerate(s.F):
            n=N[f].mean(0)[2];c=s.V[f].mean(0)
            if s.t[i]!='arch' and c[0]>x-.06 and n<-.35 and any(a<c[1]<b for a,b in R):s.t[i]='gone'
            elif n<-.8 and s.m[i]==PAINT:s.m[i]=DARK
        k=[i for i,t in enumerate(s.t) if t!='gone'];s.F=[s.F[i] for i in k];s.m=[s.m[i] for i in k];s.t=[s.t[i] for i in k]
    def solid(s,deep,well=.40,lip=.235):
        """Recesses (deep: tag -> depth, or (depth, direction, wall material); negative stands proud), wheel wells, then the mirrored half: vertices, faces, materials, a normal per corner."""
        V=[tuple(v) for v in s.V];N=[tuple(n) for n in s.normal(s.V)];F=[];M=[];C=[]
        def add(f,m,n=None):
            f=[v for k,v in enumerate(f) if v!=f[k-1]]
            if len(set(f))<3 or all(abs(V[v][0])<1e-6 for v in f):return
            F.append(list(f));M.append(m);C.append([N[v] for v in f] if n is None else [n]*len(f))
        def rim(tag):
            E={(a,b) for f,t in zip(s.F,s.t) if t==tag for a,b in zip(f,f[1:]+f[:1])};return [(a,b) for a,b in E if (b,a) not in E and not(abs(V[a][0])<1e-6 and abs(V[b][0])<1e-6)]
        def wall(E,mp,mi):
            for a,b in E:
                f=[a,b,mp[b],mp[a]];p=[np.array(V[v]) for v in f];n=np.cross(p[2]-p[0],p[3]-p[1]);L=np.linalg.norm(n)
                if L>1e-10:add(f,mi,tuple(n/L))
        def copy(vs,fn):
            mp={}
            for v in vs:mp[v]=len(V);V.append(tuple(fn(np.array(V[v]),np.array(N[v]))));N.append(N[v])
            return mp
        for tag,h in deep.items():
            h,dr,wm=h if isinstance(h,(tuple,list)) else (h,None,DARK);fs=[(f,m) for f,m,t in zip(s.F,s.m,s.t) if t==tag]
            if not fs:continue
            mp=copy({v for f,_ in fs for v in f},lambda p,n:p-(n if dr is None else np.array(dr,float))*h*([1,1,1] if abs(p[0])>1e-6 else [0,1,1]))
            for f,m in fs:add([mp[v] for v in f],m)
            wall(rim(tag),mp,wm)
        fs=[f for f,t in zip(s.F,s.t) if t=='arch'];E=rim('arch');vs={v for e in E for v in e};E=[e for e in E if max(V[e[0]][2],V[e[1]][2])>lip];li=copy(vs,lambda p,n:p-[.016,0,0]);wall(E,li,s.C.get('lipmat',PAINT));dp=copy(vs,lambda p,n:np.array([well,p[1],p[2]]));wall([(li[a],li[b]) for a,b in E],{li[v]:dp[v] for v in vs},DARK)
        mp=copy({v for f in fs for v in f},lambda p,n:np.array([well,p[1],p[2]]))
        for f in fs:add([mp[v] for v in f],DARK,(1,0,0))
        for f,m,t in zip(s.F,s.m,s.t):
            if t not in deep and t!='arch':add(f,m)
        V=np.array(V);n=len(V);mid=np.abs(V[:,0])<1e-6;mp=np.where(mid,np.arange(n),np.arange(n)+n)
        for i in range(len(F)):F.append([int(mp[v]) for v in F[i][::-1]]);M.append(M[i]);C.append([(-c[0],c[1],c[2]) for c in C[i][::-1]])
        return np.r_[V,V*[-1,1,1]],F,M,C
def load(name):return json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'cars',name+'.json')))
def half(P,mid=True):   # the x >= 0 part of an outline drawn across the middle; the cut lies exactly at x = 0
    P=[np.array(p,float) for p in P];o=[]
    for a,b in zip(P,P[1:]+P[:1]):
        if a[0]>=0:o.append(a)
        if (a[0]<0)!=(b[0]<0):t=a[0]/(a[0]-b[0]);p=a+(b-a)*t;p[0]=0;o.append(p)
    return o
