"""macwin.py - borderless window with a Mac-style title bar.

Red = close, yellow = minimise, green = fullscreen. Drag the bar to move the
window, drag the right/bottom edges or the bottom-right corner to resize.
F11 also toggles fullscreen; ESC leaves fullscreen.

The custom bar is Windows-only (it uses a few Win32 calls to move/resize a
borderless window). On other systems you simply get a normal window.
"""
import math
import os
import sys

import pygame
import pygame.gfxdraw

IS_WIN = sys.platform == "win32"
if IS_WIN:
    import ctypes
    from ctypes import wintypes
    try:
        ctypes.windll.user32.SetProcessDPIAware()      # crisp glyphs on scaled displays
    except Exception:
        pass
    try:                                               # own taskbar identity (so our icon shows)
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MatrixRain.Monitor")
    except Exception:
        pass
os.environ.setdefault("SDL_VIDEO_CENTERED", "1")

TITLE_H = 34
R = 7                                                   # light radius
LIGHTS = [(20, (255, 96, 92)), (42, (255, 189, 68)), (64, (39, 201, 63))]
BAR, LINE = (34, 38, 36), (12, 16, 14)
MIN_W, MIN_H = 420, 300
EDGE = 6


def _user32():
    u = ctypes.windll.user32
    u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    u.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                               ctypes.c_int, ctypes.c_int, wintypes.UINT]
    u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    u.SetForegroundWindow.argtypes = [wintypes.HWND]
    return u


def _cursor():
    pt = wintypes.POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


def _rect(hwnd):
    r = wintypes.RECT()
    _user32().GetWindowRect(hwnd, ctypes.byref(r))
    return r.left, r.top, r.right - r.left, r.bottom - r.top


def _place(hwnd, x, y, w, h):
    _user32().SetWindowPos(hwnd, None, x, y, w, h, 0x0004 | 0x0010)   # NOZORDER | NOACTIVATE


def _left_down():
    return bool(ctypes.windll.user32.GetAsyncKeyState(0x01) & 0x8000)


class MacWindow:
    def __init__(self, title="", size=(1100, 700), fullscreen=False):
        self.title, self.size, self.fullscreen = title, size, fullscreen
        self.want_quit = False
        self.chrome = IS_WIN
        self.icon = None                  # pygame surface used as window icon
        self.hidden = False               # True while parked in the tray
        self.minimise_to_tray = False     # yellow button hides to tray instead of taskbar
        self._drag = None
        self._resize = None
        self._font = None

    # ---- window lifecycle -------------------------------------------------
    def open(self, icon_path=None):
        self._font = pygame.font.SysFont("segoeui,arial", 13)
        if icon_path:
            try:
                self.icon = pygame.image.load(icon_path)
            except Exception:
                self.icon = None
        self._set_mode()

    def _set_mode(self):
        if self.icon is not None:
            pygame.display.set_icon(self.icon)
        if self.fullscreen:
            pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            pygame.mouse.set_visible(False)
        else:
            flags = pygame.RESIZABLE | (pygame.NOFRAME if self.chrome else 0)
            pygame.display.set_mode(self.size, flags)
            pygame.mouse.set_visible(True)
            if self.chrome:
                self._round_corners()
        pygame.display.set_caption("Matrix Rain")

    def _hwnd(self):
        return pygame.display.get_wm_info()["window"]

    def _round_corners(self):                           # Windows 11 only, harmless elsewhere
        try:
            pref = ctypes.c_int(2)                      # DWMWCP_ROUND
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                wintypes.HWND(self._hwnd()), 33, ctypes.byref(pref), 4)
        except Exception:
            pass

    def toggle_fullscreen(self):
        if not self.fullscreen:
            self.size = pygame.display.get_surface().get_size()
        self.fullscreen = not self.fullscreen
        self._drag = self._resize = None
        self._set_mode()

    def minimise(self):
        if self.minimise_to_tray:
            self.hide()
        else:
            pygame.display.iconify()

    def hide(self):
        """Take the window off the screen and the taskbar; it lives on in the tray."""
        self._drag = self._resize = None
        self.hidden = True
        try:
            if not IS_WIN:
                raise RuntimeError
            _user32().ShowWindow(self._hwnd(), 0)                  # SW_HIDE
        except Exception:
            pygame.display.iconify()

    def show(self):
        self.hidden = False
        try:
            if IS_WIN:
                u, hwnd = _user32(), self._hwnd()
                u.ShowWindow(hwnd, 9)                              # SW_RESTORE
                u.SetForegroundWindow(hwnd)
        except Exception:
            pass

    @property
    def th(self):
        """Height of the title bar (0 when there isn't one)."""
        return TITLE_H if (self.chrome and not self.fullscreen) else 0

    def body(self):
        """The area below the title bar. Fetch it fresh every frame."""
        s = pygame.display.get_surface()
        w, h = s.get_size()
        return s.subsurface((0, self.th, w, max(1, h - self.th)))

    # ---- input ------------------------------------------------------------
    def handle_event(self, e):
        """True if the window used the event (app should ignore it)."""
        if e.type == pygame.QUIT:
            self.want_quit = True
            return True
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_F11:
                self.toggle_fullscreen()
                return True
            if e.key == pygame.K_ESCAPE and self.fullscreen:
                self.toggle_fullscreen()
                return True
        if (self.chrome and not self.fullscreen
                and e.type == pygame.MOUSEBUTTONDOWN and e.button == 1):
            return self._press(e.pos)
        return False

    def _press(self, pos):
        x, y = pos
        w, h = pygame.display.get_surface().get_size()
        if y < TITLE_H:
            for i, (lx, _) in enumerate(LIGHTS):
                if math.hypot(x - lx, y - TITLE_H / 2) <= R + 3:
                    if i == 0:
                        self.want_quit = True
                    elif i == 1:
                        self.minimise()
                    else:
                        self.toggle_fullscreen()
                    return True
            self._drag = (_cursor(), _rect(self._hwnd()))
            return True
        corner = x >= w - 18 and y >= h - 18
        rx, ry = x >= w - EDGE or corner, y >= h - EDGE or corner
        if rx or ry:
            self._resize = (_cursor(), _rect(self._hwnd()), rx, ry)
            return True
        return False

    def update(self):
        """Call once per frame: carries out window drags and resizes."""
        if not (self.chrome and not self.fullscreen and (self._drag or self._resize)):
            return
        if not _left_down():
            self._drag = self._resize = None
            return
        cx, cy = _cursor()
        hwnd = self._hwnd()
        if self._drag:
            (sx, sy), (x, y, w, h) = self._drag
            _place(hwnd, x + cx - sx, y + cy - sy, w, h)
        else:
            (sx, sy), (x, y, w, h), gx, gy = self._resize
            _place(hwnd, x, y, max(MIN_W, w + cx - sx) if gx else w,
                   max(MIN_H, h + cy - sy) if gy else h)

    # ---- drawing ----------------------------------------------------------
    def present(self):
        """Draw the title bar over the frame and flip the display."""
        s = pygame.display.get_surface()
        if self.chrome and not self.fullscreen:
            self._draw_bar(s)
        pygame.display.flip()

    def _draw_bar(self, s):
        w = s.get_width()
        pygame.draw.rect(s, BAR, (0, 0, w, TITLE_H))
        pygame.draw.line(s, LINE, (0, TITLE_H - 1), (w, TITLE_H - 1))
        mx, my = pygame.mouse.get_pos()
        hover = my < TITLE_H and LIGHTS[0][0] - R - 8 <= mx <= LIGHTS[-1][0] + R + 8
        cy, dark = TITLE_H // 2, (60, 30, 30)
        for i, (lx, col) in enumerate(LIGHTS):
            pygame.gfxdraw.aacircle(s, lx, cy, R, col)
            pygame.gfxdraw.filled_circle(s, lx, cy, R, col)
            if not hover:
                continue
            if i == 0:                                   # x
                pygame.draw.line(s, dark, (lx - 3, cy - 3), (lx + 3, cy + 3), 2)
                pygame.draw.line(s, dark, (lx - 3, cy + 3), (lx + 3, cy - 3), 2)
            elif i == 1:                                 # minus
                pygame.draw.line(s, (90, 60, 10), (lx - 4, cy), (lx + 4, cy), 2)
            else:                                        # fullscreen arrows
                g = (15, 80, 25)
                pygame.draw.polygon(s, g, [(lx - 1, cy - 3), (lx + 3, cy - 3), (lx + 3, cy + 1)])
                pygame.draw.polygon(s, g, [(lx + 1, cy + 3), (lx - 3, cy + 3), (lx - 3, cy - 1)])
        if self.title:
            t = self._font.render(self.title, True, (150, 165, 155))
            s.blit(t, ((w - t.get_width()) // 2, (TITLE_H - t.get_height()) // 2))
