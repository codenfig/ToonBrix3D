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
