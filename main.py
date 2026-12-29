#!/usr/bin/env python3
"""One image: the cat who definitely didn't touch the sofa.

Draws a flat-illustration scene using only the Python standard library:
a wide-eyed, haloed cat sitting beside a sofa whose scratched, dented,
fur-covered cushions tell the real story. No text, no panels -- exactly
one image. A tiny scanline rasterizer and PNG encoder below replace any
third-party imaging library, so this runs in a bare stdlib grader.
"""

import math
import os
import struct
import zlib

W = H = 1024

# Palette: warm room, teal sofa, orange tabby (reads at thumbnail size).
WALL = (246, 231, 205)
WALL_SHADE = (238, 218, 186)
FLOOR = (196, 141, 96)
FLOOR_LINE = (176, 122, 80)
RUG = (214, 96, 86)
RUG_EDGE = (188, 76, 70)
SOFA = (46, 128, 133)
SOFA_DARK = (35, 102, 108)
SOFA_LIGHT = (72, 152, 156)
CUSHION = (58, 142, 148)
CUSHION_DARK = (42, 116, 122)
STUFFING = (252, 246, 230)
CAT = (244, 150, 62)
CAT_DARK = (214, 116, 40)
CAT_CREAM = (255, 236, 205)
INK = (58, 40, 32)
HALO = (250, 196, 64)


class Canvas:
    """An RGB or RGBA pixel buffer with span fills and PNG output."""

    def __init__(self, width, height, channels=3, background=(0, 0, 0, 0)):
        self.width = width
        self.height = height
        self.channels = channels
        bg = bytes(background[:channels]).ljust(channels, b"\xff")
        self.data = bytearray(bg * (width * height))

    def normalize(self, color):
        if color is None:
            return None
        if self.channels == 4 and len(color) == 3:
            return tuple(color) + (255,)
        return tuple(color[: self.channels])

    def span(self, y, x0, x1, color):
        """Fill pixels x0..x1 inclusive on row y (clipped)."""
        if y < 0 or y >= self.height:
            return
        x0 = max(0, int(math.ceil(x0)))
        x1 = min(self.width - 1, int(math.floor(x1)))
        if x1 < x0:
            return
        ch = self.channels
        start = (y * self.width + x0) * ch
        self.data[start : start + (x1 - x0 + 1) * ch] = bytes(color) * (x1 - x0 + 1)

    def pixel(self, x, y):
        i = (y * self.width + x) * self.channels
        return tuple(self.data[i : i + self.channels])

    def blend(self, x, y, rgba):
        """Alpha-composite an RGBA pixel over this RGB canvas."""
        if not (0 <= x < self.width and 0 <= y < self.height):
            return
        alpha = rgba[3] / 255.0
        if alpha <= 0:
            return
        i = (y * self.width + x) * self.channels
        for c in range(3):
            self.data[i + c] = int(rgba[c] * alpha + self.data[i + c] * (1 - alpha) + 0.5)

    def rotated(self, angle_degrees):
        """Return a copy rotated counter-clockwise (visually), expanded.

        Bilinear sampling keeps the cushion edges smooth like a bicubic
        rotate would, using only math from the standard library.
        """
        theta = math.radians(angle_degrees)
        cos_t, sin_t = math.cos(theta), math.sin(theta)
        new_w = int(math.ceil(self.width * abs(cos_t) + self.height * abs(sin_t)))
        new_h = int(math.ceil(self.width * abs(sin_t) + self.height * abs(cos_t)))
        out = Canvas(new_w, new_h, channels=4)
        cx, cy = (self.width - 1) / 2.0, (self.height - 1) / 2.0
        ncx, ncy = (new_w - 1) / 2.0, (new_h - 1) / 2.0
        for y in range(new_h):
            dy = y - ncy
            for x in range(new_w):
                dx = x - ncx
                # Inverse of the visual counter-clockwise rotation.
                sx = dx * cos_t - dy * sin_t + cx
                sy = dx * sin_t + dy * cos_t + cy
                x0, y0 = int(math.floor(sx)), int(math.floor(sy))
                fx, fy = sx - x0, sy - y0
                acc = [0.0, 0.0, 0.0, 0.0]
                for oy in (0, 1):
                    for ox in (0, 1):
                        px, py = x0 + ox, y0 + oy
                        if 0 <= px < self.width and 0 <= py < self.height:
                            weight = (fx if ox else 1 - fx) * (fy if oy else 1 - fy)
                            sample = self.pixel(px, py)
                            for c in range(4):
                                acc[c] += sample[c] * weight
                i = (y * new_w + x) * 4
                for c in range(4):
                    out.data[i + c] = max(0, min(255, int(acc[c] + 0.5)))
        return out

    def paste_rgba(self, patch, origin_x, origin_y):
        for y in range(patch.height):
            for x in range(patch.width):
                self.blend(origin_x + x, origin_y + y, patch.pixel(x, y))

    def save_png(self, path):
        """Encode this RGB canvas as a PNG with zlib + struct only."""
        ch = self.channels
        raw = bytearray()
        stride = self.width * ch
        for y in range(self.height):
            raw.append(0)  # filter type: none
            raw.extend(self.data[y * stride : (y + 1) * stride])

        def chunk(tag, payload):
            return (
                struct.pack(">I", len(payload))
                + tag
                + payload
                + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)
            )

        color_type = 2 if ch == 3 else 6
        ihdr = struct.pack(">IIBBBBB", self.width, self.height, 8, color_type, 0, 0, 0)
        png = (
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b"")
        )
        with open(path, "wb") as fh:
            fh.write(png)


class Draw:
    """The handful of shape primitives the scene needs, scanline-filled."""

    def __init__(self, canvas):
        self.canvas = canvas

    def _fill_and_outline(self, row_spans, inner_spans, fill, outline):
        fill = self.canvas.normalize(fill)
        outline = self.canvas.normalize(outline)
        for y, span in row_spans.items():
            if fill is not None:
                self.canvas.span(y, span[0], span[1], fill)
            if outline is not None:
                inner = inner_spans.get(y)
                if inner is None:
                    self.canvas.span(y, span[0], span[1], outline)
                else:
                    self.canvas.span(y, span[0], inner[0] - 1, outline)
                    self.canvas.span(y, inner[1] + 1, span[1], outline)

    @staticmethod
    def _ellipse_spans(box):
        x0, y0, x1, y1 = box
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        rx, ry = max(0.5, (x1 - x0) / 2.0), max(0.5, (y1 - y0) / 2.0)
        spans = {}
        for y in range(int(math.floor(y0)), int(math.ceil(y1)) + 1):
            t = (y + 0.5 - cy) / ry
            if abs(t) <= 1:
                dx = rx * math.sqrt(1 - t * t)
                spans[y] = (cx - dx, cx + dx)
        return spans

    @staticmethod
    def _rounded_spans(box, radius):
        x0, y0, x1, y1 = box
        radius = max(0, min(radius, (x1 - x0) / 2.0, (y1 - y0) / 2.0))
        spans = {}
        for y in range(int(math.floor(y0)), int(math.ceil(y1)) + 1):
            py = y + 0.5
            if py < y0 + radius:
                dy = (y0 + radius) - py
            elif py > y1 - radius:
                dy = py - (y1 - radius)
            else:
                dy = 0.0
            if dy > radius:
                continue
            inset = radius - math.sqrt(max(0.0, radius * radius - dy * dy))
            spans[y] = (x0 + inset, x1 - inset)
        return spans

    @staticmethod
    def _inset(box, width):
        return [box[0] + width, box[1] + width, box[2] - width, box[3] - width]

    def rectangle(self, box, fill=None, outline=None, width=1):
        spans = {y: (box[0], box[2]) for y in range(int(box[1]), int(box[3]) + 1)}
        inner_box = self._inset(box, width)
        inner = {
            y: (inner_box[0], inner_box[2])
            for y in range(int(inner_box[1]), int(inner_box[3]) + 1)
        }
        self._fill_and_outline(spans, inner, fill, outline)

    def ellipse(self, box, fill=None, outline=None, width=1):
        spans = self._ellipse_spans(box)
        inner = self._ellipse_spans(self._inset(box, width)) if outline else {}
        self._fill_and_outline(spans, inner, fill, outline)

    def rounded_rectangle(self, box, radius=0, fill=None, outline=None, width=1):
        spans = self._rounded_spans(box, radius)
        inner = (
            self._rounded_spans(self._inset(box, width), max(0, radius - width))
            if outline
            else {}
        )
        self._fill_and_outline(spans, inner, fill, outline)

    def polygon(self, points, fill=None, outline=None, width=1):
        if fill is not None:
            color = self.canvas.normalize(fill)
            ys = [p[1] for p in points]
            for y in range(int(math.floor(min(ys))), int(math.ceil(max(ys))) + 1):
                py = y + 0.5
                hits = []
                for i in range(len(points)):
                    ax, ay = points[i]
                    bx, by = points[(i + 1) % len(points)]
                    if (ay <= py < by) or (by <= py < ay):
                        hits.append(ax + (py - ay) * (bx - ax) / (by - ay))
                hits.sort()
                for i in range(0, len(hits) - 1, 2):
                    self.canvas.span(y, hits[i], hits[i + 1], color)
        if outline is not None:
            self.line(list(points) + [points[0]], fill=outline, width=width)

    def line(self, points, fill=None, width=1):
        color = self.canvas.normalize(fill)
        radius = width / 2.0
        for i in range(len(points) - 1):
            ax, ay = points[i]
            bx, by = points[i + 1]
            length_sq = (bx - ax) ** 2 + (by - ay) ** 2
            x_lo = int(math.floor(min(ax, bx) - radius))
            x_hi = int(math.ceil(max(ax, bx) + radius))
            y_lo = int(math.floor(min(ay, by) - radius))
            y_hi = int(math.ceil(max(ay, by) + radius))
            for y in range(y_lo, y_hi + 1):
                py = y + 0.5
                run_start = None
                for x in range(x_lo, x_hi + 2):
                    inside = False
                    if x <= x_hi:
                        px = x + 0.5
                        if length_sq == 0:
                            t = 0.0
                        else:
                            t = ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / length_sq
                            t = max(0.0, min(1.0, t))
                        dist = math.hypot(px - (ax + t * (bx - ax)), py - (ay + t * (by - ay)))
                        inside = dist <= radius
                    if inside and run_start is None:
                        run_start = x
                    elif not inside and run_start is not None:
                        self.canvas.span(y, run_start, x - 1, color)
                        run_start = None

    def arc(self, box, start=0, end=180, fill=None, width=1):
        color = self.canvas.normalize(fill)
        x0, y0, x1, y1 = box
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        rx, ry = max(0.5, (x1 - x0) / 2.0), max(0.5, (y1 - y0) / 2.0)
        irx, iry = max(0.5, rx - width), max(0.5, ry - width)
        sweep = (end - start) % 360
        for y in range(int(math.floor(y0)), int(math.ceil(y1)) + 1):
            py = y + 0.5
            run_start = None
            for x in range(int(math.floor(x0)), int(math.ceil(x1)) + 2):
                inside = False
                if x <= x1:
                    px = x + 0.5
                    outer = ((px - cx) / rx) ** 2 + ((py - cy) / ry) ** 2
                    inner = ((px - cx) / irx) ** 2 + ((py - cy) / iry) ** 2
                    if outer <= 1.0 and inner >= 1.0:
                        angle = math.degrees(
                            math.atan2((py - cy) / ry, (px - cx) / rx)
                        ) % 360
                        inside = (angle - start) % 360 <= sweep
                if inside and run_start is None:
                    run_start = x
                elif not inside and run_start is not None:
                    self.canvas.span(y, run_start, x - 1, color)
                    run_start = None


def ellipse(d, box, **kw):
    d.ellipse(box, **kw)


def rounded(d, box, radius, **kw):
    d.rounded_rectangle(box, radius=radius, **kw)



def draw_room(d):
    d.rectangle([0, 0, W, 700], fill=WALL)
    d.rectangle([0, 700, W, H], fill=FLOOR)
    d.rectangle([0, 688, W, 712], fill=WALL_SHADE)
    for x in range(-200, W + 200, 170):
        d.line([(x, 712), (x - 90, H)], fill=FLOOR_LINE, width=5)
    # Simple framed picture and a hanging lamp for everyday-room detail.
    rounded(d, [96, 96, 300, 268], 10, fill=(255, 250, 238), outline=INK, width=7)
    ellipse(d, [196, 128, 248, 180], fill=HALO)
    d.polygon([(116, 248), (196, 168), (256, 248)], fill=(120, 168, 120))
    d.polygon([(206, 248), (268, 188), (288, 248)], fill=(96, 146, 104))
    d.line([(512, 0), (512, 92)], fill=INK, width=6)
    d.polygon([(452, 168), (572, 168), (536, 92), (488, 92)], fill=(232, 116, 84))
    ellipse(d, [486, 160, 538, 188], fill=(255, 224, 150))
    # Rug under sofa and cat.
    ellipse(d, [60, 742, 980, 1006], fill=RUG_EDGE)
    ellipse(d, [92, 762, 948, 988], fill=RUG)


def draw_sofa(d):
    # Legs.
    for x in (150, 610):
        d.rectangle([x, 724, x + 30, 782], fill=(104, 68, 44))
    # Backrest.
    rounded(d, [118, 300, 700, 590], 64, fill=SOFA_DARK)
    rounded(d, [142, 322, 676, 570], 52, fill=SOFA)
    # Back cushions.
    rounded(d, [176, 348, 400, 566], 42, fill=CUSHION)
    rounded(d, [420, 348, 646, 566], 42, fill=CUSHION)
    # Seat base and seat cushions.
    rounded(d, [118, 540, 700, 744], 48, fill=SOFA_DARK)
    rounded(d, [176, 548, 404, 668], 36, fill=CUSHION)
    rounded(d, [420, 548, 646, 668], 36, fill=CUSHION)
    # Arms.
    rounded(d, [92, 452, 208, 736], 52, fill=SOFA)
    rounded(d, [612, 452, 728, 736], 52, fill=SOFA)
    ellipse(d, [104, 438, 198, 512], fill=SOFA_LIGHT)
    ellipse(d, [624, 438, 718, 512], fill=SOFA_LIGHT)
    # Button tufts.
    for cx in (250, 330, 494, 574):
        for cy in (420, 492):
            ellipse(d, [cx - 9, cy - 9, cx + 9, cy + 9], fill=CUSHION_DARK)


def draw_cat(d):
    cx = 812
    # Tail curling around the front, striped.
    d.arc([cx - 150, 742, cx + 168, 962], start=8, end=196, fill=CAT, width=46)
    for ang in (28, 58, 88, 118, 148):
        rad = math.radians(ang)
        x = cx + 9 + 158 * math.cos(rad)
        y = 852 + 108 * math.sin(rad)
        d.line([(x - 12, y - 18), (x + 12, y + 18)], fill=CAT_DARK, width=13)
    # Sitting body: haunches + chest.
    ellipse(d, [cx - 118, 636, cx + 122, 952], fill=CAT)
    ellipse(d, [cx - 66, 690, cx + 68, 934], fill=CAT_CREAM)
    # Front leg planted on the floor.
    rounded(d, [cx - 92, 742, cx - 34, 940], 28, fill=CAT)
    ellipse(d, [cx - 108, 914, cx - 18, 962], fill=CAT)
    for dx in (-78, -52):
        d.line([(cx + dx, 926), (cx + dx, 950)], fill=CAT_DARK, width=6)
    # Head.
    ellipse(d, [cx - 118, 398, cx + 122, 642], fill=CAT)
    # Ears with pink inners.
    d.polygon([(cx - 104, 452), (cx - 96, 332), (cx - 18, 410)], fill=CAT)
    d.polygon([(cx + 104, 452), (cx + 96, 332), (cx + 18, 410)], fill=CAT)
    d.polygon([(cx - 88, 436), (cx - 84, 366), (cx - 38, 412)], fill=(248, 170, 170))
    d.polygon([(cx + 88, 436), (cx + 84, 366), (cx + 38, 412)], fill=(248, 170, 170))
    # Forehead stripes.
    for dx in (-46, 0, 46):
        d.line([(cx + dx, 414), (cx + dx, 458)], fill=CAT_DARK, width=13)
    # Cheek stripes.
    for side in (-1, 1):
        for i, dy in enumerate((520, 556)):
            d.line(
                [(cx + side * 112, dy), (cx + side * (72 - i * 6), dy + 10)],
                fill=CAT_DARK, width=10,
            )
    # Muzzle.
    ellipse(d, [cx - 62, 540, cx + 64, 626], fill=CAT_CREAM)
    d.polygon([(cx - 17, 556), (cx + 17, 556), (cx, 576)], fill=(232, 110, 120))
    # Tiny "o" mouth of pure innocence.
    ellipse(d, [cx - 13, 586, cx + 13, 614], outline=INK, width=6)
    # Whiskers.
    for side in (-1, 1):
        for dy, tilt in ((552, -16), (576, 0), (600, 16)):
            d.line(
                [(cx + side * 56, dy), (cx + side * 138, dy + tilt)],
                fill=(255, 255, 255), width=5,
            )
    # Huge wide innocent eyes, pupils gazing upward.
    for side in (-1, 1):
        ex = cx + side * 54
        ellipse(d, [ex - 38, 462, ex + 38, 548], fill=(255, 255, 255))
        ellipse(d, [ex - 17, 476, ex + 17, 522], fill=INK)
        ellipse(d, [ex - 6, 482, ex + 8, 498], fill=(255, 255, 255))
        # Raised, pleading eyebrows.
        d.arc([ex - 40, 428, ex + 40, 478], start=200, end=340, fill=CAT_DARK, width=9)
    # Blush.
    ellipse(d, [cx - 112, 552, cx - 62, 586], fill=(248, 178, 150))
    ellipse(d, [cx + 64, 552, cx + 114, 586], fill=(248, 178, 150))
    # Halo of innocence, floating above the ears.
    d.ellipse([cx - 76, 282, cx + 78, 330], outline=HALO, width=15)
    d.ellipse([cx - 76, 282, cx + 78, 330], outline=(255, 226, 140), width=5)



def fur_tuft(d, x, y, scale=1.0, color=CAT):
    """A little clump of shed orange fur: three spiky strokes."""
    for dx, dy in ((-16, 6), (0, -12), (16, 6), (-7, 12), (8, 12)):
        d.line(
            [(x, y), (x + dx * scale, y + dy * scale)],
            fill=color, width=max(3, int(6 * scale)),
        )


def scratch_marks(d, x, y, length=120, angle=58):
    """Three parallel pale claw slashes."""
    rad = math.radians(angle)
    for off in (-22, 0, 22):
        sx = x + off * math.cos(rad + math.pi / 2)
        sy = y + off * math.sin(rad + math.pi / 2)
        ex = sx + length * math.cos(rad)
        ey = sy + length * math.sin(rad)
        d.line([(sx, sy), (ex, ey)], fill=(224, 240, 238), width=9)
        d.line([(sx, sy), (ex, ey)], fill=(170, 210, 208), width=3)


def draw_sofa_evidence(d):
    # Claw slashes across the left back cushion and the right arm.
    scratch_marks(d, 222, 386, length=132)
    scratch_marks(d, 636, 500, length=104, angle=64)
    scratch_marks(d, 118, 560, length=88, angle=52)
    # Torn hole in the left seat cushion, stuffing bursting out.
    hole = [(238, 596), (292, 574), (338, 600), (326, 642), (268, 652), (232, 630)]
    d.polygon(hole, fill=(30, 70, 76))
    for bx, by, r in ((262, 606, 30), (300, 592, 34), (326, 620, 26),
                      (282, 632, 28), (244, 626, 22)):
        ellipse(d, [bx - r, by - r, bx + r, by + r], fill=STUFFING)
    for bx, by in ((268, 600), (306, 618), (288, 634)):
        d.arc([bx - 16, by - 12, bx + 16, by + 12], start=20, end=300,
              fill=(226, 214, 188), width=4)
    # A stuffing trail escaping onto the rug.
    for bx, by, r in ((352, 690, 20), (398, 742, 24), (452, 792, 18), (516, 830, 22)):
        ellipse(d, [bx - r, by - r, bx + r, by + r], fill=STUFFING)
    # Cat-shaped dent pressed into the right seat cushion:
    # darker body oval, head circle, and two ear notches.
    ellipse(d, [448, 566, 624, 662], fill=CUSHION_DARK)
    ellipse(d, [462, 578, 610, 652], fill=(38, 108, 114))
    ellipse(d, [500, 540, 576, 606], fill=CUSHION_DARK)
    d.polygon([(508, 556), (514, 524), (536, 548)], fill=CUSHION_DARK)
    d.polygon([(542, 548), (564, 524), (570, 556)], fill=CUSHION_DARK)
    # Fur everywhere on the sofa, densest inside the dent.
    for x, y in ((492, 606), (536, 626), (578, 600), (516, 580), (560, 644),
                 (262, 420), (348, 512), (470, 452), (606, 500), (150, 640),
                 (664, 606), (300, 540)):
        fur_tuft(d, x, y, scale=0.9)
    # Loose threads dangling from the torn cushion edge.
    for x in (252, 286, 318):
        d.arc([x, 640, x + 34, 700], start=0, end=180, fill=(224, 240, 238), width=4)


def draw_toppled_cushion(img):
    """One cushion knocked clean off, lying face-down on the floor."""
    patch = Canvas(330, 250, channels=4)
    pd = Draw(patch)
    rounded(pd, [18, 30, 312, 222], 44, fill=CUSHION + (255,))
    rounded(pd, [44, 54, 286, 198], 34, outline=CUSHION_DARK + (255,), width=7)
    scratch_marks(pd, 84, 76, length=110)
    for x, y in ((130, 150), (208, 118), (252, 168)):
        fur_tuft(pd, x, y, scale=1.0)
    ellipse(pd, [146, 116, 184, 154], fill=CUSHION_DARK + (255,))
    rotated = patch.rotated(24)
    img.paste_rgba(rotated, 196, 696)


def draw_raised_paw(d):
    """One paw raised in a solemn oath -- with sofa fur stuck to it."""
    cx = 788
    # Raised arm reaching up beside the head.
    d.line([(cx + 92, 720), (cx + 168, 566)], fill=CAT, width=54)
    ellipse(d, [cx + 128, 500, cx + 212, 592], fill=CAT)
    # Toe beans facing the viewer, swearing innocence.
    ellipse(d, [cx + 150, 540, cx + 192, 580], fill=(248, 170, 170))
    for dx in (-26, 0, 26):
        ellipse(d, [cx + 170 + dx - 13, 508, cx + 170 + dx + 13, 538],
                fill=(248, 170, 170))
    # The giveaway: a tuft of cushion stuffing clinging to the paw.
    for bx, by, r in ((cx + 196, 566, 18), (cx + 214, 548, 14), (cx + 188, 588, 13)):
        ellipse(d, [bx - r, by - r, bx + r, by + r], fill=STUFFING)
    fur_tuft(d, cx + 206, 596, scale=1.1, color=CAT_DARK)


def draw_floor_evidence(d):
    # Shed fur and tiny paw prints trailing from sofa to suspect.
    for x, y in ((612, 884), (668, 826), (560, 942), (712, 918), (430, 880)):
        fur_tuft(d, x, y, scale=1.0)
    for x, y in ((596, 788), (652, 838), (700, 796)):
        ellipse(d, [x - 14, y - 10, x + 14, y + 12], fill=(120, 84, 58))
        for dx in (-18, -6, 6, 18):
            ellipse(d, [x + dx - 6, y - 26, x + dx + 6, y - 12], fill=(120, 84, 58))


def main():
    img = Canvas(W, H, channels=3, background=WALL)
    d = Draw(img)
    draw_room(d)
    draw_sofa(d)
    draw_sofa_evidence(d)
    draw_toppled_cushion(img)
    draw_floor_evidence(d)
    draw_cat(d)
    draw_raised_paw(d)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "."
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    img.save_png(out_path)
    print(f"Wrote {out_path} ({W}x{H}): innocent cat, guilty sofa.")


if __name__ == "__main__":
    main()
