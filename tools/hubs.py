"""Khanapara and Jalukbari as the transit hubs they are: the veterinary college playground beside the highway, the small bus terminal
at the Khanapara roundabout, buses standing at the roadside with people waiting.  Outline of the field and the places of the stops
come from open map data, the look of the terminal from a newspaper photo."""
import math,numpy as np,shapely
from nh27 import K
FIELD=[(381717.1,2889635.8),(381690.8,2889543.2),(381687.2,2889510.9),(381685.8,2889489.3),(381684.8,2889469.2),(381705.5,2889356.2),(382040.0,2889426.8),(382046.6,2889566.5),(382042.1,2889567.0),(382033.0,2889567.9)]   # UTM 46N
CLEAR=[[(369.75,24),(376.45,24),(377.0,166),(370.9,292),(370.0,180)],[(379.75,-24),(382.9,-24),(382.9,-86),(379.75,-86)]]
OCH=(.86,.56,.16);WH=(.96,.96,.94);SHOP=(4,5,5,4,1,1,0)
def level(ter,col,gx,gy,O,H,sta):   # the playground is flat, some metres below the road
    X,Y=np.meshgrid(gx,gy);pg=shapely.Polygon(np.array(FIELD)-O);x0,y0,x1,y1=pg.bounds;m=(X>x0-60)&(X<x1+60)&(Y>y0-60)&(Y<y1+60);P=shapely.points(X[m],Y[m]);inn=pg.buffer(-14);d=shapely.distance(P,inn);c=np.array(pg.centroid.coords[0]);z=17.4-.006*((np.c_[X[m],Y[m]]-c)@np.array([-.2425,.970]))
    from scipy.ndimage import gaussian_filter
    f=lambda a,o:H.X[int(np.searchsorted(sta,a))]+H.L[int(np.searchsorted(sta,a))]*o   # the yard of the bus terminal is levelled too, and bare
    q=shapely.Polygon([f(*u) for u in((379.75,-19),(382.95,-19),(382.95,-88),(379.75,-88))]);e=np.clip(1-shapely.distance(shapely.points(X.ravel(),Y.ravel()),q).reshape(X.shape)/12,0,1);e=e*e*(3-2*e);ter[:]=ter*(1-e)+gaussian_filter(ter,20/(gx[1]-gx[0]))*e;col[:]=col*(1-e[...,None]*.92)+np.array([.56,.50,.41])*e[...,None]*.92
    t=np.clip(1-d/26,0,1);t=t*t*(3-2*t);ter[m]=ter[m]*(1-t)+z*t;r=np.random.default_rng(4);w=np.clip((18-d)/10,0,1)[:,None];n=r.normal(0,.05,(m.sum(),1));col[m]=np.clip(col[m]*(1-w)+(np.array([.45,.58,.24])*(1+n))*w,0,1)
def patch(g,s,x,y,a,b,mt,c,h=.05,rnd=True):   # worn ground, draped
    n=14;v=[]
    if rnd:
        t=np.linspace(0,math.tau,n+1)[:-1];q=[(x,y)]+[(x+math.cos(u)*a/2*(1+.18*math.sin(3*u+x)),y+math.sin(u)*b/2*(1+.15*math.cos(2*u+y))) for u in t];f=[[0,i+1,(i+1)%n+1] for i in range(n)]
    else:q=[(x-a/2,y-b/2),(x+a/2,y-b/2),(x+a/2,y+b/2),(x-a/2,y+b/2)];f=[[0,1,2],[0,2,3]]
    for u,w in q:p=s.w(u,w);v.append([*p,float(g.samp(g.ter,*p))+h])
    a_=np.cross(np.subtract(v[f[0][1]],v[f[0][0]]),np.subtract(v[f[0][2]],v[f[0][0]]))[2];f=f if a_>0 else [z[::-1] for z in f];g.get('sv',s.k,mt).add(v,f,np.array(v)[:,:2]/4,c)
def field(g,LM):
    H=g.H;r=np.random.default_rng(31);m=g.within([(369.95,376.5)]);e=g.SL+g.SW
    g.prof(H,'fc','steel',e+1.5,g.hz,g.WB,m,c=(.80,.80,.78));g.every(3.,m,e+1.58,g.hz,'wpost')   # guard rail, green netting behind it
    zt=lambda o:g.g1(g.samp(g.ter,*(H.X+H.L*o[:,None]).T),1.);o=e+3.2;z=zt(o);g.rib(H,'fw','net',o,z-.2,o,z+1.35,m,(0,1),3.,(.35,1.,.62))
    for i in np.flatnonzero(m)[::1]:
        p=H.X[i]+H.L[i]*o[i];g.boxm(g.get('fw',i//g.CH,'plain'),[*p,z[i]+.6],(.06,.06,1.7),g.yawT[i],(.10,.36,.24))
    for q in np.arange(370.02,376.4,.15):   # the tall trees along the fence
        i=int(np.searchsorted(g.sta,q+r.normal(0,.02)));p=H.X[i]+H.L[i]*(e[i]+r.uniform(4.6,8.5));g.prop('tree%d'%r.choice([0,4,0,4,0]),p,g.samp(g.ter,*p)-.2,r.uniform(0,6.3),r.uniform(1.3,1.75),k=i//g.CH)
    s=LM.Site(g,372.9,130.);G=lambda x,y:float(g.samp(g.ter,*s.w(x,y)))   # x along the road, y away from it, middle of the ground
    for x,y,a,b in((-62,-20,16,9),(62,-20,16,9),(0,-22,30,18),(-10,48,34,16),(40,60,20,12),(-70,40,18,24),(80,35,26,14),(20,-62,40,9),(-60,-66,30,8),(95,-50,18,14)):patch(g,s,x,y,a,b,'path',(.86,.93,.94))
    for x in(-62,62):   # football goals
        c=1 if x>0 else -1
        for y in(-23.7,-16.3):q=LM.copy_site(s,x,y);q.box(0,0,-.2,.12,.12,2.64,'plain',WH)
        q=LM.copy_site(s,x,-20);q.box(0,0,2.38,.12,7.5,.12,'plain',WH);[q.box(c*.9,y,-.1,1.9,.06,.06,'plain',WH) for y in(-3.7,3.7)]
    patch(g,s,8,46,3.2,22,'path',(1.,.95,.84),.075,False)   # cricket
    for e_ in(-1,1):
        q=LM.copy_site(s,8,46+e_*10)
        for u in(-.12,0,.12):q.box(u,0,-.1,.04,.04,.82,'plain',(.86,.74,.52))
    q=LM.copy_site(s,-118,30);q.box(0,0,-.6,9,18,1.4,col=(.80,.78,.72));[q.box(x,y,.8,.25,.25,4.4,'plain',(.60,.62,.64)) for x in(-4,4) for y in(-8.5,0,8.5)];LM.vault(q,-5,5,-9.6,9.6,5.1,1.2,'tin',(.36,.52,.70),8);q.box(-4.4,0,.8,.2,17,3.6,col=(.90,.88,.80))   # stage under a tin roof
    for x,y in((-100,-68),(110,-70),(118,60)):p=s.w(x,y);g.prop('mast',p,G(x,y)-.1,0.,.85,k=s.k)
    for x,y in((-92,-40),(-96,70),(112,10),(70,84),(20,92),(-50,110)):p=s.w(x,y);g.prop('tree0',p,G(x,y)-.1,r.uniform(0,6),r.uniform(1.2,1.6),k=s.k)
    ring=np.array(FIELD)-g.O
    for (a,b) in zip(ring[:5],ring[1:6]):wallrun(g,LM,s,a,b,1.5,(.84,.80,.70))
    for (a,b) in zip(ring[6:9],ring[7:10]):wallrun(g,LM,s,a,b,1.5,(.84,.80,.70))
    for x,y,n in((-58,-24,5),(4,-10,6),(12,40,5),(4,56,3),(-6,64,3),(30,44,2),(-110,18,6),(60,-32,3),(-20,20,3),(-30,-66,4),(50,-64,4)):   # games going on
        for i in range(n):p=s.w(x+r.normal(0,5),y+r.normal(0,5));g.prop('ppl%d'%r.integers(6),p,g.samp(g.ter,*p)+.02,r.uniform(0,6.3),1.,k=s.k)
def wallrun(g,LM,s,a,b,h,c):
    l=float(np.linalg.norm(b-a));n=max(1,int(l/8));y=math.atan2(*(b-a)[::-1]);zz=lambda p:float(g.samp(g.ter,*p))
    for i in range(n):p,q=a+(b-a)*i/n,a+(b-a)*(i+1)/n;z0,z1=min(zz(p),zz(q))-.4,max(zz(p),zz(q))+h;g.boxm(g.get('lw',s.k,'slab'),[*(p+q)/2,(z0+z1)/2],(l/n+.03,.22,z1-z0),y,c);g.boxm(g.get('lw',s.k,'slab'),[*p,(z0+z1)/2+.1],(.36,.36,z1-z0),y,c)
def crowd(g,s,x0,x1,y0,y1,n,r,k=None):
    for i in range(n):p=s.w(r.uniform(x0,x1),r.uniform(y0,y1));g.prop('ppl%d'%r.integers(6),p,g.samp(g.ter,*p)+.05,r.uniform(0,6.3),1.,k=s.k)
def terminal(g,LM):   # white with ochre panels, a giant ochre canopy at its end
    s=LM.Site(g,381.25,-60.);r=np.random.default_rng(12);LM.pave(g,379.95,382.75,-27.5,-84,'side',.05,(1.,.97,.92));s.z=float(g.samp(g.ter,*s.w(8,6)))+.1;s.mt='plaster'
    s.wall(-2,36,2,16,-1.5,11.4,'office',WH);s.box(17,9,11.4,38.8,14.8,.5,col=OCH);s.box(-.4,8,-1,2.4,13,13.4,col=WH)
    for z,h in((.6,1.9),(4.1,1.9),(7.7,3.2)):s.box(20,1.6,z,26,.9,h,col=OCH);s.box(20,16.4,z,26,.9,h,col=OCH);s.box(36.4,9,z,.9,10,h,col=OCH)
    s.box(3.2,1.7,-1,2.2,.7,13,'plain',(.17,.19,.21));s.box(17,2,11.9,36,.3,.9,col=WH)
    for x in np.arange(8,33,1.6):s.box(x,1.35,8.2,.35,.5,2.4,col=WH)
    # canopy
    s.box(-12,5,9.0,20,20,.5,col=(.90,.90,.88))
    for y in(-5.2,15.2):s.box(-12,y,8.6,21,.8,2.5,col=OCH)
    for x in(-22.2,-1.8):s.box(x,5,8.6,.8,21,2.5,col=OCH)
    for x,y in((-20.4,-3.6),(-20.4,13.6),(-3.4,-3.6),(-3.4,13.6)):
        for e in(-1,1):s.box(x+e*1.3,y,-1,.9,1.7,9.8,col=OCH)
        for z in(2.4,4.9,7.2):s.box(x,y,z,2.4,1.5,.55,col=OCH)
        s.box(x,y,-1,4.2,2.4,1.9,col=(.70,.69,.66))
    import places
    places.label(s,'isbtk',-12,-5.65,8.95,16.);places.label(s,'isbtk',-22.65,5,8.95,15.,'west');places.label(s,'isbtk',36.95,9,9.2,9.,'east')
    for x,y,a,k,c in((-16,2,0,8,None),(-8,3,0,11,1),(-30,-6,0,11,1),(-35,-5,.05,11,1),(-40,-7,0,11,0),(-47,-4,0,8,None),(-52,-5,0,8,None),(12,-9,math.pi/2,11,0),(28,-9.5,math.pi/2,8,None),(-44,16,0,8,None),(-30,17,0,8,None),(44,-6,0,4,None),(47,-6,0,5,None),(50,-5,0,4,None)):s.park(x,y,a,k,c)
    crowd(g,s,-24,2,-10,-5,14,r);crowd(g,s,-20,-4,-2,12,12,r);crowd(g,s,-38,-26,2,10,6,r)
    for x in(-26,8,22):p=s.w(x,-15);g.prop('stall',p,g.samp(g.ter,*p)+.05,s.yaw,k=s.k)
def shelter(g,LM,a,o):   # steel bus shelter with a bench
    s=LM.Site(g,a,o);s.z=float(np.interp(a,g.sta,g.hz))-.05;c=(.55,.58,.60)
    for x in(-3.6,0,3.6):s.box(x,1.1,0,.1,.1,2.7,'plain',c)
    s.box(0,.5,2.6,8.,2.4,.12,'plain',(.16,.40,.62));s.box(0,1.15,.5,7.4,.05,1.7,'plain',(.70,.76,.80));s.box(0,.7,.42,6.6,.45,.07,'plain',(.45,.47,.48));s.box(0,-.68,2.5,8.,.06,.42,'plain',(.92,.92,.90))
def stops(g,LM):
    r=np.random.default_rng(8);H=g.H
    def bay(a,b,sd,kinds,road='sv',shel=True,ppl=10):   # a row of buses at the edge of the service road (or of the highway)
        q=a;S=g.SO[sd]
        while q<b:
            k,c=kinds[r.integers(len(kinds))];L_=(10.6 if k==8 else 9.6 if k==11 else 5.2 if k==3 else 3.2);i=int(np.searchsorted(g.sta,q+L_/100));o=(S[i]+g.SW+.55+r.uniform(0,.35)) if road=='sv' else (g.ED[sd][i]+(1.5 if road=='mouth' else -1.45)+r.uniform(-.1,.2));z=(g.hz[i]-.02) if road!='hw' else g.dz[sd][i]
            if road=='hw' or not g.JN.gap[sd][i]:g.park(H.X[i]+H.L[i]*sd*o,z,g.yawT[i]+(math.pi if (sd<0) else 0)+r.normal(0,.03),k,c)
            q+=(L_+r.uniform(1.2,4.5))/50
        m=(a+b)/2;o0=(S[int(np.searchsorted(g.sta,m))]+g.SW+3.3)
        if shel:shelter(g,LM,m,sd*(o0+1.2))
        for j in range(ppl):
            i=int(np.searchsorted(g.sta,r.uniform(a,b)));p=H.X[i]+H.L[i]*sd*(S[i]+g.SW+2.6+r.uniform(0,2.))+H.T[i]*r.uniform(-2,2);g.prop('ppl%d'%r.integers(6),p,g.hz[i]-.08,r.uniform(0,6.3),1.,k=i//g.CH)
    IC=[(8,None)]*3;CB=[(11,0),(11,0),(11,1)];MX=IC+CB+[(3,None),(4,None)]
    # Jalukbari: beside and below the flyover, and where the highway comes back to the ground
    for a,b,sd,ks in((3.4,5.3,1,CB+[(8,None)]),(5.2,6.7,-1,MX),(8.7,10.2,1,CB),(9.0,10.8,-1,IC+[(3,None)]),(14.0,14.9,1,MX),(16.6,17.6,1,CB+[(8,None)]),(16.8,17.6,-1,MX)):bay(a,b,sd,ks,ppl=12)
    # Khanapara: before the junction, at the roundabout, and where the long distance buses for the east stop
    for a,b,sd,ks in((367.9,369.1,1,MX),(366.6,368.2,-1,CB+[(8,None),(3,None)]),(377.6,379.4,1,IC+[(3,None)]),(378.0,379.4,-1,MX),(382.4,383.6,1,CB+[(8,None)]),(382.5,383.8,-1,IC)):bay(a,b,sd,ks,ppl=13)
def build(g,LM):field(g,LM);terminal(g,LM);stops(g,LM)
