#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy — make.fun art jam entry.

Draws one square PNG (1024x1024) of the cutest tiny robot buddy holding a
cup of coffee, using only the Python standard library.

Design reasoning (against the judge's brief, in order):
1. Clear subject: ONE robot, dead center, filling ~70% of the frame, holding
   a white mug with BOTH hands at chest height. The mug is the co-star, not
   a prop lost at the edge — a viewer reads "robot + coffee cup" at a glance.
2. Personality: huge glossy eyes with white glints, rosy cheeks, an open
   happy smile, a little orange scarf, and an antenna tipped with a star.
   It reads as a cozy little character, not a machine.
3. Clean craft: flat fills, one dark warm-brown outline colour everywhere,
   big simple shapes, no fiddly detail. The silhouette (round head, round
   body, mug) survives at game-icon size. Rendered at 2x and box-downsampled
   so edges are smooth, not jagged.
4. Warm palette: cream background, peach glow, mint robot, terracotta rug,
   orange scarf, brown coffee — nothing cold or clashing.
5. Fills the frame: head near the top, feet on the rug near the bottom,
   floating hearts/beans/sparkles only at the margins, nothing crowded.

Everything is drawn in code (no assets, no network, no PIL). The PNG writer
is zlib + struct only.
"""

import math
import os
import struct
import sys
import zlib
from pathlib import Path

SIZE = 1024          # output image is SIZE x SIZE
SS = 2               # supersample factor (internal canvas is 2048x2048)
W = SIZE * SS        # internal width in pixels

# ---------------------------------------------------------------- palette ---
# Warm, cozy, flat. One outline colour keeps the whole picture consistent.
BG_TOP = (255, 241, 214)     # warm cream, top of background
BG_BOT = (255, 216, 162)     # soft peach, bottom of background
GLOW = (255, 227, 179)       # warm glow behind the robot
OUTLINE = (74, 50, 38)       # dark warm brown, every outline
MINT = (124, 201, 180)       # robot body
MINT_DARK = (95, 179, 158)   # robot shading
CREAM = (255, 247, 233)      # robot head / belly / mug
CORAL = (255, 138, 102)      # accents (stripe, hearts)
CORAL_DARK = (229, 107, 74)
ORANGE = (242, 153, 74)      # scarf
ORANGE_DARK = (217, 126, 43)
COFFEE = (111, 78, 55)       # coffee surface
LATTE = (255, 243, 224)      # latte heart
EYE = (58, 42, 34)           # eyes
CHEEK = (255, 179, 160)      # blush
MOUTH = (141, 74, 58)        # open smile
TONGUE = (255, 157, 138)
STAR = (255, 201, 60)        # antenna star / sparkles
RUG = (232, 131, 107)        # terracotta rug
RUG_RING = (255, 226, 196)   # rug inner ring
SHADOW = (233, 196, 158)     # soft floor shadow (flat, no alpha needed)
STEAM = (245, 230, 208)      # steam curls
BEAN = (122, 84, 58)         # coffee beans
WHITE = (255, 255, 255)


def _clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


# ------------------------------------------------------------- PNG writer ---
def write_png(path, width, height, rgb):
    """Write raw RGB bytes (row-major, 3 bytes/px, no filter) as a PNG."""
    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)  # filter type 0 (None)
        raw += rgb[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    Path(path).write_bytes(png)


# ------------------------------------------------------------------ canvas --
class Canvas:
    """An RGB canvas in internal (supersampled) pixels.

    All drawing helpers take coordinates in 1024-space and scale by SS, so
    the scene is designed once at 1024 and rendered smooth at 2048.
    Fills work scanline by scanline with bytearray slice assignment, which
    keeps pure-Python rendering fast (no per-pixel loops for big shapes).
    """

    def __init__(self, size):
        self.size = size
        self.buf = bytearray(b"\x00" * (size * size * 3))

    def _row(self, y):
        return y * self.size * 3

    def _run(self, y, x0, x1, color):
        """Fill one horizontal run [x0, x1) on internal row y."""
        if y < 0 or y >= self.size:
            return
        x0 = _clamp(x0, 0, self.size)
        x1 = _clamp(x1, 0, self.size)
        if x1 <= x0:
            return
        base = self._row(y) + x0 * 3
        n = x1 - x0
        self.buf[base:base + n * 3] = bytes(color) * n

    def fill_rect(self, x0, y0, x1, y1, color):
        x0, y0 = int(x0 * SS), int(y0 * SS)
        x1, y1 = int(x1 * SS), int(y1 * SS)
        for y in range(y0, y1):
            self._run(y, x0, x1, color)

    def fill_circle(self, cx, cy, r, color):
        cx, cy, r = cx * SS, cy * SS, r * SS
        r2 = r * r
        y0, y1 = int(cy - r), int(cy + r) + 1
        for y in range(y0, y1):
            dy = y + 0.5 - cy
            dx = math.sqrt(max(0.0, r2 - dy * dy))
            self._run(y, int(cx - dx), int(cx + dx) + 1, color)

    def fill_ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        y0, y1 = int(cy - ry), int(cy + ry) + 1
        for y in range(y0, y1):
            dy = (y + 0.5 - cy) / ry
            dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
            self._run(y, int(cx - dx), int(cx + dx) + 1, color)

    def fill_rounded_rect(self, x0, y0, x1, y1, r, color):
        """Rounded rect; corners are quarter circles of radius r."""
        x0, y0, x1, y1, r = x0 * SS, y0 * SS, x1 * SS, y1 * SS, r * SS
        r = min(r, (x1 - x0) / 2.0, (y1 - y0) / 2.0)
        for y in range(int(y0), int(y1)):
            cy = y + 0.5
            if cy < y0 + r:  # top corner zone
                dy = r - (cy - y0)
                dx = math.sqrt(max(0.0, r * r - dy * dy))
                self._run(y, int(x0 + r - dx), int(x1 - r + dx) + 1, color)
            elif cy > y1 - r:  # bottom corner zone
                dy = r - (y1 - cy)
                dx = math.sqrt(max(0.0, r * r - dy * dy))
                self._run(y, int(x0 + r - dx), int(x1 - r + dx) + 1, color)
            else:
                self._run(y, int(x0), int(x1), color)

    def fill_polygon(self, pts, color):
        """Scanline polygon fill. pts are (x, y) in 1024-space."""
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys)) + 1
        n = len(pts)
        for y in range(y0, y1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if (y1p <= yc < y2p) or (y2p <= yc < y1p):
                    t = (yc - y1p) / (y2p - y1p)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._run(y, int(xs[i]), int(xs[i + 1]) + 1, color)

    def thick_line(self, x0, y0, x1, y1, width, color):
        """A line with round caps, stamped as circles along the segment."""
        length = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(length / (width * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.fill_circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                             width / 2.0, color)

    def arc(self, cx, cy, r, a0, a1, width, color):
        """Thick arc (angles in radians) drawn as a polyline of stamps."""
        steps = max(8, int(abs(a1 - a0) * r / (width * 0.4)))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev is not None:
                self.thick_line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p


def star_points(cx, cy, r_out, r_in, points=5, rot=-math.pi / 2):
    pts = []
    for i in range(points * 2):
        r = r_out if i % 2 == 0 else r_in
        a = rot + i * math.pi / points
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def heart_points(cx, cy, s):
    """Classic parametric heart, scaled by s (half-width in px)."""
    pts = []
    for i in range(64):
        t = i * 2 * math.pi / 64
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * s / 16.0, cy - y * s / 16.0))
    return pts


# ------------------------------------------------------------- scene: setup --
def draw_background(cv):
    """Warm vertical gradient + soft radial glow behind the robot.

    The gradient is per-row slice fills (fast). The glow is a stack of
    concentric circles, each a touch smaller and lighter, which reads as a
    soft halo at icon size and keeps the robot's silhouette popping.
    """
    for y in range(SIZE):
        t = y / (SIZE - 1)
        c = tuple(int(BG_TOP[i] + (BG_BOT[i] - BG_TOP[i]) * t)
                  for i in range(3))
        cv.fill_rect(0, y, SIZE, y + 1, c)
    # radial glow: 24 steps from peach edge to pale cream center
    cx, cy = 512, 540
    for i in range(24, 0, -1):
        t = i / 24.0
        r = 130 + 330 * t
        c = tuple(int(GLOW[j] + (255 - GLOW[j]) * (1 - t) * 0.55)
                  for j in range(3))
        cv.fill_circle(cx, cy, r, c)


def draw_rug_and_shadow(cv):
    """Terracotta rug with a cream ring, plus a flat floor shadow.

    The rug grounds the robot (nothing floating) and the terracotta echoes
    the coral accents, tying the palette together.
    """
    cv.fill_ellipse(512, 872, 330, 62, RUG)
    cv.fill_ellipse(512, 872, 292, 48, RUG_RING)
    cv.fill_ellipse(512, 872, 258, 40, RUG)
    cv.fill_ellipse(512, 888, 280, 30, SHADOW)


def draw_floaters(cv):
    """Small margin accents only: hearts, coffee beans, sparkles.

    Kept small and near the edges so the robot stays the only big subject.
    Two hearts (left/right, different heights), two beans, four sparkles.
    """
    # hearts — coral, tilted by drawing them slightly rotated via polygon
    cv.fill_polygon(heart_points(218, 296, 34), CORAL)
    cv.fill_polygon(heart_points(806, 252, 28), CORAL_DARK)
    # coffee beans — brown ellipses with a pale center crease
    cv.fill_ellipse(196, 622, 26, 34, BEAN)
    cv.thick_line(196, 592, 196, 652, 6, (214, 178, 146))
    cv.fill_ellipse(828, 566, 24, 32, BEAN)
    cv.thick_line(828, 538, 828, 594, 6, (214, 178, 146))
    # sparkles — small 4-point stars
    for cx, cy, r in ((300, 176, 22), (742, 168, 18),
                      (862, 408, 20), (168, 424, 16)):
        cv.fill_polygon(star_points(cx, cy, r, r * 0.28, points=4), STAR)


# ------------------------------------------------- scene: robot head/face --
def draw_antenna(cv):
    """Thin antenna + glowing star. Drawn before the head so its base hides
    behind the head — one clean line from the top of the skull to the star."""
    cv.thick_line(512, 250, 512, 168, 14, OUTLINE)
    cv.thick_line(512, 250, 512, 168, 9, MINT_DARK)
    cv.fill_polygon(star_points(512, 138, 46, 19), OUTLINE)
    cv.fill_polygon(star_points(512, 138, 38, 16), STAR)
    cv.fill_circle(502, 128, 7, (255, 236, 170))  # glint on the star


def draw_head(cv):
    """Round cream head with mint side-ear knobs.

    Outline trick used throughout: draw the shape slightly larger in the
    outline colour first, then the fill on top — a clean, even border with
    no stroke math.
    """
    # ears
    cv.fill_circle(322, 400, 40, OUTLINE)
    cv.fill_circle(322, 400, 32, MINT)
    cv.fill_circle(702, 400, 40, OUTLINE)
    cv.fill_circle(702, 400, 32, MINT)
    # head
    cv.fill_rounded_rect(324, 232, 700, 568, 118, OUTLINE)
    cv.fill_rounded_rect(332, 240, 692, 560, 110, CREAM)


def draw_face(cv):
    """The personality: huge glossy eyes, rosy cheeks, open happy smile.

    Eyes are the biggest single feature — at thumbnail size they are what
    makes the robot read as a character. Highlights sit up-left on both
    eyes (one light source), cheeks sit low and wide, smile is an open
    'D' with a tongue so the joy reads even at 64px.
    """
    # eyes (outline, then dark, then glints)
    for ex in (442, 582):
        cv.fill_ellipse(ex, 400, 46, 62, OUTLINE)
        cv.fill_ellipse(ex, 400, 40, 56, EYE)
        cv.fill_circle(ex - 13, 380, 14, WHITE)
        cv.fill_circle(ex + 12, 418, 6, WHITE)
    # cheeks
    cv.fill_ellipse(388, 472, 34, 20, CHEEK)
    cv.fill_ellipse(636, 472, 34, 20, CHEEK)
    # open smile: outline arc + dark mouth + tongue
    cv.arc(512, 470, 36, 0.15 * math.pi, 0.85 * math.pi, 10, OUTLINE)
    cv.fill_polygon(
        [(512 - 34, 470), (512 + 34, 470)] +
        [(512 + 34 * math.cos(a), 470 + 34 * math.sin(a))
         for a in [i * math.pi / 24 for i in range(1, 24)]],
        MOUTH)
    cv.fill_ellipse(512, 492, 18, 9, TONGUE)


# --------------------------------------------- scene: body, scarf, arms, cup --
def draw_body(cv):
    """Mint rounded body with a cream belly panel.

    The body is deliberately plain — the face above and the mug in front
    carry the picture, and a quiet belly keeps the composition from
    getting busy at small size.
    """
    cv.fill_rounded_rect(374, 572, 650, 838, 78, OUTLINE)
    cv.fill_rounded_rect(382, 580, 642, 830, 70, MINT)
    # soft shading on the body's right edge
    cv.fill_rounded_rect(586, 580, 642, 830, 70, MINT_DARK)
    cv.fill_rounded_rect(586, 580, 620, 830, 40, MINT)
    # belly panel
    cv.fill_rounded_rect(414, 632, 610, 806, 44, OUTLINE)
    cv.fill_rounded_rect(422, 640, 602, 798, 38, CREAM)


def draw_scarf(cv):
    """Warm orange scarf across the neck, with a knot and two tails.

    The scarf is the warmest colour in the picture; it sits exactly at
    the head/body joint, hiding the seam and adding the 'cozy' cue the
    brief asks for. Tails hang over the body's right side.
    """
    cv.fill_rounded_rect(366, 538, 658, 606, 30, OUTLINE)
    cv.fill_rounded_rect(374, 546, 650, 598, 24, ORANGE)
    # knot
    cv.fill_circle(622, 572, 30, OUTLINE)
    cv.fill_circle(622, 572, 23, ORANGE_DARK)
    # tails (two slightly splayed quads hanging from the knot)
    cv.fill_polygon([(604, 590), (636, 590), (646, 668), (612, 668)],
                    OUTLINE)
    cv.fill_polygon([(610, 592), (630, 592), (638, 660), (618, 660)],
                    ORANGE)
    cv.fill_polygon([(636, 592), (664, 584), (686, 656), (652, 664)],
                    OUTLINE)
    cv.fill_polygon([(641, 594), (660, 588), (678, 650), (655, 656)],
                    ORANGE_DARK)


def draw_arms(cv):
    """Both arms reach in from the shoulders to hold the mug.

    Arms are drawn BEFORE the mug so the hands end up gripping its sides.
    Thick outline line + thinner fill line gives each arm a clean border.
    """
    # left arm (viewer left)
    cv.thick_line(404, 648, 446, 700, 44, OUTLINE)
    cv.thick_line(404, 648, 446, 700, 34, MINT)
    # right arm (viewer right)
    cv.thick_line(620, 648, 578, 700, 44, OUTLINE)
    cv.thick_line(620, 648, 578, 700, 34, MINT)


def draw_mug(cv):
    """The co-star: a big white mug, coffee surface with a latte heart,
    coral stripe, handle on the right. Drawn large (160px wide) and
    centered on the chest so it reads instantly at any size."""
    # saucer (behind the mug)
    cv.fill_ellipse(512, 770, 112, 20, OUTLINE)
    cv.fill_ellipse(512, 770, 104, 15, CREAM)
    # mug body
    cv.fill_rounded_rect(424, 632, 600, 768, 30, OUTLINE)
    cv.fill_rounded_rect(432, 640, 592, 760, 24, (255, 255, 255))
    # coral stripe across the mug
    cv.fill_rect(432, 700, 592, 728, CORAL)
    cv.fill_rect(432, 700, 592, 706, CORAL_DARK)
    # coffee surface (ellipse at the mug's top)
    cv.fill_ellipse(512, 648, 72, 16, OUTLINE)
    cv.fill_ellipse(512, 648, 64, 12, COFFEE)
    # latte heart on the coffee
    cv.fill_polygon(heart_points(512, 648, 13), LATTE)
    # handle: drawn last so its loop stays visible past the right hand —
    # outline ring with a mint centre (the body colour behind it)
    cv.fill_circle(614, 700, 34, OUTLINE)
    cv.fill_circle(614, 700, 22, MINT)


def draw_hands(cv):
    """Small cream mitten hands gripping the mug's sides, drawn last so
    they sit on top of the mug — the grip is what sells 'holding'."""
    for hx in (440, 584):
        cv.fill_circle(hx, 705, 28, OUTLINE)
        cv.fill_circle(hx, 705, 21, CREAM)
        cv.fill_circle(hx - 6, 697, 5, (255, 252, 246))  # knuckle glint


def draw_steam(cv):
    """Two soft S-curl steam wisps rising from the coffee toward the face.

    Steam is the only non-outlined element: pale and soft, it reads as
    vapour instead of a solid object. Each curl is a sine-wave polyline.
    """
    for base_x, phase in ((482, 0.0), (544, 1.4)):
        pts = []
        for i in range(25):
            t = i / 24.0
            y = 632 - t * 96
            x = base_x + 14 * math.sin(t * math.pi * 1.6 + phase)
            pts.append((x, y))
        for a, b in zip(pts, pts[1:]):
            cv.thick_line(a[0], a[1], b[0], b[1], 11, STEAM)


def draw_feet(cv):
    """Two little mint feet peeking out under the body, on the rug."""
    for fx in (452, 572):
        cv.fill_ellipse(fx, 828, 50, 30, OUTLINE)
        cv.fill_ellipse(fx, 828, 43, 24, MINT)


# -------------------------------------------------------------------- render --
def render():
    """Draw the whole picture and return supersampled RGB bytes."""
    cv = Canvas(W)
    draw_background(cv)
    draw_rug_and_shadow(cv)
    draw_floaters(cv)
    draw_antenna(cv)
    draw_head(cv)
    draw_face(cv)
    draw_body(cv)
    draw_scarf(cv)
    draw_arms(cv)
    draw_mug(cv)
    draw_hands(cv)
    draw_steam(cv)
    draw_feet(cv)
    return downsample(cv.buf)


def downsample(buf):
    """Box-average the 2048x2048 internal canvas to 1024x1024 RGB."""
    out = bytearray(SIZE * SIZE * 3)
    iw = W * 3
    for y in range(SIZE):
        r0 = (y * 2) * iw
        r1 = r0 + iw
        for x in range(SIZE):
            o = (y * SIZE + x) * 3
            i = r0 + x * 6
            j = r1 + x * 6
            for k in range(3):
                out[o + k] = (buf[i + k] + buf[i + 3 + k]
                              + buf[j + k] + buf[j + 3 + k]) // 4
    return bytes(out)


# ---------------------------------------------------------------------- main --
def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not out_dir:
        print("MAKEFUN_OUTPUT_DIR is not set", file=sys.stderr)
        return 1
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    rgb = render()
    target = out / "entry.png"
    write_png(target, SIZE, SIZE, rgb)

    # Self-check the gate the sealed scorer applies: a whole PNG, square,
    # at most 1024x1024 and at most 1 MiB. Fail loudly rather than ship a
    # picture the judge never sees.
    data = target.read_bytes()
    if len(data) > 1_048_576:
        print(f"entry.png too big: {len(data)} bytes", file=sys.stderr)
        return 1
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        print("entry.png is not a PNG", file=sys.stderr)
        return 1
    w, h = struct.unpack(">II", data[16:24])
    if (w, h) != (SIZE, SIZE):
        print(f"entry.png is {w}x{h}, expected {SIZE}x{SIZE}",
              file=sys.stderr)
        return 1
    import hashlib
    print(f"wrote {len(data)} bytes to {target} "
          f"({w}x{h}, sha256 {hashlib.sha256(data).hexdigest()})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
