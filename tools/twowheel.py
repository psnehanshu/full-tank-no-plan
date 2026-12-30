"""A commuter motorcycle and a gearless scooter, no particular make.  models.py calls build(globals()).  y is forward, x right, z up.
The people come from people.py and are posed for this seat, these grips and these pegs."""
import bmesh,math,numpy as np
from mathutils import Vector
MATS=['paint','dark','chrome','engine','lamp','tail','amber','plate','rim','seat'];PAINT,DARK,CHROME,ENGINE,LAMP,TAIL,AMBER,PLATE,RIM,SEAT=range(10)
def skinover(bm,R,mi,cap=True,closed=True):
    R=[[bm.verts.new(p) for p in r] for r in R];n=len(R[0]);m=n if closed else n-1
    for p,q in zip(R,R[1:]):
        for i in range(m):bm.faces.new((p[i],p[(i+1)%n],q[(i+1)%n],q[i])).material_index=mi
    if cap:bm.faces.new(R[0][::-1]).material_index=mi;bm.faces.new(R[-1]).material_index=mi
def pod(bm,secs,mi,n=14,x=0):   # rounded body along y: (y, middle height, half width, half height, squareness)
    R=[]
    for y,z,w,h,e in secs:
        a=np.arange(n)*math.tau/n;c,s=np.cos(a),np.sin(a);R.append([(x+w*np.sign(u)*abs(u)**(2/e),y,z+h*np.sign(v)*abs(v)**(2/e)) for u,v in zip(c,s)])
    skinover(bm,R,mi)
def column(bm,secs,mi,n=14):   # the same standing up: (z, middle y, half width, half depth, squareness)
    R=[]
    for z,y,w,h,e in secs:
        a=np.arange(n)*math.tau/n;c,s=np.cos(a),np.sin(a);R.append([(w*np.sign(u)*abs(u)**(2/e),y+h*np.sign(v)*abs(v)**(2/e)-.10*(u*w/.2)**2*.5,z) for u,v in zip(c,s)])
    skinover(bm,R,mi)
def pipe(bm,P,r,mi,seg=8,smooth=2):   # a bent tube; r may change along it
    P=[Vector(p) for p in P];r=list(r) if hasattr(r,'__len__') else [r]*len(P)
    for _ in range(smooth if len(P)>2 else 0):
        Q,q=[P[0]],[r[0]]
        for a,b,x,y in zip(P,P[1:],r,r[1:]):Q+=[a.lerp(b,.25),a.lerp(b,.75)];q+=[x*.75+y*.25,x*.25+y*.75]
        P,r=Q+[P[-1]],q+[r[-1]]
    R=[];u=None
    for i,p in enumerate(P):
        t=((P[min(i+1,len(P)-1)]-P[max(i-1,0)])).normalized();u=(t.orthogonal() if u is None else u-t*u.dot(t)).normalized();v=t.cross(u);R.append([p+(u*math.cos(k*math.tau/seg)+v*math.sin(k*math.tau/seg))*r[i] for k in range(seg)])
    skinover(bm,R,mi)
def disc(bm,x,y,z,r,t,mi,seg=20):
    skinover(bm,[[(x+k,y+q*math.cos(a*math.tau/seg),z+q*math.sin(a*math.tau/seg)) for a in range(seg)] for k,q in((-t/2,r*.94),(-t/2+t*.15,r),(t/2-t*.15,r),(t/2,r*.94))],mi)
def guard(bm,y,z,R,a0,a1,w,mi,drop=.018):   # mudguard: a curved strip over a wheel
    A=np.radians(np.linspace(a0,a1,14));out=[]
    for a in A:out.append([(x*w,y+(R-d)*math.cos(a),z+(R-d)*math.sin(a)) for x,d in((-1,drop+.012),(-.8,.004),(0,0),(.8,.004),(1,drop+.012),(.8,.014),(0,.010),(-.8,.014))])
    skinover(bm,out,mi)
def box(bm,c,s,mi,rx=0):
    P=[(x*s[0]/2,y*s[1]/2,z*s[2]/2) for x in(-1,1) for y in(-1,1) for z in(-1,1)];V=[bm.verts.new((c[0]+x,c[1]+y*math.cos(rx)-z*math.sin(rx),c[2]+y*math.sin(rx)+z*math.cos(rx))) for x,y,z in P]
    for f in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)):bm.faces.new([V[i] for i in f]).material_index=mi
def wheel(M,name,par,y,r,w,spokes,rr):   # tyre, rim, cast spokes one can see through, hub, brake drum
    bm=bmesh.new();seg=28
    def rev(prof,mi):skinover(bm,[[(x,q*math.cos(a*math.tau/seg),q*math.sin(a*math.tau/seg)) for a in range(seg)] for x,q in prof+prof[:1]],mi,cap=False)
    h=w/2;rev([(-h*.62,rr),(-h*.98,rr+(r-rr)*.42),(-h*.80,rr+(r-rr)*.80),(-h*.35,r*.995),(0,r),(h*.35,r*.995),(h*.80,rr+(r-rr)*.80),(h*.98,rr+(r-rr)*.42),(h*.62,rr)],0)
    rev([(-h*.64,rr+.004),(-h*.64,rr-.012),(-h*.30,rr-.022),(h*.30,rr-.022),(h*.64,rr-.012),(h*.64,rr+.004)],1)
    for i in range(spokes):
        for da in(-.10,.10):
            a=i*math.tau/spokes;p=[]
            for k,q in((.045,a+da*2.6),(rr-.014,a+da)):
                c,s=math.cos(q),math.sin(q);p.append([(x,k*c-t*s,k*s+t*c) for x,t in((-.014,-.010),(.014,-.010),(.014,.010),(-.014,.010))])
            skinover(bm,p,1)
    disc(bm,0,0,0,.058,.11,1);disc(bm,-.045,0,0,.072,.035,2)
    M['obj'](name,bm,['tyre','rim','engine'],par,(.001,y,r),angle=45)
def bars(bm,y,z,gx,gy,gz,mi):   # handlebar with grips, levers and mirrors; the grips are where people.py puts the hands
    for s in(-1,1):
        pipe(bm,[(0,y,z),(s*.09,y,z+.005),(s*.17,(y+gy)/2+.01,(z+gz)/2+.02),(s*(gx-.07),gy+.012,gz),(s*(gx+.02),gy,gz-.004)],.0115,mi,8);pipe(bm,[(s*(gx-.055),gy+.010,gz),(s*(gx+.070),gy-.006,gz-.006)],.0175,DARK,10)
        pipe(bm,[(s*(gx-.10),gy+.030,gz),(s*(gx-.05),gy+.066,gz-.006),(s*(gx+.05),gy+.052,gz-.012)],.006,CHROME,6,1);box(bm,(s*(gx-.085),gy+.016,gz),(.045,.045,.040),DARK)
        pipe(bm,[(s*(gx-.10),gy+.02,gz+.015),(s*(gx-.075),gy+.035,gz+.11),(s*(gx-.01),gy+.03,gz+.165)],.006,DARK,6,1)
        o=(s*(gx+.022),gy+.03,gz+.185);skinover(bm,[[(o[0]+math.cos(a)*.062*k,o[1]+dy,o[2]+math.sin(a)*.040*k) for a in np.arange(12)*math.tau/12] for dy,k in((.022,.45),(.014,.85),(-.004,1),(-.008,.94))],DARK);skinover(bm,[[(o[0]+math.cos(a)*.056,o[1]+dy,o[2]+math.sin(a)*.034) for a in np.arange(12)*math.tau/12] for dy in(-.006,-.010)],CHROME)
def blinker(bm,x,y,z,sy):
    s=1 if x>0 else -1;pipe(bm,[(x-s*.07,y,z),(x,y,z)],.007,DARK,6);pod(bm,[(y-.030*sy,z,.020,.016,2.2),(y-.01*sy,z,.028,.022,2.4)],DARK,10,x);pod(bm,[(y-.01*sy,z,.027,.021,2.4),(y+.018*sy,z,.024,.019,2.2),(y+.026*sy,z,.012,.010,2)],AMBER,10,x)
def build(M):
    obj,empty=M['obj'],M['empty'];fy,ry,R=.660,-.605,.302
    r=empty('bike');bm=bmesh.new()
    pod(bm,[(-.045,.865,.060,.050,2.6),(-.01,.880,.092,.080,2.6),(.08,.905,.122,.103,2.7),(.18,.918,.135,.112,2.7),(.28,.912,.128,.110,2.6),(.35,.898,.098,.092,2.4),(.395,.885,.055,.060,2.2)],PAINT,20)   # tank
    for s in(-1,1):pod(bm,[(.02,.900,.004,.028,2.2),(.10,.905,.007,.046,2.4),(.24,.905,.007,.050,2.4),(.33,.895,.004,.020,2.2)],CHROME,10,s*.1255)
    disc_=[(math.cos(a)*.030,.19+math.sin(a)*.030) for a in np.arange(14)*math.tau/14];skinover(bm,[[(x,y,z) for x,y in disc_] for z in(1.020,1.038)],CHROME)
    pod(bm,[(-.90,.868,.070,.022,3),(-.86,.866,.105,.034,3.4),(-.62,.858,.124,.042,3.6),(-.48,.846,.128,.044,3.6),(-.36,.820,.130,.042,3.6),(-.18,.815,.118,.042,3.4),(-.05,.830,.085,.036,3),(-.01,.840,.050,.025,2.6)],SEAT,16)   # stepped seat
    pod(bm,[(-1.00,.800,.035,.020,2.4),(-.94,.795,.075,.040,3),(-.75,.775,.105,.055,3.2),(-.50,.745,.118,.062,3.2),(-.40,.730,.112,.055,3)],PAINT,16)   # tail
    for s in(-1,1):pod(bm,[(-.46,.690,.010,.030,2.4),(-.40,.680,.022,.080,2.6),(-.22,.655,.026,.105,2.6),(-.08,.665,.018,.080,2.6),(-.03,.680,.006,.030,2.4)],PAINT,14,s*.105)   # side covers
    box(bm,(0,-.20,.665),(.17,.40,.20),DARK);box(bm,(0,-.62,.70),(.13,.45,.05),DARK)
    pipe(bm,[(-.105,-.55,.80),(-.125,-.80,.86),(-.10,-1.00,.885),(.10,-1.00,.885),(.125,-.80,.86),(.105,-.55,.80)],.011,CHROME)   # grab rail
    pod(bm,[(-1.035,.795,.040,.022,2.6),(-1.02,.795,.060,.032,3),(-.985,.795,.064,.034,3)],TAIL,12)
    guard(bm,ry,R,R+.045,55,172,.062,DARK);box(bm,(0,-1.02,.56),(.10,.02,.20),DARK,.18);box(bm,(0,-1.04,.555),(.20,.010,.115),PLATE,.18)
    guard(bm,fy,R,R+.030,38,158,.056,PAINT)
    for s in(-1,1):
        blinker(bm,s*.15,-1.00,.72,-1);blinker(bm,s*.15,.545,.80,1)
        pipe(bm,[(s*.088,fy+.005,R),(s*.088,.575,.56)],.024,ENGINE,10);pipe(bm,[(s*.088,.578,.55),(s*.088,.475,.90)],.0165,CHROME,10)   # fork
        pipe(bm,[(s*.112,-.50,.32),(s*.108,-.43,.70)],.013,CHROME,8)
        for i in range(9):disc_y=-.488+.0072*i*1.0;t=i/8;skinover(bm,[[(s*(.111-.002*t)+.030*math.cos(a),-.487+.052*t+.030*math.sin(a),.39+.27*t+dz) for a in np.arange(10)*math.tau/10] for dz in(-.007,.007)],DARK)   # rear springs
        pipe(bm,[(s*.095,-.10,.36),(s*.098,ry,R)],.016,DARK,8);box(bm,(s*.095,ry,R),(.03,.07,.05),DARK)
        pipe(bm,[(0,.02,.33),(s*.20,.03,.315)],.011,DARK,8);pipe(bm,[(s*.145,.03,.317),(s*.225,.03,.317)],.017,DARK,8);pipe(bm,[(s*.10,-.36,.44),(s*.17,-.40,.40)],.010,DARK,8);pipe(bm,[(s*.15,-.40,.402),(s*.215,-.40,.402)],.015,DARK,8)
        pipe(bm,[(s*.03,.315,.70),(s*.20,.33,.69),(s*.265,.335,.60),(s*.255,.33,.45),(s*.05,.25,.33)],.0125,CHROME,8)   # crash guard
    pipe(bm,[(-.10,.47,.905),(.10,.47,.905)],.020,DARK,8);pipe(bm,[(-.10,.525,.745),(.10,.525,.745)],.018,DARK,8);pipe(bm,[(0,.475,.93),(0,.52,.73)],.026,DARK,10)
    pipe(bm,[(0,.49,.80),(0,.36,.62),(0,.30,.36),(0,.10,.25),(0,-.12,.27)],.017,DARK,8);pipe(bm,[(0,.47,.84),(0,.15,.78),(0,-.30,.74)],.020,DARK,8);pipe(bm,[(0,-.14,.75),(0,-.12,.27)],.017,DARK,8)   # frame
    pod(bm,[(-.15,.375,.060,.060,3),(-.11,.370,.088,.090,3),(.05,.360,.094,.100,3),(.17,.350,.085,.085,3),(.21,.345,.060,.055,2.6)],ENGINE,16)   # crankcase
    for s,q in((1,.082),(-1,.074)):disc(bm,s*.102,.10 if s>0 else .06,.355,q,.030,ENGINE);disc(bm,s*.115,.10 if s>0 else .06,.355,q*.55,.014,CHROME if s>0 else DARK)
    for i in range(8):box(bm,(0,.165+.030*i*.55,.455+.026*i),(.165 if i<6 else .135,.150 if i<6 else .125,.012),ENGINE,-.42)
    pipe(bm,[(0,.155,.44),(0,.275,.66)],.050,DARK,10);pod(bm,[(-.02,.545,.022,.022,2.2),(.08,.550,.034,.034,2.4),(.15,.555,.026,.026,2.2)],DARK,10)
    pipe(bm,[(.03,.27,.575),(.05,.355,.53),(.085,.350,.38),(.115,.26,.262),(.125,.05,.245),(.130,-.14,.265)],.0195,CHROME,10);pipe(bm,[(.130,-.12,.262),(.135,-.19,.272),(.142,-.30,.292),(.150,-.70,.350),(.151,-.78,.360),(.151,-.79,.362)],[.021,.030,.045,.045,.036,.018],CHROME,14,1);pipe(bm,[(.158,-.30,.300),(.164,-.62,.346)],.046,DARK,12,0)   # exhaust and heat shield
    box(bm,(-.085,-.33,.335),(.030,.52,.085),DARK,.06)   # chain cover
    pod(bm,[(.475,.855,.045,.060,2.4),(.505,.860,.085,.095,2.6),(.555,.860,.098,.108,2.8),(.585,.858,.090,.098,2.8)],PAINT,18);pod(bm,[(.583,.858,.083,.086,2.8),(.600,.857,.074,.076,2.7),(.610,.856,.045,.048,2.4)],LAMP,18);pod(bm,[(.44,.965,.055,.030,2.8),(.52,.962,.080,.040,3),(.56,.950,.070,.022,2.6)],DARK,14)
    bars(bm,.43,.985,.325,.285,1.045,CHROME)
    obj('bike_body',bm,MATS,r,angle=50);wheel(M,'bike_wf',r,fy,R,.088,5,.222);wheel(M,'bike_wr',r,ry,R,.098,5,.222)
    ps=[M['bpy'].data.objects[n] for n in('bike_body','bike_wf','bike_wr')];q=empty('bikep');J=bmesh.new();names=[]   # a lighter one for the parked rows
    for o in ps:
        me=o.data.copy();me.transform(M['Matrix'].Translation(o.location));names_=[m.name for m in me.materials];[names.append(n) for n in names_ if n not in names];me.polygons.foreach_set('material_index',[names.index(names_[p.material_index]) for p in me.polygons]);J.from_mesh(me)
    o=obj('bikep_body',J,names,q,angle=50);m=o.modifiers.new('d','DECIMATE');m.ratio=.34;M['apply'](o)
    # ---- scooter
    r=empty('scooter');bm=bmesh.new();fy,ry,R=.625,-.610,.228
    pod(bm,[(-.92,.640,.045,.050,2.4),(-.88,.630,.105,.105,2.6),(-.74,.600,.160,.155,2.8),(-.52,.570,.178,.185,3),(-.32,.555,.168,.190,3.2),(-.20,.545,.140,.180,3.2),(-.15,.535,.110,.150,3)],PAINT,20)   # rear body
    for s in(-1,1):pod(bm,[(-.80,.585,.004,.010,2.2),(-.60,.570,.008,.026,2.4),(-.30,.560,.006,.020,2.2)],CHROME,8,s*.176)
    pod(bm,[(-.84,.790,.060,.018,2.6),(-.78,.785,.110,.030,3.2),(-.55,.778,.135,.040,3.6),(-.38,.765,.135,.040,3.6),(-.20,.755,.115,.036,3.2),(-.13,.755,.075,.024,2.8)],SEAT,16)
    pipe(bm,[(-.12,-.60,.75),(-.13,-.82,.81),(-.10,-.95,.83),(.10,-.95,.83),(.13,-.82,.81),(.12,-.60,.75)],.012,CHROME)
    pod(bm,[(-.20,.285,.130,.028,3.4),(.05,.280,.165,.026,4),(.28,.285,.165,.026,4),(.36,.300,.130,.026,3)],DARK,14);pod(bm,[(-.22,.262,.120,.022,3),(.30,.262,.160,.022,3.4),(.40,.300,.110,.030,3)],PAINT,14)   # floorboard
    column(bm,[(.27,.400,.120,.030,3),(.34,.425,.185,.040,3.2),(.50,.430,.205,.046,3.2),(.68,.410,.190,.050,3),(.80,.390,.150,.052,2.8),(.90,.375,.095,.050,2.6)],PAINT,18);column(bm,[(.36,.385,.150,.012,3),(.55,.385,.165,.012,3),(.78,.352,.120,.012,3)],DARK,14)   # leg shield
    guard(bm,fy,R,R+.040,20,168,.075,PAINT,.045);guard(bm,ry,R,R+.050,70,175,.062,DARK)
    for s in(-1,1):
        pipe(bm,[(s*.075,fy,R),(s*.060,.54,.46),(s*.035,.47,.52)],.017,ENGINE,8,1);blinker(bm,s*.155,.468,.700,1);blinker(bm,s*.125,-.885,.660,-1)
    pod(bm,[(.27,.985,.060,.040,2.6),(.32,.985,.110,.062,2.8),(.38,.975,.118,.072,2.8),(.425,.962,.095,.062,2.7)],PAINT,18);pod(bm,[(.420,.960,.082,.050,2.8),(.442,.955,.070,.042,2.7),(.452,.952,.040,.025,2.4)],LAMP,16);pod(bm,[(.265,.990,.050,.030,2.6),(.250,.992,.045,.026,2.6)],DARK,12)
    pod(bm,[(-.945,.700,.060,.026,2.8),(-.925,.700,.085,.036,3),(-.88,.700,.080,.034,3)],TAIL,12);box(bm,(0,-.925,.52),(.10,.02,.18),DARK,.15);box(bm,(0,-.940,.515),(.20,.010,.115),PLATE,.15)
    pod(bm,[(-.62,.245,.050,.065,2.8),(-.50,.250,.062,.085,3),(-.20,.250,.050,.060,2.8)],ENGINE,14,-.115);pipe(bm,[(.10,-.20,.23),(.14,-.32,.235),(.155,-.42,.25),(.160,-.74,.31),(.160,-.77,.315)],[.016,.022,.050,.052,.030],DARK,14,1);pipe(bm,[(.172,-.46,.262),(.176,-.68,.302)],.049,CHROME,12,0)
    bars(bm,.33,.995,.305,.285,1.03,DARK)
    obj('scooter_body',bm,MATS,r,angle=50);wheel(M,'scooter_wf',r,fy,R,.092,6,.140);wheel(M,'scooter_wr',r,ry,R,.098,6,.140)
