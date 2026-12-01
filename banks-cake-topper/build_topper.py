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
sys.path.insert(0, HERE)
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
def curve(*p, n=32):
    """Quadratic (3 pts) or cubic (4 pts) Bezier sampled to a polyline."""
    out = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        if len(p) == 3:
            w = (mt * mt, 2 * mt * t, t * t)
        else:
            w = (mt ** 3, 3 * mt * mt * t, 3 * mt * t * t, t ** 3)
        out.append((sum(c * q[0] for c, q in zip(w, p)), sum(c * q[1] for c, q in zip(w, p))))
    return out


def brush(pts, w, tip=0.35, start=1.0, end=1.0):
    """Brush stroke: fat in the middle, tapering to points. start/end < 1 thins that end less."""
    n = len(pts)
    pieces = []
    prev = None
    for i, p in enumerate(pts):
        t = i / (n - 1)
        prof = math.sin(math.pi * t) ** 0.55
        if t < 0.5 and start < 1:
            prof = max(prof, 1 - start)
        if t >= 0.5 and end < 1:
            prof = max(prof, 1 - end)
        c = Point(p).buffer(max(tip, w * prof) / 2, quad_segs=8)
        if prev is not None:
            pieces.append(prev.union(c).convex_hull)
        prev = c
    return unary_union(pieces)


def build_fist(lw):
    """Clenched fist, front view, drawn with tapered brush lines (original artwork)."""
    W = lw * 2.1  # brush width at its fattest
    sil = unary_union([
        Point(20, 44).buffer(18), Point(48, 34).buffer(19.5), Point(78, 35).buffer(19.5),
        Point(104, 48).buffer(17),
        Polygon([(3, 48), (120, 52), (124, 84), (118, 108), (104, 124), (100, 136),
                 (16, 136), (16, 124), (2, 104)]),
        ellipse(16, 104, 17, 21, -10),
        Polygon([(18, 126), (102, 126), (112, 164)] + curve((112, 164), (60, 178), (8, 164))[1:-1]
                + [(8, 164)]),
    ]).buffer(4, quad_segs=16).buffer(-6, quad_segs=16).buffer(2, quad_segs=16)

    s = []
    # gaps between the fingers: notch at the knuckle valley, then a shorter line between the curls
    for x0, y0, x1 in [(34, 30, 35), (63, 22, 64), (93, 30, 93)]:
        s.append(brush(curve((x0, y0 - 12), (x0 + 2, y0 + 10), (x1, y0 + 28)), W, start=0.8))
        s.append(brush(curve((x1 + 1, 62), (x1 + 2, 70), (x1, 78)), W * 0.8))
    # middle-knuckle creases, one arch per finger
    s += [brush(curve((7, 66), (20, 56), (32, 63)), W),
          brush(curve((38, 60), (50, 50), (61, 58)), W),
          brush(curve((67, 60), (79, 50), (91, 58)), W),
          brush(curve((96, 64), (107, 55), (119, 66)), W)]
    # knuckle top highlights
    for cx, cy, r in [(21, 45, 9), (49, 35, 10), (78, 36, 10), (104, 49, 8.5)]:
        s.append(brush(arc(cx, cy, r, 205, 290), W * 0.75))
    # fingertips tucked under the ring and pinky fingers
    s += [brush(curve((72, 92), (82, 98), (92, 92)), W * 0.85),
          brush(curve((96, 88), (106, 94), (116, 86)), W * 0.85)]
    # thumb: top edge, rounded tip, underside
    s += [brush(curve((2, 92), (20, 82), (44, 78), (66, 72)), W * 1.25, start=0.4),
          brush(curve((64, 72), (90, 68), (92, 96), (70, 104)), W * 1.25),
          brush(curve((72, 104), (48, 106), (28, 114), (12, 128)), W * 1.25, end=0.5)]
    # thumbnail and thumb knuckle
    s += [brush(curve((64, 79), (80, 76), (80, 93)), W * 0.8),
          brush(curve((36, 86), (43, 96), (40, 108)), W * 0.85)]
    # pinky-side contour
    s.append(brush(curve((119, 92), (115, 110), (100, 122)), W))
    # wrist creases
    s += [brush(curve((22, 130), (40, 137), (58, 133)), W),
          brush(curve((62, 134), (82, 137), (100, 129)), W)]
    # forearm tendons
    s += [brush(curve((28, 142), (22, 154), (24, 166)), W * 1.1),
          brush(curve((56, 144), (53, 158), (56, 171)), W),
          brush(curve((86, 142), (92, 154), (90, 166)), W * 1.1)]

    detail = unary_union(s).intersection(sil.buffer(-0.01))
    green = clean(sil.difference(detail))
    return sil, green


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


TRACED = None


def fist_at(back_h, thin=0.0):
    """Traced fist artwork scaled so the black piece is back_h mm tall.
    thin (mm) widens the black detail lines slightly for small sizes so they stay cuttable."""
    global TRACED
    if TRACED is None:
        from trace_fist import trace
        TRACED = trace()
    back, green = TRACED
    k = back_h / (back.bounds[3] - back.bounds[1])
    back, green = scale0(back, k), scale0(green, k)
    if thin:
        green = green.buffer(-thin, quad_segs=8)
    green = clean(green.intersection(back), 1.0)
    dx, dy = -back.bounds[0], -back.bounds[1]
    return affinity.translate(back, dx, dy), affinity.translate(green, dx, dy)


def bottom_at(shape, x):
    """Lowest y of shape along the vertical line at x."""
    seg = LineString([(x, -1e4), (x, 1e4)]).intersection(shape)
    return seg.bounds[3]


def foot_span(back, rise=12):
    """x-range of the bottom edge of the forearm (the part within `rise` mm of the lowest point)."""
    y = back.bounds[3] - rise
    seg = LineString([(-1e4, y), (1e4, y)]).intersection(back)
    return seg.bounds[0], seg.bounds[2]


def text_at(font, width):
    letters, l2, four = text_letters(font)
    k = width / (letters.bounds[2] - letters.bounds[0])
    letters, l2, four = (scale0(g, k) for g in (letters, l2, four))
    dx, dy = -letters.bounds[0], -letters.bounds[1]
    return [affinity.translate(g, dx, dy) for g in (letters, l2, four)]


def separate_pair(font, opt):
    """Fist topper + wording topper as two pieces."""
    off, sw, slen = opt["border"], opt["stake_w"], opt["stake_len"]
    back_h = opt["fist_total_in"] * 25.4 - slen
    fist_back, fist_green = fist_at(back_h, opt["thin"])
    x0, x1 = foot_span(fist_back)
    tip = fist_back.bounds[3] + slen
    stakes = []
    for f in (0.3, 0.7):
        x = x0 + (x1 - x0) * f
        top = bottom_at(fist_back, x) - 10
        stakes.append(stake(x, top, tip - top, sw))
    fist_back = unary_union([fist_back] + stakes)

    letters, l2, four = text_at(font, back_h * 0.93)
    text_back = solid_backing(letters, off=off)
    tip = text_back.bounds[3] + slen
    s1x = l2.bounds[0] + (l2.bounds[2] - l2.bounds[0]) * 0.2
    s1_top = l2.bounds[3] - 6
    s2x = (four.bounds[0] + four.bounds[2]) / 2
    s2_top = text_back.bounds[3] - 12
    text_back = unary_union([text_back, stake(s1x, s1_top, tip - s1_top, sw),
                             stake(s2x, s2_top, tip - s2_top, sw)])
    return [(fist_back, fist_green), (text_back, clean(letters, 2.0))]


def combined_piece(font, opt):
    """Fist and wording on one shared backing."""
    off, sw, slen = opt["border"], opt["stake_w"], opt["stake_len"]
    fist_back, fist_green = fist_at(opt["fist_mm"], opt["thin"])
    letters, l2, four = text_at(font, opt["text_w_mm"])
    # drop the wording a little below the knuckles, then slide it in until its border overlaps the fist
    letters, l2, four = (affinity.translate(g, fist_back.bounds[2] + 40, opt["text_drop_mm"])
                         for g in (letters, l2, four))
    lo, hi = 0.0, 80.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if affinity.translate(letters, -mid, 0).distance(fist_back) > opt["gap_mm"]:
            lo = mid
        else:
            hi = mid
    letters, l2, four = (affinity.translate(g, -lo, 0) for g in (letters, l2, four))

    text_back = solid_backing(letters, off=off)
    joined = unary_union([fist_back, text_back])
    closed = joined.buffer(6, quad_segs=16).buffer(-6, quad_segs=16)
    # only fill in around the wording so the traced fist outline stays exactly as drawn
    back = unary_union([joined, closed.intersection(text_back.buffer(8))])
    back = unary_union([Polygon(p.exterior) for p in polys(back)])

    x0, x1 = foot_span(fist_back)
    tip = max(back.bounds[3], fist_back.bounds[3]) + slen
    fx = (x0 + x1) / 2
    ftop = bottom_at(fist_back, fx) - 10
    s2x = (four.bounds[0] + four.bounds[2]) / 2
    s2_top = four.bounds[3] - 6
    back = unary_union([back, stake(fx, ftop, tip - ftop, sw), stake(s2x, s2_top, tip - s2_top, sw)])
    green = clean(unary_union([fist_green, letters]), 1.0)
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
    "small_4in": dict(fist_total_in=4, stake_len=36, border=3.0, thin=0.15, stake_w=5),
    "standard_6in": dict(fist_total_in=6, stake_len=55, border=4.0, thin=0.05, stake_w=6),
    "large_8in": dict(fist_total_in=8, stake_len=62, border=4.5, thin=0.0, stake_w=6),
}
COMBINED = dict(fist_mm=140, text_w_mm=106, text_drop_mm=16, gap_mm=1.8,
                stake_len=62, border=4.5, thin=0.0, stake_w=6)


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
