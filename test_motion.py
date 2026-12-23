import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import storybook_characters as sb
from storybook_characters import motion
sb.register()
rigs=[o for o in bpy.context.scene.objects if o.type=='ARMATURE' and 'sb_character' in o]
assert len(rigs)==12
files=sorted(motion.MOTION_DIR.glob('*.json.gz'));assert len(files)==14,len(files)
for f in files:
 data=motion.read_clip(f)
 assert len(data['frames'])>0 and data['fps']>0 and 'Hips' in data['frames'][0]
 assert all(len(row['Head'])==4 for row in data['frames'])
 print('CLIP VALIDATED',f.name,len(data['frames']),data['fps'],flush=True)
clip=motion.read_clip(next(p for p in files if 'Walking_Left' in p.name))
for rig in rigs:
 sb.c.active(rig)
 a=motion.apply(bpy.context,rig,clip)
 assert a.frame_range[1]>1 and a.use_fake_user
 mapping=sb.controls(rig)
 bpy.context.scene.frame_set(1);q1={n:b.rotation_quaternion.copy() for n,b in mapping.items()}
 changes=[]
 for f in (max(2,bpy.context.scene.frame_end//3),max(2,bpy.context.scene.frame_end*2//3),bpy.context.scene.frame_end):
  bpy.context.scene.frame_set(f)
  changes.extend(1-abs(q1[n].dot(b.rotation_quaternion)) for n,b in mapping.items())
 assert max(changes)>.00001,(rig.name,max(changes))
 assert a.fcurves if hasattr(a,'fcurves') else True
 print('MOTION PASS',rig['sb_character'],a.name,a.frame_range[:],flush=True)
 sb.reset(rig)
# Test actual dance with a generated Rigify body.
boy=next(r for r in rigs if r['sb_character']=='BOY')
clip=motion.read_clip(next(p for p in files if 'Rumba' in p.name))
a=motion.apply(bpy.context,boy,clip)
bpy.context.view_layer.update()
hand=next(o for o in boy.children if o.name.startswith('Hand.L'))
def point():
 bpy.context.view_layer.update()
 o=hand.evaluated_get(bpy.context.evaluated_depsgraph_get());return o.matrix_world@o.data.vertices[0].co
bpy.context.scene.frame_set(1);p=point()
bpy.context.scene.frame_set(20);delta=(point()-p).length
assert delta>.005,delta
print('DANCE DEFORMATION PASS',a.name,delta,flush=True)
sb.reset(boy)
print('ALL MOTION TESTS PASSED',flush=True)
