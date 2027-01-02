"""Makes the distant ground of base.glb lighter: fewer triangles where it is flat, and fewer, larger pieces.  Run it after world.py has written a new base.glb:
python tools/thin.py game/assets/base.glb [share of the triangles to keep]"""
import sys,bpy,bmesh,numpy as np
from mathutils.bvhtree import BVHTree
F=sys.argv[1];KEEP=float(sys.argv[2]) if len(sys.argv)>2 else .36;SIZE=3200.
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=F)
D=bpy.data.objects;far=[o for o in D if o.type=='MESH' and o.name.startswith('far_') and o.name!='far_horizon']
if len(far)<60:sys.exit('already light: %d pieces'%len(far))
J=bmesh.new()
for o in far:me=o.data.copy();me.transform(o.matrix_world);J.from_mesh(me)
n0=len(J.faces);bmesh.ops.remove_doubles(J,verts=J.verts,dist=.01);old=BVHTree.FromBMesh(J);me=bpy.data.meshes.new('g');J.to_mesh(me);mat=far[0].data.materials[0];layer=far[0].data.color_attributes[0].name if far[0].data.color_attributes else None
o=D.new('g',me);bpy.context.scene.collection.objects.link(o);m=o.modifiers.new('d','DECIMATE');m.ratio=KEEP;bpy.context.view_layer.update();q=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
new=BVHTree.FromPolygons([v.co for v in q.vertices],[tuple(p.vertices) for p in q.polygons]);e=[]
for v in list(J.verts)[::7]:
    h=new.ray_cast(v.co+type(v.co)((0,0,400)),(0,0,-1));e.append(abs(h[0].z-v.co.z) if h[0] else np.nan)
e=np.array(e);print('triangles',n0,'->',len(q.polygons),'| height off by: half',round(float(np.nanmedian(e)),2),'95%',round(float(np.nanpercentile(e,95)),2),'99.5%',round(float(np.nanpercentile(e,99.5)),2),'most',round(float(np.nanmax(e)),2),'m, holes',int(np.isnan(e).sum()),'of',len(e))
# one mesh per large square; the smooth normals are those of the whole ground, so that no edge shows
q.shade_smooth();V=np.array([v.co for v in q.vertices]);N=np.array([v.normal for v in q.vertices]);T=np.array([tuple(p.vertices) for p in q.polygons]);mid=V[T].mean(1);key=np.floor(mid[:,:2]/SIZE).astype(int);ca=q.color_attributes[0] if len(q.color_attributes) else None
C=np.zeros((len(V),4))
if ca:
    for l in q.loops:C[l.vertex_index]=ca.data[l.index if ca.domain=='CORNER' else l.vertex_index].color
par=far[0].parent
for o_ in far:D.remove(o_)
D.remove(o)
for a,b in sorted({tuple(k) for k in key.tolist()}):
    t=T[(key==(a,b)).all(1)];u,iv=np.unique(t,return_inverse=True);me=bpy.data.meshes.new('far');me.from_pydata(V[u].tolist(),[],iv.reshape(-1,3).tolist());me.materials.append(mat);uv=me.uv_layers.new(name='UVMap')
    for l in me.loops:uv.data[l.index].uv=V[u[l.vertex_index],:2]/12
    if ca:
        c=me.color_attributes.new(layer,'BYTE_COLOR','POINT')
        for i,k in enumerate(u):c.data[i].color=C[k]
    me.shade_smooth();me.normals_split_custom_set_from_vertices(N[u].tolist());x=D.new('far_%d_%d'%(a+9,b+9),me);x.parent=par;bpy.context.scene.collection.objects.link(x)
bpy.ops.export_scene.gltf(filepath=F,export_format='GLB',export_yup=True,export_normals=True,export_animations=False,export_texcoords=True,export_vertex_color='ACTIVE');print('pieces',len(far),'->',len({tuple(k) for k in key.tolist()}))
