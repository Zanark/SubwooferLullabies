# Blender artwork workflow: Almost Us

> Canonical technical handoff for the original thirteen-cover production in SongsWorkspace.
> Written from the delivered scripts, render metadata, review record and production history on 2026-10-01.
> This is documentation, not a request to render again. Music and artwork are already complete locally.

## Entry points and scope

Base: `C:\devdesk\homedesk\SongsWorkspace`.
Album: `C:\devdesk\homedesk\SongsWorkspace\Almost Us`.
Paths below are relative to the album unless explicitly absolute.

Open `artwork.html` for the covers and `index.html` for the music. Read
`production\cinematic-art\manifest.json` for the delivered artwork, and the current base's
`.agent-context\STATE.md` for current task state. This runbook explains **how the Blender work was done**,
what went wrong, and how to make a future requested revision without losing provenance or touching audio.

The user rejected simple/repeated SVG designs and requested thirteen different cinematic covers, no humans,
with the existing color anchors allowed. The selected medium was original surreal 3D illustration:
authored geometry, shader materials, lighting, cameras and atmosphere, not photography, a recolored SVG,
a downloaded model pack, stock imagery or an external image-generation service.
No people, faces, hands, silhouettes, mannequins or human statues were included.
The final visual review records no human forms observed; the `people: false` field is not a person detector.
Neither rendering success nor this handoff implies the user's subjective approval.

## The actual production approach

Blender was driven headlessly through its embedded Python interpreter and `bpy`. The assistant authored
Python scene builders; Blender instantiated actual meshes, curves, shader graphs, cameras and lights,
saved editable `.blend` projects, and rendered PNGs. Ordinary system Python then ran a separate
Pillow/NumPy finishing stage. This was not GUI macro playback, a text-to-image prompt pipeline, or a
Blender video/animation export. The delivered artwork is still images; motion-like subjects are posed geometry.

```text
album.json: ID, title, folder, palette
    -> Blender render_cover.py: reset scene and set rendering configuration
    -> scenes_<group>.build(track_id) + artlib.py
    -> authored scene / camera / materials / light / volume / compositor
    -> preview.png + preview-direction.json                 [preview]
    -> scene.blend + sources + scene-direction.json + scene.png [final]
    -> finish_covers.py: typography, falloff, grain and image derivatives
    -> 13 x cover.png / cover.jpg / cover-thumb.jpg
    -> artwork.html / contact sheet / artwork manifest
    -> compile.mjs: production-note links
    -> package.mjs: player, artwork/audio integrity gates, delivery manifest
    -> browser_check.mjs + actual image inspection
```

Four agents authored disjoint modules: `cinematic-signal-scenes` (01-04),
`cinematic-possibility-scenes` (05-07), `cinematic-questions-scenes` (08-10),
`cinematic-after-scenes` (11-13). The parent owned shared helpers, serial rendering, visual review,
typesetting and player integration. Source authoring could proceed in parallel; GPU renders did not.
All four agents completed. Do not revive historical jobs or treat their old running state as current.
No factory was used.

## Blender acquisition and execution environment

The initial missing-tool probe led to the official portable Windows Blender 4.5.14 LTS build.
It was extracted inside the album rather than changing a system installation.

- Executable: `production\tooling\blender\blender-4.5.14-windows-x64\blender.exe`.
- Archive: `production\tooling\blender\blender-4.5.14-windows-x64.zip`.
- Published checksum list: `production\tooling\blender\blender-4.5.14.sha256`, Windows ZIP entry on line 6.
- ZIP SHA256: `b9533d2397ac1984db4466fb23a7a4649391cca93f6e84209f9bcc60d071c8b9`.
- The saved ZIP was checked against that published checksum during installation and again for this handoff.
- Production history records a successful local AMD Radeon 780M Eevee/ray-tracing smoke render.
  That does not establish another machine's GPU support or a tested Cycles GPU backend.
- System-Python finishing dependencies are `numpy==2.3.5` and `Pillow==12.2.0` in `requirements.txt`.
  `bpy` comes from Blender, not from a system-Python package installed for this album.
- Fonts are existing Windows files `C:\Windows\Fonts\BASKVILL.TTF` and
  `C:\Windows\Fonts\segoeui.ttf`. Font files are not redistributed.

One bounded Blender process at a time is the operating rule on this machine. Keep a render's log.
Use `--python-exit-code 1`; a Python script exception must make the Blender process fail.
Do not kill processes by name or use historical PIDs as authorization. No renderer/server remains pending
from the original delivery. Finished covers and the offline gallery do not require Blender to be running.

## Code ownership and interfaces

| File | Responsibility |
| --- | --- |
| `tools\art\artlib.py` | Shared color conversion, materials, primitives, meshes, curves, cameras, lights, water, haze, rocks, ribbon, particles and tree helpers. |
| `tools\art\scenes_signal.py` | Builds 01-04: house, telephone, lanterns, diner. |
| `tools\art\scenes_possibility.py` | Builds 05-07: letters/book, stairways, floating grand piano. |
| `tools\art\scenes_questions.py` | Builds 08-10: labyrinth, rail junction, eclipse boat. |
| `tools\art\scenes_after.py` | Builds 11-13: broken bridge, sinking key, sunrise tree. |
| `tools\art\render_cover.py` | One-track CLI, scene reset, engine, module dispatch, compositor, metadata, exact source snapshots, editable blend, PNG render. |
| `tools\art\finish_covers.py` | Separate system-Python raster finishing, typography, derivatives, gallery and manifest. |
| `tools\compile.mjs` / `tools\package.mjs` | Song-note cover links / complete offline player and delivery integrity. |

The public scene-module interface is `build(track_id)`. It creates the Blender objects and active camera,
then returns a direction dictionary containing `concept`, `alt`, `title_position`, `title_color` and
`exposure`; some scenes include `render_concerns`. The renderer selects the owning module by track range,
validates IDs 1-13, and rejects a scene with no camera. It obtains identity/palette from the corresponding
entry of `album.json`, then writes engine/size/samples/version/source hashes into direction metadata.
`scenes_possibility.py:1094-1100` explicitly requires Blender 4.5 or newer.

The renderer starts from `bpy.ops.wm.read_factory_settings(use_empty=True)`. Scene scripts must build
everything they need; they must not depend on objects left from another track or a GUI session.
The module implementations use explicit random seeds where variation is needed. Preserve those seeds
for controlled iteration; they do not promise bit-identical renders across GPUs, Blender versions or fonts.

## How the actual 3D construction works

### Color and materials

`artlib.rgba` converts hex sRGB values to scene-linear RGB before assigning Blender shader/light colors.
Tuple input is used as supplied; it is not passed through that hex conversion. Do not double-convert it.
`material` uses Principled BSDF with roughness, metallic, transmission, emission and optional
Noise Texture -> Color Ramp base-color variation, plus Noise -> Bump -> Normal.
Shared defaults include IOR 1.45; they are helpers, not calibrated physical measurements.
Scene-specific wood, paper, silk, weathered stone and patinated metal add their own node graphs.
No external texture files or HDRI asset library were required.

### Geometry and dimensions

`cube` starts with a size-1 cube, applies the supplied scale, then bevels edges and adds weighted normals:
its `size` is full dimensions. UV spheres/icospheres use radius-1 primitives and unapplied per-axis scale,
so their scale gives radii, not full diameters. Cylinders use radius and full depth; torus arguments are
major/minor radii. Mixing those conventions creates large proportion errors.

`mesh` creates vertices/faces directly. `curve` creates a 3D Bezier or polyline with physical bevel radius;
auto Bezier handles supply smooth cables/branches. `rod` orients a cylinder along the vector between two
endpoints. `ribbon` constructs a two-edge strip along an authored path, rotates its cross-section to twist,
and adds thin solid geometry. `rock` displaces an icosphere using fractal noise. Particles/leaves can be
batched into one mesh rather than thousands of separate scene objects.

Scenes go beyond generic primitives: the telephone uses a shaped shell/receiver and swept cord;
lanterns use ribbed paper forms and modeled blossom branches; the diner is a constructed room/set;
letters curl as meshes; the piano has a curved case, actual key geometry, soundboard, raised lid, legs
and pedals. `scenes_possibility.py:882-944` shows the piano's materials, outline, brass plate and 96
modeled interior string paths, then its MIDI 21-108 keyboard loop. This is decorative instrument geometry,
not a physical sound simulation or the source of the album's piano audio.

### Cameras and title-safe framing

`camera` points local -Z toward a target with Y as up. It supports perspective focal length,
optional orthographic scale, vertical shift and optional depth of field; DOF focus distance is computed
from the target and the aperture has nine blades. Each scene has its own authored composition.

Typography is added after rendering, not by Blender text objects. Reserve real negative space in the
scene. The Possibility module's `_reserve_title` updates the dependency graph, projects subject bounds
into camera space, and adjusts lens/shift to preserve subject and title space; see lines 92-125 and the
remaining function. It is not a universal automatic composition engine. Other scenes use manually
authored camera placement/shift. Inspect the final crop and long multi-line titles, not just bare renders.

### Lighting and atmosphere

Use subject key, fill, rim and practical/emissive details deliberately, with dark foreground/middle/distant
layers and warm/cool separation. The shared helpers expose area, point and spot lights plus world fill.
Overexposure and too much fill bleached the early versions; more light did not automatically look cinematic.
AgX transforms the scene-linear result; each final scene has its own exposure.

Shared `haze` clears the default nodes, connects Principled Volume to Material Output Volume, and places
that material inside a cube. It has no opaque Surface link. For the stair/piano clouds, the specialized
graph multiplies noise-controlled density by a smooth edge falloff in generated coordinates, avoiding
hard box boundaries. See `_cloud_material`, `scenes_possibility.py:497` onward.
The carrier mesh bounds the volume; it is not meant to read as a solid cloud-shaped boulder.
Shared water is a stylized reflective, noise-bumped surface, not a simulated fluid solver.

## Native rendering settings

The thirteen delivered entries all report Blender 4.5.14 LTS, `BLENDER_EEVEE_NEXT`, 3000 square and
128 samples. Current renderer behavior is in `render_cover.py:29-73`:

| Setting | Value |
| --- | --- |
| Engine used for delivery | Eevee Next |
| Resolution | 3000 x 3000 at 100 percent |
| Render samples | 128 explicitly supplied on the final CLI |
| Ray tracing | Enabled, resolution scale `"2"` |
| Volumetric samples | 48 |
| Shadow pool | Current tool: `"1024"` MB; some valid earlier masters used default 512 MB |
| Threads | Fixed, 8; not a claim that Eevee became a CPU-only renderer |
| Raw output | 16-bit RGB PNG, opaque film |
| Color management | AgX / AgX - Medium High Contrast / per-scene exposure |
| Compositor | Render Layers -> FOG_GLOW, HIGH -> Composite |
| Glare sockets | Threshold 1.8, Size .35, Strength .18 |

The CLI default sample count is **64**, not the final production's 128. `--preview` only changes output
names/saving behavior; it does **not** automatically lower size or sample count. Always pass both.
900px / 48 samples is the bounded revision-preview example below; the earlier guide also documents
900px / 32 samples for an inexpensive layout pass.

There is a `--engine cycles` code branch with denoising/adaptive sampling. It was not the final album
render path. Do not claim equivalent quality/performance, a tested Cycles GPU setup or identical images.

## All thirteen scene identities and color anchors

These are album-specific choices, not global rules for other projects. Exposure values come from the
delivered artwork manifest. Color anchors are catalogue colors, not a claim about the dominant pixel.

| # | Song / concept | Anchor | Exposure |
| --- | --- | --- | ---: |
| 01 | Finding a Home in You (originally Someone): weathered narrow house, amber window, moonlit blue lake and layered mountains. | `#a9bfd0` | .60 |
| 02 | A Little Too Often: mint rotary phone, raised receiver, coiled cord and rainy city bokeh. | `#8fc8b8` | .40 |
| 03 | She Likes Me Too: unequal-height warm paper lanterns and twilight blossoms. | `#efd28b` | .50 |
| 04 | Until Morning: empty teal Art Deco diner, two steaming cups, lamp and rain windows. | `#427778` | .55 |
| 05 | Tell Me Everything: open book, rising curled letters, walnut, ribbon, wax seal and pen. | `#e2d3b5` | -.55 |
| 06 | This Is Getting Serious: two winding stone stairs and brass rails near a high gap over mist. | `#8094a4` | -.30 |
| 07 | I Think I'm Falling: lacquered grand piano, open lid/strings/keys and rose-gold silk above clouds. | `#dba358` | -.50 |
| 08 | The Questions: oblique blue-stone circular labyrinth with deep corridors and a golden book. | `#769bbd` | .15 |
| 09 | What If: coastal three-way rail junction, amber signal and teal storm/lightning. | `#366569` | .35 |
| 10 | The Answer: charcoal origami boat on dark water under a huge silver eclipse. | `#454958` | .35 |
| 11 | Almost Us: wisteria-covered stone bridge halves, missing center and violet gorge. | `#9a88ad` | .55 |
| 12 | Don't Look For Me: ornate brass key sinking diagonally, blue water, bubbles and ribbon. | `#777b83` | .70 |
| 13 | Alone, But Not Empty: asymmetric leafy tree on planted limestone, mint mist and sunrise. | `#aed0b4` | .64 |

## Actual failures, fixes and review lessons

| Failure / symptom | Cause or correction |
| --- | --- |
| Blender script error looked like a successful shell run | Use `--python-exit-code 1`; still inspect logs and output because a warning need not set a failing exit code. |
| Silk shader socket lookup failed | Blender 4.5 Principled input is `Anisotropic`, not `Anisotropic IOR Level`. |
| `RNA_float_set: NodeSocket.default_value not found` from old Glare control | Use `glare.inputs["Threshold"]`, `["Size"]`, `["Strength"]`, not deprecated `glare.mix`. |
| 900px diner looked valid; native render warned `Shadow buffer full` | Default 512 MB / 2048 pages was insufficient at 3000px (about 2818 requested in the production log). Set `scene.eevee.shadow_pool_size = "1024"` and rerender the diner. Bad candidate is only in `04\shadow-buffer-draft`. |
| Huge key rivet covered the wards | Assembly transforms lost primitive scale / used unevaluated transforms. Build a local matrix from live location, rotation and scale, then compose it with the assembly transform. |
| Cloud forms read as floating rocks | Remove opaque surface shading; use volume-only noise density, feathered boundaries and mist layers. |
| Bright rectangular water reflection / pink rectangular sky glow | Area emitters' shapes and specular/volume contributions were visible. Reduce those contributions and use an appropriate emitter shape; do not just dim the whole scene. |
| Water rings resembled wires | Remove decorative curve rings; use subtle surface displacement/bump rather than visible tubing. |
| Flat/bleached scene, cardboard mountains, exposed diner/sky edges | Rebuild terrain/framing and enclosure, introduce depth, reduce excess fill, tune materials/exposure; do not promote the first rendered image. |
| Tree looked muddy or like a toy floating island | Refine planted limestone terrain, asymmetric foliage, sunrise light and title clearance; inspect the actual image again. |

The key fix is exactly `scenes_after.py:564-568`:

```python
local = Matrix.LocRotScale(obj.location.copy(),
                          obj.rotation_euler.to_quaternion(), obj.scale.copy())
obj.matrix_world = transform @ local
```

Do not replace every object's matrix with the same assembly matrix. If using evaluated matrices instead,
update Blender's dependency graph first and preserve the original per-object scale.
The corrected bridge rim is a DISK with specular .15 and volume .25
(`scenes_after.py:422-426`). The boat's lateral sheen is power 350, specular .03, diffuse .08,
volume .10 (`scenes_questions.py:985-988`). Those are scene-specific fixes, not universal lighting defaults.

All previews were individually viewed and weak passes revised. All thirteen final 1000px review images,
the contact sheet and real desktop/mobile player/gallery screenshots were viewed. Track 11 received
another native render after its final emitter artifact was noticed. This is the recorded editorial
inspection, not proof that a user liked every image or that it is photographic.

## Finishing, typography and image outputs

`finish_covers.py` runs outside Blender. It loads the raw image, converts to RGB, applies a restrained
radial vignette, a darker title-zone falloff and deterministic fine grain (seed `8000 + track ID`).
It fits Baskerville titles to at most 85 percent of the width with deliberate per-title line breaks,
adds a subtle legibility shadow, and uses small tracked Segoe UI for `ALMOST US / NN`.
All delivered titles use the lower area. This treatment is shared; the actual scenes are different.

It exports `cover.png` at 3000px, `cover.jpg` at 1600px, `cover-thumb.jpg` at 480px and a 1000px
`review.jpg`. JPEG derivatives use Lanczos resizing and high quality without chroma subsampling.
The unlettered Blender `scene.png` is 16-bit RGB; the finisher's `uint8` pipeline produces
8-bit-per-channel finished images. Do not call the finished cover PNG a 16-bit master.
The `.blend` contains scene/compositor settings, not the final Pillow lettering/grain.

The final finisher rejects partial track selection before it writes: all thirteen artworks are required
to generate the complete manifest/gallery. It rejects source dimensions below 3000, mismatched IDs/titles,
missing editable blends and source-snapshot hash mismatches. Preview mode supports `--tracks=11`
or comma-separated IDs and writes preview derivatives rather than replacing song-folder masters.
Required fonts must exist; there is no silent substitute-font path.

## Source provenance and safe restoration

Each `production\cinematic-art\NN` contains:

- `scene.png`: native, unlettered 16-bit Blender output.
- `scene.blend`: editable scene saved before the final render.
- `scene-direction.json`: concept/alt/exposure, identity, settings, source hashes.
- `sources\artlib.py`, `sources\render_cover.py`, `sources\scenes_<group>.py`: exact render-time Python.
- `review.jpg` and preview assets: convenient inspection derivatives, not substitutes for the native file.

The artwork manifest fingerprints raw scene, finished images, blend, finisher and renderer-source metadata.
Current tools can legitimately differ from a completed track's snapshots because later fixes targeted
another track. Earlier unaffected masters lack `shadow_pool_mb` metadata; missing is **not** zero.
Do not rewrite their JSON/snapshots or rerender merely to homogenize metadata.
Historical settings are best preserved in their original `.blend` and source snapshots.

For an exact historical scene, start with its saved `.blend`. To reconstruct from source, copy the relevant
snapshot into the normal album tool layout in a separate working copy with the needed album metadata.
The snapshots derive paths from `__file__`; they are provenance capsules, not standalone scripts intended
to run directly inside `NN\sources`. Keep the original immutable while experimenting.
Reproducing the scene is not a promise of bit-identical pixels on a different GPU/version.

**The current renderer is not transactional.** It writes direction/snapshots/blend before rendering;
a failed native run can leave those files beside an older `scene.png`. Existing paths alone are therefore
not evidence that the latest render completed. Keep the previous complete delivery before native changes,
check exit/logs and newly written pixels, and only then finish/package. Likewise, final finishing loops
through the set; do not mistake a failed partial run for a fresh complete manifest. This is an operating
precaution, not a claim that this handoff added atomic staging to the existing tools.

## Future requested edit: exact command sequence

Do not run this for an offload, reopen or documentation-only change. Edit only the owning scene module
unless shared behavior is intentionally changing. Archive the current delivery, blend/direction/raw/source
capsule and manifests before overwriting a native master. Preview first; a source edit alone changes nothing
in the published covers.

```powershell
$ErrorActionPreference = 'Stop'
Set-Location 'C:\devdesk\homedesk\SongsWorkspace\Almost Us'
$blender = '.\production\tooling\blender\blender-4.5.14-windows-x64\blender.exe'
if (-not (Test-Path $blender)) { throw 'Documented portable Blender is missing' }
$id = 11
$folder = 'production\cinematic-art\{0:D2}' -f $id
$log = Join-Path $folder 'preview-revision.log'

& $blender --background --python-exit-code 1 --python tools\art\render_cover.py -- --track $id --preview --size 900 --samples 48 2>&1 | Tee-Object -FilePath $log
if ($LASTEXITCODE -ne 0) { throw 'Preview rendering failed; do not promote' }
if (Select-String -Path $log -Pattern 'Shadow buffer full|Traceback|Error:|RNA_float_set') {
    throw 'Review the Blender log before continuing'
}
python tools\art\finish_covers.py --preview --tracks=11
if ($LASTEXITCODE -ne 0) { throw 'Preview finishing failed' }
```

View `production\cinematic-art\11\preview-cover.jpg`. Inspect subject proportions, atmosphere, emitter
artifacts, title clearance and the no-human constraint. Repeat only the changed track until it is worth
a native render. The example is track 11; change both the ID and finisher selector for a different track.

After preserving the current version and explicitly deciding to promote:

```powershell
$ErrorActionPreference = 'Stop'
Set-Location 'C:\devdesk\homedesk\SongsWorkspace\Almost Us'
$blender = '.\production\tooling\blender\blender-4.5.14-windows-x64\blender.exe'
$log = 'production\cinematic-art\11\native-revision.log'
& $blender --background --python-exit-code 1 --python tools\art\render_cover.py -- --track 11 --size 3000 --samples 128 2>&1 | Tee-Object -FilePath $log
if ($LASTEXITCODE -ne 0) { throw 'Native rendering failed; do not finish or package' }
if (Select-String -Path $log -Pattern 'Shadow buffer full|Traceback|Error:|RNA_float_set') {
    throw 'Review the native Blender log before continuing'
}
```

Inspect the newly written native scene and its metadata; a clean preview cannot exclude full-size shadow
failures. Then regenerate the **complete** cover set from the thirteen current native sources:

```powershell
python tools\art\finish_covers.py
if ($LASTEXITCODE -ne 0) { throw 'Complete artwork finishing failed' }
npm run compose
if ($LASTEXITCODE -ne 0) { throw 'Song-note generation failed' }
npm run build
if ($LASTEXITCODE -ne 0) { throw 'Delivery integrity or packaging failed' }
node tools\browser_check.mjs
if ($LASTEXITCODE -ne 0) { throw 'Player/gallery checks failed' }
```

These commands assume the same album working directory. Preview/full rendering uses Blender's Python;
finishing uses system Python; package/browser use Node. For all thirteen native scenes use a serial
`foreach` with per-track exit/log gates, never simultaneous GPU jobs. A final finish includes all thirteen
even when only one raw scene changed.
Restore dependencies only for a missing-dependency environment, not routinely on every resume.
If a font is absent, stop and resolve licensing/availability rather than silently changing the visual output.

## Integration and acceptance gates

`npm run build` runs `tools\package.mjs`; it is not a cloud deployment or Vite build.
It requires thirteen unique artwork IDs, correct titles, concepts/alt text, no-human metadata,
matching cover/blend hashes and a square native-size cover. It also checks existing audio, score,
sample-bank, encoder and audit fingerprints. `npm run compose` refreshes notes but also rewrites generated
scores/album metadata: confirm scores still match audio receipts rather than assuming it is notes-only.

`tools\browser_check.mjs` exercises 39 images at 3000/1600/480, all 26 WAV/MP3 files, track selection,
cover/full-link/alt updates, track 07's 112-second chapter seek, thirteen gallery cards and 1440/390 layouts.
The browser is muted. Review its actual screenshots and the changed final cover after a requested revision.
Technical gates do not replace viewing the artwork or establish listening/subjective acceptance.

The present `visual-review.json` and `audio-preservation.json` describe the completed
`cinematic-covers-20261001` delivery; they are not automatically refreshed by the finisher.
After a future revision, retain old receipts and write a new truthful review/preservation record only
after the corresponding inspections, bound to that revision/delivery. Do not copy forward an old
"reviewed" assertion onto changed images.

Keep all 26 WAV/MP3 bytes unchanged in an artwork-only task. Do not rerender music, re-encode,
retag, or insert embedded APIC art. Keep the current 39:04 listener cut, the 64:28 acoustic archive,
the earlier synthetic study and source/sample licenses intact. The rejected SVG/player/package baseline
is in `production\drafts\svg-covers-v1`; it is evidence/history, not a template to restore.

## Context Mesh and cross-session discovery

This Blender workflow belongs to SongsWorkspace. Its `.agent-context\STATE.md` and the early
`MEMORY.md` section point here; README includes it in the resume sequence. A dedicated zmem procedural
memory describes the safe workflow, and an episodic memory records this requested offload.
Use `zmem read --query "SongsWorkspace Blender workflow"` or search **Blender** in Context Mesh.
Exact memory IDs and the last successful offload marker belong in current STATE, not hardcoded here.

The generated dashboard/index are at
`C:\devdesk\Copilot\CopilotSessions\context-network\output`.
Refresh using the documented `build_context_mesh.py --check` generator; do not hand-edit generated JSON.
Read back the SongsWorkspace focus/memory and the dedicated zmem records/graph connection.
Sibling bases may use this read-only technical reference without copying or modifying this base's state.
Do not imply other projects were converted to Blender, a global art preference was adopted, or files were
automatically synchronized to another machine.

## Evidence map

| Topic | Source |
| --- | --- |
| Tool provenance | `production\tooling\blender\blender-4.5.14.sha256:6`; saved ZIP hash; `.agent-context\JOURNAL.md` production history. |
| CLI, settings, save/render order | `tools\art\render_cover.py:16-92`. |
| Color/material and primitive semantics | `tools\art\artlib.py:9-161`. |
| Camera, lighting, haze/water | `tools\art\artlib.py:164-255`. |
| Procedural rocks/ribbons/particles/tree | `tools\art\artlib.py:258-327`. |
| Camera-space title clearance / volume clouds | `tools\art\scenes_possibility.py:92-125`, `:497` onward. |
| Detailed piano / its framed lighting | `tools\art\scenes_possibility.py:882` onward, `:1051-1100`. |
| Key transform / bridge emitter correction | `tools\art\scenes_after.py:550-568`, `:418-429`. |
| Boat emitter correction / render concerns | `tools\art\scenes_questions.py:975-1013`. |
| Raster operations and complete-set guards | `tools\art\finish_covers.py:36-159`. |
| Audio/art integrity and player references | `tools\package.mjs:15-49`, `:68-78`. |
| Actual delivered settings and asset hashes | `production\cinematic-art\manifest.json`, per-track `scene-direction.json` and `sources`. |
| Completed editorial inspection / limits | `production\cinematic-art\visual-review.json:1-27`. |
| Preserved audio and archived SVGs | `production\cinematic-art\audio-preservation.json`. |
| Existing production guide | `production\guide.html:77-106`. |

Line references describe the source read for this handoff; follow symbols and original render-time
snapshots if later edits move lines. This document adds no render, code, asset or publication changes.
