#!/usr/bin/env python3
"""One image: the cat who definitely didn't touch the sofa.

Draws a flat-illustration scene with Pillow: a wide-eyed, haloed cat
sitting beside a sofa whose scratched, dented, fur-covered cushions
tell the real story. No text, no panels -- exactly one image.
"""

import math
import os

from PIL import Image, ImageDraw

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
    patch = Image.new("RGBA", (330, 250), (0, 0, 0, 0))
    pd = ImageDraw.Draw(patch)
    rounded(pd, [18, 30, 312, 222], 44, fill=CUSHION + (255,))
    rounded(pd, [44, 54, 286, 198], 34, outline=CUSHION_DARK + (255,), width=7)
    scratch_marks(pd, 84, 76, length=110)
    for x, y in ((130, 150), (208, 118), (252, 168)):
        fur_tuft(pd, x, y, scale=1.0)
    ellipse(pd, [146, 116, 184, 154], fill=CUSHION_DARK + (255,))
    rotated = patch.rotate(24, expand=True, resample=Image.BICUBIC)
    img.paste(rotated, (196, 696), rotated)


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
    img = Image.new("RGB", (W, H), WALL)
    d = ImageDraw.Draw(img, "RGBA")
    draw_room(d)
    draw_sofa(d)
    draw_sofa_evidence(d)
    draw_toppled_cushion(img)
    d = ImageDraw.Draw(img, "RGBA")
    draw_floor_evidence(d)
    draw_cat(d)
    draw_raised_paw(d)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "."
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    img.save(out_path)
    print(f"Wrote {out_path} ({W}x{H}): innocent cat, guilty sofa.")


if __name__ == "__main__":
    main()
