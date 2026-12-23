"""Low-overhead geometry consolidation for newly generated characters."""
import bpy
from collections import defaultdict
from . import core as c

# Face objects have independent drivers; the sculpt carries a skin-tint attribute.
KEEP=('Eye white','Iris','Pupil','Eye sparkle','Eyelid','Upper lash',
      'Sculpted eyebrow','Brow','Sleepy brow','Worried brow','Beak',
      'Mouth','Small shy smile','Lower lip','Sculpted face')

def read_group(objects):
    vertices=[];faces=[];styles=[];materials=[];lookup={}
    for o in objects:
        m=o.data
        mat=o.matrix_world.copy()
        off=len(vertices)
        vertices.extend(mat@v.co for v in m.vertices)
        indices=[]
        for material in m.materials:
            if material not in lookup:
                lookup[material]=len(materials);materials.append(material)
            indices.append(lookup[material])
        for f in m.polygons:
            faces.append(tuple(off+i for i in f.vertices))
            styles.append((indices[f.material_index] if indices else 0,f.use_smooth))
    return vertices,faces,styles,materials

def write_group(objects,name,collection,data,parent=None):
    vertices,faces,styles,materials=data
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces);mesh.update()
    for m in materials:
        if m:mesh.materials.append(m)
    for f,(i,smooth) in zip(mesh.polygons,styles):
        f.material_index=i;f.use_smooth=smooth
    merged=bpy.data.objects.new(name,mesh);collection.objects.link(merged)
    if parent:
        merged.parent=parent
        merged.matrix_parent_inverse=parent.matrix_world.inverted()
    merged['sb_lite_parts']=len(objects)
    for o in objects:
        old=o.data
        bpy.data.objects.remove(o,do_unlink=True)
        if old.users==0:bpy.data.meshes.remove(old)
    return merged

def consolidate():
    """Merge static parts per deform region and collection; retain animated face and props."""
    bpy.context.view_layer.update()
    groups=defaultdict(list);keep=[]
    for o,zone in c.skin_parts:
        if o.name.startswith(KEEP) or o.modifiers:
            keep.append((o,zone));continue
        groups[(o.users_collection[0],zone)].append(o)
    pending=[]
    for (col,zone),objects in groups.items():
        if len(objects)==1:
            keep.append((objects[0],zone))
            continue
        pending.append((objects,objects[0].name+' | Lite',col,zone,None,read_group(objects)))
    for root in list(c.prop.objects):
        if root.get('sb_held_prop'):
            objects=[o for o in root.children if o.type=='MESH' and not o.modifiers]
            if len(objects)>1:
                pending.append((objects,root.name+' | mesh',c.prop,None,root,read_group(objects)))
    # Finish all geometry reads before changing or removing objects.
    for objects,name,col,zone,parent,data in pending:
        merged=write_group(objects,name,col,data,parent)
        if zone:keep.append((merged,zone))
    c.skin_parts=keep
    bpy.context.view_layer.update()
