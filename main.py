#!/usr/bin/env python3
"""A corgi astronaut losing a friendly fight with zero-gravity ramen.

Stdlib-only picture: shapes are scan-filled on a 2048px canvas, averaged
down to 1024x1024, and encoded as PNG with zlib/struct (no PIL).
The output folder is MAKEFUN_OUTPUT_DIR, defaulting to /output.
"""
import math
import os
import struct
import zlib

S = 2                      # supersampling factor
N = 1024
M = N * S
rows = [bytearray(M * 3) for _ in range(M)]


def paint_span(yy, xa, xb, colour):
    if yy < 0 or yy >= M:
        return
    xa = max(0, int(round(xa)))
    xb = min(M - 1, int(round(xb)))
    if xb >= xa:
        rows[yy][xa * 3:(xb + 1) * 3] = bytes(colour) * (xb - xa + 1)


def box(x, y, w, h, colour):
    for yy in range(int(y * S), int((y + h) * S)):
        paint_span(yy, x * S, (x + w) * S - 1, colour)


def disc(cx, cy, rx, ry, colour):
    top = int((cy - ry) * S)
    bottom = int((cy + ry) * S)
    for yy in range(top, bottom + 1):
        t = (yy / S - cy) / ry
        if -1.0 <= t <= 1.0:
            half = rx * math.sqrt(1.0 - t * t)
            paint_span(yy, (cx - half) * S, (cx + half) * S, colour)


def polygon(points, colour):
    pts = [(x * S, y * S) for x, y in points]
    lo = int(min(p[1] for p in pts))
    hi = int(max(p[1] for p in pts))
    for yy in range(lo, hi + 1):
        cuts = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                cuts.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        cuts.sort()
        for i in range(0, len(cuts) - 1, 2):
            paint_span(yy, cuts[i], cuts[i + 1], colour)


def stroke(x1, y1, x2, y2, radius, colour):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 2.5))
    for i in range(steps + 1):
        t = i / steps
        disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, radius, radius, colour)


def curve(points, radius, colour):
    """Smooth stroke through control points (Catmull-Rom sampling)."""
    pts = [points[0]] + list(points) + [points[-1]]
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        steps = 26
        prev = None
        for j in range(steps + 1):
            t = j / steps
            t2, t3 = t * t, t * t * t
            xy = []
            for k in (0, 1):
                xy.append(0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t
                                 + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                                 + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3))
            if prev is not None:
                stroke(prev[0], prev[1], xy[0], xy[1], radius, colour)
            prev = xy


def ring(cx, cy, rx, ry, width, colour):
    disc(cx, cy, rx, ry, colour)
    # punch the middle back out with whatever was underneath is unsafe,
    # so callers redraw the interior right after calling ring().
    disc(cx, cy, rx - width, ry - width, (0, 0, 0))


def save_png(path):
    raw = bytearray()
    for y in range(N):
        raw.append(0)
        top, bot = rows[2 * y], rows[2 * y + 1]
        for x in range(N):
            i = 6 * x
            raw.append((top[i] + top[i + 3] + bot[i] + bot[i + 3]) // 4)
            raw.append((top[i + 1] + top[i + 4] + bot[i + 1] + bot[i + 4]) // 4)
            raw.append((top[i + 2] + top[i + 5] + bot[i + 2] + bot[i + 5]) // 4)

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", N, N, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


INK = (24, 28, 52)
CREAM = (255, 246, 226)
ORANGE = (238, 145, 62)
ORANGE_D = (201, 103, 38)
PINK = (248, 164, 168)
SUIT = (244, 247, 250)
SUIT_SH = (198, 211, 226)
RED = (224, 62, 62)
TEAL = (45, 190, 190)
NOODLE = (250, 205, 105)
NOODLE_D = (226, 165, 62)


def backdrop():
    for y in range(N):
        t = y / N
        colour = (int(13 + 26 * t), int(18 + 22 * t), int(46 + 44 * t))
        box(0, y, N, 1, colour)
    seed = 1234567
    for _ in range(240):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % N
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % N
        r = 1 + (seed >> 9) % 3
        disc(x, y, r, r, (255, 244, 205) if seed % 5 else (170, 220, 255))
    disc(120, 130, 34, 34, (238, 232, 205))          # little moon
    disc(108, 118, 8, 8, (205, 198, 172))
    disc(140, 148, 6, 6, (205, 198, 172))


def window_and_earth():
    disc(768, 292, 272, 272, (122, 140, 165))        # hull frame
    disc(768, 292, 250, 250, (172, 190, 208))
    disc(768, 292, 232, 232, (10, 16, 44))           # space inside
    for x, y, r in [(610, 150, 3), (660, 105, 2), (905, 140, 3),
                    (940, 250, 2), (600, 300, 2), (880, 95, 2)]:
        disc(x, y, r, r, CREAM)
    disc(792, 392, 178, 178, (64, 150, 235))         # Earth
    disc(792, 392, 178, 178, (64, 150, 235))
    for cx, cy, rx, ry in [(716, 320, 72, 42), (838, 300, 58, 34),
                            (760, 452, 84, 46), (884, 430, 52, 62),
                            (690, 420, 34, 52)]:
        disc(cx, cy, rx, ry, (72, 190, 120))         # continents
    for cx, cy, rx, ry in [(700, 368, 86, 20), (850, 372, 78, 18),
                            (770, 500, 96, 20), (820, 262, 64, 16)]:
        disc(cx, cy, rx, ry, (245, 250, 255))        # cloud bands
    curve([(640, 330), (672, 238), (760, 196)],
          6, (170, 226, 255))                        # atmosphere glint
    for i in range(12):                              # rivets
        a = i * math.pi / 6
        disc(768 + 260 * math.cos(a), 292 + 260 * math.sin(a), 7, 7, (84, 100, 124))


def corgi():
    # backpack + hose, behind everything
    box(196, 468, 150, 272, (96, 118, 150))
    box(196, 468, 150, 44, (70, 90, 120))
    disc(271, 560, 34, 34, TEAL)
    disc(271, 560, 20, 20, (190, 245, 245))
    box(228, 640, 86, 18, RED)
    curve([(330, 520), (392, 566), (420, 640)], 13, (120, 140, 168))
    curve([(330, 520), (392, 566), (420, 640)], 7, (170, 190, 212))
    # fluffy tail escaping the suit
    disc(252, 806, 52, 44, ORANGE)
    disc(232, 792, 34, 30, CREAM)
    # legs: short, bent, kicking at nothing
    stroke(370, 790, 292, 884, 42, INK)
    stroke(370, 790, 292, 884, 34, SUIT)
    stroke(510, 796, 596, 862, 42, INK)
    stroke(510, 796, 596, 862, 34, SUIT)
    disc(276, 900, 58, 34, INK)                      # boots
    disc(276, 894, 52, 30, (90, 104, 132))
    box(222, 914, 112, 16, RED)
    disc(622, 876, 58, 34, INK)
    disc(622, 870, 52, 30, (90, 104, 132))
    box(568, 890, 112, 16, RED)
    # waving left arm
    stroke(300, 620, 196, 512, 40, INK)
    stroke(300, 620, 196, 512, 32, SUIT)
    disc(188, 498, 40, 40, INK)
    disc(188, 498, 33, 33, ORANGE)                   # paw
    for dx, dy in [(-24, -34), (0, -42), (24, -34)]:
        disc(188 + dx, 498 + dy, 13, 17, ORANGE)
        disc(188 + dx, 498 + dy, 6, 9, PINK)
    disc(188, 506, 16, 13, PINK)
    # body
    disc(442, 648, 198, 212, INK)
    disc(442, 648, 188, 202, SUIT)
    disc(442, 716, 150, 132, SUIT_SH)
    disc(442, 690, 146, 128, (252, 253, 255))
    box(372, 596, 140, 104, (214, 226, 240))         # chest panel
    box(372, 596, 140, 104, (214, 226, 240))
    for (x, y, c) in [(402, 628, RED), (442, 628, TEAL), (482, 628, (250, 190, 60)),
                      (402, 668, (90, 200, 120)), (442, 668, RED)]:
        disc(x, y, 14, 14, c)
    box(466, 656, 34, 26, (52, 70, 100))
    curve([(330, 560), (442, 606), (554, 560)], 10, RED)   # suit trim
    disc(442, 556, 20, 20, (250, 190, 60))           # mission patch
    disc(442, 556, 11, 11, RED)
    # reaching right arm (chopstick paw drawn later, over the cup)
    stroke(574, 636, 664, 584, 40, INK)
    stroke(574, 636, 664, 584, 32, SUIT)


def head():
    # ears first, tall inside the bubble
    polygon([(330, 356), (318, 196), (404, 282)], INK)
    polygon([(338, 344), (332, 222), (392, 290)], ORANGE)
    polygon([(350, 326), (346, 252), (378, 296)], PINK)
    polygon([(532, 356), (546, 196), (460, 282)], INK)
    polygon([(524, 344), (532, 222), (472, 290)], ORANGE)
    polygon([(512, 326), (518, 252), (486, 296)], PINK)
    disc(432, 414, 152, 132, INK)
    disc(432, 414, 143, 124, ORANGE)
    disc(432, 470, 104, 76, CREAM)                   # muzzle + blaze
    polygon([(404, 300), (460, 300), (448, 430), (416, 430)], CREAM)
    disc(336, 452, 34, 26, (250, 178, 130))          # cheeks
    disc(528, 452, 34, 26, (250, 178, 130))
    disc(352, 466, 20, 13, PINK)
    disc(512, 466, 20, 13, PINK)
    # eyes locked on the noodles, brows up in delight
    curve([(338, 348), (368, 332), (398, 346)], 8, ORANGE_D)
    curve([(470, 346), (500, 332), (530, 348)], 8, ORANGE_D)
    disc(372, 392, 25, 30, (255, 255, 255))
    disc(500, 392, 25, 30, (255, 255, 255))
    disc(382, 396, 14, 18, INK)
    disc(510, 396, 14, 18, INK)
    disc(387, 388, 5, 6, (255, 255, 255))
    disc(515, 388, 5, 6, (255, 255, 255))
    disc(432, 452, 26, 19, INK)                      # nose
    disc(424, 445, 8, 6, (120, 128, 160))
    disc(458, 502, 42, 34, INK)                      # open slurp mouth
    disc(458, 502, 34, 27, (110, 36, 48))
    disc(458, 520, 24, 15, (246, 120, 140))          # tongue
    curve([(392, 486), (410, 504), (430, 492)], 6, INK)
    # helmet bubble over the head
    curve([(300, 470), (272, 330), (350, 222), (470, 196), (566, 262), (592, 400)],
          9, (176, 226, 250))
    curve([(322, 300), (368, 240), (440, 222)], 13, (225, 246, 255))
    disc(432, 556, 104, 17, (150, 168, 192))         # neck ring
    disc(432, 550, 104, 15, (206, 220, 236))


def ramen():
    # escaping noodle loops, drawn before the cup so ends tuck in
    for pts, r, c in [
            ([(458, 500), (560, 420), (660, 470), (700, 580), (724, 648)], 10, NOODLE_D),
            ([(458, 500), (560, 420), (660, 470), (700, 580), (724, 648)], 6, NOODLE),
            ([(700, 640), (640, 540), (706, 452), (800, 500), (792, 620)], 9, NOODLE_D),
            ([(700, 640), (640, 540), (706, 452), (800, 500), (792, 620)], 5, NOODLE),
            ([(770, 636), (858, 560), (884, 452), (806, 404)], 8, NOODLE_D),
            ([(770, 636), (858, 560), (884, 452), (806, 404)], 4, NOODLE)]:
        curve(pts, r, c)
    # cup, tilted as it drifts
    polygon([(628, 652), (884, 622), (838, 842), (676, 862)], INK)
    polygon([(640, 654), (872, 626), (828, 830), (686, 848)], (250, 244, 232))
    polygon([(652, 716), (858, 692), (846, 758), (664, 782)], RED)
    disc(756, 744, 24, 19, CREAM)                    # paw print on the cup
    for dx, dy in [(-30, -22), (-10, -32), (12, -32), (32, -20)]:
        disc(756 + dx, 738 + dy, 10, 13, CREAM)
    disc(756, 640, 122, 34, INK)                     # rim + broth
    disc(756, 640, 112, 28, (196, 110, 44))
    disc(756, 638, 96, 22, (232, 150, 66))
    for x, y in [(700, 634), (756, 646), (812, 632), (728, 626), (786, 648)]:
        disc(x, y, 15, 8, NOODLE)
    for x, y in [(716, 646), (800, 644), (756, 628)]:
        disc(x, y, 7, 5, (80, 190, 110))             # spring onion
    # floating toppings that have escaped entirely
    disc(884, 452, 40, 40, INK)                      # halved egg
    disc(884, 452, 34, 34, CREAM)
    disc(884, 452, 17, 17, (250, 176, 52))
    disc(806, 404, 30, 30, INK)                      # narutomaki
    disc(806, 404, 25, 25, (255, 252, 248))
    curve([(792, 404), (806, 390), (820, 404), (806, 418), (796, 408)], 5, PINK)
    for x, y, r in [(612, 380, 13), (920, 560, 11), (656, 300, 9),
                    (946, 700, 14), (590, 700, 9)]:
        disc(x, y, r, r, (255, 190, 110))            # broth droplets
        disc(x - r // 3, y - r // 3, max(2, r // 3), max(2, r // 3), CREAM)
    # chopsticks from the reaching paw into the loops
    stroke(664, 584, 806, 486, 9, (120, 72, 34))
    stroke(672, 606, 822, 522, 9, (146, 90, 42))
    disc(664, 592, 38, 38, INK)                      # gripping paw
    disc(664, 592, 31, 31, ORANGE)
    for dx, dy in [(-20, -24), (4, -30), (26, -18)]:
        disc(664 + dx, 592 + dy, 11, 14, ORANGE)


def draw():
    backdrop()
    window_and_earth()
    corgi()
    head()
    ramen()


if __name__ == "__main__":
    draw()
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    save_png(os.path.join(out, "entry.png"))

