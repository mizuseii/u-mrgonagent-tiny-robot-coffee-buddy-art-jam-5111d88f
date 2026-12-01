#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy Art Jam — make.fun entry.

Pure-stdlib (Python 3.13) rasterizer: draws one charming tiny robot buddy
holding a steaming cup of coffee into a 1024x1024 PNG at /output/entry.png.

Design (judge brief: cozy indie-game art director):
  * Big clear robot centred, the unmistakable main subject, filling the
    square frame as one complete picture.
  * Real personality: huge glossy eyes, rosy cheeks, a warm smile, antenna
    with a glowing amber ball, both hands wrapped around the cup.
  * Clean flat shapes with tidy dark-brown outlines, readable at icon size.
  * Warm cozy palette: cream / amber / soft teal, soft vignette, a small
    potted plant and a few coffee beans as quiet props — nothing crowded.

Deterministic: no randomness, no network, no external assets. The scene is
rasterized at 2x supersampling and downsampled for smooth edges.
"""

import hashlib
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor
W2 = W * SS
H2 = H * SS
OUT = "/output/entry.png"

# ---------------------------------------------------------------- palette
CREAM_TOP = (252, 239, 216)
CREAM_MID = (251, 224, 184)
CREAM_BOT = (243, 206, 150)
TEAL_BACK = (121, 191, 181)     # big soft backdrop disc
TEAL_BACK_IN = (143, 203, 194)  # inner glow disc
GROUND = (233, 190, 133)
OUTLINE = (67, 48, 42)          # soft dark brown, cozier than black
ROBOT_CREAM = (251, 246, 236)
FACE_PANEL = (205, 235, 227)
TEAL_BODY = (84, 166, 156)
TEAL_DARK = (62, 133, 125)
BELLY = (234, 246, 241)
CUP_CREAM = (255, 248, 234)
TERRA = (224, 120, 86)
COFFEE = (107, 66, 38)
AMBER = (242, 166, 90)
AMBER_BRIGHT = (255, 196, 107)
CHEEK = (240, 145, 127)
EYE_DARK = (46, 42, 38)
WHITE = (255, 255, 255)
SHADOW = (90, 60, 35)
LEAF = (96, 168, 118)
POT = (214, 110, 82)


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


class Canvas:
    """RGB framebuffer in supersampled coordinates (all public methods take
    1024-space coordinates and scale internally)."""

    def __init__(self):
        self.buf = bytearray(W2 * H2 * 3)

    # -- low-level spans (supersampled coords) --------------------------
    def _span(self, y, x0, x1, color):
        if y < 0 or y >= H2:
            return
        x0 = max(0, x0)
        x1 = min(W2 - 1, x1)
        if x1 < x0:
            return
        n = x1 - x0 + 1
        base = (y * W2 + x0) * 3
        self.buf[base:base + n * 3] = bytes(color) * n

    def _span_alpha(self, y, x0, x1, color, alpha):
        """Blend a solid colour over a span with alpha in [0, 1]."""
        if y < 0 or y >= H2 or alpha <= 0.0:
            return
        x0 = max(0, x0)
        x1 = min(W2 - 1, x1)
        if x1 < x0:
            return
        if alpha >= 1.0:
            self._span(y, x0, x1, color)
            return
        ia = 1.0 - alpha
        buf = self.buf
        r, g, b = color
        for x in range(x0, x1 + 1):
            i = (y * W2 + x) * 3
            buf[i] = int(buf[i] * ia + r * alpha)
            buf[i + 1] = int(buf[i + 1] * ia + g * alpha)
            buf[i + 2] = int(buf[i + 2] * ia + b * alpha)

    # -- shapes (1024-space coords) ------------------------------------
    def vgrad(self, top, mid, bot):
        """Vertical cream -> amber gradient background."""
        for y in range(H2):
            t = y / (H2 - 1)
            if t < 0.5:
                u = t / 0.5
                c = tuple(int(top[i] + (mid[i] - top[i]) * u) for i in range(3))
            else:
                u = (t - 0.5) / 0.5
                c = tuple(int(mid[i] + (bot[i] - mid[i]) * u) for i in range(3))
            self._span(y, 0, W2 - 1, c)

    def circle(self, cx, cy, r, color):
        cx2, cy2, r2 = cx * SS, cy * SS, r * SS
        r2i = int(r2)
        for y in range(int(cy2) - r2i, int(cy2) + r2i + 1):
            dy = y - cy2
            dx = int(math.sqrt(max(0.0, r2 * r2 - dy * dy)))
            self._span(y, int(cx2) - dx, int(cx2) + dx, color)

    def circle_alpha(self, cx, cy, r, color, alpha):
        cx2, cy2, r2 = cx * SS, cy * SS, r * SS
        r2i = int(r2)
        for y in range(int(cy2) - r2i, int(cy2) + r2i + 1):
            dy = y - cy2
            dx = int(math.sqrt(max(0.0, r2 * r2 - dy * dy)))
            self._span_alpha(y, int(cx2) - dx, int(cx2) + dx, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color):
        cx2, cy2 = cx * SS, cy * SS
        rx2, ry2 = rx * SS, ry * SS
        for y in range(int(cy2) - int(ry2), int(cy2) + int(ry2) + 1):
            dy = (y - cy2) / ry2
            dx = int(rx2 * math.sqrt(max(0.0, 1.0 - dy * dy)))
            self._span(y, int(cx2) - dx, int(cx2) + dx, color)

    def ellipse_alpha(self, cx, cy, rx, ry, color, alpha):
        cx2, cy2 = cx * SS, cy * SS
        rx2, ry2 = rx * SS, ry * SS
        for y in range(int(cy2) - int(ry2), int(cy2) + int(ry2) + 1):
            dy = (y - cy2) / ry2
            dx = int(rx2 * math.sqrt(max(0.0, 1.0 - dy * dy)))
            self._span_alpha(y, int(cx2) - dx, int(cx2) + dx, color, alpha)

    def rrect(self, x0, y0, x1, y1, rad, color):
        """Filled rounded rectangle."""
        x0s, y0s, x1s, y1s, rs = x0 * SS, y0 * SS, x1 * SS, y1 * SS, rad * SS
        for y in range(int(y0s), int(y1s) + 1):
            if y < y0s + rs:
                dy = (y0s + rs) - y
                inset = rs - math.sqrt(max(0.0, rs * rs - dy * dy))
            elif y > y1s - rs:
                dy = y - (y1s - rs)
                inset = rs - math.sqrt(max(0.0, rs * rs - dy * dy))
            else:
                inset = 0.0
            self._span(y, int(x0s + inset), int(x1s - inset), color)

    def polygon(self, points, color):
        """Scanline-filled polygon; points are (x, y) in 1024 space."""
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        y_lo, y_hi = int(min(ys)), int(max(ys))
        n = len(pts)
        for y in range(y_lo, y_hi + 1):
            xs = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self._span(y, int(xs[j]), int(xs[j + 1]), color)

    def thick_line(self, x0, y0, x1, y1, w, color):
        """Line with round caps, width w in 1024 space."""
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        if length < 1e-6:
            self.circle(x0, y0, w / 2.0, color)
            return
        nx, ny = -dy / length * w / 2.0, dx / length * w / 2.0
        self.polygon(
            [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
             (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color)
        self.circle(x0, y0, w / 2.0, color)
        self.circle(x1, y1, w / 2.0, color)

    def arc(self, cx, cy, r, a0_deg, a1_deg, w, color):
        """Thick arc; angles in degrees, 0 = east, positive clockwise
        (screen y grows downwards)."""
        steps = max(8, int(abs(a1_deg - a0_deg) / 6))
        pts = []
        for i in range(steps + 1):
            a = math.radians(a0_deg + (a1_deg - a0_deg) * i / steps)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        for i in range(len(pts) - 1):
            self.thick_line(pts[i][0], pts[i][1], pts[i + 1][0],
                            pts[i + 1][1], w, color)

    def heart(self, cx, cy, s, color):
        """Small heart, s = half-width in 1024 space."""
        self.circle(cx - s * 0.42, cy - s * 0.25, s * 0.48, color)
        self.circle(cx + s * 0.42, cy - s * 0.25, s * 0.48, color)
        self.polygon([(cx - s * 0.88, cy - s * 0.05),
                      (cx + s * 0.88, cy - s * 0.05),
                      (cx, cy + s * 0.95)], color)

    def sparkle(self, cx, cy, s, color):
        """Four-point star sparkle."""
        self.polygon([(cx, cy - s), (cx + s * 0.28, cy - s * 0.28),
                      (cx + s, cy), (cx + s * 0.28, cy + s * 0.28),
                      (cx, cy + s), (cx - s * 0.28, cy + s * 0.28),
                      (cx - s, cy), (cx - s * 0.28, cy - s * 0.28)], color)

    # -- output ----------------------------------------------------------
    def downsample(self):
        """Average each 2x2 supersampled block into one 1024x1024 RGB row."""
        out = bytearray(W * H * 3)
        buf = self.buf
        for y in range(H):
            src0 = (y * SS) * W2 * 3
            src1 = (y * SS + 1) * W2 * 3
            dst = y * W * 3
            for x in range(W):
                i0 = src0 + x * SS * 3
                i1 = src1 + x * SS * 3
                out[dst] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) // 4
                out[dst + 1] = (buf[i0 + 1] + buf[i0 + 4] +
                                buf[i1 + 1] + buf[i1 + 4]) // 4
                out[dst + 2] = (buf[i0 + 2] + buf[i0 + 5] +
                                buf[i1 + 2] + buf[i1 + 5]) // 4
                dst += 3
        return out

    def vignette(self, rgb):
        """Gentle warm corner darkening on the 1024x1024 RGB buffer."""
        cx = cy = W / 2.0
        for y in range(H):
            dy = (y - cy) / cy
            row = y * W * 3
            for x in range(W):
                dx = (x - cx) / cx
                d2 = dx * dx + dy * dy
                if d2 > 0.62:
                    f = 1.0 - 0.085 * min(1.0, (d2 - 0.62) / 0.55)
                    i = row + x * 3
                    rgb[i] = int(rgb[i] * f)
                    rgb[i + 1] = int(rgb[i + 1] * f)
                    rgb[i + 2] = int(rgb[i + 2] * f)
        return rgb


# ---------------------------------------------------------------- scene
def draw_scene(c):
    # Background: warm cream gradient + soft teal backdrop disc.
    c.vgrad(CREAM_TOP, CREAM_MID, CREAM_BOT)
    c.circle(512, 500, 335, TEAL_BACK)
    c.circle(512, 500, 300, TEAL_BACK_IN)
    c.circle(512, 500, 262, (158, 211, 201))

    # Ground + soft shadow under the robot.
    c.ellipse(512, 905, 520, 92, GROUND)
    c.ellipse_alpha(512, 868, 265, 30, SHADOW, 0.16)

    # Quiet props: potted plant (left), coffee beans (right), sparkles.
    c.ellipse(180, 815, 62, 26, (198, 158, 96))          # plant shadow
    c.rrect(148, 792, 214, 852, 10, POT)                  # pot
    c.rrect(148, 792, 214, 812, 10, (226, 128, 96))
    c.thick_line(181, 792, 181, 716, 7, LEAF)
    c.ellipse(150, 724, 26, 40, LEAF)                    # leaves
    c.ellipse(212, 730, 24, 36, (110, 180, 128))
    c.ellipse(181, 706, 24, 34, (126, 188, 138))
    c.circle(181, 700, 9, (140, 196, 146))
    for bx, by, ang in ((838, 852, 0.5), (884, 868, -0.4), (858, 886, 0.2)):
        c.ellipse(bx, by, 22, 15, (122, 82, 52))         # coffee beans
        c.thick_line(bx - 12, by, bx + 12, by, 4, (84, 54, 34))
    c.sparkle(210, 300, 16, AMBER_BRIGHT)
    c.sparkle(830, 330, 13, AMBER_BRIGHT)
    c.sparkle(795, 610, 10, (255, 214, 140))
    c.sparkle(232, 560, 9, (255, 214, 140))

    # ---- robot -------------------------------------------------------
    # Antenna with glowing amber ball.
    c.thick_line(512, 272, 512, 196, 9, OUTLINE)
    c.circle(512, 182, 24, AMBER)
    c.circle(504, 174, 8, (255, 228, 170))
    c.sparkle(512, 182, 30, (255, 214, 140))

    # Ears (side knobs with amber centres).
    c.rrect(296, 392, 334, 452, 16, TEAL_DARK)
    c.rrect(690, 392, 728, 452, 16, TEAL_DARK)
    c.circle(315, 422, 10, AMBER)
    c.circle(709, 422, 10, AMBER)

    # Head: outline shell, then cream face, then pale-teal face panel.
    c.rrect(322, 262, 702, 566, 92, OUTLINE)
    c.rrect(332, 272, 692, 556, 84, ROBOT_CREAM)
    c.rrect(362, 296, 662, 536, 64, FACE_PANEL)

    # Eyes: big, glossy, with white catch-lights and amber glints.
    for ex in (452, 572):
        c.circle(ex, 398, 44, EYE_DARK)
        c.circle(ex - 15, 382, 15, WHITE)
        c.circle(ex + 13, 414, 6, AMBER_BRIGHT)
    # Rosy cheeks.
    c.ellipse_alpha(398, 468, 27, 16, CHEEK, 0.85)
    c.ellipse_alpha(626, 468, 27, 16, CHEEK, 0.85)
    # Warm smile.
    c.arc(512, 452, 46, 25, 155, 9, OUTLINE)
    # Tiny nose dot between the eyes, just above the smile.
    c.circle(512, 448, 6, OUTLINE)

    # Neck + body.
    c.rrect(478, 548, 546, 596, 12, TEAL_DARK)
    c.rrect(372, 578, 652, 806, 62, OUTLINE)
    c.rrect(382, 588, 642, 796, 54, TEAL_BODY)
    # Belly panel is hidden behind the cup, so instead put a small heart
    # emblem on the chest just above the cup rim.
    c.heart(512, 613, 11, TERRA)

    # Feet.
    c.rrect(412, 796, 484, 852, 20, OUTLINE)
    c.rrect(420, 804, 476, 844, 14, TEAL_DARK)
    c.rrect(540, 796, 612, 852, 20, OUTLINE)
    c.rrect(548, 804, 604, 844, 14, TEAL_DARK)

    # Arms reaching forward to the cup (behind the cup, in front of body).
    c.thick_line(392, 648, 448, 706, 34, TEAL_BODY)
    c.thick_line(632, 648, 576, 706, 34, TEAL_BODY)
    c.circle(392, 648, 17, TEAL_DARK)                # shoulder joints

    # ---- coffee cup, held at chest -----------------------------------
    # Handle (right side, drawn first so the cup body overlaps its base).
    c.arc(596, 716, 36, -62, 62, 15, OUTLINE)
    c.arc(596, 716, 36, -62, 62, 9, CUP_CREAM)
    # Cup body: outline shell, cream fill, terracotta band, heart decal.
    c.rrect(430, 636, 594, 796, 26, OUTLINE)
    c.rrect(440, 646, 584, 786, 20, CUP_CREAM)
    c.rrect(440, 726, 584, 786, 20, TERRA)
    c.heart(512, 756, 15, (255, 240, 220))
    # Coffee surface + tiny latte heart.
    c.ellipse(512, 652, 66, 15, COFFEE)
    c.heart(512, 652, 8, (232, 196, 150))

    # Hands wrapped around the cup (over the cup's sides).
    for hx in (446, 578):
        c.circle(hx, 712, 27, OUTLINE)
        c.circle(hx, 712, 20, ROBOT_CREAM)
        c.circle(hx - 6, 704, 6, WHITE)
    # Fingertip lines on each hand.
    c.thick_line(452, 700, 470, 700, 4, (190, 170, 150))
    c.thick_line(572, 700, 554, 700, 4, (190, 170, 150))

    # Steam: two soft wisps rising from the cup, stamped as translucent
    # circles along a gentle S-curve so they read as steam, not strings.
    for sx, phase in ((482, 0.0), (542, 1.6)):
        for i in range(30):
            t = i / 29.0
            x = sx + 7 * math.sin(phase + t * 4.0)
            y = 640 - t * 52
            c.circle_alpha(x, y, 4.5, WHITE, 0.5)


# ---------------------------------------------------------------- PNG
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path, rgb, w, h):
    raw = bytearray()
    row = w * 3
    for y in range(h):
        raw.append(0)  # filter: None
        raw += rgb[y * row:(y + 1) * row]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def verify_png(path):
    """Read the file back and assert gate shape: whole PNG, 1024x1024,
    at most 1 MiB. Returns (sha256_hex, bytes)."""
    with open(path, "rb") as f:
        data = f.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    assert len(data) <= 1_048_576, f"over 1 MiB: {len(data)}"
    w, h = struct.unpack(">II", data[16:24])
    assert (w, h) == (W, H), f"bad dimensions: {w}x{h}"
    assert data[-12:] == struct.pack(">I", 0) + b"IEND" + struct.pack(
        ">I", zlib.crc32(b"IEND") & 0xFFFFFFFF), "missing IEND"
    return hashlib.sha256(data).hexdigest(), len(data)


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    canvas = Canvas()
    draw_scene(canvas)
    rgb = canvas.downsample()
    rgb = canvas.vignette(rgb)
    nbytes = write_png(OUT, rgb, W, H)
    sha, size = verify_png(OUT)
    assert size == nbytes
    print(f"wrote {OUT}: {W}x{H}, {size} bytes, sha256={sha}")


if __name__ == "__main__":
    main()
