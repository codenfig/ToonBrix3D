"""Build the legacy Blender add-on ZIP; no third-party dependencies."""
from pathlib import Path
import argparse,zipfile
p=argparse.ArgumentParser();p.add_argument('output');p.add_argument('--motions',action='store_true')
args=p.parse_args()
base=Path(__file__).parent
pkg=base/'storybook_characters'
files=sorted(x for x in pkg.iterdir() if x.is_file() and x.suffix in ('.py','.md'))
files+=sorted((pkg/'previews').glob('*.png'))
files+=sorted((pkg/'assets').glob('*.blend'))
if args.motions:files+=sorted((pkg/'motions').glob('*.json.gz'))
out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for f in files:z.write(f,f.relative_to(base))
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None
 assert 'storybook_characters/__init__.py' in z.namelist()
 print(out,len(z.namelist()),out.stat().st_size)
