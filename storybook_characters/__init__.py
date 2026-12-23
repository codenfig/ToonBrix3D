"""Storybook Characters | one-click original procedural cast."""
bl_info={"name":"Storybook Characters","author":"ToonBrix3D","version":(1,7,0),"blender":(4,3,0),"location":"3D View > Sidebar > Storybook","description":"Twelve rigged storybook characters without standalone props","category":"Animation"}
import bpy, math, tempfile, os
from pathlib import Path
from datetime import datetime
from mathutils import Vector, Matrix, Quaternion
from bpy.props import EnumProperty, BoolProperty, StringProperty, BoolVectorProperty
from . import core as c, designs as d, studio, lite

LABELS=[(key,v[0],v[0]) for key,v in d.CAST.items()]
ACCESSORY={'BOY':'Umbrella','GIRL':'Glowing scarf','SHOP':'Round glasses & apron','LIGHT':'Lantern','DOG':'Red collar','CAT':'Tiny hat','FISH':'Bucket','BAKER':'Flour apron','KID':'Magnifying glass','OWL':'Knitted sweater','POST':'Letter satchel','GIANT':'Flower crown'}

def setup_face(rig, parts):
    for prop,desc in [('sb_blink','Close both eyes'),('sb_smile','Increase smile curve'),
                      ('sb_brow','Raise brows'),('sb_mouth_open','Open mouth / beak'),
                      ('sb_gaze_x','Look left or right'),('sb_gaze_z','Look up or down')]:
        minimum=-1 if prop.startswith('sb_gaze') else 0
        rig[prop]=0.0;rig.id_properties_ui(prop).update(min=minimum,max=1,soft_min=minimum,soft_max=1,description=desc)
    def shape(o,prop,name,transform,signed=False):
        if not o.data.shape_keys:o.shape_key_add(name='Basis')
        k=o.shape_key_add(name=name);k.slider_min=-1 if signed else 0
        mat=o.matrix_world.copy();inv=mat.inverted()
        for v in k.data:v.co=inv@transform(mat@v.co)
        f=k.driver_add('value');drv=f.driver;drv.type='AVERAGE'
        var=drv.variables.new();var.name='expression';var.type='SINGLE_PROP'
        var.targets[0].id=rig;var.targets[0].data_path='["'+prop+'"]'
    for o,zone in parts:
        name=o.name;center=o.matrix_world.translation
        if name.startswith(('Eye white','Iris','Pupil','Eye sparkle')):
            # All eye components collapse about the same eye line, not separate local centers.
            z=1.585 if rig.get('sb_character') not in d.ANIMALS else center.z
            shape(o,'sb_blink','Blink',lambda v:Vector((v.x,v.y,z+(v.z-z)*.06)))
            if name.startswith(('Iris','Pupil','Eye sparkle')):
                shape(o,'sb_gaze_x','Gaze horizontal',lambda v:v+Vector((.018,0,0)),True)
                shape(o,'sb_gaze_z','Gaze vertical',lambda v:v+Vector((0,0,.016)),True)
        elif name.startswith(('Eyelid upper','Eyelid lower','Upper lash')):
            shape(o,'sb_blink','Blink contour',lambda v:Vector((v.x,v.y,1.585+(v.z-1.585)*.08)))
        elif name.startswith(('Sculpted eyebrow','Brow','Sleepy brow','Worried brow')):
            shape(o,'sb_brow','Raise brows',lambda v:v+Vector((0,0,.027)))
        elif name.startswith('Beak'):
            shape(o,'sb_smile','Beak expression',lambda v:Vector((v.x,v.y,center.z+(v.z-center.z)*1.3)))
            shape(o,'sb_mouth_open','Beak open',lambda v:Vector((v.x,v.y,center.z+(v.z-center.z)*1.5)))
        elif name.startswith('Mouth interior'):
            shape(o,'sb_mouth_open','Mouth opening',lambda v:Vector((v.x,v.y-.018,center.z-.014+(v.z-center.z)*7)))
        elif name.startswith(('Mouth','Small shy smile','Lower lip')):
            shape(o,'sb_smile','Smile',lambda v:v+Vector((0,0,.035*min(1,(abs(v.x)/.065)**2))))
            if name.startswith('Lower lip'):
                shape(o,'sb_mouth_open','Lower lip open',lambda v:v+Vector((0,-.006,-.033*(1-min(1,abs(v.x)/.07)))))

def generation_log(message,reset_file=False):
    line=f'{datetime.now().isoformat(timespec="seconds")} | {message}'
    print('STORYBOOK',line,flush=True)
    try:
        path=Path.home()/'storybook_generation.log'
        with open(path,'w' if reset_file else 'a',encoding='utf-8') as f:
            f.write(line+'\n');f.flush();os.fsync(f.fileno())
    except OSError:pass

def build_character(context,key,offset=(0,0,0),use_rigify=True,quality=None):
    if context.object and context.object.mode!='OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    c.scene=context.scene;c.label=d.CAST[key][0]
    c.root_col=bpy.data.collections.new('Storybook • '+c.label)
    c.scene.collection.children.link(c.root_col)
    c.body=c.collection('Meshes • '+c.label);c.rig_col=c.collection('Rig • '+c.label);c.prop=c.collection('Costume details • '+c.label)
    c.skin_parts=[];c.specs=c.skeleton_specs()
    if key in {'DOG','CAT'}:
        c.specs['tail.001']=((0,.17,.74),(0,.40,.87),'spine')
        c.specs['tail.002']=((0,.40,.87),(0,.53,1.11),'tail.001')
    before=set(c.scene.objects)
    quality=quality or context.scene.sb_quality
    generation_log(f"{key}: geometry start; {quality}; Rigify={use_rigify}")
    c.LITE=quality in ("LITE","SAFE")
    try:
        d.build(key)
        generation_log(f"{key}: procedural geometry complete")
        if quality=="LITE":
            generation_log(f"{key}: consolidation start");lite.consolidate();generation_log(f"{key}: consolidation complete")
    finally:c.LITE=False
    generation_log(f'{key}: armature start')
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
    generation_log(f'{key}: armature complete ({mode}); finger bones start')
    if key not in d.ANIMALS:studio.add_digits(rig,mode=='Rigify')
    generation_log(f'{key}: finger bones complete; skin weights start')
    rig['sb_character']=key
    c.bind(rig)
    generation_log(f"{key}: skin weights complete; facial controls start")
    setup_face(rig,c.skin_parts)
    generation_log(f'{key}: facial controls complete; placement start')
    # Character root keeps rig, metarig, and separate props together.
    root=bpy.data.objects.new(c.label+' | placement',None);c.root_col.objects.link(root);root.empty_display_type='PLAIN_AXES';root.empty_display_size=.12
    for o in list(c.root_col.all_objects):
        if o!=root and not o.parent: o.parent=root
    _,_,_,_,_,h,w=d.CAST[key];root.scale=(h*w,h,h);root.location=offset
    # Expose head and tail/wing roles on generated rigs.
    rig['sb_quality']=quality;rig['sb_character']=key;rig['sb_mode']=mode;rig['sb_root']=root.name
    root['sb_character_root']=key
    for o in c.root_col.all_objects:
        if o.type=='ARMATURE' and o!=rig: o.hide_set(True);o.hide_render=True
    rig.show_in_front=True
    # Preserve Rigify's rest skeleton; mark props and meshes for selection and verification.
    for o,z in c.skin_parts:o['sb_zone']=z
    context.view_layer.update()
    c.active(rig)
    generation_log(f'{key}: generation complete ({mode})')
    return rig

def append_character(context,key,offset=(0,0,0)):
    """Read already-built editable geometry and FK rig without edit-mode operators."""
    tier=context.scene.sb_prebuilt_quality
    path=Path(__file__).parent/'assets'/('Storybook_Cast_Enhanced.blend' if tier=='ENHANCED' else 'Storybook_Cast.blend')
    asset='SB_ASSET_'+key
    generation_log(f'{key}: library read start')
    if not path.is_file():raise FileNotFoundError(str(path))
    with bpy.data.libraries.load(str(path),link=False) as (source,target):
        if asset not in source.collections:raise RuntimeError('Missing asset '+asset)
        target.collections=[asset]
    col=target.collections[0]
    generation_log(f'{key}: library read complete; scene link start')
    context.scene.collection.children.link(col)
    col.name='Storybook • '+d.CAST[key][0]
    roots=[o for o in col.all_objects if o.get('sb_character_root')==key]
    rigs=[o for o in col.all_objects if o.type=='ARMATURE' and o.get('sb_character')==key]
    if len(roots)!=1 or len(rigs)!=1:raise RuntimeError('Unexpected asset structure for '+key)
    root,rig=roots[0],rigs[0]
    root.location=offset;rig['sb_root']=root.name
    rig['sb_quality']='PREBUILT'
    rig['sb_asset_tier']=tier
    generation_log(f'{key}: link complete; selection start')
    # Direct selection; no mode toggles, frame operators or undo snapshots.
    for o in list(context.selected_objects):o.select_set(False)
    rig.select_set(True);context.view_layer.objects.active=rig
    generation_log(f'{key}: prebuilt append complete')
    return rig

def build_all(context,use_rigify=True,quality=None):
    origin=context.scene.cursor.location.copy()
    return [build_character(context,k,origin+Vector(((i%4)*5,(i//4)*4,0)),use_rigify,quality) for i,k in enumerate(d.CAST)]

def rig_for_object(o):
    while o:
        if o.type=='ARMATURE' and 'sb_character' in o:return o
        if o.get('sb_character_root'):
            return next((r for r in o.children if r.type=='ARMATURE' and r.get('sb_character')),None)
        o=o.parent
    return None

def selected_rig(context):return rig_for_object(context.object)

def selected_rigs(context):
    result=[]
    for obj in context.selected_objects:
        r=rig_for_object(obj)
        if r and r not in result:result.append(r)
    return result

def archive_action(rig):
    if rig.animation_data and rig.animation_data.action:
        rig.animation_data.action.use_fake_user=True;rig.animation_data.action=None

def reset(rig,detach=True):
    if detach: archive_action(rig)
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    for p in studio.FACE_PROPS:
        if p in rig:rig[p]=0.0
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

PRESETS=[('IDLE','Idle / breathing',''),('WAVE','Wave / flap',''),('WALK','Walk in place',''),('RUN','Run in place',''),('LOOK','Look around',''),('SHY','Shy gesture','')]
def preset(context,rig,kind):
    reset(rig);rig.animation_data_create()
    set_fk(rig,True,1)
    m=controls(rig);duration=25 if kind=='RUN' else 49
    frames=[1,1+(duration-1)//4,1+(duration-1)//2,1+3*(duration-1)//4,duration]
    for i,frame in enumerate(frames):
        phase=i*math.pi/2;cycle=math.sin(phase)
        for name,b in m.items():
            sign=1 if name.startswith('Left') else -1
            q=Quaternion();rest=b.bone.matrix_local.to_quaternion()
            if name in ('LeftArm','RightArm'):
                drop=1.19
                if kind=='WAVE' and name=='RightArm':drop=-.45
                if kind=='SHY':drop=.95
                if rig['sb_character']=='OWL':drop=0.15+(.65*cycle if kind=='WAVE' else .08*cycle)
                q=Quaternion((0,1,0),sign*drop)
                if kind in ('WALK','RUN'):
                    q=Quaternion((1,0,0),sign*cycle*(.42 if kind=='RUN' else .27))@q
            elif name.endswith('ForeArm'):
                angle=.12
                if kind=='RUN':angle=.9
                if kind=='SHY':angle=.8
                if kind=='WAVE' and name=='RightForeArm':angle=.65+.35*cycle
                q=Quaternion((0,0,1),-sign*angle)
            elif name.endswith('UpLeg') and kind in ('WALK','RUN'):
                q=Quaternion((1,0,0),sign*cycle*(.55 if kind=='RUN' else .32))
            elif name.endswith('Leg') and kind in ('WALK','RUN'):
                q=Quaternion((1,0,0),max(0,sign*math.cos(phase))*(.60 if kind=='RUN' else .30))
            elif name=='Head':
                q=Quaternion((0,0,1),(.32 if kind=='LOOK' else .06)*cycle)
                if kind=='SHY':q=Quaternion((1,0,0),-.17)@q
            elif name in ('Spine1','Spine2') and kind=='IDLE':
                q=Quaternion((1,0,0),.012*cycle)
            b.rotation_mode='QUATERNION';b.rotation_quaternion=rest.inverted()@q@rest
            b.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=name)
        if rig['sb_character'] in ('DOG','CAT'):
            b=rig.pose.bones.get('tail.001');b.rotation_mode='XYZ';b.rotation_euler.z=.30*cycle;b.keyframe_insert(data_path='rotation_euler',frame=frame)
        if kind=='SHY' and 'sb_gaze_z' in rig:
            rig['sb_gaze_z']=-.45;rig.keyframe_insert(data_path='["sb_gaze_z"]',frame=frame)
        if kind=='LOOK' and 'sb_gaze_x' in rig:
            rig['sb_gaze_x']=.70*cycle;rig.keyframe_insert(data_path='["sb_gaze_x"]',frame=frame)
    if kind=='IDLE':
        for f,value in ((1,0),(23,0),(25,1),(27,0),(49,0)):
            rig['sb_blink']=float(value);rig.keyframe_insert(data_path='["sb_blink"]',frame=f)
    a=rig.animation_data.action;a.name=d.CAST[rig['sb_character']][0]+' • '+kind.title();a.use_fake_user=True
    context.scene.frame_start=1;context.scene.frame_end=duration;context.scene.frame_set(1)
    return a

class SB_OT_generate(bpy.types.Operator):
    bl_idname='storybook.generate';bl_label='Generate Character';bl_description='Append a prebuilt rigged character; save before generating (no automatic undo)';bl_options={'REGISTER'}
    all_characters:BoolProperty(default=False)
    checked_characters:BoolProperty(default=False)
    def execute(self,context):
        try:
            s=context.scene;safe=s.sb_safe_generate
            quality='SAFE' if safe else s.sb_quality
            rigify=False if safe else s.sb_rigify
            generation_log(f'Blender {bpy.app.version_string}; prebuilt={safe}; all={self.all_characters}',True)
            if context.mode!='OBJECT':raise RuntimeError('Switch to Object Mode before generating')
            keys=list(d.CAST) if self.all_characters else [k for i,k in enumerate(d.CAST) if s.sb_cast_selection[i]] if self.checked_characters else [s.sb_character]
            if not keys:self.report({'WARNING'},'Check at least one character');return {'CANCELLED'}
            origin=s.cursor.location.copy()
            rigs=[]
            for i,k in enumerate(keys):
                offset=origin+Vector(((i%4)*4,(i//4)*3.5,0))
                rigs.append(append_character(context,k,offset) if safe else build_character(context,k,offset,rigify,quality))
            # Keep every newly added rig selected for batch motion operations.
            for o in list(context.selected_objects):o.select_set(False)
            for r in rigs:r.select_set(True)
            context.view_layer.objects.active=rigs[-1]
            if s.sb_auto_frame and not safe:
                generation_log('Auto-frame start');studio.frame(context,rigs);generation_log('Auto-frame complete')
            fallback=sum(r['sb_mode']=='Fallback FK' for r in rigs)
            self.report({'WARNING'} if fallback else {'INFO'},f'Created {len(rigs)} character(s); {fallback} FK fallback(s)')
            return {'FINISHED'}
        except Exception as exc:
            import traceback;traceback.print_exc();generation_log(traceback.format_exc())
            self.report({'ERROR'},str(exc));return {'CANCELLED'}

class SB_OT_select_cast(bpy.types.Operator):
    bl_idname='storybook.select_cast';bl_label='Set Cast Selection'
    select_all:BoolProperty(default=True)
    def execute(self,context):
        context.scene.sb_cast_selection=[self.select_all]*len(d.CAST)
        return {'FINISHED'}

class SB_OT_reset(bpy.types.Operator):
    bl_idname='storybook.reset_pose';bl_label='Reset Rest Pose';bl_description='Detach active action (preserved as a datablock) and clear transforms';bl_options={'REGISTER','UNDO'}
    @classmethod
    def poll(cls,context):return selected_rig(context) is not None
    def execute(self,context):reset(selected_rig(context));context.view_layer.update();return {'FINISHED'}

class SB_OT_preset(bpy.types.Operator):
    bl_idname='storybook.preset';bl_label='Create Animation Preset';bl_options={'REGISTER','UNDO'}
    kind:EnumProperty(items=PRESETS)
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

from . import motion, music
class SB_PT_panel(bpy.types.Panel):
    bl_label='Storybook Characters';bl_idname='SB_PT_panel';bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='Storybook'
    def draw(self,context):
        l=self.layout;s=context.scene
        l.prop(s,'sb_character',text='Character')
        l.prop(s,'sb_safe_generate',text='Prebuilt assets (safe default)')
        if s.sb_safe_generate:
            l.prop(s,'sb_prebuilt_quality',text='Asset quality')
            l.label(text='Prebuilt FK / no auto-frame')
        else:
            l.prop(s,'sb_quality',text='Geometry')
            l.prop(s,'sb_rigify',text='Generate Rigify for humans')
            l.prop(s,'sb_auto_frame',text='Auto frame after generation')
        l.operator('storybook.generate',icon='ARMATURE_DATA').all_characters=False
        box=l.box();box.label(text='Select multiple characters')
        grid=box.grid_flow(columns=2,even_columns=True,align=True)
        for i,k in enumerate(d.CAST):grid.prop(s,'sb_cast_selection',index=i,text=d.CAST[k][0])
        row=box.row(align=True);row.operator('storybook.select_cast',text='Select All').select_all=True;row.operator('storybook.select_cast',text='Clear').select_all=False
        row=box.row();row.enabled=any(s.sb_cast_selection);row.operator('storybook.generate',text=f'Generate Selected ({sum(s.sb_cast_selection)})',icon='GROUP').checked_characters=True
        box.operator('storybook.generate',text='Generate All 12',icon='GROUP').all_characters=True
        row=l.row(align=True);row.operator('storybook.frame',text='Frame Selected');row.operator('storybook.frame',text='Frame Cast').all_cast=True
        l.operator('storybook.clean_view',icon='HIDE_OFF')
        music.draw(l,s)
        r=selected_rig(context)
        if not r:l.label(text='Select a Storybook rig or mesh to pose');return
        b=l.box();b.label(text=d.CAST[r['sb_character']][0]+' · '+r['sb_mode']);b.operator('storybook.reset_pose',icon='LOOP_BACK')
        b.prop(r,'["sb_blink"]',text='Blink');b.prop(r,'["sb_smile"]',text='Beak expression' if r['sb_character']=='OWL' else 'Smile')
        for prop,title in [('sb_brow','Brows'),('sb_mouth_open','Mouth / beak'),('sb_gaze_x','Gaze horizontal'),('sb_gaze_z','Gaze vertical')]:
            if prop in r and (r['sb_character'] not in d.ANIMALS or prop.startswith('sb_gaze') or (r['sb_character']=='OWL' and prop in ('sb_mouth_open','sb_brow'))):b.prop(r,'["'+prop+'"]',text=title)
        b.operator_menu_enum('storybook.expression','expression',text='Facial Expression')
        if r.get('sb_digits'):
            for side in ('L','R'):
                row=b.row(align=True);p=row.operator('storybook.grip',text=side+' Grip');p.side=side
                p=row.operator('storybook.grip',text='Open');p.side=side;p.close=False
        row=b.row(align=True)
        for kind,title in [('IDLE','Idle'),('WAVE','Wave'),('WALK','Walk')]:row.operator('storybook.preset',text=title).kind=kind
        b.operator_menu_enum('storybook.preset','kind',text='More Animation Presets')
        b.operator('storybook.play',icon='PLAY')
        b=l.box();b.label(text=f'Motion Library ({motion.clip_count()} clips)')
        b.prop(s,'sb_motion');b.prop(s,'sb_in_place',text='In-place root motion')
        b.operator('storybook.apply_motion',icon='ACTION').all_characters=False
        b.operator('storybook.apply_motion',text='Apply Motion to Selected Rigs',icon='ACTION').selected_characters=True
        b.operator('storybook.apply_motion',text='Apply Motion to All Cast',icon='ACTION').all_characters=True
        b.operator('storybook.bake_library',icon='ACTION')
        b.operator('storybook.import_motion',icon='IMPORT')
        b.label(text='Body-only Mixamo retargeting')

CLASSES=(SB_OT_generate,SB_OT_select_cast,SB_OT_reset,SB_OT_preset,motion.SB_OT_apply,motion.SB_OT_import,motion.SB_OT_bake_library,*studio.CLASSES,*music.CLASSES,SB_PT_panel)
def register():
    for cls in CLASSES:bpy.utils.register_class(cls)
    music.register_props()
    bpy.types.Scene.sb_character=EnumProperty(items=LABELS,default='BOY')
    bpy.types.Scene.sb_cast_selection=BoolVectorProperty(size=12,default=(True,False,False,False,False,False,False,False,False,False,False,False),name='Selected characters')
    bpy.types.Scene.sb_prebuilt_quality=EnumProperty(items=[('ENHANCED','Enhanced','Higher-resolution geometry, material textures and sewn details'),('LIGHTWEIGHT','Lightweight','Reduced geometry for smoother viewport performance')],default='ENHANCED')
    bpy.types.Scene.sb_safe_generate=BoolProperty(default=True,description='Append prepared assets instead of building meshes or rigs at runtime')
    bpy.types.Scene.sb_quality=EnumProperty(items=[('SAFE','Reduced geometry (unmerged)','Lower polygon counts, retain separate mesh objects'),('LITE','Lite (faster)','Reduced polygons and consolidated static meshes'),('FULL','Full detail','Original editable parts and detailed materials')],default='LITE')
    bpy.types.Scene.sb_auto_frame=BoolProperty(default=True)
    bpy.types.Scene.sb_in_place=BoolProperty(default=False)
    bpy.types.Scene.sb_rigify=BoolProperty(default=True)
    bpy.types.Scene.sb_motion=EnumProperty(items=motion.clip_items)
def unregister():
    music.unregister_props()
    for name in ('sb_character','sb_rigify','sb_motion','sb_safe_generate','sb_quality','sb_auto_frame','sb_in_place','sb_cast_selection','sb_prebuilt_quality'):delattr(bpy.types.Scene,name)
    for cls in reversed(CLASSES):bpy.utils.unregister_class(cls)
