"""Places people look for along the road: Rongmon and the Games Village, the hospitals, Royal Global University and the BJP state
office.  Where they stand comes from open map data, their shapes were read off street-level photos.  Plain lettering, no logos."""
import math,json,os,numpy as np
NAMES={r[0]:(i,r[4]) for i,r in enumerate(json.load(open(os.path.dirname(os.path.abspath(__file__))+'/names.json')))}
box=lambda a,b,o,p:[(a,o),(b,o),(b,p),(a,p)]
CLEAR=[box(-19.3,-18.5,100,126),box(276.1,278.1,-96,-40),box(237.3,239.,-98,-60),box(366.1,367.4,-92,-38),box(364.7,366.05,-112,-50),box(86.6,88.4,220,280),box(51.1,52.3,-166,-128),box(104.9,105.5,-62,-22),box(328.4,329.6,170,206),
 box(179.2,182.9,-342,-222),box(316.5,318.95,24,132),box(312.8,313.7,-292,-250),box(312.2,313.1,-346,-306),box(313.9,314.8,-336,-296),box(309.1,310.5,-64,-22)]
FLATS=[(302,316,-428,-150,7,(.95,.90,.80),None),(174,192,-430,-262,8,(.95,.88,.76),'office')]   # stations, offsets, least floors, colour, walls: the blocks of the Games Village and the campus
WH=(.97,.97,.955);RED=(.60,.16,.12)
def label(s,id_,x,y,z,w,face='road'):   # a name w metres wide; face: who can read it, those on the road or those coming from the west or east
    i,px=NAMES[id_];h=w*96/(px+20);u=(1024-px-20)/2048;n=len(NAMES);N={'road':-s.n,'west':-s.t,'east':s.t}[face];r=np.array([-N[1],N[0]]);c=s.w(x,y);a,b=c-r*w/2,c+r*w/2
    s.g.get('bb',s.k,'names').add([[*a,s.z+z],[*b,s.z+z],[*b,s.z+z+h],[*a,s.z+z+h]],[[0,1,2],[0,2,3]],[[u,1-(i+.99)/n],[1-u,1-(i+.99)/n],[1-u,1-(i+.01)/n],[u,1-(i+.01)/n]],(.92,.92,.92));return h
def roof(s,id_,x,y,z,w,face='road'):   # open letters on a frame
    h=label(s,id_,x,y,z+.7,w,face);d=.18
    for q in np.linspace(-w/2,w/2,max(3,int(w/3.5))):
        a,b=(x+q,y+d) if face=='road' else (x+(d if face=='west' else -d),y+q);s.box(a,b,z,.09,.09,h+.7,'plain',(.35,.35,.36))
    for zz in(.75,.6+h):s.box(*((x,y+d) if face=='road' else (x+(d if face=='west' else -d),y)),z+zz,*((w,.07) if face=='road' else (.07,w)),.07,'plain',(.35,.35,.36))
def block(s,x0,x1,y0,y1,fl,col,mt='office',fh=3.3,z0=0.,bay=3.2,cap=None):
    h=fl*fh;s.wall(x0,x1,y0,y1,z0-(1.5 if z0==0 else 0),z0+h,mt,col,bay,fh*4);s.box((x0+x1)/2,(y0+y1)/2,z0+h-.02,x1-x0+.3,y1-y0+.3,.75,col=cap or col);return z0+h+.7
def tri3(s,a,b,c,mt,col):   # both sides
    v=[[*s.w(*q[:2]),s.z+q[2]] for q in(a,b,c)];s.g.get(s.ob,s.k,mt).add(v+v[::-1],[[0,1,2],[3,4,5]],None,col)
def quad2(s,q,mt,col):
    v=[[*s.w(*p[:2]),s.z+p[2]] for p in q];s.g.get(s.ob,s.k,mt).add(v+v[::-1],[[0,1,2],[0,2,3],[4,5,6],[4,6,7]],[[0,0],[4,0],[4,1],[0,1],[0,1],[4,1],[4,0],[0,0]],col)
def gable(s,x,y,z,w,h,deep,col=WH,top=RED):   # pediment facing the road with its little roof
    tri3(s,(x-w/2,y,z),(x+w/2,y,z),(x,y,z+h),'plain',tuple(.93*np.array(col)))
    for e in(-1,1):quad2(s,[(x+e*(w/2+.5),y-.5,z-.3),(x+e*(w/2+.5),y+deep,z-.3),(x,y+deep,z+h+.15),(x,y-.5,z+h+.15)],'tin',top)
def hip(s,x,y,z,a,b,h,col=RED,k=0.):   # four-sided roof, k: how much of it is flat on top
    q=[(x-a/2,y-b/2,z),(x+a/2,y-b/2,z),(x+a/2,y+b/2,z),(x-a/2,y+b/2,z)];r=[(x+(p[0]-x)*k,y+(p[1]-y)*k,z+h) for p in q]
    for i in range(4):
        if k:quad2(s,[q[i],q[(i+1)%4],r[(i+1)%4],r[i]],'tin',col)
        else:tri3(s,q[i],q[(i+1)%4],r[i],'plain',col)
def board(g,LM,a,sd,id_,w=7.5):   # sign by the service road for a place further back, for both directions
    s=LM.Site(g,a,sd*(lim(g,a,sd)+.4))
    for face,d in(('west',-.12),('east',.12)):label(s,id_,d,0,4.1,w,face)
    for y in(-w*.42,w*.42):s.box(0,y,-.4,.16,.16,5.4,'plain',(.45,.46,.47))
def lim(g,a,sd):i=int(np.searchsorted(g.sta,a));return float((g.SL if sd>0 else g.SR_)[i]+g.SW+1.6)
# ---------- hospitals
def hospitals(g,LM):
    s=LM.Site(g,277.1,-50);c=(.86,.87,.88);h=block(s,-25,25,0,26,4,c);block(s,-22,-4,5,20,1,c,z0=h)   # grey-white with a dark blue fascia
    s.box(0,-.6,3.7,51,1.2,1.7,'plain',(.05,.10,.32));s.box(-10,-3.2,3.3,11,6.4,.45,'plain',(.07,.14,.42));[s.box(x,-6,-.5,.35,.35,3.9,col=(.85,.85,.86)) for x in(-15,-5)]
    s.quad([(-25,-.06,0),(25,-.06,0),(25,-.06,3.7),(-25,-.06,3.7)],'glassw',((0,0),(6,0),(6,.5),(0,.5)),(.30,.36,.46));roof(s,'prarthana',2,.6,h,26);roof(s,'prarthana',-24.4,13,h,20,'west')
    s=LM.Site(g,238.1,-70);c=(.80,.82,.84);h=block(s,-30,30,0,13,6,c);m=(.55,.10,.15)   # long grey side with maroon fins, a red, white and blue end
    for x in np.arange(-26,31,8.):s.box(x,-.2,3.4,.55,.5,h-3.4,'plain',m)
    s.box(0,6.5,h-.05,61,14,.6,'plain',m);s.box(33,7,-1,6,7,h+4.5,'plain',(.74,.22,.21));s.box(33,7,h+3.5,7,8,2.4,col=WH)
    for y,w,q in((1.2,2.6,(.80,.24,.22)),(3.7,2.4,WH),(6.5,3.2,(.10,.27,.50)),(9.3,2.4,WH),(11.8,2.6,(.80,.24,.22))):
        s.box(-30.1,y,3.3,.35,w-.04,h-2.6 if q!=WH else h-1.6,'plain',q)
        for z in np.arange(4.4,h,1.1):s.box(-30.3,y,z,.1,w-.04,.07,'plain',tuple(.72*np.array(q)))
    roof(s,'critical',-30.2,6.5,h+.6,17,'west');roof(s,'critical',4,.3,h+.6,28)
    s=LM.Site(g,366.75,-46);h=block(s,-25,25,0,26,14,(.60,.68,.76),'glassw',3.2)   # glass tower with a cream band and a round grey corner
    s.box(5,-.35,0,3.6,1.1,h+1,col=(.93,.76,.60));s.box(25.2,12,0,1.,5,h,col=(.93,.76,.60));LM.cone(s.g.get('lm',s.k,'slab'),s.w(-24,2),[(4.6,s.z-1.5),(4.6,s.z+h-3),(4.2,s.z+h-2.6),(0,s.z+h-2.6)],(.66,.68,.70),20)
    for z in np.arange(3,h-4,1.6):LM.cone(s.g.get('lm',s.k,'plain'),s.w(-24,2),[(4.72,s.z+z),(4.72,s.z+z+.18)],(.45,.47,.50),20)
    s.box(0,-4,4.2,20,8,.6,col=(.90,.90,.90));[s.box(x,-7.4,-.5,.6,.6,4.8,col=(.88,.88,.88)) for x in(-9,-3,3,9)];roof(s,'healthcity',0,.4,h,34);roof(s,'healthcity',-24.6,13,h,22,'west');roof(s,'healthcity',24.6,13,h,22,'east')
    s=LM.Site(g,365.35,-58);h=block(s,-30,29,0,34,6,(.95,.84,.72))
    for z in np.arange(3.1,h-1,3.3):s.box(-.5,17,z,59.7,34.7,.3,col=(.83,.55,.47))
    s.box(0,-.4,h-3.2,30,.5,3.3,'plain',(.07,.24,.49));label(s,'metro',0,-.7,h-3.,29);label(s,'metro',-30.4,16,h-3.,28,'west')
    s=LM.Site(g,87.5,230);h=block(s,-34,34,0,38,6,(.90,.94,.96));block(s,-8,8,-3,8,6,(.45,.66,.74),'glassw',3.4);s.box(0,19,h-3.2,68.6,38.6,.5,'plain',(.05,.42,.46));s.box(0,-3.4,h+.2,44,.4,4.6,'plain',(.04,.43,.47));label(s,'excel',0,-3.7,h+.4,43);board(g,LM,88.6,1,'excel')
    s=LM.Site(g,51.7,-136);h=block(s,-20,20,0,20,10,(.96,.93,.87),fh=3.2)
    for z in(h-3.6,h-.5):hip(s,0,10,z,43,23,1.1,(.66,.16,.14),.92)
    roof(s,'akanksha',0,.2,h+.5,30);roof(s,'akanksha',-19.8,10,h+.5,18,'west')
    s=LM.Site(g,105.2,-lim(g,105.2,-1)-1.5);h=block(s,-9,9,0,12,3,(.93,.90,.84));s.box(0,-.2,3.4,16,.4,1.9,'plain',(.55,.11,.17));label(s,'kidney',0,-.45,3.5,14.5);label(s,'kidney',-9.2,6,6.9,10,'west')
    s=LM.Site(g,329.,176);h=block(s,-21,21,0,18,5,WH);[s.box(0,9,z,42.8,18.8,.5,'plain',(.14,.36,.62)) for z in np.arange(3.1,h,3.3)];s.box(0,-.2,h,37,.4,3.8,'plain',(.955,.95,.92));label(s,'nethralaya',0,-.45,h+.1,36);board(g,LM,329.7,1,'nethralaya')
    s=LM.Site(g,-18.9,108);h=block(s,-12,12,0,11,2,WH);s.box(0,-.2,3.2,18,.4,2.,'plain',(.955,.95,.92));label(s,'phc',0,-.45,3.4,14)
# ---------- Royal Global University: cream and maroon, a portico in the middle; it stands above the trees seen from the ISBT flyover
def campus(g,LM):
    s=LM.Site(g,181.05,-240);c=(.96,.89,.77);m=(.50,.12,.12);hw=0
    for x0,x1 in((-66,-20),(20,66)):hw=block(s,x0,x1,5,29,9,c,fh=3.4)
    h=block(s,-22,22,0,32,11,c,fh=3.4)
    for z in np.arange(3.3,h-1,6.8):s.box(0,16,z,44.7,32.7,.55,'plain',m)
    for z in np.arange(3.3,hw-1,6.8):s.box(0,17,z,132.7,24.7,.55,'plain',m)
    for x in np.arange(-15,15.1,6.):LM.cone(s.g.get('lm',s.k,'slab'),s.w(x,-4.5),[(1.5,s.z-1.),(1.5,s.z+.9),(1.,s.z+1.2),(.82,s.z+17.4),(1.3,s.z+18.2)],(.97,.93,.86),14)
    s.box(0,-2.6,18.,35,5.6,2.3,col=(.97,.92,.83));s.box(0,-5.5,18.2,35.2,.2,.4,'plain',m);gable(s,0,-5.4,20.3,35,6.4,5.4,(.97,.92,.83),(.62,.26,.20))
    roof(s,'rgu',0,.5,h,66);roof(s,'rgu',-65.6,17,hw,24,'west');roof(s,'rgu',65.6,17,hw,24,'east')
    for x in(-27.5,27.5):s.box(x,2,hw-1,12,3.,h-hw+1.4,col=c)   # shoulders that carry the ends of the name
    for x in(-52,-36,36,52):gable(s,x,4.7,hw,9,2.8,3,c,(.62,.26,.20))
# ---------- the state office of the BJP: six white storeys, red roof edges and gables, tall dark blue windows
def office(g,LM):
    s=LM.Site(g,317.3,70);H=block(s,-24,22,0,36,6,WH,fh=3.7,bay=3.4)
    for x in np.linspace(-3.4,17.4,7):s.box(x,-.12,4.4,1.7,.5,13.2,'plain',(.07,.12,.20));s.box(x+1.72,-.25,3.8,.7,.8,14.4,'plain',(.90,.90,.89))
    s.box(-1,18,18.2,47.6,37.6,.6,col=WH);hip(s,-1,18,H-.6,48.6,38.6,2.4,RED,.86)
    s.wall(-20.5,-7.5,-2.,1,-1.5,H,'office',WH,3.25,14.8);gable(s,-14,-2.1,H,14.5,6.,9);gable(s,18.6,-.7,H,8,3.4,7)
    q=[[*s.w(-14+1.1*math.cos(a),-2.25),s.z+H+2.1+1.1*math.sin(a)] for a in np.linspace(0,math.tau,17)[:-1]];s.g.get('lm',s.k,'plain').add(q,[(0,i,i+1) for i in range(1,15)],None,(.62,.20,.14))   # plain medallion
    for y in(9,27):   # gables of the west side, which those coming from Jalukbari see first
        tri3(s,(-24.4,y-5.5,H),(-24.4,y+5.5,H),(-24.4,y,H+4.4),'plain',(.90,.90,.89));[quad2(s,[(-24.9,y+e*6,H-.3),(-17,y+e*6,H-.3),(-17,y,H+4.6),(-24.9,y,H+4.6)],'tin',RED) for e in(-1,1)]
    label(s,'bhawan',7,-1.,18.9,20);label(s,'bhawan',-24.7,18,18.9,22,'west');s.box(-14,-5,4.,12,6.4,.6,'plain',(.90,.90,.89));[s.box(x,-7.6,-1,.8,.8,5.2,'plain',(.90,.90,.89)) for x in(-19,-9)]
    f=LM.Site(g,317.4,lim(g,317.4,1)+1.);f.box(-2,0,-.5,86,.3,1.9,'plain',(.86,.86,.86))   # compound wall with brick-red pillars, gatehouse
    for x in np.arange(-45,42,5.8):f.box(x,0,-.5,.7,.7,2.6,'plain',(.56,.24,.15))
    f=LM.Site(g,318.6,lim(g,318.6,1)+4.);[f.box(x,0,-.5,1.7,5.,6.4,'plain',(.88,.88,.87)) for x in(-3.9,3.9)];f.box(0,0,5.,9.5,5.,1.7,'plain',(.88,.88,.87));hip(f,0,0,6.6,12.,7.6,2.4,RED,.45);f.box(0,0,8.8,4.8,3.,1.3,'plain',(.88,.88,.87));hip(f,0,0,10.,6.6,4.8,1.9,RED,0.);label(f,'bjp',0,-2.55,5.3,8.6);label(f,'bjp',-4.8,0,3.2,4.6,'west')
# ---------- Rongmon at the turning to the Games Village
def games(g,LM):
    r=np.random.default_rng(33);o=lim(g,309.6,-1);LM.pave(g,309.15,310.45,-o-.4,-o-22,'side',.05,(.98,.92,.84));s=LM.Site(g,309.55,-o-7.5);c=(.95,.93,.88);m=s.g.get('lm',s.k,'slab')
    for R,a,b,q in((5.2,-.8,.45,(.80,.30,.24)),(4.4,.45,.75,c),(3.,.75,1.15,(.80,.30,.24))):LM.cone(m,s.o,[(R,s.z+a),(R,s.z+b),(0,s.z+b)],q,28)
    s.box(0,0,1.1,4.6,3.6,1.9,'plain',(.90,.88,.82));s.box(0,0,2.95,5.,4.,.25,col=(.80,.30,.24));label(s,'rongmon',0,-1.86,1.55,4.3);label(s,'rongmon',-2.36,0,1.7,3.3,'west');label(s,'rongmon',2.36,0,1.7,3.3,'east')
    for a in np.arange(0,math.tau,.21):g.prop('shrub',s.o+np.array([math.cos(a),math.sin(a)])*3.75,s.z+.7,a,r.uniform(.45,.65),k=s.k)
    if g.mine(s.k):   # turned a little towards those coming from Jalukbari
        import rhino;a=.35;f=-s.n*math.cos(a)-s.t*math.sin(a);X=np.array([-f[1],f[0]]);z=3.7;m=g.get('st',s.k,'plain')
        for v,t,col in rhino.parts():p=s.o+(v[:,[0]]*X-v[:,[1]]*f)*z;m.add(np.c_[p,v[:,2]*z+s.z+3.2],t,None,col)
    f=LM.Site(g,310.12,-o-5.)   # entrance arch
    for x in(-6.6,6.6):f.box(x,0,-.5,1.5,1.5,7.6,col=c);f.box(x,0,7.1,1.9,1.9,.4,col=(.80,.30,.24))
    f.box(0,0,5.3,13.4,1.,1.7,'plain',(.55,.11,.17));label(f,'games',0,-.53,5.55,12.)
    for a,o_,n,w in((313.25,-262,18,22),(312.65,-318,18,22),(314.35,-306,16,24)):   # the towers behind it
        t=LM.Site(g,a,o_);h=block(t,-w/2,w/2,0,20,n,(.95,.91,.83),'flats',3.1,bay=2.8)
        for x in(-w/6,w/6):t.box(x,-.25,0,1.5,.6,h,col=(.80,.52,.40))
        t.box(0,10,h,8,7,4.,col=(.93,.90,.84))
def build(g,LM):hospitals(g,LM);campus(g,LM);office(g,LM);games(g,LM)
