"""Three-wheelers with room for people inside: the auto (green with CNG, black with petrol), the electric Bajaj GoGo (2860 x 1350 x 1830 mm, 2020 mm wheelbase) and the e-rickshaw.
models.py calls build(globals()).  y forward, x right, z up.  Seats sit .36 above the floor, which is what the seated people of people.py expect."""
import math,numpy as np
from mathutils import Vector,Matrix
MATS=['clear','paint','glass','dark','lamp','tail','chrome','amber','autogreen','autoblack','autotop','yellow','roofw','stripe','seat','dgreen','plate','engine'];I={n:i for i,n in enumerate(MATS)}
def build(M):
    bmesh,box,ball,tube,empty,obj=(M[k] for k in('bmesh','box','ball','tube','empty','obj'))
    def grid(bm,rows,m,back=None,t=.012):   # a skin through rows of points; back: material of the inner side
        for flip,mi in((False,m),(True,back)):
            if mi is None:continue
            G=np.array(rows,float);d=np.zeros_like(G)
            if flip:
                u=np.gradient(G,axis=0);v=np.gradient(G,axis=1);n=np.cross(u,v);n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-9);d=-n*t
                c=G.reshape(-1,3).mean(0)
                if ((G-c)*n).sum()<0:d=-d
            R=[[bm.verts.new(p) for p in r] for r in G+d]
            for a,b in zip(R,R[1:]):
                for i in range(len(a)-1):
                    f=bm.faces.new((a[i],a[i+1],b[i+1],b[i]));f.material_index=I[mi];f.normal_update();fc.append((f,flip))
    fc=[]
    def orient(bm,mid):   # outer skins face away from the middle of the vehicle, inner ones towards it
        for f,flip in fc:
            if f.is_valid:
                c=f.calc_center_median();o=Vector((c.x,c.y-max(-.8,min(.9,c.y))*.85,c.z-mid))
                if (f.normal.dot(o)<0)!=flip:f.normal_flip()
        fc.clear()
    def plan(hw,yf,ys,p=2.6,n=15):   # half a rounded nose seen from above, then the other half
        h=[(hw*math.sin(t)**(2/p),ys+(yf-ys)*math.cos(t)**(2/p)) for t in np.linspace(0,math.pi/2,n)];return [(-x,y) for x,y in h[:0:-1]]+h
    def nose(bm,L,m,back='dark',p=2.6):
        zs=sorted({round(z,4) for a,b in zip(L,L[1:]) for z in np.linspace(a[0],b[0],4)});L=[(z,*at(L,z)) for z in zs];grid(bm,[[(x,y,z) for x,y in plan(hw,yf,ys,p)] for z,hw,yf,ys in L],m,back)
    def at(L,z):   # the nose curve at any height
        zs=[l[0] for l in L];return [float(np.interp(z,zs,[l[k] for l in L])) for k in(1,2,3)]
    def on(L,x,z,p=2.6):hw,yf,ys=at(L,z);return ys+(yf-ys)*(1-min(1,abs(x)/hw)**p)**(1/p)
    def patch(bm,L,x0,x1,z0,z1,m,out=.006,n=9,k=5,p=2.6):   # a panel lying on the nose
        grid(bm,[[(x,on(L,x,z,p)+out,z) for x in np.linspace(max(x0,-.94*at(L,z)[0]),min(x1,.94*at(L,z)[0]),n)] for z in np.linspace(z0,z1,k)],m)
    def oval(bm,L,x,z,a,b,m,out,p=2.6,n=16):
        c=bm.verts.new((x,on(L,x,z,p)+out,z));R=[bm.verts.new((x+a*math.cos(t),on(L,x+a*math.cos(t),z+b*math.sin(t),p)+out*.6,z+b*math.sin(t))) for t in np.arange(n)*math.tau/n]
        for i in range(n):f=bm.faces.new((c,R[i],R[(i+1)%n]));f.material_index=I[m];f.normal_update();fc.append((f,False))
    def wrap(bm,P,zb,zt,m,back='dark',k=4,bulge=0):   # a wall along a plan line; zb, zt: heights as functions of y
        P=P+[(-x,y) for x,y in P[::-1] if x>1e-6];rows=[]
        for q in np.linspace(0,1,k):rows.append([(x*(1+bulge*math.sin(q*math.pi)),y,zb(x,y)+(zt(x,y)-zb(x,y))*q) for x,y in P])
        grid(bm,rows,m,back)
    def roof(bm,S,m,p=3.2,n=9):   # sections: y, height in the middle, half width, height at the sides
        rows=[]
        for y,zt,hw,zs in S:
            h=[(hw*math.cos(t)**(2/p),zs+(zt-zs)*math.sin(t)**(2/p)) for t in np.linspace(0,math.pi/2,n)];rows.append([(-x,y,z) for x,z in h]+[(x,y,z) for x,z in h[-2::-1]])
        grid(bm,rows,m,'dark',.02)
    def guard(bm,y,z,r,w,a0,a1,m):   # mudguard over the front wheel
        grid(bm,[[(x,y+(r-abs(x)/w*.02)*math.cos(a),z+(r-abs(x)/w*.02)*math.sin(a)) for x in(-w,-w*.6,0,w*.6,w)] for a in np.radians(np.linspace(a0,a1,11))],m,'dark')
    def screen(bm,z0,z1,hw0,hw1,y0,y1,s0,s1,frame):   # windscreen in its frame
        def pt(u,v):
            hw,yf,ys=hw0+(hw1-hw0)*v,y0+(y1-y0)*v,s0+(s1-s0)*v;x=hw*u;return (x,ys+(yf-ys)*(1-abs(u)**4)**.25,z0+(z1-z0)*v)
        U=[-1,-.93,-.75,-.4,0,.4,.75,.93,1]
        for us,vs in((U,(0,.045)),(U,(.93,1)),((-1,-.93),(.045,.35,.65,.93)),((.93,1),(.045,.35,.65,.93))):grid(bm,[[pt(u,v) for u in us] for v in vs],frame,'dark',.02)
        grid(bm,[[(p[0],p[1]+.006,p[2]) for p in(pt(u,v) for u in(-.93,-.75,-.4,0,.4,.75,.93))] for v in(.045,.35,.65,.93)],'clear')
        tube(bm,(-.02,pt(0,.03)[1]+.02,z0+.03),(.24,pt(.4,.30)[1]+.02,z0+.30*(z1-z0)),.007,I['dark'],5)
    def bars(bm,y,z0,yb,zb,w=.29):   # steering column and handlebar
        tube(bm,(0,y,z0),(0,yb+.02,zb),.022,I['dark'],8);tube(bm,(-w,yb-.02,zb+.02),(w,yb-.02,zb+.02),.013,I['chrome'],8)
        for s in(-1,1):tube(bm,(s*w,yb-.02,zb+.02),(s*(w-.12),yb-.02,zb+.02),.019,I['dark'],8)
        box(bm,(0,yb+.05,zb+.02),(.22,.10,.09),I['dark'])
    def seat(bm,y,z,w,d,back=.46,turn=1):   # cushion with its top at z, backrest behind it
        box(bm,(0,y,z-.055),(w,d,.11),I['seat']);box(bm,(0,y-turn*.02,(z-.11+.36)/2+0),(w*.94,d*.8,max(.02,z-.11-.36)),I['dark'])
        if back:box(bm,(0,y-turn*(d/2+.035),z+back/2-.03),(w,.075,back),I['seat'],turn*.10)
    def mirrors(bm,x,y,z):
        for s in(-1,1):tube(bm,(s*x,y,z),(s*(x+.14),y+.05,z+.06),.007,I['dark'],5);ball(bm,(s*(x+.17),y+.05,z+.08),(.055,.022,.075),I['dark'])
    def word(name,text,size,place):   # raised lettering
        bpy=M['bpy'];cu=bpy.data.curves.new('t','FONT');cu.body=text;cu.size=size;cu.extrude=.002;cu.align_x='CENTER';cu.resolution_u=2;t=bpy.data.objects.new('t',cu);bpy.context.scene.collection.objects.link(t);bpy.context.view_layer.update()
        me=bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(t);b=bmesh.new();b.from_mesh(me);bpy.data.meshes.remove(me)
        for v in b.verts:v.co=Vector(place(*v.co))
        return b
    def wheels(n,r,yf,yr,x,R,w):M['wheel'](n+'_wf',r,.001,yf,R,w);M['wheel'](n+'_wl',r,-x,yr,R,w);M['wheel'](n+'_wr',r,x,yr,R,w)
    # ---- the green CNG auto
    for nm,body_,top_,trim in(('auto','autogreen','autotop','autogreen'),('bauto','autoblack','dark','yellow')):   # the black one runs on petrol, with yellow round the windscreen
        r=empty(nm);bm=bmesh.new();L=[(.33,.42,1.12,.72),(.42,.50,1.23,.70),(.60,.545,1.27,.68),(.80,.565,1.23,.66),(.95,.572,1.14,.64),(1.05,.57,1.05,.62)]
        nose(bm,L,body_);screen(bm,1.05,1.60,.57,.54,1.05,.80,.64,.58,trim);oval(bm,L,0,.80,.115,.115,'chrome',.020);oval(bm,L,0,.80,.095,.095,'lamp',.034)
        if nm=='bauto':
            patch(bm,L,-.53,.53,.955,1.045,'yellow',.010,13,3);patch(bm,L,-.30,.30,.965,1.035,'autotop',.016,5,2)
            for s in(-1,1):box(bm,(s*.648,-.80,.875),(.012,1.05,.035),I['yellow'])
            box(bm,(0,-1.352,.875),(1.0,.014,.035),I['yellow']);tube(bm,(-.40,1.20,.40),(.40,1.20,.40),.020,I['tail'],8)
        for s in(-1,1):oval(bm,L,s*.34,.80,.045,.030,'amber',.020)
        patch(bm,L,-.44,.44,.36,.46,'dark',.018);patch(bm,L,-.17,.17,.52,.61,'plate',.012,5,2);guard(bm,1.02,.235,.275,.075,-8,120,body_)
        arch=lambda y0,R:(lambda x,y:max(.33,.235+math.sqrt(max(0,R*R-(y-y0)**2))))
        side=[(.605,-.18),(.622,-.24),(.632,-.36),(.638,-.50),(.640,-.56),(.642,-.63),(.643,-.72),(.644,-.82),(.643,-.92),(.642,-1.01),(.638,-1.08),(.632,-1.15),(.61,-1.24),(.56,-1.30),(.42,-1.335),(.2,-1.345),(0,-1.35)]
        wrap(bm,side,arch(-.82,.295),lambda x,y:.86-.26*max(0,min(1,(y+.42)/.24))**1.5,body_,'dark',5,.012);wrap(bm,[(.638,-.60),(.640,-.80),(.636,-1.10),(.60,-1.25),(.42,-1.33),(0,-1.345)],lambda x,y:.855,lambda x,y:1.49+.02*(abs(x)<.5),top_,'dark',4)
        roof(bm,[(.80,1.61,.545,1.585),(.74,1.645,.575,1.55),(.45,1.69,.605,1.50),(0,1.72,.625,1.475),(-.6,1.715,.64,1.46),(-1.05,1.69,.645,1.46),(-1.25,1.63,.62,1.45),(-1.34,1.53,.55,1.44)],top_)
        grid(bm,[[(x,-1.356,z) for x in(-.24,0,.24)] for z in(1.12,1.34)],'glass');box(bm,(0,-.22,.335),(1.17,1.98,.05),I['dark']);box(bm,(0,-.3,.265),(.46,1.9,.09),I['dark']);box(bm,(0,.70,.98),(.86,.10,.10),I['dark'])
        seat(bm,.06,.72,.56,.34,0);seat(bm,-.86,.72,1.16,.46);bars(bm,.70,.36,.50,.99)
        for s in(-1,1):
            tube(bm,(s*.598,-.17,.36),(s*.615,-.17,1.50),.017,I['dark'],6);tube(bm,(s*.545,.62,1.04),(s*.555,.56,1.58),.018,I['dark'],6);box(bm,(s*.47,-1.345,.66),(.11,.025,.075),I['tail']);box(bm,(s*.47,-1.345,.585),(.11,.025,.05),I['amber'])
        tube(bm,(-.60,-.17,1.00),(.60,-.17,1.00),.015,I['dark'],6);tube(bm,(-.60,-.17,.82),(.60,-.17,.82),.015,I['dark'],6)
        box(bm,(0,-1.355,.50),(.40,.012,.10),I['plate']);tube(bm,(-.52,-1.38,.37),(.52,-1.38,.37),.020,I['dark'],8)
        for i in range(5):box(bm,(0,-1.352,.64+i*.035),(.50,.012,.014),I['dark'])
        mirrors(bm,.56,.66,1.18);box(bm,(.40,.60,1.10),(.12,.07,.12),I['amber']);orient(bm,.9);obj(nm+'_body',bm,MATS,r,angle=50,bevel=None);wheels(nm,r,1.02,-.82,.555,.235,.11)
    # ---- the electric one
    r=empty('gogo');bm=bmesh.new();L=[(.36,.46,1.30,.82),(.44,.54,1.39,.80),(.60,.60,1.43,.78),(.80,.625,1.42,.76),(.98,.632,1.35,.74),(1.12,.628,1.24,.72)]
    nose(bm,L,'paint','dark',3.0);screen(bm,1.12,1.70,.628,.60,1.24,.98,.74,.70,'paint')
    patch(bm,L,-.50,.50,.80,.97,'dark',.010,11,4,3.0);patch(bm,L,-.50,.50,.37,.53,'dark',.016,15,6,3.0);patch(bm,L,-.45,.45,.555,.585,'stripe',.012,15,3,3.0)
    for s in(-1,1):
        oval(bm,L,s*.345,.885,.105,.062,'chrome',.020,3.0);oval(bm,L,s*.345,.885,.088,.047,'lamp',.032,3.0);oval(bm,L,s*.505,.86,.026,.055,'amber',.020,3.0)
    guard(bm,1.12,.25,.290,.08,-8,120,'dark')
    side=[(.632,-.16),(.648,-.22),(.660,-.34),(.666,-.50),(.668,-.59),(.669,-.68),(.670,-.79),(.670,-.90),(.670,-1.01),(.669,-1.12),(.666,-1.20),(.660,-1.28),(.64,-1.37),(.58,-1.415),(.42,-1.43),(.2,-1.435),(0,-1.436)]
    arch=lambda y0,R:(lambda x,y:max(.35,.25+math.sqrt(max(0,R*R-(y-y0)**2))));wrap(bm,side,arch(-.90,.315),lambda x,y:.96-.34*max(0,min(1,(y+.44)/.28))**1.5,'paint','dark',6,.014)
    wrap(bm,[(.668,-.72),(.668,-.95),(.660,-1.20),(.62,-1.34),(.42,-1.415),(0,-1.425)],lambda x,y:.955,lambda x,y:1.60,'paint','dark',4)   # solid rear pillars
    grid(bm,[[(x,-1.434+.014*(abs(x)/.42)**3,z) for x in(-.42,-.2,0,.2,.42)] for z in(1.12,1.50)],'glass')
    for s in(-1,1):grid(bm,[[(s*.676,y,z) for y in(-.82,-1.0,-1.16)] for z in(1.10,1.48)],'glass')
    for s in(-1,1):grid(bm,[[(s*(.681+.004*math.sin(math.pi*(z-.62)/.34)),y,z+(y+.8)*-.10) for y in np.linspace(-.40,-1.26,9)] for z in(.70,.735,.77)],'stripe')
    roof(bm,[(1.02,1.705,.60,1.68),(.95,1.75,.635,1.65),(.6,1.80,.66,1.61),(0,1.825,.672,1.59),(-.7,1.82,.676,1.585),(-1.15,1.79,.672,1.585),(-1.35,1.73,.64,1.57),(-1.43,1.63,.56,1.56)],'roofw')
    box(bm,(0,-.20,.345),(1.24,2.10,.05),I['dark']);box(bm,(0,-.30,.27),(.70,1.9,.10),I['dark']);box(bm,(0,.82,1.04),(.96,.12,.14),I['dark']);box(bm,(.10,.755,1.12),(.20,.02,.12),I['glass'])
    seat(bm,.10,.73,.58,.36,.30);seat(bm,-.92,.73,1.20,.48,.52);bars(bm,.80,.37,.54,1.00)
    for s in(-1,1):
        tube(bm,(s*.628,-.15,.37),(s*.655,-.15,1.62),.019,I['dark'],6);tube(bm,(s*.60,.72,1.12),(s*.625,.66,1.66),.022,I['paint'],6);box(bm,(s*.535,-1.432,.80),(.075,.03,.20),I['tail']);box(bm,(s*.535,-1.434,.665),(.075,.03,.055),I['amber'])
    tube(bm,(-.64,-.15,1.02),(.64,-.15,1.02),.016,I['dark'],6);box(bm,(0,-1.442,.62),(.40,.012,.10),I['dgreen']);box(bm,(0,-1.445,.42),(1.10,.05,.10),I['dark']);b=on(L,0,.665,3.0);box(bm,(0,b+.006,.665),(.34,.012,.085),I['dgreen'])
    mirrors(bm,.62,.76,1.24);orient(bm,1.0);obj('gogo_body',bm,MATS,r,angle=50,bevel=None);wheels('gogo',r,1.12,-.90,.585,.25,.12)
    b2=word('gogo','GoGo',.17,lambda x,y,z:(-.688-z,-.44-(x+.22)*1.0,.84+y));b3=word('gogo','GoGo',.17,lambda x,y,z:(.688+z,-.66+(x-.0)*1.0,.84+y));b4=word('gogo','GoGo',.12,lambda x,y,z:(x,-1.442-z,.84+y))
    for n,b in(('a',b2),('b',b3),('c',b4)):obj('gogo_name'+n,b,['stripe'],r,bevel=None)
    # ---- the battery rickshaw: a low steel floor, two benches face to face, four posts and a flat roof
    r=empty('erick');bm=bmesh.new();L=[(.40,.24,1.26,1.00),(.48,.33,1.36,.99),(.66,.385,1.40,.98),(.86,.405,1.36,.97),(1.02,.41,1.28,.96),(1.10,.41,1.23,.95)]
    nose(bm,L,'paint');screen(bm,1.10,1.70,.41,.43,1.23,1.06,1.00,.95,'chrome');oval(bm,L,0,.86,.085,.085,'chrome',.018);oval(bm,L,0,.86,.070,.070,'lamp',.030)
    for s in(-1,1):oval(bm,L,s*.25,.86,.045,.026,'amber',.016);oval(bm,L,s*.24,.62,.05,.03,'lamp',.016)
    patch(bm,L,-.26,.26,.42,.50,'chrome',.016);guard(bm,1.10,.235,.270,.065,-8,125,'paint')
    box(bm,(0,-.18,.375),(.98,2.30,.05),I['chrome']);box(bm,(0,-.20,.30),(.40,2.2,.10),I['dark']);box(bm,(0,-.75,.27),(.62,.50,.16),I['dark'])
    for s in(-1,1):
        grid(bm,[[(s*(.490+.012*math.sin(math.pi*(z-.40)/.34)),y,z) for y in(-.74,-.95,-1.15,-1.32)] for z in(.40,.52,.64,.74)],'paint','dark');grid(bm,[[(s*(.490+.010*math.sin(math.pi*(z-.40)/.34)),y,z) for y in(.24,.12,0,-.12)] for z in(.40,.52,.64,.74)],'paint','dark')
        for y in(.98,.21,-.12,-.76,-1.31):tube(bm,(s*.485,y,.40),(s*.495,y,1.74),.016,I['chrome'],8)
        tube(bm,(s*.492,-.12,1.02),(s*.492,.21,1.02),.012,I['chrome'],6);tube(bm,(s*.492,-.76,1.02),(s*.492,-1.31,1.02),.012,I['chrome'],6);tube(bm,(s*.45,.98,.74),(s*.45,.21,.74),.012,I['chrome'],6);box(bm,(s*.40,-1.345,.60),(.10,.03,.10),I['tail']);guard(bm,-.90,.235,.27,.05,20,160,'dark')
    grid(bm,[[(x,-1.33,z) for x in(-.49,-.2,.2,.49)] for z in(.40,.60,.80,.96)],'paint','dark');box(bm,(0,-1.342,.50),(.36,.012,.09),I['dgreen'])
    roof(bm,[(1.14,1.735,.47,1.72),(1.05,1.775,.52,1.72),(.5,1.81,.535,1.72),(-.5,1.815,.535,1.72),(-1.25,1.79,.53,1.72),(-1.38,1.745,.48,1.72)],'roofw',4);grid(bm,[[(x*.545/.53,y,z) for x,y in((-.53,1.02),(-.53,.3),(-.53,-.5),(-.53,-1.34),(-.3,-1.385),(.3,-1.385),(.53,-1.34),(.53,-.5),(.53,.3),(.53,1.02))] for z in(1.66,1.73)],'paint','paint',.006)
    seat(bm,.44,.76,.60,.30,.22);seat(bm,.02,.76,.94,.36,.40,-1);seat(bm,-1.06,.76,.94,.40,.46);bars(bm,.95,.41,.84,1.03,.27)
    mirrors(bm,.44,1.0,1.30);orient(bm,1.0);obj('erick_body',bm,MATS,r,angle=50,bevel=None);wheels('erick',r,1.10,-.90,.43,.235,.09)
