"""Finish native-resolution 3D artwork with restrained film grain and typesetting."""
import argparse
import hashlib
import html
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "production" / "cinematic-art"
FONT = Path(r"C:\Windows\Fonts\BASKVILL.TTF")
SMALL = Path(r"C:\Windows\Fonts\segoeui.ttf")
LINES = {
    1: ["Finding a Home", "in You"], 2: ["A Little", "Too Often"], 3: ["She Likes Me Too"],
    4: ["Until Morning"], 5: ["Tell Me", "Everything"], 6: ["This Is", "Getting Serious"],
    7: ["I Think I'm", "Falling"], 8: ["The Questions"], 9: ["What If"],
    10: ["The Answer"], 11: ["Almost Us"], 12: ["Don't Look", "For Me"],
    13: ["Alone, But", "Not Empty"],
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tracked(draw, text, y, font, fill, center, spacing):
    widths = [draw.textlength(char, font=font) for char in text]
    x = center - (sum(widths) + spacing * (len(text) - 1)) / 2
    for char, width in zip(text, widths):
        draw.text((x, y), char, font=font, fill=fill, anchor="lt")
        x += width + spacing


def poster(image, track, config):
    size = image.width
    rng = np.random.default_rng(8000 + track["id"])
    data = np.asarray(image.convert("RGB"), dtype=np.float32) / 255
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
    radius = ((xx - .5) / .72) ** 2 + ((yy - .48) / .77) ** 2
    vignette = 1 - .17 * np.clip(radius, 0, 1) ** 1.6
    data *= vignette[..., None]
    position = config.get("title_position", "bottom")
    # Film-poster falloff preserves the scene rather than placing art in a separate flat frame.
    fade = np.clip((yy - .70) / .30, 0, 1) if position == "bottom" else np.clip((.31 - yy) / .31, 0, 1)
    data *= (1 - .58 * fade ** 1.5)[..., None]
    data += rng.normal(0, .0019, (size, size, 1))
    out = Image.fromarray(np.uint8(np.clip(data, 0, 1) * 255))
    draw = ImageDraw.Draw(out)
    lines = LINES[track["id"]]
    font_size = round(size * (.072 if len(lines) == 1 else .068))
    while font_size > size * .04:
        font = ImageFont.truetype(str(FONT), font_size)
        if max(draw.textlength(line, font=font) for line in lines) <= size * .85:
            break
        font_size -= 2
    color = config.get("title_color", "#eee9de")
    block_height = font_size * 1.04 * len(lines)
    y = size * .87 - block_height / 2 if position == "bottom" else size * .15 - block_height / 2
    for line in lines:
        # One subtle ink shadow is legibility, not a logo outline or bevel effect.
        draw.text((size / 2 + size * .0005, y + size * .001), line, font=font, fill="#141c22", anchor="mt")
        draw.text((size / 2, y), line, font=font, fill=color, anchor="mt")
        y += font_size * 1.04
    small = ImageFont.truetype(str(SMALL), round(size * .011))
    label_y = size * (.951 if position == "bottom" else .265)
    tracked(draw, f"ALMOST US   /   {track['id']:02}", label_y, small, color, size / 2, size * .004)
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--tracks")
    args = parser.parse_args()
    if not FONT.exists() or not SMALL.exists():
        raise FileNotFoundError("The documented Baskerville/Segoe typography fonts are required")
    album = json.loads((ROOT / "album.json").read_text(encoding="utf-8"))
    chosen = {int(v) for v in args.tracks.split(",")} if args.tracks else set(range(1, 14))
    if not chosen <= set(range(1, 14)) or not chosen:
        raise ValueError("Select existing track IDs")
    if not args.preview and chosen != set(range(1, 14)):
        raise ValueError("Final manifest requires all13 current artworks; use previews for partial reviews")
    entries = []
    for track in album["tracks"]:
        if track["id"] not in chosen:
            continue
        folder = ART / f"{track['id']:02}"
        stem = "preview" if args.preview else "scene"
        source = folder / (stem + ".png")
        config = json.loads((folder / (stem + "-direction.json")).read_text(encoding="utf-8"))
        if config["id"] != track["id"] or config["title"] != track["title"] or config["people"] is not False:
            raise ValueError(f"Artwork direction does not match track {track['id']}")
        if not args.preview and not (folder / "scene.blend").is_file():
            raise FileNotFoundError(f"Editable scene missing for track {track['id']}")
        if not args.preview:
            for filename, expected in config["source_sha256"].items():
                if sha(folder / "sources" / filename) != expected:
                    raise ValueError(f"Render source snapshot mismatch for track {track['id']}: {filename}")
        with Image.open(source) as src:
            if src.size != (config["size"], config["size"]):
                raise ValueError(f"Unexpected image dimensions: {source}")
            if not args.preview and min(src.size) < 3000:
                raise ValueError("Final cover must be natively rendered at least3000x3000")
            image = poster(src, track, config)
        if args.preview:
            target = folder / "preview-cover.jpg"
            image.save(target, quality=94, subsampling=0)
        else:
            target = ROOT / track["folder"] / "cover.png"
            image.save(target, optimize=True)
            image.resize((1600, 1600), Image.Resampling.LANCZOS).save(target.with_suffix(".jpg"), quality=94, subsampling=0)
            image.resize((480, 480), Image.Resampling.LANCZOS).save(target.with_name("cover-thumb.jpg"), quality=93, subsampling=0)
            image.resize((1000, 1000), Image.Resampling.LANCZOS).save(folder / "review.jpg", quality=95, subsampling=0)
            entries.append({
                **config, "revision": "cinematic-covers-20261001", "folder": track["folder"],
                "master": f"{track['folder']}/cover.png", "display": f"{track['folder']}/cover.jpg",
                "thumbnail": f"{track['folder']}/cover-thumb.jpg",
                "master_sha256": sha(target), "display_sha256": sha(target.with_suffix(".jpg")),
                "thumbnail_sha256": sha(target.with_name("cover-thumb.jpg")), "scene_sha256": sha(source),
                "blend": f"production/cinematic-art/{track['id']:02}/scene.blend",
                "blend_sha256": sha(folder / "scene.blend"),
                "finisher_sha256": sha(Path(__file__)),
                "typography": "Baskerville Old Face; small supporting Segoe UI. Fonts not redistributed.",
            })
        print(f"FINISHED {track['id']:02} {target}", flush=True)
    if args.preview:
        present = [(t, ART / f"{t['id']:02}" / "preview-cover.jpg") for t in album["tracks"]]
        present = [(t, p) for t, p in present if p.exists()]
    else:
        (ART / "manifest.json").write_text(json.dumps({
            "revision": "cinematic-covers-20261001", "count": 13, "people": False,
            "technique": "Original, individually authored Blender3D sets; native3000px raster masters; no stock or generated human imagery.",
            "artworks": entries, "subjective_acceptance": "User approval not yet supplied; rendering and visual review do not guarantee a wow response.",
        }, indent=2) + "\n", encoding="utf-8")
        present = [(t, ROOT / t["folder"] / "cover.jpg") for t in album["tracks"]]
        cards = []
        for entry in entries:
            path = html.escape(entry["display"])
            cards.append(f'<article><a href="{html.escape(entry["master"])}"><img src="{path}" alt="{html.escape(entry["alt"])}" loading="lazy"></a>'
                         f'<h2>{entry["id"]:02} / {html.escape(entry["title"])}</h2><p>{html.escape(entry["concept"])}</p>'
                         f'<a href="{html.escape(entry["master"])}" download>3000px PNG</a> &middot; '
                         f'<a href="{html.escape(entry["blend"])}" download>Editable 3D scene</a></article>')
        (ROOT / "artwork.html").write_text(
            '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>Almost Us / artwork</title><style>body{margin:0;background:#101419;color:#eee6dc;font:16px/1.7 system-ui}'
            'header{padding:5vw}h1{font:clamp(52px,8vw,110px) Georgia;margin:.25em 0}a{color:#cbd7d1}main{padding:0 4vw 4vw;display:grid;'
            'grid-template-columns:repeat(3,minmax(0,1fr));gap:38px 26px}img{width:100%;display:block}h2{font:24px Georgia}'
            'p{color:#b6bec2;max-width:68ch}article p{font-size:14px}article>a{font-size:13px}@media(max-width:1050px){main{grid-template-columns:repeat(2,minmax(0,1fr))}}'
            '@media(max-width:620px){main{grid-template-columns:1fr}}</style><header><a href="index.html">Back to the music</a>'
            '<h1>Almost Us</h1><p>Thirteen different worlds. Original cinematic 3D artwork, with no people. Each image follows its song, not a repeated cover template.</p>'
            '</header><main>' + "".join(cards) + '</main></html>\n', encoding="utf-8")
    cell = 440
    sheet = Image.new("RGB", (cell * 4, (len(present) + 3) // 4 * cell), "#101419")
    for i, (_, path) in enumerate(present):
        with Image.open(path) as img:
            sheet.paste(img.resize((cell, cell), Image.Resampling.LANCZOS), ((i % 4) * cell, (i // 4) * cell))
    sheet.save(ART / ("preview-contact.jpg" if args.preview else "contact-sheet.jpg"), quality=94, subsampling=0)


if __name__ == "__main__":
    main()
