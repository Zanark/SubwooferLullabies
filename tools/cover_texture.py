"""Non-destructive, material-mapped print textures for the current cover edition.

Normal cover exports read saved texture pixels. This separate, explicit recipe
command rebuilds only its own layers, never the scene drawing or typography.
"""

import argparse
import copy
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
TEXTURE_IDS = ("texture-dither", "texture-hatching")
TEXTURE_NAMES = ("08 - ordered tonal stipple", "09 - material hatching")
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6],
                  [3, 11, 1, 9], [15, 7, 13, 5]])
LIGHTS = {
    "anticipation": (143, 198, 105), "dismay": (127, 32, 159),
    "vulnerability": (72, 155, 95), "delight": (122, 136, 115),
    "curiosity": (90, 88, 170), "determination": (130, 40, 157),
    "loss": (145, 154, 130), "courage": (112, 140, 170),
    "resilience": (172, 167, 167), "hope": (129, 49, 193),
    "relief": (188, 61, 260), "perseverance": (137, 49, 174),
    "YeetThatGlowStick": (151, 48, 180),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8", newline="\n")


def value_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def region(name, layer, shape, mapping=None, strength=1, spacing=6):
    return {"name": name, "layer": layer, "shape": shape,
            "mapping": mapping or {"kind": "plane", "slope": -.55},
            "strength": strength, "spacing": spacing}


def polygon(points):
    return {"polygon": points}


def rect(box):
    return {"rect": box}


def arches(values, bottom):
    return {"arches": [list(v) + [bottom] for v in values]}


def default_recipe(title):
    """Coordinates describe saved material surfaces, not replacement scene art."""
    plane = lambda slope: {"kind": "plane", "slope": slope}
    curved = lambda cx, cy, rx, ry: {"kind": "curve", "center": [cx, cy], "radii": [rx, ry]}
    floor = lambda vx, vy: {"kind": "floor", "vanishing": [vx, vy]}
    regions = []
    if title == "anticipation":
        regions = [
            region("outer brick faces", "architecture", rect([0, 26, 255, 190]), strength=.75),
            region("receding arch voussoirs", "architecture",
                   arches([(136, 133, 108, 96, 15), (136, 138, 73, 68, 10),
                           (136, 143, 45, 45, 7)], 213),
                   curved(136, 141, 100, 95), .95, 5),
            region("left walkway top", "foreground", polygon([[2, 216], [117, 175], [26, 250], [2, 252]]),
                   floor(136, 150), 1, 7),
            region("right walkway top", "foreground", polygon([[255, 208], [155, 178], [237, 250], [254, 252]]),
                   floor(136, 150), .8, 7),
        ]
        regions[0]["exclude"] = arches([(136, 133, 109, 97, 109)], 214)
    elif title == "dismay":
        regions = [
            region("left broken shaft", "architecture", polygon([[0, 4], [102, 4], [84, 47], [45, 70], [0, 82]]),
                   plane(-.7), .9),
            region("right broken shaft", "architecture", polygon([[160, 4], [255, 4], [255, 124], [212, 76], [178, 55]]),
                   plane(.9), 1),
        ]
        for x, y, r in [(85, 100, 21), (175, 117, 29), (143, 62, 12), (57, 150, 10), (207, 168, 8)]:
            regions.append(region(f"rubble {x} shaded fracture", "subject",
                                  polygon([[x+r//2, y-r], [x+r, y+5], [x-r//2, y+r], [x, y]]),
                                  plane(-.55), .95, 5))
    elif title == "vulnerability":
        regions = [
            region("distant arch stone", "architecture",
                   arches([(161, 153, 116, 114, 8), (161, 153, 87, 90, 6),
                           (161, 153, 61, 66, 4)], 204),
                   curved(161, 153, 116, 114), .75, 5),
            region("exposed ledge shoulder", "foreground",
                   polygon([[3, 180], [60, 160], [87, 165], [93, 180], [82, 205], [2, 228]]),
                   plane(-.33), .75, 7),
        ]
    elif title == "delight":
        regions = [
            region("recessed wall bricks", "architecture", rect([0, 24, 255, 219]), strength=.8),
            region("left stone plinth", "subject", polygon([[57, 177], [130, 206], [130, 227], [57, 196]]),
                   plane(.41), 1, 6),
            region("right stone plinth", "subject", polygon([[137, 204], [201, 174], [201, 194], [137, 225]]),
                   plane(-.45), 1, 6),
            region("left case side", "subject", polygon([[57, 147], [130, 179], [130, 194], [57, 165]]),
                   plane(.43), .6, 5),
            region("right case side", "subject", polygon([[137, 179], [201, 148], [201, 163], [137, 193]]),
                   plane(-.45), .65, 5),
        ]
        regions[0]["exclude"] = arches([(129, 121, 74, 84, 74)], 220)
    elif title == "curiosity":
        regions = [
            region("warm brick faces", "architecture", rect([0, 22, 255, 201]), strength=.8),
            region("cassette lower shell", "subject", rect([73, 167, 209, 180]), plane(-.15), .8, 5),
            region("cassette left shell", "subject", rect([70, 119, 77, 170]), plane(-.15), .6, 4),
            region("cassette right shell", "subject", rect([205, 119, 213, 177]), plane(-.15), .6, 4),
            region("shelf undersurface", "subject", polygon([[60, 200], [220, 195], [220, 198], [60, 201]]),
                   plane(-.025), .7, 5),
        ]
    elif title == "determination":
        regions = [
            region("left shaft masonry", "architecture", polygon([[2, 28], [86, 28], [61, 232], [2, 248]]),
                   {"kind": "shaft", "side": -1, "vanishing": [130, -90]}, 1, 7),
            region("right shaft masonry", "architecture", polygon([[173, 28], [254, 28], [254, 249], [198, 232]]),
                   {"kind": "shaft", "side": 1, "vanishing": [130, -90]}, .9, 7),
        ]
    elif title == "loss":
        regions = [
            region("quiet brick recess", "architecture", rect([2, 25, 254, 222]), strength=.7),
            region("locker door painted steel", "subject",
                   polygon([[47, 72], [87, 51], [87, 201], [47, 207]]),
                   plane(-.52), 1, 7),
        ]
        regions[1]["exclude"] = {"rects": [[50, 78, 83, 112], [75, 134, 85, 155]]}
    elif title == "courage":
        regions = [
            region("illuminated arch blocks", "architecture",
                   arches([(203, 136, 113, 100, 10), (203, 148, 75, 72, 7)], 180),
                   curved(203, 142, 108, 98), .75, 5),
            region("lamp housing lower paint", "subject", rect([66, 146, 100, 155]),
                   plane(.1), .7, 5),
            region("lamp support rock", "foreground", polygon([[4, 199], [59, 177], [110, 177], [133, 189], [78, 215], [3, 221]]),
                   plane(-.20), .7, 7),
        ]
        regions[-1]["exclude"] = rect([101, 197, 181, 220])
    elif title == "resilience":
        regions = [
            region("curved outfall inner wall", "architecture",
                   {"annulus": [136, 117, 88, 88, .57, .98], "clip": [0, 20, 255, 164]},
                   curved(136, 117, 88, 88), .9, 5),
            region("outfall metal collar", "architecture",
                   {"annulus": [136, 117, 102, 102, .925, .97], "clip": [0, 20, 255, 164]},
                   curved(136, 117, 102, 102), .45, 5),
        ]
    elif title == "hope":
        regions = [
            region("root chamber stone", "architecture",
                   arches([(130, 101, 112, 88, 12), (130, 104, 88, 77, 9)], 224),
                   curved(130, 104, 110, 87), .9, 5),
            region("shaded soil shoulder", "foreground",
                   polygon([[6, 229], [73, 206], [108, 220], [177, 209], [249, 199], [252, 231], [6, 248]]),
                   plane(-.2), .65, 8),
        ]
    elif title == "relief":
        regions = [
            region("daylit pavement slabs", "architecture", rect([1, 168, 254, 242]),
                   floor(128, 158), .7, 7),
            region("skyline concrete", "architecture", rect([1, 119, 254, 161]),
                   plane(-.4), .45, 6),
            region("manhole inner bevel", "subject",
                   {"annulus": [143, 192, 44, 17, .70, .97]},
                   curved(143, 192, 44, 17), .65, 5),
        ]
    elif title == "perseverance":
        regions = [
            region("left brick pier", "architecture", rect([2, 24, 49, 231]), strength=.8),
            region("right brick pier", "architecture", rect([210, 24, 253, 231]), strength=.8),
        ]
        route = [(64, 219), (175, 187), (80, 151), (177, 113), (105, 82), (138, 48)]
        for i, ((x0, y0), (x1, y1)) in enumerate(zip(route, route[1:])):
            half = 9-i
            regions.append(region(f"stair flight {i+1} stringer", "subject",
                                  polygon([[x0-half+2, y0+6], [x1-half+3, y1+5],
                                           [x1+half-2, y1+9], [x0+half-2, y0+12]]),
                                  plane((y1-y0)/(x1-x0)), .65, 5))
    elif title == "YeetThatGlowStick":
        regions = [
            region("left curved cistern panels", "architecture",
                   polygon([[2, 24], [99, 24], [74, 92], [64, 176], [3, 195]]),
                   {"kind": "cylinder", "center": [151, 48], "side": -1}, 1, 7),
            region("right curved cistern panels", "architecture",
                   polygon([[190, 25], [253, 25], [253, 192], [227, 179], [212, 112]]),
                   {"kind": "cylinder", "center": [151, 48], "side": 1}, .85, 7),
            region("outer service pipe axial wear", "materials", rect([11, 24, 22, 134]),
                   {"kind": "axial", "center": 17, "radius": 7}, .55, 5),
            region("stair shaded risers", "subject",
                   polygon([[158, 69], [181, 82], [255, 185], [252, 202], [210, 158]]),
                   plane(-.22), .75, 5),
            region("broken foreground stone", "foreground",
                   polygon([[2, 185], [26, 182], [61, 195], [21, 204], [2, 204]]),
                   plane(.23), .85, 6),
        ]
        regions[0]["exclude"] = arches([(65, 131, 21, 28, 21)], 188)
    elif title in {"serenity", "euphoria"}:
        return {
            "version": 1, "title": title, "medium": "smooth", "base": "scene-base.png",
            "layers": ["texture-dither.png", "texture-hatching.png"],
            "geometry_source": "tools/image_cover_scenes.py",
            "geometry_sha256": digest(ROOT / "tools" / "image_cover_scenes.py"),
            "treatment": ("Fine engraved strokes following the piano mesh; restrained water-column stipple. "
                          "Keys, strings, brass, caustics and all reflected imagery are protected."
                          if title == "serenity" else
                          "Broken curved intaglio strokes on the vinyl; fine plinth engraving and halo stipple. "
                          "Spiral grooves, label, spindle, light tube and reflection are protected."),
            "hatch_strength": .85, "stipple_strength": .65,
        }
    else:
        raise ValueError(f"No considered surface recipe for {title}")
    return {
        "version": 1, "title": title, "medium": "pixel",
        "light": list(LIGHTS[title]), "layers": list(TEXTURE_IDS), "regions": regions,
        "protection": "Original layers, opaque occluders, water, highlight cores, joints and silhouettes.",
        "hatch_strength": 1.0, "dither_strength": 1.0,
    }


def shape_mask(shape, size=256):
    mask = Image.new("L", (size, size))
    draw = ImageDraw.Draw(mask)
    if "rect" in shape:
        draw.rectangle(shape["rect"], fill=255)
    for box in shape.get("rects", []):
        draw.rectangle(box, fill=255)
    if "polygon" in shape:
        draw.polygon([tuple(p) for p in shape["polygon"]], fill=255)
    y, x = np.mgrid[:size, :size]
    values = np.asarray(mask).copy()
    for cx, cy, rx, ry, thickness, bottom in shape.get("arches", []):
        outer = ((x-cx)/rx)**2 + ((y-cy)/ry)**2
        inner = ((x-cx)/max(1, rx-thickness))**2 + ((y-cy)/max(1, ry-thickness))**2
        ring = (y <= cy) & (outer <= 1) & (inner >= 1)
        legs = (y > cy) & (y <= bottom) & (np.abs(x-cx) <= rx) & (np.abs(x-cx) >= rx-thickness)
        values[ring | legs] = 255
    if "annulus" in shape:
        cx, cy, rx, ry, inside, outside = shape["annulus"]
        radius = np.hypot((x-cx)/rx, (y-cy)/ry)
        values[(radius >= inside) & (radius <= outside)] = 255
    if "clip" in shape:
        values = np.minimum(values, np.asarray(shape_mask(rect(shape["clip"]), size)))
    return Image.fromarray(values)


def cel_image(cel, size=256):
    return np.array([list(bytes.fromhex(p[1:])) if p else [0, 0, 0, 0]
                     for p in cel], dtype=np.uint8).reshape(size, size, 4)


def base_project(project):
    base = copy.deepcopy(project)
    base["layers"] = [l for l in base["layers"] if l["id"] not in TEXTURE_IDS]
    for frame in base["frames"]:
        frame["cels"] = {k: v for k, v in frame["cels"].items() if k not in TEXTURE_IDS}
    return base


def composite(project):
    """Match the shared model's per-layer Uint8ClampedArray rounding."""
    result = np.zeros((project["height"], project["width"], 4), dtype=np.uint8)
    for layer in project["layers"]:
        if not layer["visible"] or not layer["opacity"]:
            continue
        source = cel_image(project["frames"][0]["cels"][layer["id"]], project["width"])
        sa = source[..., 3:4].astype(float)/255 * layer["opacity"]
        da = result[..., 3:4].astype(float)/255
        alpha = sa + da*(1-sa)
        rgb = (source[..., :3]*sa + result[..., :3]*da*(1-sa))/np.maximum(alpha, 1e-12)
        result[..., :3] = np.rint(rgb).clip(0, 255).astype(np.uint8)
        result[..., 3:4] = np.rint(alpha*255).astype(np.uint8)
    return result


def edge_protection(rgb, threshold, radius=1):
    image = Image.fromarray(rgb.astype(np.uint8))
    hi = np.asarray(image.filter(ImageFilter.MaxFilter(radius*2+1))).astype(float)
    lo = np.asarray(image.filter(ImageFilter.MinFilter(radius*2+1))).astype(float)
    return np.max(hi-lo, axis=2) < threshold


def mapping_coordinates(mapping, x, y):
    kind = mapping["kind"]
    if kind == "plane":
        return y - mapping["slope"]*x, x + .32*y
    if kind == "curve":
        cx, cy = mapping["center"]
        rx, ry = mapping["radii"]
        u, v = (x-cx)/rx, (y-cy)/ry
        angle = np.arctan2(v, u)*min(rx, ry)
        return np.hypot(u, v)*min(rx, ry) + .22*angle, angle
    if kind == "floor":
        vx, vy = mapping["vanishing"]
        depth = np.maximum(y-vy, 9)
        return (x-vx)*58/depth, 900/depth
    if kind == "shaft":
        vx, vy = mapping["vanishing"]
        return y - mapping["side"]*.13*(x-vx), (x-vx)*125/np.maximum(y-vy, 32)
    if kind == "cylinder":
        cx, cy = mapping["center"]
        u = y + mapping["side"]*(x-cx)*(.22 + .0014*np.maximum(y-cy, 0))
        return u, x - mapping["side"]*.12*y
    if kind == "axial":
        return (x-mapping["center"])*1.6, y + ((x-mapping["center"])/mapping["radius"])**2*5
    raise ValueError(f"Unknown surface mapping: {kind}")


def pixel_textures(project, recipe):
    if project["width"] != 256 or project["height"] != 256 or len(project["frames"]) != 1:
        raise ValueError("This edition uses static 256px sources.")
    layers = project["layers"]
    cels = {l["id"]: cel_image(project["frames"][0]["cels"][l["id"]]) for l in layers}
    rgb = composite(project)[..., :3].astype(float)
    y, x = np.mgrid[:256, :256]
    lx, ly, radius = recipe["light"]
    light_shade = 1 - np.exp(-1.8*((x-lx)**2 + ((y-ly)*1.05)**2)/radius**2)
    # Two native cells at each silhouette stay untouched. Material color edges
    # additionally protect mortar, cracks, grooves and individual fitted pieces.
    edge_safe = edge_protection(rgb, 25, 1)
    visible = {}
    for i, layer in enumerate(layers):
        alpha = cels[layer["id"]][..., 3] > 240
        for above in layers[i+1:]:
            if above["visible"] and above["opacity"] > 0:
                alpha &= cels[above["id"]][..., 3] * above["opacity"] < 30
        if layer["locked"] or not layer["visible"]:
            alpha[:] = False
        visible[layer["id"]] = np.asarray(
            Image.fromarray(alpha.astype(np.uint8)*255).filter(ImageFilter.MinFilter(3))) > 0
    hatching = np.zeros((256, 256, 4), dtype=np.uint8)
    dither = np.zeros_like(hatching)
    region_stats = []
    claimed = np.zeros((256, 256), dtype=bool)
    for index, reg in enumerate(recipe["regions"]):
        mask = np.asarray(shape_mask(reg["shape"]).filter(ImageFilter.MinFilter(3))) > 0
        if "exclude" in reg:
            mask &= np.asarray(shape_mask(reg["exclude"])) == 0
        mask &= visible[reg["layer"]] & edge_safe & ~claimed
        mask &= (y >= 23) & (y < 241) & (np.max(rgb, axis=2) < 170)
        local = cels[reg["layer"]][..., :3]
        mask &= edge_protection(local, 22, 1)
        # A near-black interior in an architecture cel is empty space, not brick.
        if reg["layer"] == "architecture":
            mask &= np.max(local, axis=2) >= 16
        luminance = rgb @ np.array([.2126, .7152, .0722])
        lit_reference = np.percentile(luminance[mask], 85) if mask.any() else 1
        occlusion = np.clip(1-luminance/max(lit_reference, 1), 0, 1)
        shade = np.maximum(light_shade, np.clip(.55*light_shade+.70*occlusion, 0, 1))
        u, v = mapping_coordinates(reg["mapping"], x, y)
        if "arches" in reg["shape"]:
            cx, cy, *_ = reg["shape"]["arches"][0]
            u = np.where(y > cy, y+.28*np.abs(x-cx), u)
            v = np.where(y > cy, x*1.7, v)
        spacing = reg["spacing"]
        phase = index*1.7
        along = np.mod(v+phase, 17)
        short_stroke = (along > 2) & (along < 9+shade*5)
        main = (np.mod(u+phase, spacing) < 1) & short_stroke
        cross = (np.mod(v+phase, spacing+4) < 1) & (np.mod(u, 23) < 6) & (shade > .78)
        if reg["mapping"]["kind"] == "curve":
            cross[:] = False
        stroke = mask & (main | cross)
        strength = reg["strength"]*recipe["hatch_strength"]
        tint = np.rint(rgb*.56 + [1, 2, 2]).clip(0, 255).astype(np.uint8)
        hatching[stroke, :3] = tint[stroke]
        hatching[stroke, 3] = np.rint((.30+.52*shade[stroke])*strength*255).clip(0, 220).astype(np.uint8)
        # Tiny reflected cuts sit beside only some strokes, never a second mesh.
        cut = mask & (np.mod(u+phase-1, spacing) < 1) & (along > 3) & (along < 6) & (shade < .70)
        hatching[cut, :3] = np.rint(rgb[cut] + [9, 12, 11]).clip(0, 255).astype(np.uint8)
        hatching[cut, 3] = int(100*strength)
        threshold = (BAYER[(y+index)%4, (x+index*2)%4]+.5)/16
        transition = 4*shade*(1-shade)
        dots = mask & ~stroke & ~cut & (transition > .22) & (threshold < .06+.19*transition)
        light_dot = ((x+y+index)%3 != 0)
        tones = np.where(light_dot[..., None], rgb+[7, 10, 9], rgb*.66)
        dither[dots, :3] = np.rint(tones[dots]).clip(0, 255).astype(np.uint8)
        dither[dots, 3] = int(150*reg["strength"]*recipe["dither_strength"])
        claimed |= mask
        region_stats.append({"material": reg["name"], "eligible": int(mask.sum()),
                             "hatch_cells": int(stroke.sum()+cut.sum()), "dither_cells": int(dots.sum())})
    return [Image.fromarray(dither), Image.fromarray(hatching)], region_stats


def piano_coordinates(n):
    """Rasterize only material/position masks from the existing piano geometry."""
    from image_cover_scenes import _Piano
    piano = _Piano(n).build()
    depth = np.full((n, n), -np.inf, dtype=np.float32)
    world = np.zeros((n, n, 3), dtype=np.float32)
    eligible = np.zeros((n, n), dtype=np.uint8)
    for vertices, _, color, _ in piano.faces:
        xy = piano.project(vertices)
        lo = np.maximum(0, np.floor(xy.min(axis=0)).astype(int))
        hi = np.minimum(n-1, np.ceil(xy.max(axis=0)).astype(int))
        x0, y0 = lo
        x1, y1 = hi
        if x0 > x1 or y0 > y1:
            continue
        a, b, c = xy
        denominator = (b[1]-c[1])*(a[0]-c[0]) + (c[0]-b[0])*(a[1]-c[1])
        if abs(denominator) < 1e-6:
            continue
        yy, xx = np.mgrid[y0:y1+1, x0:x1+1].astype(np.float32)
        xx += .5
        yy += .5
        w0 = ((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/denominator
        w1 = ((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/denominator
        w2 = 1-w0-w1
        z = vertices @ piano.VIEW
        candidate = w0*z[0]+w1*z[1]+w2*z[2]
        previous = depth[y0:y1+1, x0:x1+1]
        keep = (w0 >= 0) & (w1 >= 0) & (w2 >= 0) & (candidate > previous)
        previous[keep] = candidate[keep]
        world[y0:y1+1, x0:x1+1][keep] = np.stack((w0[keep], w1[keep], w2[keep]), axis=1) @ vertices
        material = tuple(color) in {(11, 32, 37), (18, 47, 50), (24, 55, 56)}
        eligible[y0:y1+1, x0:x1+1][keep] = 255 if material else 0
    mask = np.asarray(Image.fromarray(eligible).filter(ImageFilter.MinFilter(9)))/255
    silhouette = Image.fromarray(np.isfinite(depth).astype(np.uint8)*255).filter(ImageFilter.MaxFilter(17))
    return world, mask, np.asarray(silhouette) > 0


def smooth_textures(base, recipe):
    if base.size != (2048, 2048):
        raise ValueError("Smooth cover textures require the protected 2048px original.")
    if digest(ROOT / recipe["geometry_source"]) != recipe["geometry_sha256"]:
        raise ValueError("Drawing geometry changed; re-review material masks before regenerating texture.")
    n = base.width
    rgb = np.asarray(base.convert("RGB")).astype(np.float32)
    yy, xx = np.mgrid[:n, :n].astype(np.float32)
    x, y = xx/n, yy/n
    safe = edge_protection(rgb, 15, 2)
    luminance = rgb @ np.array([.2126, .7152, .0722], dtype=np.float32)
    if recipe["title"] == "serenity":
        world, mask, silhouette = piano_coordinates(n)
        u = (world[..., 0]*.91 + world[..., 1]*.23)*72
        v = (world[..., 1] - world[..., 0]*.35)*43
        # Plane coordinates follow the open lid; world slices wrap the curved case.
        shade = np.clip((66-luminance)/48, .1, 1)
        mask *= safe * (luminance < 90)
        caustic = np.maximum(0, np.cos(world[..., 0]*8 + world[..., 1]*5
                                      + .8*np.sin(world[..., 1]*7)))**20
        reflected_beam = np.exp(-((world[..., 0]+.43*world[..., 1]-.20)/.30)**2)
        mask *= (caustic < .10) & (reflected_beam < .65)
        background = ~silhouette & (y > .20) & (y < .59) & (x > .13) & (x < .87)
        glow = np.exp(-(((x-.46)/.33)**2+((y-.37)/.33)**2))
        stats_name = "ebony case and lid, mesh-projected; water-column penumbra"
    else:
        from image_cover_scenes import _pulse_height
        vv = (y-.437)/.94
        uu = (x-.510+.145*vv)/.90
        r = np.hypot(uu, vv)/.217
        angle = np.arctan2(vv, uu)
        pulse_distance = np.abs(y-_pulse_height(np.clip((x-.155)/.69, 0, 1)))
        groove_guard = np.ones((n, n), dtype=bool)
        for track in [.324, .431, .547, .679, .803, .914]:
            groove_guard &= np.abs(r-track) > .011
        groove_guard &= (.5+.5*np.sin(r*2*np.pi*176-angle)) < .56
        mask = ((r > .29) & (r < .958) & groove_guard & (pulse_distance > .020) & safe).astype(np.float32)
        u, v = r*69-angle*.19, angle*34
        shade = np.clip((55-luminance)/44, .1, 1)
        # Short strokes tangent to the inclined disc, not a diagonal screen overlay.
        plinth = (x > .17) & (x < .846) & (y > .681) & (y < .693) & safe
        u[plinth], v[plinth] = (y[plinth]-.68)*230, x[plinth]*110
        mask[plinth] = .5
        background = (r > 1.09) & (r < 1.62) & (y > .19) & (y < .63) & (pulse_distance > .035)
        glow = np.exp(-((r-1.05)/.52)**2)
        stats_name = "inclined vinyl intaglio and plinth; colored halo penumbra"
    # Subpixel-width antialiasing is retained at 2048px; no pixel-grid resampling.
    line_distance = np.abs(np.mod(u+.5, 1)-.5)
    line = np.clip((.10-line_distance)/.075, 0, 1)
    broken = np.clip(np.sin(v*.73)*3+.4, 0, 1)
    cross = np.clip((.055-np.abs(np.mod(v+.5, 1)-.5))/.05, 0, 1)
    cross *= (shade > .74)*np.clip(np.sin(u*.42)*3, 0, 1)*.45
    hatch = np.maximum(line*broken, cross)*mask*recipe["hatch_strength"]
    alpha = np.rint(hatch*(.18+.32*shade)*255).clip(0, 160).astype(np.uint8)
    ink = np.zeros((n, n, 4), dtype=np.uint8)
    ink[..., :3] = np.rint(rgb*.42 + [1, 2, 3]).clip(0, 255).astype(np.uint8)
    ink[..., 3] = alpha
    # Fine fixed ordered stipple modulates only low-contrast penumbrae. It is not
    # global grain, image quantization, or a replacement for smooth gradients.
    bayer8 = np.block([[4*BAYER, 4*BAYER+2], [4*BAYER+3, 4*BAYER+1]])
    threshold = (bayer8[yy.astype(int)%8, xx.astype(int)%8]+.5)/64
    field = background & safe & (luminance > 12) & (luminance < 86)
    field &= (glow > .15) & (glow < .92)
    stipple = field & (threshold < .12+.10*glow)
    dots = np.zeros_like(ink)
    dots[..., :3] = np.rint(rgb + [5, 7, 7]).clip(0, 255).astype(np.uint8)
    dots[..., 3] = np.rint(stipple*glow*100*recipe["stipple_strength"]).astype(np.uint8)
    return [Image.fromarray(dots), Image.fromarray(ink)], [
        {"material": stats_name, "hatch_pixels": int(np.count_nonzero(alpha)),
         "dither_pixels": int(np.count_nonzero(dots[..., 3]))}]


def texture_source_hashes(folder):
    path = folder / "texture.json"
    if not path.exists():
        return {}
    recipe = read_json(path)
    paths = ["texture.json"]
    if recipe["medium"] == "smooth":
        paths += [recipe["base"], *recipe["layers"]]
    return {name: digest(folder / name) for name in paths}


def render_smooth_source(folder, check=False):
    recipe = read_json(folder / "texture.json")
    if recipe["medium"] != "smooth":
        raise ValueError("Not a layered smooth illustration.")
    with Image.open(folder / recipe["base"]) as base:
        image = base.convert("RGBA")
    if image.size != (2048, 2048):
        raise ValueError("Smooth base must stay full resolution.")
    for name in recipe["layers"]:
        with Image.open(folder / name) as overlay:
            if overlay.size != image.size or overlay.mode != "RGBA":
                raise ValueError(f"{name}: expected native RGBA texture layer.")
            image = Image.alpha_composite(image, overlay)
    image = image.convert("RGB")
    if check:
        with Image.open(folder / "scene.png") as saved:
            if not np.array_equal(np.asarray(image), np.asarray(saved)):
                raise ValueError(f"{folder.name}: stale layered smooth composite.")
    else:
        image.save(folder / "scene.png")
    return image


def apply_texture(folder, title, check=False):
    config_path = folder / "texture.json"
    recipe = read_json(config_path) if config_path.exists() else default_recipe(title)
    if recipe["title"] != title or recipe["version"] != 1:
        raise ValueError("Texture recipe identity/version mismatch.")
    provenance = read_json(folder / "provenance.json")
    prior = provenance.get("surface_texture")
    if recipe["medium"] == "pixel":
        source = folder / f"{title}.spritecanvas.json"
        project = read_json(source)
        base = base_project(project)
        cells = base["width"]*base["height"]*(len(base["layers"])+2)*len(base["frames"])
        if len(base["layers"])+2 > 24 or cells > 2_000_000 or len(base["palette"]) > 256:
            raise ValueError(f"{title}: texture layers would exceed the shared model limits.")
        if project["id"] != provenance["baseline_project_id"]:
            raise ValueError(f"{title}: protected project identity changed.")
        fingerprint = value_hash(base)
        if prior and fingerprint != prior["base_content_sha256"]:
            raise ValueError(f"{title}: base art was edited; review/rebase masks before reapplying.")
        if not prior and any(l["id"] in TEXTURE_IDS for l in project["layers"]):
            raise ValueError(f"{title}: unowned texture layer IDs already exist.")
        existing = {l["id"]: l for l in project["layers"] if l["id"] in TEXTURE_IDS}
        for key, layer in existing.items():
            if layer["locked"] or not prior:
                raise ValueError(f"{title}: refusing to replace protected layer {key}")
            if value_hash(project["frames"][0]["cels"][key]) != prior["generated_layers_sha256"][key]:
                raise ValueError(f"{title}: hand-edited texture pixels; normal export preserves these, recipe rebuild does not.")
        overlays, stats = pixel_textures(base, recipe)
        output = copy.deepcopy(base)
        hashes = {}
        for key, name, image in zip(TEXTURE_IDS, TEXTURE_NAMES, overlays):
            layer = {"id": key, "name": name, "visible": True, "locked": False, "opacity": 1}
            if key in existing and existing[key] != layer:
                raise ValueError(f"{title}: edited texture layer settings; refusing recipe overwrite.")
            output["layers"].append(layer)
            cel = ["#%02X%02X%02X%02X" % p if p[3] else None for p in image.get_flattened_data()]
            output["frames"][0]["cels"][key] = cel
            hashes[key] = value_hash(cel)
        if check:
            if value_hash(output) != value_hash(project):
                raise ValueError(f"{title}: saved texture differs from recipe replay.")
        else:
            source.write_text(json.dumps(output, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
        provenance["editable_cells"] = 256*256*len(output["layers"])
    else:
        source = folder / recipe["base"]
        if not source.exists():
            if prior or check:
                raise ValueError(f"{title}: missing protected smooth base.")
            source.write_bytes((folder / "scene.png").read_bytes())
        fingerprint = digest(source)
        if prior and fingerprint != prior["base_content_sha256"]:
            raise ValueError(f"{title}: smooth base was edited; review masks first.")
        if prior:
            for name in recipe["layers"]:
                if digest(folder / name) != prior["generated_layers_sha256"][name]:
                    raise ValueError(f"{title}: hand-edited texture PNG; normal export retains it.")
        with Image.open(source) as base:
            overlays, stats = smooth_textures(base, recipe)
        hashes = {}
        for name, overlay in zip(recipe["layers"], overlays):
            path = folder / name
            if check:
                with Image.open(path) as saved:
                    if not np.array_equal(np.asarray(saved), np.asarray(overlay)):
                        raise ValueError(f"{title}: stale {name}")
            else:
                overlay.save(path)
            hashes[name] = digest(path)
    if not check:
        save_json(config_path, recipe)
        provenance["surface_texture"] = {
            "recipe": "../../../tools/cover_texture.py", "recipe_sha256": digest(Path(__file__)),
            "configuration": "texture.json", "configuration_sha256": digest(config_path),
            "base_content_sha256": fingerprint, "generated_layers_sha256": hashes,
            "material_regions": stats, "original_art_layers_unchanged": True,
            "typography_unchanged": True, "live_studio_mutated": False,
            "note": "Recipe replay is explicit and refuses modified art/effects. Normal export uses saved layers.",
        }
        save_json(folder / "provenance.json", provenance)
    if recipe["medium"] == "smooth":
        render_smooth_source(folder, check)
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository-shaped candidate root, or current repository.")
    parser.add_argument("--titles", nargs="+")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--apply", action="store_true", help="Explicitly save only generated texture layers.")
    mode.add_argument("--check", action="store_true", help="Read-only deterministic recipe replay.")
    args = parser.parse_args()
    titles = list(LIGHTS) + ["serenity", "euphoria"]
    selected = args.titles or titles
    if not set(selected) <= set(titles):
        parser.error("Only the current fifteen covers have material recipes.")
    for title in selected:
        folder = args.root / "artwork" / ("albums" if title == "YeetThatGlowStick" else "covers") / title
        stats = apply_texture(folder, title, args.check)
        print(f"{title}: {'recipe matches' if args.check else 'editable texture saved'}; {json.dumps(stats)}", flush=True)


if __name__ == "__main__":
    main()
