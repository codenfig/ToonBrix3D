# ToonBrix3D — Storybook Characters v1.7.0

An original stylized Blender character studio: 12 editable procedural characters, prebuilt FK rigs, facial controls, animation presets, optional advanced Rigify generation, and music-driven choreography.

## Install
Download [dist/storybook_characters.zip](dist/storybook_characters.zip). In Blender 4.3+, use Preferences > Add-ons > Install from Disk, enable Storybook Characters, and open the 3D View sidebar (N) > Storybook. Select one or check multiple characters. Choose Lightweight for smooth playback or Enhanced for higher-detail meshes and materials. Keep Prebuilt assets enabled. Save before generating; generation has no automatic undo.

## Music Dance
Select rigs, choose a local WAV or MP3, and create synchronized dances. Automatic beat/onset detection estimates tempo and energy; individual choreography gives each dancer a distinct phrase pattern. Group mode shares a pattern. The public package uses procedural groove, party and soft sway by default. An optional local sampled dance library can be retimed to musical phrases; no third-party motion data or user audio is redistributed. The public release falls back to procedural dance if no compatible local clips exist. PCM WAV needs no external decoder; automatic MP3 requires locally installed FFmpeg. Manual BPM can use the sound strip duration.

See [music guide](storybook_characters/MUSIC_DANCE.md), [user guide](storybook_characters/README.md), and [validation](storybook_characters/VALIDATION.md).

## Build from source
The distribution includes both prebuilt original character libraries. To regenerate those from source:
```bash
blender -b --factory-startup --python-exit-code 1 --python bake_cast.py -- SAFE
blender -b --factory-startup --python-exit-code 1 --python bake_cast.py -- FULL
python build_zip.py dist/storybook_characters.zip
blender -b --factory-startup --python-exit-code 1 --python test_pack.py
```

The optional private build flag `--motions` includes locally owned normalized clips under `storybook_characters/motions/*.json.gz`. Do not redistribute third-party files without permission. Published source and distribution exclude all user songs, FBX source files, normalized motion samples and personal demo projects. The models are procedural prototypes, not hand-sculpted production assets. Music timing is estimated; foot locking and motion-capture-level choreography are not implemented. Linux background testing does not establish interactive macOS stability.
