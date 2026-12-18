"""Install the finished Almost Us release without rendering or re-encoding music.

The authoring workspace and its archives remain intact. --check verifies the installed
manifest and every copied/generated artifact; it never repairs or overwrites drift.
"""
import argparse
import hashlib
import html
import json
import re
import shutil
import wave
from pathlib import Path
from urllib.parse import quote

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from circular_covers import compose_circle, default_design, validate_circle_file

ROOT = Path(__file__).resolve().parents[1]
FONTS = Path(r"C:\Windows\Fonts")
ALBUM_ART = ROOT / "artwork" / "albums" / "Almost Us"
BUNDLE = ROOT / "STRUDEL" / "Almost Us"
AUDIO = ROOT / "AUDIO" / "Almost Us"
DESCRIPTION = ("Thirteen independent acoustic-romance instrumentals, from finding a home in someone "
               "to grounded solitude. Nylon guitar, piano, bowed strings and intimate soul; not chiptune.")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def copy(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite {target}")
    shutil.copy2(source, target)
    if sha(source) != sha(target):
        raise ValueError(f"Copy fingerprint mismatch: {target}")


def asset_key(track):
    return f"almost-us-{track['id']:02}-" + re.sub(r"[^a-z0-9]+", "-", track["title"].lower()).strip("-")


def typography(title):
    return {
        "title": title, "title_font": "BASKVILL.TTF",
        "title_font_sha256": sha(FONTS / "BASKVILL.TTF"),
        "label_font": "segoeui.ttf", "label_font_sha256": sha(FONTS / "segoeui.ttf"),
        "wordmark": "SUBWOOFER LULLABIES", "title_color": "#eee9de", "medium": "image",
    }


def fit_font(draw, text, size, width, filename="BASKVILL.TTF"):
    font = ImageFont.truetype(str(FONTS / filename), size)
    while draw.textlength(text, font=font) > width and size > 12:
        size -= 1
        font = ImageFont.truetype(str(FONTS / filename), size)
    if draw.textlength(text, font=font) > width:
        raise ValueError(f"Cannot fit title: {text}")
    return font


def cassette_back(scene, title, color):
    """A central scene vignette with newly composed atmosphere, never a stretched square."""
    w, h = 3020, 1780
    rgb = np.array([int(color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32)
    y, x = np.ogrid[:h, :w]
    glow = np.exp(-(((x - w / 2) / (w * .40)) ** 2 + ((y - h * .35) / (h * .8)) ** 2))
    image = Image.fromarray(np.uint8(np.clip(rgb * (.09 + .20 * glow[..., None]), 0, 255)))
    # The complete unlettered scene occupies the clear central corridor between both reel guards.
    size = 840
    panel = scene.convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    mask = Image.new("L", (size, size))
    ImageDraw.Draw(mask).rounded_rectangle((34, 34, size - 34, size - 34), radius=65, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(28))
    image.paste(panel, ((w - size) // 2, 355), mask)
    draw = ImageDraw.Draw(image)
    title_font = fit_font(draw, title, 116, 2680)
    draw.text((w / 2, 105), title, font=title_font, anchor="mt", fill="#eee9de")
    label_font = ImageFont.truetype(str(FONTS / "segoeui.ttf"), 29)
    draw.text((w / 2, 258), "ALMOST US  /  SUBWOOFER LULLABIES",
              font=label_font, anchor="mt", fill="#b7b8be")
    return image


def variants(folder, title, raw_scene, master, color, track=None):
    folder.mkdir(parents=True, exist_ok=True)
    master.convert("RGB").save(folder / "cover-master.png", optimize=True)
    master.resize((2048, 2048), Image.Resampling.LANCZOS).save(folder / "cover.png", optimize=True)
    master.resize((1600, 1600), Image.Resampling.LANCZOS).save(folder / "cover.jpg", quality=94, subsampling=0)
    master.resize((480, 480), Image.Resampling.LANCZOS).save(folder / "cover-thumb.jpg", quality=93, subsampling=0)
    master.resize((1600, 1600), Image.Resampling.LANCZOS).save(folder / "cover.webp", quality=92, method=6)
    design = typography(title)
    layout = default_design()
    native = raw_scene.convert("RGB").resize((2048, 2048), Image.Resampling.LANCZOS)
    native.save(folder / "scene.png", optimize=True)
    circle, bounds = compose_circle(native, design, layout)
    circle.save(folder / "cover-circle.png", optimize=True)
    save_json(folder / "design.json", design)
    save_json(folder / "circle-design.json", layout)
    save_json(folder / "circle-manifest.json", {
        "title": title, "renderer": "tools/circular_covers.py",
        "renderer_sha256": sha(ROOT / "tools" / "circular_covers.py"),
        "scene_sha256": sha(folder / "scene.png"), "text_bounds": bounds,
        "export_sha256": sha(folder / "cover-circle.png"),
        "size": [2048, 2048], "mode": "RGBA",
    })
    if track:
        back = cassette_back(raw_scene, title, color)
        back.save(folder / "cassette-back-master.png", optimize=True)
        back.resize((1510, 890), Image.Resampling.LANCZOS).save(folder / "cassette-back.png", optimize=True)
        back.resize((755, 445), Image.Resampling.LANCZOS).save(folder / "cassette-back-preview.jpg", quality=94)
        save_json(folder / "cassette-back-design.json", {
            "title": title, "size": [3020, 1780], "export": [1510, 890],
            "layout": "Complete native scene in a feathered central vignette; newly composed tonal atmosphere. No stretch or square center-crop.",
            "scene_bounds_export": [545, 177.5, 965, 597.5],
            "reel_centers_export": [[295, 555], [1215, 555]], "reel_guard_radius": 240,
            "typography": "Upper band; no title or focal vignette enters the reel guards or lower mechanism.",
            "source_scene_sha256": sha(folder / "scene-master.png"),
            "holes": False, "people": False,
        })
    return {
        "cover_file": (folder / "cover.png").relative_to(ROOT).as_posix(),
        "circle_file": (folder / "cover-circle.png").relative_to(ROOT).as_posix(),
        **({"cassette_back_file": (folder / "cassette-back.png").relative_to(ROOT).as_posix()} if track else {}),
    }


def rights(track, source_hash):
    return f"""# {track['title']} - source and rights

Source SHA-256: `{source_hash}`

Original AI-assisted acoustic-romance composition, not a game cue or a commercial cover.
Individual recorded notes are sequenced by code; this is not a live band's performance.
FreePats Spanish Classical Guitar (Roberto, 20190618), Upright Piano KW
(Gonzalo/Roberto, 20220221), and VSCO2 Community Edition bowed sections are CC0.
Generated Rhodes/bass/percussion/room support and locally prepared sustained derivatives
are disclosed in `../samples/manifest.json`.

Sources: https://freepats.zenvoid.org/Guitar/acoustic-guitar.html ,
https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html#UprightKW ,
https://versilian-studios.com/vsco-community/ .

Original recordings, SFZ mappings, source hashes and licenses are preserved under
`../production/acoustic-sources`. Strudel/SuperDough software AGPL obligations are
separate from sample rights and any rights in the composition. No blanket publication
license, legal clearance, Content ID eligibility or absence of automated claims is promised.

Artwork is an original human-free Blender scene. Square master and exact render-time
sources are preserved separately from the destination's circular and cassette derivatives.
Typography rasterizes installed Baskerville/Segoe fonts; no font files are redistributed.
"""


def verify():
    manifest = read_json(BUNDLE / "import-manifest.json")
    if len(manifest["songs"]) != 13 or sum(s["duration_seconds"] for s in manifest["songs"]) != 2344:
        raise ValueError("Incomplete Almost Us release")
    for entry in manifest["files"]:
        path = ROOT / entry["path"]
        if not path.is_file() or sha(path) != entry["sha256"]:
            raise ValueError(f"Imported artifact missing or changed: {path}")
        if "image_size" in entry:
            with Image.open(path) as image:
                if list(image.size) != entry["image_size"] or image.format != entry["image_format"]:
                    raise ValueError(f"Incorrect image dimensions/type: {path}")
                image.verify()
    for item in [manifest["album"], *manifest["songs"]]:
        validate_circle_file(ROOT / item["circle_file"], item["circle_file_sha256"])
    for song in manifest["songs"]:
        with wave.open(str(ROOT / song["wav_file"])) as wav:
            if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getnframes()) != (
                    2, 2, 48000, song["duration_seconds"] * 48000):
                raise ValueError(f"Incorrect WAV format/duration: {song['title']}")
    print(f"Verified 13 songs / 39:04; {len(manifest['files'])} exact imported artifacts.")


def install(source):
    if BUNDLE.exists() or AUDIO.exists():
        raise FileExistsError("Almost Us is already installed; use --check or an explicit revision.")
    delivery = read_json(source / "delivery-manifest.json")
    tracks = delivery["tracks"]
    if not delivery["complete"] or delivery["revision"] != "distinct-identities-20261001":
        raise ValueError("Expected the complete independent-song release")
    if len(tracks) != 13 or tracks[0]["title"] != "Finding a Home in You":
        raise ValueError("Expected the current thirteen-song title revision")
    originals = {}
    for track in tracks:
        folder = source / track["folder"]
        for suffix, field in [(".wav", "wav_sha256"), (".mp3", "mp3_sha256")]:
            path = folder / (track["folder"] + suffix)
            if sha(path) != track[field]:
                raise ValueError(f"Canonical master changed: {path}")
        if sha(folder / "score.json") != track["score_sha256"] or sha(folder / "composition.mjs") != track["source_sha256"]:
            raise ValueError(f"Canonical score changed: {track['title']}")
    # Preserve the active runnable source tree, not old releases, caches or portable executables.
    excluded = {"node_modules", "__pycache__", ".git", ".agent-context"}
    for path in source.rglob("*"):
        rel = path.relative_to(source)
        if not path.is_file() or set(rel.parts) & excluded:
            continue
        if rel.parts[:2] in {("production", "drafts"), ("production", "work"), ("production", "tooling")}:
            continue
        if path.name == "ALMOST_US_SINGLE_AGENT_MASTER_BIBLE_60P.pdf":
            continue
        if len(rel.parts) == 2 and re.match(r"^\d\d - ", rel.parts[0]) and path.suffix in {".wav", ".mp3"}:
            continue
        copy(path, BUNDLE / rel)
        originals[rel.as_posix()] = sha(path)
    AUDIO.mkdir(parents=True)
    songs = []
    for track in tracks:
        key = asset_key(track)
        art = ROOT / "artwork" / "covers" / key
        original_art = source / "production" / "cinematic-art" / f"{track['id']:02}"
        copy(original_art / "scene.png", art / "scene-master.png")
        copy(original_art / "scene.blend", art / "scene.blend")
        copy(original_art / "scene-direction.json", art / "scene-direction.json")
        for path in (original_art / "sources").iterdir():
            if path.is_file():
                copy(path, art / "sources" / path.name)
        with Image.open(original_art / "scene.png") as raw, Image.open(source / track["folder"] / "cover.png") as master:
            paths = variants(art, track["title"], raw, master, track["color"], track)
        # A preserved master is an exact copy, not a second PNG encoder's approximation.
        shutil.copy2(source / track["folder"] / "cover.png", art / "cover-master.png")
        for filename in ["cover.jpg", "cover-thumb.jpg"]:
            shutil.copy2(source / track["folder"] / filename, art / filename)
        for suffix in [".wav", ".mp3"]:
            name = track["folder"] + suffix
            copy(source / track["folder"] / name, AUDIO / name)
        mp3 = ROOT / "site" / "public" / "audio" / f"{key}.mp3"
        copy(AUDIO / (track["folder"] + ".mp3"), mp3)
        source_file = BUNDLE / track["folder"] / "song.strudel"
        song = {
            "title": track["title"], "asset_key": key, "role": track["identity"]["style"],
            "emotion": track["identity"]["form"], "caption": track["act"],
            "genre": "ACOUSTIC ROMANCE", "bpm": track["bpm"], "meter": track["meter"],
            "key": track["identity"]["key"], "duration_seconds": track["duration"],
            "kind": "one-shot", "album": "Almost Us", "track_number": track["id"],
            "bundle_path": f"Almost Us/{track['folder']}", "source_origin": "imported-finite-score",
            "source_file": source_file.relative_to(ROOT).as_posix(),
            "audio_file": mp3.relative_to(ROOT).as_posix(),
            "wav_file": (AUDIO / (track["folder"] + ".wav")).relative_to(ROOT).as_posix(),
            "mp3_file": (AUDIO / (track["folder"] + ".mp3")).relative_to(ROOT).as_posix(),
            "audio_revision": delivery["revision"], "cover_alt": track["coverAlt"], **paths,
        }
        for field in [k for k in song if k.endswith("_file")]:
            song[field + "_sha256"] = sha(ROOT / song[field])
        (BUNDLE / track["folder"] / "RIGHTS.md").write_text(rights(track, song["source_file_sha256"]), encoding="utf-8")
        copy(art / "cover-circle.png", BUNDLE / track["folder"] / "cover-circle.png")
        songs.append(song)
        print(f"Imported {track['id']:02} {track['title']}", flush=True)

    with Image.open(ALBUM_ART / "scene.png") as raw:
        # Preserve the 16-bit render before preparing the 2048px circle source.
        copy(ALBUM_ART / "scene.png", ALBUM_ART / "scene-master.png")
        master = raw.convert("RGB")
        draw = ImageDraw.Draw(master)
        shade = Image.new("RGBA", master.size)
        pixels = np.zeros((3000, 3000, 4), dtype=np.uint8)
        pixels[:, :, 3] = (np.clip((np.arange(3000)[:, None] - 2170) / 830, 0, 1) * 160).astype(np.uint8)
        shade = Image.fromarray(pixels)
        master = Image.alpha_composite(master.convert("RGBA"), shade).convert("RGB")
        draw = ImageDraw.Draw(master)
        draw.text((1500, 2500), "Almost Us", font=ImageFont.truetype(str(FONTS / "BASKVILL.TTF"), 242),
                  anchor="mt", fill="#eee9de")
        draw.text((1500, 2820), "SUBWOOFER LULLABIES", font=ImageFont.truetype(str(FONTS / "segoeui.ttf"), 43),
                  anchor="mt", fill="#c4b9ca")
        paths = variants(ALBUM_ART, "Almost Us", raw, master, "#9a88ad")
    album = {
        "title": "Almost Us", "asset_key": "almost-us-album", "description": DESCRIPTION,
        "tracks": [song["title"] for song in songs], "duration_seconds": 2344, **paths,
    }
    for field in [k for k in album if k.endswith("_file")]:
        album[field + "_sha256"] = sha(ROOT / album[field])
    for name in ["cover.png", "cover-circle.png", "cover.jpg", "cover-thumb.jpg", "cover.webp"]:
        copy(ALBUM_ART / name, BUNDLE / name)

    # Only destination-relative media links change; copied musical source and score bytes do not.
    player = (BUNDLE / "index.html").read_text(encoding="utf-8")
    for track in tracks:
        for field, suffix in [("wav", ".wav"), ("mp3", ".mp3")]:
            old = track[field]
            if old not in player:
                raise ValueError(f"Original player link is missing: {old}")
            player = player.replace(old, "../../AUDIO/Almost%20Us/" + quote(track["folder"] + suffix, safe=""))
    (BUNDLE / "index.html").write_text(player, encoding="utf-8")
    (BUNDLE / "Almost Us.m3u8").write_text("#EXTM3U\n" + "".join(
        f"#EXTINF:{t['duration']},{t['title']}\n../../AUDIO/Almost Us/{t['folder']}.mp3\n"
        for t in tracks), encoding="utf-8")
    cards = "".join(
        f'<article><img src="../../{html.escape(s["cover_file"])}" alt="{html.escape(s["cover_alt"])}">'
        f'<h2>{html.escape(s["title"])}</h2><p>{s["role"]} / {s["duration_seconds"]}s</p>'
        f'<audio controls preload="none" src="{quote(Path(s["wav_file"]).name)}"></audio>'
        f'<p><a href="{quote(Path(s["mp3_file"]).name)}">MP3</a> / '
        f'<a href="{quote(Path(s["wav_file"]).name)}">WAV</a></p></article>' for s in songs)
    (AUDIO / "index.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        '<title>Almost Us</title><style>body{background:#151c29;color:#eee9de;font:16px system-ui;max-width:1400px;'
        'margin:32px auto;padding:20px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:24px}'
        'img,audio{width:100%}a{color:#a9c8d6}</style><h1>Almost Us</h1><p>13 acoustic-romance songs / 39:04</p>'
        '<p><a href="../../STRUDEL/Almost%20Us/index.html">Full album player with chapters</a></p>'
        f'<main>{cards}</main></html>', encoding="utf-8")
    manifest = {
        "version": 1, "engine": "almost-us-finite-score", "revision": delivery["revision"],
        "album": album, "songs": songs,
        "source_retention": "Original authoring workspace, masters, archives and portable tools retained; no source deletion.",
        "original_source": str(source), "original_source_files": originals,
        "excluded": ["node_modules", "production/drafts", "production/work", "production/tooling",
                     "supplied PDF retained only in original workspace"],
        "source_delivery_sha256": sha(source / "delivery-manifest.json"),
        "files": [],
    }
    save_json(AUDIO / "manifest.json", {
        "complete": True, "expected_tracks": 13, "engine": manifest["engine"],
        "revision": delivery["revision"], "tracks": songs,
        "note": "Copied masters, not new renders. Original receipts remain in the source bundle.",
    })
    roots = [BUNDLE, AUDIO, ALBUM_ART] + [ROOT / "artwork" / "covers" / s["asset_key"] for s in songs]
    files = [p for folder in roots for p in folder.rglob("*") if p.is_file()]
    files += [ROOT / s["audio_file"] for s in songs]
    for path in sorted(files):
        record = {"path": path.relative_to(ROOT).as_posix(), "sha256": sha(path)}
        if path.suffix.lower() in {".png", ".jpg", ".webp"}:
            with Image.open(path) as image:
                record.update(image_size=list(image.size), image_format=image.format)
        manifest["files"].append(record)
    save_json(BUNDLE / "import-manifest.json", manifest)
    verify()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        verify()
    elif args.source:
        install(args.source.resolve(strict=True))
    else:
        parser.error("Use --source for the first import, or --check for read-only verification.")
