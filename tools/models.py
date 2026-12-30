"""Vehicles, trees and lamp, modelled in Blender. usage: python models.py <out dir>.  Vehicles face +Y (= -Z in Godot)."""
import bpy,bmesh,math,random,sys
from mathutils import Vector,noise
OUT=sys.argv[1];bpy.ops.wm.read_factory_settings(use_empty=True);random.seed(4)
def mat(n):return bpy.data.materials.get(n) or bpy.data.materials.new(n)
def obj(name,bm,cols,parent=None,loc=(0,0,0),smooth=False):
    """cols: material name by face.material_index"""
    me=bpy.data.meshes.new(name);bm.normal_update();bm.to_mesh(me);bm.free()
    for c in cols:me.materials.append(mat(c))
    for p in me.polygons:p.use_smooth=smooth
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o.parent=parent;o.location=loc;return o
def empty(n):
    o=bpy.data.objects.new(n,None);bpy.context.scene.collection.objects.link(o);return o
def loft(bm,secs,mi=0):
    """secs: list of (y, halfwidth_bottom, halfwidth_top, z0, z1) cross-sections front to back"""
    R=[]
    for y,a,b,z0,z1 in secs:R.append([bm.verts.new(v) for v in((-a,y,z0),(a,y,z0),(b,y,z1),(-b,y,z1))])
    fs=[]
    for p,q in zip(R,R[1:]):
        for i in range(4):fs.append(bm.faces.new((p[i],p[(i+1)%4],q[(i+1)%4],q[i])))
    fs.append(bm.faces.new(R[0][::-1]));fs.append(bm.faces.new(R[-1]))
    for f in fs:f.material_index=mi
    return fs
def box(bm,c,s,mi=0):
    r=bmesh.ops.create_cube(bm,size=1)
    for v in r['verts']:v.co=Vector((v.co.x*s[0]+c[0],v.co.y*s[1]+c[1],v.co.z*s[2]+c[2]))
    for f in {f for v in r['verts'] for f in v.link_faces}:f.material_index=mi
def fix(bm):bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
def wheel(name,par,x,y,r,w):
    bm=bmesh.new()
    for rr,ww,mi in((r,w,0),(r*.6,w*1.06,1),(r*.2,w*1.12,0)):
        g=bmesh.ops.create_cone(bm,cap_ends=True,segments=16,radius1=rr,radius2=rr,depth=ww)
        for v in g['verts']:v.co=Vector((v.co.z,v.co.x,v.co.y))
        for f in {f for v in g['verts'] for f in v.link_faces}:f.material_index=mi
    fix(bm);obj(name,bm,['tyre','rim'],par,(x,y,r))
def lights(bm,w,yf,yr,z,mi):
    for s in(-1,1):box(bm,(s*w,yf,z),(.34,.06,.16),mi);box(bm,(s*w,yr,z+.08),(.26,.06,.2),mi+1)
MA=['paint','glass','dark','lamp','tail','chrome']
def car(name,L,hw,H,boot):
    r=empty(name);h=L/2;bm=bmesh.new()
    loft(bm,[(h,hw*.80,hw*.76,.34,.66),(h-.18,hw*.95,hw*.9,.24,.80),(h-1.1,hw,hw*.94,.2,.95),(-h+1.0,hw,hw*.94,.2,1.0),(-h+.12,hw*.95,hw*.9,.26,.98 if boot else 1.02),(-h,hw*.85,hw*.82,.36,.9)])
    rb=-h+(.85 if boot else .16);roof=-h+(1.45 if boot else .62)
    loft(bm,[(h-1.0,hw*.90,hw*.88,.93,.95),(h-1.85,hw*.92,hw*.74,.93,H-.03),(roof,hw*.92,hw*.74,.95,H-.03),(rb,hw*.9,hw*.86,.97,1.0)],1)
    loft(bm,[(h-1.82,hw*.77,hw*.70,H-.07,H),(roof-.02,hw*.77,hw*.70,H-.07,H)],0)
    for s in(-1,1):
        box(bm,(s*hw*.85,(h-1.85+roof)/2-.05,(H+.93)/2),(.13,.1,H-.96),0)
        box(bm,(s*(hw+.1),h-1.45,1.0),(.2,.12,.14),0)
        box(bm,(s*hw*.985,0,.27),(.06,L*.5,.12),2)
        for y in(h-.82,-h+.78):box(bm,(s*hw*.93,y,.36),(.16,.78,.62),2)
    box(bm,(0,h-.0,.42),(hw*1.2,.06,.18),2);box(bm,(0,h+.0,.62),(hw*.8,.05,.07),5)
    lights(bm,hw*.62,h-.03,-h-.005,.68,3);box(bm,(0,-h,.42),(hw*1.5,.08,.16),2);box(bm,(0,-h-.03,.6),(.5,.02,.12),5)
    fix(bm);obj(name+'_body',bm,MA,r)
    for n,x,y in(('fl',-1,1),('fr',1,1),('rl',-1,-1),('rr',1,-1)):wheel(f'{name}_w{n}',r,x*(hw-.08),(h-.82) if y>0 else (-h+.78),.31,.2)
car('hatch',3.85,.86,1.52,False);car('sedan',4.4,.88,1.48,True)
# auto-rickshaw
r=empty('auto');bm=bmesh.new()
loft(bm,[(1.3,.28,.24,.4,.95),(.95,.5,.48,.3,1.05),(.55,.64,.6,.28,.62),(-1.2,.66,.64,.28,.66),(-1.3,.6,.58,.34,.66)],0)
loft(bm,[(-.45,.66,.64,.6,1.0),(-1.28,.64,.6,.6,1.2)],0)
loft(bm,[(.98,.48,.42,1.05,1.1),(.72,.52,.5,1.05,1.66)],1)
loft(bm,[(.85,.5,.42,1.62,1.7),(.4,.66,.56,1.64,1.8),(-1.25,.66,.56,1.64,1.78)],2);loft(bm,[(-1.0,.64,.62,1.1,1.66),(-1.28,.64,.62,1.1,1.66)],2)
for s in(-1,1):box(bm,(s*.6,.6,1.1),(.05,.05,1.1),2)
box(bm,(0,1.3,.85),(.2,.06,.2),3);[box(bm,(s*.5,-1.31,.55),(.14,.04,.14),4) for s in(-1,1)]
fix(bm);obj('auto_body',bm,['autogreen','glass','autotop','lamp','tail'],r)
wheel('auto_wf',r,0,1.08,.22,.12);wheel('auto_wl',r,-.6,-.85,.22,.12);wheel('auto_wr',r,.6,-.85,.22,.12)
# truck
r=empty('truck');bm=bmesh.new()
loft(bm,[(4.1,1.12,1.1,.6,1.5),(4.0,1.2,1.16,.55,2.75),(2.3,1.2,1.16,.55,2.85)],0)
loft(bm,[(4.2,1.0,.94,1.62,2.4),(3.9,1.06,1.0,1.62,2.5)],1);[box(bm,(s*1.19,3.3,2.1),(.06,.9,.7),1) for s in(-1,1)]
box(bm,(0,3.55,3.0),(2.2,1.0,.35),6);box(bm,(0,-1.0,1.0),(1.0,6.6,.3),2)
box(bm,(0,-1.0,1.3),(2.45,6.4,.2),6)
for s in(-1,1):
    box(bm,(s*1.2,-1.0,2.1),(.08,6.4,1.5),6)
    for i in range(8):box(bm,(s*1.25,2.0-i*.86,2.1),(.06,.1,1.5),0)
box(bm,(0,2.2,2.2),(2.45,.08,1.7),6);box(bm,(0,-4.2,2.1),(2.45,.08,1.5),0);box(bm,(0,-1,2.55),(2.3,6.2,.5),7)
box(bm,(0,4.13,.75),(2.3,.12,.35),5);lights(bm,.85,4.13,-4.22,1.05,3);fix(bm)
obj('truck_body',bm,['paint','glass','dark','lamp','tail','chrome','truckwood','tarp'],r)
for i,(x,y) in enumerate([(-1,3.1),(1,3.1),(-1,-2.2),(1,-2.2),(-1,-3.35),(1,-3.35)]):wheel(f'truck_w{i}',r,x*1.02,y,.5,.34)
# city bus
r=empty('bus');bm=bmesh.new()
loft(bm,[(5.1,1.16,1.1,.45,2.9),(4.95,1.22,1.18,.4,3.05),(-5.0,1.22,1.18,.4,3.05),(-5.1,1.18,1.12,.45,2.95)],0)
box(bm,(0,5.1,1.95),(2.1,.1,1.2),1);box(bm,(0,-5.09,2.2),(1.9,.08,.8),1)
for s in(-1,1):
    for i in range(8):box(bm,(s*1.2,4.0-i*1.15,2.15),(.06,1.0,.85),1)
    box(bm,(s*1.215,0,1.2),(.05,9.8,.28),6)
box(bm,(0,5.13,2.75),(1.5,.06,.24),3);box(bm,(0,5.1,.6),(2.3,.12,.3),2);lights(bm,.85,5.12,-5.1,.95,3);fix(bm)
obj('bus_body',bm,['paint','glass','dark','lamp','tail','chrome','stripe'],r)
for i,(x,y) in enumerate([(-1,3.3),(1,3.3),(-1,-3.0),(1,-3.0)]):wheel(f'bus_w{i}',r,x*1.06,y,.5,.32)
# trees
def tube(bm,p,r0,r1,mi,seg=6):
    pr=None
    for i,q in enumerate(p):
        rr=r0+(r1-r0)*i/(len(p)-1);ring=[bm.verts.new((q[0]+rr*math.cos(a*math.tau/seg),q[1]+rr*math.sin(a*math.tau/seg),q[2])) for a in range(seg)]
        if pr:
            for a in range(seg):bm.faces.new((pr[a],pr[(a+1)%seg],ring[(a+1)%seg],ring[a])).material_index=mi
        pr=ring
def blob(bm,c,s,mi):
    g=bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1)
    for v in g['verts']:
        k=1+.28*noise.noise(v.co*1.9+Vector(c));v.co=Vector((v.co.x*s[0]*k+c[0],v.co.y*s[1]*k+c[1],v.co.z*s[2]*k+c[2]))
    for f in {f for v in g['verts'] for f in v.link_faces}:f.material_index=mi
bm=bmesh.new();tube(bm,[(0,0,0),(.1,0,2),(.15,.1,4)],.28,.16,1);blob(bm,(0,0,5.4),(2.5,2.4,2.0),0);blob(bm,(1.4,.6,4.6),(1.6,1.6,1.2),0);blob(bm,(-1.1,-.8,6.3),(1.5,1.6,1.3),0);obj('tree0',bm,['leaf','bark'],smooth=True)
def fronds(bm,top,n,L,w,droop,mi):
    for i in range(n):
        a=i*math.tau/n+random.uniform(-.2,.2);up=random.uniform(.25,.75);p=None
        for k in range(5):
            t=k/4;rad=L*t;z=top[2]+L*(up*t-droop*t*t);ww=w*math.sin(math.pi*min(.97,.12+.85*t));dx,dy=math.cos(a),math.sin(a)
            c=Vector((top[0]+dx*rad,top[1]+dy*rad,z));o=Vector((-dy*ww,dx*ww,-ww*.35))
            q=(bm.verts.new(c+o),bm.verts.new(c+Vector((0,0,ww*.25))),bm.verts.new(c+Vector((dy*ww,-dx*ww,-ww*.35))))
            if p:
                bm.faces.new((p[0],p[1],q[1],q[0])).material_index=mi;bm.faces.new((p[1],p[2],q[2],q[1])).material_index=mi
            p=q
bm=bmesh.new();tube(bm,[(0,0,0),(.2,0,3),(.5,.1,6),(.9,.1,8.6)],.2,.12,1);fronds(bm,(.9,.1,8.5),11,3.0,.42,.85,0);obj('tree1',bm,['palm','bark'])
bm=bmesh.new();tube(bm,[(0,0,0),(0,0,1.8)],.16,.1,1);fronds(bm,(0,0,1.7),8,2.1,.5,.75,0);obj('tree2',bm,['banana','bananastem'])
# median lamp: double arm
bm=bmesh.new();tube(bm,[(0,0,0),(0,0,9)],.1,.06,0)
for s in(-1,1):box(bm,(s*1.1,0,9.1),(2.2,.07,.07),0);box(bm,(s*2.1,0,9.08),(.7,.22,.1),1)
obj('lamp',bm,['pole','lamp'])
bpy.ops.export_scene.gltf(filepath=OUT+'/models.glb',export_format='GLB',export_yup=True)
print('models ok',sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'))
