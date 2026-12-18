"""Original 256px scene drawings; title typography is composed separately at export size."""

import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SIZE = 256
LAYER_NAMES = ["distance", "architecture", "subject", "materials", "water", "light", "foreground"]
ORDERED = (np.array([[0, 8, 2, 10], [12, 4, 14, 6],
                     [3, 11, 1, 9], [15, 7, 13, 5]]) + .5) / 16


def dithered(values, levels=24):
    y, x = np.indices(values.shape[:2])
    threshold = ORDERED[y % 4, x % 4]
    if values.ndim == 3:
        threshold = threshold[:, :, None]
    return np.floor(np.clip(values, 0, 1) * levels + threshold) / levels


def blend(a, b, amount):
    return tuple(round(x * (1 - amount) + y * amount) for x, y in zip(a, b))


class Scene:
    def __init__(self, song, index):
        self.song = song
        self.rng = random.Random(1907 + index * 379)
        dark, mid, accent, warm = [tuple(bytes.fromhex(c)) for c in song["palette"]]
        self.palette = []
        for a, b in [(blend(dark, (1, 4, 11), .7), accent), (dark, warm),
                     (dark, (179, 189, 181)), (mid, (235, 251, 218))]:
            self.palette.extend(blend(a, b, t / 15) for t in range(16))
        self.layers = {name: Image.new("RGBA", (SIZE, SIZE)) for name in LAYER_NAMES}
        self.use("distance")
        y, x = np.mgrid[:SIZE, :SIZE]
        distance = np.hypot((x - 133) / 170, (y - 106) / 172)
        self.tone(np.clip(1 - distance, 0, 1), self.c(0), self.c(6))
        # Keep the existing masonry/weathering sequence independent of this new gradient.
        for _ in range(SIZE * SIZE):
            self.rng.random()

    def c(self, index):
        return self.palette[max(0, min(63, int(index)))]

    def use(self, name):
        self.current = name
        self.draw = ImageDraw.Draw(self.layers[name])
        return self

    def rect(self, box, color, outline=None, width=1):
        self.draw.rectangle(tuple(round(v) for v in box), fill=self.c(color) if color is not None else None,
                            outline=self.c(outline) if outline is not None else None, width=width)

    def line(self, points, color, width=1):
        self.draw.line([(round(x), round(y)) for x, y in points], fill=self.c(color), width=width)

    def polygon(self, points, color):
        self.draw.polygon([(round(x), round(y)) for x, y in points], fill=self.c(color))

    def ellipse(self, box, color=None, outline=None, width=1):
        self.draw.ellipse(tuple(round(v) for v in box), fill=self.c(color) if color is not None else None,
                          outline=self.c(outline) if outline is not None else None, width=width)

    def dot(self, x, y, color):
        if 0 <= round(x) < SIZE and 0 <= round(y) < SIZE:
            self.draw.point((round(x), round(y)), fill=self.c(color))

    def texture(self, box, colors, count, strokes=False):
        x0, y0, x1, y1 = box
        for _ in range(count):
            x = self.rng.randint(x0, x1)
            y = self.rng.randint(y0, y1)
            color = self.rng.choice(colors)
            if strokes:
                self.line([(x, y), (min(x1, x + self.rng.randint(1, 5)), y)], color)
            else:
                self.dot(x, y, color)

    def arch(self, cx, cy, rx, ry, bottom, color):
        points = [(cx - rx, bottom)]
        points.extend((cx + math.cos(a) * rx, cy + math.sin(a) * ry)
                      for a in np.linspace(math.pi, math.pi * 2, 120))
        points.append((cx + rx, bottom))
        self.polygon(points, color)

    def masonry_arch(self, cx, cy, rx, ry, thickness, bottom, lit=10):
        self.arch(cx, cy, rx, ry, bottom, lit - 4)
        for row, y in enumerate(range(round(cy), bottom, 9)):
            for side in [-1, 1]:
                x = round(cx + side * rx)
                left, right = sorted([x, x - side * thickness])
                self.rect((left, y, right, y + 7), lit - 3 + row % 3)
                self.line([(left, y), (right, y)], lit)
        for i in range(25):
            a, b = math.pi + i * math.pi / 25, math.pi + (i + 1) * math.pi / 25
            points = [(cx + math.cos(t) * xr, cy + math.sin(t) * yr)
                      for t, xr, yr in [(a, rx, ry), (b, rx, ry), (b, rx - thickness, ry - thickness),
                                       (a, rx - thickness, ry - thickness)]]
            self.polygon(points, lit - 3 + i % 3)
            self.line([points[0], points[-1]], lit - 6)
            self.line([points[0], points[1]], lit)
        self.arch(cx, cy, rx - thickness, ry - thickness, bottom, 1)

    def bricks(self, box, base=6, mortar=2):
        x0, y0, x1, y1 = box
        self.rect(box, mortar)
        for row, y in enumerate(range(y0, y1, 12)):
            for x in range(x0 - (row % 2) * 13, x1, 27):
                left, right = max(x0, x), min(x1, x + 24)
                if left >= right:
                    continue
                level = base + self.rng.choice([-1, 0, 0, 1])
                self.rect((left, y + 1, right, min(y + 10, y1)), level)
                self.line([(left, y + 1), (right, y + 1)], level + 2)
                if right - left > 10:
                    self.line([(left + 3, y + 8), (left + 8, y + 8)], level - 1)

    def pipe(self, x, y0, y1, width=9):
        for dx in range(width):
            color = 34 + round(9 * math.sin(math.pi * dx / width))
            self.line([(x + dx, y0), (x + dx, y1)], color)
        for y in range(y0 + 16, y1, 33):
            self.rect((x - 2, y, x + width + 1, y + 4), 35)
            self.line([(x - 2, y), (x + width, y)], 46)
            self.dot(x - 1, y + 2, 56)
        self.line([(x + 2, y0), (x + 2, y1)], 7)

    def glow(self, x, y, rx, ry, peak=10, floor=1):
        py, px = np.mgrid[:SIZE, :SIZE]
        falloff = np.exp(-3 * (((px - x) / rx) ** 2 + ((py - y) / ry) ** 2))
        # Interpolate colors, not indices across the four unrelated material ramps.
        self.tone(falloff, self.c(floor), self.c(peak))

    def tone(self, amount, dark, light, mask=None):
        amount = dithered(amount)[:, :, None]
        rgb = np.array(dark) * (1 - amount) + np.array(light) * amount
        pixels = np.asarray(self.layers[self.current]).copy()
        region = np.ones((SIZE, SIZE), dtype=bool) if mask is None else mask
        pixels[region, :3] = np.round(rgb[region]).astype("uint8")
        pixels[region, 3] = 255
        self.layers[self.current] = Image.fromarray(pixels)
        self.use(self.current)

    def mist(self, coverage, color, strength):
        overlay = Image.new("RGBA", (SIZE, SIZE), (*self.c(color), 0))
        alpha = np.round(dithered(coverage) * strength * 255).astype("uint8")
        overlay.putalpha(Image.fromarray(alpha))
        self.layers[self.current] = Image.alpha_composite(self.layers[self.current], overlay)
        self.use(self.current)

    def haze(self, x, y, rx, ry, color=61, strength=.15):
        py, px = np.mgrid[:SIZE, :SIZE]
        self.mist(np.exp(-3 * (((px - x) / rx) ** 2 + ((py - y) / ry) ** 2)),
                  color, strength)

    def beam(self, start, end, near, far, color=61, strength=.17):
        py, px = np.mgrid[:SIZE, :SIZE]
        dx, dy = end[0] - start[0], end[1] - start[1]
        length = math.hypot(dx, dy)
        along = ((px - start[0]) * dx + (py - start[1]) * dy) / length
        across = ((px - start[0]) * dy - (py - start[1]) * dx) / length
        t = np.clip(along / length, 0, 1)
        width = near * (1 - t) + far * t
        coverage = np.exp(-2.8 * (across / width) ** 2) * (1 - t * .6)
        coverage *= (along >= 0) & (along <= length)
        self.mist(coverage, color, strength)

    def shaded_ellipse(self, box, dark, light, inward=True):
        left, top, right, bottom = box
        y, x = np.mgrid[:SIZE, :SIZE]
        radius = np.hypot((x - (left + right) / 2) / ((right - left) / 2),
                          (y - (top + bottom) / 2) / ((bottom - top) / 2))
        amount = np.clip(1 - radius if inward else radius ** 3, 0, 1)
        self.tone(amount, self.c(dark), self.c(light), radius <= 1)

    def rod(self, x, y, dx, dy, warm=False):
        self.line([(x, y), (x + dx, y + dy)], 23 if warm else 6, 7)
        self.line([(x, y), (x + dx, y + dy)], 28 if warm else 11, 4)
        self.line([(x, y), (x + dx, y + dy)], 62, 2)
        self.ellipse((x - 2, y - 2, x + 2, y + 2), 63)
        self.line([(x + dx - 2, y + dy), (x + dx + 1, y + dy)], 42)

    def ripples(self, cx, cy, rx=16, count=5, color=9):
        for i in range(count):
            w, h = rx + i * 8, 2 + i * 2
            mask = Image.new("L", (SIZE, SIZE))
            draw = ImageDraw.Draw(mask)
            for a, b in [(16 + i * 7, 69 + i * 5), (111, 151 - i * 3),
                         (194 + i * 4, 244), (283, 328 - i * 3)]:
                draw.arc((cx - w, cy - h, cx + w, cy + h), a, b, fill=255)
            coverage = np.asarray(mask.filter(ImageFilter.GaussianBlur(.45))) / 255
            self.mist(coverage, color, .62 / (1 + i * .25))

    def water(self, horizon=174, lightx=128, base=2):
        self.use("water")
        y, x = np.mgrid[:SIZE, :SIZE]
        self.tone(np.clip((256 - y) / (256 - horizon), 0, 1),
                  self.c(base), self.c(base + 2), y >= horizon)
        for _ in range(390):
            y = self.rng.randint(horizon, 240)
            x = self.rng.randint(0, 255)
            distance = abs(x - lightx) / (18 + (y - horizon) * .9)
            if distance < 1 and self.rng.random() < .6:
                level = self.rng.randint(7, 11)
            else:
                level = self.rng.randint(base + 1, base + 3)
            self.line([(x, y), (min(255, x + self.rng.randint(2, 10)), y)], level)

    def debris(self, floor=194):
        self.use("foreground")
        for x, r in [(8, 22), (240, 32), (23, 12), (221, 9)]:
            y = floor + self.rng.randint(-3, 15)
            self.polygon([(x - r, y + 8), (x - r // 2, y - 5), (x + r // 3, y - 2),
                          (x + r, y + 10), (x + r, 256), (x - r, 256)], 0)
            self.line([(x - r // 2, y - 5), (x + r // 3, y - 2)], 5)


def anticipation(s):
    s.use("architecture").bricks((0, 0, 255, 214), 5, 1)
    for rx, ry, t, cy, lit in [(108, 96, 15, 133, 10), (73, 68, 10, 138, 9),
                               (45, 45, 7, 143, 8), (24, 28, 4, 146, 7)]:
        s.masonry_arch(136, cy, rx, ry, t, 214, lit)
    s.use("materials").pipe(13, 34, 207, 10)
    s.pipe(232, 0, 184, 7)
    s.water(191, 143, 1)
    s.use("foreground")
    s.polygon([(0, 211), (119, 170), (122, 175), (26, 256), (0, 256)], 3)
    s.line([(0, 211), (120, 171)], 7)
    s.polygon([(256, 203), (155, 173), (153, 178), (236, 256), (256, 256)], 2)
    s.line([(255, 203), (155, 173)], 8)
    s.use("light").haze(143, 198, 32, 14, 61, .10)
    s.rod(134, 199, 17, -2)
    s.ripples(143, 202, 12, 3, 10)
    for y, x0, x1 in [(205, 134, 144), (209, 139, 152), (215, 137, 145)]:
        s.line([(x0, y), (x1, y)], 8)
    s.use("materials")
    for x, y in [(47, 139), (63, 89), (200, 110)]:
        s.line([(x, y), (x - 2, y + 13)], 4)


def dismay(s):
    s.use("distance").glow(132, 22, 105, 87, 44, 33)
    s.use("architecture")
    s.polygon([(0, 0), (106, 0), (87, 49), (46, 73), (0, 86)], 38)
    s.polygon([(157, 0), (256, 0), (256, 132), (211, 79), (175, 59)], 34)
    s.line([(0, 73), (49, 60), (80, 35), (95, 0)], 45, 2)
    s.line([(165, 0), (177, 44), (223, 67), (256, 106)], 40, 2)
    s.use("subject")
    for x, y, r in [(85, 100, 21), (175, 117, 29), (143, 62, 12), (57, 150, 10), (207, 168, 8)]:
        points = [(x - r, y - 4), (x + r // 2, y - r), (x + r, y + 5), (x - r // 2, y + r)]
        s.polygon(points, 37)
        s.polygon([points[0], points[1], (x, y), points[3]], 42)
        s.line([points[0], points[1]], 47)
        s.line([(x - 3, y - 6), (x + 4, y), (x, y + 6)], 34)
    s.use("materials")
    for _ in range(32):
        x, y = s.rng.randint(12, 241), s.rng.randint(40, 199)
        s.line([(x, y), (x - 3, y + s.rng.randint(3, 10))], 38)
    s.water(214, 131, 0)
    s.use("light").rod(125, 133, 12, 20, True)
    s.ripples(133, 223, 13, 4, 8)


def vulnerability(s):
    s.use("architecture")
    for rx, ry, t, lit in [(116, 114, 8, 6), (87, 90, 6, 5), (61, 66, 4, 4)]:
        s.masonry_arch(161, 153, rx, ry, t, 249, lit)
    s.use("materials").pipe(25, 0, 166, 5)
    s.polygon([(202, 99), (256, 88), (256, 97), (205, 109)], 37)
    s.line([(202, 99), (255, 88)], 44)
    s.polygon([(221, 65), (256, 59), (256, 64), (224, 71)], 34)
    s.water(206, 89, 0)
    s.use("foreground").polygon([(0, 177), (61, 156), (90, 162), (99, 178), (88, 240), (0, 256)], 0)
    s.line([(0, 177), (61, 156), (90, 162)], 7)
    s.line([(18, 181), (42, 174), (48, 179)], 3)
    s.line([(64, 185), (71, 198), (67, 213)], 2)
    s.line([(32, 165), (32, 142), (48, 140), (55, 144)], 36, 2)
    s.line([(47, 162), (47, 141)], 35, 2)
    s.line([(32, 142), (48, 140)], 43)
    s.line([(88, 163), (82, 166), (85, 171)], 5)
    s.use("light").rod(65, 153, 14, 3)
    s.ripples(79, 217, 19, 2, 5)


def delight(s):
    s.use("architecture").bricks((0, 0, 255, 217), 3, 1)
    s.masonry_arch(129, 121, 87, 97, 12, 219, 8)
    s.rect((0, 220, 255, 255), 1)
    s.line([(0, 221), (255, 221)], 3)
    s.use("distance").glow(128, 111, 103, 96, 9, 1)
    s.use("subject")
    s.polygon([(55, 165), (133, 197), (133, 230), (54, 197)], 35)
    s.polygon([(133, 197), (204, 165), (204, 195), (133, 230)], 33)
    s.line([(59, 184), (133, 214), (200, 181)], 32)
    s.line([(95, 199), (95, 213)], 32)
    s.line([(166, 198), (166, 210)], 32)
    s.line([(59, 199), (127, 226)], 39)
    s.polygon([(54, 144), (124, 114), (204, 145), (133, 178)], 26)
    s.polygon([(54, 144), (133, 178), (133, 198), (55, 167)], 20)
    s.polygon([(133, 178), (204, 145), (204, 166), (133, 198)], 6)
    s.polygon([(62, 140), (124, 118), (193, 146), (131, 173)], 1)
    s.line([(55, 143), (124, 115), (204, 145)], 31, 2)
    s.line([(57, 165), (131, 196), (201, 165)], 23)
    s.line([(56, 169), (133, 200), (203, 168)], 1, 2)
    s.use("materials").rect((116, 180, 130, 188), 27)
    for x, y in [(61, 148), (66, 165), (190, 157), (140, 181)]:
        s.rect((x, y, x + 3, y + 3), 30)
    s.use("subject").line([(99, 148), (145, 132)], 0, 6)
    s.use("light").haze(123, 137, 51, 28, 61, .15)
    s.rod(97, 142, 45, -14)
    s.debris(219)


def curiosity(s):
    s.use("architecture").bricks((0, 0, 255, 212), 21, 16)
    s.use("materials").pipe(20, 0, 210, 9)
    s.line([(41, 130), (41, 60), (97, 60)], 29, 2)
    s.line([(85, 50), (98, 60), (86, 69)], 30, 2)
    s.rect((0, 204, 255, 210), 35)
    s.line([(0, 204), (255, 204)], 44)
    s.use("subject")
    s.polygon([(57, 188), (215, 185), (228, 194), (57, 198)], 36)
    s.polygon([(57, 198), (228, 194), (228, 200), (57, 203)], 33)
    s.line([(59, 198), (226, 194)], 44)
    for x in [82, 192]:
        s.polygon([(x, 199), (x + 17, 199), (x, 211)], 34)
        s.line([(x, 200), (x + 14, 200), (x, 210), (x, 200)], 42)
    s.rect((63, 95, 219, 190), 16)
    s.rect((67, 91, 215, 185), 26)
    s.rect((70, 94, 212, 182), 6)
    s.rect((77, 101, 205, 165), 27)
    s.rect((80, 105, 202, 119), 30)
    s.rect((80, 124, 202, 164), 1)
    for cx in [104, 177]:
        s.ellipse((cx - 17, 127, cx + 17, 161), 43)
        s.ellipse((cx - 14, 130, cx + 14, 158), 1)
        s.ellipse((cx - 7, 137, cx + 7, 151), 28)
        s.ellipse((cx - 3, 141, cx + 3, 147), 1)
        for a in np.linspace(0, math.pi * 2, 6, endpoint=False):
            s.line([(cx + math.cos(a) * 8, 144 + math.sin(a) * 8),
                    (cx + math.cos(a) * 12, 144 + math.sin(a) * 12)], 46, 2)
    s.rect((122, 137, 159, 150), 34)
    s.line([(123, 138), (158, 138)], 42)
    s.polygon([(106, 169), (178, 169), (189, 182), (94, 182)], 35)
    s.use("materials")
    for x in [73, 207]:
        for y in [97, 176]:
            s.ellipse((x - 1, y - 1, x + 2, y + 2), 46)
            s.dot(x, y, 1)
    s.line([(85, 111), (102, 111)], 21, 2)
    s.line([(85, 115), (129, 115)], 24)
    s.texture((77, 169, 90, 176), [7, 5, 27], 12, True)
    s.use("foreground").line([(47, 211), (59, 218), (84, 215), (95, 222)], 24)
    s.line([(47, 212), (58, 219), (83, 216), (95, 223)], 17)
    s.use("water").ellipse((127, 217, 222, 231), 1)
    s.ripples(177, 225, 15, 2, 5)


def determination(s):
    s.use("architecture")
    s.polygon([(0, 0), (93, 0), (62, 240), (0, 256)], 34)
    s.polygon([(167, 0), (256, 0), (256, 256), (198, 240)], 33)
    for y in range(15, 241, 15):
        left = round(93 - y * .13)
        right = round(167 + y * .13)
        s.line([(0, y + 9), (left, y)], 37)
        s.line([(right, y), (255, y + 7)], 36)
        s.line([(left // 2 + (y % 3) * 3, y + 5), (left // 2 + (y % 3) * 3, y + 16)], 32)
    s.use("distance").glow(130, 31, 62, 110, 58, 2)
    s.use("subject")
    s.polygon([(106, 17), (152, 17), (146, 50), (112, 50)], 36)
    s.polygon([(111, 20), (148, 20), (141, 45), (117, 45)], 62)
    for y in [83, 145, 213]:
        delta = (y - 48) * .20
        left, right = 117 - delta, 142 + delta
        s.line([(93 - y * .13, y + 2), (left, y + 2)], 34, 4)
        s.line([(right, y + 2), (167 + y * .13, y + 2)], 34, 4)
        s.line([(93 - y * .13, y), (left, y)], 44)
        s.line([(right, y), (167 + y * .13, y)], 43)
    s.line([(118, 43), (80, 233)], 35, 5)
    s.line([(141, 43), (179, 233)], 35, 5)
    s.line([(117, 43), (79, 233)], 44)
    s.line([(141, 43), (179, 233)], 43)
    for i in range(19):
        t = i / 18
        y = 48 + 179 * t / (2.8 - 1.8 * t)
        delta = (y - 48) * .20
        thickness = 2 if y < 117 else 3
        if i == 15:
            s.line([(117 - delta, y), (124, y + 2)], 36, thickness)
            s.line([(117 - delta, y - 1), (124, y + 1)], 44)
            s.line([(143, y), (142 + delta, y)], 36, thickness)
            s.line([(144, y - 1), (142 + delta, y - 1)], 44)
        else:
            s.line([(117 - delta, y), (142 + delta, y)], 36, thickness)
            s.line([(117 - delta, y - 1), (142 + delta, y - 1)], 44)
        s.dot(118 - delta, y + 1, 46)
    s.rect((74, 232, 85, 236), 34)
    s.rect((174, 232, 185, 236), 34)
    s.use("materials").pipe(7, 0, 256, 7)
    for x, y in [(109, 88), (150, 103), (99, 141), (165, 168)]:
        s.line([(x, y), (x + 2, y - 5)], 47)
    s.line([(164, 159), (174, 162), (174, 167)], 42, 2)
    s.ellipse((171, 164, 177, 170), outline=44)
    s.use("light").haze(174, 174, 24, 32, 61, .10)
    s.rod(174, 170, -1, 12)
    s.texture((112, 56, 150, 130), [8, 24, 37], 22)
    s.debris(230)


def loss(s):
    s.use("architecture").bricks((0, 0, 255, 230), 35, 32)
    s.rect((0, 224, 255, 255), 32)
    s.line([(0, 225), (255, 225)], 35)
    s.use("subject")
    for x in [100, 179]:
        s.rect((x, 200, x + 8, 225), 36)
        s.line([(x + 1, 207), (x + 1, 224)], 42)
    s.rect((90, 44, 198, 207), 42)
    s.rect((95, 48, 193, 203), 33)
    s.rect((101, 54, 188, 200), 0)
    s.line([(193, 49), (193, 201)], 47)
    s.line([(103, 106), (188, 106)], 42, 2)
    s.line([(103, 169), (188, 169)], 42, 2)
    s.polygon([(90, 44), (44, 69), (44, 212), (90, 206)], 37)
    s.line([(90, 44), (44, 69), (44, 212), (90, 206)], 45)
    for y in range(82, 110, 6):
        s.line([(53, y), (80, y - 14)], 32, 2)
        s.line([(53, y + 2), (80, y - 12)], 40)
    s.rect((78, 138, 82, 153), 26)
    s.line([(79, 139), (79, 149)], 31)
    s.use("materials")
    s.rect((117, 64, 156, 78), 36)
    s.rect((122, 68, 136, 69), 43)
    s.rect((142, 68, 152, 69), 43)
    s.line([(115, 158), (121, 145), (158, 145), (167, 158)], 21, 4)
    s.rect((129, 150, 157, 165), 39)
    for r, tint in [(11, 26), (8, 21)]:
        s.ellipse((145 - r, 157 - r, 145 + r, 157 + r), tint)
    s.shaded_ellipse((139, 151, 151, 163), 27, 31)
    s.dot(143, 154, 61)
    s.texture((92, 46, 187, 48), [23, 34, 41], 43)
    s.texture((46, 202, 86, 205), [33, 42, 23], 24, True)
    s.use("water").ellipse((99, 226, 196, 239), 33)
    s.ripples(144, 233, 23, 2, 5)
    s.debris(237)


def courage(s):
    s.use("architecture")
    s.masonry_arch(203, 136, 113, 100, 10, 256, 22)
    s.masonry_arch(203, 148, 75, 72, 7, 256, 20)
    s.use("distance").glow(102, 139, 100, 94, 24, 16)
    s.use("light")
    s.beam((115, 140), (256, 139), 9, 63, 61, .26)
    s.haze(115, 140, 31, 37, 61, .16)
    s.use("subject")
    for x in [72, 94]:
        s.rect((x, 156, x + 6, 172), 35)
        s.line([(x, 171), (x + 8, 171)], 43)
    s.line([(65, 128), (41, 137), (66, 157)], 35, 8)
    s.line([(66, 126), (40, 137)], 44, 2)
    s.rect((61, 119, 103, 162), 20)
    s.rect((64, 122, 104, 157), 24)
    s.line([(65, 122), (100, 122)], 29, 2)
    for x, ry, tint in [(104, 27, 35), (109, 25, 44), (112, 21, 20)]:
        s.ellipse((x - 9, 140 - ry, x + 9, 140 + ry), tint)
    s.shaded_ellipse((106, 122, 122, 158), 29, 63)
    s.use("materials")
    for y in range(123, 154, 5):
        s.line([(73, y), (87, y)], 21)
    s.rect((67, 113, 78, 118), 40)
    s.use("foreground")
    s.polygon([(0, 195), (58, 173), (113, 173), (144, 183),
               (255, 179), (255, 256), (0, 256)], 1)
    s.line([(0, 195), (58, 173), (113, 173), (144, 183)], 23)
    s.ellipse((103, 199, 179, 218), 17)
    s.ripples(129, 209, 18, 2, 6)


def resilience(s):
    s.use("architecture")
    for r, tint in [(103, 35), (99, 41), (93, 24)]:
        s.ellipse((136 - r, 117 - r, 136 + r, 117 + r), tint)
    s.shaded_ellipse((47, 28, 225, 206), 0, 7, inward=False)
    for angle in np.linspace(0, math.pi * 2, 20, endpoint=False):
        x, y = 136 + math.cos(angle) * 96, 117 + math.sin(angle) * 96
        s.rect((x - 2, y - 2, x + 2, y + 2), 45)
        s.dot(x + 1, y + 1, 21)
    s.use("materials").pipe(7, 0, 197, 12)
    for y in range(85, 137, 6):
        s.line([(8, y), (20, y)], 35)
    s.water(166, 170, 2)
    s.use("water")
    for i in range(9):
        for left, right in [(i * 13 % 47, 72 + i * 3), (119 + i * 2, 230 - i * 3)]:
            points = [(x, 175 + i * 5 + math.sin(x / 27 + i * .6) * 2)
                      for x in range(left, right, 2)]
            s.line(points, 4 + i % 3)
    s.use("light").haze(170, 176, 36, 15, 61, .12)
    s.rod(160, 176, 19, -2)
    s.ripples(170, 181, 17, 3, 8)
    s.debris(236)


def hope(s):
    s.use("architecture")
    s.masonry_arch(130, 101, 112, 88, 12, 256, 6)
    s.masonry_arch(130, 104, 88, 77, 9, 256, 5)
    s.use("subject")
    s.ellipse((71, 17, 185, 60), 35)
    s.ellipse((75, 18, 181, 54), 44)
    s.ellipse((81, 21, 175, 49), 61)
    s.draw.arc((76, 20, 180, 57), 0, 180, fill=s.c(37), width=3)
    s.use("light").haze(128, 36, 64, 37, 61, .17)
    for start, end, near, far, strength in [
        ((104, 47), (66, 215), 4, 16, .15),
        ((130, 47), (121, 218), 6, 24, .22),
        ((153, 46), (186, 209), 4, 16, .13),
    ]:
        s.beam(start, end, near, far, 61, strength)
    s.use("foreground")
    for x, end in [(13, 108), (43, 139), (68, 75), (204, 140), (231, 101), (250, 154)]:
        points = [(x, 0), (x - 8, 31), (x + 3, 47), (x - 10, end)]
        s.line(points, 17, 6)
        s.line(points, 24, 2)
        s.line([(x - 4, 43), (x + 15, 66), (x + 11, 88)], 23)
    s.polygon([(0, 225), (73, 203), (113, 217), (175, 202), (255, 193), (255, 256), (0, 256)], 1)
    s.line([(112, 217), (175, 202), (255, 193)], 5)
    s.line([(155, 210), (155, 170)], 10, 2)
    s.polygon([(155, 191), (138, 174), (133, 173), (134, 184), (155, 196)], 7)
    s.polygon([(155, 185), (174, 164), (185, 161), (182, 174), (155, 192)], 13)
    s.line([(157, 186), (179, 166)], 60)
    s.use("light").texture((86, 61, 179, 158), [25, 8, 27], 33)


def relief(s):
    s.use("distance")
    y, x = np.mgrid[:SIZE, :SIZE]
    s.tone(np.clip(y / 192, 0, 1), s.c(49), s.c(58))
    s.haze(187, 58, 35, 35, 62, .18)
    s.ellipse((181, 52, 193, 64), 62)
    for x, y, w in [(25, 59, 63), (161, 108, 53), (-17, 94, 47)]:
        s.ellipse((x, y, x + w, y + 13), 61)
        s.ellipse((x + 17, y - 8, x + w - 9, y + 12), 61)
    s.use("architecture")
    for x, y, w in [(0, 130, 23), (30, 140, 43), (188, 132, 35), (223, 119, 32)]:
        s.rect((x, y, x + w, 165), 45)
        s.line([(x, y), (x + w, y)], 53)
    s.rect((0, 163, 255, 256), 40)
    s.line([(0, 165), (255, 165)], 53, 2)
    for y in [178, 201, 237]:
        s.line([(0, y), (255, y)], 35)
    for x in [-72, 37, 135, 226, 301]:
        s.line([(128 + (x - 128) * .3, 167), (x, 256)], 35)
    s.use("subject")
    for rx, ry, cy, tint in [(52, 23, 193, 35), (48, 21, 191, 43)]:
        s.ellipse((143 - rx, cy - ry, 143 + rx, cy + ry), tint)
    s.shaded_ellipse((99, 175, 187, 209), 1, 35, inward=False)
    s.draw.arc((96, 172, 190, 213), 4, 175, fill=s.c(46), width=2)
    # The displaced lid fits the clear opening, and rests on the pavement.
    s.ellipse((-7, 195, 95, 239), 34)
    s.ellipse((-3, 190, 93, 232), 35)
    s.ellipse((-3, 187, 93, 227), 42)
    for y in range(190, 226, 4):
        half_width = 43 * math.sqrt(max(0, 1 - ((y - 207) / 20) ** 2))
        s.line([(45 - half_width, y), (45 + half_width, y)], 35)
    s.line([(169, 221), (190, 224)], 34, 4)
    s.use("light").rod(168, 218, 20, 2)
    s.use("foreground")
    s.line([(232, 231), (230, 199)], 8, 2)
    s.line([(231, 214), (221, 207)], 10)
    s.line([(231, 211), (243, 194)], 11, 2)
    s.texture((4, 240, 251, 255), [34, 37, 44], 190)


def perseverance(s):
    s.use("architecture").bricks((0, 0, 50, 256), 4, 1)
    s.bricks((208, 0, 255, 256), 4, 1)
    s.use("distance").glow(135, 43, 83, 129, 10, 1)
    s.use("subject").ellipse((109, 21, 166, 49), 36)
    s.ellipse((114, 23, 162, 46), 43)
    s.ellipse((118, 25, 157, 40), 62)
    route = [(64, 219), (175, 187), (80, 151), (177, 113), (105, 82), (138, 48)]
    for i in reversed(range(len(route) - 1)):
        (x0, y0), (x1, y1) = route[i], route[i + 1]
        half = 9 - i
        far_half = half - 1
        # Continuous stringers carry the treads between wall-mounted landings.
        s.polygon([(x0 - half, y0 + 2), (x1 - far_half, y1 + 2),
                   (x1 + far_half, y1 + 10), (x0 + half, y0 + 13)], 35)
        s.line([(x0 + half, y0 + 12), (x1 + far_half, y1 + 9)], 39, 2)
        count = 12
        for j in range(count):
            t = j / count
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            width = half * (1 - t) + far_half * t
            s.rect((x - width, y, x + width, y + 4), 4)
            s.line([(x - width, y), (x + width, y)], 43)
        rail_height = 15 - i
        s.line([(x0 - half, y0 - rail_height),
                (x1 - far_half, y1 - rail_height + 1)], 7)
        for t in [.0, .4, .8]:
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            width = half * (1 - t) + far_half * t
            s.line([(x - width, y - rail_height), (x - width, y + 1)], 6)
        anchor = 49 if x0 < 128 else 209
        left, right = sorted([anchor, x0 + (half if anchor < x0 else -half)])
        s.polygon([(left, y0), (right, y0), (right, y0 + 6), (left, y0 + 6)], 36)
        s.line([(left, y0), (right, y0)], 44)
        s.line([(anchor, y0 + 20), (x0, y0 + 6)], 35, 3)
        s.rect((anchor - 2, y0 + 15, anchor + 2, y0 + 23), 38)
    s.line([(134, 48), (134, 39)], 43, 2)
    s.line([(143, 48), (143, 40)], 43, 2)
    s.use("materials")
    s.rect((27, 133, 44, 175), 38)
    s.rect((30, 136, 42, 172), 1)
    s.rect((33, 161, 39, 164), 25)
    s.rect((215, 177, 238, 190), 22)
    for x in [220, 233]:
        s.ellipse((x - 2, 180, x + 2, 184), 44)
    s.line([(196, 0), (187, 26), (201, 45), (189, 66)], 24, 2)
    for x, y in [(107, 204), (138, 171), (121, 136), (145, 99)]:
        s.line([(x - 4, y), (x + 3, y - 1)], 43)
        s.line([(x - 2, y + 2), (x + 4, y + 1)], 36)
    s.line([(84, 212), (96, 209)], 5, 2)
    s.line([(126, 171), (137, 169)], 8, 2)
    s.use("light").rod(164, 110, 13, 0)
    s.water(233, 136, 0)
    s.use("water").ripples(134, 243, 28, 2, 6)


SCENES = {
    "anticipation": anticipation, "dismay": dismay, "vulnerability": vulnerability,
    "delight": delight, "curiosity": curiosity, "determination": determination,
    "loss": loss, "courage": courage, "resilience": resilience, "hope": hope,
    "relief": relief, "perseverance": perseverance,
}


def finish_materials(scene):
    title = scene.song["title"]
    key_lights = {
        "anticipation": (143, 198, 87), "dismay": (127, 32, 159),
        "vulnerability": (72, 155, 76), "delight": (122, 136, 115),
        "curiosity": (90, 88, 189), "determination": (130, 40, 157),
        "loss": (145, 154, 100), "courage": (112, 140, 185),
        "resilience": (172, 167, 167), "hope": (129, 49, 193),
        "relief": (188, 61, 230), "perseverance": (137, 49, 174),
    }
    lx, ly, radius = key_lights[title]
    y, x = np.mgrid[:SIZE, :SIZE]
    distance = ((x - lx) ** 2 + ((y - ly) * 1.1) ** 2) / radius ** 2
    light = np.exp(-distance * 1.6)
    edge = np.clip(1 - ((x - 128) / 175) ** 2, .30, 1)
    rng = np.random.default_rng(181 + list(SCENES).index(title))
    masks = []
    images = []
    for name, original in scene.layers.items():
        pixels = np.asarray(original).copy()
        alpha = pixels[:, :, 3]
        values = pixels[:, :, :3].astype(float)
        if name in {"architecture", "subject", "materials", "foreground"}:
            modulation = .4 + .95 * light
            if name == "subject":
                modulation += .2
            if title == "relief":
                modulation = np.full((SIZE, SIZE), .98)
            # Coherent damp streaks and small chips, not indiscriminate white-noise grain.
            weather = (np.sin(x * .39 + np.sin(y * .028) * 2) * np.cos(y * .047) * .05 +
                       np.sin(x * .17 + y * .11) * .025)
            modulation = modulation + weather
            if name == "architecture":
                chips = rng.random((SIZE, SIZE))
                modulation = modulation - (chips < .025) * .16 + (chips > .993) * .12
            values *= (modulation * edge)[:, :, None]
        elif name == "distance" and title != "relief":
            values *= (.5 + light * .35)[:, :, None]
        elif name == "water":
            values *= (.6 + light * .65)[:, :, None]
        masks.append(alpha)
        images.append(Image.fromarray(np.clip(values, 0, 255).astype("uint8")))
    atlas = Image.new("RGB", (SIZE, SIZE * len(images)))
    for i, image in enumerate(images):
        atlas.paste(image, (0, i * SIZE))
    reduced = atlas.quantize(colors=192, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    palette = reduced.getpalette()[:192 * 3] + [v for color in scene.palette for v in color]
    swatches = Image.new("P", (1, 1))
    swatches.putpalette(palette)
    scene.palette = [tuple(palette[i:i + 3]) for i in range(0, len(palette), 3)]
    for i, name in enumerate(scene.layers):
        layer = images[i].quantize(palette=swatches, dither=Image.Dither.FLOYDSTEINBERG).convert("RGBA")
        layer.putalpha(Image.fromarray(masks[i]))
        scene.layers[name] = layer


def render_pixel_scene(song, index):
    scene = Scene(song, index)
    SCENES[song["title"]](scene)
    finish_materials(scene)
    return scene
