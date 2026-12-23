"""Run with Blender -b --factory-startup --python-exit-code 1 --python test_pack.py."""
import bpy, math, wave, array, tempfile
from pathlib import Path
base=Path(__file__).resolve().parent
archive=base/'dist/storybook_characters.zip'
assert bpy.ops.preferences.addon_install(filepath=str(archive),overwrite=True)=={'FINISHED'}
assert bpy.ops.preferences.addon_enable(module='storybook_characters')=={'FINISHED'}
import storybook_characters as sb
from storybook_characters import music
s=bpy.context.scene;s.sb_prebuilt_quality='LIGHTWEIGHT'
s.sb_cast_selection=[i in (0,1) for i in range(12)]
assert bpy.ops.storybook.generate(checked_characters=True)=={'FINISHED'}
rigs=sb.selected_rigs(bpy.context)
assert len(rigs)==2
assert sb.motion.clip_count()==0,'Public build must not include private clips'
assert s.sb_music_engine=='PROCEDURAL'
with tempfile.TemporaryDirectory() as td:
    wav=Path(td)/'click.wav';sr=22050
    data=array.array('h',(int(23000*math.exp(-((i/sr-.1)%.5)*44)*math.sin(((i/sr-.1)%.5)*2*math.pi*520)) for i in range(sr*8)))
    with wave.open(str(wav),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes(data.tobytes())
    x,rate=music.decode_audio(wav);bpm,beats,confidence,d=music.beat_analysis(x,rate)
    assert abs(bpm-120)<3 and len(beats)==16
    s.sb_music_path=str(wav)
    assert bpy.ops.storybook.music_dance()=={'FINISHED'}
    assert len({r['sb_dance_style'] for r in rigs})==2
    s.frame_set(3)
    q1,q2=[r.pose.bones['upper_arm.L'].rotation_quaternion.copy() for r in rigs]
    assert q1.rotation_difference(q2).angle>.05
    s.sb_music_engine='CLIPS';s.sb_music_start=220;s.sb_music_varied=False
    assert bpy.ops.storybook.music_dance()=={'FINISHED'}
    assert all(r['sb_dance_clip']=='Procedural' and r['sb_dance_variation']==0 for r in rigs)
    editor=s.sequence_editor;strips=getattr(editor,'strips',None)
    if strips is None:strips=editor.sequences
    assert len(strips)==2
s.cursor.location=(0,10,0)
assert bpy.ops.storybook.generate(all_characters=True)=={'FINISHED'}
assert len(sb.selected_rigs(bpy.context))==12
assert not any(o.get('sb_held_prop') for o in s.objects)
print('PUBLIC v1.7 PASS: prebuilt generation, beat analysis, distinct choreography, no-clip fallback, soundtrack strips, all cast',flush=True)
