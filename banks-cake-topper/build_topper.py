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
def build_fist(lw):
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
            lines.append(edge.buffer(lw / 2, cap_style="round"))

    # extra drawn details
    # thumbnail
    lines.append(ellipse(70, 84, 8.5, 6.5, -18).exterior.buffer(lw / 2 - 0.15))
    # thumb knuckle crease
    lines.append(taper(bezier((36, 88), (41, 98), (38, 110)), 0.6, lw))
    # knuckle bumps
    for cx, cy in [(20, 34), (48, 27), (77, 32), (104, 42)]:
        lines.append(taper(arc(cx, cy, 7.5, 200, 290), 0.6, lw))
    # joint lines on the curled fingers
    for x0, x1, y in [(96, 110, 78)]:
        lines.append(taper(bezier((x0, y), ((x0 + x1) / 2, y + 3), (x1, y)), 0.6, lw))
    # wrist creases
    lines.append(taper(bezier((30, 128), (60, 136), (92, 126)), 0.6, lw + 0.2))
    lines.append(taper(bezier((44, 135), (60, 139), (76, 134)), 0.4, lw - 0.2))
    # forearm tendons / muscle lines
    lines.append(taper(bezier((26, 140), (20, 154), (22, 166)), 0.5, lw + 0.4))
    lines.append(taper(bezier((94, 140), (100, 154), (98, 166)), 0.5, lw + 0.4))
    lines.append(taper(bezier((58, 146), (55, 156), (60, 167)), 0.5, lw))
    # contour on the pinky edge of the hand
    lines.append(taper(bezier((116, 90), (113, 106), (102, 116)), 0.6, lw))

    detail = unary_union(lines)
    green = clean(silhouette.difference(detail))
    return silhouette, green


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


def text_letters(font):
    """BANKS / TURNS / big 4, at a base 30-unit cap height. Returns (letters, turns, four)."""
    cap = 30.0
    l1, _ = word(font, "BANKS", cap, 0, 0, seed=0)
    l2, _ = word(font, "TURNS", cap, 0, cap + 4.0, seed=1)
    dx = (l2.bounds[0] + l2.bounds[2]) / 2 - (l1.bounds[0] + l1.bounds[2]) / 2
    l1 = affinity.translate(l1, dx, 0)
    four, _ = font.glyph("4", cap * 1.75)
    four = affinity.rotate(four, -6, origin=four.centroid)
    fx = l2.bounds[2] - (four.bounds[2] - four.bounds[0]) - 4
    fy = l2.bounds[3] + 3.5 - four.bounds[1]
    four = affinity.translate(four, fx, fy)
    return unary_union([l1, l2, four]), l2, four


def solid_backing(*shapes, off, close=3.0):
    """Offset border around the green, gaps closed and holes filled so it is one solid piece."""
    back = unary_union([g.buffer(off, quad_segs=24) for g in shapes])
    back = back.buffer(close, quad_segs=16).buffer(-close, quad_segs=16)
    return unary_union([Polygon(p.exterior) for p in polys(back)])


def scale0(g, k):
    return affinity.scale(g, k, k, origin=(0, 0))


FIST_H0 = None


def fist_at(art_h, lw):
    """Fist silhouette + green layer scaled so the art is art_h mm tall, with lw-mm detail lines."""
    global FIST_H0
    if FIST_H0 is None:
        b = build_fist(LINE_W)[0].bounds
        FIST_H0 = b[3] - b[1]
    k = art_h / FIST_H0
    sil, green = build_fist(lw / k)
    sil, green = scale0(sil, k), clean(scale0(green, k), 2.0)
    dx, dy = -sil.bounds[0], -sil.bounds[1]
    return affinity.translate(sil, dx, dy), affinity.translate(green, dx, dy)


def text_at(font, width):
    letters, l2, four = text_letters(font)
    k = width / (letters.bounds[2] - letters.bounds[0])
    letters, l2, four = (scale0(g, k) for g in (letters, l2, four))
    dx, dy = -letters.bounds[0], -letters.bounds[1]
    return [affinity.translate(g, dx, dy) for g in (letters, l2, four)]


def separate_pair(font, opt):
    """Fist topper + wording topper as two pieces."""
    off, lw, sw, slen = opt["border"], opt["line"], opt["stake_w"], opt["stake_len"]
    art_h = opt["fist_total_in"] * 25.4 - 2 * off - slen
    sil, fist_green = fist_at(art_h, lw)
    fist_back = solid_backing(sil, off=off)
    w = sil.bounds[2]
    bmaxy = fist_back.bounds[3]
    fist_back = unary_union([fist_back,
                             stake(w * 0.33, bmaxy - 10, slen + 10, sw),
                             stake(w * 0.67, bmaxy - 10, slen + 10, sw)])

    letters, l2, four = text_at(font, w * 1.15)
    text_back = solid_backing(letters, off=off)
    tip = text_back.bounds[3] + slen
    s1x = l2.bounds[0] + (l2.bounds[2] - l2.bounds[0]) * 0.2
    s1_top = l2.bounds[3] - 6
    s2x = (four.bounds[0] + four.bounds[2]) / 2
    s2_top = text_back.bounds[3] - 12
    text_back = unary_union([text_back, stake(s1x, s1_top, tip - s1_top, sw),
                             stake(s2x, s2_top, tip - s2_top, sw)])
    return [(fist_back, clean(fist_green, 2.0)), (text_back, clean(letters, 2.0))]


def combined_piece(font, opt):
    """Fist and wording on one shared backing."""
    off, lw, sw, slen = opt["border"], opt["line"], opt["stake_w"], opt["stake_len"]
    sil, fist_green = fist_at(opt["fist_art_mm"], lw)
    letters, l2, four = text_at(font, opt["text_w_mm"])
    # drop the wording a little below the knuckles, then slide it in until it nearly touches the fist
    letters, l2, four = (affinity.translate(g, sil.bounds[2] + 40, opt["text_drop_mm"])
                         for g in (letters, l2, four))
    lo, hi = 0.0, 60.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if affinity.translate(letters, -mid, 0).distance(sil) > opt["gap_mm"]:
            lo = mid
        else:
            hi = mid
    letters, l2, four = (affinity.translate(g, -lo, 0) for g in (letters, l2, four))

    back = solid_backing(sil, letters, off=off, close=6.0)
    fist_bottom = sil.bounds[3] + off
    tip = max(back.bounds[3], fist_bottom) + slen
    fx = sil.bounds[2] * 0.45
    s2x = (four.bounds[0] + four.bounds[2]) / 2
    s2_top = four.bounds[3] - 6
    back = unary_union([back, stake(fx, fist_bottom - 10, tip - fist_bottom + 10, sw),
                        stake(s2x, s2_top, tip - s2_top, sw)])
    green = clean(unary_union([fist_green, letters]), 2.0)
    return [(back, green)]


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


def layout(pieces, gap=15):
    """Place pieces left to right, tops aligned. Returns [(back, green), ...] translated."""
    out, x = [], 0.0
    for back, green in pieces:
        dx, dy = x - back.bounds[0], -back.bounds[1]
        out.append((affinity.translate(back, dx, dy), affinity.translate(green, dx, dy)))
        x = out[-1][0].bounds[2] + gap
    return out


def preview_group(pieces, dx=0, dy=0):
    return "".join(f'<path d="{svg_path(g, dx, dy)}" fill="{c}" fill-rule="evenodd"/>'
                   for back, green in pieces for g, c in ((back, "#141414"), (green, "#2fa84f")))


def write_preview(path, pieces, px_per_mm=4):
    m = 10
    minx, miny, maxx, maxy = unary_union([b for b, _ in pieces]).bounds
    W, H = maxx - minx + 2 * m, maxy - miny + 2 * m
    with open(path, "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W * px_per_mm:.0f}" height="{H * px_per_mm:.0f}" '
                f'viewBox="0 0 {W:.3f} {H:.3f}"><rect width="100%" height="100%" fill="#fff"/>'
                f'{preview_group(pieces, m - minx, m - miny)}</svg>')


def write_overview(path, groups, gap=30):
    """All options side by side at true relative scale, with a label and an inch ruler."""
    m, label_h = 12, 18
    body, x, maxh = [], m, 0
    for name, label, pieces in groups:
        minx, miny, maxx, maxy = unary_union([b for b, _ in pieces]).bounds
        body.append(preview_group(pieces, x - minx, m + label_h - miny))
        body.append(f'<text x="{x:.1f}" y="{m + 8}" font-family="Arial,Helvetica,sans-serif" '
                    f'font-size="8" font-weight="700" fill="#222">{label}</text>')
        x += maxx - minx + gap
        maxh = max(maxh, maxy - miny)
    W = x - gap + m
    ry = m + label_h + maxh + 14
    ticks = "".join(f'<line x1="{m + i * 25.4:.2f}" y1="{ry - 3}" x2="{m + i * 25.4:.2f}" y2="{ry + 3}" stroke="#555" stroke-width="0.6"/>'
                    f'<text x="{m + i * 25.4 + 1:.2f}" y="{ry + 9}" font-family="Arial,sans-serif" font-size="5" fill="#555">{i} in</text>'
                    for i in range(0, int((W - 2 * m) / 25.4) + 1))
    ruler = f'<line x1="{m}" y1="{ry}" x2="{W - m:.2f}" y2="{ry}" stroke="#555" stroke-width="0.6"/>{ticks}'
    H = ry + 14
    with open(path, "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W * 3:.0f}" height="{H * 3:.0f}" '
                f'viewBox="0 0 {W:.3f} {H:.3f}"><rect width="100%" height="100%" fill="#fff"/>'
                f'{"".join(body)}{ruler}</svg>')


SEPARATE = {
    "small_4in": dict(fist_total_in=4, stake_len=36, border=3.0, line=1.3, stake_w=5),
    "standard_6in": dict(fist_total_in=6, stake_len=55, border=4.0, line=1.6, stake_w=6),
    "large_8in": dict(fist_total_in=8, stake_len=62, border=4.5, line=1.8, stake_w=6),
}
COMBINED = dict(fist_art_mm=118, text_w_mm=106, text_drop_mm=12, gap_mm=2.5,
                stake_len=62, border=4.5, line=1.8, stake_w=6)


def size_str(g):
    b = g.bounds
    w, h = b[2] - b[0], b[3] - b[1]
    return f"{w / 25.4:.1f} x {h / 25.4:.1f} in ({w:.0f} x {h:.0f} mm)"


def export(name, pieces):
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    base = os.path.join(d, f"banks_{name}")
    blacks = [(b, (0, 0)) for b, _ in pieces]
    greens = [(g, (0, 0)) for _, g in pieces]
    write_eps(base + "_BLACK_backing.eps", blacks, f"BANKS TURNS 4 {name} - black backing")
    write_eps(base + "_GREEN_top.eps", greens, f"BANKS TURNS 4 {name} - green top")
    write_svg_cut(base + "_BLACK_backing.svg", blacks)
    write_svg_cut(base + "_GREEN_top.svg", greens)
    write_preview(os.path.join(d, "preview.svg"), pieces)
    for i, (b, g) in enumerate(pieces):
        print(f"{name} piece {i + 1}: {size_str(b)}; black parts {len(polys(b))}, green parts {len(polys(g))}")


def main():
    font = Font(FONT)
    groups = []
    labels = {"small_4in": "SMALL – 4 in fist", "standard_6in": "STANDARD – 6 in fist",
              "large_8in": "LARGE – 8 in fist", "combined": "COMBINED – one piece"}
    for name, opt in SEPARATE.items():
        pieces = layout(separate_pair(font, opt))
        export(name, pieces)
        groups.append((name, labels[name], pieces))
    pieces = layout(combined_piece(font, COMBINED))
    export("combined", pieces)
    groups.append(("combined", labels["combined"], pieces))
    write_overview(os.path.join(OUT, "overview.svg"), groups)


if __name__ == "__main__":
    main()
