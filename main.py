#!/usr/bin/env python3
"""Wordless gag: the reindeer clocked out early, Santa did not.

Pure-stdlib renderer (math/os/struct/zlib). Draws at 2x and box-downsamples
to a 1024x1024 PNG. Output: $OUTPUT or /output/entry.png.
"""
import math
import os
import struct
import zlib

S = 2                 # supersampling factor
W = H = 1024          # final size
CW, CH = W * S, H * S


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self):
        self.px = bytearray(CW * CH * 3)

    def span(self, x0, x1, y, color, alpha=255):
        """Fill one horizontal run, coordinates in final-image units."""
        yy = int(round(y * S))
        if yy < 0 or yy >= CH:
            return
        xa = max(0, int(round(x0 * S)))
        xb = min(CW - 1, int(round(x1 * S)))
        if xb < xa:
            return
        base = yy * CW * 3
        if alpha >= 255:
            self.px[base + xa * 3: base + (xb + 1) * 3] = bytes(color) * (xb - xa + 1)
        else:
            inv = 255 - alpha
            for x in range(xa, xb + 1):
                i = base + x * 3
                self.px[i] = (color[0] * alpha + self.px[i] * inv) // 255
                self.px[i + 1] = (color[1] * alpha + self.px[i + 1] * inv) // 255
                self.px[i + 2] = (color[2] * alpha + self.px[i + 2] * inv) // 255

    def rect(self, x, y, w, h, color, alpha=255):
        for row in range(int(h * S)):
            self.span(x, x + w, y + row / S, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        steps = max(1, int(ry * S))
        for k in range(-steps, steps + 1):
            dy = k / S
            f = 1.0 - (dy / ry) ** 2
            if f < 0:
                continue
            dx = rx * math.sqrt(f)
            self.span(cx - dx, cx + dx, cy + dy, color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, pts, color, alpha=255):
        ys = [p[1] for p in pts]
        y = math.floor(min(ys))
        while y <= math.ceil(max(ys)):
            hits = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    hits.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            hits.sort()
            for i in range(0, len(hits) - 1, 2):
                self.span(hits[i], hits[i + 1], y, color, alpha)
            y += 1 / S

    def thick_line(self, p1, p2, width, color, alpha=255):
        dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        n = max(2, int(dist / 2))
        for i in range(n + 1):
            t = i / n
            self.circle(p1[0] + (p2[0] - p1[0]) * t,
                        p1[1] + (p2[1] - p1[1]) * t, width / 2, color, alpha)

    def polyline(self, pts, width, color, alpha=255):
        for a, b in zip(pts, pts[1:]):
            self.thick_line(a, b, width, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color, alpha=255):
        n = max(8, int(abs(a1 - a0) * r / 3))
        pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / n),
                cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
        self.polyline(pts, width, color, alpha)
        return pts


# palette
NAVY_TOP = (13, 24, 66)
NAVY_LOW = (31, 52, 110)
SNOW = (226, 238, 252)
SNOW_SHADE = (198, 219, 245)
PINE = (17, 84, 62)
PINE_DARK = (11, 62, 47)
TRUNK = (92, 58, 34)
BROWN = (146, 90, 52)
BROWN_DARK = (104, 60, 32)
TAN = (222, 178, 128)
ANTLER = (110, 72, 40)
RED = (196, 30, 42)
RED_DARK = (150, 20, 34)
GOLD = (244, 183, 49)
CREAM = (252, 240, 200)
SKIN = (248, 196, 160)
WHITE = (250, 250, 248)
BLACK = (32, 26, 30)
GREEN_SACK = (24, 116, 66)


def sky(c):
    for row in range(H):
        c.rect(0, row, W, 1, mix(NAVY_TOP, NAVY_LOW, row / H))
    # deterministic stars
    seed = 20261220
    for _ in range(260):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        x = seed % W
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        y = seed % 700
        r = 1.2 + (seed % 3) * 0.8
        c.circle(x, y, r, CREAM, 200)
    # moon with radial glow: many faint rings so the falloff stays smooth
    for i in range(26, 0, -1):
        r = 82 + i * 6
        c.circle(862, 178, r, (250, 232, 170), 5)
    c.circle(862, 178, 82, (253, 238, 186))
    c.circle(832, 152, 15, (238, 218, 160))
    c.circle(892, 208, 11, (238, 218, 160))
    c.circle(878, 138, 8, (242, 226, 172))


def pine(c, x, base, h, color):
    c.rect(x - 7, base - 26, 14, 30, TRUNK)
    for i, frac in enumerate([1.0, 0.78, 0.55]):
        w = h * 0.34 * frac
        top = base - h + i * h * 0.26
        bot = top + h * 0.52
        c.polygon([(x - w, bot), (x + w, bot), (x, top)], color)


def ground(c):
    c.ellipse(430, 1180, 880, 470, SNOW_SHADE)
    c.ellipse(700, 1210, 820, 470, SNOW)


def gift(c, x, y, w, h, body, ribbon):
    c.rect(x, y, w, h, body)
    c.rect(x + w / 2 - 6, y, 12, h, ribbon)
    c.rect(x, y + h / 2 - 6, w, 12, ribbon)


def sleigh(c):
    # runners and legs first
    c.polyline([(655, 792), (940, 792)], 11, GOLD)
    c.arc(940, 766, 27, math.pi / 2, -math.pi / 2, 11, GOLD)
    c.thick_line((712, 700), (690, 790), 10, GOLD)
    c.thick_line((880, 700), (898, 790), 10, GOLD)
    # body
    c.polygon([(668, 648), (938, 648), (912, 706), (694, 706)], RED_DARK)
    c.rect(662, 636, 282, 16, GOLD)
    # bulging gift sack
    c.circle(818, 562, 108, GREEN_SACK)
    c.polygon([(778, 478), (858, 478), (836, 430), (800, 430)], (18, 94, 54))
    gift(c, 724, 540, 58, 58, (206, 44, 54), CREAM)
    gift(c, 796, 492, 58, 58, GOLD, CREAM)
    gift(c, 842, 556, 58, 58, (66, 118, 208), CREAM)
    gift(c, 778, 588, 58, 58, (240, 130, 170), CREAM)


def santa(c):
    cx = 622
    # tapping boot + planted boot
    c.rect(cx - 52, 700, 34, 84, (52, 40, 44))
    c.ellipse(cx - 34, 792, 34, 15, BLACK)
    c.thick_line((cx + 26, 706), (cx + 52, 776), 34, (52, 40, 44))
    c.ellipse(cx + 62, 786, 36, 15, BLACK)
    for r in (22, 38):  # impatient toe-tap ripples
        c.arc(cx + 96, 786, r, -1.1, 1.1, 5, (120, 150, 200))
    # coat
    c.ellipse(cx, 618, 82, 112, RED)
    c.rect(cx - 11, 522, 22, 196, WHITE)
    c.rect(cx - 82, 700, 164, 18, WHITE)
    # beard and face
    c.ellipse(cx, 506, 60, 66, WHITE)
    c.ellipse(cx, 452, 44, 36, SKIN)
    c.ellipse(cx, 488, 40, 20, WHITE)          # moustache mass
    c.circle(cx, 468, 10, (238, 168, 132))     # nose
    c.arc(cx, 512, 16, math.pi * 1.15, math.pi * 1.85, 6, (140, 60, 54))  # grumpy mouth
    # hat
    c.polygon([(cx - 52, 428), (cx + 52, 428), (cx + 8, 336)], RED)
    c.ellipse(cx, 428, 58, 16, WHITE)
    c.circle(cx + 10, 330, 21, WHITE)
    # eyes and angry brows on top of the brim line so they stay visible
    c.circle(cx - 17, 456, 5, BLACK)
    c.circle(cx + 17, 456, 5, BLACK)
    c.thick_line((cx - 36, 436), (cx - 8, 450), 9, BLACK)
    c.thick_line((cx + 36, 436), (cx + 8, 450), 9, BLACK)
    # crossed arms, drawn over the coat
    c.thick_line((cx - 66, 566), (cx + 58, 646), 40, RED_DARK)
    c.thick_line((cx + 66, 566), (cx - 58, 646), 40, RED_DARK)
    c.thick_line((cx - 66, 566), (cx + 58, 646), 30, RED)
    c.thick_line((cx + 66, 566), (cx - 58, 646), 30, RED)
    c.circle(cx + 62, 650, 17, SKIN)
    c.circle(cx - 62, 650, 17, SKIN)


def bell(c, x, y, r=13):
    c.circle(x, y, r, GOLD)
    c.circle(x - r * 0.3, y - r * 0.3, r * 0.32, (255, 226, 150))
    c.circle(x, y + r * 0.35, r * 0.22, (150, 100, 20))


def reindeer(c):
    # gift used as a pillow
    gift(c, 36, 748, 212, 96, (66, 118, 208), GOLD)
    c.ellipse(118, 740, 30, 15, GOLD)
    c.ellipse(168, 740, 30, 15, GOLD)
    # antlers behind the head
    for bx, lean in [(238, -26), (292, 18)]:
        c.polyline([(bx, 596), (bx + lean, 470), (bx + lean - 6, 408)], 13, ANTLER)
        c.thick_line((bx + lean * 0.6, 512), (bx + lean - 52, 452), 10, ANTLER)
        c.thick_line((bx + lean * 0.85, 462), (bx + lean + 44, 414), 10, ANTLER)
    # body lying on its side
    c.ellipse(428, 716, 252, 120, BROWN)
    c.ellipse(662, 688, 30, 24, TAN)                       # tail
    c.ellipse(438, 752, 190, 80, TAN)                      # belly
    c.ellipse(356, 830, 118, 27, BROWN_DARK)               # folded legs
    c.ellipse(548, 830, 104, 27, BROWN_DARK)
    c.ellipse(258, 826, 34, 20, (70, 42, 26))               # hooves
    c.ellipse(636, 826, 34, 20, (70, 42, 26))
    # head resting on the gift
    c.ellipse(214, 672, 118, 96, BROWN)
    c.ellipse(272, 606, 34, 22, TAN)                       # ear
    c.ellipse(128, 706, 62, 44, TAN)                       # muzzle
    c.circle(76, 694, 24, RED)                             # nose
    c.circle(68, 686, 8, (255, 170, 170))
    # closed eyes: two downward-curving lids
    c.arc(196, 646, 30, math.pi * 0.15, math.pi * 0.85, 8, (58, 36, 24))
    c.arc(262, 640, 22, math.pi * 0.15, math.pi * 0.85, 7, (58, 36, 24))
    c.arc(122, 730, 20, math.pi * 0.1, math.pi * 0.7, 6, (120, 72, 44))  # content smile
    # harness strap still on the shoulder, bells along it
    pts = c.arc(428, 716, 148, -math.pi * 0.52, math.pi * 0.52, 30, RED)
    for i in range(1, 7):
        x, y = pts[int(i * (len(pts) - 1) / 7)]
        bell(c, x, y)
    # second strap slipped off, snaking loose on the snow, clear of the first
    loose = [(612, 838), (566, 892), (478, 908), (430, 888)]
    c.polyline(loose, 24, RED)
    for x, y in [(588, 872), (516, 902), (462, 902)]:
        bell(c, x, y, 12)
    # open buckle, strap end stopping short of it
    bx, by = 356, 872
    c.polyline([(bx, by), (bx + 58, by), (bx + 58, by + 46), (bx, by + 46), (bx, by)], 9, GOLD)
    c.thick_line((bx + 6, by + 23), (bx + 40, by + 23), 7, GOLD)  # loose prong


def bubbles(c):
    for x, y, r in [(118, 548, 19), (152, 482, 29), (126, 400, 41), (168, 306, 57)]:
        c.circle(x, y, r, (205, 228, 252), 205)
        c.circle(x - r * 0.35, y - r * 0.35, r * 0.22, WHITE, 230)
    # tiny crescent moon dreaming inside the biggest bubble; the cut-out
    # circle matches the bubble-over-sky blend so only the crescent shows
    c.circle(162, 308, 25, GOLD)
    c.circle(178, 298, 21, (166, 190, 220))


def snowfall(c):
    seed = 987654
    for _ in range(220):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        x = seed % W
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        y = seed % H
        c.circle(x, y, 2.2, WHITE, 170)


def render():
    c = Canvas()
    sky(c)
    pine(c, 62, 716, 330, PINE)
    pine(c, 150, 700, 240, PINE_DARK)
    pine(c, 936, 706, 310, PINE)
    pine(c, 1002, 716, 250, PINE_DARK)
    ground(c)
    sleigh(c)
    santa(c)
    reindeer(c)
    bubbles(c)
    snowfall(c)
    return c


def downsample(c):
    """Box-average the 2x canvas down to 1024x1024 RGB rows."""
    rows = []
    for y in range(H):
        row = bytearray(W * 3)
        top = (2 * y) * CW * 3
        bot = (2 * y + 1) * CW * 3
        for x in range(W):
            i = x * 6
            o = x * 3
            for ch in range(3):
                row[o + ch] = (c.px[top + i + ch] + c.px[top + i + 3 + ch]
                               + c.px[bot + i + ch] + c.px[bot + i + 3 + ch] + 2) // 4
        rows.append(bytes(row))
    return rows


def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path, rows):
    raw = b"".join(b"\x00" + r for r in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    out = os.environ.get("OUTPUT") or "/output/entry.png"
    size = write_png(out, downsample(render()))
    print(f"wrote {out} ({size} bytes)")


if __name__ == "__main__":
    main()
