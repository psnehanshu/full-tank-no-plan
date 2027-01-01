"""The player's scooter: a TVS Ntorq 125 in the red Race Edition colours.  models.py calls build(globals()).  y is forward, x right, z up; y = 0 is halfway between the axles.
The shape was measured in a side view (1.285 m wheelbase as the anchor, corrected for the height and the distance of the camera), widths in a front and a rear view.
P(px, py, x) turns a place in that side view into metres for a panel that stands x beside the middle.  The rider comes from people.py, feet on the floorboard."""
import bmesh,math,numpy as np
from mathutils import Matrix,Vector
from twowheel import skinover,pod,pipe,disc,box
from meteor import puck,puff,fender,smooth,fine
from skin import sheet,soft,field,words
MATS=['paint','autoblack','seat','dark','helmet','chrome','engine','lamp','tail','amber','rim','glass','tyre','stripe','ambred'];PAINT,GLOSS,SEAT,DARK,SATIN,CHROME,GREY,LAMP,TAIL,AMBER,ALU,GLASS,TYRE,WHITE,RED=range(15)
FY,RY,FR,RR=.6425,-.6425,.232,.240;RAKE=math.radians(20);PIV=(0,.614,FR)
def P(px,py,x=0.,d=2.,h=1.34):
    y=(px-685)/622.6;z=.236-.0062*y+(661+.015*(px-685)-py)/622.6;k=(d-x)/d;return ((y+.07)*k-.07,h-(h-z)*k)
def L(Q,x=0.):return [P(q[0],q[1],q[2] if len(q)>2 else x) for q in Q]
def wheel(M,name,par,r,w,rr,at,plates):   # black cast wheel, five spokes that fork
    bm=bmesh.new();seg=40;h=w/2;rw=h*.78
    def rev(Q,mi,n=seg):skinover(bm,[[(x,q*math.cos(a*math.tau/n),q*math.sin(a*math.tau/n)) for a in range(n)] for x,q in Q+Q[:1]],mi,cap=False)
    t=r-rr;rev([(-rw*.96,rr),(-h*.95,rr+t*.30),(-h,rr+t*.52),(-h*.92,rr+t*.76),(-h*.70,rr+t*.91),(-h*.36,rr+t*.98),(0,r),(h*.36,rr+t*.98),(h*.70,rr+t*.91),(h*.92,rr+t*.76),(h,rr+t*.52),(h*.95,rr+t*.30),(rw*.96,rr)],0)
    rev([(-rw,rr+.005),(-rw,rr-.008),(-rw*.6,rr-.020),(rw*.6,rr-.020),(rw,rr-.008),(rw,rr+.005)],1)
    def arm(Q):
        R=[]
        for i,(q,a,hw,ht) in enumerate(Q):
            c,s=math.cos(a),math.sin(a);R.append([(x,q*c-u*s,q*s+u*c) for x,u in((-hw,-ht*.6),(-hw*.5,-ht),(hw*.5,-ht),(hw,-ht*.6),(hw,ht*.6),(hw*.5,ht),(-hw*.5,ht),(-hw,ht*.6))])
        skinover(bm,R,1)
    for i in range(5):
        a=i*math.tau/5+.3;arm([(.030,a,.020,.016),(.062,a,.018,.012),(.088,a,.017,.012)])
        for s in(-1,1):arm([(.072,a+s*.03,.016,.009),(.098,a+s*.14,.015,.0075),(rr-.018,a+s*.30,.016,.009)])
    puck(bm,(-h*.8,0,0),(1,0,0),[(0,.026),(.004,.042),(h*.8,.046),(h*1.55,.042),(h*1.6,.026)],1,18);disc(bm,0,0,0,.012,h*2.1,4,10)
    for x,R0,R1,mi in plates:
        rev([(x-.002,R0),(x-.002,R1),(x+.002,R1),(x+.002,R0)],mi,30)
        for i in range(5):
            a=i*math.tau/5;c,s=math.cos(a),math.sin(a);skinover(bm,[[(x+dx,q*c-u*s,q*s+u*c) for dx,u in((-.003,-.009),(.003,-.009),(.003,.009),(-.003,.009))] for q in(.034,R0+.003)],1)
        for i in range(20):a=(i+.5)*math.tau/20;q=R0+(R1-R0)*(.3,.7)[i%2];s=1 if x>0 else -1;puck(bm,(x+s*.0022,q*math.cos(a),q*math.sin(a)),(s,0,0),[(0,.0040),(.0002,0)],3,6)
    M['obj'](name,bm,['tyre','helmet','rim','dark','chrome'],par,at,angle=40)
def checks(C,du,dv,u0,v0,skew=.35,n=((0,0),(1,0),(2,1),(1,1),(3,0))):   # the little chequered flag of the racing livery
    return [([(u0+(i+a)*du+skew*(j+b)*dv,v0+(j+b)*dv) for a,b in((0,0),(1,0),(1,1),(0,1))],C) for i,j in n]
def build(M):
    obj,empty=M['obj'],M['empty'];top=empty('ntorq');sk=bmesh.new();bm=bmesh.new()
    # ---- rear body: red along the seat, black flank, grey corner, red edge at the front
    B=field([(-1.03,.84,.070),(-1.00,.78,.085),(-.96,.70,.105),(-.90,.86,.118),(-.87,.72,.142),(-.82,.60,.135),(-.72,.85,.140),(-.68,.72,.166),(-.62,.56,.152),(-.48,.78,.155),(-.45,.64,.176),(-.38,.52,.168),(-.25,.72,.158),(-.25,.58,.172),(-.22,.44,.168),(-.20,.34,.150),(-.05,.66,.140),(-.05,.50,.150),(-.03,.34,.145),(.02,.62,.118),(.02,.45,.128),(.02,.32,.128)])
    OUT=soft(L([(44,283,.07),(100,283,.11),(190,316,.13),(300,345,.15),(420,388,.15),(500,418,.15),(600,448,.15),(704,466,.12),(676,512,.13),(684,556,.13),(697,645,.13),(660,663,.14),(590,668,.15),(540,648,.15),(480,615,.16),(430,592,.16),(395,560,.16),(330,540,.16),(250,514,.15),(185,500,.14),(128,472,.13),(92,420,.11),(66,350,.09)]),2)
    red1=L([(30,270),(190,300),(330,340),(400,378),(384,392),(270,366),(180,346),(95,314),(52,302)],.13);silver=L([(62,312),(95,318),(180,350),(300,380),(420,404),(520,428),(440,445),(388,457),(270,416),(160,378),(66,330)],.14);red2=L([(386,457),(450,441),(500,428),(560,440),(730,455),(730,560),(720,660),(694,652),(668,656),(640,560),(604,526),(500,490)],.14);grey=L([(440,596),(604,526),(640,560),(668,657),(660,680),(560,680),(480,625)],.15)
    for s in(-1,1):
        pl=lambda y,z,s=s:(s*B(y,z),y,z);F=[(silver,SATIN),(red1,PAINT),(red2,PAINT),(grey,GREY)]+checks(RED,.034,.020,*P(300,424,.15),-.5,((0,0),(1,0),(1,1),(2,1),(3,1),(2,0)))+checks(SATIN,.022,.016,*P(432,470,.15),-.5,((0,0),(1,1),(2,0)))
        sheet(sk,OUT,F,pl,SEAT,.045,s<0,lambda y,z,s=s:(-s*.02,0,0))
        w=lambda t,sz,px,py,c,lean,sp=1.,rot=-.27:words(M,t,sz,c,sk,lambda u,v,o=P(px,py,.155):(lambda y,z:(s*(B(y,z)+.0022),y,z))(o[0]+(u if s>0 else -u)*math.cos(rot)-v*math.sin(rot),o[1]+(u if s>0 else -u)*math.sin(rot)+v*math.cos(rot)),lean,sp,.022)
        w('NTORQ',.052,252,373,WHITE,.35,1.05);w('RACE',.022,214 if s>0 else 284,386 if s>0 else 407,RED,.3);w('EDITION',.019,266 if s>0 else 230,402 if s>0 else 391,WHITE,.3)
        puck(bm,(s*(B(*P(575,549,.16))+.001),*P(575,549,.16)),(s,0,0),[(0,.008),(.002,.007),(.002,0)],DARK,10);puck(bm,(s*(B(*P(497,588,.16))+.001),*P(497,588,.16)),(s,0,0),[(0,.008),(.002,.007),(.002,0)],DARK,10)
    def across(K,mi,bulge,n=9,ms=None,back=False):   # closes the gap between both flanks: K rows (y, z, half width, bulge along y and z); back: faces backwards
        R=[]
        for y,z,x,by,bz in K:R.append([sk.verts.new((x*u,y+by*(1-abs(u)**2.2),z+bz*(1-abs(u)**2.2))) for u in np.linspace(-1,1,n)])
        for i,(a,b) in enumerate(zip(R,R[1:])):
            for j in range(n-1):sk.faces.new((b[j],b[j+1],a[j+1],a[j]) if back else (a[j],a[j+1],b[j+1],b[j])).material_index=(ms(i,j) if ms else mi)
    fr=OUT[14:22];across([(y,z,B(y,z),.045,0) for y,z in fr],PAINT,0)
    # tail: red lamp in the middle, black grilles beside it
    tl=[P(46,283,.07),P(52,318,.08),P(66,352,.09),P(92,420,.11),P(128,472,.13)];across([(y,z,B(y,z),-.045,.004) for y,z in tl],SATIN,0,13,lambda i,j:PAINT if i==0 else SATIN,True)
    T=tl[0];lamp=[(-.085,T[1]-.014),(.085,T[1]-.014),(.040,T[1]-.105),(.014,T[1]-.135),(-.014,T[1]-.135),(-.040,T[1]-.105)];yt=lambda x,z:float(np.interp(-z,[-q[1] for q in tl],[q[0] for q in tl]))-.045*(1-min(1,abs(x)/.10)**2.2)-.006
    sheet(sk,lamp,[([(-.072,T[1]-.026),(.072,T[1]-.026),(.05,T[1]-.050),(-.05,T[1]-.050)],RED)],lambda x,z:(x,yt(x,z),z),TAIL,.03,False,(0,.012,0))
    for s in(-1,1):
        for i in range(5):z=T[1]-.085-i*.018;x0=.055+.004*i*0;pipe(bm,[(s*(.040+.006*(4-i)),yt(.05,z)-.002,z-.006),(s*.085,yt(.085,z)-.001,z),(s*.118,yt(.118,z)+.016,z+.004)],.0045,DARK,5,1)
    across([(T[0],T[1]+.002,.068,-.040,.004),(-.90,P(190,316,.13)[1]-.004,.120,0,.008),(-.80,.845,.13,0,.01)],PAINT,0)   # the red deck behind the seat
    # ---- seat
    def S(px,zt,hw,pe,hl,pl,x=0.):y=P(px,300,.1)[0];return (y,zt,hw,P(px,pe,hw)[1],hl,P(px,pl,hl)[1])
    K=[S(186,.858,.070,288,.066,300),S(192,.876,.098,280,.098,304),S(215,.886,.118,276,.122,318),S(260,.882,.128,284,.136,336),S(330,.868,.132,302,.144,368),S(400,.842,.136,330,.150,398),S(450,.812,.140,356,.154,418),S(500,.788,.146,372,.158,434),S(560,.778,.150,378,.160,455),S(620,.774,.148,378,.156,466),S(670,.770,.138,378,.148,473),S(705,.752,.120,388,.134,474),S(726,.722,.096,404,.116,470),S(736,.690,.070,424,.092,462)]
    ys=np.r_[K[0][0],K[1][0],K[2][0],np.linspace(K[3][0],K[10][0],14),K[11][0],(K[11][0]+K[12][0])/2,K[12][0],K[13][0]];R=[]
    for y,zt,xe,ze,xb,zb in smooth(K,ys):
        h=[(xe*t,zt-(zt-ze)*t**2.6) for t in np.linspace(0,1,8)]+[(xe+.004,ze-.008),(xe+(xb-xe)*.5+.006,ze+(zb-ze)*.5),(xb,zb),(xb*.5,zb-.004)];R.append([(x,y,z) for x,z in h]+[(-x,y,z) for x,z in h[:0:-1]])
    skinover(bm,R,SEAT)
    for s in(-1,1):   # red seam, grab rails
        pipe(bm,[(s*(xe+.006),y,ze-.006) for y,zt,xe,ze,xb,zb in smooth(K,np.linspace(K[3][0],K[6][0]+.02,8))],.0016,RED,4,0)
        pipe(bm,[(s*.105,*P(232,338,.13)),(s*.150,*P(180,300,.15)),(s*.158,*P(120,272,.15)),(s*.140,*P(78,264,.14))],[.010,.013,.013,.008],SATIN,8);pipe(bm,[(s*.100,*P(215,330,.1)),(s*.115,-.90,.836),(s*.140,*P(78,266,.14))],[.007,.009,.008],SATIN,6)
    puck(bm,(0,-.915,.868),(0,-.25,1),[(0,.036),(.006,.035),(.009,.028),(.009,0)],SATIN,18)   # filler cap behind the seat
    # ---- rear mudguard with the number plate, lamps
    Q=[P(150,470),P(120,500),P(92,545),P(66,600),P(54,640)];W=(.070,.066,.072,.058,.024);q_=[P(190,492),P(160,530),P(120,580),P(84,628),P(62,648)];R=[]
    for (y,z),(v,t),w in zip(Q,q_,W):R.append([(-w,v,t),(-w*.96,(y*2+v)/3,(z*2+t)/3),(-w*.45,y,z),(w*.45,y,z),(w*.96,(y*2+v)/3,(z*2+t)/3),(w,v,t),(w*.7,v+.006,t-.003),(-w*.7,v+.006,t-.003)])
    skinover(bm,R,SATIN);a,b=Vector((0,*P(122,486))),Vector((0,*P(84,556)));pn=(a+b)/2;ang=math.atan2((a-b).y,(a-b).z);box(bm,pn+Vector((0,-.018,0)),(.210,.008,.120),DARK,-ang)
    box(bm,(0,P(118,470)[0]-.02,P(118,470)[1]),(.100,.020,.030),TAIL);box(bm,(0,P(118,455)[0]+.010,P(118,455)[1]+.008),(.15,.05,.030),SATIN)
    for s in(-1,1):
        c=P(118,458,.12);R=[]
        for k,(dx,dy,w,h) in enumerate(((.045,.030,.006,.010),(.052,.012,.009,.016),(.086,.000,.014,.018),(.114,.016,.012,.014),(.120,.030,.006,.008))):R.append([(s*dx,c[0]-.02+dy-w*math.cos(a)*1.3,c[1]+.012+(dx-.06)*.25+h*math.sin(a)) for a in np.arange(10)*math.tau/10])
        skinover(bm,R[:3],LAMP);skinover(bm,R[2:],LAMP);puck(bm,(s*.082,*P(158,525,.08)),(s,0,0),[(0,.029),(.006,.029),(.008,.024),(.008,0)],SATIN,18);puck(bm,(s*.089,*P(158,525,.08)),(s,0,0),[(0,.025),(.004,.022),(.005,0)],AMBER,18)
    fender(bm,RY,RR,[(38,.268,.052,.02),(60,.272,.060,.03),(100,.276,.062,.035),(135,.276,.060,.03),(150,.272,.050,.02)],DARK,16)
    # ---- power unit: belt cover on the left, fan and silencer on the right
    CV=soft([(-.10,.215),(-.055,.27),(-.06,.325),(-.14,.345),(-.27,.325),(-.42,.318),(-.56,.322),(-.66,.315),(-.705,.27),(-.69,.215),(-.63,.185),(-.50,.190),(-.34,.175),(-.20,.165)],2);puff(bm,CV,-1,.055,.070,SATIN,1,((1,0),(.985,.55),(.94,.88),(.84,1),(.4,1.03)))
    pipe(bm,[(-.118,-.16,.205),(-.150,-.16,.205),(-.158,-.22,.235),(-.158,-.35,.30)],[.012,.012,.010,.009],SATIN,8);pipe(bm,[(-.158,-.335,.292),(-.215,-.35,.300)],.012,DARK,8)   # kick starter
    pod(bm,[(-.33,.265,.070,.060,3),(-.28,.270,.115,.085,3.2),(-.13,.285,.120,.095,3.2),(.00,.300,.095,.075,3),(.05,.305,.06,.05,3)],DARK,16)
    c=(.120,*P(440,690,.15));puck(bm,c,(1,0,0),[(0,.075),(.030,.074),(.036,.066),(.036,.060)],DARK,24);puck(bm,(c[0]+.028,c[1],c[2]),(1,0,0),[(0,.058),(.001,0)],SEAT,20)
    for i in range(12):a=i*math.tau/12;u=Vector((0,math.cos(a),math.sin(a)));v=Vector((0,-math.sin(a),math.cos(a)));o=Vector(c)+Vector((.032,0,0));pipe(bm,[o+u*.016,o+u*.036+v*.010,o+u*.058+v*.004],.0026,RED if i%3==0 else DARK,4,0)
    MU=soft(L([(60,640),(108,598),(150,591),(212,597),(262,618),(312,650),(356,692),(352,732),(326,757),(268,752),(208,742),(150,722),(92,682)],.19),2);puff(bm,MU,1,.110,.095,SATIN,1,((1,0),(.985,.45),(.93,.84),(.84,.98),(.4,1.02)))
    TI=L([(86,676),(104,673),(170,700),(214,735),(150,722),(118,706)],.205);puff(bm,TI,1,.200,.012,ALU,1,((1,0),(.9,.9),(.5,1.0)))
    for q in((152,626),(112,700),(155,719),(316,704)):puck(bm,(.205,*P(*q,.20)),(1,0,0),[(0,.0075),(.006,.007),(.006,0)],CHROME,8)
    for i in range(4):a,b=P(262+14*i,664+6*i,.2),P(272+14*i,712+2*i,.2);pipe(bm,[(.2055,*a),(.2055,*b)],.0042,DARK,5,0)
    words(M,'CVTi',.022,WHITE,bm,lambda u,v,o=P(190,660,.2):(.2085,o[0]+u*.95+v*.2,o[1]+v*.95-u*.22),.2);words(M,'REV',.024,RED,bm,lambda u,v,o=P(226,676,.2):(.2085,o[0]+u*.95+v*.2,o[1]+v*.95-u*.22),.3)
    pipe(bm,[(.155,*P(330,735,.15)),(.140,*P(400,745,.14)),(.115,*P(480,740,.1)),(.07,-.10,.20),(.03,-.02,.22)],[.030,.026,.018,.016,.016],DARK,10)
    for s in(-1,1):   # springs beside the wheel (one in reality sits on the left), passenger pegs
        if s<0:
            a,b=Vector((-.105,-.60,.52)),Vector((-.108,-.66,.275));l=b-a;n=l.normalized();u=Vector((1,0,0));v=n.cross(u);pipe(bm,[a,b],.014,DARK,8,0);pipe(bm,[a+n*(.03+t*(l.length-.06))+(u*math.cos(t*math.tau*8)+v*math.sin(t*math.tau*8))*.022 for t in np.linspace(0,1,65)],.0042,RED,4,0)
        pg=L([(458,612),(474,606),(540,658),(545,672),(528,682),(512,676)],.17);puff(bm,pg,s,.155,.022,ALU,1,((1,0),(.9,.8),(.6,1.0)));puck(bm,(s*.178,*P(530,660,.17)),(s,0,0),[(0,.010),(.004,.009),(.004,0)],CHROME,10)
    # ---- floorboard and its skirts
    zf=.268;F0=field([(-.20,.30,.150),(-.05,.25,.168),(.10,.25,.172),(.28,.25,.170),(.34,.25,.160),(-.20,.17,.120),(.0,.13,.135),(.2,.14,.140),(.36,.18,.140)])
    SKIRT=L([(470,628),(540,664),(600,690),(700,708),(800,706),(905,704),(940,712),(908,748),(820,760),(715,772),(640,765),(560,765),(500,742),(480,700)],.165)
    for s in(-1,1):
        sheet(sk,SKIRT,[],lambda y,z,s=s:(s*F0(y,z),y,z),SATIN,.06,s<0,lambda y,z,s=s:(-s*.03,0,0))
        words(M,'TVS',.020,WHITE,sk,lambda u,v,o=P(852 if s>0 else 884,732,.165):(s*(F0(*o)+.0035),o[0]+(u if s>0 else -u),o[1]+v),.2,1.1);words(M,'Racing',.012,RED,sk,lambda u,v,o=P(880 if s>0 else 856,732,.165):(s*(F0(*o)+.0035),o[0]+(u if s>0 else -u),o[1]+v),.4)
    R=[]
    for y,z,w in((-.20,.335,.14),(-.12,.300,.155),(-.05,zf+.006,.166),(.02,zf,.170),(.15,zf,.172),(.26,zf+.002,.170),(.32,zf+.030,.160),(.365,zf+.085,.145)):R.append([(-w,y,z-.018),(-w*.94,y,z),(-.05,y,z+.012),(-.035,y,z+.020),(.035,y,z+.020),(.05,y,z+.012),(w*.94,y,z),(w,y,z-.018),(w*.8,y,z-.10),(-w*.8,y,z-.10)])
    skinover(bm,R,DARK)
    for i in range(7):
        for s in(-1,1):pipe(bm,[(s*.055,.01+i*.036,zf+.011),(s*.150,.01+i*.036-.012,zf+.003)],.0035,SEAT,4,0)
    # ---- leg shield: the side towards the rider, a bowl with the steering column in the middle
    W=lambda z:float(np.interp(z,[.30,.42,.54,.64,.72,.80,.88,.95],[.145,.158,.188,.212,.208,.196,.182,.165]));Ye=lambda z:float(np.interp(z,[.30,.42,.50,.60,.66,.72,.80,.88,.95],[.395,.415,.43,.475,.515,.515,.47,.425,.395]));Yc=lambda z:float(np.interp(z,[.30,.36,.45,.55,.69,.78,.86,.95],[.345,.300,.275,.290,.335,.315,.290,.275]))
    IN=[(-.165,.945),(-.182,.88),(-.196,.80),(-.208,.72),(-.212,.64),(-.188,.54),(-.158,.42),(-.145,.30),(.145,.30),(.158,.42),(.188,.54),(.212,.64),(.208,.72),(.196,.80),(.182,.88),(.165,.945)]
    def inner(x,z):t=min(1,abs(x)/W(z));c=.5+.5*math.tanh((t-.42)*7);c=(c-.05)/.93;return (x,Yc(z)+(Ye(z)-Yc(z))*max(0,min(1,c)),z)
    sheet(sk,IN,[],inner,SEAT,.04,False,(0,.018,0));sheet(sk,[(-.145,.30),(.145,.30),(.156,.42),(.186,.54),(.205,.62),(-.205,.62),(-.186,.54),(-.156,.42)],[],lambda x,z:(x,inner(x,z)[1]+.014,z),DARK,.06,True);box(bm,(.118,inner(.118,.79)[1]-.004,.79),(.040,.012,.044),SATIN);puck(bm,(.118,inner(.118,.79)[1]-.010,.79),(0,-1,0),[(0,.013),(.004,.012),(.004,0)],CHROME,14)
    pipe(bm,[(0,inner(0,.71)[1]+.004,.71),(0,inner(0,.70)[1]-.030,.700),(0,inner(0,.70)[1]-.034,.716)],.005,SATIN,6)   # bag hook
    # ---- the front: black centre, headlamp, dark flanks with the racing flag, grey panels with the big 125
    Y0=lambda z:float(np.interp(z,[.455,.49,.56,.62,.67,.74,.80,.86,.90,.955],[.700,.745,.772,.778,.770,.712,.650,.580,.535,.470]))
    def face(x,z):t=min(1.15,abs(x)/W(z));return (x,Y0(z)-(Y0(z)-Ye(z)-.006)*t**(1.75+1.0*ss(.52,.72,z)),z)
    ss=lambda a,b,v:(lambda t:t*t*(3-2*t))(max(0.,min(1.,(v-a)/(b-a))))
    half=[(0,.958),(.165,.950),(.183,.88),(.197,.80),(.209,.72),(.213,.655),(.200,.618),(.155,.545),(.100,.492),(.055,.468),(0,.462)];FR_=half+[(-x,z) for x,z in half[-2:0:-1]];mirr=lambda Q:[(-x,z) for x,z in Q]
    cen=[(-.140,.97),(.140,.97),(.122,.86),(.088,.765),(.055,.700),(.020,.678),(-.020,.678),(-.055,.700),(-.088,.765),(-.122,.86)];rimc=[(-.100,.755),(-.060,.683),(-.022,.655),(.022,.655),(.060,.683),(.100,.755),(.088,.765),(.055,.700),(.020,.678),(-.020,.678),(-.055,.700),(-.088,.765)]
    HL=[(.004,.628),(.050,.655),(.128,.712),(.138,.706),(.128,.640),(.098,.530),(.070,.497),(.004,.487)];drl=[(.126,.706),(.060,.660),(.014,.620),(.010,.494),(.022,.494),(.030,.606),(.064,.636),(.128,.680)];l1=[(.046,.612),(.112,.655),(.106,.605),(.048,.575)];l2=[(.042,.560),(.100,.588),(.088,.532),(.040,.516)];tip=[(-.10,.50),(-.06,.485),(0,.478),(.06,.485),(.10,.50),(.05,.45),(-.05,.45)]
    f=[(cen,GLOSS),(rimc,SATIN),(tip,SATIN)]
    for g in(lambda Q:Q,mirr):f+=[(g(HL),GLASS),(g(l1),ALU),(g(l2),ALU),(g(drl),LAMP)]+[(g(q),c) for q,c in(([(.158,.745),(.178,.765),(.186,.725),(.168,.705)],RED),([(.170,.700),(.186,.718),(.192,.690),(.178,.670)],RED),([(.150,.700),(.166,.700),(.172,.668),(.158,.668)],RED))]
    sheet(sk,FR_,f,face,SATIN,.04,True,(0,-.014,0))
    for s in(-1,1):
        words(M,'NTORQ',.034,WHITE,sk,lambda u,v,s=s:(lambda q:(q[0]+s*.0012,q[1]+.0016,q[2]))(face(s*(.166-v*.8),.825+u*(-.93 if s>0 else .93))),.25,1.05)
    G=[(985,470),(1060,468),(1130,464),(1152,492),(1100,545),(1058,592),(1010,622),(962,662),(944,748),(905,746),(904,690),(920,620),(950,545)];XG=field([(*P(985,470,.2),.206),(*P(1060,468,.19),.190),(*P(1130,464,.15),.150),(*P(1152,492,.13),.120),(*P(1058,592,.15),.150),(*P(1060,530,.17),.172),(*P(1000,560,.19),.196),(*P(950,545,.19),.196),(*P(920,620,.18),.182),(*P(962,662,.17),.170),(*P(944,748,.14),.142),(*P(905,746,.14),.150),(*P(904,690,.16),.164)])
    dk=L([(1000,494),(1150,496),(1100,548),(1056,566),(980,560)],.18)
    for s in(-1,1):
        sheet(sk,soft(L(G,.18),2),[(dk,SATIN)]+checks(RED,.032,.022,*P(1002,566,.18),.5,((0,0),(1,1),(2,0),(2,1),(3,1))),lambda y,z,s=s:(s*XG(y,z),y,z),GREY,.045,s<0,lambda y,z,s=s:(-s*.022,0,0))
        words(M,'125',.070,WHITE,sk,lambda u,v,o=P(1062,517,.18):(lambda y,z:(s*(XG(y,z)+.0022),y,z))(o[0]+(u if s>0 else -u)*.85,o[1]+v*.72-abs(0)),.3,1.05,.02)
    box(bm,(0,.56,.60),(.18,.16,.26),DARK,.3)
    obj('ntorq_skin',sk,MATS,top,angle=38,bevel=None);obj('ntorq_body',bm,MATS,top,angle=42)
    fork(M,top);wheel(M,'ntorq_wr',top,RR,.108,.155,(0,RY,RR),[(-.050,.040,.072,3)])
    e=empty('ntorq_pb');e.parent=top;e.location=pn+Vector((0,-.024,0));e['tilt']=ang
    st=bmesh.new()   # the centre stand, folded up
    for s in(-1,1):pipe(st,[(s*.07,-.20,.175),(s*.10,-.33,.150),(s*.13,-.47,.140)],.011,DARK,8);box(st,(s*.135,-.48,.140),(.05,.03,.010),DARK)
    pipe(st,[(-.07,-.22,.17),(.07,-.22,.17)],.011,DARK,8);obj('ntorq_stand',st,MATS,top,angle=42)
def fork(M,top):
    obj,empty=M['obj'],M['empty'];bm=bmesh.new();sk=bmesh.new();t=math.tan(RAKE);A=lambda z,o=0.:PIV[1]-(z-PIV[2])*t+o   # y on the steering axis at a height
    for s in(-1,1):
        x=s*.078;pipe(bm,[(x,A(.232)+.0285,.232),(x,A(.30)+.0285,.30),(x,A(.43)+.0285,.43)],[.018,.021,.021],SATIN,12,0);pipe(bm,[(x,A(.42)+.0285,.42),(x,A(.60)+.0285,.60)],.0145,CHROME,10,0);puck(bm,(s*.094,FY,FR),(s,0,0),[(0,.013),(.008,.012),(.008,0)],CHROME,8)
    box(bm,(0,A(.60)+.02,.60),(.20,.06,.03),DARK,-RAKE);pipe(bm,[(0,A(.55),.55),(0,A(1.02),1.02)],.024,DARK,10,0);pod(bm,[(FY-.10,.235,.018,.022,3),(FY-.07,.245,.024,.036,3.2),(FY-.035,.262,.022,.032,3)],ALU,10,.074)
    # mudguard: red sides, black in the middle, deep at the front
    K=[(1228,598,.040),(1222,570,.056),(1200,545,.064),(1170,528,.070),(1140,520,.072)];
    def guard(a):return float(np.interp(a,[20,40,65,90,120,150],[.254,.262,.270,.278,.272,.262]))
    def gp(u,v):   # u: angle round the wheel, v: -1..1 across
        a=math.radians(u);r=guard(u);w=float(np.interp(u,[20,27,45,80,120,150],[.034,.052,.064,.072,.074,.066]));d=float(np.interp(u,[20,35,50,75,95,110,130,150],[.02,.06,.095,.115,.165,.135,.08,.03]));k=abs(v);rr=r-.010*k**2-d*max(0,(k-.62)/.38)**1.5;return (math.copysign(w*min(1,k/.72)**.9,v),FY+rr*math.cos(a),FR+rr*math.sin(a))
    O=[(20,-.6),(20,.6),(34,.94),(60,1),(150,1),(150,-1),(60,-1),(34,-.94)];S=.02   # scaled so that the grid is even
    sheet(sk,[(a*.005,v*.1) for a,v in O],[([(a*.005,v*.1) for a,v in((0,-.44),(0,.44),(40,.50),(155,.56),(155,-.56),(40,-.50))],SATIN)],lambda a,v:gp(a/.005,v/.1),PAINT,.05,False,(0,0,-.006))
    # ---- handlebar cover: smoked visor, red wings with the indicators, black below
    Z=lambda z:float(np.interp(z,[.955,.985,1.02,1.06,1.10,1.14,1.185],[.520,.545,.548,.530,.494,.440,.372]))
    def co(x,z):k=min(1.1,abs(x)/.215);return (x,Z(z)-.115*k**1.9*ss(.94,1.0,z)-.02*k**2,z)
    ss=lambda a,b,v:(lambda q:q*q*(3-2*q))(max(0.,min(1.,(v-a)/(b-a))))
    half=[(0,1.185),(.050,1.172),(.088,1.140),(.108,1.118),(.128,1.120),(.196,1.098),(.212,1.070),(.216,1.030),(.208,.990),(.180,.972),(.060,.955),(0,.953)];OUT=half+[(-x,z) for x,z in half[-2:0:-1]];mirr=lambda Q:[(-x,z) for x,z in Q]
    vis=[(0,1.20),(.060,1.19),(.112,1.118),(.084,1.050),(.054,.988),(.020,.982),(-.020,.982),(-.054,.988),(-.084,1.050),(-.112,1.118),(-.060,1.19)];F=[(vis,GLOSS)]
    for g in(lambda Q:Q,mirr):F+=[(g([(.056,.986),(.110,1.110),(.130,1.13),(.23,1.11),(.23,1.030),(.205,1.000),(.120,.990)]),PAINT),(g([(.112,1.008),(.206,1.028),(.196,1.062),(.136,1.044)]),LAMP),(g([(.130,1.018),(.160,1.024),(.165,1.046),(.142,1.040)]),AMBER),(g([(.166,1.088),(.186,1.084),(.184,1.092),(.170,1.096)]),DARK)]
    F.append((vis,GLOSS));sheet(sk,OUT,F,co,SATIN,.04,True,(0,-.02,0))
    def bk(x,z):k=min(1.1,abs(x)/.215);c=co(x,z);yb=float(np.interp(z,[.95,1.0,1.06,1.12,1.19],[.330,.315,.325,.340,.362]));return (x,min(c[1]-.012,yb+.045*k**2),z)   # the side towards the rider
    dial=[(-.062,1.088),(.062,1.088),(.056,1.140),(-.056,1.140)];sheet(sk,OUT,[([(-.085,1.045),(.085,1.045),(.076,1.158),(-.076,1.158)],GLOSS),(dial,GLASS),([(-.050,1.098),(.050,1.098),(.047,1.132),(-.047,1.132)],GREY),([(-.055,1.052),(.055,1.052),(.055,1.072),(-.055,1.072)],RED)],bk,SATIN,.045,False,(0,.02,0))
    half2=[(x,z) for x,z in half];R=[]   # the rim between front and back
    n=len(OUT)
    for i in range(n):
        a,b=OUT[i],OUT[(i+1)%n];f=sk.faces.new([sk.verts.new(p) for p in(bk(*a),bk(*b),co(*b),co(*a))]);f.material_index=SATIN
    pod(bm,[(.300,.955,.070,.060,3),(.400,.955,.085,.075,3),(.480,.955,.070,.060,3)],SEAT,14)   # the neck
    for s in(-1,1):
        g0,g1=Vector((s*.222,.392,1.062)),Vector((s*.352,.335,1.048));d=(g1-g0).normalized();pipe(bm,[Vector((s*.12,.40,1.055)),g0],.011,DARK,8,0);pipe(bm,[g0,g0+d*.006,g0+d*.014,g1-d*.014,g1-d*.006],[.015,.0200,.0172,.0172,.0195],SEAT,12,0);puck(bm,g1-d*.006,d,[(0,.0175),(.022,.0165),(.026,.011),(.026,0)],GREY,12)
        h=g0+Vector((-s*.01,.026,.002));pipe(bm,[h,h+Vector((s*.045,.030,-.006)),h+Vector((s*.10,.008,-.016)),h+Vector((s*.155,-.016,-.028))],[.008,.0075,.006,.008],SATIN,8)
        m=Vector((s*.176,co(.176,1.09)[1]-.030,1.094));pipe(bm,[m,m+Vector((s*.006,.000,.045)),m+Vector((s*.040,-.020,.105)),m+Vector((s*.085,-.030,.130))],[.010,.0075,.006,.006],SATIN,8)   # mirrors: long, pointed
        o=Vector((s*.300,m.y-.035,1.235));f=Vector((-s*.30,-1,.02)).normalized();u=f.cross(Vector((0,0,1))).normalized()*-s;v=Vector((0,0,1));Q=fine([(-.075,-.020),(-.050,.030),(.010,.044),(.066,.026),(.078,-.004),(.050,-.032),(-.020,-.038)],3);R=[]
        for dd,k in((.030,.30),(.026,.62),(.012,.92),(0,1)):R.append([o-f*dd+(u*a+v*b)*k for a,b in Q])
        skinover(bm,R,SATIN);skinover(bm,[[o+f*.0005+(u*a+v*b)*.93 for a,b in Q],[o+f*.001+(u*a+v*b)*.92 for a,b in Q]],CHROME)
    q=bmesh.new()
    for b in(bm,sk):b.transform(Matrix.Translation((-PIV[0],-PIV[1],-PIV[2])))
    q.free();fk=obj('ntorq_fork',bm,MATS,top,PIV,angle=42);obj('ntorq_cowl',sk,MATS,fk,angle=38,bevel=None);wheel(M,'ntorq_wf',fk,FR,.098,.155,(0,FY-PIV[1],FR-PIV[2]),[(.050,.066,.110,2)])
    e=empty('ntorq_pf');e.parent=top;e.location=(0,.659,.800)   # on the black panel, leaning back with it
