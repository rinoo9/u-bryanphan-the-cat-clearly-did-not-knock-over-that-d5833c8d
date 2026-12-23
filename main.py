#!/usr/bin/env python3
"""Mug Fell Itself - one square picture, pure stdlib.

A ginger house cat sits bolt upright beside a freshly toppled coffee
mug, one paw still hovering in the air, eyes wide and looking very
hard at anything except the spill. Rendered with a small span-based
rasterizer and a hand-rolled PNG encoder; no third-party packages.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
rng = random.Random(20261223)
buf = bytearray(W * H * 3)


def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def put(x, y, col, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = clamp(col[0]), clamp(col[1]), clamp(col[2])
        else:
            buf[i] = clamp(buf[i] + (col[0] - buf[i]) * alpha)
            buf[i + 1] = clamp(buf[i + 1] + (col[1] - buf[i + 1]) * alpha)
            buf[i + 2] = clamp(buf[i + 2] + (col[2] - buf[i + 2]) * alpha)


def span(y, x0, x1, col, alpha=1.0):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    if alpha >= 1.0:
        pat = bytes((clamp(col[0]), clamp(col[1]), clamp(col[2]))) * (x1 - x0 + 1)
        i = (y * W + x0) * 3
        buf[i:i + len(pat)] = pat
    else:
        for x in range(x0, x1 + 1):
            put(x, y, col, alpha)


def rect(x0, y0, x1, y1, top, bottom=None, alpha=1.0):
    bottom = bottom or top
    for y in range(int(y0), int(y1) + 1):
        t = (y - y0) / max(1.0, y1 - y0)
        span(y, x0, x1, mix(top, bottom, t), alpha)


def ellipse(cx, cy, rx, ry, top, bottom=None, alpha=1.0):
    bottom = bottom or top
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        half = rx * math.sqrt(1 - t * t)
        span(y, cx - half, cx + half, mix(top, bottom, (t + 1) / 2), alpha)


def soft_ellipse(cx, cy, rx, ry, col, alpha):
    for k in range(10, 0, -1):
        ellipse(cx, cy, rx * k / 10, ry * k / 10, col, col, alpha / 5)


def polygon(points, top, bottom=None, alpha=1.0):
    bottom = bottom or top
    ys = [p[1] for p in points]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, yy1 = points[i]
            x2, yy2 = points[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                xs.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        t = (y - y0) / max(1.0, y1 - y0)
        for j in range(0, len(xs) - 1, 2):
            span(y, xs[j], xs[j + 1], mix(top, bottom, t), alpha)


def disc(cx, cy, r, col, alpha=1.0):
    ellipse(cx, cy, r, r, col, col, alpha)


def stroke(points, width, col, alpha=1.0):
    r = width / 2
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        steps = max(1, int(math.hypot(x2 - x1, y2 - y1) / max(1.0, r * 0.6)))
        for s in range(steps + 1):
            t = s / steps
            disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, col, alpha)


def bezier(p0, p1, p2, p3, width, col, alpha=1.0):
    pts = []
    for i in range(41):
        t = i / 40
        u = 1 - t
        pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    stroke(pts, width, col, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, col, alpha=1.0):
    pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / 40),
            cy + ry * math.sin(a0 + (a1 - a0) * i / 40)) for i in range(41)]
    stroke(pts, width, col, alpha)


# palette
CREAM = (252, 240, 218)
WALL_T, WALL_B = (250, 227, 192), (238, 192, 143)
WOOD_T, WOOD_B = (190, 126, 70), (128, 76, 38)
FUR_T, FUR_B = (246, 166, 84), (214, 116, 52)
FUR_DARK = (178, 88, 40)
FUR_LIGHT = (255, 226, 178)
COFFEE = (74, 42, 24)
COFFEE_L = (122, 74, 38)
TEAL = (38, 128, 132)
INK = (52, 36, 28)


def background():
    rect(0, 0, W - 1, 668, WALL_T, WALL_B)
    # backsplash tiles
    for y in range(492, 668, 44):
        span(y, 0, W - 1, (226, 176, 128), 0.55)
        span(y + 1, 0, W - 1, (255, 238, 210), 0.35)
    for row, y in enumerate(range(492, 668, 44)):
        off = 60 if row % 2 else 0
        for x in range(off, W, 120):
            for yy in range(y, min(y + 44, 668)):
                put(x, yy, (226, 176, 128), 0.5)
    # window, left, morning light
    rect(52, 58, 372, 486, (255, 250, 232))
    rect(72, 78, 352, 466, (196, 226, 238), (255, 236, 196))
    disc(150, 160, 62, (255, 244, 190), 0.85)
    disc(150, 160, 40, (255, 250, 214), 0.9)
    ellipse(268, 150, 74, 26, (255, 255, 248), (255, 255, 248), 0.75)
    ellipse(120, 300, 88, 30, (255, 255, 246), (255, 255, 246), 0.55)
    polygon([(72, 466), (180, 356), (272, 466)], (168, 196, 158), (128, 164, 122))
    polygon([(200, 466), (300, 382), (352, 466)], (150, 184, 140), (112, 150, 108))
    rect(204, 78, 220, 466, (255, 250, 232))
    rect(72, 262, 352, 278, (255, 250, 232))
    rect(40, 482, 384, 506, (214, 164, 112), (178, 128, 80))
    # plant on the sill
    polygon([(292, 482), (348, 482), (338, 430), (302, 430)], (196, 96, 62), (160, 72, 44))
    for dx, dy, ln in [(-38, -70, 60), (-14, -92, 78), (14, -96, 82), (40, -72, 62), (0, -64, 52)]:
        bezier((320, 434), (320 + dx * 0.4, 434 + dy * 0.6),
               (320 + dx, 434 + dy), (320 + dx * 1.25, 434 + dy + 26), 9, (84, 140, 84), 0.95)
        ellipse(320 + dx * 1.25, 434 + dy + 30, 15, 9, (104, 164, 96), (76, 130, 76))
    # shelf, right, with jars and books
    rect(646, 196, 968, 216, (168, 112, 64), (132, 84, 46))
    for x, w, h, c in [(676, 52, 84, (238, 226, 200)), (740, 44, 66, (214, 150, 96)),
                       (796, 56, 92, (196, 214, 206))]:
        rect(x, 196 - h, x + w, 196, c, mix(c, (120, 84, 52), 0.35))
        rect(x - 3, 196 - h - 12, x + w + 3, 196 - h, (146, 96, 58))
        rect(x + 7, 196 - h + 14, x + 13, 188, (255, 252, 240), None, 0.5)
    for i, c in enumerate([(178, 74, 64), (64, 110, 138), (222, 168, 74), (96, 142, 96)]):
        rect(874 + i * 24, 118 + (i % 2) * 10, 894 + i * 24, 196, c, mix(c, INK, 0.3))
    # little framed picture
    rect(700, 268, 856, 404, (146, 96, 58))
    rect(714, 282, 842, 390, (250, 240, 216), (240, 220, 186))
    disc(778, 326, 30, (246, 180, 92))
    polygon([(742, 300), (756, 272), (768, 302)], FUR_B)
    polygon([(788, 302), (800, 272), (814, 300)], FUR_B)
    disc(766, 324, 5, INK)
    disc(790, 324, 5, INK)
    arc(778, 338, 14, 10, 0.2, 2.9, 4, INK)
    # hanging pendant lamp
    stroke([(880, 0), (880, 66)], 5, (90, 64, 44))
    polygon([(824, 132), (936, 132), (902, 66), (858, 66)], (64, 110, 112), (40, 80, 84))
    disc(880, 140, 17, (255, 238, 180))
    soft_ellipse(880, 190, 130, 90, (255, 226, 160), 0.35)
    # table
    rect(0, 668, W - 1, H - 1, WOOD_T, WOOD_B)
    rect(0, 668, W - 1, 682, (216, 154, 92))
    for y in (756, 846, 936):
        span(y, 0, W - 1, (110, 64, 32), 0.65)
        span(y + 2, 0, W - 1, (226, 168, 104), 0.4)
    for _ in range(260):
        y = rng.uniform(690, 1010)
        x = rng.uniform(0, 940)
        ln = rng.uniform(40, 150)
        stroke([(x, y), (x + ln, y + rng.uniform(-3, 3))], rng.uniform(1.5, 3),
               (150, 96, 50) if rng.random() < 0.6 else (214, 154, 92), 0.35)
    # warm light wash from the window
    polygon([(372, 90), (760, 668), (330, 668), (120, 240)], (255, 240, 200), None, 0.13)


def spill_and_mug():
    # glossy puddle, lobes first
    soft_ellipse(770, 946, 260, 62, (70, 40, 20), 0.5)
    for cx, cy, rx, ry in [(770, 938, 238, 54), (620, 922, 96, 34), (905, 928, 110, 38),
                           (712, 968, 150, 34), (852, 964, 120, 30)]:
        ellipse(cx, cy, rx, ry, COFFEE_L, COFFEE)
    ellipse(758, 930, 190, 38, (96, 58, 30), COFFEE, 0.8)
    for cx, cy, rx, ry in [(660, 922, 62, 10), (812, 944, 84, 11), (724, 958, 48, 8)]:
        ellipse(cx, cy, rx, ry, (255, 226, 190), None, 0.38)
    for _ in range(46):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(0.75, 1.35)
        x = 770 + math.cos(a) * 238 * d
        y = 938 + math.sin(a) * 54 * d
        r = rng.uniform(3, 11)
        ellipse(x, y, r, r * 0.55, COFFEE_L, COFFEE)
        disc(x - r * 0.3, y - r * 0.2, max(1.2, r * 0.22), (255, 230, 198), 0.6)
    # drip trail from mug mouth to puddle
    bezier((716, 858), (706, 892), (724, 910), (712, 932), 13, COFFEE, 0.95)
    # tipped mug: body lying on its side, mouth toward the cat
    soft_ellipse(800, 900, 150, 34, (70, 40, 20), 0.55)
    polygon([(716, 742), (852, 768), (862, 884), (724, 894)], (250, 246, 236), (206, 196, 182))
    polygon([(716, 742), (852, 768), (856, 812), (720, 800)], TEAL, (28, 104, 110))
    for i in range(6):
        disc(742 + i * 20, 786 + i * 3, 5, (255, 244, 214), 0.9)
    ellipse(720, 818, 34, 78, (255, 252, 244), (214, 204, 188))
    ellipse(718, 818, 24, 64, (96, 58, 30), COFFEE)
    ellipse(712, 792, 10, 26, (150, 98, 56), None, 0.8)
    ellipse(856, 826, 20, 58, (236, 228, 214), (196, 186, 172))
    # handle, up in the air, ends planted on the mug body
    arc(800, 752, 50, 46, math.pi * 0.98, math.pi * 2.02, 17, (244, 240, 228))
    arc(800, 752, 50, 46, math.pi * 1.12, math.pi * 1.88, 6, (255, 255, 250), 0.7)
    # coffee still pouring out
    bezier((706, 856), (692, 884), (700, 906), (690, 928), 9, COFFEE_L, 0.95)
    # one faint steam curl off the far edge of the spill
    bezier((918, 906), (898, 862), (932, 824), (914, 786), 5, (255, 252, 246), 0.3)


def cat():
    soft_ellipse(432, 972, 252, 46, (70, 40, 20), 0.55)
    # tail curling round the front, tip near the spill
    bezier((612, 880), (706, 930), (700, 992), (588, 996), 46, FUR_B)
    bezier((612, 880), (706, 930), (700, 992), (588, 996), 30, FUR_T)
    for t in (0.55, 0.72, 0.88):
        x = 612 + (588 - 612) * t + 96 * math.sin(t * math.pi)
        y = 880 + 116 * t
        stroke([(x - 8, y - 18), (x + 10, y + 16)], 13, FUR_DARK, 0.85)
    ellipse(588, 994, 34, 20, FUR_LIGHT, FUR_T)
    # haunches and body
    ellipse(292, 862, 108, 118, FUR_T, FUR_B)
    ellipse(574, 862, 108, 118, FUR_T, FUR_B)
    ellipse(433, 772, 208, 232, FUR_T, FUR_B)
    ellipse(433, 806, 128, 178, (255, 238, 208), FUR_LIGHT)
    # body stripes
    for side in (-1, 1):
        for i, y in enumerate((664, 724, 784, 844)):
            x = 433 + side * (168 - i * 8)
            bezier((x, y), (x - side * 34, y + 16), (x - side * 52, y + 34),
                   (x - side * 66, y + 58), 15, FUR_DARK, 0.8)
    # grounded front leg and paw, planted like an alibi
    stroke([(382, 826), (380, 946)], 58, FUR_B)
    stroke([(382, 826), (380, 946)], 44, FUR_T)
    ellipse(380, 958, 52, 26, FUR_LIGHT, FUR_T)
    for dx in (-26, 0, 26):
        stroke([(380 + dx, 942), (380 + dx, 966)], 5, FUR_DARK, 0.7)
    # raised paw, still hovering by the mug - the tell
    bezier((556, 792), (614, 740), (642, 698), (656, 650), 54, FUR_B)
    bezier((556, 792), (614, 740), (642, 698), (656, 650), 38, FUR_T)
    ellipse(660, 632, 44, 40, FUR_LIGHT, FUR_T)
    for dx, dy in [(-30, -22), (-10, -32), (12, -32), (30, -20)]:
        ellipse(660 + dx, 632 + dy, 13, 15, (250, 196, 188), (238, 168, 160))
    ellipse(660, 640, 20, 16, (246, 178, 170), (234, 154, 146))
    # ears
    polygon([(292, 356), (268, 196), (408, 282)], FUR_T, FUR_B)
    polygon([(574, 356), (598, 196), (458, 282)], FUR_T, FUR_B)
    polygon([(306, 330), (292, 232), (382, 288)], (250, 198, 188), (240, 168, 160))
    polygon([(560, 330), (574, 232), (484, 288)], (250, 198, 188), (240, 168, 160))
    for side in (-1, 1):
        for i in range(5):
            x = 433 + side * (118 + i * 6)
            stroke([(x, 300 - i * 12), (x + side * 26, 262 - i * 16)], 5, FUR_LIGHT, 0.8)
    # head
    ellipse(433, 440, 196, 178, FUR_T, FUR_B)
    ellipse(433, 520, 128, 92, (255, 240, 214), FUR_LIGHT)
    # forehead stripes
    for dx, ln in [(-72, 54), (-36, 70), (0, 78), (36, 70), (72, 54)]:
        bezier((433 + dx, 282), (433 + dx * 1.05, 282 + ln * 0.5),
               (433 + dx * 0.92, 282 + ln * 0.8), (433 + dx * 0.85, 282 + ln), 13, FUR_DARK, 0.85)
    for side in (-1, 1):
        for i, y in enumerate((452, 492, 532)):
            bezier((433 + side * 186, y), (433 + side * 150, y + 8),
                   (433 + side * 128, y + 18), (433 + side * 112, y + 34), 12, FUR_DARK, 0.75)
    # blush
    soft_ellipse(308, 530, 44, 26, (248, 170, 150), 0.5)
    soft_ellipse(558, 530, 44, 26, (248, 170, 150), 0.5)
    # huge innocent eyes, pupils slid hard away from the mug
    for cx in (356, 510):
        ellipse(cx, 446, 52, 62, (255, 255, 252), (238, 240, 228))
        ellipse(cx - 24, 434, 32, 43, (96, 168, 96), (52, 116, 66))
        ellipse(cx - 27, 434, 16, 33, (24, 28, 24))
        disc(cx - 37, 414, 11, (255, 255, 255))
        disc(cx - 13, 456, 6, (255, 255, 255), 0.9)
        arc(cx, 446, 54, 64, math.pi * 1.08, math.pi * 1.92, 7, INK)
    # raised brows - pure denial
    arc(356, 372, 46, 26, math.pi * 1.12, math.pi * 1.88, 9, FUR_DARK)
    arc(510, 372, 46, 26, math.pi * 1.12, math.pi * 1.88, 9, FUR_DARK)
    # nose and the flat little mouth
    polygon([(414, 508), (452, 508), (433, 530)], (238, 130, 138), (220, 104, 116))
    stroke([(433, 530), (433, 544)], 6, INK)
    arc(416, 544, 18, 12, 0.15, math.pi * 0.95, 6, INK)
    arc(450, 544, 18, 12, 0.05, math.pi * 0.85, 6, INK)
    # whiskers
    for side in (-1, 1):
        for i, dy in enumerate((-16, 2, 20)):
            bezier((433 + side * 62, 522 + dy * 0.5),
                   (433 + side * 150, 514 + dy),
                   (433 + side * 220, 520 + dy * 1.5),
                   (433 + side * 268, 534 + dy * 1.9), 4, (255, 252, 244), 0.9)
    # fur texture strokes over body and head rim
    for _ in range(950):
        a = rng.uniform(0, math.tau)
        rr = math.sqrt(rng.random())
        x = 433 + math.cos(a) * 196 * rr
        y = 772 + math.sin(a) * 224 * rr
        if abs(x - 433) < 140 and y > 560:
            continue
        ln = rng.uniform(9, 20)
        col = FUR_LIGHT if rng.random() < 0.45 else FUR_DARK
        stroke([(x, y), (x + rng.uniform(-3, 3), y + ln)], 2.6, col, 0.17)
    for _ in range(420):
        a = rng.uniform(0, math.tau)
        rr = 0.72 + 0.28 * rng.random()
        x = 433 + math.cos(a) * 192 * rr
        y = 440 + math.sin(a) * 174 * rr
        if y > 478:
            continue
        stroke([(x, y), (x + math.cos(a) * 12, y + math.sin(a) * 12 + 5)], 2.6,
               FUR_LIGHT if rng.random() < 0.5 else FUR_DARK, 0.18)


def finish():
    # a few coffee pawprints leading away - nobody's, obviously
    for x, y, s in [(250, 982, 1.0), (176, 950, 0.85), (112, 986, 0.7)]:
        ellipse(x, y, 17 * s, 13 * s, COFFEE, COFFEE, 0.75)
        for dx, dy in [(-18, -14), (-6, -20), (7, -20), (18, -13)]:
            ellipse(x + dx * s, y + dy * s, 6 * s, 8 * s, COFFEE, COFFEE, 0.75)
    # vignette
    for y in range(H):
        for x in (0, 1, 2, W - 3, W - 2, W - 1):
            put(x, y, (60, 36, 20), 0.25)
    for k in range(46):
        a = 0.16 * (1 - k / 46)
        span(k, 0, W - 1, (70, 42, 22), a * 0.5)
        span(H - 1 - k, 0, W - 1, (52, 30, 16), a)
    # deterministic grain speckle
    for _ in range(9000):
        x = rng.randrange(W)
        y = rng.randrange(H)
        put(x, y, (255, 246, 228) if rng.random() < 0.5 else (70, 44, 26), 0.16)


def write_png(path):
    raw = bytearray()
    stride = W * 3
    prev = bytes(stride)
    for y in range(H):
        row = bytes(buf[y * stride:(y + 1) * stride])
        sub = bytearray(stride)
        for i in range(stride):
            left = row[i - 3] if i >= 3 else 0
            sub[i] = (row[i] - left) & 0xFF
        raw.append(1)
        raw += sub
        prev = row
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


def main():
    background()
    spill_and_mug()
    cat()
    finish()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
