"""Storybook 1.2: pose helpers, digit articulation and viewport tools."""
import math
from pathlib import Path
import bpy
import bpy.utils.previews
from mathutils import Vector, Quaternion, Matrix
from bpy.props import BoolProperty, EnumProperty
from . import core as c, designs as d

_preview = None
_items = []

def load_previews():
    global _preview, _items
    _preview = bpy.utils.previews.new()
    _items = []
    for i,(key, data) in enumerate(d.CAST.items()):
        path = Path(__file__).parent / 'previews' / (key+'.png')
        icon = _preview.load(key,str(path),'IMAGE').icon_id if path.is_file() else 0
        _items.append((key,data[0],data[0],icon,i))

def unload_previews():
    global _preview, _items
    if _preview is not None:
        bpy.utils.previews.remove(_preview)
        _preview = None
    _items = []

def character_items(self, context):
    return _items

def digit_points():
    for side,s in [('L',1),('R',-1)]:
        for j in range(4):
            y=-.034+j*.022;end=.847-abs(1.4-j)*.011
            yield f'finger{j+1}',side,[(s*.769,y,1.17),(s*.804,y-.003,1.17),(s*end,y-.004,1.163)]
        yield 'thumb',side,[(s*.745,-.037,1.158),(s*.766,-.058,1.139),(s*.788,-.064,1.143)]

def add_digits(rig, rigify):
    """Additional deform/pose bones follow the generated hand, no Rigify regeneration required."""
    c.active(rig)
    bpy.ops.object.mode_set(mode='EDIT')
    eb=rig.data.edit_bones; prefix='DEF-' if rigify else ''
    names=[]
    for digit,side,points in digit_points():
        parent=eb[prefix+'hand.'+side]
        for i in range(2):
            name=f'{prefix}{digit}.{i+1:02}.{side}'
            b=eb.new(name);b.head=points[i];b.tail=points[i+1];b.parent=parent
            b.use_connect=i==1;b.use_deform=True;b.align_roll(Vector((0,0,1)))
            names.append(name);parent=b
    bpy.ops.object.mode_set(mode='OBJECT')
    coll=rig.data.collections.get('Storybook Fingers') or rig.data.collections.new('Storybook Fingers')
    for name in names:
        b=rig.data.bones[name];coll.assign(b)
        b.color.palette='THEME04'
        rig.pose.bones[name].rotation_mode='XYZ'
    rig['sb_digits']=True

def digit_bones(rig, side=None):
    for b in rig.pose.bones:
        n=b.name.removeprefix('DEF-')
        if n.startswith(('finger','thumb.')) and (side is None or n.endswith('.'+side)):
            yield b

def grip(rig, side='L', amount=1.0):
    for b in digit_bones(rig,side):
        n=b.name.removeprefix('DEF-')
        # World-space downward curl, converted to local rest orientation.
        a=(.65 if n.startswith('thumb') else .85)*amount
        q=Quaternion((0,1 if side=='L' else -1,0),a)
        rest=b.bone.matrix_local.to_quaternion()
        b.rotation_mode='QUATERNION';b.rotation_quaternion=rest.inverted()@q@rest
    rig.update_tag()

def cast_rigs(context):
    return [o for o in context.scene.objects if o.type=='ARMATURE' and o.get('sb_character')]

def roots_for(rigs):
    return [bpy.data.objects.get(r.get('sb_root','')) for r in rigs]

def bounds(rigs):
    points=[]
    for r in roots_for(rigs):
        if r:
            for o in r.children_recursive:
                if o.type=='MESH':
                    points.extend(o.matrix_world@Vector(v) for v in o.bound_box)
    if not points: return None
    lo=Vector(tuple(min(p[i] for p in points) for i in range(3)))
    hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
    return lo,hi

def frame(context, rigs):
    bb=bounds(rigs)
    if not bb: return False
    lo,hi=bb
    for area in context.screen.areas if context.screen else []:
        if area.type=='VIEW_3D':
            space=area.spaces.active; rv=space.region_3d
            rv.view_location=(lo+hi)*.5
            rv.view_rotation=Quaternion((1,0,0),math.pi/2)
            rv.view_perspective='ORTHO'
            rv.view_distance=max(.8,(hi-lo).length*1.1)
    return True

class SB_OT_frame(bpy.types.Operator):
    bl_idname='storybook.frame';bl_label='Frame Character'
    all_cast:BoolProperty(default=False)
    def execute(self,context):
        from . import selected_rig
        rigs=cast_rigs(context) if self.all_cast else [selected_rig(context)]
        if not rigs or not rigs[0] or not frame(context,rigs):
            self.report({'WARNING'},'No character to frame');return {'CANCELLED'}
        return {'FINISHED'}

class SB_OT_clean_view(bpy.types.Operator):
    bl_idname='storybook.clean_view';bl_label='Toggle Clean View'
    def execute(self,context):
        areas=[a for a in context.screen.areas if a.type=='VIEW_3D'] if context.screen else []
        for a in areas:
            o=a.spaces.active.overlay
            show=not o.show_relationship_lines
            o.show_relationship_lines=show
            if hasattr(o,'show_bones'):o.show_bones=show
            o.show_extras=show
        return {'FINISHED'}

class SB_OT_play(bpy.types.Operator):
    bl_idname='storybook.play';bl_label='Play / Pause Animation'
    def execute(self,context):
        if bpy.app.background or not context.screen:return {'CANCELLED'}
        if context.screen.is_animation_playing:bpy.ops.screen.animation_cancel(restore_frame=False)
        else:bpy.ops.screen.animation_play()
        return {'FINISHED'}

class SB_OT_grip(bpy.types.Operator):
    bl_idname='storybook.grip';bl_label='Finger Pose';bl_options={'REGISTER','UNDO'}
    side:EnumProperty(items=[('L','Left',''),('R','Right','')])
    close:BoolProperty(default=True)
    @classmethod
    def poll(cls,context):
        from . import selected_rig
        r=selected_rig(context);return bool(r and r.get('sb_digits'))
    def execute(self,context):
        from . import selected_rig
        grip(selected_rig(context),self.side,1 if self.close else 0)
        return {'FINISHED'}

EXPRESSIONS={
    'NEUTRAL': (0,0,0,0,0,0),
    'HAPPY': (0,.9,.3,.45,0,0),
    'SURPRISED': (0,.1,1,.9,0,.25),
    'WORRIED': (.15,0,.65,.08,-.2,-.25),
    'SHY': (.4,.25,.2,0,-.6,-.35),
    'SLEEPY': (.78,0,0,0,0,-.5),
}
FACE_PROPS=('sb_blink','sb_smile','sb_brow','sb_mouth_open','sb_gaze_x','sb_gaze_z')

class SB_OT_expression(bpy.types.Operator):
    bl_idname='storybook.expression';bl_label='Facial Expression';bl_options={'REGISTER','UNDO'}
    expression:EnumProperty(items=[(k,k.title(),'') for k in EXPRESSIONS])
    @classmethod
    def poll(cls,context):
        from . import selected_rig
        return selected_rig(context) is not None
    def execute(self,context):
        from . import selected_rig
        r=selected_rig(context)
        for p,v in zip(FACE_PROPS,EXPRESSIONS[self.expression]):
            if p in r:r[p]=v
        r.update_tag();context.view_layer.update()
        return {'FINISHED'}

# Coordinates in the character's unscaled rest space; prop roots are originally at origin.
GRIP_ANCHORS={'BOY':(1.12,0,.77),'LIGHT':(1.08,0,1.10),
              'FISH':(1.10,0,.92),'KID':(1.08,0,.82),'POST':(1.10,0,1.14)}

class SB_OT_snap_prop(bpy.types.Operator):
    bl_idname='storybook.snap_prop';bl_label='Snap Prop to Left Hand';bl_options={'REGISTER','UNDO'}
    @classmethod
    def poll(cls,context):
        from . import selected_rig
        r=selected_rig(context);return bool(r and r.get('sb_character') in GRIP_ANCHORS)
    def execute(self,context):
        from . import selected_rig
        r=selected_rig(context);root=bpy.data.objects.get(r.get('sb_root',''))
        if not root:return {'CANCELLED'}
        props=[o for o in root.children_recursive if o.get('sb_held_prop')]
        name='DEF-hand.L' if r.get('sb_mode')=='Rigify' else 'hand.L'
        b=r.pose.bones.get(name)
        if not props or not b:return {'CANCELLED'}
        target=r.matrix_world @ b.head.lerp(b.tail,.48)
        for o in props:
            # Start from the placement transform, translate modeled grip to center of hand.
            world=root.matrix_world.copy()
            world.translation+=target-(world@Vector(GRIP_ANCHORS[r['sb_character']]))
            o.parent=r;o.parent_type='BONE';o.parent_bone=name;o.matrix_world=world
        if r.get('sb_digits'):grip(r,'L',.72)
        context.view_layer.update()
        return {'FINISHED'}

CLASSES=(SB_OT_frame,SB_OT_clean_view,SB_OT_play,SB_OT_grip,SB_OT_expression,SB_OT_snap_prop)
