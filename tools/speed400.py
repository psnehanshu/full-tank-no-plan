"""The player's roadster: a Triumph Speed 400 with a red tank front, white tank rear and blacked-out engine.  models.py calls build(globals()).  y is forward, x right, z up; y = 0 is halfway between the axles.
Measured in one photo of the right side: the camera was solved from both tyres, the axles and the seat height; CAM holds it and P(px, py, x) is the place where the line of sight through a picture point
crosses the plane x.  1.386 m wheelbase, 110/70 R17 and 150/60 R17 tyres, forks at 24.6 degrees with 102 mm trail.  The rider comes from people.py."""
import bmesh,math,numpy as np
from mathutils import Matrix,Vector
from twowheel import skinover,pod,pipe,disc,box
from meteor import tankskin,puck,puff,fender,smooth,fine,slab,wheel,letters
from skin import words
MATS=['paint','autoblack','seat','dark','helmet','chrome','engine','lamp','tail','amber','rim','glass','tyre','stripe','gold'];PAINT,GLOSS,SEAT,DARK,SATIN,CHROME,METAL,LAMP,TAIL,AMBER,ALU,GLASS,TYRE,WHITE,GOLD=range(15)
FY,RY,FR,RR=.693,-.693,.293,.306;RAKE=math.radians(24.6);PIV=(0,.658,.293)
CAM=(2.3705,.4977,.8317,-.2095,-.0857,.0641,1378.2)
def P(px,py,x=0.):
    a,b,r,F=CAM[3:];f=np.array([-math.cos(a)*math.cos(b),math.sin(a)*math.cos(b),math.sin(b)]);s=np.cross(f,(0,0,1));s/=np.linalg.norm(s);u=np.cross(s,f);s,u=s*math.cos(r)+u*math.sin(r),u*math.cos(r)-s*math.sin(r)
    d=f*F+s*(px-640)-u*(py-486);t=(x-CAM[0])/d[0];y,z=CAM[1]+d[1]*t,CAM[2]+d[2]*t;return (float(y),float(z if z<.3 else .3+(z-.3)*.95))   # the seat is known to be .80 high
def L(Q,x):return [P(a,b,x) for a,b in Q]
B=((1,0),(.985,.50),(.94,.86),(.86,.98),(.40,1.02))
def build(M):
    obj,empty=M['obj'],M['empty'];top=empty('speed400');bm=bmesh.new();mir=lambda f:[f(s) for s in(-1,1)]
    # ---- tank: red in front, white behind a slanting line, a thin black stripe between them
    #    y     top  width widest-z line-x line-z low-x low-z
    K=[(-.190,.814,.045,.802,.043,.786,.038,.776),(-.172,.842,.082,.816,.078,.776,.070,.760),(-.143,.878,.099,.835,.093,.765,.081,.745),(-.091,.918,.116,.850,.106,.756,.090,.733),(-.030,.941,.130,.860,.117,.744,.100,.720),(.040,.959,.143,.864,.128,.733,.108,.708),
       (.100,.967,.151,.863,.134,.726,.112,.698),(.163,.964,.153,.860,.135,.726,.110,.695),(.220,.951,.148,.855,.128,.733,.101,.700),(.270,.935,.134,.850,.114,.749,.089,.717),(.315,.913,.109,.846,.093,.776,.072,.748),(.340,.886,.078,.842,.068,.800,.054,.780),(.353,.862,.042,.838,.038,.815,.032,.806)]
    n0=len(bm.faces);ys=np.r_[-.190,-.181,-.172,-.158,-.143,np.linspace(-.115,.24,14),.27,.295,.315,.33,.34,.348,.353];tankskin(bm,K,ys)
    d=Vector((0,.183,.170)).normalized();no=Vector((0,-d.z,d.y))
    for off in(-.006,.006):
        bm.faces.ensure_lookup_table();F=bm.faces[n0:];bmesh.ops.bisect_plane(bm,geom=list({v for f in F for v in f.verts})+list({e for f in F for e in f.edges})+list(F),plane_co=Vector((0,-.026,.815))+no*off,plane_no=no)
    bm.faces.ensure_lookup_table()
    for f in bm.faces[n0:]:q=(f.calc_center_median()-Vector((0,-.026,.815))).dot(no);f.material_index=PAINT if q<-.006 else DARK if q<.006 else WHITE
    def on(y,z):   # half width of the tank's skin
        _,zt,w,zw,xl,zl,xb,zb=smooth(K,[min(.35,max(-.185,y))])[0];return w*max(0,1-(max(0,z-zw)/(zt-zw))**2.15)**(1/2.35) if z>zw else w+(xl-w)*min(1,(zw-z)/(zw-zl))**1.9
    for s in(-1,1):
        o=P(764,339,.15);a=-.30;words(M,'TRIUMPH',.040,WHITE,bm,lambda u,v,s=s:(lambda y,z:(s*(on(y,z)+.0022),y,z))(o[0]+(u if s>0 else -u)*math.cos(a)-(v if s>0 else v)*math.sin(a),o[1]+(u if s>0 else -u)*math.sin(a)+v*math.cos(a)),0,1.02,.05)
        for Q,w in(([(701,296),(703,285),(714,281),(740,293),(775,309),(806,323)],.0026),([(701,347),(705,378),(710,405),(717,433)],.0026),([(702,341),(722,349),(739,357)],.0030),([(739,357),(728,382),(717,409)],.0042),([(709,365),(733,365)],.0030),
                    ([(744,437),(766,427),(788,410),(806,394),(823,375)],.0026),([(783,372),(770,398),(757,425)],.0042),([(783,372),(798,390)],.0030),([(793,364),(809,382)],.0030)):
            q=L(Q,.14);pipe(bm,[(s*(on(y,z)+.0006),y,z) for y,z in q],w,WHITE,5,0)   # thin white lines, the flag graphic
    y,z=P(748,277);puck(bm,(0,y-.01,z-.006),(0,.04,1),[(0,.050),(.008,.049),(.012,.043),(.012,.037),(.016,.034),(.017,0)],ALU,26)
    # ---- seat in one piece with a step, white stitching
    S=[(-.176,.816,.066,.800,.070,.752),(-.195,.826,.092,.800,.098,.738),(-.240,.824,.112,.788,.120,.718),(-.335,.816,.136,.775,.142,.709),(-.392,.820,.146,.776,.148,.706),(-.470,.843,.146,.795,.144,.718),(-.530,.868,.137,.822,.135,.742),(-.575,.884,.123,.846,.125,.764),(-.600,.887,.113,.856,.118,.780),(-.670,.892,.110,.866,.114,.802),(-.751,.900,.108,.876,.108,.823),(-.820,.902,.100,.880,.098,.840),(-.858,.893,.080,.875,.078,.850),(-.879,.876,.050,.868,.048,.856)]
    R=[]
    for y,zt,xe,ze,xb,zb in smooth(S,np.r_[-.176,-.184,-.195,-.215,np.linspace(-.24,-.60,15),np.linspace(-.64,-.82,6),-.842,-.858,-.870,-.879]):
        h=[(xe*t,zt-(zt-ze)*t**2.7) for t in np.linspace(0,1,8)]+[(xe+.004,ze-.008),(xe+(xb-xe)*.4+.005,ze+(zb-ze)*.5),(xb,zb),(xb*.5,zb-.004)];R.append([(x,y,z) for x,z in h]+[(-x,y,z) for x,z in h[:0:-1]])
    skinover(bm,R,SEAT);mir(lambda s:pipe(bm,[(s*(xe+.005),y,ze-.006) for y,zt,xe,ze,xb,zb in smooth(S,np.linspace(-.21,-.80,18))],.0013,WHITE,4,0))
    y,zt,xe,ze,xb,zb=smooth(S,[-.585])[0];pipe(bm,[(xe*t,y+.035*t*t,zt-(zt-ze)*abs(t)**2.7+.0006) for t in np.linspace(-1,1,13)],.0014,WHITE,4,0)
    # ---- tail: grab rails, slim lamp, arm with blinkers and the plate
    for s in(-1,1):pipe(bm,[(s*.108,*P(268,366,.1)),(s*.122,*P(240,350,.12)),(s*.124,*P(200,338,.12)),(s*.112,*P(168,308,.11)),(s*.094,*P(157,286,.09)),(s*.086,*P(172,277,.08)),(s*.084,*P(212,287,.08))],[.010,.012,.0125,.0125,.0125,.012,.009],SATIN,8)
    pipe(bm,[(-.094,*P(157,288,.09)),(0,P(157,288)[0]-.012,P(157,288)[1]),(.094,*P(157,288,.09))],.011,SATIN,8)
    pod(bm,[(-.70,.800,.100,.030,3),(-.80,.812,.088,.034,3),(-.88,.822,.068,.032,3),(-.905,.826,.052,.026,3)],GLOSS,16);pod(bm,[(-.895,.824,.058,.022,3.5),(-.918,.826,.052,.020,3.5),(-.928,.828,.040,.014,3.5)],TAIL,16)
    A=L([(222,364),(190,368),(160,372),(128,384),(102,398)],0);pipe(bm,[(0,*q) for q in A],[.024,.022,.019,.017,.016],SATIN,10);a,b=Vector((0,*P(98,412))),Vector((0,*P(60,516)));pn=(a+b)/2;ang=math.atan2((a-b).y,(a-b).z);box(bm,pn,(.196,.008,(a-b).length),DARK,-ang);box(bm,(0,A[-1][0],A[-1][1]-.012),(.15,.030,.022),DARK)
    def blink(s,y,z,x0,x,f):   # flat indicator on a short stalk
        pipe(bm_,[(s*x0,y,z),(s*(x-.03),y,z)],.008,SATIN,8,0);R=[]
        for k,(dx,w,h) in enumerate(((-.038,.008,.008),(-.030,.020,.014),(0,.030,.016),(.030,.020,.012),(.040,.006,.005))):R.append([(s*(x+dx),y+w*math.cos(a),z+h*math.sin(a)) for a in np.arange(12)*math.tau/12])
        skinover(bm_,R,SATIN);R=[[(s*(x+dx),y+f*(.012+w*math.cos(a)),z+h*math.sin(a)) for a in np.linspace(-1.5,1.5,8)] for dx,w,h in((-.026,.012,.009),(0,.022,.012),(.026,.012,.008))];skinover(bm_,R,AMBER)
    bm_=bm;mir(lambda s:blink(s,A[-1][0]+.008,A[-1][1]+.006,.01,.125,-1));pod(bm,[(pn.y-.075,pn.z-.115,.026,.014,4),(pn.y-.068,pn.z-.113,.026,.014,4)],TAIL,8)
    # ---- side panels: black with a white field, grille below; frame tubes
    PB=L([(388,432),(425,416),(480,414),(530,424),(566,446),(556,466),(530,478),(505,492),(480,486),(440,468),(410,455),(396,445)],.12);PW=L([(425,425),(450,421),(490,424),(530,432),(545,443),(546,458),(536,470),(518,469),(500,463),(478,452),(455,443),(432,434)],.13)
    for s in(-1,1):
        puff(bm,PB,s,.090,.040,GLOSS,2,B);puff(bm,PW,s,.118,.0165,WHITE,2,((1,0),(.97,.7),(.90,.95),(.5,1.02)));o=P(487,438,.13)
        words(M,'SPEED 400',.0195,DARK,bm,lambda u,v,s=s:(s*.1352,o[0]+(u if s>0 else -u)*.985+v*.1,o[1]+v+(u if s>0 else -u)*-.10),.25,1.05)
        for q0,q1 in(((446,470),(498,490)),((456,490),(486,500))):a,b=P(*q0,.12),P(*q1,.12);box(bm,(s*.118,(a[0]+b[0])/2,(a[1]+b[1])/2),(.016,abs(b[0]-a[0]),.014),METAL,math.atan2(b[1]-a[1],b[0]-a[0]))
        pipe(bm,[(s*.095,*P(262,368,.1)),(s*.112,*P(300,384,.11)),(s*.124,*P(365,424,.12)),(s*.130,*P(410,490,.13)),(s*.132,*P(450,544,.13))],[.013,.015,.016,.016,.016],SATIN,10);puck(bm,(s*.136,*P(445,543,.14)),(s,0,0),[(0,.024),(.012,.024),(.016,.018),(.016,.010),(.012,0)],METAL,14)
        pipe(bm,[(s*.026,.395,.82),(s*.060,.30,.790),(s*.090,.12,.745),(s*.108,-.01,.722),(s*.122,-.085,.640),(s*.124,-.150,.535),(s*.122,-.215,.430)],[.018,.018,.018,.018,.018,.018,.020],DARK,10);pipe(bm,[(s*.026,.388,.77),(s*.062,.345,.640),(s*.085,.285,.480),(s*.090,.245,.360)],.017,DARK,10)
        pipe(bm,[(s*.10,-.17,.735),(s*.105,-.40,.735),(s*.095,-.62,.775)],.011,DARK,8)
        # swing arm, its cover with a triangle, heel guards and footpegs
        R=[]
        for y,z,w,h,x in((-.170,.405,.020,.040,.098),(-.26,.392,.018,.042,.104),(-.42,.362,.016,.036,.110),(-.60,.326,.015,.028,.116),(-.70,.308,.014,.030,.120),(-.735,.302,.013,.024,.120)):R.append([(s*x+w*math.copysign(abs(math.cos(a))**.5,math.cos(a)),y,z+h*math.copysign(abs(math.sin(a))**.5,math.sin(a))) for a in np.arange(12)*math.tau/12])
        skinover(bm,R,SATIN);box(bm,(s*.138,-.700,.306),(.008,.085,.040),METAL);puck(bm,(s*.138,RY,RR),(s,0,0),[(0,.019),(.010,.019),(.012,.013),(.020,.012),(.020,0)],METAL,10)
        puff(bm,L([(510,560),(530,548),(575,566),(577,600),(566,655),(545,660),(520,650),(512,600)],.13),s,.095,.040,SATIN,2,B);tri=L([(519,588),(560,614),(555,622),(524,634),(519,630)],.14);tr2=L([(526,602),(547,615),(528,622)],.14);puff(bm,tri,s,.130,.010,METAL,1,((1,0),(.95,.9),(.5,1)));puff(bm,tr2,s,.139,.0025,DARK,1,((1,0),(.9,.9),(.5,1)))
        puff(bm,L([(413,557),(440,568),(480,584),(486,610),(495,640),(470,641),(448,606),(425,574)],.16),s,.140,.012,METAL,1,((1,0),(.95,.9),(.5,1)))
        for h in([(437,580),(470,592),(474,602),(452,592)],[(458,606),(478,614),(481,626),(468,622)]):puff(bm,L(h,.16),s,.150,.0035,DARK,1,((1,0),(.9,.9),(.5,1)))
        y,z=P(487,668,.24);pipe(bm,[(s*.135,y+.005,z+.030),(s*.170,y,z+.008),(s*.262,y-.004,z)],[.014,.015,.014],DARK,8,0);box(bm,(s*.222,y-.002,z+.013),(.085,.030,.006),SEAT)
        pipe(bm,[(s*.138,-.315,.52),(s*.160,-.42,.44),(s*.185,-.425,.455),(s*.235,-.435,.475)],[.012,.012,.012,.011],SATIN,8,0)   # passenger's
    box(bm,(0,-.31,.60),(.19,.25,.20),DARK);box(bm,(0,-.05,.665),(.17,.22,.11),DARK);box(bm,(0,-.50,.735),(.17,.30,.06),DARK,-.16)
    a,b=Vector((-.03,-.30,.66)),Vector((-.03,-.42,.40));q=(b-a);n=q.normalized();u=Vector((1,0,0));v=n.cross(u);pipe(bm,[a,b],.018,SATIN,8,0);pipe(bm,[a+n*(.04+t*(q.length-.08))+(u*math.cos(t*math.tau*7)+v*math.sin(t*math.tau*7))*.034 for t in np.linspace(0,1,63)],.0065,TAIL,5,0)   # single shock
    fender(bm,RY,RR,[(20,.330,.070,.02),(35,.334,.082,.035),(62,.336,.084,.035),(78,.334,.074,.02)],DARK,12);pipe(bm,[(-.088,-.17,.425),(-.088,-.693,.378)],.0055,METAL,5,0);pipe(bm,[(-.088,-.17,.345),(-.088,-.693,.234)],.0055,METAL,5,0);box(bm,(-.096,-.43,.420),(.030,.44,.012),SATIN,.09)
    # ---- engine, all black with a few bright fin edges
    pod(bm,[(-.165,.385,.085,.080,3.4),(-.12,.375,.108,.105,3.4),(.06,.365,.112,.115,3.4),(.16,.370,.100,.095,3.2),(.195,.380,.070,.060,3)],SATIN,18);box(bm,(0,.02,.245),(.16,.24,.05),DARK)
    RC=L([(578,600),(592,584),(625,578),(668,582),(700,600),(714,632),(706,676),(686,702),(645,716),(606,710),(583,690),(574,645)],.13);puff(bm,RC,1,.098,.045,GLOSS,2,B);c=P(628,642,.145);puck(bm,(.140,*c),(1,0,0),[(0,.074),(.007,.072),(.011,.060),(.011,0)],GLOSS,28)
    t=L([(613,629),(638,635),(622,655)],.15);puff(bm,t,1,.1505,.0022,METAL,1,((1,0),(.9,.9),(.5,1)));t=L([(619,634),(631,637),(623,647)],.15);puff(bm,t,1,.1520,.0016,GLOSS,1,((1,0),(.9,.9),(.5,1)))
    for q in((584,610),(606,585),(640,574),(690,592),(712,626),(708,672),(672,710),(614,704),(584,678)):puck(bm,(.128,*P(*q,.13)),(1,0,0),[(0,.0070),(.010,.0066),(.010,0)],METAL,8)
    LC=[(.185,.44),(.170,.33),(.10,.275),(.0,.265),(-.06,.30),(-.10,.36),(-.09,.44),(-.03,.485),(.06,.495),(.14,.49)];puff(bm,LC,-1,.098,.050,GLOSS,2,B);puck(bm,(-.146,.065,.385),(-1,0,0),[(0,.070),(.007,.068),(.011,.056),(.011,0)],GLOSS,26)
    for a in np.arange(9)*math.tau/9:puck(bm,(-.128,.045+.118*math.cos(a),.380+.096*math.sin(a)),(-1,0,0),[(0,.0070),(.012,.0066),(.012,0)],METAL,8)
    slab(bm,.085,.545,.082,.076,.15,DARK,DARK,.04,tilt=.10)
    for i in range(7):slab(bm,.083-.0012*i,.505+.0155*i,.104,.080,.0055,DARK,METAL if i%2==0 else SEAT,.045,tilt=.10)
    R=[]
    for z,hx,hy in((.612,.104,.084),(.640,.108,.088),(.668,.104,.084),(.690,.088,.070),(.700,.060,.050)):R.append([(hx*np.sign(c)*abs(c)**.55,.082+hy*np.sign(q)*abs(q)**.55,z) for c,q in((math.cos(a),math.sin(a)) for a in np.arange(24)*math.tau/24)])
    skinover(bm,R,SATIN)
    for s in(-1,1):
        for y in(.03,.13):puck(bm,(s*.104,y,.662),(s,0,0),[(0,.018),(.008,.017),(.010,0)],SATIN,14)
        I=L([(552,522),(565,498),(592,456),(622,450),(631,458),(629,492),(604,514),(566,526)],.13);puff(bm,I,s,.092,.030,METAL,2,B);puff(bm,L([(588,492),(606,480),(612,482),(610,490),(592,502)],.14),s,.120,.0045,DARK,1,((1,0),(.9,.9),(.5,1)))   # cover of the injection
    # ---- radiator, leaning like the forks, and its frame
    for y,z,w,h,d_,m in((.330,.500,.270,.345,.030,DARK),(.349,.500,.250,.320,.004,SEAT)):box(bm,(0,y,z),(w,d_,h),m,.24)
    for i in range(17):z=.355+i*.0185;box(bm,(0,.352-(z-.5)*.245+.0,z),(.236,.003,.0035),SATIN,.24)
    for s in(-1,1):box(bm,(s*.138,.332,.500),(.014,.046,.355),SATIN,.24);puff(bm,L([(822,408),(880,392),(886,396),(852,425),(828,425)],.13),s,.095,.030,GLOSS,1,B)
    # ---- exhaust: pipe out of the head, down in front of the engine, black silencer on the right
    H=[(.050,*P(722,518,.05)),(.058,*P(745,519,.06)),(.066,*P(775,540,.06)),(.074,*P(787,580,.07)),(.080,*P(768,630,.08)),(.096,*P(728,700,.10)),(.120,*P(690,731,.12)),(.138,*P(640,738,.14)),(.150,*P(545,720,.15)),(.160,*P(460,696,.16)),(.178,*P(405,668,.18)),(.186,*P(382,656,.19))]
    pipe(bm,H,[.021]*6+[.023,.027,.027,.026,.024,.022],SEAT,14);puck(bm,(.046,H[0][1]-.012,H[0][2]),(.1,1,0),[(0,.032),(.016,.032),(.020,.024)],METAL,14)
    a,b=Vector((.190,*P(381,656,.19))),Vector((.205,*P(189,536,.2)));n=(b-a).normalized();v=Vector((1,0,0));v=(v-n*v.dot(n)).normalized();w=n.cross(v);LN=(b-a).length;R=[];ms=[]
    for t,k,m in((-.01,.42,SEAT),(.0,.66,SEAT),(.05,.86,SEAT),(.13,.97,SEAT),(.14,1.0,SEAT),(.50,1.03,SEAT),(.855,1.03,SEAT),(.86,1.0,ALU),(.955,.93,ALU),(1.0,.74,ALU),(1.0,.60,DARK),(.97,.58,DARK),(.97,.02,DARK)):
        q=[]
        for g in np.arange(22)*math.tau/22:c,e=math.cos(g),math.sin(g);q.append(a+n*(LN*t)+v*(.050*k*math.copysign(abs(c)**.8,c))+w*(.060*k*math.copysign(abs(e)**.8,e)))
        R.append(q);ms.append(m)
    V=[[bm.verts.new(p) for p in r] for r in R]
    for p,q,m in zip(V,V[1:],ms):
        for i in range(22):bm.faces.new((p[i],p[(i+1)%22],q[(i+1)%22],q[i])).material_index=m
    HS=L([(235,508),(258,518),(304,556),(292,580),(278,580),(252,552),(236,528)],.25);puff(bm,HS,1,.246,.014,GLOSS,1,B)
    for q in((250,532),(288,562)):puck(bm,(.258,*P(*q,.255)),(1,0,0),[(0,.009),(.006,.008),(.006,0)],METAL,10)
    pipe(bm,[(.20,*P(345,560,.2)),(.150,*P(350,528,.15))],.011,SATIN,8)
    pipe(bm,[(-.095,-.10,.250),(-.125,-.17,.195),(-.140,-.37,.175)],[.014,.011,.010],DARK,8);box(bm,(-.143,-.385,.172),(.030,.055,.008),DARK)   # side stand, folded
    for s in(-1,1):pipe(bm,[(s*.135,-.10,.335),(s*.160,-.05,.315),(s*.170,.03,.300 if s>0 else .345)],.007,DARK,8);pipe(bm,[(s*.165,.03,.300 if s>0 else .345),(s*.205,.032,.300 if s>0 else .345)],.009,DARK,8,0)
    obj('speed400_body',bm,MATS,top,angle=42)
    # ---- what turns with the handlebar
    bm=bm_=bmesh.new();Y=lambda z,o=.035:PIV[1]+o-(z-PIV[2])*math.tan(RAKE);X=.096
    for s in(-1,1):
        x=s*X;pipe(bm,[(x,Y(.950),.950),(x,Y(.945),.945),(x,Y(.845),.845),(x,Y(.60),.60),(x,Y(.500),.500),(x,Y(.490),.490)],[.024,.0265,.0265,.0275,.0285,.0265],GOLD,18,0);pipe(bm,[(x,Y(.50),.50),(x,Y(.385),.385)],.0205,CHROME,16,0);puck(bm,(x,Y(.951),.951),(0,-.416,.909),[(0,.024),(.004,.022),(.004,.013),(.009,.011),(.009,0)],GOLD,18)
        pipe(bm,[(x,Y(.405),.405),(x,Y(.395),.395),(x,Y(.33),.33),(x,FY-.004,FR+.010),(x,FY+.002,FR-.020)],[.021,.0265,.0265,.024,.018],SATIN,14,0);puck(bm,(s*(X+.016),FY,FR),(s,0,0),[(0,.022),(.010,.021),(.014,.012),(.014,0)],SATIN,14)
        G=[(Y(.525)+.020,.525),(Y(.525)+.048,.520),(Y(.42)+.046,.42),(Y(.34)+.030,.335),(Y(.33)+.012,.33),(Y(.42)+.018,.42)];puff(bm,G,s,X+.004,.026,SATIN,1,B)   # fork guard
        t=Vector((0,-math.sin(RAKE),math.cos(RAKE)));q=Vector((0,t.z,-t.y));c=Vector((s*(X+.0265),Y(.605)+.004,.605));skinover(bm,[[c+Vector((s*dx,0,0))+t*(.045*k*math.copysign(abs(math.sin(w))**.5,math.sin(w)))+q*(.0105*k*math.copysign(abs(math.cos(w))**.5,math.cos(w))) for w in np.arange(12)*math.tau/12] for dx,k in((-.004,1),(.0035,1),(.005,.9))],AMBER)
        # alloy brackets of the headlamp, blinkers on the lower clamp
        a,b,c,d0=Vector((s*.118,Y(.90)+.020,.900)),Vector((s*.118,Y(.79)+.030,.800)),Vector((s*.108,.585,.800)),Vector((s*.108,.590,.872))
        for p,q_ in((a,d0),(b,c),(a,b),(c,d0)):pipe(bm,[p,q_],.0085,METAL,7,0)
        for p in(c,d0):puck(bm,p,(s,0,0),[(0,.012),(.006,.011),(.006,0)],METAL,10)
        blink(s,Y(.775)+.045,.775,.10,.175,1)
        # bar: bare metal, up and back; grips, levers, round mirrors on the bar ends
        pipe(bm,[(0,.352,.985),(s*.060,.352,.985),(s*.110,.345,.998),(s*.175,.300,1.022),(s*.230,.262,1.030),(s*.300,.225,1.026)],[.014,.014,.013,.0115,.0112,.0112],ALU,10)
        g0,g1=Vector((s*.268,.238,1.030)),Vector((s*.390,.180,1.018));d=(g1-g0).normalized();pipe(bm,[g0,g0+d*.004,g0+d*.012,g1-d*.010,g1-d*.004],[.014,.0195,.0168,.0168,.0190],SEAT,12,0);puck(bm,g1-d*.004,d,[(0,.0175),(.016,.0175),(.020,.013),(.020,0)],SATIN,12)
        c=g0-d*.024;puck(bm,c-d*.022,d,[(0,.014),(.003,.023),(.042,.024),(.046,.017)],SATIN,12);box(bm,c+Vector((0,-.010,.006)),(.044,.040,.038),SATIN,.2);h=c+Vector((-s*.030,.018,.006));box(bm,h,(.040,.032,.026),DARK,.2)
        pipe(bm,[h+Vector((0,.016,0)),h+Vector((s*.040,.036,-.004)),h+Vector((s*.105,.014,-.014)),h+Vector((s*.170,-.014,-.022))],[.008,.0075,.006,.008],SATIN,8)
        e0=g1+d*.006;pipe(bm,[e0,e0+Vector((s*.012,.040,-.004)),e0+Vector((s*.010,.085,.020)),e0+Vector((s*.002,.100,.052))],[.011,.009,.008,.007],SATIN,8);o=e0+Vector((s*.004,.096,.090));f=Vector((-s*.34,-1,.06)).normalized()
        puck(bm,o+f*-.018,f,[(0,.018),(.003,.036),(.009,.049),(.016,.0545),(.021,.0535)],SATIN,24);puck(bm,o+f*-.018,-f,[(0,.018),(.003,.012),(.003,0)],SATIN,14);puck(bm,o+f*.0035,f,[(-.006,.004),(-.006,.0520),(0,.0520),(.0005,0)],CHROME,24)
    for z,w_,t in((.795,.205,.045),(.915,.200,.030)):box(bm,(0,Y(z)-.022,z),(w_+.045,.078,t),SATIN,-RAKE)
    pipe(bm,[(0,Y(.80)-.035,.80),(0,Y(.92)-.035,.92)],.030,DARK,12,0)
    for s in(-1,1):pipe(bm,[(s*.042,Y(.925)-.030,.925),(s*.042,.352,.975)],.016,SATIN,10,0);puck(bm,(s*.030,.352,.985),(s,0,0),[(0,.022),(.024,.022)],SATIN,12)
    # headlamp: short black bowl, bright ring, daytime light as a ring with a bar
    n=(0,1,-.06);c=Vector((0,.500,.842));puck(bm,c,n,[(0,.045),(.012,.072),(.035,.088),(.070,.094),(.105,.095)],GLOSS,32);puck(bm,c+Vector((0,.103,-.006)),n,[(0,.0955),(.004,.099),(.016,.099),(.024,.094),(.026,.088)],SATIN,36);q=c+Vector((0,.126,-.0075))
    puck(bm,q,n,[(.001,.0885),(.004,.083),(.003,.076)],LAMP,36);puck(bm,q,n,[(-.03,.004),(-.03,.076),(.002,.076),(-.004,.066),(-.008,.040),(-.008,0)],GLASS,32)
    for s in(-1,1):
        for z in(.027,-.027):puck(bm,q+Vector((s*.030,-.006,z)),n,[(0,.021),(.004,.019),(.002,.010),(.002,0)],CHROME,16)
    box(bm,q+Vector((0,-.002,0)),(.150,.006,.011),LAMP);box(bm,q+Vector((0,.000,0)),(.052,.008,.014),SATIN)
    # dial with its small screen
    f=(0,-.66,.75);o=Vector((-.018,.452,.978));puck(bm,o,f,[(0,.030),(.014,.050),(.040,.058),(.044,.062),(.050,.062),(.052,.056)],SATIN,28);N=Vector(f).normalized();U=Vector((0,N.z,-N.y));Q=o+N*.0505;puck(bm,Q,f,[(-.02,.004),(-.02,.0565),(0,.0565),(.0005,0)],GLASS,28)
    for k in range(12):
        a=math.radians(230-k*23);d=Vector((math.cos(a),0,0))+U*math.sin(a);t=Vector((-math.sin(a),0,0))+U*math.cos(a);w=.0016 if k%2==0 else .0009;bm.faces.new([bm.verts.new(Q+N*.0012+d*r+t*e) for r,e in((.041,-w),(.051,-w),(.051,w),(.041,w))]).material_index=LAMP
    a=math.radians(225);d=Vector((math.cos(a),0,0))+U*math.sin(a);t=Vector((-math.sin(a),0,0))+U*math.cos(a);bm.faces.new([bm.verts.new(Q+N*.002+d*r+t*e) for r,e in((-.008,-.002),(.043,-.0006),(.043,.0006),(-.008,.002))]).material_index=TAIL
    bm.faces.new([bm.verts.new(Q+N*.0008+Vector((x,0,0))+U*y) for x,y in((.000,-.030),(.040,-.030),(.040,.018),(.000,.018))]).material_index=METAL
    for a in(((-.235,.27,1.02),(-.15,.42,1.03),(-.06,.47,.95),(-.05,.44,.82)),((.235,.27,1.02),(.16,.43,1.02),(.07,.48,.95),(.06,.44,.82))):pipe(bm,a,.0042,DARK,5)
    pipe(bm,[(-.10,.43,.80),(-.135,.52,.70),(-.130,.60,.55),(-.105,.60,.42)],.0042,DARK,5)
    fender(bm,FY+.002,FR,[(66,.304,.050,.012),(74,.311,.062,.024),(95,.316,.068,.030),(125,.316,.069,.031),(150,.312,.068,.030),(163,.308,.060,.020)],SATIN,22)
    for s in(-1,1):box(bm,(s*.080,Y(.565)+.02,.575),(.014,.10,.040),SATIN,-.35)
    pod(bm,[(.560,.350,.022,.032,3),(.580,.352,.028,.048,3.4),(.620,.372,.028,.048,3.4),(.640,.376,.020,.032,3)],SATIN,12,-.086)   # brake caliper
    bm.transform(Matrix.Translation((-PIV[0],-PIV[1],-PIV[2])));fork=obj('speed400_fork',bm,MATS,top,PIV,angle=42)
    wheel(M,'speed400_wf',fork,FY,FR,.112,.218,(0,FY-PIV[1],FR-PIV[2]),[(-.062,.108,.150,2,5)]);wheel(M,'speed400_wr',top,RY,RR,.152,.218,(0,RY,RR),[(.080,.080,.115,2,5),(-.088,.060,.100,3,5)])
    e=empty('speed400_pb');e.parent=top;e.location=pn+Vector((0,-.010,0));e['tilt']=ang;e=empty('speed400_pf');e.parent=fork;e.location=(0,.583-PIV[1],.690-PIV[2])
