"""assets.py - glyph loading shared by the rain and the trainer (needs pygame)."""
import json
import os
import sys

import pygame

import matrix_core as mc


def resource_path(name):
    """Works from source and from a PyInstaller exe."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def load_glyphs():
    """-> ([(surface, rect), ...] one per glyph at atlas size, atlas)."""
    with open(resource_path("glyphs.json")) as f:
        meta = json.load(f)
    sheet = pygame.image.load(resource_path("glyphs.png")).convert_alpha()
    c, cols = meta["cell"], meta["cols"]
    if meta["count"] != mc.GLYPH_COUNT:
        raise SystemExit(f"glyphs.png has {meta['count']} glyphs but the layout has "
                         f"{mc.GLYPH_COUNT}")
    out = []
    for i in range(meta["count"]):
        r = pygame.Rect((i % cols) * c, (i // cols) * c, c, c)
        out.append((sheet.subsurface(r).copy(), r))
    return out, sheet


def build_tints(raw, cell):
    """tints[hue][level][glyph] -> pre-coloured surface, so drawing is just blits."""
    base = [pygame.transform.smoothscale(s, (cell, cell)) for s, _ in raw]
    tints = []
    for hue in range(mc.HUES):
        per_level = []
        for level in range(mc.LEVELS + 1):
            rgb = mc.tint_rgb(hue, level)
            row = []
            for b in base:
                t = b.copy()
                t.fill((*rgb, 255), special_flags=pygame.BLEND_RGBA_MULT)
                row.append(t)
            per_level.append(row)
        tints.append(per_level)
    return tints
