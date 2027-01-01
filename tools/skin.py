"""Body panels: an outline filled with triangles and laid over a curved surface; patches of other colours are cut in exactly.  Used by ntorq.py and speed400.py."""
import math,numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt as cdt
ccw=lambda P:P if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(P,list(P[1:])+[P[0]]))>0 else P[::-1]
def soft(P,n=3):   # an outline through its points; corners given as (x, y, 0) stay sharp
    o=[];N=len(P)
    for i in range(N):
        b,c=P[i],P[(i+1)%N];a,d=P[i-1],P[(i+2)%N];sb,sc=len(b)>2,len(c)>2;a,b,c,d=(np.array(p[:2],float) for p in(a,b,c,d));a=b-(c-b) if sb else a;d=c+(c-b) if sc else d
        for t in np.arange(n)/n if not(sb and sc) else [0]:o.append(tuple(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)))
    return o
def field(C,smooth=.0005):   # a smooth function of two numbers through (u, v, value)
    from scipy.interpolate import RBFInterpolator as R
    C=np.array(C,float);f=R(C[:,:2],C[:,2],smoothing=smooth,kernel='thin_plate_spline');return lambda u,v:float(f(np.array([[u,v]]))[0])
def sheet(bm,out,feats,place,mat0,step=.05,flip=False,hem=None,mem=None):
    """out: outline in the plane (u, v); feats: [(outline, material index)], later ones on top; place(u, v) -> point; hem: how far the rim is folded (vector or function of u, v); step: size of the net, or (along u, along v)."""
    from shapely.geometry import Polygon,LineString
    out=ccw([tuple(p[:2]) for p in out]);V=[Vector(p) for p in out];F=[list(range(len(out)))];E=[];tag=[mat0];su,step=step if isinstance(step,tuple) else (step,step);g=Polygon(out).buffer(-step*.12);x0,y0,x1,y1=Polygon(out).bounds
    L=[((x0-1,v),(x1+1,v)) for v in np.arange(math.ceil(y0/step),y1/step)*step]+[((u,y0-1),(u,y1+1)) for u in np.arange(math.ceil(x0/su),x1/su)*su]
    for a,b in L:
        c=g.intersection(LineString([a,b]))
        for q in getattr(c,'geoms',[c]):
            if q.length>step*.3:x=list(q.coords);E.append((len(V),len(V)+1));V+=[Vector(x[0]),Vector(x[-1])]
    for P,m in feats:P=ccw([tuple(p[:2]) for p in P]);F.append(list(range(len(V),len(V)+len(P))));V+=[Vector(p) for p in P];tag.append(m)
    ov,_,of,ovo,_,og=cdt(V,E,F,1,1e-5,True);R={};back={}
    def at(v):
        if v not in R:R[v]=bm.verts.new(place(ov[v].x,ov[v].y))
        return R[v]
    for f,o in zip(of,og):
        if 0 not in o or tag[max(o)] is None:continue   # material None: a hole
        a=sum(ov[f[i-1]].x*ov[f[i]].y-ov[f[i]].x*ov[f[i-1]].y for i in range(len(f)))
        if (a<0)!=flip:f=f[::-1]
        try:q=bm.faces.new([at(v) for v in f])
        except ValueError:continue
        q.material_index=tag[max(o)];q.smooth=True
    if hem is not None:   # the rim: folded back, so that a panel is not paper thin
        for v,vo in enumerate(ovo):
            for k in vo:
                if k<len(out):back[k]=v
        ring=[]
        for k in range(len(out)):
            if k in back and (not ring or ring[-1]!=back[k]):ring.append(back[k])
        N=len(ring);H=[bm.verts.new(Vector(place(ov[v].x,ov[v].y))+Vector(hem(ov[v].x,ov[v].y) if callable(hem) else hem)) for v in ring]
        for i in range(N):
            j=(i+1)%N
            if ring[i]==ring[j]:continue
            f=(at(ring[i]),H[i],H[j],at(ring[j]));q=bm.faces.new(f[::-1] if flip else f);q.material_index=mat0
def words(M,t,size,mi,bm,place,lean=.25,space=1.,bold=.03,up=.0015,flip=False,align='CENTER'):   # raised lettering laid over a surface: place(u, v) -> point, in metres from the middle of the word
    bpy=M['bpy'];cu=bpy.data.curves.new('t','FONT');cu.body=t;cu.size=size;cu.align_x=align;cu.align_y='CENTER';cu.space_character=space;cu.offset=size*bold;cu.shear=lean;cu.resolution_u=2;o=bpy.data.objects.new('t',cu);bpy.context.scene.collection.objects.link(o);bpy.context.view_layer.update()
    me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(o);ok=[abs(v.co.y)<size*1.2 and abs(v.co.x)<size*len(t)*1.5 for v in me.vertices];V=[bm.verts.new(place(v.co.x,v.co.y)) if k else None for v,k in zip(me.vertices,ok)]   # very bold letters can throw single points far out
    for f in me.polygons:
        I=[V[i] for i in f.vertices]
        if None in I:continue
        try:bm.faces.new(I[::-1] if flip else I).material_index=mi
        except ValueError:pass
    bpy.data.meshes.remove(me)
