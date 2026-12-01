"""Generate laser-cut files for the "BANKS TURNS 4" green-fist cake topper.

Two acrylic layers:
  BLACK  - backing silhouette with stakes (cut from black acrylic)
  GREEN  - top layer with detail lines cut out so the black shows through

Outputs EPS (for the laser), SVG (same geometry), and a PNG assembly preview.
All geometry is built in millimetres with y pointing down.
"""

import math
import os
import sys

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
FONT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "LuckiestGuy-Regular.ttf")

LINE_W = 1.8          # width of detail cut-outs in the green layer (mm)
BACK_OFFSET = 4.5     # black border showing around the green (mm)
STAKE_W = 6.0
TARGET_FIST_H = 203.2  # 8 in, fist including stakes
STAKE_LEN = 62.0


# --------------------------------------------------------------------------- helpers
def rbox(x0, y0, x1, y1, r):
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=24)


def capsule(p0, p1, r):
    return LineString([p0, p1]).buffer(r, quad_segs=24)


def ellipse(cx, cy, rx, ry, rot=0):
    e = affinity.scale(Point(0, 0).buffer(1, quad_segs=32), rx, ry)
    e = affinity.rotate(e, rot, origin=(0, 0))
    return affinity.translate(e, cx, cy)


def stroke(pts, w=LINE_W):
    return LineString(pts).buffer(w / 2, cap_style="round", join_style="round")


def taper(pts, w0, w1):
    """A stroke whose width goes from w0 to w1 along the polyline."""
    pieces = []
    n = len(pts)
    for i in range(n - 1):
        a = w0 + (w1 - w0) * i / (n - 1)
        b = w0 + (w1 - w0) * (i + 1) / (n - 1)
        pieces.append(Point(pts[i]).buffer(a / 2).union(Point(pts[i + 1]).buffer(b / 2)).convex_hull)
    return unary_union(pieces)


def arc(cx, cy, r, a0, a1, n=24):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def bezier(p0, p1, p2, n=24):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
            for t in (i / n for i in range(n + 1))]


def polys(geom):
    if geom.is_empty:
        return []
    if isinstance(geom, Polygon):
        return [geom]
    return [g for g in getattr(geom, "geoms", []) if isinstance(g, Polygon)]


def clean(geom, min_area=3.0):
    return MultiPolygon([p for p in polys(geom) if p.area >= min_area])


def stake(cx, top, length, w=STAKE_W):
    tip = 9.0
    return Polygon([(cx - w / 2, top), (cx + w / 2, top), (cx + w / 2, top + length - tip),
                    (cx, top + length), (cx - w / 2, top + length - tip)])


# --------------------------------------------------------------------------- the fist
def build_fist():
    # Layers listed bottom -> top. Each later shape hides the outlines beneath it.
    layers = []
    # hand body + wrist + flared forearm as one shape (no hard ledge at the wrist)
    arm = Polygon([(4, 44), (112, 40), (121, 66), (117, 96), (104, 116), (100, 132), (110, 168),
                   (4, 168), (14, 132), (16, 118), (4, 98)])
    layers.append(arm.buffer(-5).buffer(5, quad_segs=16))

    # knuckle row (proximal phalanges), pinky first so index sits on top
    knuckles = [rbox(88, 30, 120, 66, 13), rbox(61, 20, 93, 62, 14),
                rbox(32, 15, 65, 62, 14), rbox(4, 22, 37, 66, 14)]
    layers += knuckles

    # curled middle phalanges under the knuckles
    curls = [rbox(89, 56, 118, 92, 12), rbox(62, 52, 92, 96, 13),
             rbox(33, 52, 64, 96, 13), rbox(5, 56, 36, 94, 12)]
    layers += curls

    thumb = unary_union([ellipse(17, 104, 19, 21, -10), capsule((16, 104), (64, 88), 16),
                         ellipse(66, 86, 18, 15, -18)]).buffer(-2).buffer(2, quad_segs=16)
    layers.append(thumb)

    silhouette = unary_union(layers).buffer(0.01)

    # visible outline of each layer = its boundary minus everything drawn above it
    lines = []
    for i, shp in enumerate(layers):
        above = unary_union(layers[i + 1:]) if i + 1 < len(layers) else None
        edge = shp.exterior
        if above is not None:
            edge = edge.difference(above.buffer(0.3))
        if not edge.is_empty:
            lines.append(edge.buffer(LINE_W / 2, cap_style="round"))

    # extra drawn details
    # thumbnail
    lines.append(ellipse(70, 84, 8.5, 6.5, -18).exterior.buffer(LINE_W / 2 - 0.15))
    # thumb knuckle crease
    lines.append(taper(bezier((36, 88), (41, 98), (38, 110)), 0.6, LINE_W))
    # knuckle bumps
    for cx, cy in [(20, 34), (48, 27), (77, 32), (104, 42)]:
        lines.append(taper(arc(cx, cy, 7.5, 200, 290), 0.6, LINE_W))
    # joint lines on the curled fingers
    for x0, x1, y in [(96, 110, 78)]:
        lines.append(taper(bezier((x0, y), ((x0 + x1) / 2, y + 3), (x1, y)), 0.6, LINE_W))
    # wrist creases
    lines.append(taper(bezier((30, 128), (60, 136), (92, 126)), 0.6, LINE_W + 0.2))
    lines.append(taper(bezier((44, 135), (60, 139), (76, 134)), 0.4, LINE_W - 0.2))
    # forearm tendons / muscle lines
    lines.append(taper(bezier((26, 140), (20, 154), (22, 166)), 0.5, LINE_W + 0.4))
    lines.append(taper(bezier((94, 140), (100, 154), (98, 166)), 0.5, LINE_W + 0.4))
    lines.append(taper(bezier((58, 146), (55, 156), (60, 167)), 0.5, LINE_W))
    # contour on the pinky edge of the hand
    lines.append(taper(bezier((116, 90), (113, 106), (102, 116)), 0.6, LINE_W))

    detail = unary_union(lines)
    green = clean(silhouette.difference(detail))
    return silhouette, green


def finish_fist():
    silhouette, green = build_fist()
    minx, miny, maxx, maxy = silhouette.bounds
    back = silhouette.buffer(BACK_OFFSET, quad_segs=24)
    bminy, bmaxy = back.bounds[1], back.bounds[3]
    cx = (minx + maxx) / 2
    stakes = [stake(cx - 20, bmaxy - 10, STAKE_LEN + 10), stake(cx + 20, bmaxy - 10, STAKE_LEN + 10)]
    back = unary_union([back] + stakes)
    # scale whole piece so the full height (with stakes) is 8 in
    s = TARGET_FIST_H / (back.bounds[3] - back.bounds[1])
    back = affinity.scale(back, s, s, origin=(0, 0))
    green = affinity.scale(green, s, s, origin=(0, 0))
    return back, green


# --------------------------------------------------------------------------- lettering
class FlatPen(BasePen):
    def __init__(self, glyphset, steps=12):
        super().__init__(glyphset)
        self.contours, self.cur, self.steps = [], [], steps

    def _moveTo(self, p):
        self.cur = [p]

    def _lineTo(self, p):
        self.cur.append(p)

    def _curveToOne(self, p1, p2, p3):
        p0 = self.cur[-1]
        for i in range(1, self.steps + 1):
            t = i / self.steps
            mt = 1 - t
            self.cur.append((mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t ** 3 * p3[0],
                             mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t ** 3 * p3[1]))

    def _qCurveToOne(self, p1, p2):
        p0 = self.cur[-1]
        for i in range(1, self.steps + 1):
            t = i / self.steps
            mt = 1 - t
            self.cur.append((mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
                             mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]))

    def _closePath(self):
        if len(self.cur) > 2:
            self.contours.append(self.cur)
        self.cur = []

    _endPath = _closePath


class Font:
    def __init__(self, path):
        self.tt = TTFont(path)
        self.gs = self.tt.getGlyphSet()
        self.cmap = self.tt.getBestCmap()
        self.upm = self.tt["head"].unitsPerEm
        self.cap = getattr(self.tt["OS/2"], "sCapHeight", 0) or self.upm * 0.7

    def glyph(self, ch, cap_mm):
        name = self.cmap[ord(ch)]
        pen = FlatPen(self.gs)
        self.gs[name].draw(pen)
        s = cap_mm / self.cap
        geom = Polygon()
        for c in pen.contours:
            p = Polygon([(x * s, -y * s) for x, y in c]).buffer(0)
            geom = geom.symmetric_difference(p)
        return geom.buffer(0), self.gs[name].width * s


def word(font, text, cap_mm, x, baseline, track=-0.8, bounce=1.2, wobble=3.0, seed=0):
    out = []
    pen_x = x
    for i, ch in enumerate(text):
        g, adv = font.glyph(ch, cap_mm)
        sign = 1 if (i + seed) % 2 == 0 else -1
        c = g.centroid
        g = affinity.rotate(g, sign * wobble, origin=c)
        g = affinity.translate(g, pen_x, baseline + sign * bounce)
        out.append(g)
        pen_x += adv + track
    return unary_union(out), pen_x


def build_text(font):
    cap = 30.0
    l1, w1 = word(font, "BANKS", cap, 0, 0, seed=0)
    l2, w2 = word(font, "TURNS", cap, 0, cap + 4.0, seed=1)
    # centre line 1 over line 2
    dx = (l2.bounds[0] + l2.bounds[2]) / 2 - (l1.bounds[0] + l1.bounds[2]) / 2
    l1 = affinity.translate(l1, dx, 0)
    four, _ = font.glyph("4", cap * 1.75)
    four = affinity.rotate(four, -6, origin=four.centroid)
    fx = l2.bounds[2] - (four.bounds[2] - four.bounds[0]) - 4
    fy = l2.bounds[3] + 3.5 - four.bounds[1]
    four = affinity.translate(four, fx, fy)
    letters = unary_union([l1, l2, four])

    back = letters.buffer(BACK_OFFSET, quad_segs=24)
    # fill pinholes / gaps inside the backing so it is one solid piece
    back = back.buffer(3, quad_segs=16).buffer(-3, quad_segs=16)
    back = Polygon(polys(back)[0].exterior) if len(polys(back)) == 1 else back
    back = unary_union([Polygon(p.exterior) for p in polys(back)])
    # stakes under the left of TURNS and under the 4
    by = back.bounds[3]
    l2minx = l2.bounds[0]
    s1x = l2minx + 22
    s2x = (four.bounds[0] + four.bounds[2]) / 2
    s1_top = l2.bounds[3] - 6
    stakes = [stake(s1x, s1_top, (by - s1_top) + STAKE_LEN - 8),
              stake(s2x, by - 12, STAKE_LEN + 4)]
    back = unary_union([back] + stakes)
    green = clean(letters)
    return back, green


# --------------------------------------------------------------------------- output
MM2PT = 72 / 25.4


def rings(geom):
    for p in polys(geom):
        yield list(p.exterior.coords)
        for h in p.interiors:
            yield list(h.coords)


def simplify(geom, tol=0.03):
    return geom.simplify(tol, preserve_topology=True)


def write_eps(path, parts, title, rgb=(1, 0, 0)):
    """parts: list of (geometry, (dx, dy)). Hairline cut paths, mm -> pt, y flipped."""
    geoms = [affinity.translate(simplify(g), dx, dy) for g, (dx, dy) in parts]
    allg = unary_union([g.buffer(0) for g in geoms])
    minx, miny, maxx, maxy = allg.bounds
    margin = 5
    W, H = (maxx - minx + 2 * margin), (maxy - miny + 2 * margin)

    def tx(x, y):
        return ((x - minx + margin) * MM2PT, (maxy - y + margin) * MM2PT)

    lines = ["%!PS-Adobe-3.0 EPSF-3.0",
             f"%%BoundingBox: 0 0 {math.ceil(W * MM2PT)} {math.ceil(H * MM2PT)}",
             f"%%HiResBoundingBox: 0 0 {W * MM2PT:.3f} {H * MM2PT:.3f}",
             f"%%Title: {title}",
             "%%Creator: build_topper.py",
             "%%Pages: 1",
             "%%EndComments",
             "%%Page: 1 1",
             "gsave",
             f"{rgb[0]} {rgb[1]} {rgb[2]} setrgbcolor",
             "0.072 setlinewidth 1 setlinejoin 1 setlinecap"]
    for g in geoms:
        for ring in rings(g):
            pts = [tx(*p) for p in ring]
            lines.append("newpath")
            lines.append(f"{pts[0][0]:.3f} {pts[0][1]:.3f} moveto")
            for x, y in pts[1:]:
                lines.append(f"{x:.3f} {y:.3f} lineto")
            lines.append("closepath stroke")
    lines += ["grestore", "showpage", "%%EOF", ""]
    with open(path, "w") as f:
        f.write("\n".join(lines))
    return W, H


def svg_path(geom, dx=0, dy=0):
    d = []
    for ring in rings(simplify(geom)):
        d.append("M" + " L".join(f"{x + dx:.3f},{y + dy:.3f}" for x, y in ring) + " Z")
    return " ".join(d)


def write_svg_cut(path, parts):
    geoms = [affinity.translate(g, dx, dy) for g, (dx, dy) in parts]
    minx, miny, maxx, maxy = unary_union([g.buffer(0) for g in geoms]).bounds
    m = 5
    W, H = maxx - minx + 2 * m, maxy - miny + 2 * m
    body = "".join(f'<path d="{svg_path(g, m - minx, m - miny)}" fill="none" stroke="#ff0000" '
                   f'stroke-width="0.025"/>' for g in geoms)
    with open(path, "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.2f}mm" height="{H:.2f}mm" '
                f'viewBox="0 0 {W:.3f} {H:.3f}">{body}</svg>')


def write_preview_svg(path, fist_back, fist_green, text_back, text_green, gap):
    tdx = fist_back.bounds[2] + gap - text_back.bounds[0]
    tdy = fist_back.bounds[1] + 10 - text_back.bounds[1]
    parts = [(fist_back, 0, 0, "#141414"), (fist_green, 0, 0, "#2fa84f"),
             (text_back, tdx, tdy, "#141414"), (text_green, tdx, tdy, "#2fa84f")]
    allg = unary_union([affinity.translate(g, dx, dy) for g, dx, dy, _ in parts])
    minx, miny, maxx, maxy = allg.bounds
    m = 10
    W, H = maxx - minx + 2 * m, maxy - miny + 2 * m
    body = "".join(f'<path d="{svg_path(g, dx + m - minx, dy + m - miny)}" fill="{c}" fill-rule="evenodd"/>'
                   for g, dx, dy, c in parts)
    with open(path, "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W * 4:.0f}" height="{H * 4:.0f}" '
                f'viewBox="0 0 {W:.3f} {H:.3f}"><rect width="100%" height="100%" fill="#ffffff"/>{body}</svg>')
    return W, H


def main():
    os.makedirs(OUT, exist_ok=True)
    font = Font(FONT)
    fist_back, fist_green = finish_fist()
    text_back, text_green = build_text(font)
    gap = 15

    # place the text pieces to the right of the fist on the cut sheet
    tdx = fist_back.bounds[2] + gap - text_back.bounds[0]
    tdy = fist_back.bounds[1] - text_back.bounds[1]

    write_eps(os.path.join(OUT, "banks_topper_BLACK_backing.eps"),
              [(fist_back, (0, 0)), (text_back, (tdx, tdy))], "BANKS TURNS 4 - black backing layer")
    write_eps(os.path.join(OUT, "banks_topper_GREEN_top.eps"),
              [(fist_green, (0, 0)), (text_green, (tdx, tdy))], "BANKS TURNS 4 - green top layer")
    write_svg_cut(os.path.join(OUT, "banks_topper_BLACK_backing.svg"), [(fist_back, (0, 0)), (text_back, (tdx, tdy))])
    write_svg_cut(os.path.join(OUT, "banks_topper_GREEN_top.svg"), [(fist_green, (0, 0)), (text_green, (tdx, tdy))])
    write_preview_svg(os.path.join(OUT, "preview.svg"), fist_back, fist_green, text_back, text_green, gap)

    def size(g):
        b = g.bounds
        return f"{b[2] - b[0]:.0f} x {b[3] - b[1]:.0f} mm ({(b[2] - b[0]) / 25.4:.1f} x {(b[3] - b[1]) / 25.4:.1f} in)"

    print("fist (with stakes):", size(fist_back))
    print("text (with stakes):", size(text_back))
    print("green pieces: fist", len(polys(fist_green)), "text", len(polys(text_green)))
    print("black pieces: fist", len(polys(fist_back)), "text", len(polys(text_back)))


if __name__ == "__main__":
    main()
