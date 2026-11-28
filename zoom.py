"""zoom.py - the 'dive through the code' transition.

The camera plunges forward through stacked planes of falling glyphs: the plane you
were looking at balloons past you, deeper planes rush up behind it, the speed
ramps up, and the screen whites out. At the flash the chosen app is launched.

Layer 0 is the live rain field, so the dive starts seamlessly from what is on screen.
"""
import math

import pygame

import matrix_core as mc

LAYERS, GAP = 7, 0.45          # planes of rain and the depth between them
NEAR, FADE_NEAR = 0.08, 0.30   # a plane is dropped once its depth falls below NEAR
CAM_TRAVEL = 5.2               # total camera travel (in depth units)
MAX_PX = 300                   # biggest glyph we ever build
GREEN, WHITE = (60, 255, 140), (235, 255, 240)


def ease(u):
    """Slow start, brutal finish."""
    return u ** 2.4


def depth_scale(depth):
    return 1.0 / depth


def bucket_px(px):
    """Quantise glyph sizes so we reuse a handful of scaled copies."""
    b = round(math.log(max(px, 4) / 4, 1.12))
    return b, int(round(4 * 1.12 ** b))


class Layer:
    def __init__(self, field, depth):
        self.field, self.depth = field, depth


class ZoomDive:
    def __init__(self, field, raw, cell, ox, snap_fn, on_launch, duration=2.6, flash_hold=0.5):
        self.cell, self.ox, self.snap_fn = cell, ox, snap_fn
        self.on_launch, self.duration, self.flash_hold = on_launch, duration, flash_hold
        self.raw = [s for s, _ in raw]
        self.t, self.launched = 0.0, False
        self.cache = {}
        self.layers = [Layer(field, 1.0)]
        for i in range(1, LAYERS):
            f = mc.RainField(field.ncols, field.nrows, seed=1000 + i)
            f.show_real = False                       # deeper planes are pure decoy rain
            self.layers.append(Layer(f, 1.0 + i * GAP))

    @property
    def done(self):
        return self.t >= self.duration + self.flash_hold

    @property
    def cam(self):
        return CAM_TRAVEL * ease(min(1.0, self.t / self.duration))

    def step(self, dt):
        self.t += dt
        snap = self.snap_fn()
        for ly in self.layers[1:]:
            ly.field.step(dt, snap)
        cam = self.cam
        far = max(ly.depth for ly in self.layers)
        for ly in sorted(self.layers, key=lambda l: l.depth):
            if ly.depth - cam <= NEAR:                # passed: recycle at the far end
                far += GAP
                ly.depth = far
        if not self.launched and self.t >= self.duration:
            self.launched = True
            self.on_launch()

    def _glyph(self, g, bucket, px, white):
        key = (g, bucket, white)
        s = self.cache.get(key)
        if s is None:
            s = pygame.transform.smoothscale(self.raw[g], (px, px))
            s.fill((*(WHITE if white else GREEN), 255), special_flags=pygame.BLEND_RGBA_MULT)
            self.cache[key] = s
        return s

    def draw(self, body):
        w, h = body.get_size()
        cx, cy, cam = w / 2, h / 2, self.cam
        body.fill((0, 8, 4))
        for ly in sorted(self.layers, key=lambda l: -l.depth):       # far first
            depth = ly.depth - cam
            if depth <= NEAR:
                continue
            s = depth_scale(depth)
            px = self.cell * s
            if px < 3:
                continue
            near_fade = min(1.0, (depth - NEAR) / (FADE_NEAR - NEAR))
            far_fade = min(1.0, max(0.0, (LAYERS * GAP + 0.8 - depth) / 1.2))
            fade = near_fade * far_fade
            if fade <= 0.02:
                continue
            bucket, bpx = bucket_px(min(px, MAX_PX))
            for col, row, g, lvl, _ in ly.field.cells():
                x = cx + (self.ox + col * self.cell - cx) * s
                y = cy + (row * self.cell - cy) * s
                if x > w or y > h or x + px < 0 or y + px < 0:
                    continue
                head = lvl >= mc.LEVELS
                a = 1.0 if head else 0.10 + 0.90 * (lvl / (mc.LEVELS - 1)) ** 1.5
                surf = self._glyph(g, bucket, bpx, head)
                surf.set_alpha(int(255 * a * fade))
                body.blit(surf, (x, y))
        # white-out: ramps up over the last 20% of the dive, then fades away
        u = self.t / self.duration
        if u > 0.8:
            a = min(1.0, (u - 0.8) / 0.2)
            if self.t > self.duration:
                a = max(0.0, 1.0 - (self.t - self.duration) / self.flash_hold)
            veil = pygame.Surface((w, h))
            veil.fill((235, 255, 240))
            veil.set_alpha(int(255 * a))
            body.blit(veil, (0, 0))
