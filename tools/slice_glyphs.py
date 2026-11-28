"""Cut a glyph sheet image into a tidy atlas (glyphs.png + glyphs.json).

Usage:
    python tools/slice_glyphs.py path/to/sheet.png [out_dir]

Needs: pillow, numpy, scipy (only for slicing; the monitor itself doesn't).
Glyphs are detected as bright blobs on a dark background, read left-to-right,
top-to-bottom, so redraw your sheet in the same order as LAYOUT in
matrix_monitor.py and re-run this to swap in new designs.
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

CELL = 64    # atlas cell size in px
FILL = 56    # largest glyph dimension after scaling
COLS = 10    # atlas columns


def main(src, out_dir="."):
    rgb = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)
    g = rgb[..., 1]
    alpha = np.clip((g - 95.0) / 90.0, 0.0, 1.0)   # soft edge, glow rejected
    solid = g > 150

    # rows first (empty bands between them), then glyphs inside each row.
    # Small gaps are merged so multi-stroke glyphs stay in one piece.
    def runs(flags, merge):
        idx = np.nonzero(flags)[0]
        out, start, prev = [], idx[0], idx[0]
        for i in idx[1:]:
            if i - prev > merge:
                out.append((start, prev + 1))
                start = i
            prev = i
        out.append((start, prev + 1))
        return out

    rows = []
    for ry0, ry1 in runs(solid.any(axis=1), 22):
        row = []
        for cx0, cx1 in runs(solid[ry0:ry1].any(axis=0), 18):
            x0, x1 = max(0, cx0 - 4), cx1 + 4
            a = alpha[ry0 - 4:ry1 + 4, x0:x1]
            ys, xs = np.nonzero(a > 0.02)
            ty0, ty1 = ys.min() + ry0 - 4, ys.max() + ry0 - 4 + 1
            tx0, tx1 = xs.min() + x0, xs.max() + x0 + 1
            row.append(dict(img=alpha[ty0:ty1, tx0:tx1],
                            cx=(tx0 + tx1) / 2, cy=(ty0 + ty1) / 2,
                            w=tx1 - tx0, h=ty1 - ty0))
        rows.append(row)

    scale = FILL / max(max(d["w"], d["h"]) for r in rows for d in r)
    glyphs = [d for r in rows for d in r]
    nrows = (len(glyphs) + COLS - 1) // COLS
    atlas = Image.new("L", (COLS * CELL, nrows * CELL), 0)

    k = 0
    for r in rows:
        ref = float(np.median([d["cy"] for d in r]))   # keep natural vertical position
        for d in r:
            w, h = max(1, round(d["w"] * scale)), max(1, round(d["h"] * scale))
            tile = Image.fromarray((d["img"] * 255).astype(np.uint8)).resize(
                (w, h), Image.LANCZOS)
            px = (k % COLS) * CELL + CELL // 2 - w // 2
            py = (k // COLS) * CELL + CELL // 2 + round((d["cy"] - ref) * scale) - h // 2
            atlas.paste(tile, (px, py))
            k += 1

    out = Image.new("RGBA", atlas.size, (255, 255, 255, 0))
    out.putalpha(atlas)
    os.makedirs(out_dir, exist_ok=True)
    out.save(os.path.join(out_dir, "glyphs.png"))
    with open(os.path.join(out_dir, "glyphs.json"), "w") as f:
        json.dump({"cell": CELL, "cols": COLS, "count": k,
                   "row_sizes": [len(r) for r in rows]}, f)
    print(f"{k} glyphs in rows {[len(r) for r in rows]} -> {out_dir}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ".")
