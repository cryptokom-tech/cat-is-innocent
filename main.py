"""One Image: The Cat Is Innocent — make.fun entry.

Draws one funny picture with pure Python stdlib (no PIL/numpy, no network):
a prim orange tabby sits upright, eyes serenely closed, halo overhead,
paws neatly folded — right beside the tipped-over fishbowl it knocked
down: a spilled puddle, the goldfish flopping on the floor, and a wet
pawprint trail leading straight back to the cat's paws. The cat is
unhurt, the fish is fine (it is a cartoon), and the joke reads at
thumbnail size: halo + puddle + fish + pawprints = guilty, obviously.

Writes /output/entry.png (1024x1024, well under the 1 MiB cap).
Run: python3 -P -s main.py
"""
import math
import os
import struct
import zlib

W = H = 1024

# ---------- palette ----------
CREAM = (247, 232, 196)     # wall
CREAM2 = (250, 240, 210)    # sun patch
FLOOR = (216, 164, 92)      # wood floor
FLOOR_D = (198, 145, 74)
FUR = (232, 134, 46)        # orange tabby
FUR_D = (206, 106, 28)
BELLY = (250, 220, 170)
PINK = (244, 150, 150)
DARK = (60, 42, 28)         # outlines / eyes
GOLD = (245, 197, 66)       # halo
WATER = (127, 196, 232)     # puddle / water
WATER_D = (84, 160, 205)
FISH = (255, 150, 40)
WHITE = (255, 255, 255)
PRINT = (52, 125, 175)      # wet pawprints


class Canvas:
    """Tiny flat-colour raster canvas (row spans, no per-pixel loops)."""

    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def hline(self, x0, x1, y, c):
        y = int(y)
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        n = (x1 - x0 + 1) * 3
        self.px[i:i + n] = bytes(c) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(int(y0), int(y1) + 1):
            self.hline(x0, x1, y, c)

    def circle(self, cx, cy, r, c):
        r = int(r)
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.hline(cx - dx, cx + dx, cy + dy, c)

    def ellipse(self, cx, cy, rx, ry, c):
        rx, ry = int(rx), int(ry)
        for dy in range(-ry, ry + 1):
            t = 1.0 - (dy * dy) / float(ry * ry)
            if t <= 0:
                continue
            dx = int(rx * math.sqrt(t))
            self.hline(cx - dx, cx + dx, cy + dy, c)

    def ring(self, cx, cy, r, th, c):
        r = int(r)
        for dy in range(-r, r + 1):
            outer = int(math.sqrt(max(0, r * r - dy * dy)))
            ri = r - th
            inner = int(math.sqrt(max(0, ri * ri - dy * dy))) if abs(dy) < ri else 0
            self.hline(cx - outer, cx - inner, cy + dy, c)
            self.hline(cx + inner, cx + outer, cy + dy, c)

    def ering(self, cx, cy, rx, ry, th, c):
        rx, ry = int(rx), int(ry)
        for dy in range(-ry, ry + 1):
            t = 1.0 - (dy * dy) / float(ry * ry)
            if t <= 0:
                continue
            outer = int(rx * math.sqrt(t))
            rxi, ryi = rx - th, ry - th
            if abs(dy) < ryi:
                ti = 1.0 - (dy * dy) / float(ryi * ryi)
                inner = int(rxi * math.sqrt(max(0.0, ti)))
            else:
                inner = 0
            self.hline(cx - outer, cx - inner, cy + dy, c)
            self.hline(cx + inner, cx + outer, cy + dy, c)

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        ymin, ymax = int(min(ys)), int(max(ys))
        n = len(pts)
        for y in range(ymin, ymax + 1):
            xs = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.hline(xs[i], xs[i + 1], y, c)

    def thick_line(self, x0, y0, x1, y1, w, c):
        dx, dy = x1 - x0, y1 - y0
        dist = math.hypot(dx, dy)
        steps = max(1, int(dist / max(1.0, w * 0.4)))
        r = w / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + dx * t, y0 + dy * t, r, c)

    def arc(self, cx, cy, r, a0, a1, w, c):
        steps = max(4, int(abs(a1 - a0) * r / max(1.0, w * 0.5)))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev is not None:
                self.thick_line(prev[0], prev[1], p[0], p[1], w, c)
            prev = p


def write_png(cv, path):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * stride:(y + 1) * stride]

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def room(cv):
    cv.rect(0, 0, W, 660, CREAM)
    cv.rect(0, 660, W, H, FLOOR)
    cv.ellipse(300, 240, 330, 200, CREAM2)  # soft sun patch on the wall
    for y in (740, 830, 920):                # floor plank lines
        cv.hline(0, W, y, FLOOR_D)
    cv.rect(0, 648, W, 668, (235, 220, 185))  # baseboard


def pawprint(cv, cx, cy, s, c):
    cv.ellipse(cx, cy + 6 * s, 13 * s, 10 * s, c)
    for dx in (-14, 0, 14):
        cv.circle(cx + dx * s, cy - 8 * s, 5 * s, c)


def cat(cv, bx, floor_y, s=1.0):
    """The innocent cat: upright, eyes serenely closed, halo, paws folded."""
    hx, hy, hr = bx, floor_y - 400 * s, 148 * s
    # body (sitting upright)
    cv.ellipse(bx, floor_y - 165 * s, 165 * s, 185 * s, FUR)
    cv.ellipse(bx, floor_y - 130 * s, 105 * s, 140 * s, BELLY)  # belly patch
    for dx, dy in ((-95, -260), (-70, -210), (-110, -160)):     # back stripes
        cv.thick_line(bx + dx * s, floor_y + dy * s, bx + (dx + 55) * s,
                      floor_y + (dy + 12) * s, 12 * s, FUR_D)
    # ears
    cv.poly([(hx - 118 * s, hy - 95 * s), (hx - 78 * s, hy - 185 * s),
             (hx - 28 * s, hy - 105 * s)], FUR)
    cv.poly([(hx + 28 * s, hy - 105 * s), (hx + 78 * s, hy - 185 * s),
             (hx + 118 * s, hy - 95 * s)], FUR)
    cv.poly([(hx - 102 * s, hy - 105 * s), (hx - 78 * s, hy - 155 * s),
             (hx - 48 * s, hy - 100 * s)], PINK)
    cv.poly([(hx + 48 * s, hy - 100 * s), (hx + 78 * s, hy - 155 * s),
             (hx + 102 * s, hy - 105 * s)], PINK)
    cv.circle(hx, hy, hr, FUR)
    for dx in (-52, 0, 52):  # forehead stripes
        cv.thick_line(hx + dx * s - 14 * s, hy - 128 * s, hx + dx * s + 14 * s,
                      hy - 118 * s, 11 * s, FUR_D)
    # muzzle, nose, mouth
    cv.ellipse(hx, hy + 62 * s, 82 * s, 52 * s, BELLY)
    cv.poly([(hx - 20 * s, hy + 38 * s), (hx + 20 * s, hy + 38 * s),
             (hx, hy + 62 * s)], PINK)
    cv.arc(hx, hy + 62 * s, 26 * s, math.radians(20), math.radians(160), 7 * s, DARK)
    # closed serene eyes: gentle downward arcs
    cv.arc(hx - 62 * s, hy - 8 * s, 34 * s, math.radians(15), math.radians(165),
           10 * s, DARK)
    cv.arc(hx + 62 * s, hy - 8 * s, 34 * s, math.radians(15), math.radians(165),
           10 * s, DARK)
    # whiskers
    for dy, ang in ((-6, -8), (8, 0), (20, 8)):
        cv.thick_line(hx - 78 * s, hy + (62 + dy) * s, hx - 168 * s,
                      hy + (62 + dy + ang) * s, 5 * s, DARK)
        cv.thick_line(hx + 78 * s, hy + (62 + dy) * s, hx + 168 * s,
                      hy + (62 + dy + ang) * s, 5 * s, DARK)
    # halo: the too-perfect alibi
    cv.ering(hx, hy - 205 * s, 105 * s, 26 * s, 13, GOLD)
    cv.ering(hx, hy - 205 * s, 105 * s, 26 * s, 5, (255, 225, 130))
    # folded front paws
    cv.ellipse(bx - 62 * s, floor_y - 42 * s, 58 * s, 42 * s, BELLY)
    cv.ellipse(bx + 62 * s, floor_y - 42 * s, 58 * s, 42 * s, BELLY)
    cv.thick_line(bx - 62 * s, floor_y - 78 * s, bx - 62 * s, floor_y - 20 * s,
                  6 * s, FUR_D)
    cv.thick_line(bx + 62 * s, floor_y - 78 * s, bx + 62 * s, floor_y - 20 * s,
                  6 * s, FUR_D)
    # tail curling on the floor, toward the evidence
    tail = [(bx - 105 * s, floor_y - 30 * s), (bx - 150 * s, floor_y - 10 * s),
            (bx - 195 * s, floor_y - 13 * s), (bx - 230 * s, floor_y - 35 * s)]
    for i in range(len(tail) - 1):
        cv.thick_line(tail[i][0], tail[i][1], tail[i + 1][0], tail[i + 1][1],
                      30 * s, FUR)
    cv.circle(tail[-1][0], tail[-1][1], 15 * s, FUR_D)


def scene():
    cv = Canvas()
    room(cv)
    # --- the evidence: tipped fishbowl, left ---
    bx, by = 300, 640
    cv.ring(bx, by, 118, 16, WATER_D)                    # the bowl, on its side
    cv.ellipse(bx - 10, by + 55, 78, 42, WATER)          # water left inside
    cv.arc(bx, by, 96, math.radians(195), math.radians(245), 9, WHITE)
    # spill blob where the water left the bowl
    cv.ellipse(415, 745, 42, 26, WATER)
    cv.ellipse(400, 770, 30, 18, WATER)
    # the puddle
    cv.ellipse(360, 850, 235, 62, WATER)
    cv.ellipse(360, 845, 200, 48, (150, 210, 240))
    # the goldfish, flopping on the floor just out of the puddle
    fx, fy = 490, 795
    cv.poly([(fx + 68, fy - 22), (fx + 142, fy - 58), (fx + 136, fy + 10)], FISH)
    cv.ellipse(fx, fy, 88, 46, FISH)
    cv.ellipse(fx - 10, fy - 8, 58, 28, (255, 180, 90))
    cv.circle(fx - 52, fy - 14, 10, DARK)                # eye
    cv.arc(fx - 76, fy + 8, 15, math.radians(250), math.radians(20), 6, DARK)
    cv.arc(fx + 10, fy - 62, 26, math.radians(200), math.radians(340), 6, WATER_D)
    cv.arc(fx + 55, fy - 78, 20, math.radians(200), math.radians(340), 6, WATER_D)
    # splash droplets flung off the flopping fish (the flop reads in motion)
    for dx, dy, r in ((fx + 96, fy - 96, 7), (fx + 128, fy - 66, 5),
                      (fx + 62, fy - 110, 6)):
        cv.circle(dx, dy, r, WATER_D)
    # water droplets
    for dx, dy, r in ((180, 760, 9), (230, 800, 7), (600, 860, 8)):
        cv.circle(dx, dy, r, WATER_D)
    # --- the giveaway: wet pawprint trail, puddle -> cat's paws ---
    for (px, py, s) in ((540, 885, 1.25), (590, 925, 1.2), (640, 890, 1.15),
                        (685, 930, 1.1), (722, 952, 1.05)):
        pawprint(cv, px, py, s, PRINT)
    # --- the suspect: perfectly innocent ---
    cat(cv, 760, 985, s=0.92)
    return cv


def main():
    cv = scene()
    for outdir in ("/output", "output"):
        try:
            os.makedirs(outdir, exist_ok=True)
            path = os.path.join(outdir, "entry.png")
            write_png(cv, path)
            print("wrote %s (%d bytes, %dx%d)"
                  % (path, os.path.getsize(path), cv.w, cv.h))
            return
        except OSError:
            continue
    raise SystemExit("could not write entry.png to /output or ./output")


if __name__ == "__main__":
    main()
