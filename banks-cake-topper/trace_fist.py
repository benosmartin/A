"""Trace the fist artwork (source/fist_artwork.png) into vector geometry.

Returns shapely polygons in pixel units (y down):
  back  - the whole fist including its dark outline/border (black acrylic)
  green - the green areas (green acrylic); the dark detail lines become gaps
"""

import os

import cv2
import numpy as np
from PIL import Image
from shapely.geometry import Polygon
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "source", "fist_artwork.png")
UP = 4  # upscale before tracing so the contours come out smooth


def _mask_to_polys(mask, min_area):
    contours, hier = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if hier is None:
        return Polygon()
    hier = hier[0]
    out = []
    for i, c in enumerate(contours):
        if hier[i][3] != -1 or len(c) < 3:
            continue  # holes are handled with their parent
        shell = c[:, 0, :].astype(float) / UP
        holes = []
        j = hier[i][2]
        while j != -1:
            if len(contours[j]) >= 3:
                holes.append(contours[j][:, 0, :].astype(float) / UP)
            j = hier[j][0]
        p = Polygon(shell, holes).buffer(0)
        if p.area >= min_area:
            out.append(p)
    return unary_union(out)


def _upsample(v, blur):
    """Upscale a continuous channel and soften it so a threshold gives smooth sub-pixel edges."""
    big = cv2.resize(v.astype(np.float32), None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
    return cv2.GaussianBlur(big, (0, 0), blur * UP)


def _drop_small(mask, min_px):
    """Remove islands smaller than min_px and fill holes smaller than min_px."""
    for target in (1, 0):
        m = (mask == target).astype(np.uint8)
        n, lab, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
        for i in range(1, n):
            if stats[i, cv2.CC_STAT_AREA] < min_px:
                mask[lab == i] = 1 - target
    return mask


def trace(path=SRC):
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    greenness = a[..., 1] - (a[..., 0] + a[..., 2]) / 2   # ~120 on green, ~0 on dark ink and white
    ink = 255 - a.min(axis=2)                             # ~210 on green and dark ink, 0 on white

    # whole fist: ink blob containing the green, holes filled, wooden stick opened away
    inkm = (_upsample(ink, 1.5) > 128).astype(np.uint8)
    gm = (_upsample(greenness, 2.0) > 60).astype(np.uint8)  # only used to find the fist blob
    # brightness is stored at full resolution (colour is not), so use it to split green from the lines
    luma = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    lightm = (_upsample(luma, 1.1) > 78).astype(np.uint8)
    n, lab = cv2.connectedComponents(inkm)
    ids, counts = np.unique(lab[gm > 0], return_counts=True)
    fist = (lab == ids[np.argmax(counts)]).astype(np.uint8)
    h, w = fist.shape
    flood = fist.copy()
    cv2.floodFill(flood, np.zeros((h + 2, w + 2), np.uint8), (0, 0), 1)
    filled = fist | (1 - flood)
    # cut the stick off: below the widest part, clear rows that are only stick-wide
    widths = filled.sum(axis=1)
    lowest = int(np.nonzero(widths > 300 * UP)[0].max())
    filled[lowest:][widths[lowest:] < 60 * UP] = 0
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31 * UP, 31 * UP))
    filled = cv2.morphologyEx(filled, cv2.MORPH_OPEN, k)
    k2 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7 * UP, 7 * UP))
    filled = cv2.morphologyEx(cv2.morphologyEx(filled, cv2.MORPH_CLOSE, k2), cv2.MORPH_OPEN, k2)

    # green must be light, actually green-coloured, and a few pixels inside the outer outline
    inner = cv2.erode(filled, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9 * UP, 9 * UP)))
    gm = _drop_small(lightm & gm & inner, 60 * UP * UP)

    back = _mask_to_polys(filled * 255, 500)
    back = max(getattr(back, "geoms", [back]), key=lambda p: p.area)
    back = Polygon(back.exterior)
    green = _mask_to_polys(gm * 255, 40).intersection(back)
    # gentle smoothing of the screenshot's pixel wobble
    green = green.buffer(1.5, quad_segs=8).buffer(-3.0, quad_segs=8).buffer(1.5, quad_segs=8)
    back = back.buffer(4.0, quad_segs=8).buffer(-4.0, quad_segs=8)
    back = back.buffer(-9.0, quad_segs=8).buffer(9.0, quad_segs=8)  # removes the stick stub
    return back.simplify(0.3), green.simplify(0.3)


if __name__ == "__main__":
    b, g = trace()
    print("back bounds", b.bounds, "green parts", len(getattr(g, "geoms", [g])))
