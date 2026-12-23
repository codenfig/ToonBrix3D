"""Local music beat analysis and editable, rhythm-driven dance animation."""
import math, wave, shutil, subprocess
from pathlib import Path
import bpy
from bpy.props import StringProperty, EnumProperty, FloatProperty, IntProperty, BoolProperty
from bpy_extras.io_utils import ImportHelper
from mathutils import Quaternion, Vector
import numpy as np

MAX_SECONDS=600

def decode_audio(path, ffmpeg_path=''):
    """PCM WAV directly; compressed WAV/MP3 through locally installed FFmpeg."""
    path=Path(path)
    if path.suffix.lower()=='.wav':
        try:
            with wave.open(str(path),'rb') as w:
                sr=w.getframerate();channels=w.getnchannels();width=w.getsampwidth();n=w.getnframes()
                if n/sr>MAX_SECONDS:raise ValueError('Choose an audio file up to 10 minutes')
                raw=w.readframes(n)
            if width==1: x=(np.frombuffer(raw,np.uint8).astype(np.float32)-128)/128
            elif width==2: x=np.frombuffer(raw,'<i2').astype(np.float32)/32768
            elif width==3:
                a=np.frombuffer(raw,np.uint8).reshape(-1,3).astype(np.int32)
                v=a[:,0]|a[:,1]<<8|a[:,2]<<16;v=(v^0x800000)-0x800000
                x=v.astype(np.float32)/8388608
            elif width==4:x=np.frombuffer(raw,'<i4').astype(np.float32)/2147483648
            else:raise ValueError('Unsupported PCM width')
            x=x.reshape(-1,channels).mean(axis=1)
            # Resample to 22.05 kHz to bound FFT cost.
            rate=22050
            if sr!=rate:x=np.interp(np.arange(round(len(x)*rate/sr))*sr/rate,np.arange(len(x)),x).astype(np.float32)
            return x,rate
        except wave.Error:pass
    exe=ffmpeg_path or shutil.which('ffmpeg') or next((s for s in ('/opt/homebrew/bin/ffmpeg','/usr/local/bin/ffmpeg') if Path(s).is_file()),None)
    if not exe:raise ValueError('Automatic MP3 analysis needs FFmpeg. Install FFmpeg or use Manual BPM.')
    result=subprocess.run([str(exe),'-nostdin','-hide_banner','-loglevel','error','-i',str(path),'-t',str(MAX_SECONDS+1),'-ac','1','-ar','22050','-f','f32le','pipe:1'],capture_output=True,timeout=120,check=False)
    if result.returncode:raise ValueError('FFmpeg could not decode this audio file')
    x=np.frombuffer(result.stdout,'<f4').copy()
    if len(x)/22050>MAX_SECONDS:raise ValueError('Choose an audio file up to 10 minutes')
    return x,22050

def beat_analysis(x,sr):
    """Spectral-onset autocorrelation with a regular beat grid and local onset refinement."""
    if len(x)<2*sr or not np.isfinite(x).all() or np.max(np.abs(x))<1e-5:raise ValueError('Audio is too short or silent; use Manual BPM.')
    nfft=1024;hop=220;step=hop/sr
    window=np.hanning(nfft);prev=None;flux=[]
    # Pad so onset timestamps are centered rather than delayed by a window.
    x=np.pad(x,(nfft//2,nfft//2))
    for start in range(0,len(x)-nfft+1,hop):
        spectrum=np.log1p(25*np.abs(np.fft.rfft(x[start:start+nfft]*window)))
        flux.append(0. if prev is None else float(np.maximum(spectrum-prev,0).mean()));prev=spectrum
    env=np.asarray(flux)
    # Remove slow baseline / retain positive transients.
    baseline=np.convolve(env,np.ones(21)/21,mode='same')
    env=np.maximum(env-baseline*.6,0)
    if np.max(env)<1e-5:raise ValueError('No reliable beat transients; use Manual BPM.')
    ac=env-env.mean()
    minlag=round(60/185/step);maxlag=min(round(60/65/step),len(ac)//3)
    if maxlag<=minlag:raise ValueError('Insufficient audio for tempo estimation')
    candidates=[]
    for lag in range(minlag,maxlag+1):
        corr=float(np.dot(ac[:-lag],ac[lag:])/(np.linalg.norm(ac[:-lag])*np.linalg.norm(ac[lag:])+1e-12))
        bpm=60/(lag*step)
        # Mild preference for conventional dance tempo, avoiding arbitrary half/double choices.
        candidates.append((corr*(.84+.16*math.exp(-((bpm-120)/55)**2)),lag,corr))
    _,lag,confidence=max(candidates)
    if confidence<.10:raise ValueError('Beat estimate is weak; use Manual BPM.')
    # Quadratic interpolation of the autocorrelation peak reduces long-song tempo drift.
    scores={l:v for _,l,v in candidates}
    peak=scores[lag];left=scores.get(lag-1,peak);right=scores.get(lag+1,peak)
    den=left-2*peak+right
    shift=max(-.5,min(.5,.5*(left-right)/den)) if abs(den)>1e-10 else 0.
    period=(lag+shift)*step;bpm=60/period
    phase=max(range(lag),key=lambda i:float(np.sum(env[i::lag])))
    duration=(len(x)-nfft)/sr
    # Follow local transients near predicted grid; modest tempo drift is tracked.
    # Retain a bounded period to avoid chasing syncopation or sub-beats.
    beats=[];t=phase*step;local=period
    threshold=max(float(np.percentile(env,70)),float(env.max())*.08)
    while t<duration:
        i=round(t/step);r=max(1,round(.14*local/step));a=max(0,i-r);b=min(len(env),i+r+1)
        picked=t
        if b>a:
            k=a+int(np.argmax(env[a:b]))
            if env[k]>=threshold:picked=k*step
        picked=max(0.,picked)
        if beats and picked<=beats[-1]+.45*period:picked=t
        if picked>=duration:break
        if beats:
            gap=picked-beats[-1]
            if .82*period<gap<1.18*period:local=.80*local+.20*gap
        beats.append(float(picked));t=picked+local
    return float(bpm),beats,float(confidence),float(duration)

def beat_energy(x,sr,beats):
    # Audio dynamics control the movement amplitude, without moving the beat keyframes.
    rms=[]
    for t in beats:
        a=max(0,int((t-.08)*sr));b=min(len(x),int((t+.20)*sr))
        rms.append(float(np.sqrt(np.mean(x[a:b]**2))) if b>a else 0.)
    if not rms:return []
    lo,hi=np.percentile(rms,[15,85])
    if hi-lo<max(.001,hi*.08):return [1.]*len(rms)
    return [float(.65+.60*np.clip((v-lo)/(hi-lo),0,1)) for v in rms]

def manual_beats(bpm,offset,duration):
    return [float(t) for t in np.arange(max(0,offset),duration,60/bpm)]

def pose_at(rig,m,beat_index,phase,style,strength,variation=0):
    # Each beat has rest, accented and return positions. All rotations are local pose deltas.
    pulse=math.sin(math.pi*phase)**2;side=(-1)**(beat_index+variation)
    # Phrase changes every four beats; individual dancers use differing phrase offsets,
    # amplitudes and arm accents while all accents remain on the same musical beat.
    phrase=(beat_index//4+variation)%4
    gain=1.0 if variation==0 else .82+.07*(variation%5)
    strength*=gain
    accent=side*pulse*strength
    sway=.13*math.sin((beat_index+phase+variation)*math.pi)*strength
    is_pet=rig['sb_character'] in {'DOG','CAT','OWL'}
    for name,b in m.items():
        q=Quaternion();sign=1 if name.startswith('Left') else -1
        if name in ('LeftArm','RightArm'):
            drop=.97 if style=='GROOVE' else .72 if style=='PARTY' else 1.10
            if rig['sb_character']=='OWL':drop=.23
            lift=(.46 if style=='PARTY' else .24 if style=='GROOVE' else .11)*pulse*strength
            if phrase==1:lift*=1.5 if sign==side else .42
            elif phrase==2:lift*=1.2 if sign!=side else .65
            elif phrase==3:lift*=1.35
            q=Quaternion((0,1,0),sign*(drop-lift))
            swing=(.50 if style=='PARTY' else .29 if style=='GROOVE' else .13)
            q=Quaternion((1,0,0),sign*accent*swing*(1.0 if phrase%2 else .65))@q
        elif name.endswith('ForeArm'):
            q=Quaternion((0,0,1),-sign*(.35+(.42 if phrase==2 else .22)*pulse*strength))
        elif name.endswith('UpLeg'):
            q=Quaternion((0,1,0),sign*.07*strength+accent*(.14 if phrase==3 else .08))@Quaternion((1,0,0),sign*accent*(.20 if phrase==1 else .10))
        elif name.endswith('Leg'):
            q=Quaternion((1,0,0),.16*pulse*strength)
        elif name in ('Spine1','Spine2','Head'):
            q=Quaternion((0,1,0),sway*(.4 if name=='Head' else .7))@Quaternion((0,0,1),accent*.085)
        b.rotation_mode='QUATERNION'
        rest=b.bone.matrix_local.to_quaternion()
        b.rotation_quaternion=rest.inverted()@q@rest
        if name=='Hips':
            b.location=rest.inverted()@Vector((.035*accent,0,-.034*pulse*strength))
    if is_pet:
        tail=rig.pose.bones.get('tail.001')
        if tail:tail.rotation_mode='XYZ';tail.rotation_euler.z=accent*.35

def animate(context,rig,beats,start,duration,style,strength,variation=0,energies=None):
    from . import reset,set_fk,controls
    reset(rig);rig.animation_data_create();set_fk(rig,True,start)
    m=controls(rig);fps=context.scene.render.fps/context.scene.render.fps_base
    if not beats:raise ValueError('No beats available')
    # Accent is centered exactly on each beat; pre/post transitions bounded by adjacent intervals.
    times=[(0,0,0.)]
    for i,t in enumerate(beats):
        prev=beats[i-1] if i else max(0,t-.3)
        nxt=beats[i+1] if i+1<len(beats) else min(duration,t+.3)
        times.extend([(max(0,t-(t-prev)*.40),i,0.),(t,i,.5),(min(duration,t+(nxt-t)*.40),i,1.)])
    times.append((duration,len(beats),0.))
    # Deduplicate same-frame keys, retaining beat accent instead of rest when coincident.
    keys={}
    for t,i,phase in times:
        f=round(start+t*fps,3)
        if f not in keys or phase==.5:keys[f]=(i,phase)
    for frame,(i,phase) in sorted(keys.items()):
        gain=energies[min(i,len(energies)-1)] if energies else 1.
        pose_at(rig,m,i,phase,style,strength*gain,variation)
        for name,b in m.items():
            b.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=name)
            if name=='Hips':b.keyframe_insert(data_path='location',frame=frame,group=name)
        tail=rig.pose.bones.get('tail.001')
        if tail:tail.keyframe_insert(data_path='rotation_euler',frame=frame)
    a=rig.animation_data.action;a.name=rig['sb_character']+' • Music Dance';a.use_fake_user=True
    return a

def add_sound(scene,path,start):
    editor=scene.sequence_editor_create()
    strips=getattr(editor,'strips',None)
    if strips is None:strips=editor.sequences
    used={st.channel for st in strips}
    ch=next((i for i in range(1,129) if i not in used),None)
    if ch is None:raise ValueError('No free sequencer channel for audio')
    return strips.new_sound(Path(path).name,str(path),ch,start)

class SB_OT_music_file(bpy.types.Operator,ImportHelper):
    bl_idname='storybook.music_file';bl_label='Choose Music (WAV / MP3)'
    filter_glob:StringProperty(default='*.wav;*.mp3',options={'HIDDEN'})
    def execute(self,context):
        p=Path(self.filepath)
        if not p.is_file() or p.suffix.lower() not in {'.wav','.mp3'}:self.report({'ERROR'},'Choose a WAV or MP3 file');return {'CANCELLED'}
        context.scene.sb_music_path=str(p);return {'FINISHED'}

class SB_OT_music_dance(bpy.types.Operator):
    bl_idname='storybook.music_dance';bl_label='Create Beat-Synced Dance';bl_description='Creates editable dance keyframes and adds a soundtrack. Save first: no automatic undo. Existing actions are retained as datablocks.'
    bl_options={'REGISTER'}
    def execute(self,context):
        from . import selected_rigs,studio
        s=context.scene;strip=None
        try:
            path=Path(bpy.path.abspath(s.sb_music_path))
            if not path.is_file() or path.suffix.lower() not in {'.wav','.mp3'}:raise ValueError('Choose an existing WAV or MP3 file')
            targets=studio.cast_rigs(context) if s.sb_music_target=='ALL' else selected_rigs(context)
            if not targets:raise ValueError('Select one or more Storybook rigs')
            fps=s.render.fps/s.render.fps_base;start=s.sb_music_start
            energies=None
            if s.sb_music_auto:
                x,sr=decode_audio(path,bpy.path.abspath(s.sb_ffmpeg_path) if s.sb_ffmpeg_path else '')
                bpm,beats,confidence,duration=beat_analysis(x,sr)
                beats=[t+s.sb_music_offset for t in beats if 0<=t+s.sb_music_offset<duration]
                energies=beat_energy(x,sr,beats)
            else:
                bpm=s.sb_music_bpm;confidence=0
                try:x,sr=decode_audio(path,s.sb_ffmpeg_path);duration=len(x)/sr
                except ValueError:duration=None
                beats=None
            # Insert sound before making any edits to actions. Some Blender builds lack audio support.
            strip=add_sound(s,path,start)
            if duration is None:duration=strip.frame_final_duration/fps
            if duration<=0 or duration>MAX_SECONDS:raise ValueError('Choose audio from 1 second to 10 minutes')
            if beats is None:beats=manual_beats(bpm,s.sb_music_offset,duration)
            if not beats:raise ValueError('No beats inside the audio duration')
            if len(beats)*len(targets)>5000:raise ValueError('Too many rig-beats for safe baking. Use a shorter song or fewer selected dancers.')
            # A stable sort keeps repeated runs reproducible. Every rig gets its own
            # pattern offset, unless the user explicitly requests synchronized choreography.
            targets=sorted(targets,key=lambda r:r.name)
            styles=('GROOVE','PARTY','SOFT')
            from . import dance_clips
            for i,rig in enumerate(targets):
                variant=i if s.sb_music_varied else 0
                style=styles[variant%len(styles)] if s.sb_music_style=='AUTO' else s.sb_music_style
                # Human clips preserve the dance library body motion. Pets use the
                # procedural rig-aware option to avoid extreme humanoid limb movements.
                if s.sb_music_engine=='CLIPS' and dance_clips.available(s.sb_clip_style) and rig['sb_character'] not in ('DOG','CAT','OWL'):
                    style=s.sb_clip_style
                    dance_clips.animate_clip(context,rig,beats,start,duration,style,s.sb_music_strength,variant,energies,bpm,s.sb_clip_phrase)
                else:
                    animate(context,rig,beats,start,duration,style,s.sb_music_strength,variant,energies)
                    rig['sb_dance_clip']='Procedural'
                rig['sb_dance_style']=style;rig['sb_dance_variation']=variant
            if s.sb_music_markers:
                for i,t in enumerate(beats,1):s.timeline_markers.new(f'Dance beat {i}',frame=round(start+t*fps))
            s.frame_end=max(s.frame_end,math.ceil(start+duration*fps)-1);s.frame_set(start)
            s['sb_music_last_bpm']=float(bpm);s['sb_music_last_beats']=len(beats)
            self.report({'INFO'},f'{len(targets)} characters • {bpm:.1f} BPM • {len(beats)} beats')
            return {'FINISHED'}
        except Exception as exc:
            if strip is not None:
                try:
                    e=s.sequence_editor;st=getattr(e,'strips',None)
                    if st is None:st=e.sequences
                    st.remove(strip)
                except Exception:pass
            self.report({'ERROR'},str(exc));return {'CANCELLED'}

CLASSES=(SB_OT_music_file,SB_OT_music_dance)

def register_props():
    S=bpy.types.Scene
    S.sb_music_path=StringProperty(name='Song',subtype='FILE_PATH')
    S.sb_ffmpeg_path=StringProperty(name='FFmpeg path (optional)',subtype='FILE_PATH')
    S.sb_music_auto=BoolProperty(name='Detect beats automatically',default=True)
    S.sb_music_bpm=FloatProperty(name='Manual BPM',default=120,min=40,max=240)
    S.sb_music_offset=FloatProperty(name='Beat offset (seconds)',default=0,min=-5,max=30)
    S.sb_music_start=IntProperty(name='Start frame',default=1,min=1)
    S.sb_music_engine=EnumProperty(name='Dance source',items=[('CLIPS','Motion library','Beat-warp existing dance clips on human rigs'),('PROCEDURAL','Procedural','Generate rhythmic poses without motion clips')],default='PROCEDURAL')
    S.sb_clip_style=EnumProperty(name='Motion style',items=[('AUTO','Auto mix','Mix the dance clips across characters'),('HIPHOP','Hip-hop','Hip-hop and tutting clips'),('LATIN','Latin','Salsa and rumba clips'),('PARTY','Party','Macarena and swing clips')],default='AUTO')
    S.sb_clip_phrase=IntProperty(name='Beats per loop (0 = auto)',default=0,min=0,max=64)
    S.sb_music_varied=BoolProperty(name='Individual choreography',default=True,description='Different dance patterns for every selected rig, on the same beat')
    S.sb_music_style=EnumProperty(name='Style',items=[('AUTO','Auto mix','Different dance styles across the selected characters'),('GROOVE','Groove','Side-to-side rhythmic movement'),('PARTY','Party','Bigger arm accents'),('SOFT','Soft sway','Gentle movement')],default='AUTO')
    S.sb_music_strength=FloatProperty(name='Intensity',default=.8,min=.15,max=1.5)
    S.sb_music_target=EnumProperty(name='Characters',items=[('SELECTED','Selected rigs','Animate selected character rigs'),('ALL','All cast','Animate everyone')],default='SELECTED')
    S.sb_music_markers=BoolProperty(name='Add beat markers',default=True)
def unregister_props():
    for k in ('sb_music_path','sb_ffmpeg_path','sb_music_auto','sb_music_bpm','sb_music_offset','sb_music_start','sb_music_style','sb_music_strength','sb_music_target','sb_music_markers','sb_music_varied','sb_music_engine','sb_clip_style','sb_clip_phrase'):delattr(bpy.types.Scene,k)
def draw(layout,s):
    b=layout.box();b.label(text='Music Dance',icon='SOUND')
    row=b.row(align=True);row.prop(s,'sb_music_path',text='');row.operator('storybook.music_file',text='',icon='FILE_FOLDER')
    b.prop(s,'sb_music_auto')
    if not s.sb_music_auto:b.prop(s,'sb_music_bpm')
    elif s.sb_music_path.lower().endswith('.mp3'):b.prop(s,'sb_ffmpeg_path')
    b.prop(s,'sb_music_offset');b.prop(s,'sb_music_start');b.prop(s,'sb_music_varied');b.prop(s,'sb_music_engine')
    if s.sb_music_engine=='CLIPS':
        b.prop(s,'sb_clip_style');b.prop(s,'sb_clip_phrase')
        from . import dance_clips
        if not dance_clips.available(s.sb_clip_style):b.label(text='No local dance clips: procedural fallback',icon='INFO')
    else:b.prop(s,'sb_music_style')
    b.prop(s,'sb_music_strength');b.prop(s,'sb_music_target');b.prop(s,'sb_music_markers')
    b.operator('storybook.music_dance',icon='ACTION')
    if 'sb_music_last_bpm' in s:b.label(text=f"Last: {s['sb_music_last_bpm']:.1f} BPM / {s['sb_music_last_beats']} beats")
