import bpy,sys,os,glob
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import storybook_characters as sb
sb.register()
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
print('REGISTERED',flush=True)
assert bpy.ops.storybook.generate(all_characters=True)=={'FINISHED'}
rigs=[o for o in bpy.context.scene.objects if o.type=='ARMATURE' and 'sb_character' in o]
assert len(rigs)==12,len(rigs)
for r in rigs:
 key=r['sb_character'];meshes=[o for o in r.children if o.type=='MESH']
 for o in meshes:
  valid={g.index for g in o.vertex_groups if r.data.bones.get(g.name) and r.data.bones[g.name].use_deform}
  assert valid and all(abs(sum(g.weight for g in v.groups if g.group in valid)-1)<1e-4 for v in o.data.vertices),o.name
 assert meshes
 assert r['sb_mode']==('Animal FK' if key in sb.d.ANIMALS else 'Rigify'),(key,r['sb_mode'])
 assert len(sb.controls(r))>=10,(key,list(sb.controls(r)))
 eye=next(o for o in meshes if o.name.startswith('Eye white'))
 r['sb_blink']=1.;r.update_tag();bpy.context.view_layer.update()
 assert eye.data.shape_keys.key_blocks['Blink'].value>.95,(key,eye.data.shape_keys.key_blocks['Blink'].value)
 sb.reset(r);bpy.context.view_layer.update()
 a=sb.preset(bpy.context,r,'WAVE');assert a.frame_range[1]>=49
 sb.reset(r);assert r.animation_data.action is None
 print('PASS',key,r['sb_mode'],len(r.data.bones),len(meshes),'controls',list(sb.controls(r)),flush=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).parent/'pack_test.blend'))
print('ALL 12 PASSED',flush=True)
