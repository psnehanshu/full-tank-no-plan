"""Pictures for the invented hoardings (ads.js puts the words on them): food, things and the game's own vehicles, rendered with Cycles.
usage: python ads3d.py <game/assets> <out dir> scene..."""
import bpy,sys,os,math,random
import numpy as np
from mathutils import Vector,Matrix,Euler
A,OUT=sys.argv[1:3];C=bpy.context;D=bpy.data;PI=math.pi;V=Vector
def reset(w=896,h=560,n=56,alpha=False):
    bpy.ops.wm.read_factory_settings(use_empty=True);s=C.scene;s.render.engine='CYCLES';s.cycles.samples=n;s.cycles.use_denoising=True;s.cycles.max_bounces=10;s.cycles.transparent_max_bounces=16;s.cycles.caustics_refractive=False;s.cycles.sample_clamp_indirect=6
    s.render.resolution_x,s.render.resolution_y=w,h;s.render.film_transparent=alpha;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.render.threads_mode='FIXED';s.render.threads=4
def world(a,b,k=1.):   # colour below, colour above
    w=D.worlds.new('w');C.scene.world=w;w.use_nodes=True;n=w.node_tree.nodes;l=w.node_tree.links;t=n.new('ShaderNodeTexCoord');q=n.new('ShaderNodeSeparateXYZ');r=n.new('ShaderNodeValToRGB');bg=next(x for x in n if x.type=='BACKGROUND')
    r.color_ramp.elements[0].position=.42;r.color_ramp.elements[0].color=(*a,1);r.color_ramp.elements[1].position=.8;r.color_ramp.elements[1].color=(*b,1);m=n.new('ShaderNodeMath');m.operation='MULTIPLY_ADD';m.inputs[1].default_value=.5;m.inputs[2].default_value=.5
    l.new(t.outputs['Generated'],q.inputs[0]);l.new(q.outputs[2],m.inputs[0]);l.new(m.outputs[0],r.inputs[0]);l.new(r.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=k
def light(p,to,e,s=2.,c=(1,1,1)):
    d=D.lights.new('l','AREA');d.energy=e;d.size=s;d.color=c;o=D.objects.new('l',d);C.collection.objects.link(o);o.location=p;o.rotation_euler=(V(to)-V(p)).to_track_quat('-Z','Y').to_euler();return o
def sun(r,e,c=(1,1,1),a=.05):d=D.lights.new('s','SUN');d.energy=e;d.color=c;d.angle=a;o=D.objects.new('s',d);C.collection.objects.link(o);o.rotation_euler=r
def cam(p,to,f=50,fs=None):
    d=D.cameras.new('c');d.lens=f;o=D.objects.new('c',d);C.collection.objects.link(o);o.location=p;o.rotation_euler=(V(to)-V(p)).to_track_quat('-Z','Y').to_euler();C.scene.camera=o
    if fs:d.dof.use_dof=True;d.dof.focus_distance=(V(to)-V(p)).length;d.dof.aperture_fstop=fs
def mat(c,r=.5,metal=0.,trans=0.,coat=0.,sss=0.,emit=0.,ior=1.45,bump=0.,scale=40.,sheen=0.,spot=None):
    m=D.materials.new('m');m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;b=next(x for x in n if x.type=='BSDF_PRINCIPLED');i=b.inputs;i['Base Color'].default_value=(*c,1);i['Roughness'].default_value=r;i['Metallic'].default_value=metal;i['Transmission Weight'].default_value=trans;i['Coat Weight'].default_value=coat;i['IOR'].default_value=ior;i['Sheen Weight'].default_value=sheen
    if sss:i['Subsurface Weight'].default_value=sss;i['Subsurface Radius'].default_value=(.3,.2,.1);i['Subsurface Scale'].default_value=.05
    if emit:i['Emission Color'].default_value=(*c,1);i['Emission Strength'].default_value=emit
    if bump or spot:
        t=n.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=scale;t.inputs['Detail'].default_value=6.;k=n.new('ShaderNodeTexCoord');l.new(k.outputs['Object'],t.inputs['Vector'])
        if bump:u=n.new('ShaderNodeBump');u.inputs['Strength'].default_value=bump;u.inputs['Distance'].default_value=.02;l.new(t.outputs[0],u.inputs['Height']);l.new(u.outputs[0],i['Normal'])
        if spot:x=n.new('ShaderNodeMix');x.data_type='RGBA';x.inputs[6].default_value=(*c,1);x.inputs[7].default_value=(*spot,1);q=n.new('ShaderNodeMapRange');q.inputs[1].default_value=.42;q.inputs[2].default_value=.62;l.new(t.outputs[0],q.inputs[0]);l.new(q.outputs[0],x.inputs[0]);l.new(x.outputs[2],i['Base Color'])
    return m
def mesh(v,f,m,smooth=True):
    d=D.meshes.new('x');d.from_pydata([tuple(map(float,p)) for p in v],[],[tuple(map(int,q)) for q in f]);d.materials.append(m);d.update()
    if smooth:d.polygons.foreach_set('use_smooth',[True]*len(d.polygons))
    o=D.objects.new('x',d);C.collection.objects.link(o);return o
def rev(pr,m,n=64,fn=None,smooth=True):   # turned shape from (radius, height) pairs; fn(angle, step 0..1) scales the radius
    v=[];f=[];k=len(pr)
    for j,(r,z) in enumerate(pr):
        for i in range(n):a=2*PI*i/n;q=fn(a,j/(k-1)) if fn else 1.;v.append((r*q*math.cos(a),r*q*math.sin(a),z))
    for j in range(k-1):
        for i in range(n):f.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    return mesh(v,f,m,smooth)
def tube(p,r,m,cyc=False,taper=None):
    d=D.curves.new('c','CURVE');d.dimensions='3D';d.bevel_depth=r;d.bevel_resolution=4;s=d.splines.new('NURBS');s.points.add(len(p)-1);s.use_endpoint_u=True;s.order_u=4;s.use_cyclic_u=cyc;d.use_fill_caps=True
    for i,(q,t) in enumerate(zip(s.points,p)):q.co=(*t,1);q.radius=taper(i/(len(p)-1)) if taper else 1.
    d.materials.append(m);o=D.objects.new('c',d);C.collection.objects.link(o);return o
def box(c,s,m,rot=(0,0,0),bev=0.):
    x,y,z=[q/2 for q in s];o=mesh([(a*x,b*y,c_*z) for a in(-1,1) for b in(-1,1) for c_ in(-1,1)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,False);o.location=c;o.rotation_euler=rot
    if bev:b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=3
    return o
def floor(m,s=40,z=0,catch=False):o=mesh([(-s,-s,z),(s,-s,z),(s,s,z),(-s,s,z)],[(0,1,2,3)],m,False);o.is_shadow_catcher=catch;return o
def put(o,p,r=(0,0,0),s=1.):o.location=p;o.rotation_euler=r;o.scale=(s,)*3;return o
DRAFT=os.environ.get('DRAFT')   # small and grainy, to look at
def save(n):
    if DRAFT:C.scene.render.resolution_percentage=50;C.scene.cycles.samples=14;C.scene.render.threads=2
    C.scene.render.filepath=f'{OUT}/{n}.png';bpy.ops.render.render(write_still=True)
def bokeh(cs,n=40,x=(-5,5),y=(5,9),z=(-.5,3.5),e=3.,r=.05,seed=3):
    R=random.Random(seed)
    for i in range(n):c=R.choice(cs);q=R.uniform(.5,1.4)*r;put(rev([(0,-q),(q*.7,-q*.7),(q,0),(q*.7,q*.7),(0,q)],mat(c,emit=e*R.uniform(.4,1.3)),12),(R.uniform(*x),R.uniform(*y),R.uniform(*z)))
# the game's vehicles: its materials by name
LOOK=dict(glass=((.015,.02,.022),.05,0,0,.6),dark=((.02,.02,.022),.55),lamp=((.85,.87,.88),.08,.2,0,1),tail=((.42,.01,.01),.12,0,0,1),chrome=((.75,.76,.78),.14,1.),tyre=((.018,.018,.018),.85),rim=((.62,.63,.65),.25,1.),amber=((.8,.25,.02),.15,0,0,1),seat=((.05,.045,.04),.6),autoblack=((.012,.012,.012),.16,0,0,1),engine=((.35,.35,.36),.35,.9),helmet=((.05,.05,.055),.4,.5),boatw=((.17,.10,.06),.7),bamb=((.42,.31,.16),.7),ambred=((.72,.06,.02),.3,0,0,.6),ambblue=((.02,.09,.45),.3,0,0,.6),frost=((.75,.80,.82),.35),stripe=((.9,.9,.88),.4),clear=((.05,.06,.06),.05,0,0,.6),sirenr=((.9,.02,.02),.1,0,0,1),sirenb=((.02,.1,.9),.1,0,0,1))
LIB={}
def veh(name,paint,p=(0,0,0),r=(0,0,0),steer=0.,f=None):
    f=f or ('more/more' if name in('amb','meteor','ntorq','speed400','gogo','magic') else 'models');bpy.ops.import_scene.gltf(filepath=f'{A}/{f}.glb');new=list(C.selected_objects);keep=[o for o in new if o.name.split('_')[0]==name or o.name.split('.')[0]==name]
    for o in new:
        if o not in keep:D.objects.remove(o)
    e=D.objects.new('e',None);C.collection.objects.link(e);ms={}
    for o in keep:
        if o.parent not in keep:o.parent=e
        if o.type!='MESH':continue
        if name=='meteor' and o.name=='meteor_fork':o.rotation_euler=(0,0,steer)
        elif o.name[-4:-1]=='_wf' and name!='meteor':o.rotation_mode='XYZ';o.rotation_euler=(0,0,steer)
        for i,s in enumerate(o.material_slots):
            n=s.material.name.split('.')[0]
            if n not in ms:
                if n=='veh' or n=='plate':
                    m=ms[n]=mat((.9,.9,.9),.4)
                    if n=='veh':
                        N=m.node_tree.nodes;t=N.new('ShaderNodeTexImage');t.image=D.images.load(f'{A}/more/veh.png');b=next(x for x in N if x.type=='BSDF_PRINCIPLED');m.node_tree.links.new(t.outputs[0],b.inputs['Base Color']);m.node_tree.links.new(t.outputs[1],b.inputs['Alpha'])
                elif n=='paint':ms[n]=mat(paint,.25,coat=1.)
                else:q=LOOK.get(n,((.2,.2,.2),.5));ms[n]=mat(*q[:2],metal=q[2] if len(q)>2 else 0.,coat=q[4] if len(q)>4 else 0.)
            s.material=ms[n]
    e.location=p;e.rotation_euler=r;return e
def studio(k=1.):world((.35,.36,.38),(.9,.93,1.),.55*k);light((-4,-6,7),(0,0,.6),900*k,4);light((6,-3,4),(0,0,.6),350*k,3,(1,.93,.85));light((1,7,5),(0,0,.8),500*k,4,(.85,.92,1))

def tea():
    reset();world((.010,.006,.004),(.05,.028,.014));cam((0,-2.35,.72),(-.42,0,.34),58,2.2)
    wood=mat((.16,.07,.03),.35,coat=.4,bump=.25,scale=9,spot=(.09,.035,.015));floor(wood);bokeh([(1,.55,.16),(1,.72,.35),(1,.32,.1),(.5,.8,.35)],60,(-5,5),(5,9),(-.3,3.),9,.07)
    rib=lambda a,t:1+.022*math.cos(a*12)*(1 if .12<t<.62 else 0);H=.62
    pr=[(0,.0),(.165,0),(.175,.012),(.18,.05),(.19,.10),(.20,.2),(.211,.30),(.222,.40),(.232,.5),(.24,.60),(.241,H),(.233,H+.004),(.227,H),(.218,.5),(.207,.40),(.196,.30),(.185,.2),(.175,.10),(.165,.06),(.10,.05),(0,.05)]
    rev(pr,mat((1,1,1),.0,trans=1.,ior=1.45),96,rib).visible_shadow=False;rev([(0,.052),(.10,.052),(.163,.062),(.173,.10),(.183,.2),(.194,.30),(.205,.40),(.2145,.478),(.2165,.49),(.20,.487),(0,.487)],mat((.86,.16,.02),.0,trans=1.,ior=1.33),96).visible_shadow=False
    put(rev([(0,0),(.26,.0),(.34,.02),(.37,.045),(.36,.05),(.33,.03),(.25,.014),(0,.014)],mat((.80,.78,.72),.2,coat=1.),80),(0,0,0))
    R=random.Random(4);leaf=mat((.05,.16,.02),.35,coat=.3)   # two leaves and a bud beside the glass
    for a,l,x in((.5,.34,.0),(1.15,.30,.05),(.85,.2,.02)):
        v=[];f=[]
        for i in range(13):
            t=i/12;w=.25*l*math.sin(PI*t)**.8*(1-.25*t)
            for s in(-1,0,1):v.append((t*l,s*w,.03*math.sin(t*PI)+(.02*abs(s))+.01*math.sin(t*20)*abs(s)))
            if i<12:
                for s in(0,1):f.append((i*3+s,i*3+3+s,i*3+4+s,i*3+1+s))
        put(mesh(v,f,leaf),(.42+x,-.30,.035),(0,-.08,a-.35))
    light((-1.8,-.6,1.9),(0,0,.3),26,.8,(1,.93,.82));light((1.3,1.7,1.3),(0,0,.3),48,.7,(1,.72,.42));light((-.5,2.,.8),(0,0,.3),14,.6,(1,.8,.5));save('tea')

def momo1(m,s=1.,seed=0):
    R=random.Random(seed);n=168;pr=[(.5*math.sqrt(1-(max(0,t-.08)/.97)**2.1)*(.86+.14*min(1,t*6)),.50*t) for t in np.linspace(0,.86,26)]+[(.20,.455),(.13,.475),(.085,.50),(.075,.53),(.085,.555),(.06,.575),(.0,.58)]
    pl=15;ph=R.random()*6
    def fn(a,t):u=max(0,(t-.18)/.82);return 1+.13*u**.8*abs(math.sin((a+u*1.1)*pl/2+ph))-.07*u+.02*math.sin(3*a+ph)
    o=rev(pr,m,n,fn);o.scale=(s,s,s*.92);return o
def momo():
    reset();world((.05,.012,.008),(.35,.14,.08),.6);cam((0,-4.9,2.9),(-.72,-.2,.34),54,6.5);floor(mat((.30,.035,.02),.5,bump=.1,scale=3))
    bam=mat((.62,.40,.17),.5,bump=.3,scale=14,spot=(.50,.29,.10));rev([(1.72,0),(1.74,.02),(1.74,.62),(1.70,.65),(1.60,.65),(1.57,.62),(1.57,.24),(0,.24)],bam,96);[rev([(1.745,z),(1.775,z+.02),(1.775,z+.10),(1.745,z+.12)],mat((.45,.25,.09),.5,bump=.2),96) for z in(.06,.44)]
    for i in range(-9,10):box((i*.165,0,.25),(.10,2*math.sqrt(max(.01,1.55**2-(i*.165)**2)),.03),mat((.68,.47,.22),.55,bump=.2,scale=20))
    d=mat((.90,.83,.70),.34,sss=.5,coat=.25,bump=.12,scale=5);put(momo1(d,1.,1),(0,.1,.27));[put(momo1(d,.98,i+2),(1.0*math.cos(a),.1+.98*math.sin(a),.27),(0,0,a*2)) for i,a in enumerate(np.linspace(.3,.3+2*PI,7)[:6])]
    bowl=mat((.90,.88,.82),.18,coat=1.);B=(1.35,-1.55,0);put(rev([(0,0),(.30,0),(.50,.14),(.62,.36),(.60,.38),(.56,.36),(.46,.17),(.28,.06),(0,.06)],bowl,72),B);put(rev([(0,.285),(.3,.287),(.525,.275)],mat((.62,.035,.008),.12,coat=1.,bump=.5,scale=9,spot=(.80,.13,.01)),72),B)
    R=random.Random(2);gr=mat((.08,.28,.03),.4)
    for i in range(26):a,r=R.random()*6.3,R.random()**.5*.4;put(box((0,0,0),(.05,.03,.012),gr),(B[0]+r*math.cos(a),B[1]+r*math.sin(a),.295),(R.random(),R.random(),R.random()*6))
    light((-3,-2.5,5),(0,0,.3),330,2.2,(1,.94,.86));light((3.2,3.,2.6),(0,0,.5),300,1.5,(1,.75,.5));save('momo')

def chilli1(m,g,l=1.,seed=0):
    R=random.Random(seed);ph=[R.random()*6.3 for _ in range(6)];k=34;pr=[]
    for j in range(k+1):t=j/k;r=.30*l*(math.sin(PI*min(1,t*1.55+.12))**.6 if t<.25 else 1-.9*((t-.25)/.75)**1.25);pr.append((max(.006,r),-t*1.35*l))
    o=rev(pr,m,90,lambda a,t:1+.10*math.sin(3*a+ph[0])+.07*math.sin(9*t+2*a+ph[1])+.05*math.sin(17*t+5*a+ph[2])+.05*math.sin(23*t-4*a+ph[3]))
    for v in o.data.vertices:t=-v.co.z/(1.35*l);v.co.x+=.12*l*math.sin(t*2.6+ph[4])*t;v.co.y+=.10*l*math.sin(t*3.1+ph[5])*t
    c=rev([(.0,.03*l),(.10*l,.03*l),(.17*l,-.02*l),(.2*l,-.10*l)],g,24,lambda a,t:1+.12*math.cos(5*a)*t);q=tube([(0,0,.0),(0,0,.12*l),(.05*l,0,.28*l),(.16*l,.02,.42*l)],.035*l,g);c.parent=q.parent=o;return o
def chilli():
    reset(760,760,alpha=True);world((.10,.02,.01),(.5,.3,.2),.5);cam((0,-6.2,1.5),(0,0,.95),60);floor(mat((1,1,1)),catch=True)
    gl=mat((.95,.98,.96),.02,trans=.0);sauce=mat((.62,.025,.006),.10,coat=1.,bump=.1,scale=6)
    rev([(0,0),(.44,0),(.47,.04),(.47,1.25),(.44,1.42),(.30,1.62),(.18,1.74),(.165,1.80),(.165,2.05)],sauce,80);rev([(.20,2.02),(.20,2.30),(.18,2.34),(0,2.34)],mat((.02,.02,.02),.3,coat=.6),60);rev([(.473,.26),(.474,.27),(.474,1.10),(.473,1.11)],mat((.93,.75,.10),.45),80)
    rev([(.4745,.62),(.4745,.92)],mat((.55,.02,.01),.4),80);rev([(.4745,.34),(.4745,.37)],mat((.55,.02,.01),.4),80)
    red=mat((.70,.02,.005),.14,coat=1.,bump=.5,scale=7);g=mat((.10,.26,.03),.4,coat=.3)
    for i,(p,r,l) in enumerate([((-1.05,-.35,.30),(1.45,.2,-.95),1.05),((1.02,-.5,.28),(1.5,-.1,.75),1.0),((-.55,-1.0,.24),(1.52,0,.45),.85),((.75,-1.15,.22),(1.5,.1,2.5),.75),((1.35,.25,.3),(1.45,0,1.9),.9)]):put(chilli1(red,g,l,i+3),p,r)
    light((-3,-3.5,4.5),(0,0,.8),420,1.6);light((3.6,1.5,3),(0,0,.9),380,1.2,(1,.55,.25));light((-3,2.5,2),(0,0,.9),160,1.2,(1,.4,.2));save('chilli')

def jar():
    reset(760,760);world((.03,.08,.02),(.20,.33,.10),.8);cam((.0,-4.5,1.55),(.0,0,.92),58,5.);floor(mat((.20,.10,.05),.4,coat=.3,bump=.3,scale=5,spot=(.13,.06,.03)));bokeh([(.35,.6,.12),(.5,.7,.2),(.9,.85,.4)],50,(-5,5),(5,9),(-.3,5),1.6,.14)
    R=random.Random(5);sh=[mat(c,.35,sss=.2) for c in((.80,.62,.22),(.86,.72,.34),(.72,.50,.12),(.80,.66,.30))]
    for i in range(620):
        a,r,z=R.random()*6.3,R.random()**.5*.60,R.uniform(.12,1.22);l=R.uniform(.16,.34);b=R.random()*6.3;p=[(r*math.cos(a)+math.cos(b)*l*(t-.5),r*math.sin(a)+math.sin(b)*l*(t-.5),z+.05*math.sin(t*3)+R.uniform(-.05,.05)) for t in(0,.5,1)]
        q=[(x*min(1,.66/max(.01,math.hypot(x,y))),y*min(1,.66/max(.01,math.hypot(x,y))),w) for x,y,w in p];tube(q,R.uniform(.012,.022),R.choice(sh))
    for i in range(7):a=R.random()*6.3;tube([(.62*math.cos(a+t*.35),.62*math.sin(a+t*.35),.25+i*.14+t*.1) for t in(0,.5,1)],.03,mat((.65,.03,.01),.2,coat=1.))
    rev([(0,.03),(.64,.03),(.70,.07),(.72,.15),(.72,1.22),(.68,1.34),(.56,1.42),(.54,1.5),(.52,1.5),(.535,1.41),(.655,1.32),(.69,1.21),(.69,.16),(.67,.09),(.62,.06),(0,.06)],mat((.97,1,.97),.0,trans=1.,ior=1.25),96).visible_shadow=False
    cl=mat((.86,.84,.80),.9,sheen=.4);rd=mat((.62,.02,.02),.9,sheen=.3);rev([(0,1.60),(.4,1.60),(.56,1.56),(.61,1.50)],cl,160,lambda a,t:1+.02*t*math.cos(22*a));rev([(.60,1.50),(.60,1.43)],mat((.45,.30,.12),.8),160);rev([(.60,1.44),(.66,1.38),(.74,1.28)],cl,160,lambda a,t:1+.10*t*math.cos(16*a+.5));rev([(.705,1.335),(.742,1.28)],rd,160,lambda a,t:1+(.04+.06*t)*math.cos(16*a+.5)+.006)   # a gamosa end over the lid
    light((-2.6,-2.6,4),(0,0,.8),330,1.6,(1,.96,.86));light((2.6,2.6,2.4),(0,0,.8),300,1.2,(1,.9,.6));light((0,-4,1),(0,0,.8),40,2);save('jar')

def spray():
    reset(520,760,alpha=True);studio(.7);cam((0,-7.,1.9),(0,0,1.45),62);floor(mat((1,1,1)),catch=True);b=mat((.96,.97,.98),.22,coat=.8);r=mat((.80,.03,.03),.25,coat=.8)
    o=rev([(0,0),(.52,0),(.56,.05),(.56,1.35),(.50,1.62),(.30,1.86),(.20,1.95),(.20,2.08)],b,80);o.scale=(1,.62,1);o=rev([(.562,.22),(.564,.23),(.564,1.25),(.562,1.26)],r,80);o.scale=(1,.625,1);o=rev([(.566,.42),(.566,1.04)],mat((1,.86,.10),.3),80);o.scale=(1,.63,1)
    rev([(.24,2.04),(.24,2.22),(0,2.22)],r,48);box((-.08,0,2.42),(.66,.24,.34),r,bev=.06);box((-.44,0,2.46),(.14,.13,.13),b,bev=.02);tube([(-.14,0,2.3),(-.24,0,2.12),(-.38,0,1.96),(-.36,0,1.80)],.05,r);save('spray')

def school():
    reset(896,560,alpha=True);studio(.75);cam((-4.9,-6.6,1.9),(.1,.15,.92),52);floor(mat((1,1,1)),catch=True)
    for i in range(5):c=mat((.90,.90,.87) if i%2 else (.02,.02,.02),.7,bump=.15);mesh([(x,.9+y,z) for x in(-2.2+i*.9,-1.3+i*.9) for y,z in((-.32,0),(-.32,.10),(-.12,.36),(-.08,.78),(.08,.78),(.12,.36),(.32,.10),(.32,0))],[(k,k+1,k+9,k+8) for k in range(7)]+[(7,6,5,4,3,2,1,0),(8,9,10,11,12,13,14,15)],c,False)
    e=veh('maruti',(.62,.012,.012),(0,-.45,.34),(.40,.05,0),.45);pl=mat((.95,.95,.95),.4);R=Euler((.40,.05,0)).to_matrix()
    at=lambda p:V((0,-.45,.34))+R@V(p);box(at((0,-.1,1.52)),(.50,.05,.42),pl,(.40,.05,0));q=mat((.80,.01,.01),.4)
    for x,z,w,h in((-.07,1.53,.07,.28),(.02,1.42,.22,.07)):box(at((x,-.13,z)),(w,.02,h),q,(.40,.05,0))
    save('school')

def boat():
    reset(896,560,56);world((.36,.42,.46),(.62,.68,.74),.9);sun((.9,.1,.6),1.6,(1,.95,.88),.3);cam((-1.2,-10.5,2.1),(-1.2,4,.75),40)
    n=220;v=[];f=[];R=np.random.default_rng(2);W=[(R.uniform(0,6.3),R.uniform(.5,4.5),R.uniform(.010,.03)) for _ in range(26)]
    X,Y=np.meshgrid(np.linspace(-34,34,n),np.linspace(-9.5,46,n));Z=sum(a/k**.5*np.sin(k*(X*math.cos(d)+Y*math.sin(d))+d*9) for d,k,a in W)
    for c,r0,A_ in(((1.9,.8),1.9,.05),((-4.1,3.2),3.,.04)):d=np.hypot(X-c[0],Y-c[1]);Z+=A_*np.cos((d-r0)*5)*np.exp(-np.abs(d-r0)*.7)
    f=[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(n-1) for i in range(n-1)];mesh(np.c_[X.ravel(),Y.ravel(),Z.ravel()],f,mat((.17,.125,.075),.09,ior=1.33,bump=.25,scale=2.2))
    veh('indigo',(.86,.86,.84),(1.9,.9,-.58),(-.10,.07,2.45));b=veh('boat',(.5,.5,.5),(-4.1,3.4,-.18),(0,.03,1.2),f='models')
    wall=mat((.72,.66,.56),.8,bump=.2,scale=3);sh=[mat(c,.6) for c in((.08,.25,.42),(.50,.08,.06),(.08,.33,.20),(.60,.42,.08))];RR=random.Random(8)
    for i,x in enumerate(np.arange(-22,24,4.6)):h=RR.uniform(4.5,8.);box((x,21,h/2-.6),(4.3,5,h),mat((RR.uniform(.45,.8),RR.uniform(.42,.66),RR.uniform(.35,.55)),.8,bump=.2));box((x,18.4,1.1),(3.5,.2,2.6),mat((.10,.10,.11),.5));box((x,18.0,2.75),(4.1,1.,.7),sh[i%4]);[box((x+k,18.45,4.4),(.9,.15,1.1),mat((.06,.08,.1),.2)) for k in(-1.1,1.1) if h>5.4]
    box((5.6,3.2,1.1),(.12,.12,4.4),mat((.6,.6,.58),.5));box((5.6,3.1,3.0),(1.5,.06,.9),mat((.85,.62,.03),.4));box((5.6,3.05,3.0),(1.38,.03,.78),mat((.03,.03,.03),.4));box((5.6,3.03,3.0),(1.28,.03,.68),mat((.85,.62,.03),.4))
    R=random.Random(1);dr=mat((.8,.85,.9),.2)   # rain
    for i in range(420):y=R.uniform(-7,14);k=(y+12)/10;box((R.uniform(-9,8)*k,y,R.uniform(0,6)*k),(.006*k,.006*k,.30),dr,(0,.10,0))
    save('boat')

def ambulance():reset(896,560,alpha=True);studio(1.15);cam((-5.6,8.2,1.9),(0,0,1.15),50);floor(mat((1,1,1)),catch=True);veh('amb',(.93,.93,.93),steer=0);save('amb')
def hero():reset(896,560,alpha=True);world((.5,.28,.16),(1.,.72,.45),.7);light((5,-6,4),(0,0,.6),900,3,(1,.72,.42));light((-6,-4,5),(0,0,.6),420,4,(.7,.8,1));light((0,7,5),(0,0,.8),500,4,(1,.8,.6));cam((1.5,-7.2,1.25),(.15,0,.75),50);floor(mat((1,1,1)),catch=True);veh('indigo',(.88,.88,.88),(-.55,0,0),(0,0,-.06));veh('meteor',(.02,.09,.26),(1.15,-.9,0),(0,-.06,-.10),.1);save('hero')

def dhol():
    reset(760,760,alpha=True);studio(.8);cam((0,-7.,2.3),(0,0,1.15),60);floor(mat((1,1,1)),catch=True);w=mat((.33,.11,.035),.3,coat=.8,bump=.15,scale=4,spot=(.20,.06,.02));sk=mat((.86,.78,.62),.6,sss=.1,bump=.1);e=D.objects.new('e',None);C.collection.objects.link(e)
    P=[rev([(.58,-1.2),(.68,-.9),(.78,-.4),(.80,0),(.77,.4),(.66,.9),(.54,1.2)],w,80),rev([(0,-1.25),(.5,-1.25),(.60,-1.23),(.64,-1.14),(.62,-1.06)],sk,80),rev([(0,1.25),(.46,1.25),(.56,1.23),(.60,1.14),(.58,1.06)],sk,80),rev([(0,1.256),(.24,1.256),(.25,1.25)],mat((.03,.02,.02),.6),60)]
    N=22;Q=[]
    for i in range(N):a=2*PI*i/N;b=a+PI/N;Q+=[(.61*math.cos(a),.61*math.sin(a),1.1)]+[((.80-.18*t*t)*math.cos(a+(b-a)*(1-t)/2),(.80-.18*t*t)*math.sin(a+(b-a)*(1-t)/2),t*1.1) for t in(.5,0,-.5)]+[(.65*math.cos(b),.65*math.sin(b),-1.1)]+[((.80-.18*t*t)*math.cos(b+PI/N*(1-t)/2),(.80-.18*t*t)*math.sin(b+PI/N*(1-t)/2),-t*1.1) for t in(.5,0,-.5)]
    P.append(tube([(x*1.02,y*1.02,z) for x,y,z in Q],.018,mat((.84,.72,.5),.8),True))
    for o in P:o.parent=e
    e.location=(-.1,.2,.82);e.rotation_euler=(0,PI/2-.10,.42)
    horn=mat((.025,.02,.018),.15,coat=1.);tip=mat((.75,.60,.34),.5)   # two pepa: reed pipe and buffalo horn
    for s,x in((1,.35),):tube([(x+s*1.05*t,-1.15-.1*t,.10+.95*t*t*.9) for t in np.linspace(0,1,9)],.20,horn,taper=lambda t:.45+.75*t);tube([(x-s*.5,-1.0,.12),(x-s*.2,-1.03,.10),(x+s*.05,-1.05,.10)],.055,tip)
    gm=mat((.90,.88,.84),.9,sheen=.3);rd=mat((.68,.02,.03),.9,sheen=.3)
    save('dhol')

def tyre():
    reset(760,760,alpha=True);studio(.9);cam((-2.6,-4.6,1.5),(0,0,1.02),52);floor(mat((1,1,1)),catch=True);rb=mat((.022,.022,.023),.62,bump=.12,scale=18);e=D.objects.new('e',None);C.collection.objects.link(e)
    P=[rev([(.58,-.27),(.66,-.34),(.80,-.38),(.92,-.36),(.97,-.29),(.975,0),(.97,.29),(.92,.36),(.80,.38),(.66,.34),(.58,.27)],rb,120)]
    for i in range(44):
        a=2*PI*i/44
        for z,da,l in((-.22,0,.17),(0,.07,.18),(.22,0,.17)):o=box((.995*math.cos(a+da),.995*math.sin(a+da),z),(.07,.10,l),rb,(0,0,a+da),.008);P.append(o)
        o=box((.94*math.cos(a+.04),.94*math.sin(a+.04),.345),(.10,.085,.06),rb,(0,0,a),.01);P.append(o);o=box((.94*math.cos(a+.04),.94*math.sin(a+.04),-.345),(.10,.085,.06),rb,(0,0,a),.01);P.append(o)
    al=mat((.72,.73,.75),.22,metal=1.);P+=[rev([(.60,-.26),(.57,-.22),(.55,0),(.57,.24),(.61,.28),(.585,.30),(.54,.24)],al,96),rev([(0,.20),(.13,.20),(.15,.14)],al,48)]
    for i in range(5):
        a=2*PI*i/5
        for d in(-.13,.13):P.append(box((.33*math.cos(a+d),.33*math.sin(a+d),.17),(.50,.07,.07),al,(0,0,a+d*.5),.015))
    P.append(rev([(0,-.05),(.55,-.05)],mat((.01,.01,.01),.8),48))
    for o in P:o.parent=e
    e.location=(0,0,1.03);e.rotation_euler=(PI/2,0,-.12);save('tyre')

def pitha():
    reset(900,900);world((.05,.03,.01),(.4,.3,.18),.7);cam((0,-4.4,4.1),(0,.0,.1),52,6.);floor(mat((.24,.11,.045),.45,coat=.2,bump=.3,scale=3.5,spot=(.16,.07,.03)))
    lf=mat((.07,.22,.03),.35,coat=.4,bump=.15,scale=3);v=[];f=[]
    for i in range(41):
        for j in range(21):x=-2.5+i*.125;y=-1.3+j*.13;v.append((x,y+.25*math.sin(x*.7),.02+.012*math.sin(y*9)+.02*math.cos(y*1.3)))
    f=[(i*21+j,i*21+21+j,i*21+22+j,i*21+j+1) for i in range(40) for j in range(20)];put(mesh(v,f,lf),(0,-.1,0),(0,0,.35))
    br=mat((.72,.46,.16),.22,metal=1.);put(rev([(0,.10),(1.25,.10),(1.45,.14),(1.60,.30),(1.66,.31),(1.64,.27),(1.48,.10),(1.25,.06),(0,.06)],br,120),(0,0,0))
    R=random.Random(6);wh=mat((.90,.87,.80),.75,sss=.3,bump=.35,scale=16);ss=mat((.035,.022,.014),.6,bump=.5,scale=30)
    for i in range(6):   # til pitha: rice crepe rolled round black sesame
        o=rev([(0,-.56),(.07,-.56),(.10,-.53)],ss,24);q=rev([(.095,-.54),(.125,-.55),(.135,-.3),(.13,0),(.135,.3),(.125,.55),(.095,.54)],wh,32,lambda a,t:1+.05*math.cos(a*2+t*3));t=rev([(.10,.53),(.07,.56),(0,.56)],ss,24);o.parent=t.parent=q;put(q,(-.62+(i%3)*.06-.08*(i//3),-.52+(i%3)*.31+.15*(i//3),.24+.23*(i//3)),(0,PI/2,-.55+R.uniform(-.08,.08)))
    co=mat((.93,.90,.84),.9,sss=.3,bump=1.,scale=22)
    for x,y,z in((.45,-.75,.32),(.90,-.45,.32),(.40,-.30,.32),(.85,.05,.32),(.64,-.38,.66)):   # coconut laru
        o=rev([(.22*math.sin(a),-.22*math.cos(a)) for a in np.linspace(.01,PI-.01,24)],co,48,lambda a,t:1+.03*math.sin(9*a+20*t)*math.cos(7*a-13*t));put(o,(x,y,z),(R.random()*3,R.random()*3,0))
    gh=mat((.40,.13,.025),.35,coat=.3,bump=.5,scale=7,spot=(.27,.075,.015))
    for x,y,z,r in((.02,.62,.17,.1),(.58,.66,.17,0),(.3,.86,.28,.2),(-.42,.86,.20,.1),(.28,.55,.36,-.15)):put(rev([(0,-.05),(.22,-.05),(.29,0),(.22,.055),(0,.07)],gh,48,lambda a,t:1+.03*math.sin(5*a)),(x,y,z),(r,r*.6,0))   # ghila pitha
    light((-3,-1.,5),(0,0,.2),330,1.8,(1,.93,.80));light((3,3.,3),(0,0,.2),260,1.4,(1,.75,.45));save('pitha')

def silk():   # muga silk in folds, woven pattern in red and green
    import tempfile
    n=1024;I=np.zeros((n,n,4),np.float32);u=np.arange(n);X,Y=np.meshgrid(u,u);I[...,:3]=(.78,.50,.11);I[...,3]=1;a=((X//2+Y//2)%2)*.05;I[...,:3]*=(.97+a)[...,None]
    def dia(cx,cy,r,c,b=8):d=(np.abs((X//b)*b+b/2-cx)+np.abs((Y//b)*b+b/2-cy));I[(d<r)]=(*c,1)
    R_=(.50,.012,.02);G_=(.02,.16,.05);K_=(.10,.02,.01)
    for i in range(4):
        for j in range(4):
            x,y=(i+.5)*256,(j+.5)*256
            for r,c in((100,R_),(76,(.78,.50,.11)),(60,G_),(40,R_),(18,(.80,.60,.25))):dia(x,y,r,c)
            for s,t in((-1,0),(1,0),(0,-1),(0,1)):dia(x+s*104,y+t*104,30,K_);dia(x+s*104,y+t*104,16,(.75,.10,.06))
            x,y=i*256,j*256
            for r,c in((52,R_),(28,(.80,.60,.25))):dia(x,y,r,c)
    im=D.images.new('p',n,n)
    reset(896,560);im=D.images.new('p',n,n);im.pixels.foreach_set(I.ravel());im.pack();world((.3,.2,.12),(.9,.8,.7),.5);cam((0,-.6,6.2),(0,0,0),45)
    N=260;x,y=np.meshgrid(np.linspace(-3.6,3.6,N),np.linspace(-2.6,2.6,N));s=x*.86+y*.5+.25*np.sin(y*1.3);z=.62*np.abs(np.sin(s*1.05))**.6*(.6+.4*np.sin(y*.8+1))+.10*np.sin(s*3.1+y)+.05*np.sin(x*2.2-y*2.9)
    m=mat((1,1,1),.32,sheen=.5,bump=.06,scale=90);nd=m.node_tree.nodes;t=nd.new('ShaderNodeTexImage');t.image=im;b=next(q for q in nd if q.type=='BSDF_PRINCIPLED');m.node_tree.links.new(t.outputs[0],b.inputs['Base Color']);b.inputs['Anisotropic'].default_value=.5;b.inputs['Metallic'].default_value=.25
    o=mesh(np.c_[x.ravel(),y.ravel(),z.ravel()],[(j*N+i,j*N+i+1,(j+1)*N+i+1,(j+1)*N+i) for j in range(N-1) for i in range(N-1)],m);l=o.data.uv_layers.new();ix=np.empty(len(o.data.loops),int);o.data.loops.foreach_get('vertex_index',ix);l.data.foreach_set('uv',np.c_[x.ravel()[ix]/2.4,y.ravel()[ix]/2.4].astype(np.float32).ravel())
    light((-5,2.5,2.2),(0,0,0),520,1.2,(1,.92,.78));light((5,-2,3),(0,0,0),50,2,(1,.85,.7));save('silk')
for s in sys.argv[3:]:globals()[s]();print('ADS',s,flush=True)
