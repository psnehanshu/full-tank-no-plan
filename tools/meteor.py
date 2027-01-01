"""The player's motorcycle: a Royal Enfield Meteor 350.  models.py calls build(globals()).  y is forward, x right, z up; y = 0 is halfway between the axles.
Positions were measured in photos (camera positions and named points solved together, tyre and wheelbase sizes as the anchor): 1.40 m wheelbase,
100/90-19 and 140/70-17 tyres, forks at 26 degrees.  Everything that turns with the handlebar is a piece of its own, hung on the steering axis.
The rider comes from people.py and is posed for this seat, these grips and these pegs."""
import bmesh,math,numpy as np
from mathutils import Matrix,Vector
from twowheel import skinover,pod,pipe,disc,box
MATS=['paint','autoblack','seat','dark','helmet','chrome','engine','lamp','tail','amber','rim','glass','tyre'];PAINT,GLOSS,SEAT,DARK,SATIN,CHROME,METAL,LAMP,TAIL,AMBER,ALU,GLASS,TYRE=range(13)
FY,RY,FR,RR=.700,-.700,.331,.314   # axles and tyre radii
RAKE=math.radians(26);PIV=(0,.638,.301)   # the steering axis goes through this point, leaning back
ease=lambda K,x,k:float(np.interp(x,[q[0] for q in K],[q[k] for q in K]))
def smooth(K,ys):   # rows of numbers over their first column, joined by curves without overshoot
    from scipy.interpolate import PchipInterpolator as P
    K=np.array(K,float);o=np.argsort(K[:,0]);K=K[o];return np.column_stack([ys]+[P(K[:,0],K[:,i])(ys) for i in range(1,K.shape[1])])
def tank(bm):
    #   y      top    width  widest line-x  line-z low-x  low-z
    K=[(-.172,.812,.030,.806,.026,.800,.022,.792),(-.160,.826,.070,.815,.064,.800,.056,.786),(-.130,.853,.103,.826,.094,.806,.082,.778),(-.085,.893,.131,.842,.118,.797,.103,.765),(-.030,.945,.149,.856,.133,.784,.116,.753),(.040,.997,.157,.866,.141,.774,.122,.744),
       (.100,1.018,.157,.870,.142,.771,.122,.742),(.150,1.020,.153,.870,.138,.775,.117,.747),(.200,1.009,.143,.868,.128,.785,.107,.760),(.245,.989,.124,.868,.110,.800,.092,.778),(.276,.966,.096,.870,.085,.818,.070,.800),(.292,.938,.060,.872,.052,.835,.042,.822)]
    ys=np.r_[np.linspace(-.172,-.13,4),np.linspace(-.10,.20,11),.225,.248,.266,.281,.292];tankskin(bm,K,ys)
    c=(0,.150,1.014);puck(bm,c,(0,.10,1),[(.0,.046),(.008,.045),(.011,.040),(.011,.033),(.014,.030),(.015,.0)],CHROME,24)   # filler cap
def tankskin(bm,K,ys):
    R=[]
    for y,zt,w,zw,xl,zl,xb,zb in smooth(K,ys):
        h=[(w*math.sin(a)**(2/2.35),zw+(zt-zw)*math.cos(a)**(2/2.15)) for a in np.linspace(0,math.pi/2,9)]
        for t in (.35,.7,1):h.append((w+(xl-w)*t**1.9,zw+(zl-zw)*t))
        h+=[(xl-.003,zl-.004),(xb,zb),(xb*.5,zb-.004)];R.append([(x,y,z) for x,z in h]+[(-x,y,z) for x,z in h[:0:-1]])
    n=len(R[0]);V=[[bm.verts.new(p) for p in r] for r in R]
    for p,q in zip(V,V[1:]):
        for i in range(n):
            j=min(i,n-1-i);bm.faces.new((p[i],p[(i+1)%n],q[(i+1)%n],q[i])).material_index=PAINT
    bm.faces.new(V[0][::-1]).material_index=PAINT;bm.faces.new(V[-1]).material_index=PAINT
def puck(bm,c,n,prof,mi,seg=20,x=None):   # turned part: (along the axis n, radius)
    n=Vector(n).normalized();u=Vector(x).normalized() if x else n.orthogonal().normalized();v=n.cross(u);c=Vector(c);R=[];tip=None
    for d,r in prof:
        if r<1e-6:tip=bm.verts.new(c+n*d);continue
        R.append([bm.verts.new(c+n*d+(u*math.cos(a)+v*math.sin(a))*r) for a in np.arange(seg)*math.tau/seg])
    for p,q in zip(R,R[1:]):
        for i in range(seg):bm.faces.new((p[i],p[(i+1)%seg],q[(i+1)%seg],q[i])).material_index=mi
    if tip:
        for i in range(seg):bm.faces.new((R[-1][i],R[-1][(i+1)%seg],tip)).material_index=mi
def fine(P,n):   # a closed outline drawn through its points
    P=np.array(P,float);N=len(P);o=[]
    for i in range(N):
        a,b,c,d=P[i-1],P[i],P[(i+1)%N],P[(i+2)%N]
        for t in np.arange(n)/n:o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(o)
def puff(bm,P,s,x0,h,mi,n=3,K=((1,0),(.975,.45),(.88,.80),(.66,.96),(.34,1.0)),below=None,mc=None):   # a cover: outline in y and z, bulging sideways out of x0
    P=fine(P,n) if n>1 else np.array(P,float);c=np.array(mc) if mc else P.mean(0);R=[[bm.verts.new((s*(x0+h*b),*(c+(p-c)*a))) for p in P] for a,b in K];m=len(P);tip=bm.verts.new((s*(x0+h*K[-1][1]),*c));F=[]
    for p,q in zip(R,R[1:]):F+=[bm.faces.new((p[i],p[(i+1)%m],q[(i+1)%m],q[i])) for i in range(m)]
    F+=[bm.faces.new((R[-1][i],R[-1][(i+1)%m],tip)) for i in range(m)]
    for f in F:f.material_index=mi
    if below:   # the lower part is black: cut along the line first
        G=list({e for f in F for e in f.edges})+list({v for f in F for v in f.verts})+F;co,no=(0,below[0],below[1]),(0,below[2],1);r=bmesh.ops.bisect_plane(bm,geom=G,plane_co=co,plane_no=no)
        for f in r['geom']:
            if isinstance(f,bmesh.types.BMFace) and (f.calc_center_median()-Vector(co)).dot(Vector(no))<0:f.material_index=GLOSS
def slab(bm,y,z,hx,hy,t,top,edge,r=.045,seg=4,tilt=0):   # one cooling fin: black with a bright edge
    P=[]
    for cx,cy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for k in range(seg+1):a=math.radians(a0+90*k/seg);P.append((cx*(hx-r)+r*math.cos(a),cy*(hy-r)+r*math.sin(a)))
    V=[[bm.verts.new((px,y+py,z+d+py*tilt)) for px,py in P] for d in(-t/2,t/2)];n=len(P)
    for i in range(n):bm.faces.new((V[0][i],V[0][(i+1)%n],V[1][(i+1)%n],V[1][i])).material_index=edge
    bm.faces.new(V[0][::-1]).material_index=top;bm.faces.new(V[1]).material_index=top
def fender(bm,y,z,K,mi,n=22):   # mudguard: (angle, outer radius, half width, how far the sides come down)
    A=np.linspace(K[0][0],K[-1][0],n);R=[]
    for a,r,w,d in smooth(K,A):
        a=math.radians(a);S=[(-1,d),(-.985,d*.62),(-.90,d*.30),(-.70,d*.11),(-.38,.002),(0,0),(.38,.002),(.70,d*.11),(.90,d*.30),(.985,d*.62),(1,d)];S=S+[(x*.965,q+.004) for x,q in S[::-1]]
        R.append([(x*w,y+(r-q)*math.cos(a),z+(r-q)*math.sin(a)) for x,q in S])
    skinover(bm,R,mi)
def letters(M,bm,t,at,right,up,size,mi,space=1.12,lean=0,thick=.0022):
    bpy=M['bpy'];cu=bpy.data.curves.new('t','FONT');cu.body=t;cu.size=size;cu.extrude=thick/2;cu.align_x='CENTER';cu.align_y='CENTER';cu.space_character=space;cu.offset=size*.022;cu.shear=lean;cu.resolution_u=2;o=bpy.data.objects.new('t',cu);bpy.context.scene.collection.objects.link(o);bpy.context.view_layer.update()
    me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(o);r,u=Vector(right).normalized(),Vector(up).normalized();n=r.cross(u);V=[bm.verts.new(Vector(at)+r*v.co.x+u*v.co.y+n*v.co.z) for v in me.vertices]
    for f in me.polygons:
        try:bm.faces.new([V[i] for i in f.vertices]).material_index=mi
        except ValueError:pass
    bpy.data.meshes.remove(me)
def wheel(M,name,par,y,r,w,rr,at,plates):   # tyre, rim with a deep lip, ten spokes joined in pairs, hub, brake disc, sprocket
    bm=bmesh.new();seg=44;h=w/2;rw=h*.74
    def rev(P,mi,n=seg):skinover(bm,[[(x,q*math.cos(a*math.tau/n),q*math.sin(a*math.tau/n)) for a in range(n)] for x,q in P+P[:1]],mi,cap=False)
    rev([(-rw*.96,rr),(-h*.93,rr+(r-rr)*.30),(-h,rr+(r-rr)*.52),(-h*.93,rr+(r-rr)*.74),(-h*.72,rr+(r-rr)*.90),(-h*.38,rr+(r-rr)*.98),(0,r),(h*.38,rr+(r-rr)*.98),(h*.72,rr+(r-rr)*.90),(h*.93,rr+(r-rr)*.74),(h,rr+(r-rr)*.52),(h*.93,rr+(r-rr)*.30),(rw*.96,rr)],0)
    rev([(-rw,rr+.006),(-rw*1.03,rr-.001),(-rw*.97,rr-.007),(-rw*.80,rr-.010),(-rw*.55,rr-.030),(rw*.55,rr-.030),(rw*.80,rr-.010),(rw*.97,rr-.007),(rw*1.03,rr-.001),(rw,rr+.006)],1)
    for i in range(5):
        for s in(-1,1):   # a pair meets in a U near the hub
            a0=i*math.tau/5+.3;P=[]
            for q,a,hw,ht in((.050,a0+s*.30,.021,.018),(.088,a0+s*.25,.018,.014),(.115,a0+s*.235,.016,.011),((rr-.03)*.72,a0+s*.275,.0145,.009),(rr-.026,a0+s*.314,.015,.011)):
                c,n=math.cos(a),math.sin(a);P.append([(x,q*c-t*n,q*n+t*c) for x,t in((-hw,-ht*.62),(-hw*.55,-ht),(hw*.55,-ht),(hw,-ht*.62),(hw,ht*.62),(hw*.55,ht),(-hw*.55,ht),(-hw,ht*.62))])
            skinover(bm,P,1)
        a=i*math.tau/5+.3;P=[]
        for k in np.linspace(-.27,.27,5):   # the bottom of the U
            c,n=math.cos(a+k),math.sin(a+k);P.append([(x,q*c,q*n) for x,q in((-.017,.080),(.017,.080),(.017,.099),(-.017,.099))])
        skinover(bm,P,1)
    puck(bm,(-h*.62,0,0),(1,0,0),[(0,.030),(.004,.050),(h*.5,.056),(h*.74,.056),(h*1.2-.004,.050),(h*1.24,.030)],1,20);disc(bm,0,0,0,.016,h*1.9,4,10)
    for x,R0,R1,mi,sp in plates:   # brake disc or sprocket: a ring and its carrier
        n=36;rev([(x-.003,R0),(x-.003,R1),(x+.003,R1),(x+.003,R0)],mi,n)
        for i in range(sp):
            a=i*math.tau/sp;c,s=math.cos(a),math.sin(a);skinover(bm,[[(x+dx,q*c-t*s,q*s+t*c) for dx,t in((-.004,-.011),(.004,-.011),(.004,.011),(-.004,.011))] for q in(.040,R0+.004)],1)
        if mi==2:   # the drilled holes
            for i in range(30):
                a=(i+.5)*math.tau/30;q=R0+(R1-R0)*(.28,.52,.76)[i%3];s=1 if x>0 else -1;puck(bm,(x+s*.0032,q*math.cos(a),q*math.sin(a)),(s,0,0),[(0,.0042),(.0002,0)],3,6)
    M['obj'](name,bm,['tyre','helmet','rim','dark','chrome'],par,at,angle=40)
def build(M):
    obj,empty=M['obj'],M['empty'];top=empty('meteor');bm=bmesh.new();mir=lambda f:[f(s) for s in(-1,1)]
    tank(bm)
    # ---- badge on the tank: a chrome wing with a plain dark field
    def badge(s):
        a=Vector((s*.150,.225,.887));P=[(.232,.902),(.226,.913),(.190,.914),(.120,.900),(.060,.882),(.022,.866),(.045,.864),(.082,.861),(.098,.848),(.130,.841),(.180,.845),(.206,.856),(.218,.874)]
        def on(y,z):   # the skin of the tank there
            q=smooth([(-.030,.149,.856,.945),(.040,.157,.866,.997),(.100,.157,.870,1.018),(.150,.153,.870,1.020),(.200,.143,.868,1.009),(.245,.124,.868,.989)],[y])[0];w,zw,zt=q[1:];return w*(1-max(0,(z-zw)/(zt-zw))**2.15)**(1/2.35) if z>zw else w-.015*max(0,(zw-z)/.095)**1.9
        for Q,d,mi,k in((fine(P,3),.0065,CHROME,.90),(np.array([(.2120,.8690),(.2095,.8765),(.2040,.8800),(.1700,.8785),(.1360,.8745),(.1080,.8695),(.0900,.8620),(.0985,.8545),(.1060,.8495),(.1400,.8480),(.1740,.8495),(.1960,.8530),(.2060,.8585)]),.0085,DARK,.95)):
            c=Q.mean(0);R=[[bm.verts.new((s*(on(*p)+o),*p)) for p in c+(Q-c)*f] for f,o in((1,-.001),(1,d*.7),(k,d),(.5,d*1.05))]
            for p,q in zip(R,R[1:]):
                for i in range(len(Q)):bm.faces.new((p[i],p[(i+1)%len(Q)],q[(i+1)%len(Q)],q[i])).material_index=mi
            bm.faces.new(R[-1]).material_index=mi
        k=len(bm.verts);letters(M,bm,'ROYAL ENFIELD',(0,.150,.8635),(0,s,0),(0,0,1),.0150,ALU,1.05);bm.verts.ensure_lookup_table()   # bent onto the plate
        for v in bm.verts[k:]:v.co.x=s*(on(v.co.y,v.co.z+ (v.co.y-.150)*.05)+.0092+abs(v.co.x));v.co.z+=(v.co.y-.150)*.07
    mir(badge)
    # ---- side covers
    SP=[(-.163,.690),(-.168,.726),(-.190,.737),(-.225,.727),(-.262,.703),(-.300,.672),(-.345,.644),(-.392,.625),(-.435,.611),(-.462,.590),(-.466,.560),(-.450,.530),(-.424,.496),(-.370,.463),(-.318,.462),(-.272,.482),(-.238,.515),(-.203,.560),(-.180,.625)]
    for s in(-1,1):
        puff(bm,SP,s,.118,.040,PAINT,2,mc=(-.31,.590))
        letters(M,bm,'METEOR',(s*.1592,-.335,.537),(0,s,0),(0,0,1),.030,ALU,1.25,.22)
    # ---- seats
    #   y     top   edge-x edge-z low-x low-z
    def saddle(K,ys,mi,p=2.3,flat=1.):
        R=[]
        for y,zt,xe,ze,xb,zb in smooth(K,ys):
            h=[(xe*t,zt-(zt-ze)*t**p) for t in np.linspace(0,1,8)];h+=[(xe+.003,ze-.006),(xe+(xb-xe)*.35+.004,ze+(zb-ze)*.45),(xb,zb),(xb*.5,zb-.002)];R.append([(x,y,z) for x,z in h]+[(-x,y,z) for x,z in h[:0:-1]])
        skinover(bm,R,mi)
    saddle([(-.158,.806,.060,.792,.055,.776),(-.172,.807,.082,.782,.080,.764),(-.205,.785,.106,.750,.110,.738),(-.250,.768,.132,.722,.134,.703),(-.310,.766,.157,.690,.152,.672),(-.370,.783,.177,.708,.160,.642),(-.430,.810,.186,.744,.162,.630),(-.480,.833,.181,.794,.155,.648),(-.515,.842,.168,.824,.144,.684),(-.540,.832,.148,.812,.128,.742),(-.550,.812,.130,.792,.115,.755)],
           np.r_[-.158,-.165,np.linspace(-.18,-.50,15),-.515,-.53,-.541,-.55],SEAT)
    saddle([(-.540,.815,.080,.806,.078,.776),(-.550,.838,.104,.826,.104,.770),(-.570,.850,.117,.838,.118,.768),(-.650,.853,.121,.842,.121,.778),(-.740,.855,.116,.846,.116,.786),(-.790,.851,.101,.843,.101,.790),(-.820,.838,.076,.830,.076,.796),(-.832,.820,.050,.814,.048,.802)],np.r_[-.540,-.545,-.552,-.57,np.linspace(-.61,-.77,5),-.79,-.806,-.82,-.832],SEAT,4.5)
    # ---- grab rail and backrest
    for s in(-1,1):
        pipe(bm,[(s*.100,-.535,.752),(s*.128,-.575,.768),(s*.136,-.68,.778),(s*.128,-.775,.792),(s*.095,-.835,.815),(s*.060,-.860,.850),(s*.055,-.872,.920)],[.007,.011,.012,.012,.012,.010,.009],SATIN,8)
    pipe(bm,[(-.095,-.835,.815),(0,-.862,.822),(.095,-.835,.815)],.011,SATIN,8)
    R=[];ax=Vector((0,-.20,1)).normalized();nb=Vector((0,1,.20)).normalized()
    for d,k in((-.030,.80),(-.026,.95),(-.010,1.0),(.008,1.0),(.022,.95),(.030,.82),(.034,.45)):
        q=[]
        for a in np.arange(28)*math.tau/28:
            c,t=math.cos(a),math.sin(a);e=3.1;u=.126*np.sign(c)*abs(c)**(2/e)*k;v=(.090*np.sign(t)*abs(t)**(2/e))*k;u*=1-.10*max(0,v/.09)-.06*max(0,-v/.09);q.append(Vector((0,-.868,.938))+Vector((1,0,0))*u+ax*v+nb*d)
        R.append(q)
    skinover(bm,R,SEAT)
    for t,k in(('ROYAL',.016),('ENFIELD',-.010)):letters(M,bm,t,Vector((0,-.868,.938))+ax*k-nb*.0305,(1,0,0),ax,.026,ALU,1.05)
    # ---- rear mudguard, lamp, blinkers, plate carrier
    fender(bm,RY,RR,[(58,.430,.085,.080),(80,.440,.094,.092),(105,.446,.098,.100),(125,.436,.098,.100),(142,.418,.094,.085),(156,.405,.084,.050)],PAINT,24)
    pod(bm,[(-.880,.722,.018,.014,2),(-.905,.720,.036,.032,2.1),(-.945,.714,.046,.044,2.1),(-.980,.708,.048,.048,2.05)],GLOSS,20)
    puck(bm,(0,-.976,.708),(0,-1,-.03),[(0,.050),(.014,.050),(.018,.046)],CHROME,24);puck(bm,(0,-.990,.708),(0,-1,-.03),[(0,.045),(.008,.041),(.014,.026),(.016,0)],TAIL,24)
    box(bm,(0,-1.055,.505),(.20,.045,.022),DARK,.5);box(bm,(0,-1.084,.424),(.262,.010,.150),DARK,-.26);pod(bm,[(-1.108,.318,.030,.016,4),(-1.101,.318,.032,.018,4)],TAIL,8)
    def blink(s,y,z,x,x0,f):   # bullet shape on a stalk, f: faces forward
        pipe(bm_,[(s*x0,y,z),(s*(x-.02),y,z)],.008,SATIN,8);puck(bm_,(s*x,y-f*.040,z),(0,f,0),[(0,.008),(.006,.018),(.020,.027),(.040,.031),(.046,.031)],SATIN,16);puck(bm_,(s*x,y+f*.005,z),(0,f,0),[(0,.0295),(.010,.027),(.017,.018),(.019,0)],CHROME,16)
    bm_=bm;mir(lambda s:blink(s,-1.046,.535,.190,.07,-1))
    # ---- frame, airbox, swing arm, shocks
    pipe(bm,[(0,.300,.885),(0,.10,.80),(0,-.20,.735)],.024,DARK,8)
    R=[]
    for y,z,w,d in((.368,.905,.030,.030),(.345,.820,.030,.030),(.318,.710,.026,.025),(.275,.550,.024,.021),(.232,.380,.022,.019),(.205,.275,.022,.018)):R.append([(x*w,y+q*d,z+q*d*.3) for x,q in((-1,-1),(1,-1),(1,1),(-1,1))])
    skinover(bm,R,DARK)
    for s in(-1,1):
        pipe(bm,[(s*.02,.215,.300),(s*.085,.185,.240),(s*.105,.10,.226),(s*.110,-.14,.232)],.013,DARK,8);pipe(bm,[(s*.110,-.150,.240),(s*.135,-.20,.285),(s*.146,-.455,.492),(s*.135,-.520,.610),(s*.120,-.56,.690)],.0125,DARK,8)
        pipe(bm,[(s*.112,-.10,.700),(s*.118,-.20,.690),(s*.115,-.40,.665),(s*.105,-.60,.715),(s*.095,-.80,.765)],.012,DARK,8)
        pipe(bm,[(s*.125,-.189,.391),(s*.118,-.30,.372),(s*.122,-.50,.340),(s*.124,-.700,.314)],[.026,.022,.019,.018],DARK,8);box(bm,(s*.125,-.705,.314),(.026,.085,.050),DARK);puck(bm,(s*.136,-.700,.314),(s,0,0),[(0,.018),(.010,.018),(.013,.013),(.022,.012),(.022,0)],METAL,10)
        puck(bm,(s*.130,-.189,.391),(s,0,0),[(0,.040),(.008,.039),(.012,.030)],DARK,16);puck(bm,(s*.140,-.189,.391),(s,0,0),[(0,.0175),(.010,.0165),(.012,0)],METAL,12)
        # shocks: chrome spring round a dark rod, black shroud above
        a,b=Vector((s*.140,-.556,.661)),Vector((s*.143,-.670,.373));L=b-a;n=L.normalized();u=Vector((1,0,0));v=n.cross(u);P=[]
        puck(bm,a+n*.018,n,[(0,.010),(.002,.022),(.010,.0275),(.055,.0285),(.062,.026),(.062,.012)],SATIN,16);pipe(bm,[a+n*.06,b-n*.01],.013,DARK,8,0);puck(bm,b-n*.046,n,[(0,.012),(.002,.024),(.012,.025),(.030,.018),(.040,.014)],SATIN,14)
        for k in range(8*9+1):t=k/(8*9);w=k*math.tau/8;P.append(a+n*(.082+t*(L.length-.082-.048))+(u*math.cos(w)+v*math.sin(w))*.0235)
        pipe(bm,P,.0042,CHROME,5,0)
        for c in(a,b):puck(bm,c-Vector((s*.012,0,0)),(s,0,0),[(0,.016),(.020,.016),(.022,.011),(.032,.010),(.032,0)],METAL,10)
        # footpegs of the rider and the passenger
        pipe(bm,[(s*.11,.085,.240),(s*.20,.085,.255)],.011,DARK,8);pipe(bm,[(s*.205,.083,.262),(s*.262,.080,.276),(s*.335,.078,.290)],[.012,.016,.015],SATIN,8,0);box(bm,(s*.272,.080,.292),(.120,.034,.006),DARK,0)
        pipe(bm,[(s*.145,-.290,.405),(s*.165,-.479,.322)],.0095,DARK,8);pipe(bm,[(s*.146,-.435,.470),(s*.168,-.479,.322)],.0095,DARK,8);pipe(bm,[(s*.168,-.479,.322),(s*.185,-.490,.345),(s*.215,-.520,.450)],[.012,.017,.016],SATIN,8,0)   # folded up
    box(bm,(0,-.300,.600),(.215,.27,.21),DARK);box(bm,(0,-.06,.655),(.15,.20,.13),DARK);box(bm,(0,-.42,.70),(.20,.24,.06),DARK,-.12)
    box(bm,(-.100,-.44,.428),(.030,.50,.030),SATIN,.10);pod(bm,[(-.80,.395,.008,.012,2.4),(-.76,.415,.018,.024,3),(-.66,.428,.022,.030,3.4),(-.55,.420,.018,.024,3)],SATIN,10,-.100)   # chain cover
    for z0,z1 in((.402,.418),(.335,.212)):pipe(bm,[(-.088,-.21,z0),(-.088,-.700,z1)],.0055,METAL,5,0)   # chain
    # ---- engine: crankcase, covers, cylinder with a few bright fin edges, chrome throttle cover
    pod(bm,[(-.165,.415,.090,.085,3.4),(-.13,.415,.118,.108,3.4),(.05,.410,.124,.112,3.4),(.14,.405,.112,.105,3.2),(.178,.400,.080,.080,3)],SEAT,18)
    LC=[(.158,.505),(.171,.436),(.159,.369),(.121,.316),(.073,.303),(.020,.325),(-.014,.370),(-.030,.432),(-.060,.505),(-.072,.550),(-.064,.580),(-.042,.594),(-.016,.580),(.012,.545),(.050,.528),(.111,.530)];GC=[(-.046,.480),(-.062,.505),(-.095,.514),(-.135,.508),(-.158,.486),(-.156,.423),(-.148,.355),(-.128,.325),(-.060,.322),(-.038,.345),(-.036,.400)]
    B=((1,0),(.99,.50),(.955,.84),(.88,.98),(.40,1.02))
    puff(bm,LC,-1,.108,.062,SEAT,2,B,mc=(.065,.425));puff(bm,GC,-1,.108,.036,SEAT,2,B)
    puck(bm,(-.168,.070,.381),(-1,0,0),[(0,.024),(.005,.024),(.007,.019),(.007,.008),(.005,.006),(.005,0)],SATIN,20)
    RC=[(.165,.470),(.170,.415),(.155,.355),(.110,.318),(.060,.312),(.022,.300),(-.030,.300),(-.082,.318),(-.112,.360),(-.120,.415),(-.108,.470),(-.072,.512),(-.020,.525),(.030,.512),(.060,.500),(.110,.520)]
    puff(bm,RC,1,.108,.048,SEAT,2,B,mc=(.02,.415));puck(bm,(.150,-.030,.410),(1,0,0),[(0,.080),(.012,.079),(.019,.072),(.022,.055),(.022,0)],SEAT,28);puck(bm,(.150,.108,.420),(1,0,0),[(0,.050),(.010,.049),(.015,.042),(.016,0)],SEAT,22)
    for y,z in((.118,.520),(.070,.518),(.028,.510),(-.048,.580),(.158,.470),(.150,.365),(.100,.314),(.010,.332),(-.028,.44)):puck(bm,(-.156,y,z),(-1,0,0),[(0,.0065),(.007,.006),(.007,0)],METAL,8)
    for y,z in((-.090,.498),(-.140,.345),(-.060,.335)):puck(bm,(-.140,y,z),(-1,0,0),[(0,.006),(.006,.0055),(.006,0)],METAL,8)
    for a in range(0,360,60):a=math.radians(a+15);puck(bm,(.166,-.030+.070*math.cos(a),.410+.070*math.sin(a)),(1,0,0),[(0,.006),(.006,.0055),(.006,0)],METAL,8)
    slab(bm,.085,.555,.080,.078,.20,DARK,DARK,.04)
    for i in range(9):slab(bm,.085,.487+.0125*i,.098+.0006*i,.086+.001*i,.0042,DARK,SEAT if i%3 else METAL,.05)
    for i in range(7):slab(bm,.084,.600+.0112*i,.122,.113+.0020*i,.0050,DARK,SEAT if i%2 else METAL,.055)
    R=[]
    for z,hx,hy in((.672,.114,.122),(.692,.114,.122),(.716,.108,.116),(.732,.094,.102),(.740,.070,.080)):
        q=[]
        for a in np.arange(24)*math.tau/24:c,t=math.cos(a),math.sin(a);e=3.4;q.append((hx*np.sign(c)*abs(c)**(2/e),.085+hy*np.sign(t)*abs(t)**(2/e),z))
        R.append(q)
    skinover(bm,R,SEAT)
    for s in(-1,1):
        EF=[(-.057,.700),(-.062,.716),(-.075,.722),(-.112,.724),(-.126,.718),(-.131,.700),(-.131,.635),(-.126,.618),(-.110,.612),(-.078,.611),(-.063,.617),(-.057,.635)];puff(bm,EF,s,.085,.040,CHROME,1,B)
        for z in(.628,.641):box(bm,(s*.1258,-.094,z),(.002,.052,.0045),DARK)
        pipe(bm,[(s*.055,-.02,.645),(s*.06,-.10,.655)],.028,DARK,10,0)
        for y in(.045,.125):box(bm,(s*.113,y,.668),(.012,.026,.026),SEAT)
    puck(bm,(-.072,.268,.440),(-.35,1,.1),[(0,.040),(.006,.042),(.020,.040),(.024,.034),(.020,.028),(.022,.016),(.022,0)],DARK,20)   # horn
    # ---- exhaust on the right, all black on this version
    E=[(.050,.190,.630),(.062,.245,.622),(.082,.290,.565),(.100,.286,.470),(.118,.262,.370),(.138,.225,.285),(.158,.165,.234),(.176,.07,.222),(.184,-.08,.232),(.188,-.30,.244)]
    pipe(bm,E,[.021]*5+[.022,.024,.026,.026,.026],SEAT,14);puck(bm,(.046,.170,.632),(.1,1,-.03),[(0,.032),(.016,.032),(.020,.026)],METAL,14)
    pipe(bm,[(.184,.060,.224),(.190,.030,.226),(.195,-.15,.239),(.197,-.395,.252),(.197,-.41,.253)],[.020,.0345,.0365,.0365,.030],SEAT,18,0)   # heat shield
    pipe(bm,[(.194,-.385,.252),(.194,-.395,.252),(.194,-.420,.253),(.194,-.445,.254),(.194,-.460,.254),(.194,-.62,.258),(.194,-.86,.263),(.194,-.915,.264),(.194,-.932,.264),(.194,-.932,.264),(.194,-.915,.264)],[.030,.046,.056,.056,.050,.051,.051,.047,.040,.030,.028],SEAT,22,0);puck(bm,(.194,-.925,.264),(0,-1,0),[(0,.030),(.0005,0)],DARK,16)
    box(bm,(.160,-.50,.300),(.012,.040,.090),DARK,.1)
    # ---- pedals and stands
    pipe(bm,[(-.135,.040,.262),(-.160,.085,.262),(-.168,.17,.262),(-.170,.225,.238)],.008,DARK,8);pipe(bm,[(-.165,.226,.236),(-.215,.230,.236)],.011,DARK,8);pipe(bm,[(.135,.02,.225),(.190,.07,.200),(.195,.17,.225),(.190,.215,.262)],.008,DARK,8);box(bm,(.195,.222,.266),(.048,.036,.010),SATIN,.25)
    pipe(bm,[(-.118,-.150,.225),(-.150,-.20,.190),(-.165,-.43,.172)],[.014,.010,.009],SATIN,8);box(bm,(-.168,-.445,.172),(.030,.060,.008),SATIN)   # side stand, folded
    for s in(-1,1):pipe(bm,[(s*.10,-.185,.240),(s*.112,-.33,.225),(s*.118,-.44,.240)],.010,DARK,8)
    pipe(bm,[(-.11,-.33,.227),(.11,-.33,.227)],.008,DARK,6)
    obj('meteor_body',bm,MATS,top,angle=42)
    # ---- what turns with the handlebar
    bm=bm_=bmesh.new();L=lambda z:FY+.004-(z-FR)*math.tan(math.radians(25.2))   # the fork legs: y at a height
    for s in(-1,1):
        x=s*.094;pipe(bm,[(x,L(.615),.615),(x,L(.845),.845)],.0205,CHROME,14,0);pipe(bm,[(x,L(.300),.300),(x,L(.335),.335),(x,L(.560),.560),(x,L(.625),.625),(x,L(.640),.640)],[.019,.0245,.0265,.0285,.0265],SATIN,16,0)
        pipe(bm,[(x,L(.795),.795),(x,L(.800),.800),(x,L(.985),.985),(x,L(.990),.990)],[.024,.0285,.0285,.026],SATIN,16,0);puck(bm,(x,L(1.0),1.0),(0,-.43,.90),[(0,.029),(.016,.029),(.020,.024),(.022,0)],SATIN,16)
        puck(bm,(s*.108,FY+.002,FR),(s,0,0),[(0,.020),(.008,.020),(.012,.013),(.020,.012),(.020,0)],METAL,12)
        a=Vector((s*.1225,L(.478),.478));t=Vector((0,-math.sin(.44),math.cos(.44)));q=Vector((0,t.z,-t.y));R=[]
        for dx,k in((0,1),(.005,1),(.008,.8)):R.append([a+Vector((s*dx,0,0))+t*(.040*math.sin(w))*k+q*(.0125*math.cos(w))*(1 if k==1 else .7) for w in np.arange(14)*math.tau/14])
        skinover(bm,R,AMBER)
        blink(s,.480,.900,.195,.09,1);pipe(bm,[(s*.094,L(.90),.90),(s*.098,.480,.900)],.011,DARK,6)
        # bar: up from the clamps and back to the grips
        pipe(bm,[(0,.345,1.068),(s*.05,.345,1.068),(s*.095,.338,1.070),(s*.150,.306,1.084),(s*.205,.252,1.112),(s*.262,.204,1.124),(s*.330,.172,1.110)],.0112,CHROME,10)
        g0,g1=Vector((s*.285,.193,1.1225)),Vector((s*.418,.131,1.088));d=(g1-g0).normalized();pipe(bm,[g0,g0+d*.004,g0+d*.012,g1-d*.010,g1-d*.004],[.014,.0195,.0165,.0165,.0190],DARK,12,0);puck(bm,g1-d*.005,d,[(0,.0165),(.012,.0165),(.016,.012),(.016,0)],METAL,12)
        c=g0-d*.020;puck(bm,c-d*.022,d,[(0,.014),(.003,.023),(.040,.024),(.044,.017)],SATIN,12);box(bm,c+Vector((0,-.012,.006)),(.040,.040,.036),SATIN,.2)
        h=c+Vector((-s*.030,.018,.004));box(bm,h,(.040,.030,.026),DARK,.3);pipe(bm,[h+Vector((0,.016,0)),h+Vector((s*.040,.034,-.006)),h+Vector((s*.105,.012,-.028)),h+Vector((s*.172,-.014,-.052))],[.008,.0075,.006,.008],ALU,8)
        # mirrors: round, on a bent stalk
        m=c+Vector((-s*.016,-.004,.020));pipe(bm,[m,m+Vector((0,0,.042))],.009,DARK,8);pipe(bm,[m+Vector((0,0,.035)),m+Vector((s*.006,-.008,.070)),m+Vector((s*.070,-.036,.098)),m+Vector((s*.108,-.040,.122))],.0052,CHROME,8)
        o=Vector((s*.382,.140,1.268));f=Vector((-s*.36,-1,.06)).normalized();puck(bm,o+f*-.026,f,[(0,.012),(.004,.030),(.012,.046),(.022,.055),(.030,.0585),(.033,.0575)],CHROME,24);puck(bm,o+f*.0068,f,[(0,.0560),(.0005,0)],CHROME,24)
    for z,w,t in((.815,.155,.040),(.985,.150,.026)):box(bm,(0,L(z)-.016,z),(w+.045,.075,t),DARK,-.44)
    pipe(bm,[(0,L(.83)-.055,.83),(0,L(.97)-.055,.97)],.030,DARK,12,0)
    for s in(-1,1):pipe(bm,[(s*.045,.352,1.000),(s*.045,.345,1.055)],.015,SATIN,10,0);puck(bm,(s*.036,.345,1.068),(s,0,0),[(0,.021),(.018,.021)],SATIN,12);puck(bm,(s*.054,.345,1.068),(-s,0,0),[(0,.021),(.018,.021)],SATIN,12)
    # headlamp, dials
    puck(bm,(0,.455,.918),(0,1,-.01),[(0,.030),(.010,.058),(.030,.078),(.060,.091),(.095,.095),(.115,.095)],GLOSS,32);puck(bm,(0,.562,.917),(0,1,-.01),[(0,.0955),(.006,.100),(.020,.100),(.030,.095),(.034,.089)],CHROME,36);puck(bm,(0,.590,.917),(0,1,-.01),[(.004,.0895),(.008,.083),(.006,.077)],LAMP,36);puck(bm,(0,.590,.917),(0,1,-.01),[(.005,.077),(-.006,.066),(-.016,.046),(-.018,.030)],CHROME,32);puck(bm,(0,.590,.917),(0,1,-.01),[(-.018,.032),(-.004,.030),(.004,.018),(.006,0)],LAMP,20);box(bm,(0,.591,.917),(.150,.004,.010),DARK)
    f=(0,-.72,.69);puck(bm,(-.022,.478,1.008),f,[(0,.036),(.012,.051),(.050,.056),(.054,.060),(.060,.060),(.062,.054)],SATIN,28);puck(bm,(-.022,.4375,1.0468),f,[(0,.055),(.0005,0)],GLASS,28);puck(bm,(-.022,.4352,1.0490),f,[(-.004,.0575),(.0005,.0590),(.002,.0565),(0,.0545)],CHROME,28)
    N=Vector(f).normalized();U=Vector((0,N.z,-N.y));Q=Vector((-.022,.4375,1.0468))+N*.0012   # the dial: marks and a needle
    for k in range(13):
        a=math.radians(225-k*22.5);d=Vector((math.cos(a),0,0))+U*math.sin(a);t=Vector((-math.sin(a),0,0))+U*math.cos(a);w=.0016 if k%2==0 else .0009;bm.faces.new([bm.verts.new(Q+d*r+t*q) for r,q in((.039,-w),(.049,-w),(.049,w),(.039,w))]).material_index=LAMP
    a=math.radians(215);d=Vector((math.cos(a),0,0))+U*math.sin(a);t=Vector((-math.sin(a),0,0))+U*math.cos(a);bm.faces.new([bm.verts.new(Q+N*.001+d*r+t*q) for r,q in((-.008,-.002),(.042,-.0006),(.042,.0006),(-.008,.002))]).material_index=TAIL
    puck(bm,(.072,.455,1.025),f,[(0,.022),(.010,.032),(.036,.035),(.040,.034)],SATIN,22);puck(bm,(.072,.4265,1.0524),f,[(0,.0335),(.0005,0)],GLASS,22)
    for a in(((-.245,.245,1.10),(-.15,.40,1.10),(-.06,.47,.98),(-.05,.44,.86)),((.245,.245,1.10),(.16,.41,1.09),(.07,.48,.98),(.06,.44,.86)),((.24,.24,1.09),(.14,.36,1.03),(.06,.42,.90),(.03,.40,.80))):pipe(bm,a,.0042,DARK,5)
    pipe(bm,[(.10,.415,.84),(.125,.50,.72),(.115,.59,.60),(.100,.63,.46)],.0042,DARK,5)   # brake hose
    fender(bm,FY+.004,FR,[(63,.350,.060,.016),(68,.362,.072,.030),(85,.369,.077,.038),(110,.370,.078,.040),(140,.366,.078,.040),(165,.358,.078,.038),(176,.356,.077,.036)],PAINT,24);fender(bm,FY+.004,FR,[(174,.3545,.072,.030),(184,.355,.072,.028),(192,.358,.064,.018)],DARK,6)
    for s in(-1,1):box(bm,(s*.082,L(.625)+.010,.640),(.014,.085,.040),DARK,-.35)
    pod(bm,[(.535,.395,.022,.030,3),(.552,.398,.026,.046,3.4),(.600,.420,.026,.046,3.4),(.618,.424,.020,.030,3)],METAL,12,.078)   # brake caliper
    box(bm,(0,.548,.765),(.255,.006,.060),DARK,-.10)
    bm.transform(Matrix.Translation((-PIV[0],-PIV[1],-PIV[2])));fork=obj('meteor_fork',bm,MATS,top,PIV,angle=42)
    wheel(M,'meteor_wf',fork,FY,FR,.102,.255,(0,FY-PIV[1],FR-PIV[2]),[(.058,.112,.150,2,5)]);wheel(M,'meteor_wr',top,RY,RR,.142,.230,(0,RY,RR),[(.083,.098,.135,2,5),(-.088,.060,.100,3,5)])
    e=empty('meteor_pb');e.parent=top;e.location=(0,-1.0915,.426);e=empty('meteor_pf');e.parent=fork;e.location=(0,.5535-PIV[1],.765-PIV[2])
