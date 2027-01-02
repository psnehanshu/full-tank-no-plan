"""What makes AT Road recognisable: the railway bridge at Adabari with its painted walls, the long Nilachal flyover from Maligaon to the Kamakhya
gate with its arm to Pandu, the footbridges, the wall paintings along the river, the Dinesh Goswami flyover and the rainbow bridge over the
Bharalu at Bharalumukh, the narrow flyover at Athgaon, the bazaar and the station side of Paltan Bazar.
Shapes, colours and places were read off street-level photos; pictures, signs and shop names are drawn or invented here."""
import json,math,os,numpy as np,shapely
from types import SimpleNamespace as NSp
import seam,atroad as N,landmarks as L0,fronts
from jaluk_kit import Kit,Seg,two,PC
HERE=os.path.dirname(os.path.abspath(__file__))
cone=L0.cone;CLEAR=[];NOWALL=[];places=NSp(FLATS=[]);approach=NSp(NOBUILD=[]);amingaon=NSp(NOBUILD=[])
p_=N.p;F0,F1,SP=N._f0,N._f1,N.SP1
WHITE=(.93,.93,.90);CREAM=(.90,.84,.66);ORANGE=(.76,.33,.10);BLUEG=(.43,.52,.60);GIRD=(.44,.41,.37);LILAC=(.66,.60,.78);RUSTY=(.42,.20,.12);DARK=(.07,.07,.075)
NAMES=json.load(open(HERE+'/names_at.json'));NI={r[0]:(i,r[4],bool(r[3])) for i,r in enumerate(NAMES)}
# ---------- the two arms that leave the road: centre line, heights above the ground at the road
PANDU=[(-2842,3179.8),(-2862,3181.5),(-2882,3189),(-2902,3205),(-2920,3226),(-2940,3247),(-2955,3267),(-2968,3288),(-2980,3311),(-2996,3344),(-3013,3383),(-3028,3424),(-3036,3450)]
GOSW=[(284,4589),(296,4594),(340,4611),(385,4628),(431,4644),(476,4661),(510,4674),(540,4690),(562,4712),(574,4740),(577,4770),(575,4805),(574,4840),(582,4876),(604,4903),(636,4930),(664,4955)]
ROAM=[shapely.LineString(PANDU[1:]).buffer(34),shapely.LineString(GOSW[6:]).buffer(26)];WAY_ENDS=[(-3040,3462),(672,4962)]   # the ground roads below them can be driven as well
def taken(X,c):   # mapped roads that are the arms themselves, not roads on the ground
    if c not in('primary','secondary','trunk','tertiary'):return False
    for A in(PANDU[2:-1],GOSW[1:8]):
        l=shapely.LineString(A)
        if shapely.distance(shapely.points(X),l).max()<5.5:return True
    return False
def prep(G):
    P_=G['P_'];body=shapely.union_all([shapely.LineString(PANDU).buffer(6.5),shapely.LineString(GOSW).buffer(7.5)]+[shapely.Polygon(q) for q in plots(G)]);shapely.prepare(body)
    n=len(P_['blds']);P_['blds']=[b for b in P_['blds'] if not body.intersects(shapely.Polygon(b['c']))];print('houses cleared',n-len(P_['blds']))
    fronts.blend(G)(shapely.union_all([body]+[shapely.Polygon([spot(G,a-.44,r),spot(G,a+.44,r),spot(G,a+.44,l),spot(G,a-.44,l)]) for a,l,r in STAIRS]))
def spot(G,a,o):H,sta=G['H'],G['sta'];j=float(np.interp(a,sta,np.arange(H.n)));i=int(min(j,H.n-2));f=j-i;return H.X[i]*(1-f)+H.X[i+1]*f+H.L[i]*o
PLOT=[(1006.1,1007.4,19,46),(1006.5,1007.5,-42,-15),(1012.5,1013.5,-44,-15),(1106.1,1107.,-42,-13),(1134.6,1135.6,13,42),(1153.1,1154.1,11,36),(1154.2,1155.7,10,30),(1156.2,1157.4,-34,-9.5),(1157.4,1158.1,-30,-9.5),(1159.4,1160.1,-46,-24)]   # own buildings stand here: stations, offsets
STAIRS=[(N.p('03/13',30),17.,-18.),(N.p('03/24',28),16.5,-17.5),(N.p('06/1',16),17.,-16.),(N.p('12/21',10),12.5,-12.5)]   # footbridges with their stairs: station, how far out
def plots(G):return [[spot(G,a,c),spot(G,b,c),spot(G,b,d),spot(G,a,d)] for a,b,c,d in PLOT]
class Arm:pass
def arm(G,X,w,zf):   # path of an arm: w half width, zf: list of (distance, height)
    P=G['along'](X,3.,2.5) if 'along' in G else None
    return P
def smooth(G,X,step=3.,sm=2.2):
    l=shapely.LineString(X);n=max(8,int(l.length/step));q=shapely.get_coordinates(shapely.line_interpolate_point(l,np.linspace(0,l.length,n+1)));g1=G['g1'];P=G['Path'](np.c_[g1(q[:,0],sm),g1(q[:,1],sm)]);P.sec=np.minimum(G['KT'].query(P.X)[1]//G['CH'],G['NS']-1);return P
def plan(G,JN):
    H,g1,samp,ter,KT=G['H'],G['g1'],G['samp'],G['ter'],G['KT'];g0=np.zeros(H.n,bool);F=lambda p:samp(ter,*np.atleast_2d(p).T)+.2
    A=smooth(G,PANDU);B=smooth(G,GOSW);ia=KT.query(A.X)[1];ib=KT.query(B.X)[1]
    zd=G['dz'][1][ia];e=F(A.X[-1:])[0]+.06;off=((A.X-H.X[ia])*H.L[ia]).sum(1);j=int(np.argmax(off>8.6));s=A.s-A.s[j]
    A.z=np.where(s<=0,zd-.012,np.nan);L_=A.s[-1]-A.s[j];z0=zd[j]-.012;f=np.clip(s/L_,0,1);A.z=np.where(s<=0,A.z,z0+(e-z0)*(f*.75+.25*f*f*(3-2*f)));A.j=j;A.w=3.9
    hz=G['hz'];s=B.s;top=hz[ib[0]]+6.9;k=int(np.argmin(np.hypot(*(B.X-(584,4706)).T)));up=np.interp(s,[0,12,40,150,180],[.02,.25,1.5,6.3,6.6]);B.z=hz[ib]+up;m=s>230;a=int(np.argmax(m));e=F(B.X[-1:])[0]+.06;f=np.clip((s-s[a])/(s[-1]-s[a]),0,1);B.z=np.where(m,B.z[a]+(e-B.z[a])*(f*.7+.3*f*f*(3-2*f)),B.z);B.z=g1(B.z,2.5);B.z[0]=hz[ib[0]]+.02;B.w=3.9;B.k=k
    ga=g0.copy();i0,i1=sorted((int(ia[0]),int(ia[j+2])));ga[i0-3:i1+3]=1
    roam=shapely.union_all(ROAM);shapely.prepare(roam)
    return dict(zone=shapely.union_all([shapely.LineString(PANDU).buffer(7),shapely.LineString(GOSW).buffer(7)]),gap={1:g0.copy(),-1:g0.copy()},F=F,pandu=A,gosw=B,mouth=ga,roam=roam)
class PSeg(Seg):   # the edge of an arm; positions are metres from its start
    def __init__(s,g,P,sd,o):s.g=g;s.n='P';s.P=P;s.v=None;s.edge=True;s.dr=sd;s.key=P.s;s.c=np.full(P.n,sd*o);s.z=P.z;s.up=True;s.lim=1.3;s.w=.9
# ---------- helpers
class S(Kit):
    def __init__(s,G):g=NSp(**G);super().__init__(g,NSp(cone=cone));g.J={'F':g.JK['F']};s.keep=shapely.Polygon();s.r=np.random.default_rng(1971)
    def cut(s,e,a,b,o):   # the stretches of a..b that do not close the mouth of a side road; they end at points of the road
        if e not in('GE','GW','GM'):return [(a,b)]
        q=s[e];a,b=sorted((a,b));k=np.arange(a,b+.01,.01);ok=np.ones(len(k),bool);V=q.key[q.rng(a,b)];i=np.interp(k,q.key,np.arange(q.P.n));o=np.broadcast_to(np.asarray(o,float),(q.P.n,));Y=q.P.X+q.P.L*(q.c+q.dr*o)[:,None];X=np.c_[np.interp(i,np.arange(q.P.n),Y[:,0]),np.interp(i,np.arange(q.P.n),Y[:,1])]
        for m in s.g.JN.mouths:
            if a-1<m['sta']<b+1:d=X-m['p'];u=m['u'];f=d@u;ok&=~((f>-4)&(f<16)&(np.abs(d@np.array([-u[1],u[0]]))<m['w']/2+1.))
        out=[]
        for i,j in s.g.runs(ok):
            c,d=k[i],k[j-1];c=a if i==0 else min(V[V>=c-1e-6],default=b);d=b if j==len(k) else max(V[V<=d+1e-6],default=a)
            if d-c>.06:out.append((float(c),float(d)))
        return out
    def clear(s,e,k,o,r=0.):   # is this spot outside the mouths of the side roads?
        p=s[e].at(0,o,k=k).p;return not any(-4<(p-m['p'])@m['u']<16 and abs((p-m['p'])@np.array([-m['u'][1],m['u'][0]]))<m['w']/2+1+r for m in s.g.JN.mouths if abs(m['sta']-k)<1.)
    def iron(s,e,a,b,o,*q,**k):
        for c,d in s.cut(e,a,b,o):super().iron(e,c,d,o,*q,**k)
    def bar(s,e,a,b,o,*q,**k):
        for c,d in s.cut(e,a,b,o):super().bar(e,c,d,o,*q,**k)
    def kerb(s,e,a,b,o,*q,**k):
        for c,d in s.cut(e,a,b,o):super().kerb(e,c,d,o,*q,**k)
    def flat(s,e,a,b,o1,o2,*q,**k):
        for c,d in s.cut(e,a,b,(np.asarray(o1)+np.asarray(o2))/2):super().flat(e,c,d,o1,o2,*q,**k)
    def picture(s,e,a,b,o,h0,h1,mt='mural',row=0,L=16.,face=1,z=None,ob='rpj',rows=8,c=(1,1,1),m=None,u0=0.):   # upright, its length along the road; face 1: seen from the road, -1 from outside
        q=s[e];g=s.g;P=q.P;M=q.rng(a,b) if m is None else m&q.rng(a,b);o=np.broadcast_to(np.asarray(o,float),(P.n,));z=q.z if z is None else z;h0,h1=(np.broadcast_to(np.asarray(h,float),(P.n,)) for h in(h0,h1));v0,v1=1-(row+.97)/rows,1-(row+.03)/rows
        for i,j in g.runs(M):
            sec=np.arange(i,j)//g.CH if P is g.H else P.sec[i:j];cuts=np.r_[0,np.flatnonzero(np.diff(sec))+(0 if P is not g.H else 1),j-i-1]
            for c0,c1 in zip(cuts,cuts[1:]):
                if c1<=c0:continue
                I=np.arange(i+c0,i+c1+1);k=int(I[0]//g.CH if P is g.H else P.sec[I[len(I)//2]]);k=min(k,g.NS-1)
                if not g.mine(k):continue
                X=P.X[I]+P.L[I]*(q.c[I]+q.dr*o[I])[:,None];n=len(I);V=np.r_[np.c_[X,z[I]+h0[I]],np.c_[X,z[I]+h1[I]]];u=(P.s[I]*q.dr*face+u0)/L;U=np.r_[np.c_[u,np.full(n,v0)],np.c_[u,np.full(n,v1)]];J=np.arange(n-1);T=np.r_[np.c_[J,J+1,J+n+1],np.c_[J,J+n+1,J+n]];g.get(ob,k,mt).add(V,T if q.dr*face>0 else T[:,::-1],U,c)
    def put(s,x,o,f,z,w,h,mt,uv,c=(1,1,1),turn=0.,ob='bb',both=False):s.board(x,o,f,z,w,h,mt,c,uv,back=(mt,c,uv) if both else None,turn=turn,ob=ob)
    def name(s,x,o,f,z,w,id_,turn=0.,ob='bb',both=False,frame=True):   # lettering w metres wide
        i,px,bg=NI[id_];n=len(NAMES);h=w*96/(px+40);u=(1024-px-40)/2048;s.put(x,o,f,z,w,h,'names2',(u,1-(i+.99)/n,1-u,1-(i+.01)/n),turn=turn,ob=ob,both=both);return h
    def sheet2(s,x,o,f,z,w,cell,turn=0.,posts=(),both=False,c=(.45,.47,.46)):   # one of the direction boards
        h=w/4;r,q=cell//2,cell%2;s.board(x,o,f,z,w,h,'signs2',(1,1,1),(q/2+.002,1-(r+1)/4+.004,q/2+.498,1-r/4-.004),back=('plain',(.45,.47,.46)),turn=turn)
        for p in posts:s.box(x,o+p,f+.12,-.2,(.16,.16,z+h+.3),c,ob='lm')
    def row(s,e,a,b,*q,**k):   # rows run with the traffic: on the right side from b back to a
        super().row(e,*((b,a) if s[e].dr<0 and a<b else (a,b)),*q,**k)
    def run(s,e,a,b,gap,start=0.):return s[e].walk(a,b,gap,start)
    def every(s,e,a,b,gap,o,z,size,c,mt='plain',ob='fc',start=0.,f=0.):   # the same box again and again
        for k in s.run(e,a,b,gap,start):
            if e[0]=='G' and not s.clear(e,k,o):continue
            x=s[e].at(0,o,f,k=k);s.g.boxm(s.g.get(ob,x.k,mt),[*x.p,float(np.interp(k,s[e].key,s[e].z))+z+size[2]/2],size,x.yaw,c)
    def kind(s,nm,e,a,b,gap,o,turn=0.,start=0.,f=0.,z=0.):
        for k in s.run(e,a,b,gap,start):
            if e[0]=='G' and not s.clear(e,k,o):continue
            x=s[e].at(0,o,f,k=k);s.g.prop(nm,x.p,(float(np.interp(k,s[e].key,s[e].z)) if s[e].up else x.z)+z,x.yaw+turn,k=x.k)
    def quad(s,ob,mt,k,V,n,c,uv=None):   # flat shape that looks towards n
        V=np.asarray(V,float);m=np.cross(V[1]-V[0],V[2]-V[0]);T=[[0,i,i+1] for i in range(1,len(V)-1)];T=T if m@np.asarray(n,float)>=0 else [t[::-1] for t in T];s.g.get(ob,k,mt).add(V,T,uv,c)
    def extr(s,ob,mt,x,pts,half,c,o=0.,f=0.,turn=0.):   # outline across the road (left, height above the sea), pulled out along it
        a=x.yaw+turn;l=np.array([-math.cos(a),-math.sin(a)]);t=np.array([-math.sin(a),math.cos(a)]);q=x.p+x.l*o+x.t*f;A=[[*(q+l*u-t*half),h] for u,h in pts];B=[[*(q+l*u+t*half),h] for u,h in pts];M=np.mean(np.array(A+B),0);s.quad(ob,mt,x.k,A,[*-t,0],c);s.quad(ob,mt,x.k,B,[*t,0],c)
        for i in range(len(pts)):j=(i+1)%len(pts);V=np.array([A[i],A[j],B[j],B[i]]);s.quad(ob,mt,x.k,V,V.mean(0)-M,c)
    def tree(s,x,o,f,sc=1.,nm='tree0'):q=x.p+x.l*o+x.t*f;s.g.prop(nm,q,s.g.J['F'](q)[0]-.25,s.r.uniform(0,6.3),sc*s.r.uniform(.92,1.08),k=x.k)
    # ---------- bridges
    def part(s,e,a,b):   # the piece of a road from a to b with points exactly at both ends, so that walls and decks meet; the function brings any row of numbers along
        q=s[e];g=s.g;P=q.P;a,b=sorted((q.k_(a),q.k_(b)));t=.1*float(np.median(np.diff(q.key)));K=np.r_[a,q.key[(q.key>a+t)&(q.key<b-t)],b];f=lambda v:np.interp(K,q.key,np.broadcast_to(np.asarray(v,float),(P.n,)))
        Q=g.Path(np.c_[f(P.X[:,0]),f(P.X[:,1])]);Q.L=np.c_[f(P.L[:,0]),f(P.L[:,1])];Q.s=f(P.s);Q.sec=np.minimum(g.KT.query(Q.X)[1]//g.CH,g.NS-1);return Q,f
    def sheet(s,e,a,b,o,z0,z1,face,mt='wash',c=(.93,.93,.90),ob='rpj',vs=3.,m=None):
        if m is not None:return super().sheet(e,a,b,o,z0,z1,face,mt,c,ob,vs,m)
        q=s[e];Q,f=s.part(e,a,b);x=f(q.c+q.dr*np.asarray(o,float));z0,z1=f(z0),f(z1)
        for w in((1,-1) if face==0 else (face,)):u,v=(z0,z1) if w*q.dr>0 else (z1,z0);s.g.rib(Q,ob,mt,x,u,x,v,None,(0,1) if w*q.dr>0 else (1,0),vs,c,1)
    def deck(s,a,b,offs,W,dep=1.45,e='HM',col=GIRD,slab=(.56,.54,.50),edge=(.60,.58,.53),c0=0.,brace=14.):   # slab, plate girders; offs: where they run, W: half width of the slab
        q=s[e];g=s.g;P,f=s.part(e,a,b);m=None;W_=c0;W,c0,z=f(W),f(c0),f(q.z)
        g.rib(P,'rpb','slab',c0-W,z-.34,c0+W,z-.34,m,(0,3),4.,slab);g.rib(P,'rpb','slab',c0+W,z-.34,c0+W,z+.02,m,(0,.3),4.,edge);g.rib(P,'rpb','slab',c0-W,z+.02,c0-W,z-.34,m,(0,.3),4.,edge)
        for o in offs:g.prof(P,'rpb','steel',c0+o,z,[(.05,-.34),(.05,-.34-dep),(.24,-.34-dep),(.24,-.42-dep),(-.24,-.42-dep),(-.24,-.34-dep),(-.05,-.34-dep),(-.05,-.34)],m,c=col)
        for k in q.walk(a,b,brace,brace/2):
            x=q.at(0,0,k=k);zz=float(np.interp(k,q.key,q.z));cc=float(np.interp(k,q.key,np.broadcast_to(np.asarray(W_,float),(q.P.n,))))
            for u,v in zip(offs,offs[1:]):
                A,B=x.p+x.l*(cc+u),x.p+x.l*(cc+v)
                for h0,h1 in((-.5,-.2-dep),(-.2-dep,-.5)):g.beam(g.get('rpb',x.k,'steel'),[*A,zz+h0],[*B,zz+h1],.09,.09,tuple(.9*np.array(col)))
    def pier(s,e,n,o,R,W,pic=None,cap=BLUEG,dep=1.87,c=(.66,.65,.61),capH=1.7):   # round pier with a hammerhead
        x=s[e].at(n,o);z0=float(s.g.J['F'](x.p)[0]);z1=float(np.interp(s[e].k_(n),s[e].key,s[e].z))-dep;top=z1-capH
        g=s.g;cone(g.get('lm',x.k,'wash'),x.p,[(R+.5,z0-.6),(R+.5,z0+.32),(R,z0+.34),(R,top)],c,14);cone(g.get('lm',x.k,'plain'),x.p,[(R+.03,z0+.34),(R+.03,z0+.62)],(.12,.12,.12),14)
        s.extr('lm','steel',x,[(-W,z1),(W,z1),(W,z1-.55),(R+.35,top-.05),(-R-.35,top-.05),(-W,z1-.55)],.85,cap)
        if pic is not None and g.mine(x.k):
            h0,h1=z0+.62,min(z0+.62+3.2,top-.05);nn=14;a=np.arange(nn+1)*math.tau/nn;V=np.r_[[[x.p[0]+(R+.025)*math.cos(t),x.p[1]+(R+.025)*math.sin(t),h0] for t in a],[[x.p[0]+(R+.025)*math.cos(t),x.p[1]+(R+.025)*math.sin(t),h1] for t in a]];u=(pic%2)/2+np.arange(nn+1)/nn*.5;v1=1-(pic//2)/4;J=np.arange(nn);g.get('bb',x.k,'pier').add(V,np.r_[np.c_[J,J+1,J+nn+2],np.c_[J,J+nn+2,J+nn+1]],np.r_[np.c_[u,np.full(nn+1,v1-.25)],np.c_[u,np.full(nn+1,v1)]])
    def portal(s,e,n,half,R=.6,dep=1.87,c=(.70,.69,.66),cap=(.70,.69,.66)):   # two columns with a beam between them
        x=s[e].at(n,0);z1=float(np.interp(s[e].k_(n),s[e].key,s[e].z))-dep
        for u in(-half,half):q=x.p+x.l*u;z0=float(s.g.J['F'](q)[0]);cone(s.g.get('lm',x.k,'wash'),q,[(R,z0-.6),(R,z1-.9)],c,12)
        s.extr('lm','slab',x,[(-half-1.,z1),(half+1.,z1),(half+1.,z1-1.1),(-half-1.,z1-1.1)],.6,cap)
    def truss(s,a,b,o0,o1,H=6.5,n=8,c=(.74,.75,.73),ob='lm',sign=None):   # through truss with sloped ends, between the offsets o0 and o1
        q=s['HM'];g=s.g;s0,s1=(float(np.interp(v,q.key,q.P.s)) for v in(a,b));X=[q.at(0,0,k=float(np.interp(v,q.P.s,q.key))) for v in np.linspace(s0,s1,n+1)];z=lambda i:float(X[i].z);B=lambda i,o:[*(X[i].p+X[i].l*o),z(i)+.25];T=lambda i,o:[*(X[i].p+X[i].l*o),z(i)+H];k=X[n//2].k;m=g.get(ob,k,'steel');f=g.get('fc',k,'steel')
        for o in(o0,o1):
            for i in range(n):g.beam(m,B(i,o),B(i+1,o),.30,.40,c)
            for i in range(1,n-1):g.beam(m,T(i,o),T(i+1,o),.34,.36,c)
            g.beam(m,B(0,o),T(1,o),.36,.40,c);g.beam(m,B(n,o),T(n-1,o),.36,.40,c)
            for i in range(1,n):
                g.beam(m,B(i,o),T(i,o),.20,.26,c)
                if 0<i<n-1:
                    if i<n//2:g.beam(f,T(i,o),B(i+1,o),.14,.22,c)
                    else:g.beam(f,B(i,o),T(i+1,o),.14,.22,c)
        for i in range(1,n):g.beam(f,T(i,o0),T(i,o1),.22,.28,c)
        for i in range(1,n-1):
            for u,v in((o0,o1),(o1,o0)):g.beam(f,T(i,u),T(i+1,v),.10,.12,c)
        for i,j in((1,0),(n-1,n)):   # portal: a lattice beam between the sloped posts
            for h in(.02,.24):
                A=np.array(T(i,o0))*(1-h)+np.array(B(j,o0))*h;C=np.array(T(i,o1))*(1-h)+np.array(B(j,o1))*h;g.beam(m,A,C,.2,.2,c)
            A,C=np.array(T(i,o0)),np.array(T(i,o1));A2,C2=A*.76+np.array(B(j,o0))*.24,C*.76+np.array(B(j,o1))*.24
            for w in range(6):u,v=w/6,(w+1)/6;g.beam(f,(A if w%2 else A2)*(1-u)+(C if w%2 else C2)*u,(A2 if w%2 else A)*(1-v)+(C2 if w%2 else C)*v,.09,.09,c)
        for i in range(n+1):g.beam(f,[*B(i,o0)[:2],z(i)-.75],[*B(i,o1)[:2],z(i)-.75],.3,.7,tuple(.8*np.array(c)))
        for o in(o0,o1):
            for i in range(n):g.beam(m,[*B(i,o)[:2],z(i)-.55],[*B(i+1,o)[:2],z(i+1)-.55],.34,1.1,tuple(.85*np.array(c)))
        return X
    def footbridge(s,a,oL,oR,z=5.5,h=2.5,w=2.6,style='steel',stairs=(1,-1)):   # deck across the road with stairs along it; oL, oR: where the towers stand
        x=s['GM'].at(a,0);g=s.g;zb=x.z;c,d,r=dict(steel=((.86,.87,.86),(.55,.57,.58),(.42,.50,.46)),concrete=((.66,.64,.58),(.60,.58,.52),(.62,.60,.55)),glass=((.72,.74,.74),(.50,.53,.54),(.16,.46,.34)))[style];y=NSp(p=x.p,l=x.l,t=x.t,z=zb,yaw=x.yaw,k=x.k);L=oL+oR;m=(oL-oR)/2
        s.box(y,m,0,z,(L+w,w,.30),d,'slab');s.box(y,m,0,z+.02,(L+w,w-.3,.34),(.40,.40,.38),'slab')
        for f in(-w/2,w/2):
            for v in(.35,.72,1.12):s.box(y,m,f,z+.3+v,(L+w,.05,.06),c,ob='fc')
            for u in np.arange(-oR-w/2,oL+w/2+.1,(L+w)/max(6,round((L+w)/2.4))):s.box(y,u,f,z+.3,(.09,.09,h),c,ob='fc')
        s.box(y,m,0,z+h+.3,(L+w+.8,w+1.,.12),r,'tin' if style!='glass' else 'plain')
        for sd,o in((1,oL),(-1,-oR)):
            for f in(-w/2+.2,w/2-.2):
                if style=='steel':
                    for u in(-1.5,1.5):A=x.p+x.l*o+x.t*f;g.beam(g.get('lm',x.k,'plain'),[*(A+x.l*.15*np.sign(u)),zb-.4],[*(A+x.l*u),zb+z],.30,.30,c)
                else:s.box(y,o,f,-.5,(.55,.45,z+.6),c,'slab')
            if sd in stairs:   # two flights along the footpath
                n=18;o2=o+sd*.2;run=n*.40;D=1 if sd>0 else -1
                for f0,sg in((w/2,1),):
                    for i in range(n):h_=z*(1-(i+1)/n);s.box(y,o2,(f0+.4*(i+.5))*sg,max(0,h_-.05),(1.9,.44,.18),(.52,.50,.47),'slab')
                    for u in(-.98,.98):
                        A=x.p+x.l*(o2+u)+x.t*f0*sg;B=x.p+x.l*(o2+u)+x.t*(f0+run)*sg;g.beam(g.get('lm',x.k,'slab'),[*A,zb+z-.1],[*B,zb-.1],.12,.36,d)
                        for v in(.5,1.):g.beam(g.get('fc',x.k,'plain'),[*A,zb+z+v],[*B,zb+v],.05,.05,c)
                    s.box(y,o2,(f0+run*.5)*sg,-.3,(.4,.4,z*.5+.2),d,'slab')
        return y
    def pump(s,a,o,c1,c2,nm,wide=17.,deep=11.):   # filling station; o: its middle, metres from the middle of the road (negative: on the right)
        x=s['GM'].at(a,o);g=s.g;sg=1 if o>0 else -1;ya=x.yaw+(0 if sg>0 else math.pi);l=x.l*sg;y=NSp(p=x.p,l=l,t=x.t*sg,z=x.z,yaw=ya,k=x.k)   # l: away from the road
        for u in(-wide*.32,wide*.32):s.box(y,0,u,-.3,(.55,.55,5.5),WHITE,'wash')
        s.box(y,0,0,5.2,(deep,wide,.9),WHITE,'plain');s.box(y,0,0,5.34,(deep+.06,wide+.06,.34),c1);s.box(y,0,0,5.72,(deep+.06,wide+.06,.16),c2);s.box(y,0,0,5.14,(deep-.4,wide-.4,.08),(.80,.82,.82))
        s.name(y,-deep/2-.05,0,5.24,5.2,nm,turn=-math.pi/2 if sg>0 else -math.pi/2)
        for u in(-wide*.32,wide*.32):s.box(y,0,u,0,(1.3,5.,.22),(.70,.70,.68),'slab');[s.box(y,0,u+v,.2,(.55,.85,1.65),c1 if w%2 else WHITE) for w,v in enumerate((-1.5,1.5))];[s.box(y,-.29,u+v,1.15,(.03,.55,.4),(.06,.07,.08)) for v in(-1.5,1.5)]
        g.boxm(g.get('rpj',x.k,'slab'),[*x.p,x.z-.02],(deep+12,wide+12,.10),ya,(.72,.71,.68));s.house(y,deep/2+5.2,0,wide*.7,5.,1,WHITE,shop=True)
        s.mono(s['GM'].at(a,o-sg*(deep/2+3.),wide*.62*(1 if o>0 else 1)),0,0,3.2,2.0,3.2,'plain',c=WHITE);q=s['GM'].at(a,o-sg*(deep/2+3.),wide*.62);[s.box(q,0,0,3.3+j*1.,(1.8,.5,.8),c) for j,c in enumerate((c1,c2,c1))]
        for j,kd in enumerate(('hatch','auto','bike','sedan')):s.car('GM',a,o+(-2.6 if j%2 else 2.6)*1.,kd,d=(-1,1,-1,1)[j]*wide*.32+s.r.uniform(-1,1))
    def squares(s,e,a,b,o,h,size,gap,c,lift=.02):   # coloured squares on a wall that looks outwards
        for k in s.run(e,a,b,gap,gap/2):
            x=s[e].at(0,o+lift,k=k);z=float(np.interp(k,s[e].key,s[e].z));zg=float(s.g.J['F'](x.p)[0]);H=z-zg
            for v in np.arange(.6,H-.5,size*1.9):s.quad('bb','plain',x.k,[[*(x.p-x.t*size/2),zg+v],[*(x.p+x.t*size/2),zg+v],[*(x.p+x.t*size/2),zg+v+size],[*(x.p-x.t*size/2),zg+v+size]],[*x.l,0],c)
# ---------- the stretches
AD=['legend','hero/chilli','bihu/rhino','legend','momo/astro','matri/boat','eyes/tyre','legend','rhino/tea','amb/bihu','paan/cruise','legend','silk/paan','school/matri','net/khorisa','cruise/momo','pitha/eyes']
CARS=('hatch','hatch','sedan','bike','bike','bike','auto','gogo','erick','pickup');TWO=('bike','bike','bike','bike','hatch')
def japi(s,e,a,b,o,h=1.25):   # black railing with golden japi hats in the middle of every second panel
    s.iron(e,a,b,o,h,False,(.045,.045,.05),h0=.16)
    for i,k in enumerate(s.run(e,a,b,4.8,1.2)):
        x=s[e].at(0,o,k=k);z=float(np.interp(k,s[e].key,s[e].z))+h*.56;n=10;c=x.p
        for sg in(1,-1):
            V=[[*(c+x.l*sg*.07),z]]+[[*(c+x.l*sg*.03+x.t*.30*math.cos(t)),z+.30*math.sin(t)] for t in np.arange(n)*math.tau/n]
            for j in range(n):s.quad('fc','gold',x.k,[V[0],V[1+j],V[1+(j+1)%n]],[*(x.l*sg),0],(1,1,1))
def first(s):   # Jalukbari to Adabari and the railway bridge: a dusty divided road
    F=[(1000.4,1008.),(1008.5,1012.5),(1013.3,1017.),(1017.4,1024.6)]
    for a,b in F:japi(s,'HM',a,b,0.)
    for a,b in F:
        for k in s.run('HM',a+.2,b-.2,23.,s.r.uniform(3,12)):x=s['HM'].at(0,0,k=k);s.g.prop('tree%d'%s.r.integers(3),x.p,x.z-.1,s.r.uniform(0,6),s.r.uniform(.42,.62),k=x.k)
    for a,b in F:s.kind('lampo2','HM',a+.25,b-.1,34.,0.,start=14.)
    for a,o in((1005.,1),(1019.,-1)):pass
    x=s['GM'].at(1000.9,0);s.sheet2(s['GE'].at(1000.7,2.2),0,0,3.6,5.6,2,posts=(-2.,2.));s.sheet2(s['GW'].at(1001.,2.2),0,0,3.6,5.6,7,posts=(-2.,2.))
    for i in range(9):s.hut(s['GW'].at(1000.55+i*.085,8.2),0,0,3.6,3.2,2.6,[(.52,.44,.34),(.30,.42,.50),(.55,.52,.46)][i%3],[(.35,.40,.52),(.50,.33,.26),(.58,.58,.56)][i%3],None if i%3 else (.30,.34,.38))   # market stalls
    for i in range(6):s.sell('GW',1000.55+i*.14,4.6)
    s.folk('GW',1000.5,1001.4,3.2,6.,26)
    # a shopping centre, two filling stations
    x=s['GM'].at(1006.75,32.);y,H=s.block(x,0,0,46.,22.,5,(.86,.88,.90),'glassw',shop=True);s.name(y,-11.2,0,H-2.6,13.,'mall',turn=-math.pi/2);s.box(y,-11.3,0,3.5,(1.6,46.,.5),(.70,.12,.14));[s.box(y,-11.2,v,3.9,(.5,1.2,H-3.9),(.72,.74,.76),'wash') for v in(-22.4,-8,8,22.4)]
    s.pump(1007.,-27.,(.86,.36,.06),(.10,.16,.42),'fuel');s.pump(1013.,-27.,(.05,.22,.60),(.94,.78,.10),'fuel')
    for a,o,w,d,fl,c in((1015.3,-27.,26,16,6,(.62,.80,.86)),(1016.1,-27.,24,16,7,(.50,.66,.74))):
        if s.g.mine(s['GM'].at(a,o).k):y,H=s.block(s['GM'].at(a,o),0,0,w,d,fl,c,'glassw')
    # footbridges
    y=s.footbridge(N.p('03/13',30),15.,16.,style='steel');s.name(y,0,-1.45,7.1,5.6,'adabari',both=True)
    for sd in(1,-1):s.box(y,sd*17.6,-1.6,-.2,(3.,3.2,9.4),(.14,.14,.155),'plain');s.box(y,sd*17.6,-3.22,.2,(1.3,.06,2.2),(.45,.47,.48))
    s.footbridge(N.p('03/24',28),14.5,15.5,style='glass')
    # traffic lights, water on the road, rubbish
    for a in(1012.6,1013.2):
        for e in('GE','GW'):signal(s,e,a,1.4)
    x=s['GE'].at(1008.1,0);[s.puddle(x,o,f,a_,b_) for o,f,a_,b_ in((2.5,0,9,4),(-1.,9,6,2.4),(5.,-9,8,5))];s.spot(x,1.5,0,26,9,'dust',(.42,.34,.27),.035)
    for a,b in((1001.5,1008.),(1008.6,1012.4),(1013.6,1024.3)):
        for e in('GE','GW'):
            s.row(e,a,b,2.6,CARS,gap=(1.,13.),p=.62);s.row(e,a,b,6.,TWO,gap=(1.,9.),turn=1.2,p=.4)
            for k in s.run(e,a,b,46.,s.r.uniform(0,30)):x=s[e].at(0,s.r.uniform(3.6,7.),k=k);s.trash(x,0,0,5,3,14)
            s.folk(e,a,b,3.,9.,18)
            for k in s.run(e,a,b,62.,s.r.uniform(10,40)):s.sell(e,0,7.,x=None) if False else s.sell(e,s_num(s,e,k),6.6)
    gant(s,N.p('03/27'),[0],(1,))
def s_num(s,e,k):return k
def signal(s,e,a,o):   # traffic light on a striped yellow and black post
    x=s[e].at(a,o)
    for i in range(8):s.box(x,0,0,i*.45,(.13,.13,.45),((.88,.66,.06),(.07,.07,.07))[i%2],ob='lm')
    s.box(x,0,0,3.2,(.34,.26,1.0),DARK,ob='fc');[s.box(x,0,-.14,3.28+.3*i,(.17,.04,.17),c,ob='fc') for i,c in enumerate(((.05,.35,.14),(.60,.38,.04),(.62,.05,.04)))]
def gant(s,a,cells,sides=(1,-1),z=5.9):   # sign gantry over one or both carriageways; cells: boards for the way towards Paltan Bazar
    i=int(np.searchsorted(s.g.sta,a))
    for sd in sides:
        e='HE' if sd>0 else 'HW';x=s[e].at(a,0);w=float(s.g.ED[sd][i])-(float(s.g.mi[sd][i]) if s.g.mi[sd][i]>.9 else 0)
        for o in(.7,-w-.2):cone(s.g.get('lm',x.k,'plain'),x.p+x.l*o,[(.20,x.z-.3),(.17,x.z+z+2.3)],(.50,.52,.52),10)
        for h in(z+.1,z+1.9):s.box(x,(.7-w-.2)/2,.15,h,(w+.9,.16,.16),(.50,.52,.52),ob='fc')
        n=len(cells)
        for j,c in enumerate(cells if sd>0 else [7]):s.sheet2(x,(.3-(j+.5)*(w-.2)/n),-.02,z,min((w-.3)/n,8.4),c)
def rob(s):   # the railway bridge before Maligaon: two roads side by side, painted walls, one steel truss
    g=s.g;a,b=1024.93,1034.25;mi=g.mi[1];R0,R1=N.ROB;D=(1027.9,1031.4)
    for e,rows in(('HE',(1,2,3,1,2)),('HW',(3,1,2,3,1))):
        s.kerb(e,a,b,.14);s.bar(e,a,b,.42,0,.76,.18,c=(.70,.68,.62))
        for i,r in enumerate(rows):u=a+(b-a)*i/5;s.picture(e,u,u+(b-a)/5+.02,.325,.18,.75,row=r)
        s.every(e,a,b,2.05,.60,.30,(.17,.20,.92),WHITE,'wash',ob='lm')
        for h in(.84,1.10):g.prof(s[e].P,'rpj','kerb',s[e].c+s[e].dr*.60,s[e].z+h,[(.05,-.05),(.05,.05),(-.05,.05),(-.05,-.05)],s[e].rng(a,b),3.,(1,1,1),1)
        s.kind('lampo1',e,a+.3,b,27.,1.05,start=8.,z=-.4)
        s.sheet(e,a,D[0],.80,g.hz-.5,s[e].z+.0,1,'wash',(.70,.67,.58));s.sheet(e,D[1],b,.80,g.hz-.5,s[e].z+.0,1,'wash',(.70,.67,.58))
    for sg,rr in((1,(4,5,4,5,4,5)),(-1,(5,4,5,4,5,4))):   # inner walls with a striped rail on top
        o=sg*mi
        for i,r in enumerate(rr):u=a+(b-a)*i/6;s.picture('HM',u,u+(b-a)/6+.02,o-sg*.05,.02,.80,row=r,face=-sg)
        s.bar('HM',a,b,o-sg*.17,0,.80,.20,c=(.34,.34,.33))
        for h in(.90,1.12):g.prof(g.H,'rpj','kerb',o-sg*.17,g.dz[1]+h,[(.05,-.05),(.05,.05),(-.05,.05),(-.05,-.05)],s['HM'].rng(a,b),3.,(1,1,1),1)
        s.every('HM',a,b,2.4,0.,.78,(.12,.12,.36),WHITE,ob='fc') if sg>0 and False else None
    for k in s.run('HM',a,b,2.05):
        x=s['HM'].at(0,0,k=k);m=float(np.interp(k,g.sta,mi))
        for sg in(1,-1):g.boxm(g.get('fc',x.k,'plain'),[*(x.p+x.l*sg*(m-.17)),x.z+.98],(.12,.14,.40),x.yaw,WHITE)
    s.kind('lampo2','HM',a+.5,b-.2,27.,0.,start=10.)
    g.rib(g.H,'rpj','dust',mi-.1,g.dz[1]-.02,-mi+.1,g.dz[1]-.02,s['HM'].rng(a,D[0])|s['HM'].rng(D[1],b),(0,1),4.,PC((.5,.46,.40)))
    for sd in(1,-1):
        c0=sd*(mi+g.ED[sd])/2;W=(g.ED[sd]-mi)/2+.55
        if sd>0:s.deck(D[0],R0,(-3.2,0,3.2),W,1.1,c0=c0,col=(.52,.50,.46));s.deck(R1,D[1],(-3.2,0,3.2),W,1.1,c0=c0,col=(.52,.50,.46));s.deck(R0,R1,(),W,c0=c0)
        else:s.deck(*D,(-3.2,0,3.2),W,1.1,c0=c0,col=(.52,.50,.46))
        for n in(1028.4,R0,R1,1030.6):
            x=s['HM'].at(n,0);i=x.i;o=float(c0[i]);z0=float(g.J['F'](x.p+x.l*o)[0]);h=x.z-1.5-z0;s.box(NSp(p=x.p,l=x.l,t=x.t,z=z0,yaw=x.yaw,k=x.k),o,0,-.4,(7.6,1.1,h+.4),(.64,.62,.56),'slab')
        for n in D:
            x=s['HM'].at(n,0);o=float(c0[x.i]);z0=float(g.J['F'](x.p+x.l*o)[0]);s.box(NSp(p=x.p,l=x.l,t=x.t,z=z0,yaw=x.yaw,k=x.k),o,0,-.4,(float(W[x.i])*2,.7,x.z-.3-z0+.4),(.64,.62,.56),'slab')
    X=s.truss(R0,R1,float(mi[500])+.05 if False else 1.55,float(g.ED[1][int(np.searchsorted(g.sta,1029.4))])+.95,6.4,8)
    s.board(X[1],5.9,-3.2,6.75,8.6,3.0,'hero',back=('plain',(.35,.36,.36)));[s.box(X[1],o,-3.1,6.3,(.14,.14,3.5),(.4,.4,.4),ob='fc') for o in(2.4,5.9,9.4)]
    # the big rusty water pipe on its own steel bridge, overgrown
    q=s['HE'];c=q.rng(1031.3,1034.6);z=g.g1(np.where(g.sta<1033.6,g.dz[1]+.9,g.hz+3.4),6);pts=[(.62*math.cos(t),.62*math.sin(t)) for t in np.linspace(-math.pi/2-.01,-math.pi*2.5,13)];g.prof(g.H,'lm','steel',q.c+6.2,z,pts,c,3.,RUSTY,1);g.prof(g.H,'lm','steel',q.c+6.2,z-1.,[(1.2,-.3),(1.2,0),(-1.2,0),(-1.2,-.3),(1.2,-.3)],c,3.,(.30,.24,.20),1)
    for k in s.run('HE',1031.3,1034.6,14.):x=q.at(0,6.2,k=k);zz=float(np.interp(k,g.sta,z));zg=float(g.J['F'](x.p)[0]);s.box(NSp(p=x.p,l=x.l,t=x.t,z=zg,yaw=x.yaw,k=x.k),0,0,-.3,(1.6,.5,max(.4,zz-1.3-zg+.3)),(.55,.53,.48),'slab');s.box(NSp(p=x.p,l=x.l,t=x.t,z=zz,yaw=x.yaw,k=x.k),0,0,-.68,(1.42,.16,1.36),(.25,.17,.12),ob='fc')
    for k in s.run('HE',1032.4,1034.2,2.6):x=q.at(0,6.2+s.r.normal(0,.5),k=k);g.prop('shrub',x.p,float(np.interp(k,g.sta,z))+.1,s.r.uniform(0,6),s.r.uniform(.9,1.7),k=x.k)
    for a_,e in((1026.5,'HE'),(1027.3,'HW'),(1031.8,'HW'),(1032.4,'HE'),(1033.2,'HW')):   # tin roofs right below
        for i in range(4):x=s['GE' if e=='HE' else 'GW'].at(a_+i*.13,15.+s.r.uniform(-2,3));s.hut(x,0,0,5.5,5.,2.7,(.55,.50,.43),[(.45,.30,.22),(.40,.44,.52),(.58,.58,.56)][i%3])
def maligaon(s):   # the long flyover, on top
    g=s.g;gap=g.JK['mouth'];H=g.H;a,b=F0+.02,F1-.02
    for e in('HE','HW'):
        q=s[e];m=q.rng(a,b)&(~gap if e=='HE' else True);rg=[(float(g.sta[i]),float(g.sta[j-1])) for i,j in g.runs(m)]
        for u,v in rg:
            s.kerb(e,u,v,.14);s.bar(e,u,v,.46,0,1.02,.20,c=(.62,.60,.55));n=max(1,round((v-u)/3.2))
            for i in range(n):w=(v-u)/n;s.picture(e,u+i*w,u+(i+1)*w+.01,.352,.16,1.01,row=(0,1,0,2,0,3,0)[(i+(e=='HW')*3)%7])
            g.prof(q.P,'fc','steel',q.c+q.dr*.46,q.z+1.34,[(x*1.3,y*1.3) for x,y in g.TUBE],q.rng(u,v),c=ORANGE);s.every(e,u,v,2.4,.46,1.0,(.10,.16,.34),ORANGE)
            s.kind('lampo1',e,u+.15,v,31.,.95,start=6.+(e=='HW')*14,z=-.5)
    for u,v in((a+.15,1046.2),(1046.5,1060.),(1060.3,1070.),(1070.3,b-.15)):
        s.jersey('HM',u,v,0.,pipe=False)
        for k in s.run('HM',u,v,12.,3.):x=s['HM'].at(0,0,k=k);s.box(x,0,0,.88,(.12,.20,.10),(.90,.42,.08),ob='fc')
    for u in(1046.35,1060.15,1070.15):s.iron('HM',u-.16,u+.16,0,1.1)
    s.kind('lampo2','HM',a+.5,b-.3,31.,0.,start=10.,z=.3)
    W=g.ED[1]+.75;s.deck(SP[0],SP[1],(-7.,-4.2,-1.4,1.4,4.2,7.),W)
    pics=[7,0,3,4,1,2,5,6]
    for i,n in enumerate(np.linspace(SP[0]+.25,SP[1]-.25,round((SP[1]-SP[0])*50/33))):s.pier('HM',float(n),0,1.,7.5,pics[i%8] if i%4!=3 else None)
    for n,sg in((SP[0],1),(SP[1],-1)):
        x=s['HM'].at(n,0);z0=float(g.J['F'](x.p)[0]);s.box(NSp(p=x.p,l=x.l,t=x.t,z=z0,yaw=x.yaw,k=x.k),0,0,-.4,(float(W[x.i])*2-.1,1.,x.z-.34-z0+.4),(.62,.60,.55),'slab')
    for e in('HE','HW'):   # the walls of the two ramps
        s.sheet(e,F0,SP[0],.68,g.hz-.5,s[e].z+.02,1,'wash',(.78,.70,.50));s.sheet(e,SP[1],F1,.68,g.hz-.5,s[e].z+.02,1,'wash',(.55,.62,.70));s.squares(e,SP[1],F1-.5,.70,0,.8,2.6,(.80,.42,.50))
    s.sheet2(s['HE'].at(F0+1.1,1.1),.2,0,2.2,3.6,1,posts=(-1.,1.));x=s['HM'].at(F0-.35,0)
    for e in('HE','HW'):s.name(s[e].at(F0+.55 if e=='HE' else F1-.55,1.15),.3,0,2.,4.6,'nilachal')
def below(s):   # and below: the ground roads, rows of parked vehicles between the piers, footpaths with a railing
    g=s.g;X=N.x_(-2884,3178);a,b=SP[0]+.1,SP[1]-.1;CR=[(1038.8,1040.6),(1046.6,1047.1),(1058.3,1059.5),(1073.3,1075.1)];T=[];u=a
    for c,d in CR:T.append((u,c));u=d
    T.append((u,b));so=g.SO[1]-g.SW-.25;so2=g.SO[-1]-g.SW-.25
    for c,d in CR:g.rib(g.H,'rpj','side',so+.3,g.hz+.0,-so2-.3,g.hz+.0,s['GM'].rng(c,d),(0,1),12.,(1,1,1),1)
    for c,d in T:
        g.rib(g.H,'rpj','dust',so-.1,g.hz+.13,-so2+.1,g.hz+.13,s['GM'].rng(c,d),(0,1),4.,PC((.46,.41,.35)),1);s.kerb('GM',c,d,so);s.kerb('GM',c,d,-so2)
        for o,t in((5.,1.05),(-5.,-1.05)):s.row('GM',c+.1,d-.1,o,('hatch','hatch','sedan','bike','bike','bike','bike','van','auto'),gap=(-1.2,2.6),turn=t,p=.72)
        s.row('GM',c+.2,d-.2,0.,('bike','bike','erick','gogo','hatch'),gap=(1.5,16.),turn=.3,p=.4)
        for k in s.run('GM',c,d,26.,s.r.uniform(0,20)):x=s['GM'].at(0,s.r.uniform(-5,5),k=k);s.trash(x,0,0,5,4,16);s.r.random()<.25 and s.dump(x,2.,3.,2.4,1.8,.5,20)
        for k in s.run('GM',c,d,58.,s.r.uniform(5,40)):s.sell('GM',k,s.r.choice([-6.4,6.4]))
        s.folk('GM',c,d,-6.,6.,int((d-c)*2.6))
    for e,dr in(('GE',1),('GW',-1)):
        q=s[e];out=(g.SO[dr]-g.ED[dr])+g.SW+.25
        for c,d in((F0+.1,1038.6),(1040.9,1046.3),(1047.3,1058.),(1059.8,1073.),(1075.4,F1)):
            s.kerb(e,c,d,float(np.median(out[q.rng(c,d)]))+.05);o=float(np.median(out[q.rng(c,d)]));s.flat(e,c,d,o+2.7,o+.15,.15,'brick',(.72,.55,.50),'rpj');s.iron(e,c+.05,d-.05,o+.45,1.15,True,(.05,.05,.055))
            s.folk(e,c,d,o+1.,o+2.4,int((d-c)*3.))
            s.row(e,c,d,o-.9,CARS,gap=(3.,40.),p=.5)
            for k in s.run(e,c,d,70.,s.r.uniform(5,50)):s.sell(e,k,o+2.2)
    # painted wall, yellow walls, a hospital, the gate to the temple hill, clay pots
    s.bar('GE',1050.2,1052.4,9.3,0,2.3,.24,c=(.80,.74,.60),ob='lm')
    for i,r in enumerate((2,0,7,4,2)):s.picture('GE',1050.2+i*.44,1050.2+(i+1)*.44,9.17,.25,2.2,row=r,L=34.,ob='bb')
    for c,d,o in((1041.5,1046.,9.4),(1053.,1056.5,9.6),(1066.,1072.5,9.5)):s.bar('GE',c,d,o,0,1.9,.24,c=(.84,.68,.30),ob='lm');s.bar('GE',c,d,o,1.9,2.02,.36,c=(.60,.22,.14),ob='lm')
    x=s['GM'].at(1061.8,33.);y,H=s.block(x,0,0,38.,18.,6,(.60,.82,.80),'glassw');s.box(y,-9.2,0,3.4,(1.4,38.,.5),WHITE);[s.box(y,-9.1,0,H-3.4,(.2,a_,b_),(.78,.08,.08),ob='bb') for a_,b_ in((3.2,1.),(1.,3.2))]
    for a_,sg in((1073.3,1),(1075.2,1)):
        for e in('GE','GW'):signal(s,e,a_,6.9)
    s.zebra(1073.0,1073.09);s.zebra(1075.3,1075.39)
    x=s['GE'].at(1074.35,13.2)   # arch over the road up to the temple
    for f in(-5.6,5.6):s.box(x,0,f,-.4,(1.5,1.5,7.2),(.80,.36,.16),'wash',ob='lm');s.box(x,0,f,6.8,(1.9,1.9,.4),(.93,.78,.34));dome(s,x,0,f,7.2,.85,1.3)
    s.box(x,0,0,6.3,(1.1,12.,1.3),(.80,.36,.16),'wash');s.box(x,0,0,7.6,(1.5,12.4,.25),(.93,.78,.34));h=s.name(x,-.58,0,6.45,7.,'kamgate',turn=-math.pi/2);[dome(s,x,0,f,7.85,.9 if f else 1.25,1.5 if f else 2.1,(.90,.72,.24)) for f in(-3.,0,3.)]
    s.sheet2(s['GE'].at(1072.6,7.6),0,0,3.,3.4,6,posts=(-1.,1.))
    for k in (k for k in s.run('GE',1075.6,1077.4,5.5) if s.clear('GE',k,11.,2.3)):   # pots
        x=s['GE'].at(0,8.4,k=k);s.hut(s['GE'].at(0,11.,k=k),0,0,4.6,3.,2.5,(.48,.38,.28),(.36,.38,.44))
        for i in range(16):p=x.p+x.t*s.r.uniform(-2.2,2.2)+x.l*s.r.uniform(-.9,.9);r=s.r.uniform(.13,.26);cone(g.get('dkt',x.k,'plain'),p,[(r*.5,x.z),(r,x.z+r*.9),(r*.55,x.z+r*1.7),(r*.7,x.z+r*1.9)],tuple(np.array([.60,.27,.14])*s.r.uniform(.8,1.1)),8)
def dome(s,x,o,f,z,r,h,c=(.93,.78,.34)):p=x.p+x.l*o+x.t*f;cone(s.g.get('lm',x.k,'plain'),p,[(r*.8,x.z+z),(r,x.z+z+h*.22),(r*.82,x.z+z+h*.5),(r*.4,x.z+z+h*.78),(.05,x.z+z+h),(.03,x.z+z+h*1.35)],c,12)
def zebra(s,a,b,w=None):   # crossing across everything between the outer edges
    g=s.g;i=int(np.searchsorted(g.sta,a));x=s['HM'].at(a,0);z=x.z
    lo,hi=-float(g.ED[-1][i]),float(g.ED[1][i])
    for o in np.arange(lo+.7,hi-.3,1.05):
        if abs(o)<float(g.mi[1][i])+.35:continue
        V=[[*(x.p+x.l*(o+u)+x.t*v),z+.02] for u,v in((-.26,-1.7),(.26,-1.7),(.26,1.7),(-.26,1.7))];s.quad('dk','plain',x.k,V,(0,0,1),(.80,.79,.75))
S.zebra=zebra
def arms(s):   # the arm to Pandu and the flyover at Bharalumukh
    g=s.g;A,B=g.JK['pandu'],g.JK['gosw']
    for nm,P,j,rows in(('A',A,A.j,(0,2,0,3)),('B',B,2,None)):
        W=P.w;one=np.ones(P.n);hi=P.z-g.J['F'](P.X);sg=1;s.S[nm+'L'],s.S[nm+'R'],s.S[nm+'M']=PSeg(g,P,1,W),PSeg(g,P,-1,W),PSeg(g,P,1,0.);s.S[nm+'M'].lim=99;s0=float(P.s[j]);s1=float(P.s[-1]);g.rib(P,'rpj','roadt',W,P.z,-W,P.z,None,(0,1),12.,(np.zeros((P.n,1))*[1,1,1]+[0,.8,1],)*2,1)
        hs=hi>2.3;I=np.flatnonzero(hs);c,d=float(P.s[I[0]]),float(P.s[I[-1]])
        if nm=='A':
            c=float(P.s[j])
            for e in('AL','AR'):
                u=s0+(3. if e=='AR' else 15.);s.kerb(e,u,s1-6,.14);s.bar(e,u,s1-6,.46,0,1.02,.20,c=(.62,.60,.55));n=round((s1-u)/50)
                for i in range(n):w=(s1-6-u)/n;s.picture(e,u+i*w,u+(i+1)*w+1,.352,.16,1.01,row=rows[i%4])
                g.prof(P,'fc','steel',s[e].c+s[e].dr*.46,P.z+1.34,[(x*1.3,y*1.3) for x,y in g.TUBE],s[e].rng(u,s1-6),c=ORANGE);s.every(e,u,s1-6,2.4,.46,1.,(.10,.16,.34),ORANGE);s.kind('lampo1',e,u,s1-6,31.,.95,start=8.,z=-.5)
            for e in('AL','AR'):   # its far end: the parapet goes on to the last metre on a side where the ground is lower
                i=int(np.searchsorted(P.s,s1-3.));y=P.X[i]+P.L[i]*(s[e].c[i]+s[e].dr*2.2);low=float(P.z[i]-g.J['F'](y)[0])
                if g.PART==3:print('arm',e,'end',np.round(y),'%.2f m above the ground'%low)
                if low>.3:s.kerb(e,s1-10.5,s1-.2,.14);s.bar(e,s1-10.5,s1-.2,.46,0,1.02,.20,c=(.62,.60,.55))
            # the mouth: the corners between the flyover and its arm, with parapets round them
            import jalukbari as JB;from scipy.spatial import cKDTree;P.K=cKDTree(P.X);over=JB.blend(vars(g),P,1);gp=np.flatnonzero(g.JK['mouth']);J=range(gp[0]-12,gp[-1]+13);road=lambda u,v:shapely.Polygon(np.r_[u,v[::-1]]).buffer(0);both=[road(g.H.X[J]+g.H.L[J]*(g.ED[1][J]-4.)[:,None],g.H.X[J]+g.H.L[J]*g.ED[1][J][:,None]),road((P.X+P.L*W)[:40],(P.X-P.L*W)[:40])]
            for e,u,iw in(('AR',s0+3.,gp[-1]+1),('AL',s0+15.,gp[0]-1)):
                v=int(np.flatnonzero(s[e].rng(u,s1))[0]);p1,t1=P.X[v]+P.L[v]*s[e].c[v],P.T[v];p0,t0=g.H.X[iw]+g.H.L[iw]*g.ED[1][iw],g.H.T[iw]
                if e=='AR':p0,t0,p1,t1=p1,-t1,p0,t0   # the outside is on the left
                L=math.dist(p0,p1)*(.5 if e=='AR' else .62);h=np.linspace(0,1,15)[:,None];C=(1-h)**3*p0+3*(1-h)**2*h*(p0+t0*L)+3*(1-h)*h*h*(p1-t1*L)+h**3*p1;Q=g.Path(C);Q.sec=np.minimum(g.KT.query(C)[1]//g.CH,g.NS-1);Q.z=over(C)[2];l=float(Q.s[-1])
                q=PSeg(g,Q,1,0.);s.S['C'+e]=q;n='C'+e;s.kerb(n,0,l,.14);s.bar(n,0,l,.46,-.45,1.02,.20,c=(.62,.60,.55));s.picture(n,0,l,.352,.16,1.01,row=rows[0]);g.prof(Q,'fc','steel',q.c+.46,Q.z+1.34,[(x*1.3,y*1.3) for x,y in g.TUBE],c=ORANGE,step=1);s.every(n,.3,l,2.4,.46,1.,(.10,.16,.34),ORANGE)
                U=shapely.union_all(both+[shapely.LineString(C).buffer(.05,cap_style='square')])
                for r in [r for o in getattr(U,'geoms',[U]) for r in o.interiors]:   # what is closed in between the two roads and the corner
                    for z in shapely.constrained_delaunay_triangles(shapely.segmentize(shapely.Polygon(r).buffer(.06,join_style='mitre'),2.)).geoms:
                        V=shapely.get_coordinates(shapely.geometry.polygon.orient(z))[:3];dh,dr,zz,*_=over(V);k=min(int(g.KT.query(V.mean(0))[1])//g.CH,g.NS-1);g.get('rpj',k,'side').add(np.c_[V,zz-.008],[[0,1,2]],np.c_[.14+.06*np.minimum(dh,dr),V[:,1]/12]);g.get('rpb',k,'slab').add(np.c_[V,zz-.42],[[0,2,1]],V/4,(.55,.54,.50))
            s.deck(c,d,(-2.8,0,2.8),W+.6,1.2,e='AM')
            for n in np.arange(c+20,d-4,29.):s.pier('AM',float(n),0,.75,3.6,None,dep=1.6,capH=1.)
            q0=d
        else:
            for e in('BL','BR'):
                u=6.;s.kerb(e,u,s1-6,.14);s.bar(e,u,s1-6,.44,0,1.05,.22,c=LILAC);s.every(e,u,s1-6,4.,.44,1.05,(.10,.10,.30),(.60,.60,.64));g.prof(P,'fc','steel',s[e].c+s[e].dr*.44,P.z+1.36,g.TUBE,s[e].rng(u,s1-6),c=(.70,.71,.73));s.kind('lamp1s',e,u+20,s1-10,34.,.9,turn=math.pi,z=-.4)
            s.deck(c,d,(-2.8,0,2.8),W+.66,1.5,e='BM',col=(.62,.60,.66),edge=LILAC)
            for n,kd in((c+4,0),(c+36,0),(c+68,0)):
                if n<float(P.s[B.k])-60:s.pier('BM',n,0,.95,3.7,5 if kd==0 and n>c+30 else None,cap=LILAC,dep=1.95,capH=1.2)
            for xy in((562,4712),):n=float(P.s[int(np.hypot(*(P.X-xy).T).argmin())]);s.pier('BM',n,0,.95,3.7,5,cap=LILAC,dep=1.95,capH=1.2)
            k0=float(P.s[int(np.hypot(*(P.X-(576,4752)).T).argmin())])
            for n in np.arange(k0,d-3,31.):s.portal('BM',float(n),5.6,cap=LILAC,dep=1.95)
            g.rib(g.H,'rpj','side',g.mi[1]+.02,g.dz[1]-.004,-g.mi[-1]-.02,g.dz[-1]-.004,s['HM'].rng(1110.4,1111.3),(0,1),12.,(1,1,1),1)
            # closed to traffic: a striped concrete barrier from wall to wall, steel barricades and a sign
            x=s['BM'].at(0,0,k=9.);n=int(round((2*W+.7)/.8));w=(2*W+.7)/n
            for i in range(n):o=-W-.35+(i+.5)*w;c_=(.90,.66,.06) if i%2 else (.06,.06,.06);s.box(x,o,0,-.1,(w,.55,.45),c_,'wash');s.box(x,o,0,.35,(w,.28,.65),c_,'wash')
            for o in np.arange(-W+1.2,W-.6,2.35):q=x.p+x.l*o-x.t*2.2;g.prop('steelb',q,x.z-.02,x.yaw+s.r.normal(0,.08),k=x.k)
            for o in(-1.9,1.9):s.box(x,o,.35,-.1,(.1,.1,3.2),(.45,.47,.46))
            s.name(x,0,.28,2.1,4.4,'closed')
        for e in(nm+'L',nm+'R'):   # solid ramps where the deck comes down to the ground
            z0=g.J['F'](P.X)-.5
            for u,v in((0. if nm=='B' else None,c),(d,s1)):
                if u is None or v-u<4:continue
                s.sheet(e,u,v,.66,z0,P.z+.02,1,'wash',(.82,.80,.77) if nm=='B' else (.74,.68,.52))
                if nm=='B' and u==0.:s.picture(e,u+8,v,.675,(z0+.55)-P.z,np.minimum(0.02,z0+.55+2.6-P.z),row=6,L=10.6,face=-1,ob='bb')
        for n in(c,d):x=s[nm+'M'].at(0,0,k=n);zg=float(g.J['F'](x.p)[0]);s.box(NSp(p=x.p,l=x.l,t=x.t,z=zg,yaw=x.yaw,k=x.k),0,0,-.5,(2*W+1.3,.8,x.z-.34-zg+.5),(.64,.62,.58),'slab')
        x=s[nm+'M'].at(0,0,k=s1)
        for o in(-4.5,-2.2,0.,2.2,4.5):q=x.p+x.l*o+x.t*13.;g.prop('steelb',q,float(g.J['F'](q)[0])-.05,x.yaw,k=x.k)
def riverside(s):   # from the Kamakhya gate along the railway and the river to Bharalumukh
    g=s.g;y=s.footbridge(N.p('06/1',16),14.5,13.5,z=5.9,h=2.9,w=3.2,style='concrete');s.name(y,0,-1.75,9.35,11.,'awesome',both=True)
    F=[(1083.1,1090.),(1090.5,1097.),(1097.5,1103.4)]
    for a,b in F:japi(s,'HM',a,b,0.);s.kind('lampo2','HM',a+.2,b,36.,0.,start=12.)
    for e in('GE','GW'):
        for a,b in((1083.3,1090.),(1090.4,1097.2),(1097.6,1103.)):s.iron(e,a,b,.55,1.1,True,(.05,.05,.055))
        s.row(e,1083.5,1110.,-.35,CARS,gap=(10.,60.),p=.5);s.folk(e,1083.5,1110.,1.,2.6,34)
        for k in s.run(e,1083.5,1109.,88.,30.):s.sell(e,k,2.)
    x=s['GE'].at(N.p('06/16')+.17,5.2)   # yellow temple gate
    for f in(-3.,3.):s.box(x,0,f,-.4,(1.1,1.1,5.2),(.92,.72,.18),'wash',ob='lm');dome(s,x,0,f,4.8,.62,1.1,(.80,.20,.14))
    s.box(x,0,0,4.,(.9,6.6,1.2),(.92,.72,.18),'wash');s.extr('lm','wash',NSp(p=x.p,l=x.l,t=x.t,z=x.z,yaw=x.yaw+math.pi/2,k=x.k),[(-3.,x.z+5.2),(3.,x.z+5.2),(0,x.z+7.2)],.35,(.80,.20,.14));dome(s,x,0,0,7.1,.5,1.2)
    a=N.p('06/18',-20);s.bar('GE',a,a+2.9,3.3,0,2.2,.24,c=(.90,.72,.20),ob='lm');s.bar('GE',a,a+2.9,3.3,2.2,2.34,.40,c=(.72,.16,.12),ob='lm')   # painted wall
    for i,r in enumerate((4,2,7,3,0,7,2)):s.picture('GE',a+i*.41+.02,a+(i+1)*.41-.04,3.17,.30,2.05,row=r,L=30.,ob='bb')
    for n,sc in((N.p('06/19',20),2.3),(N.p('07/1',-6),2.5)):x=s['GE'].at(n,5.6);banyan(s,x,sc)
    # the bend at the river: rumble bars, the road to the waterfront, compound wall with panels
    for n in(1103.35,1103.5,1103.65):bars(s,n)
    gant(s,1103.95,[3],(1,));s.zebra(1110.2,1110.3)
    a,b=1107.2,1110.7;s.bar('GE',a,b,4.3,0,2.,.22,c=(.84,.68,.32),ob='lm');s.bar('GE',a,b,4.3,2.,2.14,.38,c=(.74,.50,.24),ob='lm')
    for k in s.run('GE',a,b,2.6,1.3):x=s['GE'].at(0,4.17,k=k);[s.quad('bb','plain',x.k,[[*(x.p+x.t*u*w),x.z+1.05+v*w*.6] for u,v in((-1,-1),(1,-1),(1,1),(-1,1))],[*-x.l,0],c) for w,c in((1.0,(.62,.44,.20)),(.84,(.90,.80,.50)),(.5,(.62,.44,.20)),(.36,(.90,.80,.50)))] if False else [s.box(x,-.0-.02*j,0,1.05-w*.6,(.04,w*2,w*1.2),c,ob='bb') for j,(w,c) in enumerate(((1.0,(.62,.44,.20)),(.84,(.90,.80,.50)),(.5,(.62,.44,.20)),(.36,(.90,.80,.50))))]
    s.pump(1106.55,-26.,(.80,.08,.08),(.95,.62,.10),'fuel2')
def bars(s,n):   # yellow lines across
    g=s.g;x=s['HM'].at(n,0);w=float(g.ED[1][x.i]);V=[[*(x.p+x.l*u+x.t*v),x.z+.022] for u,v in((-w+.5,-.16),(w-.5,-.16),(w-.5,.16),(-w+.5,.16))];s.quad('dk','plain',x.k,V,(0,0,1),(.86,.60,.10))
def banyan(s,x,sc):   # a huge old fig tree with its hanging roots
    g=s.g;z=x.z;m=g.get('lm',x.k,'bark')
    for i in range(9):
        a=s.r.uniform(0,6.3);r=s.r.uniform(.2,1.15);p=x.p+np.array([math.cos(a),math.sin(a)])*r;q=x.p+np.array([math.cos(a),math.sin(a)])*(r+s.r.uniform(.3,1.6));g.beam(m,[*p,z-.3],[*q,z+s.r.uniform(4.2,6.)],s.r.uniform(.22,.6),s.r.uniform(.22,.6),(.62,.55,.48))
    for i in range(7):a=i*.9;p=x.p+np.array([math.cos(a),math.sin(a)])*s.r.uniform(2.2,5.5);g.prop('tree%d'%(i%3),p,z+1.2,a,sc*.55*s.r.uniform(.8,1.1),k=x.k)
def bharalu(s):   # Bharalumukh: the river, the rainbow bridge, parks and shops
    g=s.g;W=g.P_['bharalu'];P=smooth(g.__dict__,W,8.,1.);P.z=np.full(P.n,.9);k=int(g.KT.query(np.array([555.,4690.]))[1]//g.CH);P.sec=np.full(P.n,k);g.rib(P,'wat','water',17.,P.z,-17.,P.z,None,(0,1),8.);a,b=1116.42,1117.4
    for nm,e,o0,o1 in(('L','HE',0,0),('R','HW',0,0)):
        sd=1 if nm=='L' else -1;mi,ED=g.mi[sd],g.ED[sd];c0=sd*(mi+ED)/2;w=(ED-mi)/2+.5;s.deck(a,b,(-2.6,0,2.6),w,.9,c0=c0,col=(.52,.50,.47))
        for n in(a,b):x=s['HM'].at(n,0);o=float(c0[x.i]);s.box(x,o,0,-5.5,(float(w[x.i])*2+1.5,1.2,5.2),(.60,.57,.50),'slab')
        s.kerb(e,a-.1,b+.1,.14)
    s.bar('HE',a-.1,b+.1,.44,0,.95,.2,c=(.84,.82,.76));s.every('HE',a-.1,b+.1,2.2,.44,.95,(.16,.16,.2),(.50,.20,.16));s.bar('HM',a,b,g.mi[1]-.25,0,.9,.18,c=(.84,.82,.76));s.kerb('HM',a,b,g.mi[1]-.14);s.kerb('HM',a,b,-g.mi[-1]+.14)
    i=int(np.searchsorted(g.sta,(a+b)/2));s0,s1=(float(np.interp(v,g.sta,g.H.s)) for v in(a,b));n=26;C=[(0.,(.80,.36,.36)),(.14,(.88,.50,.24)),(.27,(.84,.76,.24)),(.40,(.50,.80,.32)),(.53,(.44,.90,.72)),(.66,(.26,.66,.80)),(.80,(.14,.30,.72)),(.93,(.42,.20,.62)),(1.,(.52,.20,.56))];col=lambda f:tuple(float(np.interp(f,[c[0] for c in C],[c[1][j] for c in C])) for j in range(3))
    for sm in(-g.mi[-1]+.55,-g.ED[-1]-.75):   # the arches keep to the edges of the carriageway
        Q=[];q=s['HM'];o=float(sm[i]);at_o=lambda k,sm=sm:float(np.interp(k,g.sta,sm))
        for j in range(n+1):f=j/n;kk=float(np.interp(s0+(s1-s0)*f,g.H.s,g.sta));x=q.at(0,at_o(kk),k=kk);Q.append((x,x.z-.6+8.2*4*f*(1-f),f))
        for (x,z,f),(y,w,h) in zip(Q,Q[1:]):g.beam(g.get('lm',k,'plain'),[*x.p,z],[*y.p,w],.62,.85,col(f))
        for (x,z,f) in Q[3:-2:4]:g.boxm(g.get('lm',k,'plain'),[*x.p,(x.z-.3+z)/2],(.46,.62,z-x.z+.3),x.yaw,col(f))
        for h in(.5,1.):g.prof(g.H,'fc','steel',np.asarray(sm,float),g.dz[-1]+h,g.TUBE,s['HM'].rng(a,b),c=(.20,.50,.34));
        for f in(0,1):x=Q[-1 if f else 0][0];s.box(x,0,0,-.5,(.9,1.3,1.9),(.16,.46,.30),'wash',ob='lm')
    for f in(.30,.5,.70):kk=float(np.interp(s0+(s1-s0)*f,g.H.s,g.sta));oo=[float(np.interp(kk,g.sta,sm)) for sm in(-g.mi[-1]+.55,-g.ED[-1]-.75)];x=q.at(0,0,k=kk);h=x.z-.6+8.2*4*f*(1-f);g.beam(g.get('fc',k,'plain'),[*(x.p+x.l*oo[0]),h],[*(x.p+x.l*oo[1]),h],.3,.3,(.72,.24,.20))
    x=q.at(0,sum(oo)/2,k=float(np.interp(s0+(s1-s0)*.25,g.H.s,g.sta)));s.name(x,0,0,5.6,6.6,'bharalu',both=True);[s.box(x,u,.1,5.5,(.1,.1,1.4),(.3,.3,.3),ob='fc') for u in(-3.,3.)]
    for e,u in(('GE',1),('GW',-1)):
        s.iron(e,1111.3,1116.2,.55,1.1,True,(.05,.05,.055));s.row(e,1111.4,1116.,-.35,CARS,gap=(2.,22.),p=.55);s.folk(e,1111.3,1116.2,1.,2.8,22);[s.sell(e,k,2.2) for k in s.run(e,1111.5,1116.,40.,12.)]
    for sg in(1,-1):s.iron('HM',1113.6,1116.2,sg*(float(g.mi[1][int(np.searchsorted(g.sta,1114.5))])-.55),1.05,True)
    s.row('HM',1113.8,1116.,0.,('bike','bike','auto','hatch'),gap=(1.,8.),p=.6,turn=.5)
    a=N.p('07/5');s.bar('GE',a-.35,a+.45,4.,0,1.3,.24,c=(.80,.24,.16),ob='lm');x=s['GE'].at(a-.55,4.2);[s.box(x,0,f,-.3,(.8,.8,4.6),(.17,.18,.19),'wash',ob='lm') for f in(-2.6,2.6)];s.box(x,0,0,4.1,(.7,6.,1.1),(.20,.21,.22));s.name(x,-.37,0,4.22,5.2,'school',turn=-math.pi/2)
    for k in (k for k in s.run('GE',1111.3,1113.9,2.5) if s.clear('GE',k,4.)):x=s['GE'].at(0,4.,k=k);s.box(x,0,0,-.2,(.3,.3,1.9),LILAC,'wash',ob='lm')
    s.bar('GE',1111.3,1113.9,4.,0,.7,.2,c=WHITE,ob='lm');s.iron('GE',1111.3,1113.9,4.,1.5,False,(.55,.50,.66),h0=.7)
    for k in s.run('GE',1111.4,1116.,14.,3.):s.tree(s['GE'].at(0,8.,k=k),s.r.uniform(0,6),0,s.r.uniform(1.,1.5),'tree%d'%s.r.integers(3))
def athgaon(s):   # the narrow flyover over the railway: striped parapets with a rusty rail, a steel truss across both lanes
    g=s.g;a,b=1128.6,1140.6;c,d=N.SP2
    for e in('HE','HW'):
        s.jersey(e,a+.13,b+.07,.34,pipe=True,c=(1,.99,.96));s.every(e,a+.26,b,2.6,.34,.84,(.10,.12,.36),(.38,.18,.11));s.kind('lamp1s',e,a+.4,b,38.,.95,turn=math.pi,start=6.+(e=='HW')*19,z=-.5)
        for u,v in((1131.,1131.6),(1135.9,1136.6),(1137.2,1137.8)):s.picture(e,u,v,.12,.24,.78,row=3,L=16.,ob='bb')
        s.sheet(e,a,c,.62,g.hz-.5,s[e].z+.02,1,'concrete',(.60,.56,.48));s.sheet(e,d,b,.62,g.hz-.5,s[e].z+.02,1,'concrete',(.60,.56,.48))
    W=g.ED[1]+.66;s.deck(c,N.TR2[0],(-3.,-1.,1.,3.),W,1.15,col=(.60,.57,.50));s.deck(N.TR2[1],d,(-3.,-1.,1.,3.),W,1.15,col=(.60,.57,.50));s.deck(*N.TR2,(),W)
    w=float(g.ED[1][int(np.searchsorted(g.sta,1134.4))]);s.truss(*N.TR2,-w-.95,w+.95,6.3,8,(.50,.53,.50))
    for n in[*np.arange(c+.45,N.TR2[0]-.1,.42),*N.TR2,*np.arange(N.TR2[1]+.42,d-.1,.42)]:s.portal('HM',float(n),2.3,.55,1.55,(.58,.55,.48),(.60,.57,.50))
    for n in(c,d):x=s['HM'].at(n,0);z0=float(g.J['F'](x.p)[0]);s.box(NSp(p=x.p,l=x.l,t=x.t,z=z0,yaw=x.yaw,k=x.k),0,0,-.4,(float(W[x.i])*2,.8,x.z-.34-z0+.4),(.60,.57,.50),'slab')
    for e in('GE','GW'):   # the lanes on both sides of it
        for u,v in((1128.9,1133.5),(1135.3,1140.5)):
            s.flat(e,u,v,5.2,.85,.02,'side',(1,1,1),'rpj',u=(.1,.9),vs=12.);s.kerb(e,u,v,5.35);s.flat(e,u,v,7.,5.5,.14,'brick',(.66,.58,.52),'rpj')
            s.row(e,max(u+.1,1129.6),min(v-.1,1139.7),2.3,('hatch','hatch','sedan','bike','bike','bike','van'),gap=(.4,7.),p=.8);s.folk(e,u,v,3.5,6.6,20)
            for k in s.run(e,u,v,46.,12.):s.sell(e,k,6.2)
        for u,v in((c+.1,N.TR2[0]-.5),(N.TR2[1]+.5,d-.1)):s.flat(e,u,v,.9,-float(g.ED[1][900 if False else int(np.searchsorted(g.sta,u))])-.1,.01,'dust',(.48,.43,.37))
    for u,v in((c+.15,N.TR2[0]-.5),(N.TR2[1]+.5,d-.1)):s.row('GM',u,v,0.,('hatch','bike','bike','sedan','auto'),gap=(.5,4.),turn=1.3,p=.8);[s.trash(s['GM'].at(0,0,k=k),s.r.uniform(-3,3),0,5,4,18) for k in s.run('GM',u,v,18.)]
    x=s['GM'].at(1135.1,27.);z=float(g.J['F'](x.p)[0]);m=g.get('lw',x.k,'wash')   # the round white house: a drum with bands of windows
    cone(g.get('lw',x.k,'wash'),x.p,[(11.5,z-.5),(11.5,z+4.2)],(.78,.46,.38),28);cone(m,x.p,[(10.,z+4.2),(10.,z+25.),(9.4,z+25.),(9.4,z+25.9),(0,z+25.9)],(.90,.91,.90),28);cone(m,x.p,[(3.,z+25.9),(3.,z+29.5),(0,z+29.6)],(.86,.87,.86),16)
    for f in range(6):
        h=z+5.6+f*3.3
        for j in range(28):t=(j+.5)*math.tau/28;n_=np.array([math.cos(t),math.sin(t)]);q=np.array([-n_[1],n_[0]]);p=x.p+n_*10.02;s.quad('bb','plain',x.k,[[*(p+q*u),h+v] for u,v in((-.62,0),(.62,0),(.62,1.5),(-.62,1.5))],[*n_,0],(.12,.15,.19))
        cone(m,x.p,[(10.,h-.55),(10.45,h-.5),(10.45,h-.25),(10.,h-.2)],(.95,.95,.94),28)
def town(s):   # the old streets of Athgaon, the bazaar and Paltan Bazar
    g=s.g
    for a,b,den in((1118.1,1128.5,.55),(1140.8,1161.2,.62),(1162.8,1176.5,.75)):
        for e in('GE','GW'):
            s.row(e,max(a,1141.8) if a>1140 else a,min(b,1127.5) if b<1130 else b,-.05,('bike','bike','bike','bike','hatch','auto','erick','gogo'),gap=(.15,5.),turn=.17,p=den);s.folk(e,a,b,.6,2.8,int((b-a)*7))
            for k in s.run(e,a,b,36.,s.r.uniform(6,30)):s.sell(e,k,1.9)
            for k in s.run(e,a+.1,b,27.,s.r.uniform(4,20)):x=s[e].at(0,1.1+s.r.uniform(-.1,.5),k=k);g.prop('brolly',x.p,x.z,s.r.uniform(0,6),1.,k=x.k)
            for k in s.run(e,a+.1,b,64.,s.r.uniform(10,50)):x=s[e].at(0,-.55,k=k);g.prop('rick',x.p,x.z+.02,x.yaw+s.r.normal(0,.15),1.,k=x.k)
            for k in s.run(e,a,b,44.,s.r.uniform(0,30)):s.trash(s[e].at(0,1.,k=k),0,0,4,2,14)
    ids=['cloth','books','tea','sweets','tools','gold','pharma','saree','shoes','mobile','hotel1','hotel2']
    for a,b in((1118.3,1128.4),(1141.,1152.6),(1155.9,1158.8),(1163.2,1175.)):   # shop signs over the footpath
        for e in('GE','GW'):
            for j,k in enumerate(s.run(e,a,b,21.,s.r.uniform(3,15))):
                x=s[e].at(0,3.1,k=k);w=s.r.uniform(1.5,2.3);i=ids[(j*5+(e=='GW')*3+int(a))%12];h=s.r.uniform(3.4,5.2);s.box(x,w/2+.1,.05,h-.05,(.08,.08,.7),(.3,.3,.3),ob='fc');s.name(x,0,0,h,w*1.35,i,both=True);s.box(x,w*.68,.03,-.1,(.07,.07,h+.6),(.34,.35,.35),ob='fc')
    for i,a in enumerate(np.arange(1118.4,1127.6,.30)):dash(s,a)
    for a,b in((1128.9,1140.4),(1140.8,1161.),(1163.,1176.)):double(s,a,b)
    for a,b in((1083.,1110.),):pass
    for a in(1120.7,1124.1,1147.,1151.6,1159.,1166.3):s.zebra(a,a+.1)
    for k in s.run('GM',1141.6,1150.8,5.2):x=s['GM'].at(0,s.r.normal(0,.12),k=k);s.r.random()<.55 and g.prop('steelb',x.p,x.z,x.yaw+math.pi/2+s.r.normal(0,.1),1.,k=x.k)   # barricades down the middle
    gant2(s,1140.85);x=s['GE'].at(1144.7,1.6);s.name(x,0,0,3.4,3.,'gate3',both=True);s.box(x,0,.05,-.2,(.1,.1,4.2),(.35,.36,.36),ob='lm')
    banyan(s,s['GW'].at(1145.1,4.4),1.7)
    for u,v in s.cut('GE',1145.9,1149.4,3.):   # green netting along a building site
        for k in s.run('GE',u,v,3.):x=s['GE'].at(0,3.,k=k);s.box(x,0,0,-.2,(.09,.09,3.2),(.40,.36,.30),ob='lm')
        q=s['GE'];g.rib(g.H,'fw','mesh',q.c+3.,g.hz,q.c+3.,g.hz+2.8,q.rng(u,v),(0,3),.8,(.10,.34,.20),1);s.bar('GE',u,v,3.05,0,.5,.12,c=(.5,.5,.46),ob='lm')
    # junction below the ramps to Panbazar, park wall, water barriers, filling station, red lattice front, clothes market
    s.sheet2(s['GE'].at(1151.3,1.6),-3.4,0,5.6,7.2,4);x=s['GE'].at(1151.3,1.6);cone(g.get('lm',x.k,'plain'),x.p+x.l*.6,[(.22,x.z-.3),(.18,x.z+8.)],(.45,.47,.47),10);s.box(x,-3.,.15,7.2,(7.6,.16,.16),(.45,.47,.47),ob='fc');[signal(s,e,n,1.2) for e in('GE','GW') for n in(1151.4,1152.)]
    s.bar('GE',1152.,1153.1,3.2,0,1.7,.24,c=(.78,.74,.66),ob='lm');[g.prop('waterb',q.p,q.z,q.yaw+math.pi/2,k=q.k) for k in s.run('GE',1152.05,1153.,2.1) for q in[s['GE'].at(0,-.4,k=k)]]
    s.pump(1153.6,23.,(.86,.10,.10),(.10,.18,.50),'fuel2',16.,10.)
    x=s['GM'].at(1154.95,19.);y,H=s.block(x,0,0,62.,14.,3,(.94,.92,.86),'flats',shop=True)   # red lattice
    for u in np.arange(-30.,30.1,2.4):s.box(y,-7.15,u,3.7,(.3,.28,H-3.9),(.62,.13,.10),ob='bb')
    for h in np.arange(3.7,H,1.05):s.box(y,-7.12,0,h,(.24,61.,.24),(.62,.13,.10),ob='bb')
    for j,i in enumerate(('tools','cloth','pharma','sweets','mobile')):s.name(y,-7.4,-24+j*12.,2.75,8.,i,turn=-math.pi/2)
    for k in s.run('GW',1154.1,1155.9,2.9):   # racks full of clothes under the trees
        x=s['GW'].at(0,2.2,k=k);s.box(x,0,0,1.75,(.06,2.6,.06),(.5,.5,.5),ob='fc');[s.box(x,s.r.normal(0,.04),-1.2+.2*j,.75+s.r.uniform(0,.1),(.34,.12,.95),tuple(s.r.uniform(.12,.85,3)),ob='bb') for j in range(13)];[s.box(x,0,f,0,(.06,.06,1.8),(.5,.5,.5),ob='fc') for f in(-1.3,1.3)]
        g.prop('ppl%d'%s.r.integers(6),x.p-x.l*1.3+x.t*s.r.uniform(-1,1),x.z,x.yaw-math.pi/2,1.,k=x.k)
    for k in s.run('GW',1154.,1156.,11.):s.tree(s['GW'].at(0,4.4,k=k),0,0,1.1,'tree1')
    x=s['GM'].at(1156.8,-21.5);y,H=s.block(x,0,0,58.,18.,6,(.62,.46,.30),'office',shop=True)   # brown front with upright ribs
    for u in np.arange(-28.5,28.6,1.9):s.box(y,9.2,u,3.8,(.55,.35,H-4.6),(.52,.36,.22),'wash',ob='lw')
    for h in(3.6,H-.8):s.box(y,9.25,0,h,(.8,58.,.55),(.66,.52,.36),'wash',ob='lw')
    s.name(y,9.75,16.,2.7,9.,'hotel2',turn=math.pi/2)
    arched(s,s['GM'].at(1157.75,-19.));mosque(s,s['GM'].at(1159.75,-35.))
    # the side of the railway station, footbridge, the corner, Paltan Bazar
    a,b=1156.1,1161.4;s.bar('GE',a,b,3.3,0,2.1,.24,c=(.90,.88,.82),ob='lm');s.bar('GE',a,b,3.3,2.1,2.24,.40,c=(.60,.18,.13),ob='lm');x=s['GM'].at(1160.4,30.);y,H=s.block(x,0,0,46.,16.,2,(.95,.93,.88),'office',shop=False);s.box(y,-8.3,0,H-1.3,(.6,47.,1.2),(.62,.16,.12));s.name(y,-8.65,0,H-1.28,11.,'station',turn=-math.pi/2);s.row('GE',a,b,1.4,('auto','gogo','auto','erick','hatch'),gap=(.3,3.),p=.9)
    y=s.footbridge(N.p('12/21',10),10.5,10.5,z=5.7,style='glass',stairs=(1,-1));s.sheet2(s['GE'].at(1158.6,1.5),-.6,0,3.4,4.4,5,posts=(-1.,1.))
    signal(s,'GE',1166.5,1.1);signal(s,'GW',1166.6,1.1);pal=[('hotel1',(.18,.20,.24),'glassw',7),('mall',(.24,.42,.66),'glassw',6),('hotel2',(.90,.88,.84),'flats',6),('mobile',(.70,.74,.78),'office',5)]
    for e in('GE','GW'):s.row(e,1163.2,1175.,1.9,('bike','bike','bike'),gap=(.1,1.6),turn=1.3,p=.45)
    x=s['GM'].at(1175.9,0)
    for o in(-5.,-2.6,0.,2.6,5.):g.prop('steelb',x.p+x.l*o,x.z,x.yaw,k=x.k)
    s.name(s['GE'].at(1163.0,1.4),-1.,0,3.6,3.4,'paltan',both=True);s.box(s['GE'].at(1163.,1.4),-1.,.05,-.2,(.1,.1,4.4),(.35,.36,.36),ob='lm');s.name(s['GE'].at(1141.2,1.4),0,0,3.6,3.2,'fancy',both=True);s.name(s['GE'].at(1118.3,1.4),0,0,3.6,2.6,'athgaon',both=True);[s.box(s['GE'].at(n,1.4),0,.05,-.2,(.1,.1,4.4),(.35,.36,.36),ob='lm') for n in(1141.2,1118.3)]
def gant2(s,a):   # hoarding right across the street
    x=s['GM'].at(a,0)
    for o in(-7.2,7.2):s.box(x,o,0,-.3,(.4,.4,8.),(.48,.49,.50),ob='lm')
    s.box(x,0,0,5.7,(14.6,.5,.2),(.40,.41,.42));s.board(x,0,-.3,5.9,13.6,2.2,'rhino',back=('tea',(1,1,1)))
def arched(s,x):   # white corner house with rows of arched windows
    y,H=s.house(x,0,0,34.,18.,4,(.93,.94,.92),win=(.05,.05));g=s.g;l=-x.l*-1
    for u in(-17.07,17.07):   # windows in the side walls
        A,B=y.p+y.t*u-y.l*9,y.p+y.t*u+y.l*9;A,B=(B,A) if u>0 else (A,B);g.get('bb',x.k,'flats').add([[*A,y.z+3.4],[*B,y.z+3.4],[*B,y.z+H-.3],[*A,y.z+H-.3]],[[0,1,2],[0,2,3]],[[0,0],[1.5,0],[1.5,.75],[0,.75]],(.93,.94,.92))
    for f in range(1,4):
        for j in range(9):
            u=-15.+j*3.75;h=y.z+f*3.3+.5;p=y.p+y.l*9.06+y.t*u;n=10;V=[[*(p-y.t*.85),h],[*(p+y.t*.85),h]]+[[*(p+y.t*.85*math.cos(t)),h+1.25+.75*math.sin(t)] for t in np.linspace(0,math.pi,n)];s.quad('bb','plain',x.k,V,[*y.l,0],(.16,.24,.22))
            q=[[*(p+y.l*.03+y.t*1.05*math.cos(t)),h+1.25+.95*math.sin(t)] for t in np.linspace(0,math.pi,n)];[g.beam(g.get('bb',x.k,'plain'),a,b,.14,.14,(.88,.80,.50)) for a,b in zip(q,q[1:])]
        s.box(y,9.1,0,f*3.3-.15,(.5,34.4,.22),(.82,.84,.80),'wash',ob='lw')
def mosque(s,x):
    g=s.g;s.block(x,0,0,20.,16.,3,(.90,.92,.88),'office',shop=False);y=NSp(p=x.p,l=x.l,t=x.t,z=float(g.J['F'](x.p)[0]),yaw=x.yaw,k=x.k);G_=(.10,.42,.26)
    dome(s,y,2.,0,10.6,4.2,6.6,G_)
    for o,f in((7.,-9.),(7.,9.),(-7.,-9.),(-7.,9.)):cone(g.get('lm',x.k,'wash'),y.p+y.l*o+y.t*f,[(.9,y.z-.3),(.85,y.z+17.),(1.3,y.z+17.2),(1.3,y.z+17.6),(.7,y.z+17.7),(.7,y.z+20.)],(.92,.93,.90),10);dome(s,y,o,f,20.,.9,1.9,G_)
def dash(s,a):   # white dash in the middle
    g=s.g;x=s['HM'].at(a,0);V=[[*(x.p+x.l*u+x.t*v),x.z+.02] for u,v in((-.06,-1.5),(.06,-1.5),(.06,1.5),(-.06,1.5))];s.quad('dk','plain',x.k,V,(0,0,1),(.78,.77,.73))
def double(s,a,b):
    for o in(.17,-.17):g=s.g;g.rib(g.H,'dk','plain',np.full(g.H.n,o+.06),g.dz[1]+.02,np.full(g.H.n,o-.06),g.dz[1]+.02,s['HM'].rng(a,b),(0,1),4.,(.78,.77,.73),1)
def railways(G):   # the line to the station: below the two railway bridges, then beside the road
    g=NSp(**G)
    for X in g.P_['tracks']:
        P=g.along(X,8,2);d=g.KT.query(P.X)[0];P.own=seam.at(P.X);gz=g.g1(g.samp(g.ter,*P.X.T),4);k=(d<330)&P.own
        if k.sum()<3:continue
        i,of,_=g.lat(P.X);k&=(np.abs(of)>g.ED[1][i]+1.)|(g.lift[1][i]>4.);g.rib(P,'rb','rail',1.6,gz+.35,-1.6,gz+.35,k,(0,1),3.)
        for sd in(1,-1):a,b=((sd*3.,gz-.2),(sd*1.6,gz+.34));a,b=(a,b) if sd>0 else (b,a);g.rib(P,'rb','path',*a,*b,k,(0,1),4.,(.62,.58,.54))
# the big trees that close over the road in the photos: from, to, side (M: between the carriageways), metres apart, how far from the edge, size, kinds
TREES=[(1000.7,1001.5,'L',20,(4,6),(1.2,1.5),(6,)),(1002.4,1004.,'L',30,(3,5),(.9,1.2),(1,0)),(1005.2,1006.2,'L',13,(2.6,4),(1.,1.3),(5,3)),(1009.5,1011.,'L',22,(3,6),(1.1,1.4),(6,5)),(1012.,1017.,'L',15,(2.6,4.5),(1.,1.35),(5,3,6)),(1018.,1022.,'L',17,(2.6,5),(1.,1.35),(5,6,3)),(1023.,1025.,'L',22,(2.6,4),(.9,1.2),(5,0)),
 (1000.,1003.4,'R',15,(2.6,5),(1.,1.4),(5,3,6)),(1003.6,1006.2,'R',14,(2.6,4.5),(1.,1.3),(5,3)),(1007.6,1008.6,'R',16,(2.6,4),(1.,1.3),(3,)),(1012.6,1022.,'R',17,(2.6,4.5),(1.,1.4),(5,3,6,0)),(1022.,1025.,'R',20,(2.6,4.5),(.9,1.3),(5,3)),(1002.5,1024.,'M',58,(0,0),(.62,.85),(0,5)),
 (1025.6,1028.6,'L',15,(5,14),(.9,1.3),(5,3,1)),(1031.,1034.,'L',15,(5,14),(.9,1.3),(5,3,1)),(1031.,1034.,'R',17,(5,14),(.9,1.3),(5,3)),(1041.6,1044.2,'R',14,(2.6,7),(1.,1.35),(5,3)),(1046.6,1063.,'R',12,(2.6,9),(1.,1.4),(5,3,6,0)),(1065.2,1071.,'R',13,(2.6,8),(1.,1.35),(5,3,6)),(1071.,1081.5,'R',17,(3,12),(.9,1.3),(5,3)),
 (1050.4,1053.,'L',12,(2.6,7),(1.,1.35),(5,3,6)),(1054.,1056.4,'L',10,(2.6,8),(1.,1.4),(5,6,3)),(1061.4,1063.4,'L',12,(2.6,7),(1.,1.35),(5,3)),(1068.7,1071.2,'L',10,(4,16),(.9,1.3),(5,3)),(1075.,1081.4,'L',10,(2.6,12),(.95,1.35),(5,3,6)),
 (1083.,1102.3,'R',10,(3.2,6.5),(1.05,1.5),(5,6,3,0)),(1083.,1102.3,'R',15,(9,16),(1.,1.4),(5,3)),(1083.,1087.6,'L',13,(4,8),(1.,1.35),(5,3)),(1092.6,1093.6,'L',12,(4,8),(1.,1.3),(5,1)),(1096.,1103.,'L',11,(4.5,8),(1.1,1.5),(5,6,3)),(1098.6,1102.,'L',14,(10,17),(1.,1.4),(5,3)),(1083.,1097.,'L',4.5,(20,58),(.9,1.3),(3,5,3)),
 (1104.2,1106.4,'L',11,(5.5,9),(1.,1.35),(5,3)),(1104.2,1105.,'R',14,(4,7),(1.,1.3),(5,3)),(1108.4,1111.,'L',13,(5.5,9),(1.1,1.5),(5,6)),(1111.,1117.2,'L',11,(5,9),(1.1,1.5),(6,5,3)),(1111.,1114.,'L',12,(13,24),(1.1,1.5),(6,5)),
 (1121.9,1123.1,'L',12,(3.2,6),(1.,1.3),(5,3)),(1122.2,1123.7,'R',13,(3.2,6),(1.,1.35),(5,6)),(1126.7,1127.2,'R',14,(2.4,3),(.8,1.),(5,)),(1132.4,1135.9,'R',9,(4,18),(.6,1.),(5,0,3)),(1132.4,1135.9,'L',12,(6,20),(.6,1.),(5,0)),(1142.1,1142.6,'L',18,(2.,2.4),(.7,.9),(5,)),(1142.3,1142.7,'R',18,(2.,2.4),(.7,.9),(5,)),(1144.6,1149.,'L',24,(4,8),(.9,1.3),(5,1)),
 (1151.9,1153.,'L',13,(4.5,10),(1.,1.35),(5,3)),(1154.,1156.,'R',13,(3.,4.6),(1.,1.35),(5,6)),(1156.1,1160.,'L',9,(4.2,8),(1.,1.35),(5,3,6)),(1156.1,1159.2,'L',11,(11,20),(1.,1.4),(3,6)),(1161.5,1162.5,'L',15,(4,7),(.9,1.2),(5,)),(1166.4,1168.,'R',20,(2.,2.6),(.8,1.),(5,)),(1168.,1177.,'L',46,(2.,2.6),(.75,1.05),(5,0)),(1168.5,1177.,'R',52,(2.,2.6),(.75,1.05),(5,0))]
def green(s):
    g=s.g;r=np.random.default_rng(2024);fr=[w for w in g.BL if w['near']<70];u=shapely.union_all([shapely.Polygon(w['c']).buffer(1.2) for w in fr]+[shapely.Polygon(q).buffer(1.) for q in plots(vars(g))]+[shapely.Polygon([spot(vars(g),a-.44,o),spot(vars(g),a+.44,o),spot(vars(g),a+.44,l),spot(vars(g),a-.44,l)]) for a,l,o in STAIRS]);shapely.prepare(u);n=0
    for a,b,sd,gap,off,sc,kd in TREES:
        m=1 if sd!='R' else -1
        for v in np.arange(a+r.random()*gap/100,b,gap/50):
            v=v+r.normal(0,gap*.12)/50;q=r.random(4);i=int(np.clip(np.searchsorted(g.sta,v),0,g.H.n-2));e=0. if sd=='M' else g.SO[m][i]+g.SW if g.SV[m][i] else g.ED[m][i]
            for o in(off[0]+(off[1]-off[0])*q[0],off[1]+1.5,off[0]-.4,off[1]+4):
                p=g.H.X[i]+g.H.L[i]*m*(e+o if sd!='M' else g.c0[i])
                if sd=='M' or not shapely.contains_xy(u,*p) and g.SK.query(p)[0]>4.6 and g.RK.query(p)[0]>6 and g.samp(g.river,*p)<.05:break
            else:continue
            k=i//g.CH;n+=1
            if g.mine(k):g.prop('tree%d'%(3 if kd[int(q[1]*len(kd))]==5 and q[2]<.5 else kd[int(q[1]*len(kd))]),p,(g.hz[i]+.05 if sd=='M' else min(float(g.samp(g.ter,*p)),g.hz[i]+.1) if o<8 else float(g.samp(g.ter,*p)))-.15,q[2]*6.28,sc[0]+(sc[1]-sc[0])*q[3],k=k)
    g.PART==0 and print('roadside trees',n)
def build(G):
    s=S(G)
    for f in(first,rob,maligaon,below,arms,riverside,bharalu,athgaon,town,green,fronts.roofs):f(s)
def keep_clear(G):
    u=shapely.union_all([shapely.LineString(PANDU).buffer(8),shapely.LineString(GOSW).buffer(8),shapely.LineString(G['P_']['bharalu']).buffer(15)]+[shapely.Polygon(q).buffer(2) for q in plots(G)]);shapely.prepare(u);sta,KT=G['sta'],G['KT']
    return lambda p:shapely.contains_xy(u,*np.atleast_2d(p).T)
