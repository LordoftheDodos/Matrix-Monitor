"""learn.py - drills for learning your alphabet.   Start with:  matrix learn

  F2  one glyph at a time: type the character it stands for
  F3  read whole words (and, as you unlock letters, your real live stats)
  TAB alphabet map: what you've mastered, what you're learning, what's locked
  F4  (word drill) give up and show the answer      ESC quit
New glyphs are shown WITH their answer the first time: just copy-type it.
"""
import time

import pygame

import matrix_core as mc
import trainer_core as tc
from assets import load_glyphs
from macwin import MacWindow

BG = (0, 8, 4)
GREEN, DIM, RED, AMBER, WHITE = (120, 255, 170), (60, 95, 75), (255, 100, 90), (255, 200, 60), (230, 245, 235)


class Glyphs:
    def __init__(self, raw):
        self.raw = [s for s, _ in raw]
        self.cache = {}

    def get(self, ch, size, color):
        key = (ch, size, color)
        if key not in self.cache:
            s = pygame.transform.smoothscale(self.raw[mc.CHAR_TO_GLYPH[ch]], (size, size))
            s.fill((*color, 255), special_flags=pygame.BLEND_RGBA_MULT)
            self.cache[key] = s
        return self.cache[key]


class App:
    def __init__(self, glyphs, trainer, sampler, fonts):
        self.g, self.tr, self.sampler = glyphs, trainer, sampler
        self.font, self.big = fonts
        self.mode, self.chart, self.quit = 1, False, False
        self.flash = None                      # (kind, text, until)
        self.new_item()

    def new_item(self):
        if self.mode == 1:
            self.target = self.tr.pick()
            self.first = self.tr.is_new(self.target)
        else:
            self.target = self.tr.pick_word(self.sampler.snap)
            self.first = False
        self.typed, self.flash = "", None

    def set_mode(self, m):
        self.mode, self.chart = m, False
        self.new_item()

    def _result(self, ok, answer, delay):
        self.flash = ("right" if ok else "wrong", answer, time.time() + delay)

    # ---- input ------------------------------------------------------------
    def handle(self, e):
        if e.type != pygame.KEYDOWN:
            return
        if e.key == pygame.K_ESCAPE:
            self.quit = True
        elif e.key == pygame.K_TAB:
            self.chart = not self.chart
        elif e.key == pygame.K_F2:
            self.set_mode(1)
        elif e.key == pygame.K_F3:
            self.set_mode(2)
        elif self.chart or (self.flash and self.flash[0]):
            return
        elif self.mode == 1 and e.unicode and e.unicode.isprintable() and e.unicode != " ":
            ok = self.tr.grade(self.target, e.unicode)
            self._result(ok, self.target, 0.3 if ok else 1.4)
        elif self.mode == 2:
            if e.key == pygame.K_RETURN and self.typed:
                ok = self.tr.grade_word(self.target, self.typed)
                self._result(ok, self.target, 0.5 if ok else 1.8)
            elif e.key == pygame.K_F4:
                self.tr.grade_word(self.target, self.typed, gave_up=True)
                self._result(False, self.target, 1.8)
            elif e.key == pygame.K_BACKSPACE:
                self.typed = self.typed[:-1]
            elif e.unicode and e.unicode.isprintable() and len(self.typed) < 16:
                self.typed += e.unicode.upper()

    def update(self):
        if self.flash and time.time() > self.flash[2]:
            self.new_item()

    # ---- drawing ----------------------------------------------------------
    def text(self, body, s, x, y, color=WHITE, big=False, center=False):
        t = (self.big if big else self.font).render(s, True, color)
        body.blit(t, (x - t.get_width() // 2 if center else x, y))

    def draw(self, body):
        body.fill(BG)
        w, h = body.get_size()
        tr = self.tr
        if self.chart:
            self.draw_chart(body, w, h)
        elif self.mode == 1:
            self.draw_glyph_drill(body, w, h)
        else:
            self.draw_word_drill(body, w, h)
        # footer: progress
        done, total = tr.mastered_count(), len(tr.order)
        bar = pygame.Rect(24, h - 58, w - 48, 10)
        pygame.draw.rect(body, (20, 45, 32), bar, border_radius=5)
        pygame.draw.rect(body, GREEN, (bar.x, bar.y, int(bar.w * done / total), bar.h), border_radius=5)
        s = tr.session
        self.text(body, f"mastered {done}/{total}   unlocked {tr.unlocked}/{total}   "
                        f"right {s['right']}  wrong {s['wrong']}  streak {s['streak']}  best {s['best']}",
                  24, h - 40, DIM)
        self.text(body, "F2 glyphs | F3 words | TAB map | ESC quit", 24, h - 22, DIM)

    def feedback_color(self):
        if self.flash:
            return GREEN if self.flash[0] == "right" else RED
        return WHITE

    def draw_glyph_drill(self, body, w, h):
        size = max(80, min(220, h // 3))
        cx = w // 2
        body.blit(self.g.get(self.target, size, self.feedback_color() if self.flash else GREEN),
                  (cx - size // 2, 40))
        y = 60 + size
        if self.flash and self.flash[0] == "wrong":
            self.text(body, f"it was   {self.target}", cx, y, RED, True, True)
        elif self.flash:
            self.text(body, "yes", cx, y, GREEN, True, True)
        elif self.first:
            self.text(body, f"new glyph:  {self.target}", cx, y, AMBER, True, True)
            self.text(body, "type it to learn it", cx, y + 44, DIM, False, True)
        else:
            self.text(body, "which character is this?", cx, y, WHITE, True, True)

    def draw_word_drill(self, body, w, h):
        word = self.target
        size = max(40, min(100, (w - 80) // max(1, len(word))))
        x0 = (w - size * len(word)) // 2
        for i, ch in enumerate(word):
            body.blit(self.g.get(ch, size, GREEN), (x0 + i * size, 50))
        y = 70 + size
        col = self.feedback_color()
        shown = self.typed if not self.flash or self.flash[0] == "right" else self.typed
        self.text(body, (shown or "_") + ("" if self.flash else " |"), w // 2, y, col, True, True)
        if self.flash and self.flash[0] == "wrong":
            self.text(body, f"answer: {self.flash[1]}", w // 2, y + 50, RED, True, True)
        else:
            self.text(body, "type what it says, Enter to check   (F4 = show answer)",
                      w // 2, y + 56, DIM, False, True)

    def draw_chart(self, body, w, h):
        self.text(body, "ALPHABET MAP   green = mastered   amber = learning   grey = locked "
                        "(TAB to close)", 24, 14, WHITE)
        size, gx = 46, max(70, min(110, (w - 80) // 10))
        gy = max(size + 26, min(96, (h - 150) // 6))
        for i, ch in enumerate(mc.LAYOUT):
            lv = self.tr.level(ch)
            col = {"mastered": GREEN, "learning": AMBER, "locked": DIM}[lv]
            x, y = 40 + (i % 10) * gx, 50 + (i // 10) * gy
            body.blit(self.g.get(ch, size, col), (x, y))
            self.text(body, ch, x + size // 2 - 5, y + size + 2, WHITE if lv != "locked" else DIM)


def run(args):
    pygame.init()
    dw, dh = pygame.display.get_desktop_sizes()[0]
    win = MacWindow(size=(min(1000, dw - 80), min(700, dh - 120)))
    win.open()
    raw, _ = load_glyphs()
    fonts = (pygame.font.SysFont("consolas,couriernew,monospace", 18),
             pygame.font.SysFont("consolas,couriernew,monospace", 34, bold=True))
    sampler = mc.Sampler(demo=args.demo).start()
    app = App(Glyphs(raw), tc.Trainer(), sampler, fonts)
    clock = pygame.time.Clock()
    while not (win.want_quit or app.quit):
        clock.tick(60)
        for e in pygame.event.get():
            if not win.handle_event(e):
                app.handle(e)
        win.update()
        app.update()
        app.draw(win.body())
        win.present()
    sampler.stop()
    pygame.quit()
