"""Export vinyl-ready cover-circle.png variants without changing square artwork.

Run with --initialize --install once; later exports use the saved circle-design.json.
--check verifies deterministic output and, with --install, installed copies (read-only).
The PNG is a full-diameter, face-on disc texture: transparent outside the circle,
with a 2%-width black rim, inset curved labels and subtle concentric surface grooves.
No baked spindle hole, perspective or specular highlight. Map the complete 0..1 image
bounds across the disc, not onto an inset rectangular label.
"""

import argparse
import hashlib
import json
import math
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from library_layout import ALBUMS, bundle_path

ROOT = Path(__file__).resolve().parent.parent
FILENAME = "cover-circle.png"
DESIGN = "circle-design.json"
MANIFEST = "circle-manifest.json"
SIZE = 2048
RIM_WIDTH = math.ceil(SIZE * 0.02)


def helpers():
    # Delayed import also permits the square exporter to call this variant exporter.
    from cover_pipeline import FONT_ROOT, digest, png_bytes, read_json, save_json, tracked
    return FONT_ROOT, digest, png_bytes, read_json, save_json, tracked


def artwork_folders(root=ROOT):
    songs = json.loads((root / "tools" / "song_catalog.json").read_text(encoding="utf-8"))
    return [
        (song["title"], root / "artwork" / "covers" / song["title"], bundle_path(song))
        for song in songs
    ] + [
        (album["title"], root / "artwork" / "albums" / album["title"], Path(album["title"]))
        for album in ALBUMS
    ]


def default_design():
    return {
        "version": 3, "size": SIZE, "transparent_outside": True,
        "spindle_hole": False, "scene_crop": [0, 0, 1, 1],
        "artwork_center": [0.5, 0.5],
        "vignette_start": 0.64, "vignette_strength": 0.96,
        "edge_clearance_px": RIM_WIDTH + 5, "rim_width_px": RIM_WIDTH,
        "rim_fade_px": 64,
        "groove_pitch_px": 8, "groove_depth": 0.03,
        "groove_start": 0.30, "groove_fade": 0.12,
        "title_size": 144, "wordmark_size": 60,
        "max_arc_degrees": 150,
        "texture_mapping": "Full image bounds span the full disc diameter; retain PNG alpha.",
    }


def smoothstep(value):
    value = np.clip(value, 0, 1)
    return value * value * (3 - 2 * value)


def circle_alpha(size=SIZE):
    y, x = np.ogrid[:size, :size]
    distance = np.hypot(x + 0.5 - size / 2, y + 0.5 - size / 2)
    return np.rint(np.clip(size / 2 - distance + 0.5, 0, 1) * 255).astype(np.uint8)


def quantize_rgb(rgb):
    """Sub-LSB ordered quantization avoids new shading bands without added grain."""
    y, x = np.ogrid[:rgb.shape[0], :rgb.shape[1]]
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6],
                      [3, 11, 1, 9], [15, 7, 13, 5]], dtype=np.float32)
    threshold = (bayer[y % 4, x % 4] + 0.5) / 16
    return np.floor(np.clip(rgb + threshold[..., None], 0, 255)).astype(np.uint8)


def disc_surface(image, layout):
    rgb = np.asarray(image, dtype=np.float32).copy()
    y, x = np.ogrid[:SIZE, :SIZE]
    radius = np.hypot(x + 0.5 - SIZE / 2, y + 0.5 - SIZE / 2)
    envelope = smoothstep((radius / (SIZE / 2) - layout["groove_start"]) / layout["groove_fade"])
    grooves = (0.5 + 0.5 * np.cos(2 * math.pi * radius / layout["groove_pitch_px"])) ** 6
    # Shallow, dark-only cuts stay below three RGB levels; lettering is added afterward.
    depth = np.minimum(layout["groove_depth"], 3 / np.maximum(rgb.max(axis=-1), 1))
    rgb *= 1 - (grooves * envelope * depth)[..., None]
    inner_rim = SIZE / 2 - layout["rim_width_px"]
    fade = smoothstep((radius - (inner_rim - layout["rim_fade_px"])) / layout["rim_fade_px"])
    rgb *= 1 - fade[..., None]
    return Image.fromarray(quantize_rgb(rgb))


def arc_label(text, font_path, size, color, upper, layout, monospace=False):
    """Warp a complete, shared-baseline text run onto a concentric circular path."""
    if type(size) is not int or not 1 <= size <= 512 or not text:
        raise ValueError("Invalid circular label or font size.")
    scale = 4
    font = ImageFont.truetype(str(font_path), size * scale)
    if monospace:
        advances = [font.getlength(char) for char in set(text)]
        if max(advances) - min(advances) > 1 / 64:
            raise ValueError("Retro circular covers require monospace lettering.")
    left, top, right, bottom = font.getbbox(text, anchor="ls")
    padding = scale * 2
    strip = Image.new("L", (right - left + 2 * padding, bottom - top + 2 * padding))
    ImageDraw.Draw(strip).text((padding - left, padding - top), text,
                              font=font, fill=255, anchor="ls")
    length = font.getlength(text) / scale
    outer = SIZE / 2 - layout["edge_clearance_px"]
    baseline = outer + top / scale if upper else outer - bottom / scale
    if baseline <= 0:
        raise ValueError(f"Label has no usable circular baseline: {text}")
    span = math.degrees(length / baseline)
    if span > layout["max_arc_degrees"]:
        raise ValueError(f"Label exceeds the permitted circular arc: {text}")

    y, x = np.ogrid[:SIZE, :SIZE]
    dx, dy = x + 0.5 - SIZE / 2, y + 0.5 - SIZE / 2
    radius = np.hypot(dx, dy)
    angle = np.arctan2(dx, -dy if upper else dy)
    u = (angle * baseline + length / 2) * scale + padding - left - 0.5
    local_y = baseline - radius if upper else radius - baseline
    v = local_y * scale + padding - top - 0.5
    inside = ((u >= 0) & (u < strip.width - 1) & (v >= 0) & (v < strip.height - 1)
              & (radius <= outer))
    # Sample the supersampled text strip without independently repositioning glyphs.
    ux, vy = u[inside], v[inside]
    ix, iy = np.floor(ux).astype(np.int32), np.floor(vy).astype(np.int32)
    fx, fy = ux - ix, vy - iy
    samples = np.asarray(strip, dtype=np.float32)
    coverage = ((samples[iy, ix] * (1 - fx) + samples[iy, ix + 1] * fx) * (1 - fy)
                + (samples[iy + 1, ix] * (1 - fx) + samples[iy + 1, ix + 1] * fx) * fy)
    alpha = np.zeros((SIZE, SIZE), dtype=np.uint8)
    alpha[inside] = np.rint(coverage).astype(np.uint8)
    yy, xx = np.nonzero(alpha)
    if not len(xx):
        raise ValueError(f"Circular label produced no visible ink: {text}")
    clearance = SIZE / 2 - float(radius[yy, xx].max())
    if clearance < layout["edge_clearance_px"]:
        raise ValueError(f"Circular label entered the reserved outer rim: {text}")
    layer = Image.new("RGBA", (SIZE, SIZE), color)
    layer.putalpha(Image.fromarray(alpha))
    return layer, {
        "text": text, "font_size": size, "placement": "upper_arc" if upper else "lower_arc",
        "bounds": [int(xx.min()), int(yy.min()), int(xx.max()) + 1, int(yy.max()) + 1],
        "baseline_radius": round(baseline, 4), "arc_degrees": round(span, 4),
        "edge_clearance_px": round(clearance, 4),
        "black_rim_clearance_px": round(clearance - layout["rim_width_px"], 4),
    }


def compose_circle(scene, typography, layout):
    font_root, digest, _, _, _, _ = helpers()
    if (layout["version"] != 3 or layout["size"] != SIZE
            or layout["transparent_outside"] is not True or layout["spindle_hole"] is not False):
        raise ValueError("Circular covers require a v3 inset-label layout and a 2048px transparent disc.")
    if not (0 <= layout["vignette_start"] < 1 and 0 <= layout["vignette_strength"] < 1
            and layout["rim_width_px"] == RIM_WIDTH
            and type(layout["edge_clearance_px"]) is int
            and RIM_WIDTH + 5 <= layout["edge_clearance_px"] < SIZE / 4
            and type(layout["rim_fade_px"]) is int and 1 <= layout["rim_fade_px"] <= SIZE / 8
            and 0 < layout["max_arc_degrees"] < 180 and layout["artwork_center"] == [0.5, 0.5]):
        raise ValueError("Keep artwork centered with a 41px black rim and labels at least 5px inside it.")
    if not (6 <= layout["groove_pitch_px"] <= 32 and 0 <= layout["groove_depth"] <= 0.05
            and 0 <= layout["groove_start"] < 1
            and 0 < layout["groove_fade"] <= 1 - layout["groove_start"]):
        raise ValueError("Use subtle, softly introduced grooves with at least 6px spacing.")
    for key in ("title_font", "label_font"):
        if digest(font_root / typography[key]) != typography[f"{key}_sha256"]:
            raise ValueError(f"Font differs from the saved typography: {typography[key]}")
    native_size = 256 if typography["medium"] == "pixel" else SIZE
    if scene.size != (native_size, native_size):
        raise ValueError(f"Unexpected native source dimensions: {scene.size}")
    crop = layout["scene_crop"]
    if (len(crop) != 4 or not 0 <= crop[0] < crop[2] <= 1
            or not 0 <= crop[1] < crop[3] <= 1
            or abs((crop[2] - crop[0]) - (crop[3] - crop[1])) > 1e-9):
        raise ValueError("Scene crop must be a non-distorting square inside the saved source.")
    box = tuple(round(value * native_size) for value in crop)
    image = scene.convert("RGB").crop(box)
    if image.width != image.height or image.width < 1:
        raise ValueError("Rounded scene crop is not square.")
    image = image.resize((native_size, native_size),
                         Image.Resampling.NEAREST if native_size == 256 else Image.Resampling.LANCZOS)
    rgb = np.asarray(image, dtype=np.float32)
    y, x = np.ogrid[:native_size, :native_size]
    nx = (x + 0.5 - native_size / 2) / (native_size / 2)
    ny = (y + 0.5 - native_size / 2) / (native_size / 2)
    radial = smoothstep((np.hypot(nx, ny) - layout["vignette_start"])
                        / (1 - layout["vignette_start"])) * layout["vignette_strength"]
    rgb = rgb * (1 - radial[..., None])
    image = Image.fromarray(quantize_rgb(rgb))
    if native_size != SIZE:
        image = image.resize((SIZE, SIZE), Image.Resampling.NEAREST)
    image = disc_surface(image, layout).convert("RGBA")
    text_bounds = []
    for text, font, size, color, upper in (
        (typography["title"], typography["title_font"], layout["title_size"], typography["title_color"], True),
        (typography["wordmark"], typography["label_font"], layout["wordmark_size"], "#d7e3da", False),
    ):
        layer, record = arc_label(text, font_root / font, size, color, upper,
                                  layout, typography["medium"] == "pixel")
        image = Image.alpha_composite(image, layer)
        text_bounds.append(record)
    image.putalpha(Image.fromarray(circle_alpha()))
    # Transparent texels match the dark outer rim for clean filtered compositing.
    return image, text_bounds


def export_circle(folder, check=False, initialize=False):
    _, digest, png_bytes, read_json, save_json, _ = helpers()
    layout_path = folder / DESIGN
    if not layout_path.exists() and not initialize:
        if (folder / FILENAME).exists() or (folder / MANIFEST).exists():
            raise ValueError(f"{folder}: circular artwork is missing its saved design.")
        return None
    layout = read_json(layout_path) if layout_path.exists() else default_design()
    typography = read_json(folder / "design.json")
    with Image.open(folder / "scene.png") as scene:
        image, bounds = compose_circle(scene, typography, layout)
    data = png_bytes(image)
    layout_bytes = (json.dumps(layout, indent=2) + "\n").encode("utf-8")
    layout_hash = digest(layout_path) if layout_path.exists() else hashlib.sha256(layout_bytes).hexdigest()
    record = {
        "version": 1, "title": typography["title"], "file": FILENAME,
        "renderer_sha256": digest(Path(__file__)),
        "scene_sha256": digest(folder / "scene.png"),
        "typography_sha256": digest(folder / "design.json"),
        "circle_design_sha256": layout_hash,
        "export_sha256": hashlib.sha256(data).hexdigest(),
        "size": [SIZE, SIZE], "mode": "RGBA", "text_bounds": bounds,
    }
    destination = folder / FILENAME
    manifest_path = folder / MANIFEST
    if check:
        if not manifest_path.exists() or read_json(manifest_path) != record or destination.read_bytes() != data:
            raise ValueError(f"{folder}: stale circular export; run tools\\circular_covers.py.")
    else:
        if destination.exists():
            if not manifest_path.exists() or digest(destination) != read_json(manifest_path)["export_sha256"]:
                raise ValueError(f"{folder}: circular export was changed independently; refusing overwrite.")
        elif manifest_path.exists():
            raise FileNotFoundError(f"Recorded circular export is missing: {destination}")
        if not layout_path.exists():
            save_json(layout_path, layout)
        destination.write_bytes(data)
        save_json(manifest_path, record)
    return record


def circle_sources(root=ROOT):
    _, digest, _, read_json, _, _ = helpers()
    sources = {}
    for title, folder, relative in artwork_folders(root):
        files = [folder / name for name in (DESIGN, MANIFEST, FILENAME)]
        if not any(path.exists() for path in files):
            continue
        if not all(path.is_file() for path in files):
            raise ValueError(f"{title}: incomplete circular source set.")
        record = read_json(folder / MANIFEST)
        expected = {
            "scene_sha256": "scene.png", "typography_sha256": "design.json",
            "circle_design_sha256": DESIGN, "export_sha256": FILENAME,
        }
        if (record["title"] != read_json(folder / "design.json")["title"]
                or record["file"] != FILENAME or record["size"] != [SIZE, SIZE] or record["mode"] != "RGBA"
                or record["renderer_sha256"] != digest(Path(__file__))
                or any(digest(folder / filename) != record[key] for key, filename in expected.items())):
            raise ValueError(f"{title}: stale circular source; run tools\\circular_covers.py.")
        sources[title] = (folder / FILENAME, {
            "file": (relative / FILENAME).as_posix(), "sha256": record["export_sha256"],
        })
    return sources


def validate_circle_file(path, expected_hash):
    _, digest, _, _, _, _ = helpers()
    if digest(path) != expected_hash:
        raise ValueError(f"Circular cover changed: {path}")
    with Image.open(path) as image:
        if image.format != "PNG" or image.mode != "RGBA" or image.size != (SIZE, SIZE):
            raise ValueError(f"Expected a 2048px RGBA circular PNG: {path}")
        if not np.array_equal(np.asarray(image.getchannel("A")), circle_alpha()):
            raise ValueError(f"Incorrect circular alpha boundary: {path}")


def install_circles(output, catalog, root=ROOT, check=False):
    sources = circle_sources(root)
    previous = catalog.get("circular_covers", {})
    expected = {title: record for title, (_, record) in sources.items()}
    if check:
        if previous != expected:
            raise ValueError("Circular cover catalogue is stale; install the current circular exports.")
        for record in previous.values():
            validate_circle_file(output / record["file"], record["sha256"])
        return
    if set(previous) - set(expected):
        raise ValueError("Refusing to discard previously installed circular covers.")
    # Validate all old destinations before replacing any file.
    for title, (_, record) in sources.items():
        target = output / record["file"]
        if not target.parent.is_dir():
            raise FileNotFoundError(f"Missing circular cover destination folder: {target.parent}")
        if title in previous:
            if previous[title]["file"] != record["file"]:
                raise ValueError(f"{title}: installed circular path changed; explicit migration required.")
            validate_circle_file(target, previous[title]["sha256"])
        elif target.exists():
            raise FileExistsError(f"Refusing to overwrite unrecorded circular artwork: {target}")
    for source, record in sources.values():
        shutil.copyfile(source, output / record["file"])
    if expected:
        catalog["circular_covers"] = expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository-shaped source tree.")
    parser.add_argument("--initialize", action="store_true", help="Create missing circular layouts.")
    parser.add_argument("--check", action="store_true", help="Read-only source/export comparison.")
    parser.add_argument("--install", action="store_true", help="Install or check STRUDEL variants only.")
    args = parser.parse_args()
    if args.check and args.initialize:
        parser.error("--check cannot initialize files.")
    folders = artwork_folders(args.root)
    count = 0
    for _, folder, _ in folders:
        if export_circle(folder, args.check, args.initialize) is not None:
            count += 1
    if args.install:
        _, _, _, read_json, save_json, _ = helpers()
        output = args.root / "STRUDEL"
        catalog = read_json(output / "catalog.json")
        install_circles(output, catalog, args.root, args.check)
        if not args.check:
            save_json(output / "catalog.json", catalog)
    print(f"{count} circular covers {'match saved sources' if args.check else 'exported'}"
          + (" and installed copies." if args.check and args.install else "."))


if __name__ == "__main__":
    main()
