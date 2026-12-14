#!/usr/bin/env python3
"""Loaf Achieved: A Flour-Dusted Robot's First Sourdough.

Pure standard-library illustration (1024x1024), no third-party imports:
shapes are rasterised into a hand-rolled RGB pixel buffer at 2x
supersampling (zlib for PNG encoding, struct for chunk headers, math and
random for geometry), then box-downscaled for smooth edges. Writes
/output/entry.png when writable, otherwise entry.png beside this script.
"""
import math
import random
import struct
import zlib
from pathlib import Path

S = 2  # supersample factor
W = 1024
H = 1024
W2 = W * S
H2 = H * S
SEED = 20261214

# palette ---------------------------------------------------------------
INK = (43, 62, 70)
TEAL = (95, 171, 160)
TEAL_LT = (143, 203, 190)
TEAL_PALE = (184, 228, 216)
TEAL_DK = (47, 94, 99)
FACE = (36, 63, 70)
CREAM = (255, 241, 207)
CREAM_DK = (255, 233, 188)
WHITE = (255, 253, 244)
AMBER = (233, 161, 59)
GLOW = (126, 240, 248)
CRUST = (222, 152, 66)
CRUST_DK = (176, 102, 38)
CRUST_LT = (240, 184, 96)
BREAD_INK = (107, 63, 34)
WOOD = (206, 143, 78)
WOOD_DK = (169, 111, 56)
BROWN = (122, 74, 38)

BUF = bytearray(W2 * H2 * 3)
_COLOR_CACHE = {}
ROW_COLORS = []  # wall gradient, one entry per supersampled row


def _cbytes(color):
    b = _COLOR_CACHE.get(color)
    if b is None:
        b = bytes(color)
        _COLOR_CACHE[color] = b
    return b


def _clamp_span(y, x1, x2):
    if y < 0 or y >= H2:
        return None
    if x1 < 0:
        x1 = 0
    if x2 >= W2:
        x2 = W2 - 1
    if x2 < x1:
        return None
    return x1, x2


def fill_span(y, x1, x2, color):
    c = _clamp_span(y, x1, x2)
    if c is None:
        return
    x1, x2 = c
    idx = (y * W2 + x1) * 3
    n = (x2 - x1 + 1) * 3
    BUF[idx:idx + n] = _cbytes(color) * ((n + 2) // 3)


def blend_span(y, x1, x2, color, alpha):
    if alpha <= 0:
        return
    if alpha >= 255:
        fill_span(y, x1, x2, color)
        return
    c = _clamp_span(y, x1, x2)
    if c is None:
        return
    x1, x2 = c
    inv = 255 - alpha
    cr, cg, cb = color
    base = y * W2 * 3
    for x in range(x1, x2 + 1):
        i = base + x * 3
        BUF[i] = (BUF[i] * inv + cr * alpha) >> 8
        BUF[i + 1] = (BUF[i + 1] * inv + cg * alpha) >> 8
        BUF[i + 2] = (BUF[i + 2] * inv + cb * alpha) >> 8


# -- core rasterisers (supersampled pixel space) ------------------------

def fill_polygon_ss(pts, color, spans=None):
    """Even-odd scanline fill. pts are (x, y) in supersampled pixels."""
    if len(pts) < 3:
        return
    ys = [p[1] for p in pts]
    y_lo = max(0, int(math.floor(min(ys))))
    y_hi = min(H2 - 1, int(math.ceil(max(ys))) - 1)
    n = len(pts)
    edges = [(pts[i], pts[(i + 1) % n]) for i in range(n)]
    for y in range(y_lo, y_hi + 1):
        yc = y + 0.5
        xs = []
        for (x1, y1), (x2, y2) in edges:
            if (y1 > yc) != (y2 > yc):
                xs.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
        if len(xs) < 2:
            continue
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            xa = int(math.ceil(xs[i] - 0.5))
            xb = int(math.floor(xs[i + 1] - 0.5))
            fill_span(y, xa, xb, color)
            if spans is not None:
                spans.append((y, xa, xb))


def fill_ellipse_ss(cx, cy, rx, ry, color):
    if rx <= 0 or ry <= 0:
        return
    y_lo = max(0, int(math.floor(cy - ry)))
    y_hi = min(H2 - 1, int(math.ceil(cy + ry)))
    for y in range(y_lo, y_hi + 1):
        dy = ((y + 0.5) - cy) / ry
        if dy <= -1.0 or dy >= 1.0:
            continue
        dx = math.sqrt(max(0.0, 1.0 - dy * dy)) * rx
        fill_span(y, int(math.ceil(cx - dx - 0.5)),
                  int(math.floor(cx + dx - 0.5)), color)


def capsule_ss(p1, p2, w_ss, color):
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    r = w_ss * 0.5
    if length < 1e-6:
        fill_ellipse_ss(x1, y1, r, r, color)
        return
    nx = -dy / length * r
    ny = dx / length * r
    fill_polygon_ss([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                     (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
    fill_ellipse_ss(x1, y1, r, r, color)
    fill_ellipse_ss(x2, y2, r, r, color)


def polyline_ss(pts, w_ss, color, closed=False):
    if len(pts) < 2:
        return
    count = len(pts) if closed else len(pts) - 1
    for i in range(count):
        capsule_ss(pts[i], pts[(i + 1) % len(pts)], w_ss, color)


def soft_ellipse(cx, cy, rx, ry, color, alpha, clip=None):
    """Radial-falloff translucent ellipse in design coordinates.

    clip, if given, maps supersampled y -> list of (x1, x2) spans.
    """
    cxS, cyS, rxS, ryS = cx * S, cy * S, rx * S, ry * S
    if rxS <= 0 or ryS <= 0 or alpha <= 0:
        return
    cr, cg, cb = color
    y_lo = max(0, int(math.floor(cyS - ryS)))
    y_hi = min(H2 - 1, int(math.ceil(cyS + ryS)))
    inv_rx = 1.0 / rxS
    inv_ry = 1.0 / ryS
    for y in range(y_lo, y_hi + 1):
        dyn = ((y + 0.5) - cyS) * inv_ry
        dy2 = dyn * dyn
        if dy2 >= 1.0:
            continue
        dx = math.sqrt(1.0 - dy2) * rxS
        x1 = int(math.ceil(cxS - dx - 0.5))
        x2 = int(math.floor(cxS + dx - 0.5))
        if clip is not None:
            spans = clip.get(y)
            if not spans:
                continue
        base = y * W2 * 3
        segments = [(x1, x2)] if clip is None else None
        if clip is not None:
            segments = []
            for sx1, sx2 in spans:
                a, b = max(x1, sx1), min(x2, sx2)
                if b >= a:
                    segments.append((a, b))
        for seg_x1, seg_x2 in segments:
            seg_x1 = max(seg_x1, 0)
            seg_x2 = min(seg_x2, W2 - 1)
            for x in range(seg_x1, seg_x2 + 1):
                dxn = ((x + 0.5) - cxS) * inv_rx
                d2 = dxn * dxn + dy2
                if d2 >= 1.0:
                    continue
                a = int(alpha * (1.0 - d2))
                if a <= 0:
                    continue
                inv = 255 - a
                i = base + x * 3
                BUF[i] = (BUF[i] * inv + cr * a) >> 8
                BUF[i + 1] = (BUF[i + 1] * inv + cg * a) >> 8
                BUF[i + 2] = (BUF[i + 2] * inv + cb * a) >> 8


# -- design-space helpers (1024 canvas, scale applied inside) ----------

def X(v):
    return v * S


def fill_rect(x1, y1, x2, y2, color):
    xi1, xi2 = int(round(X(x1))), int(round(X(x2)))
    yi1, yi2 = int(round(X(y1))), int(round(X(y2)))
    for y in range(yi1, yi2):
        fill_span(y, xi1, xi2 - 1, color)


def rrect_fill(x1, y1, x2, y2, r, color):
    x1s, x2s = X(x1), X(x2)
    y1s, y2s = X(y1), X(y2)
    rs = float(X(r))
    for y in range(int(round(y1s)), int(round(y2s))):
        yc = y + 0.5
        inset = 0.0
        if yc < y1s + rs:
            dy = yc - (y1s + rs)
            inset = rs - math.sqrt(max(0.0, rs * rs - dy * dy))
        elif yc > y2s - rs:
            dy = yc - (y2s - rs)
            inset = rs - math.sqrt(max(0.0, rs * rs - dy * dy))
        xa = int(math.ceil(x1s + inset - 0.5))
        xb = int(math.floor(x2s - inset - 0.5))
        fill_span(y, xa, xb, color)


def rrect(x1, y1, x2, y2, r, fill=None, outline=None, width=3):
    if outline is not None:
        rrect_fill(x1, y1, x2, y2, r, outline)
    if fill is not None:
        inset = width if outline is not None else 0
        rrect_fill(x1 + inset, y1 + inset, x2 - inset, y2 - inset,
                   max(1, r - inset), fill)


def ellipse_fill(cx, cy, rx, ry, color):
    fill_ellipse_ss(X(cx), X(cy), X(rx), X(ry), color)


def ellipse_box(x1, y1, x2, y2, color):
    ellipse_fill((x1 + x2) / 2.0, (y1 + y2) / 2.0,
                 (x2 - x1) / 2.0, (y2 - y1) / 2.0, color)


def ellipse_outline(cx, cy, rx, ry, fill, outline, width):
    ellipse_fill(cx, cy, rx, ry, outline)
    if fill is not None:
        ellipse_fill(cx, cy, max(0.5, rx - width), max(0.5, ry - width), fill)


def ellipse_box_outline(x1, y1, x2, y2, fill, outline, width):
    ellipse_outline((x1 + x2) / 2.0, (y1 + y2) / 2.0,
                    (x2 - x1) / 2.0, (y2 - y1) / 2.0, fill, outline, width)


def polygon_fill(pts, color, spans=None):
    fill_polygon_ss([(X(px), X(py)) for px, py in pts], color, spans)


def polygon_outline(pts, width, color):
    polyline_ss([(X(px), X(py)) for px, py in pts], X(width), color, closed=True)


def polyline(pts, width, color):
    polyline_ss([(X(px), X(py)) for px, py in pts], X(width), color)


def arc(cx, cy, rx, ry, start_deg, end_deg, color, width):
    steps = max(8, int(abs(end_deg - start_deg) / 2))
    pts = []
    for i in range(steps + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
        pts.append((X(cx + rx * math.cos(a)), X(cy + ry * math.sin(a))))
    polyline_ss(pts, X(width), color)


def arc_box(x1, y1, x2, y2, start_deg, end_deg, color, width):
    arc((x1 + x2) / 2.0, (y1 + y2) / 2.0, (x2 - x1) / 2.0, (y2 - y1) / 2.0,
        start_deg, end_deg, color, width)


def catmull_closed(ctrl, samples=10):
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


def speckles(rng, cx, cy, rx, ry, n, color, rmax=3.2):
    for _ in range(n):
        a = rng.uniform(0, math.tau)
        r = math.sqrt(rng.uniform(0, 1))
        x = cx + rx * r * math.cos(a)
        y = cy + ry * r * math.sin(a)
        rad = rng.uniform(1.0, rmax)
        ellipse_fill(x, y, rad, rad, color)


def sparkle(cx, cy, r):
    p = []
    for i in range(8):
        ang = i * math.pi / 4 - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.34
        p.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    polygon_fill(p, (255, 214, 107))


def spans_dict(span_list):
    d = {}
    for y, x1, x2 in span_list:
        d.setdefault(y, []).append((x1, x2))
    return d


# scene -----------------------------------------------------------------
def build():
    rng = random.Random(SEED)
    del BUF[:]
    BUF.extend(bytes((255, 240, 212)) * (W2 * H2))
    ROW_COLORS.clear()

    # warm wall gradient
    top = (255, 240, 212)
    mid = (251, 219, 176)
    low = (243, 196, 145)
    for yy in range(H2):
        t = yy / (H2 - 1)
        if t < 0.6:
            k = t / 0.6
            c = tuple(int(top[i] + (mid[i] - top[i]) * k) for i in range(3))
        else:
            k = (t - 0.6) / 0.4
            c = tuple(int(mid[i] + (low[i] - mid[i]) * k) for i in range(3))
        ROW_COLORS.append(c)
        fill_span(yy, 0, W2 - 1, c)

    # sunlight shaft: soft-edged translucent polygon over the gradient.
    # The gradient is constant per row, so per-row chunks can be filled
    # with the exactly blended colour instead of per-pixel work.
    shaft_pts_ss = [(X(px), X(py)) for px, py in
                    [(800, 120), (965, 120), (720, 760), (360, 760)]]
    shaft_spans = _polygon_spans_ss(shaft_pts_ss)
    soft = int(55 * S)
    chunk = 16
    for (yy, xa, xb) in shaft_spans:
        bg = ROW_COLORS[yy]
        x = xa
        while x <= xb:
            xe = min(xb, x + chunk - 1)
            cxm = (x + xe) * 0.5
            f = min(1.0, (cxm - xa) / soft, (xb - cxm) / soft)
            f = max(0.0, f)
            a = int(46 * f * f * (3 - 2 * f)) if f > 0 else 0
            if a > 0:
                inv = 255 - a
                col = tuple((bg[i] * inv + (255, 222, 150)[i] * a) // 255
                            for i in range(3))
                fill_span(yy, x, xe, col)
            x = xe + 1

    # window, upper right
    rrect(742, 92, 978, 448, 80, fill=(196, 154, 114))
    rrect(762, 112, 958, 428, 62, fill=(255, 238, 190))
    ellipse_box(812, 140, 888, 216, (255, 209, 120))
    ellipse_box(838, 158, 864, 184, (255, 228, 160))
    polyline([(860, 112), (860, 428)], 9, (196, 154, 114))
    polyline([(762, 270), (958, 270)], 9, (196, 154, 114))
    rrect(730, 436, 990, 464, 8, fill=(176, 132, 92))

    # shelf with jars, upper left
    for (x1, x2, y1, body, lidc) in [
            (55, 115, 188, (243, 227, 192), (201, 106, 69)),
            (130, 186, 166, (191, 211, 184), (138, 106, 69)),
            (200, 252, 196, (239, 195, 154), (201, 106, 69))]:
        rrect(x1, y1, x2, 256, 10, fill=body, outline=(156, 122, 85), width=3)
        rrect(x1 + 4, y1 - 16, x2 - 4, y1 + 4, 6, fill=lidc,
              outline=(156, 122, 85), width=3)
        polyline([(x1 + 12, y1 + 30), (x1 + 12, 238)], 5, (255, 255, 255))
    rrect(34, 254, 278, 280, 8, fill=(185, 137, 92), outline=(146, 104, 64), width=3)
    polygon_fill([(60, 280), (88, 280), (60, 318)], (146, 104, 64))
    polygon_fill([(252, 280), (224, 280), (252, 318)], (146, 104, 64))

    # tiled backsplash
    fill_rect(0, 608, W, 752, (199, 222, 200))
    for x in range(0, W + 1, 86):
        polyline([(x, 608), (x, 752)], 3, (169, 198, 172))
    polyline([(0, 678), (W, 678)], 3, (169, 198, 172))
    polyline([(0, 608), (W, 608)], 5, (156, 122, 85))

    # counter: top surface + cabinet front
    fill_rect(0, 750, W, 828, (220, 169, 107))
    fill_rect(0, 750, W, 772, (239, 192, 127))
    for yy, amp in [(792, 3), (810, 2)]:
        wavy = [(x, yy + amp * math.sin(x / 61.0 + yy)) for x in range(0, W + 1, 32)]
        polyline(wavy, 3, (185, 132, 78))
    fill_rect(0, 828, W, H, (188, 127, 76))
    for x in range(128, W, 128):
        polyline([(x, 828), (x, H)], 4, (160, 106, 62))
    polyline([(0, 828), (W, 828)], 5, (140, 92, 54))
    for (x1, x2) in [(46, 292), (732, 978)]:
        rrect(x1, 862, x2, 992, 14, fill=(196, 136, 82),
              outline=(140, 92, 54), width=4)
        ellipse_box_outline(x2 - 42, 916, x2 - 18, 940, AMBER, BROWN, 3)

    # soft contact shadows on the countertop
    for (cx, cy, rx, ry) in [(512, 838, 200, 15), (155, 806, 115, 13),
                             (868, 812, 118, 13)]:
        soft_ellipse(cx, cy, rx, ry, (120, 70, 30), 62)

    # flour sack, left on the counter
    rrect(70, 632, 242, 808, 34, fill=(234, 217, 174), outline=(138, 106, 69), width=4)
    rrect(86, 600, 226, 668, 16, fill=(217, 190, 140), outline=(138, 106, 69), width=4)
    ellipse_box_outline(104, 594, 208, 632, WHITE, (138, 106, 69), 3)
    ellipse_box(120, 600, 192, 622, (255, 255, 255))
    rrect(116, 686, 196, 768, 10, fill=CREAM, outline=(138, 106, 69), width=3)
    polyline([(156, 758), (156, 700)], 4, BROWN)
    for i, yy in enumerate([708, 722, 736]):
        sgn = 1 if i % 2 == 0 else -1
        polyline([(156, yy + 10), (156 + 14 * sgn, yy)], 3, BROWN)
    polyline([(146, 764), (166, 764)], 3, BROWN)
    ellipse_box(36, 786, 290, 830, WHITE)
    ellipse_box(80, 778, 240, 812, (255, 255, 255))

    # mixing bowl, right on the counter
    bowl_pts = []
    for i in range(33):
        a = i * math.pi / 32
        bowl_pts.append((867 + 105 * math.cos(a), 718 + 59 * math.sin(a)))
    polygon_fill(bowl_pts, (201, 106, 69))
    arc(867, 718, 105, 59, 0, 180, BROWN, 4)
    ellipse_box_outline(762, 688, 972, 748, (233, 201, 168), BROWN, 4)
    ellipse_box(790, 696, 944, 736, WHITE)
    arc(867, 718, 85, 48, 20, 160, (169, 82, 52), 7)
    polyline([(898, 716), (952, 652)], 9, BROWN)
    spoon_pts = []
    for i in range(21):
        a = i * math.tau / 20
        lx, ly = 27 * math.cos(a), 15 * math.sin(a)
        ca, sa = math.cos(-0.85), math.sin(-0.85)
        spoon_pts.append((966 + lx * ca - ly * sa, 638 + lx * sa + ly * ca))
    polygon_fill(spoon_pts, (222, 196, 160))
    polygon_outline(spoon_pts, 3, BROWN)

    # arms first (raised, both hands will grip the board overhead)
    for seq in [[(378, 614), (256, 494), (320, 242)],
                [(648, 614), (770, 494), (722, 246)]]:
        polyline(seq, 60, INK)
        polyline(seq, 44, TEAL)
    for (cx, cy) in [(256, 494), (770, 494)]:
        ellipse_outline(cx, cy, 27, 27, AMBER, INK, 4)
        ellipse_fill(cx, cy, 9, 9, TEAL_DK)

    # legs & boots
    for (x1, x2) in [(402, 462), (562, 622)]:
        rrect(x1, 732, x2, 816, 14, fill=TEAL_DK, outline=INK, width=4)
    for (x1, x2) in [(372, 492), (532, 652)]:
        rrect(x1, 784, x2, 846, 26, fill=(51, 85, 94), outline=INK, width=5)
        rrect(x1 + 4, 818, x2 - 4, 842, 10, fill=(234, 217, 174))

    # torso
    rrect(348, 560, 676, 784, 72, fill=TEAL, outline=INK, width=6)
    for (cx, cy) in [(392, 602), (632, 602)]:
        ellipse_outline(cx, cy, 14, 14, AMBER, INK, 3)
    arc_box(362, 570, 470, 680, 200, 320, TEAL_DK, 4)
    arc_box(554, 570, 662, 680, 220, 340, TEAL_DK, 4)

    # apron
    apron_pts = [(420, 598), (470, 592), (554, 592), (604, 598),
                 (626, 680), (640, 780), (384, 780), (398, 680)]
    polygon_fill(apron_pts, CREAM)
    polygon_outline(apron_pts, 5, INK)
    polyline([(438, 600), (472, 556)], 13, CREAM)
    polyline([(586, 600), (552, 556)], 13, CREAM)
    polyline([(438, 600), (472, 556)], 2, INK)
    rrect(460, 680, 564, 764, 12, fill=CREAM_DK, outline=(138, 106, 69), width=4)
    polyline([(474, 696), (550, 696)], 3, (196, 154, 114))
    for (cx, cy) in [(430, 612), (594, 612), (408, 762), (616, 762)]:
        ellipse_fill(cx, cy, 6, 6, (150, 170, 168))

    # neck, ear dials, head
    rrect(472, 576, 552, 636, 16, fill=TEAL_DK, outline=INK, width=4)
    for cx in (318, 706):
        ellipse_outline(cx, 462, 40, 40, AMBER, INK, 5)
        ellipse_fill(cx, 462, 19, 19, TEAL_DK)
        ellipse_fill(cx, 462, 7, 7, TEAL_PALE)
    rrect(318, 300, 706, 608, 86, fill=TEAL_LT, outline=INK, width=6)
    arc_box(340, 322, 500, 430, 180, 270, (205, 242, 233), 7)
    rrect(362, 348, 662, 578, 68, fill=FACE, outline=(20, 40, 46), width=5)
    for (cx, cy) in [(388, 376), (636, 376), (388, 550), (636, 550)]:
        ellipse_fill(cx, cy, 6, 6, AMBER)

    # soft eye glow + blush
    soft_ellipse(448, 442, 78, 78, GLOW, 90)
    soft_ellipse(562, 442, 52, 45, GLOW, 70)
    soft_ellipse(411, 501, 27, 17, (255, 150, 120), 130)
    soft_ellipse(615, 501, 27, 17, (255, 150, 120), 130)

    # wide hopeful eye glancing up at the loaf
    ellipse_box_outline(406, 400, 490, 484, GLOW, (196, 255, 255), 3)
    ellipse_box(442, 406, 482, 446, (18, 80, 92))
    ellipse_box(458, 412, 474, 428, WHITE)
    ellipse_box(444, 430, 454, 440, (220, 255, 255))
    polyline([(408, 388), (448, 368), (492, 384)], 8, GLOW)
    # proud squinting eye + brow
    polyline([(538, 418), (578, 442), (538, 468)], 13, GLOW)
    polyline([(536, 392), (588, 402)], 8, GLOW)
    # amber nose rivet
    ellipse_box_outline(504, 468, 520, 484, AMBER, (20, 40, 46), 3)
    # open proud grin with tongue and one tooth
    mouth = [(456, 498)] + [(512 + 58 * math.cos(a), 498 + 52 * math.sin(a))
                            for a in [i * math.pi / 14 for i in range(15)]]
    polygon_fill(mouth, (88, 40, 40))
    tongue = [(486, 532)] + [(512 + 28 * math.cos(a), 524 + 24 * math.sin(a))
                             for a in [i * math.pi / 10 for i in range(11)]]
    polygon_fill(tongue, (232, 120, 120))
    rrect(500, 497, 524, 513, 5, fill=WHITE)

    # tiny crooked chef hat, perched top-left of the head
    hat_ctrl = [(362, 330), (352, 288), (382, 258), (420, 247), (456, 252),
                (490, 270), (502, 300), (496, 330)]
    hat_pts = catmull_closed(hat_ctrl, 8)
    polygon_fill(hat_pts, WHITE)
    polygon_outline(hat_pts, 4, INK)
    band_pts = [(356, 322), (502, 290), (510, 328), (366, 362)]
    polygon_fill(band_pts, (255, 248, 230))
    polygon_outline(band_pts, 4, INK)
    speckles(rng, 430, 285, 62, 34, 24, WHITE, rmax=3.0)
    speckles(rng, 430, 285, 62, 34, 10, (230, 222, 200), rmax=2.4)

    # serving board, held overhead
    rrect(282, 178, 748, 234, 26, fill=WOOD, outline=BROWN, width=5)
    for yy, amp, ph in [(196, 2, 0.0), (212, 2, 1.7)]:
        wavy = [(x, yy + amp * math.sin(x / 47.0 + ph)) for x in range(300, 735, 24)]
        polyline(wavy, 3, WOOD_DK)
    polyline([(300, 226), (730, 226)], 4, (146, 90, 44))

    # the lopsided sourdough, leaning right and drooping over the edge
    loaf_ctrl = [(330, 170), (312, 140), (342, 102), (420, 74), (500, 88),
                 (590, 66), (664, 84), (716, 126), (744, 178), (730, 236),
                 (692, 270), (624, 260), (602, 214), (546, 192), (442, 186),
                 (362, 178)]
    loaf_pts = catmull_closed(loaf_ctrl, 10)
    loaf_spans_list = []
    polygon_fill(loaf_pts, CRUST, loaf_spans_list)
    loaf_clip = spans_dict(loaf_spans_list)
    # crust shading clipped to the loaf silhouette
    soft_ellipse(515, 101, 185, 49, CRUST_DK, 110, clip=loaf_clip)
    soft_ellipse(657, 215, 78, 65, (150, 84, 30), 110, clip=loaf_clip)
    soft_ellipse(490, 170, 110, 40, CRUST_LT, 90, clip=loaf_clip)
    # flour patch baked on the top-left of the loaf
    for (cx, cy, rx, ry) in [(400, 108, 66, 26), (452, 96, 48, 20), (360, 122, 34, 16)]:
        soft_ellipse(cx, cy, rx, ry, (255, 250, 238), 105, clip=loaf_clip)
    polygon_outline(loaf_pts, 5, BREAD_INK)
    # scoring slashes: tapered cream almond cuts
    for (cx, cy, ang) in [(439, 123, -0.56), (527, 132, -0.52), (615, 138, -0.48)]:
        for (dy, fillc) in [(5, CRUST_DK), (0, (255, 234, 186))]:
            almond = []
            for i in range(21):
                a = i * math.tau / 20
                lx, ly = 33 * math.cos(a), 9.5 * math.sin(a)
                ca, sa = math.cos(ang), math.sin(ang)
                almond.append((cx + lx * ca - ly * sa, cy + dy + lx * sa + ly * ca))
            polygon_fill(almond, fillc)
            polygon_outline(almond, 2, CRUST_DK)
    # sag wrinkles on the drooping lob
    polyline([(632, 202), (648, 238), (642, 256)], 4, (166, 106, 46))
    polyline([(672, 190), (692, 220), (686, 244)], 4, (166, 106, 46))
    # crust speckles kept inside the silhouette
    placed = 0
    tries = 0
    while placed < 70 and tries < 600:
        tries += 1
        x = rng.uniform(330, 735)
        y = rng.uniform(72, 225)
        row = loaf_clip.get(int(y * S))
        xs = int(x * S)
        if row and any(a <= xs <= b for a, b in row):
            rad = rng.uniform(1.6, 4.2)
            col = (150, 84, 30) if rng.random() < 0.55 else (255, 224, 168)
            ellipse_fill(x, y, rad, rad, col)
            placed += 1
    # crumbs dropping from the lob
    for (cx, cy, r) in [(660, 262, 4), (654, 284, 7)]:
        ellipse_outline(cx, cy, r, r, CRUST, BREAD_INK, 3)

    # hands gripping the board (drawn last, over the board edge)
    for cx in (320, 722):
        ellipse_outline(cx, 232, 40, 40, CREAM, INK, 5)
        for fx in (-22, 0, 22):
            arc(cx + fx, 218, 13, 20, 180, 360, INK, 4)
        ellipse_box_outline(cx - 30, 238, cx - 8, 262, CREAM_DK, INK, 3)
    speckles(rng, 320, 232, 34, 30, 14, WHITE, rmax=2.8)
    speckles(rng, 722, 232, 34, 30, 14, WHITE, rmax=2.8)

    # flour dust all over the robot
    speckles(rng, 600, 390, 58, 30, 8, WHITE, rmax=2.4)
    speckles(rng, 408, 520, 34, 26, 6, WHITE, rmax=2.4)
    speckles(rng, 572, 552, 54, 18, 8, WHITE, rmax=2.4)
    speckles(rng, 512, 700, 118, 78, 45, WHITE, rmax=3.0)
    speckles(rng, 512, 620, 92, 34, 18, WHITE, rmax=2.6)
    speckles(rng, 342, 420, 22, 90, 14, WHITE, rmax=2.4)
    speckles(rng, 682, 420, 22, 90, 14, WHITE, rmax=2.4)
    speckles(rng, 512, 792, 140, 16, 20, WHITE, rmax=3.0)
    speckles(rng, 432, 802, 46, 11, 12, WHITE, rmax=2.4)
    speckles(rng, 592, 802, 46, 11, 12, WHITE, rmax=2.4)
    for (fx, fy) in [(262, 812), (300, 824), (336, 814), (368, 826)]:
        ellipse_fill(fx, fy, 13, 6, (255, 255, 255))

    # soft flour clouds around the boots, sack spill and board corners
    clusters = [(420, 838, 135, 26), (615, 838, 135, 26),
                (165, 802, 110, 22), (700, 262, 46, 22), (300, 250, 42, 20)]
    for (cx, cy, rx, ry) in clusters:
        for _ in range(8):
            ox = rng.uniform(-rx * 0.55, rx * 0.55)
            oy = rng.uniform(-ry * 0.5, ry * 0.5)
            rr = rng.uniform(ry * 0.9, ry * 1.9)
            soft_ellipse(cx + ox, cy + oy, rr, rr * 0.62,
                         (255, 253, 246), rng.randint(50, 100))

    # airborne flour motes drifting in the warm light
    for _ in range(22):
        x = rng.uniform(120, 920)
        y = rng.uniform(90, 760)
        r = rng.uniform(1.4, 3.4)
        soft_ellipse(x, y, r * 2.2, r * 2.2, (255, 252, 240),
                     rng.randint(70, 140))

    # pride sparkles flanking the loaf
    sparkle(272, 108, 26)
    sparkle(782, 88, 20)


def _polygon_spans_ss(pts):
    """Scanline spans (y, xa, xb) for a polygon in supersampled pixels,
    without painting. Used for the sunlight shaft."""
    spans = []
    if len(pts) < 3:
        return spans
    ys = [p[1] for p in pts]
    y_lo = max(0, int(math.floor(min(ys))))
    y_hi = min(H2 - 1, int(math.ceil(max(ys))) - 1)
    n = len(pts)
    edges = [(pts[i], pts[(i + 1) % n]) for i in range(n)]
    for y in range(y_lo, y_hi + 1):
        yc = y + 0.5
        xs = []
        for (x1, y1), (x2, y2) in edges:
            if (y1 > yc) != (y2 > yc):
                xs.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
        if len(xs) < 2:
            continue
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            spans.append((y, int(math.ceil(xs[i] - 0.5)),
                          int(math.floor(xs[i + 1] - 0.5))))
    return spans


def downscale():
    out = bytearray(W * H * 3)
    buf = BUF
    for oy in range(H):
        s0 = (oy * 2) * W2 * 3
        s1 = s0 + W2 * 3
        d = oy * W * 3
        for ox in range(W):
            i0 = s0 + ox * 6
            i1 = s1 + ox * 6
            o = d + ox * 3
            out[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
    return out


def write_png(path, data):
    stride = W * 3
    raw = bytearray((stride + 1) * H)
    for y in range(H):
        raw[y * (stride + 1)] = 0
        raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)] = data[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, payload):
        return (struct.pack(">I", len(payload)) + typ + payload +
                struct.pack(">I", zlib.crc32(typ + payload) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
           chunk(b"IDAT", comp) + chunk(b"IEND", b""))
    path.write_bytes(png)


def main():
    build()
    img = downscale()
    primary = Path("/output/entry.png")
    try:
        primary.parent.mkdir(parents=True, exist_ok=True)
        probe = primary.parent / ".write_probe"
        probe.write_bytes(b"ok")
        probe.unlink()
    except OSError:
        primary = None
    if primary is not None:
        try:
            write_png(primary, img)
            print(f"wrote {primary} ({primary.stat().st_size} bytes)")
            return
        except OSError:
            pass
    fallback = Path(__file__).resolve().parent / "entry.png"
    write_png(fallback, img)
    print(f"wrote {fallback} ({fallback.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
