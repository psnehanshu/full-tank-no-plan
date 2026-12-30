"""The player's car: a Tata Indigo sedan (4150 x 1620 x 1540 mm, 2450 mm wheelbase, 14 inch wheels), built from its published size.
models.py calls build(globals()).  y is forward, x right, z up."""
import bpy,bmesh,math,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.interpolate import PchipInterpolator as PI
MATS=['paint','glass','dark','lamp','tail','chrome','plate','amber'];PAINT,GLASS,DARK,LAMP,TAIL,CHROME,PLATE,AMBER=range(8)
HL,HW,H=2.075,.81,1.54;FY,RY=1.285,-1.165;WR=.292;BELT=.955
AX={'x':(1,2),'y':(0,2),'z':(0,1)}
def cut(bm,sel,axis,pts):   # split the chosen faces along the edges of a convex outline seen along one axis
    a,b=AX[axis];n=len(pts);c=np.mean(pts,0);side=[]
    for i in range(n):
        p,q=np.array(pts[i],float),np.array(pts[(i+1)%n],float);d=q-p;no=np.array([-d[1],d[0]])/np.hypot(*d);no*=1 if no@(c-p)>0 else -1;co=Vector((0,0,0));nv=Vector((0,0,0));co[a],co[b]=p;nv[a],nv[b]=no;side.append((co,nv))
        lo,hi=np.min(pts,0)-.12,np.max(pts,0)+.12
        fs=[f for f in bm.faces if sel(f) and any(lo[0]<v.co[a]<hi[0] for v in f.verts) and any(lo[1]<v.co[b]<hi[1] for v in f.verts)] or [f for f in bm.faces if sel(f)]
        bmesh.ops.bisect_plane(bm,geom=list({e for f in fs for e in f.edges}|{v for f in fs for v in f.verts})+fs,plane_co=co,plane_no=nv,dist=1e-5)
    return side
def paint(bm,sel,axis,pts,mi,both=True):
    for m in((1,-1) if both else (1,)):
        P=[(p[0]*m,p[1]) for p in pts] if axis!='x' else pts;s=(lambda f,m=m:sel(f) and f.calc_center_median().x*m>0) if axis=='x' else sel;sd=cut(bm,s,axis,P)
        for f in bm.faces:
            if s(f):
                c=f.calc_center_median()
                if all((c-co).dot(nv)>-1e-6 for co,nv in sd):f.material_index=mi
def freeze(bm,angle):   # the clean shape, kept to shade from after it has been cut up
    me=bpy.data.meshes.new('src');bm.to_mesh(me);me.shade_smooth();me.set_sharp_from_angle(angle=math.radians(angle));return me,BVHTree.FromPolygons([v.co[:] for v in me.vertices],[p.vertices[:] for p in me.polygons])
def shade(o,src):
    from mathutils.interpolate import poly_3d_calc
    ref,tree=src;me=o.data;cn=ref.corner_normals;N=[None]*len(me.loops)
    for p in me.polygons:
        for l in p.loop_indices:
            c=me.vertices[me.loops[l].vertex_index].co;n=me.corner_normals[l].vector.copy();loc,_,i,d=tree.find_nearest(c.lerp(p.center,.03))
            if i is not None and d<.004:
                f=ref.polygons[i];w=poly_3d_calc([ref.vertices[v].co for v in f.vertices],loc);m=sum((cn[k].vector*q for k,q in zip(f.loop_indices,w)),Vector((0,0,0)))
                if m.length>.1 and m.normalized().dot(p.normal)>.55:n=m.normalized()
            N[l]=n
    me.normals_split_custom_set(N)
def line(p,q,w=.007):d=np.array(q,float)-p;n=np.array([-d[1],d[0]])/np.hypot(*d)*w/2;return [tuple(p+n),tuple(q+n),tuple(q-n),tuple(p-n)]
def build(M):
    obj,box,ball,wheel,empty,apply,mat=(M[k] for k in('obj','box','ball','wheel','empty','apply','mat'));r=empty('indigo')
    # ---- lower body: cross-sections from the back bumper to the front one
    ks=[-2.075,-2.06,-2.03,-2.012,-2.000,-1.975,-1.90,-1.55,-1.25,0,1.02,1.45,1.78,1.90,1.955,1.985,2.005,2.05,2.075]
    top=PI(ks,[.585,.625,.640,.645,.970,1.034,1.054,1.062,1.035,.97,.965,.905,.825,.780,.735,.655,.575,.545,.485]);bot=PI(ks,[.405,.375,.355,.35,.345,.34,.325,.26,.20,.20,.20,.205,.22,.24,.25,.26,.265,.29,.33]);wid=PI(ks,[.80,.875,.925,.94,.930,.945,.962,.985,.995,1,.995,.985,.955,.92,.895,.87,.865,.79,.68])
    Y=np.unique(np.r_[ks,np.linspace(-1.95,1.80,34),np.linspace(1.80,2.0,9)]);bm=bmesh.new();S=[]
    for y in Y:
        t,b,w=float(top(y)),float(bot(y)),float(wid(y))*HW;w+=.010*sum(math.exp(-((y-c)/.36)**4) for c in(FY,RY));d=t-b;k=np.clip((y-1.02)/.6,0,1)
        hs=[(w*.80,b),(w*.945,b+d*.05),(w*.985,b+d*.18),(w,b+d*.42),(w*.997,b+d*.60),(w*.978,b+d*.77),(w*(.945-.02*k),b+d*.90),(w*(.89-.03*k),b+d*.968),(w*.80,b+d*.992),(w*.45,b+d*(1.004+.008*k)),(w*.2,b+d*(1.008+.016*k))]
        S.append([bm.verts.new((x,y,z)) for x,z in hs]+[bm.verts.new((0,y,b+d*(1.010+.018*k)))]+[bm.verts.new((-x,y,z)) for x,z in hs[::-1]])
    n=len(S[0])
    for p,q in zip(S,S[1:]):
        for i in range(n):bm.faces.new((p[i],p[(i+1)%n],q[(i+1)%n],q[i]))
    bm.faces.new(S[0][::-1]);bm.faces.new(S[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    src=freeze(bm,42);body=obj('shell',bm,MATS,None,angle=42)
    for y in(FY,RY):   # wheel arches first, while the shape is still simple
        cb=bmesh.new();g=bmesh.ops.create_cone(cb,cap_ends=True,segments=36,radius1=.348,radius2=.348,depth=3)
        for v in g['verts']:v.co=Vector((v.co.z,v.co.x+y,v.co.y+WR+.012))
        c=obj('cut',cb,MATS);c.data.polygons.foreach_set('material_index',[DARK]*len(c.data.polygons));m=body.modifiers.new('c','BOOLEAN');m.operation='DIFFERENCE';m.object=c;m.solver='FLOAT';apply(body);bpy.data.objects.remove(c)
    bm=bmesh.new();bm.from_mesh(body.data);bpy.data.objects.remove(body)
    C=lambda f:f.calc_center_median()
    for f in bm.faces:
        c=C(f)
        if c.z<.255 and f.normal.z<.3:f.material_index=DARK
    nose=lambda f:C(f).y>1.60 and f.normal.y>-.2 and C(f).z>.34;back=lambda f:C(f).y<-1.70 and f.normal.y<.3 and C(f).z>.34 and f.normal.z<.75;flank=lambda f:abs(f.normal.x)>.55 and .24<C(f).z<1.0;up=lambda f:f.normal.z>.6 and C(f).z>.7
    # front: twin-barrel headlamps that sweep back over the wings, chrome-framed grille, air dam, three-cornered fog lamps
    lampf=lambda f:nose(f) and C(f).y>1.70 and C(f).z>.585
    cut(bm,nose,'x',[(1.70,.3),(1.70,1.2),(2.3,1.2),(2.3,.3)])
    paint(bm,lampf,'y',[(.355,.628),(.40,.598),(.70,.592),(.84,.640),(.84,.800),(.70,.785),(.40,.742)],DARK);paint(bm,lampf,'y',[(.370,.632),(.41,.606),(.70,.602),(.84,.650),(.84,.790),(.70,.774),(.41,.732)],LAMP);paint(bm,lampf,'y',[(.752,.615),(.84,.650),(.84,.790),(.775,.782)],AMBER)
    gr=lambda f:nose(f) and C(f).z>.585 and C(f).y>1.85
    paint(bm,gr,'y',[(-.335,.655),(-.300,.602),(.300,.602),(.335,.655),(.315,.738),(-.315,.738)],CHROME,False);paint(bm,gr,'y',[(-.316,.655),(-.288,.614),(.288,.614),(.316,.655),(.298,.724),(-.298,.724)],DARK,False)
    for z in(.638,.664,.690):paint(bm,gr,'y',[(-.30,z-.004),(.30,z-.004),(.30,z+.004),(-.30,z+.004)],CHROME,False)
    bp=lambda f:C(f).y>1.75 and C(f).z<.60 and f.normal.y>-.1
    paint(bm,bp,'y',[(-.43,.36),(.43,.36),(.47,.445),(-.47,.445)],DARK,False);paint(bm,bp,'y',[(.53,.355),(.74,.40),(.755,.475),(.56,.455)],DARK)
    # back: tall lamps in the corners with a clear reversing band, plate recess, lid seams
    cut(bm,back,'x',[(-1.80,.3),(-1.80,1.2),(-2.4,1.2),(-2.4,.3)]);tl=lambda f:C(f).y<-1.80 and f.normal.y<.45 and .64<C(f).z and f.normal.z<.7
    paint(bm,tl,'y',[(.505,.700),(.86,.700),(.86,.985),(.585,.985),(.52,.90)],DARK);paint(bm,tl,'y',[(.517,.710),(.86,.710),(.86,.975),(.592,.975),(.532,.897)],TAIL);paint(bm,tl,'y',[(.522,.768),(.655,.768),(.655,.815),(.526,.815)],LAMP);paint(bm,tl,'y',[(.665,.768),(.86,.768),(.86,.815),(.665,.815)],AMBER)
    rb=lambda f:C(f).y<-1.98 and f.normal.y<-.4;paint(bm,rb,'y',[(-.335,.700),(.335,.700),(.335,.868),(-.335,.868)],DARK,False);paint(bm,rb,'y',[(-.50,.655),(.50,.655),(.50,.664),(-.50,.664)],DARK,False)
    bb=lambda f:C(f).y<-1.90 and f.normal.y<.2 and C(f).z<.60;paint(bm,bb,'y',[(-.80,.485),(.80,.485),(.80,.530),(-.80,.530)],DARK,False);paint(bm,bb,'y',[(.56,.430),(.72,.430),(.72,.462),(.56,.462)],TAIL)
    # seams: doors, bonnet, boot lid, bumper ends
    for p,q in(((.83,.28),(.86,.62)),((.86,.62),(.83,.95)),((-.16,.26),(-.16,.96)),((-.70,.30),(-.80,.56)),((-.80,.56),(-1.02,.74)),((-1.02,.74),(-1.05,.98)),((-.70,.265),(.83,.265))):paint(bm,flank,'x',line(p,q),DARK)
    for p,q in(((.655,1.05),(.60,1.86)),((.575,-1.42),(.590,-1.99))):paint(bm,up,'z',line(p,q),DARK)
    paint(bm,up,'z',line((-.575,-1.42),(.575,-1.42)),DARK,False);paint(bm,lambda f:C(f).y>1.55 and f.normal.y>-.3 and .5<C(f).z<.62,'x',line((1.62,.585),(2.03,.585),.008),DARK);paint(bm,lambda f:C(f).y<-1.5 and flank(f),'x',line((-1.52,.630),(-2.05,.630),.008),DARK)
    paint(bm,flank,'x',[(-1.42,.80),(-1.30,.80),(-1.30,.90),(-1.42,.90)],PAINT);paint(bm,flank,'x',line((-1.44,.795),(-1.44,.905),.006),DARK);paint(bm,flank,'x',line((-1.30,.795),(-1.30,.905),.006),DARK);paint(bm,flank,'x',line((-1.44,.795),(-1.30,.795),.006),DARK);paint(bm,flank,'x',line((-1.44,.905),(-1.30,.905),.006),DARK)   # fuel flap
    tree=BVHTree.FromBMesh(bm);hit=lambda o,d:tree.ray_cast(Vector(o),Vector(d))[0];fr=lambda x,z:hit((x,4,z),(0,-1,0)).y;rr_=lambda x,z:hit((x,-4,z),(0,1,0)).y;sx=lambda y,z:hit((3,y,z),(-1,0,0)).x
    pos=dict(em=fr(0,.672),pf=fr(0,.505),bl=rr_(.0,.80),chr=rr_(0,.888),tx=rr_(.4,.925),fog=fr(.645,.42),b1=fr(.475,.672),b2=fr(.640,.688),t1=rr_(.60,.885),t2=rr_(.70,.885),mo=[sx(y,.515) for y in np.linspace(RY+.42,FY-.42,9)],dh=[sx(y,.845) for y in(-.02,-.88)],mir=sx(.78,.93))
    shade(obj('indigo_body',bm,MATS,r,angle=42),src)
    # ---- cabin: tall and upright, thick rear pillars, curved screens
    wb,rf,rr,rk=1.10,.45,-.80,-1.44;prof=PI([rk,rk+.05,rr-.08,rr+.06,-.15,rf-.10,rf+.04,wb-.05,wb],[BELT+.05,BELT+.10,H-.072,H-.036,H,H-.028,H-.075,BELT+.05,BELT+.005])
    Y=np.unique(np.r_[np.linspace(rk,rr,11),np.linspace(rr,rf,14),np.linspace(rf,wb,12)]);bm=bmesh.new();S=[]
    def bend(x,y):return y-.13*(x/.74)**2*np.clip((y-.05)/.45,0,1)+.09*(x/.74)**2*np.clip((-.55-y)/.35,0,1)
    side=lambda z:.752-.165*max(0,z-BELT)/.50-.03*max(0,z-BELT)**2
    for y in Y:
        z=float(prof(y));d=z-BELT;hs=[(.775,BELT-.05),(.757,BELT-.005)]+[(side(BELT+d*q),BELT+d*q) for q in(.35,.70,.90)]+[(side(BELT+d*.96)-.022,BELT+d*.962),(side(z)-.075,BELT+d*.988),(.30,z+.006),(.14,z+.011)]
        S.append([bm.verts.new((x,bend(x,y),q)) for x,q in hs]+[bm.verts.new((0,y,z+.013))]+[bm.verts.new((-x,bend(x,y),q)) for x,q in hs[::-1]])
    n=len(S[0])
    for p,q in zip(S,S[1:]):
        for i in range(n-1):bm.faces.new((p[i],p[i+1],q[i+1],q[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    if sum(f.normal.z for f in bm.faces)<0:bmesh.ops.reverse_faces(bm,faces=bm.faces)
    src=freeze(bm,40);sd=lambda f:abs(f.normal.x)>.60;ws=lambda f:abs(f.normal.x)<.62 and C(f).y>rf-.16;rw=lambda f:abs(f.normal.x)<.62 and C(f).y<rr+.10
    paint(bm,sd,'x',[(-1.075,.970),(.900,.970),(.300,1.448),(-.640,1.448),(-.760,1.415)],DARK)
    for P in([(.835,.992),(.265,1.432),(-.105,1.432),(-.105,.992)],[(-.205,.992),(-.205,1.432),(-.632,1.432),(-.700,1.410),(-.800,.992)],[(-.832,.992),(-.735,1.398),(-.770,1.385),(-1.040,.992)]):paint(bm,sd,'x',P,GLASS)
    paint(bm,ws,'y',[(-.700,.972),(.700,.972),(.560,1.474),(-.560,1.474)],DARK,False);paint(bm,ws,'y',[(-.678,.990),(.678,.990),(.543,1.452),(-.543,1.452)],GLASS,False)
    paint(bm,rw,'y',[(-.668,1.030),(.668,1.030),(.552,1.462),(-.552,1.462)],DARK,False);paint(bm,rw,'y',[(-.645,1.046),(.645,1.046),(.532,1.444),(-.532,1.444)],GLASS,False)
    tr=BVHTree.FromBMesh(bm);shade(obj('indigo_cabin',bm,MATS,r,angle=40),src)
    # ---- trim
    bm=bmesh.new();yr=np.linspace(RY+.42,FY-.42,9)
    def disc(x,y,z,R,mi,d=.02,sy=1):
        g=bmesh.ops.create_cone(bm,cap_ends=True,segments=20,radius1=R,radius2=R*.93,depth=d)
        for v in g['verts']:v.co=Vector((v.co.x+x,y+v.co.z*sy,v.co.y+z))
        for f in {f for v in g['verts'] for f in v.link_faces}:f.material_index=mi
    for s in(-1,1):
        for y0,y1,a,b in zip(yr,yr[1:],pos['mo'],pos['mo'][1:]):   # rubbing strip along the doors
            box(bm,(s*((a+b)/2+.006),(y0+y1)/2,.515),(.020,(y1-y0)*1.01,.062),DARK)
        for y,x in zip((-.02,-.88),pos['dh']):box(bm,(s*(x+.012),y,.845),(.026,.165,.030),DARK);box(bm,(s*(x-.002),y,.845),(.010,.19,.056),DARK)
        ball(bm,(s*(HW+.085),.72,1.015),(.098,.052,.074),PAINT);box(bm,(s*(HW+.085),.676,1.015),(.150,.012,.106),GLASS);box(bm,(s*(HW-.02),.735,.975),(.13,.045,.035),DARK)
        disc(s*.475,pos['b1']-.004,.672,.053,CHROME);disc(s*.475,pos['b1']+.003,.672,.041,LAMP);disc(s*.640,pos['b2']-.006,.688,.062,CHROME);disc(s*.640,pos['b2']+.001,.688,.049,LAMP)
        disc(s*.645,pos['fog']+.002,.418,.036,CHROME);disc(s*.645,pos['fog']+.008,.418,.029,LAMP)
        for x,k in((.605,'t1'),(.705,'t2')):disc(s*x,pos[k]-.004,.892,.040,CHROME,.016,-1);disc(s*x,pos[k]-.009,.892,.034,TAIL,.016,-1)
        q=tr.ray_cast(Vector((s*.30,3,1.02)),Vector((0,-1,0)))[0]
        if q:box(bm,(s*.30-.16,q.y+.012,1.012),(.52,.014,.014),DARK)
    box(bm,(0,pos['chr']-.008,.888),(.70,.022,.030),CHROME);box(bm,(0,pos['bl']-.004,.785),(.52,.012,.135),PLATE);box(bm,(0,pos['pf']+.010,.505),(.50,.014,.125),PLATE)
    box(bm,(0,-.66,H-.005),(.012,.30,.012),DARK,.10);box(bm,(.44,-2.00,.315),(.055,.14,.045),CHROME)
    q=tr.ray_cast(Vector((0,-3,1.425)),Vector((0,1,0)))[0];box(bm,(0,(q.y if q else -.9)-.004,1.425),(.30,.02,.022),TAIL)
    for y,z,sy in((pos['em'],.672,1),(rr_(0,.930),.930,-1)):   # plain oval badge
        for (a,b,d),mi in(((.062,.040,.010),CHROME),((.050,.030,.014),DARK)):ball(bm,(0,y+sy*.004,z),(a,d,b),mi)
    obj('indigo_trim',bm,MATS,r,bevel=.004)
    cu=bpy.data.curves.new('t','FONT');cu.body='INDIGO';cu.size=.062;cu.extrude=.003;cu.align_x='CENTER';cu.space_character=1.12;cu.resolution_u=2;t=bpy.data.objects.new('t',cu);bpy.context.scene.collection.objects.link(t);bpy.context.view_layer.update()
    me=bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(t);b2=bmesh.new();b2.from_mesh(me);bpy.data.meshes.remove(me)
    for v in b2.verts:v.co=Vector((v.co.x+.385,rr_(v.co.x+.385,.925)-.004-v.co.z,v.co.y+.905))
    obj('indigo_name',b2,['chrome'],r,bevel=None)
    for k,x,y in(('fl',-1,FY),('fr',1,FY),('rl',-1,RY),('rr',1,RY)):wheel(f'indigo_w{k}',r,x*.695,y,WR,.180,True)
    print('indigo plates y front',round(pos['pf']+.018,3),'back',round(pos['bl']-.011,3))
