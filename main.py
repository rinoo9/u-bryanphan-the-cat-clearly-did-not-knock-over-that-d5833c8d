"""Mug Fell Itself: a very innocent cat, rendered with the standard library."""

import math
import os
import struct
import zlib

W = H = 1024
canvas = bytearray(W * H * 3)


def put(x, y, colour, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            canvas[i:i + 3] = bytes(colour)
        else:
            for k in range(3):
                canvas[i + k] = int(canvas[i + k] * (1 - alpha) + colour[k] * alpha)


def rect(x0, y0, x1, y1, colour, alpha=1.0):
    for yy in range(max(0, y0), min(H, y1)):
        for xx in range(max(0, x0), min(W, x1)):
            put(xx, yy, colour, alpha)


def ellipse(cx, cy, rx, ry, colour, alpha=1.0, tilt=0.0):
    ca, sa = math.cos(tilt), math.sin(tilt)
    span = int(max(rx, ry)) + 2
    for yy in range(cy - span, cy + span + 1):
        for xx in range(cx - span, cx + span + 1):
            dx, dy = xx - cx, yy - cy
            u = (dx * ca + dy * sa) / rx
            v = (-dx * sa + dy * ca) / ry
            if u * u + v * v <= 1.0:
                put(xx, yy, colour, alpha)


def polygon(points, colour, alpha=1.0):
    ys = [p[1] for p in points]
    for yy in range(max(0, min(ys)), min(H, max(ys) + 1)):
        nodes = []
        for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
            if (ay <= yy < by) or (by <= yy < ay):
                nodes.append(ax + (yy - ay) * (bx - ax) / (by - ay))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            for xx in range(int(a), int(b) + 1):
                put(xx, yy, colour, alpha)


def stroke(points, width, colour, alpha=1.0):
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        steps = max(2, int(math.hypot(bx - ax, by - ay)))
        for s in range(steps + 1):
            t = s / steps
            ellipse(int(ax + (bx - ax) * t), int(ay + (by - ay) * t),
                    width, width, colour, alpha)


def ring(cx, cy, rx, ry, width, colour, alpha=1.0, start=0.0, end=6.2832):
    steps = 220
    for s in range(steps + 1):
        a = start + (end - start) * s / steps
        ellipse(int(cx + rx * math.cos(a)), int(cy + ry * math.sin(a)),
                width, width, colour, alpha)


def backdrop():
    for yy in range(H):
        t = yy / H
        tone = (int(238 - 62 * t), int(226 - 54 * t), int(196 - 38 * t))
        rect(0, yy, W, yy + 1, tone)
    # sunlit window, left
    rect(56, 64, 372, 520, (112, 82, 58))
    rect(78, 86, 350, 498, (196, 226, 232))
    for yy in range(86, 498):
        glow = (yy - 86) / 412
        rect(78, yy, 350, yy + 1,
             (int(214 - 30 * glow), int(236 - 22 * glow), int(238 - 8 * glow)))
    ellipse(292, 158, 46, 46, (255, 226, 140))
    ellipse(150, 420, 130, 62, (126, 168, 118))
    ellipse(300, 448, 110, 54, (104, 150, 104))
    rect(204, 86, 222, 498, (112, 82, 58))
    rect(78, 282, 350, 300, (112, 82, 58))
    polygon([(372, 520), (760, 660), (1024, 660), (1024, 1024), (0, 1024), (0, 700)],
            (255, 244, 200), 0.16)
    # shelf with jars, right
    rect(640, 196, 982, 220, (128, 88, 56))
    for jx, jw, jh, jc in [(668, 62, 104, (196, 92, 70)), (748, 52, 82, (84, 132, 140)),
                           (818, 70, 118, (222, 170, 84)), (906, 56, 90, (150, 104, 150))]:
        rect(jx, 196 - jh, jx + jw, 196, jc)
        rect(jx - 4, 188 - jh, jx + jw + 4, 200 - jh, (92, 62, 42))
        rect(jx + 8, 206 - jh, jx + 18, 186, (255, 255, 255), 0.35)
    # hanging plant
    stroke([(540, 0), (540, 92)], 4, (92, 70, 48))
    ellipse(540, 122, 62, 40, (176, 96, 66))
    seed = 7
    for _ in range(46):
        seed = (seed * 1103515245 + 12345) % 2147483648
        ang = seed % 628 / 100
        seed = (seed * 1103515245 + 12345) % 2147483648
        reach = 46 + seed % 92
        leaf_x = int(540 + reach * math.cos(ang))
        leaf_y = int(112 + abs(reach * math.sin(ang)) * 0.9)
        stroke([(540, 112), (leaf_x, leaf_y)], 3, (74, 128, 76))
        ellipse(leaf_x, leaf_y, 17, 9, (92, 154, 88), 0.95, ang)


def counter():
    rect(0, 648, W, H, (154, 104, 64))
    for yy in range(648, H):
        shade = int(18 * math.sin(yy / 26))
        rect(0, yy, W, yy + 1, (154 + shade, 104 + shade // 2, 64))
    for yy in (724, 812, 904):
        rect(0, yy, W, yy + 5, (104, 66, 38))
    seed = 31
    for _ in range(130):
        seed = (seed * 1103515245 + 12345) % 2147483648
        gx, gy = seed % W, 656 + seed % 350
        stroke([(gx, gy), (gx + 44 + seed % 70, gy + seed % 7 - 3)], 2,
               (120, 76, 42), 0.45)
    rect(0, 648, W, 664, (196, 142, 92))


def coffee_spill():
    ellipse(770, 856, 232, 62, (74, 42, 26))
    ellipse(742, 848, 196, 48, (96, 56, 32))
    ellipse(688, 838, 92, 24, (128, 82, 48), 0.8)
    for dx, dy, dr in [(548, 886, 22), (936, 812, 17), (986, 884, 26),
                       (612, 922, 14), (866, 934, 19)]:
        ellipse(dx, dy, dr, dr // 2 + 4, (82, 48, 28))
    # glossy streaks
    stroke([(618, 842), (760, 828)], 6, (214, 170, 122), 0.55)
    stroke([(700, 874), (884, 858)], 5, (214, 170, 122), 0.4)
    # paw-print trail walking away from the scene
    for px, py, tilt in [(612, 918, 0.4), (540, 952, -0.3), (462, 924, 0.5),
                         (392, 962, -0.2)]:
        ellipse(px, py, 24, 18, (74, 42, 26), 0.9, tilt)
        for ox, oy in [(-26, -20), (-9, -30), (10, -30), (27, -18)]:
            ellipse(px + ox, py + oy, 9, 12, (74, 42, 26), 0.9, tilt)


def fallen_mug():
    # tipped mug on its side, mouth facing the viewer-left
    polygon([(700, 700), (884, 724), (876, 846), (694, 820)], (52, 118, 138))
    polygon([(700, 700), (884, 724), (880, 768), (698, 744)], (74, 150, 168))
    ellipse(697, 760, 34, 62, (238, 240, 236))
    ellipse(697, 760, 24, 50, (96, 58, 34))
    ellipse(690, 744, 13, 30, (140, 96, 58), 0.85)
    ring(910, 782, 52, 58, 13, (52, 118, 138), 1.0, -1.25, 1.25)
    ring(910, 782, 52, 58, 5, (110, 184, 198), 0.8, -1.1, 0.4)
    # polka dots on the body
    for dx, dy in [(748, 758), (812, 748), (782, 802), (846, 796), (730, 800)]:
        ellipse(dx, dy, 15, 15, (246, 226, 170))
    # splash droplets mid-air
    for dx, dy, dr in [(640, 700, 10), (612, 742, 8), (664, 654, 7),
                       (596, 688, 6), (700, 632, 6)]:
        ellipse(dx, dy, dr, dr + 4, (96, 58, 34))


def cat():
    fur, dark, cream = (232, 138, 58), (196, 98, 36), (252, 232, 202)
    # tail curling round the front, striped
    ring(300, 884, 218, 74, 34, fur, 1.0, 0.15, 3.4)
    for a in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0):
        tx, ty = int(300 + 218 * math.cos(a)), int(884 + 74 * math.sin(a))
        stroke([(tx - 16, ty - 22), (tx + 16, ty + 22)], 9, dark, 0.85)
    # seated body and cream chest
    ellipse(392, 700, 196, 238, fur)
    ellipse(392, 742, 118, 178, cream)
    ellipse(252, 842, 92, 104, fur)
    ellipse(536, 842, 92, 104, fur)
    # body stripes
    for sx, sy in [(238, 640), (226, 716), (548, 640), (560, 716), (262, 566), (522, 566)]:
        stroke([(sx - 34, sy), (sx + 34, sy + 16)], 11, dark, 0.8)
    # front legs; the right one is still raised toward the mug
    stroke([(330, 820), (322, 948)], 40, fur)
    ellipse(322, 956, 48, 28, cream)
    stroke([(470, 800), (584, 706)], 38, fur)
    ellipse(600, 694, 46, 42, cream)
    for ox, oy in [(-24, -14), (0, -24), (24, -14)]:
        ellipse(600 + ox, 694 + oy, 11, 14, (238, 150, 150))
    ellipse(600, 706, 20, 15, (238, 150, 150))
    # ears
    polygon([(262, 392), (286, 238), (392, 330)], fur)
    polygon([(522, 392), (498, 238), (392, 330)], fur)
    polygon([(292, 362), (304, 282), (362, 336)], (244, 166, 156))
    polygon([(492, 362), (480, 282), (422, 336)], (244, 166, 156))
    # head
    ellipse(392, 452, 178, 158, fur)
    ellipse(392, 520, 104, 82, cream)
    for sx in (330, 392, 454):
        stroke([(sx, 308), (sx, 356)], 12, dark, 0.85)
    for sx, sy in [(238, 452), (546, 452)]:
        stroke([(sx - 26, sy), (sx + 26, sy + 10)], 10, dark, 0.8)
    # wide eyes glancing hard away from the mug
    for ex in (322, 462):
        ellipse(ex, 448, 42, 48, (255, 255, 250))
        ellipse(ex - 16, 436, 21, 27, (58, 110, 72))
        ellipse(ex - 17, 436, 10, 19, (24, 24, 24))
        ellipse(ex - 24, 424, 7, 7, (255, 255, 255))
        ring(ex, 448, 42, 48, 5, dark, 0.9, 3.4, 6.0)
    # raised innocent brows
    stroke([(282, 384), (352, 368)], 9, dark)
    stroke([(432, 368), (502, 384)], 9, dark)
    # nose and a small round guilty mouth
    polygon([(376, 512), (408, 512), (392, 532)], (226, 110, 116))
    ring(392, 560, 17, 14, 5, (120, 62, 48))
    # whiskers
    for wy, tilt in [(512, -18), (536, 2), (560, 22)]:
        stroke([(300, wy), (168, wy + tilt)], 4, (255, 250, 240), 0.9)
        stroke([(484, wy), (616, wy + tilt)], 4, (255, 250, 240), 0.9)
    # blush
    ellipse(272, 528, 34, 18, (244, 150, 130), 0.55)
    ellipse(512, 528, 34, 18, (244, 150, 130), 0.55)


def grain_and_vignette():
    seed = 99
    for _ in range(16000):
        seed = (seed * 1103515245 + 12345) % 2147483648
        gx, gy = seed % W, (seed // 1024) % H
        lift = 14 if seed % 2 else -14
        i = (gy * W + gx) * 3
        for k in range(3):
            canvas[i + k] = max(0, min(255, canvas[i + k] + lift))
    for yy in range(H):
        for xx in range(0, W, 2):
            d = math.hypot(xx - 512, yy - 512) / 724
            if d > 0.72:
                f = 1 - 0.34 * (d - 0.72) / 0.28
                for ox in (0, 1):
                    i = (yy * W + xx + ox) * 3
                    for k in range(3):
                        canvas[i + k] = int(canvas[i + k] * f)


def save_png(path):
    raw = b"".join(b"\x00" + bytes(canvas[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)


def main():
    backdrop()
    counter()
    coffee_spill()
    fallen_mug()
    cat()
    grain_and_vignette()
    out = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out, exist_ok=True)
    save_png(os.path.join(out, "entry.png"))
    print("Mug Fell Itself")  # entry.png carries the joke


main()
