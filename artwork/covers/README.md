# covers

Fourteen original compositions, one restrained lowercase cover identity. The approved
subjects are retained: sewer arches, a fall, a precarious empty ledge, a discovery, a cassette,
a ladder, a waiting lamp, a beam, floodwater, roots, daylight and an ascending journey;
plus an underwater piano and a neon record.

**Environmental storytelling only:** no depicted characters, faces, bodies or character
silhouettes. Scale, broken infrastructure, worn routes, abandoned objects, water and light
carry the narrative. The empty ledge suggests exposure; damaged rungs and polished rails
suggest repeated effort; fading light markers lead up the switchback journey.
Decorative droplet icons are not a collection-wide motif. Water, caustics and reflections
remain where they belong in the environment; the music's droplet sounds are unchanged.

Lighting gradients interpolate actual colors rather than traversing unrelated palette
indices. Native-pixel dithering breaks up glow and depth bands; translucent, feathered
light shafts leave the masonry visible. Solid material edges, fittings and grooves stay
distinct from atmospheric lighting. Smooth covers retain their non-pixel finish.

The scenes also preserve visual cause and effect: objects rest on water, pavement,
shelves or supports; the ladder has aligned rungs, wall standoffs and feet; stair flights
join supported landings; the displaced manhole lid fits its opening. The opening
cinematic deliberately retains falling rubble. These are coherent stylized illustrations,
not engineering drawings or physically simulated renders.

## Sources and media

- Twelve retro/chiptune game cues: `title/title.spritecanvas.json`, seven preserved
  scene layers plus two editable texture layers on a genuine **256 x 256 native
  grid**. `scene.png` is the native composite.
- `serenity` and `euphoria`: original smooth **2048 x 2048** `scene.png` illustrations.
  Their original drawing source is `tools/image_cover_scenes.py`, not a SpriteCanvas
  project, stock photograph, upscaled pixel drawing or external image-generation result.
  The protected illustration is retained byte-for-byte as `scene-base.png`; two
  transparent 2048px texture PNGs composite into the current `scene.png`.
- Every `design.json` stores separately editable lowercase titles, font references,
  layout, colors and caption settings. Final `cover.png` is 2048px; `preview.png` is 512px.

Pixel scenes are enlarged 8x with nearest-neighbor interpolation after native-grid
shading. Clean antialiased **monospace** typography is added at output size. Consequently the final
covers contain pixel imagery **and smooth lettering**, not exclusively enlarged pixels.
Each nine-layer SpriteCanvas project uses 589,824 editable cells. There is deliberately no combined
twelve-frame project: that would exceed the editor's two-million-cell limit.

Open an individual project as a local document in SpriteCanvas when editing it.
The export pipeline uses its shared model/PNG renderer locally. It does not submit a
proposal, accept artwork or overwrite the running studio's workspace.

## Material-mapped dithering and hatching

[`tools/cover_texture.py`](../../tools/cover_texture.py) adds deterministic textures
to **saved sources**, without redrawing the scenes. Each cover's `texture.json`
defines its own material regions, directions and strengths. The two added pixel
layers are **ordered tonal stipple** and **material hatching**. Their transparent
cells are editable normally in SpriteCanvas; hiding both restores the original art.
Project IDs, the original seven layers, their pixels/settings and the working
palettes are preserved. Existing notes referring to seven scene layers describe
that unchanged underlying drawing, not these two additive passes.

- Arch and outfall marks bend with the masonry; short oblique cuts follow planar
  brick, steel, stone and rubble faces. Walkway/paving marks recede with perspective.
  Crosshatching is restricted to deeper planar shade, not spread across the image.
- Dither density follows the existing light's penumbra on eligible materials.
  Mortar, material boundaries, silhouettes, water/reflections, light cores and fine
  fittings are excluded. Small protected faces can deliberately receive no marks.
- `serenity` retains smooth shading with fine, mesh-mapped ebony/lid engraving and
  water-column stipple. Keys, strings, brass, caustic cores and reflections remain clear.
- `euphoria` uses broken curved intaglio marks between the vinyl's groove crests,
  restrained plinth engraving and fine halo stipple. Its label, spindle, light tube,
  reflective highlights and floor reflection are protected.
- Typography is composed **after** these passes. No letter, font, baseline, tracking,
  title position or caption setting is textured or revised by this recipe.

Normal export reads saved texture edits; it does **not** rerun the recipe. Smooth
layers are `texture-dither.png` and `texture-hatching.png`, native RGBA with editable
alpha masks. `texture.json` lists their compositing order. Source hashes in the
manifests cover these files and the protected base as well as the final composite.

To deliberately regenerate only recipe-owned texture layers, or verify a replay:

```powershell
python .\tools\cover_texture.py --apply
python .\tools\cover_texture.py --check
```

These commands include the twelve pixel songs, two smooth songs and the album.
`--titles anticipation serenity` restricts the pass. `--root <repository-shaped-copy>`
supports private candidates. Regeneration refuses independently edited base art,
locked texture layers, changed layer settings or hand-edited effect pixels.
Use normal export to preserve those manual edits. Rebase material masks explicitly
after a scene-geometry change; do not remove the guards to force an old recipe onto it.
The historic archive is never an input or output.

## Re-export without redrawing

From the repository root, with Python/Pillow/NumPy, Node and the SpriteCanvas checkout:

```powershell
python .\tools\cover_pipeline.py --studio-root "C:\devdesk\gamedesk\SpriteCanvas"
python .\tools\cover_pipeline.py --studio-root "C:\devdesk\gamedesk\SpriteCanvas" --check
python .\tools\cover_pipeline.py --studio-root "C:\devdesk\gamedesk\SpriteCanvas" --install
```

The first command renders **saved** editable sources and typography. `--check` is
read-only. `--install` replaces all fourteen song cover PNGs and synchronizes metadata,
rights-note artwork provenance and galleries, after guarding the installed music/cover
hashes. It does not change score bytes or music-rights conclusions.
It respects `tools/album_catalog.json`: twelve retro bundles live under
`STRUDEL/YeetThatGlowStick`, while serenity and euphoria remain at the collection root.
The separate [album artwork](../albums/YeetThatGlowStick/README.md) must be exported
before installation; the installer includes its checked cover and regenerates album pages.

To intentionally regenerate scenes from their original drawing recipes, use `--draw`.
Existing source folders require the additional explicit `--redraw` switch. These switches
replace manual artwork/design edits and are **not** the normal export route.
An existing texture stack additionally blocks scene redrawing: archive the complete
source folder first. This prevents a new drawing from silently reusing old masks
or, for smooth art, being replaced again by the old protected base.
Pixel drawing also requires `--handoff` pointing to the protected blank SpriteCanvas
handoff recorded in each `provenance.json`. `--titles title ...` limits drawing/export;
installation always requires a complete fourteen-cover export.

## Type and image provenance

All scene imagery is drawn locally from original code; no external image assets or game
sprites are included. Every text element on retro/pixel covers uses locally installed
**Cascadia Mono**: titles, wordmarks, captions and collection numbers, in all export sizes.
The renderer rejects proportional lettering on these covers. The older pixel archive's
original bitmap fonts already have fixed-width character cells.

The smooth `serenity` and `euphoria` covers retain **Segoe UI Light** and **Segoe UI**.
Wordmarks, numbers and captions use shared text baselines, never individually
top-aligned letters. Wordmarks use 48px type and captions 40px at the 2048px source
size, with natural spacing and a consistent 128px left margin. These correspond
to 12px and 10px font sizes in the 512px previews.
Font hashes are recorded so a different font cannot silently
change an export. Reproduction requires the matching installed fonts or an explicit
design/font-hash update. Font binaries are **not** distributed.

Cascadia Mono is published under the
[SIL Open Font License 1.1](https://github.com/microsoft/cascadia-code/blob/main/LICENSE);
documents created with the font do not inherit its font-software licence.
For Segoe UI, Microsoft's [font-output FAQ](https://learn.microsoft.com/en-us/typography/fonts/font-faq)
permits graphic output under the applicable software licence and distinguishes this from
redistributing font files. Rasterized lettering does not embed the font software. This
does not establish exclusive copyright in AI-assisted artwork or clear the songs' sample
rights. Read the individual `RIGHTS.md` notes.

The previous all-pixel covers and recipes remain under `artwork/archive/pixel-covers-v1` as a
historical reference only. They are not used by the current packaging pipeline.
