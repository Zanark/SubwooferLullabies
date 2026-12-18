# STRUDEL - Subwoofer Lullabies

## Almost Us - imported acoustic-romance album

**[Play Almost Us](Almost%20Us/index.html)** / **[source and transfer notes](Almost%20Us/README.md)**.
Thirteen independent songs, **39:04**, with original cinematic covers and recorded
acoustic instruments. The current first song is **Finding a Home in You**.
This is not game/chiptune music. Its complete finite scores, sample bank and original
render receipts use a separate production pipeline; do not apply the legacy duration
policy or rerender it through the game-score exporter.

The import registry is `tools/imported_albums.json`; `scripts/catalog.mjs` combines it
with the legacy catalogue for the website. Imported titles retain their original case.
`python tools\import_almost_us.py --check` verifies all imported media and artwork.

## Legacy fourteen-track collection

Fourteen original release arrangements, each **90-180 seconds**, including an expanded
Eurodance track. Short discovery and cinematic cues have been developed into full album
arrangements, not padded with silence. The original external game/film sources remain
untouched; these release versions are not synchronized replacements for those cues.

## Albums and standalone tracks

**[YeetThatGlowStick](YeetThatGlowStick/README.md)** groups the twelve retro/chiptune
game tracks, from anticipation through perseverance, with its own
[album cover](YeetThatGlowStick/cover.png) and [track gallery](YeetThatGlowStick/index.html).
The non-chiptune **serenity** and independent **euphoria** remain separate title folders.

**[Browse the cover gallery](index.html)**. Every title folder retains:
`title.strudel`, an original **2048 x 2048 PNG** `cover.png`, and a tailored `RIGHTS.md`.
Song titles and title paths are always lowercase. The one-word titles name the intended emotion; previous working titles remain in source
comments for provenance. All game music follows **Blim**, not the Guide's off-screen life.

| # | Title | Use | BPM | Export cycles | Duration | Artwork / note |
|---|---|---|---:|---|---|---|
| 01 | [anticipation](YeetThatGlowStick/anticipation/anticipation.strudel) | Main menu | 92 | 0-48 | 2:05.217 loop preview | [Cover](YeetThatGlowStick/anticipation/cover.png) / [Rights](YeetThatGlowStick/anticipation/RIGHTS.md) |
| 02 | [dismay](YeetThatGlowStick/dismay/dismay.strudel) | Opening cinematic / album arrangement | 80 | 0-32 | 1:36.000 one-shot | [Cover](YeetThatGlowStick/dismay/cover.png) / [Rights](YeetThatGlowStick/dismay/RIGHTS.md) |
| 03 | [vulnerability](YeetThatGlowStick/vulnerability/vulnerability.strudel) | Level 1 / First Light | 92 | 0-48 | 2:05.217 loop preview | [Cover](YeetThatGlowStick/vulnerability/cover.png) / [Rights](YeetThatGlowStick/vulnerability/RIGHTS.md) |
| 04 | [delight](YeetThatGlowStick/delight/delight.strudel) | Item discovery / album arrangement | 120 | 0-56 | 1:52.000 one-shot | [Cover](YeetThatGlowStick/delight/cover.png) / [Rights](YeetThatGlowStick/delight/RIGHTS.md) |
| 05 | [curiosity](YeetThatGlowStick/curiosity/curiosity.strudel) | Level 2 / Someone Was Here | 88 | 0-48 | 2:10.909 loop preview | [Cover](YeetThatGlowStick/curiosity/cover.png) / [Rights](YeetThatGlowStick/curiosity/RIGHTS.md) |
| 06 | [determination](YeetThatGlowStick/determination/determination.strudel) | Level 3 / The Long Climb | 96 | 0-48 | 2:00.000 loop preview | [Cover](YeetThatGlowStick/determination/cover.png) / [Rights](YeetThatGlowStick/determination/RIGHTS.md) |
| 07 | [loss](YeetThatGlowStick/loss/loss.strudel) | Late-Level-3 C-19 / album arrangement | 96 | 0-40 | 1:40.000 one-shot | [Cover](YeetThatGlowStick/loss/cover.png) / [Rights](YeetThatGlowStick/loss/RIGHTS.md) |
| 08 | [courage](YeetThatGlowStick/courage/courage.strudel) | Headlamp discovery / album arrangement | 96 | 0-48 | 2:00.000 one-shot | [Cover](YeetThatGlowStick/courage/cover.png) / [Rights](YeetThatGlowStick/courage/RIGHTS.md) |
| 09 | [resilience](YeetThatGlowStick/resilience/resilience.strudel) | Level 4 / Flood Levels | 80 | 0-32 | 1:36.000 loop preview | [Cover](YeetThatGlowStick/resilience/cover.png) / [Rights](YeetThatGlowStick/resilience/RIGHTS.md) |
| 10 | [hope](YeetThatGlowStick/hope/hope.strudel) | Level 5 / Near the Surface | 88 | 0-48 | 2:10.909 loop preview | [Cover](YeetThatGlowStick/hope/cover.png) / [Rights](YeetThatGlowStick/hope/RIGHTS.md) |
| 11 | [relief](YeetThatGlowStick/relief/relief.strudel) | Surface ending / album arrangement | 80 | 0-40 | 2:00.000 one-shot | [Cover](YeetThatGlowStick/relief/cover.png) / [Rights](YeetThatGlowStick/relief/RIGHTS.md) |
| 12 | [perseverance](YeetThatGlowStick/perseverance/perseverance.strudel) | Complete game theme | 92 | 0-64 | 2:46.957 one-shot | [Cover](YeetThatGlowStick/perseverance/cover.png) / [Rights](YeetThatGlowStick/perseverance/RIGHTS.md) |
| 13 | [serenity](serenity/serenity.strudel) | Deep-calm underwater jazz theme | 60 | 0-44 | 2:56.000 one-shot | [Cover](serenity/cover.png) / [Rights](serenity/RIGHTS.md) |
| 14 | [euphoria](euphoria/euphoria.strudel) | Full-length original Eurodance arrangement | 128 | 0-72 | 2:15.000 one-shot | [Cover](euphoria/cover.png) / [Rights](euphoria/RIGHTS.md) |

## Playback

These are editable **Strudel sources, not rendered WAV/MP3 files**. Paste one complete
file into https://strudel.cc/ and start from a stopped clock. One-shot clocks may keep
running after the notes end; Stop and Play to replay. Sampled instruments need network
access initially. Let them load before recording/exporting the complete track.

Use the table's export cycles, 48000 Hz, and Multi Channel Orbits **off** for a stereo
preview. Loop durations describe one full written form, not a mastered seamless loop.
Do not cut off echoes or assume a cold export makes a click-free repeating asset.
serenity is the latest sparse 60-BPM version, with water gain 0.1 and export end 44.

courage develops the legacy discovery sketch; **loss** develops the C-19 musical ideas
as a 100-second release arrangement. Neither replaces the separately timed film cue.
euphoria is a 135-second original with a developed drum groove, contrasting breakdown,
resonant bass replies, metallic FM syllables and laser-like synth textures.

anticipation and vulnerability retain their selectable stem/handoff modes. determination
retains its story presets; hope retains the post-final-journal preset. The collection does
not change those defaults. The menu/Level-1 forms now span 48 cycles.

`CUE_SHEET.txt` and `MENU_LEVEL01_TRANSITION.txt` begin with current release instructions;
their clearly marked historical sections describe the original game versions.
`catalog.json` records current durations and source/cover hashes. The shared duration
policy is `tools/audio_policy.json`; packaging and WAV/MP3 export reject out-of-range tracks.

## Rights are assessed, not guaranteed

Each `RIGHTS.md` is specific to its source's instruments and provenance. The estimates
are qualitative: **no invented percentages, automated-claim clearance or "copyright-free"
guarantee**. Composition copyright, sample permission, automated claims and eligibility
to claim other people's videos are different matters. No audio was uploaded for checking.

Do not infer a blanket music/sample licence from this repository. Read the sampled-track
notes in particular before release, attribution or Content ID enrolment.

## Original cover artwork

The twelve retro game cues have original **256 x 256 layered pixel illustrations**.
**serenity** and **euphoria** have smooth **2048 x 2048 digital illustrations**, not pixel art.
All retro/pixel covers use **Cascadia Mono** for titles, wordmarks, captions and numbers.
The two smooth covers retain **Segoe UI Light / Segoe UI**. All fourteen share lowercase
type, consistent spacing and restrained labels. Pixel scenes are enlarged 8x with nearest-neighbor scaling; lettering
is composed separately, so the finished covers are not exclusively pixel-grid exports.
No characters are depicted: empty spaces, worn infrastructure, objects and light carry
the story and its emotion.

[Artwork sources and export instructions](../artwork/covers/README.md) live separately
from the song bundles. Each pixel scene is a standalone layered SpriteCanvas
project, below the editor's cell limit. Image scenes retain their original drawing recipes;
every cover has an editable typography design. No stock imagery, copied game sprites or
font files are distributed. SpriteCanvas's shared model and renderer run locally without
changing the live studio. No image-generation service or review proposal was used.

## Rebuilding a separate copy

The packaging inputs are in `..\tools`. The builder needs Python with Pillow and the
saved artwork sources/exports in `..\artwork\covers` and `..\artwork\albums`.
Album membership and order come from `tools/album_catalog.json`. It refuses to overwrite
an existing output, checks that source files do not change during the copy, and stages
the collection before publishing the completed folder. It copies current checked artwork
exports rather than regenerating earlier cover designs.

```powershell
python .\tools\build_library.py --output "C:\path\to\new-library"
python .\tools\build_library.py --verify-only --output ".\STRUDEL"
```

All fourteen canonical release scores are kept in `..\tools\sources`. Rebuild from
these, not from the shorter external game drafts. `--source-dir` is an explicit import
override. Commands run from the repository root, not from inside STRUDEL.
