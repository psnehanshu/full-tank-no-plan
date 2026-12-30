"""Vehicles, trees and lamp, modelled in Blender. usage: python models.py <out dir>.  Vehicles face +Y (= -Z in Godot)."""
import bpy,bmesh,math,random,sys,numpy as np
from mathutils import Vector
from scipy.interpolate import PchipInterpolator as PI
OUT=sys.argv[1];bpy.ops.wm.read_factory_settings(use_empty=True);random.seed(4)
SC=bpy.context.scene.collection
def mat(n):return bpy.data.materials.get(n) or bpy.data.materials.new(n)
def obj(name,bm,cols,parent=None,loc=(0,0,0),angle=38,bevel=0):
    me=bpy.data.meshes.new(name);bmesh.ops.recalc_face_normals(bm,faces=bm.faces) if bevel is not None else None
    bm.to_mesh(me);bm.free()
    for c in cols:me.materials.append(mat(c))
    o=bpy.data.objects.new(name,me);SC.objects.link(o);o.parent=parent;o.location=loc
    if bevel:
        m=o.modifiers.new('b','BEVEL');m.width=bevel;m.segments=2;m.limit_method='ANGLE';m.angle_limit=.6;apply(o)
    me=o.data;me.shade_smooth();me.set_sharp_from_angle(angle=math.radians(angle));return o
def apply(o):
    d=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(o.evaluated_get(d));n=o.data.name;old=o.data;o.modifiers.clear();o.data=me;bpy.data.meshes.remove(old);me.name=n
def empty(n):o=bpy.data.objects.new(n,None);SC.objects.link(o);return o
def loft(bm,secs,mi=0):
    R=[[bm.verts.new(v) for v in((-a,y,z0),(a,y,z0),(b,y,z1),(-b,y,z1))] for y,a,b,z0,z1 in secs];fs=[]
    for p,q in zip(R,R[1:]):
        for i in range(4):fs.append(bm.faces.new((p[i],p[(i+1)%4],q[(i+1)%4],q[i])))
    fs+=[bm.faces.new(R[0][::-1]),bm.faces.new(R[-1])]
    for f in fs:f.material_index=mi
def box(bm,c,s,mi=0,rx=0):
    r=bmesh.ops.create_cube(bm,size=1)
    for v in r['verts']:
        x,y,z=v.co.x*s[0],v.co.y*s[1],v.co.z*s[2];v.co=Vector((x+c[0],y*math.cos(rx)-z*math.sin(rx)+c[1],y*math.sin(rx)+z*math.cos(rx)+c[2]))
    for f in {f for v in r['verts'] for f in v.link_faces}:f.material_index=mi
def ball(bm,c,s,mi):
    g=bmesh.ops.create_uvsphere(bm,u_segments=12,v_segments=8,radius=1)
    for v in g['verts']:v.co=Vector((v.co.x*s[0]+c[0],v.co.y*s[1]+c[1],v.co.z*s[2]+c[2]))
    for f in {f for v in g['verts'] for f in v.link_faces}:f.material_index=mi
def ring(bm,prof,mi,seg=24):   # revolve (x, r) profile round the axle
    R=[[bm.verts.new((x,r*math.cos(a*math.tau/seg),r*math.sin(a*math.tau/seg))) for a in range(seg)] for x,r in prof]
    for p,q in zip(R,R[1:]):
        for a in range(seg):bm.faces.new((p[a],p[(a+1)%seg],q[(a+1)%seg],q[a])).material_index=mi
def wheel(name,par,x,y,r,w,car=False):
    s=1 if x>0 else -1;bm=bmesh.new();h=w/2;k=.68 if car else .58
    ring(bm,[(-h*.7,r*k),(-h,r*.80),(-h*.86,r*.97),(-h*.4,r),(h*.4,r),(h*.86,r*.97),(h,r*.80),(h*.7,r*k)],0)
    ring(bm,[(s*h*.72,r*k),(s*h*.66,r*k*.90),(s*h*.1,r*k*.84),(s*h*.05,.01)],2 if car else 1)
    if car:
        for i in range(5):
            for da in(-.13,.13):
                a=i*math.tau/5+da;c=Vector((s*h*.55,math.cos(a)*r*.33,math.sin(a)*r*.33));g=bmesh.ops.create_cube(bm,size=1)
                for v in g['verts']:q=Vector((v.co.x*.022,v.co.y*r*.60,v.co.z*.030));v.co=c+Vector((q.x,q.y*math.cos(a)-q.z*math.sin(a),q.y*math.sin(a)+q.z*math.cos(a)))
                for f in {f for v in g['verts'] for f in v.link_faces}:f.material_index=1
    ring(bm,[(s*h*.68,.01),(s*h*.68,r*.15),(s*h*.3,r*.17)],1);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);obj(name,bm,['tyre','rim','dark'],par,(x,y,r))
MA=['paint','glass','dark','lamp','tail','chrome','plate']
def car(name,L,hw,H,boot):
    r=empty(name);h=L/2;fy,ry=h-.80,-h+.76;R=.315
    ks=[-h,-h+.04,-h+.16,-h+.5,0,h-1.1,h-.45,h-.14,h-.03,h]
    top=PI(ks,[.70,.84,.92,.97,.93,.90,.78,.66,.56,.46] if not boot else [.70,.88,.97,1.0,.93,.90,.78,.66,.56,.46]);bot=PI(ks,[.40,.30,.22,.19,.18,.18,.19,.22,.27,.34]);wid=PI(ks,[.74,.84,.93,.985,1,.99,.965,.88,.76,.60])
    Y=np.r_[np.linspace(-h,-h+.2,6),np.linspace(-h+.28,h-.5,26),np.linspace(h-.42,h,10)];bm=bmesh.new();S=[]
    for y in Y:
        t,b,w=float(top(y)),float(bot(y)),float(wid(y))*hw;d=t-b
        hs=[(w*.80,b),(w*.95,b+d*.07),(w*.985,b+d*.2),(w,b+d*.42),(w*.992,b+d*.60),(w*.965,b+d*.76),(w*.925,b+d*.90),(w*.84,b+d*.985),(w*.58,b+d*1.02),(w*.28,b+d*1.035)]
        S.append([bm.verts.new((x,y,z)) for x,z in hs]+[bm.verts.new((0,y,b+d*1.04))]+[bm.verts.new((-x,y,z)) for x,z in hs[::-1]])
    n=len(S[0])
    for p,q in zip(S,S[1:]):
        for i in range(n):
            f=bm.faces.new((p[i],p[(i+1)%n],q[(i+1)%n],q[i]));c=f.calc_center_median();y,z,x=c.y,c.z,abs(c.x)
            f.material_index=3 if y>h-.40 and .52<z<.70 and x>hw*.50 else 4 if y<-h+.20 and .66<z<.90 and x>hw*.66 else 2 if z<.27 or(y>h-.09 and z<.44 and x<hw*.6) or(y<-h+.1 and z<.36) else 0
    bm.faces.new(S[0][::-1]).material_index=0;bm.faces.new(S[-1]).material_index=2
    body=obj(name+'_body',bm,MA,r,angle=50)
    for y in(fy,ry):
        cb=bmesh.new();g=bmesh.ops.create_cone(cb,cap_ends=True,segments=28,radius1=.375,radius2=.375,depth=3)
        for v in g['verts']:v.co=Vector((v.co.z,v.co.x+y,v.co.y+R+.01))
        c=obj('cut',cb,['dark']);m=body.modifiers.new('c','BOOLEAN');m.operation='DIFFERENCE';m.object=c;m.solver='EXACT';apply(body);bpy.data.objects.remove(c)
    # cabin: windscreen, roof and rear glass share one lofted shell
    wb,rf=h-1.02,h-1.78;rr,rb=(-h+1.30,-h+.72) if boot else (-h+.62,-h+.13);zs=.90
    prof=PI([rb,rb+.06,rr,(rr+rf)/2,rf,wb-.05,wb],[zs+.03,zs+.12,H-.05,H,H-.035,zs+.06,zs+.0]);Y=np.r_[np.linspace(rb,rr,9),np.linspace(rr,rf,13)[1:],np.linspace(rf,wb,11)[1:]];bm=bmesh.new();S=[]
    pil=[(rr+rf)/2-.12+.0,rf-.1]
    for y in Y:
        z=float(prof(y));d=z-zs;hs=[(hw*.93,zs-.05),(hw*.905,zs+.02),(hw*(.905-.15*min(1,d/.55)*.86),zs+d*.86),(hw*(.905-.15*min(1,d/.55)-.035),zs+d*.965),(hw*.62,z),(hw*.3,z+.012)]
        S.append([bm.verts.new((x,y,q)) for x,q in hs]+[bm.verts.new((0,y,z+.016))]+[bm.verts.new((-x,y,q)) for x,q in hs[::-1]])
    n=len(S[0])
    for p,q in zip(S,S[1:]):
        for i in range(n-1):
            f=bm.faces.new((p[i],p[i+1],q[i+1],q[i]));c=f.calc_center_median();y=c.y;side=i in(1,n-3);tp=3<=i<=n-5
            slope=y>rf+.03 or y<rr-.03
            f.material_index=1 if (side and rr-.22<y<rf+.38 and abs(y-(rr+rf)/2+.05)>.055) or(tp and slope and rb+.05<y<wb-.03) else 2 if i in(0,n-2) or(side and abs(y-(rr+rf)/2+.05)<=.055) else 0
    obj(name+'_cabin',bm,MA,r,angle=55);bm=bmesh.new();sd=[-1,1]
    for s in sd:
        ball(bm,(s*(hw+.07),wb-.42,.98),(.10,.055,.075),0);box(bm,(s*(hw-.01),wb-.42,.94),(.1,.03,.03),2)
        for y in((rr+rf)/2+.22,(rr+rf)/2-.62):box(bm,(s*hw*.985,y,.80),(.03,.15,.025),5)
        for y in((rr+rf)/2-.06,wb-.28):box(bm,(s*hw*.988,y,.60),(.012,.008,.52),2)
        box(bm,(s*hw*.55,h-.10,.36),(.16,.05,.07),3)
    box(bm,(0,h-.005,.50),(hw*.9,.03,.045),5);box(bm,(0,h-.0,.40),(hw*1.05,.03,.12),2);box(bm,(0,-h-.012,.70),(.50,.012,.115),6);box(bm,(0,h+.018,.40),(.46,.012,.10),6)
    box(bm,(0,-h+.03,.92 if not boot else .96),(hw*.9,.03,.025),5);box(bm,(.42,-h+.03,.33),(.09,.10,.05),5);box(bm,(0,wb-.02,zs+.035),(hw*1.4,.05,.015),2)
    obj(name+'_trim',bm,MA,r,bevel=.006)
    for n,x,y in(('fl',-1,fy),('fr',1,fy),('rl',-1,ry),('rr',1,ry)):wheel(f'{name}_w{n}',r,x*(hw-.115),y,R,.205,True)
car('hatch',3.85,.86,1.50,False);car('sedan',4.35,.88,1.46,True)
def lights(bm,w,yf,yr,z,mi):
    for s in(-1,1):box(bm,(s*w,yf,z),(.30,.05,.20),mi);box(bm,(s*w,yr,z+.08),(.22,.05,.24),mi+1)
r=empty('auto');bm=bmesh.new()
loft(bm,[(1.34,.12,.10,.46,.90),(1.2,.34,.28,.38,1.0),(.95,.52,.49,.3,1.06),(.55,.65,.61,.28,.64),(-1.2,.67,.65,.28,.68),(-1.32,.6,.58,.34,.66)],0)
loft(bm,[(-.45,.67,.65,.6,1.0),(-1.29,.65,.61,.6,1.2)],0);loft(bm,[(.98,.48,.42,1.05,1.1),(.72,.52,.5,1.05,1.66)],1)
loft(bm,[(.92,.46,.38,1.62,1.68),(.7,.58,.48,1.63,1.78),(.2,.67,.52,1.64,1.86),(-1.0,.67,.52,1.64,1.84),(-1.28,.66,.5,1.62,1.74)],2);loft(bm,[(-1.0,.65,.63,1.1,1.66),(-1.29,.65,.63,1.1,1.66)],2)
for s in(-1,1):box(bm,(s*.61,.6,1.1),(.045,.045,1.1),5);box(bm,(s*.6,-.35,1.3),(.04,.04,.7),5);box(bm,(s*.5,-1.33,.55),(.14,.04,.12),4)
box(bm,(0,-.75,.82),(1.1,.5,.14),5);box(bm,(0,-.98,1.05),(1.1,.1,.5),5);box(bm,(0,1.33,.80),(.19,.06,.19),3)
obj('auto_body',bm,['autogreen','glass','autotop','lamp','tail','dark'],r,bevel=.02);wheel('auto_wf',r,.001,1.08,.22,.11);wheel('auto_wl',r,-.6,-.85,.22,.11);wheel('auto_wr',r,.6,-.85,.22,.11)
r=empty('truck');bm=bmesh.new()
loft(bm,[(4.12,1.12,1.1,.6,1.5),(4.02,1.2,1.17,.55,2.75),(2.3,1.2,1.16,.55,2.85)],0);loft(bm,[(4.17,1.0,.95,1.62,2.42),(3.9,1.06,1.0,1.62,2.5)],1)
for s in(-1,1):
    box(bm,(s*1.19,3.3,2.1),(.05,.9,.7),1);box(bm,(s*1.42,3.85,2.1),(.1,.08,.5),2);box(bm,(s*1.2,-1.0,2.1),(.08,6.4,1.5),6)
    for i in range(9):box(bm,(s*1.25,2.1-i*.78,2.1),(.07,.08,1.55),0)
    for z in(1.5,2.05,2.6):box(bm,(s*1.245,-1.0,z),(.045,6.4,.06),0)
    box(bm,(s*.9,-1.2,.75),(.5,1.3,.45),2)
box(bm,(0,3.55,3.0),(2.25,1.0,.35),6);box(bm,(0,-1.0,1.0),(1.0,6.6,.3),2);box(bm,(0,-1.0,1.3),(2.45,6.4,.2),6)
box(bm,(0,2.2,2.2),(2.45,.08,1.7),6);box(bm,(0,-4.2,2.1),(2.45,.08,1.5),0);loft(bm,[(2.1,1.12,.7,2.5,2.9),(0,1.12,.8,2.5,3.1),(-2,1.12,.75,2.5,2.95),(-4.1,1.12,.8,2.5,3.0)],7)
box(bm,(0,4.15,.75),(2.35,.14,.35),5);box(bm,(0,4.14,1.25),(1.3,.05,.45),2);box(bm,(0,-4.25,.95),(.5,.02,.12),8);lights(bm,.85,4.15,-4.24,1.12,3)
obj('truck_body',bm,['paint','glass','dark','lamp','tail','chrome','truckwood','tarp','plate'],r,bevel=.025)
for i,(x,y) in enumerate([(-1,3.1),(1,3.1),(-1,-2.2),(1,-2.2),(-1,-3.35),(1,-3.35)]):wheel(f'truck_w{i}',r,x*1.02,y,.5,.34)
r=empty('bus');bm=bmesh.new();loft(bm,[(5.12,1.10,1.02,.5,2.8),(5.0,1.21,1.16,.4,3.05),(-5.0,1.22,1.17,.4,3.05),(-5.1,1.16,1.1,.45,2.92)],0)
box(bm,(0,5.09,1.95),(2.06,.09,1.2),1);box(bm,(0,-5.08,2.2),(1.9,.08,.8),1)
for s in(-1,1):
    box(bm,(s*1.195,-.1,2.15),(.05,9.5,.86),1)
    for i in range(9):box(bm,(s*1.21,4.6-i*1.15,2.15),(.04,.09,.9),2)
    box(bm,(s*1.215,0,1.2),(.03,9.8,.28),6);box(bm,(s*1.4,4.95,2.3),(.1,.08,.45),2)
box(bm,(0,5.12,2.78),(1.5,.06,.22),3);box(bm,(0,5.12,.6),(2.3,.12,.3),2);box(bm,(0,-5.12,.62),(2.3,.1,.26),2);box(bm,(0,-5.13,1.0),(.5,.02,.12),7);box(bm,(0,0,3.14),(1.6,7,.16),0);lights(bm,.85,5.13,-5.11,.98,3)
obj('bus_body',bm,['paint','glass','dark','lamp','tail','chrome','stripe','plate'],r,bevel=.03)
for i,(x,y) in enumerate([(-1,3.3),(1,3.3),(-1,-3.0),(1,-3.0)]):wheel(f'bus_w{i}',r,x*1.06,y,.5,.32)
# ---- vegetation: cards with UVs, outward normals and baked depth shading in vertex colour
def veg(name,V,F,U,N,C,M,mats):
    me=bpy.data.meshes.new(name);me.from_pydata(V,[],F)
    for m in mats:me.materials.append(mat(m))
    me.polygons.foreach_set('material_index',M);uv=me.uv_layers.new(name='UVMap');ca=me.color_attributes.new('Col','BYTE_COLOR','POINT')
    for l in me.loops:uv.data[l.index].uv=U[l.vertex_index]
    for i,c in enumerate(C):ca.data[i].color_srgb=(c,c,c,1)
    me.shade_smooth();me.normals_split_custom_set_from_vertices([Vector(n).normalized() for n in N]);o=bpy.data.objects.new(name,me);SC.objects.link(o)
class G:
    def __init__(s):s.V=[];s.F=[];s.U=[];s.N=[];s.C=[];s.M=[]
    def quad(s,P,uv,N,C,m):n=len(s.V);s.V+=P;s.U+=uv;s.N+=N;s.C+=C;s.F.append((n,n+1,n+2,n+3));s.M.append(m)
    def tube(s,p,r0,r1,m,seg=7):
        L=0
        for i in range(len(p)-1):
            a,b=Vector(p[i]),Vector(p[i+1]);ra,rb=(r0+(r1-r0)*k/(len(p)-1) for k in(i,i+1));l=(b-a).length
            for k in range(seg):
                d=[Vector((math.cos(q*math.tau/seg),math.sin(q*math.tau/seg),0)) for q in(k,k+1)]
                s.quad([tuple(a+d[0]*ra),tuple(a+d[1]*ra),tuple(b+d[1]*rb),tuple(b+d[0]*rb)],[(k/seg*2,L),((k+1)/seg*2,L),((k+1)/seg*2,L+l/1.2),(k/seg*2,L+l/1.2)],[d[0],d[1],d[1],d[0]],[.9]*4,m)
            L+=l/1.2
    def card(s,c,size,ctr,rad,m):
        nn=Vector([random.gauss(0,1) for _ in range(3)]).normalized();t=nn.orthogonal().normalized();b=nn.cross(t);P=[];N=[];C=[]
        for x,y in((-1,-1),(1,-1),(1,1),(-1,1)):
            p=Vector(c)+t*x*size/2+b*y*size/2;q=Vector(((p.x-ctr[0])/rad[0],(p.y-ctr[1])/rad[1],(p.z-ctr[2])/rad[2]));P.append(tuple(p));N.append(Vector((q.x,q.y,q.z+.25)));C.append(min(1,max(.28,.28+.62*q.length+.2*q.z)))
        s.quad(P,[(0,0),(1,0),(1,1),(0,1)],N,C,m)
def tree(name,n,size):
    random.seed(9);g=G();g.tube([(0,0,-.3),(.05,0,1.2),(.15,.1,2.6),(.1,.15,4.2)],.24,.11,1)
    for a in range(4):q=a*1.7;g.tube([(.12,.1,2.3+a*.35),(math.cos(q)*1.0,math.sin(q)*1.0,3.6+a*.3),(math.cos(q)*1.7,math.sin(q)*1.7,4.6+a*.3)],.09,.03,1,5)
    B=[((0,0,5.6),(2.3,2.2,1.9)),((1.5,.6,4.7),(1.5,1.5,1.2)),((-1.3,-.9,5.0),(1.6,1.5,1.3)),((.3,-1.4,6.3),(1.4,1.4,1.1))]
    for i in range(n):
        c,rd=B[i%4] if i%7 else B[0];d=Vector([random.gauss(0,1) for _ in range(3)]).normalized()*random.uniform(.55,1.0)
        g.card((c[0]+d.x*rd[0],c[1]+d.y*rd[1],c[2]+d.z*rd[2]),size*random.uniform(.8,1.25),(0,0,5.0),(3.0,2.9,2.6),0)
    veg(name,g.V,g.F,g.U,g.N,g.C,g.M,['leaf','bark'])
tree('tree0',74,1.75);tree('tree0far',15,3.5)
def fronds(g,top,n,L,w,droop,m,seg):
    for i in range(n):
        a=i*2.4+random.uniform(-.2,.2);up=random.uniform(.1,.95);pr=None;dx,dy=math.cos(a),math.sin(a)
        for k in range(seg+1):
            t=k/seg;rad=L*t*(1-.12*t);z=top[2]+L*(up*t-droop*t*t);c=Vector((top[0]+dx*rad,top[1]+dy*rad,z));o=Vector((-dy*w,dx*w,-w*.35));q=(c+o,c+Vector((0,0,w*.12)),c-Vector((-dy*w,dx*w,w*.35)))
            if pr:
                for s in(0,1):
                    vv=((k-1)/seg,k/seg);N=[Vector((dx*.4-dy*sg*.5,dy*.4+dx*sg*.5,.9)) for sg in((1,0,0,1) if s==0 else (0,-1,-1,0))]
                    g.quad([tuple(pr[s]),tuple(pr[s+1]),tuple(q[s+1]),tuple(q[s])],[(s*.5,vv[0]),(s*.5+.5,vv[0]),(s*.5+.5,vv[1]),(s*.5,vv[1])],N,[.6+.4*vv[0]]*2+[.6+.4*vv[1]]*2,m)
            pr=q
random.seed(3)
for nm,n,sg in(('tree1',17,5),('tree1far',9,3)):
    g=G();g.tube([(0,0,-.3),(.12,0,2),(.35,.05,4.5),(.75,.1,7),(1.0,.1,8.6)],.19,.10,1);fronds(g,(1.0,.1,8.5),n,3.4,.50,.95,0,sg);veg(nm,g.V,g.F,g.U,g.N,g.C,g.M,['palm','bark'])
for nm,n,sg in(('tree2',9,5),('tree2far',6,3)):
    g=G();g.tube([(0,0,-.2),(0,0,1.0),(.03,0,1.9)],.15,.09,1);fronds(g,(0,0,1.8),n,2.3,.36,.8,0,sg);veg(nm,g.V,g.F,g.U,g.N,g.C,g.M,['banana','bananastem'])
g=G()
for i in range(3):
    a=i*math.pi/3+.2;c,s=math.cos(a)*.55,math.sin(a)*.55;g.quad([(-c,-s,-.04),(c,s,-.04),(c*1.05,s*1.05,.52),(-c*1.05,-s*1.05,.52)],[(0,0),(1,0),(1,1),(0,1)],[Vector((0,0,1))]*4,[.55,.55,1,1],0)
veg('tuft',g.V,g.F,g.U,g.N,g.C,g.M,['tuft'])
bm=bmesh.new()
for x,r in((0,1),):
    g=bmesh.ops.create_cone(bm,cap_ends=True,segments=10,radius1=.11,radius2=.055,depth=9.2)
    for v in g['verts']:v.co.z+=4.5
for s in(-1,1):box(bm,(s*1.0,0,9.15),(2.0,.05,.05),0);box(bm,(s*2.05,0,9.12),(.62,.2,.08),0);box(bm,(s*2.05,0,9.07),(.5,.14,.02),1)
box(bm,(0,0,.3),(.4,.4,.6),2);obj('lamp',bm,['pole','lamp','concrete2'],bevel=.01)
bpy.ops.export_scene.gltf(filepath=OUT+'/models.glb',export_format='GLB',export_yup=True,export_vertex_color='ACTIVE')
print('models ok',{o.name:len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH' and '_w' not in o.name})
