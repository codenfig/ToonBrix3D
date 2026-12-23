# Storybook Characters / ToonBrix3D v1.4

An offline procedural Blender character add-on. It generates editable meshes, materials,
rigs and accessories in your existing scene; it does not use 3D images as meshes,
require an API key or delete existing scene objects. Original storybook designs,
not exact reproductions of the concept sheets.

## Installation (Blender 4.3+)
1. Download the **installable ZIP**. Do not extract it.
2. Open Blender > Edit > Preferences > Add-ons > menu > Install from Disk.
3. Select the ZIP, then enable **Storybook Characters**.
4. Install/enable **Rigify** (via Extensions/Add-ons depending on Blender version).
   Rigify is not redistributed in the ZIP.
5. In the 3D Viewport press **N** and select the **Storybook** tab.
6. Choose a character and click **Generate Character** or **Generate All 12**.
   Individual characters spawn at the 3D cursor; bulk generation uses a spaced 4×3 grid.
   Select the character placement empty to reposition the whole assembly.
   For animation, select its rig (or any weighted mesh) and enter Pose Mode.

Humanoids use a fitted Basic Human Rigify metarig and generated IK/FK controls if Rigify
is present. Without Rigify they use a simple FK fallback, which the add-on reports.
Dog and cat are anthropomorphic T-pose characters with two tail bones; owl has articulated
wing segments. All three use custom FK armatures, not Rigify-generated quadruped rigs.
Rigify's standard UI may require trusting its embedded generated script; the add-on's
own controls are independent of that script.

## Visual refinement (v1.1)

This revision uses the supplied Shy Boy turnaround as an art-direction target. It adds
sculpted cheek/jaw/nose relief with skin tint, eyelid contours, tapered sculpted hair locks,
shaped fingers, layered garment details and procedural surface microtexture. Shy Boy
has an open cloth hood shell with binding, a brown backpack and shoulder straps,
rectangular flap pockets and a golden umbrella. Animal silhouettes now have modeled tufts
and feather detail. In v1.2 new humanoids include independently articulated digits (two bones per digit). The result is a stylized procedural interpretation,
not an exact or cinematic sculpt of the reference. Existing scene characters are unchanged;
generate new ones using this version.

## Cast

| Character | Type | Signature accessory |
|---|---|---|
| Shy Boy | Rigify human | Yellow raincoat, independent golden-yellow umbrella |
| Knitting Girl | Rigify human | Emissive scarf |
| Elderly Shopkeeper | Rigify human | Glasses and apron |
| Lighthouse Keeper | Rigify human | Emissive lantern, cap |
| Fluffy Dog | Custom biped FK + tail | Red collar |
| Plump Cat | Custom biped FK + tail | Tiny hat |
| Grumpy Fisherman | Rigify human | Bucket |
| Cheerful Baker | Rigify human | Flour-dusted apron and toque |
| Curious Kid | Rigify human | Magnifying glass |
| Sleepy Owl | Custom biped FK + wings | Knit sweater |
| Postman | Rigify human | Satchel with letters |
| Gentle Giant | Rigify human | Flower crown |

## Facial, prop and animation controls

- Blink and smile sliders are driven shape keys (owl has a beak expression instead
  of a smile). No full face rig or automatic lip sync; v1.2 adds independent digit bones.
- Independent held prop assembly roots can be parented to the right-hand deform bone
  with Keep Transform, then positioned by hand to match the grip; Detach returns the
  prop to its character placement root. Wearables are separately modeled and weighted.
- **Idle**, **Wave / flap**, and **Walk in place** generate demonstration actions,
  not polished foot-locked animation. User can edit resulting keyframes in the Action Editor.
- **Reset Rest Pose** detaches the active Action, keeps it as a reusable datablock
  using Fake User, resets all pose transforms and zeroes the facial sliders.
  Active NLA strips/other external constraints may still affect the pose; mute them separately.
- The addon generates a new action for every animation operation; a previous active
  action is preserved, not destroyed.

## FBX animation retargeting
This is skeletal motion retargeting, not machine-learning training. A Mixamo-compatible
FBX with an animated Hips/Spine/Head and left/right limb skeleton is temporarily imported.
The sampler extracts local joint rotation deltas into canonical rest-space axis
coordinates, normalizes hip translation, and encodes the source frame rate. The importer
removes source objects; it may leave unused imported material/mesh datablocks.

**Motion Library** lists bundled clips if available. Select a character rig and a clip,
then click **Apply Selected Motion**. To create a separate action per character in the
scene choose **Apply Motion to All Cast**. Press Space to preview; actions retain fake users.
Use the Blender Action Editor to switch between created actions. The add-on does not
pre-bake all 168 character/clip combinations into an unnecessarily large file.

The private motion-enabled ZIP includes 14 sampled clips from the supplied FBXs:
Bboy Hip Hop Move, Hip Hop Dancing (two variants), Macarena Dance, Rumba Dancing,
Salsa Dancing (three variants), Snake Hip Hop Dance, Standing Up, Step Hip Hop Dance,
Swing Dancing, Tut Hip Hop Dance, Walking Left Turn.

The **public GitHub source/ZIP omits the supplied clips and their derived motion data**
to avoid redistributing user-provided motion assets. It contains the same retargeter:
choose **Import Mixamo FBX Motion** and select your local file.

### Important limitations
- Motion conversion targets body joints only. It maps hands, feet and hips (no finger
  motion); head/neck/spine mapping is approximate. Animals receive anthropomorphic,
  simplified versions of these human motions. Realistic dog gait or owl flight needs
  custom animation. Extreme breakdance movements may exceed the characters' range.
- Orientation and motion scale are heuristic; hips translation and different proportions
  can cause foot skating, floor penetration, joint intersections, or floating props.
  No foot-lock IK pass, collision solver, animation cleanup or machine-learning training.
- Asset meshes are separate procedural components with region-based normalized weights,
  not studio-retopologized continuous skin. Tail/wing FK controls are basic.
- Models are intentionally original interpretations of the storybook brief.
- Tested in Blender 4.3.2 on Linux headless; UI usage and other Blender versions/OS
  are not fully visually verified. See VALIDATION.md for measured tests.
- No UV texture baking, FBX/GLB export validation, commercial motion license assessment
  or automatic lip sync. Only redistribute motions for which you have appropriate rights.

## v1.2 Studio controls

- Thumbnail character picker (actual v1.1 Blender renders), plus the original dropdown.
- Auto frame on generate, Frame Selected / Frame Cast and Toggle Clean View (relationship lines, bones where supported, extras). Clean View affects viewport overlays only, not rendered geometry.
- Six editable keyframed presets: Idle, Wave, Walk, Run, Look Around and Shy Gesture. Play/Pause uses the current timeline. These are demonstration motions, not mocap-quality or foot-locked cycles.
- New humanoid builds have 20 added two-segment digit bones, parented to each hand (on Rigify, the deform hand). Select them in Pose Mode using the **Storybook Fingers** bone collection, or use the left/right Grip/Open buttons. These are custom direct deformation controls, not native Rigify finger modules. Existing v1.1 rigs are not changed.
- New face sliders include brow raise, mouth opening and horizontal/vertical gaze, plus six expression presets. Mouth opening is a stylized interior and lip shape, not a jaw rig or phoneme system; animal facial controls are more limited. Gaze and blink combination may require refinement.
- Snap Prop to Left Hand moves the modeled grip of the five separate held props to the current left hand and closes the fingers on new humanoids. Prop orientation is retained in world space at attachment time; adjust rotation manually if needed. Detach preserves world transform. The original right-hand Keep Transform tool remains.
- In-place root motion removes horizontal source translation while retaining vertical motion. Does not lock feet, solve contacts or prevent collisions.
- Placement-empty selection now resolves its associated character rig.
- Install/enable the ZIP, use Preferences > Save Preferences if the add-on disappears on restart, and use N > Storybook. For full Rigify controls enable Rigify before generating new humanoids. Blender 4.5.16 v1.1 was confirmed by the user, but v1.2 was tested on 4.3.2 only.
- Visual changes are incremental: eye color variation and a movable mouth interior. No cinematic-quality resculpt or photorealistic hair/fur is claimed.

## v1.3 Lite geometry (default)
Generate new characters with **Geometry → Lite (faster)** for lower object and mesh overhead.
The alternate **Full detail** mode retains the v1.2 mesh resolution, separate editable parts and detailed material nodes.
Lite reduces primitive/sweep resolutions, garment subdivision, and microtexture nodes. Static parts with the same deform region and collection are combined into one mesh with material slots; parts with modifiers or independent facial controls remain separate.
Independent held prop roots, digit bones, facial shapes, Rigify/custom FK, and animation retargeting remain available. Umbrella cloth is a single surface without thickness in Lite.
Lite is a generation setting, not an automatic destructive converter for existing characters. Open a fresh scene or hide the existing cast and regenerate. For the fastest viewport, optionally disable Rigify and use fallback FK, turn off viewport overlays and use Solid shading.
Measured in two clean Blender 4.3.2 headless sessions, full cast using identical fallback/custom FK options: 1324 → 555 mesh objects; 502884 → 146304 evaluated faces; 432518 → 140598 base vertices; 20.51 → 11.95 seconds generation; compressed .blend 4586744 → 2706852 bytes. Timings are machine-specific, not measured interactive FPS. Rigify overhead remains in both modes when enabled.

## v1.4 Motion library upgrade
The private motion-enabled build has 28 clip payloads (14 prior plus 14 new). The public ZIP intentionally does not redistribute user-provided animation data.
- Select a Storybook rig or weighted mesh, choose a clip in Motion Library, and click Apply Selected Motion. Apply Motion to All Cast creates a separate native Action on every character. Play/Pause previews it.
- Optional **Create All Actions for Selected Rig** creates one reusable native Action per bundled clip for the selected character only. These actions are kept as fake-user datablocks and can be selected from the Dope Sheet > Action Editor. The active action, scene frame range and current frame are restored. Repeating the operation creates new Actions; use only when needed because it increases memory and .blend size.
- All sampled motion is body-joint retargeting, not machine-learning training. Root motion is preserved unless In-place root motion is checked (only horizontal translation removed).
- Climbing, jumping, getting up, shoves and seated control motions carry source joint and root motion but do not create walls, ladders, physical impact objects, vehicles, or hand/foot contact IK. Manually align props and environment and correct collisions/contacts in animation.
- Animals are stylized bipeds; human-source clips can be applied but are not native animal locomotion.
