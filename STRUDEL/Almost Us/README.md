# Almost Us

Thirteen acoustic-romance instrumentals / **39:04**.

[Play the album with chapters](index.html) / [WAV and MP3 masters](../../AUDIO/Almost%20Us/index.html) /
[Song cover gallery](artwork.html) / [Album artwork and formats](../../artwork/albums/Almost%20Us/README.md).

| # | Song | Duration |
|---|---|---|
| 01 | Finding a Home in You | 2:48 |
| 02 | A Little Too Often | 2:54 |
| 03 | She Likes Me Too | 3:00 |
| 04 | Until Morning | 3:24 |
| 05 | Tell Me Everything | 3:04 |
| 06 | This Is Getting Serious | 3:00 |
| 07 | I Think I'm Falling | 3:12 |
| 08 | The Questions | 2:48 |
| 09 | What If | 2:54 |
| 10 | The Answer | 2:36 |
| 11 | Almost Us | 3:24 |
| 12 | Don't Look For Me | 2:42 |
| 13 | Alone, But Not Empty | 3:18 |

## Folder contracts

Each numbered song folder preserves `composition.mjs`, `score.json`, `song.strudel`,
arrangement notes, original render/MP3 receipts, the unchanged 3000px cover master,
1600px JPEG and 480px thumbnail. New `cover-circle.png` is a destination derivative.
Shared composition helpers and the recorded/generated sample bank are local to this album.

WAV/MP3 files live in `AUDIO\Almost Us`, not inside the source folders. The installed
album player and playlist use those paths. The website's MP3 copies are byte-identical
192kbps originals, not new encodes.

`import-manifest.json` is the **current destination mapping** and fingerprints every
transferred/generated artifact. `delivery-manifest.json` and production receipts are
preserved **source-era evidence**: their historical paths, dates and engine hashes have
not been relabeled as new renders. `original_source_files` records the source snapshot.

## Editing and rebuilding

The original authoring project remains at
`C:\devdesk\homedesk\SongsWorkspace\Almost Us`, including archives and portable tools.
Do not revive its rejected earlier releases. The supplied PDF remains there, not in this
repository package. The installed active sources/sample bank are preserved for inspection
and reproducibility; old production guides describe the original authoring layout.

Do **not** run the repository's legacy `tools\export_audio.mjs` on this album. Its
Strudel website engine, sample-loading behavior and 90-180s release policy are different.
Use the original album production tools for an authorized music revision, then explicitly
import the reviewed release. Running the copied original packager would restore its
authoring-layout audio links; it is not the destination installer.

From the repository root:

```powershell
python tools\import_almost_us.py --check
node --test scripts\catalog.test.mjs
npm run build
```

The import command refuses an existing installed album rather than overwriting a partial
or independently edited package. Future revisions need a preserved baseline and an explicit
replacement plan. Source hashes, actual listening acceptance, and rights are different
questions; technical verification does not imply listener approval or legal clearance.

## Provenance

The songs sequence original arrangements from CC0 FreePats guitar/upright piano and
VSCO2 CE bowed-section notes, with disclosed generated support. This is not a live-band
performance. Per-track `RIGHTS.md`, `samples\manifest.json`, original sample licenses and
`production\acoustic-sources` preserve the evidence.

The thirteen existing covers are original Blender scenes with no humans.
`production\BLENDER-WORKFLOW.md` and the exact per-scene render-time source capsules remain
available. Destination artwork copies, square derivatives, vinyl discs and cassette backs
are separate from those unchanged originals. No commit, upload or deployment is implied.
