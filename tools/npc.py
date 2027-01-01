"""The vehicles the player can choose, once more for the traffic: a light one with turning wheels, and one piece for the distance.
Made from the finished models, so run it after models.py:  python tools/npc.py game/assets   -> more/npc.glb
Names: npc_tiago with npc_tiago_body and npc_tiago_w0 ..., npc_tiagofar."""
import bpy,bmesh,sys,math
A=sys.argv[1]+'/';SC=None
# triangles of the body, of a wheel, of the far one
WANT=dict(indigo=(7400,380,1500),tiago=(7400,380,1500),maruti=(7400,400,1500),alto=(7400,380,1500),dmax=(7800,420,1700),xuv=(7600,420,1600),meteor=(6800,620,1500),speed400=(6800,620,1500),ntorq=(5600,520,1300))
NEAR={'autoblack':'dark','rim':'chrome','plate':'stripe','seat':'dark','ambred':'tail','gold':'chrome','engine':'dark'}   # fewer materials: each of them is one more thing to draw
WHEEL={'rim':'chrome','autoblack':'dark'}
FAR={**NEAR,'helmet':'dark','tyre':'dark','clear':'glass','rim':'chrome','amber':'tail','lamp':'stripe'}
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True);SC=bpy.context.scene.collection
    for f in('models.glb','more/more.glb'):bpy.ops.import_scene.gltf(filepath=A+f)
    bpy.context.view_layer.update();old=list(bpy.data.objects);M={m.name:m for m in bpy.data.materials}
    def mat(n):
        if n not in M:M[n]=bpy.data.materials.new(n)
        return M[n]
    def empty(n):o=bpy.data.objects.new(n,None);SC.objects.link(o);return o
    def piece(name,parts,inv,same,want,parent,at,tiny=0.,near=False):   # parts in one mesh, with fewer materials and triangles
        J=bmesh.new();names=[]
        for o in parts:
            me=o.data.copy();me.transform(inv@o.matrix_world);own=[same.get(m.name.split('.')[0],m.name.split('.')[0]) for m in me.materials];[names.append(k) for k in own if k not in names]
            me.polygons.foreach_set('material_index',[names.index(own[p.material_index]) for p in me.polygons]);J.from_mesh(me);bpy.data.meshes.remove(me)
        bmesh.ops.remove_doubles(J,verts=J.verts,dist=.0015)
        keep={i for i,k in enumerate(names) if k in('tail','glass','chrome','lamp','amber','stripe')}
        if near:   # the gaps round the doors cannot be seen in the traffic: painted over
            pa,da=names.index('paint'),names.index('dark')
            for _ in range(2):
                by=[{f.material_index for f in v.link_faces} for v in J.verts];J.verts.index_update();gap=[f for f in J.faces if f.material_index==da and all(pa in by[v.index] and not by[v.index]&keep for v in f.verts)]
                for f in gap:f.material_index=pa
            bmesh.ops.split_edges(J,edges=[e for e in J.edges if len({f.material_index for f in e.link_faces})>1])   # the outline of an open edge is kept, that of a colour is not
        if tiny:   # letters, screws and the like go first: they would only eat up the triangles
            seen=set();gone=[]
            for v in J.verts:
                if v in seen:continue
                st=[v];seen.add(v);isl=[]
                while st:
                    q=st.pop();isl.append(q)
                    for e in q.link_edges:
                        w=e.other_vert(q)
                        if w not in seen:seen.add(w);st.append(w)
                b=[max(q.co[i] for q in isl)-min(q.co[i] for q in isl) for i in range(3)]
                if max(b)<tiny:gone+=isl
            bmesh.ops.delete(J,geom=gone,context='VERTS')
        me=bpy.data.meshes.new(name);J.to_mesh(me);J.free();[me.materials.append(mat(k)) for k in names];[me.uv_layers.remove(u) for u in list(me.uv_layers)]   # none of these materials has a picture
        o=bpy.data.objects.new(name,me);SC.objects.link(o);o.parent=parent;o.location=at;t=sum(len(p.vertices)-2 for p in me.polygons);
        m=o.modifiers.new('d','DECIMATE');m.ratio=min(1,want/max(t,1));m.use_collapse_triangulate=True
        bpy.context.view_layer.update();new=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));o.modifiers.clear();o.data=new;new.name=name
        for a in list(new.attributes):
            if a.name=='custom_normal':new.attributes.remove(a)
        new.validate();new.shade_smooth();new.set_sharp_from_angle(angle=math.radians(44));return t,sum(len(p.vertices)-2 for p in new.polygons),len(names)
    for n,(wb,ww,wf) in WANT.items():
        r=bpy.data.objects[n];inv=r.matrix_world.inverted();L=[o for o in r.children_recursive if o.type=='MESH' and len(o.data.polygons)];W=[o for o in L if o.name.startswith(n+'_w')];B=[o for o in L if o not in W];q=empty('npc_'+n)
        s=[piece(f'npc_{n}_body',B,inv,NEAR,wb,q,(0,0,0),.03,True)]
        for i,o in enumerate(sorted(W,key=lambda o:o.name)):x=inv@o.matrix_world;s.append(piece(f'npc_{n}_w{i}',[o],x.inverted()@inv,WHEEL,ww,q,x.translation,.02))
        f=empty(f'npc_{n}far');s.append(piece(f'npc_{n}far_body',L,inv,FAR,wf,f,(0,0,0),.07));print(n,s)
    for o in bpy.data.objects:o.select_set(o not in old)
    bpy.ops.export_scene.gltf(filepath=A+'more/npc.glb',export_format='GLB',export_yup=True,use_selection=True)
main()
