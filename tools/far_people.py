"""Lighter versions of the people who stand about (ppl0-5 in people.glb), for further away: game/assets/more/bystanders.glb.  Run it after people.py."""
import bpy,os
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../game/assets/')
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=A+'people.glb');keep=[]
for i in range(6):
    o=bpy.data.objects['ppl%d'%i];o.parent=None;o.name='ppl%dfar'%i;m=o.modifiers.new('d','DECIMATE');m.ratio=330/sum(len(p.vertices)-2 for p in o.data.polygons);bpy.context.view_layer.objects.active=o
    [x.select_set(x==o) for x in bpy.data.objects];bpy.ops.object.modifier_apply(modifier='d');keep.append(o)
for m in bpy.data.materials:
    for n in m.node_tree.nodes if m.node_tree else []:
        if n.type=='TEX_IMAGE':n.image=None
[x.select_set(x in keep) for x in bpy.data.objects];bpy.ops.export_scene.gltf(filepath=A+'more/bystanders.glb',use_selection=True,export_image_format='NONE',export_animations=False,export_skins=False)
print([(o.name,len(o.data.polygons)) for o in keep])
