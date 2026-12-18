"""The Self-Check: three original, uninhabited cinematic environments.

All geometry and material textures are authored here; the entry point owns
rendering, compositing, typography, and output files.
"""

import math
import random

import bpy
from mathutils import Vector, noise

from artlib import (
    area, camera, cube, curve, cylinder, haze, material, mesh, point, rgba,
    rod, sphere, spot, torus, world,
)


TAU = math.tau


def _bevel(obj, width=.025, segments=2):
    modifier = obj.modifiers.new("Small physical edge catches", "BEVEL")
    modifier.width = width
    modifier.segments = segments
    obj.modifiers.new("Weighted surface normals", "WEIGHTED_NORMAL")
    return obj


def _surface(name, dark, light, roughness=.5, metallic=0, scale=3,
             stretch=(1, 1, 1), relief=.06):
    mat = material(name, dark, roughness, metallic, variation=0)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    coordinates = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeVectorMath")
    mapping.operation = "MULTIPLY"
    mapping.inputs[1].default_value = stretch
    links.new(coordinates.outputs["Object"], mapping.inputs[0])
    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = scale
    grain.inputs["Detail"].default_value = 5
    grain.inputs["Roughness"].default_value = .73
    links.new(mapping.outputs["Vector"], grain.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = .22
    ramp.color_ramp.elements[0].color = rgba(dark)
    ramp.color_ramp.elements[1].position = .8
    ramp.color_ramp.elements[1].color = rgba(light)
    links.new(grain.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    pores = nodes.new("ShaderNodeTexNoise")
    pores.inputs["Scale"].default_value = scale * 19
    pores.inputs["Detail"].default_value = 2
    links.new(mapping.outputs["Vector"], pores.inputs["Vector"])
    fine = nodes.new("ShaderNodeBump")
    fine.inputs["Strength"].default_value = .28
    fine.inputs["Distance"].default_value = relief * .16
    links.new(pores.outputs["Fac"], fine.inputs["Height"])
    coarse = nodes.new("ShaderNodeBump")
    coarse.inputs["Strength"].default_value = .32
    coarse.inputs["Distance"].default_value = relief
    links.new(grain.outputs["Fac"], coarse.inputs["Height"])
    links.new(fine.outputs["Normal"], coarse.inputs["Normal"])
    links.new(coarse.outputs["Normal"], shader.inputs["Normal"])
    return mat


def _weather_stone(mat):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    base = shader.inputs["Base Color"].links[0].from_socket
    geometry = nodes.new("ShaderNodeNewGeometry")
    height = nodes.new("ShaderNodeSeparateXYZ")
    links.new(geometry.outputs["Position"], height.inputs[0])
    waterline = nodes.new("ShaderNodeMapRange")
    waterline.inputs["From Min"].default_value = .03
    waterline.inputs["From Max"].default_value = .75
    waterline.inputs["To Min"].default_value = .38
    waterline.inputs["To Max"].default_value = 1
    links.new(height.outputs["Z"], waterline.inputs["Value"])
    block = nodes.new("ShaderNodeObjectInfo")
    variation = nodes.new("ShaderNodeMapRange")
    variation.inputs["To Min"].default_value = .62
    variation.inputs["To Max"].default_value = 1.05
    links.new(block.outputs["Random"], variation.inputs["Value"])
    multiply = nodes.new("ShaderNodeMath")
    multiply.operation = "MULTIPLY"
    links.new(waterline.outputs["Result"], multiply.inputs[0])
    links.new(variation.outputs["Result"], multiply.inputs[1])
    stain = nodes.new("ShaderNodeMixRGB")
    stain.blend_type = "MULTIPLY"
    stain.inputs[0].default_value = 1
    links.new(base, stain.inputs[1])
    links.new(multiply.outputs[0], stain.inputs[2])
    links.new(stain.outputs[0], shader.inputs["Base Color"])
    shader.inputs["Specular IOR Level"].default_value = .28
    return mat


def _soft_area(name, location, target, power, color, size, specular=0):
    light = area(name, location, target, power=power, color=color, size=size)
    light.data.shape = "DISK"
    light.data.specular_factor = specular
    return light


def _sun(name, location, target, power, color, angle=.025):
    data = bpy.data.lights.new(name, "SUN")
    data.energy = power
    data.color = rgba(color)[:3]
    data.angle = angle
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (
        Vector(target) - Vector(location)
    ).to_track_quat("-Z", "Y").to_euler()
    return obj


def _cloud_world(dark, middle, silver, strength=.45, stretched=3.8):
    world(middle, strength)
    nodes = bpy.context.scene.world.node_tree.nodes
    links = bpy.context.scene.world.node_tree.links
    coordinates = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeVectorMath")
    mapping.operation = "MULTIPLY"
    mapping.inputs[1].default_value = (1.2, 1.1, stretched)
    links.new(coordinates.outputs["Normal"], mapping.inputs[0])
    clouds = nodes.new("ShaderNodeTexNoise")
    clouds.inputs["Scale"].default_value = 2.2
    clouds.inputs["Detail"].default_value = 3
    clouds.inputs["Roughness"].default_value = .55
    clouds.inputs["Distortion"].default_value = .24
    links.new(mapping.outputs["Vector"], clouds.inputs["Vector"])
    wisps = nodes.new("ShaderNodeTexNoise")
    wisps.inputs["Scale"].default_value = 7.5
    wisps.inputs["Detail"].default_value = 2
    wisps.inputs["Roughness"].default_value = .5
    links.new(mapping.outputs["Vector"], wisps.inputs["Vector"])
    layers = nodes.new("ShaderNodeMixRGB")
    layers.inputs[0].default_value = .16
    links.new(clouds.outputs["Fac"], layers.inputs[1])
    links.new(wisps.outputs["Fac"], layers.inputs[2])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = .2
    ramp.color_ramp.elements[0].color = rgba(dark)
    ramp.color_ramp.elements[1].position = .8
    ramp.color_ramp.elements[1].color = rgba(silver)
    ramp.color_ramp.elements.new(.52).color = rgba(middle)
    links.new(layers.outputs[0], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], nodes.get("Background").inputs["Color"])


def _water(name, color, x_extent, y_min, y_max, z=0, amplitude=.025,
           ripple_center=None, roughness=.19, nx=128, ny=168, focus_grid=False,
           dark_foreground=False):
    mat = _surface(
        name + " optical surface", color, color, roughness, metallic=.42,
        scale=2.6, stretch=(1, 3.8, 1), relief=.009,
    )
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["IOR"].default_value = 1.333
    shader.inputs["Coat Weight"].default_value = .18
    shader.inputs["Coat Roughness"].default_value = .17
    if dark_foreground:
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        base = shader.inputs["Base Color"].links[0].from_socket
        coordinates = nodes.new("ShaderNodeNewGeometry")
        position = nodes.new("ShaderNodeSeparateXYZ")
        links.new(coordinates.outputs["Position"], position.inputs[0])
        depth = nodes.new("ShaderNodeMapRange")
        depth.interpolation_type = "SMOOTHSTEP"
        depth.inputs["From Min"].default_value = -5.5
        depth.inputs["From Max"].default_value = 4
        depth.inputs["To Min"].default_value = .3
        depth.inputs["To Max"].default_value = 1
        links.new(position.outputs["Y"], depth.inputs["Value"])
        mix = nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1
        links.new(base, mix.inputs[1])
        links.new(depth.outputs["Result"], mix.inputs[2])
        links.new(mix.outputs[0], shader.inputs["Base Color"])
    verts, faces = [], []
    for iy in range(ny + 1):
        if (ripple_center is not None or focus_grid) and y_min < 0 < y_max:
            t = (iy / ny - .3) / (.3 if iy / ny < .3 else .7)
            y = (-y_min if t < 0 else y_max) * t * abs(t)
        else:
            y = y_min + (y_max - y_min) * iy / ny
        for ix in range(nx + 1):
            t = -1 + 2 * ix / nx
            x = x_extent * (t ** 3 if ripple_center is not None or focus_grid else t)
            height = amplitude * (
                .54 * math.sin(x * .53 + y * .92)
                + .29 * math.sin(x * 1.73 - y * 1.17)
                + .17 * math.sin(x * 3.9 + y * 2.31)
            )
            if ripple_center is not None:
                distance = math.hypot(x - ripple_center[0],
                                      (y - ripple_center[1]) * 1.12)
                height += .006 * math.sin(distance * 9.5) * math.exp(-distance * .32)
            verts.append((x, y, z + height))
            if ix < nx and iy < ny:
                a = iy * (nx + 1) + ix
                faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    return mesh(name, verts, faces, mat, smooth=True)


def _annular(name, radius, width, start, end, bottom, height, mat,
             bevel=.025):
    count = max(3, int((end - start) * radius / .15))
    vertices, faces = [], []
    for index in range(count + 1):
        theta = start + (end - start) * index / count
        inner, outer = radius - width / 2, radius + width / 2
        c, s = math.cos(theta), math.sin(theta)
        vertices.extend([
            (inner * c, inner * s, bottom),
            (outer * c, outer * s, bottom),
            (outer * c, outer * s, bottom + height),
            (inner * c, inner * s, bottom + height),
        ])
        if index < count:
            a, b = 4 * index, 4 * (index + 1)
            faces.extend([
                (a, a + 3, b + 3, b),
                (a + 1, b + 1, b + 2, a + 2),
                (a + 3, a + 2, b + 2, b + 3),
                (a, b, b + 1, a + 1),
            ])
    faces.extend([(0, 1, 2, 3),
                  (4 * count, 4 * count + 3, 4 * count + 2, 4 * count + 1)])
    obj = mesh(name, vertices, faces, mat)
    return _bevel(obj, bevel) if bevel else obj


def _boxes(name, entries, materials, bevel=0):
    vertices, faces, face_materials = [], [], []
    topology = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    for location, size, rotation, material_index in entries:
        c, s = math.cos(rotation), math.sin(rotation)
        offset = len(vertices)
        for x, y, z in [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
                        (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]:
            x, y, z = x * size[0] / 2, y * size[1] / 2, z * size[2] / 2
            vertices.append((location[0] + c * x - s * y,
                             location[1] + s * x + c * y, location[2] + z))
        faces.extend(tuple(offset + index for index in face) for face in topology)
        face_materials.extend([material_index] * 6)
    obj = mesh(name, vertices, faces)
    for mat in materials:
        obj.data.materials.append(mat)
    for polygon, index in zip(obj.data.polygons, face_materials):
        polygon.material_index = index
    return _bevel(obj, bevel) if bevel else obj


def _stones(name, positions, materials, seed):
    rng = random.Random(seed)
    vertices, faces, assignments = [], [], []
    phi = (1 + math.sqrt(5)) / 2
    shape = [(-1, phi, 0), (1, phi, 0), (-1, -phi, 0), (1, -phi, 0),
             (0, -1, phi), (0, 1, phi), (0, -1, -phi), (0, 1, -phi),
             (phi, 0, -1), (phi, 0, 1), (-phi, 0, -1), (-phi, 0, 1)]
    topology = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
                (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
                (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
                (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for (x, y, z), size in positions:
        offset = len(vertices)
        angle = rng.random() * TAU
        c, s = math.cos(angle), math.sin(angle)
        axis_x, axis_y, axis_z = (rng.uniform(.65, 1.2), rng.uniform(.65, 1.1),
                                 rng.uniform(.38, .72))
        for px, py, pz in shape:
            px *= size * axis_x * rng.uniform(.44, .59)
            py *= size * axis_y * rng.uniform(.44, .59)
            pz *= size * axis_z * rng.uniform(.44, .59)
            vertices.append((x + c * px - s * py, y + s * px + c * py,
                             z + pz))
        faces.extend(tuple(offset + index for index in face) for face in topology)
        assignments.extend([rng.randrange(len(materials))] * len(topology))
    obj = mesh(name, vertices, faces, smooth=True)
    for mat in materials:
        obj.data.materials.append(mat)
    for polygon, index in zip(obj.data.polygons, assignments):
        polygon.material_index = index
    return obj


def _coastal_rock(name, location, scale, mat, seed):
    obj = sphere(name, location, scale, mat, segments=48, rings=32)
    origin = Vector((seed * .19, seed * .073, .8))
    for vertex in obj.data.vertices:
        p = vertex.co.copy()
        erosion = noise.fractal(p * 2.4 + origin, 1, 2, 4)
        vertex.co *= .95 + .18 * erosion
        vertex.co.x += .045 * math.sin(p.z * 8 + seed)
        vertex.co.z += .035 * noise.noise(p * 6 + origin)
    return obj


def _ridge(name, profile, y, depth, mat, seed, bottom=-3):
    smoothed = []
    weights = (.10, .22, .36, .22, .10)
    for index, (x, _) in enumerate(profile):
        height = sum(weight * profile[max(0, min(len(profile) - 1, index + offset))][1]
                     for offset, weight in zip(range(-2, 3), weights))
        smoothed.append((x, height))
    samples = []
    for index in range(len(smoothed) - 1):
        h0 = smoothed[max(0, index - 1)][1]
        x1, h1 = smoothed[index]
        x2, h2 = smoothed[index + 1]
        h3 = smoothed[min(len(smoothed) - 1, index + 2)][1]
        for step in range(6):
            t = step / 6
            h = .5 * ((2 * h1) + (-h0 + h2) * t
                      + (2 * h0 - 5 * h1 + 4 * h2 - h3) * t * t
                      + (-h0 + 3 * h1 - 3 * h2 + h3) * t ** 3)
            samples.append((x1 + (x2 - x1) * t, h))
    samples.append(smoothed[-1])
    vertices, faces = [], []
    rows = 25
    origin = Vector((seed * .13, seed * .061, 1.9))
    for index, (x, height) in enumerate(samples):
        for row in range(rows):
            angle = math.pi * row / (rows - 1)
            across = math.sin(angle)
            py = y + depth * (1 - math.cos(angle))
            pz = bottom + (height - bottom) * across ** .78
            erosion = noise.noise_vector(Vector((x * .24, py * .31, pz * .4)) + origin)
            vertices.append((x + erosion.x * .19 * across,
                             py + erosion.y * .45 * across,
                             pz + erosion.z * .36 * across))
            if index < len(samples) - 1 and row < rows - 1:
                a = index * rows + row
                faces.append((a, a + rows, a + rows + 1, a + 1))
    for index in range(len(samples) - 1):
        a, b = index * rows, (index + 1) * rows
        faces.append((a, a + rows - 1, b + rows - 1, b))
    faces.append(tuple(range(rows)))
    faces.append(tuple(reversed(range((len(samples) - 1) * rows, len(vertices)))))
    return mesh(name, vertices, faces, mat, smooth=True)


def _book():
    leather = _surface("Warmed ochre book cloth", "#755224", "#c99f54",
                       .46, scale=8, relief=.017)
    gold = material("Dull gilt, not a light emitter", "#dfb86c", .27, .65,
                    bump=.009, noise_scale=45, variation=.1)
    pages = _surface("Closed ivory page block", "#a08c62", "#e5d7ae",
                     .68, scale=14, stretch=(1, 1, 28), relief=.008)
    origin = Vector((0, 0, .36))
    angle = -.38

    def transform(p):
        x, y, z = p
        return origin + Vector((math.cos(angle) * x - math.sin(angle) * y,
                                math.sin(angle) * x + math.cos(angle) * y, z))

    for name, z in [("Closed book lower cover", 0), ("Closed book upper cover", .18)]:
        cube(name, transform((0, 0, z)), (.91, 1.2, .055), leather,
             bevel=.022, rotation=(0, 0, angle))
    cube("Unopened pages", transform((.015, 0, .09)), (.85, 1.13, .145),
         pages, bevel=.012, rotation=(0, 0, angle))
    cube("Rounded cloth spine", transform((-.44, 0, .09)), (.075, 1.19, .19),
         leather, bevel=.03, rotation=(0, 0, angle))
    outline = [(-.35, -.49, .211), (.35, -.49, .211),
               (.35, .49, .211), (-.35, .49, .211)]
    curve("Pressed gilt cover rule", [transform(p) for p in outline], .008,
          gold, cyclic=True, smooth=False)
    for side in (-1, 1):
        for end in (-1, 1):
            corner = (side * .38, end * .53, .211)
            curve("Fine gilt cover corner",
                  [transform((corner[0] - side * .12, corner[1], corner[2])),
                   transform(corner),
                   transform((corner[0], corner[1] - end * .12, corner[2]))],
                  .006, gold, smooth=False)
    for y in (-.43, -.24, .24, .43):
        cube("Raised spine band", transform((-.464, y, .09)), (.018, .026, .17),
             gold, bevel=.006, rotation=(0, 0, angle))
    # A blank closed cover: neither borrowed text nor another typographic layer.
    curve("Small blind-stamped central lozenge",
          [transform(p) for p in [(0, -.12, .211), (.085, 0, .211),
                                   (0, .12, .211), (-.085, 0, .211)]],
          .006, gold, cyclic=True, smooth=False)


def _questions():
    rng = random.Random(80831)
    world("#71899e", .32)
    stone = _weather_stone(_surface(
        "Weathered blue marble, dominant 769BBD", "#253c52", "#7395b4",
        .76, scale=1.35, stretch=(1, 1, 3.3), relief=.14,
    ))
    cap = _weather_stone(_surface(
        "Damp blue stone coping with mineral staining", "#385570", "#829caf",
        .62, scale=3.3, relief=.052,
    ))
    edge_stone = _surface("Lake-edge slate", "#162633", "#3c4e60",
                          .71, scale=2.1, stretch=(1, 1, 3), relief=.09)
    floor = _surface("Submerged marble foundation", "#152636", "#344c65",
                     .44, scale=4, relief=.025)
    cylinder("Entire drowned labyrinth foundation", (0, 0, -.115), 9.95, .24,
             floor, vertices=160, bevel=.06)
    _water("Unbroken mirror lake around and inside the maze", "#182d40",
           60, -60, 60, z=.025, amplitude=.004, roughness=.19)

    # Each ring opens in different directions. Narrow block joints are not exits.
    exits = [
        [(.05, .53), (3.55, .48)],
        [(1.35, .35), (4.75, .30), (5.8, .28)],
        [(.55, .25), (2.85, .27)],
        [(1.90, .22), (3.95, .23), (5.30, .22)],
        [(.18, .18), (2.42, .21), (4.61, .19)],
        [(1.18, .17), (3.20, .17), (5.80, .18)],
        [(.52, .16), (2.09, .17), (4.29, .16)],
        [(1.51, .15), (3.45, .16), (5.19, .15)],
    ]
    for ring, gaps in enumerate(exits):
        radius = 2.02 + ring * 1.04
        wall_height = 1.12 + ring * .078
        width = .43 + ring * .012
        intervals = []
        sorted_gaps = sorted(gaps)
        for index, (angle, half_width) in enumerate(sorted_gaps):
            next_angle, next_width = sorted_gaps[(index + 1) % len(sorted_gaps)]
            if index == len(sorted_gaps) - 1:
                next_angle += TAU
            intervals.append((angle + half_width, next_angle - next_width))
        for arc, (start, end) in enumerate(intervals):
            blocks = max(2, round((end - start) * radius / .84))
            for block in range(blocks):
                a = start + (end - start) * block / blocks + .012 / radius
                b = start + (end - start) * (block + 1) / blocks - .012 / radius
                _annular(f"Maze ring {ring + 1} weathered wall block {arc}-{block}",
                         radius, width, a, b, -.045, wall_height,
                         stone, bevel=.017 + rng.random() * .014)
                _annular(f"Ring {ring + 1} individually dressed coping {arc}-{block}",
                         radius, width + .035, a, b, wall_height - .07,
                         .105 + rng.uniform(-.012, .012),
                         cap, bevel=.018)
            for level in (.38, .77):
                if level >= wall_height - .18:
                    continue
                _annular(f"Recessed blue masonry course {ring}-{arc}-{level}",
                         radius, width + .004, start + .006, end - .006, level,
                         .012, floor, bevel=0)
        for gap_index, (angle, half_width) in enumerate(gaps):
            # Worn sill slabs make the passage widths physically legible.
            p = (radius * math.cos(angle), radius * math.sin(angle), .049)
            cube(f"Flooded passage threshold {ring}-{gap_index}", p,
                 (width + .20, min(2 * half_width * radius - .1, 1.35), .045),
                 cap, bevel=.018, rotation=(0, 0, angle))
        if ring not in (0, 7):
            angle = (1.1 + ring * 2.32) % TAU
            a, b = radius + width / 2, radius + 1.04 - width / 2
            middle = (a + b) / 2
            cube(f"Radial blind return wall {ring}",
                 (middle * math.cos(angle), middle * math.sin(angle), .5),
                 (b - a + .04, .37, 1.05), stone, bevel=.033,
                 rotation=(0, 0, angle))
    cylinder("Small circular island for the only book", (0, 0, .13), 1.17, .26,
             cap, vertices=96, bevel=.04)
    cylinder("Stepped inset on book island", (0, 0, .275), .89, .045,
             floor, vertices=96, bevel=.018)
    _book()
    for index in range(31):
        angle = rng.uniform(0, TAU)
        radius = rng.uniform(13.3, 21.0)
        scale = (rng.uniform(1.0, 2.6), rng.uniform(.7, 2.1), rng.uniform(.3, 1.25))
        _coastal_rock("Broken glacial shore outside the structure",
                      (radius * math.cos(angle), radius * math.sin(angle), -.22),
                      scale, edge_stone, seed=8030 + index)
    _ridge("Distant broken blue quarry shore beyond the flooded rings",
           [(-28 + i * 1.6, 1.8 + .8 * math.sin(i * .7) + rng.random() * 2.1)
            for i in range(36)], 18, 5.5, edge_stone, 8087, bottom=-.8)
    haze("Low cold morning suspended over the blue maze", (0, 0, 3),
         (47, 47, 9), density=.006, color="#8aadc7", noise_scale=.19)
    haze("Distant lake vapor, never an opaque blue wash", (0, 9, .75),
         (48, 24, 1.4), density=.008, color="#9ebbd0", noise_scale=.32)
    _sun("Long diagonal cold morning shadows", (-16, -7, 7.5), (0, 0, 0),
         1.15, "#bbcfe0", angle=.022)
    _soft_area("Restrained sky fill inside the blue corridors", (1, -4, 15),
               (0, 0, 0), 1700, "#92adca", 15)
    _soft_area("Low raking silver side light across the worn stone",
               (-13, 5, 9), (0, 0, .3), 4800, "#b5cad9", 5, specular=.18)
    spot("One small warm answer through the morning mist", (.15, 1.4, 10),
         (0, 0, .3), power=1350, color="#f1bc68", angle=.235, blend=.62)
    point("Soft light returning from the closed golden book", (0, .2, .9),
          power=26, color="#e5ad57", radius=.3)
    camera((12, -16, 24), (0, 0, -.12), lens=39, shift_y=-.035)
    return {
        "concept": "A drowned blue-marble labyrinth; every ring asks again, "
                   "while one unopened golden book waits at its center.",
        "alt": "Steep aerial view of a monumental weathered blue-stone circular maze "
               "in mirror water, with differently broken concentric walls, long "
               "diagonal shadows, cold lake fog and one warmly lit closed book.",
        "title_position": "bottom",
        "title_color": "#EDF3F7",
        "exposure": .15,
        "render_concerns": [
            "Revised after viewing the chalk-white preview: raking key, reduced "
            "fill and individually stained blue wall blocks need a fresh image check.",
            "Check that the gold pool remains small rather than bleaching the central book.",
            "Eight separately interrupted rings should read at thumbnail size; "
            "near-water reflections must not erase the blue stone.",
        ],
    }


def _track_x(y, branch):
    if branch == 0:
        return .12 * math.sin(max(y, 0) * .032)
    start, run, reach = (5.0, 67.0, -22.0) if branch < 0 else (13.0, 76.0, 24.0)
    t = max(0, (y - start) / run)
    return reach * (t * t * (3 - 2 * t) if t <= 1 else 1 + (t - 1) * .34)


def _track_point(y, branch, offset=0, z=0):
    x = _track_x(y, branch)
    derivative = (_track_x(y + .04, branch) - _track_x(y - .04, branch)) / .08
    normal = Vector((1, -derivative, 0)).normalized()
    return Vector((x, y, z)) + normal * offset


def _rail(name, branch, side, start, end, oxidized, polished):
    # A real rail cross-section: foot, narrow web, shoulders, and polished head.
    profile = [
        (-.073, 0), (.073, 0), (.073, .032), (.022, .05),
        (.022, .12), (.046, .139), (.046, .178), (.03, .185),
        (-.03, .185), (-.046, .178), (-.046, .139), (-.022, .12),
        (-.022, .05), (-.073, .032),
    ]
    vertices, faces, assignments = [], [], []
    steps = math.ceil((end - start) / .6)
    for step in range(steps + 1):
        y = start + (end - start) * step / steps
        p = _track_point(y, branch, side * .755, .135)
        normal = (_track_point(y, branch, 1) - _track_point(y, branch)).normalized()
        for across, height in profile:
            vertices.append(tuple(p + normal * across + Vector((0, 0, height))))
        if step < steps:
            for edge in range(len(profile)):
                a = step * len(profile) + edge
                b = step * len(profile) + (edge + 1) % len(profile)
                faces.append((a, a + len(profile), b + len(profile), b))
                assignments.append(1 if edge in (5, 6, 7, 8, 9) else 0)
    faces.append(tuple(range(len(profile))))
    faces.append(tuple(steps * len(profile) + i for i in reversed(range(len(profile)))))
    assignments.extend([0, 0])
    obj = mesh(name, vertices, faces)
    obj.data.materials.append(oxidized)
    obj.data.materials.append(polished)
    for polygon, index in zip(obj.data.polygons, assignments):
        polygon.material_index = index
    return _bevel(obj, .006, 2)


def _signal(iron, rust):
    x, y = -3.6, 7.2
    cube("Signal plinth sunk in wet ballast", (x, y, .08), (.66, .68, .25),
         rust, bevel=.035)
    cylinder("Weathered signal mast", (x, y, 1.72), .083, 3.35,
             iron, vertices=20, bevel=.012)
    cube("Rounded double-aspect signal housing", (x, y, 3.18),
         (.58, .34, 1.18), iron, bevel=.16)
    off_lens = material("Unlit red signal glass", "#361817", .16,
                        transmission=.15, bump=.009, variation=.1)
    amber = material("Amber tungsten signal glass", "#d59743", .13,
                     transmission=.08, emission="#ffc06b", strength=6, variation=.04)
    for index, (z, glass) in enumerate([(3.42, off_lens), (2.96, amber)]):
        cylinder("Deep black circular signal socket", (x, y - .19, z), .217,
                 .12, iron, vertices=40, bevel=.012, rotation=(math.pi / 2, 0, 0))
        sphere("Convex signal lens", (x, y - .277, z), (.161, .037, .161),
               glass, segments=40, rings=20)
        torus("Rain-polished signal lens retaining ring", (x, y - .269, z),
              .178, .015, rust, rotation=(math.pi / 2, 0, 0))
        verts, faces = [], []
        for step in range(25):
            theta = math.pi * step / 24
            for offset in (-.22, -.64):
                verts.append((x + .235 * math.cos(theta), y + offset,
                              z + .235 * math.sin(theta)))
            if step < 24:
                a = step * 2
                faces.append((a, a + 1, a + 3, a + 2))
        hood = mesh(f"Projecting metal rain hood {index}", verts, faces, iron)
        hood.modifiers.new("Folded hood thickness", "SOLIDIFY").thickness = .015
    point("Local amber spill below the lens", (x, y - .5, 2.94),
          power=48, color="#ffbf65", radius=.24)
    for dx in (-.23, .23):
        for dy in (-.24, .24):
            cylinder("Signal foundation hexagonal bolt", (x + dx, y + dy, .223),
                     .042, .045, iron, vertices=6, bevel=.003)


def _what_if():
    rng = random.Random(90267)
    _cloud_world("#12282c", "#36585c", "#829a9b", .43, stretched=2.6)
    iron = _surface("Salt-blackened railway iron", "#1c2929", "#536260",
                    .39, metallic=.68, scale=5, relief=.028)
    rust = _surface("Oxidized wet rail webs and plates", "#392e29", "#6c5540",
                    .47, metallic=.45, scale=6, relief=.039)
    steel = _surface("Rain-silvered running faces", "#778d8d", "#c5d2cc",
                     .19, metallic=.87, scale=12, stretch=(9, .3, 1), relief=.008)
    wood = [
        _surface("Split grain of old sleeper " + str(index), dark, light,
                 .73, scale=3.8, stretch=(.27, 18, 12), relief=.046)
        for index, (dark, light) in enumerate([
            ("#181a15", "#403d31"), ("#211d16", "#494133"), ("#141b18", "#343b31")
        ])
    ]
    gravel = [
        _surface("Wet coastal ballast " + str(index), dark, light,
                 .76, scale=8, relief=.025)
        for index, (dark, light) in enumerate([
            ("#181e19", "#394238"), ("#1b211f", "#424d45"),
            ("#201d18", "#4b4638"), ("#121b18", "#343c32"),
        ])
    ]
    damp_earth = _surface("Wet cinders and earth beneath the ballast",
                          "#101914", "#2d352b", .91, scale=19, relief=.041)
    cliff = _surface("Layered storm-coast shale", "#142321", "#3d5048",
                     .73, scale=1.4, stretch=(1, 1, 3.4), relief=.12)
    _water("Storm tide below the rail causeway", "#1c3538", 360, -80, 440,
           z=-1.48, amplitude=.09, roughness=.24, nx=192, ny=248, focus_grid=True)
    vertices, faces = [], []
    embankment_rows = 250
    for row in range(embankment_rows):
        y = -16 + row
        left = _track_x(y, -1) - 4.1
        right = _track_x(y, 1) + 4.1
        section = [(left - 2.2, -1.65), (left, -.12),
                   ((left + right) / 2, -.075), (right, -.12), (right + 2.3, -1.65)]
        for x, z in section:
            vertices.append((x, y, z))
        if row < embankment_rows - 1:
            for col in range(4):
                a = row * 5 + col
                faces.append((a, a + 1, a + 6, a + 5))
    mesh("Three-way rail embankment falling into the sea", vertices, faces, damp_earth)

    sleepers, plates, bolts = [], [], []
    for index in range(312):
        y = -12 + index * .66
        branches = [0]
        if y > 24:
            branches.extend([-1, 1])
        for branch in branches:
            if branch == 0 and 5 < y <= 24:
                left = min(_track_x(y, -1), 0)
                right = max(_track_x(y, 1), 0)
                p = Vector(((left + right) / 2, y, .046))
                length, angle = 2.77 + right - left, 0
            else:
                p = _track_point(y, branch, z=.046)
                tangent = _track_point(y + .1, branch) - _track_point(y - .1, branch)
                angle = -math.atan2(tangent.x, tangent.y)
                length = 2.76
            sleepers.append((tuple(p), (length, .245, .18), angle, rng.randrange(3)))
            if y > 31:
                continue
            for side in (-1, 1):
                rail_p = _track_point(y, branch, side * .755, .149)
                plates.append((tuple(rail_p), (.31, .31, .034), angle, 0))
                for offset in (-.12, .12):
                    bolt_p = _track_point(y, branch, side * .755 + offset, .187)
                    bolts.append((tuple(bolt_p), (.049, .049, .049), angle, 0))
    _boxes("Hundreds of individually laid worn timber sleepers", sleepers, wood, .012)
    _boxes("Cast steel tie plates", plates, [rust], .007)
    _boxes("Visible square-headed rail fastenings", bolts, [iron], .005)
    for branch, start in [(0, -14), (-1, 5), (1, 13)]:
        for side in (-1, 1):
            _rail(f"{'Center' if branch == 0 else 'Left' if branch < 0 else 'Right'} "
                  f"route full-section rail {side}",
                  branch, side, start, 195, rust, steel)
    for branch, y in [(-1, 14), (1, 23)]:
        for side in (-1, 1):
            start = _track_point(y, branch, side * .75, .283)
            end = _track_point(y + 7, branch, side * .70, .283)
            middle = start.lerp(end, .45)
            curve("Tapered switching blade beside the stock rail",
                  [start, middle, end], .023, steel)
        p = _track_point(y + 2, branch, z=.2)
        rod("Low turnout linkage between moving blades",
            (p.x - 1.08, p.y, .19), (p.x + 1.08, p.y, .19), .027, iron)
        cube("Sealed trackside switch mechanism", (p.x + 1.8, p.y, .16),
             (.65, .56, .29), iron, bevel=.055)

    pebbles = []
    for _ in range(5600):
        y = rng.uniform(-11, 95)
        branch = rng.choice([-1, 0, 1]) if y > 22 else 0
        p = _track_point(y, branch, rng.uniform(-3.15, 3.15), -.008)
        pebbles.append((tuple(p), rng.uniform(.035, .12)))
    _stones("Thousands of salt-dark ballast stones", pebbles, gravel, 9042)
    puddle = material("Shallow mirror puddles among the ties", "#1c2a28", .18,
                      metallic=.48, bump=.009, noise_scale=6, variation=.02)
    for index in range(21):
        y = rng.uniform(-6, 32)
        x = rng.choice([-1, 1]) * rng.uniform(1.6, 2.8)
        points = []
        for step in range(32):
            theta = TAU * step / 32
            radius = .6 + .08 * math.sin(step * 2.7 + index)
            points.append((x + radius * math.cos(theta) * .6,
                           y + radius * math.sin(theta), .01))
        mesh("Irregular rain puddle", points, [tuple(range(32))], puddle)
    _signal(iron, rust)

    for y, width in [(31, 6.8), (62, 17), (101, 29)]:
        for side in (-1, 1):
            x = side * width
            rod("Salt-weathered catenary pole", (x, y, -.4), (x, y, 7.9),
                .075, iron)
            rod("Cantilever suspension arm", (x, y, 7.3),
                (x - side * 2.0, y, 7.5), .048, iron)
            for z in (7.26, 7.34, 7.42):
                cylinder("Small pale ceramic insulator", (x - side * 1.35, y, z),
                         .09, .065, gravel[1], vertices=16, bevel=.006)
    for side in (-1, 1):
        curve("Distant sagging contact wire",
              [(side * 5.0, 22, 7.2), (side * 6.8, 31, 7.4),
               (side * 11, 48, 6.78), (side * 17, 62, 7.5),
               (side * 23, 84, 6.85), (side * 29, 101, 7.5)],
              .017, iron)
    gantry_y = 44
    for x in (-10.3, 12):
        for dx in (-.18, .18):
            rod("Distant lattice signal gantry upright",
                (x + dx, gantry_y, -.2), (x + dx, gantry_y, 7.4), .058, iron)
        for index in range(9):
            z = index * .78
            rod("Triangular bracing in the gantry",
                (x - .18, gantry_y, z), (x + .18, gantry_y, z + .78), .024, iron)
    for z in (6.55, 7.25):
        rod("Long gantry chord", (-10.5, gantry_y, z),
            (12.2, gantry_y, z), .055, iron)
    for index in range(25):
        x = -10.5 + index * .89
        rod("Gantry diagonal web", (x, gantry_y, 6.55),
            (x + .89, gantry_y, 7.25), .025, iron)

    for index in range(34):
        side = -1 if index % 2 else 1
        y = rng.uniform(15, 112)
        x = _track_x(y, side) + side * rng.uniform(5, 13)
        _coastal_rock("Coastal rock cutting beside the possible routes",
                      (x, y, rng.uniform(-1.1, .2)),
                      (rng.uniform(1.8, 4), rng.uniform(3.1, 7.5),
                       rng.uniform(1.4, 5.8)),
                      cliff, seed=9140 + index)
    _ridge("Far left storm coast", [(-80 + i * 2, 5 + rng.random() * 12)
                                    for i in range(30)], 111, 13, cliff, 914)
    _ridge("Far right storm coast", [(26 + i * 2, 4 + rng.random() * 9)
                                     for i in range(32)], 118, 11, cliff, 915)
    distant_coast = _surface("Atmospheric teal of the last distant headland",
                            "#496466", "#81938c", .78, scale=.6, relief=.1)
    _ridge("Continuous remote coastline concealing the ocean's far boundary",
           [(-182 + i * 3.25,
             1.4 + 2.6 * (1 + math.sin(i * .19)) + rng.uniform(0, 2.7))
            for i in range(113)], 207, 16, distant_coast, 926, bottom=-3)
    lightning = material("Distant white lightning, not neon signage", "#eaf0e9",
                         .4, emission="#eaf0e9", strength=13, variation=0)
    bolt = [(20, 111, 34), (18.9, 111, 30.8), (20.6, 111, 28.8),
            (17.8, 111, 25.8), (18.6, 111, 23.9), (15.4, 111, 20.0),
            (16.1, 111, 18.2), (12.9, 111, 13.5)]
    curve("One remote lightning fork", bolt, .034, lightning, smooth=False)
    curve("Fine secondary lightning branch",
          [bolt[3], (22, 111.5, 24.3), (21.4, 111.5, 22.1), (24, 111.5, 20.8)],
          .019, lightning, smooth=False)
    haze("Sea mist swallowing the three routes", (0, 48, 5),
         (130, 160, 16), density=.0065, color="#81a5a3", noise_scale=.12)
    haze("Readable low storm cloud shelf", (0, 87, 21),
         (155, 70, 11), density=.012, color="#819994", noise_scale=.065)
    haze("Separate atmospheric layer over the final headland", (0, 172, 5),
         (370, 122, 14), density=.004, color="#8dadaa", noise_scale=.06)
    _soft_area("Storm break retaining narrow wet-steel glints", (7, 23, 17),
               (0, 12, 0), 10300, "#c1d7d1", 9, specular=.8)
    _soft_area("Restrained teal foreground sky fill", (-6, -4, 11),
               (0, 7, 0), 4400, "#94b1b0", 11, specular=.12)
    _soft_area("Thin distant ivory possibility", (-2, 72, 9),
               (0, 34, 1), 6800, "#d8c9ad", 11)
    _soft_area("Lightning scattered by offshore clouds", (16, 93, 23),
               (3, 34, 0), 8000, "#cbdcd9", 12, specular=.15)
    camera((.04, -8, 1.22), (.4, 31, 3.5), lens=29, shift_y=.012)
    return {
        "concept": "At the lip of a teal storm coast, one railway becomes three "
                   "credible departures; an amber signal refuses to choose.",
        "alt": "A low viewpoint over wet silver rails, detailed timber sleepers "
               "and dark gravel at a three-way coastal junction. An amber signal "
               "stands left; wires, a gantry and distant forked white lightning "
               "disappear into layered teal storm mist.",
        "title_position": "bottom",
        "title_color": "#F1EAE0",
        "exposure": .35,
        "render_concerns": [
            "The left and right routes must visibly separate beyond the common "
            "switch sleepers, rather than read as parallel graphic stripes.",
            "Keep silver running faces and amber lens legible without lifting "
            "the entire teal storm into daylight.",
            "Fresh review should show earthy dark sleeper/ballast midtones, rounded "
            "eroded headlands and non-pyramidal stone fragments, not mint paving.",
        ],
    }


def _paper_boat():
    materials = [
        _surface("Obsidian cotton paper facet " + str(index), dark, light, .48,
                 scale=22, stretch=(1, 3, 1), relief=.007)
        for index, (dark, light) in enumerate([
            ("#151b24", "#303541"), ("#252b36", "#454958"),
            ("#303643", "#555967"), ("#1e2430", "#393f4c"),
            ("#2e3440", "#484f5b"),
        ])
    ]
    # Real folded volume: a diamond-ended hull, inner returns, and central ridge.
    vertices = [
        (-1.86, 0, .77), (1.86, 0, .77),       # pointed ends
        (0, -.69, .47), (0, .69, .47),         # low gunwales
        (-.92, -.28, .055), (.92, -.28, .055),
        (-.92, .28, .055), (.92, .28, .055),
        (-.97, 0, .018), (.97, 0, .018),       # keel
        (-1.25, 0, .43), (1.25, 0, .43),       # inner fold ends
        (0, -.075, 1.40), (0, .075, 1.40),     # raised central paper fold
        (0, -.105, .29), (0, .105, .29),
        (-.58, -.47, .55), (.58, -.47, .55),
        (-.58, .47, .55), (.58, .47, .55),
    ]
    faces = [
        (0, 4, 16), (4, 2, 16), (4, 5, 2), (5, 17, 2), (5, 1, 17),
        (0, 16, 2), (1, 2, 17),
        (0, 18, 6), (6, 18, 3), (6, 3, 7), (7, 3, 19), (7, 19, 1),
        (0, 3, 18), (1, 19, 3),
        (0, 8, 4), (0, 6, 8), (4, 8, 9, 5), (6, 7, 9, 8),
        (1, 5, 9), (1, 9, 7),
        (0, 2, 10), (2, 14, 10), (2, 11, 14), (2, 1, 11),
        (0, 10, 3), (3, 10, 15), (3, 15, 11), (3, 11, 1),
        (10, 14, 12), (14, 11, 12), (10, 13, 15), (15, 13, 11),
        (10, 12, 13), (11, 13, 12),
    ]
    angle = -.12
    transformed = [
        (math.cos(angle) * x - math.sin(angle) * y,
         math.sin(angle) * x + math.cos(angle) * y, z + .026)
        for x, y, z in vertices
    ]
    obj = mesh("The only boat: physically folded black paper", transformed, faces)
    for mat in materials:
        obj.data.materials.append(mat)
    face_materials = [1, 2, 0, 1, 2, 3, 4, 0, 1, 3, 2, 1, 3, 4, 0, 0, 0,
                      0, 0, 0, 3, 0, 3, 1, 2, 0, 1, 3, 2, 1, 3, 4, 0, 0]
    for polygon, index in zip(obj.data.polygons, face_materials):
        polygon.material_index = index
    solid = obj.modifiers.new("Visible cotton-paper thickness", "SOLIDIFY")
    solid.thickness = .013
    solid.offset = 0
    _bevel(obj, .005, 2)
    fiber = material("Uncoated silver-gray paper cut edges", "#6c707a",
                     .61, bump=.008, noise_scale=90, variation=.13)
    for a, b in [(0, 2), (2, 1), (1, 3), (3, 0), (10, 12), (12, 11),
                 (10, 13), (13, 11), (4, 16), (5, 17)]:
        curve("Light catching a real fold, never an emissive outline",
              [transformed[a], transformed[b]], .0038, fiber, smooth=False)
    return obj


def _corona(center, radius, camera_location):
    mat = bpy.data.materials.new("Silver coronal scatter with radial optical falloff")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    transparent = nodes.new("ShaderNodeBsdfTransparent")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = rgba("#e2e5e8")
    emission.inputs["Strength"].default_value = 3.2
    attribute = nodes.new("ShaderNodeVertexColor")
    attribute.layer_name = "Coronal radial density"
    mix = nodes.new("ShaderNodeMixShader")
    links.new(attribute.outputs["Alpha"], mix.inputs[0])
    links.new(transparent.outputs[0], mix.inputs[1])
    links.new(emission.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], output.inputs["Surface"])
    mat.surface_render_method = "DITHERED"
    normal = (Vector(camera_location) - Vector(center)).normalized()
    right = Vector((1, 0, 0))
    up = right.cross(normal).normalized()
    origin = Vector(center) - normal * .24
    rings = [(radius * 1.007, .78), (radius * 1.021, .97),
             (radius * 1.037, .45), (radius * 1.067, .18),
             (radius * 1.12, .058), (radius * 1.22, .014),
             (radius * 1.42, 0)]
    steps = 224
    vertices, faces, densities = [], [], []
    for index, (r, alpha) in enumerate(rings):
        for step in range(steps):
            angle = step * TAU / steps
            taper = .89 + .07 * math.sin(angle * 11) + .04 * math.sin(angle * 27)
            asymmetry = 1 + .075 * math.cos(angle + .9)
            radial = r * (1 + .0035 * math.sin(angle * 9) * index / len(rings))
            vertices.append(tuple(origin + right * (math.cos(angle) * radial)
                                  + up * (math.sin(angle) * radial)))
            densities.append(min(1, alpha * taper * asymmetry))
            if index < len(rings) - 1:
                a = index * steps + step
                b = index * steps + (step + 1) % steps
                faces.append((a, b, b + steps, a + steps))
    obj = mesh("Large soft solar corona, with no rectangular billboard", vertices, faces, mat)
    colors = obj.data.color_attributes.new(
        name="Coronal radial density", type="FLOAT_COLOR", domain="POINT",
    )
    for color, alpha in zip(colors.data, densities):
        color.color = (1, 1, 1, alpha)


def _answer():
    rng = random.Random(101083)
    _cloud_world("#202631", "#454958", "#8b909c", .40, stretched=3.7)
    camera_location = (0, -13.5, 3.2)
    _water("Silver tidal water carrying the chosen answer", "#272d39", 260, -40, 440,
           amplitude=.017, ripple_center=(0, 0), roughness=.255, nx=288, ny=336,
           dark_foreground=True)
    _paper_boat()
    coast = _surface("Wet charcoal coastal stone", "#121a23", "#3e4653",
                     .68, scale=1.7, stretch=(1, 1, 3.2), relief=.11)
    for side in (-1, 1):
        for index in range(9):
            y = rng.uniform(12, 53)
            x = side * rng.uniform(9.0, 19)
            _coastal_rock("Dark coast receding beside the open water",
                          (x, y, -.6), (rng.uniform(2.1, 4.2), rng.uniform(4, 8),
                                       rng.uniform(1.3, 4.7)),
                          coast, seed=10140 + index + 20 * (side + 1))
        _coastal_rock("Near wet shore at the lower frame edge",
                      (side * 4.5, -5.9, -.28), (1.55, 2.3, .83),
                      coast, seed=10203 + side)
        _coastal_rock("Small submerged foreground fragment",
                      (side * 3.9, -4.0, -.2), (.59, .84, .33),
                      coast, seed=10213 + side)
    _ridge("Jagged far shore, left of the unoccupied passage",
           [(-65 + i * 1.65, 1.6 + rng.random() * 5.6) for i in range(34)],
           73, 10, coast, 1049, bottom=-2)
    _ridge("Jagged far shore, right of the unoccupied passage",
           [(12 + i * 1.65, 1.0 + rng.random() * 4.7) for i in range(34)],
           81, 11, coast, 1051, bottom=-2)
    far_coast = _surface("Soft silver-charcoal farthest landform",
                        "#525866", "#858895", .78, scale=.6, relief=.08)
    _ridge("Last pale island ridge closing the water at atmospheric distance",
           [(-140 + i * 2.5,
             1.0 + .65 * math.sin(i * .24) + rng.uniform(0, 1.2))
            for i in range(113)], 174, 14, far_coast, 1063, bottom=-2)
    moon_material = _surface("The occulting charcoal lunar body",
                             "#080c13", "#1d2330", .95, scale=1.2, relief=.08)
    moon_center, moon_radius = (0, 105, 31), 15
    sphere("Enormous eclipsing sphere beyond the far coast", moon_center,
           (moon_radius,) * 3, moon_material, segments=160, rings=96)
    _corona(moon_center, moon_radius, camera_location)
    haze("Quiet silver salt atmosphere between boat and far shore", (0, 47, 9),
         (155, 149, 22), density=.0055, color="#a9adb8", noise_scale=.10)
    haze("Long low mist bank below the eclipse", (0, 65, 3.1),
         (125, 58, 4.2), density=.010, color="#c4c7d0", noise_scale=.12)
    haze("Thin cloud wisps passing in front of the lunar rim", (0, 91, 24),
         (103, 23, 15), density=.006, color="#a8abb5", noise_scale=.17)
    haze("Low silver air separating the last two coastal planes", (0, 144, 3),
         (290, 80, 7), density=.0045, color="#a9adb9", noise_scale=.08)
    _soft_area("Diffuse silver separation behind the paper boat", (0, 17, 13),
               (0, 0, 0), 5200, "#c9cfdc", 12)
    _soft_area("Soft fold-defining silver key", (-6, -4, 8),
               (0, 0, .5), 1650, "#bbc3d3", 6)
    _soft_area("Subtle open-sky return on the other paper face", (5, -1, 6),
               (0, 0, .6), 680, "#949eb2", 5)
    _soft_area("Large diffused source behind the distant coast", (0, 78, 24),
               (0, 26, 0), 5200, "#d0d3dd", 21)
    _soft_area("Ivory horizon light with no visible emitter reflection", (0, 81, 2.2),
               (0, 22, 0), 800, "#d8cdb7", 14)
    sheen = _soft_area("Soft lateral silver sheen beside the paper boat",
                       (-8, 27, 6), (0, 0, .1), 2200, "#c5cedf", 9, specular=.55)
    sheen.data.diffuse_factor = .08
    sheen.data.volume_factor = .10
    spot("Almost imperceptible oblique coronal ray left", (-10, 79, 24),
         (-18, 29, 0), power=7000, color="#c6cbd9", angle=.19, blend=.92)
    spot("Almost imperceptible oblique coronal ray right", (11, 80, 26),
         (22, 31, 0), power=6500, color="#c6cbd9", angle=.17, blend=.92)
    camera(camera_location, (0, 12, 3.9), lens=44, shift_y=-.06)
    return {
        "concept": "One folded obsidian-paper boat is released beneath an immense "
                   "silver eclipse: the answer is self-authored, quiet, and final.",
        "alt": "A substantial black origami boat with visible folded-paper facets "
               "floats in the lower center of dark silvery tidal water. Gentle "
               "broken concentric ripples, wet rocks and a jagged distant coast "
               "frame an enormous soft silver eclipse in layered charcoal mist.",
        "title_position": "bottom",
        "title_color": "#E4E4E8",
        "exposure": .35,
        "render_concerns": [
            "The distant horizon emitter remains specular-disabled. A low-power "
            "lateral disk restores faint water sheen without lifting the black hull.",
            "Paper must remain charcoal, not metallic; broad reflection should "
            "separate the hull from the water while keeping the boat substantial.",
            "Ripple curves were removed: only low-amplitude surface displacement "
            "and fine water bump remain; title now sits over darker foreground water.",
            "Camera shift reserves the bottom twenty percent for typography; "
            "check the full keel remains above it and the lunar rim stays in frame.",
        ],
    }


def build(track_id):
    builders = {8: _questions, 9: _what_if, 10: _answer}
    if track_id not in builders:
        raise ValueError(f"scenes_questions only owns tracks 8, 9, and 10; got {track_id!r}")
    return builders[track_id]()
