"""Amingaon, the first kilometre (stations -75 to -50), photo by photo: the one-way flyover of the way back with its slip roads, the
junction below it, the lakeside park, stalls, pylons, the railway beside the climb to the old bridge.  Positions are (station, metres
left of the middle).  The decks themselves are in nh27.py; no imagery is kept, lettering is left out."""
import math,numpy as np
from approach import At,park,folk,trees,strip_
CLEAR=[strip_(-74.5,-71.2,-13,-26),strip_(-72.5,-62.3,-9,-27),strip_(-67.6,-64.9,-20,-46),strip_(-65.3,-62.9,-26,-62),strip_(-66.1,-64.6,-56,-84),strip_(-74.3,-69.9,12,23),strip_(-70.4,-67.2,12,66),strip_(-62.7,-61.4,14,27),strip_(-61.3,-58.6,13,19),strip_(-62.4,-61.4,-14,-32),strip_(-53.6,-52.3,9,44)]   # own planting or buildings
NOBUILD=[strip_(-74.5,-61.,-10,-27),strip_(-68.2,-64.6,-20,-88),strip_(-65.4,-62.6,-20,-66),strip_(-75.5,-69.9,10,25),strip_(-70.6,-66.8,10,74),strip_(-66.8,-46.5,10,42)]
S1=[(-60.9,-9.),(-61.4,-11.6),(-61.9,-14.4),(-62.4,-16.6),(-63.1,-17.9),(-63.9,-18.7),(-65.3,-19.6)]                    # slip road towards the junction, driven north
S2=[(-72.2,-6.),(-71.7,-9.2),(-71.2,-12.2),(-70.8,-15.2),(-70.3,-17.9),(-69.6,-20.4),(-69.,-21.5),(-67.8,-22.),(-67.,-21.4)]   # and back onto the highway behind the flyover
LEGS=[[(-66.40,-16),(-66.38,-24),(-66.33,-35)],[(-67.0,-18),(-66.96,-27),(-66.87,-35)],[(-65.45,-18),(-65.62,-28),(-65.77,-35)]]
DUST=(.92,.95,1.);OLIVE=(.23,.25,.20);GREEN=(.07,.30,.17);WOOD=(.66,.54,.39)
def ground(g):
    H,sta=g.H,g.sta;hz,ER=g.hz,g.ED[-1];n=H.n
    for S in(S1,S2):
        c=g.g1(np.interp(sta,*np.array(S).T),3);lo,hi=S[0][0],S[-1][0];flip=lo>hi
        if flip:lo,hi=hi,lo;c=g.g1(np.interp(sta,*np.array(S[::-1]).T),3)
        m=(sta>=lo-.05)&(sta<=hi+.05);w=np.clip((sta+62.6)/1.,0,1) if flip else 0*sta;z=hz*(1-w)+(g.dz[-1]-.012)*w-.006
        a=np.minimum(c+3.5,-ER+.25);b=c-3.5;g.rib(H,'sv','side',a,z,b,z,m&(b<a-.3),(.06,.94),12.,step=1)
        q=m&(a<-ER-.4)&(np.abs(sta+66.15)>.9);g.rib(H,'sv','path',-ER-.1,hz-.02,a,z-.005,q,(0,1),4.,DUST,1);q=m&(b<-ER-2.);g.rib(H,'sv','path',b,z-.005,b-3.4,hz-.05,q&(np.abs(sta+66.3)>1.05),(0,1),4.,DUST,1)
    m=(sta>-67.1)&(sta<-65.2);A=g.mi[1]+.1;C=[1*np.ones((n,1))*np.array(q) for q in((.97,.95,.90),(.80,.77,.72),(.97,.95,.90))]
    for (o1,o2),(c1,c2) in zip(((A,-ER*.5),(-ER*.5,-25.)),zip(C,C[1:])):g.rib(H,'sv','side',o1,hz-.008,o2*np.ones(n),hz-.008,m,(.1,.9),12.,(c1,c2),1)
    for L in LEGS:
        P=g.along(np.array([At(g,a,o).p for a,o in L]),3.,1);i,of,_=g.lat(P.X);z=hz[i]-.012-.065*np.clip((np.abs(of)-24)/9,0,1);g.rib(P,'sv','side',3.4,z,-3.4,z,None,(.06,.94),12.,step=1)
    # dust and stalls beside the road out of town: nothing paved beyond the edge line
    m=(sta<-69.8);g.rib(H,'sv','path',g.ED[1]+14.,hz-.10,g.ED[1]+7.9,hz-.004,m,(0,1),4.,DUST,2)
def stall(g,LM,a,o,l,d=2.2,h=2.85,roof=(.52,.46,.36),wall=WOOD,z=None,open_=True,r=None):   # poles, a sloping sheet or thatch roof, a counter and goods
    x=At(g,a,o);s=LM.Site(g,a,o,z=x.ground() if z is None else z);b=lambda *q,**k:s.box(*q,**k)
    for u in np.linspace(-l/2,l/2,max(2,int(l/2.6)+1)):b(u,0,-1.2,.10,.10,h+1.2,'plain',(.40,.33,.24));b(u,d,-1.2,.10,.10,h+.7,'plain',(.40,.33,.24))
    b(0,d,-1.0,l,.06,h+.5,'tin' if not open_ else 'plain',wall)
    for u in(-l/2,l/2):b(u,d/2+.2,-1.,.05,d-.4,h*.72+1.,'plain',wall)
    b(0,d*.5,-1.2,l,d,1.25,'plain',(.45,.40,.33));q=[(-l/2-.4,-.7,h-.02),(l/2+.4,-.7,h-.02),(l/2+.4,d+.3,h-.5),(-l/2-.4,d+.3,h-.5)];s.roof(q,'tin',((0,0),(l/2.4,0),(l/2.4,1),(0,1)),roof);s.roof([(x_,y,z_-.05) for x_,y,z_ in q],'plain',col=(.30,.27,.22),up=False)
    if open_:
        b(0,.45,.05,l*.86,.6,.82,'plain',(.50,.30,.20) if r is None or r.random()<.5 else (.18,.34,.46))
        if r is not None:
            for u in np.arange(-l*.4,l*.4,.42):
                b(u,.42,.87,.30,.40,r.uniform(.12,.42),'plain',[(.78,.20,.12),(.90,.62,.12),(.22,.42,.20),(.86,.84,.76),(.16,.30,.56)][r.integers(5)])
                for h_ in(1.25,1.7):
                    if r.random()<.75:b(u,d-.18,h_,.34,.16,.30,'plain',[(.82,.55,.12),(.70,.16,.14),(.88,.86,.80),(.20,.40,.55),(.30,.48,.22)][r.integers(5)])
                if r.random()<.6:b(u,-.28,h-.95,.16,.05,.75,'plain',[(.88,.66,.14),(.76,.20,.14),(.24,.48,.24),(.85,.85,.82)][r.integers(4)])   # strings of small packets
def hframe(g,LM,a,o,w,d,h,bars=True,turn=0.):   # four steel posts with cross arms and lattice bracing
    s=LM.Site(g,a,o,turn);c=(.47,.49,.48);bm=lambda p,q,t:g.beam(g.get('lm',s.k,'steel'),[*s.w(p[0],p[1]),s.z+p[2]],[*s.w(q[0],q[1]),s.z+q[2]],t,t,c)
    for x in(-w/2,w/2):
        for y in(0,d):s.box(x,y,-.5,.24,.24,h+.5,'steel',c)
        for z in np.arange(1.6,h-1.5,2.2):
            bm((x,0,z),(x,d,z),.09)
            if bars:bm((x,0,z),(x,d,z+2.2),.07);bm((x,d,z),(x,0,z+2.2),.07)
    for y in(0,d):
        for z in(h-2.4,h-.3):s.box(0,y,z,w+2.6,.16,.20,'steel',c)
        if bars:
            for z in np.arange(1.6,h-3.5,2.2):bm((-w/2,y,z),(w/2,y,z+2.2),.07);bm((w/2,y,z),(-w/2,y,z+2.2),.07)
        for x in(-w/2-1.,-w/4,w/4,w/2+1.):s.box(x,y,h-1.,.11,.11,.7,'plain',(.36,.18,.12))
    return s
def poles(g,L,off=0.):   # posts with cross arms, wires strung from one to the next
    q=[]
    for a,o in L:x=At(g,a,o);z=x.ground()-.25;g.prop('pole',x.p,z,x.yaw,k=x.k);q.append((x.p[0],z,-x.p[1],x.k))
    g.POLES.setdefault('am%d'%len(g.POLES),[]).extend(q)
def build(g,LM):
    import hawkers;r=np.random.default_rng(1131);ground(g);ed=lambda sd,a:float(np.interp(a,g.sta,g.ED[sd]));on=lambda a,o,n,t=0.,s=1.,dz=0.,sy=None:(lambda x:g.prop(n,x.p,x.ground()+dz,x.yaw+t if t is not None else r.uniform(0,6.3),s,sy,k=x.k))(At(g,a,o))
    # ---------- before the flyover, left: timber stalls, tarpaulins, electric rickshaws
    e=ed(1,-73.)
    for a,o,l,rf in((-73.95,e+5.6,6.,(.50,.44,.34)),(-73.5,e+5.2,8.,(.46,.41,.33)),(-72.32,e+3.6,9.,(.56,.48,.36)),(-72.12,e+3.2,6.,(.50,.44,.34)),(-71.98,e+2.6,4.2,(.80,.80,.78)),(-71.36,e+5.,4.6,(.17,.36,.62)),(-71.22,e+4.6,5.,(.70,.70,.68)),(-70.98,e+5.6,6.,(.50,.46,.38)),(-70.72,e+4.6,5.,(.16,.34,.60)),(-70.28,e+4.4,7.,(.44,.40,.34)),(-70.05,e+4.6,4.,(.62,.62,.60))):stall(g,LM,a,o,l,roof=rf,r=r)
    stall(g,LM,-71.86,e+3.2,3.4,2.4,2.6,(.70,.72,.70),(.20,.52,.32),open_=False)
    for a in(-73.05,-72.86,-71.12,-70.62):x=At(g,a,e+3.4+r.uniform(0,.6));hawkers.place(g,x.p,x.ground(),-x.l,r)
    for a,k,o in((-74.25,2,3.4),(-72.66,3,2.6),(-71.52,0,2.2),(-71.18,5,1.3),(-70.80,12,1.5),(-70.45,10,1.2),(-70.52,5,3.2),(-70.18,5,1.6)):park(g,a,e+o,k,None,r.normal(0,.10),z=float(g.hz[At(g,a,0).i])+.01)
    for a in(-73.75,-73.5,-72.5,-71.95,-70.9,-70.3):park(g,a,e+2.6+r.uniform(-.6,.8),1,None,r.uniform(.3,1.4),z=float(g.hz[At(g,a,0).i])+.01)
    folk(g,r,-74.,-70.,e+1.,e+4.,34)
    for a,o in((-70.78,e+7.),(-70.62,e+6.6)):   # two boards with nothing on them
        s=LM.Site(g,a,o,math.pi/2.4)
        for u in(-2.,0,2.):s.box(u,.1,-.3,.09,.09,6.1,'steel',(.42,.43,.42))
        s.box(0,0,2.,4.6,.05,3.7,'plain',(.74,.76,.75))
    # right: green sheet hoarding, people waiting for a ride under parasols, big old trees
    H,sta=g.H,g.sta;q=-(ed(-1,-73.)+4.6);oo=np.interp(sta,[-76,-72.4,-71.4,-70.9,-70.3,-69.4,-68.6],[q,q,-17.4,-21.6,-24.3,-26.5,-26.8]);m=(sta>-75.4)&(sta<-68.6);cc=np.where(((sta*2.2).astype(int)%3==0)[:,None],np.array([[.34,.74,.52]]),np.array([[.26,.62,.42]]));z=g.hz-.3
    g.rib(H,'lw','tin',oo,z,oo,z+2.75,m,(0,1.1),2.4,(cc,cc),1);g.rib(H,'lw','tin',oo-.05,z+2.75,oo-.05,z,m,(0,1.1),2.4,(.42,.44,.42),1)
    for a in np.arange(-73.55,-72.3,.17):x=At(g,a,q+1.7+r.uniform(-.2,.3));hawkers.place(g,x.p,x.ground()+.02,x.l,r) if r.random()<.72 else None
    folk(g,r,-73.7,-72.2,q+1.2,q+4.4,40);x=At(g,-72.4,q+2.);z_=float(g.hz[x.i])
    for a,k,c in((-74.1,3,None),(-73.86,12,None),(-72.05,7,None),(-71.92,12,None)):park(g,a,q+3.4,k,c,r.normal(0,.05),z=z_+.01)
    for a,o,t,s in((-74.6,-23,6,1.35),(-74.1,-25,0,1.5),(-73.7,-23.5,4,1.45),(-73.3,-26,6,1.5),(-72.95,-24,0,1.4),(-72.6,-27,4,1.5),(-72.3,-24,3,1.6),(-71.9,-27,0,1.35),(-71.5,-26,5,1.5),(-71.2,-29,3,1.7),(-70.9,-30,5,1.4),(-70.5,-31,4,1.3),(-70.1,-31,5,1.35),(-69.7,-32,0,1.3),(-69.2,-33,3,1.5),(-68.7,-32,4,1.2)):on(a,o,'tree%d'%t,None,s,-.3)
    for a,o,t,s_ in((-73.1,-31,6,2.1),(-72.75,-36,4,2.2),(-72.2,-33,0,2.2),(-71.75,-31,4,2.),(-71.45,-38,0,2.),(-70.95,-37,3,2.1),(-70.4,-40,4,2.),(-69.9,-41,0,1.9),(-69.3,-42,6,1.8),(-68.8,-44,4,1.8),(-68.3,-41,0,1.8),(-73.0,22.5,0,1.9),(-72.5,24,4,2.),(-72.1,22,0,2.1),(-71.6,23,6,1.5),(-71.,24,0,1.7),(-70.7,22,6,1.45),(-70.35,24,4,1.5),(-70.05,22,6,1.3)):on(a,o,'tree%d'%t,None,s_,-.3)
    for a in np.arange(-71.,-68.6,.05):on(a,np.interp(a,sta,oo)-r.uniform(1.,4.),'shrub',None,r.uniform(1.4,2.8),-.2)
    s=LM.Site(g,-71.35,-34);s.wall(-6,6,0,9,-.5,7.2,'brick',(.80,.66,.60));s.box(0,4.5,7.2,12.6,9.6,.3,'tin',(.40,.26,.20))
    # poles and wires
    poles(g,[(a,e+4.2+.5*math.sin(a*5)) for a in np.arange(-78.6,-69.9,.78)]);poles(g,[(a,ed(1,a)+3.2+.6*math.sin(a*4)) for a in np.arange(-69.4,-61.4,.76)]);poles(g,[(a,e+7.6) for a in np.arange(-73.3,-69.6,.8)]);poles(g,[(a,-27.2) for a in np.arange(-64.9,-61.6,.8)]+[(a,-(ed(-1,a)+7.5)) for a in np.arange(-61.1,-58.4,.8)])
    # ---------- the lakeside park: brick pillars and railings, a dark pavilion with two wings, a tall flower on a stalk
    w=lambda a:25.5
    for j,a in enumerate(np.arange(-70.,-67.6,.085)):
        x=At(g,a,w(a));t=x.ground();g.boxm(g.get('lw',x.k,'brick'),[*x.p,t+.9],(.75,.75,2.2),x.yaw,(.95,.62,.42),.5);g.boxm(g.get('lm',x.k,'plain'),[*x.p,t+2.08],(.95,.95,.16),x.yaw,(.86,.62,.22) if j%2 else (.62,.22,.14))
        y=At(g,a+.0425,w(a));g.boxm(g.get('lw',y.k,'slab'),[*y.p,t+.15],(.22,3.5,.8),y.yaw,(.84,.80,.72))
        for h in(.8,1.2,1.6):g.boxm(g.get('lm',y.k,'steel'),[*y.p,t+h],(.05,3.5,.05),y.yaw,(.20,.20,.20))
    LM.pave(g,-69.9,-67.4,28,60,'path',.05,(.95,.88,.76))
    s=LM.Site(g,-69.05,44);s.wall(-8,8,0,8,-.4,4.2,'office',(.46,.45,.46))
    for a_,b_ in((-9,.4),(9,.4)):q=[(a_,-1.2,7.4),(b_,-1.2,4.),(b_,9.2,4.),(a_,9.2,7.4)];s.roof(q,'tin',((0,0),(3,0),(3,2),(0,2)),(.42,.42,.45));s.roof([(x_,y,z_-.06) for x_,y,z_ in q],'plain',col=(.30,.28,.27),up=False)
    for u in(-8.6,8.6):s.box(u,-.8,-.3,.3,.3,7.6,'plain',(.20,.20,.22));s.box(u,8.8,-.3,.3,.3,7.6,'plain',(.20,.20,.22))
    for u,c in((-14,(.70,.26,.18)),(13,(.24,.42,.56)),(18,(.86,.66,.22))):s.box(u,6,-.3,3.6,3.6,2.8,'plain',(.88,.85,.78));LM.cone(g.get('lm',s.k,'plain'),s.w(u,6),[(3.1,s.z+2.5),(.05,s.z+4.3)],c,4)
    s=LM.Site(g,-67.88,53.9);m_=g.get('lm',s.k,'plain');P=s.o;z0=float(s.z)-.4;LM.cone(m_,P,[(2.6,z0),(1.5,z0+1.),(.75,z0+4.5),(.55,z0+11),(.42,z0+17.5),(.5,z0+18.8)],(.66,.60,.52),12);LM.cone(m_,P,[(.4,z0+18.6),(2.4,z0+19.5),(2.6,z0+20.),(.1,z0+20.9)],(.70,.40,.34),12,.18)
    for t in np.arange(5)*math.tau/5:p=P+np.array([math.cos(t),math.sin(t)])*2.4;g.beam(m_,[*p,z0],[*(P+(p-P)*.18),z0+8.5+2*math.sin(t*2)],.24,.24,(.52,.50,.46))
    trees(g,r,-69.9,-67.7,8.,1.8,8.,[0,4,5],(.7,.95),1,.9);trees(g,r,-67.9,-62.7,3.6,2.4,17.,[0,4,0,6,3],(.75,1.15),1,1.);trees(g,r,-65.9,-63.2,8.,6.,24.,[0,6,4],(1.4,1.9),1,1.)
    for a in np.arange(-69.8,-62.3,.045):
        o=ed(1,a)+r.uniform(1.6,8.5)
        if not -67.<a<-66.7:on(a,o,'shrub',None,r.uniform(1.1,2.7),-.15)
    # across the water: hostel blocks and the floodlights of a stadium, seen from the deck
    for a,o,w_,d_,fl,c in((-65.75,222,26,16,12,(.84,.84,.84)),(-66.32,224,38,16,10,(.80,.81,.82)),(-67.3,232,54,16,6,(.82,.82,.82))):s=LM.Site(g,a,o);s.z=max(s.z,float(g.zl)+1.2);s.wall(-w_/2,w_/2,0,d_,-1,fl*3.2,'office',(.94,.95,.96));s.box(0,d_/2,fl*3.2,w_*.5,d_*.5,3.,col=c);s.box(0,d_/2,fl*3.2,w_+.6,d_+.6,.4,col=c)
    for a,o in((-65.9,277),(-67.6,330),(-64.2,372)):
        s=LM.Site(g,a,o);s.z=max(s.z,float(g.zl)+1);s.box(0,0,-1,1.,1.,47,'steel',(.60,.62,.64))
        for h in range(5):s.box(0,-.6,42+h*1.5,7.5,.5,1.1,'plain',(.80,.82,.84))
    # ---------- below the flyover: parked cars and carts between the wall and the slip roads, litter, a high mast
    for a,b in((-70.35,-67.25),(-65.05,-62.75)):
        t=a
        while t<b:
            k=int(r.choice([0,2,6,3,12,5,1,7,10]));l={1:1.1,5:3.,12:3.,10:3.,7:8.5}.get(k,4.8);e=max(ed(-1,t),ed(-1,t+l/50))+.25;o=-(e+1.5 if k!=7 else e+1.9);c=float(np.interp(t+l/100,g.sta,g.g1(np.interp(g.sta,*np.array(S2 if t<-66 else S1[::-1]).T),3)))+3.5
            if r.random()<.72 and -c-e>3.1:park(g,t+l/100,o,k,None,math.pi/2+r.normal(0,.2) if k==1 else r.normal(0,.07),z=float(g.hz[At(g,t,0).i])+.0)
            t+=(l+r.uniform(.5,3.5))/50
    for a,o,k,t in((-66.98,-2.4,5,1.4),(-66.98,-4.4,5,1.6),(-66.97,-6.3,12,1.5),(-66.96,-8.3,12,1.6),(-65.34,-2.6,4,1.5),(-65.33,-4.6,5,1.7),(-65.34,-7.0,1,1.2),(-65.34,-7.9,1,1.5),(-65.33,-8.8,1,1.3)):park(g,a,o,k,None,t+math.pi,z=float(g.hz[At(g,a,0).i]))
    for a,o,sg in((-67.03,-12.4,1),(-65.27,-12.2,-1),(-65.28,-14.6,-1),(-67.02,-14.8,1)):x=At(g,a,o);hawkers.place(g,x.p,float(g.hz[x.i]),x.t*sg,r)
    import junctions
    for q in range(52):
        a=r.choice([-67.1,-65.2])+r.normal(0,.16);o=-r.uniform(.5,15);x=At(g,a,o);junctions.litter(g,x.p,float(g.hz[x.i])+.012+.0012*(q%16),r)
    folk(g,r,-67.,-66.75,-14,-1,8,True);folk(g,r,-65.5,-65.3,-14,-1,8,True);on(-66.57,-25.7,'mast',0.,1.05,.1)
    # ---------- west of the junction: tall net, white pavilions of the burial ground, the institute with its roofed tower
    for t in np.arange(-65.05,-62.7,.1):
        x,y=At(g,t,-25.6),At(g,t+.1,-25.6);z=x.ground()-.2;g.boxm(g.get('lm',x.k,'steel'),[*x.p,z+3.2],(.11,.11,6.6),x.yaw,OLIVE)
        g.get('lm',x.k,'mesh').add([[*x.p,z+.2],[*y.p,z+.2],[*y.p,z+6.4],[*x.p,z+6.4]],[[0,1,2],[0,2,3]],[[0,0],[6,0],[6,7],[0,7]],(.30,.29,.24))
        for h in(3.3,6.4):g.beam(g.get('lm',x.k,'steel'),[*x.p,z+h],[*y.p,z+h],.05,.05,OLIVE)
    for a,o in((-64.35,-41.),(-63.72,-37.),(-63.3,-52.)):
        s=LM.Site(g,a,o);s.box(0,2,-.4,4.2,4.2,3.1,col=(.93,.94,.93));s.box(0,2,2.7,5.,5.,.2,col=(.90,.91,.90));LM.cone(g.get('lm',s.k,'plain'),s.w(0,2),[(3.4,s.z+2.9),(1.,s.z+4.1),(.7,s.z+4.2),(.05,s.z+4.9)],(.95,.95,.94),4)
        s.box(0,-.12,.0,1.,.06,2.,'plain',(.25,.27,.28))
    s=LM.Site(g,-63.95,-33.)
    for u in np.arange(-26,30,2.):s.box(u,0,-.3,.16,.16,1.5,col=(.93,.94,.93))
    for h in(.45,1.0):s.box(2,0,h,56,.1,.12,col=(.93,.94,.93))
    s.box(2,34,-.4,58,.2,2.2,col=(.90,.91,.90))
    s=LM.Site(g,-65.2,-64);cr=(.90,.86,.78);rf=(.60,.40,.30);s.wall(-8,30,2,15,-.5,9.8,'office',cr);LM.vault(s,-9,31,.8,16.2,9.8,2.6,'tin',rf,2);s.wall(-20,-8,0,12,-.5,10.4,'office',cr)
    for x_ in(-19.,-9.):
        for y in(1.,11.):s.box(x_,y,10.4,.9,.9,6.,col=(.93,.90,.84))
    s.box(-14,6,10.4,12.6,12.6,.4,col=cr);s.box(-14,6,13.6,11,11,.35,col=cr);LM.cone(g.get('lm',s.k,'tin'),s.w(-14,6),[(12.4,s.z+16.2),(3.,s.z+19.4),(.1,s.z+20.6)],rf,4);LM.cone(g.get('lm',s.k,'plain'),s.w(-14,6),[(.1,s.z+16.1),(12.3,s.z+16.15)],(.70,.62,.52),4)
    trees(g,r,-68.6,-67.35,3.2,17.5,42.,[0,4,3,6],(1.,1.6),-1,.9);trees(g,r,-65.9,-64.9,3.,15.,26.,[0,4,3],(.9,1.2),-1,1.);trees(g,r,-64.,-60.6,3.,58.,96.,[0,4,3,6],(1.4,2.),-1,.3);trees(g,r,-62.4,-60.9,4.,20.,44.,[0,4,3],(1.,1.5),-1,.8)
    for a,o in((-65.0,-30),(-64.7,-32.5),(-64.2,-30),(-63.4,-30.5),(-62.9,-29.),(-66.12,-30.5),(-66.6,-29.5)):on(a,o,'tree%d'%r.choice([0,4,5]),None,r.uniform(.7,.95),-.2);on(a+.05,o-2,'shrub',None,2.2,-.1)
    # ---------- the foot of the flyover: guard rail, pylons under creepers, a bus stop
    for a,o,w_,d_,h in((-62.42,18.5,3.2,2.4,13.5),(-62.24,19.2,2.8,2.4,13.),(-61.72,18.4,2.6,2.,14.)):hframe(g,LM,a,o,w_,d_,h)
    for q in range(30):on(-62.06+r.normal(0,.035),19.+r.normal(0,.8),'shrub',None,r.uniform(1.4,2.4),r.uniform(-.2,8.5),r.uniform(1.5,2.6))
    s=LM.Site(g,-62.06,19.);s.box(0,0,-.5,.3,.3,11,'steel',(.4,.42,.4))
    hframe(g,LM,-61.95,-(ed(-1,-62.)+7.),4.2,3.,12.5,False);hframe(g,LM,-61.78,-(ed(-1,-62.)+7.4),3.6,3.,12.,False);hframe(g,LM,-61.55,-(ed(-1,-62.)+7.),3.4,2.6,12.,False)
    e=ed(1,-62.);x=At(g,-63.12,ed(1,-63.12)-1.2);g.prop('barric',x.p,x.deck(),x.yaw+math.pi/2+.3,1.,k=x.k)
    for a,k,c in((-62.86,11,0),(-62.50,2,None),(-62.36,12,None),(-62.12,3,None),(-61.86,5,None),(-61.74,12,None)):park(g,a,e-1.4,k,c,r.normal(0,.05))
    for a,l,rf in((-61.28,5.,(.48,.42,.32)),(-61.12,4.,(.16,.34,.58)),(-60.92,6.,(.46,.40,.31)),(-60.74,4.4,(.62,.62,.60)),(-60.30,7.,(.48,.42,.32)),(-60.08,6.,(.44,.39,.31)),(-59.86,5.,(.66,.66,.64)),(-59.62,6.,(.46,.41,.33)),(-59.36,4.6,(.50,.44,.34)),(-59.14,4.,(.40,.36,.30))):x=At(g,a,ed(1,a)-1.15);stall(g,LM,a,ed(1,a)-1.15,l,1.7,2.75,rf,z=x.deck(),r=r)
    for a,k,t in((-61.44,1,.7),(-61.40,1,.5),(-60.50,5,.05),(-60.42,1,.6),(-59.98,1,.9),(-59.50,1,.4),(-58.86,5,.0),(-58.72,1,.7)):park(g,a,ed(1,a)-(1.2 if k!=1 else 2.7),k,None,t)
    folk(g,r,-61.5,-58.8,ed(1,-60)-3.2,ed(1,-60)-1.6,24);folk(g,r,-62.9,-62.,e-2.2,e-.4,12)
    for a in(-61.2,-60.6,-59.9):x=At(g,a,-(ed(-1,a)-.75));hawkers.place(g,x.p,x.deck(),x.l,r)
    # ---------- up the embankment: rain trees, whitewashed trunks between the roads, tippers, the railway on the left
    for a,o,t,s in((-60.98,19.5,6,1.5),(-60.55,20.5,4,1.4),(-59.7,19.,0,1.5),(-59.25,20,3,1.6),(-58.6,18.5,0,1.3),(-58.1,19,4,1.4),(-57.4,18,0,1.4),(-56.52,16.6,6,1.55),(-55.6,19,3,1.4),(-55.2,17.5,0,1.35),(-54.7,18,0,1.45),(-54.1,18.5,4,1.2),(-52.05,17.6,0,1.45),(-51.4,18.,6,1.35),(-50.1,17.5,5,1.2),(-49.4,17.,6,1.6),(-48.8,17.5,0,1.5)):on(a,max(o,ed(1,a)+3.2),'tree%d'%t,None,s,-.3)
    x=At(g,-56.62,ed(1,-56.62)+.4);stall(g,LM,-56.62,ed(1,-56.62)+1.2,4.,2.,2.7,(.72,.72,.70),z=x.deck(),r=r);x=At(g,-56.45,ed(1,-56.45)-.9);hawkers.place(g,x.p,x.deck(),-x.l,r)
    WH=(.92,.91,.87)
    for a in np.r_[np.arange(-59.2,-53.7,.17),np.arange(-52.2,-49.,.11)]:
        i=int(np.searchsorted(g.sta,a));a=a+r.normal(0,.02);lo,hi=-g.mi[-1][i],g.mi[1][i];v=a>-52.3;o=hi-r.uniform(1.6,2.6) if v else r.uniform(lo+1.4,hi-1.4);x=At(g,a,o)
        if r.random()<.12:continue
        z=(g.dz[1][i]-.25-max(hi-o-1.5,0)/g.RUN) if v else float(g.dz[1][i]+(g.dz[-1][i]-g.dz[1][i])*(hi-o)/max(hi-lo,.1))+.12;k=int(r.choice([5,5,5,4] if v else [0,4,5,0,3]));c=r.uniform(1.25,1.7) if v and k==5 else r.uniform(1.0,1.45)
        if v and a<-50.85:continue   # open gap between the two bridges: nothing to stand on
        g.prop('tree%d'%k,x.p,z-.15,r.uniform(0,6.3),c,k=x.k)
        LM.cone(g.get('lm',x.k,'plain'),x.p,[(.25*c,z-.3),(.215*c,z+1.35)],WH,8)
        if not v and r.random()<.5:g.prop('shrub',x.p+r.normal(0,.8,2),z,r.uniform(0,6.3),r.uniform(.8,1.6),k=x.k)
    trees(g,r,-61.,-53.2,4.2,2.6,14.,[0,4,3,5,6],(.95,1.5),-1,.9);trees(g,r,-61.6,-60.5,4.,6.,30.,[0,4,6],(1.1,1.7),1,1.);trees(g,r,-62.6,-46.9,2.6,2.2,9.,[3,3,0,4],(.55,.95),1,1.)
    for a,o in((-59.2,-1),(-57.9,-1),(-56.9,-1),(-55.4,-1),(-54.6,-1)):park(g,a,-(ed(-1,a)-1.3),int(r.choice([7,12,3,2])),None,r.normal(0,.04)) if r.random()<.7 else None
    m=(sta>-52.12)&(sta<-48.4);c=-(g.mi[-1]+g.W_[-1]/2);w=g.W_[-1]/2+.76;z=g.dz[-1]   # white side panels of the viaduct
    g.rib(H,'lm','plain',c+w,z-1.75,c+w,z+.03,m,(0,1),4.,(.80,.79,.74),1);g.rib(H,'lm','plain',c-w,z+.03,c-w,z-1.75,m,(0,1),4.,(.80,.79,.74),1)
    # the gap in the median, closed with barricades and cones
    for a,o,t in((-53.28,.6,.2),(-53.12,-1.4,-.3),(-52.42,1.,.15),(-52.5,-1.6,-.1)):x=At(g,a,o);g.prop('barric',x.p,g.zc[x.i]+.03,x.yaw+math.pi/2+t,1.,k=x.k)
    for a in(-53.0,-52.88,-52.76,-52.64):
        x=At(g,a,float(np.interp(a,g.sta,g.mi[1]))-.5);z=float(g.dz[1][x.i])+.01;m_=g.get('lm',x.k,'plain');g.boxm(m_,[*x.p,z+.03],(.42,.42,.06),x.yaw,(.80,.36,.10));LM.cone(m_,x.p,[(.17,z+.05),(.12,z+.32)],(.88,.40,.10),8);LM.cone(m_,x.p,[(.12,z+.32),(.085,z+.5)],(.92,.90,.86),8);LM.cone(m_,x.p,[(.085,z+.5),(.03,z+.78)],(.88,.40,.10),8)
    for a in(-53.5,-52.8):x=At(g,a,0.);g.prop('lamp',x.p,g.zc[x.i]+.1,x.yaw,k=x.k)
    # masts of the overhead line beside the tracks
    for X in g.P_['rails']:
        P=g.along(X,5,3);i,off,dd=g.lat(P.X);s=g.sta[i];last=-99
        for j in np.flatnonzero((s>-62)&(s<-46.9)&(off>12)&(off<130)):
            if P.s[j]-last<54:continue
            last=P.s[j];p=P.X[j]+P.L[j]*3.3*(1 if off[j]>0 else -1);y=math.atan2(P.T[j][1],P.T[j][0])-math.pi/2;q=np.where(1,0,0);zt=RAILZ(g,P,i,off,s)[j];m_=g.get('lm',P.sec[j],'steel');c=(.52,.56,.60);g.boxm(m_,[*p,zt+3.4],(.26,.26,8.),y,c);u=(P.X[j]-p)/3.3
            for h0,h1 in((5.6,6.6),(7.,6.6)):g.beam(m_,[*p,zt+h0],[*(p+u*2.9),zt+h1],.07,.07,c)
def RAILZ(g,P,i,off,s):   # the same profile as in landmarks.railways
    gz=g.g1(g.samp(g.ter,*P.X.T),4);br=(s>-47)&(s<-20)&(np.abs(off)<30)
    if br.sum()<=60:return gz+.35
    lo,hi=np.flatnonzero(br)[[0,-1]];top=g.dz[1][int(np.searchsorted(g.sta,-33))]-6.7;q=np.where(P.s<P.s[lo],P.s[lo]-P.s,np.where(P.s>P.s[hi],P.s-P.s[hi],0));return g.g1(np.maximum(top-np.maximum(q-np.where(s<-40,340,120),0)*.0075,gz+.6),6)
