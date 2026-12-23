# Validation — Blender 4.3.2, Linux (headless)

Performed with the procedural implementation, real Blender and Rigify.

| Test | Result |
|---|---|
| Python compile / add-on register | PASS |
| Install ZIP from disk, enable add-on | PASS |
| Individual generation operator, bundled-motion button, reset operator | PASS: installed ZIP, Sleepy Owl and Rumba |
| Bulk generation operator | PASS: 12 characters |
| Rigify humanoid generation | PASS: 9 characters, 222 bones each |
| Custom animal armature generation | PASS: dog and cat 31 bones; owl 29 |
| Normalized vertex weight inspection | PASS: all weighted character mesh vertices map to deform bones and sum to 1 |
| Blink driver evaluation | PASS on all 12 |
| Wave preset Action creation, rest reset / preserve Action | PASS on all 12 |
| Save generated cast and reopen Blender file | PASS |
| Visual cast render | PASS (procedural character appearance inspected) |
| Supplied FBX imports and sampling | PASS: 14/14 clips, 22 mapped source joints per clip |
| Source frame rate retained | PASS: 13 clips 30 fps; Macarena 60 fps |
| Motion application | PASS: Walking Left Turn clip generated separate keyframed actions and changing controls on all 12 characters |
| Actual dance mesh deformation | PASS: Shy Boy's hand mesh changed position by 0.06148 m between sampled Rumba frames |
| Other animation pairings | Not individually tested end-to-end |
| Entire cast playing simultaneous long dance clips | Not performance-tested |
| Finger/facial lip-sync retarget, foot locking, collision correction | Not implemented |
| Other Blender versions/OS, interactive UI workflows, every advanced Rigify feature | Not exhaustively tested |

All meshes are procedural proxies, not final film-quality characters. The prototype's
front render was checked for the presence of all 12 characters and requested props.
Some joins and garment detail intersections may need cleanup. The motion actions are
editable and body-only. Motion extraction does not redistribute source FBX files.

## v1.1 art-pass regression (Blender 4.3.2)
* Bulk generation: 12/12 passed. All nine generated Rigify rigs have 222 bones; dog and cat 31, owl 29.
* Normalized deform weights, blink drivers, wave Action and rest reset: passed on all 12 regenerated characters.
* Native file saved and reopened: passed. Actual front-view full cast rendered and visually reviewed.
* All 14 private clip payloads validated. Walking Left Turn produced changing mapped controls for all 12.
* Rumba Shy Boy hand evaluated mesh displacement: 0.06162 m.
* ZIP installation, generation of Owl and Boy, Rumba motion button, reset, new hood/backpack/finger geometry, and eyelid contour driver: passed from the installed v1.1 build.
* New visual assets remain procedural prototypes; no independent finger rig, facial lip sync, realistic groom or cinematic fidelity guarantee.

## v1.2 studio regression (Blender 4.3.2, Linux headless)
- Private v1.2 ZIP: installed, enabled, disabled and re-enabled; 12 icon entries and 14 motion entries.
- All 12 regenerated: nine Rigify rigs (242 bones each), dog/cat (31 each), owl (29). All mesh weights normalized; blink, wave Action and reset verified. Saved cast file successfully.
- Shy Boy in both fallback FK and Rigify: 20 digit joints present and evaluated finger meshes deform on grip; fallback release restores rest mesh. Rigify prop snap succeeded; fallback measured grip anchor coincident with the center of the left hand.
- Fallback Shy Boy: new expression preset updated driven mouth and gaze shape keys. Six demonstration presets created Actions. In-place Walking Left Turn horizontal root translation was zero. Placement root selection, frame and clean-view operators returned FINISHED.
- Thumbnails are actual previous-version Blender renders, not new concept images. Actual interactive thumbnail picker layout and playback toggling require GUI verification; headless tests validate data and registration only.
- Visual character quality remains a procedural prototype. No automatic lip sync, native Rigify finger module, full IK/FK snap, ground contact or foot locking. Motion transfer remains body-only. v1.2 has not been tested in the user's Blender 4.5.16/macOS environment.
- Final motion regression reopened the generated cast, validated all 14 local clips, applied Walking Left Turn on all twelve rigs, and measured Shy Boy Rumba hand-mesh displacement of 0.06162 m.
- Public ZIP: no bundled animations (expected); installation, all six presets on fallback Shy Boy, digit deformation and pose/prop controls on fallback and Rigify, and disable/re-enable passed.

## v1.3 Lite mode
Blender 4.3.2, separate clean background processes, all twelve characters with fallback/custom FK. Full vs Lite: 1324/555 mesh objects, 432518/140598 base vertices, 502884/146304 evaluated faces, 20.51/11.95 s generation, 4586744/2706852 bytes compressed .blend. All deform weights normalized and blink tested on every character in both modes. Lite Shy Boy generated with Rigify, finger deformation, umbrella snap/detach and Rumba animation Action passed. The initial evaluated-mesh consolidation experiment crashed; replaced by raw-mesh merge of modifier-free static objects, which passed. Full mode unchanged except for optional quality selection. Not a measured FPS/GPU benchmark; interactive macOS Blender 4.5.16 remains unverified. Full-style visual fidelity is not guaranteed for simplified meshes.

## v1.4 motion regression (Blender 4.3.2, Linux headless)
- 14 newly supplied FBX clips sampled with all 22 recognized body joints at 30 fps. Earlier 14 retained; all 28 payloads validated.
- All 14 new clips tested on every one of the 12 Lite cast rigs (9 fallback FK humanoids and 3 custom FK animals): 168/168 action-creation and pose-change checks passed.
- All 14 new clips tested again on a newly generated Lite Shy Boy Rigify rig: 14/14 passed.
- The tests check native Action creation, frame range and varying joint rotations; they do not certify polished contacts, foot locking, prop interaction, or believable quadruped motion.
- Installed private v1.4 ZIP in a clean profile; selected Running, created all 28 reusable Actions for fallback Shy Boy, verified distinct clip tags and fake-user persistence, restored original action and frame range, and disabled/re-enabled add-on successfully.
