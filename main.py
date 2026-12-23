#!/usr/bin/env python3
"""Corgi Astronaut Slurping Ramen in Zero Gravity.
Stdlib-only deterministic renderer: writes /output/entry.png (1024x1024).
One connected gag: the noodle strand floats in an S-curve from the cup to
the corgi's mouth, a second strand has looped around its ear inside the
bubble helmet, and soup droplets orbit like tiny planets over Earth.
"""
import math, os, struct, zlib

SS = 2
W = H = 1024
CW = W * SS
px = bytearray(CW * CW * 3)
CLIP = None  # (cx, cy, r) circular clip in canvas coords


def C(hexs):
    return bytes((int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16)))


INK = C("#14263f"); WHITE = C("#ffffff"); CREAM = C("#fff3d6")
ORANGE = C("#f59a3c"); ORANGED = C("#d97706"); BROWN = C("#8a4b12")
PINK = C("#ff8fab"); PINKD = C("#ff5d8f"); RED = C("#e63946")
TEAL = C("#0e7c86"); CYAN = C("#7fe7dc"); YELLOW = C("#ffd23f")
NOODLE = C("#ffcf6e"); NOODLED = C("#e8a93d"); SOUP = C("#c96a1e")
SUIT = C("#f4f7fb"); SUITSH = C("#cfdce9"); GREY = C("#8fa6ba")
EARTH = C("#2f7fd0"); EARTHD = C("#1d5fa8"); LAND = C("#4caf6d")
SPACE = C("#071426")


def _row(y, x0, x1, col, alpha=255):
    if y < 0 or y >= CW:
        return
    if CLIP:
        cx, cy, r = CLIP
        fy = y / SS - cy
        if abs(fy) > r:
            return
        dx = r * math.sqrt(1 - (fy / r) ** 2)
        x0 = max(x0, int((cx - dx) * SS)); x1 = min(x1, int((cx + dx) * SS))
    x0 = max(0, x0); x1 = min(CW - 1, x1)
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        px[i:i + n * 3] = col * n
    else:
        a = alpha / 255.0
        for k in range(n):
            j = i + k * 3
            px[j] = int(px[j] * (1 - a) + col[0] * a)
            px[j + 1] = int(px[j + 1] * (1 - a) + col[1] * a)
            px[j + 2] = int(px[j + 2] * (1 - a) + col[2] * a)


def rect(x, y, w, h, col, alpha=255):
    for yy in range(int(y * SS), int((y + h) * SS)):
        _row(yy, int(x * SS), int((x + w) * SS) - 1, col, alpha)


def rrect(x, y, w, h, r, col, alpha=255):
    for yy in range(int(y * SS), int((y + h) * SS)):
        fy = yy / SS; dy = 0
        if fy < y + r:
            dy = (y + r) - fy
        elif fy > y + h - r:
            dy = fy - (y + h - r)
        dx = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0
        _row(yy, int((x + dx) * SS), int((x + w - dx) * SS) - 1, col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=255):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        fy = (yy / SS - cy) / ry
        if abs(fy) > 1:
            continue
        dx = rx * math.sqrt(1 - fy * fy)
        _row(yy, int((cx - dx) * SS), int((cx + dx) * SS), col, alpha)


def poly(pts, col, alpha=255):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        fy = yy / SS; xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= fy < y2) or (y2 <= fy < y1):
                xs.append(x1 + (fy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _row(yy, int(xs[i] * SS), int(xs[i + 1] * SS), col, alpha)


def line(x1, y1, x2, y2, w, col, alpha=255):
    n = max(2, int(math.hypot(x2 - x1, y2 - y1) / 3))
    for i in range(n + 1):
        t = i / n
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, w / 2, col, alpha)


def pline(pts, w, col, alpha=255):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, col, alpha)


def arc(cx, cy, rx, ry, a0, a1, w, col, alpha=255):
    n = max(8, int(abs(a1 - a0) * 16))
    pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / n),
            cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    pline(pts, w, col, alpha)


def wave(x0, y0, x1, y1, amp, waves, w, col, phase=0.0):
    """Wavy strand from (x0,y0) to (x1,y1), offset perpendicular."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    pts = []
    for i in range(61):
        t = i / 60
        off = amp * math.sin(phase + t * waves * 2 * math.pi) * math.sin(t * math.pi)
        pts.append((x0 + dx * t + nx * off, y0 + dy * t + ny * off))
    pline(pts, w, col)


GLYPH = {
    'R': [[(0, 1), (0, 0), (.68, 0), (.92, .24), (.68, .5), (0, .5)],
          [(.45, .5), (1, 1)]],
    'A': [[(0, 1), (.5, 0), (1, 1)], [(.22, .66), (.78, .66)]],
    'M': [[(0, 1), (0, 0), (.5, .58), (1, 0), (1, 1)]],
    'E': [[(1, 0), (0, 0), (0, 1), (1, 1)], [(0, .5), (.72, .5)]],
    'N': [[(0, 1), (0, 0), (1, 1), (1, 0)]],
}


def text(s, cx, y, h, col, w=None):
    w = w or h * 0.14
    cw = h * 0.72; total = cw * len(s) - h * 0.18
    x = cx - total / 2
    for ch in s:
        for seg in GLYPH[ch]:
            pline([(x + p[0] * cw * 0.72, y + p[1] * h) for p in seg], w, col)
        x += cw


def droplet(x, y, r, col=SOUP):
    ellipse(x, y, r + 3, r + 3, INK)
    ellipse(x, y, r, r, col)
    ellipse(x - r * 0.35, y - r * 0.35, r * 0.32, r * 0.32, WHITE)


def draw():
    global CLIP
    # ---- cabin wall: vertical gradient + panels ----
    top, bot = (23, 54, 94), (11, 30, 54)
    for yy in range(0, 1024, 4):
        t = yy / 1024
        rect(0, yy, 1024, 4, bytes(int(top[i] + (bot[i] - top[i]) * t)
                                   for i in range(3)))
    for x in (0, 640, 1020):  # panel seams
        rect(x, 0, 4, 1024, C("#0d2440"))
    rect(0, 900, 1024, 4, C("#0d2440"))
    for x, y in [(660, 60), (980, 60), (660, 860), (980, 860), (60, 950), (980, 950)]:
        ellipse(x, y, 7, 7, GREY); ellipse(x - 2, y - 2, 3, 3, WHITE)
    # small cabin lights / vent, restrained
    for i, col in enumerate([RED, YELLOW, CYAN]):
        ellipse(920 + i * 34, 120, 10, 10, INK); ellipse(920 + i * 34, 120, 7, 7, col)
    for i in range(4):
        rrect(880, 170 + i * 22, 110, 10, 5, C("#0d2440"))
    # caution stripe along the bottom edge
    for i in range(16):
        poly([(i * 72, 1024), (i * 72 + 36, 980), (i * 72 + 72, 980),
              (i * 72 + 36, 1024)], YELLOW if i % 2 else INK)

    # ---- porthole with Earth ----
    pcx, pcy = 292, 292
    ellipse(pcx, pcy, 268, 268, INK)
    ellipse(pcx, pcy, 256, 256, GREY)
    ellipse(pcx, pcy, 240, 240, C("#5d748c"))
    ellipse(pcx, pcy, 224, 224, INK)
    CLIP = (pcx, pcy, 218)
    rect(pcx - 220, pcy - 220, 440, 440, SPACE)
    for i in range(46):  # deterministic stars
        sx = pcx - 200 + (i * 97) % 400
        sy = pcy - 205 + (i * 61) % 300
        r = 2 + (i % 3)
        ellipse(sx, sy, r, r, WHITE if i % 4 else YELLOW)
    ellipse(452, 128, 30, 30, C("#e8eef4"))          # moon
    ellipse(440, 120, 8, 8, GREY); ellipse(462, 140, 6, 6, GREY)
    # Earth: big blue limb rising into the window
    ellipse(pcx, 560, 350, 320, EARTHD)
    ellipse(pcx - 30, 545, 335, 305, EARTH)
    for x, y, rx, ry in [(185, 365, 62, 34), (320, 315, 52, 28),
                         (425, 395, 56, 32), (250, 455, 70, 36),
                         (405, 480, 48, 26)]:
        ellipse(x, y, rx, ry, LAND)
        ellipse(x + rx * 0.55, y + ry * 0.35, rx * 0.55, ry * 0.6, LAND)
        ellipse(x - rx * 0.5, y + ry * 0.3, rx * 0.5, ry * 0.55, LAND)
        ellipse(x - rx * 0.25, y - ry * 0.35, rx * 0.42, ry * 0.42, C("#6fce8a"))
    for x, y, rx in [(215, 330, 58), (365, 360, 66), (275, 425, 72),
                     (445, 320, 44), (165, 435, 46)]:
        ellipse(x, y, rx, 12, WHITE, 190)            # clouds
        ellipse(x + 24, y + 17, rx * 0.55, 9, WHITE, 140)
    arc(pcx - 30, 545, 335, 305, math.pi * 1.08, math.pi * 1.92, 12, CYAN, 190)
    ellipse(500, 430, 150, 230, SPACE, 70)           # terminator shade
    CLIP = None
    arc(pcx, pcy, 248, 248, math.pi * 0.9, math.pi * 1.45, 10, WHITE, 160)
    for i in range(10):                              # rim bolts
        a = i * math.pi / 5 + 0.3
        bx, by = pcx + 248 * math.cos(a), pcy + 248 * math.sin(a)
        ellipse(bx, by, 9, 9, INK); ellipse(bx, by, 6, 6, C("#c7d5e2"))

    # (no tether: the floating food already sells zero gravity)

    # ---- corgi: legs, tail, body suit (diagonal float) ----
    # short legs paddling, splayed
    for x0, y0, x1, y1 in [(520, 830, 430, 930), (720, 840, 800, 945)]:
        line(x0, y0, x1, y1, 96, INK); line(x0, y0, x1, y1, 82, SUIT)
        line(x0 + (x1 - x0) * 0.55, y0 + (y1 - y0) * 0.55,
             x0 + (x1 - x0) * 0.72, y0 + (y1 - y0) * 0.72, 84, RED)
        ellipse(x1, y1, 58, 40, INK); ellipse(x1, y1 - 4, 50, 33, RED)   # boot
        ellipse(x1 - 16, y1 - 16, 18, 10, WHITE, 170)
    ellipse(838, 720, 52, 44, INK); ellipse(838, 720, 44, 36, ORANGE)    # tail nub
    ellipse(838, 720, 22, 18, CREAM)
    ellipse(625, 712, 242, 192, INK)
    ellipse(625, 712, 230, 180, SUIT)
    ellipse(705, 790, 150, 105, SUITSH, 120)         # suit shading
    arc(625, 712, 230, 180, math.pi * 0.15, math.pi * 0.85, 16, SUITSH)
    # chest control box + buttons + paw patch
    rrect(532, 648, 186, 122, 20, INK); rrect(542, 658, 166, 102, 14, C("#2b4a68"))
    rrect(556, 672, 92, 44, 8, C("#07332e"))
    pline([(564, 694), (584, 682), (600, 700), (618, 686), (640, 694)], 6, CYAN)
    for i, col in enumerate([RED, YELLOW, TEAL]):
        ellipse(676, 682 + i * 30, 13, 13, INK); ellipse(676, 682 + i * 30, 10, 10, col)
    ellipse(782, 728, 40, 40, INK); ellipse(782, 728, 34, 34, RED)       # patch
    ellipse(782, 740, 14, 11, WHITE)
    for dx, dy in [(-20, -12), (-7, -20), (7, -20), (20, -12)]:
        ellipse(782 + dx, 728 + dy, 7, 9, WHITE)
    rect(455, 792, 340, 26, INK); rect(455, 796, 340, 18, YELLOW)        # belt
    rrect(600, 790, 52, 30, 8, INK); rrect(607, 795, 38, 20, 5, GREY)

    # ---- arms ----
    line(452, 668, 372, 742, 92, INK); line(452, 668, 372, 742, 78, SUIT)  # to cup
    line(782, 652, 868, 600, 92, INK); line(782, 652, 868, 600, 78, SUIT)  # chopsticks
    arc(830, 628, 42, 42, -0.9, 1.4, 18, RED)        # arm stripe

    # ---- head ----
    poly([(468, 318), (492, 108), (596, 246)], INK)  # left ear
    poly([(482, 300), (504, 142), (578, 248)], ORANGE)
    poly([(506, 272), (518, 182), (556, 246)], PINK)
    poly([(782, 318), (758, 108), (654, 246)], INK)  # right ear
    poly([(768, 300), (746, 142), (672, 248)], ORANGE)
    poly([(744, 272), (732, 182), (694, 246)], PINK)
    ellipse(625, 392, 214, 188, INK)
    ellipse(625, 392, 202, 176, ORANGE)
    ellipse(625, 330, 58, 96, CREAM)                 # forehead blaze
    ellipse(625, 478, 124, 80, CREAM)                # muzzle
    ellipse(472, 472, 46, 28, PINK, 200)             # cheeks
    ellipse(778, 472, 46, 28, PINK, 200)
    for sx in (560, 625, 690):                       # forehead tufts
        line(sx, 238, sx + (sx - 625) // 4, 272, 14, ORANGED)
    # raised happy brows + big eyes looking down at the noodle
    arc(540, 348, 42, 26, math.pi * 1.1, math.pi * 1.9, 11, BROWN)
    arc(710, 348, 42, 26, math.pi * 1.1, math.pi * 1.9, 11, BROWN)
    for ex in (540, 710):
        ellipse(ex, 398, 34, 42, INK)
        ellipse(ex, 410, 13, 16, C("#3a2410"))       # pupil low: watching noodle
        ellipse(ex - 12, 382, 11, 11, WHITE)
        ellipse(ex + 12, 420, 6, 6, WHITE)
    ellipse(625, 458, 36, 25, INK)                   # nose
    ellipse(613, 450, 12, 8, WHITE, 200)
    # open slurp mouth
    ellipse(638, 518, 34, 40, INK)
    ellipse(638, 518, 27, 33, C("#7c1d2e"))
    ellipse(638, 540, 20, 14, PINKD)                 # tongue

    # collar ring under helmet
    arc(625, 560, 150, 62, math.pi * 0.05, math.pi * 0.95, 34, INK)
    arc(625, 560, 150, 62, math.pi * 0.05, math.pi * 0.95, 24, GREY)

    # ---- ramen cup, drifting, lid peeling away ----
    ellipse(192, 652, 64, 26, INK)
    ellipse(192, 650, 57, 21, C("#d9e4ee"))
    ellipse(192, 650, 38, 13, RED)
    ellipse(172, 644, 16, 5, WHITE, 170)
    wave(282, 660, 330, 706, 12, 1.2, 7, NOODLE)     # strand escaping lid
    poly([(196, 724), (452, 724), (420, 918), (228, 918)], INK)   # cup body
    poly([(208, 736), (440, 736), (412, 904), (236, 904)], WHITE)
    poly([(208, 736), (440, 736), (432, 800), (216, 800)], RED)
    ellipse(324, 728, 128, 34, INK)
    ellipse(324, 726, 118, 29, SOUP)                 # broth surface
    for i in range(5):                               # noodle mound swirls
        arc(268 + i * 28, 724, 24, 13, math.pi, 2 * math.pi, 9, NOODLE)
        arc(268 + i * 28, 730, 18, 10, 0, math.pi, 8, NOODLED)
    ellipse(324, 852, 62, 44, RED)
    text("RAMEN", 324, 836, 34, WHITE, 6)
    # left paw gripping cup rim
    ellipse(428, 748, 52, 40, INK); ellipse(428, 744, 45, 34, ORANGE)
    for dx in (-26, 0, 26):
        line(428 + dx, 722, 428 + dx, 740, 6, ORANGED)

    # ---- the great floating noodle: cup -> mouth S-curve ----
    wave(352, 712, 636, 512, 46, 1.6, 15, INK)
    wave(352, 712, 636, 512, 46, 1.6, 15, NOODLE)
    wave(330, 720, 620, 528, 38, 1.9, 10, NOODLED, phase=1.2)

    # ---- chopsticks + lifted bundle (right paw) ----
    line(892, 612, 736, 478, 15, INK); line(892, 612, 736, 478, 10, BROWN)
    line(908, 578, 758, 500, 15, INK); line(908, 578, 758, 500, 10, C("#a8662a"))
    for i, dx in enumerate((-16, 0, 16)):            # dangling bundle to mouth
        wave(744 + dx, 488, 668 + dx // 2, 520, 13, 1.3, 9,
             NOODLE if i != 1 else NOODLED, phase=i * 1.1)
    ellipse(888, 598, 56, 46, INK); ellipse(888, 594, 49, 40, ORANGE)  # paw
    for dx in (-28, 0, 28):
        line(888 + dx, 566, 888 + dx, 588, 6, ORANGED)
    ellipse(888, 614, 17, 12, PINK)                  # toe bean

    # ---- bubble helmet over head ----
    ellipse(625, 372, 292, 282, CYAN, 26)
    arc(625, 372, 292, 282, 0, 2 * math.pi, 15, INK)
    arc(625, 372, 292, 282, 0, 2 * math.pi, 9, C("#bfe9f5"))
    arc(625, 372, 258, 248, math.pi * 1.08, math.pi * 1.42, 13, WHITE, 150)
    arc(625, 372, 258, 248, math.pi * 0.08, math.pi * 0.3, 13, WHITE, 110)

    # ---- zero-g gag details inside/around helmet ----
    # escaped strand looped around right ear
    arc(742, 196, 62, 44, -0.4, 2 * math.pi - 0.9, 13, INK)
    arc(742, 196, 62, 44, -0.4, 2 * math.pi - 0.9, 9, NOODLE)
    wave(688, 228, 640, 300, 16, 1.2, 8, NOODLE)
    droplet(452, 250, 15); droplet(812, 300, 12); droplet(560, 150, 10)
    droplet(905, 430, 14); droplet(150, 800, 12); droplet(940, 700, 10)
    droplet(480, 600, 9, C("#ffb35c"))
    for x, y in [(880, 250), (420, 470), (960, 560), (110, 520)]:  # peas
        ellipse(x, y, 15, 15, INK); ellipse(x, y, 12, 12, C("#58b368"))
        ellipse(x - 4, y - 4, 4, 4, WHITE)
    for x, y in [(930, 340), (390, 350)]:            # carrot cubes
        poly([(x, y - 16), (x + 16, y), (x, y + 16), (x - 16, y)], INK)
        poly([(x, y - 12), (x + 12, y), (x, y + 12), (x - 12, y)], C("#ff8c42"))
    # floating half egg, top right
    ellipse(918, 190, 46, 56, INK); ellipse(918, 190, 40, 50, WHITE)
    ellipse(918, 198, 22, 26, YELLOW); ellipse(910, 188, 8, 8, WHITE)
    # narutomaki slice drifting left
    ellipse(96, 606, 38, 38, INK); ellipse(96, 606, 32, 32, WHITE)
    arc(96, 606, 19, 19, 0, 4.6, 9, PINKD)
    # steam curls rising and drifting sideways
    wave(280, 690, 220, 590, 18, 1.3, 8, WHITE, phase=0.5)
    wave(370, 690, 330, 600, 15, 1.3, 7, C("#bfe9f5"), phase=2.0)


def save(path):
    out = bytearray(W * H * 3); o = 0
    for y in range(H):
        r0 = (2 * y) * CW * 3; r1 = (2 * y + 1) * CW * 3
        for x in range(W):
            i = r0 + x * 6; j = r1 + x * 6
            out[o] = (px[i] + px[i + 3] + px[j] + px[j + 3]) // 4
            out[o + 1] = (px[i + 1] + px[i + 4] + px[j + 1] + px[j + 4]) // 4
            out[o + 2] = (px[i + 2] + px[i + 5] + px[j + 2] + px[j + 5]) // 4
            o += 3
    raw = b"".join(b"\x00" + bytes(out[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(
            ">I", zlib.crc32(t + d) & 0xffffffff)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    draw()
    save("/output/entry.png")
