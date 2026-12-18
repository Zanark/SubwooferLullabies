# Archived first pixel-cover edition

**Historical only.** These September 26 covers were superseded by the
[genre-aware collection](../../covers/README.md). Original casing, bitmap lettering,
sources, hashes and rendered images are retained as a revision record, not current
production artwork. On September 27, character depictions were also removed from the
three affected archived scenes, all their exports and the browsing collection.
Decorative droplet symbols were subsequently removed from **Anticipation,
Vulnerability, Curiosity, Resilience and Serenity**, including their editable layers,
native/preview/full exports and corresponding collection frames. Actual environmental
water, reflections and ripples remain. Only the symbol pixels were changed in the saved
projects; unrelated artwork and all nine unaffected covers were preserved byte-for-byte.
The shared droplet helper and its calls were also removed from the historical recipe.
The later September 27 lighting/support pass revises **all fourteen** covers: depth and
light falloffs use localized pixel dithering between neighboring swatches. Masonry seams,
record grooves, cassette reels, lettering and other hard material edges remain crisp.
Glowsticks and props now have visible support or water contact; ladder rungs recede toward
the hatch, switchback stairs connect to wall landings, daylight shafts share a direction,
and the underwater piano/bench meet the seabed. Dismay intentionally remains a falling-debris
cinematic. These are coherent stylized compositions, not physically certified simulations.
The consistency follow-up removes Delight's floating sparkle crosses, gives Determination
shared rail/rung geometry and wall standoffs, replaces Resilience's nested rings with one
bolted flange and a continuous interior, and sizes Relief's loose lid to the opening.
Courage and Hope use RGB-mixed, see-through lighting quantized with native pixel dithering;
this retains underlying surfaces rather than replacing them with opaque light triangles.
The [inspection receipt](inspection-20260927.json) records per-title changes, unchanged
metadata/lettering, opened-preview hashes, exact changed paths and validation results.
This visible archive follows the environment-only, no-decorative-droplet direction; it
is not a byte-identical snapshot of the earlier artwork. The first-edition exporter is
not a supported production entry point; use the current mixed-media pipeline.

Original artwork drawn programmatically as editable pixels and rendered with SpriteCanvas's
shared model and PNG renderer. SpriteCanvas is the editor/renderer, not an image-generation
service. No stock artwork, copied game sprites or third-party font binaries are included.

**[Browse the saved artwork](index.html)**. All covers were created and saved directly at
the user's request; no studio proposal or acceptance was submitted.

## Files and resolution

Each title folder contains its authoritative `Title.spritecanvas.json`, a native `128 x 128`
PNG, a `512 x 512` preview, and a `2048 x 2048` cover export. Enlargements are exact nearest-
neighbor pixel copies: 4x and 16x, without antialiasing or invented extra detail.

All source projects have seven useful layers: atmosphere, architecture, main subject,
details, lighting, foreground/water, and original pixel lettering. Backgrounds are opaque;
unpainted pixels in individual layers remain transparent. Each cover uses at most 16
deliberate palette swatches.

`collection.spritecanvas.json` is a derived browsing project with one static cover on each
of 14 frames. The frames are **not an animation**; their 10-second durations simply avoid
rapid cycling if Play is clicked. The complete collection contains 1,605,632 editable cells,
under SpriteCanvas's two-million-cell limit.

`manifest.json` maps frame numbers to titles and records source/export hashes. The original
blank studio baseline was revision 3; its ID is retained in the saved collection. The live
studio was not replaced. Private handoffs are kept outside this repository.

## Historical sources

The individual SpriteCanvas documents can still be opened as local files. Do not install
these archived covers over the current mixed-media edition. The archive-only exporter
reads saved projects without redrawing them, preserves collection/frame metadata, and
updates all 42 PNGs plus source/native/preview/full-export hashes:

```powershell
node .\artwork\archive\pixel-covers-v1\export_pixel_covers.mjs --studio-root C:\devdesk\gamedesk\SpriteCanvas
node .\artwork\archive\pixel-covers-v1\export_pixel_covers.mjs --studio-root C:\devdesk\gamedesk\SpriteCanvas --check
```

The maintained recipe is explicitly separate from ordinary export. Before changing it,
use `draw_pixel_covers.mjs --studio-root <SpriteCanvas> --snapshot <local-json-path>`.
After editing the recipe, `--merge <that-snapshot>` changes only recipe-delta cells,
retains unrelated saved edits, and refuses overlapping conflicts or sources changed since
the snapshot. It preserves project IDs, layer metadata, frame IDs/durations and bitmap
lettering unless explicitly changed in the recipe. Then run the exporter and open the
previews. `--check` compares all saved cells against the recipe; a difference can be an
intentional manual edit, not a reason to redraw it. Locked content is rejected before writes.
Neither script accesses the live studio or supports installation into STRUDEL.

Current editing/export instructions remain in `artwork/covers/README.md`; its entry point
is `tools/cover_pipeline.py`, not either archival script.

Music sources and platform/sample-risk conclusions were not changed by the artwork work.
Each song's rights note records the new pixel-art provenance without claiming legal clearance.
