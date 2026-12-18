"""Four original, human-free cinematic worlds for The Signal."""

import math
import random

import bpy
from mathutils import Euler, Vector, noise

from artlib import (
    area, assign, camera, cube, curve, cylinder, haze, material, mesh,
    point, rgba, rock, rod, sphere, torus, water, world,
)


TAU = math.tau


def _lathe(name, profile, mat, loc=(0, 0, 0), segments=80):
    verts = [
        (r * math.cos(TAU * j / segments), r * math.sin(TAU * j / segments), z)
        for r, z in profile for j in range(segments)
    ]
    faces = []
    for i in range(len(profile) - 1):
        for j in range(segments):
            k, n = i * segments + j, i * segments + (j + 1) % segments
            faces.append((k, n, n + segments, k + segments))
    obj = mesh(name, verts, faces, mat, smooth=True)
    obj.location = loc
    return obj


def _transform(obj, center, rotation):
    rotation = Euler(rotation).to_matrix()
    obj.location = Vector(center) + rotation @ obj.location
    obj.rotation_euler = (rotation @ obj.rotation_euler.to_matrix()).to_euler()
    return obj


def _ring(name, center, rx, ry, radius, mat, z_wobble=0):
    return curve(name, [
        (center[0] + rx * math.cos(t), center[1] + ry * math.sin(t),
         center[2] + z_wobble * math.sin(3 * t))
        for t in [TAU * j / 96 for j in range(96)]
    ], radius, mat, cyclic=True, smooth=False)


def _sky(name, y, width, bottom, top, colors, strength=.8):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Strength"].default_value = strength
    coord = nodes.new("ShaderNodeTexCoord")
    separate = nodes.new("ShaderNodeSeparateXYZ")
    ramp = nodes.new("ShaderNodeValToRGB")
    extent_bottom, extent_top = min(bottom, -300), max(top, 300)
    for i, (position, color) in enumerate(colors):
        mapped = (bottom + position * (top - bottom) - extent_bottom) / (extent_top - extent_bottom)
        element = ramp.color_ramp.elements[i] if i < 2 else ramp.color_ramp.elements.new(mapped)
        element.position, element.color = mapped, rgba(color)
    links.new(coord.outputs["Generated"], separate.inputs[0])
    links.new(separate.outputs["Z"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], emission.inputs["Color"])
    links.new(emission.outputs[0], output.inputs["Surface"])
    return cube(name, (0, y, (extent_bottom + extent_top) / 2),
                (max(width, 600), .1, extent_top - extent_bottom), mat, bevel=0)


def _mountain_range(name, y, depth, height, color, seed):
    rng = random.Random(seed)
    peaks = [(rng.uniform(-60, 60), rng.uniform(2.8, 8.5), rng.uniform(.45, 1))
             for _ in range(18)]
    mat = material(name + " wet fractured stone", color, .94, bump=.1,
                   noise_scale=5, variation=.2)
    verts, faces = [], []
    columns, rows = 190, 36
    for j in range(rows + 1):
        v = j / rows
        for i in range(columns + 1):
            x = -65 + 130 * i / columns
            yy = y + v * depth
            crest = .43 + .11 * math.sin(x * .13 + seed)
            across = math.exp(-((v - crest) / .24) ** 2)
            profile = .24 + sum(h * math.exp(-((x - px) / width) ** 2)
                                for px, width, h in peaks)
            profile = min(profile, 1.55)
            rough = noise.fractal(Vector((x * .19, yy * .24, seed * .13)), .85, 2.1, 5)
            z = max(-.35, height * across * (profile * .59 + .13 * rough) - .4)
            verts.append((x, yy, z))
            if i and j:
                a = j * (columns + 1) + i
                faces.append((a, a - 1, a - columns - 2, a - columns - 1))
    return mesh(name + " continuous organic heightfield", verts, faces, mat, smooth=True)


def _cloud_bank(name, loc, size, color, density=.022, seed=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    volume = nodes.new("ShaderNodeVolumePrincipled")
    volume.inputs["Color"].default_value = rgba(color)
    volume.inputs["Anisotropy"].default_value = .4
    coord = nodes.new("ShaderNodeTexCoord")
    tex = nodes.new("ShaderNodeTexNoise")
    tex.noise_dimensions = "4D"
    tex.inputs["Scale"].default_value = 4
    tex.inputs["Detail"].default_value = 5
    tex.inputs["Roughness"].default_value = .72
    tex.inputs["W"].default_value = seed
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = .33
    ramp.color_ramp.elements[1].position = .72
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].color = (density, density, density, 1)
    links.new(coord.outputs["Generated"], tex.inputs["Vector"])
    links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], volume.inputs["Density"])
    links.new(volume.outputs["Volume"], output.inputs["Volume"])
    return sphere(name, loc, size, mat, 40, 20)


def _glass(name, tint="#dae7e6", amount=.18, roughness=.12):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    transparent = nodes.new("ShaderNodeBsdfTransparent")
    glass = nodes.new("ShaderNodeBsdfGlass")
    glass.inputs["Color"].default_value = rgba(tint)
    glass.inputs["Roughness"].default_value = roughness
    glass.inputs["IOR"].default_value = 1.333
    mix = nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = amount
    links.new(transparent.outputs[0], mix.inputs[1])
    links.new(glass.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], output.inputs["Surface"])
    mat.surface_render_method = "DITHERED"
    return mat


def _rain(name, y, x_range, z_range, count, rng, scale=1):
    droplet = material(name + " water", "#cce5e8", .09, transmission=.7,
                       metallic=.08, variation=0)
    for i in range(count):
        x, z = rng.uniform(*x_range), rng.uniform(*z_range)
        length = rng.uniform(.06, .55)
        radius = rng.uniform(.006, .014) * scale
        curve(name + " rivulet %03d" % i, [
            (x, y, z), (x + .016, y - .009, z - length * .35),
            (x - .008, y - .015, z - length * .8),
            (x - .005, y - .018, z - length),
        ], radius, droplet)
        if i % 3 == 0:
            sphere(name + " clinging drop %03d" % i, (x, y - .023, z),
                   (radius * 1.8, radius, radius * 2.7), droplet, 12, 8)


def _someone():
    rng = random.Random(1101)
    world("#476581", .24)
    stone = material("Island basalt with mineral grain", "#34434d", .89,
                     bump=.18, noise_scale=4, variation=.32)
    stone_light = material("Salt worn stone edges", "#52616b", .9,
                           bump=.09, noise_scale=9, variation=.22)
    moss = material("Silver sage shoreline moss", "#424f43", .95,
                    bump=.045, noise_scale=18, variation=.3)
    plaster = material("Slate gray weathered timber siding", "#58615d", .86,
                       bump=.075, noise_scale=22, variation=.3)
    wood = material("Water darkened cedar", "#293b37", .82, bump=.05,
                    noise_scale=30, variation=.27)
    window_wood = material("Old painted window surround", "#4c615b", .71,
                           bump=.02, variation=.2)
    roof_mats = [
        material("Slate tile %d" % i, color, .73, metallic=.025,
                 bump=.025, noise_scale=32, variation=.2)
        for i, color in enumerate(("#172832", "#243641", "#32434a", "#3a4b52"))
    ]
    bronze = material("Aged copper chimney flashing", "#777666", .39, .7)
    amber = material("The one waiting window", "#c69249", .3, emission="#f5b05b",
                     strength=3.1, variation=.09)
    dark = material("Deep recessed doorway", "#182a31", .8, variation=.1)
    lake = water("Moonlit silver blue lake", 180, -.14, "#294555", .23, .047)
    nodes = lake.data.materials[0].node_tree.nodes
    links = lake.data.materials[0].node_tree.links
    tex = next(n for n in nodes if n.bl_idname == "ShaderNodeTexNoise")
    coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeVectorMath")
    mapping.operation = "MULTIPLY"
    mapping.inputs[1].default_value = (1.2, 7, 1)
    links.new(coord.outputs["Object"], mapping.inputs[0])
    links.new(mapping.outputs[0], tex.inputs["Vector"])

    rock("One rugged island", (0, .15, .15), (4.15, 3.25, 1.25), stone, 11, 4)
    rock("Moss sheltered crown", (-.3, .15, .83), (2.9, 2.4, .35), moss, 31, 3)
    for i in range(25):
        angle = rng.uniform(0, TAU)
        r = rng.uniform(2.4, 3.9)
        pos = (math.cos(angle) * r, math.sin(angle) * r * .7, rng.uniform(-.04, .4))
        rock("Broken shore stone %02d" % i, pos,
             (rng.uniform(.3, .85), rng.uniform(.25, .7), rng.uniform(.25, .7)),
             stone_light if i % 4 == 0 else stone, 70 + i, 2)
    cube("House lower masonry", (0, .15, 1.12), (2.8, 3.4, .62), stone_light, .045)
    cube("Narrow weathered timber house", (0, .15, 2.67), (2.62, 3.2, 2.8), plaster, .045)
    mesh("Front and rear timber gables", [
        (-1.31, -1.45, 4.07), (1.31, -1.45, 4.07), (0, -1.45, 5.46),
        (-1.31, 1.75, 4.07), (1.31, 1.75, 4.07), (0, 1.75, 5.46),
    ], [(0, 1, 2), (3, 5, 4)], plaster)
    for j in range(16):
        z = 1.46 + j * .16
        cube("Fine front clapboard shadow joint", (0, -1.475, z),
             (2.48, .008, .011), wood, .002)
    for j in range(6):
        z = 4.14 + j * .18
        width = 2.46 * (5.46 - z) / 1.39
        cube("Fine gable clapboard shadow joint", (0, -1.463, z),
             (width, .008, .01), wood, .002)
    for side in (-1, 1):
        cube("Cedar corner upright", (side * 1.325, -1.475, 2.65),
             (.11, .12, 2.91), wood, .012)
        for j in range(15):
            cube("Weathered side weatherboard", (side * 1.326, .15, 1.52 + j * .163),
                 (.047, 3.12, .142), wood if j % 7 == 0 else plaster, .008)
        for j in range(4):
            cube("Front limestone quoin", (side * 1.25, -1.478, 1.65 + j * .57),
                 (.28, .12, .24), stone_light, .027)

    roof_slope = (5.46 - 4.03) / 1.52
    roof_angle = math.atan(roof_slope)
    for side in (-1, 1):
        mesh("Continuous pitched roof substrate", [
            (0, -1.75, 5.46), (side * 1.54, -1.75, 4.01),
            (side * 1.54, 2.0, 4.01), (0, 2.0, 5.46),
        ], [(0, 1, 2, 3)], roof_mats[0])
        for row in range(9):
            x = side * (.09 + row * .172)
            for col in range(14):
                y = -1.71 + col * .278 + (row % 2) * .08
                if y > 1.98:
                    continue
                cube("Individual overlapping slate", (x, y, 5.49 - abs(x) * roof_slope),
                     (.27, .3, .033), rng.choice(roof_mats), .008,
                     (0, side * roof_angle, 0))
        rod("Cedar gable verge", (0, -1.785, 5.47), (side * 1.56, -1.785, 4.01),
            .055, wood)
    for j in range(14):
        cylinder("Terracotta ridge cap", (0, -1.65 + j * .275, 5.48),
                 .087, .29, roof_mats[2], 20, .009, (math.pi / 2, 0, 0))
    cube("Square brick chimney", (.76, 1.04, 5.17), (.48, .56, 1.32), stone_light, .018)
    for j in range(7):
        cube("Chimney mortar course", (.76, 1.04, 4.61 + j * .17),
             (.492, .572, .022), wood, .002)
    cube("Chimney copper cap", (.76, 1.04, 5.86), (.67, .73, .11), bronze, .024)
    cylinder("Unlit chimney aperture", (.76, 1.04, 5.923), .165, .02, dark, 24, .004)

    cube("Single luminous recessed window", (-.53, -1.485, 3.19),
         (.83, .035, 1.06), amber, .014)
    for x in (-1.005, -.055):
        cube("Window outer jamb", (x, -1.53, 3.19), (.095, .12, 1.24), window_wood, .012)
    for z in (2.59, 3.79):
        cube("Window lintel and sill", (-.53, -1.555, z), (1.08, .22, .09), window_wood, .012)
    cube("Window central mullion", (-.53, -1.573, 3.19), (.044, .09, 1.08), wood, .005)
    cube("Window crossbar", (-.53, -1.573, 3.23), (.87, .09, .043), wood, .005)
    cube("Window lower crossbar", (-.53, -1.573, 2.94), (.87, .09, .032), wood, .004)
    cube("Shadowed timber front door", (.69, -1.483, 2.18), (.66, .055, 1.8), dark, .021)
    for i in range(6):
        cube("Door vertical plank", (.415 + i * .11, -1.527, 2.18),
             (.101, .035, 1.72), wood, .004)
    for z in (1.55, 2.49):
        cube("Door brace", (.69, -1.551, z), (.63, .035, .076), window_wood, .006)
    sphere("Small brass door knob", (.9, -1.594, 2.12), .038, bronze, 16, 8)
    cube("Threshold", (.69, -1.67, 1.3), (.96, .47, .15), stone_light, .025)
    for i in range(4):
        cube("Descending island step", (.66, -1.92 - i * .29, 1.03 - i * .17),
             (1.02, .46, .19), stone_light, .035)
    area("Amber promise cast through the window", (-.53, -1.8, 3.18), (-.8, -4.2, .2),
         95, "#ffc07d", .76)

    grass_verts, grass_faces = [], []
    for i in range(115):
        a = rng.uniform(0, TAU)
        r = rng.uniform(1.9, 3.1)
        x, y = math.cos(a) * r, math.sin(a) * r * .7
        z = .86 - .12 * (r - 1.9)
        h = rng.uniform(.07, .28)
        n = len(grass_verts)
        grass_verts.extend([(x - .012, y, z), (x + .012, y, z),
                            (x + rng.uniform(-.06, .06), y + .025, z + h)])
        grass_faces.append((n, n + 1, n + 2))
    mesh("Windswept island grasses", grass_verts, grass_faces, moss)

    _mountain_range("Near deeply folded lakeshore range", 22, 17, 7, "#233f4f", 511)
    _mountain_range("Middle mist softened range", 38, 22, 10, "#3f5b6b", 522)
    _mountain_range("Far silver mountain range", 58, 25, 12, "#62798a", 533)
    _sky("Blue hour sky", 125, 280, -5, 75,
         [(0, "#758e9f"), (.24, "#455f7b"), (1, "#11293f")], .42)
    moon_mat = material("Thin silver moon", "#ecf4ed", .4, emission="#ddeaf2",
                        strength=2.7, variation=0)
    moon_verts = []
    for i in range(65):
        t = -math.pi / 2 + math.pi * i / 64
        moon_verts.append((.77 * math.cos(t), 0, .77 * math.sin(t)))
    for i in range(64, -1, -1):
        t = -math.pi / 2 + math.pi * i / 64
        moon_verts.append((.49 * math.cos(t), -.003, .77 * math.sin(t)))
    moon = mesh("Slender off-center crescent", moon_verts,
                [tuple(range(len(moon_verts)))], moon_mat)
    moon.location = (-18, 23, 9.5)
    haze("Low drifting lake mist", (-2, 9, .65), (36, 17, 1.05), .008,
         "#9ab3c1", noise_scale=1.3)
    haze("Far lake ribbon", (6, 19, 1.6), (46, 8, .9), .011,
         "#c5d3d8", noise_scale=1.9)
    haze("Blue distance between mountain folds", (0, 44, 4.4), (95, 35, 8), .006,
         "#718eaa", noise_scale=.31)
    area("Restrained moonlit facade fill", (-9, -6, 15), (0, 0, 2), 1500, "#a9c8df", 7)
    area("Dim reflected lake sky", (4, 3, 12), (0, 0, 2), 450, "#9aafc2", 10)
    area("Directional moon silver roof rim", (-5, 5, 11), (0, 0, 3.1),
         2900, "#b5d5e9", 2.7)
    camera((10, -19, 5.4), (0, .2, 2.3), lens=55)
    return {
        "concept": "One amber promise: a weathered narrow house on a sculpted basalt islet, "
                   "held between silver lake water, layered mountains and a slender moon.",
        "alt": "A lone slate-roofed house with one warmly glowing divided window stands on "
               "a rugged mossy island in a moonlit blue lake. Broken gold reflections and "
               "low mist lead toward distant mountain ranges.",
        "title_position": "bottom", "title_color": "#E4EDF2", "exposure": .6,
    }


def _rounded_outline(width, depth, radius, segments=12):
    points = []
    for cx, cy, begin in ((width / 2 - radius, depth / 2 - radius, 0),
                          (-width / 2 + radius, depth / 2 - radius, math.pi / 2),
                          (-width / 2 + radius, -depth / 2 + radius, math.pi),
                          (width / 2 - radius, -depth / 2 + radius, 3 * math.pi / 2)):
        for j in range(segments + 1):
            t = begin + j * math.pi / (2 * segments)
            points.append((cx + radius * math.cos(t), cy + radius * math.sin(t)))
    return points


def _phone_shell(name, mat):
    profiles = [
        (4.02, 3.03, .52, .12, 0), (4.17, 3.16, .58, .2, .018),
        (4.15, 3.14, .61, .34, .06), (3.95, 2.99, .61, .62, .12),
        (3.6, 2.63, .61, .93, .21), (3.39, 2.38, .62, .985, .22),
    ]
    verts = []
    for width, depth, radius, z, slope in profiles:
        verts.extend((x, y, z + slope * y) for x, y in _rounded_outline(width, depth, radius))
    count = len(verts) // len(profiles)
    faces = [tuple(range(count - 1, -1, -1))]
    for row in range(len(profiles) - 1):
        for j in range(count):
            faces.append((row * count + j, row * count + (j + 1) % count,
                          (row + 1) * count + (j + 1) % count, (row + 1) * count + j))
    faces.append(tuple((len(profiles) - 1) * count + j for j in range(count)))
    obj = mesh(name, verts, faces, mat, smooth=True)
    bevel = obj.modifiers.new("Molded phenolic body radii", "BEVEL")
    bevel.width, bevel.segments = .035, 3
    obj.modifiers.new("Broad continuous shell normals", "WEIGHTED_NORMAL")
    return obj


def _sweep(name, points, radii, mat, sides=20):
    verts, faces = [], []
    for i, p in enumerate(points):
        p = Vector(p)
        tangent = Vector(points[min(i + 1, len(points) - 1)]) - Vector(points[max(0, i - 1)])
        tangent.normalize()
        across = tangent.cross(Vector((0, 1, 0))).normalized()
        other = tangent.cross(across).normalized()
        rx, ry = radii[i] if hasattr(radii[i], "__len__") else (radii[i], radii[i])
        for j in range(sides):
            t = TAU * j / sides
            verts.append(tuple(p + across * (rx * math.cos(t)) + other * (ry * math.sin(t))))
        if i:
            for j in range(sides):
                a, b = (i - 1) * sides + j, (i - 1) * sides + (j + 1) % sides
                faces.append((a, b, b + sides, a + sides))
    faces.extend([tuple(range(sides - 1, -1, -1)),
                  tuple((len(points) - 1) * sides + j for j in range(sides))])
    return mesh(name, verts, faces, mat, smooth=True)


def _catmull(points, t):
    f = min(t, .999999) * (len(points) - 1)
    i, u = int(f), f % 1
    p0, p1 = Vector(points[max(0, i - 1)]), Vector(points[i])
    p2, p3 = Vector(points[min(i + 1, len(points) - 1)]), Vector(points[min(i + 2, len(points) - 1)])
    return .5 * ((2 * p1) + (-p0 + p2) * u
                 + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u
                 + (-p0 + 3 * p1 - 3 * p2 + p3) * u * u * u)


def _physical_scale(objects, factor):
    """Preserve composition and illumination while giving macro optics real dimensions."""
    for obj in objects:
        obj.location *= factor
        if obj.type == "LIGHT":
            obj.data.energy *= factor * factor
            if obj.data.type == "AREA":
                obj.data.size *= factor
                obj.data.size_y *= factor
            else:
                obj.data.shadow_soft_size *= factor
        else:
            obj.scale *= factor


def _little_too_often():
    rng = random.Random(2202)
    existing = set(bpy.context.scene.objects)
    world("#849c91", .3)
    mint = material("Polished vintage mint phenolic resin", "#73b6a3", .28,
                    metallic=.025, bump=.0015, noise_scale=155, variation=.045)
    shader = mint.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Coat Weight"].default_value = .24
    shader.inputs["Coat Roughness"].default_value = .18
    charcoal = material("Warm black bakelite receiver", "#192b2b", .24,
                        bump=.0025, noise_scale=125, variation=.13)
    rubber = material("Supple charcoal coiled cord", "#172729", .36, variation=.08)
    chrome = material("Brushed nickel edges", "#d4e3df", .19, metallic=.94, variation=.025)
    cream = material("Aged ivory dial", "#e8ddbf", .29, bump=.002,
                     noise_scale=90, variation=.055)
    black = material("Dial recess and printed numerals", "#162927", .4, variation=0)
    table = material("Polished dark green black tabletop", "#101d1f", .17, metallic=.45,
                     bump=.001, noise_scale=45, variation=.13)
    cube("Endless reflective cafe counter", (0, 0, -.13), (26, 22, .26), table, .09)
    _phone_shell("Authentic sculpted mint telephone housing", mint)
    cube("Telephone bottom shadow gasket", (0, 0, .13), (3.85, 2.85, .17), charcoal, .25)
    outline = _rounded_outline(4.11, 3.11, .58, 18)
    curve("Continuous nickel shell seam", [(x, y, .235 + y * .025) for x, y in outline],
          .018, chrome, cyclic=True, smooth=False)
    for x in (-1.43, 1.43):
        cube("Receiver cradle sculpted shoulder", (x, .72, 1.25),
             (.52, .69, .38), mint, .18)
        rod("Chrome hook switch", (x, .63, 1.37), (x, .63, 1.65), .075, chrome, 24)
        sphere("Hook switch rounded cap", (x, .63, 1.65), (.08, .11, .055), charcoal, 20, 12)
    for x in (-1.75, 1.75):
        for j in range(6):
            cube("Housing side ventilation slot", (x, -.38 + j * .16, .49),
                 (.015, .09, .15), charcoal, .018)
        screw = cylinder("Slotted side screw", (x * 1.02, -.98, .34),
                         .054, .021, chrome, 24, .009, (0, math.pi / 2, 0))
        cube("Screwdriver slot", (screw.location.x + math.copysign(.014, x), -.98, .34),
             (.009, .062, .009), black, .002)

    dial_center = (0, -.48, .947)
    dial_rotation = (math.atan(.22), 0, 0)
    dial_objects = []
    dial_objects.append(cylinder("Dial mounting bezel", (0, 0, 0), 1.1, .068, chrome, 96, .014))
    dial_objects.append(cylinder("Ivory numbered dial backing", (0, 0, .044), 1.05, .045, cream, 96, .012))
    plate = cylinder("Perforated rotary finger wheel", (0, 0, .092), .918, .062, cream, 96, .009)
    dial_objects.append(plate)
    cutter_verts, cutter_faces = [], []
    for i in range(10):
        a = math.radians(45 + i * 28)
        x, y = .697 * math.cos(a), .697 * math.sin(a)
        start = len(cutter_verts)
        for z in (-.04, .23):
            cutter_verts.extend((x + .138 * math.cos(TAU * j / 32),
                                 y + .138 * math.sin(TAU * j / 32), z) for j in range(32))
        cutter_faces.extend([tuple(start + j for j in range(31, -1, -1)),
                             tuple(start + 32 + j for j in range(32))])
        cutter_faces.extend((start + j, start + (j + 1) % 32,
                             start + 32 + (j + 1) % 32, start + 32 + j) for j in range(32))
        dial_objects.append(cylinder("Dark well below finger hole", (x, y, .071), .14, .006,
                                     black, 32, 0))
        dial_objects.append(torus("Cream finger hole rounded lip", (x, y, .125),
                                 .14, .016, cream))
        data = bpy.data.curves.new("Engraved rotary numeral", "FONT")
        data.body = str((i + 1) % 10)
        data.align_x, data.align_y = "CENTER", "CENTER"
        data.size, data.extrude = .16, .001
        obj = bpy.data.objects.new("Dial numeral " + data.body, data)
        bpy.context.collection.objects.link(obj)
        obj.location = (.977 * math.cos(a), .977 * math.sin(a), .072)
        assign(obj, black)
        dial_objects.append(obj)
    cutters = mesh("Hidden finger aperture cutting tool", cutter_verts, cutter_faces)
    cutters.hide_render = True
    cutters.hide_set(True)
    boolean = plate.modifiers.new("Ten genuine finger apertures", "BOOLEAN")
    boolean.operation, boolean.solver, boolean.object = "DIFFERENCE", "EXACT", cutters
    dial_objects.extend([
        torus("Dial outer nickel ring", (0, 0, .08), 1.065, .017, chrome),
        cylinder("Unbranded ivory center medallion", (0, 0, .133), .385, .032, cream, 80, .01),
        torus("Center nickel circular trim", (0, 0, .152), .368, .015, chrome),
        torus("Fine engraved center circle", (0, 0, .153), .294, .004, charcoal),
        cube("Curved dial finger stop", (.765, -.565, .15), (.18, .09, .11), chrome, .037,
             (0, 0, -.58)),
        cutters,
    ])
    for obj in dial_objects:
        _transform(obj, dial_center, dial_rotation)

    receiver_points = []
    receiver_radii = []
    for i in range(65):
        t = i / 64
        x = -1.59 + 3.2 * t
        z = 2.26 + .45 * math.sin(math.pi * t) ** .75 + .12 * t
        receiver_points.append((x, .79 + .08 * math.sin(math.pi * t), z))
        r = .22 + .075 * abs(2 * t - 1) ** 3
        receiver_radii.append((r, r * 1.22))
    _sweep("One continuous curved bakelite handset", receiver_points, receiver_radii, charcoal, 28)
    for side, x, z in ((-1, -1.61, 2.22), (1, 1.63, 2.35)):
        cup = _lathe("Receiver flared acoustic cup", [
            (.2, .18), (.29, .13), (.43, .025), (.475, -.09),
            (.45, -.18), (.33, -.215), (.03, -.22),
        ], charcoal, (x, .79, z))
        cup.rotation_euler[1] = side * .16
        torus("Receiver polished cup seam", (x, .79, z - .115), .461, .015, chrome)
        for j in range(12):
            a = TAU * j / 12
            sphere("Recessed receiver grille aperture",
                   (x + .27 * math.cos(a), .79 + .27 * math.sin(a), z - .216),
                   (.025, .025, .009), black, 12, 8)
    curve("Receiver cable strain relief", [
        (-1.9, .69, 2.28), (-2.13, .56, 1.97), (-2.2, .24, 1.44),
    ], .061, rubber)
    cord_path = [(-2.2, .24, 1.44), (-2.34, -.35, .64), (-2.36, -1.08, .15),
                 (-1.85, -1.89, .13), (-.65, -2.26, .13), (.72, -2.25, .13),
                 (1.7, -1.86, .13), (1.94, -1.25, .16), (1.64, -.87, .36)]
    coil = []
    for i in range(1451):
        t = i / 1450
        p = _catmull(cord_path, t)
        tangent = (_catmull(cord_path, min(.999999, t + .001))
                   - _catmull(cord_path, max(0, t - .001))).normalized()
        side = tangent.cross(Vector((0, 0, 1)))
        if side.length < .01:
            side = Vector((1, 0, 0))
        side.normalize()
        up = side.cross(tangent).normalized()
        angle = t * TAU * 45
        radius = .087 * min(1, t * 35 + .25, (1 - t) * 35 + .25)
        coil.append(tuple(p + radius * (side * math.cos(angle) + up * math.sin(angle))))
    curve("Prominent forty-five-turn telephone spiral cord", coil, .029, rubber, smooth=False)

    glass = _glass("Rain window optically light glass", "#bee0da", .09, .15)
    cube("Rainy city window pane", (0, 4.2, 4), (18, .022, 9), glass, .001)
    mullion = material("Dark cafe window mullions", "#253934", .35, .65)
    for x in (-5.8, 3.9):
        cube("Out of focus window mullion", (x, 4.16, 3.8), (.075, .17, 8), mullion, .013)
    _rain("Background rain", 4.13, (-7, 7), (.15, 7), 125, rng)
    _sky("Midnight mint city air", 18, 65, -2, 28,
         [(0, "#355b53"), (.35, "#294e50"), (1, "#233a45")], .7)
    city_dark = material("Defocused city architecture", "#1c3435", .83)
    for i in range(16):
        x, height = -15 + i * 2, rng.uniform(3, 10)
        cube("Distant blurred city building", (x, 11.5 + rng.uniform(0, 2), height / 2),
             (rng.uniform(1.1, 1.8), 1, height), city_dark, .03)
    bokeh_mats = [
        material("Distant bokeh " + str(i), c, .4, emission=c, strength=5, variation=0)
        for i, c in enumerate(("#e8b16f", "#91d9d2", "#df976a", "#c9e3bc"))
    ]
    for i in range(65):
        x, z = rng.uniform(-12, 12), rng.uniform(.3, 8.5)
        mat = bokeh_mats[i % len(bokeh_mats)]
        cube("Distant city luminous window", (x, rng.uniform(8, 11), z),
             (rng.uniform(.08, .3), .035, rng.uniform(.08, .3)), mat, .012)
    for x in (-4.9, 5.3):
        area("City reflected soft strip", (x, 2, 4), (0, -.5, .8), 280,
             "#9bddd0" if x < 0 else "#ffc393", 1.6, 5)
    area("Soft city air reveals distant facade depth", (0, 5, 9), (0, 12, 4),
         2200, "#a4c3bd", 11)
    area("Large pearl product key", (-3.5, -4.5, 7), (0, 0, .9), 560, "#d7f3df", 4)
    area("Warm window side rim", (4.5, 2.5, 4), (0, 0, 1), 650, "#ffd0a0", 3.2)
    area("Mint handset edge", (-4, 2, 3), (0, 0, 1.5), 420, "#94dfd5", 3)
    area("Front dial silk fill", (0, -4, 3), (0, 0, 1), 70, "#faf0d7", 2.5)
    _physical_scale(set(bpy.context.scene.objects) - existing, .1)
    cam = camera((.62, -.92, .535), (0, -.025, .073), lens=61, fstop=2.8)
    cam.data.clip_start = .005
    return {
        "concept": "The call still suspended: tactile mint rotary telephone, hovering curved "
                   "bakelite receiver and a restless coiled cord against rainy city bokeh.",
        "alt": "A sculpted mint-green vintage rotary telephone fills a low three-quarter "
               "view. Its dark handset floats just above the cradle, and a coiled cord "
               "loops across a reflective counter before rain-streaked amber city lights.",
        "title_position": "bottom", "title_color": "#EDF0DB", "exposure": .4,
    }


def _paper_material(name, color):
    mat = material(name, color, .73, transmission=.24, emission="#efbd69",
                   strength=1.25, bump=.012, noise_scale=54, variation=.23)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Subsurface Weight"].default_value = .24
    shader.inputs["Subsurface Radius"].default_value = (.8, .4, .12)
    shader.inputs["Sheen Weight"].default_value = .15
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    coord = nodes.new("ShaderNodeTexCoord")
    multiply = nodes.new("ShaderNodeVectorMath")
    multiply.operation = "MULTIPLY"
    multiply.inputs[1].default_value = (1, 1, 6)
    tex = next(n for n in nodes if n.bl_idname == "ShaderNodeTexNoise")
    links.new(coord.outputs["Object"], multiply.inputs[0])
    links.new(multiply.outputs[0], tex.inputs["Vector"])
    separate = nodes.new("ShaderNodeSeparateXYZ")
    glow = nodes.new("ShaderNodeValToRGB")
    glow.color_ramp.elements[0].position = 0
    glow.color_ramp.elements[0].color = rgba("#b9752c")
    glow.color_ramp.elements[1].position = 1
    glow.color_ramp.elements[1].color = rgba("#b78b49")
    glow.color_ramp.elements.new(.19).color = rgba("#ffc675")
    glow.color_ramp.elements.new(.58).color = rgba("#efd28b")
    links.new(coord.outputs["Generated"], separate.inputs[0])
    links.new(separate.outputs["Z"], glow.inputs["Fac"])
    links.new(glow.outputs["Color"], shader.inputs["Emission Color"])
    return mat


def _lantern(name, center, radius, height, paper, bamboo, thread):
    cx, cy, cz = center

    def profile(t):
        return radius * (.36 + .64 * math.sin(math.pi * t) ** .73)

    verts, faces = [], []
    rings, sides = 48, 128
    for i in range(rings + 1):
        t = i / rings
        for j in range(sides):
            a = TAU * j / sides
            r = profile(t) * (1 + .011 * math.cos(a * 32))
            verts.append((cx + r * math.cos(a), cy + r * math.sin(a), cz + height * (t - .5)))
    for i in range(rings):
        for j in range(sides):
            a, b = i * sides + j, i * sides + (j + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    obj = mesh(name + " translucent pleated paper shell", verts, faces, paper, smooth=True)
    solid = obj.modifiers.new("Thin handmade paper wall", "SOLIDIFY")
    solid.thickness = .004
    for j in range(24):
        a = TAU * j / 24
        curve(name + " vertical bamboo rib", [
            (cx + (profile(i / 24) + .007) * math.cos(a),
             cy + (profile(i / 24) + .007) * math.sin(a), cz + height * (i / 24 - .5))
            for i in range(25)
        ], .01 * radius, bamboo, smooth=False)
    for j in range(1, 16):
        t = j / 16
        _ring(name + " fine circumferential paper seam", (cx, cy, cz + height * (t - .5)),
              profile(t) + .008, profile(t) + .008, .0045 * radius, thread)
    for side in (-1, 1):
        z = cz + side * height / 2
        torus(name + " bamboo aperture ring", (cx, cy, z), radius * .365, .027 * radius, bamboo)
        torus(name + " aperture binding", (cx, cy, z + .037 * side), radius * .364, .009, thread)
    z = cz - height / 2 + .07
    for a in (0, math.pi / 2):
        rod(name + " interior cross brace", (cx - .34 * radius * math.cos(a),
                                            cy - .34 * radius * math.sin(a), z),
            (cx + .34 * radius * math.cos(a), cy + .34 * radius * math.sin(a), z), .012, bamboo)
    flame = material(name + " small sheltered flame", "#ffe7a7", .3,
                     emission="#ffd789", strength=4, variation=0)
    sphere(name + " tiny interior flame", (cx, cy, z + .12), (.045, .045, .15), flame, 16, 12)
    point(name + " real warm interior light", (cx, cy, cz - height * .2),
          125 * radius, "#ffc078", .36 * radius)
    point(name + " open bottom light spill", (cx, cy, z - .08),
          38 * radius, "#ffd29a", .17)
    curve(name + " short hanging tie", [(cx, cy, z - .09), (cx + .03, cy, z - .28),
                                       (cx + .05, cy, z - .39)], .017, bamboo)
    for i in range(9):
        dx = (i - 4) * .014
        curve(name + " delicate silk tassel", [
            (cx + dx, cy, z - .31), (cx + dx + .04, cy + .015, z - .51),
            (cx + dx + .09, cy + .055, z - .67),
        ], .0055, thread)


def _blossom_data():
    verts, faces, indices = [], [], []
    for petal in range(5):
        angle = TAU * petal / 5
        ca, sa = math.cos(angle), math.sin(angle)
        start = len(verts)
        for row in range(8):
            t = row / 7
            length = .025 + .185 * t
            width = .077 * math.sin(math.pi * t) ** .7 + .002
            for col in range(7):
                u = (col - 3) / 3
                x, y = length, width * u
                z = (.012 + .036 * t * t + .018 * u * u - .026 * math.sin(math.pi * t)
                     + .003 * math.sin(t * 17) * math.cos(u * 5))
                verts.append((x * ca - y * sa, x * sa + y * ca, z))
        for row in range(7):
            for col in range(6):
                a = start + row * 7 + col
                faces.append((a, a + 1, a + 8, a + 7))
                indices.append(petal % 2)
    start = len(verts)
    verts.append((0, 0, .023))
    for j in range(12):
        t = TAU * j / 12
        verts.append((.037 * math.cos(t), .037 * math.sin(t), .023))
    for j in range(12):
        faces.append((start, start + 1 + j, start + 1 + (j + 1) % 12))
        indices.append(2)
    for j in range(10):
        a = TAU * j / 10
        x, y = .05 * math.cos(a), .05 * math.sin(a)
        base = len(verts)
        verts.extend([(x - .004, y, .02), (x + .004, y, .02),
                      (x + .004, y, .067), (x - .004, y, .067),
                      (x - .01, y - .006, .064), (x + .01, y - .006, .064),
                      (x + .01, y + .006, .076), (x - .01, y + .006, .076)])
        faces.extend([(base, base + 1, base + 2, base + 3),
                      (base + 4, base + 5, base + 6, base + 7)])
        indices.extend([2, 2])
    return verts, faces, indices


def _flowering_branch(name, points, bark, petals, centers, rng, scale=1, flower_count=42):
    samples = [_catmull(points, i / 64) for i in range(65)]
    _sweep(name + " naturally tapering branch", samples,
           [.095 * scale * (1 - .87 * i / 64) ** .8 for i in range(65)], bark, 20)
    flowers = []
    for i in range(9):
        t = .15 + i * .093
        base = _catmull(points, t)
        direction = Vector((rng.uniform(-.7, .7), rng.uniform(-.28, .28), rng.uniform(.22, .8))) * scale
        end = base + direction
        curve(name + " fruitwood twig", [base, base + direction * .63 + Vector((0, .02, .08)), end],
              .019 * scale, bark)
        for j in range(max(2, flower_count // 9)):
            p = base.lerp(end, .35 + .65 * j / max(1, flower_count // 9 - 1))
            p += Vector((rng.uniform(-.12, .12), rng.uniform(-.08, .08), rng.uniform(-.04, .1))) * scale
            flowers.append(p)
    template_verts, template_faces, template_indices = _blossom_data()
    verts, faces, indices = [], [], []
    for p in flowers:
        rotation = Euler((rng.uniform(.8, 1.8), rng.uniform(-.6, .6), rng.uniform(0, TAU))).to_matrix()
        size = rng.uniform(.67, 1.24) * scale
        start = len(verts)
        verts.extend(tuple(p + rotation @ Vector(v) * size) for v in template_verts)
        faces.extend(tuple(start + k for k in face) for face in template_faces)
        indices.extend(template_indices)
    obj = mesh(name + " individually cupped five-petal blossoms", verts, faces, smooth=True)
    for mat in (*petals, centers):
        assign(obj, mat)
    for face, index in zip(obj.data.polygons, indices):
        face.material_index = index


def _she_likes_me_too():
    rng = random.Random(3303)
    world("#53566f", .22)
    paper = _paper_material("Honey ivory handmade lantern paper", "#c5a363")
    paper_far = _paper_material("Pale apricot handmade lantern paper", "#d4ac75")
    bamboo = material("Honey toned delicate bamboo skeleton", "#80623a", .73,
                      bump=.008, noise_scale=31, variation=.16)
    thread = material("Champagne silk lantern ties", "#dfae65", .46,
                      metallic=.08, variation=.12)
    bark = material("Deep plum cherry wood bark", "#2d2632", .87,
                    bump=.04, noise_scale=17, variation=.3)
    petal_ivory = material("Blossom pearl petal", "#e1c8bb", .61,
                           bump=.004, noise_scale=80, variation=.16)
    petal_apricot = material("Blossom pale apricot petal", "#bf928e", .64,
                             bump=.004, noise_scale=75, variation=.2)
    for mat in (petal_ivory, petal_apricot):
        mat.node_tree.nodes.get("Principled BSDF").inputs["Subsurface Weight"].default_value = .2
    center_mat = material("Fine saffron blossom stamens", "#caa569", .64, variation=.12)
    _sky("Deep violet and teal twilight sky", 44, 160, -15, 45,
         [(0, "#777489"), (.22, "#4f536f"), (.54, "#293f57"), (1, "#142b3d")], .62)
    _cloud_bank("Violet twilight cloudbank behind the rising lights", (-2, 17, 7.3),
                (12, 4.6, 1.9), "#8f819d", .052, 3.3)
    _cloud_bank("Low distant blue cloud veil", (-9, 23, 3.1),
                (11, 4.0, 1.25), "#6b8196", .06, 8.2)
    _cloud_bank("Upper deep lavender clouds", (9, 25, 11.2),
                (12, 5.2, 2.1), "#8b849e", .06, 13.8)
    _lantern("Near rising lantern", (-1.35, -.18, 4.15), 1.1, 3.2, paper, bamboo, thread)
    _lantern("Answering higher lantern", (1.59, 1.24, 6.14), .83, 2.48, paper_far, bamboo, thread)
    _flowering_branch("Lower left arching cherry bough", [
        (-5.7, -.6, -.2), (-4.1, -.55, 1.6), (-3.0, -.15, 2.9), (-2.7, .35, 4.4),
    ], bark, (petal_ivory, petal_apricot), center_mat, rng, 1.2, 65)
    _flowering_branch("Right blossom spray", [
        (5.3, 1.15, 1.2), (3.9, .8, 2.35), (3.1, .5, 3.4), (2.65, .75, 4.6),
    ], bark, (petal_ivory, petal_apricot), center_mat, rng, 1.03, 62)
    _flowering_branch("Upper right crown", [
        (5.1, 3.3, 8.3), (3.4, 3.4, 8.1), (1.9, 3.1, 8.7), (.55, 3.6, 9.2),
    ], bark, (petal_ivory, petal_apricot), center_mat, rng, .84, 50)
    _flowering_branch("Soft distant lower flowering orchard", [
        (-5, 6, .3), (-2.8, 6.7, 1.2), (0, 7, 1.8), (3.4, 6.7, 1.4),
    ], bark, (petal_apricot, petal_ivory), center_mat, rng, .86, 66)
    _flowering_branch("Near softly blurred framing blossoms", [
        (-4.7, -4.2, .2), (-3.6, -3.7, 1.4), (-3.3, -3.6, 2.2),
    ], bark, (petal_ivory, petal_apricot), center_mat, rng, 1.18, 30)
    for i in range(28):
        p = (rng.uniform(-3.8, 4.2), rng.uniform(-2, 4), rng.uniform(1.6, 8.4))
        size = rng.uniform(.04, .095)
        obj = sphere("One wind carried blossom petal", p, (size * .6, size, size * .13),
                     petal_ivory if i % 3 else petal_apricot, 16, 8)
        obj.rotation_euler = (rng.random() * 2, rng.random() * 2, rng.random() * TAU)
    haze("Fine cool twilight orchard air", (0, 7, 5), (18, 9, 13), .004,
         "#8593aa", noise_scale=.45)
    area("Broad low golden hour backlight", (-4.5, 7, 9), (0, 0, 3.8),
         1250, "#efc79b", 4)
    area("Restrained cool dusk blossom fill", (2, -6, 10), (0, 0, 4.2),
         170, "#9caecf", 8)
    area("Plum twilight edge on foreground branches", (-6, -.5, 4), (-1, 0, 4),
         90, "#8d9fca", 4)
    area("Last distant lavender light in clouds", (0, 15, 14), (0, 20, 7),
         2300, "#9d9dc5", 8)
    camera((4.4, -13.1, 7.0), (0, .65, 4.45), lens=56, fstop=1.8)
    return {
        "concept": "Two small yeses rising: handmade luminous paper lanterns take different "
                   "heights among intricate cherry blossoms, drifting petals and layered violet twilight clouds.",
        "alt": "Two ribbed honey-gold paper lanterns rise diagonally through layers of ivory "
               "and apricot blossom branches. Bamboo hoops, paper pleats and delicate tassels "
               "catch their internal golden light against deep violet and teal twilight clouds.",
        "title_position": "bottom", "title_color": "#FFF1DD", "exposure": .5,
    }


def _cup(name, loc, ceramic, coffee, metal, height=.43, radius=.24, handle_side=1):
    x, y, z = loc
    _lathe(name + " open ceramic vessel", [
        (.01, 0), (radius * .64, 0), (radius * .78, .035),
        (radius * .86, height * .25), (radius, height * .85),
        (radius, height - .014), (radius * .97, height + .005),
        (radius * .88, height + .007), (radius * .85, height - .024),
        (radius * .73, .07), (.02, .064),
    ], ceramic, loc, 80)
    cylinder(name + " visible dark coffee", (x, y, z + height - .052),
             radius * .86, .008, coffee, 64, 0)
    torus(name + " glazed ceramic lip", (x, y, z + height - .001), radius * .942,
          .013, ceramic)
    curve(name + " rounded ceramic loop handle", [
        (x + handle_side * radius * .86, y, z + height * .77),
        (x + handle_side * radius * 1.65, y, z + height * .82),
        (x + handle_side * radius * 1.79, y, z + height * .36),
        (x + handle_side * radius * .83, y, z + height * .23),
    ], .036, ceramic)
    _lathe(name + " matching saucer", [
        (.01, 0), (radius * .9, 0), (radius * 1.53, .023),
        (radius * 1.73, .067), (radius * 1.72, .085),
        (radius * 1.5, .065), (radius * .99, .029), (.02, .026),
    ], ceramic, (x, y, z - .02), 80)
    torus(name + " fine saucer highlight", (x, y, z + .052), radius * 1.59, .006, metal)


def _steam(name, center, rng):
    mat = bpy.data.materials.new(name + " translucent vapor")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    transparent = nodes.new("ShaderNodeBsdfTransparent")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = rgba("#eee1c9")
    emission.inputs["Strength"].default_value = .45
    mix = nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = .085
    links.new(transparent.outputs[0], mix.inputs[1])
    links.new(emission.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], output.inputs["Surface"])
    mat.surface_render_method = "DITHERED"
    for j in range(3):
        x, y, z = center
        points = [
            (x + math.sin(t * 5 + j) * .048 + .09 * t * t,
             y + math.cos(t * 4 + j) * .032, z + .55 * t)
            for t in [i / 12 for i in range(13)]
        ]
        curve(name + " faint curl %d" % j, points, rng.uniform(.008, .013), mat)


def _until_morning():
    rng = random.Random(4404)
    world("#526d7c", .18)
    teal = material("Deep teal booth leather", "#427778", .41, bump=.004,
                    noise_scale=115, variation=.12)
    teal_dark = material("Teal leather piping", "#234d52", .4,
                         bump=.002, noise_scale=90, variation=.1)
    cream = material("Warm ivory enamel wall", "#b6a083", .66,
                     bump=.008, noise_scale=43, variation=.085)
    chrome = material("Bright diner chrome", "#d2e1db", .18, metallic=.96, variation=.025)
    brass = material("Soft aged Art Deco brass", "#bb9860", .32, metallic=.8,
                     bump=.003, noise_scale=80, variation=.15)
    frame_mat = material("Bronze black window frames", "#2c4548", .34, .7, variation=.13)
    walnut = material("Oiled walnut floor slats", "#49372e", .49,
                      bump=.017, noise_scale=24, variation=.27)
    floor_dark = material("Dark floor joins", "#211f22", .7)
    laminate = material("Pearl fleck Formica table", "#beb6a0", .32,
                        bump=.002, noise_scale=140, variation=.09)
    ceramic_white = material("Porcelain cream espresso cup", "#f0e3c7", .2,
                             bump=.001, noise_scale=110, variation=.035)
    ceramic_rust = material("Dusk coral stoneware coffee cup", "#b9745b", .29,
                            bump=.002, noise_scale=135, variation=.09)
    coffee = material("Dark still coffee", "#26130b", .16, metallic=.15, variation=.08)
    ceiling = material("Shadowed teal diner ceiling", "#263e42", .91,
                       bump=.006, noise_scale=15, variation=.14)
    cube("Continuous diner floor beneath all framing", (0, -1.4, -.08),
         (40, 40, .16), floor_dark, .02)
    for i in range(80):
        x = -14.4 + i * .36
        offset = (i % 3) * .8
        for j in range(5):
            cube("Individual satin walnut floorboard", (x, -12 + j * 4.4 + offset, .008),
                 (.347, 4.36, .032), walnut, .006)
    cube("Continuous enclosed left back wall", (-8.3, 3.43, 6),
         (13.4, .24, 12), cream, .028)
    cube("Enclosing left return wall beyond the camera frame", (-14.9, -5.7, 3.3),
         (.25, 18.5, 6.6), cream, .02)
    cube("Continuous ceiling enclosing the whole diner", (-5.1, -5.7, 6.65),
         (20, 18.5, .25), ceiling, .024)
    cube("Back wall above soaring glazing", (1.7, 3.43, 8.1),
         (6.4, .24, 3.2), ceiling, .024)
    cube("Near overhead Art Deco crossbeam", (-5.0, -.25, 6.025),
         (19.5, .38, 1.2), frame_mat, .045)
    cube("Fine brass crossbeam lower reveal", (-5.0, -.47, 5.46),
         (19.4, .035, .028), brass, .005)
    cube("Right foreground interior wall", (4.75, -5.7, 3.3),
         (.24, 10.4, 6.6), cream, .025)
    cube("Window lower enamel spandrel", (1.6, 3.43, .98), (6.4, .2, 1.96), cream, .024)
    cube("Right corner window spandrel", (4.75, 1.5, .98), (.22, 3.9, 1.96), cream, .024)
    for z in (.22, 1.6, 1.76, 1.91):
        cube("Horizontal Deco brass wall band", (0, 3.285, z), (9.4, .03, .025), brass, .004)
        cube("Return wall brass band", (4.61, 1.5, z), (.03, 3.8, .025), brass, .004)
    for x in (-10.45, -10.31, -10.17, -7.55, -7.41, -7.27,
              -4.65, -4.51, -4.37, -1.78, -1.64, -1.5):
        cube("Vertical Art Deco fluting", (x, 3.283, 3.88), (.027, .032, 3.72), brass, .004)
    cube("Continuous dark walnut wainscot beneath the lamp wall", (-8.3, 3.27, .92),
         (13.35, .055, 1.72), walnut, .014)
    for x in (-12, -10.5, -9, -7.5, -6, -4.5, -3):
        cube("Inset vertical wainscot panel join", (x, 3.229, .92),
             (.018, .02, 1.6), brass, .002)
    cube("Long brass wainscot cap", (-8.3, 3.22, 1.805), (13.35, .065, .043), brass, .009)

    cube("Wraparound booth dark timber base", (-.45, 2.17, .42), (6.75, 1.48, .73),
         frame_mat, .11)
    cube("Return booth dark timber base", (2.66, .89, .42), (1.35, 2.82, .73),
         frame_mat, .11)
    cube("Long upholstered back", (-.48, 2.66, 1.57), (6.64, .5, 1.66), teal_dark, .19)
    cube("Wraparound upholstered return back", (2.72, 1.1, 1.57),
         (.5, 3.15, 1.66), teal_dark, .19)
    for i in range(25):
        x = -3.64 + i * .262
        cube("Backrest individual padded channel", (x, 2.36, 1.61),
             (.25, .18, 1.45), teal, .099)
    for i in range(11):
        y = -.25 + i * .265
        cube("Return individual padded channel", (2.42, y, 1.61),
             (.18, .25, 1.45), teal, .099)
    for i in range(5):
        x = -3.05 + i * 1.23
        cube("Long booth generous seat cushion", (x, 1.89, .87),
             (1.205, 1.05, .31), teal, .12)
        curve("Seat front hand sewn piping", [(x - .5, 1.35, .85),
                                             (x, 1.33, .85), (x + .5, 1.35, .85)],
              .013, teal_dark)
    for y in (.03, .99):
        cube("Return booth seat cushion", (2.13, y, .87), (1.0, .92, .31), teal, .12)
    rod("Long booth brass kick rail", (-3.73, 1.43, .3), (2.65, 1.43, .3), .026, brass)
    rod("Return brass kick rail", (1.56, -.38, .3), (1.56, 1.42, .3), .026, brass)

    table_center = (-.32, -.13, 1.48)
    table = cylinder("Small elliptical pearl cafe table", table_center, 1, .1,
                     laminate, 128, .028)
    table.scale = (1.72, 1.02, 1)
    _ring("Wide continuous table chrome rim", table_center, 1.73, 1.03, .047, chrome)
    _ring("Table rim lower engraved line", (-.32, -.13, 1.44), 1.71, 1.01, .009, frame_mat)
    cylinder("Single polished table pedestal", (-.32, -.13, .74), .09, 1.37, chrome, 48, .02)
    base = cylinder("Elliptical chrome table foot", (-.32, -.13, .085), .59, .12,
                    chrome, 64, .045)
    base.scale.y = .72
    for x in (-1.08, .44):
        rod("Table underside reinforcement", (x, -.75, 1.37), (x, .44, 1.37), .027, frame_mat)
    _cup("Ivory cup left after a long conversation", (-.97, -.44, 1.56), ceramic_white,
         coffee, brass, .37, .226, -1)
    _cup("Coral cup not quite matching", (.35, .1, 1.56), ceramic_rust,
         coffee, brass, .45, .245, 1)
    _steam("Warm ivory cup steam", (-.97, -.44, 1.92), rng)
    _steam("Warm coral cup steam", (.35, .1, 2.0), rng)
    stain = material("Faint coffee ring on pearl tabletop", "#958365", .63, variation=.26)
    curve("Interrupted coffee cup ring", [
        (-.03 + .265 * math.cos(t), -.44 + .21 * math.sin(t), 1.535)
        for t in [TAU * i / 68 for i in range(61)]
    ], .009, stain, smooth=False)
    curve("Silver teaspoon handle", [(.74, -.62, 1.549), (.9, -.41, 1.555),
                                     (1.0, -.23, 1.565)], .018, chrome)
    sphere("Silver teaspoon bowl", (1.035, -.17, 1.57), (.058, .091, .011), chrome, 24, 12)
    linen = material("Small folded oatmeal linen", "#d8c3a3", .91,
                     bump=.008, noise_scale=100, variation=.14)
    cube("Folded linen beside empty place", (-.1, .49, 1.548), (.72, .36, .022),
         linen, .008, (0, 0, -.13))
    cube("Folded linen upper fold", (-.105, .515, 1.567), (.67, .25, .018),
         linen, .008, (0, 0, -.13))

    lamp_glass = material("Ribbed warm opal wall lamp", "#d5ac6d", .39,
                          emission="#ffb968", strength=2.1, variation=.06)
    cube("Brass wall lamp mounting plate", (-2.9, 3.20, 3.8), (.34, .11, 1.23), brass, .14)
    curve("Wall lamp curved swan neck", [(-2.9, 3.12, 3.47), (-2.9, 2.72, 3.5),
                                        (-2.9, 2.7, 3.78)], .045, brass)
    _lathe("Opal Art Deco sconce diffuser", [(.12, -.52), (.24, -.42), (.255, -.32),
                                           (.255, .35), (.22, .46), (.13, .52)],
           lamp_glass, (-2.9, 2.73, 4.02), 64)
    for i in range(12):
        a = TAU * i / 12
        rod("Thin brass lamp rib", (-2.9 + .26 * math.cos(a), 2.73 + .26 * math.sin(a), 3.69),
            (-2.9 + .26 * math.cos(a), 2.73 + .26 * math.sin(a), 4.37), .01, brass)
    for z in (3.62, 4.43):
        cylinder("Sconce turned brass end cap", (-2.9, 2.73, z), .21, .065, brass, 48, .019)
    point("Real warm sconce light pool", (-2.9, 2.35, 3.96), 95, "#ffc077", .3)
    area("Lamp pool spread onto booth", (-2.85, 2.05, 3.55), (-2.2, 1.8, .9),
         110, "#ffd092", 1.3)

    window = _glass("Diner clear rain glazed window", "#c4d6dc", .018, .05)
    cube("Soaring back corner glass", (1.68, 3.37, 4.25), (6.09, .028, 4.42), window, .004)
    cube("Soaring return corner glass", (4.73, 1.43, 4.25), (.028, 3.88, 4.42), window, .004)
    for x in (-1.39, .64, 2.69, 4.74):
        cube("Architectural slim back window mullion", (x, 3.30, 4.25),
             (.078, .17, 4.64), frame_mat, .016)
        cube("Window mullion brass highlight", (x - .024, 3.208, 4.25),
             (.013, .014, 4.6), brass, .003)
    for y in (-.5, 1.4):
        cube("Return window vertical mullion", (4.68, y, 4.25), (.17, .078, 4.64), frame_mat, .016)
    for z in (1.99, 4.77, 6.5):
        cube("Back window long transom", (1.67, 3.30, z), (6.22, .17, .081), frame_mat, .016)
        cube("Return window long transom", (4.68, 1.44, z), (.17, 3.98, .081), frame_mat, .016)
    cube("Broad warm stone window ledge", (1.7, 3.23, 1.97), (6.32, .47, .105), laminate, .026)
    _rain("Dawn window rain", 3.265, (-1.22, 4.6), (2.13, 6.28), 104, rng, scale=.42)

    _sky("Coral lavender dawn behind the diner", 26, 95, -5, 30,
         [(0, "#b9968c"), (.21, "#a692a5"), (.53, "#687c99"), (1, "#35566f")], .58)
    for row, (y, color) in enumerate(((13, "#7a7387"), (18, "#a18c9b"))):
        city = material("Dawn skyline layer %d" % row, color, .9, variation=.1)
        for i in range(18):
            x, height = -16 + i * 1.8, rng.uniform(2.0, 7)
            width = rng.uniform(1.0, 1.6)
            cube("Quiet dawn city facade", (x, y + rng.random(), height / 2),
                 (width, 1, height), city, .025)
            if i % 4 == 0:
                cube("Distant stepped roof", (x, y, height + .23), (width * .65, .82, .46),
                     city, .014)
    distant_glow = material("Few last awake city windows", "#f2c39c", .5,
                            emission="#ffd1a0", strength=1.3, variation=0)
    for i in range(34):
        cube("Small amber dawn office window", (rng.uniform(-12, 14), 12.42, rng.uniform(1.7, 5.5)),
             (.11, .02, .19), distant_glow, .003)
    area("Lavender dawn through back glass", (1.1, 6.2, 6.2), (-.5, .0, 1.3),
         550, "#86bcc4", 5.5)
    area("Coral first light through side glass", (7.1, 2, 5.1), (.2, .4, 1.4),
         350, "#e8b6ab", 4.2)
    area("Soft warm interior camera fill", (-1.8, -4.2, 5), (0, 1, 1.3),
         95, "#d0c6b5", 4)
    area("Window chrome strip reflection", (3.8, 4.8, 3.8), (-.5, -.3, 1.4),
         130, "#b8d5dd", 1.0, 4)
    area("Restrained warm tabletop bounce from the practical", (-2.3, .5, 3.2),
         (-.2, -.1, 1.55), 48, "#f5cc94", 1.6)
    camera((4.2, -9.5, 3.2), (-.4, .9, 2.1), lens=48, fstop=5.6)
    return {
        "concept": "A conversation outlasting the night: an empty wraparound teal Art Deco "
                   "diner booth, mismatched warm coffee cups and a rain-glazed coral dawn.",
        "alt": "An empty teal leather corner booth embraces a chrome-rimmed cafe table with "
               "two different ceramic coffee cups, faint steam and a coffee ring. A brass "
               "opal lamp glows beside soaring windows overlooking a lavender-coral dawn.",
        "title_position": "bottom", "title_color": "#F7E8D2", "exposure": .55,
    }


def build(track_id):
    """Build one authored scene; rendering and cover typography belong to the caller."""
    builders = {1: _someone, 2: _little_too_often, 3: _she_likes_me_too, 4: _until_morning}
    try:
        builder = builders[track_id]
    except (KeyError, TypeError):
        raise ValueError("The Signal contains tracks 1, 2, 3 and 4") from None
    return builder()
