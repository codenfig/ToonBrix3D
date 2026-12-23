# ToonBrix3D — Storybook Characters v1.4

One installable Blender add-on for twelve original stylized procedural characters,
nine actual Rigify humanoid rigs, three custom anthropomorphic animal rigs, body
motion retargeting, facial shape keys, separate props and demonstration animations.

**Motion upgrade:** optional creation of reusable native Blender Actions for every bundled clip on the selected rig. Private motion-enabled build supports 28 clips; public version retains FBX import without user motion data.

**Lite geometry:** default generation mode uses fewer polygons and consolidated static meshes while preserving all rigs and facial controls. Full Detail mode remains available. See validation for measured reductions.

**Studio upgrade:** character thumbnails, auto-framing, clean viewport toggle, six pose/animation presets, in-place motion, facial controls, 20 independently articulated digit bones per humanoid and left-hand prop snap.

**Visual foundation:** sculpted faces and layered hair, tailored clothing details, visible fingers,
procedural materials, open hood and leather backpack for Shy Boy, and modeled animal tufts.
A new generation is required to see the updated meshes. See the [art direction notes](storybook_characters/ART_DIRECTION.md).

## Install
Download [dist/storybook_characters.zip](dist/storybook_characters.zip). In Blender 4.3+
use Preferences > Add-ons > Install from Disk, enable Storybook Characters and Rigify,
then open the 3D Viewport sidebar (N) > Storybook. Generate one character or all twelve.

Read the [user guide](storybook_characters/README.md) and
[validation report](storybook_characters/VALIDATION.md).

## Source and package
- `storybook_characters/`: installable add-on source
- `build_zip.py`: deterministic file selection and ZIP validation
- `test_pack.py`: Blender headless cast generation tests

```bash
python build_zip.py dist/storybook_characters.zip
blender -b --factory-startup --python-exit-code 1 --python test_pack.py
```

The public source and ZIP deliberately do not redistribute the user's supplied FBX
animations or normalized motion samples. The add-on includes a Mixamo FBX motion
importer/retargeter, so users can apply locally owned FBX clips.
The motion-enabled private build can be generated with `--motions` using local
`storybook_characters/motions/*.json.gz` data from the motion sampler.

This is a procedural animation prototype; the meshes and skin weights need
production polish, and retargeting is body-only with no foot locking, automatic finger motion retargeting
or facial lip sync.
