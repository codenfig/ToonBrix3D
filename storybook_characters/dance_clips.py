"""Beat-grid time warping of the existing private sampled body-dance library."""
import math
from array import array
from bisect import bisect_right
from mathutils import Quaternion, Vector
from . import motion

CLIPS={
 'HIPHOP':('Hip_Hop_Dancing_1_1','Step_Hip_Hop_Dance_1','Hip_Hop_Dancing_2','Tut_Hip_Hop_Dance_1','Snake_Hip_Hop_Dance_1'),
 'LATIN':('Salsa_Dancing_1_1','Salsa_Dancing_2_1','Rumba_Dancing_1','Salsa_Dancing_3_1'),
 'PARTY':('Macarena_Dance_3','Swing_Dancing_1'),
}
def available(style):
    if style=='AUTO':
        pool=CLIPS['HIPHOP'][:2]+CLIPS['LATIN'][:2]+CLIPS['PARTY']+CLIPS['HIPHOP'][2:]+CLIPS['LATIN'][2:]
    elif style in CLIPS:pool=CLIPS[style]
    else:pool=CLIPS['HIPHOP'] if style=='GROOVE' else CLIPS['LATIN']
    available=[k for k in pool if (motion.MOTION_DIR/(k+'.json.gz')).is_file()]
    return available

def pick(style,variation):
    clips=available(style)
    if not clips:raise ValueError('No compatible dance motion clips in this library')
    return clips[variation%len(clips)]

def beat_coordinate(t,beats,period):
    """Fractional song beat including silence/lead-in and final partial beat."""
    if t<=beats[0]:return (t-beats[0])/period
    if t>=beats[-1]:return len(beats)-1+(t-beats[-1])/period
    i=bisect_right(beats,t)-1
    return i+(t-beats[i])/(beats[i+1]-beats[i])

def sample(rows,name,phase):
    k=max(0.,min(1.,phase))*(len(rows)-1)
    i=min(int(k),len(rows)-2);a=k-i
    q0=Quaternion(rows[i].get(name,(1,0,0,0)));q1=Quaternion(rows[i+1].get(name,(1,0,0,0)))
    if q0.dot(q1)<0:q1.negate()
    return q0.slerp(q1,a)

def smoothstep(x):return x*x*(3-2*x)

def animate_clip(context,rig,beats,start,duration,style,strength,variation=0,energies=None,bpm=120,beats_per_loop=0):
    from . import reset,set_fk,controls
    clip=pick(style,variation)
    data=motion.read_clip(motion.MOTION_DIR/(clip+'.json.gz'));rows=data['frames']
    if len(rows)<2:raise ValueError('Dance clip is too short')
    reset(rig);rig.animation_data_create();set_fk(rig,True,start)
    mapping=controls(rig);fps=context.scene.render.fps/context.scene.render.fps_base
    period=60/bpm
    # Infer a plausible phrase length from clip duration, quantized to 4-beat bars.
    # Optionally user specifies phrase length to correct perceived tempo.
    natural=(len(rows)-1)/data['fps']/period
    phrase=beats_per_loop or max(4,min(64,round(natural/4)*4))
    rest={name:b.bone.matrix_local.to_quaternion() for name,b in mapping.items()}
    begin={name:sample(rows,name,0.) for name in mapping}
    # Four sub-beat samples, plus exact soundtrack boundaries, all editable keys.
    times={0.,duration}
    timeline=[0.]+list(beats)+[duration]
    for a,b in zip(timeline,timeline[1:]):
        if b<=a:continue
        for j in range(4):times.add(a+(b-a)*j/4)
    times.update(beats);last={}
    # Build F-curves in bulk rather than inserting tens of thousands of keys one by
    # one. Seed one real key to establish Blender's action/slot automatically.
    first_name,first_bone=next(iter(mapping.items()))
    first_bone.rotation_mode='QUATERNION'
    first_bone.keyframe_insert(data_path='rotation_quaternion',frame=start,group=first_name)
    action=rig.animation_data.action
    curves=getattr(action,'fcurves',None)
    tracks={}
    for name,b in mapping.items():
        tracks[(name,'rotation_quaternion')]=[array('f') for _ in range(4)]
        if name=='Hips':tracks[(name,'location')]=[array('f') for _ in range(3)]
    def write(name,b,prop,value,frame):
        if curves is None:
            b.keyframe_insert(data_path=prop,frame=frame,group=name)
        else:
            for ch,v in zip(tracks[(name,prop)],value):ch.extend((frame,v))

    for t in sorted(times):
        bc=beat_coordinate(t,beats,period)
        # Don't advance choreography before first beat. Blend loop tail into beginning.
        pos=max(0.,bc)%phrase;phase=pos/phrase
        fade=smoothstep(max(0.,min(1.,pos-(phrase-1))))
        i=max(0,min(len(beats)-1,round(bc)))
        gain=energies[i] if energies else 1.
        blend=max(.15,min(1.,strength*gain))
        accent=(.5+.5*math.cos(2*math.pi*bc))**2
        frame=round(start+t*fps,4)
        for name,b in mapping.items():
            q=sample(rows,name,phase)
            if fade:q=q.slerp(begin[name],fade)
            q=begin[name].slerp(q,blend)
            if strength>1 and name=='Head':q=Quaternion((1,0,0),.05*accent*(strength-1))@q
            q=rest[name].inverted()@q@rest[name]
            if name in last and q.dot(last[name])<0:q.negate()
            last[name]=q.copy();b.rotation_mode='QUATERNION';b.rotation_quaternion=q
            write(name,b,'rotation_quaternion',q,frame)
            if name=='Hips':
                # Keep dancers at their placements; retain bounded source vertical bob and beat pulse.
                si=min(len(rows)-1,round(phase*(len(rows)-1)))
                z=rows[si].get('root',(0,0,0))[2]-rows[0].get('root',(0,0,0))[2]
                z=max(-.10,min(.12,z*1.25*(1-fade)*blend))-.012*accent*strength
                b.location=rest[name].inverted()@Vector((0,0,z))
                write(name,b,'location',b.location,frame)
    if curves is not None:
        for (name,prop),channels in tracks.items():
            path=mapping[name].path_from_id(prop)
            for index,ch in enumerate(channels):
                fc=curves.find(path,index=index)
                if fc is None:fc=curves.new(path,index=index,action_group=name)
                else:fc.keyframe_points.clear()
                fc.keyframe_points.add(len(ch)//2)
                fc.keyframe_points.foreach_set('co',ch)
                for kp in fc.keyframe_points:kp.interpolation='LINEAR'
                fc.update()
    action=rig.animation_data.action;action.name=f"{rig['sb_character']} • {clip} @ {bpm:.1f} BPM";action.use_fake_user=True
    rig['sb_dance_clip']=clip;rig['sb_dance_phrase_beats']=phrase
    return action
