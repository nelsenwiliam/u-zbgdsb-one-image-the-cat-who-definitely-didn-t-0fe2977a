"""One image: an innocent cat beside the sofa it definitely did not touch.

Pure standard library: the scene is rasterised by hand into an RGB buffer
and written out as a 1024x1024 PNG with zlib + struct. No text anywhere.
The joke is the contrast: huge innocent eyes on the left, a sofa on the
right carrying claw tears, bursting stuffing, a cat-shaped dent, orange
fur on every cushion and one cushion toppled onto the floor.
"""

import math
import os
import struct
import zlib
from pathlib import Path

W = H = 1024
buf = bytearray(W * H * 3)


def px(x, y, rgb):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(rgb)


def rect(x0, y0, x1, y1, rgb):
    for y in range(max(0, y0), min(H, y1)):
        row = y * W * 3
        seg = bytes(rgb) * (min(W, x1) - max(0, x0))
        buf[row + max(0, x0) * 3: row + max(0, x0) * 3 + len(seg)] = seg


def ellipse(cx, cy, rx, ry, rgb):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        rect(int(cx - dx), y, int(cx + dx) + 1, y + 1, rgb)


def circle(cx, cy, r, rgb):
    ellipse(cx, cy, r, r, rgb)


def polygon(points, rgb):
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        nodes = []
        for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
            if y0 == y1:
                continue
            if min(y0, y1) <= y < max(y0, y1):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            rect(int(a), y, int(b) + 1, y + 1, rgb)


def line(x0, y0, x1, y1, width, rgb):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for s in range(steps + 1):
        t = s / steps
        circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), width, rgb)


def rrect(x0, y0, x1, y1, r, rgb):
    rect(x0 + r, y0, x1 - r, y1, rgb)
    rect(x0, y0 + r, x1, y1 - r, rgb)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, rgb)


# palette
WALL = (246, 231, 205)
WALL2 = (238, 219, 186)
FLOOR = (176, 124, 84)
FLOOR2 = (158, 108, 70)
RUG = (196, 90, 78)
RUG2 = (172, 72, 62)
SOFA = (38, 122, 128)
SOFA_D = (27, 94, 100)
SOFA_L = (64, 150, 154)
CUSH = (84, 172, 172)
STUFF = (250, 244, 224)
TEAR = (20, 62, 66)
CAT = (240, 150, 62)
CAT_D = (205, 112, 40)
CREAM = (255, 240, 218)
PINK = (244, 160, 160)
INK = (42, 34, 30)
WHITE = (255, 255, 255)


def room():
    rect(0, 0, W, 770, WALL)
    rect(0, 640, W, 770, WALL2)
    rect(0, 770, W, H, FLOOR)
    for i, y in enumerate(range(800, H, 56)):
        rect(0, y, W, y + 5, FLOOR2)
    ellipse(560, 920, 470, 92, RUG)
    ellipse(560, 920, 400, 72, RUG2)
    # crooked picture frame, knocked askew (more evidence)
    polygon([(90, 90), (330, 118), (318, 300), (80, 272)], (120, 82, 52))
    polygon([(112, 116), (306, 140), (298, 276), (104, 250)], (190, 220, 226))
    circle(240, 175, 34, (250, 205, 90))
    polygon([(104, 250), (190, 185), (250, 250)], (110, 168, 110))
    polygon([(210, 252), (270, 200), (298, 276)], (88, 146, 96))


def claw_slashes(cx, cy, scale=1.0, angle=0.5):
    """Three parallel jagged tears, stuffing bursting from the middle."""
    for k in (-1, 0, 1):
        ox = int(k * 36 * scale)
        x0, y0 = cx + ox, cy - int(56 * scale)
        x1, y1 = cx + ox + int(42 * scale * angle), cy + int(62 * scale)
        # torn fabric: a dark jagged gash, wider in the middle
        for s in range(13):
            t = s / 12
            wob = int(6 * scale * math.sin(t * 9 + k))
            r = int((4 + 9 * math.sin(math.pi * t)) * scale)
            circle(int(x0 + (x1 - x0) * t) + wob,
                   int(y0 + (y1 - y0) * t), max(3, r), TEAR)
        line(x0, y0, x1, y1, max(2, int(3 * scale)), STUFF)
    # one burst of stuffing where the claws went deepest
    for dx, dy, r in ((-30, -6, 17), (2, 10, 22), (34, -2, 15),
                      (-8, 34, 13), (24, 30, 12)):
        circle(cx + int(dx * scale), cy + int(dy * scale),
               int(r * scale), STUFF)


def fur_tuft(cx, cy, scale=1.0):
    # thin shed-fur strands, not clouds
    for dx, dy, tilt in ((-18, 2, -6), (-6, -4, 3), (7, 0, -3),
                         (18, 4, 6), (0, 7, 0)):
        line(cx + int((dx - 12) * scale), cy + int((dy + tilt) * scale),
             cx + int((dx + 12) * scale), cy + int((dy - tilt) * scale),
             max(2, int(3 * scale)), CAT)


def sofa():
    # legs + shadow
    ellipse(720, 868, 300, 34, (140, 92, 60))
    rect(478, 790, 506, 862, (90, 58, 36))
    rect(918, 790, 946, 862, (90, 58, 36))
    # back
    rrect(452, 300, 972, 640, 56, SOFA_D)
    rrect(478, 326, 946, 620, 46, SOFA)
    # back cushions
    rrect(512, 352, 700, 590, 40, SOFA_L)
    rrect(716, 352, 912, 590, 40, SOFA_L)
    # seat cushions
    rrect(500, 586, 706, 716, 34, CUSH)
    rrect(712, 586, 924, 716, 34, CUSH)
    # base + arms
    rrect(452, 700, 972, 806, 30, SOFA_D)
    rrect(428, 470, 528, 760, 44, SOFA)
    rrect(896, 470, 992, 760, 44, SOFA)
    ellipse(478, 492, 52, 30, SOFA_L)
    ellipse(944, 492, 48, 30, SOFA_L)
    # cat-shaped dent pressed into the right seat cushion (a shade darker
    # than the cushion, like fabric that remembers who slept there)
    ellipse(818, 652, 86, 40, (58, 140, 144))
    ellipse(762, 624, 32, 28, (58, 140, 144))  # dent head
    polygon([(740, 610), (747, 586), (759, 606)], (58, 140, 144))
    polygon([(766, 604), (780, 582), (784, 608)], (58, 140, 144))
    ellipse(818, 650, 70, 30, (66, 150, 152))
    # claw tears: back cushion, seat, armrest
    claw_slashes(606, 468, 1.15)
    claw_slashes(596, 650, 0.9)
    claw_slashes(944, 600, 0.75)
    # loose threads hanging from the big tear
    line(580, 520, 566, 586, 3, STUFF)
    line(622, 528, 636, 592, 3, STUFF)
    # orange fur absolutely everywhere on the sofa
    for cx, cy, s in ((548, 396, 1.0), (676, 540, 0.9), (800, 420, 1.1),
                      (880, 540, 0.8), (560, 700, 0.9), (860, 706, 1.0),
                      (478, 700, 0.8), (760, 612, 0.7)):
        fur_tuft(cx, cy, s)
    # toppled cushion on the floor, also shredded
    polygon([(560, 852), (760, 812), (812, 902), (612, 946)], CUSH)
    polygon([(584, 856), (744, 824), (784, 894), (624, 926)], SOFA_L)
    claw_slashes(686, 878, 0.7)
    fur_tuft(640, 920, 0.9)
    # trail of stuffing puffs from sofa toward the cat
    for cx, cy, r in ((520, 880, 17), (452, 906, 14), (396, 884, 12),
                      (348, 912, 11), (470, 842, 10)):
        circle(cx, cy, r, STUFF)


def cat():
    cx = 238
    # tail curled around the front, striped, tip flicking
    for t in range(0, 181, 4):
        a = math.radians(200 - t * 1.15)
        x = cx + int(168 * math.cos(a))
        y = 852 + int(58 * math.sin(a))
        circle(x, y, 30, CAT)
    for t in range(10, 181, 36):
        a = math.radians(200 - t * 1.15)
        x = cx + int(168 * math.cos(a))
        y = 852 + int(58 * math.sin(a))
        circle(x, y, 31, CAT_D)
        circle(x, y, 24, CAT)
    # sitting body: haunches + chest
    ellipse(cx - 96, 792, 92, 104, CAT)
    ellipse(cx + 96, 792, 92, 104, CAT)
    ellipse(cx, 724, 128, 172, CAT)
    ellipse(cx, 756, 76, 122, CREAM)
    # body stripes
    for dy in (-70, -30, 12):
        line(cx - 122, 724 + dy, cx - 84, 716 + dy, 9, CAT_D)
        line(cx + 122, 724 + dy, cx + 84, 716 + dy, 9, CAT_D)
    # front legs straight down, paws together, squeaky clean
    rrect(cx - 58, 756, cx - 8, 908, 24, CAT)
    rrect(cx + 8, 756, cx + 58, 908, 24, CAT)
    ellipse(cx - 34, 912, 40, 22, CREAM)
    ellipse(cx + 34, 912, 40, 22, CREAM)
    for dx in (-46, -34, -22, 22, 34, 46):
        line(cx + dx, 900, cx + dx, 916, 3, CAT_D)
    # ears, upright and alert
    polygon([(cx - 118, 392), (cx - 96, 252), (cx - 18, 330)], CAT)
    polygon([(cx + 118, 392), (cx + 96, 252), (cx + 18, 330)], CAT)
    polygon([(cx - 98, 366), (cx - 88, 288), (cx - 40, 336)], PINK)
    polygon([(cx + 98, 366), (cx + 88, 288), (cx + 40, 336)], PINK)
    # head
    ellipse(cx, 446, 148, 132, CAT)
    ellipse(cx, 512, 92, 66, CREAM)            # muzzle
    # forehead stripes, kept short so the brows read separately
    for dx in (-44, 0, 44):
        line(cx + dx, 326, cx + dx, 354, 9, CAT_D)
    line(cx - 140, 430, cx - 104, 438, 9, CAT_D)
    line(cx + 140, 430, cx + 104, 438, 9, CAT_D)
    # raised innocent eyebrows, arched high
    line(cx - 92, 400, cx - 58, 382, 7, CAT_D)
    line(cx - 58, 382, cx - 26, 390, 7, CAT_D)
    line(cx + 92, 400, cx + 58, 382, 7, CAT_D)
    line(cx + 58, 382, cx + 26, 390, 7, CAT_D)
    # huge innocent eyes, pupils up and to the side, away from the sofa
    for ex in (cx - 58, cx + 58):
        ellipse(ex, 448, 40, 48, WHITE)
        circle(ex - 12, 428, 21, INK)
        circle(ex - 19, 419, 8, WHITE)
        circle(ex - 4, 440, 4, WHITE)
    # tiny nose and small 'who, me?' mouth
    polygon([(cx - 15, 500), (cx + 15, 500), (cx, 518)], PINK)
    line(cx, 518, cx, 528, 4, INK)
    line(cx, 528, cx - 20, 540, 5, INK)
    line(cx, 528, cx + 20, 540, 5, INK)
    circle(cx, 556, 9, INK)
    circle(cx, 556, 5, (150, 80, 80))
    # whiskers, all present and accounted for
    for dy, tilt in ((-14, -16), (2, 0), (18, 16)):
        line(cx - 62, 512 + dy, cx - 168, 512 + dy + tilt, 4, WHITE)
        line(cx + 62, 512 + dy, cx + 168, 512 + dy + tilt, 4, WHITE)
    # one incriminating puff of stuffing stuck on top of the head
    circle(cx + 52, 318, 17, STUFF)
    circle(cx + 72, 330, 12, STUFF)
    circle(cx + 34, 330, 11, STUFF)


def png_bytes():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    room()
    sofa()
    cat()
    dest = Path(os.environ.get("ENTRY_OUTPUT", "/output/entry.png"))
    data = png_bytes()
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    except OSError:
        Path("entry.png").write_bytes(data)
    print(f"wrote {len(data)} bytes, {W}x{H}")


if __name__ == "__main__":
    main()
