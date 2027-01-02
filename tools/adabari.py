"""The first 130 metres of AT Road, from the Adabari railway bridge to where its own builder takes over (x = -4847): the divider with the
iron fence that starts right behind the bridge, shops and a yellow wall on the north side, a green swamp with fruit sellers in front on the
south side.  Places are given by x on the local map, as read from the survey photos 03/001 to 03/003."""
import math,numpy as np,shapely
from types import SimpleNamespace as NSp
from scipy.spatial import cKDTree
import fronts
X0,X1=-4972.,-4847.
GOLD=(.84,.68,.30);BLK=(.055,.055,.06);OCH=(.90,.80,.56)
# the houses of the north side: x from, x to, how far from the middle of the lanes, depth, floors, kind, wall colour, seed
ROW=[(-4950.5,-4941.,11.2,8.,1,'s',None,3),(-4940.6,-4932.4,10.6,8.,1,'s',None,8),(-4931.5,-4914.5,12.,13.,4,'t',(.90,.55,.48),21),(-4914.,-4905.6,12.4,11.,3,'t',(.80,.68,.44),5),(-4905.3,-4898.,12.,9.,2,'t',(.62,.60,.56),11),(-4897.6,-4890.6,12.8,9.,2,'t',(.84,.80,.70),30)]
def line(g,k):   # the lanes of one direction between the bridge and the seam, from west to east
    X=g.J[k].X;X=X if X[-1,0]>X[0,0] else X[::-1];x=np.r_[X0,X[(X[:,0]>X0+1)&(X[:,0]<X1-1),0],X1];return np.c_[x,np.interp(x,X[:,0],X[:,1])]
def spot(Y,x,o):   # o metres to the north of the lanes at x
    y=np.interp(x,*Y.T);a=(np.interp(x+4,*Y.T)-np.interp(x-4,*Y.T))/(min(x+4,X1)-max(x-4,X0));l=1/math.hypot(1,a);return np.array([x-a*l*o,y+l*o])
def lots(g):return [shapely.Polygon([spot(Y,a,o),spot(Y,b,o),spot(Y,b,o+d),spot(Y,a,o+d)]) for Y in(line(g,'R06'),) for a,b,o,d,*_ in ROW]
def taken(J):g=NSp(J=J);Y,Z=line(g,'R06'),line(g,'R07');return lots(g)+[shapely.Polygon([spot(Y,-4951,5),spot(Y,X1-9,5),spot(Y,X1-9,14),spot(Y,-4951,14)]),shapely.Polygon([spot(Z,-4962,-4),spot(Z,X1,-4),spot(Z,X1,-13),spot(Z,-4962,-13)])]   # no wild trees and grass here
def clear(g,BL):   # mapped sheds that stand where the shops, the wall or the stalls go
    Y=line(g,'R06');Z=line(g,'R07');u=shapely.union_all([q.buffer(.5) for q in lots(g)]+[shapely.Polygon([spot(Y,-4952,4),spot(Y,X1,4),spot(Y,X1,14),spot(Y,-4952,14)]),shapely.Polygon([spot(Z,-4960,-4),spot(Z,X1,-4),spot(Z,X1,-16),spot(Z,-4960,-16)])]);return [b for b in BL if not(-4990<b['pc'][0]<-4835 and u.intersects(shapely.Polygon(b['c'])))]
def railing(K,e,a,b,o,h=1.12,h0=.16,col=BLK):   # thick posts, thin bars, two woven golden squares in each panel
    g=K.g;q=K[e];x=q.c+q.dr*o;z=q.z;m=q.rng(a,b);g.rib(q.P,'fw','fence',x,z+h0,x,z+h,m,(0,1),2.4,col,1);g.prof(q.P,'fc','steel',x,z+h,[(.03,0),(.03,.05),(-.03,.05),(-.03,0)],m,4.,col,1)
    W=q.walk(a,b,2.4)
    for i,k in enumerate(W):
        y=q.at(0,o,k=k);t=g.get('fc',y.k,'plain');g.boxm(t,[*y.p,y.z+h/2+.06],(.10,.10,h+.16),y.yaw,col)
        if i==len(W)-1:continue
        for d in(.8,1.6):
            w=q.at(0,o,d,k=k);c=w.z+h*.56
            for s in(1,-1):   # a lattice seen from both sides: a square and one turned by 45 degrees
                P=lambda r,f:[[*(w.p+w.l*s*(.035+.004*(f>0))+w.t*r*math.cos(f+j*math.pi/2)),c+r*math.sin(f+j*math.pi/2)] for j in range(4)]
                for f,r,cl in((math.pi/4,.155,GOLD),(0.,.15,tuple(.8*np.array(GOLD)))):t.add(P(r,f),[[0,1,2],[0,2,3]] if s<0 else [[0,2,1],[0,3,2]],None,cl)
def umbrella(K,x,o,f,R,h,cs,seed=0):   # big garden umbrella in stripes, seen from above and below
    g=K.g;p=x.p+x.l*o+x.t*f;m=g.get('bb',x.k,'plain');g.boxm(m,[*p,x.z+h/2],(.04,.04,h),0,(.25,.25,.27));n=8;E=[(*(p+R*np.array([math.cos(t),math.sin(t)])),x.z+h-.36*R/1.5) for t in seed+np.arange(n)*math.tau/n]
    for i in range(n):a,b=E[i],E[(i+1)%n];lo=(*((np.array(a[:2])+b[:2])/2),a[2]-.10);m.add([(*p,x.z+h+.05),a,b,lo,(*p,x.z+h)],[[0,1,2],[1,3,2],[4,2,1],[1,2,3]],None,cs[i%len(cs)])
UMB=[((.84,.12,.10),(.95,.80,.14),(.10,.46,.24),(.94,.93,.88)),((.10,.46,.26),(.94,.93,.88)),((.86,.12,.10),(.94,.93,.88)),((.95,.80,.14),(.86,.14,.10)),((.16,.32,.66),(.90,.20,.14),(.95,.82,.20),(.12,.50,.28)),((.62,.62,.60),(.90,.90,.86))]
def build(g,K):
    Y,Z=line(g,'R06'),line(g,'R07')
    if not any(g.mine(int(g.KT.query(spot(Y,x,0))[1])//g.CH) for x in np.arange(X0,X1,5)):return
    K.way('6a',Y);K.way('7a',Z);A,B=K['6a'],K['7a'];n=lambda q,x:1+(float(np.interp(x,q.P.X[:,0],q.P.s))-q.u[0])/(q.u[1]-q.u[0]);N=lambda x,o,f=0.:A.at(n(A,x),o,f);S=lambda x,o,f=0.:B.at(n(B,x),-o,f)   # N: north side, S: south side, metres from the middle of the lanes
    r=np.random.default_rng(66);F=g.J['F'];WOOD=(.46,.34,.22)
    # ---------- the divider: black and white kerbs, red pavers, the fence down the middle
    P=A.P;half=np.interp(P.X[:,0],[X0,X0+30,X1],[3.98,4.05,4.32]);j=cKDTree(B.P.X).query(P.X)[1];far=((B.P.X[j]+B.P.L[j]*half[:,None]-P.X)*P.L).sum(1);near=-half;mid=(near+far)/2
    for o in(near-.16,far+.16):g.prof(P,'rpj','kerb',o,A.z,g.KB,None,4.,(1,1,1),1)
    g.rib(P,'rpj','path',near-.28,A.z+.17,far+.28,A.z+.17,None,(0,.5),4.,(.84,.60,.53),1)
    for i,s in((0,-1),(P.n-1,1)):   # its ends
        if s<0:w=near[i]-far[i];p=P.X[i]+P.L[i]*mid[i];g.boxm(g.get('rpj',P.sec[i],'slab'),[*(p-P.T[i]*.1),A.z[i]+.11],(w,.3,.26),math.atan2(P.T[i][1],P.T[i][0])-math.pi/2,(.90,.90,.86))
    K.way('md',P.X+P.L*mid[:,None]);railing(K,'md',1.006,2,0.);M=lambda x,f=0.:K['md'].at(n(K['md'],x),0,f)
    for x in(-4940.,-4905.,-4873.):y=M(x);g.prop('lamp1',y.p,y.z-.1,y.yaw,k=y.k) if x!=-4873. else K.mono(y,0,0,7.2,6.4,4.2,'momo','legend')
    # ---------- north side: trodden ground, shops, the yellow wall with the great tree
    K.flat('6a',1,2,4.5,10.9,.055,'dust',(.74,.68,.60))
    G={**g.G_}
    for (a,b,o,d,fl,kd,wc,seed),pg in zip(ROW,lots(g)):
        c=np.array([spot(Y,a,o),spot(Y,b,o),spot(Y,b,o+d),spot(Y,a,o+d)]);k=int(g.KT.query(c.mean(0))[1])//g.CH
        if not g.mine(k):continue
        fronts.draw(G,type('M',(dict,),{'__missing__':lambda s,m:g.get('bb',k,m)})(),g.get('xw',k,'plain'),dict(c=c,fl=fl,kind=kd,seed=seed,i0=0,z=float(F(spot(Y,(a+b)/2,o-1))[0]),wall=wc))
        if kd=='t' and fl==4:   # the red house: bare brick to the west, its ground floor behind an open shed
            m=g.get('bb',k,'brick');z=float(F(c[0])[0]);w=(c[3]-c[0]);e=(c[0]-c[1])/math.dist(c[0],c[1])*.06;L=math.dist(c[0],c[3]);V=[[*(c[3]+e),z],[*(c[0]+e),z],[*(c[0]+e),z+13.2],[*(c[3]+e),z+13.2]];m.add(V,[[0,1,2],[0,2,3]],[[0,0],[L/2,0],[L/2,6.6],[0,6.6]],(1,.95,.92))
            y=N(-4909.5,15.);z0=13.6;[K.box(y,2.,v,9.8,(.14,.14,10.4),(.20,.19,.20),ob='bb') for v in(-3.6,0,3.6)];[K.box(y,2.,0,h,(.1,7.6,.1),(.22,.20,.20),ob='bb') for h in(11.,13.6,16.2,18.8,20.)];K.box(y,1.8,0,z0,(.08,7.4,6.4),(.045,.045,.05),ob='bb')   # black hoarding with nothing on it
    for x,w in((-4936.5,6.4),(-4929.,7.2),(-4921.5,6.)):   # open sheds with a tin roof, motorbikes in front
        y=N(x,8.3)
        for f in(-w/2+.1,w/2-.1):
            for o in(-1.5,1.5):K.box(y,o,f,-.1,(.11,.11,3.),WOOD,ob='bb')
        K.box(y,0,0,2.86+.02*(x%3),(3.9,w+.7,.05),((.46,.36,.30),(.58,.57,.55),(.40,.34,.31))[int(-x)%3],'tin',ob='bb');K.box(y,1.3,0,0,(.7,w-.8,.85),(.40,.30,.22),ob='bb')
        K.box(y,-1.95,0,2.45,(.06,w*.6,.55),((.80,.16,.14),(.95,.90,.84),(.12,.30,.62))[int(-x)%3],ob='bb')
    wl=lambda a,b,o,h,c:(K.bar('6a',n(A,a),n(A,b),o,-.3,h,.2,'wash',c),K.bar('6a',n(A,a),n(A,b),o,h,h+.09,.32,'wash',tuple(.82*np.array(c))))
    wl(-4889.8,-4858.4,12.3,2.05,OCH)
    for x in np.arange(-4889.6,-4858,3.5):y=N(x,12.3);K.box(y,0,0,-.2,(.36,.36,2.5),tuple(.9*np.array(OCH)),'wash','rpj')
    y=N(-4858.,12.3);K.box(y,0,0,-.2,(.7,.7,3.),(.93,.92,.88),'wash','rpj')
    for x,o,nm,s in((-4865.5,9.3,'tree6',1.62),(-4874.,16.,'tree5',1.5),(-4884.,17.,'tree3',1.25),(-4869.,20.,'tree0',1.2),(-4879.,24.,'tree6',1.1),(-4861.5,17.,'tree3',1.1),(-4944.,21.,'tree5',1.1),(-4901.,24.,'tree0',1.3),(-4896.,23.,'tree3',1.1)):y=N(x,o);g.prop(nm,y.p,y.z-.25,r.uniform(0,6.3),s,s*(.92 if nm=='tree6' else 1.05),y.k)
    for x,h in((-4948.,9.),(-4921.,9.),(-4893.,9.),(-4862.,9.)):y=N(x,7.2);K.poles('6a',n(A,x),n(A,x)+1e-3,7.25,nm='Q')
    for x in(-4936.,-4903.,-4876.):y=N(x,5.2);g.prop('lamp1',y.p,y.z-.1,y.yaw+math.pi,k=y.k)
    K.mono(N(-4886.,14.5),0,0,6.5,6.,4.,'tea','silk')
    R=lambda a,b,o,kinds,gap,turn=0.,p=1.:K.row('6a',n(A,a),n(A,b),o,kinds,gap,None,turn,None,p)
    R(-4948,-4934,6.5,['bike'],(.15,.5),1.25);R(-4932.5,-4919.,6.35,['bike'],(.12,.45),1.2);R(-4917.,-4904.5,6.5,['gogo','auto','gogo'],(.5,1.6));K.car('6a',n(A,-4900.5),6.7,'pickup');K.car('6a',n(A,-4894.5),6.6,'truck')
    R(-4887.5,-4859.,6.5,['hatch','sedan','van','hatch','pickup'],(.7,1.6));R(-4888.,-4870.,9.3,['hatch','van','sedan'],(.9,2.4));R(-4868.6,-4862.,9.8,['bike'],(.2,.5),1.3)
    K.folk('6a',n(A,-4950),n(A,-4892),5.6,10.,34);K.folk('6a',n(A,-4888),n(A,-4859),7.6,11.4,14);K.sell('6a',n(A,-4876.),7.9,'chana');K.sell('6a',n(A,-4913.),7.9,'thela1');K.sell('6a',n(A,-4941.5),7.6,'chana')
    for x,o in((-4945,8.),(-4918,9.4),(-4903,8.6),(-4891,9.8),(-4866,7.8)):K.trash(N(x,o),0,0,2.6,1.5,16)
    # ---------- south side: kerb, low wall with a fence, H-shaped electricity poles, the swamp; sellers all along
    K.flat('7a',n(B,-4964.),2,-4.5,-8.5,.055,'dust',(.76,.70,.62));a,b=n(B,-4962.),n(B,-4857.);K.kerb('7a',a,b,-8.7)
    K.bar('7a',a,b,-9.5,-.5,.78,.2,'wash',OCH);railing(K,'7a',a,n(B,-4906.),-9.5,1.55,.78);K.bar('7a',n(B,-4906.),b,-9.5,.78,1.75,.16,'wash',tuple(.94*np.array(OCH)))
    for x in np.arange(-4905.6,-4857,3.4):y=S(x,9.5);K.box(y,0,0,-.3,(.32,.32,2.3),tuple(.8*np.array(OCH)),'wash','rpj')
    for x in(-4931.,-4908.):K.hframe(S(x,10.4),0,0,11.)
    for x in(-4953.,-4920.,-4889.,-4866.):K.poles('7a',n(B,x),n(B,x)+1e-3,-10.3,nm='R')
    for x in(-4944.,-4912.,-4879.,-4852.):y=S(x,9.1);g.prop('lamp1',y.p,y.z-.1,y.yaw,k=y.k)
    from jalukbari import drape   # bright green: grass and water plants
    q=shapely.Polygon([spot(Z,x,-10.3) for x in np.linspace(-4955,X1,12)]+[(X1,3004),(-4868,3000),(-4905,3008),(-4926,3014),(-4940,3032)]);drape(g,q,'ground',.05,(.62,1.,.30),'rpg',8.,'xy')
    u,v,w,t=q.bounds;k=0
    while k<330:
        p=np.array([r.uniform(u,w),r.uniform(v,t)])
        if not shapely.contains_xy(q.buffer(-1.),*p):continue
        c=int(g.KT.query(p)[1])//g.CH;z=float(F(p)[0]);k+=1
        if k%3:g.prop('tuft',p,z,r.uniform(0,6),r.uniform(1.6,2.6),r.uniform(1.2,2.2),c)
        else:g.prop('shrub',p,z-.1,r.uniform(0,6),r.uniform(1.4,2.6),r.uniform(.35,.7),c)
    for x,y_,nm,s in((-4925.,3012.,'tree0',1.1),(-4912.,3003.,'tree3',1.1),(-4897.,3006.,'tree2',1.2),(-4886.,3002.,'tree5',1.2),(-4875.,3004.,'tree3',1.2),(-4862.,3001.,'tree6',1.1),(-4852.,3008.,'tree5',1.2),(-4868.,3049.5,'tree5',1.25),(-4859.5,3047.,'tree3',1.1),(-4850.5,3049.,'tree0',1.25),(-4878.,3045.,'tree0',1.),(-4938.,3040.,'tree1',1.),(-4920.,3046.,'shrub',2.6),(-4903.,3047.5,'shrub',2.4)):p=np.array([x,y_]);g.prop(nm,p,float(F(p)[0])-.2,r.uniform(0,6),s,s*1.05,int(g.KT.query(p)[1])//g.CH)
    y=S(-4922.5,14.2);y=NSp(**{**vars(y),'yaw':y.yaw+math.pi})   # hoarding with a torn black sheet, read by the traffic that comes out of the bridge
    for o in(-2.6,0,2.6):K.box(y,o,.3,-.8,(.16,.16,14.2),(.30,.29,.29),ob='bb');K.box(y,o,1.6,-.8,(.12,.12,9.),(.30,.29,.29),ob='bb')
    for h in(6.4,8.6,10.8,13.2):K.box(y,0,.2,h,(6.,.1,.1),(.30,.29,.29),ob='bb')
    T=[[(-3.,6.3),(-.4,7.2),(-.7,13.2),(-3.,13.3)],[(-.5,8.6),(1.3,6.8),(1.5,13.1),(-.6,13.2)],[(1.6,9.8),(2.5,8.1),(3.,10.4),(3.,13.3),(1.7,13.)]]
    for i,pts in enumerate(T):
        for s in(1,-1):
            V=[[*(y.p+y.l*(a_*1.)+y.t*(-.05*s-.02*i)),y.z+h] for a_,h in pts];m=g.get('bb',y.k,'plain');f=[[0,j_,j_+1] for j_ in range(1,len(pts)-1)];m.add(V,f if s>0 else [q_[::-1] for q_ in f],None,(.05,.05,.055))
    for i,x in enumerate(np.arange(-4919.,-4855.,4.6)):   # fruit and vegetables on carts and cloths
        x+=r.uniform(-.7,.7);o=7.1+r.uniform(-.3,.5);K.sell('7a',n(B,x),-o,('thela0','thela1','thela0','mat0','thela1','thela0','mat0')[i%7],buyers=3)
        umbrella(K,S(x,o),-r.uniform(.3,.9),r.uniform(.8,1.6),r.uniform(1.25,1.7),r.uniform(2.35,2.8),UMB[i*5%6],i)
    C=lambda x,o,kd,t=0.:K.car('7a',n(B,x),-o,kd,None,math.pi+t)
    C(-4928.,6.5,'gogo');C(-4933.,6.4,'gogo',.1);C(-4937.6,6.5,'erick');C(-4944.,6.6,'van');C(-4953.,6.5,'auto');C(-4956.6,6.4,'auto')
    K.folk('7a',n(B,-4958),n(B,-4924),-5.4,-8.,16);K.folk('7a',n(B,-4920),n(B,-4856),-5.2,-6.,22)
    for x in np.arange(-4950.,-4856,11.):K.trash(S(x,7.8),0,0,3.,1.,14)
# ---------- the same road further on, called by AT Road's own builder: both sides full of parked vehicles, sellers up to station 1001.4
def onward(s):
    g=s.g;old,s.r=s.r,np.random.default_rng(67);r=s.r;GE,GW='GE','GW';c0=s[GE].at(1004,0).p;U=s.used=[u for u in s.used if math.hypot(u[0]-c0[0],u[1]-c0[1])<260]
    for e,a,b in((GE,1000.36,1008.),(GW,1001.5,1008.)):   # between what is parked there already
        P=np.array([(x,-z) for L in g.INST.values() for nm,q in L.items() if nm.startswith(('ppl','thela','mat','chana','brolly','tree','lamp','pole')) for x,_,z,*_ in q]+[(0.,0.)]);T=cKDTree(P);u=a
        for k in s.run(e,a,b,1.,0.):
            kd=('van','hatch','gogo','pickup','hatch','erick','sedan','van','auto','hatch')[r.integers(10)];l={'gogo':1.7,'erick':1.7,'auto':1.6}.get(kd,2.5);o=2.6+r.normal(0,.12);x=s[e].at(0,o,k=k);m=r.random()
            if not s.clear(e,k,o) or any((x.p[0]-p)**2+(x.p[1]-q)**2<(w+l+.5)**2 for p,q,w in U) or T.query(x.p)[0]<l+.2 or m<.12:continue
            s.car(e,0,o,kd,x=x,turn=0.)
    if g.mine(s[GW].at(1000.5,0).k):
        W=s[GW]
        for a,b in s.cut(GW,1000.,1001.42,7.2):s.bar(GW,a,b,7.2,-.5,1.75,.18,'wash',tuple(.94*np.array(OCH)))
        for k in s.run(GW,1000.02,1001.4,3.4,0.):
            if s.clear(GW,k,7.2):x=W.at(0,7.2,k=k);s.box(x,0,0,-.3,(.34,.34,2.3),tuple(.8*np.array(OCH)),'wash','rpj')
        for i,k in enumerate(s.run(GW,1000.06,1001.4,5.2,1.)):
            x=W.at(0,4.9+r.uniform(-.3,.4),k=k)
            if not s.clear(GW,k,4.9) or any((x.p[0]-p)**2+(x.p[1]-q)**2<4. for p,q,_ in U):umbrella(s,x,.5,.9,1.5,2.6,UMB[i%6],i);continue
            s.sell(GW,k,4.9);umbrella(s,x,.5,r.uniform(-1.4,1.4),r.uniform(1.25,1.7),r.uniform(2.35,2.8),UMB[i*5%6],i)
        y,H=s.block(s['GM'].at(1000.95,-40.),0,0,46.,11.,2,(.82,.84,.78),'flats',shop=False);s.box(y,0,0,H+.35,(12.5,47.5,.12),(.52,.40,.34),'tin')   # the long house behind the trees
        for i,a in enumerate(np.arange(1000.08,1001.45,.17)):x=W.at(a,r.uniform(9.5,17.));nm=('tree5','tree3','tree6','tree0')[i%4];g.prop(nm,x.p,x.z-.2,r.uniform(0,6),1.15+.3*r.random(),None,x.k)
    s.r=old
