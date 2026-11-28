"""trainer_core.py - spaced-repetition logic for learning your alphabet (no pygame).

Glyphs are unlocked a few at a time, most-useful first (digits, then the letters
the monitor actually prints). Each glyph sits in a box 0-4: a correct answer moves
it up, a mistake drops it back to 0, and low boxes are asked more often.
Progress is saved to %APPDATA%\\MatrixRain\\progress.json.
"""
import json
import os
import random

import matrix_core as mc

# roughly the order you will meet them on screen (CPU, RAM, DSK, BAT, PRC, TOP, NEW...)
ORDER_HINT = "0123456789" + "CPURAMDSKBTONEWIHXLFGJQVYZ"
VOCAB = ["CPU", "RAM", "DSK", "BAT", "PRC", "TOP", "DN", "UP", "NEW",
         "CHROME", "CODE", "PYTHON", "STEAM", "SPOTIFY", "EDGE", "WORD"]
START, STEP, MASTERED = 6, 3, 3


def study_order():
    order = []
    for ch in ORDER_HINT + "".join(sorted(mc.LAYOUT)):
        if ch in mc.CHAR_TO_GLYPH and ch not in order:
            order.append(ch)
    return order


class Trainer:
    def __init__(self, path=None, rng=None):
        self.path = path or os.path.join(mc.APP_DIR, "progress.json")
        self.rng = rng or random.Random()
        self.order = study_order()
        self.box, self.seen, self.unlocked = {}, set(), START
        self.last = None
        self.session = dict(right=0, wrong=0, streak=0, best=0)
        self._load()

    # ---- persistence ------------------------------------------------------
    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                d = json.load(f)
            self.box = {c: int(b) for c, b in d.get("box", {}).items() if c in mc.CHAR_TO_GLYPH}
            self.seen = {c for c in d.get("seen", []) if c in mc.CHAR_TO_GLYPH}
            self.unlocked = max(START, min(len(self.order), int(d.get("unlocked", START))))
        except Exception:
            pass

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump({"box": self.box, "seen": sorted(self.seen),
                           "unlocked": self.unlocked}, f)
        except Exception:
            pass

    # ---- state ------------------------------------------------------------
    def active(self):
        return self.order[:self.unlocked]

    def level(self, ch):
        """'mastered' | 'learning' | 'locked'"""
        if ch not in self.active():
            return "locked"
        return "mastered" if self.box.get(ch, 0) >= MASTERED else "learning"

    def mastered_count(self):
        return sum(1 for c in self.order if self.box.get(c, 0) >= MASTERED)

    def is_new(self, ch):
        return ch not in self.seen

    # ---- single glyph drill ----------------------------------------------
    def pick(self):
        act = self.active()
        weights = [(5 - self.box.get(c, 0)) ** 2 for c in act]
        if self.last in act and len(act) > 1:
            weights[act.index(self.last)] = 0
        self.last = self.rng.choices(act, weights)[0]
        return self.last

    def _bump(self, ch, ok):
        self.box[ch] = min(4, self.box.get(ch, 0) + 1) if ok else 0
        self.seen.add(ch)

    def _tally(self, ok):
        s = self.session
        if ok:
            s["right"] += 1
            s["streak"] += 1
            s["best"] = max(s["best"], s["streak"])
        else:
            s["wrong"] += 1
            s["streak"] = 0

    def _maybe_unlock(self):
        if self.unlocked < len(self.order) and all(
                self.box.get(c, 0) >= 2 for c in self.active()):
            self.unlocked = min(len(self.order), self.unlocked + STEP)

    def grade(self, ch, typed):
        ok = typed.upper() == ch
        if self.is_new(ch):                 # first sight: copy-typing, not recall
            self.seen.add(ch)
            self.save()
            return ok
        self._bump(ch, ok)
        self._tally(ok)
        self._maybe_unlock()
        self.save()
        return ok

    # ---- word drill -------------------------------------------------------
    def pick_word(self, snap=None):
        r, act = self.rng, set(self.active())
        digits = [c for c in self.active() if c.isdigit()]
        live = []
        if snap:
            live = [t for t in mc.encode(snap)[0].values() if set(t) <= act]
        cands = [w for w in VOCAB if set(w) <= act]
        cands += [w + "".join(r.choice(digits) for _ in range(3))
                  for w in VOCAB[:7] if set(w) <= act and digits]
        if live and r.random() < 0.4:
            return r.choice(live)
        if cands:
            return r.choice(cands)
        return "".join(r.choice(self.active()) for _ in range(r.randint(2, 4)))

    def grade_word(self, word, typed, gave_up=False):
        typed = typed.upper()
        ok = typed == word and not gave_up
        for i, ch in enumerate(word):
            hit = i < len(typed) and typed[i] == ch and not gave_up
            if ok:
                self._bump(ch, True)
            elif not hit:
                self._bump(ch, False)
        self._tally(ok)
        self._maybe_unlock()
        self.save()
        return ok
