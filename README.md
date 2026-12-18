<p align="center">
  <img src="docs/assets/subwoofer-lullabies-logo.svg" alt="Subwoofer Lullabies" width="820">
</p>

<p align="center">
  Original code-composed music, editable Strudel scores and a PS1-style cassette player.
</p>

<p align="center">
  <a href="https://zanark.github.io/SubwooferLullabies/"><strong>Play the cassette archive</strong></a>
  · <a href="STRUDEL/README.md">Browse the scores</a>
  · <a href="artwork/covers/index.html">View the cover gallery</a>
</p>

## STRUDEL collection

[**Almost Us - play the complete 13-song album**](STRUDEL/Almost%20Us/index.html)
is now installed locally alongside the original collection. **39:04**, acoustic romance,
with **Finding a Home in You** first. It retains its own finite-score engine, recorded
instrument bank and independent musical identities; it is not a retro game album.

The original collection below remains unchanged:

[Browse the cover gallery](STRUDEL/index.html) or [open the track catalogue](STRUDEL/README.md).

Each of the **14 one-word song folders** contains its current `.strudel` score, an
original `cover.png`, and a source-specific `RIGHTS.md` upload-risk assessment.
The collection includes the game music, both themes, expanded discovery/cinematic
arrangements, and a full original Eurodance track. Every current release is **90-180
seconds**. Older revisions are not duplicated.

The music files are editable sources, not rendered audio. Copyright notes explain
known sample obligations and remaining uncertainty; they are not legal clearance or
a promise that uploads will never receive automated claims.

## Playable audio

The collection can be rendered locally as **stereo 48 kHz, 16-bit PCM WAVs** using
Strudel's browser audio engine. From the repository root, with Node.js 24 and
Microsoft Edge installed:

```powershell
node .\tools\export_audio.mjs
```

Open `AUDIO\index.html` afterward to listen or download individual files.
The twelve album WAVs are in `AUDIO\YeetThatGlowStick`; `serenity.wav` and
`euphoria.wav` are at the audio root. `AUDIO\manifest.json` records source/audio
hashes, cycle ranges, signal measurements, loaded samples and engine asset URLs.

Exports use the saved score defaults and catalogue durations. Loop tracks contain
one complete written form, not an automatically mastered seamless loop. No automatic
normalization or extra fades are added. An explicit reduction such as
`--gain-db euphoria=-3` prevents clipping without changing the score; it is recorded
in the manifest and player. Sample loading requires internet access;
the finished WAVs play offline. Rendering does not resolve the existing sample
permissions or attribution requirements.

The shared `tools\audio_policy.json` enforces the **1:30-3:00** release range in
packaging and audio export. Short game cues are developed album arrangements, not
silence-padded files or replacements for the original film-synchronized cues.
Canonical release scores live in `tools\sources`; installed copies live in `STRUDEL`.

The exporter uses isolated temporary browser profiles and closes them when finished.
It resumes only matching, hash-checked exports; it refuses stale or unrecorded files.
For a fresh output use `--output "C:\path\to\audio"`; use `--titles anticipation,serenity`
to select tracks or `--browser "C:\path\to\chrome.exe"` for another Chromium browser.
Generated `AUDIO` files are Git-ignored and are not automatically published.

## Playable website

[Open the live PS1 cassette desk](https://zanark.github.io/SubwooferLullabies/).

![The PS1-style cassette archive with its searchable library, tape queue, Three.js room and fictional portable player.](docs/assets/cassette-archive-room.png)

Browse or search by title, move physical tapes around Zanark's room, load one into
the fictional player or build a persistent drag-and-drop queue. The complete
experience includes a transparent two-second cassette inspection, mechanical
transport controls, animated reels, physical room-light switches, cover-reactive
lighting and a convex CRT with fourteen live audio-reactive signals.

The illustrated [website guide](docs/website.md) documents every interaction, the
queue model, all CRT signals, responsive behavior, Three.js/Vite architecture,
design invariants and the branch-restricted GitHub Pages pipeline.

```powershell
npm install
npm run dev
npm run build
```

The Vite, TypeScript and Three.js site deploys only from `deployment/pages`.
Its checked MP3 previews come from the verified local WAV exports. The player
is an original design and is not affiliated with Sony or another manufacturer.

## Songs

### [Almost Us](STRUDEL/Almost%20Us/README.md)

[Album player and chapters](STRUDEL/Almost%20Us/index.html) /
[WAV and MP3 masters](AUDIO/Almost%20Us/index.html) /
[Artwork and image formats](artwork/albums/Almost%20Us/README.md).

Thirteen original acoustic-romance tracks with preserved title case, distinct musical
forms and human-free cinematic covers. A separate native Blender album scene accompanies
the thirteen existing song scenes. The website now combines **27 songs in two albums
plus two standalone tracks**. Local integration is not publication.

`tools/imported_albums.json` registers the immutable source/media mapping;
`scripts/catalog.mjs` merges it with the legacy catalogue. `npm run build` includes both.
`python tools\import_almost_us.py --check` verifies every imported artifact. The legacy
WAV exporter and 90-180s policy still apply only to the original fourteen tracks;
`npm run audio:encode` preserves the new album's already-encoded 192kbps MP3s.
Original authoring masters, historical drafts and portable tooling remain in SongsWorkspace.

### [YeetThatGlowStick](STRUDEL/YeetThatGlowStick/README.md)

The **12-track retro game album**, with its own
[cover](STRUDEL/YeetThatGlowStick/cover.png) and [gallery](STRUDEL/YeetThatGlowStick/index.html).

![YeetThatGlowStick album cover](STRUDEL/YeetThatGlowStick/cover.png)

| Song | Arrangement |
|---|---|
| [anticipation](STRUDEL/YeetThatGlowStick/anticipation/anticipation.strudel) | Retro main-menu ambience |
| [dismay](STRUDEL/YeetThatGlowStick/dismay/dismay.strudel) | Opening cinematic |
| [vulnerability](STRUDEL/YeetThatGlowStick/vulnerability/vulnerability.strudel) | Level 1 / first light |
| [delight](STRUDEL/YeetThatGlowStick/delight/delight.strudel) | Expanded item-discovery arrangement |
| [curiosity](STRUDEL/YeetThatGlowStick/curiosity/curiosity.strudel) | Level 2 / human traces |
| [determination](STRUDEL/YeetThatGlowStick/determination/determination.strudel) | Level 3 / the long climb |
| [loss](STRUDEL/YeetThatGlowStick/loss/loss.strudel) | C-19-inspired intimate album arrangement |
| [courage](STRUDEL/YeetThatGlowStick/courage/courage.strudel) | Expanded headlamp-discovery arrangement |
| [resilience](STRUDEL/YeetThatGlowStick/resilience/resilience.strudel) | Level 4 / floodwater |
| [hope](STRUDEL/YeetThatGlowStick/hope/hope.strudel) | Level 5 / near the surface |
| [relief](STRUDEL/YeetThatGlowStick/relief/relief.strudel) | Surface-ending cinematic |
| [perseverance](STRUDEL/YeetThatGlowStick/perseverance/perseverance.strudel) | Complete retro game theme |

### Standalone tracks

These non-chiptune tracks remain outside the album.

| Song | Arrangement |
|---|---|
| [serenity](STRUDEL/serenity/serenity.strudel) | Deep-calm underwater jazz |
| [euphoria](STRUDEL/euphoria/euphoria.strudel) | 2:15 Eurodance with developed beats, FM robot replies and laser textures |

## Genre-aware cover artwork

Legacy song titles and title paths are **lowercase**; Almost Us retains its requested
titles and numbered folders. Twelve retro cues have newly drawn
**256 x 256 pixel scenes** with seven editable SpriteCanvas layers. **serenity** and
**euphoria** instead use smooth, original high-resolution illustrations.

All covers are **2048 x 2048**, with consistent lowercase layout. Retro/pixel covers
use **Cascadia Mono** for every text element; the two smooth covers retain **Segoe UI**.
Pixel illustration and high-resolution lettering remain separate editable sources.
Cover storytelling is environmental only: empty spaces, weathered infrastructure,
objects and light convey the emotion, with no depicted characters.
[Artwork sources and export instructions](artwork/covers/README.md) and the
[artwork gallery](artwork/covers/index.html) are saved separately from the songs.
The [album artwork sources](artwork/albums/YeetThatGlowStick/README.md) are separate
from those individual song designs. Each song keeps its own cover, score and rights note.
Decorative droplet symbols have been removed; water and reflections appear only as part
of the environment. The album reorganization and artwork changes do not alter the music.
