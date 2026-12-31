"""The other cars one can choose: Tata Tiago, Maruti 800, Alto K10, Isuzu D-Max V-Cross, Mahindra XUV 3XO. Bodies come from carbody.py and cars/*.json;
here are the parts that stand off the body: mirrors, handles, lamps, bars, rails, wheels.  models.py calls build(globals(), name)."""
import bpy,math,numpy as np
from mathutils import Vector,Matrix
from mathutils.geometry import delaunay_2d_cdt
import carbody
from carbody import MATS,PAINT,GLASS,DARK,LAMP,TAIL,CHROME,PLATE,AMBER
class Trim:
    def __init__(s,M,B,J,name,root):s.M,s.B,s.J,s.name,s.root=M,B,J,name,root;s.bm=M['bmesh'].new();s.p=J['pts']
    def sweep(s,rows,mi,close=False,ends=True):   # rows of points -> a strip of faces
        bm=s.bm;R=[[bm.verts.new(p) for p in row] for row in rows]
        for a,b in zip(R,R[1:]):
            for i in range(len(a) if close else len(a)-1):bm.faces.new((a[i],a[(i+1)%len(a)],b[(i+1)%len(a)],b[i])).material_index=mi
        if close and ends:
            for e in(R[0],R[-1]):bm.faces.new(e).material_index=mi
    def both(s,rows,mi,close=False):
        for k in(-1,1):s.sweep([[(k*x,y,z) for x,y,z in r] for r in rows],mi,close)
    def disc(s,c,R,mi,n,d=.012,k=20,rin=.94):
        n=Vector(n).normalized();g=s.M['bmesh'].ops.create_cone(s.bm,cap_ends=True,segments=k,radius1=R,radius2=R*rin,depth=d,matrix=Matrix.Translation(Vector(c))@n.to_track_quat('Z','Y').to_matrix().to_4x4())
        for f in {f for v in g['verts'] for f in v.link_faces}:f.material_index=mi
    def discs(s,c,R,mi,n,d=.012,k=20):
        for a in(-1,1):s.disc((a*c[0],c[1],c[2]),R,mi,(a*n[0],n[1],n[2]),d,k)
    def tube(s,P,r,mi,k=6):   # a rod through points
        P=[np.array(p,float) for p in P];rows=[]
        for i,p in enumerate(P):
            t=P[min(i+1,len(P)-1)]-P[max(i-1,0)];t/=np.linalg.norm(t);u=np.cross(t,[0,0,1] if abs(t[2])<.9 else [1,0,0]);u/=np.linalg.norm(u);w=np.cross(t,u);rows.append([tuple(p+r*(math.cos(a)*u+math.sin(a)*w)) for a in np.arange(k)*math.tau/k])
        s.sweep(rows,mi,True)
    def box(s,c,d,mi,rx=0):s.M['box'](s.bm,c,d,mi,rx)
    def sx(s,y,z):return s.B.side([(y,z)])[0][0]
    def fy(s,x,z):return s.B.front([(x,z)])[0][1]
    def ry(s,x,z):return s.B.back([(x,z)])[0][1]
    def tz(s,x,y):return s.B.top([(x,y)])[0][2]
    def handle(s,y,z,L=.17,h=.026,mi=CHROME,up=.028,cup=None):   # a pull handle, with a dark or painted cup behind it
        ys=np.linspace(-L/2,L/2,9);x=[s.sx(y+a,z) for a in ys];u=[max(.002,up*(1-abs(a/(L/2))**4)) for a in ys]
        s.both([[(b-.004,y+a,z-h/2),(b+k,y+a,z-h*.42),(b+k*1.05,y+a,z+h*.25),(b-.004,y+a,z+h/2)] for a,b,k in zip(ys,x,u)],mi,True)
        if cup is not None:
            y0=y+.010;s.both([[(s.sx(y0+a,z+q)+.0015,y0+a,z+q) for q in np.linspace(-1,1,5)*.036*(1-(a/.052)**4)**.5] for a in np.linspace(-.0515,.0515,7)],cup)
    def flap(s,y,z,w=.098,h=.074,mi=PAINT):   # a lift-up handle: a rounded flap over a hollow
        def pad(z0,z1,o0,o1,m,n=9):
            R=[]
            for t in np.linspace(-1,1,n):
                k=(1-abs(t)**5)**.5;yy=y+w/2*t;R.append([(s.sx(yy,q)+o,yy,q) for q,o in((z0*(k)+z1*(1-k) if m==DARK else z0,-.004),(z0+.004,o0*max(k,.15)),((z0+z1)/2,(o0+o1)/2*max(k,.15)),(z1-.008*(1-k)-.004,o1*max(k,.15)),(z1-.012*(1-k),-.004))])
            s.both(R,m,True)
        pad(z-h*.5,z-h*.02,.002,.002,DARK);pad(z-h*.22,z+h*.5,.016,.008,mi)
    def mirror(s,c,w,h,d,mi,foot,base=DARK,sq=.75,tilt=.0,n=12):   # a rounded shell with the glass behind, on a foot at the door (y, z)
        for k in(-1,1):
            R=[]
            for t in np.linspace(0,1,7):
                q=(1-t**2.6)**.5 if t<1 else .02;R.append([(k*(c[0]+w/2*q*np.sign(a)*abs(a)**sq),c[1]-d*.35+d*t-tilt*q*a*w/2,c[2]+h/2*q*np.sign(b)*abs(b)**sq*(1 if b>0 else .9)) for a,b in((math.cos(e),math.sin(e)) for e in np.arange(n)*math.tau/n)])
            s.sweep(R,mi,True);s.bm.faces.new([s.bm.verts.new((k*(c[0]+(abs(p[0])-c[0])*.90),p[1]-.003,c[2]+(p[2]-c[2])*.88)) for p in R[0]]).material_index=GLASS
            y,z=foot;x=s.sx(y,z);x1=c[0]-w*.38;z1=c[2]-h*.36
            s.sweep([[(k*(x-.03),y-.05,z-.02),(k*(x-.03),y+.05,z-.02),(k*(x-.03),y+.04,z+.035),(k*(x-.03),y-.05,z+.035)],[(k*(x+.02),y-.045,z-.012),(k*(x+.02),y+.045,z-.012),(k*(x+.02),y+.035,z+.035),(k*(x+.02),y-.045,z+.035)],[(k*(x1+.05),c[1]-.035,z1-.014),(k*(x1+.05),c[1]+.045,z1-.014),(k*(x1+.05),c[1]+.035,z1+.03),(k*(x1+.05),c[1]-.035,z1+.03)]],base,True)
    def wiper(s,x0,y0,x1,y1,mi=DARK):
        P=list(zip(np.linspace(x0,x1,8),np.linspace(y0,y1,8)));s.sweep([[(x,y-.006,s.tz(x,y)+.006),(x,y+.006,s.tz(x,y)+.013),(x,y+.014,s.tz(x,y)+.004)] for x,y in P],mi,True)
    def bars(s,zs,w,depth=.012,t=.010,mi=DARK,curve=0):   # slats that follow the nose; w: half width per slat
        for z,b in zip(zs,w):
            xs=np.linspace(-b,b,15);ys=[s.fy(x,z) for x in xs];s.sweep([[(x,y-depth-.018,z-t/2),(x,y-depth,z-t*.4),(x,y-depth,z+t*.4),(x,y-depth-.018,z+t/2)] for x,y in zip(xs,ys)],mi,True)
    def plates(s,own=False):   # own: J['plates'] already holds how far out they sit
        for k,sg in(('front',1),('back',-1)):   # upright, just clear of the body; an empty marks each for the number the game writes on it
            _,_,z,w,h=s.J['plates'][k];f=s.B.front if sg>0 else s.B.back;y=sg*max(sg*p[1] for p in f([(a*w*.5,z+b*h*.5) for a in(0,.4,.8,1) for b in(-1,0,1)]))+sg*.012 if not own else sg*(s.J['plates'][k][1]+.010);s.box((0,y,z),(w,.010,h),PLATE);s.box((0,y-sg*.008,z),(w+.012,.010,h+.012),DARK)
            for a in(-.7,.7):s.box((a*w*.4,y-sg*.03,z),(.03,.05,.03),DARK)
            e=s.M['empty'](f"{s.name}_p{k[0]}");e.parent=s.root;e.location=(0,y+sg*.006,z)
    def badge(s,y,z,sg,a=.050,b=.036):   # plain oval, no maker's sign
        for (p,q,d),k in(((a,b,.010),CHROME),((a*.82,b*.78,.013),DARK)):s.M['ball'](s.bm,(0,y+sg*.002,z),(p,d,q),k)
    def text(s,t,x,z,size,mi='chrome',space=1.12,front=False,out=.003):
        cu=bpy.data.curves.new('t','FONT');cu.body=t;cu.size=size;cu.extrude=.003;cu.align_x='CENTER';cu.space_character=space;cu.resolution_u=2;o=bpy.data.objects.new('t',cu);bpy.context.scene.collection.objects.link(o);bpy.context.view_layer.update()
        me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(o);b=s.M['bmesh'].new();b.from_mesh(me);bpy.data.meshes.remove(me);k=-1 if front else 1;P=(s.B.front if front else s.B.back)([(k*v.co.x+x,z+size*.35) for v in b.verts])
        for v,p in zip(b.verts,P):v.co=Vector((p[0],p[1]-k*(out+v.co.z),v.co.y+z))
        s.M['obj'](f"{s.name}_{t.lower().replace(' ','').replace('-','')}",b,[mi],s.root,bevel=None)
    def done(s):s.M['obj'](s.name+'_trim',s.bm,MATS,s.root,angle=40)
def wheel(M,name,par,x,y,R,r,w,polys,hub=0,arc=None,front=None):
    """Tyre of radius R and width w; the disc (radius r) is drawn flat from polys (points in units of r, depth, material index of tyre/rim/dark), later ones on top."""
    bmesh=M['bmesh'];s=1 if x>0 else -1;h=w/2;bm=bmesh.new();ro=r*1.0
    M['ring'](bm,[(-h*.6,ro*.97),(-h*.92,ro*1.03),(-h,(ro+R)/2),(-h*.90,R*.955),(-h*.72,R*.990),(-h*.3,R),(h*.3,R),(h*.72,R*.990),(h*.90,R*.955),(h,(ro+R)/2),(h*.92,ro*1.03),(h*.6,ro*.97)],0,36)
    f0=h*.80;ci=[Vector((math.cos(a),math.sin(a))) for a in np.arange(48)*math.tau/48];P=list(ci);F=[list(range(48))];meta=[(0,1)]
    for p,d,m in polys:
        q=[Vector(a) for a in p];ar=sum(a.x*b.y-a.y*b.x for a,b in zip(q,q[1:]+q[:1]));q=q if ar>0 else q[::-1];F.append(list(range(len(P),len(P)+len(q))));P+=q;meta.append((d,m))
    ov,_,of,_,_,og=delaunay_2d_cdt(P,[],F,1,1e-5,True);cache={};side={}
    def vt(i,d):
        if (i,d) not in cache:
            p=ov[i];rr=p.length;cache[i,d]=bm.verts.new((s*(f0-d-(front(rr) if front else 0)),p.x*ro*s,p.y*ro))
        return cache[i,d]
    for f,o in zip(of,og):
        if not o:continue
        d,m=meta[max(o)];bm.faces.new([vt(i,d) for i in f]).material_index=m
        for a,b in zip(f,list(f[1:])+[f[0]]):side.setdefault((min(a,b),max(a,b)),[]).append((d,m))
    for (a,b),l in side.items():
        if len(l)==2 and l[0][0]!=l[1][0]:
            lo,hi=sorted(l);bm.faces.new((vt(a,lo[0]),vt(b,lo[0]),vt(b,hi[0]),vt(a,hi[0]))).material_index=2 if hi[0]>.02 else lo[1]
    M['ring'](bm,[(s*f0,ro),(s*(f0+.004),ro*1.012),(s*h*.90,ro*1.03)],1,48);M['ring'](bm,[(-s*h*.55,ro*.97),(-s*h*.55,.02)],2,24)
    if hub:M['ring'](bm,[(s*(f0+hub*.2),r*.17),(s*(f0+hub),r*.14),(s*(f0+hub),.004)],1,20)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);M['obj'](name,bm,['tyre','rim','dark'],par,(x,y,R),angle=32)
def turn(P,a):c,s=math.cos(a),math.sin(a);return [(x*c-y*s,x*s+y*c) for x,y in P]
def rim(a0,a1,r,n=6):return [(r*math.cos(t),r*math.sin(t)) for t in np.radians(np.linspace(a0,a1,n))]
def circ(r,n=24,c=(0,0)):return [(c[0]+r*math.cos(a),c[1]+r*math.sin(a)) for a in np.arange(n)*math.tau/n]
def px(l,c=(350,350),k=304.35):return [((x-c[0])/k,(c[1]-y)/k) for x,y in l]   # points read off a straightened photo of the wheel
def tiago(T):
    p=T.p;T.handle(*p['hF'][1:],.165,.024,CHROME,.030);T.handle(*p['hR'][1:],.165,.024,CHROME,.030);m=p['mir'];o=p['miO'][0];x=T.sx(m[1]+.02,m[2]-.06);T.mirror((o-.115,m[1],m[2]),.225,.150,.115,PAINT,(m[1]+.03,m[2]-.075))
    # nose: three rows of little arrows in the grille, fog lamps with a bright strip, slats below
    for r,z in enumerate((.752,.727,.702)):
        for i in range(-9,10):
            x=(i+(.5 if r%2 else 0))*.047
            if abs(x)<.07 or abs(x)>.44-.035*r:continue
            y=T.fy(x,z)-.004;k=1 if x>0 else -1
            for a in(0,2.35,-2.35):
                c_,s_=math.cos(a),math.sin(a);q=[(0,-.0035),(.019,-.0025),(.019,.0025),(0,.0035)];T.bm.faces.new([T.bm.verts.new((x-k*(u*c_-v*s_),y-(.55*abs(x)**1.5)*(-k*(u*c_-v*s_))*k,z+(u*s_+v*c_)*.75)) for u,v in q]).material_index=CHROME
    f=p['fog'];y=T.fy(f[0],f[2]);T.discs((f[0],y-.006,f[2]),.046,DARK,(.45,1,0),.02);T.discs((f[0],y+.003,f[2]),.040,CHROME,(.45,1,0));T.discs((f[0]+.002,y+.008,f[2]),.032,LAMP,(.45,1,0))
    T.both([[(x,T.fy(x,z)-.004,z-.007),(x,T.fy(x,z)+.002,z),(x,T.fy(x,z)-.004,z+.007)] for x,z in((.575,.418),(.53,.415),(.49,.417),(.455,.428),(.42,.445))],LAMP)
    T.bars((.418,.378,.338),(.40,.43,.40),.012,.012)
    # tail: roof spoiler with the high brake lamp, wiper
    X=np.linspace(-.50,.50,13);T.sweep([[(x,-1.30-.05*x*x,T.tz(x,-1.30-.05*x*x)-.004),(x,-1.42+.14*x*x,1.482-.16*x*x),(x,-1.475+.22*x*x,1.455-.18*x*x),(x,-1.47+.22*x*x,1.432-.18*x*x),(x,-1.36+.15*x*x,1.400-.15*x*x)] for x in X],PAINT,True)
    T.sweep([[(x,-1.478+.2*x*x,1.436),(x,-1.480+.2*x*x,1.452)] for x in np.linspace(-.13,.13,5)],TAIL)
    y=lambda z:T.ry(.0,z);T.tube([(0,y(1.105)-.012,1.105),(-.14,T.ry(-.14,1.125)-.016,1.125),(-.33,T.ry(-.33,1.128)-.012,1.128)],.009,DARK)
    T.badge(T.fy(0,p['bdF'][2])+.004,p['bdF'][2],1,.075,.052);T.badge(T.ry(0,p['bdR'][2])-.002,p['bdR'][2],-1,.056,.042);T.text('TIAGO',0,p['bdR'][2]-.105,.040)
    for a in(((.08,1.02),(.60,.90)),((-.52,.96),(.02,1.06))):T.wiper(*a[0],*a[1])
    T.plates()
def tiagowheel():
    st=[(349,44),(394,50),(410,176),(430,260),(471,330)];wi=[(461,86),(438,164),(444,251),(480,317),(617,249)];P=[]
    star=sum((turn(px(st,(350,350)),-k*math.radians(72)) for k in range(5)),[]);P.append((star,.010,2))
    for k in range(5):
        q=px(wi);a,b=[math.degrees(math.atan2(*z[::-1])) for z in(q[-1],q[0])];P.append((turn(q+rim(a,b,.955)[1:-1],-k*math.radians(72)),.055,2))
    P.append((circ(.125,20),.004,1));return P
def hexes(T,x0,x1,z0,z1,inside,a=.021,t=.0022,depth=.004,mi=DARK):   # honeycomb: thin six-sided rings where inside(x, z) allows
    dx,dz=a*1.732,a*1.5
    for j in range(int((z1-z0)/dz)+2):
        for i in range(-int(x1/dx)-1,int(x1/dx)+2):
            x=(i+(.5 if j%2 else 0))*dx;z=z0+j*dz
            if not inside(abs(x),z):continue
            y=T.fy(x,z)-depth;sl=(T.fy(abs(x)+.01,z)-T.fy(abs(x),z))/.01*(1 if x>=0 else -1);A=np.arange(6)*math.pi/3+math.pi/6;o=[(x+a*math.cos(b),y+sl*a*math.cos(b),z+a*math.sin(b)) for b in A];n=[(x+(a-t*2)*math.cos(b),y+sl*(a-t*2)*math.cos(b)-.001,z+(a-t*2)*math.sin(b)) for b in A];q=[(p[0],p[1]-.012,p[2]) for p in n]
            T.sweep([o,n,q],mi,True,False)
def alto(T):
    p=T.p;T.flap(p['hF'][1],p['hF'][2]);T.flap(p['hR'][1],p['hR'][2]);m=p['mir'];o=p['miO'][0];T.mirror((o-.118,m[1],m[2]),.230,.128,.120,PAINT,(m[1]+.06,m[2]-.075))
    for q,k,r in((p['rep'],AMBER,.016),(p['lock'],CHROME,.010)):T.discs((T.sx(q[1],q[2])+.004,q[1],q[2]),r,k,(1,0,0),.012,12)
    g=np.array([a for L in T.J['lines'] for f in L['feats'] if f[2]=='grille' for a in f[0]]);zz=np.linspace(g[:,2].min(),g[:,2].max(),40)
    def edge(z):   # half width of the grille at a height
        c=[a[0]+(b[0]-a[0])*(z-a[2])/(b[2]-a[2]) for a,b in zip(g,g[1:]) if (a[2]-z)*(b[2]-z)<0 and max(a[0],b[0])>.1];return max(c) if c else 0
    hexes(T,0,.46,g[:,2].min()+.012,g[:,2].max(),lambda x,z:x<edge(z)-.017)
    for x in np.arange(-3,4)*.095:
        y=T.fy(x,.262);T.box((x,y-.012,.268),(.005,.02,.066),PAINT)
    # roof spoiler, antenna at the front of the roof, wipers
    X=np.linspace(-.53,.53,13);y0=-1.24;T.sweep([[(x,y0-.04*x*x,T.tz(x,y0-.04*x*x)-.004),(x,-1.355+.12*x*x,T.tz(x,-1.33)+.004),(x,-1.405+.20*x*x,T.tz(x,-1.33)-.016),(x,-1.395+.20*x*x,T.tz(x,-1.33)-.050),(x,-1.31+.15*x*x,T.tz(x,-1.33)-.060)] for x in X],PAINT,True)
    z=T.tz(0,.02);T.tube([(0,.03,z-.01),(0,.0,z+.022)],.014,DARK,8);T.tube([(0,.0,z+.02),(0,-.34,z+.24)],.0035,DARK,5)
    T.badge(T.fy(0,p['bdF'][2])+.004,p['bdF'][2],1,.060,.050);T.badge(T.ry(0,p['bdR'][2])-.002,p['bdR'][2],-1,.050,.042);T.text('ALTO',-.36,p['bdR'][2]-.045,.046);T.text('K10',.37,p['bdR'][2]-.045,.046)
    y=T.ry(0,p['lkR'][2]);T.disc((0,y-.002,p['lkR'][2]),.016,CHROME,(0,-1,.1),.012,14)
    for a in(((.08,.86),(.58,.72)),((-.50,.80),(.02,.90))):T.wiper(*a[0],*a[1])
    T.plates()
def altowheel():
    P=[]
    for k in range(6):
        g=px([(450,357),(500,322),(545,312),(636,312)]);e=px([(630,428),(570,398),(500,392)]);a,b=[math.degrees(math.atan2(*z[::-1])) for z in(g[-1],e[0])]
        P.append((turn(g+rim(a,b,.985,4)[1:-1]+e,k*math.pi/3),.010,1))
    for k in range(6):P.append((turn(px([(470,350),(505,332),(530,322),(570,328),(571,388),(535,386),(490,368)]),k*math.pi/3),.045,2))
    P.append((circ(.20,24),-.004,1));P.append((circ(.165,24),.002,1));return P
def rail(T,y0,y1,x0,x1,h=.045,w=.034,mi=DARK):   # roof rail: feet at both ends, a clear gap below
    Y=np.linspace(y0,y1,19);R=[];U=[]
    for y in Y:
        t=(y-y0)/(y1-y0);x=x0+(x1-x0)*t;k=min(1,(1-abs(2*t-1))/.16);k=k*k*(3-2*k);z=T.tz(x,y);a=z-.012+h*.55*k;b=z+.004+h*k;R.append([(x-w/2,y,a),(x+w/2,y,a-.004),(x+w*.42,y,b-.006),(x+w*.1,y,b),(x-w*.4,y,b-.004)])
    T.both(R,mi,True)
def xuv(T):
    p=T.p;T.handle(*p['hF'][1:],.20,.030,PAINT,.034,PAINT);T.handle(*p['hR'][1:],.20,.030,PAINT,.034,PAINT);m=p['mir'];x=T.sx(m[1],m[2]-.12);T.mirror((x+.155,m[1]+.01,m[2]),.215,.155,.135,GLASS,(m[1]+.05,m[2]-.10))
    rail(T,-1.18,.10,.56,.555)
    X=np.linspace(-.57,.57,19);y0=-1.33;e=lambda x:max(.0,1-(abs(x)/.57)**8);T.sweep([[(x,y0-.02*x*x,T.tz(x,y0-.02*x*x)-.006),(x,-1.43+.03*x*x,T.tz(x,-1.40)+.002*e(x)-.004),(x,y0+e(x)*(-1.63+.22*x*x-y0),T.tz(x,-1.40)-.022),(x,y0+e(x)*(-1.62+.22*x*x-y0),T.tz(x,-1.40)-.046),(x,y0+e(x)*(-1.50+.15*x*x-y0),T.tz(x,-1.40)-.070)] for x in X],PAINT,True)
    T.sweep([[(x,-1.633+.2*x*x,T.tz(x,-1.40)-.034),(x,-1.636+.2*x*x,T.tz(x,-1.40)-.048)] for x in np.linspace(-.17,.17,5)],TAIL)
    z=T.tz(0,-1.22);T.tube([(0,-1.18,z-.01),(0,-1.24,z+.03)],.018,DARK,8);T.tube([(0,-1.23,z+.025),(0,-1.37,z+.22)],.005,DARK,5)
    b=p['rgb'][2]+.03;T.tube([(0,T.ry(0,b)-.012,b),(.12,T.ry(.12,b+.035)-.018,b+.035),(.32,T.ry(.32,b+.03)-.012,b+.03)],.010,DARK)
    T.badge(T.fy(0,p['bdF'][2])+.002,p['bdF'][2],1,.070,.048);T.badge(T.ry(0,p['bdR'][2])-.002,p['bdR'][2],-1,.050,.038);T.text('XUV 3XO',0,p['bdR'][2]-.105,.046,space=1.35)
    zs=np.linspace(.0,1,5)[1:-1]*(.60-.44)+.44;T.bars(zs,(.50,.56,.60),.018,.012)
    for a in(((.10,1.00),(.62,.84)),((-.54,.92),(.04,1.04))):T.wiper(*a[0],*a[1])
    T.plates()
def xuvwheel():   # dark disc with bright blades: five pairs, each a bent stroke and the outer edge of its field
    P=[(circ(.985,48),.004,2)];b1=px([(349,36),(384,36),(481,232),(463,246)]);b2=px([(536,117),(556,118),(487,236),(437,350),(429,350),(462,240)])
    for k in range(5):
        for q,d in((px([(365,90),(300,60),(222,92),(285,180),(340,240),(452,240)]),.050),(px([(568,140),(626,240),(640,275),(490,420),(440,390),(490,245)]),.050)):P.append((turn(q,k*math.radians(72)),d,2))
    for k in range(5):
        a=k*math.radians(72);r=[(1.0*math.cos(t),1.0*math.sin(t)) for t in np.radians(np.linspace(12,49,7))]+[(.955*math.cos(t),.955*math.sin(t)) for t in np.radians(np.linspace(49,12,7))]
        for q in(b1,b2,r):P.append((turn(q,a),.0,1))
        P.append((circ(.030,8,(.20*math.cos(a+.17),.20*math.sin(a+.17))),-.003,1))
    P.append((circ(.105,20),-.002,2));return P
def bumper(T,sg,prof,n=26,gap=.012,mi=DARK):   # a bar bent round one end of the car, from the edge of the wheel opening: prof = (height, how far it stands off)
    A=np.array(T.J['arch']['F' if sg>0 else 'R']);A=A[A[:,1]>A[:,1].min()-1];c0=A[:,0].mean();A=A[(A[:,0]-c0)*sg>0];A=A[np.argsort(A[:,1])];R=[]
    for z,o in prof:
        zb=max(z,.30);y0=np.interp(zb,A[:,1],A[:,0])+sg*gap;t=np.linspace(0,1,121)*math.pi/2;c=np.array([[0,y0,zb]]*121);d=np.stack([np.cos(t),sg*np.sin(t),0*t],1);P=T.B.cast(c+d*1.35,-d,1.3,131);l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
        i=np.interp(np.linspace(0,l[-1],n),l,np.arange(121));P=np.stack([np.interp(i,np.arange(121),P[:,k]) for k in range(3)],1);N=T.B.normal(P);N[:,2]=0;N/=np.linalg.norm(N,axis=1,keepdims=True);Q=P+N*o*np.clip((np.arange(n)+.6)/2.,.3,1)[:,None]
        for _ in range(3):Q[1:-1]=(Q[:-2]+2*Q[1:-1]+Q[2:])/4
        Q[:,2]=z;Q[-1,0]=0;R.append(Q)
    R=np.array(R)
    for s in(1,-1):T.sweep([[(s*x,y,z) for x,y,z in R[:,i]] for i in range(n)],mi)
    return R
def maruti(T):
    p=T.p
    for q in('hF','hR'):   # black pull-out handles in a dark cup
        y,z=p[q][1:];T.both([[(T.sx(y+a,z+b)+o,y+a,z+b) for b,o in((-.028,.001),(-.026,.010),(.024,.012),(.028,.001))] for a in np.linspace(-.062,.062,5)],DARK,True)
    q=p['key'];T.discs((T.sx(q[1],q[2])+.003,q[1],q[2]),.011,CHROME,(1,0,0),.010,12);q=p['rep'];T.both([[(T.sx(q[1]+a,q[2]+b)+o,q[1]+a,q[2]+b) for b,o in((-.016,0),(-.010,.012),(.010,.012),(.016,0))] for a in(-.028,-.022,.022,.028)],AMBER,True)
    m=p['w1c'];y=m[1]-.055;z=m[2]+.075;x=T.sx(y,z);T.mirror((x+.105,y+.02,z+.01),.165,.105,.075,DARK,(y,z-.03),DARK,.35)
    F=bumper(T,1,[(.300,-.05),(.262,.018),(.275,.040),(.335,.046),(.345,.030),(.425,.030),(.435,.052),(.478,.054),(.500,.044),(.510,.024),(.510,-.02)]);B=bumper(T,-1,[(.285,-.05),(.245,.012),(.262,.034),(.400,.046),(.470,.050),(.500,.040),(.512,.020),(.512,-.02)])
    f=lambda x,z:T.fy(x,max(z,.32))
    T.both([[(x,f(x,z)+.034,z) for z in(.352,.385,.418)] for x in np.linspace(p['inI'][0],p['inO'][0],6)],AMBER)
    gz=(p['giT'][2]+p['giB'][2])/2;gh=p['giT'][2]-p['giB'][2];hexes(T,0,.385,gz-gh/2+.016,gz+gh/2,lambda x,z:x<.372 and gz-gh*.40<z<gz+gh*.40,.0125,.0016,.002);T.bars((gz+gh*.47,),(.385,),-.002,.010,CHROME)
    T.badge(T.fy(0,gz)+.004,gz,1,.036,.030);z=p['bdR'][2];T.disc((0,T.ry(0,z)-.004,z),.020,CHROME,(0,-1,.05),.016,14);T.text('MARUTI',-.34,z+.040,.042);T.text('800',.40,z+.050,.038)
    b=p['rgB'][2]-.02;T.tube([(.10,T.ry(.10,b-.02)-.004,b-.03),(.10,T.ry(.10,b+.03)-.022,b+.03),(-.02,T.ry(-.02,b+.075)-.020,b+.075),(-.30,T.ry(-.30,b+.08)-.012,b+.08)],.007,DARK)
    for a in(((.02,.80),(.44,.665)),((-.42,.70),(.0,.80))):T.wiper(*a[0],*a[1])
    for k,sg,Q in(('front',1,F),('back',-1,B)):T.J['plates'][k][1]=max(sg*Q[:,-1,1])
    T.plates(True)
def marutiwheel():   # pressed steel: a dished ring with small holes, raised ring round the hub, black cap
    P=[(circ(.955,40),.012,1),(circ(.86,40),.034,1),(circ(.80,36),.022,1)];P+=[(circ(.060,8,(.70*math.cos(a),.70*math.sin(a))),.05,2) for a in np.arange(8)*math.tau/8+.3]
    return P+[(circ(.60,32),.006,1),(circ(.50,28),.020,1),(circ(.27,20),.002,2)]+[(circ(.032,6,(.38*math.cos(a),.38*math.sin(a))),.012,2) for a in np.arange(4)*math.pi/2+.78]
def dmax(T):
    p=T.p
    for q in('hF','hR'):T.handle(*p[q][1:],.20,.032,CHROME,.036,PAINT)
    m=p['mir'];o=p['miO'][0];T.mirror((o-.115,m[1]-.02,m[2]+.01),.245,.185,.15,CHROME,(m[1]+.06,m[2]-.10),DARK,.6)
    q=p['rep'];T.both([[(T.sx(q[1]+a,q[2]+b)+o,q[1]+a,q[2]+b) for b,o in((-.022,0),(-.014,.012),(.014,.012),(.022,0))] for a in(-.034,-.026,.026,.034)],AMBER,True)
    rail(T,-.74,.34,.575,.60,.055,.032,CHROME)
    # side steps between the wheels: ribbed black boards with a bright edge
    Y=np.linspace(-.70,1.06,8);T.both([[(.74,y,.385),(.93,y,.375),(.955,y,.395),(.955,y,.425),(.94,y,.440),(.74,y,.452)] for y in Y],DARK,True);T.both([[(.952,y,.386),(.961,y,.392),(.961,y,.412),(.952,y,.418)] for y in Y],CHROME,True)
    for x in(.78,.82,.86,.90):T.both([[(x-.008,y,.445),(x,y,.453),(x+.008,y,.443)] for y in(-.62,.98)],DARK)
    # nose: slats, fog lamps, the maker's plate with the model name instead
    zs=[z for z in(.590,.655)];T.bars(zs,(.50,.55),.026,.013);T.bars((.835,),(.36,),.02,.010)
    f=T.J['trim']['fog'];T.discs((f[0],f[1]-.004,f[2]),.058,DARK,(.55,1,0),.03);T.discs((f[0]+.004,f[1]+.012,f[2]),.043,LAMP,(.55,1,0),.012)
    z=p['bdF'][2];T.text('D-MAX',0,z-.030,.072,'chrome',1.15,True,.024)
    # tail: chrome bar bent round the corners with a black step on top, tailgate handle
    y=T.ry(0,p['tgh'][2])-.004;z=p['tgh'][2];T.sweep([[(x,y+.02,z-.03),(x,y-.022,z-.022),(x,y-.028,z+.006),(x,y-.012,z+.026),(x,y+.02,z+.03)] for x in(-.105,-.098,0,.098,.105)],CHROME,True)
    A=np.array([(.845,-2.33),(.868,-2.42),(.872,-2.50),(.850,-2.575),(.800,-2.625),(.70,-2.650),(.58,-2.662),(.44,-2.668),(.40,-2.655),(.34,-2.640),(.2,-2.642),(0,-2.645)]);U=[(.505,-.05),(.488,-.012),(.500,.0),(.600,.004),(.672,.0),(.684,-.006)];V=[(.684,-.004),(.700,.002),(.712,-.004),(.716,-.02),(.716,-.24)]
    for s in(-1,1):
        for R,rows,mi in((A[:8],U,CHROME),(A[7:],U,DARK),(A,V,DARK)):
            T.sweep([[(s*max(0,x+o*(x>.79)*.9),yy-o*(1 if yy<-2.45 else .3),zz) for zz,o in rows] for x,yy in R],mi)
    T.box((0,-2.47,.60),(1.5,.24,.18),DARK)
    zt=.875;T.text('D-MAX',-.46,zt,.075,'chrome',1.1);T.text('V-CROSS',.47,zt+.01,.055,'chrome',1.1)
    # underneath: mud flaps, frame, axle, spare wheel
    for a,yy in((.79,T.J['FY']-.475),(.79,T.J['RY']-.50)):
        for s in(-1,1):T.box((s*a,yy,.36),(.24,.018,.27),DARK)
    for s in(-1,1):T.box((s*.42,-.55,.42),(.09,3.7,.13),DARK)
    T.disc((0,-1.98,.43),.36,DARK,(0,0,1),.2,20);T.box((0,T.J['RY'],.38),(1.3,.10,.10),DARK)
    for a in(((.06,1.36),(.60,1.20)),((-.62,1.24),(-.04,1.38))):T.wiper(*a[0],*a[1])
    P=T.J['plates'];_,_,z,w,h=P['front'];P['front'][1]=max(q[1] for q in T.B.front([(a*w*.5,z+b*h*.5) for a in(0,.4,.8,1) for b in(-1,0,1)]))+.004;P['back'][1]=2.646;T.plates(True)
def dmaxwheel():   # twelve blades that widen outwards, six nuts between every other pair
    P=[(circ(.955,48),.006,1)]
    for k in range(12):
        a=math.radians(k*30+15);i=.36 if k%2 else .50;g=lambda r,d:(r*math.cos(a+math.radians(d)),r*math.sin(a+math.radians(d)));P.append(([g(i,-3),g(.70,-6.0),g(.885,-7.4),g(.905,-3),g(.905,3),g(.885,7.4),g(.70,6.0),g(i,3),g(i-.03,0)],.055,2))
        b=math.radians(k*30);h=lambda r,d:(r*math.cos(b)-d*math.sin(b),r*math.sin(b)+d*math.cos(b));P.append(([h(.30,-.012),h(.93,-.020),h(.93,.028),h(.30,.006)],-.003,1))
    for k in range(6):P.append((circ(.055,8,(.36*math.cos(math.radians(k*60+15)),.36*math.sin(math.radians(k*60+15)))),.022,2));P.append((circ(.030,6,(.36*math.cos(math.radians(k*60+15)),.36*math.sin(math.radians(k*60+15)))),.010,1))
    return P+[(circ(.215,24),-.004,1),(circ(.15,24),.001,2)]
CARS=dict(tiago=dict(trim=tiago,wheel=tiagowheel,r=.2025,w=.175),alto=dict(trim=alto,wheel=altowheel,r=.178,w=.145),xuv=dict(trim=xuv,wheel=xuvwheel,r=.228,w=.215),maruti=dict(trim=maruti,wheel=marutiwheel,r=.168,w=.145),dmax=dict(trim=dmax,wheel=dmaxwheel,R=.382,r=.238,w=.245))
def build(M,name):
    J=carbody.load(name);B=carbody.Body(J);S=CARS[name];root=M['empty'](name)
    for L in J['lines']:
        b=L['box'];B.cut(L['d'],[tuple(f) for f in L['feats']],L['face'],None if b is None else (lambda c,b=b:all(l<=v<=h for v,(l,h) in zip(c,b))))
    for i,f in enumerate(B.F):   # everything below this height is dark plastic
        q=B.V[f].mean(0)
        if B.m[i]==PAINT and any(a<q[1]<b and q[2]<z for a,b,z in J.get('low',[])):B.m[i]=DARK
    B.floor(J['core']);B.underside(J['arch'].values(),J.get('well',.44));V,F,mi,C=B.solid(J['deep'],J.get('well',.44)-.04)
    me=bpy.data.meshes.new(name+'_body');me.from_pydata(V.tolist(),[],F)
    for n in MATS:me.materials.append(M['mat'](n))
    me.polygons.foreach_set('material_index',mi);me.shade_smooth();bad=me.validate();me.normals_split_custom_set([c for f in C for c in f]) if len(me.polygons)==len(F) else print('  !',name,'lost',len(F)-len(me.polygons),'faces');o=bpy.data.objects.new(name+'_body',me);bpy.context.scene.collection.objects.link(o);o.parent=root
    T=Trim(M,B,J,name,root);S['trim'](T);T.done();P=S['wheel']()
    for k,x,y in(('fl',-1,'FY'),('fr',1,'FY'),('rl',-1,'RY'),('rr',1,'RY')):wheel(M,f'{name}_w{k}',root,x*(J['HX'][y=='RY']-S['w']/2-.004),J[y],S.get('R',J['WR']),S['r'],S['w'],P)
    print(name,'faces',len(F),'materials',sorted(set(mi)));return root
