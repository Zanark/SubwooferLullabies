"""Original, people-free procedural environments for tracks 11, 12 and 13."""

import json
import math
import random

import bpy
from mathutils import Euler, Matrix, Vector, noise

from artlib import (
    area, camera, cube, curve, cylinder, haze, material, mesh, particles,
    rgba, ribbon, rock, rod, sphere, spot, torus, world,
)


TAU = math.tau


def _bevel(obj, amount=.025, segments=2):
    mod = obj.modifiers.new("Small worn arris", "BEVEL")
    mod.width = amount
    mod.segments = segments
    obj.modifiers.new("Stone face normals", "WEIGHTED_NORMAL")
    return obj


def _taper(name, points, radii, mat):
    obj = curve(name, points, max(radii), mat)
    for point, radius in zip(obj.data.splines[0].bezier_points, radii):
        point.radius = radius / max(radii)
    obj.data.resolution_u = 10
    return obj


def _branch_samples(points, radii, steps=9):
    points = [Vector(p) for p in points]
    samples, widths = [], []
    for i in range(len(points) - 1):
        p0, p1 = points[max(0, i - 1)], points[i]
        p2, p3 = points[i + 1], points[min(len(points) - 1, i + 2)]
        for j in range(steps):
            t = j / steps
            samples.append(.5 * ((2 * p1) + (-p0 + p2) * t
                                + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                                + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t))
            widths.append(radii[i] * (1 - t) + radii[i + 1] * t)
    return samples + [points[-1]], widths + [radii[-1]]


def _wood(name, points, radii, mat, seed):
    samples, widths = _branch_samples(points, radii)
    vertices, faces = [], []
    sides = 24
    side = Vector((1, 0, 0))
    for j, (p, radius) in enumerate(zip(samples, widths)):
        tangent = (samples[min(j + 1, len(samples) - 1)] - samples[max(j - 1, 0)]).normalized()
        side = side - tangent * side.dot(tangent)
        if side.length < .01:
            side = tangent.cross(Vector((0, 1, 0)))
        side.normalize()
        normal = tangent.cross(side).normalized()
        for i in range(sides):
            angle = i * TAU / sides
            radius_here = radius * (1 + .095 * math.sin(angle * 5 + seed)
                                    + .038 * math.sin(angle * 9 - j * .065 + seed))
            vertices.append(tuple(p + radius_here * (side * math.cos(angle) + normal * math.sin(angle))))
    for j in range(len(samples) - 1):
        for i in range(sides):
            a, b = j * sides + i, j * sides + (i + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    faces.extend((tuple(range(sides - 1, -1, -1)),
                  tuple((len(samples) - 1) * sides + i for i in range(sides))))
    mesh(name, vertices, faces, mat, smooth=True)
    return samples


def _profile(name, outline, front, back, mat, bevel=.018):
    """Extrude an authored X/Z outline; concave outlines retain real notches."""
    n = len(outline)
    verts = [(x, y, z) for y in (front, back) for x, z in outline]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    faces.extend((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))
    return _bevel(mesh(name, verts, faces, mat), bevel)


class _Leaves:
    """Batched curved leaf/petal surfaces, not canopy ellipsoids or billboards."""

    def __init__(self, name, mats):
        self.name = name
        self.mats = mats
        self.verts = []
        self.faces = []
        self.indices = []

    def add(self, center, direction, length, width, index=0, roll=0, cup=.14):
        center, along = Vector(center), Vector(direction).normalized()
        side = along.cross(Vector((0, 0, 1)))
        if side.length < .01:
            side = along.cross(Vector((0, 1, 0)))
        side.normalize()
        perpendicular = along.cross(side).normalized()
        side = side * math.cos(roll) + perpendicular * math.sin(roll)
        normal = along.cross(side).normalized()
        a, b, c = along * length, side * width, normal * length * cup
        n = len(self.verts)
        self.verts.extend(tuple(p) for p in (
            center - a, center - a * .42 + b * .86,
            center + a * .40 + b, center + a + c * .25,
            center + a * .40 - b, center - a * .42 - b * .86,
            center - a * .42 + c, center + a * .40 + c * .8,
        ))
        faces = [
            (0, 1, 6), (0, 6, 5), (1, 2, 7), (1, 7, 6),
            (6, 7, 4), (6, 4, 5), (2, 3, 7), (7, 3, 4),
        ]
        self.faces.extend(tuple(n + k for k in face) for face in faces)
        self.indices.extend([index] * len(faces))

    def finish(self):
        obj = mesh(self.name, self.verts, self.faces, smooth=True)
        for mat in self.mats:
            obj.data.materials.append(mat)
        for face, index in zip(obj.data.polygons, self.indices):
            face.material_index = index
        return obj


def _foliage_material(name, color, roughness=.4):
    mat = material(name, color, roughness, bump=.008, noise_scale=19, variation=.24)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Subsurface Weight"].default_value = .08
    shader.inputs["Coat Weight"].default_value = .13
    shader.inputs["Coat Roughness"].default_value = .25
    return mat


def _stratified(name, color, scale=(2.8, 2.8, 11), bump=.13):
    mat = material(name, color, .83, bump=bump, noise_scale=4.5, variation=.3)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeVectorMath")
    mapping.operation = "MULTIPLY"
    mapping.inputs[1].default_value = scale
    links.new(coord.outputs["Object"], mapping.inputs[0])
    for node in list(nodes):
        if node.bl_idname == "ShaderNodeTexNoise":
            links.new(mapping.outputs["Vector"], node.inputs["Vector"])
    return mat


def _sky(name, y, colors, brightness=.23, height_range=(-28.5, 56.5), lateral=0):
    mat = material(name, colors[1], 1, variation=0)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    coord = nodes.new("ShaderNodeNewGeometry")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    vertical = nodes.new("ShaderNodeMapRange")
    vertical.inputs["From Min"].default_value = height_range[0]
    vertical.inputs["From Max"].default_value = height_range[1]
    vertical.clamp = False
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = .12
    ramp.color_ramp.elements[0].color = rgba(colors[0])
    ramp.color_ramp.elements[1].position = .85
    ramp.color_ramp.elements[1].color = rgba(colors[2])
    ramp.color_ramp.elements.new(.48).color = rgba(colors[1])
    links.new(coord.outputs["Position"], sep.inputs[0])
    links.new(sep.outputs["Z"], vertical.inputs["Value"])
    if lateral:
        horizontal = nodes.new("ShaderNodeMath")
        horizontal.operation = "MULTIPLY"
        horizontal.inputs[1].default_value = lateral
        combine = nodes.new("ShaderNodeMath")
        combine.operation = "ADD"
        links.new(sep.outputs["X"], horizontal.inputs[0])
        links.new(horizontal.outputs[0], combine.inputs[0])
        links.new(vertical.outputs["Result"], combine.inputs[1])
        links.new(combine.outputs[0], ramp.inputs[0])
    else:
        links.new(vertical.outputs["Result"], ramp.inputs[0])
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    links.new(ramp.outputs["Color"], shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = brightness
    # Large overscan is needed because the landscape cameras view this obliquely.
    return cube(name, (0, y, 14), (480, .3, 360), mat, bevel=0)


def _ridge(name, y, height, mat, seed, width=260):
    rng = random.Random(seed)
    columns, rows, depth = 481, 65, 42
    phases = [rng.uniform(0, TAU) for _ in range(4)]
    verts = []
    for row in range(rows):
        t = row / (rows - 1)
        envelope = (1 - math.exp(-t * 16)) * math.exp(-t * 1.7) * 1.43
        yy = y + depth * t
        for i in range(columns):
            x = width * (i / (columns - 1) - .5)
            crest = (
                height + 3.4 * math.sin(x * .093 + phases[0])
                + 1.8 * math.sin(x * .21 + phases[1])
                + .6 * math.sin(x * .47 + phases[2])
            )
            relief = noise.fractal(Vector((x * .18, yy * .21, seed * .019)), 1, 2, 4)
            gullies = math.sin(x * .54 + yy * .16 + phases[3]) * .36
            z = -15 + (crest + 15) * envelope + (relief * 2.4 + gullies) * math.sin(math.pi * t)
            if row == 0:
                z = -75
            verts.append((x, yy, z))
    faces = []
    for row in range(rows - 1):
        for i in range(columns - 1):
            a = row * columns + i
            faces.append((a, a + 1, a + columns + 1, a + columns))
    return mesh(name, verts, faces, mat, smooth=True)


def _arch_stone(name, theta0, theta1, mat):
    verts = []
    steps = 4
    for y in (-1.19, 1.19):
        for outer in (False, True):
            rx, rz = (7.18, 5.04) if outer else (6.58, 4.44)
            for j in range(steps):
                theta = theta0 + (theta1 - theta0) * j / (steps - 1)
                verts.append((rx * math.cos(theta), y, .25 + rz * math.sin(theta)))
    faces = []
    for j in range(steps - 1):
        faces.extend((
            (j, j + 1, steps + j + 1, steps + j),
            (2 * steps + j, 3 * steps + j, 3 * steps + j + 1, 2 * steps + j + 1),
            (j, 2 * steps + j, 2 * steps + j + 1, j + 1),
            (steps + j, steps + j + 1, 3 * steps + j + 1, 3 * steps + j),
        ))
    faces.extend(((0, steps, 3 * steps, 2 * steps),
                  (steps - 1, 3 * steps - 1, 4 * steps - 1, 2 * steps - 1)))
    return _bevel(mesh(name, verts, faces, mat), .023)


def _bridge(rng, stones, mortar, moss):
    def deck(x):
        return 6.08 - .006 * x * x

    def arch(x):
        return .25 + 5.04 * math.sqrt(max(0, 1 - (x / 7.18) ** 2))

    gap = .92
    cut = math.acos(gap / 6.58)
    for half in (-1, 1):
        lo, hi = (math.pi - cut, math.pi) if half < 0 else (0, cut)
        for i in range(30):
            a = lo + (hi - lo) * i / 30 + .0012
            b = lo + (hi - lo) * (i + 1) / 30 - .0012
            _arch_stone("Bridge voussoir %s %02d" % (half, i), a, b, rng.choice(stones))
        for row in range(16):
            cursor = gap - (.28 if row % 2 else 0)
            while cursor < 9.58:
                length = rng.uniform(.53, .76)
                left, right = max(gap, cursor), min(9.58, cursor + length - .023)
                cursor += length
                if right - left < .08:
                    continue
                x0, x1 = sorted((half * left, half * right))
                z = .32 + row * .365
                lower0, lower1 = max(z, arch(x0)), max(z, arch(x1))
                upper0, upper1 = min(z + .341, deck(x0) - .13), min(z + .341, deck(x1) - .13)
                if min(upper0 - lower0, upper1 - lower1) < .055:
                    continue
                outline = [(x0, lower0), (x1, lower1), (x1, upper1), (x0, upper0)]
                front = -1.17 + rng.uniform(-.025, .018)
                _profile("Bridge staggered worn spandrel stone", outline, front, 1.17,
                         rng.choice(stones), rng.uniform(.018, .035))
                if rng.random() < .14:
                    middle = (x0 + x1) * .5
                    z0 = (lower0 + lower1) * .5 + .04
                    z1 = (upper0 + upper1) * .5 - .03
                    curve("Fine masonry age fissure",
                          [(middle, front - .011, z0), (middle + .035, front - .010, (z0 + z1) / 2),
                           (middle + .01, front - .010, z1)], .008, mortar)
        for i in range(14):
            x = half * (gap + .305 + i * .615)
            for j in range(4):
                cube("Individual worn deck paver", (x, -.96 + j * .64, deck(x)),
                     (.59, .617, rng.uniform(.15, .20)), rng.choice(stones), .027,
                     (rng.uniform(-.007, .007), rng.uniform(-.008, .008), 0))
            for y in (-1.32, 1.32):
                height = .33 + .055 * math.sin(i * 1.7)
                cube("Low weathered parapet course", (x, y, deck(x) + height * .5 + .08),
                     (.59, .38, height), rng.choice(stones), .035)
                cube("Hand-cut coping cap", (x, y, deck(x) + height + .12),
                     (.61, .46, .13), stones[1], .035)
            if i > 2 and i % 3 == 0:
                rock("Coping moss cushion", (x, -1.33, deck(x) + .53),
                     (.38, .22, .065), moss, seed=i + half * 53, detail=2)
        for y in (-.72, .04, .71):
            cube("Exposed split-crown end stone", (half * 1.02, y, 5.64),
                 (.34, .65, .65), stones[2], .034, (0, half * .055, .025))


def _wisteria(rng, leaf_mats, petal_mats, vine, front_y=-1.52):
    leaves = _Leaves("Wisteria and ivy individual leaves", leaf_mats)
    petals = _Leaves("Wisteria hanging racemes individual petals", petal_mats)
    for half in (-1, 1):
        for branch in range(4):
            x = half * (2.35 + branch * 1.35)
            curve("Wisteria old trailing stem",
                  [(x + half * .7, front_y + .14, 6.2), (x, front_y, 5.8),
                   (x - half * .6, front_y - .1, 5.5), (x - half * 1.1, front_y, 4.8)],
                  .033, vine)
            for cluster in range(7):
                px = x + rng.uniform(-.65, .65)
                py = front_y + rng.uniform(-.16, .05)
                pz = rng.uniform(5.42, 5.95)
                length = rng.uniform(.72, 1.85)
                sway = rng.uniform(-.20, .20)
                _taper("Pendant wisteria raceme stem",
                       [(px, py, pz), (px + sway * .4, py - .07, pz - length * .5),
                        (px + sway, py + .02, pz - length)],
                       [.009, .006, .002], vine)
                for flower in range(22):
                    t = (flower + .35) / 22
                    angle = flower * 2.4 + branch
                    width = .17 * (1 - t) ** .65 + .018
                    center = Vector((px + sway * t + math.cos(angle) * width,
                                     py + math.sin(angle) * width,
                                     pz - length * t))
                    for k in range(3):
                        a = angle + k * TAU / 3
                        petals.add(center, (math.cos(a), math.sin(a), -.55),
                                   rng.uniform(.040, .072) * (1 - .4 * t),
                                   .037 * (1 - .45 * t), rng.randrange(len(petal_mats)),
                                   roll=.6, cup=.32)
            for i in range(60):
                p = (x + rng.uniform(-1, 1), front_y + rng.uniform(-.12, .12),
                     5.65 + rng.uniform(-.1, .53))
                leaves.add(p, (rng.uniform(-1, 1), -.2, rng.uniform(-.8, .4)),
                           rng.uniform(.07, .15), rng.uniform(.035, .070),
                           rng.randrange(len(leaf_mats)), rng.uniform(-.7, .7))
        for strand in range(6):
            x = half * rng.uniform(4.2, 7.2)
            start = 5.8 - .005 * x * x
            length = rng.uniform(1, 2.4)
            points = [(x + .14 * math.sin(t * 7), front_y + .13, start - length * t)
                      for t in (0, .2, .4, .6, .8, 1)]
            _taper("Ivy finding a masonry joint", points, [.023, .020, .016, .012, .008, .003], vine)
            for i in range(16):
                t = i / 16
                leaves.add((x + .14 * math.sin(t * 7), front_y + .08, start - length * t),
                           ((-1) ** i * .8, -.2, -.4), .11, .072,
                           i % len(leaf_mats), roll=.3)
    leaves.finish()
    petals.finish()


def _almost_us():
    rng = random.Random(110719)
    stones = [
        _stratified("Bridge limestone lavender ash", "#6C6279", bump=.11),
        _stratified("Bridge pale honey cut edges", "#887C81", bump=.095),
        _stratified("Bridge old violet stone", "#574D67", bump=.11),
        _stratified("Bridge cool silver stone", "#72697C", bump=.10),
        _stratified("Bridge warm weathered stone", "#7D706B", bump=.095),
    ]
    cliff = _stratified("Violet ravine deeply weathered rock", "#41374F", (2.2, 2.2, 7), .24)
    near_cliff = _stratified("Near cliff violet slate", "#322E42", (2, 2, 9), .2)
    mortar = material("Recessed mineral seams", "#504857", .95, variation=.1)
    moss = _foliage_material("Old bridge velvet moss", "#536857", .85)
    vine = material("Wisteria aged woody stems", "#635B50", .83, bump=.055, variation=.3)
    leaf_mats = [_foliage_material("Bridge ivy %d" % i, color)
                 for i, color in enumerate(("#3B5848", "#66774F", "#789067"))]
    petal_mats = [_foliage_material("Wisteria petal %d" % i, color, .48)
                  for i, color in enumerate(("#9471B5", "#806294", "#B697C7", "#684778", "#A182AC"))]
    _sky("Violet evening sky", 92, ("#282137", "#594A6B", "#9984A1"), .18)
    for i, (y, z, color) in enumerate((
        (19, 8.3, "#443653"), (35, 12.1, "#5B4F70"), (54, 14.8, "#756685"),
    )):
        _ridge("Layered violet mountain ridge %d" % i, y, z,
               material("Distant violet ridge %d" % i, color, 1, bump=.18, variation=.1),
               111 + i)
    for half in (-1, 1):
        for i in range(5):
            rock("Massive anchored ravine wall", (half * (9.15 + i * 1.6), 1.6 + i * 1.05, -1.3),
                 (3.25, 4.7, 7.45 + rng.uniform(-.6, .6)), cliff, seed=110 + i + 29 * half, detail=4)
        for i in range(8):
            rock("Ravine ledge and weathered strata",
                 (half * rng.uniform(7.65, 11.2), rng.uniform(-2, 3), rng.uniform(-2.5, 4.5)),
                 (rng.uniform(.6, 1.5), rng.uniform(.7, 1.7), rng.uniform(.6, 1.7)),
                 cliff, seed=250 + i + half * 30, detail=3)
    rock("Near-left foreground crag", (-8.8, -5.5, -2.7), (2.65, 2.3, 5.2),
         near_cliff, seed=18, detail=4)
    _bridge(rng, stones, mortar, moss)
    _wisteria(rng, leaf_mats, petal_mats, vine)

    waterfall_wall = _stratified("Distant organic waterfall escarpment", "#50415E", (2, 2, 6), .23)
    for i, (loc, scale) in enumerate((
        ((-20, 25, 1.4), (5.8, 6.4, 9.5)),
        ((-27, 29, -.6), (8.1, 7.2, 12.4)),
        ((-15, 29, -2.4), (7.4, 7.7, 10.5)),
    )):
        rock("Rugged far-bank rock with rounded eroded shoulders", loc, scale,
             waterfall_wall, seed=1150 + i, detail=5)
    fall = material("Distant silver waterfall", "#A7B0C8", .34, metallic=.06,
                    emission="#8090AE", strength=.035, bump=.024, noise_scale=24, variation=.3)
    for i in range(9):
        x = -20.4 + (i - 4) * .033
        points = [(x + .045 * math.sin(j * .8 + i), 19.6 + .09 * math.sin(j),
                   8.8 - j * 1.3) for j in range(13)]
        _taper("Far slender falling-water thread", points,
               [.019 + .02 * math.sin(math.pi * j / 12) for j in range(13)], fall)
    haze("Waterfall drifting spray", (-20.4, 19.7, -2), (5, 6, 6),
         .011, "#84769F", noise_scale=1.8)
    haze("Deep violet ravine atmosphere", (0, 17, 5), (95, 98, 43),
         .005, "#74628F")
    haze("Clouds concealed in the chasm", (0, 8, -3.8), (62, 80, 7),
         .014, "#817291", noise_scale=1.6)
    world("#776284", .28)
    area("Cool evening visibility across old stone", (-7, -4, 15), (0, 0, 5),
         2400, "#C8BCD9", 9)
    area("Violet open-sky bridge fill", (4, -9, 8), (0, 0, 4),
         900, "#A9A9D5", 10)
    rim = area("Last gold rim from beyond the broken crown", (-3, 7, 12), (0, -1, 4.5),
               5700, "#FFC987", 4)
    rim.data.shape = "DISK"
    rim.data.specular_factor = .15
    rim.data.volume_factor = .25
    spot("Oblique light in distant waterfall mist", (-24, 14, 20), (-20, 21, -1),
         6200, "#C5B6D3", .35, .7)
    camera((9.4, -22.8, 8.6), (0, .3, 4.05), lens=44, fstop=11)
    return {
        "concept": "The bridge that almost was: two weathered masonry halves, a small uncrossable "
                   "crown gap, pendant wisteria, and a violet mountain ravine at the last golden light.",
        "alt": "Two richly weathered stone bridge halves reach toward each other above a violet "
               "mist-filled gorge. An unmistakable missing center separates their arched masonry. "
               "Wisteria and ivy hang below gold-lit coping stones, with a slender waterfall "
               "and layered purple mountains far behind. No people or human forms.",
        "title_position": "bottom",
        "title_color": "#F1E8EE",
        "exposure": .55,
    }


def _antique_metal():
    mat = material("Key antique brass with oxidized mineral bloom", "#A68F64", .32,
                   metallic=.88, bump=.012, noise_scale=33, variation=0)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Coat Weight"].default_value = .11
    coord = nodes.new("ShaderNodeTexCoord")
    large = nodes.new("ShaderNodeTexNoise")
    large.inputs["Scale"].default_value = 3.9
    large.inputs["Detail"].default_value = 5
    large.inputs["Roughness"].default_value = .72
    links.new(coord.outputs["Object"], large.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    stops = [
        (.20, "#302E2A"), (.37, "#566E67"), (.46, "#897B59"),
        (.58, "#B8A477"), (.77, "#D5C3A0"),
    ]
    ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
    ramp.color_ramp.elements[0].position = stops[0][0]
    ramp.color_ramp.elements[0].color = rgba(stops[0][1])
    for position, color in stops[1:]:
        ramp.color_ramp.elements.new(position).color = rgba(color)
    links.new(large.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    rough = nodes.new("ShaderNodeMapRange")
    rough.inputs["From Min"].default_value = .2
    rough.inputs["From Max"].default_value = .8
    rough.inputs["To Min"].default_value = .55
    rough.inputs["To Max"].default_value = .24
    links.new(large.outputs["Fac"], rough.inputs["Value"])
    links.new(rough.outputs["Result"], shader.inputs["Roughness"])
    return mat


def _oval_points(cx, cz, rx, rz, y, count=64, lobes=0):
    points = []
    for i in range(count):
        a = TAU * i / count
        r = 1 + lobes * math.cos(3 * a)
        points.append((cx + math.sin(a) * rx * r, y, cz + math.cos(a) * rz * r))
    return points


def _key_geometry(brass, silver, engraving):
    before = set(bpy.context.scene.objects)
    curve("Key open scalloped bow", _oval_points(0, 2.00, .79, .94, 0, lobes=.14),
          .105, brass, cyclic=True)
    curve("Key raised silver bow arris", _oval_points(0, 2.00, .785, .935, -.095, lobes=.14),
          .017, silver, cyclic=True)
    curve("Key recessed bow engraving", _oval_points(0, 2.00, .75, .90, -.091, lobes=.14),
          .007, engraving, cyclic=True)
    for sign in (-1, 1):
        curve("Key pierced foliate side loop",
              _oval_points(sign * .48, 2.02, .225, .42, -.025), .042, brass, cyclic=True)
        curve("Key fine side-loop inlay",
              _oval_points(sign * .48, 2.02, .224, .42, -.065), .009, silver, cyclic=True)
        curve("Key open shoulder scroll",
              [(0, 0, .86), (sign * .38, 0, 1.16), (sign * .52, 0, 1.38),
               (sign * .32, 0, 1.55), (sign * .21, 0, 1.41)], .055, brass)
        for z, direction in ((1.53, 1), (2.49, -1)):
            curve("Key chased botanical scroll",
                  [(sign * .59, -.099, z), (sign * .36, -.11, z + direction * .10),
                   (sign * .20, -.106, z + direction * .29),
                   (sign * .28, -.09, z + direction * .37)], .012, silver)
    curve("Key upper pierced oval", _oval_points(0, 2.64, .235, .205, -.005),
          .043, brass, cyclic=True)
    curve("Key central openwork cartouche", _oval_points(0, 2.04, .255, .39, .015),
          .035, silver, cyclic=True)
    for z in (1.16, 2.97):
        sphere("Key small chased metal bead", (0, -.025, z), (.12, .105, .105),
               brass, segments=20, rings=12)

    verts, faces = [], []
    radial, rings = 64, 36
    for j in range(rings):
        z = -2.46 + j * 3.49 / (rings - 1)
        for i in range(radial):
            a = i * TAU / radial
            radius = .125 * (1 + .065 * math.cos(a * 8))
            verts.append((math.cos(a) * radius, math.sin(a) * radius, z))
    for j in range(rings - 1):
        for i in range(radial):
            a = j * radial + i
            b = j * radial + (i + 1) % radial
            faces.append((a, b, b + radial, a + radial))
    faces.extend((tuple(range(radial - 1, -1, -1)),
                  tuple((rings - 1) * radial + i for i in range(radial))))
    mesh("Key eight-fluted long barrel", verts, faces, brass, smooth=True)
    for z, radius, depth in (
        (.99, .22, .16), (.78, .175, .105), (.60, .145, .06),
        (-1.03, .15, .075), (-2.42, .19, .13),
    ):
        cylinder("Key machined shaft collar", (0, 0, z), radius, depth, brass, vertices=64, bevel=.016)
        torus("Key collar silver edge", (0, 0, z + depth * .40), radius * .96, .012, silver)
    for i in range(5):
        z = .15 - i * .20
        points = [(math.sin(a) * .131, -math.cos(a) * .131, z + .045 * math.sin(a * 3))
                  for a in [TAU * k / 64 for k in range(64)]]
        curve("Key engraved shaft band", points, .0055, engraving, cyclic=True)
    for a in (-.55, 0, .55):
        curve("Key longitudinal incised flute",
              [(math.sin(a) * .134, -math.cos(a) * .134, z) for z in (-.98, -.40, .22, .56)],
              .006, engraving)

    ward = [
        (.105, -1.19), (1.06, -1.19), (1.06, -1.49), (.73, -1.49),
        (.73, -1.70), (1.06, -1.70), (1.06, -2.30), (.85, -2.30),
        (.85, -2.03), (.60, -2.03), (.60, -2.30), (.37, -2.30),
        (.37, -1.88), (.16, -1.88), (.16, -2.32), (.105, -2.32),
    ]
    _profile("Key asymmetrical cut and notched wards", ward, -.12, .12, brass, .023)
    curve("Key ward silver bevel highlight", [(x, -.136, z) for x, z in ward],
          .009, silver, cyclic=True, smooth=False)
    curve("Key ward engraved stepped line",
          [(.25, -.145, -1.32), (.90, -.145, -1.32), (.90, -.145, -1.39),
           (.61, -.145, -1.39), (.61, -.145, -1.81), (.91, -.145, -1.81),
           (.91, -.145, -1.93)], .008, engraving, smooth=False)
    for x in (.29, .51):
        sphere("Key small peened ward rivet", (x, -.129, -1.56),
               (.038, .016, .038), silver, segments=16, rings=8)

    # Compose from live transform components, not an unevaluated matrix_world cache.
    transform = Matrix.Translation((.13, 0, .70)) @ Euler((.10, -.57, -.09), "XYZ").to_matrix().to_4x4()
    for obj in set(bpy.context.scene.objects) - before:
        local = Matrix.LocRotScale(obj.location.copy(), obj.rotation_euler.to_quaternion(), obj.scale.copy())
        obj.matrix_world = transform @ local
    return transform


def _bubble_material():
    mat = bpy.data.materials.new("Water bubbles thin reflective air interface")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    transparent = nodes.new("ShaderNodeBsdfTransparent")
    reflect = nodes.new("ShaderNodeBsdfPrincipled")
    reflect.inputs["Base Color"].default_value = rgba("#D5E8EB")
    reflect.inputs["Metallic"].default_value = .86
    reflect.inputs["Roughness"].default_value = .06
    fresnel = nodes.new("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = 1.18
    mix = nodes.new("ShaderNodeMixShader")
    links.new(fresnel.outputs["Fac"], mix.inputs[0])
    links.new(transparent.outputs[0], mix.inputs[1])
    links.new(reflect.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs["Surface"])
    return mat


def _dont_look_for_me():
    rng = random.Random(120929)
    brass = _antique_metal()
    silver = material("Worn pale-silver inlay and machined glints", "#CCD0C7", .22,
                      metallic=.94, bump=.005, noise_scale=68, variation=.12)
    engraving = material("Dark oxidized incisions", "#354545", .61, metallic=.48,
                         bump=.004, noise_scale=33, variation=.25)
    transform = _key_geometry(brass, silver, engraving)
    silk = material("Severed black silk underwater", "#17232B", .34,
                    bump=.007, noise_scale=125, variation=.25)
    silk_shader = silk.node_tree.nodes.get("Principled BSDF")
    silk_shader.inputs["Sheen Weight"].default_value = .10
    silk_shader.inputs["Specular IOR Level"].default_value = .17
    end = transform @ Vector((-.10, .02, 3.11))
    points = []
    for i in range(52):
        t = i / 51
        points.append((end.x - .10 + .58 * math.sin(t * TAU * 1.18) - .65 * t,
                       end.y + .20 + .50 * math.sin(t * math.pi),
                       end.z + .25 + t * 3.8))
    ribbon("Detached drifting silk with a clear severed gap", points, .235, silk, twist=.62)
    for i in range(9):
        p = Vector(points[0]) + Vector((rng.uniform(-.095, .095), 0, 0))
        curve("Frayed severed silk filament",
              [p, p + Vector((rng.uniform(-.045, .045), -.03, -.08)),
               p + Vector((rng.uniform(-.075, .075), .04, -.17))], .0022, silk)

    bubble = _bubble_material()
    glint = material("Minute underwater glints", "#CCDFE6", .2,
                     emission="#AFC6CD", strength=.18, metallic=.3, variation=0)
    for i in range(86):
        t = rng.random()
        x = end.x + .65 * math.sin(t * 5.5) + rng.gauss(0, .22) + .2
        z = end.z - .4 + t * 4.3
        y = rng.uniform(-.3, .7)
        r = rng.uniform(.014, .074) * (1.2 - .4 * t)
        sphere("Rising air bubble from the falling key", (x, y, z),
               (r, r, r * rng.uniform(1, 1.18)), bubble, segments=20, rings=12)
    for i in range(13):
        x, y, z = rng.uniform(-4, 4), rng.uniform(-5, -2), rng.uniform(-1.4, 5.6)
        r = rng.uniform(.025, .085)
        sphere("Defocused foreground water bubble", (x, y, z), r, bubble, segments=20, rings=12)
    particles("Suspended macro water specks", 410, ((-7, 7), (-3, 9), (-4.5, 8)),
              glint, radius=.008, seed=1271)

    _sky("Deep slate-blue underwater distance", 15, ("#172C3B", "#405B6C", "#8AA2AE"),
         .16, height_range=(-10, 16), lateral=-.024)
    surface_mat = material("Rippling bright water surface seen from below", "#93AFB8", .2,
                           metallic=.45, transmission=.25, bump=.055, noise_scale=8, variation=.23)
    vertices, faces = [], []
    n = 40
    for j in range(n):
        for i in range(n):
            x, y = -22 + i * 44 / (n - 1), -8 + j * 38 / (n - 1)
            z = 8.6 + .10 * math.sin(x * 1.4 + y * .7) + .045 * math.sin(y * 2.7 - x)
            vertices.append((x, y, z))
    for j in range(n - 1):
        for i in range(n - 1):
            a = j * n + i
            faces.append((a, a + 1, a + n + 1, a + n))
    mesh("Undulating distant water surface", vertices, faces, surface_mat, smooth=True)
    haze("Slate water with sparse suspended scattering", (0, 1, 1), (42, 44, 36),
         .014, "#8197AD")
    world("#607487", .31)
    area("Last broad light through the upper-left surface", (-4.5, -3.5, 7), (0, 0, .7),
         1900, "#DCE8E5", 5)
    area("Cool reflective side edge", (4, 1.8, 4), (0, 0, .5),
         1700, "#A7CCE3", 3.5)
    area("Warm retained brass reflection", (-3.5, -4, .5), (0, 0, .8),
         850, "#E6D0A1", 3)
    for i, x in enumerate((-5.5, -4.25, -3.35)):
        spot("Narrow oblique surface shaft %d" % i, (x, .2 + i * .45, 8.1),
             (x + 4.8, 1.0, -4.3), 2400 + 450 * i,
             "#BED8DF", .075 + .025 * i, .5)
    camera((.1, -14.7, 3.15), (-.1, 0, .85), lens=49, fstop=2.3)
    return {
        "concept": "A private boundary, not a threat: a finely made old key sinks below the last "
                   "surface light while the cut black ribbon and tiny bubbles drift in the opposite direction.",
        "alt": "An ornate tarnished brass key with silver edging sinks diagonally through slate-blue "
               "water. Its open filigree bow, fluted shaft, collars, and genuinely notched teeth "
               "catch the final pale light. A detached, frayed black silk ribbon drifts upward "
               "beside tiny bubbles and slanting underwater light shafts. No people, hands, or human forms.",
        "title_position": "bottom",
        "title_color": "#E6E7E4",
        "exposure": .70,
    }


def _ground_z(x, y):
    return (2.08 + .11 * math.sin(x * 1.13) + .085 * math.sin(y * 1.7)
            - .008 * min(45, x * x + y * y) + .009 * max(-x - 4, 0)
            + .055 * noise.fractal(Vector((x * .75, y * .75, 3.7)), 1, 2, 3))


def _cliff_front(x):
    return -4.25 - .68 * math.sin(x * .63) - .23 * math.sin(x * 1.9) - .83 * max(0, -x - 5.2)


def _cliff_rear(x):
    return 5.6 + .65 * math.sin(x * .42) + 1.25 * max(0, -x - 7) + .4 * max(0, x - 11)


def _limestone_promontory(rng, strata, soil):
    columns, rows = 153, 66
    right_edge = 19.5
    width = right_edge + 38
    verts, faces = [], []
    for row in range(rows):
        t = row / (rows - 1)
        for i in range(columns):
            x = -38 + i * width / (columns - 1)
            y = _cliff_front(x) * (1 - t) + _cliff_rear(x) * t
            verts.append((x, y, _ground_z(x, y)))
    for row in range(rows - 1):
        for i in range(columns - 1):
            a = row * columns + i
            faces.append((a, a + 1, a + columns + 1, a + columns))
    mesh("Continuous headland earth extending beyond the left and rear frame", verts, faces, soil, smooth=True)

    verts, faces = [], []
    vertical = 49
    for row in range(vertical):
        depth = 39 * row / (vertical - 1)
        for i in range(columns):
            x = -38 + i * width / (columns - 1)
            edge_y = _cliff_front(x)
            erosion = (noise.fractal(Vector((x * .58, depth * .39, 6.1)), 1, 2, 4) * .60
                       + .32 * math.sin(depth * 1.1 + x * .36))
            y = edge_y + min(1, depth * .9) * erosion
            z = _ground_z(x, edge_y) - depth
            verts.append((x, y, z))
    for row in range(vertical - 1):
        for i in range(columns - 1):
            a = row * columns + i
            faces.append((a, a + columns, a + columns + 1, a + 1))
    obj = mesh("Organic limestone escarpment descending below the frame", verts, faces, smooth=True)
    for mat in strata:
        obj.data.materials.append(mat)
    for face in obj.data.polygons:
        x, y, z = (sum(verts[i][axis] for i in face.vertices) / len(face.vertices) for axis in range(3))
        band = .6 * math.sin(z * .45 + x * .14) + noise.noise(Vector((x * .19, y * .15, z * .24)))
        face.material_index = max(0, min(len(strata) - 1, int((band + 1.5) / 3 * len(strata))))
    verts, faces = [], []
    side_rows = 65
    for row in range(vertical):
        depth = 39 * row / (vertical - 1)
        for i in range(side_rows):
            y = (_cliff_front(right_edge)
                 + i * (_cliff_rear(right_edge) - _cliff_front(right_edge)) / (side_rows - 1))
            x = right_edge + min(1, depth) * .55 * noise.fractal(Vector((y * .4, depth * .4, 9.4)), 1, 2, 3)
            verts.append((x, y, _ground_z(right_edge, y) - depth))
    for row in range(vertical - 1):
        for i in range(side_rows - 1):
            a = row * side_rows + i
            faces.append((a, a + 1, a + side_rows + 1, a + side_rows))
    mesh("Receding unbroken side of the coastal headland", verts, faces, strata[1], smooth=True)
    verts, faces = [], []
    for row in range(vertical):
        depth = 39 * row / (vertical - 1)
        for i in range(columns):
            x = -38 + i * width / (columns - 1)
            edge_y = _cliff_rear(x)
            erosion = .45 * noise.fractal(Vector((x * .37, depth * .43, 16.7)), 1, 2, 3)
            verts.append((x, edge_y + min(1, depth) * erosion, _ground_z(x, edge_y) - depth))
    for row in range(vertical - 1):
        for i in range(columns - 1):
            a = row * columns + i
            faces.append((a, a + 1, a + columns + 1, a + columns))
    mesh("Far headland wall descending into the cool sea mist", verts, faces, strata[0], smooth=True)
    for i in range(18):
        x = rng.uniform(-9, 7.3)
        depth = rng.uniform(.8, 12)
        y = _cliff_front(x) + rng.uniform(-.35, .20)
        scale = rng.uniform(.85, 1.75)
        rock("Weather-rounded exposed limestone buttress",
             (x, y, _ground_z(x, y) - depth), (scale, scale * .6, scale * 1.9),
             rng.choice(strata), seed=1390 + i, detail=4)


def _living_tree(rng, origin, bark, leaf_mats):
    origin = Vector(origin)
    trunk = [Vector(p) + origin for p in (
        (0, 0, 0), (-.12, .02, .65), (.20, .08, 1.50), (.06, -.05, 2.45),
        (.58, .18, 3.35), (1.04, .35, 4.03), (.96, .42, 4.75), (1.35, .58, 5.50),
    )]
    _wood("Tree irregular fluted and crooked living trunk", trunk,
          [.55, .49, .43, .36, .31, .24, .16, .045], bark, 130)
    limbs = [
        ([(.09, .0, 2.16), (-.62, .2, 2.55), (-1.42, .3, 2.78),
          (-2.12, .45, 2.66), (-2.92, .65, 3.25), (-3.60, .75, 3.65)], .225, 4),
        ([(.52, .15, 3.27), (1.13, -.05, 3.55), (2.30, -.2, 3.80),
          (3.38, -.32, 4.15), (4.48, -.60, 4.50)], .265, 7),
        ([(1.02, .34, 4.02), (.40, .8, 4.90), (-.60, 1.1, 5.30),
          (-1.78, 1.6, 5.12), (-2.62, 1.8, 5.60)], .225, 7),
        ([(.96, .42, 4.75), (1.45, .65, 5.40), (1.25, .72, 6.30),
          (1.70, .98, 7.00)], .155, 5),
        ([(1.04, .35, 4.03), (1.90, 1.3, 4.45), (3.1, 2.0, 4.6),
          (3.80, 2.4, 5.2)], .198, 6),
        ([(.06, -.05, 2.45), (-.10, -.8, 3.05), (-.70, -1.5, 3.30),
          (-1.25, -1.9, 4.15)], .18, 4),
        ([(.96, .42, 4.75), (1.40, -.5, 5.1), (2.0, -1.15, 5.5),
          (2.65, -1.55, 5.35)], .145, 5),
    ]
    leaf_sites = []
    for index, (control, radius, count) in enumerate(limbs):
        control = [origin + Vector(p) for p in control]
        radii = [radius * (1 - .91 * i / (len(control) - 1)) for i in range(len(control))]
        samples = _wood("Tree uneven wind-shaped major bough %d" % index, control, radii, bark, index + 21)
        for j in range(count):
            at = rng.randrange(int(len(samples) * .37), len(samples) - 1)
            p = samples[at]
            tangent = (samples[min(at + 1, len(samples) - 1)] - samples[at - 1]).normalized()
            angle = rng.uniform(0, TAU)
            offset = tangent * .35 + Vector((math.cos(angle) * rng.uniform(.65, 1.05),
                                            math.sin(angle) * rng.uniform(.55, .95), rng.uniform(.35, .90)))
            q = p + offset
            _wood("Tree bent secondary limb",
                  [p, p + offset * .30 + Vector((0, 0, .12)),
                   p + offset * .72 + Vector((.08, -.06, .08)), q],
                  [.057, .039, .021, .010], bark, index * 10 + j)
            for k in range(3):
                a = angle + (k - 1) * rng.uniform(.9, 1.5)
                tip = q + Vector((math.cos(a) * rng.uniform(.28, .62),
                                  math.sin(a) * rng.uniform(.25, .57), rng.uniform(-.05, .42)))
                _taper("Tree naturally crooked terminal twig",
                       [q, q.lerp(tip, .52) + Vector((.02, .03, .10)), tip],
                       [.016, .008, .0025], bark)
                leaf_sites.append((tip, index))
    leaves = _Leaves("Deep green crown individually curved clustered leaves", leaf_mats)
    for site, branch_index in leaf_sites:
        count = 140 if branch_index == 0 else 230
        for i in range(count):
            angle = rng.uniform(0, TAU)
            radial = math.sqrt(rng.random())
            offset = Vector((math.cos(angle) * radial * .62,
                             math.sin(angle) * radial * .56, rng.uniform(-.34, .30)))
            p = site + offset
            direction = (math.cos(angle + .5), math.sin(angle + .5), rng.uniform(-.6, .5))
            index = rng.choices(range(len(leaf_mats)), weights=(3, 4, 4, 2, 1, 3, 1))[0]
            leaves.add(p, direction, rng.uniform(.080, .151), rng.uniform(.033, .061),
                       index, rng.uniform(-1.2, 1.2), cup=rng.uniform(.13, .27))
    leaves.finish()
    for i, (angle, length) in enumerate(((-2.8, 2.4), (-2.25, 1.7), (-1.35, 2.9),
                                       (-.55, 1.1), (.18, 2.6), (1.02, 1.5), (2.28, 2.0))):
        points = []
        for t in (0, .16, .38, .65, .82, 1):
            a = angle + .17 * math.sin(t * 4 + i)
            x = origin.x + math.cos(a) * length * t
            y = origin.y + math.sin(a) * length * t
            z = _ground_z(x, y) + .035 + .20 * (1 - t) ** 1.8
            if t == 0:
                z = origin.z + .24
            points.append((x, y, z))
        _wood("Irregular buttress root following the limestone", points,
              [.19, .17, .12, .063, .031, .006], bark, 38 + i)
        if i % 2 == 0:
            start = Vector(points[2])
            end = Vector(points[-1]) + Vector((.30 * math.cos(angle + 1), .35 * math.sin(angle + 1), 0))
            end.z = _ground_z(end.x, end.y) + .025
            _taper("Fine forked surface root", [start, start.lerp(end, .55), end], [.076, .043, .005], bark)
    return [site for site, _ in leaf_sites]


def _ferns(rng, origins, mats, stems):
    batch = _Leaves("Foreground ferns individually curved paired pinnae", mats)
    dew_positions = []
    for origin, size in origins:
        origin = Vector(origin)
        for frond in range(8):
            angle = frond * TAU / 8 + rng.uniform(-.2, .2)
            extent = size * rng.uniform(.68, 1.12)
            forward = Vector((math.cos(angle), math.sin(angle), 0))
            side = Vector((-math.sin(angle), math.cos(angle), 0))

            def point(t):
                return origin + forward * extent * t + Vector((0, 0, extent * (.90 * math.sin(t * 1.75) - .22 * t)))

            _taper("Fern arching central rachis", [point(t) for t in (0, .2, .4, .6, .8, 1)],
                   [.012 * size, .010 * size, .008 * size, .006 * size, .004 * size, .0015], stems)
            for j in range(15):
                t = .15 + j * .055
                width = extent * .24 * math.sin(math.pi * t) ** .7 * (1 - t * .5)
                p = point(t)
                for sign in (-1, 1):
                    direction = (side * sign + forward * .25 + Vector((0, 0, .08))).normalized()
                    center = p + direction * width * .63
                    batch.add(center, direction, width * .68, width * .19,
                              rng.randrange(len(mats)), .18 * sign, cup=.11)
                if j == 12 and frond % 3 == 0:
                    dew_positions.append(point(t))
    batch.finish()
    return dew_positions


def _meadow(rng, mats, flower_mats, stems):
    blades = _Leaves("Fine layered meadow grasses", mats)
    petals = _Leaves("Tiny ivory and buttercream wildflower petals", flower_mats)
    for i in range(3900):
        x, y = rng.uniform(-5.5, 5.5), rng.uniform(-4, 3.8)
        if ((x / 5.6) ** 2 + (y / 4) ** 2 > .94 or (x + 1.55) ** 2 + y * y < .65
                or y < _cliff_front(x) + .12):
            continue
        z = _ground_z(x, y)
        height = rng.uniform(.11, .42)
        blades.add((x, y, z + height * .48),
                   (rng.uniform(-.35, .35), rng.uniform(-.35, .35), 1),
                   height * .54, rng.uniform(.007, .020), rng.randrange(len(mats)),
                   rng.uniform(0, TAU), cup=.15)
    for i in range(63):
        x, y = rng.uniform(-4.6, 4.6), rng.uniform(-3.7, 2.4)
        if (x / 5.0) ** 2 + (y / 3.5) ** 2 > 1:
            continue
        z = _ground_z(x, y)
        top = Vector((x + rng.uniform(-.06, .06), y, z + rng.uniform(.22, .50)))
        _taper("Small meadow flower stem", [(x, y, z), (x, y, z + .15), top],
               [.006, .004, .0025], stems)
        for petal in range(5):
            angle = petal * TAU / 5 + i
            direction = Vector((math.cos(angle), math.sin(angle), .15))
            petals.add(top + direction * .035, direction, .055, .032,
                       i % len(flower_mats), cup=.28)
    blades.finish()
    petals.finish()


def _morning_cloud(name, loc, scale, seed):
    mat = bpy.data.materials.new(name + " soft illuminated vapor")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    volume = nodes.new("ShaderNodeVolumePrincipled")
    volume.inputs["Color"].default_value = rgba("#D4E8E4")
    volume.inputs["Anisotropy"].default_value = .35
    volume.inputs["Emission Color"].default_value = rgba("#D2E5DE")
    coords = nodes.new("ShaderNodeTexCoord")
    distance = nodes.new("ShaderNodeVectorMath")
    distance.operation = "DISTANCE"
    distance.inputs[1].default_value = (.5, .5, .5)
    links.new(coords.outputs["Generated"], distance.inputs[0])
    fade = nodes.new("ShaderNodeMapRange")
    fade.interpolation_type = "SMOOTHERSTEP"
    fade.inputs["From Min"].default_value = .16
    fade.inputs["From Max"].default_value = .50
    fade.inputs["To Min"].default_value = .09
    fade.inputs["To Max"].default_value = 0
    links.new(distance.outputs["Value"], fade.inputs["Value"])
    tex = nodes.new("ShaderNodeTexNoise")
    tex.noise_dimensions = "4D"
    tex.inputs["Scale"].default_value = 5.5
    tex.inputs["Detail"].default_value = 3
    tex.inputs["W"].default_value = seed
    links.new(coords.outputs["Generated"], tex.inputs["Vector"])
    density = nodes.new("ShaderNodeMath")
    density.operation = "MULTIPLY"
    links.new(fade.outputs["Result"], density.inputs[0])
    links.new(tex.outputs["Fac"], density.inputs[1])
    links.new(density.outputs[0], volume.inputs["Density"])
    glow = nodes.new("ShaderNodeMath")
    glow.operation = "MULTIPLY"
    glow.inputs[1].default_value = 1.4
    links.new(density.outputs[0], glow.inputs[0])
    links.new(glow.outputs[0], volume.inputs["Emission Strength"])
    links.new(volume.outputs["Volume"], output.inputs["Volume"])
    sphere(name, loc, scale, mat, segments=48, rings=24)


def _morning_sun(camera_position):
    center = Vector((-6.5, 40, 10.7))
    sunlight = material("Small warm sunrise disk", "#FFE8BA", 1,
                        emission="#FFF0CA", strength=5, variation=0)
    sphere("Restrained rising sun behind the right crown", center, .72,
           sunlight, segments=64, rings=32)
    halo = bpy.data.materials.new("Soft atmospheric aureole around sunrise")
    halo.use_nodes = True
    nodes, links = halo.node_tree.nodes, halo.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    transparent = nodes.new("ShaderNodeBsdfTransparent")
    glow = nodes.new("ShaderNodeEmission")
    glow.inputs["Color"].default_value = rgba("#FFDBA3")
    glow.inputs["Strength"].default_value = 1.3
    coords = nodes.new("ShaderNodeTexCoord")
    flatten = nodes.new("ShaderNodeVectorMath")
    flatten.operation = "MULTIPLY"
    flatten.inputs[1].default_value = (1, 1, 0)
    links.new(coords.outputs["Generated"], flatten.inputs[0])
    distance = nodes.new("ShaderNodeVectorMath")
    distance.operation = "DISTANCE"
    distance.inputs[1].default_value = (.5, .5, 0)
    links.new(flatten.outputs["Vector"], distance.inputs[0])
    fade = nodes.new("ShaderNodeMapRange")
    fade.interpolation_type = "SMOOTHERSTEP"
    fade.inputs["From Min"].default_value = .015
    fade.inputs["From Max"].default_value = .49
    fade.inputs["To Min"].default_value = .24
    fade.inputs["To Max"].default_value = 0
    links.new(distance.outputs["Value"], fade.inputs["Value"])
    mix = nodes.new("ShaderNodeMixShader")
    links.new(fade.outputs["Result"], mix.inputs[0])
    links.new(transparent.outputs[0], mix.inputs[1])
    links.new(glow.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs["Surface"])
    vertices = [(0, 0, 0)] + [(3.9 * math.cos(i * TAU / 96), 3.9 * math.sin(i * TAU / 96), 0)
                              for i in range(96)]
    obj = mesh("Feathered sunrise atmospheric halo", vertices,
               [(0, 1 + i, 1 + (i + 1) % 96) for i in range(96)], halo)
    normal = (Vector(camera_position) - center).normalized()
    obj.location = center - normal * .8
    obj.rotation_euler = normal.to_track_quat("Z", "Y").to_euler()
    light = bpy.data.lights.new("Low warm sunlight from the visible sunrise", "SUN")
    light.energy = .95
    light.angle = .065
    light.color = rgba("#FFE2AF")[:3]
    obj = bpy.data.objects.new("Low warm sunlight from the visible sunrise", light)
    bpy.context.collection.objects.link(obj)
    obj.location = center
    obj.rotation_euler = (Vector((0, 0, 5)) - center).to_track_quat("-Z", "Y").to_euler()
    _morning_cloud("High softly lit morning cloud ribbon", (-22, 48, 15.2), (14, 4, 1.15), 13.1)
    _morning_cloud("Far pale mint cirrus layer", (-32, 65, 19.5), (20, 4.5, 1.05), 13.7)
    _morning_cloud("Sunlit cloud fragment above the eastern coast", (-9, 57, 17.5), (12, 3, .85), 14.3)


def _planted_cliff_edge(mats, stone_mats, flower_mats, stems):
    rng = random.Random(138061)
    leaves = _Leaves("Uneven grasses and clover breaking the limestone lip", mats)
    petals = _Leaves("Sun-catching ivory flowers along the living cliff edge", flower_mats)
    for clump in range(74):
        x = -14 + clump * 32 / 73 + rng.uniform(-.17, .17)
        y = _cliff_front(x) + rng.uniform(.12, .75)
        for i in range(rng.randrange(34, 66)):
            xx, yy = x + rng.uniform(-.24, .24), y + rng.uniform(-.13, .32)
            height = rng.uniform(.15, .58)
            z = _ground_z(xx, yy)
            leaves.add((xx, yy, z + height * .47),
                       (rng.uniform(-.36, .36), rng.uniform(-.5, .16), 1),
                       height * .53, rng.uniform(.007, .019),
                       rng.randrange(len(mats)), rng.uniform(0, TAU), cup=.17)
        if clump % 3 == 0:
            scale = rng.uniform(.27, .69)
            rock("Lichen limestone gently interrupting the meadow edge",
                 (x, y, _ground_z(x, y) - .025), (scale * 1.15, scale * .70, scale * .32),
                 rng.choice(stone_mats), seed=1370 + clump, detail=3)
        if -5.5 < x < 6 and clump % 2 == 0:
            for bloom in range(3):
                xx, yy = x + rng.uniform(-.22, .22), y + rng.uniform(.14, .54)
                base = Vector((xx, yy, _ground_z(xx, yy)))
                top = base + Vector((.035, -.015, rng.uniform(.24, .48)))
                _taper("Small flowering stem catching the sunrise", [base, base.lerp(top, .5), top],
                       [.005, .0035, .002], stems)
                for j in range(5):
                    angle = TAU * j / 5 + bloom
                    direction = Vector((math.cos(angle), math.sin(angle), .13))
                    petals.add(top + direction * .035, direction, .054, .030,
                               bloom % len(flower_mats), cup=.23)
    leaves.finish()
    petals.finish()


def _alone_but_not_empty():
    rng = random.Random(131003)
    camera_position = (8.8, -23, 7.1)
    bark = _stratified("Tree living fissured warm grey bark", "#696253", (7, 7, .42), .14)
    strata = [_stratified("Morning limestone stratum %d" % i, color, (2, 2, 11), .17)
              for i, color in enumerate(("#86968D", "#657F77", "#A3ADA0", "#58736D", "#7D958B"))]
    soil = material("Damp mossy limestone topsoil", "#506D58", .94, bump=.12,
                    noise_scale=13, variation=.42)
    moss = _foliage_material("Dewy cushion moss", "#3D6339", .82)
    leaf_mats = [_foliage_material("Living canopy leaf %d" % i, color, .58)
                 for i, color in enumerate(("#1D472A", "#295B32", "#386D3C", "#477D48",
                                            "#5C8952", "#234D36", "#708E4C"))]
    fern_mats = [_foliage_material("Fern emerald pinna %d" % i, color, .58)
                 for i, color in enumerate(("#254B31", "#48763F", "#648C50", "#396446"))]
    for mat in leaf_mats + fern_mats + [moss]:
        shader = mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Coat Weight"].default_value = 0
        shader.inputs["Subsurface Weight"].default_value = .025
        shader.inputs["Specular IOR Level"].default_value = .23
    flower_mats = [_foliage_material("Meadow soft petal %d" % i, color, .5)
                   for i, color in enumerate(("#F0EDCA", "#E0E8C4", "#E8D899"))]
    for mat in flower_mats:
        shader = mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Emission Color"].default_value = rgba("#FFE6AD")
        shader.inputs["Emission Strength"].default_value = .085
    stems = material("Meadow living stems", "#6E8052", .65, bump=.015, variation=.15)
    _sky("Mint morning open atmosphere", 100, ("#91C8C1", "#B9DED4", "#E0EEE3"), .65)
    for i, (y, z, color) in enumerate((
        (27, 1.3, "#548D82"), (45, 4.5, "#81B5AD"), (68, 6.8, "#A7CEC3"),
    )):
        _ridge("Distant coastal headland %d" % i, y, z,
               material("Mint coastal ridge %d" % i, color, .92, variation=.12),
               1310 + i)
    _limestone_promontory(rng, strata, soil)
    for i in range(29):
        angle = rng.uniform(0, TAU)
        radial = rng.uniform(.55, .99)
        x, y = math.cos(angle) * 5.6 * radial, math.sin(angle) * 4.1 * radial
        z = _ground_z(x, y)
        scale = rng.uniform(.27, .88)
        rock("Natural fractured limestone on the rim", (x, y, z - scale * .25),
             (scale * 1.3, scale, scale * .76), rng.choice(strata), seed=1300 + i, detail=3)
        if i % 2 == 0:
            rock("Moss occupying a limestone hollow", (x - .09, y - .07, z + scale * .29),
                 (scale * .8, scale * .55, scale * .12), moss, seed=i + 100, detail=2)
    crack = material("Fine wet limestone fracture interior", "#536B55", .9, variation=.15)
    for i in range(13):
        x, y = rng.uniform(-4.1, 4.1), rng.uniform(-3, 2.7)
        points = []
        for j in range(6):
            xx, yy = x + .19 * j, y + .06 * math.sin(j * 2.1 + i)
            points.append((xx, yy, _ground_z(xx, yy) + .019))
        curve("Visible irregular limestone hairline", points, .013, crack, smooth=False)
    origin = (-1.55, .2, _ground_z(-1.55, .2))
    _living_tree(rng, origin, bark, leaf_mats)
    ferns = []
    for x, y, size in (
        (-3.7, -2.7, 1.03), (-2.9, -3.5, 1.08), (2.8, -3.2, 1.15), (4.1, -1.9, .88),
        (1.9, -2.8, .77), (-3.3, 1.8, .72), (2.4, 1.1, .64), (-1.9, -1.3, .56),
        (.6, -2.8, .53), (-4.6, -.9, .75), (4.4, .8, .66), (-2.4, 2.2, .62),
    ):
        ferns.append(((x, y, _ground_z(x, y) + .04), size))
    dew_positions = _ferns(rng, ferns, fern_mats, stems)
    _meadow(rng, fern_mats, flower_mats, stems)
    _planted_cliff_edge(fern_mats, strata, flower_mats, stems)
    _morning_sun(camera_position)
    dew = material("Clear morning dew drops", "#D4E7D0", .06, transmission=.85,
                   metallic=.12, variation=0)
    dew.node_tree.nodes.get("Principled BSDF").inputs["IOR"].default_value = 1.333
    for i, p in enumerate(dew_positions):
        sphere("Fern morning dew highlight", p + Vector((0, 0, .009)),
               rng.uniform(.011, .023), dew, segments=16, rings=8)
    pollen = material("Sparse sunlit meadow pollen", "#E9E2BA", .45,
                      emission="#DBCFA3", strength=.12, variation=0)
    particles("Sparse morning airborne pollen", 150, ((-6, 6), (-2, 5), (2.6, 9.5)),
              pollen, radius=.012, seed=1367)
    haze("Mint morning aerial perspective", (0, 24, 9), (125, 145, 54),
         .005, "#BDDAD9")
    haze("Sea of low mint cloud beyond the cliff", (0, 40, 0), (115, 80, 6),
         .014, "#BCD9DA", noise_scale=1.35)
    haze("Cloud bank beyond the green promontory", (-15, 24, -.3), (44, 42, 4),
         .010, "#C3DEDC", noise_scale=1.3)
    world("#C2DADC", .40)
    area("Golden morning rim behind the right canopy", (-1.0, 10, 13), (-.5, 0, 6.7),
         4100, "#FFDC9A", 4.2)
    area("Soft mint sky opening toward camera", (2, -8, 10), (0, 0, 5),
         1700, "#D2E5E5", 10)
    area("Pale coastal reflected rim light", (8, 3, 11), (0, 0, 4),
         1700, "#CDE7E0", 6)
    for i in range(3):
        spot("Broken sunshaft through the canopy %d" % i,
             (-1.8 + i * .65, 9.1 + i * .25, 12.6),
             (-2.5 + i * .9, -4, 2.0), (1800, 1200, 1000)[i],
             "#FFE5AB", .21 + i * .025, .75)
    camera(camera_position, (-.25, .5, 4.65), lens=54, fstop=9)
    return {
        "concept": "Abundance without an audience: a crooked, asymmetrical living tree on a continuous "
                   "limestone headland, its emerald canopy edged by a small golden sunrise over mint coastal mist.",
        "alt": "A lush solitary tree spreads thousands of distinct green leaves above a sunlit "
               "limestone cliff. Its exposed roots grip cracked rock among dewy ferns, grasses, "
               "moss and tiny pale wildflowers. A small bright sun and soft cloud layers rise behind "
               "the right canopy, casting amber leaf rims and shafts through cool mint coastal mist.",
        "title_position": "bottom",
        "title_color": "#EFEEDA",
        "exposure": .64,
    }


def build(track_id):
    builders = {11: _almost_us, 12: _dont_look_for_me, 13: _alone_but_not_empty}
    if track_id not in builders:
        raise ValueError("scenes_after builds only tracks 11, 12 and 13")
    before = set(bpy.context.scene.objects)
    config = builders[track_id]()
    inventory = {}
    for obj in set(bpy.context.scene.objects) - before:
        if obj.type not in {"MESH", "CURVE", "LIGHT", "CAMERA"}:
            raise RuntimeError("Unexpected object type in people-free scene: " + obj.type)
        inventory[obj.type] = inventory.get(obj.type, 0) + 1
        obj["origin"] = "Original authored procedural geometry; no imported assets or human forms."
    semantic_inventory = {
        11: "masonry, geology, wisteria, ivy, moss, waterfall, clouds, light, camera",
        12: "ornamental key, detached silk, water surface, air bubbles, particles, light, camera",
        13: "living tree, roots, leaves, limestone, soil, ferns, grasses, wildflowers, dew, mist, light, camera",
    }
    bpy.context.scene["cover_primitive_inventory"] = json.dumps(inventory, sort_keys=True)
    bpy.context.scene["cover_semantic_inventory"] = semantic_inventory[track_id]
    bpy.context.scene["cover_has_people"] = False
    bpy.context.scene["cover_reserved_bottom_fraction"] = .20
    return config
