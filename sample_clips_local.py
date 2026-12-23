"""Run with Blender: blender -b --python sample_clips_local.py -- /path/to/fbx_folder"""
import sys,re,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from storybook_characters import motion
if '--' not in sys.argv or len(sys.argv)<=sys.argv.index('--')+1:
 raise SystemExit('Supply the local FBX directory after --')
base=Path(sys.argv[sys.argv.index('--')+1]).resolve()
files=sorted(base.glob('*.fbx'))
if not files:raise SystemExit('No FBX files found')
for p in files:
 data=motion.extract(bpy.context,p)
 name=re.sub(r'[^a-zA-Z0-9]+','_',p.stem).strip('_')
 motion.write_clip(data,motion.MOTION_DIR/(name+'.json.gz'))
 print('CLIP PASS',p.name,len(data['frames']),data['fps'],flush=True)
