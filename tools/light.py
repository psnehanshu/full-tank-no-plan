"""The lightest version of everything that stands about in large numbers: parked vehicles from about 100 m on, trees from 450 m on.
Made from the far versions that models.py builds, so run it after that:  python tools/light.py game/assets
Writes more/light.glb: <vehicle>mini with its parts, tree<N>mini."""
import sys,math,bpy,bmesh,numpy as np
A=sys.argv[1]
CARS=dict(hatch=230,sedan=230,van=200,pickup=230,auto=230,bauto=230,gogo=260,magic=220,erick=240,truck=260,bus=240,container=220,cbus=260,bikep=170)   # triangles
TREES={'tree0':(9,1.50),'tree3':(9,1.42),'tree4':(6,1.38),'tree6':(12,1.60)}   # how many of the leaf cards stay, and how much they grow
bpy.ops.wm.read_factory_settings(use_empty=True)
for f in('models.glb','more/more.glb'):bpy.ops.import_scene.gltf(filepath=f'{A}/{f}',import_shading='NORMALS')
for o in bpy.data.objects:
    if o.type=='MESH':
        for i,m in enumerate(o.data.materials):o.data.materials[i]=bpy.data.materials[m.name.split('.')[0]]   # the second file brings doubles
SC=bpy.context.scene;old=list(bpy.data.objects);D=bpy.data.objects;bpy.context.view_layer.update();new=[]
# ---------- vehicles
def few(me,want):   # as many triangles as wanted, whatever the first guess of the modifier gives
    o=D.new('t',me);SC.collection.objects.link(o);t=sum(len(p.vertices)-2 for p in me.polygons);r=min(1,want/t)
    for _ in range(5):
        o.modifiers.clear();m=o.modifiers.new('d','DECIMATE');m.ratio=r;bpy.context.view_layer.update();q=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));n=sum(len(p.vertices)-2 for p in q.polygons)
        if n<=want*1.06:break
        r*=want/n
    D.remove(o);return q
for n,want in CARS.items():
    far=D[n+'far'];J=bmesh.new();mats=[]
    for o in far.children_recursive:
        if o.type!='MESH':continue
        me=o.data.copy();me.transform(far.matrix_world.inverted()@o.matrix_world);[mats.append(m) for m in me.materials if m not in mats];me.polygons.foreach_set('material_index',[mats.index(me.materials[p.material_index]) for p in me.polygons]);J.from_mesh(me)
    bmesh.ops.remove_doubles(J,verts=J.verts,dist=.03);me=bpy.data.meshes.new(n);J.to_mesh(me);[me.materials.append(m) for m in mats];q=few(me,want);q.shade_flat()
    e=D.new(n+'mini',None);SC.collection.objects.link(e);q.validate();o=D.new(n+'mini_body',q);o.parent=e;SC.collection.objects.link(o);new+=[e,o]
# ---------- trees
class G:
    def __init__(s):s.V=[];s.F=[];s.U=[];s.N=[];s.C=[];s.M=[]
    def face(s,P,U,N,C,m):n=len(s.V);s.V+=[tuple(p) for p in P];s.U+=[tuple(u) for u in U];s.N+=[tuple(x) for x in N];s.C+=list(C);s.F.append(tuple(range(n,n+len(P))));s.M.append(m)
    def stem(s,a,b,r0,r1,m,k=3):
        for j in range(k):
            d=[np.array([math.cos(q*math.tau/k),math.sin(q*math.tau/k),0]) for q in(j,j+1)];a_,b_=np.array(a),np.array(b);s.face([a_+d[0]*r0,a_+d[1]*r0,b_+d[1]*r1,b_+d[0]*r1],[(0,0),(1,0),(1,4),(0,4)],[d[0],d[1],d[1],d[0]],[.9]*4,m)
    def done(s,name,mats):
        me=bpy.data.meshes.new(name);me.from_pydata(s.V,[],s.F);[me.materials.append(bpy.data.materials[m]) for m in mats];me.polygons.foreach_set('material_index',s.M);uv=me.uv_layers.new(name='UVMap');ca=me.color_attributes.new('Col','BYTE_COLOR','POINT')
        for l in me.loops:uv.data[l.index].uv=s.U[l.vertex_index]
        for i,c in enumerate(s.C):ca.data[i].color_srgb=(c,c,c,1)
        me.shade_smooth();N=np.array(s.N);me.normals_split_custom_set_from_vertices((N/np.linalg.norm(N,axis=1)[:,None]).tolist());o=D.new(name,me);SC.collection.objects.link(o);new.append(o)
def parts(n):   # the loose pieces of a tree: material, points, uv, normals, brightness, faces
    me=D[n].data;up=list(range(len(me.vertices)))
    def root(i):
        while up[i]!=i:up[i]=up[up[i]];i=up[i]
        return i
    for p in me.polygons:
        for v in p.vertices[1:]:up[root(v)]=root(p.vertices[0])
    P=np.array([v.co for v in me.vertices]);U=np.zeros((len(P),2));N=np.zeros((len(P),3));C=np.ones(len(P));uv=me.uv_layers.active.data;cn=me.corner_normals;ca=me.color_attributes[0] if me.color_attributes else None
    for l in me.loops:
        U[l.vertex_index]=uv[l.index].uv;N[l.vertex_index]=cn[l.index].vector
        if ca:C[l.vertex_index]=ca.data[l.index if ca.domain=='CORNER' else l.vertex_index].color_srgb[0]
    by={}
    for p in me.polygons:by.setdefault(root(p.vertices[0]),[]).append(p)
    return [(me.materials[q[0].material_index].name,sorted({v for p in q for v in p.vertices}),[tuple(p.vertices) for p in q]) for q in by.values()],P,U,N,C
def copy(g,f,P,U,N,C,m,about=None,k=1.):
    for t in f:t=list(t);g.face(P[t] if about is None else about+(P[t]-about)*k,U[t],N[t],C[t],m)
for n,(keep,k) in TREES.items():
    L,P,U,N,C=parts(n+'far');g=G();cards=[q for q in L if q[0]=='leaf'];mid=np.array([P[q[1]].mean(0) for q in cards]);top=mid[:,2].argmax();pick=[top];d=np.linalg.norm(mid-mid[top],axis=1)
    while len(pick)<keep:j=int(d.argmax());pick.append(j);d=np.minimum(d,np.linalg.norm(mid-mid[j],axis=1))
    w=mid.mean(0)
    for j in pick:c=mid[j]+(w-mid[j])*.12;copy(g,cards[j][2],P+(c-mid[j]),U,N,C,0,c,k)   # a little further in, because they are bigger
    bark=np.concatenate([P[q[1]] for q in L if q[0]=='bark']);r=float(np.hypot(*bark[bark[:,2]<.2][:,:2].T).max()) if (bark[:,2]<.2).any() else .2;g.stem((0,0,-.3),(.1,.12,min(w[2],bark[:,2].max())),r,r*.6,1);g.done(n+'mini',['leaf','bark'])
g=G();g.stem((0,0,-.3),(.6,.07,5.6),.20,.14,1);g.stem((.6,.07,5.6),(1.,.1,8.6),.14,.11,1)   # coconut palm
for i in range(9):
    a=i*2.4;up=.15+.75*((i*.618)%1);dx,dy=math.cos(a),math.sin(a);pr=None
    for t in(0,.5,1.):
        rad=3.4*t*(1-.12*t);z=8.5+3.4*(up*t-.95*t*t);c=np.array([1.+dx*rad,.1+dy*rad,z]);o=np.array([-dy,dx,-.18])*.52;q=(c+o,c-o,t)
        if pr:g.face([pr[0],pr[1],q[1],q[0]],[(0,pr[2]),(1,pr[2]),(1,t),(0,t)],[(dx*.4,dy*.4,.9)]*4,[.6+.4*pr[2]]*2+[.6+.4*t]*2,0)
        pr=q
g.done('tree1mini',['palm','bark'])
L,P,U,N,C=parts('tree5far');g=G()   # bare tree: the thickest limbs
size=lambda q:np.linalg.norm(np.ptp(P[q[1]],axis=0))*np.median(np.linalg.norm(P[q[1]]-P[q[1]].mean(0),axis=1))
loose=sorted([q for q in L if q[0]=='bark'],key=size,reverse=True);t=0
for q in loose:
    if t+len(q[2])*(len(q[2][0])-2)>150:break
    t+=len(q[2])*(len(q[2][0])-2);copy(g,q[2],P,U,N,C,1)
for q in L:
    if q[0]=='leaf':copy(g,q[2],P,U,N,C,0)
g.done('tree5mini',['leaf','bark'])
for o in old:bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=f'{A}/more/light.glb',export_format='GLB',export_yup=True,export_normals=True,export_animations=False,export_texcoords=True,export_vertex_color='ACTIVE')
print({o.name:sum(len(p.vertices)-2 for p in o.data.polygons) for o in new if o.type=='MESH'})
