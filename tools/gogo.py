"""Bajaj GoGo, the electric auto (2860 x 1350 x 1830 mm), measured in press photos: the side view gives y and z, the front view x and z.
Three liveries share the model: paint is the body, gtrim the band round the windscreen, gtop the canopy.  y forward, x right, z up."""
import math,numpy as np
from mathutils import Vector
from skin import sheet,soft,words
from loaf import grow,rpoly,strip
MATS=['paint','gtrim','gtop','gin','dark','seat','clear','glass','lamp','chrome','tail','amber','dgreen','gblue','stripe','gcap','tyre','engine','ambred'];I={n:i for i,n in enumerate(MATS)}
S=lambda x,y,k=.00685:((x-290)*k,1.35-(y-101)*k)   # side photo, near flank: pixels -> (y, z)
T=lambda Z,V:(lambda z:float(np.interp(z,Z,V)))
POST=.62
def build(M):
    bmesh,box,ball,tube,empty,obj=(M[k] for k in('bmesh','box','ball','tube','empty','obj'));r=empty('gogo');bm=bmesh.new()
    # ---- the front seen from above is one curve, scaled with the height; u runs along it
    X=np.array([0,.14,.27,.45,.594,.737,.836,.89,.926,.971,1]);G=np.array([1,.997,.984,.944,.87,.76,.65,.48,.28,.12,0]);q=np.linspace(0,10,61)
    from scipy.interpolate import PchipInterpolator as PI
    X,G=PI(range(11),X)(q),PI(range(11),G)(q);U=np.r_[0,np.cumsum(np.hypot(np.diff(X)*.556,np.diff(G)*.5))];END=float(U[-1])
    hw=T([.33,.36,.40,.50,.65,.90,1.1,1.22,1.5,1.62,1.76],[.47,.505,.528,.548,.56,.563,.556,.545,.52,.508,.49])
    yf=T([.607,.643,.70,.78,.80,.88,.93,1.0,1.07,1.086,1.214,1.71,1.76],[1.03,1.065,1.095,1.120,1.128,1.127,1.121,1.10,1.078,1.057,1.014,.735,.707])
    def nose(u,z,o=0.):
        a=min(abs(u),END);s=1 if u>=0 else -1;x,g=float(np.interp(a,U,X)),float(np.interp(a,U,G));w,d=hw(z),yf(z)-POST;dx,dg=(float(np.interp(a+.01,U,X)-np.interp(a-.01,U,X)),float(np.interp(a+.01,U,G)-np.interp(a-.01,U,G)))
        n=Vector((-dg*d,dx*w,0)).normalized();return Vector((s*(x*w+n.x*o),POST+d*g+n.y*o,z))
    ux=lambda x,z:math.copysign(float(np.interp(min(1,abs(x)/hw(z)),X,U)),x)
    uy=lambda y,z:float(np.interp(-min(1,max(0,(y-POST)/(yf(z)-POST))),-G,U))
    both=lambda R:R+[(-a,b) for a,b in R[::-1] if abs(a)>1e-6]
    # ---- leg shields: two round lobes, hollow in the middle behind the wheel; above, the strip below the windscreen band
    lobe=T([.315,.33,.36,.40,.50,.67,.75,.84,1.1],[.72,.80,.855,.882,.90,.905,.915,.935,.95]);ss=lambda a,b,v:(lambda t:t*t*(3-2*t))(min(1,max(0,(v-a)/(b-a))))
    def base(u,z,o=0.):
        p=nose(u,max(z,.62),-.014);x=p.x/hw(max(z,.62))*hw(z);g=float(np.interp(min(abs(u),END),U,G));f=lobe(z);y=POST+(f-POST)*g-(f-.745)*(1-ss(.085,.25,abs(x)));w=ss(.84,.99,z);return Vector((x-math.copysign(o,x),(1-w)*y+w*p.y-o,z))
    Z=[.318,.335,.365,.42,.53,.67,.79,.86,.98,1.118];A=np.r_[0,.075,.13,.18,.24,np.linspace(.30,.60,6),np.linspace(.655,END,5)];A=np.r_[-A[:0:-1],A]
    def rows(f,m,turn,Z=Z,A=A):
        R=[[bm.verts.new(f(u,z)) for u in A] for z in Z]
        for a,b in zip(R,R[1:]):
            for i in range(len(A)-1):q=(a[i],b[i],b[i+1],a[i+1]);bm.faces.new(q[::-1] if turn else q).material_index=I[m]
    rows(lambda u,z:base(u,z),'paint',False);rows(lambda u,z:base(u,z,.014),'gin',True,[Z[i] for i in(0,3,5,7,9)],A[::3])
    f=bm.faces.new([bm.verts.new(base(u,Z[0])) for u in A]);f.material_index=I['dark'];f.normal_update()
    if f.normal.z>0:f.normal_flip()
    # ---- the face: a panel lying over them
    right=[(0,.613),(ux(.07,.615),.615),(ux(.12,.621),.621),(ux(.16,.653),.653),(ux(.205,.73),.73),(ux(.249,.775),.775),(ux(.29,.80),.80),(ux(.355,.817),.817),(ux(.424,.838),.838),(ux(.468,.868),.868),(uy(.845,.905),.905),(uy(.79,.98),.98),(uy(.757,1.062),1.062),(uy(.772,1.076),1.076),(ux(.40,1.07),1.07),(ux(.25,1.05),1.05),(ux(.13,1.012),1.012),(ux(.07,1.003),1.003),(0,1.0)]
    face=soft(both(right),2);ft=[]
    for s in(-1,1):
        C=lambda a,x=.333,z=.949,b=None,n=18:[(ux(s*(x+a*math.cos(t)),z),z+(b or a)*math.sin(t)) for t in np.arange(n)*math.tau/n]
        ft.append((strip([(s*ux(x,z),z) for x,z in((.088,1.008),(.098,.93),(.103,.86),(.125,.805),(.165,.775),(.235,.767))],.005),I['dark']))
        ft+=[(C(.094),I['dark']),(C(.082),I['chrome'])]
        for k in(-1,1):ft.append(([(ux(s*(.333+.066*math.cos(t)),.949),.949+k*(.013+.050*math.sin(t))) for t in np.linspace(0,math.pi,11)],I['engine']))
        ft.append(([(ux(s*(.333+a),.949),.949+b) for a,b in((-.072,-.006),(.072,-.006),(.072,.006),(-.072,.006))],I['lamp']))
        ft+=[(C(.036,.445,1.038,.019,14),I['dark']),(C(.030,.445,1.038,.014,14),I['lamp'])]
        for y,z in((.800,1.035),(.855,.935)):c=s*uy(y,z);ft.append(([(c+.006*math.cos(t),z+.006*math.sin(t)) for t in np.arange(6)*math.tau/6],I['dark']))
    for j,n in enumerate((5,6,5)):
        for i in range(n):c=(i-(n-1)/2)*(.030 if j else .034);z=.720-j*.014;ft.append(([(c-.011,z-.004),(c+.007,z-.004),(c+.011,z+.004),(c-.007,z+.004)],I['dark']))
    O=.012
    def hem(u,z):return base(u*.995,min(1.05,max(.60,z+(.02 if z<.9 else 0))),.004)-nose(u,z,O)
    sheet(bm,face,ft,lambda u,z:nose(u,z,O),I['paint'],(.075,.06),True,hem)
    for s in(-1,1):   # the headlamp glass
        for a,b in((.082,.052),(.052,.0)):
            for i in range(16):
                t0,t1=i*math.tau/16,(i+1)*math.tau/16;h=lambda c:.030*(1-(c/.082)**2)**.5+.004;v=[nose(ux(s*(.333+c*math.cos(t)),.949),.949+c*math.sin(t),O+h(c)) for c,t in((a,t0),(a,t1),(b,t1),(b,t0))]
                if b==0:v=v[:3]
                v=[bm.verts.new(p) for p in v];bm.faces.new(v).material_index=I['clear'];bm.faces.ensure_lookup_table();f=bm.faces[-1];f.normal_update()
                if f.normal.y<0:f.normal_flip()
    def badge(place,k,flip):   # the blue cloud with the name on it
        P=soft([(-.083*k,-.014*k),(-.066*k,-.028*k),(.066*k,-.028*k),(.083*k,-.012*k),(.078*k,.012*k),(.030*k,.020*k),(.018*k,.030*k),(-.040*k,.031*k),(-.056*k,.018*k),(-.078*k,.012*k)],2);sheet(bm,P,[],lambda u,v:place(u,v,0),I['gblue'],.2,flip,None)
        words(M,'GOGO',.046*k,I['stripe'],bm,lambda u,v:place(u,v-.004*k,.0015),.15,1.05,.045,0,flip)
    badge(lambda u,v,o:nose(-u,.908+v,O+.003+o),1.,False)
    # ---- band and windscreen
    low=[(0,1.086),(.25,1.088),(.50,1.100),(.68,1.114),(END,1.124)];frame=[(-a,b) for a,b in low[:0:-1]]+low+[(END,1.62),(ux(.46,1.69),1.69),(ux(.40,1.73),1.73),(ux(.30,1.752),1.752),(0,1.757),(ux(-.30,1.752),1.752),(ux(-.40,1.73),1.73),(ux(-.46,1.69),1.69),(-END,1.62)]
    seal=[(0,1.204),(ux(.25,1.205),1.205),(uy(.93,1.207),1.207),(uy(.85,1.217),1.217),(uy(.775,1.243),1.243),(uy(.735,1.29),1.29),(uy(.717,1.38),1.38),(uy(.712,1.50),1.50),(uy(.708,1.59),1.59),(ux(.437,1.645),1.645),(ux(.40,1.685),1.685),(ux(.34,1.707),1.707),(ux(.2,1.713),1.713),(0,1.715)];seal=seal+[(-a,b) for a,b in seal[-2:0:-1]]
    glas=grow(seal,-.026);sheet(bm,frame,[(seal,I['dark']),(glas,I['clear'])],lambda u,z:nose(u,z),I['gtrim'],(.10,.15),True,lambda u,z:Vector((0,-.02,0)))
    sheet(bm,frame,[(glas,None)],lambda u,z:nose(u,z,-.016),I['gin'],(.25,.3),False,None)
    for s in(-1,1):   # raised pads on the band
        P=[(s*ux(.275,1.098),1.103),(s*ux(.48,1.10),1.112),(s*uy(.80,1.15),1.172),(s*ux(.33,1.168),1.166)];sheet(bm,rpoly(P,.012,2),[],lambda u,z:nose(u,z,.011),I['gtrim'],.07,True,lambda u,z:nose(u,z,-.002)-nose(u,z,.011))
    w=[nose(0,1.186,.022),nose(ux(-.19,1.37),1.37,.018),nose(ux(-.345,1.545),1.545,.014)];tube(bm,nose(0,1.186,0),w[0],.017,I['dark'],8);tube(bm,w[0],w[1],.007,I['dark'],5);tube(bm,nose(ux(-.10,1.285),1.285,.010),w[2],.0055,I['dark'],4)
    c=nose(0,1.092,.026);sheet(bm,rpoly([(-.106,-.053),(.106,-.053),(.106,.053),(-.106,.053)],.008,2),[],lambda a,b:(c.x+a,c.y-b*.30,c.z+b),I['dgreen'],.3,True,Vector((0,-.012,0)))
    for a in(-.085,.085):box(bm,(a,c.y-.040*.3+.002,c.z+.040),(.010,.004,.010),I['stripe'])
    # ---- door posts
    zs=[.33,.40,.65,1.10,1.60]
    for s in(-1,1):
        for a,b in zip(zs,zs[1:]):tube(bm,(s*(hw(a)+.001),POST-.006,a),(s*(hw(b)+.001),POST-.006,b),.013,I['gtrim' if a>=1.1 else 'paint'],5)
        box(bm,(s*(hw(1.11)+.010),POST+.004,1.11),(.012,.034,.17),I['dark'])
        for k in range(4):box(bm,(s*(hw(1.11)+.017),POST+.004,1.05+k*.04),(.004,.009,.009),I['chrome'])
        a=Vector((s*.522,.655,1.385));b=Vector((s*.572,.70,1.40));d=Vector((s*.598,.715,1.455));tube(bm,a,b,.007,I['dark'],5);tube(bm,b,d,.007,I['dark'],5)   # mirrors
        e=Vector((s*.600,.720,1.530));R=[]
        for k,(o,f) in enumerate(((-.024,.90),(-.016,1.),(.010,.95),(.034,.55))):R.append([bm.verts.new(e+Vector((x*f,o,z*f))) for x,z in rpoly([(-.052,-.092),(.052,-.080),(.058,.086),(-.050,.094)],.022,2)])
        for a,b in zip(R,R[1:]):
            for i in range(len(a)):f=bm.faces.new((a[i],a[(i+1)%len(a)],b[(i+1)%len(a)],b[i]));f.material_index=I['dark'];f.normal_update();(f.normal.dot(f.calc_center_median()-e-Vector((0,.006,0)))<0) and f.normal_flip()
        for q,m,d in((R[0],'glass',-1),(R[-1],'dark',1)):
            f=bm.faces.new(q);f.material_index=I[m];f.normal_update();(f.normal.y*d<0) and f.normal_flip()
    # ---- everything behind the door openings is wrapped round one plan: flank, round corner, tail; s runs along it, 0 in the middle of the tail
    class Wrap:
        def __init__(w,hw,yr,r):w.hw,w.yr,w.r=hw,yr,r;w.arc=r*math.pi/2
        def pt(w,s,z,o=0.):
            e=1 if s>=0 else -1;a=abs(s);f=w.hw(z)-w.r;y=w.yr(z)
            if a<f:return Vector((e*a,y-o-.016*(1-(a/f)**2),z))
            if a<f+w.arc:t=(a-f)/w.r;return Vector((e*(f+(w.r+o)*math.sin(t)),y+w.r-(w.r+o)*math.cos(t),z))
            return Vector((e*(w.hw(z)+o),y+w.r+a-f-w.arc,z))
        def s(w,y,z,e=1):return e*(w.hw(z)-w.r+w.arc+y-w.yr(z)-w.r)
        def on(w,P,e):return [(w.s(y,z,e),z) for y,z in P]
        def panel(w,P,m,o,e,feats=(),step=.1,depth=None,n=1):   # a raised plate; P and feats in (y, z)
            sheet(bm,w.on(P,e),[(w.on(f,e),i) for f,i in feats],lambda s,z:w.pt(s,z,o),I[m],step,False,lambda s,z:w.pt(s,z,o-(depth or o+.004))-w.pt(s,z,o))
    W=Wrap(T([.37,.5,.7,.95,1.02],[.604,.619,.628,.624,.622]),T([.37,.6,.95,1.02],[-1.315,-1.312,-1.285,-1.278]),.085)
    top=[S(104,150),S(150,154),S(203,158),S(210,160),S(221,172)];fr=[S(225,200),S(229,230),S(233,243)];yw,zw=S(147.5,263);R=.315;a0=math.asin((.377-zw)/R);arch=[(yw+R*math.cos(t),zw+R*math.sin(t)) for t in np.linspace(a0,math.pi-a0,11)]
    side=top+fr+arch+[(W.yr(.377)+W.r,.377)];out=W.on(side,1);out=out+[(-a,b) for a,b in out[::-1]]
    sheet(bm,out,[],lambda s,z:W.pt(s,z),I['paint'],(.15,.20),False,lambda s,z:W.pt(s*.998,z,-.02)-W.pt(s,z))
    sheet(bm,out,[],lambda s,z:W.pt(s,z,-.03),I['gin'],(.3,.3),True,None)
    for e in(-1,1):
        W.panel(rpoly([S(97,166),S(165,171),S(181,175,),S(191,182),S(197,190.5),S(97,189.5)],.012,2),'paint',.007,e)
        sw=[S(184,175.5),S(194,175.5),S(206,185),S(213,191),S(214,194.5),S(187,194.5),S(187,190.5),S(197,189.5),S(192,182)];sheet(bm,W.on(sw,e),[],lambda s,z:W.pt(s,z,.010),I['gblue'],.2,False,lambda s,z:W.pt(s,z,0)-W.pt(s,z,.010))
        for k in range(3):x=172+k*5;sheet(bm,W.on([S(x,192.5),S(x+2.2,190.5),S(x+4.2,190.5),S(x+2,192.5),S(x+4.2,194.5),S(x+2.2,194.5)],e),[],lambda s,z:W.pt(s,z,.004),I['gblue'],.2,False,None)
        c=S(200.5,192.5);words(M,'ELECTRIC',.022,I['stripe'],bm,lambda u,v:W.pt(W.s(c[0]+u*e,c[1]+v,e),c[1]+v,.0125),.2,1.1,.02,0,False)
        W.panel(rpoly([S(192,201),S(216,201),S(216,227),S(213,230),S(194,230),S(191,226)],.012,2),'paint',.008,e,[(rpoly([S(200,216),S(207,216),S(210,228),S(199,228)],.006,2),I['dark'])])
        # mudguard
        lip=[(yw+.262*math.cos(t),zw+.262*math.sin(t)) for t in np.linspace(.50,math.pi-.42,11)];g=[S(100,240),S(103,230),S(111,218),S(125,203.5),S(133,201),S(150,202),S(170,206),S(179,211),S(186,221),S(193,233),S(198,243)];P=[p+(0,) if i in(0,10) else p for i,p in enumerate(g)];P=soft(P,2);P=P[:P.index(min(P,key=lambda p:abs(p[0]-g[10][0])+abs(p[1]-g[10][1])))+1]
        fo=lambda z:.046-.034*max(0,min(1,(z-.47)/.20))**1.4;mg=Wrap(lambda z:W.hw(z)+fo(z),lambda z:W.yr(z)-.004,.085)
        sheet(bm,mg.on(P+lip,e),[],lambda s,z:mg.pt(s,z),I['paint'],(.07,.07),False,lambda s,z:mg.pt(s,z,-.055)-mg.pt(s,z))
        # door with its dark gap, the relief pressed into it and two hinges; then the panel beside the driver's seat
        D=[S(222,168),S(228,158),S(235,154),S(277,153),S(281,158),S(282,190),S(280,225),S(276,233),S(269,236.5),S(239,236.5),S(232,231),S(229,221),S(224,190)];sheet(bm,W.on([S(218,168),S(228,153),S(286,153),S(286,243),S(231,243),S(226,220)],e),[],lambda s,z:W.pt(s,z,-.016),I['dark'],.3,False,None)
        W.panel(rpoly(D,.014,2),'paint',.006,e,(),(.2,.2),.03);W.panel(rpoly([S(226,172),S(256,179),S(260.5,184),S(260,200),S(253,207),S(231,219),S(229,205)],.014,2),'paint',.014,e,(),.2,.012)
        for z in(177,213):
            y,z=S(279,z);box(bm,(e*(W.hw(z)+.014),y,z),(.022,.075,.050),I['paint']);box(bm,(e*(W.hw(z)+.024),y,z),(.012,.014,.060),I['paint'])
        W.panel([S(283.5,155),S(299,155),S(299,178),S(294,196),S(308,197),S(308,243),S(281,243)],'paint',.0,e,(),(.1,.1),.03);W.panel(rpoly([S(284,203),S(300,203),S(302,206),S(302,216),S(298,220),S(285,227)],.01,2),'paint',.008,e)
        sheet(bm,[(a,b) for a,b in((-.045,.40),(.06,.40),(.06,.985),(-.045,.985))],[],lambda y,z:(e*(W.hw(z)-.032),y,z),I['gin'],.5,e>0,None)
        box(bm,(e*.604,S(268,239)[0]-.07,.385),(.03,.20,.05),I['dark'])
    # ---- canopy: the back with its windows, then the roof
    C=Wrap(T([.95,1.3,1.66,1.80],[.628,.612,.590,.575]),T([.95,1.014,1.357,1.665,1.80],[-1.290,-1.282,-1.226,-1.212,-1.235]),.095)
    flank=[S(103,151.5),S(150,155.5),S(203,159.5),S(206,130),S(209,100),S(212,60)];zr=lambda y:1.63-.012*(y+.53)   # lower edge of the roof
    o_=C.on(flank,1)+[(C.s(-.75,1.648),1.648),(C.s(-1.05,1.70),1.70),(C.hw(1.755)-.05,1.755)];o_=o_+[(-a,b) for a,b in o_[::-1]];fe=[];op=[]
    for e in(-1,1):
        w=soft([S(190,71.5)+(0,),S(178,74),S(165,80),S(157.5,93),S(161,113),S(166,130),S(173,138),S(188,141)+(0,),S(187,106),S(190,100)],2);fe+=[(C.on(grow(w,.012),e),I['dark']),(C.on(w,e),I['clear'])];op.append((C.on(w,e),None))
    w=soft([(-.255,1.258),(0,1.252),(.255,1.258),(.305,1.290),(.332,1.38),(.340,1.48),(.325,1.545),(.270,1.566),(0,1.572),(-.270,1.566),(-.325,1.545),(-.340,1.48),(-.332,1.38),(-.305,1.290)],2);fe+=[(grow(w,.014),I['dark']),(w,I['clear'])];op.append((w,None))
    sheet(bm,o_,fe,lambda s,z:C.pt(s,z),I['gtop'],(.16,.20),False,lambda s,z:C.pt(s,z,-.012)-C.pt(s,z));sheet(bm,o_,op,lambda s,z:C.pt(s,z,-.014),I['gin'],(.35,.4),True,None)
    def sec(y,zt,h,zl,r=.12,n=5):   # one side of the roof in section: up the edge, round the corner, over the top
        P=[(h+.004,zl),(h,zl+(zt-r-zl)*.55)]+[(h-.012-r+r*math.cos(t),zt-.022-r+r*math.sin(t)) for t in np.linspace(.12,math.pi/2,n)]+[((h-.012-r)*.5,zt-.006)];return [(x,y,z) for x,z in P]+[(0,y,zt)]+[(-x,y,z) for x,z in P[::-1]]
    Y=[(.716,1.772,.440,1.700,.07),(.700,1.800,.475,1.665,.09),(.668,1.822,.505,1.625,.11),(.62,1.830,.519,zr(.62),.12),(.30,1.834,.540,zr(.3),.12),(0,1.843,.557,zr(0),.12),(-.30,1.846,.573,zr(-.3),.12),(-.53,1.853,.586,zr(-.53),.12),(-.645,1.857,.590,1.632,.12),(-.72,1.851,.592,1.634,.12),(-.95,1.826,.589,1.645,.11),(-1.13,1.802,.580,1.665,.10),(-1.215,1.792,.572,1.685,.085),(-1.243,1.775,.560,1.692,.06)]
    for o,m in((0.,'gtop'),(-.016,'gin')):
        R=[[bm.verts.new((x*(1+o*1.6),y+(o if i==len(Y)-1 else 0),z+o*(z>1.72))) for x,y,z in sec(*q,n=4 if o==0 else 2)] for i,q in enumerate(Y) if o==0 or i in(0,2,5,8,11,13)]
        for a,b in zip(R,R[1:]):
            for i in range(len(a)-1):f=(a[i],a[i+1],b[i+1],b[i]);bm.faces.new(f if o==0 else f[::-1]).material_index=I[m]
        f=bm.faces.new(R[-1]);f.material_index=I[m];f.normal_update()
        if (f.normal.y>0)==(o==0):f.normal_flip()
    # ---- inside: frame, benches, steering, the box under the driver
    for s in(-1,1):
        tube(bm,(s*.545,-.55,1.60),(s*.490,.60,1.578),.018,I['gin'],6);box(bm,(s*.575,-.455,1.27),(.03,.06,.66),I['gin']);tube(bm,(s*.598,-.028,.97),(s*.556,-.028,1.62),.0125,I['dark'],6)
        for a,b in(((.604,-.03,.338),(.600,.50,.338)),((.600,.50,.338),(.575,.59,.350)),((.575,.59,.350),(hw(.40),.612,.42))):tube(bm,(s*a[0],*a[1:]),(s*b[0],*b[1:]),.020,I['paint'],6)
    for z in(1.02,1.17):tube(bm,(-.585,-.028,z),(.585,-.028,z),.011,I['dark' if z>1.1 else 'gin'],6)
    sheet(bm,[(-.60,.40),(.60,.40),(.60,.985),(-.60,.985)],[],lambda x,z:(x,-.012,z),I['paint'],.4,True,None);sheet(bm,[(-.60,.40),(.60,.40),(.60,.985),(-.60,.985)],[],lambda x,z:(x,-.042,z),I['gin'],.4,False,None);box(bm,(0,-.027,.985),(1.22,.040,.016),I['paint'])
    for s in(-1,1):sheet(bm,rpoly([(s*.10,.77),(s*.55,.77),(s*.52,.945),(s*.13,.945)],.02,2),[],lambda x,z:(x,-.002,z),I['paint'],.4,True,Vector((0,-.012,0)))
    R=[[bm.verts.new((x*h,y0+(y1-y0)*t,z)) for x,t in((-1,0),(-1,.86),(-.86,1),(.86,1),(1,.86),(1,0))] for h,y0,y1,z in((.43,.0,.545,.345),(.44,.0,.550,.52),(.425,.0,.53,.66),(.40,.0,.505,.690))]
    for a,b in zip(R,R[1:]):
        for i in range(5):bm.faces.new((a[i+1],a[i],b[i],b[i+1])).material_index=I['dark']
    bm.faces.new(R[-1][::-1]).material_index=I['dark']
    for s in(-1,1):
        for k in range(3):box(bm,(s*.436,.36,.60-k*.030),(.012,.20,.012),I['engine'])
    def cushion(y,z,w,d,h=.065,m='seat',tilt=0.):   # soft edges
        P=rpoly([(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)],.045,2);L=[[bm.verts.new((x*f,y+v*f+(q*tilt),z+q)) for x,v in P] for q,f in((-h,.98),(-.018,1.),(0,.95))]
        for a,b in zip(L,L[1:]):
            for i in range(len(P)):q=(a[i],a[(i+1)%len(P)],b[(i+1)%len(P)],b[i]);f=bm.faces.new(q);f.material_index=I[m];f.normal_update();(f.normal.dot(f.calc_center_median()-Vector((0,y,z-h/2)))<0) and f.normal_flip()
        f=bm.faces.new(L[-1]);f.material_index=I[m];f.normal_update();(f.normal.z<0) and f.normal_flip()
    cushion(.25,.745,.78,.47);cushion(-.91,.735,1.16,.46,.09);box(bm,(0,-.93,.50),(1.10,.40,.30),I['dark']);box(bm,(0,.030,1.18),(.28,.055,.32),I['seat'],.06)
    sheet(bm,rpoly([(-.58,.70),(.58,.70),(.575,1.16),(-.575,1.16)],.03,2),[],lambda x,z:(x,-1.125-(z-.70)*.12,z),I['seat'],.3,True,Vector((0,-.05,0)));badge(lambda u,v,o:(-u,-1.120-(1.06+v-.70)*.12+o,1.06+v),.9,False)
    box(bm,(0,.28,.335),(1.17,.74,.030),I['dark']);box(bm,(0,-.45,.385),(1.16,.80,.03),I['dark']);box(bm,(0,-.35,.275),(.66,.66,.13),I['dark']);box(bm,(0,-1.0,.30),(.44,.50,.12),I['dark']);box(bm,(0,.40,.29),(.50,.90,.06),I['dark']);tube(bm,(-.55,yw,zw),(.55,yw,zw),.035,I['dark'],6)
    tube(bm,(0,.82,.34),(0,.690,.99),.022,I['dark'],8);tube(bm,(-.29,.660,1.030),(.29,.660,1.030),.012,I['chrome'],6);box(bm,(0,.700,1.030),(.20,.10,.085),I['dark']);sheet(bm,[(-.47,.90),(.47,.90),(.47,1.13),(-.47,1.13)],[],lambda x,z:(x,.80+(z-.90)*.12,z),I['dark'],.5,False,None)
    for s in(-1,1):tube(bm,(s*.29,.660,1.030),(s*.17,.660,1.030),.018,I['dark'],6)
    sheet(bm,[(-.49,.80),(.49,.80),(.49,.99),(-.49,.99)],[],lambda x,y:(x,y,1.118),I['dark'],.5,False,None)
    # ---- tail
    for e in(-1,1):
        q=lambda P:[(e*a,b) for a,b in P]   # lamps: clear glass, red at the bottom, in a dark frame
        sheet(bm,q(rpoly([(.392,.683),(.522,.683),(.520,.880),(.400,.880)],.022,2)),[(q(rpoly([(.406,.727),(.512,.727),(.510,.870),(.411,.870)],.014,2)),I['stripe']),(q(rpoly([(.405,.692),(.513,.692),(.513,.726),(.405,.726)],.008,2)),I['tail'])],lambda s,z:W.pt(s,z,.020),I['dark'],.2,False,lambda s,z:W.pt(s,z,-.004)-W.pt(s,z,.020))
        for z in(.762,.798,.834):sheet(bm,q([(.409,z),(.512,z),(.512,z+.0035),(.409,z+.0035)]),[],lambda s,z:W.pt(s,z,.0212),I['gcap'],.3,False,None)
        for x0,x1 in((.352,.540),):sheet(bm,q([(x0,.513),(x1,.513),(x1,.533),(x0,.533)]),[],lambda s,z:W.pt(s,z,.004),I['ambred'],.2,False,None)
        disc=lambda x,z,r,m,o:sheet(bm,[(x+r*math.cos(t),z+r*math.sin(t)) for t in np.arange(8)*math.tau/8],[],lambda s,z:W.pt(s,z,o),I[m],.2,False,lambda s,z:W.pt(s,z,o-.012)-W.pt(s,z,o));disc(e*.25,.563,.018,'dark',.018)
        for y0,x0,x1,z0,z1,t in((-1.345,.50,.63,.20,.40,-.03),(-.60,.48,.63,.145,.38,.05)):sheet(bm,[(x0,z0),(x1,z0),(x1,z1),(x0,z1)],[],lambda x,z:(e*x,y0+(z1-z)*t/.2,z),I['dark'],.5,e<0,None);sheet(bm,[(x0,z0),(x1,z0),(x1,z1),(x0,z1)],[],lambda x,z:(e*x,y0+.008+(z1-z)*t/.2,z),I['dark'],.5,e>0,None)
    P=[(-.58,.395),(.58,.395),(.58,.505),(-.58,.505)];sheet(bm,rpoly(P,.03,3),[],lambda x,z:(x,-1.388+.045*(abs(x)/.58)**4,z),I['paint'],(.12,.2),False,Vector((0,.045,0)))
    lay=lambda P,m,o,d=.012,f=(),st=(.14,.2):sheet(bm,P,f,lambda s,z:W.pt(s,z,o),I[m],st,False,lambda s,z:W.pt(s,z,o-d)-W.pt(s,z,o))
    gap=rpoly([(-.347,.490),(.347,.490),(.347,.992),(-.347,.992)],.02,2);sheet(bm,gap,[],lambda s,z:W.pt(s,z,.002),I['dark'],.2,False,None);lay(rpoly([(-.342,.495),(.342,.495),(.342,.987),(-.342,.987)],.018,2),'paint',.006,.006,[([(-.342,.513),(.342,.513),(.342,.533),(-.342,.533)],I['ambred'])])   # the hatch
    lay(soft([(-.292,.958),(0,.966),(.292,.958),(.300,.90),(.268,.75),(.222,.615),(.190,.578),(.150,.570),(-.150,.570),(-.190,.578),(-.222,.615),(-.268,.75),(-.300,.90)],2),'paint',.013,.010)
    lay(rpoly([(-.040,.895),(.040,.895),(.034,.925),(-.034,.925)],.006,1),'dark',.016,.01);disc(.312,.757,.014,'dark',.014)
    for z in(.93,.57):lay([(.335,z-.025),(.352,z-.025),(.352,z+.025),(.335,z+.025)],'paint',.014)
    lay(rpoly([(-.150,.765),(.150,.765),(.150,.868),(-.150,.868)],.008,2),'dgreen',.020,.01);badge(lambda u,v,o:W.pt(u,.700+v,.0145+o),.98,False)
    lay([(.478+.050*math.cos(t),.967+.018*math.sin(t)) for t in np.arange(14)*math.tau/14],'gblue',.005,.006);lay([(.448+.022*math.cos(t),.967+.013*math.sin(t)) for t in np.arange(8)*math.tau/8],'stripe',.0065,.003)
    # ---- front wheel: mudguard, trailing link, spring
    cr=np.array([(1.00,.47),(1.013,.545),(1.05,.60),(1.12,.622),(1.21,.612),(1.285,.586),(1.356,.53),(1.41,.47),(1.472,.400)]);li=np.array([(1.010,.455),(1.03,.43),(1.075,.395),(1.13,.41),(1.21,.425),(1.285,.435),(1.35,.428),(1.41,.412),(1.476,.396)]);wd=[.120,.140,.155,.162,.162,.156,.144,.126,.096];tt=np.linspace(0,8,13)
    from scipy.interpolate import CubicSpline as CS
    cr,li,wd=CS(range(9),cr)(tt),CS(range(9),li)(tt),CS(range(9),wd)(tt);p=2.7
    for o,m in((0.,'paint'),(-.010,'dark')):
        ph=np.linspace(-math.pi/2,math.pi/2,11 if o==0 else 7);k=1 if o==0 else 3
        R=[[bm.verts.new(((w+o)*math.copysign(abs(math.sin(t))**(2/p),t),*(l+(c-l)*(1+o*5)*math.cos(t)**(2/p)))) for t in ph] for c,l,w in zip(cr[::k],li[::k],wd[::k])]
        for a,b in zip(R,R[1:]):
            for i in range(len(ph)-1):q=(a[i],a[i+1],b[i+1],b[i]);bm.faces.new(q if o==0 else q[::-1]).material_index=I[m]
    yv,zv=1.207,.243
    tube(bm,(.045,1.10,.60),(.110,1.085,.44),.022,I['dark'],6);tube(bm,(.110,1.085,.44),(.112,1.205,.245),.018,I['dark'],6);tube(bm,(.100,1.16,.50),(.108,1.175,.28),.030,I['dark'],8);tube(bm,(.06,yv,zv),(.135,yv,zv),.022,I['dark'],8);tube(bm,(.135,yv,zv),(.142,yv,zv),.013,I['chrome'],6)
    for k in range(5):tube(bm,(.102,1.160+k*.003,.47-k*.036),(.102,1.160+k*.003,.462-k*.036),.036,I['engine'],8)
    for d in(-1,1):sheet(bm,[(-.14,.145),(.14,.145),(.13,.38),(-.13,.38)],[],lambda x,z:(x,.865-.03*(.38-z)+.004*d,z),I['dark'],.5,d>0,None)
    obj('gogo_body',bm,MATS,r,angle=50,bevel=None)
    # ---- wheels: 120/80 R12 tyres, covers with a ring of slots; the front one shows its hub on the right
    def wheel(n,x,y,e,R=.246,w=.125):
        b=bmesh.new();h=w/2;n_=18
        def lathe(P,m,turn):
            L=[[b.verts.new((px,pr*math.cos(t),pr*math.sin(t))) for t in np.arange(n_)*math.tau/n_] for px,pr in P]
            for A_,B_ in zip(L,L[1:]):
                for i in range(n_):q=(A_[i],A_[(i+1)%n_],B_[(i+1)%n_],B_[i]);b.faces.new(q[::-1] if turn else q).material_index=I[m]
            return L
        def cap(s):   # the cover
            f=lambda a:(s*(h*.80-.004+.020*(1-(a/.172)**2)),a)
            L=lathe([(s*h*.55,.176),f(.170),f(.110),f(.036),(s*(h*.80+.026),.034)],'gcap',s<0);F=b.faces.new(L[-1]);F.material_index=I['gcap'];F.normal_update();(F.normal.x*s<0) and F.normal_flip()
            for k in range(10):
                for j in range(2):
                    t0,t1=[(k+.10+.40*c)*math.tau/10 for c in(j,j+1)];q=[b.verts.new((f(a)[0]+s*.0015,a*math.cos(t),a*math.sin(t))) for a,t in((.150,t0),(.158,t0),(.158,t1),(.150,t1))];F=b.faces.new(q);F.material_index=I['dark'];F.normal_update();(F.normal.x*s<0) and F.normal_flip()
        def hub(s):
            lathe([(s*h*.55,.176),(s*h*.78,.170),(s*h*.15,.142)],'gcap',s<0);L=lathe([(s*h*.15,.142),(s*h*.50,.085),(s*h*.60,.03)],'dark',s<0);F=b.faces.new(L[-1]);F.material_index=I['dark'];F.normal_update();(F.normal.x*s<0) and F.normal_flip()
        lathe([(-h*.60,.172),(-h*.94,.190),(-h*.94,R-.014),(-h*.60,R),(h*.60,R),(h*.94,R-.014),(h*.94,.190),(h*.60,.172)],'tyre',False)
        if e:cap(e);hub(-e)
        else:cap(-1);hub(1)
        obj(n,b,MATS,r,(x,y,R),bevel=None)
    wheel('gogo_wf',0,yv,0);wheel('gogo_wl',-.545,yw,-1);wheel('gogo_wr',.545,yw,1)
