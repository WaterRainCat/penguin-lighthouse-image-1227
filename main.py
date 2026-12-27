#!/usr/bin/env python3
"""The Penguin on the Night Shift at the Tiny Lighthouse.

Pure-standard-library procedural drawing: one warm, funny picture of a
sleepy penguin (nightcap on, cocoa in flipper) keeping a tiny lighthouse
lamp lit for a yawning little boat. Writes a 1024x1024 PNG.
"""
import math
import os
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)


def blend(x, y, color, a=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 1.0:
            px[i], px[i + 1], px[i + 2] = color
        elif a > 0:
            px[i] = int(px[i] * (1 - a) + color[0] * a)
            px[i + 1] = int(px[i + 1] * (1 - a) + color[1] * a)
            px[i + 2] = int(px[i + 2] * (1 - a) + color[2] * a)


def lerp(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def ellipse(cx, cy, rx, ry, color, a=1.0):
    for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
        dy = (y - cy) / ry
        if abs(dy) > 1:
            continue
        half = rx * math.sqrt(max(0.0, 1 - dy * dy))
        for x in range(max(0, int(cx - half)), min(W, int(cx + half) + 1)):
            blend(x, y, color, a)


def circle(cx, cy, r, color, a=1.0):
    ellipse(cx, cy, r, r, color, a)


def polygon(points, color, a=1.0):
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(max(0, int(nodes[i])), min(W, int(nodes[i + 1]) + 1)):
                blend(x, y, color, a)


def rect(x0, y0, x1, y1, color, a=1.0):
    polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], color, a)


def capsule(x1, y1, x2, y2, r, color, a=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1)))
    for s in range(steps + 1):
        t = s / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color, a)


def ring(cx, cy, r, width, color, a=1.0, start=0.0, end=2 * math.pi):
    steps = max(24, int(r * 3))
    prev = None
    for s in range(steps + 1):
        t = start + (end - start) * s / steps
        p = (cx + r * math.cos(t), cy + r * math.sin(t))
        if prev:
            capsule(prev[0], prev[1], p[0], p[1], width / 2, color, a)
        prev = p


# ---------- palette ----------
NAVY_TOP = (16, 24, 64)
NAVY_LOW = (38, 62, 116)
SEA_TOP = (18, 84, 112)
SEA_LOW = (10, 48, 80)
CREAM = (255, 243, 214)
WARM = (255, 196, 84)
WARM_LIGHT = (255, 226, 140)
RED = (214, 64, 64)
RED_DARK = (168, 42, 52)
INK = (24, 28, 48)
PENGUIN = (34, 42, 68)
PENGUIN_DARK = (22, 28, 50)
BELLY = (255, 248, 232)
ORANGE = (245, 146, 52)
TEAL = (64, 178, 178)
ROCK = (74, 84, 112)
ROCK_DARK = (52, 62, 88)


def background():
    horizon = 742
    for y in range(H):
        if y < horizon:
            c = lerp(NAVY_TOP, NAVY_LOW, y / horizon)
        else:
            c = lerp(SEA_TOP, SEA_LOW, (y - horizon) / (H - horizon))
        row = bytes(c) * W
        px[y * W * 3:(y + 1) * W * 3] = row
    # deterministic stars
    seed = 20261227
    for _ in range(150):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % W
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 640
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        r = 1.6 + (seed % 3)
        circle(x, y, r, (255, 246, 200), 0.55 + (seed % 40) / 100)
    # crescent moon, top right, wearing its own sleepy face; the cut-out
    # uses the sky gradient colour at that height so no dark disc shows
    circle(882, 128, 64, (255, 232, 160))
    circle(914, 106, 56, lerp(NAVY_TOP, NAVY_LOW, 106 / horizon))
    ring(846, 126, 13, 6, (146, 104, 52), 1.0,
         math.radians(15), math.radians(165))
    ellipse(840, 152, 12, 8, (248, 170, 140), 0.7)
    # a few stars inside the cut-out so it does not read as a blank disc
    for x, y in [(936, 82), (954, 122), (922, 146)]:
        circle(x, y, 2.4, (255, 246, 200), 0.8)
    # sea sparkle dashes
    seed = 987654
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 980 + 10
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = 762 + seed % 235
        ln = 14 + seed % 34
        capsule(x, y, x + ln, y, 2.4, (150, 214, 226), 0.35)


def beam_and_glow():
    # Warm beam from the lamp room down to the boat, drawn in thin slices
    # whose alpha fades with distance so it reads as light, not a plank.
    def beam(x_end, top0, top1, bot0, bot1, color, a0):
        # one column at a time: alpha fades smoothly, no slice seams
        for x in range(340, x_end):
            t = (x - 340) / (x_end - 340)
            a = a0 * (1 - t) ** 1.4
            y_top = int(top0 + (top1 - top0) * t)
            y_bot = int(bot0 + (bot1 - bot0) * t)
            for y in range(y_top, y_bot):
                blend(x, y, color, a)
    beam(895, 326, 562, 398, 762, (255, 196, 84), 0.52)
    beam(850, 342, 612, 384, 728, (255, 232, 160), 0.46)
    for r, a in [(92, 0.16), (64, 0.20)]:
        circle(318, 360, r, (255, 196, 84), a)


def rock_island():
    polygon([(40, 1024), (70, 800), (150, 742), (300, 716), (470, 742),
             (540, 812), (560, 1024)], ROCK)
    polygon([(40, 1024), (70, 800), (150, 742), (240, 728), (210, 1024)], ROCK_DARK, 0.55)
    ellipse(300, 742, 235, 34, (86, 100, 128))
    # warm pool of lamplight on the rock top, shadow where the penguin stands
    ellipse(372, 748, 196, 28, WARM, 0.16)
    ellipse(526, 794, 104, 17, INK, 0.35)
    # snow patches and little stones so the slab is not one flat grey shape
    for x, y, rx in [(168, 738, 46), (244, 728, 32), (452, 738, 36)]:
        ellipse(x, y, rx, 9, (226, 238, 252), 0.55)
    for x, y, r in [(120, 852, 20), (176, 930, 26), (452, 884, 18), (492, 962, 24)]:
        ellipse(x, y, r, r * 0.62, (84, 96, 122), 0.8)
        ellipse(x - r * 0.3, y - r * 0.25, r * 0.45, r * 0.28, (104, 116, 142), 0.5)
    # cracks down the cliff face
    for x1, y1, x2, y2 in [(300, 800, 282, 902), (282, 902, 306, 986),
                           (428, 812, 448, 918), (150, 820, 132, 924)]:
        capsule(x1, y1, x2, y2, 3.5, ROCK_DARK, 0.65)
    # tiny orange footprints from the lighthouse door to the penguin's post
    for i, (x, y) in enumerate([(352, 756), (392, 766), (430, 758), (466, 768)]):
        ellipse(x, y, 13, 6, ORANGE, 0.55)
    # foam where rock meets sea
    for x, y, rx in [(70, 866, 58), (548, 856, 62)]:
        ellipse(x, y, rx, 11, (190, 232, 238), 0.5)


def lighthouse():
    cx = 318
    # tapered striped tower: draw stacked bands clipped by taper widths
    bands = [(CREAM, 470, 548), (RED, 548, 612), (CREAM, 612, 676), (RED, 676, 744)]
    for color, y0, y1 in bands:
        def half(y):
            return 74 - (y - 470) * 0.055  # wider at bottom via sign below
        # width grows downward: half-width at y
        def hw(y):
            return 58 + (y - 470) * 0.075
        polygon([(cx - hw(y0), y0), (cx + hw(y0), y0),
                 (cx + hw(y1), y1), (cx - hw(y1), y1)], color)
    # shading on right side of tower
    polygon([(cx + 26, 470), (cx + 58, 470), (cx + 80, 744), (cx + 40, 744)], INK, 0.14)
    # tiny door + round window glowing
    polygon([(cx - 26, 744), (cx - 26, 676), (cx, 656), (cx + 26, 676), (cx + 26, 744)], (96, 58, 44))
    circle(cx + 30, 586, 17, WARM_LIGHT)
    ring(cx + 30, 586, 17, 6, INK)
    # gallery + lamp room
    rect(cx - 86, 438, cx + 86, 470, INK)
    for x in range(cx - 78, cx + 80, 26):
        rect(x, 414, x + 7, 440, INK)
    rect(cx - 86, 406, cx + 86, 416, INK)
    # glass lamp room
    rect(cx - 58, 316, cx + 58, 406, WARM_LIGHT)
    rect(cx - 58, 316, cx + 58, 406, WARM, 0.35)
    circle(cx, 360, 40, (255, 246, 190))
    circle(cx, 360, 24, (255, 214, 96))
    for x in (cx - 58, cx - 20, cx + 16, cx + 52):
        rect(x, 316, x + 7, 406, INK)
    rect(cx - 62, 310, cx + 62, 320, INK)
    rect(cx - 62, 398, cx + 62, 408, INK)
    # roof: cosy cone + ball
    polygon([(cx - 82, 312), (cx + 82, 312), (cx, 224)], RED_DARK)
    polygon([(cx, 224), (cx + 82, 312), (cx + 30, 312)], INK, 0.18)
    capsule(cx, 224, cx, 198, 5, INK)
    circle(cx, 190, 13, WARM)


def penguin():
    # Standing right of the tower, big enough to read at thumbnail size.
    # feet
    ellipse(478, 786, 44, 16, ORANGE)
    ellipse(574, 786, 44, 16, ORANGE)
    # body
    ellipse(526, 612, 118, 178, PENGUIN)
    ellipse(526, 640, 82, 138, BELLY)
    # (scarf tail is drawn at the front, below)
    # left flipper raised to the lamp-room rail (on duty!), drawn a shade
    # lighter than the gallery so the two dark shapes do not fuse
    capsule(448, 556, 406, 466, 22, (46, 56, 86))
    circle(404, 462, 22, (46, 56, 86))
    # right flipper holding cocoa mug out front
    capsule(606, 568, 646, 624, 24, PENGUIN_DARK)
    # face: sleepy closed eyes, determined little beak
    ellipse(526, 462, 74, 62, BELLY)
    ring(494, 462, 16, 7, INK, 1.0, math.radians(15), math.radians(165))
    ring(558, 462, 16, 7, INK, 1.0, math.radians(15), math.radians(165))
    # rosy cheeks
    ellipse(462, 486, 17, 11, (248, 150, 140), 0.75)
    ellipse(590, 486, 17, 11, (248, 150, 140), 0.75)
    # beak, slightly open in a brave yawn
    polygon([(502, 478), (550, 478), (526, 508)], ORANGE)
    ellipse(526, 494, 13, 9, (146, 62, 52))
    # nightcap: round dome with a tapering tail flopping to one side,
    # pompom attached at the tip
    capsule(588, 366, 640, 404, 33, (92, 96, 196))
    capsule(640, 404, 668, 452, 27, (92, 96, 196))
    capsule(668, 452, 680, 482, 21, (92, 96, 196))
    ellipse(526, 392, 88, 56, (92, 96, 196))
    ellipse(526, 426, 88, 20, (122, 128, 224))
    circle(684, 496, 26, CREAM)
    circle(676, 488, 10, (255, 252, 240))
    for x, y in [(500, 380), (550, 364), (584, 396), (640, 420)]:
        circle(x, y, 7, WARM_LIGHT)
    # scarf wrap below the beak, with a striped, fringed tail down the belly
    polygon([(456, 556), (498, 556), (494, 672), (452, 672)], TEAL)
    for yy in (592, 626):
        capsule(455, yy, 496, yy, 7, (92, 198, 198))
    for fx in (458, 470, 482, 492):
        capsule(fx, 672, fx - 2, 692, 3.5, TEAL)
    ellipse(526, 546, 78, 16, TEAL)
    ellipse(526, 540, 78, 11, (92, 198, 198))
    # cocoa mug held in front, clear of the boat
    ring(664, 652, 20, 11, RED, 1.0, math.radians(-80), math.radians(80))
    rect(592, 618, 660, 684, RED)
    ellipse(626, 684, 34, 12, RED)
    ellipse(626, 620, 34, 10, (122, 72, 44))
    ellipse(626, 618, 24, 7, (160, 102, 62))
    circle(626, 652, 11, CREAM)
    for dx in (-15, 13):
        capsule(626 + dx, 600, 622 + dx, 580, 4, (255, 255, 255), 0.5)
        capsule(622 + dx, 580, 630 + dx, 562, 4, (255, 255, 255), 0.4)


def sleepy_boat():
    # hull
    polygon([(650, 806), (952, 806), (896, 892), (706, 892)], (146, 84, 52))
    polygon([(650, 806), (952, 806), (934, 838), (668, 838)], (178, 108, 66))
    rect(642, 786, 960, 810, (104, 60, 40))
    # cabin with a sleepy face
    rect(742, 690, 862, 790, CREAM)
    polygon([(730, 692), (874, 692), (802, 640)], RED)
    circle(802, 724, 26, WARM_LIGHT)
    ring(802, 724, 26, 7, INK)
    # closed eyes on hull + yawning mouth: the boat itself is sleepy
    ring(736, 852, 16, 7, INK, 1.0, math.radians(15), math.radians(165))
    ring(812, 852, 16, 7, INK, 1.0, math.radians(15), math.radians(165))
    ellipse(774, 876, 15, 11, (90, 44, 36))
    ellipse(774, 876, 9, 6, (196, 96, 92))
    # droopy sail sagging like a blanket on a short mast
    capsule(690, 790, 690, 612, 8, (104, 60, 40))
    polygon([(696, 620), (728, 678), (788, 744), (756, 768), (696, 768)],
            (255, 238, 204))
    polygon([(696, 700), (740, 724), (772, 758), (696, 768)], TEAL, 0.3)
    # little stern lantern answering the lighthouse, so the boat is guided
    capsule(928, 790, 928, 728, 6, (104, 60, 40))
    rect(912, 688, 944, 724, WARM_LIGHT)
    rect(912, 688, 944, 696, INK)
    rect(912, 716, 944, 724, INK)
    polygon([(906, 690), (950, 690), (928, 668)], RED_DARK)
    # Z letters, growing as they float up
    def zed(cx, cy, s, a):
        capsule(cx - s, cy - s, cx + s, cy - s, max(3, s * 0.22), (210, 226, 255), a)
        capsule(cx + s, cy - s, cx - s, cy + s, max(3, s * 0.22), (210, 226, 255), a)
        capsule(cx - s, cy + s, cx + s, cy + s, max(3, s * 0.22), (210, 226, 255), a)
    zed(876, 646, 15, 0.9)
    zed(914, 592, 21, 0.95)
    zed(950, 528, 27, 1.0)
    # wake foam
    for x, rx in [(700, 74), (850, 96)]:
        ellipse(x, 908, rx, 13, (190, 232, 238), 0.55)


def foreground():
    # short warm glints on the sea only, under the boat
    for i, (x, y, ln) in enumerate([(640, 934, 90), (760, 958, 120),
                                     (620, 982, 80), (800, 1002, 110)]):
        capsule(x, y, x + ln, y, 4, WARM, 0.35)


def write_png(path):
    raw = b"".join(b"\x00" + bytes(px[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def main():
    background()
    beam_and_glow()
    rock_island()
    lighthouse()
    penguin()
    sleepy_boat()
    foreground()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
