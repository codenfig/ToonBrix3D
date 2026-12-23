import sys,bpy,json
quality=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'SAFE'
assert quality in {'SAFE','FULL'}
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
import storybook_characters as sb
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
sb.register()
for i,key in enumerate(sb.d.CAST):
    r=sb.build_character(bpy.context,key,((i%4)*5,(i//4)*4,0),False,quality)
    root=r.parent
    assert root and root.get('sb_character_root')==key
    col=next(c for c in root.users_collection if c.name.startswith('Storybook'))
    col.name='SB_ASSET_'+key
    print('BAKED',key,len(col.all_objects),flush=True)
bpy.ops.object.select_all(action='DESELECT')
# Front view for opening standalone, all cast visible.
from mathutils import Quaternion
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active;space.shading.color_type='MATERIAL';space.overlay.show_extras=False
            rv=space.region_3d;rv.view_rotation=Quaternion((1,0,0),1.25);rv.view_distance=22;rv.view_location=(7.5,4,1);rv.view_perspective='ORTHO'
bpy.context.preferences.filepaths.save_version=0
out=base/'storybook_characters/assets'/('Storybook_Cast_Enhanced.blend' if quality=='FULL' else 'Storybook_Cast.blend')
out.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
