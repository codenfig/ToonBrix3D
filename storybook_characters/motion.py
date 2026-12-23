"""Mixamo body motion sampling and offline, proportions-aware FK retargeting."""
import bpy, math, json, gzip, re
from pathlib import Path
from mathutils import Vector, Quaternion, Matrix
from bpy_extras.io_utils import ImportHelper
from bpy.props import StringProperty, BoolProperty

MOTION_DIR=Path(__file__).parent/'motions'
BONES=['Hips','Spine','Spine1','Spine2','Neck','Head']+[s+b for s in ('Left','Right') for b in ('Shoulder','Arm','ForeArm','Hand','UpLeg','Leg','Foot','ToeBase')]
_cache_items=[]
def clip_count():return sum(1 for _ in MOTION_DIR.glob("*.json.gz"))
def clip_items(self,context):
    global _cache_items
    _cache_items=[(p.stem.removesuffix('.json'),p.stem.removesuffix('.json').replace('_',' '),'Bundled body motion') for p in sorted(MOTION_DIR.glob('*.json.gz'))]
    if not _cache_items:_cache_items=[('NONE','No bundled clips — import FBX','')]
    return _cache_items

def find_bone(arm,name):
    for b in arm.pose.bones:
        short=b.name.split(':')[-1]
        # Mixamo variants with numeric prefix (mixamorig1:Hips) are supported.
        if short.lower()==name.lower() or short.lower().endswith('mixamorig'+name.lower()):return b
    return None

def extract(context,path):
    """Temporarily import FBX, sample canonical world-axis local joint deltas, remove import."""
    scene=context.scene; frame=scene.frame_current; original_fps=scene.render.fps; original_base=scene.render.fps_base
    before=set(bpy.data.objects);before_actions=set(bpy.data.actions)
    if context.object and context.object.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
    try:
        bpy.ops.import_scene.fbx(filepath=str(path),use_anim=True)
        fps=scene.render.fps/scene.render.fps_base
        new=[o for o in bpy.data.objects if o not in before]
        candidates=[o for o in new if o.type=='ARMATURE' and o.animation_data and o.animation_data.action and find_bone(o,'Hips')]
        if not candidates:raise ValueError('FBX contains no recognized animated Mixamo humanoid armature')
        src=max(candidates,key=lambda o:len(o.pose.bones))
        action=src.animation_data.action;start,end=action.frame_range
        start=int(math.floor(start));end=int(math.ceil(end))
        if end-start>12000:raise ValueError('Clip longer than 12000 sampled frames')
        mapping={n:find_bone(src,n) for n in BONES}
        mapping={n:b for n,b in mapping.items() if b}
        required={'Hips','Head','LeftArm','RightArm','LeftUpLeg','RightUpLeg'}
        if not required.issubset(mapping):raise ValueError('Incomplete Mixamo bone mapping')
        world=src.matrix_world.copy()
        # Build canonical source facing basis from left/right shoulders and world up.
        # This removes FBX object rotation and coordinate conventions.
        vx=(world@mapping['LeftArm'].bone.head_local)-(world@mapping['RightArm'].bone.head_local)
        vx.z=0
        vx=vx.normalized() if vx.length>.001 else Vector((1,0,0))
        vz=Vector((0,0,1));vy=vz.cross(vx).normalized()
        canon=Matrix((vx,vy,vz)).transposed().to_quaternion().inverted()
        rests={n:canon@(world@b.bone.matrix_local).to_quaternion() for n,b in mapping.items()}
        hips=mapping['Hips'];head=mapping['Head'];foot=mapping.get('LeftFoot') or mapping.get('RightFoot')
        height=max(.001,((world@head.bone.head_local)-(world@foot.bone.head_local)).length if foot else 1.)
        hip_rest=world@hips.bone.head_local
        result=[];last={}
        previous=None
        for f in range(start,end+1):
            scene.frame_set(f)
            row={}
            for n,b in mapping.items():
                q=rests[n]@b.matrix_basis.to_quaternion()@rests[n].inverted()
                if n in last and q.dot(last[n])<0:q.negate()
                last[n]=q.copy();row[n]=[round(x,6) for x in q]
            loc=canon@((world@hips.head)-hip_rest)/height
            if previous is None: previous=loc.copy()
            loc.x-=previous.x;loc.y-=previous.y
            row['root']=[round(x,6) for x in loc];result.append(row)
        return {'version':1,'name':Path(path).stem,'fps':fps,'frames':result,'source_bones':sorted(mapping),'source_frame_range':[start,end]}
    finally:
        for o in list(bpy.data.objects):
            if o not in before:bpy.data.objects.remove(o,do_unlink=True)
        for a in list(bpy.data.actions):
            if a not in before_actions and a.users==0:bpy.data.actions.remove(a)
        scene.render.fps=original_fps;scene.render.fps_base=original_base
        scene.frame_set(frame)

def write_clip(data,path):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with gzip.open(path,'wt',encoding='utf-8',compresslevel=6) as f:json.dump(data,f,separators=(',',':'))
def read_clip(path):
    with gzip.open(path,'rt',encoding='utf-8') as f:data=json.load(f)
    if data.get('version')!=1 or not data.get('frames'):raise ValueError('Invalid motion data')
    return data

def apply(context,rig,data):
    from . import reset,set_fk,controls
    reset(rig);rig.animation_data_create()
    set_fk(rig,True,1)
    mapping=controls(rig)
    if len(mapping)<10:raise ValueError('Target rig has insufficient body controls')
    scene=context.scene;fps=scene.render.fps/scene.render.fps_base;ratio=fps/data['fps']
    rest={n:b.bone.matrix_local.to_quaternion() for n,b in mapping.items()}
    last={}
    for i,row in enumerate(data['frames']):
        frame=1+i*ratio
        for name,b in mapping.items():
            if name not in row:continue
            q=rest[name].inverted()@Quaternion(row[name])@rest[name]
            if name in last and q.dot(last[name])<0:q.negate()
            last[name]=q.copy()
            b.rotation_mode='QUATERNION';b.rotation_quaternion=q
            b.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=name)
        # Hips translation. Normalize to approximately 1.25 m head-to-foot at base proportions.
        b=mapping.get('Hips')
        if b and 'root' in row:
            loc=Vector(row['root'])*1.25
            if getattr(scene,'sb_in_place',False):loc.x=loc.y=0
            b.location=rest['Hips'].inverted()@loc
            b.keyframe_insert(data_path='location',frame=frame,group='Hips')
    action=rig.animation_data.action;action.name=f"{rig['sb_character']} • {data['name']}";action.use_fake_user=True
    scene.frame_start=1;scene.frame_end=max(1,round(1+(len(data['frames'])-1)*ratio));scene.frame_set(1)
    return action

class SB_OT_apply(bpy.types.Operator):
    bl_idname='storybook.apply_motion';bl_label='Apply Selected Motion';bl_options={'REGISTER','UNDO'}
    all_characters:BoolProperty(default=False)
    selected_characters:BoolProperty(default=False)
    @classmethod
    def poll(cls,context):
        from . import selected_rig
        return selected_rig(context) is not None and context.scene.sb_motion not in ('','NONE')
    def execute(self,context):
        from . import selected_rig, selected_rigs
        try:
            key=context.scene.sb_motion
            path=MOTION_DIR/(key+'.json.gz')
            if not path.is_file():raise ValueError('Motion clip unavailable')
            data=read_clip(path)
            targets=[o for o in context.scene.objects if o.type=='ARMATURE' and 'sb_character' in o] if self.all_characters else selected_rigs(context) if self.selected_characters else [selected_rig(context)]
            if not targets:raise ValueError('No selected rigs')
            for rig in targets:apply(context,rig,data)
            self.report({'INFO'},f'Applied {data["name"]} to {len(targets)} character(s)');return {'FINISHED'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}

class SB_OT_import(bpy.types.Operator,ImportHelper):
    bl_idname='storybook.import_motion';bl_label='Import Mixamo FBX Motion';bl_options={'REGISTER','UNDO'}
    filename_ext='.fbx';filter_glob:StringProperty(default='*.fbx',options={'HIDDEN'})
    @classmethod
    def poll(cls,context):
        from . import selected_rig
        return selected_rig(context) is not None
    def execute(self,context):
        from . import selected_rig
        from .core import active
        rig=selected_rig(context)
        try:
            data=extract(context,self.filepath)
            active(rig);apply(context,rig,data);return {'FINISHED'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}


class SB_OT_bake_library(bpy.types.Operator):
    bl_idname='storybook.bake_library';bl_label='Create All Actions for Selected Rig'
    bl_description='Optional: generate separate reusable Action datablocks for this rig only; may increase scene size'
    bl_options={'REGISTER','UNDO'}
    @classmethod
    def poll(cls,context):
        from . import selected_rig
        return selected_rig(context) is not None and clip_count()>0
    def invoke(self,context,event):
        return context.window_manager.invoke_confirm(self,event)
    def execute(self,context):
        from . import selected_rig, reset, studio
        r=selected_rig(context);scene=context.scene
        ad=r.animation_data_create();old_action=ad.action
        old_slot=getattr(ad,'action_slot',None)
        old_range=(scene.frame_start,scene.frame_end,scene.frame_current,scene.frame_subframe)
        old_pose={b.name:(b.rotation_mode,b.matrix_basis.copy()) for b in r.pose.bones}
        old_face={p:r[p] for p in studio.FACE_PROPS if p in r}
        old_ik={(b.name,k):b[k] for b in r.pose.bones for k in b.keys() if k in ('IK_FK','IK-FK')}
        count=0
        try:
            for path in sorted(MOTION_DIR.glob('*.json.gz')):
                data=read_clip(path)
                a=apply(context,r,data)
                a['sb_library_clip']=path.stem.removesuffix('.json')
                a['sb_library_rig']=r.name
                a['sb_library_in_place']=bool(scene.sb_in_place)
                count+=1
            self.report({'INFO'},f'Created {count} reusable motion Actions for {r.name}')
            return {'FINISHED'}
        except Exception as e:
            self.report({'ERROR'},f'Stopped after {count} actions: {e}')
            return {'CANCELLED'}
        finally:
            reset(r)
            r.animation_data.action=old_action
            if old_action and old_slot is not None:
                try:r.animation_data.action_slot=old_slot
                except (TypeError,RuntimeError,AttributeError):pass
            for b in r.pose.bones:
                mode,matrix=old_pose[b.name];b.rotation_mode=mode;b.matrix_basis=matrix
            for p,val in old_face.items():r[p]=val
            for (name,key),val in old_ik.items():r.pose.bones[name][key]=val
            scene.frame_start,scene.frame_end=old_range[:2]
            scene.frame_set(old_range[2],subframe=old_range[3])
            r.update_tag();context.view_layer.update()
