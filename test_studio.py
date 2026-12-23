"""Install ZIP in a fresh Blender user profile; validate new operators and deformation."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
p=Path(__file__).parent
zip_path=p/('storybook_characters_public.zip' if '--public' in sys.argv else 'storybook_characters_v1_3_lite.zip')
if '--public' in sys.argv and not zip_path.exists():zip_path=p/'dist'/'storybook_characters.zip'
bpy.ops.preferences.addon_install(filepath=str(zip_path),overwrite=True)
assert bpy.ops.preferences.addon_enable(module='storybook_characters')=={'FINISHED'}
import storybook_characters as sb
assert sb.bl_info['version']==(1,3,0)
assert len(sb.studio.character_items(None,bpy.context))==12
public='--public' in sys.argv
assert len(sb.motion.clip_items(None,bpy.context))==(1 if public else 14)
if public:assert sb.motion.clip_items(None,bpy.context)[0][0]=='NONE'
s=bpy.context.scene;s.sb_character='BOY';s.sb_rigify=False
assert bpy.ops.storybook.generate()=={'FINISHED'}
r=sb.selected_rig(bpy.context);assert r['sb_mode']=='Fallback FK'
assert len(list(sb.studio.digit_bones(r)))==20
assert len(r.children)>20
assert r['sb_quality']=='LITE'
f=next(o for o in r.children if o.name.startswith('Finger 1.L'))
def points(o):
    bpy.context.view_layer.update();e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return [e.matrix_world@v.co for v in e.data.vertices]
a=points(f);assert bpy.ops.storybook.grip(side='L')=={'FINISHED'}
b=points(f);assert max((x-y).length for x,y in zip(a,b))>.015
assert bpy.ops.storybook.grip(side='L',close=False)=={'FINISHED'}
assert max((x-y).length for x,y in zip(a,points(f)))<1e-4
assert bpy.ops.storybook.expression(expression='SURPRISED')=={'FINISHED'}
mouth=next(o for o in r.children if o.name.startswith('Mouth interior'))
assert mouth.data.shape_keys.key_blocks['Mouth opening'].value>.8
eye=next(o for o in r.children if o.name.startswith('Iris'))
assert abs(eye.data.shape_keys.key_blocks['Gaze vertical'].value-.25)<1e-4
assert bpy.ops.storybook.reset_pose()=={'FINISHED'}
assert bpy.ops.storybook.snap_prop()=={'FINISHED'}
prop=next(o for o in r.children if o.get('sb_held_prop'))
bpy.context.view_layer.update()
target=r.matrix_world @ r.pose.bones['hand.L'].head.lerp(r.pose.bones['hand.L'].tail,.48)
assert (prop.matrix_world@Vector(sb.studio.GRIP_ANCHORS['BOY'])-target).length<1e-4
assert bpy.ops.storybook.attach_prop(detach=True)=={'FINISHED'}
for preset,_,_ in sb.PRESETS:
    assert bpy.ops.storybook.preset(kind=preset)=={'FINISHED'}
    assert r.animation_data.action.frame_range[1]>1
assert bpy.ops.storybook.reset_pose()=={'FINISHED'}
if not public:
    s.sb_in_place=True;s.sb_motion='Walking_Left_Turn_1'
    assert bpy.ops.storybook.apply_motion()=={'FINISHED'}
    s.frame_set(20)
    hips=sb.controls(r)['Hips']
    world=hips.bone.matrix_local.to_quaternion()@hips.location
    assert abs(world.x)<1e-5 and abs(world.y)<1e-5
    assert bpy.ops.storybook.reset_pose()=={'FINISHED'}
root=bpy.data.objects[r['sb_root']];sb.c.active(root);assert sb.selected_rig(bpy.context)==r
assert bpy.ops.storybook.frame()=={'FINISHED'}
assert bpy.ops.storybook.clean_view()=={'FINISHED'}
print('FALLBACK, THUMBNAILS, FACE SHAPES, DIGIT DEFORMATION, GRIP SNAP, SIX PRESETS, IN-PLACE MOTION, FRAME PASSED (motion skipped for public ZIP)',flush=True)
s.sb_rigify=True;s.cursor.location=(4,0,0)
assert bpy.ops.storybook.generate()=={'FINISHED'}
r=sb.selected_rig(bpy.context);assert r['sb_mode']=='Rigify'
assert len(list(sb.studio.digit_bones(r)))==20
f=next(o for o in r.children if o.name.startswith('Finger 1.L'))
a=points(f);assert bpy.ops.storybook.grip(side='L')=={'FINISHED'}
assert max((x-y).length for x,y in zip(a,points(f)))>.015
assert bpy.ops.storybook.reset_pose()=={'FINISHED'}
assert bpy.ops.storybook.snap_prop()=={'FINISHED'}
print('RIGIFY FINGER DEFORMATION AND PROP SNAP PASSED',flush=True)
assert bpy.ops.preferences.addon_disable(module='storybook_characters')=={'FINISHED'}
assert bpy.ops.preferences.addon_enable(module='storybook_characters')=={'FINISHED'}
print('DISABLE/REENABLE PASSED',flush=True)
