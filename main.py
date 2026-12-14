#!/usr/bin/env python3
"""Loaf Achieved: A Flour-Dusted Robot's First Sourdough.

Programmatic PIL illustration (1024x1024). Drawn at 2x and downscaled for
smooth edges. Writes /output/entry.png when writable, otherwise entry.png
beside this script.
"""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

S = 2          # supersample factor
W = 1024
H = 1024
SEED = 20261214

# palette ---------------------------------------------------------------
INK      = (43, 62, 70)
INK_DK   = (30, 46, 52)
TEAL     = (95, 171, 160)
TEAL_LT  = (143, 203, 190)
TEAL_PALE = (184, 228, 216)
TEAL_DK  = (47, 94, 99)
FACE     = (36, 63, 70)
CREAM    = (255, 241, 207)
CREAM_DK = (255, 233, 188)
WHITE    = (255, 253, 244)
AMBER    = (233, 161, 59)
GLOW     = (126, 240, 248)
CRUST    = (222, 152, 66)
CRUST_DK = (176, 102, 38)
CRUST_LT = (240, 184, 96)
BREAD_INK = (107, 63, 34)
WOOD     = (206, 143, 78)
WOOD_DK  = (169, 111, 56)
BROWN    = (122, 74, 38)


def sc(v):
    return v * S


def box(x1, y1, x2, y2):
    return [sc(x1), sc(y1), sc(x2), sc(y2)]


def pts(seq):
    return [(sc(x), sc(y)) for x, y in seq]


def ell(d, b, **kw):
    d.ellipse(box(*b), **kw)


def rrect(d, b, r, **kw):
    d.rounded_rectangle(box(*b), radius=sc(r), **kw)


def poly(d, seq, **kw):
    d.polygon(pts(seq), **kw)


def line(d, seq, fill, width):
    d.line(pts(seq), fill=fill, width=sc(width), joint="curve")


def catmull_closed(ctrl, samples=10):
    """Smooth closed spline through control points (1024-space)."""
    n = len(ctrl)
    out = []
    for i in range(n):
        p0 = ctrl[(i - 1) % n]
        p1 = ctrl[i]
        p2 = ctrl[(i + 1) % n]
        p3 = ctrl[(i + 2) % n]
        for j in range(samples):
            t = j / samples
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    return out


def soft_layer(size=(W * S, H * S)):
    return Image.new("RGBA", size, (0, 0, 0, 0))


def composite(base, layer, blur=0):
    if blur:
        layer = layer.filter(ImageFilter.GaussianBlur(sc(blur)))
    base.alpha_composite(layer)
    return base


def speckles(d, rng, cx, cy, rx, ry, n, color, rmax=3.2):
    for _ in range(n):
        a = rng.uniform(0, math.tau)
        r = math.sqrt(rng.uniform(0, 1))
        x = cx + rx * r * math.cos(a)
        y = cy + ry * r * math.sin(a)
        rad = rng.uniform(1.0, rmax)
        ell(d, (x - rad, y - rad, x + rad, y + rad), fill=color)


def in_polygon(x, y, polygon):
    inside = False
    n = len(polygon)
    for i in range(n):
        x1, y1 = polygon[i]
        x2, y2 = polygon[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xin = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < xin:
                inside = not inside
    return inside


def sparkle(d, cx, cy, r):
    p = []
    for i in range(8):
        ang = i * math.pi / 4 - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.34
        p.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    poly(d, p, fill=(255, 214, 107))


# scene -----------------------------------------------------------------
def build():
    rng = random.Random(SEED)
    img = Image.new("RGBA", (W * S, H * S), (255, 240, 212, 255))
    d = ImageDraw.Draw(img)

    # ---- warm wall gradient
    top = (255, 240, 212)
    mid = (251, 219, 176)
    low = (243, 196, 145)
    for yy in range(H * S):
        t = yy / (H * S - 1)
        if t < 0.6:
            k = t / 0.6
            c = tuple(int(top[i] + (mid[i] - top[i]) * k) for i in range(3))
        else:
            k = (t - 0.6) / 0.4
            c = tuple(int(mid[i] + (low[i] - mid[i]) * k) for i in range(3))
        d.line([(0, yy), (W * S, yy)], fill=c + (255,))

    # ---- sunlight shaft from window (soft, behind everything)
    lay = soft_layer()
    ld = ImageDraw.Draw(lay)
    ld.polygon(pts([(800, 120), (965, 120), (720, 760), (360, 760)]),
               fill=(255, 222, 150, 46))
    composite(img, lay, blur=16)

    # ---- window, upper right (muted so the loaf stays the focal point)
    rrect(d, (742, 92, 978, 448), 80, fill=(196, 154, 114))
    rrect(d, (762, 112, 958, 428), 62, fill=(255, 238, 190))
    ell(d, (812, 140, 888, 216), fill=(255, 209, 120))
    ell(d, (838, 158, 864, 184), fill=(255, 228, 160))
    line(d, [(860, 112), (860, 428)], fill=(196, 154, 114), width=9)
    line(d, [(762, 270), (958, 270)], fill=(196, 154, 114), width=9)
    rrect(d, (730, 436, 990, 464), 8, fill=(176, 132, 92))

    # ---- shelf with jars, upper left (quiet background)
    for (x1, x2, y1, body, lidc) in [
            (55, 115, 188, (243, 227, 192), (201, 106, 69)),
            (130, 186, 166, (191, 211, 184), (138, 106, 69)),
            (200, 252, 196, (239, 195, 154), (201, 106, 69))]:
        rrect(d, (x1, y1, x2, 256), 10, fill=body, outline=(156, 122, 85), width=3)
        rrect(d, (x1 + 4, y1 - 16, x2 - 4, y1 + 4), 6, fill=lidc,
              outline=(156, 122, 85), width=3)
        line(d, [(x1 + 12, y1 + 30), (x1 + 12, 238)], fill=(255, 255, 255), width=5)
    rrect(d, (34, 254, 278, 280), 8, fill=(185, 137, 92), outline=(146, 104, 64), width=3)
    poly(d, [(60, 280), (88, 280), (60, 318)], fill=(146, 104, 64))
    poly(d, [(252, 280), (224, 280), (252, 318)], fill=(146, 104, 64))

    # ---- tiled backsplash
    d.rectangle(box(0, 608, W, 752), fill=(199, 222, 200))
    for x in range(0, W + 1, 86):
        line(d, [(x, 608), (x, 752)], fill=(169, 198, 172), width=3)
    line(d, [(0, 678), (W, 678)], fill=(169, 198, 172), width=3)
    line(d, [(0, 608), (W, 608)], fill=(156, 122, 85), width=5)

    # ---- counter: top surface + cabinet front
    d.rectangle(box(0, 750, W, 828), fill=(220, 169, 107))
    d.rectangle(box(0, 750, W, 772), fill=(239, 192, 127))
    for yy, amp in [(792, 3), (810, 2)]:
        wavy = [(x, yy + amp * math.sin(x / 61.0 + yy)) for x in range(0, W + 1, 32)]
        line(d, wavy, fill=(185, 132, 78), width=3)
    d.rectangle(box(0, 828, W, H), fill=(188, 127, 76))
    for x in range(128, W, 128):
        line(d, [(x, 828), (x, H)], fill=(160, 106, 62), width=4)
    line(d, [(0, 828), (W, 828)], fill=(140, 92, 54), width=5)
    # cabinet door hints left/right of the robot
    for (x1, x2) in [(46, 292), (732, 978)]:
        rrect(d, (x1, 862, x2, 992), 14, fill=(196, 136, 82),
              outline=(140, 92, 54), width=4)
        ell(d, (x2 - 42, 916, x2 - 18, 940), fill=AMBER, outline=BROWN, width=3)

    # soft shadows on the countertop
    lay = soft_layer()
    ld = ImageDraw.Draw(lay)
    for (cx, cy, rx, ry) in [(512, 838, 200, 15), (155, 806, 115, 13),
                             (868, 812, 118, 13)]:
        ld.ellipse(box(cx - rx, cy - ry, cx + rx, cy + ry), fill=(120, 70, 30, 62))
    composite(img, lay, blur=9)

    # ---- flour sack, left on the counter
    rrect(d, (70, 632, 242, 808), 34, fill=(234, 217, 174), outline=(138, 106, 69), width=4)
    rrect(d, (86, 600, 226, 668), 16, fill=(217, 190, 140), outline=(138, 106, 69), width=4)
    ell(d, (104, 594, 208, 632), fill=WHITE, outline=(138, 106, 69), width=3)
    ell(d, (120, 600, 192, 622), fill=(255, 255, 255))
    # label with a wheat stalk (no text)
    rrect(d, (116, 686, 196, 768), 10, fill=CREAM, outline=(138, 106, 69), width=3)
    line(d, [(156, 758), (156, 700)], fill=BROWN, width=4)
    for i, yy in enumerate([708, 722, 736]):
        sgn = 1 if i % 2 == 0 else -1
        line(d, [(156, yy + 10), (156 + 14 * sgn, yy)], fill=BROWN, width=3)
    line(d, [(146, 764), (166, 764)], fill=BROWN, width=3)
    # flour spill at sack base
    ell(d, (36, 786, 290, 830), fill=WHITE)
    ell(d, (80, 778, 240, 812), fill=(255, 255, 255))

    # ---- mixing bowl, right on the counter
    d.pieslice(box(762, 688, 972, 842), start=0, end=180,
               fill=(201, 106, 69), outline=BROWN, width=4)
    ell(d, (762, 688, 972, 748), fill=(233, 201, 168), outline=BROWN, width=4)
    ell(d, (790, 696, 944, 736), fill=WHITE)
    d.arc(box(782, 742, 952, 842), start=15, end=165, fill=(169, 82, 52), width=sc(7))
    # spoon resting in the bowl (oval head aligned with the handle)
    line(d, [(898, 716), (952, 652)], fill=BROWN, width=9)
    spoon_pts = []
    for i in range(21):
        a = i * math.tau / 20
        lx, ly = 27 * math.cos(a), 15 * math.sin(a)
        ca, sa = math.cos(-0.85), math.sin(-0.85)
        spoon_pts.append((966 + lx * ca - ly * sa, 638 + lx * sa + ly * ca))
    poly(d, spoon_pts, fill=(222, 196, 160), outline=BROWN, width=3)

    # ---- arms first (raised, both hands will grip the board overhead)
    def arm(seq):
        line(d, seq, fill=INK, width=60)
        line(d, seq, fill=TEAL, width=44)
    arm([(378, 614), (256, 494), (320, 242)])
    arm([(648, 614), (770, 494), (722, 246)])
    # elbow joints
    for (cx, cy) in [(256, 494), (770, 494)]:
        ell(d, (cx - 27, cy - 27, cx + 27, cy + 27), fill=AMBER, outline=INK, width=4)
        ell(d, (cx - 9, cy - 9, cx + 9, cy + 9), fill=TEAL_DK)

    # ---- legs & boots (proud wide stance on the countertop)
    for (x1, x2) in [(402, 462), (562, 622)]:
        rrect(d, (x1, 732, x2, 816), 14, fill=TEAL_DK, outline=INK, width=4)
    for (x1, x2) in [(372, 492), (532, 652)]:
        rrect(d, (x1, 784, x2, 846), 26, fill=(51, 85, 94), outline=INK, width=5)
        rrect(d, (x1 + 4, 818, x2 - 4, 842), 10, fill=(234, 217, 174))

    # ---- torso
    rrect(d, (348, 560, 676, 784), 72, fill=TEAL, outline=INK, width=6)
    # shoulder rivets
    for (cx, cy) in [(392, 602), (632, 602)]:
        ell(d, (cx - 14, cy - 14, cx + 14, cy + 14), fill=AMBER, outline=INK, width=3)
    # side panel lines
    d.arc(box(362, 570, 470, 680), start=200, end=320, fill=TEAL_DK, width=sc(4))
    d.arc(box(554, 570, 662, 680), start=220, end=340, fill=TEAL_DK, width=sc(4))

    # apron (flour-dusted cream, over the belly)
    poly(d, [(420, 598), (470, 592), (554, 592), (604, 598),
             (626, 680), (640, 780), (384, 780), (398, 680)],
         fill=CREAM, outline=INK, width=5)
    # apron straps up to the neck
    line(d, [(438, 600), (472, 556)], fill=CREAM, width=13)
    line(d, [(586, 600), (552, 556)], fill=CREAM, width=13)
    line(d, [(438, 600), (472, 556)], fill=INK, width=2)
    # pocket
    rrect(d, (460, 680, 564, 764), 12, fill=CREAM_DK, outline=(138, 106, 69), width=4)
    line(d, [(474, 696), (550, 696)], fill=(196, 154, 114), width=3)
    # apron corner rivets
    for (cx, cy) in [(430, 612), (594, 612), (408, 762), (616, 762)]:
        ell(d, (cx - 6, cy - 6, cx + 6, cy + 6), fill=(150, 170, 168))

    # ---- neck, ear dials, head
    rrect(d, (472, 576, 552, 636), 16, fill=TEAL_DK, outline=INK, width=4)
    for cx in (318, 706):
        ell(d, (cx - 40, 422, cx + 40, 502), fill=AMBER, outline=INK, width=5)
        ell(d, (cx - 19, 443, cx + 19, 481), fill=TEAL_DK)
        ell(d, (cx - 7, 455, cx + 7, 469), fill=TEAL_PALE)
    rrect(d, (318, 300, 706, 608), 86, fill=TEAL_LT, outline=INK, width=6)
    # head highlight, upper left
    d.arc(box(340, 322, 500, 430), start=180, end=270, fill=(205, 242, 233), width=sc(7))
    # face panel
    rrect(d, (362, 348, 662, 578), 68, fill=FACE, outline=(20, 40, 46), width=5)
    for (cx, cy) in [(388, 376), (636, 376), (388, 550), (636, 550)]:
        ell(d, (cx - 6, cy - 6, cx + 6, cy + 6), fill=AMBER)

    # eye glow (soft halo under the eyes)
    lay = soft_layer()
    ld = ImageDraw.Draw(lay)
    ld.ellipse(box(448 - 78, 442 - 78, 448 + 78, 442 + 78), fill=GLOW + (90,))
    ld.ellipse(box(562 - 52, 442 - 45, 562 + 52, 442 + 45), fill=GLOW + (70,))
    composite(img, lay, blur=14)

    # blush (soft, on the dark face)
    lay = soft_layer()
    ld = ImageDraw.Draw(lay)
    ld.ellipse(box(384, 484, 438, 518), fill=(255, 150, 120, 130))
    ld.ellipse(box(588, 484, 642, 518), fill=(255, 150, 120, 130))
    composite(img, lay, blur=7)

    # wide hopeful eye, pupil glancing up at the loaf
    ell(d, (406, 400, 490, 484), fill=GLOW, outline=(196, 255, 255), width=3)
    ell(d, (442, 406, 482, 446), fill=(18, 80, 92))
    ell(d, (458, 412, 474, 428), fill=WHITE)
    ell(d, (444, 430, 454, 440), fill=(220, 255, 255))
    # raised brow over the wide eye
    line(d, [(408, 388), (448, 368), (492, 384)], fill=GLOW, width=8)
    # proud squinting eye (squeezed shut, > shape) + effort brow
    line(d, [(538, 418), (578, 442), (538, 468)], fill=GLOW, width=13)
    line(d, [(536, 392), (588, 402)], fill=GLOW, width=8)
    # little amber nose rivet
    ell(d, (504, 468, 520, 484), fill=AMBER, outline=(20, 40, 46), width=3)
    # open proud grin with tongue and one tooth
    mouth = [(456, 498)] + [(512 + 58 * math.cos(a), 498 + 52 * math.sin(a))
                            for a in [i * math.pi / 14 for i in range(15)]]
    poly(d, mouth, fill=(88, 40, 40))
    tongue = [(486, 532)] + [(512 + 28 * math.cos(a), 524 + 24 * math.sin(a))
                             for a in [i * math.pi / 10 for i in range(11)]]
    poly(d, tongue, fill=(232, 120, 120))
    rrect(d, (500, 497, 524, 513), 5, fill=WHITE)

    # ---- tiny crooked chef hat, flour-dusted, perched top-left of the head
    hat_ctrl = [(362, 330), (352, 288), (382, 258), (420, 247), (456, 252),
                (490, 270), (502, 300), (496, 330)]
    poly(d, catmull_closed(hat_ctrl, 8), fill=WHITE, outline=INK, width=4)
    poly(d, [(356, 322), (502, 290), (510, 328), (366, 362)],
         fill=(255, 248, 230), outline=INK, width=4)
    speckles(d, rng, 430, 285, 62, 34, 24, WHITE, rmax=3.0)
    speckles(d, rng, 430, 285, 62, 34, 10, (230, 222, 200), rmax=2.4)

    # ---- serving board, held overhead
    rrect(d, (282, 178, 748, 234), 26, fill=WOOD, outline=BROWN, width=5)
    for yy, amp, ph in [(196, 2, 0.0), (212, 2, 1.7)]:
        wavy = [(x, yy + amp * math.sin(x / 47.0 + ph)) for x in range(300, 735, 24)]
        line(d, wavy, fill=WOOD_DK, width=3)
    line(d, [(300, 226), (730, 226)], fill=(146, 90, 44), width=4)

    # ---- the lopsided sourdough: leaning right, drooping over the edge
    loaf_ctrl = [(330, 170), (312, 140), (342, 102), (420, 74), (500, 88),
                 (590, 66), (664, 84), (716, 126), (744, 178), (730, 236),
                 (692, 270), (624, 260), (602, 214), (546, 192), (442, 186),
                 (362, 178)]
    loaf_pts = catmull_closed(loaf_ctrl, 10)
    poly(d, loaf_pts, fill=CRUST, outline=BREAD_INK, width=5)

    # crust shading (soft dark top + droop shadow, warm front light)
    lay = soft_layer()
    ld = ImageDraw.Draw(lay)
    ld.polygon(pts(loaf_pts), fill=(0, 0, 0, 0))
    ld.ellipse(box(330, 52, 700, 150), fill=CRUST_DK + (110,))
    ld.ellipse(box(580, 150, 735, 280), fill=(150, 84, 30, 110))
    ld.ellipse(box(380, 130, 600, 210), fill=CRUST_LT + (90,))
    mask = Image.new("L", (W * S, H * S), 0)
    md = ImageDraw.Draw(mask)
    md.polygon(pts(loaf_pts), fill=255)
    lay.putalpha(Image.composite(lay.split()[3], Image.new("L", (W * S, H * S), 0), mask))
    composite(img, lay, blur=10)

    # flour patch baked on top-left of the loaf
    lay = soft_layer()
    ld = ImageDraw.Draw(lay)
    for (cx, cy, rx, ry) in [(400, 108, 66, 26), (452, 96, 48, 20), (360, 122, 34, 16)]:
        ld.ellipse(box(cx - rx, cy - ry, cx + rx, cy + ry), fill=(255, 250, 238, 105))
    composite(img, lay, blur=6)

    # scoring slashes: tapered cream almond cuts lying on the crust curve
    for (cx, cy, ang) in [(439, 123, -0.56), (527, 132, -0.52), (615, 138, -0.48)]:
        for (dy, fillc, wd) in [(5, CRUST_DK, 2), (0, (255, 234, 186), 2)]:
            almond = []
            for i in range(21):
                a = i * math.tau / 20
                lx, ly = 33 * math.cos(a), 9.5 * math.sin(a)
                ca, sa = math.cos(ang), math.sin(ang)
                almond.append((cx + lx * ca - ly * sa, cy + dy + lx * sa + ly * ca))
            poly(d, almond, fill=fillc, outline=CRUST_DK, width=wd)
    # sag wrinkles on the drooping lob hanging over the board front
    line(d, [(632, 202), (648, 238), (642, 256)], fill=(166, 106, 46), width=4)
    line(d, [(672, 190), (692, 220), (686, 244)], fill=(166, 106, 46), width=4)
    # crust speckles, kept inside the loaf silhouette
    placed = 0
    tries = 0
    while placed < 70 and tries < 600:
        tries += 1
        x = rng.uniform(330, 735)
        y = rng.uniform(72, 225)
        if in_polygon(x, y, loaf_pts):
            rad = rng.uniform(1.6, 4.2)
            col = (150, 84, 30) if rng.random() < 0.55 else (255, 224, 168)
            ell(d, (x - rad, y - rad, x + rad, y + rad), fill=col)
            placed += 1

    # crumbs dropping from the lob, kept clear of the head below: a smaller
    # crumb just leaving the loaf and the larger one already falling
    for (cx, cy, r) in [(660, 262, 4), (654, 284, 7)]:
        ell(d, (cx - r, cy - r, cx + r, cy + r), fill=CRUST, outline=BREAD_INK, width=3)

    # ---- hands gripping the board (drawn last, over the board edge)
    for cx in (320, 722):
        ell(d, (cx - 40, 192, cx + 40, 272), fill=CREAM, outline=INK, width=5)
        for fx in (-22, 0, 22):
            d.arc(box(cx + fx - 13, 198, cx + fx + 13, 238), start=180, end=360,
                  fill=INK, width=sc(4))
        ell(d, (cx - 30, 238, cx - 8, 262), fill=CREAM_DK, outline=INK, width=3)
    # flour on the hands
    speckles(d, rng, 320, 232, 34, 30, 14, WHITE, rmax=2.8)
    speckles(d, rng, 722, 232, 34, 30, 14, WHITE, rmax=2.8)

    # ---- flour dust all over the robot: face, apron, head sides (light)
    speckles(d, rng, 600, 390, 58, 30, 8, WHITE, rmax=2.4)           # forehead right
    speckles(d, rng, 408, 520, 34, 26, 6, WHITE, rmax=2.4)            # cheek left
    speckles(d, rng, 572, 552, 54, 18, 8, WHITE, rmax=2.4)            # chin smear
    speckles(d, rng, 512, 700, 118, 78, 45, WHITE, rmax=3.0)          # apron
    speckles(d, rng, 512, 620, 92, 34, 18, WHITE, rmax=2.6)           # apron bib
    speckles(d, rng, 342, 420, 22, 90, 14, WHITE, rmax=2.4)           # head side
    speckles(d, rng, 682, 420, 22, 90, 14, WHITE, rmax=2.4)           # head side
    speckles(d, rng, 512, 792, 140, 16, 20, WHITE, rmax=3.0)          # apron hem
    speckles(d, rng, 432, 802, 46, 11, 12, WHITE, rmax=2.4)           # left boot top
    speckles(d, rng, 592, 802, 46, 11, 12, WHITE, rmax=2.4)           # right boot top
    # flour footprints trailing from the sack to the robot's boots
    for i, (fx, fy) in enumerate([(262, 812), (300, 824), (336, 814), (368, 826)]):
        ell(d, (fx - 13, fy - 6, fx + 13, fy + 6), fill=(255, 255, 255))

    # ---- soft flour clouds: feet, sack spill, board corners
    lay = soft_layer()
    ld = ImageDraw.Draw(lay)
    clusters = [
        (420, 838, 135, 26), (615, 838, 135, 26),
        (165, 802, 110, 22), (700, 262, 46, 22), (300, 250, 42, 20),
    ]
    for (cx, cy, rx, ry) in clusters:
        for _ in range(8):
            ox = rng.uniform(-rx * 0.55, rx * 0.55)
            oy = rng.uniform(-ry * 0.5, ry * 0.5)
            rr = rng.uniform(ry * 0.9, ry * 1.9)
            alpha = rng.randint(50, 100)
            ld.ellipse(box(cx + ox - rr, cy + oy - rr * 0.62,
                           cx + ox + rr, cy + oy + rr * 0.62),
                       fill=(255, 253, 246, alpha))
    composite(img, lay, blur=9)

    # airborne flour motes drifting in the warm light
    lay = soft_layer()
    ld = ImageDraw.Draw(lay)
    for _ in range(22):
        x = rng.uniform(120, 920)
        y = rng.uniform(90, 760)
        r = rng.uniform(1.4, 3.4)
        a = rng.randint(70, 140)
        ld.ellipse(box(x - r, y - r, x + r, y + r), fill=(255, 252, 240, a))
    composite(img, lay, blur=2)

    # ---- pride sparkles flanking the loaf
    sparkle(d, 272, 108, 26)
    sparkle(d, 782, 88, 20)

    return img.resize((W, H), Image.LANCZOS).convert("RGB")


def main():
    img = build()
    primary = Path("/output/entry.png")
    try:
        primary.parent.mkdir(parents=True, exist_ok=True)
        probe = primary.parent / ".write_probe"
        probe.write_bytes(b"ok")
        probe.unlink()
        img.save(primary, format="PNG", optimize=True)
        print(f"wrote {primary} ({primary.stat().st_size} bytes)")
    except OSError:
        fallback = Path(__file__).resolve().parent / "entry.png"
        img.save(fallback, format="PNG", optimize=True)
        print(f"wrote {fallback} ({fallback.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
