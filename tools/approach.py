"""From the south end of the Saraighat bridges to Jalukbari (stations -20 to +2), photo by photo: tree belts, the tall mesh fence, the
police barricades at the gap in the median, the roadside bus stop, the U-turn loop below the highway, blank and signed gantries, vendors and
e-rickshaws before Jalukbari.  Positions are (station, metres left of the middle).  models.py calls models(globals()) for the shapes."""
import math,random,numpy as np,shapely
from scipy.spatial import cKDTree
strip_=lambda a,b,o,p,n=12:[(q,o) for q in np.linspace(a,b,n)]+[(q,p) for q in np.linspace(b,a,n)]
CLEAR=[strip_(-13.6,-7.4,16,34),strip_(-19.6,-15.2,-22,-84),strip_(-8.9,-6.9,-60,-96,4),strip_(.2,2.5,30,66,6)]      # own planting or buildings here
NOBUILD=[strip_(-14.4,-1.7,10,70),strip_(-16.4,-2.4,-11,-34)]                                                        # open ground beside the road
SKY=(.40,.62,.76);GREY=(.50,.51,.49);CREAM=(.90,.86,.74)
# ---------- shapes
def models(M):
    bpy,G,veg,SC,mat=(M[k] for k in('bpy','G','veg','SC','mat'));Vector=M['Vector'];import hawkers
    def limb(g,a,b,r0,r1,sag=0.,seg=6):m=(np.array(a)+np.array(b))/2+(0,0,sag);g.tube([tuple(a),tuple(m),tuple(b)],r0,r1,1,seg)
    CR=[(math.cos(t)*R,math.sin(t)*R*.92,z) for R,t0,n,z in((4.7,.2,7,6.9),(2.5,.7,4,7.9)) for t in t0+np.arange(n)*math.tau/n]+[(0,0,8.4)]
    for nm,n,size,fine in(('tree6',150,1.45,1),('tree6far',34,3.1,0)):   # rain tree: low fork, wide flat umbrella
        random.seed(31);g=G();limb(g,(0,0,-.3),(.1,.05,2.6),.36,.30,.0,8)
        for i,c in enumerate(CR[:7] if fine else CR[:7:2]):limb(g,(.1,.05,2.3+.12*i),(c[0]*.55,c[1]*.55,5.1),.19,.11,.25);limb(g,(c[0]*.55,c[1]*.55,5.1),(c[0]*1.05,c[1]*1.05,c[2]-.2),.10,.03,.2,5);limb(g,(c[0]*.5,c[1]*.5,4.9),(c[0]*.6-c[1]*.35,c[1]*.6+c[0]*.35,c[2]+.2),.08,.025,.2,4)
        for i in range(n):
            c=CR[i%len(CR)];d=Vector([random.gauss(0,1) for _ in range(3)]).normalized()*random.uniform(.35,1.08);g.card((c[0]+d.x*2.0,c[1]+d.y*2.0,c[2]+d.z*.75),size*random.uniform(.7,1.3),(0,0,5.6),(5.8,5.6,2.7),0)
        veg(nm,g.V,g.F,g.U,g.N,g.C,g.M,['leaf','bark'])
    for nm,deep,n in(('tree5',4,9),('tree5far',3,3)):   # bare in the dry season, a few leaves left
        random.seed(12);g=G();tips=[]
        def grow(p,d,l,r,k):
            q=p+d*l;limb(g,p,q,r,r*.62,.04*l,[3,3,4,5,6][min(k,4)]);tips.append(q)
            if k==0:return
            t0=random.uniform(0,6.3);m=[2,3,3,4,4][min(k,4)]
            for j in range(m):
                t=t0+j*math.tau/m+random.uniform(-.3,.3);w=random.uniform(.45,.85);u=np.array([math.cos(t),math.sin(t),0]);e=d*(1-w*.45)+u*w;e[2]=max(e[2],.12)+.18;e/=np.linalg.norm(e);grow(p+d*l*random.uniform(.96 if k==deep else .8,1.),e,l*random.uniform(.58,.80),r*.55,k-1)
        grow(np.array([0,0,-.3]),np.array([.03,.02,1.]),3.4,.17,deep)
        for q in random.sample(tips,n):g.card(tuple(q),random.uniform(.5,.9) if deep==4 else 1.3,(0,0,5.5),(3.,3.,3.),0)
        veg(nm,g.V,g.F,g.U,g.N,g.C,g.M,['leaf','bark'])
    def out(name,m):
        me=bpy.data.meshes.new(name);me.from_pydata(m.V,[],m.F);me.materials.append(mat('plain'));c=me.color_attributes.new('Col','BYTE_COLOR','CORNER')
        for p,q in zip(me.polygons,m.C):
            for l in p.loop_indices:c.data[l].color_srgb=(*q,1)
        me.validate();SC.objects.link(bpy.data.objects.new(name,me))
    m=hawkers.Mesh(1);m.box(0,0,-.05,.10,.10,1.17,(.84,.81,.71));out('cpost',m)
    m=hawkers.Mesh(1);m.box(0,0,-.05,.085,.085,2.7,(.10,.19,.13));m.rod((0,0,2.62),(.40,0,3.04),.045,(.10,.19,.13),4);out('gpost',m)
    m=hawkers.Mesh(1);m.box(0,0,-.05,.07,.07,2.25,(.78,.79,.76));out('mpost',m)
    m=hawkers.Mesh(1);Y=(.60,.42,.10);B=(.86,.60,.08)   # barricade on small wheels, pointed frame, boards without lettering
    for y in(-.33,.33):
        for x in(-.85,.85):m.rod((x,y,.14),(x,y,1.25),.026,Y);m.rod((x,y,1.25),(x*.45,0,1.55),.022,Y)
        for z in(.22,.62,1.25):m.rod((-.85,y,z),(.85,y,z),.022,Y)
        for x in(-.42,0,.42):m.rod((x,y,.22),(x,y,.62),.015,Y)
        m.box(0,y*1.08,.70,1.62,.03,.44,B)
        for x in(-.54,0,.54):m.box(x,y*1.14,.72,.22,.03,.40,(.70,.10,.08) if x else (.88,.88,.84))
    for x in(-.85,.85):
        for z in(.22,1.25):m.rod((x,-.33,z),(x,.33,z),.022,Y)
        for y in(-.33,.33):m.rod((x-.03,y,.07),(x+.03,y,.07),.07,(.06,.06,.06),8)
    m.rod((-.38,0,1.55),(.38,0,1.55),.022,Y);out('barric',m)
# ---------- helpers
class At:   # a spot on or beside the road, and what is there
    def __init__(s,g,a,o):j=float(np.interp(a,g.sta,np.arange(g.H.n)));i=int(min(j,g.H.n-2));f=j-i;s.g=g;s.i=i;s.k=min(i//g.CH,g.NS-1);H=g.H;s.p=H.X[i]*(1-f)+H.X[i+1]*f+H.L[i]*o;s.t=H.T[i];s.l=H.L[i];s.yaw=g.yawT[i];s.sd=1 if o>0 else -1;s.o=o
    def deck(s):return float(s.g.dz[s.sd][s.i])
    def ground(s):   # lawn, slope of the embankment or deck
        g=s.g;e=float(g.ED[s.sd][s.i]);a=abs(s.o);t=float(g.samp(g.ter,*s.p));bk,b0=g.BKD[s.sd];s.drop=0.;z=max(t,s.deck()-max(a-e-float(b0[s.i]),0)/g.RUN)
        if a<e:return s.deck()
        if g.BANK[s.sd][s.i] and not(bk[s.i] and bk[s.i+1]):s.drop=z-t;return t   # no slope where a road passes below or a wall holds the bank
        return z if g.BANK[s.sd][s.i] else t
def park(g,a,o,kind,col=None,turn=0.,z=None):q=At(g,a,o);g.park(q.p,(q.deck() if z is None else z)+.005,q.yaw+turn+(math.pi if o<0 else 0),kind,col)
def folk(g,r,a,b,o,p,n,below=False):
    for _ in range(n):
        s,q=r.uniform(a,b),r.uniform(min(o,p),max(o,p));x=At(g,s,q);z=float(g.hz[x.i]) if below else x.ground()
        if g.mine(x.k):g.prop('ppl%d'%r.integers(6),x.p,z,r.uniform(0,6.3),1.,k=x.k)
def trees(g,r,a,b,gap,lo,hi,kinds,sc,sd=1,bush=0.):   # a belt: lo, hi = distance outside the edge of the road
    for s in np.arange(a,b,gap/50.):
        s=s+r.uniform(-.4,.4)*gap/50.;i=int(np.searchsorted(g.sta,s));x=At(g,s,sd*(g.ED[sd][i]+r.uniform(lo,hi)))
        if g.PK.query(x.p)[0]<6.5 or g.RK.query(x.p)[0]<8:continue
        n,z,y,c=r.choice(kinds),x.ground()-.2,r.uniform(0,6.3),r.uniform(*sc);g.prop('tree%d'%n,x.p,z,y,c+min(x.drop/9,.6),k=x.k)
        if r.random()<bush:
            for _ in range(3):y=At(g,s+r.uniform(-.03,.03),sd*(g.ED[sd][i]+r.uniform(max(1.,lo-1),hi)));g.prop('shrub',y.p,y.ground()-.1,r.uniform(0,6.3),r.uniform(1.3,2.6),k=y.k)
def gantry(g,a,o0,o1,sign=None):   # light blue posts, lattice beam; most of them carry no boards any more
    x=At(g,a,(o0+o1)/2);w=abs(o1-o0);z=x.deck();pt=lambda u,v,h:[*(x.p+x.l*u+x.t*v),z+h];m=lambda mt='steel',ob='bb':g.get(ob,x.k,mt);b=lambda p,q,s,c=GREY:g.beam(m(),pt(*p),pt(*q),s,s,c)
    for u in(-w/2,w/2):g.boxm(m(ob='lw'),pt(u,0,3.4),(.30,.30,6.9),x.yaw,SKY);g.boxm(m(ob='lw'),pt(u,0,.25),(.8,.8,.5),x.yaw,(.55,.54,.50))
    n=max(4,int(w/1.3));U=np.linspace(-w/2-.3,w/2+.3,n+1)
    for v in(-.45,.45):
        for h in(6.55,7.85):b((U[0],v,h),(U[-1],v,h),.10)
        for i,(p,q) in enumerate(zip(U,U[1:])):b((p,v,6.55),(p,v,7.85),.06);b((p,v,6.55 if i%2 else 7.85),(q,v,7.85 if i%2 else 6.55),.05)
        b((U[-1],v,6.55),(U[-1],v,7.85),.06)
    for p in U:b((p,-.45,6.55),(p,.45,6.55),.05);b((p,-.45,7.85),(p,.45,7.85),.05)
    if sign:g.face(x.i,(o0+o1)/2,z+6.35,w+.6,(w+.6)*200/1800,sign,-1,-.56);g.boxm(m(),pt(0,-.50,7.1),(w+.6,.06,(w+.6)/9),x.yaw,(.34,.36,.36))
# ---------- the U-turn
def track(g):   # its path and height; the joints with both carriageways are made like those of the ramps at Jalukbari, see merge() and gore() there
    def along(X,step,sm):l=shapely.LineString(X);X=shapely.get_coordinates(shapely.line_interpolate_point(l,np.linspace(0,l.length,max(8,int(l.length/step)))));P=g.Path(np.c_[g.g1(X[:,0],sm),g.g1(X[:,1],sm)]);P.sec=np.minimum(g.KT.query(P.X)[1]//g.CH,g.NS-1);return P
    X=g.P_['loop'];P=along(X,3.,2);i,off,_=g.lat(P.X)
    if off[0]>0:P=along(X[::-1],3.,2);i,off,_=g.lat(P.X)
    w=P.w=3.5;n=P.n;e=np.where(off>0,g.ED[1][i],g.ED[-1][i])+w+.2;out=np.flatnonzero(np.abs(off)>e);a,b=out[0],out[-1];gz=np.maximum(g.samp(g.ter,*(P.X+P.L*w).T),g.samp(g.ter,*(P.X-P.L*w).T));gz=g.g1(np.maximum(gz,g.samp(g.ter,*P.X.T))+.10,3)
    sm=lambda t:(lambda t:t*t*(3-2*t))(np.clip(t,0,1));D=np.where(off>0,g.dz[1][i],g.dz[-1][i])-.03;ka=1-sm((P.s-P.s[a])/130);kb=1-sm((P.s[b]-P.s)/140);mid=P.s<(P.s[a]+P.s[b])/2;k=np.where(mid,ka,kb);z=np.maximum(g.g1(gz*(1-k)+D*k,2),gz);q=np.arange(n);P.on=(q<=a)|(q>=b);P.z=np.where(P.on,D,z);P.v=P.z-gz;P.gz=gz;P.K=cKDTree(P.X);P.a,P.b,P.e,P.mid,P.off=a,b,e,mid,off;P.half={-1:mid,1:~mid}
    if g.PART==0:print('U-turn loop %.0f m, leaves at station %.2f, joins at %.2f, highest above the ground %.1f, steepest %.1f%%'%(P.s[-1],g.sta[i[a]],g.sta[i[b]],P.v.max(),100*np.abs(np.gradient(P.z,P.s)).max()))
    return P
def loop(g):
    import jalukbari as JB
    P=g.JK['loop'];w,n,z,v,gz,a,b,e,off,mid=P.w,P.n,P.z,P.v,P.gz,P.a,P.b,P.e,P.off,P.mid;q=np.arange(n);M={sd:g.JK['merge']['loop%+d'%sd] for sd in(1,-1)}
    vis=(np.abs(off)>e-2*w-1.2)|((q>a+4)&(q<b-4));vis=np.convolve(vis,np.ones(5),'same')>0;g.rib(P,'rplp','side',w,z,-w,z,vis,(0,1),12.,step=1);one=np.ones(n);into=q>=a-3;upto=q<=b+3;soil=(.46,.46,.27);gore=JB.gore;gore(g,P,'lp',M[-1],'steel');gore(g,P,'lp',M[1],'jersey')
    for sd in(1,-1):
        ins=M[1].ins[sd]|M[-1].ins[sd];inner=(off*sd<0)==(off>0)   # the side towards the highway
        o0,o1=sd*w,sd*(w+1.1);f=sd*(w+1.1+1.6*np.maximum(v,0));m=(v>.12)&into&upto&~ins
        for A,za,B,zb in((o0,z-.01,o1,z+.02),(o1,z+.02,f,gz-.35)):g.rib(P,'vg','ground',*((B,zb,A,za) if sd>0 else (A,za,B,zb)),m,(0,1),4.,soil,1)
        g.prof(P,'rpjw','jersey',sd*(w+.30)*one,z,g.JB,(P.s>P.s[b]-62)&~mid&upto&~ins,step=1)
        wb=((P.s<P.s[a]+125)&mid|(P.s>P.s[b]-145)&(P.s<=P.s[b]-60)&~mid)&(v>.35)&into&~ins&(~inner|(P.s<P.s[a]+125));g.prof(P,'rpjw','steel',sd*(w+.55)*one,z,g.WB,wb,c=(.70,.70,.67),step=1)
    g.G_['LOOP']=shapely.LineString(P.X).buffer(5.2)
# ---------- everything else, from the bridge towards Jalukbari
def build(g,LM):
    import hawkers;r=np.random.default_rng(270);loop(g);ed=lambda sd,a:float(np.interp(a,g.sta,g.ED[sd]));wl=lambda sd,a:float(np.interp(a,g.sta,g.ED[sd]-g.SH[sd]))
    # belts of trees
    for s in np.arange(-19.2,-14.35,.05):   # between the carriageways, dense and mixed
        i=int(np.searchsorted(g.sta,s));lo,hi=-g.mi[-1][i]+.9,g.mi[1][i]-.9
        if s<-17.2 and r.random()<.45:continue
        x=At(g,s,r.uniform(lo,hi));zt=g.hz[i]-.2 if s<-17.25 else (g.dz[1][i]+g.dz[-1][i])/2;tall=max(1.,(g.dz[-1][i]-zt+7.5)/8.5)
        g.prop('tree%d'%r.choice([0,0,3,4,4,5]),x.p,zt,r.uniform(0,6.3),r.uniform(.74,1.02)*tall,k=x.k)
        for _ in range(3 if s>-17.2 else 0):y=At(g,s+r.uniform(-.03,.03),r.uniform(lo-.2,hi+.2));g.prop('shrub',y.p,zt,r.uniform(0,6.3),r.uniform(.9,1.9),k=y.k)
    trees(g,r,-17.,-14.3,5.,3.,16.,[0,3,4,4],(1.1,1.5),1,.5);trees(g,r,-14.3,-11.4,3.,2.6,14.,[0,3,4,5,0],(1.05,1.6),1,.8);trees(g,r,-14.6,-7.6,3.2,3.4,15.,[0,3,4,0,5,6],(1.05,1.5),-1,.5);trees(g,r,-16.4,-14.6,9.,4.,13.,[4,5,3],(.8,1.05),-1,.3)
    trees(g,r,-6.35,-3.3,7.5,1.8,8.,[6,6,0,6],(.72,1.0),-1,.35);trees(g,r,-6.3,-1.9,8.,3.5,13.,[4,5,3],(.5,.8),1,.9)
    for a,sd,o,t,c in((-10.15,1,5.2,6,1.05),(-9.62,1,4.,0,1.35),(-9.05,1,4.6,6,1.),(-8.82,1,6.5,5,1.2),(-8.62,1,4.8,5,1.05),(-8.45,1,8.,4,1.3),(-4.0,-1,7.,6,1.2),(-2.95,-1,9.5,6,1.35),(-2.2,-1,8.,5,1.3),(-1.3,-1,13.,0,1.1),(-6.55,-1,8.5,5,1.1)):x=At(g,a,sd*(ed(sd,a)+o));g.prop('tree%d'%t,x.p,x.ground()-.25,r.uniform(0,6.3),c,k=x.k)
    for s in np.arange(-11.55,-7.35,.028):   # dry scrub in the narrow median, a few bare saplings
        i=int(np.searchsorted(g.sta,s));x=At(g,s,g.c0[i]+r.uniform(-.3,.3))
        if r.random()<.8:g.prop('shrub',x.p,g.zc[i]+.12,r.uniform(0,6.3),r.uniform(.7,1.15),r.uniform(.6,1.0),k=x.k)
    for a,c in((-11.42,.95),(-10.86,1.1),(-10.80,.9),(-9.4,.7),(-7.9,.8)):x=At(g,a,0);g.prop('tree5',x.p,g.zc[x.i]+.1,r.uniform(0,6.3),c,k=x.k)
    for s in np.arange(-15.7,-14.9,.022):   # creepers on the fence
        x=At(g,s,-(ed(-1,s)+2.12));g.prop('shrub',x.p,x.deck()+r.uniform(-.1,.9),r.uniform(0,6.3),r.uniform(.9,1.4),r.uniform(1.5,2.6),k=x.k)
    # gantries
    gantry(g,-16.8,-float(np.interp(-16.8,g.sta,g.mi[-1]))+.3,-(ed(-1,-16.8)+.9));gantry(g,-6.98,0.,ed(1,-6.98)+1.);gantry(g,-4.84,0.,ed(1,-4.84)+.9,'sign_strip')
    # the gap in the median, closed off with barricades
    for a,o,t in((-12.42,.1,.15),(-12.18,-.5,-.35),(-11.82,.3,.05)):x=At(g,a,o);g.prop('barric',x.p,g.zc[x.i]+.03,x.yaw+math.pi/2+t,1.,k=x.k)
    # left shoulder: motorbikes, a vendor, then the bus stop, autos where the loop joins, e-rickshaws before Jalukbari
    for a,t in((-13.72,.5),(-13.62,.2),(-13.35,.6),(-12.52,.3),(-12.38,.5),(-9.0,1.2),(-8.95,1.3),(-8.90,1.15)):park(g,a,ed(1,a)-1.0,1,None,t)
    x=At(g,-13.05,ed(1,-13.05)-1.);hawkers.place(g,x.p,x.deck(),-x.l,r)
    for a,k,c in((-10.98,3,None),(-10.72,11,0),(-10.47,11,1),(-10.18,12,None),(-9.95,3,None),(-9.28,12,None),(-9.20,12,None),(-8.72,11,1),(-8.46,11,0)):park(g,a,ed(1,a)-1.55,k,c,r.normal(0,.03))
    for a in(-10.05,-9.72,-9.45):x=At(g,a,ed(1,a)-.75);hawkers.place(g,x.p,x.deck(),-x.l,r)
    folk(g,r,-10.9,-8.3,ed(1,-9.5)-3.,ed(1,-9.5)-.3,26);folk(g,r,-6.5,-5.2,16.2,18.,6)
    for a,k in((-6.40,4),(-6.33,12),(-6.25,12),(-5.98,12),(-5.92,10),(-5.55,12)):park(g,a,ed(1,a)-1.1-r.uniform(0,.5),k,None,r.normal(0,.09))
    for a in np.arange(-4.35,-2.6,.072):
        if r.random()<.88:park(g,a,ed(1,a)-.95-r.uniform(0,.5),int(r.choice([5,5,10,10,12])),None,r.normal(0,.10))
    folk(g,r,-4.6,-2.5,wl(1,-3.5)+.6,wl(1,-3.5)+3.,22)
    # right shoulder, going north: tippers, vans, vendors under parasols
    for a,k in((-11.05,7),(-10.78,7),(-8.2,3),(-7.95,2),(-9.6,0)):park(g,a,-(ed(-1,a)-1.4),k,None,r.normal(0,.04))
    for a,o in((-5.62,1.2),(-5.42,1.),(-5.22,1.3),(-4.98,1.1),(-4.72,1.2),(-4.40,1.),(-3.75,1.2)):x=At(g,a,-(ed(-1,a)-o));hawkers.place(g,x.p,x.deck(),x.l,r)
    folk(g,r,-5.8,-3.6,-(ed(-1,-4.7)-3.4),-(ed(-1,-4.7)-.4),20)
    for a,t in((-4.55,1.2),(-4.50,1.3),(-3.95,.4),(-3.5,.2)):park(g,a,-(ed(-1,a)-1.2),1,None,t)
    park(g,-3.2,-(ed(-1,-3.2)-1.3),12);park(g,-5.05,-(ed(-1,-5.05)-3.2),12)
    # beyond the road
    for a,o,l,c in((-18.4,-31,64,(.52,.36,.31)),(-17.1,-33,58,(.62,.62,.60)),(-15.9,-36,54,(.55,.40,.35)),(-17.9,-50,70,(.60,.61,.60)),(-16.4,-54,66,(.50,.35,.30)),(-17.3,-69,80,(.62,.63,.61))):   # long low sheds under tin
        s=LM.Site(g,a,o);s.box(0,6.5,-1,l,12,4.2,col=(.70,.68,.62))
        for y0,y1 in((-.8,6.5),(13.8,6.5)):s.roof([(-l/2-.6,y0,3.0),(l/2+.6,y0,3.0),(l/2+.6,y1,5.1),(-l/2-.6,y1,5.1)],'tin',((0,0),(l/2.4,0),(l/2.4,1),(0,1)),c)
        for x_ in(-l/2,l/2):
            v=[[*s.w(x_,-.6),s.z+3.],[*s.w(x_,13.6),s.z+3.],[*s.w(x_,6.5),s.z+5.05]];m=g.get('lm',s.k,'slab');m.add(v,[[0,1,2]],None,(.66,.64,.58));m.add(v[::-1],[[0,1,2]],None,(.66,.64,.58))
    s=LM.Site(g,-7.9,-66);s.wall(-24,24,0,11,-1,6.6,'office',(.95,.95,.92));s.box(0,5.5,6.6,49.5,12.5,.4,col=(.86,.86,.83))   # white building behind the trees
    s=LM.Site(g,1.35,38);s.mt='plain';s.wall(-27,27,0,15,-1,12.6,'flats',(1.,.97,.88));s.box(0,7.5,12.6,55.4,16.4,.35,col=(.97,.93,.83))   # four storeys, a fifth begun in bare concrete and red sheets
    for z in(3.2,6.4,9.6):s.box(0,-.5,z,54,1.1,.20,col=(.97,.93,.83));s.box(0,-1.0,z+.2,54,.08,.75,col=(1.,.96,.87))
    for x_ in np.arange(-26,27,6.5):
        for y in(1,14):s.box(x_,y,12.9,.45,.45,2.9,col=(.60,.58,.54))
    s.box(-6,7.5,15.6,40,15.4,.25,col=(.62,.60,.56))
    for x0,l in((-22,9),(-9,7),(8,12)):s.box(x0,2,12.95,l,.15,2.6,'tin',(.50,.16,.11));s.box(x0,2.8,15.6,l,3.,.12,'tin',(.50,.16,.11))
    for x_,l in((-20,13),(-5,15),(12,14)):s.box(x_,-8,-.6,l,6.5,3.7,'shop',(.9,.9,.9));s.box(x_,-8.3,3.1,l+.8,8.,.16,'tin',(.12,.32,.62))
    # H-frame steel pylon and the towers in the haze
    s=LM.Site(g,-.72,-(ed(-1,-.72)+11.));c=(.60,.61,.60)
    for x_ in(-1.9,1.9):s.box(x_,0,-.5,.30,.34,15.5,'steel',c)
    for z in(5.2,9.4,13.6):s.box(0,0,z,6.4 if z>13 else 3.8,.22,.26,'steel',c)
    for p,q in(((-1.9,5.3),(1.9,9.4)),((1.9,5.3),(-1.9,9.4))):g.beam(g.get('lm',s.k,'steel'),[*s.w(p[0],0),s.z+p[1]],[*s.w(q[0],0),s.z+q[1]],.10,.10,c)
    for x_ in(-3.,0,3.):s.box(x_,0,12.7,.12,.12,.9,'plain',(.35,.16,.10))
    x=At(g,-4.24,9.3);y0=math.atan2(x.t[1],x.t[0]);k=x.k;tw=g.get('lw',k,'flats')
    def tower(brg,dist,w,d,fl,col,mt='flats'):
        a=y0-math.radians(brg);p=x.p+np.array([math.cos(a),math.sin(a)])*dist;z=float(g.samp(g.ter,*p));s_=LM.Site(g,-4.24,9.3);s_.o=p;s_.z=z;s_.k=k;h=fl*3.1;s_.wall(-w/2,w/2,-d/2,d/2,-1,h,mt,col) if mt!='bare' else [s_.box(0,0,3.1*q,w,d,.35,col=col) for q in range(fl+1)]+[s_.box(u,v_,0,.8,.8,h,col=col) for u in np.linspace(-w/2+.6,w/2-.6,7) for v_ in(-d/2+.6,d/2-.6)]
        s_.box(0,0,h,w*.4,d*.4,3.,col=col);return s_,h
    for b,q,w,d,fl,c in((-52,790,26,18,19,(.70,.72,.76)),(-49.4,770,24,18,20,(.74,.75,.78)),(-46.8,800,28,18,18,(.70,.72,.76)),(-44.2,780,22,18,19,(.76,.77,.79)),(-41.8,810,26,18,17,(.72,.73,.77))):tower(b,q,w,d,fl,c)
    s,h=tower(-37,985,74,24,11,(.60,.59,.57),'bare');s.box(10,0,0,1.6,1.6,h+17,'steel',(.72,.55,.20));s.box(22,0,h+15.5,56,1.2,1.4,'steel',(.72,.55,.20))
