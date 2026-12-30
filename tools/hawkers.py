"""Street vendors under the flyovers: handcarts with fruit and vegetables, goods spread on a tarpaulin, snack stands, parasols.
models.py calls build(globals()) for the shapes, junctions.py calls place() to set them up.  The customers stand on the +y side."""
import math,numpy as np
KINDS=['thela0','thela1','mat0','mat1','chana']
class Mesh:   # faces with a colour each, all one material
    def __init__(s,seed):s.V=[];s.F=[];s.C=[];s.r=np.random.default_rng(seed)
    def add(s,v,f,c):n=len(s.V);s.V+=[tuple(map(float,p)) for p in v];s.F+=[tuple(n+i for i in q) for q in f];s.C+=[tuple(c)]*len(f)
    def box(s,x,y,z,a,b,c,col,rot=0.):
        k,q=math.cos(rot),math.sin(rot);P=[(x+u*a/2*k-w*b/2*q,y+u*a/2*q+w*b/2*k,z+t*c) for t in(0,1) for u,w in((-1,-1),(1,-1),(1,1),(-1,1))];s.add(P,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],col)
    def rod(s,a,b,r,col,n=5):
        a,b=np.array(a,float),np.array(b,float);d=b-a;d/=np.linalg.norm(d);u=np.cross(d,(0,0,1) if abs(d[2])<.9 else (1,0,0));u/=np.linalg.norm(u);w=np.cross(d,u);R=[p+r*(math.cos(t)*u+math.sin(t)*w) for p in(a,b) for t in np.arange(n)*math.tau/n];s.add(R,[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],col)
    def ring(s,x,y,z,R,r,col,n=14):   # a wheel standing along y, with a hub and spokes
        for k0,k1,h0,h1 in((1.,1.,-r,r),(1.,.86,r,r),(.86,1.,-r,-r)):
            P=[(x+h,y+math.cos(t)*R*k,z+math.sin(t)*R*k) for k,h in((k0,h0),(k1,h1)) for t in np.arange(n)*math.tau/n];s.add(P+P,[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[(2*n+n+i,2*n+n+(i+1)%n,2*n+(i+1)%n,2*n+i) for i in range(n)],col)
        for t in np.arange(6)*math.pi/6:s.rod((x,y-math.cos(t)*R*.9,z-math.sin(t)*R*.9),(x,y+math.cos(t)*R*.9,z+math.sin(t)*R*.9),.006,(.45,.46,.47),3)
    def ball(s,x,y,z,r,col,sq=1.):
        t=(1+5**.5)/2;P=np.array([(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)])/math.hypot(1,t)*r*(1,1,sq)+(x,y,z)
        s.add(P,[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)],col)
    def heap(s,x,y,z,R,h,col,q,var=.12,sq=1.):   # a pile: a rough mound with some whole pieces on it
        n=11;P=[(x,y,z+h)];F=[]
        for i,k in enumerate((.40,.75,1.)):P+=[(x+math.cos(t)*R*k*s.r.uniform(.92,1.08),y+math.sin(t)*R*k*s.r.uniform(.92,1.08),z+h*(1-k**1.7)*s.r.uniform(.9,1.1)) for t in np.arange(n)*math.tau/n]
        F=[(0,1+i,1+(i+1)%n) for i in range(n)]+[(1+a*n+i,1+(a+1)*n+i,1+(a+1)*n+(i+1)%n,1+a*n+(i+1)%n) for a in(0,1) for i in range(n)]
        for f in F:s.add([P[i] for i in f],[tuple(range(len(f)))],np.clip(np.array(col)*s.r.uniform(.62,.9),0,1))
        for i in range(13):
            k=s.r.random()**.6*.92;t=i*2.4;s.ball(x+math.cos(t)*R*k,y+math.sin(t)*R*k,z+h*(1-k**1.7)+q*.35,q,np.clip(np.array(col)*s.r.uniform(1-var,1+var,3),0,1),sq)
def build(M):
    bpy=M['bpy'];SC=M['SC'];mat=M['mat']
    def out(name,m):
        me=bpy.data.meshes.new(name);me.from_pydata(m.V,[],m.F);me.materials.append(mat('plain'));c=me.color_attributes.new('Col','BYTE_COLOR','CORNER')
        for p,q in zip(me.polygons,m.C):
            for l in p.loop_indices:c.data[l].color_srgb=(*q,1)
        me.validate();SC.objects.link(bpy.data.objects.new(name,me))
    W=(.46,.33,.20);W2=(.36,.25,.15);IR=(.22,.23,.25);T=(.10,.30,.62)
    def parasol(m,x,y,z,R=1.35,h=2.35,cs=((.80,.12,.10),(.93,.88,.80),(.10,.36,.62),(.95,.70,.10))):
        m.rod((x,y,z),(x,y,h),.022,IR);n=8;P=[(x+math.cos(t)*R,y+math.sin(t)*R,h-.42) for t in np.arange(n)*math.tau/n]
        for i in range(n):a,b=P[i],P[(i+1)%n];m.add([(x,y,h),a,b,((a[0]+b[0])/2,(a[1]+b[1])/2,h-.50),(x,y,h-.03)],[(0,1,2),(1,3,2),(4,2,1)],cs[i%len(cs)])
    def cart(m,piles,cs):   # the wooden handcart on four bicycle wheels
        m.box(0,0,.72,1.95,1.10,.05,W)
        for y in(-.55,.55):m.box(0,y,.74,1.95,.04,.09,W2)
        for x in(-.97,.97):m.box(x,0,.74,.04,1.10,.09,W2)
        for x in(-.62,.62):
            m.box(x,0,.60,.07,1.10,.12,W2);m.rod((x,-.5,.33),(x,.5,.33),.02,IR)
        for x in(-.66,.66):
            for y in(-.52,.52):
                q=Mesh(1);q.ring(0,0,0,.33,.02,(.07,.07,.08));m.add([(v[1]+x,v[0]+y,v[2]+.33) for v in q.V],q.F,(.07,.07,.08));m.rod((x,y,.33),(x,y*.92,.62),.018,IR)
        m.rod((-.97,-.42,.80),(-1.42,-.42,.92),.022,W2);m.rod((-.97,.42,.80),(-1.42,.42,.92),.022,W2);m.rod((-1.42,-.5,.92),(-1.42,.5,.92),.022,W2)
        for (x,y,R,h,c,q,sq) in piles:m.heap(x,y,.77,R,h,c,q,.12,sq)
        m.box(.80,-.34,.77,.22,.22,.16,(.72,.73,.74));m.box(.80,-.34,.93,.30,.30,.015,(.80,.81,.82));parasol(m,-.15,-.50,.74,1.45,2.5,cs)   # scales
    m=Mesh(2);cart(m,[(-.66,.24,.24,.20,(.93,.46,.08),.046,1.),(-.12,.26,.25,.21,(.72,.10,.08),.044,1.),(.42,.26,.24,.17,(.55,.62,.20),.046,1.),(-.64,-.26,.25,.14,(.90,.74,.14),.05,.6),(-.08,-.26,.24,.15,(.24,.09,.18),.028,1.),(.42,-.24,.20,.20,(.88,.62,.20),.075,1.25)],((.80,.12,.10),(.93,.88,.80)));out('thela0',m)
    m=Mesh(3);cart(m,[(-.66,.24,.25,.18,(.78,.14,.09),.040,.9),(-.10,.27,.25,.17,(.62,.48,.30),.042,.9),(.44,.25,.25,.16,(.30,.10,.28),.050,1.2),(-.64,-.26,.26,.20,(.16,.42,.12),.060,.8),(-.06,-.26,.26,.16,(.20,.50,.16),.034,1.),(.42,-.26,.22,.18,(.86,.85,.78),.070,1.)],((.10,.36,.62),(.95,.70,.10)));out('thela1',m)
    m=Mesh(4);m.box(0,0,.0,2.5,1.7,.018,T);m.box(0,0,.002,2.42,1.62,.02,(.14,.36,.70))   # vegetables on a tarpaulin
    for i,(x,y,R,h,c,q,sq) in enumerate(((-.90,.42,.26,.18,(.78,.14,.09),.040,.9),(-.30,.44,.27,.15,(.62,.48,.30),.042,.9),(.32,.44,.26,.16,(.55,.12,.20),.036,1.),(.92,.42,.24,.16,(.86,.85,.78),.075,1.),(-.90,-.18,.25,.20,(.16,.42,.12),.062,.8),(-.28,-.18,.26,.12,(.20,.50,.16),.032,1.),(.34,-.18,.25,.15,(.90,.50,.12),.034,1.6))):m.heap(x,y,.02,R,h,c,q,.12,sq)
    for x in(.92,):m.box(x,-.20,.02,.42,.42,.26,(.60,.46,.26));m.heap(x,-.20,.28,.20,.10,(.42,.60,.18),.035)
    m.box(-.2,-.98,.0,.36,.30,.24,(.70,.12,.10));parasol(m,.3,-.78,0,1.4,2.1);out('mat0',m)
    m=Mesh(5);m.box(0,0,.0,2.7,1.6,.02,(.86,.84,.78))   # clothes and bags: a sheet with stacks, and a rail behind
    for i in range(17):x,y=-1.15+.29*(i%9),.45-.42*(i//9);m.box(x,y,.02,.24,.32,m.r.uniform(.05,.22),((.75,.12,.18),(.12,.25,.55),(.93,.90,.84),(.14,.42,.30),(.92,.66,.12),(.40,.14,.42),(.12,.12,.14))[m.r.integers(7)],m.r.uniform(-.12,.12))
    for x in(-1.25,1.25):m.rod((x,-.72,0),(x,-.72,1.75),.02,IR)
    m.rod((-1.25,-.72,1.72),(1.25,-.72,1.72),.016,IR)
    for i in range(11):
        x=-1.1+i*.22;c=((.80,.14,.16),(.13,.30,.62),(.94,.92,.86),(.15,.45,.32),(.93,.62,.12),(.52,.16,.46))[i%6];h=m.r.uniform(.62,.95)
        for e in(-1,1):P=[(x-.09,-.72+e*.03,1.69),(x+.09,-.72+e*.03,1.69),(x+.12,-.72+e*.05,1.69-h),(x-.12,-.72+e*.05,1.69-h)];m.add(P,[(0,1,2,3) if e<0 else (3,2,1,0)],c)
    out('mat1',m)
    m=Mesh(6)   # snack stand: a broad basket on a cane stool, puffed rice, onions, tins, paper cones, a glass box
    for t in np.arange(6)*math.tau/6:m.rod((math.cos(t)*.36,math.sin(t)*.36,0),(-math.cos(t)*.30,-math.sin(t)*.30,.78),.014,W)
    n=16;P=[(math.cos(t)*R,math.sin(t)*R,z) for R,z in((.40,.76),(.58,.86),(.55,.86),(.40,.79)) for t in np.arange(n)*math.tau/n];m.add(P,[(a*n+i,a*n+(i+1)%n,(a+1)*n+(i+1)%n,(a+1)*n+i) for a in range(3) for i in range(n)],(.66,.50,.28));m.add([(math.cos(t)*.42,math.sin(t)*.42,.80) for t in np.arange(n)*math.tau/n],[tuple(range(n))],(.60,.45,.25))
    m.heap(-.12,.14,.80,.24,.16,(.93,.88,.74),.022,.05);m.heap(.22,.10,.80,.11,.09,(.74,.28,.36),.03);m.heap(.20,-.16,.80,.10,.08,(.24,.50,.16),.028)
    for i in range(5):t=2.2+i*.42;m.rod((math.cos(t)*.36,math.sin(t)*.36,.80),(math.cos(t)*.36,math.sin(t)*.36,.98),.045,((.80,.14,.12),(.90,.70,.14),(.70,.72,.74),(.14,.40,.60),(.86,.86,.84))[i],7)
    m.box(-.02,-.30,.98,.44,.10,.02,W);m.box(-.02,-.30,.86,.40,.28,.12,(.80,.84,.86));parasol(m,.05,-.50,0,1.2,2.2,((.95,.70,.10),(.80,.12,.10)));out('chana',m)
def place(g,p,z,face,r,busy=True):   # one vendor at p, customers towards `face`
    k=int(g.KT.query(p)[1])//g.CH;a=math.atan2(face[1],face[0])-math.pi/2+r.normal(0,.10);f=np.array([math.cos(a+math.pi/2),math.sin(a+math.pi/2)]);t=np.array([f[1],-f[0]]);nm=KINDS[r.choice(5,p=(.26,.24,.2,.14,.16))];g.prop(nm,p,z+.01,a,r.uniform(.94,1.06),k=k)
    q=p-f*(1.0 if nm!='mat1' else 1.15)+t*r.uniform(-.4,.4);g.prop('ppl%d'%r.choice([0,1,2,3,3,2]),q,z,a+r.normal(0,.25),1.,k=k)
    for i in range(int(r.choice([0,1,1,2,2,3])) if busy else 0):q=p+f*r.uniform(1.15,1.6)+t*(r.uniform(-.9,.9)+(i-1)*.35);g.prop('ppl%d'%r.integers(6),q,z,a+math.pi+r.normal(0,.35),1.,k=k)
    return nm
