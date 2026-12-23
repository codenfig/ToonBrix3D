"""Storybook Characters | one-click original procedural cast."""
bl_info={"name":"Storybook Characters","author":"ToonBrix3D","version":(1,1,0),"blender":(4,3,0),"location":"3D View > Sidebar > Storybook","description":"Generate twelve rigged storybook characters and retarget body motions","category":"Animation"}
import bpy, math
from mathutils import Vector, Matrix, Quaternion
from bpy.props import EnumProperty, BoolProperty, StringProperty
from . import core as c, designs as d

LABELS=[(key,v[0],v[0]) for key,v in d.CAST.items()]
ACCESSORY={'BOY':'Umbrella','GIRL':'Glowing scarf','SHOP':'Round glasses & apron','LIGHT':'Lantern','DOG':'Red collar','CAT':'Tiny hat','FISH':'Bucket','BAKER':'Flour apron','KID':'Magnifying glass','OWL':'Knitted sweater','POST':'Letter satchel','GIANT':'Flower crown'}

def setup_face(rig, parts):
    for prop,desc in [('sb_blink','Close both eyes'),('sb_smile','Increase smile curve')]:
        rig[prop]=0.0;rig.id_properties_ui(prop).update(min=0,max=1,soft_min=0,soft_max=1,description=desc)
    for o,zone in parts:
        if o.name.startswith(('Eye white','Iris','Pupil','Eye sparkle')):
            prop='sb_blink';name='Blink'
            o.shape_key_add(name='Basis');k=o.shape_key_add(name=name)
            for v in k.data: v.co.z*=.06
        elif o.name.startswith(('Eyelid upper','Eyelid lower','Upper lash')):
            prop='sb_blink';name='Blink contour'
            o.shape_key_add(name='Basis');k=o.shape_key_add(name=name)
            for v in k.data:
                w=o.matrix_world@v.co;w.z=1.585+(w.z-1.585)*.08;v.co=o.matrix_world.inverted()@w
        elif o.name.startswith('Beak'):
            prop='sb_smile';name='Beak expression'
            o.shape_key_add(name='Basis');k=o.shape_key_add(name=name)
            for v in k.data: v.co.z*=1.3
        elif o.name.startswith(('Mouth','Small shy smile','Lower lip')):
            prop='sb_smile';name='Smile'
            o.shape_key_add(name='Basis');k=o.shape_key_add(name=name)
            for v in k.data:
                w=o.matrix_world@v.co;w.z+=.035*min(1,(abs(w.x)/.065)**2);v.co=o.matrix_world.inverted()@w
        else:continue
        f=k.driver_add('value');drv=f.driver;drv.type='AVERAGE'
        var=drv.variables.new();var.name='expression';var.type='SINGLE_PROP'
        var.targets[0].id=rig;var.targets[0].data_path='["'+prop+'"]'

def build_character(context,key,offset=(0,0,0),use_rigify=True):
    if context.object and context.object.mode!='OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    c.scene=context.scene;c.label=d.CAST[key][0]
    c.root_col=bpy.data.collections.new('Storybook • '+c.label)
    c.scene.collection.children.link(c.root_col)
    c.body=c.collection('Meshes • '+c.label);c.rig_col=c.collection('Rig • '+c.label);c.prop=c.collection('Accessories • '+c.label)
    c.skin_parts=[];c.specs=c.skeleton_specs()
    if key in {'DOG','CAT'}:
        c.specs['tail.001']=((0,.17,.74),(0,.40,.87),'spine')
        c.specs['tail.002']=((0,.40,.87),(0,.53,1.11),'tail.001')
    before=set(c.scene.objects)
    d.build(key)
    if key not in d.ANIMALS and use_rigify:
        try:
            rig=c.rigify_armature();mode='Rigify'
        except Exception as e:
            print('Storybook Rigify fallback:',repr(e))
            if context.object and context.object.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
            for o in list(c.root_col.all_objects):
                if o.type=='ARMATURE':bpy.data.objects.remove(o,do_unlink=True)
            # Remove any newly generated orphan armature not yet moved into the character collection.
            for o in list(c.scene.objects):
                if o not in before and o.type=='ARMATURE':bpy.data.objects.remove(o,do_unlink=True)
            rig=c.simple_armature();mode='Fallback FK'
    else:
        rig=c.simple_armature();mode='Animal FK' if key in d.ANIMALS else 'Fallback FK'
    c.bind(rig)
    setup_face(rig,c.skin_parts)
    # Character root keeps rig, metarig, and separate props together.
    root=bpy.data.objects.new(c.label+' | placement',None);c.root_col.objects.link(root);root.empty_display_type='PLAIN_AXES';root.empty_display_size=.12
    for o in list(c.root_col.all_objects):
        if o!=root and not o.parent: o.parent=root
    _,_,_,_,_,h,w=d.CAST[key];root.scale=(h*w,h,h);root.location=offset
    # Expose head and tail/wing roles on generated rigs.
    rig['sb_character']=key;rig['sb_mode']=mode;rig['sb_accessory']=ACCESSORY[key];rig['sb_root']=root.name
    root['sb_character_root']=key
    for o in c.root_col.all_objects:
        if o.type=='ARMATURE' and o!=rig: o.hide_set(True);o.hide_render=True
    rig.show_in_front=True
    # Preserve Rigify's rest skeleton; mark props and meshes for selection and verification.
    for o,z in c.skin_parts:o['sb_zone']=z
    context.view_layer.update()
    c.active(rig)
    print('STORYBOOK GENERATED',key,mode,flush=True)
    return rig

def build_all(context,use_rigify=True):
    origin=context.scene.cursor.location.copy()
    return [build_character(context,k,origin+Vector(((i%4)*5,(i//4)*4,0)),use_rigify) for i,k in enumerate(d.CAST)]

def selected_rig(context):
    o=context.object
    while o:
        if o.type=='ARMATURE' and 'sb_character' in o:return o
        o=o.parent
    return None

def archive_action(rig):
    if rig.animation_data and rig.animation_data.action:
        rig.animation_data.action.use_fake_user=True;rig.animation_data.action=None

def reset(rig,detach=True):
    if detach: archive_action(rig)
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    for p in ['sb_blink','sb_smile']:rig[p]=0.0
    rig.update_tag()

def set_fk(rig,enabled=True,keyframe=None):
    for b in rig.pose.bones:
        for k in list(b.keys()):
            if k in ('IK_FK','IK-FK'):
                b[k]=1.0 if enabled else 0.0
                if keyframe is not None:b.keyframe_insert(data_path='["'+k+'"]',frame=keyframe)

def controls(rig):
    # Source Mixamo semantic names -> target pose bones, parent-first ordering.
    rg=rig['sb_mode']=='Rigify'
    out={'Hips':'hips' if rg else 'spine','Spine':'spine_fk.001' if rg else 'spine.001',
         'Spine1':'spine_fk.002' if rg else 'spine.002','Spine2':'chest' if rg else 'spine.003',
         'Neck':'neck' if rg else 'spine.004','Head':'head' if rg else 'spine.006'}
    for part,s in [('Left','L'),('Right','R')]:
        for src,tgt in [('Shoulder','shoulder'),('Arm','upper_arm'),('ForeArm','forearm'),('Hand','hand'),('UpLeg','thigh'),('Leg','shin'),('Foot','foot'),('ToeBase','toe')]:
            out[part+src]=tgt+('_fk' if rg and tgt not in {'shoulder'} else '')+'.'+s
    return {src:rig.pose.bones.get(name) for src,name in out.items() if rig.pose.bones.get(name)}

def preset(context,rig,kind):
    reset(rig);rig.animation_data_create()
    if kind in ('WALK','WAVE'):set_fk(rig,True,1)
    else:set_fk(rig,False,1)
    m=controls(rig);frames=[1,13,25,37,49]
    for i,frame in enumerate(frames):
        phase=i*math.pi/2
        for name,b in m.items():
            b.rotation_mode='XYZ';b.rotation_euler=(0,0,0)
            if name=='Head':b.rotation_euler.y=.08*math.sin(phase)
            if kind=='WAVE' and name=='RightArm': b.rotation_euler.x=.28
            if kind=='WAVE' and name=='RightForeArm': b.rotation_euler.x=.55+.25*math.sin(phase)
            if kind=='WALK':
                direction=1 if name.startswith('Left') else -1
                if name.endswith('UpLeg'):b.rotation_euler.x=.28*direction*math.sin(phase)
                if name.endswith('Leg') and not name.endswith('UpLeg'):b.rotation_euler.x=.24*max(0,direction*math.cos(phase))
                if name.endswith('Arm') and not name.endswith('ForeArm'):b.rotation_euler.x=-.28*direction*math.sin(phase)
            b.keyframe_insert(data_path='rotation_euler',frame=frame,group=name)
        if rig['sb_character'] in ('DOG','CAT'):
            b=rig.pose.bones.get('tail.001');b.rotation_mode='XYZ';b.rotation_euler.z=.30*math.sin(phase);b.keyframe_insert(data_path='rotation_euler',frame=frame)
        rig['sb_blink']=1. if i==2 and kind=='IDLE' else 0.;rig.keyframe_insert(data_path='["sb_blink"]',frame=frame)
    a=rig.animation_data.action;a.name= d.CAST[rig['sb_character']][0]+' • '+kind.title();a.use_fake_user=True
    context.scene.frame_start=1;context.scene.frame_end=49;context.scene.frame_set(1)
    return a

class SB_OT_generate(bpy.types.Operator):
    bl_idname='storybook.generate';bl_label='Generate Character';bl_options={'REGISTER','UNDO'}
    all_characters:BoolProperty(default=False)
    def execute(self,context):
        try:
            rigs=build_all(context,context.scene.sb_rigify) if self.all_characters else [build_character(context,context.scene.sb_character,context.scene.cursor.location.copy(),context.scene.sb_rigify)]
            fallback=sum(r['sb_mode']=='Fallback FK' for r in rigs)
            self.report({'WARNING'} if fallback else {'INFO'},f'Created {len(rigs)} character(s); {fallback} FK fallback(s)')
            return {'FINISHED'}
        except Exception as exc:
            import traceback;traceback.print_exc()
            self.report({'ERROR'},str(exc));return {'CANCELLED'}

class SB_OT_reset(bpy.types.Operator):
    bl_idname='storybook.reset_pose';bl_label='Reset Rest Pose';bl_description='Detach active action (preserved as a datablock) and clear transforms';bl_options={'REGISTER','UNDO'}
    @classmethod
    def poll(cls,context):return selected_rig(context) is not None
    def execute(self,context):reset(selected_rig(context));context.view_layer.update();return {'FINISHED'}

class SB_OT_preset(bpy.types.Operator):
    bl_idname='storybook.preset';bl_label='Create Animation Preset';bl_options={'REGISTER','UNDO'}
    kind:EnumProperty(items=[('IDLE','Idle',''),('WAVE','Wave / flap',''),('WALK','Walk in place','')])
    @classmethod
    def poll(cls,context):return selected_rig(context) is not None
    def execute(self,context):preset(context,selected_rig(context),self.kind);return {'FINISHED'}

class SB_OT_attach(bpy.types.Operator):
    bl_idname='storybook.attach_prop';bl_label='Parent Held Prop to Hand';bl_description='Preserve world transform; reposition prop for grip manually';bl_options={'REGISTER','UNDO'}
    detach:BoolProperty(default=False)
    @classmethod
    def poll(cls,context):return selected_rig(context) is not None
    def execute(self,context):
        rig=selected_rig(context);root=bpy.data.objects.get(rig['sb_root'])
        if not root: return {'CANCELLED'}
        props=[o for o in root.children_recursive if o.get('sb_held_prop')]
        if not props:self.report({'INFO'},'No independent held prop on this character');return {'CANCELLED'}
        for o in props:
            world=o.matrix_world.copy();o.parent=root if self.detach else rig
            o.parent_type='OBJECT' if self.detach else 'BONE'
            if not self.detach:o.parent_bone='DEF-hand.R' if rig['sb_mode']=='Rigify' else 'hand.R'
            o.matrix_world=world
        return {'FINISHED'}

from . import motion
class SB_PT_panel(bpy.types.Panel):
    bl_label='Storybook Characters';bl_idname='SB_PT_panel';bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='Storybook'
    def draw(self,context):
        l=self.layout;s=context.scene
        l.prop(s,'sb_character',text='Character');l.label(text=ACCESSORY[s.sb_character])
        l.prop(s,'sb_rigify',text='Generate Rigify for humans')
        l.operator('storybook.generate',icon='ARMATURE_DATA').all_characters=False
        l.operator('storybook.generate',text='Generate All 12',icon='GROUP').all_characters=True
        r=selected_rig(context)
        if not r:l.label(text='Select a Storybook rig or mesh to pose');return
        b=l.box();b.label(text=d.CAST[r['sb_character']][0]+' · '+r['sb_mode']);b.operator('storybook.reset_pose',icon='LOOP_BACK')
        b.prop(r,'["sb_blink"]',text='Blink');b.prop(r,'["sb_smile"]',text='Beak expression' if r['sb_character']=='OWL' else 'Smile')
        row=b.row(align=True)
        for kind,title in [('IDLE','Idle'),('WAVE','Wave'),('WALK','Walk')]:row.operator('storybook.preset',text=title).kind=kind
        b.operator('storybook.attach_prop');b.operator('storybook.attach_prop',text='Detach Held Prop').detach=True
        b=l.box();b.label(text='Motion Library')
        b.prop(s,'sb_motion')
        b.operator('storybook.apply_motion',icon='ACTION').all_characters=False
        b.operator('storybook.apply_motion',text='Apply Motion to All Cast',icon='ACTION').all_characters=True
        b.operator('storybook.import_motion',icon='IMPORT')
        b.label(text='Body-only Mixamo retargeting')

CLASSES=(SB_OT_generate,SB_OT_reset,SB_OT_preset,SB_OT_attach,motion.SB_OT_apply,motion.SB_OT_import,SB_PT_panel)
def register():
    for cls in CLASSES:bpy.utils.register_class(cls)
    bpy.types.Scene.sb_character=EnumProperty(items=LABELS)
    bpy.types.Scene.sb_rigify=BoolProperty(default=True)
    bpy.types.Scene.sb_motion=EnumProperty(items=motion.clip_items)
def unregister():
    for name in ('sb_character','sb_rigify','sb_motion'):delattr(bpy.types.Scene,name)
    for cls in reversed(CLASSES):bpy.utils.unregister_class(cls)
