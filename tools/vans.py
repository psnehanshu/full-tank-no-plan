"""Vans in the traffic: the Mrityunjoy 108 ambulance (a Force Traveller as the 108 service of Assam drives them, 3.35 m wheelbase; side measured in a press photo) and the Tata Magic shared taxi.
Bodies from loaf.py, lettering from the sheet veh.png (places in veh.json, drawn by textures.js).  models.py calls build(globals())."""
import json,math,os,numpy as np
from mathutils import Vector
from loaf import *
SHEET=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'veh.json')))
def uv(n,mirror=False):x,y,w,h=SHEET[n];x,y,w,h=(v/1024 for v in(x,y,w,h));return (x+w,y,x,y+h) if mirror else (x,y,x+w,y+h)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(max(0.,min(1.,(x-a)/(b-a))))
def sweep(bm,path,sec,mi,close=True):   # a bar: path (x, y) or (x, y, dz) in plan, section (outwards, z)
    P=[Vector((p[0],p[1],p[2] if len(p)>2 else 0)) for p in path];R=[]
    for i,p in enumerate(P):
        t=P[min(i+1,len(P)-1)]-P[max(i-1,0)];n=Vector((t.y,-t.x,0)).normalized();R.append([bm.verts.new((p.x+n.x*o,p.y+n.y*o,p.z+z)) for o,z in sec])
    m=len(sec)
    for a,b in zip(R,R[1:]):
        for i in range(m if close else m-1):f=bm.faces.new((a[i],b[i],b[(i+1)%m],a[(i+1)%m]));f.material_index=mi
    if close:bm.faces.new(R[0]).material_index=mi;bm.faces.new(R[-1][::-1]).material_index=mi
def both(P):return P+[(-p[0],*p[1:]) for p in P[::-1] if abs(p[0])>1e-6]
def build(M):
    bmesh,box,ball,tube,empty,obj=(M[k] for k in('bmesh','box','ball','tube','empty','obj'));ambulance(M);magic(M);lorries(M)
def ambulance(M):
    bmesh,box,ball,tube,empty,obj=(M[k] for k in('bmesh','box','ball','tube','empty','obj'))
    MT=['paint','glass','dark','lamp','tail','chrome','amber','ambred','ambblue','frost','plate','sirenr','sirenb','veh'];I={m:i for i,m in enumerate(MT)};bm=bmesh.new();U=bm.loops.layers.uv.new('UVMap')
    def warp(x,y,z):
        q=abs(x)/.985;k=1-.055*ss(1.25,2.5,z)-.10*ss(1.7,2.42,y)**2-.05*ss(-2.2,-2.9,y)**2;f=ss(1.0,2.0,y);return (x*k,y-.10*f*q**2.4+.05*ss(-2.3,-2.8,y)*q**2.4,z-.05*ss(2.1,2.5,z)*q**2-.03*ss(1.9,2.3,y)*ss(1.1,1.4,z)*q**2)
    B=Loaf(bm,MT,[(2.28,.40),(2.375,.47,.05),(2.395,.70,.08),(2.395,1.13,.05),(2.35,1.22,.07),(1.97,1.42,.05),(1.55,2.16,.05),(1.44,2.235,.05),(1.38,2.28,.05),(1.02,2.475,.16),(.45,2.52,.3),(-2.30,2.52,.20),(-2.60,2.37,.12),(-2.655,2.24,.04),(-2.79,1.62,.3),(-2.87,1.02,.3),(-2.885,.62,.05),(-2.86,.42)],
        .985,lambda y,z:.13 if z>2.26 else .055 if y>0 else .06,[(1.675,.36,.455),(-1.675,.36,.445)],.42,warp,uv=U)
    # the nose
    B.end([(-.985,1.055),(.985,1.055),(.985,1.15),(-.985,1.15)],'ambblue');B.end([(-.985,.655),(.985,.655),(.985,.715),(-.985,.715)],'ambred')
    B.end([(-.985,.895),(.985,.895),(.985,1.05),(-.985,1.05)],'dark')
    for z in(.925,.955,.985,1.015):B.end([(-.50,z-.003),(.50,z-.003),(.50,z+.003),(-.50,z+.003)],'frost')
    for a in(-.46,-.15,.16):
        for z in(.755,.782,.809,.836):B.end([(a,z-.010),(a+.29,z-.010),(a+.29,z+.010),(a,z+.010)],'dark')
    for e in(-1,1):
        B.end(rrect(*sorted((e*.55,e*.72)),.912,1.035,.02),'lamp');B.end([(e*x,z) for x,z in((.755,.90),(.985,.90),(.985,1.045),(.755,1.045))][::e],'amber');B.end(rrect(*sorted((e*.70,e*.74)),.76,.82,.01),'chrome')
        B.side([(2.40,.90),(2.17,.90),(2.145,1.045),(2.40,1.045)],'amber')
    B.end(rpoly([(-.795,1.475),(.795,1.475),(.70,2.105),(-.70,2.105)],.075),'glass',frame='dark',grown=.028)
    for a in(-.55,.18):B.end(rrect(a,a+.37,1.385,1.405,.008,1),'dark')
    # the tail: two doors with windows, lamps
    B.end([(-.985,.645),(.985,.645),(.985,.715),(-.985,.715)],'ambred',True);B.end([(-.985,.76),(.985,.76),(.985,.95),(-.985,.95)],'ambblue',True);B.end([(-.985,2.27),(.985,2.27),(.985,2.35),(-.985,2.35)],'ambblue',True)
    for e in(-1,1):B.end(rrect(*sorted((e*.09,e*.70)),1.56,2.06,.06),'frost',True,frame='dark');B.end(rrect(*sorted((e*.80,e*.90)),.98,1.15,.015),'tail',True);B.end(rrect(*sorted((e*.80,e*.90)),1.16,1.25,.015),'amber',True)
    B.end([(-.004,.45),(.004,.45),(.004,2.20),(-.004,2.20)],'dark',True)
    # flanks
    for e in(-1,1):
        B.side([(2.5,1.055),(1.70,1.145),(.72,1.25),(-2.28,1.25),(-2.80,.76),(-3.,.60),(-3.,.84),(-2.95,.88),(-2.34,1.42),(.80,1.42),(1.70,1.265),(2.5,1.15)],'ambblue',only=e)
        B.side([(-1.00,2.7),(-1.30,2.7),(-2.00,2.03),(-2.52,1.62),(-3.,1.21),(-3.,1.02),(-2.30,1.60),(-2.0,1.86)],'ambblue',only=e);B.side([(3,2.27),(3,2.35),(-3,2.35),(-3,2.27)],'ambblue',only=e);B.side([(3,2.222),(3,2.234),(-3,2.234),(-3,2.222)],'dark',only=e)
        B.side([(1.34,.565),(1.24,.3),(-1.30,.3),(-1.30,.565)],'ambblue',only=e);B.side([(-2.15,.3),(-2.15,.60),(-2.70,.60),(-2.70,.3)],'ambblue',only=e)
        for a,b in((1.34,.43),(-.58,-1.33),(-2.12,-3.)):B.side([(a,.605),(b,.605),(b,.685),(a-.03,.685)],'ambred',only=e)
        B.side([(2.5,.655),(2.01,.655),(2.05,.715),(2.5,.715)],'ambred',only=e)
        B.side(rpoly([(1.325,1.52),(.855,1.56),(.845,2.07),(1.335,2.07)],.05),'glass','dark',.022,e);B.side(rpoly([(1.60,1.45),(1.375,1.50),(1.375,2.06),(1.49,2.03)],.05),'glass','dark',.022,e);B.side(rrect(-2.46,-2.01,1.55,2.05,.05),'frost','dark',.024,e)
        B.side(strip([(1.70,.86),(1.70,1.45),(1.52,2.09),(1.48,2.135),(.79,2.15),(.755,2.12),(.70,1.30),(.70,.44)],.009),'dark',only=e);B.side([(.68,.90),(-2.8,.90),(-2.8,.907),(.68,.907)],'frost',only=e)
        B.side(rrect(-2.27,-2.15,1.03,1.085,.01),'dark',only=e);B.side(rrect(.79,.95,1.325,1.35,.01),'dark',only=e);B.side(rrect(1.86,1.90,.94,.965,.01),'ambred',only=e);B.side(rrect(-1.28,-1.22,.93,.99,.02),'dark',only=e)
    B.build('paint',(1.25,1.5,1.75,2.0,2.35,2.45));bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0006)
    for e in(-1,1):
        B.decal(e,.68,-.90,1.265,1.405,uv('band'));B.decal(e,-.92,-1.90,1.07,2.03,uv('box108'),n=2,skew=lambda z:-.07*(2.03-z));B.decal(e,.37,-.31,1.485,2.165,uv('emblem'));B.decal(e,.43,-.44,1.01,1.235,uv('mrityu'));B.decal(e,.42,.02,.69,.86,uv('emri'));B.decal(e,-.18,-.52,.66,.93,uv('nrhm'));B.decal(e,.50,-1.20,.44,.535,uv('emrilong'))
    B.face(-.34,.34,1.155,1.225,uv('ambulance',True),n=4);B.face(-.14,.14,.93,1.0,uv('force'),n=2,o=.012);B.face(-.62,.62,1.13,1.34,uv('amb108'),True,n=6);B.face(-.55,.55,2.10,2.215,uv('ambulance'),True,n=6)
    # bumpers, light bar on its sloping board, air conditioner, lamps along the roof
    c=[(.98,2.02),(.985,2.18),(.965,2.28),(.90,2.345),(.72,2.385),(.38,2.405),(0,2.41)];sweep(bm,both(c)[::-1],[(-.02,.42),(.055,.42),(.075,.47),(.075,.60),(.055,.645),(-.02,.645)],I['paint']);sweep(bm,both(c)[::-1],[(.0,.40),(.05,.40),(.05,.43),(.0,.43)],I['dark'])
    box(bm,(0,2.49,.52),(.50,.012,.12),I['plate'])
    for e in(-1,1):box(bm,(e*.86,-2.91,.58),(.24,.16,.12),I['paint'])
    box(bm,(0,-2.90,.50),(1.5,.10,.10),I['dark']);box(bm,(0,-2.925,.62),(.50,.012,.11),I['plate'])
    S=[(1.56,2.27,.66),(1.16,2.47,.62),(1.13,2.56,.62),(1.50,2.38,.66)]   # the board
    V=[[bm.verts.new((e*w,y,z)) for y,z,w in S] for e in(-1,1)]
    for i in range(4):bm.faces.new((V[0][i],V[0][(i+1)%4],V[1][(i+1)%4],V[1][i])).material_index=0
    for v in V:bm.faces.new(v).material_index=0
    q=[bm.verts.new(p) for p in((.50,1.566,2.283),(-.50,1.566,2.283),(-.50,1.508,2.372),(.50,1.508,2.372))];f=bm.faces.new(q);f.material_index=I['veh'];u=uv('ambulance',True)
    for l,(a,b) in zip(f.loops,((0,3),(2,3),(2,1),(0,1))):l[U].uv=(u[a],1-u[b])
    for e,m in((-1,'sirenb'),(1,'sirenb')):box(bm,(e*.37,1.335,2.50),(.48,.24,.12),I[m],-.45)
    box(bm,(0,1.335,2.50),(.25,.22,.115),I['frost'],-.45)
    P=[(.95,2.50,.50),(.86,2.60,.52),(.80,2.77,.50),(.10,2.79,.50),(-.22,2.60,.56),(-.30,2.50,.56)];V=[[bm.verts.new((e*w,y,z)) for y,z,w in P] for e in(-1,1)]
    for i in range(5):bm.faces.new((V[0][i],V[0][i+1],V[1][i+1],V[1][i])).material_index=0
    for v in V:bm.faces.new(v).material_index=0
    q=[bm.verts.new(p) for p in((.43,.862,2.615),(-.43,.862,2.615),(-.43,.812,2.745),(.43,.812,2.745))];bm.faces.new(q).material_index=I['dark']
    for e in(-1,1):
        for y,m in((.65,'sirenr'),(-.64,'frost'),(-2.14,'amber')):box(bm,(e*.895,y,2.415),(.07,.15,.13),0);box(bm,(e*.935,y,2.415),(.02,.11,.095),I[m])
        tube(bm,(e*.95,1.60,1.36),(e*1.06,1.64,1.40),.014,I['dark'],6);tube(bm,(e*.95,1.56,1.68),(e*1.06,1.62,1.66),.014,I['dark'],6);box(bm,(e*1.07,1.60,1.53),(.16,.07,.29),I['dark']);box(bm,(e*1.07,1.56,1.53),(.13,.01,.25),I['glass'])
        box(bm,(e*.93,.45,.36),(.14,.55,.03),I['dark'])
        for y in(1.10,-2.15):box(bm,(e*.82,y,.33),(.24,.02,.30),I['dark'])
    ball(bm,(0,-2.1,2.56),(.07,.07,.075),I['sirenb']);tube(bm,(-.55,1.99,1.475),(-.05,1.915,1.56),.009,I['dark'],5);tube(bm,(.10,1.99,1.475),(.60,1.90,1.56),.009,I['dark'],5)
    box(bm,(0,-.25,.60),(1.50,5.0,.42),I['dark']);r=empty('amb');obj('amb_body',bm,MT,r,angle=40,bevel=None)
    for i,(x,y) in enumerate(((-1,1.675),(1,1.675),(-1,-1.675),(1,-1.675))):M['wheel'](f'amb_w{i}',r,x*.84,y,.36,.20)
def magic(M):   # Tata Magic: 3.79 x 1.50 x 1.87 m, 2.10 m wheelbase; steel sides, black canvas above with clear plastic windows, rack on the roof, passengers inside
    bmesh,box,ball,tube,empty,obj=(M[k] for k in('bmesh','box','ball','tube','empty','obj'))
    MT=['paint','glass','dark','lamp','tail','chrome','amber','clear','canvas','plate','seat','veh'];I={m:i for i,m in enumerate(MT)};bm=bmesh.new();U=bm.loops.layers.uv.new('UVMap')
    def warp(x,y,z):
        q=abs(x)/.745;k=1-.115*ss(.95,2.05,z)-.07*ss(1.2,1.95,y)**2;f=ss(.9,1.75,y);return (x*k,y-.13*f*q**2.5+.02*ss(-1.6,-1.85,y)*q**2.5,z-.035*ss(1.6,1.9,z)*q**2)
    B=Loaf(bm,MT,[(1.86,.40),(1.90,.50,.05),(1.91,.78,.10),(1.885,.98,.08),(1.845,1.10,.05),(1.44,1.745,.06),(1.36,1.82,.07),(1.05,1.865,.2),(.56,1.875,.05),(.535,1.865,.01),(-1.62,1.88,.05),(-1.835,1.86,.07),(-1.865,1.07,.03),(-1.875,.42)],.745,lambda y,z:.10 if z>1.7 else .055,[(1.05,.27,.365),(-1.05,.27,.36)],.40,warp,n=3,arc=3,uv=U)
    B.end(rpoly([(-.635,1.135),(.635,1.135),(.555,1.69),(-.555,1.69)],.07),'clear',frame='dark',grown=.022)
    B.end(rrect(-.37,.37,.735,.80,.02),'dark');B.end(rrect(-.33,.33,.60,.675,.02),'dark');B.end([(-.37,.765),(.37,.765),(.37,.774),(-.37,.774)],'paint')
    for e in(-1,1):B.end(rrect(*sorted((e*.60,e*.67)),.86,.93,.033),'amber')
    # the back: canvas with one big window above the tailgate
    B.end(rpoly([(-.50,1.18),(.50,1.18),(.47,1.68),(-.47,1.68)],.06),'clear',True)
    for e in(-1,1):B.end(rrect(*sorted((e*.60,e*.68)),.70,.86,.01),'tail',True);B.end(rrect(*sorted((e*.60,e*.68)),.87,.95,.01),'amber',True)
    B.end([(-.46,.70),(.46,.70),(.46,.706),(-.46,.706)],'dark',True)
    C=[(.535,2.2),(-2.2,2.2),(-2.2,1.07),(.535,1.055)]
    for e in(-1,1):
        B.side(C,'canvas',only=e);B.side(rpoly([(-.97,1.20),(-1.60,1.21),(-1.58,1.73),(-.97,1.73)],.05),'clear',only=e);B.side(rpoly([(.10,1.19),(.43,1.18),(.43,1.73),(.10,1.73)],.05),'clear',only=e)
        B.side(rpoly([(-.03,1.075),(-.83,1.085),(-.83,1.77),(-.03,1.77)],.02),None,only=e)   # the open door hole
        B.side(rpoly([(1.66,1.10,.05),(1.62,1.07,.05),(1.33,1.215,.15),(1.05,1.29,.1),(.84,1.30,.05),(.86,1.72,.06),(1.33,1.70,.09),(1.50,1.47,.1)],.05),'clear','dark',.018,e)
        B.side(strip([(1.60,.44),(1.70,.62),(1.715,1.03),(1.66,1.20),(1.52,1.53),(1.36,1.755),(.76,1.775),(.72,1.72),(.72,.80),(.68,.66)],.008),'dark',only=e);B.side(strip([(.56,1.9),(.56,.3)],.008),'dark',only=e)
        B.side(strip([(-.03,1.06),(-.03,.46),(-.62,.46),(-.70,.60),(-.84,.72),(-.84,1.06)],.008),'dark',only=e);B.side([(.52,.60),(-.66,.60),(-.66,.606),(.52,.606)],'dark',only=e)
        B.side(rrect(.76,.88,1.155,1.185,.01),'dark',only=e);B.side(rrect(-.18,-.07,.965,.99,.01),'dark',only=e);B.side(rrect(.60,.635,.965,.995,.012),'amber',only=e)
    B.build('paint',(1.3,1.5,1.7),'dark');z=B.I
    Q=[p+n*.05 for p,n in zip(B.P,B.N)]   # dark lining inside nose, roof and tail, open at the windows
    for p,q in zip(Q,Q[1:]):
        m=(p[1]+q[1])/2
        if 1.13<m<1.69 or abs(p[1]-q[1])+abs(p[0]-q[0])<.02:continue
        for x0,x1 in((-.68,-.52),(-.52,-.34),(-.34,0),(0,.34),(.34,.52),(.52,.68)):f=bm.faces.new([bm.verts.new(warp(*x)) for x in((x0,*p),(x0,*q),(x1,*q),(x1,*p))]);f.material_index=I['dark']
    ca=I['canvas'];pa=I['paint']
    for f in bm.faces:   # roof and back of the passenger part are canvas as well
        c=f.calc_center_median()
        if f.material_index==pa and c.y<.53 and c.z>1.07:f.material_index=ca
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0006)
    c=[(.735,1.66),(.74,1.78),(.70,1.86),(.55,1.915),(.28,1.935),(0,1.94)];sweep(bm,both(c)[::-1],[(-.03,.36),(.035,.36),(.05,.41),(.05,.50),(.03,.55),(-.03,.55)],I['dark']);box(bm,(0,1.995,.455),(.46,.012,.10),I['plate'])
    box(bm,(0,-1.92,.44),(1.36,.09,.12),I['dark']);box(bm,(0,-1.975,.56),(.40,.012,.09),I['plate'])
    for e in(-1,1):
        p=B.at(e*.56,.70);q=p+Vector((0,.012,0));R=[bm.verts.new((q.x+.072*math.cos(a*math.tau/14),q.y-.0,q.z+.085*math.sin(a*math.tau/14))) for a in range(14)];c_=bm.verts.new((q.x,q.y+.028,q.z));O=[bm.verts.new((q.x+(v.co.x-q.x)*1.18,p.y-.03,q.z+(v.co.z-q.z)*1.16)) for v in R]
        for i in range(14):j=(i+1)%14;f=bm.faces.new((R[i],c_,R[j]));f.material_index=I['lamp'];f.smooth=True;f=bm.faces.new((R[i],R[j],O[j],O[i]));f.material_index=I['chrome'];f.smooth=True
        tube(bm,(e*.68,1.55,1.12),(e*.80,1.60,1.16),.012,I['dark'],5);box(bm,(e*.83,1.60,1.27),(.13,.05,.22),I['dark']);box(bm,(e*.83,1.572,1.27),(.10,.01,.18),I['glass'])
        for y in(.68,-1.43):box(bm,(e*.62,y,.28),(.18,.015,.22),I['dark'])
    for a in(-.40,.10):tube(bm,(a,1.86,1.13),(a+.34,1.79,1.24),.008,I['dark'],4)
    B.face(-.20,.20,.87,.95,uv('tatabig'),n=3,o=.006);B.face(-.60,-.36,.965,1.02,uv('tata',0),n=2,o=.006) if 0 else None;B.face(-.28,.28,.84,.98,uv('magic'),True,n=2);[B.decal(e,.50,.16,.86,.95,uv('magic')) for e in(-1,1)]
    # inside: floor, benches, steering wheel
    box(bm,(0,-.15,.46),(1.36,3.3,.08),I['dark']);box(bm,(0,1.0,.66),(1.30,.42,.32),I['seat']);box(bm,(0,.74,1.03),(1.28,.10,.50),I['seat'],-.15);box(bm,(0,.58,1.16),(1.24,.02,1.36),I['dark'])
    for y in(-.30,-1.25):box(bm,(0,y,.80),(1.26,.40,.10),I['seat']);box(bm,(0,y-.24,1.05),(1.26,.08,.46),I['seat'],-.15);box(bm,(0,y,.62),(1.1,.30,.26),I['dark'])
    ring=[(.34+.17*math.cos(a*math.tau/10),1.47-.10*math.sin(a*math.tau/10),1.13+.14*math.sin(a*math.tau/10)) for a in range(11)]
    for a,b in zip(ring,ring[1:]):tube(bm,a,b,.012,I['dark'],4)
    rk=bmesh.new()
    for zr in(1.98,2.10):
        P=[(.56,.44),(.60,.36),(.60,-1.66),(.54,-1.76)];P=P+[(-x,y) for x,y in P[::-1]];
        for a,b in zip(P,P[1:]+P[:1]):tube(rk,(a[0],a[1],zr),(b[0],b[1],zr),.013,I['dark'],5)
    for e in(-1,1):
        for y in(.30,-.35,-1.0,-1.62):tube(rk,(e*.60,y,2.10),(e*.57,y,1.84),.011,I['dark'],4)
    for i in range(6):tube(rk,(-.60,.30-i*.385,1.98),(.60,.30-i*.385,1.98),.010,I['dark'],4)
    box(bm,(0,-.05,.36),(1.0,3.3,.14),I['dark']);r=empty('magic');obj('magic_body',bm,MT,r,angle=40,bevel=None);obj('magic_rack',rk,MT,r)
    for i,(x,y) in enumerate(((-1,1.05),(1,1.05),(-1,-1.05),(1,-1.05))):M['wheel'](f'magic_w{i}',r,x*.655,y,.268,.15)
def lorry_cab(M,bm,MT):   # the flat-nosed Tata lorry
    box,tube=M['box'],M['tube'];I={m:i for i,m in enumerate(MT)};U=bm.loops.layers.uv['UVMap']
    def warp(x,y,z):q=abs(x)/1.2;return (x*(1-.035*ss(1.7,2.8,z)),y-.10*ss(3.4,4.3,y)*q**2.6,z-.04*ss(2.5,2.85,z)*q**2)
    B=Loaf(bm,MT,[(4.28,.62),(4.32,.80,.05),(4.33,1.58,.05),(4.28,1.70,.05),(4.10,2.60,.05),(4.02,2.79,.12),(2.42,2.86,.10),(2.34,2.70,.05),(2.34,.62)],1.2,.07,[(3.1,.5,.64)],.62,warp,n=2,arc=2,uv=U,across=(-.6,.6))
    B.end(rpoly([(-1.06,1.79),(1.06,1.79),(1.01,2.53),(-1.01,2.53)],.07),'glass',frame='dark',grown=.03);B.end(rrect(-.82,.82,1.06,1.50,.05),'dark')
    for z in(1.13,1.20,1.27):B.end([(-.76,z-.008),(.76,z-.008),(.76,z+.008),(-.76,z+.008)],'frost')
    for e in(-1,1):
        B.end(rrect(*sorted((e*.88,e*1.08)),1.20,1.32,.02),'amber')
        B.side(rpoly([(4.03,1.80),(3.14,1.80),(3.14,2.50),(3.93,2.50)],.05),'glass','dark',.025,e);B.side(rpoly([(3.0,1.80),(2.56,1.80),(2.56,2.50),(3.0,2.50)],.05),'glass','dark',.025,e);B.side(strip([(4.06,1.05),(4.10,1.75),(3.96,2.58),(3.08,2.60),(3.07,1.20)],.012),'dark',only=e);B.side([(4.2,1.56),(2.34,1.56),(2.34,1.60),(4.2,1.60)],'stripe',only=e);B.side(rrect(3.14,3.30,1.48,1.52,.01),'dark',only=e)
    B.build('paint',(1.9,2.3));box(bm,(0,4.36,.76),(2.36,.16,.36),I['dark']);B.face(-.33,.33,1.335,1.475,uv('tatabig'),n=2,o=.01);box(bm,(0,4.45,.72),(.52,.012,.12),I['plate'])
    for e in(-1,1):
        box(bm,(e*.86,4.445,.80),(.30,.03,.18),I['lamp']);tube(bm,(e*1.14,4.18,1.75),(e*1.36,4.24,1.80),.018,I['dark'],5);tube(bm,(e*1.14,4.05,2.45),(e*1.36,4.20,2.38),.018,I['dark'],5);box(bm,(e*1.40,4.22,2.09),(.20,.07,.56),I['dark']);box(bm,(e*1.40,4.18,2.09),(.17,.01,.50),I['glass'])
    for a in(-.75,.05):tube(bm,(a,4.27,1.80),(a+.65,4.20,2.02),.012,I['dark'],4)
    q=[bm.verts.new(p) for p in((.75,4.10,2.80),(-.75,4.10,2.80),(-.75,4.06,3.18),(.75,4.06,3.18))];f=bm.faces.new(q);f.material_index=I['veh'];u=uv('turbo')
    for l,(a,b) in zip(f.loops,((0,3),(2,3),(2,1),(0,1))):l[U].uv=(u[a],1-u[b])
    box(bm,(0,3.98,2.98),(1.56,.14,.44),0);return B
def lorries(M):   # the tanker: an oval tank in the colours of an oil company (sheet tankskin.png, one third for each of three), and the container lorry
    bmesh,box,ball,tube,empty,obj=(M[k] for k in('bmesh','box','ball','tube','empty','obj'));MT=['paint','glass','dark','lamp','tail','chrome','amber','stripe','plate','frost','veh','tankskin']
    for nm in('tanker','container'):
        I={m:i for i,m in enumerate(MT)};bm=bmesh.new();rk=bmesh.new();U=bm.loops.layers.uv.new('UVMap');lorry_cab(M,bm,MT);box(bm,(0,-.9,.98),(.95,6.8,.28),I['dark'])
        def quad(P,n,mirror=False):   # printed board: corners left bottom, right bottom, right top, left top as read
            f=bm.faces.new([bm.verts.new(p) for p in P]);f.material_index=I['veh'];u=uv(n)
            for l,(a,b) in zip(f.loops,((0,3),(2,3),(2,1),(0,1))):l[U].uv=(u[a],1-u[b])
        if nm=='tanker':
            A,BB,zc,y0,y1=1.20,.93,2.20,-4.12,2.06;K=12;ts=I['tankskin'];pt=lambda t,y,k=1:(A*k*math.sin(t),y,zc+BB*k*math.cos(t))
            def face(V,uvs):
                f=bm.faces.new(V);f.material_index=ts;f.smooth=True
                for l,w in zip(f.loops,uvs):l[U].uv=(w[0],1-w[1])
            for e in(-1,1):
                T=np.linspace(0,math.pi,K+1);R=[[bm.verts.new(pt(e*t,y)) for t in T] for y in(y0,y1)]   # upper middle to lower middle
                for i in range(K):
                    u=(704/1024,0) if e<0 else (0,704/1024);v=[(k/K)*320/1024 for k in(i,i+1)];P=[R[0][i],R[0][i+1],R[1][i+1],R[1][i]];W=[(u[0],v[0]),(u[0],v[1]),(u[1],v[1]),(u[1],v[0])]
                    face(P,W)
            for y,d in((y0,-1),(y1,1)):   # dished ends
                S=[(1,0),(.93,.07),(.72,.16),(.38,.23)];n=2*K;R=[[bm.verts.new(pt(i*math.tau/n,y+d*o,k)) for i in range(n)] for k,o in S];c=bm.verts.new((0,y+d*.25,zc));cu=lambda v:((704+160+v.co.x/A*158)/1024,(118-(v.co.z-zc)/BB*116)/1024)
                for a,b in zip(R,R[1:]):
                    for i in range(n):P=[a[i],a[(i+1)%n],b[(i+1)%n],b[i]];face(P,[cu(v) for v in P])
                for i in range(n):P=[R[-1][i],R[-1][(i+1)%n],c];face(P,[cu(v) for v in P])
            bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0006);bmesh.ops.recalc_face_normals(bm,faces=[f for f in bm.faces if f.material_index==ts]);zr=zc+BB
            for e in(-1,1):   # railing, pipe, guards
                for z,o in((zr+.16,.52),(zr+.32,.52)):tube(rk,(e*o,1.95,z),(e*o,-4.0,z),.018,0,5)
                for i in range(7):tube(rk,(e*.52,1.95-i*.99,zr-.10),(e*.52,1.95-i*.99,zr+.32),.016,0,4)
                tube(bm,(e*1.10,2.0,1.33),(e*1.10,-4.1,1.33),.055,0,8);box(bm,(e*.98,-2.87,1.13),(.46,2.30,.04),0);box(bm,(e*1.19,-1.66,.95),(.04,.06,.36),0,.5);box(bm,(e*1.19,-4.08,.95),(.04,.06,.36),0,-.5);box(bm,(e*.60,-1,1.22),(.10,5.6,.22),I['dark'])
                box(bm,(e*.98,.55,.86),(.42,.95,.44),I['dark']);x=e*1.195;quad([(x,.55+e*-.47,.64),(x,.55+e*.47,.64),(x,.55+e*.47,1.08),(x,.55+e*-.47,1.08)],'toolbox');x=e*1.17;quad([(x,-.65-e*.32,1.0),(x,-.65+e*.32,1.0),(x,-.65+e*.32,1.27),(x,-.65-e*.32,1.27)],'danger')
            for z in(zr+.16,zr+.32):[tube(rk,(-.52,y,z),(.52,y,z),.018,0,5) for y in(1.95,-4.0)]
            box(bm,(0,-1,zr+.005),(.62,5.7,.03),I['dark'])
            for y in(1.2,-.35,-1.9,-3.4):g=bmesh.ops.create_cone(bm,cap_ends=True,segments=12,radius1=.26,radius2=.24,depth=.14);[setattr(v,'co',Vector((v.co.x,v.co.y+y,v.co.z+zr+.07))) for v in g['verts']];[setattr(f,'material_index',I['chrome']) for f in {f for v in g['verts'] for f in v.link_faces}]
            tube(bm,(-.30,-4.44,1.10),(-.30,-4.42,2.5),.014,I['dark'],4);tube(bm,(-.30,-4.42,2.5),(-.30,-4.05,zr+.05),.014,I['dark'],4)
        else:
            box(bm,(0,-1.0,2.55),(2.44,6.5,2.75),0)
            for i in range(17):
                for s in(-1,1):box(bm,(s*1.235,2.1-i*.39,2.55),(.05,.16,2.6),0)
            for s in(-1,1):box(bm,(s*.6,-4.27,2.5),(1.12,.05,2.55),0);box(bm,(s*.25,-4.31,2.5),(.05,.05,2.5),I['chrome'])
        yb=-4.52;box(bm,(0,yb+.05,.98),(2.30,.06,.20),I['dark']);quad([(-1.14,yb+.012,.88),(1.14,yb+.012,.88),(1.14,yb+.012,1.08),(-1.14,yb+.012,1.08)],'blowhorn');box(bm,(0,yb+.05,.62),(2.30,.06,.18),I['dark']);quad([(-1.14,yb+.012,.535),(1.14,yb+.012,.535),(1.14,yb+.012,.705),(-1.14,yb+.012,.705)],'hazard')
        for s in(-1,1):box(bm,(s*.92,yb+.06,1.22),(.36,.06,.14),I['tail']);box(bm,(s*.66,yb+.06,1.22),(.14,.06,.14),I['amber']);box(bm,(s*.80,yb+.06,.80),(.05,.05,.3),I['dark'])
        box(bm,(0,yb+.03,.80),(.5,.02,.12),I['plate']);r=empty(nm);obj(nm+'_body',bm,MT,r,angle=40,bevel=None)
        if nm=='tanker':obj('tanker_rack',rk,MT,r)
        else:rk.free()
        for i,(x,y) in enumerate([(-1,3.1),(1,3.1),(-1,-2.3),(1,-2.3),(-1,-3.45),(1,-3.45)]):M['wheel'](f'{nm}_w{i}',r,x*1.02,y,.5,.34)
