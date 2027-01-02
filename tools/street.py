"""Small things of AT Road that stand about in numbers: the ornamental lamps with one or two heads, cycle rickshaws, steel barricades, water barriers.
usage: python street.py <out.glb>"""
import bpy,sys,math,numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
class M:
    def __init__(s):s.v=[];s.f=[];s.m=[]
    def add(s,v,f,m):o=len(s.v);s.v+=[tuple(map(float,x)) for x in v];s.f+=[tuple(o+i for i in q) for q in f];s.m+=[m]*len(f)
    def tube(s,P,R,m,n=6):   # through the points P with radii R
        P=np.array(P,float);R=np.broadcast_to(R,(len(P),));V=[];
        for i,p in enumerate(P):
            t=P[min(i+1,len(P)-1)]-P[max(i-1,0)];t/=np.linalg.norm(t);u=np.cross(t,(0,0,1) if abs(t[2])<.9 else (1,0,0));u/=np.linalg.norm(u);w=np.cross(t,u);V+=[p+R[i]*(u*math.cos(a)+w*math.sin(a)) for a in np.arange(n)*math.tau/n]
        s.add(V,[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(P)-1) for j in range(n)]+[tuple(range(n))[::-1],tuple((len(P)-1)*n+j for j in range(n))],m)
    def box(s,c,d,m):
        x,y,z=np.array(d)/2;V=[(c[0]+a*x,c[1]+b*y,c[2]+e*z) for e in(-1,1) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))];s.add(V,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0)],m)
    def rev(s,c,prof,m,n=10):V=[(c[0]+r*math.cos(a),c[1]+r*math.sin(a),c[2]+z) for r,z in prof for a in np.arange(n)*math.tau/n];s.add(V,[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(prof)-1) for j in range(n)],m)
    def ring(s,c,r,w,m,n=14):   # wheel in the plane x = const
        s.add([(c[0]+h,c[1]+q*math.cos(a),c[2]+q*math.sin(a)) for h in(-.022,.022) for q in(r,r-w) for a in np.arange(n)*math.tau/n],[f for j in range(n) for k in[(j+1)%n] for f in((j,k,n+k,n+j),(2*n+k,2*n+j,3*n+j,3*n+k),(k,j,2*n+j,2*n+k),(n+j,n+k,3*n+k,3*n+j))],m)
    def sheet(s,V,F,m):s.add(V,F,m);s.add(V,[f[::-1] for f in F],m)
    def done(s,name):
        me=bpy.data.meshes.new(name);me.from_pydata(s.v,[],s.f);ks=sorted(set(s.m));[me.materials.append(bpy.data.materials.get(k) or bpy.data.materials.new(k)) for k in ks];me.polygons.foreach_set('material_index',[ks.index(k) for k in s.m]);me.update();o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
def lamp(name,sides,H=7.6):   # black post with rings, curled arms, heads like an upturned plate with a glass below
    m=M();m.rev((0,0,-.3),[(.17,0),(.17,.9),(.11,1.1),(.085,1.3),(.065,H-.6),(.05,H+.1),(.02,H+.45)],'dark',8)
    for z in(1.5,3.,H-1.3):m.rev((0,0,z),[(.07,-.06),(.11,0),(.07,.06)],'dark',8)
    for d in sides:
        m.tube([(0,0,H-1.1),(d*.35,0,H-.55),(d*.85,0,H-.08),(d*1.3,0,H+.05),(d*1.62,0,H-.12)],.033,'dark',5);m.tube([(0,0,H-.35),(d*.5,0,H-.30),(d*.95,0,H-.14)],.022,'dark',4)
        m.rev((d*1.62,0,H-.42),[(.40,0),(.33,.08),(.10,.17),(.03,.33)],'dark',10);m.rev((d*1.62,0,H-.42),[(.02,-.14),(.16,-.10),(.20,0),(.40,0)],'lamphead',10)
    m.done(name)
lamp('lampo1',(1,));lamp('lampo2',(1,-1))
m=M()   # cycle rickshaw: red hood, high seat, decorated back, three spoked wheels; forward is +y
for c,r in(((-.44,-.55,.36),.36),((.44,-.55,.36),.36),((0,1.05,.35),.35)):
    m.ring(c,r,.035,'tyre')
    for a in np.arange(5)*math.pi/5:m.tube([(c[0],c[1]-math.cos(a)*r*.95,c[2]-math.sin(a)*r*.95),(c[0],c[1]+math.cos(a)*r*.95,c[2]+math.sin(a)*r*.95)],.006,'chrome',3)
m.tube([(-.46,-.55,.36),(.46,-.55,.36)],.02,'dark',5);m.tube([(0,-.55,.40),(0,.38,.34),(0,1.0,.80)],.022,'redp',5);m.tube([(0,.34,.34),(0,.24,.92)],.02,'redp',5);m.tube([(0,.28,.80),(0,.92,.86)],.02,'redp',5);m.tube([(0,1.05,.35),(0,.95,.78),(0,.90,1.08)],.02,'chrome',5);m.tube([(-.26,.74,1.10),(0,.90,1.10),(.26,.74,1.10)],.013,'chrome',5);m.box((0,.24,.95),(.15,.27,.07),'dark')
for x in(-.38,.38):m.tube([(x,-.95,.50),(x,.10,.50)],.018,'redp',4);m.tube([(x,-.9,.42),(x,-.95,1.62)],.016,'chrome',4)
m.box((0,-.46,.52),(.80,1.05,.05),'truckwood');m.box((0,-.60,.72),(.80,.46,.36),'redp');m.box((0,-.60,.92),(.78,.48,.08),'seat');m.box((0,-.86,1.16),(.80,.06,.46),'seat');m.box((0,-.91,.95),(.82,.05,.85),'redp');m.box((0,-.94,.95),(.60,.02,.50),'gold')
V=[];A=np.linspace(-.35,math.pi*.52,7)
for x in(-.46,.46):V+=[(x,-.28-.68*math.cos(a)*1.02,1.12+.66*math.sin(a)+.08) for a in A]
m.sheet(V,[(j,j+1,j+8,j+7) for j in range(6)],'redp')
for x,o in((-.46,0),(.46,7)):m.sheet([(x,-.28,1.16)]+V[o:o+7],[(0,j+1,j+2) for j in range(6)],'redp')
m.done('rick')
m=M()   # steel barricade
for x in(-.9,.9):m.tube([(x,0,1.15),(x,-.28,.02)],.022,'yellow',4);m.tube([(x,0,1.15),(x,.28,.02)],.022,'yellow',4)
for z in(.35,.72,1.12):m.tube([(-.95,0,z),(.95,0,z)],.022,'yellow',4)
m.box((0,0,.94),(1.7,.03,.30),'stripe');[m.box((x,-.018,.94),(.20,.012,.30),'tail') for x in(-.7,-.28,.14,.56)];m.done('steelb')
m=M();V=[(a*x,b*y,z) for z,x,y in((0,.95,.28),(.25,.95,.26),(.9,.85,.10)) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))];m.add(V,[(i*4+j,i*4+(j+1)%4,i*4+4+(j+1)%4,i*4+4+j) for i in range(2) for j in range(4)]+[(8,9,10,11)],'orangep');m.done('waterb')
m=M()   # street umbrella
m.tube([(0,0,0),(0,0,2.35)],.02,'chrome',4);n=8
for j in range(n):a,b=j*math.tau/n,(j+1)*math.tau/n;m.sheet([(0,0,2.42),(1.15*math.cos(a),1.15*math.sin(a),1.98),(1.15*math.cos(b),1.15*math.sin(b),1.98)],[(0,1,2)],('redp','yellow','dgreen','gblue')[j%4])
m.done('brolly')
bpy.ops.export_scene.gltf(filepath=sys.argv[1],export_format='GLB',export_yup=True,export_normals=True,export_animations=False,export_texcoords=True)
print({o.name:sum(len(p.vertices)-2 for p in o.data.polygons) for o in bpy.data.objects})
