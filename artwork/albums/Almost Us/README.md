# Almost Us artwork

The album has an original, separately modeled Blender scene: two finely ribbed rose-gold
and champagne arcs almost complete an orbit above a violet lake. It is not a reused song
cover. The thirteen song scenes retain their original native pixels and editable sources.
No people, faces, hands, silhouettes or human models are depicted.

## Album formats

| File | Role |
|---|---|
| `cover-master.png` | 3000 x 3000 finished RGB master |
| `cover.png` | 2048 x 2048 opaque website/library PNG |
| `cover.jpg` | 1600 x 1600 JPEG |
| `cover-thumb.jpg` | 480 x 480 JPEG thumbnail |
| `cover.webp` | 1600 x 1600 WebP |
| `cover-circle.png` | 2048 x 2048 RGBA full-disc texture |
| `scene-master.png` | Unlettered native 3000px 16-bit Blender render |
| `scene.png` | 2048px unlettered circle-composition source |
| `scene.blend` | Editable original geometry/materials/lights/camera |
| `sources` | Exact album scene authoring script and shared helper |
| `design.json`, `circle-design.json`, `circle-manifest.json` | Typography, circular layout and fingerprints |

The album circle and the title song's circle use different source scenes and asset keys.
The album has no cassette-back export because it is a collection, not a playable song.

## Song formats

Each `artwork\covers\almost-us-NN-slug` directory contains the same square/JPEG/WebP/circle
set, plus the unchanged original Blender scene, 3000px raw render, direction metadata and
exact render-time source snapshots.

Each song also includes:

- `cassette-back-master.png`: 3020 x 1780 opaque RGB master.
- `cassette-back.png`: 1510 x 890 opaque RGB website texture.
- `cassette-back-preview.jpg`: 755 x 445 preview.
- `cassette-back-design.json`: layout, source fingerprint and reel guards.

The horizontal format follows `docs\cassette-back-cover-design-spec.md`. Each complete
unlettered scene is deliberately recomposed as a feathered central vignette within new
tonal atmosphere. It is not stretched or center-cropped. Titles stay in the upper band;
the focal vignette fits between the two fixed reel guards. Reel holes are not baked in.
Only cassette backs use these landscape textures; library cards and CRT retain squares.
Existing older song cassette textures are unchanged.

## Circular contract and rebuilding

Circular variants reuse `tools\circular_covers.py`'s actual compositor: exact 2048px RGBA,
transparent outside the disc, 41px black rim, at least 5px additional lettering clearance,
subtle grooves, no spindle hole or baked perspective. Title case follows this album's
existing typography. Baskerville Old Face and Segoe UI are rasterized from installed fonts;
font files are not redistributed.

`tools\import_almost_us.py` prepares the imported variants and records them in
`STRUDEL\Almost Us\import-manifest.json`. Use its `--check` option for read-only verification.
The legacy all-cover exporter remains scoped to the original fourteen songs and their album.
Do not use it to overwrite these imported source masters.

For a future authorized album-scene revision, run `sources\album_scene.py` inside Blender
4.5 LTS with explicit `--output`, `--size 3000`, `--samples 128` and `--python-exit-code 1`.
Render into a **new staging directory**, inspect the actual image, then finish and rebind
the import manifest. Never render over the 2048px derived `scene.png` in place.
Historical song scenes must instead use their own `.blend` or exact source capsules.

All assets are local original procedural artwork. Visual inspection does not guarantee
the user's subjective approval. No publication or external image-generation service was used.
