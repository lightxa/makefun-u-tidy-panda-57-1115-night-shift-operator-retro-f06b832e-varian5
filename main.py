#!/usr/bin/env python3
"""Night Operator Lighthouse - retro-futuristic mission patch.

Pure stdlib, deterministic, no network. Draws one 1024x1024 PNG:
a bold striped lighthouse sweeping twin beams across a star field,
an orbit ring circling the tower, scalloped waves at its base, and
crisp arc lettering, all inside a thick mission-patch ring.
Rendered at 2x and box-downsampled for clean edges.
Output: /output/entry.png, falling back to ./entry.png.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
CW, CH = W * SS, H * SS

GROUND = (5, 9, 22)
NAVY = (10, 24, 52)
NAVY2 = (14, 38, 74)
SKY_LO = (16, 70, 92)
CREAM = (250, 238, 205)
PAPER = (255, 248, 226)
ORANGE = (242, 101, 34)
RED = (206, 52, 44)
AMBER = (252, 183, 49)
BEAM = (252, 214, 120)
TEAL = (24, 190, 178)
TEAL_D = (10, 110, 116)
INK = (6, 14, 32)
CYAN = (140, 240, 235)

buf = bytearray(bytes(GROUND) * (CW * CH))


def _span(y, x0, x1, col, alpha=1.0):
    if y < 0 or y >= CH:
        return
    x0 = max(0, int(round(x0)))
    x1 = min(CW - 1, int(round(x1)))
    if x1 < x0:
        return
    base = (y * CW + x0) * 3
    if alpha >= 1.0:
        buf[base:base + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)
    else:
        r, g, b = col
        ia = 1.0 - alpha
        for i in range(base, base + (x1 - x0 + 1) * 3, 3):
            buf[i] = int(r * alpha + buf[i] * ia)
            buf[i + 1] = int(g * alpha + buf[i + 1] * ia)
            buf[i + 2] = int(b * alpha + buf[i + 2] * ia)


def circle(cx, cy, r, col, alpha=1.0):
    cx, cy, r = cx * SS, cy * SS, r * SS
    for y in range(int(cy - r), int(cy + r) + 1):
        dy = y - cy
        if abs(dy) > r:
            continue
        dx = math.sqrt(r * r - dy * dy)
        _span(y, cx - dx, cx + dx, col, alpha)


def annulus(cx, cy, r_out, r_in, col):
    cx, cy = cx * SS, cy * SS
    ro, ri = r_out * SS, r_in * SS
    for y in range(int(cy - ro), int(cy + ro) + 1):
        dy = y - cy
        if abs(dy) > ro:
            continue
        dxo = math.sqrt(ro * ro - dy * dy)
        if abs(dy) < ri:
            dxi = math.sqrt(ri * ri - dy * dy)
            _span(y, cx - dxo, cx - dxi, col)
            _span(y, cx + dxi, cx + dxo, col)
        else:
            _span(y, cx - dxo, cx + dxo, col)


def polygon(points, col, alpha=1.0):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    n = len(pts)
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, xs[i], xs[i + 1], col, alpha)


def rect(x0, y0, x1, y1, col, alpha=1.0):
    polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], col, alpha)


def thick_line(x0, y0, x1, y1, width, col, alpha=1.0):
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * width / 2, dx / ln * width / 2
    polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
             (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], col, alpha)
    circle(x0, y0, width / 2, col, alpha)
    circle(x1, y1, width / 2, col, alpha)


def sparkle(cx, cy, r, col):
    polygon([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22),
             (cx + r, cy), (cx + r * 0.22, cy + r * 0.22),
             (cx, cy + r), (cx - r * 0.22, cy + r * 0.22),
             (cx - r, cy), (cx - r * 0.22, cy - r * 0.22)], col)


# Chunky 5x7 block font, only the letters the patch needs.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
}


def arc_text(text, cx, cy, radius, center_deg, span_deg, cell, col, flip):
    """Block letters set along a circular arc, readable top or bottom."""
    n = len(text)
    for idx, ch in enumerate(text):
        if ch == " ":
            continue
        t = 0.0 if n == 1 else idx / (n - 1) - 0.5
        ang = math.radians(center_deg + (t * span_deg if not flip
                                         else -t * span_deg))
        gx = cx + radius * math.cos(ang)
        gy = cy + radius * math.sin(ang)
        # Letter frame: u runs along reading direction, v points outward
        # on top, inward on the bottom so bottom text stays upright.
        if not flip:
            ux, uy = -math.sin(ang), math.cos(ang)
            vx, vy = math.cos(ang), math.sin(ang)
        else:
            ux, uy = math.sin(ang), -math.cos(ang)
            vx, vy = -math.cos(ang), -math.sin(ang)
        if ch == "N":
            # Stroke-drawn N: the block diagonal merges into an M at
            # patch size, so draw the three strokes directly.
            def pt(lx, ly):
                return (gx + ux * lx + vx * ly, gy + uy * lx + vy * ly)
            a = pt(-2 * cell, -3 * cell)
            b = pt(-2 * cell, 3 * cell)
            c = pt(2 * cell, -3 * cell)
            d = pt(2 * cell, 3 * cell)
            thick_line(a[0], a[1], b[0], b[1], cell * 0.95, col)
            thick_line(b[0], b[1], c[0], c[1], cell * 0.95, col)
            thick_line(c[0], c[1], d[0], d[1], cell * 0.95, col)
            continue
        glyph = FONT[ch]
        for row in range(7):
            for col_i in range(5):
                if glyph[row][col_i] != "1":
                    continue
                # Local coords: x across glyph, y down glyph; v is up.
                lx = (col_i - 2) * cell
                ly = (3 - row) * cell
                px = gx + ux * lx + vx * ly
                py = gy + uy * lx + vy * ly
                half = cell * 0.50
                corners = []
                for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    corners.append((px + ux * half * sx + vx * half * sy,
                                    py + uy * half * sx + vy * half * sy))
                polygon(corners, col)


def orbit_arc(cx, cy, rx, ry, tilt_deg, a0, a1, width, col):
    tilt = math.radians(tilt_deg)
    steps = 220
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        x = cx + ex * math.cos(tilt) - ey * math.sin(tilt)
        y = cy + ex * math.sin(tilt) + ey * math.cos(tilt)
        if prev is not None:
            thick_line(prev[0], prev[1], x, y, width, col)
        prev = (x, y)


def draw():
    cx = cy = 512.0

    # Patch body: cream rim, orange pinstripe, navy lettering band.
    circle(cx, cy, 478, CREAM)
    circle(cx, cy, 462, ORANGE)
    circle(cx, cy, 448, NAVY)

    # Inner sky: stacked retro bands, deep navy down to teal horizon.
    circle(cx, cy, 356, NAVY2)
    # Horizontal banding clipped by the inner disc, drawn as chords.
    for top, col in ((512, NAVY2), (600, (15, 46, 84)),
                     (680, (15, 56, 94)), (750, SKY_LO)):
        r = 356
        for yy in range(top, 512 + r):
            dy = yy - 512
            if abs(dy) >= r:
                continue
            dx = math.sqrt(r * r - dy * dy)
            _span(yy * SS, (512 - dx) * SS, (512 + dx) * SS, col)
            _span(yy * SS + 1, (512 - dx) * SS, (512 + dx) * SS, col)

    # Stars: a few bold sparkles and plain dots, kept sparse.
    for sx, sy, sr, scol in ((300, 300, 26, CREAM), (716, 268, 30, CREAM),
                             (770, 430, 20, CYAN), (252, 470, 18, CYAN),
                             (640, 196, 18, CREAM), (388, 210, 16, CYAN)):
        sparkle(sx, sy, sr, scol)
    for sx, sy in ((340, 392), (688, 360), (806, 540), (218, 580),
                   (452, 182), (584, 238), (756, 620), (276, 660)):
        circle(sx, sy, 7, CREAM)

    # Twin sweeping beams from the lamp, translucent retro wedges.
    lamp_x, lamp_y = 512, 332
    polygon([(lamp_x, lamp_y), (176, 216), (176, 420)], BEAM, alpha=0.82)
    polygon([(lamp_x, lamp_y), (848, 216), (848, 420)], BEAM, alpha=0.82)
    polygon([(lamp_x, lamp_y), (176, 272), (176, 372)], PAPER, alpha=0.55)
    polygon([(lamp_x, lamp_y), (848, 272), (848, 372)], PAPER, alpha=0.55)

    # Orbit ring behind the tower.
    orbit_arc(cx, 540, 330, 118, -16, 0, 360, 13, TEAL)

    # Lighthouse tower: tapered, bold cream and orange stripes.
    top_y, base_y = 402, 792
    top_hw, base_hw = 58, 96
    stripes = [CREAM, ORANGE, CREAM, ORANGE, CREAM, ORANGE]
    seg = (base_y - top_y) / len(stripes)
    for i, col in enumerate(stripes):
        y0 = top_y + i * seg
        y1 = y0 + seg + 1
        hw0 = top_hw + (base_hw - top_hw) * (y0 - top_y) / (base_y - top_y)
        hw1 = top_hw + (base_hw - top_hw) * (y1 - top_y) / (base_y - top_y)
        polygon([(cx - hw0, y0), (cx + hw0, y0),
                 (cx + hw1, y1), (cx - hw1, y1)], col)
    # Tower outline edges for silhouette punch.
    thick_line(cx - top_hw, top_y, cx - base_hw, base_y, 9, INK)
    thick_line(cx + top_hw, top_y, cx + base_hw, base_y, 9, INK)

    # Door and one lit window.
    polygon([(cx - 26, base_y), (cx - 26, 716), (cx, 692),
             (cx + 26, 716), (cx + 26, base_y)], INK)
    circle(cx, 716, 26, INK)
    rect(cx - 15, 556, cx + 15, 606, INK)
    rect(cx - 9, 562, cx + 9, 600, AMBER)

    # Gallery deck, lamp room, dome roof and finial.
    rect(cx - 86, 378, cx + 86, 404, INK)
    rect(cx - 86, 378, cx + 86, 388, TEAL)
    for bx in range(-72, 73, 24):
        rect(cx + bx - 4, 352, cx + bx + 4, 380, INK)
    rect(cx - 52, 292, cx + 52, 380, INK)
    rect(cx - 42, 302, cx + 42, 372, AMBER)
    circle(lamp_x, lamp_y, 30, PAPER)
    circle(lamp_x, lamp_y, 17, AMBER)
    for mx in (-21, 0, 21):
        rect(cx + mx - 4, 302, cx + mx + 4, 372, INK)
    polygon([(cx - 68, 296), (cx + 68, 296), (cx + 34, 248),
             (cx - 34, 248)], RED)
    rect(cx - 68, 288, cx + 68, 300, INK)
    thick_line(cx, 248, cx, 222, 9, INK)
    circle(cx, 214, 13, ORANGE)

    # Orbit ring front arc crossing the tower base, with a satellite.
    orbit_arc(cx, 540, 330, 118, -16, 18, 168, 13, TEAL)
    sat_x, sat_y = 784, 452
    rect(sat_x - 52, sat_y - 13, sat_x - 20, sat_y + 13, TEAL_D)
    rect(sat_x + 20, sat_y - 13, sat_x + 52, sat_y + 13, TEAL_D)
    circle(sat_x, sat_y, 21, CREAM)
    circle(sat_x, sat_y, 9, ORANGE)

    # Scalloped waves and foam at the base.
    for i, wx in enumerate(range(196, 860, 74)):
        col = TEAL_D if i % 2 == 0 else TEAL
        circle(wx, 828, 52, col)
    rect(160, 828, 864, 872, TEAL_D)
    for wx in range(232, 840, 74):
        thick_line(wx - 26, 806, wx + 4, 790, 9, CREAM)
        thick_line(wx + 4, 790, wx + 32, 806, 9, CREAM)
    # Rocky plinth under the tower.
    polygon([(cx - 150, 852), (cx - 104, 786), (cx + 104, 786),
             (cx + 150, 852)], INK)
    polygon([(cx - 104, 786), (cx + 104, 786), (cx + 122, 820),
             (cx - 122, 820)], (24, 42, 72))

    # Mask everything outside the patch rim back to the ground.
    for yy in range(H):
        dy = yy - 512
        if abs(dy) >= 478:
            _span(yy * SS, 0, CW - 1, GROUND)
            _span(yy * SS + 1, 0, CW - 1, GROUND)
        else:
            dx = math.sqrt(478 * 478 - dy * dy)
            _span(yy * SS, 0, (512 - dx) * SS, GROUND)
            _span(yy * SS, (512 + dx) * SS, CW - 1, GROUND)
            _span(yy * SS + 1, 0, (512 - dx) * SS, GROUND)
            _span(yy * SS + 1, (512 + dx) * SS, CW - 1, GROUND)

    # Redraw the lettering band cleanly over any scene spill.
    annulus(cx, cy, 448, 356, NAVY)
    annulus(cx, cy, 462, 448, ORANGE)
    annulus(cx, cy, 478, 462, CREAM)
    annulus(cx, cy, 364, 356, CREAM)

    # Arc lettering, large and crisp.
    arc_text("NIGHT SHIFT", cx, cy, 404, -90, 104, 8.6, CREAM, flip=False)
    arc_text("OPERATOR", cx, cy, 404, 90, 84, 8.6, AMBER, flip=True)
    # Side separator stars in the band.
    sparkle(cx - 404, cy, 24, ORANGE)
    sparkle(cx + 404, cy, 24, ORANGE)


def write_png(path):
    # Box-downsample 2x to 1024x1024.
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        row0 = (2 * y) * CW * 3
        row1 = (2 * y + 1) * CW * 3
        for x in range(W):
            i0 = row0 + 2 * x * 3
            i1 = row1 + 2 * x * 3
            raw.append((buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2)
            raw.append((buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1]
                        + buf[i1 + 4]) >> 2)
            raw.append((buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2]
                        + buf[i1 + 5]) >> 2)

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    draw()
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png(out)
    except OSError:
        out = os.path.join(os.getcwd(), "entry.png")
        size = write_png(out)
    print(f"wrote {out} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
