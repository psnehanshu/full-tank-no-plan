"""The Purva Tirupati Sri Balaji temple beside the bus terminal: gateway, garden front, roadside shrine, two entrance towers, the halls
and shrines behind the compound wall.  Footprints come from open map data, shapes were read off photos on the temple trust's page.
The whole front is closed: the grounds can be looked at from the road but not driven into."""
import math,copy,numpy as np
W=(1.,1.,.985);GOLD=(.86,.66,.22);DARK=(.10,.09,.09);A0=182.   # everything is measured from this station: x towards Khanapara, y away from the highway
def sub(s,x,y,z=None):
    q=copy.copy(s);q.o=s.w(x,y);q.z=float(s.g.samp(s.g.ter,*q.o)) if z is None else z;return q
def tier(s,z,a,b,h,col=W,mt='carved',v=(0,1)):   # carved storey: a along x, b along y
    for p,q,l in(((-a/2,-b/2),(a/2,-b/2),a),((a/2,-b/2),(a/2,b/2),b),((a/2,b/2),(-a/2,b/2),a),((-a/2,b/2),(-a/2,-b/2),b)):
        n=max(1,round(l/.8))/4;s.quad([(*p,z),(*q,z),(*q,z+h),(*p,z+h)],mt,((0,v[0]),(n,v[0]),(n,v[1]),(0,v[1])),col)
    s.box(0,0,z+h-.12,a+.02,b+.02,.12,col=W)
def lids(s,z,a,b,h,rows=1):   # projecting eave with a slope, all round
    from places import quad2
    for f in range(rows):
        A,B=a/2,b/2;o=.55
        for p,q in(((-A,-B),(A,-B)),((A,-B),(A,B)),((A,B),(-A,B)),((-A,B),(-A,-B))):
            p2,q2=[(c[0]+math.copysign(o,c[0]),c[1]+math.copysign(o,c[1])) for c in(p,q)];s.quad([(*p2,z),(*q2,z),(*q,z+h),(*p,z+h)],'plaster',col=W);s.quad([(*p2,z-.14),(*q2,z-.14),(*q2,z),(*p2,z)],'plaster',col=W)
            s.quad([(*q2,z-.14),(*p2,z-.14),(*p,z-.02),(*q,z-.02)],'plaster',col=(.6,.6,.58))
def kalasam(LM,s,x,y,z,k=1.,col=DARK):LM.cone(s.g.get('lm',s.k,'plain'),s.w(x,y),[(.10*k,s.z+z),(.24*k,s.z+z+.16*k),(.09*k,s.z+z+.34*k),(.17*k,s.z+z+.48*k),(.05*k,s.z+z+.62*k),(.015*k,s.z+z+1.0*k)],col,8)
def horseshoe(s,x,y,z,w,h,face,d=.35):   # standing arch with a rim, seen from both sides; face 'x': looks along x
    n=9;a=np.linspace(-.25*math.pi,1.25*math.pi,n+4);P=[(math.cos(t)*w/2,h*.55+math.sin(t)*h*.45) for t in a];P=[(p,max(q,0)) for p,q in P];m=s.g.get(s.ob,s.k,'plaster');c=(0,h*.5)
    pt=lambda u,v,e:[*s.w(*((x+e,y+u) if face=='x' else (x+u,y+e))),s.z+z+v]
    for sg in(1,-1):
        for (u,v),(u2,v2) in zip(P,P[1:]):
            r=lambda q,e,k:pt(c[0]+(q[0]-c[0])*k,c[1]+(q[1]-c[1])*k,sg*e)
            for ka,kb,ea,eb,col in((1,.74,d,d,W),(.74,.68,d,d*.35,(.78,.78,.75)),(.68,0,d*.35,d*.35,(.86,.86,.83))):
                q=[r((u,v),ea,ka),r((u2,v2),ea,ka),r((u2,v2),eb,kb),r((u,v),eb,kb)];q=q if (sg>0)==(face=='x') else q[::-1];q=q[:3] if kb==0 and 0 else q;m.add(q,[[0,1,2],[0,2,3]],None,col)
    for (u,v),(u2,v2) in zip(P,P[1:]):q=[pt(u,v,-d),pt(u2,v2,-d),pt(u2,v2,d),pt(u,v,d)];m.add(q+q[::-1],[[0,1,2],[0,2,3],[4,5,6],[4,6,7]],None,W)
def tower(LM,s,wid,dep,H,n,door=True):   # entrance tower: wide along y, gate towards +x; a barrel roof with arched ends on n storeys
    k=H/21.3;h0=5.6*k;s.box(0,0,-1.2,dep+1.5,wid+1.3,1.7,col=(.93,.93,.90));s.box(0,0,.5,dep+.9,wid+.8,.4,col=W);tier(s,.9,dep,wid,h0-.9)
    if door:
        for e in(1,-1):s.box(e*(dep/2+.05),0,.3,.35,2.9*k,4.1*k,'plaster',W);s.box(e*(dep/2+.2),0,.3,.12,2.2*k,3.7*k,'plain',(.20,.12,.07))
    z=h0;a,b=dep*.88,wid*.86;hs=np.linspace(1.18,.80,n);hs*=(H*.555)/hs.sum()
    for i,h in enumerate(hs):
        tier(s,z,a,b,h,v=(.10,1))
        for ex in(-1,1):   # small shrines on the corners, and an arch in the middle of each side
            for ey in(-1,1):s.box(ex*a*.46,ey*b*.46,z+h*.58,a*.17,b*.10,h*.44,col=W);LM.cone(s.g.get('lm',s.k,'plaster'),s.w(ex*a*.46,ey*b*.46),[(b*.065,s.z+z+h*1.0),(b*.07,s.z+z+h*1.10),(b*.03,s.z+z+h*1.24),(.02,s.z+z+h*1.36)],W,6)
            s.box(ex*(a/2+.06),0,z+h*.10,.24,b*.15,h*.62,col=W);s.box(ex*(a/2+.16),0,z+h*.12,.10,b*.08,h*.46,'plain',(.22,.21,.20))
        z+=h;a*=.885;b*=.90
    s.box(0,0,z-.05,a*.92,b*.94,.75*k,col=W);z+=.65*k;rh=2.9*k;hw=a*.60;Lx=b*.98   # the barrel, its ridge along y
    q=np.linspace(-.20*math.pi,1.20*math.pi,13);P=[(math.cos(t)*hw,rh*.42+math.sin(t)*rh*.58) for t in q];m=s.g.get('lm',s.k,'plaster')
    for (u,v),(u2,v2) in zip(P,P[1:]):Q=[[*s.w(u,-Lx/2),s.z+z+v],[*s.w(u2,-Lx/2),s.z+z+v2],[*s.w(u2,Lx/2),s.z+z+v2],[*s.w(u,Lx/2),s.z+z+v]];m.add(Q+Q[::-1],[[0,1,2],[0,2,3],[4,5,6],[4,6,7]],None,W)
    for e in(-1,1):horseshoe(s,0,e*(Lx/2+.05),z-.15,a*1.34,rh*1.16,'y',.28);horseshoe(s,e*hw*.82,0,z,b*.34,rh*.62,'x',.22);kalasam(LM,s,0,e*(Lx/2+.05),z+rh*1.0,.55,W)
    for y in np.linspace(-Lx*.34,Lx*.34,5):kalasam(LM,s,0,y,z+rh*.97,1.05*k)
def vimana(LM,s,b,H,gold=True,base=True):   # shrine tower: square storeys and an eight-sided dome
    h0=H*.40
    if base:s.box(0,0,-1.2,b+1.,b+1.,1.9,col=W);tier(s,.7,b,b,h0-.7);lids(s,h0-.35,b,b,.5)
    z=h0;a=b*.86
    for i in range(3):
        h=H*(.135-.02*i);tier(s,z,a,a,h,v=(.10,1))
        for ex in(-1,1):
            for ey in(-1,1):LM.cone(s.g.get('lm',s.k,'plaster'),s.w(ex*a*.45,ey*a*.45),[(a*.10,s.z+z+h*.55),(a*.10,s.z+z+h),(a*.11,s.z+z+h*1.1),(a*.05,s.z+z+h*1.3),(.02,s.z+z+h*1.42)],W,6)
        z+=h;a*=.80
    r=a*.56;m=s.g.get('lm',s.k,'plaster');LM.cone(m,s.o,[(r*.86,s.z+z-.1),(r*.86,s.z+z+H*.035),(r*1.22,s.z+z+H*.045),(r*1.26,s.z+z+H*.07),(r*1.16,s.z+z+H*.105),(r*.80,s.z+z+H*.135),(r*.30,s.z+z+H*.155),(.02,s.z+z+H*.160)],W,8)
    for ex,ey,f in((1,0,'x'),(-1,0,'x'),(0,1,'y'),(0,-1,'y')):horseshoe(s,ex*r*1.12,ey*r*1.12,z+H*.028,r*.85,H*.075,f,.10)
    kalasam(LM,s,0,0,z+H*.155,H*.085,GOLD if gold else DARK)
def pillar(s,x,y,z,h,w=.55):
    for zz,hh,k in((0,h*.10,1.45),(h*.10,h*.30,1.),(h*.40,h*.09,1.22),(h*.49,h*.28,.86),(h*.77,h*.08,1.2),(h*.85,h*.15,1.75)):s.box(x,y,z+zz,w*k,w*k,hh,col=W)
def hall(LM,s,a,b,h=4.6,z0=1.25,nx=5,ny=4,step=1):   # open pillared hall on a plinth with steps towards +x
    s.box(0,0,-1.3,a+1.4,b+1.4,1.3+z0*.42,col=W);s.box(0,0,z0*.42,a+.7,b+.7,z0*.34,col=(.92,.92,.89));s.box(0,0,z0*.76,a+1.,b+1.,z0*.24,col=W)
    for x in np.linspace(-a/2+.5,a/2-.5,nx):
        for y in np.linspace(-b/2+.5,b/2-.5,ny):pillar(s,x,y,z0,h-z0)
    s.box(0,0,h,a,b,.35,col=(.82,.82,.79));lids(s,h-.45,a,b,.85);tier(s,h+.35,a-.2,b-.2,1.75,v=(.56,1))
    if step:
        for i in range(6):s.box(a/2+.7+.34*i,0,-1.,.36,3.6,1.+z0*(1-(i+1)/6.5),col=(.90,.90,.87))
        for e in(-1,1):s.box(a/2+1.5,e*2.05,-1.,2.4,.5,1.+z0*.62,col=W);horseshoe(s,a/2-.2,0,h+.5,2.6,2.2,'x',.2)
    for x in(-a/2+.4,a/2-.4):
        for y in(-b/2+.4,b/2-.4):s.box(x,y,h+.35,1.,1.,1.6,col=W);LM.cone(s.g.get('lm',s.k,'plaster'),s.w(x,y),[(.62,s.z+h+1.9),(.70,s.z+h+2.1),(.34,s.z+h+2.6),(.03,s.z+h+2.95)],W,8)
def fence(LM,s,x0,y0,x1,y1,h=2.1,gap=4.6,c=(.90,.94,.95)):   # compound wall with capped posts
    g=s.g;A,B=s.w(x0,y0),s.w(x1,y1);l=float(np.linalg.norm(B-A));n=max(1,round(l/gap));y=math.atan2(*(B-A)[::-1]);m=g.get('lw',s.k,'plaster');zz=lambda p:float(g.samp(g.ter,*p))
    for i in range(n):p,q=A+(B-A)*i/n,A+(B-A)*(i+1)/n;z=min(zz(p),zz(q))-.4;t=max(zz(p),zz(q));g.boxm(m,[*(p+q)/2,(z+t+h)/2],(l/n+.02,.24,t+h-z),y,c);g.boxm(m,[*(p+q)/2,t+h+.06],(l/n,.42,.14),y,W)
    for i in range(n+1):p=A+(B-A)*i/n;t=zz(p);g.boxm(m,[*p,t+h/2+.1],(.62,.62,h+1.),y,W);g.boxm(m,[*p,t+h+.68],(.86,.86,.16),y,W);LM.cone(m,p,[(.40,t+h+.75),(.30,t+h+.98),(.05,t+h+1.2)],W,6)
def front(LM,s,x0,x1,y):   # the garden front: low wall, black railings, white arched slabs with figures
    g=s.g;n=max(1,round((x1-x0)/5.4))
    for i in range(n):
        a,b=x0+(x1-x0)*i/n,x0+(x1-x0)*(i+1)/n;q=sub(s,(a+b)/2,y);q.box(0,0,-.8,b-a+.03,.34,1.75,col=(.80,.78,.72),ob='lw');q.box(0,0,.93,b-a,.46,.10,col=(.86,.85,.80),ob='lw')
        for v in(1.12,1.66):q.box(0,0,v,b-a,.05,.05,'plain',DARK)
        for u in np.arange(a,b,.30)-(a+b)/2:q.box(u+.1,0,1.0,.035,.035,.78,'plain',DARK)
        q.box(0,0,1.0,b-a,.03,.75,'plain',DARK,ob='lwhide') if 0 else None
    for i in range(n+1):
        x=x0+(x1-x0)*i/n;q=sub(s,x,y);q.box(0,0,.9,1.25,.42,.75,col=W);horseshoe(q,0,0,1.15,1.4,1.45,'y',.21)
        for e in(-1,1):
            for zz,w_,hh in((1.42,.26,.42),(1.80,.34,.10),(1.9,.17,.2)):q.box(0,e*.15,zz,w_,.12,hh,col=W)
def gateway(LM,s,places):   # the white arch over the entrance road, closed for cars
    for e in(-1,1):
        q=sub(s,e*6.4,0,s.z);q.box(0,0,-1,2.,2.,1.7,col=W);q.box(0,0,.7,1.5,1.5,1.9,col=(.97,.97,.94));q.box(0,0,2.6,1.75,1.75,.28,col=W);q.box(0,0,2.9,1.15,1.15,2.6,col=W);q.box(0,0,5.5,1.5,1.5,.35,col=W);q.box(0,0,5.85,2.,1.8,.35,col=W);q.box(e*.2,0,6.2,2.5,1.9,.5,col=W)
        LM.cone(s.g.get('lm',s.k,'plaster'),q.w(e*.3,0),[(.85,s.z+9.0),(.85,s.z+10.1),(1.,s.z+10.25),(.75,s.z+10.9),(.2,s.z+11.4),(.03,s.z+11.8)],W,8)
        horseshoe(q,-e*2.6,0,8.95,2.9,2.7,'y',.45);LM.cone(s.g.get('lm',s.k,'plain'),q.w(-e*2.6,0),[(.1,s.z+11.5),(.2,s.z+11.7),(.02,s.z+12.2)],W,8)
        q=sub(s,e*10.2,.4,s.z);q.box(0,0,-1,5.2,3.6,4.2,col=W);q.box(0,0,3.2,6.,4.4,.35,col=W);q.box(e*1.6,0,3.5,1.5,1.5,1.2,col=W);LM.cone(s.g.get('lm',s.k,'plaster'),q.w(e*1.6,0),[(.9,s.z+4.7),(1.,s.z+4.9),(.5,s.z+5.6),(.03,s.z+6.1)],W,8);q.box(-e*.8,-1.84,.9,1.7,.08,1.4,'plain',(.16,.18,.20))
    s.box(0,0,6.6,15.2,1.7,.75,col=W);s.box(0,0,7.35,15.8,2.,1.25,col=(.98,.98,.95));s.box(0,0,8.6,16.6,2.5,.3,col=W)
    for x in np.arange(-7.4,7.5,.6):s.box(x,0,6.36,.3,1.75,.25,col=W)
    s.box(0,0,8.9,4.4,1.5,.5,col=W);horseshoe(s,0,0,9.1,3.9,3.9,'y',.55);s.box(0,.3,9.1,3.4,1.2,3.2,col=W);s.box(0,.3,12.3,3.,1.3,.25,col=W);s.box(0,.3,12.5,2.4,1.1,.9,col=W);s.box(0,.3,13.4,2.9,1.4,.22,col=W);s.box(0,.3,13.6,1.8,.9,.5,col=W);LM.cone(s.g.get('lm',s.k,'plain'),s.w(0,.3),[(.12,s.z+14.1),(.25,s.z+14.3),(.03,s.z+15.1)],W,8)
    places.label(s,'balaji',-3.75,-1.04,7.60,7.1);places.label(s,'balaji2',3.75,-1.04,7.60,7.1)
    R=(.62,.10,.09)   # red gates, shut
    for e in(-1,1):
        for zz in(.12,.55,1.0,1.45):s.box(e*2.85,-.2,zz,5.5,.06,.07,'plain',R)
        for x in np.arange(.15,5.6,.34):s.box(e*x,-.2,.1,.05,.05,1.42,'plain',R)
        s.box(e*2.85,-.2,.1,5.5,.04,.5,'plain',(.55,.09,.08));s.box(e*.12,-.2,.05,.1,.1,1.6,'plain',R)
    for i in range(12):s.box(-5.2+.85*i,-1.6,1.05,.85,.11,.11,'plain',R if i%2 else (.93,.92,.88))   # the barrier in front
    s.box(-5.7,-1.6,-.2,.3,.3,1.6,'plain',R);s.box(5.1,-1.6,-.2,.14,.14,1.25,'plain',R)
CLEAR=[[(181.3,17.5),(183.6,17.5),(183.5,222),(180.7,222),(181.0,120)]]
def build(g,LM):
    import places
    s=LM.Site(g,A0,1.);s.mt='plaster';s.n=g.H.L[s.i].copy();s.o=g.H.X[s.i].copy();r=np.random.default_rng(9);y0=float(g.SL[s.i]+g.SW+4.6);k=s.k
    if not g.mine(k):r=np.random.default_rng(9)
    # --- along the service road
    gx=53.;gate=sub(s,gx,y0+1.);gateway(LM,gate,places);front(LM,s,-24,gx-13.2,y0);front(LM,s,gx+13.2,gx+24,y0)
    fence(LM,s,-24,y0,-31,70,1.5);fence(LM,s,-31,70,-46,130,1.5);fence(LM,s,-46,130,-62,218,1.8);fence(LM,s,gx+24,y0,gx+24,218,1.5);fence(LM,s,-62,218,gx+24,218,1.8)
    q=sub(s,24.5,y0+9.5);vimana(LM,q,5.2,10.5);q=sub(s,30.4,y0+9.5);hall(LM,q,5.2,5.6,3.9,1.15,3,3)   # small shrine by the road
    # --- the entrance road with its footpaths, hedges and lamps
    for o,w,m,h,c in((gx,7.,'side',.12,(1,1,1)),(gx-5.,2.6,'path',.17,(.92,.62,.52)),(gx+5.,2.6,'path',.17,(.92,.62,.52))):strip(s,o,w,y0-1,214,m,h,c)
    for x in(gx-7.4,gx+7.4):
        for y in np.arange(y0+6,212,.95):p=s.w(x+r.normal(0,.08),y);g.prop('shrub',p,g.samp(g.ter,*p)-.05,r.uniform(0,6.3),r.uniform(.95,1.15),k=k)
    for y in np.arange(y0+16,210,26.):
        for e in(-1,1):p=s.w(gx+e*3.9,y);g.prop('lamp1s',p,g.samp(g.ter,*p),g.yawT[s.i]+(math.pi/2 if 0 else 0)+(0 if e<0 else math.pi),.8,k=k)
    # --- the great tower, its hall, the shrine behind and the golden flag post
    tower(LM,sub(s,34.6,180),11.4,6.6,21.3,5);q=sub(s,18.5,181);z=q.z;hall(LM,q,10.5,13.,5.,1.35,5,5);vimana(LM,sub(s,8.6,181,z),7.2,14.2);strip(s,26,8,166,196,'path',.10,(1.,1.,.98))
    q=sub(s,27.2,186.5);vimana(LM,q,2.6,7.2);LM.cone(g.get('lm',k,'plain'),s.w(28.6,180),[(.5,q.z-.3),(.5,q.z+1.),(.19,q.z+1.1),(.16,q.z+11.),(.34,q.z+11.2),(.4,q.z+11.8),(.14,q.z+12.3),(.02,q.z+13.6)],GOLD,10)
    # --- second tower and the shrine of the goddess, nearer to the road
    tower(LM,sub(s,4.4,150.5),8.6,5.2,16.2,5);q=sub(s,-8.5,151);z=q.z;hall(LM,q,8.6,10.,4.6,1.2,4,4);vimana(LM,sub(s,-16.6,151,z),5.8,11.8)
    vimana(LM,sub(s,11,166),3.,8.4)
    for x0,y0_,x1,y1 in((36.2,186.5,36.2,210),(36.2,173.5,36.2,140),(36.2,140,7.4,140),(1.4,140,-26,140),(-26,140,-26,210),(-26,210,36.2,210)):fence(LM,s,x0,y0_,x1,y1,2.0)
    # --- low service buildings, the hall of the cultural complex, guest houses
    q=sub(s,24.5,148.5);q.wall(-12.5,12.5,-4.5,4.5,-1.5,4.2,'office',(.98,.98,.96));q.box(0,0,4.2,26.4,10.4,.4,col=W)
    q=sub(s,-46,196);q.wall(-10,10,-9,9,-1.5,4.6,'office',W);lids(q,4.5,20,18,.7);tier(q,5.,19.6,17.6,1.7,v=(.56,1));q.wall(-7,7,-6.5,6.5,4.6,8.6,'office',W);lids(q,8.5,14,13,.6);tier(q,9.,13.6,12.6,1.7,v=(.56,1))
    q=sub(s,-6,120);q.wall(-9,9,-3.5,3.5,-1.5,3.6,'office',(.98,.96,.90));q.box(0,0,3.6,19,8,.35,col=(.90,.90,.88))
    for y in(122,):q=sub(s,-36,y-8);q.wall(-5,5,-14,14,-1.5,6.6,'office',(.97,.94,.86));q.box(0,0,6.6,10.8,28.8,.4,col=(.86,.80,.70))
    # --- gardens: palms along the compound, clipped bushes, flower beds, a fountain ring
    P=lambda n,x,y,a,b:(lambda p:g.prop(n,p,g.samp(g.ter,*p)-.05,r.uniform(0,6.3),r.uniform(a,b),k=k))(s.w(x,y))
    for x in np.arange(-24,38,5.4):P('tree1',x+r.normal(0,.5),134+r.normal(0,1),.62,.85)
    for y in np.arange(144,208,7.):P('tree1',-30+r.normal(0,.5),y,.7,.95);P('tree1',41.5,y,.6,.8)
    for x,y in((-14,64),(4,84),(18,70),(30,92),(-20,96),(36,60),(-6,50),(12,108),(-28,116),(32,122),(8,56),(-2,70)):P('shrub',x,y,2.0,3.1)
    for x,y in((-20,44),(40,48),(-34,96),(42,112),(-38,150),(gx+15,60),(gx+17,100),(gx+14,140),(gx+16,180),(42,206)):P('tree%d'%r.choice([0,2,4]),x,y,.8,1.1)
    for x in np.arange(-22,40,1.15):
        if not 20<x<34:P('shrub',x,y0+1.6,.55,.8)
    for a in np.arange(0,math.tau,.16):P('shrub',8+math.cos(a)*9,92+math.sin(a)*9,.5,.7)
    q=sub(s,8,92);LM.cone(g.get('lm',k,'plaster'),q.o,[(3.,q.z-.4),(3.,q.z+.7),(2.7,q.z+.75),(2.6,q.z+.35),(.5,q.z+.35),(.35,q.z+1.8),(1.1,q.z+2.),(.2,q.z+2.1),(.05,q.z+2.7)],(.94,.94,.92),16)
def strip(s,x,w,y0,y1,mt,h,c):   # paved band running away from the highway
    g=s.g;Y=np.arange(y0,y1+3.9,4.);v=[];uv=[]
    for y in Y:
        for e in(0,1):p=s.w(x+(e-.5)*w,y);v.append([*p,float(g.samp(g.ter,*p))+h]);uv.append([e,(y-y0)/12] if mt in('side','lane') else [e*w/4,(y-y0)/4])
    f=[[2*i,2*i+1,2*i+3,2*i+2] for i in range(len(Y)-1)];a=np.cross(np.subtract(v[1],v[0])[:3],np.subtract(v[2],v[0])[:3])[2];f=f if a>0 else [q[::-1] for q in f];g.get('sv',s.k,mt).add(v,g.tri(f),uv,c)
