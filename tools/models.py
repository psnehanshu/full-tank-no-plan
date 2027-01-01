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
import indigo,cars;indigo.build(globals());[cars.build(globals(),n) for n in cars.CARS];import meteor;meteor.build(globals())   # the vehicles the player can choose
def lights(bm,w,yf,yr,z,mi):
    for s in(-1,1):box(bm,(s*w,yf,z),(.30,.05,.20),mi);box(bm,(s*w,yr,z+.08),(.22,.05,.24),mi+1)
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
# ---- small vehicles seen all over this road
def tube(bm,a,b,r,mi,seg=8):
    a,b=Vector(a),Vector(b);d=b-a;g=bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r,depth=d.length);q=d.to_track_quat('Z','Y')
    for v in g['verts']:v.co=q@v.co+(a+b)/2
    for f in {f for v in g['verts'] for f in v.link_faces}:f.material_index=mi
from mathutils import Matrix
import twowheel;twowheel.build(globals())
import threewheel;threewheel.build(globals())
import citybus;citybus.build(globals())
r=empty('van');bm=bmesh.new()   # tall passenger van
loft(bm,[(2.55,.62,.60,.40,.62),(2.50,.82,.80,.32,1.02),(2.05,.86,.80,.28,1.16),(1.5,.88,.74,.28,2.02),(1.2,.88,.76,.28,2.12),(-2.35,.88,.76,.28,2.12),(-2.5,.84,.72,.34,1.98)],0)
loft(bm,[(2.035,.74,.70,1.12,1.232),(1.51,.72,.64,1.5,2.045)],1);box(bm,(0,-2.46,1.55),(1.25,.05,.60),1)
for s in(-1,1):
    for y0,y1 in((1.42,.62),(.52,-.70),(-.80,-2.25)):box(bm,(s*.835,(y0+y1)/2,1.52),(.05,y0-y1,.56),1,0)
    box(bm,(s*.875,0,.86),(.02,4.7,.10),6);box(bm,(s*1.0,1.62,1.35),(.13,.07,.20),2)
lights(bm,.62,2.51,-2.50,.78,3);box(bm,(0,2.55,.45),(1.55,.10,.18),2);box(bm,(0,-2.52,.46),(1.6,.08,.16),2);box(bm,(0,-2.51,.70),(.46,.02,.11),7);box(bm,(0,2.61,.47),(.46,.02,.10),7);box(bm,(0,-.4,2.16),(1.2,2.8,.05),2)
obj('van_body',bm,['paint','glass','dark','lamp','tail','chrome','yellow','plate'],r,bevel=.03)
for i,(x,y) in enumerate([(-1,1.65),(1,1.65),(-1,-1.55),(1,-1.55)]):wheel(f'van_w{i}',r,x*.76,y,.32,.20)
r=empty('amb');bm=bmesh.new()   # ambulance: the tall van with frosted rear windows, red band and a light bar
loft(bm,[(2.62,.66,.64,.40,.66),(2.57,.88,.86,.32,1.08),(2.10,.93,.88,.28,1.24),(1.52,.95,.82,.28,2.16),(1.2,.95,.84,.28,2.30),(-2.5,.95,.84,.28,2.32),(-2.62,.91,.80,.34,2.16)],0)
loft(bm,[(2.085,.80,.76,1.20,1.312),(1.53,.78,.70,1.6,2.185)],1);box(bm,(0,-2.60,1.62),(1.25,.05,.55),7)
for s in(-1,1):
    box(bm,(s*.905,1.02,1.62),(.05,.80,.58),1,0);box(bm,(s*.905,-.35,1.72),(.05,1.45,.40),7,0);box(bm,(s*.905,-1.75,1.72),(.05,1.05,.40),7,0);box(bm,(s*.948,-.1,1.14),(.02,4.7,.17),6);box(bm,(s*1.07,1.66,1.45),(.13,.07,.22),2)
    for y in(.55,-1.15):box(bm,(s*.945,y,1.2),(.012,.02,1.7),2)
lights(bm,.66,2.58,-2.62,.82,3);box(bm,(0,2.62,.45),(1.65,.10,.18),2);box(bm,(0,-2.64,.46),(1.7,.08,.16),2);box(bm,(0,-2.63,.72),(.46,.02,.11),8);box(bm,(0,2.68,.47),(.46,.02,.10),8);box(bm,(0,-2.625,1.14),(1.70,.02,.17),6)
box(bm,(0,1.02,2.345),(1.50,.30,.07),2);box(bm,(-.40,1.02,2.44),(.62,.26,.13),9);box(bm,(.40,1.02,2.44),(.62,.26,.13),10);box(bm,(0,1.02,2.44),(.16,.26,.13),7)
for s,m_ in((-1,9),(1,10)):box(bm,(s*.62,-2.60,2.20),(.24,.06,.09),m_)
obj('amb_body',bm,['paint','glass','dark','lamp','tail','chrome','ambred','frost','plate','sirenr','sirenb'],r,bevel=.03)
def word(text,size,place,back=False):
    cu=bpy.data.curves.new('t','FONT');cu.body=text;cu.size=size;cu.extrude=.003;cu.offset=.012*size/.3;cu.align_x='CENTER';cu.resolution_u=2;t=bpy.data.objects.new('t',cu);SC.objects.link(t);bpy.context.view_layer.update();me=bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(t);b=bmesh.new();b.from_mesh(me);bpy.data.meshes.remove(me)
    for v in b.verts:v.co=Vector(place(*v.co))
    if back:bmesh.ops.reverse_faces(b,faces=b.faces)
    return b
# the word on the nose is written the wrong way round, to be read in the mirror of the car in front
for i,(sz,pl) in enumerate(((.235,lambda x,y,z:(x,2.585-y*.10+z,.955+y)),(.32,lambda x,y,z:(-.958-z,-.72-x,.70+y)),(.32,lambda x,y,z:(.958+z,-.72+x,.70+y)),(.215,lambda x,y,z:(x,-2.632-z,1.945+y)))):obj(f'amb_text{i}',word('AMBULANCE',sz,pl,i==0),['ambred'],r,bevel=None)
for i,(x,y) in enumerate([(-1,1.72),(1,1.72),(-1,-1.65),(1,-1.65)]):wheel(f'amb_w{i}',r,x*.82,y,.35,.21)
def cab(bm,y,w=1.2,h=2.8):
    loft(bm,[(y+.95,w*.93,w*.92,.55,1.5),(y+.86,w,w*.97,.5,h-.1),(y-.75,w,w*.96,.5,h)],0);loft(bm,[(y+1.0,w*.84,w*.80,1.62,h-.42),(y+.75,w*.88,w*.84,1.62,h-.34)],1)
    for s in(-1,1):box(bm,(s*(w-.01),y+.15,2.05),(.05,.85,.68),1);box(bm,(s*(w+.2),y+.72,2.1),(.1,.08,.5),2)
    box(bm,(0,y+.98,.72),(w*1.95,.14,.34),5);box(bm,(0,y+.98,1.22),(1.25,.05,.42),2)
for nm in('tanker','container'):
    r=empty(nm);bm=bmesh.new();cab(bm,3.3);box(bm,(0,-.9,.98),(.95,6.8,.3),2);lights(bm,.85,4.29,-4.34,1.10,3)
    if nm=='tanker':
        c=bmesh.ops.create_cone(bm,cap_ends=False,segments=22,radius1=1.12,radius2=1.12,depth=5.6)
        for v in c['verts']:v.co=Vector((v.co.x,v.co.z-1.0,v.co.y+2.28))
        for f in {f for v in c['verts'] for f in v.link_faces}:f.material_index=6
        for s in(-1,1):
            ball(bm,(0,-1.0+s*2.8,2.28),(1.12,.42,1.12),6);box(bm,(s*.55,-1,1.2),(.12,5.4,.3),2)
        for y in(-2.9,-1,.9):
            c=bmesh.ops.create_cone(bm,cap_ends=False,segments=22,radius1=1.14,radius2=1.14,depth=.10)
            for v in c['verts']:v.co=Vector((v.co.x,v.co.z+y,v.co.y+2.28))
            for f in {f for v in c['verts'] for f in v.link_faces}:f.material_index=7
        box(bm,(0,-1,3.45),(.55,4.4,.10),2)
    else:
        box(bm,(0,-1.0,2.55),(2.44,6.5,2.75),0)
        for i in range(17):
            for s in(-1,1):box(bm,(s*1.235,2.1-i*.39,2.55),(.05,.16,2.6),0)
        for s in(-1,1):box(bm,(s*.6,-4.27,2.5),(1.12,.05,2.55),0);box(bm,(s*.25,-4.31,2.5),(.05,.05,2.5),5)
    box(bm,(0,-4.32,.80),(2.2,.10,.16),2);box(bm,(0,-4.38,.98),(.5,.02,.12),8);obj(nm+'_body',bm,['paint','glass','dark','lamp','tail','chrome','tankw','stripe','plate'],r,bevel=.02)
    for i,(x,y) in enumerate([(-1,3.1),(1,3.1),(-1,-2.3),(1,-2.3),(-1,-3.45),(1,-3.45)]):wheel(f'{nm}_w{i}',r,x*1.02,y,.5,.34)
r=empty('pickup');bm=bmesh.new();loft(bm,[(2.35,.72,.70,.42,.80),(2.25,.82,.80,.36,1.02),(1.75,.84,.80,.32,1.14),(1.15,.84,.72,.32,1.86),(.25,.84,.74,.32,1.90)],0);loft(bm,[(1.735,.72,.68,1.06,1.205),(1.18,.70,.63,1.4,1.868)],1)
for s in(-1,1):box(bm,(s*.80,.72,1.44),(.05,.72,.50),1);box(bm,(s*.94,1.35,1.28),(.13,.07,.19),2);box(bm,(s*.84,-1.05,1.0),(.05,2.45,.42),0)
box(bm,(0,-1.05,.76),(1.68,2.5,.10),0);box(bm,(0,-2.28,1.0),(1.70,.05,.42),0);box(bm,(0,.12,1.05),(1.68,.05,.5),0);box(bm,(0,-.9,.55),(.8,2.9,.2),2);random.seed(8)
for i in range(9):box(bm,(random.uniform(-.55,.55),random.uniform(-1.95,-.2),1.12+random.uniform(0,.28)),(random.uniform(.35,.6),random.uniform(.35,.6),random.uniform(.4,.6)),6)
lights(bm,.62,2.27,-2.31,.76,3);box(bm,(0,2.36,.46),(1.5,.1,.18),2);box(bm,(0,-2.33,.62),(.46,.02,.11),7);obj('pickup_body',bm,['paint','glass','dark','lamp','tail','chrome','sack','plate'],r,bevel=.02)
for i,(x,y) in enumerate([(-1,1.5),(1,1.5),(-1,-1.4),(1,-1.4)]):wheel(f'pickup_w{i}',r,x*.74,y,.32,.20)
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
            p=Vector(c)+t*x*size/2+b*y*size/2;q=Vector(((p.x-ctr[0])/rad[0],(p.y-ctr[1])/rad[1],(p.z-ctr[2])/rad[2]));P.append(tuple(p));N.append(Vector((q.x,q.y,q.z+.25)));C.append(min(1,max(.42,.46+.44*q.length+.18*q.z)))
        s.quad(P,[(0,0),(1,0),(1,1),(0,1)],N,C,m)
def tree(name,n,size,seed,B,trunk,core,limbs=5):   # B: crown masses (centre, radii); cards sit on their surfaces
    random.seed(seed);g=G();h=trunk;g.tube([(0,0,-.3),(.06,0,h*.35),(.16,.1,h*.7),(.1,.15,h)],.20,.10,1)
    for c,rd in B[:limbs]:g.tube([(.12,.1,h*.62),((c[0]+.12)*.5,c[1]*.5,(h*.8+c[2])*.5),(c[0]*.9,c[1]*.9,c[2])],.075,.025,1,5)
    for i in range(n):
        c,rd=B[i%len(B)];d=Vector([random.gauss(0,1) for _ in range(3)]).normalized()*random.uniform(.45,1.08)
        g.card((c[0]+d.x*rd[0],c[1]+d.y*rd[1],c[2]+d.z*rd[2]),size*random.uniform(.7,1.3),(0,0,core),(3.6,3.6,2.9),0)
    veg(name,g.V,g.F,g.U,g.N,g.C,g.M,['leaf','bark'])
CR=[[((.1,.2,6.6),(1.7,1.6,1.1)),((2.1,.7,5.3),(1.5,1.3,.9)),((-1.7,-1.3,5.6),(1.6,1.4,.9)),((.5,-2.1,4.8),(1.3,1.3,.8)),((-1.2,1.9,4.9),(1.4,1.2,.8)),((1.2,2.0,6.0),(1.1,1.1,.7)),((-.3,-.5,7.7),(1.0,1.0,.7))],
 [((0,0,8.2),(1.7,1.7,1.5)),((1.3,-.7,6.4),(1.8,1.6,1.4)),((-1.4,.8,6.7),(1.7,1.7,1.4)),((.2,1.6,5.0),(1.8,1.5,1.3)),((-.8,-1.5,4.6),(1.7,1.5,1.3)),((1.5,1.0,3.2),(1.6,1.5,1.2)),((-1.5,-.2,2.6),(1.6,1.5,1.2)),((.4,-1.2,1.5),(1.8,1.7,1.1))],
 [((.2,0,5.4),(1.1,1.0,.6)),((1.7,.5,4.6),(1.0,.9,.5)),((-1.5,-.9,4.9),(1.1,.9,.5)),((-.2,-1.7,4.2),(.9,.9,.5)),((-.9,1.5,4.3),(1.0,.9,.5))]]
tree('tree0',92,1.35,9,CR[0],5.0,5.4);tree('tree0far',22,2.9,9,CR[0],5.0,5.4,2)      # broad roadside tree
tree('tree3',88,1.75,14,CR[1],7.0,4.4,4);tree('tree3far',20,3.6,14,CR[1],7.0,4.4,1)   # hillside forest, leafy to the ground
tree('tree4',40,1.10,21,CR[2],3.8,4.2);tree('tree4far',12,2.2,21,CR[2],3.8,4.2,2)     # thin young tree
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
def simple(nm,mats,f,bevel=0):bm=bmesh.new();f(bm);return obj(nm,bm,mats,bevel=bevel,angle=40)
def pole(bm,h,r0,r1,mi=0,x=0,y=0,z0=0):
    g=bmesh.ops.create_cone(bm,cap_ends=True,segments=8,radius1=r0,radius2=r1,depth=h)
    for v in g['verts']:v.co+=Vector((x,y,z0+h/2))
    for f in {f for v in g['verts'] for f in v.link_faces}:f.material_index=mi
def arm(bm,x,h,L):   # curved outreach with a flat LED head, towards +x / -x
    s=1 if L>0 else -1;p=[(x,0,h-.5),(x+s*.25,0,h-.12),(x+L*.6,0,h+.05),(x+L,0,h+.10)]
    for a,b in zip(p,p[1:]):tube(bm,a,b,.035,0,6)
    box(bm,(x+L+s*.30,0,h+.10),(.70,.24,.09),1);box(bm,(x+L+s*.30,0,h+.05),(.56,.18,.02),2)
def lamp2(bm):pole(bm,9.4,.11,.06);arm(bm,0,9.4,1.5);arm(bm,0,9.4,-1.5);box(bm,(0,0,.35),(.45,.45,.7),3)
def lamp1(bm):pole(bm,10.2,.11,.06);arm(bm,0,10.2,-1.6);tube(bm,(0,0,6.2),(.0,.0,6.2),.03,0) if 0 else box(bm,(.45,0,6.6),(.9,.05,.05),0);box(bm,(.95,0,6.6),(.45,.2,.08),1);box(bm,(0,0,.3),(.5,.5,.6),3)
def lamp1s(bm):pole(bm,8.2,.09,.05);arm(bm,0,8.2,-1.3)
LM=['pole','lamphead','lamp','concrete2'];bpy.data.objects.remove(bpy.data.objects['lamp']) if 'lamp' in bpy.data.objects else None
simple('lamp',LM,lamp2);simple('lamp1',LM,lamp1);simple('lamp1s',LM,lamp1s)
def mast(bm):
    pole(bm,24,.30,.12);box(bm,(0,0,.4),(1.2,1.2,.8),3);tube(bm,(0,0,23.6),(0,0,23.9),1.05,0,12)
    for k in range(8):a=k*math.tau/8;box(bm,(math.cos(a)*1.25,math.sin(a)*1.25,23.55),(.5,.5,.28),1);box(bm,(math.cos(a)*1.25,math.sin(a)*1.25,23.40),(.4,.4,.03),2)
simple('mast',LM,mast)
def upole(bm):   # power pole: cross arms, insulators, sometimes a small bracket
    pole(bm,9.4,.15,.10,0)
    for z,w in((9.0,1.9),(8.2,1.5)):
        box(bm,(0,.10,z),(w,.08,.10),1)
        for x in(-w*.46,0,w*.46):pole(bm,.24,.045,.03,2,x,.10,z+.05)
    pole(bm,.3,.045,.03,2,0,0,9.4)
simple('pole',['polec','pole','insul'],upole)
def guard(bm):   # sapling behind green shade net on four sticks
    R=[[bm.verts.new((math.cos(a*math.tau/8+.4)*r*random.uniform(.86,1.1),math.sin(a*math.tau/8+.4)*r*random.uniform(.86,1.1),z+random.uniform(-.03,.03))) for a in range(8)] for r,z in((.25,.14),(.22,.45),(.24,.80),(.26,1.08))]
    for p,q in zip(R,R[1:]):
        for a in range(8):bm.faces.new((p[a],p[(a+1)%8],q[(a+1)%8],q[a])).material_index=0
    for k in range(3):a=k*math.tau/3;tube(bm,(math.cos(a)*.23,math.sin(a)*.23,-.1),(math.cos(a)*.22,math.sin(a)*.22,1.22),.013,1,5)
random.seed(5);simple('guard',['net2','stick'],guard)
g=G()
for i in range(10):
    d=Vector((random.gauss(0,1),random.gauss(0,1),random.gauss(0,1))).normalized();g.card((d.x*.28,d.y*.28,.55+d.z*.30),.62,(0,0,.5),(.5,.5,.55),0)
veg('shrub',g.V,g.F,g.U,g.N,g.C,g.M,['leaf'])
g=G()
for i in range(5):
    d=Vector((random.gauss(0,1),random.gauss(0,1),random.gauss(0,1))).normalized();g.card((d.x*.13,d.y*.13,1.18+d.z*.16),.48,(0,0,1.1),(.3,.3,.35),0)
veg('sprig',g.V,g.F,g.U,g.N,g.C,g.M,['leaf'])
simple('stub',['steelp'],lambda bm:pole(bm,.32,.035,.035));simple('wpost',['steelp'],lambda bm:box(bm,(0,0,.42),(.12,.12,.90),0));simple('dpost',['dgreen'],lambda bm:box(bm,(0,0,.27),(.24,.10,.55),0))
for k in('tan','brown','dark'):simple('fpost_'+k,['f'+k],lambda bm:box(bm,(0,0,.62),(.10,.10,1.24),0))
simple('tstub',['steelp'],lambda bm:box(bm,(0,0,.42),(.05,.05,.84),0))                  # spikes along the top chord of the old bridge
for k,c in(('b','fdark'),('w','roofw')):simple('tpost'+k,[c],lambda bm:(box(bm,(0,0,.93),(.11,.11,1.86),0),tube(bm,(0,0,1.84),(.33,0,2.24),.055,0,4)))
def brack(bm):   # curved bracket on the parapet of the new bridge, carrying two pipes
    p=[(0,0,-.04),(-.04,0,.14),(-.14,0,.28),(-.16,0,.44),(-.26,0,.58)]
    for a,b in zip(p,p[1:]):tube(bm,a,b,.085,0,6)
    box(bm,(0,0,.0),(.20,.26,.05),0)
simple('brack',['rustp'],brack);simple('bamboo',['bamb'],lambda bm:pole(bm,1.25,.04,.035))
def stall(bm):   # tea stall under a tarpaulin
    for x in(-1.2,1.2):
        for y in(-.9,.9):pole(bm,2.15,.03,.03,1,x,y)
    box(bm,(0,-.55,.45),(2.3,.6,.9),1);box(bm,(0,-.55,.93),(2.4,.72,.05),2);loft(bm,[(-1.35,1.45,1.4,2.02,2.06),(0,1.45,1.4,2.44,2.48),(1.35,1.45,1.4,2.06,2.10)],0)
    for x in(-.7,-.2,.35,.8):box(bm,(x,-.55,1.08),(.28,.3,.26),3)
    box(bm,(0,.75,.36),(1.7,.3,.06),1)
    for x in(-.7,.7):box(bm,(x,.75,.17),(.06,.26,.34),1)
simple('stall',['stallc','stick','roofw','yellow'],stall)
import hawkers;hawkers.build(globals());import approach;approach.models(globals())
def boat(bm):   # country boat with a bamboo hood
    S_=[(-5.2,.12,.35,.62,1.15),(-4.2,.40,.72,.10,.82),(-2.,.62,1.02,-.12,.62),(1.5,.62,1.02,-.12,.62),(4.,.36,.70,.10,.86),(5.4,.08,.26,.72,1.30)];loft(bm,S_,0);n=8;R=[]
    for y in(-2.2,.4):R.append([bm.verts.new((math.cos(math.pi*k/n)*.98,y,.60+math.sin(math.pi*k/n)*1.05)) for k in range(n+1)])
    for k in range(n):bm.faces.new((R[0][k],R[1][k],R[1][k+1],R[0][k+1])).material_index=1
    for r in R:bm.faces.new(r).material_index=2
    box(bm,(0,2.6,.60),(1.3,1.8,.05),1)
simple('boat',['boatw','bamb','dark'],boat)
# every vehicle once more for the distance: one light piece with fewer materials
SAME={'gsc':'stripe','bustext':'dark','busled':'dark','seat':'dark','engine':'dark','tyre':'dark','dgreen':'dark','clear':'glass','rim':'chrome','amber':'tail','plate':'stripe','lamp':'stripe'}
for n,want in dict(hatch=1500,sedan=1500,van=1300,pickup=1400,auto=1300,bauto=1300,cbus=1900,amb=1700,gogo=1400,erick=1400,truck=1700,bus=1600,container=1500,tanker=1500,bike=1100,scooter=1000,bikep=900).items():
    r=bpy.data.objects[n];bpy.context.view_layer.update();J=bmesh.new();names=[]
    for o in r.children_recursive:
        if o.type!='MESH':continue
        me=o.data.copy();me.transform(r.matrix_world.inverted()@o.matrix_world);own=[SAME.get(m.name,m.name) for m in me.materials];[names.append(k) for k in own if k not in names];me.polygons.foreach_set('material_index',[names.index(own[p.material_index]) for p in me.polygons]);J.from_mesh(me);bpy.data.meshes.remove(me)
    bmesh.ops.remove_doubles(J,verts=J.verts,dist=.004);t=sum(len(f.verts)-2 for f in J.faces);q=empty(n+'far');o=obj(n+'far_body',J,names,q,angle=50,bevel=None);m=o.modifiers.new('d','DECIMATE');m.ratio=min(1,want/t);apply(o)
bpy.ops.export_scene.gltf(filepath=OUT+'/models.glb',export_format='GLB',export_yup=True,export_vertex_color='ACTIVE')
print('models ok',{o.name:len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH' and '_w' not in o.name})
