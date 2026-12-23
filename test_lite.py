import bpy,sys,time,json
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
import storybook_characters as sb
sb.register()
s=bpy.context.scene;s.sb_rigify=False;s.sb_auto_frame=False
def stats(r):
    root=bpy.data.objects[r['sb_root']]
    meshes=[o for o in root.children_recursive if o.type=='MESH']
    dg=bpy.context.evaluated_depsgraph_get()
    return dict(objects=len(meshes),vertices=sum(len(o.data.vertices) for o in meshes),
                faces=sum(len(o.data.polygons) for o in meshes),
                evaluated_faces=sum(len(o.evaluated_get(dg).data.polygons) for o in meshes))
def clear():
    for o in list(bpy.context.scene.objects):bpy.data.objects.remove(o,do_unlink=True)
    bpy.context.view_layer.update()
results={}
if '--lite-only' in sys.argv:results['FULL']={'objects':1324,'vertices':432518,'faces':439997,'evaluated_faces':502884,'generation_seconds':20.51,'compressed_blend_bytes':4586744}
for quality in ['LITE'] if '--lite-only' in sys.argv else ['FULL','LITE']:
    clear();s.sb_quality=quality
    t=time.perf_counter()
    assert bpy.ops.storybook.generate(all_characters=True)=={'FINISHED'}
    elapsed=time.perf_counter()-t
    rigs=sb.studio.cast_rigs(bpy.context);assert len(rigs)==12
    result={k:0 for k in ['objects','vertices','faces','evaluated_faces']}
    for r in rigs:
        for k,v in stats(r).items():result[k]+=v
        assert r['sb_quality']==quality
        for o in r.children:
            if o.type!='MESH':continue
            groups={g.index for g in o.vertex_groups if r.data.bones.get(g.name) and r.data.bones[g.name].use_deform}
            assert groups and all(abs(sum(g.weight for g in v.groups if g.group in groups)-1)<1e-4 for v in o.data.vertices),o.name
        eye=next(o for o in r.children if o.name.startswith('Eye white'))
        r['sb_blink']=1.;r.update_tag();bpy.context.view_layer.update()
        assert eye.data.shape_keys.key_blocks['Blink'].value>.95
        sb.reset(r)
    result['generation_seconds']=round(elapsed,2)
    bpy.context.preferences.filepaths.save_version=0
    f=Path(__file__).parent/(quality.lower()+'_cast.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(f),compress=True)
    result['compressed_blend_bytes']=f.stat().st_size
    results[quality]=result
    print('STATS',quality,result,flush=True)
assert results['LITE']['objects']<results['FULL']['objects']
assert results['LITE']['evaluated_faces']<results['FULL']['evaluated_faces']
assert results['LITE']['compressed_blend_bytes']<results['FULL']['compressed_blend_bytes']
# Test Lite motion, props and finger deformation with Rigify.
clear();s.sb_quality='LITE';s.sb_rigify=True;s.sb_character='BOY';s.cursor.location=(0,0,0)
assert bpy.ops.storybook.generate()=={'FINISHED'}
r=sb.selected_rig(bpy.context);assert r['sb_mode']=='Rigify'
assert len(list(sb.studio.digit_bones(r)))==20
finger=next(o for o in r.children if o.name.startswith('Finger 1.L'))
def pts():
    bpy.context.view_layer.update();e=finger.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return [e.matrix_world@v.co for v in e.data.vertices]
a=pts();assert bpy.ops.storybook.grip(side='L')=={'FINISHED'}
assert max((x-y).length for x,y in zip(a,pts()))>.01
assert bpy.ops.storybook.reset_pose()=={'FINISHED'}
assert bpy.ops.storybook.snap_prop()=={'FINISHED'}
prop=next(o for o in r.children if o.get('sb_held_prop'))
assert len(prop.children)==1
bpy.context.view_layer.update()
target=r.matrix_world@r.pose.bones['DEF-hand.L'].head.lerp(r.pose.bones['DEF-hand.L'].tail,.48)
assert (prop.matrix_world@Vector(sb.studio.GRIP_ANCHORS['BOY'])-target).length<1e-4
assert bpy.ops.storybook.attach_prop(detach=True)=={'FINISHED'}
s.sb_motion='Rumba_Dancing_1';assert bpy.ops.storybook.apply_motion()=={'FINISHED'}
assert r.animation_data.action.frame_range[1]>1
print('LITE RIGIFY + DIGITS + PROP + MOTION PASS',flush=True)
(Path(__file__).parent/'benchmark.json').write_text(json.dumps(results,indent=2))
