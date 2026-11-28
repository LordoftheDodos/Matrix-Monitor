"""Matrix-style system monitor: looks like rain to everyone else, readable to you.

Run `matrix help` (or press H in the rain) for the full command list.
"""
import argparse
import os
import sys
import time
import traceback

try:
    import pygame
except ImportError:
    sys.exit("pygame is missing. Run:  pip install pygame psutil pystray pillow")

import launcher
import matrix_core as mc
from assets import build_tints, load_glyphs, resource_path
from helptext import TEXT as HELP_TEXT
from macwin import MacWindow
from zoom import ZoomDive

BG = (0, 8, 4)
GREEN, DIM, RED, WHITE = (150, 255, 190), (60, 140, 90), (255, 110, 100), (230, 245, 235)


def draw_glow(surf):
    w, h = surf.get_size()
    small = pygame.transform.smoothscale(surf, (max(1, w // 5), max(1, h // 5)))
    small.fill((150, 150, 150), special_flags=pygame.BLEND_RGB_MULT)
    surf.blit(pygame.transform.smoothscale(small, (w, h)), (0, 0),
              special_flags=pygame.BLEND_RGB_ADD)


def draw_chart(surf, raw, font):
    w, h = surf.get_size()
    surf.fill(BG)
    surf.blit(font.render("ALPHABET CHART - each glyph next to the character it is mapped to. "
                          "Fix mismatches with: matrix config   (F1 to close)", True, GREEN), (24, 14))
    if mc.CONFIG_ERROR:
        surf.blit(font.render(mc.CONFIG_ERROR, True, RED), (24, 38))
    size, gx = 48, max(70, min(110, (w - 80) // 10))
    gy = max(size + 26, min(96, (h - 120) // 6))
    for i, (s, _) in enumerate(raw):
        g = pygame.transform.smoothscale(s, (size, size))
        g.fill((120, 255, 170, 255), special_flags=pygame.BLEND_RGBA_MULT)
        x, y = 40 + (i % 10) * gx, 70 + (i // 10) * gy
        surf.blit(g, (x, y))
        surf.blit(font.render(mc.LAYOUT[i], True, WHITE), (x + size // 2 - 5, y + size + 2))


def panel(surf, font, lines, x, y, width=None, alpha=200, color=GREEN):
    rendered = [font.render(ln, True, color) for ln in lines]
    pw = (width or max(t.get_width() for t in rendered) + 24)
    ph = len(rendered) * (font.get_height() + 4) + 16
    box = pygame.Surface((pw, ph), pygame.SRCALPHA)
    box.fill((0, 0, 0, alpha))
    for i, t in enumerate(rendered):
        box.blit(t, (12, 8 + i * (font.get_height() + 4)))
    surf.blit(box, (min(x, surf.get_width() - pw - 4), min(y, surf.get_height() - ph - 4)))


def run_rain(args):
    if not args.demo:
        try:
            import psutil  # noqa: F401
        except ImportError:
            sys.exit("psutil is missing. Run:  pip install psutil")
    pygame.init()
    dw, dh = pygame.display.get_desktop_sizes()[0]
    opening = bool(args.open_text)                 # `matrix open ...`: dive, launch, exit
    win = MacWindow(size=(int(dw * 0.7), int(dh * 0.7)), fullscreen=args.fullscreen or opening)
    win.open(resource_path("icon.png"))

    cell = args.cell or mc.CELL_DEFAULT
    raw, _ = load_glyphs()
    tints = build_tints(raw, cell)
    font = pygame.font.SysFont("consolas,couriernew,monospace", 18)
    sampler = mc.Sampler(demo=args.demo).start()

    tray = None
    if mc.TRAY_ENABLED and not args.no_tray and not opening:
        from tray import Tray
        tray = Tray(resource_path("icon.png"))
        if not tray.start():
            tray = None
    win.minimise_to_tray = tray is not None

    field, size, dive = None, None, None
    glow, chart, helping = True, False, False
    palette, typed, message, message_until = False, "", "", 0.0
    quit_at = None                                 # `matrix open` that failed: leave after the message
    launcher.warm()                                # index installed apps in the background
    start = last_alert = time.time()
    clock = pygame.time.Clock()
    finish_after_dive = opening

    def say(text, secs=3.0):
        nonlocal message, message_until
        message, message_until = text, time.time() + secs

    def start_dive(cmdline):
        """Find the app FIRST; only dive if there is something to open."""
        nonlocal dive
        if dive:
            return False
        kind, target, label = launcher.resolve(cmdline)
        if not kind:
            say(target, 5)                                   # target holds the error text
            return False
        ox_now = (win.body().get_width() - field.ncols * cell) // 2

        def go():
            err = launcher.run_resolved(kind, target)
            if err:
                say("could not open " + label + ": " + err, 6)
        dive = ZoomDive(field, raw, cell, ox_now, lambda: sampler.snap, go,
                        duration=mc.ZOOM_SECONDS)
        return True

    def run_text(text):
        """Everything typed in the / palette and given to `matrix open`."""
        nonlocal chart, helping
        kind, what = launcher.parse(text, mc.APPS)
        if kind == "none":
            return
        if kind == "launch":
            start_dive(what)
            return
        if what in ("quit", "exit"):
            win.want_quit = True
        elif what == "learn":
            err = launcher.spawn_self("learn")
            say(err or "opening practice mode...")
        elif what == "config":
            open_config()
        elif what == "help":
            helping = True
        elif what == "blue":
            field.set_real(False)
        elif what == "red":
            field.set_real(True)
        elif what == "fullscreen":
            win.toggle_fullscreen()
        elif what == "hide":
            win.hide()
        elif what == "admin":
            if launcher.is_admin():
                say("already running as administrator")
            else:
                err = launcher.elevate()
                if err:
                    say(err, 4)
                else:
                    win.want_quit = True

    def open_config():
        if hasattr(os, "startfile"):
            os.startfile(mc.CONFIG_PATH)
        else:
            say(mc.CONFIG_PATH, 5)

    while not win.want_quit:
        dt = min(0.1, clock.tick(60 if not win.hidden else 8) / 1000)

        if tray:
            for action in tray.drain():
                if action == "toggle":
                    win.show() if win.hidden else win.hide()
                elif action == "fullscreen":
                    win.show()
                    win.toggle_fullscreen()
                elif action == "pill" and field:
                    field.set_real(not field.show_real)
                elif action == "learn":
                    launcher.spawn_self("learn")
                elif action == "config":
                    open_config()
                elif action == "quit":
                    win.want_quit = True

        for e in pygame.event.get():
            if win.handle_event(e):
                continue
            if e.type != pygame.KEYDOWN:
                continue
            if palette:                                        # typing a command
                if e.key == pygame.K_ESCAPE:
                    palette, typed = False, ""
                elif e.key == pygame.K_RETURN:
                    text, palette, typed = typed, False, ""
                    run_text(text)
                elif e.key == pygame.K_BACKSPACE:
                    typed = typed[:-1]
                elif e.unicode and e.unicode.isprintable() and len(typed) < 120:
                    typed += e.unicode
                continue
            if dive:
                continue
            if e.key == pygame.K_ESCAPE:
                if helping:
                    helping = False
                else:
                    win.want_quit = True
            elif e.unicode == "/" or e.key == pygame.K_BACKQUOTE:
                palette, typed, helping = True, "", False
            elif e.key == pygame.K_b and field:
                field.set_real(not field.show_real)
            elif e.key == pygame.K_F1:
                chart = not chart
            elif e.key == pygame.K_h:
                helping = not helping
            elif e.key == pygame.K_g:
                glow = not glow
        win.update()

        if win.hidden:                                        # parked in the tray: stay quiet
            continue

        body = win.body()
        bw, bh = body.get_size()
        ncols, nrows = max(1, bw // cell), bh // cell + 1
        if size != (ncols, nrows):
            size = (ncols, nrows)
            if field is None:
                field = mc.RainField(ncols, nrows, passphrase=args.passphrase or mc.PASSPHRASE)
            else:
                field.resize(ncols, nrows)
            dive = dive if dive is None else dive         # a resize mid-dive just keeps going
        ox = (bw - ncols * cell) // 2

        field.step(dt, sampler.snap)
        if sampler.new_procs and time.time() - last_alert > 0.6:
            field.alert(sampler.new_procs.popleft())
            last_alert = time.time()

        if opening:                                          # `matrix open`: go straight in
            opening = False
            run_text(args.open_text)
            if not dive:                                     # not found / builtin: show why, then leave
                finish_after_dive = False
                quit_at = time.time() + 4.0
        if quit_at and time.time() > quit_at:
            win.want_quit = True

        if dive:
            dive.step(dt)
            dive.draw(body)
            win.present()
            if dive.done:
                dive = None
                if finish_after_dive:
                    break
            continue

        if chart:
            draw_chart(body, raw, font)
            win.present()
            continue

        body.fill(BG)
        for col, row, g, lvl, hue in field.cells():
            body.blit(tints[hue][lvl][g], (ox + col * cell, row * cell))
        if glow:
            draw_glow(body)

        mx, my = pygame.mouse.get_pos()
        my -= win.th
        if pygame.key.get_pressed()[pygame.K_TAB] and not palette:
            hl = pygame.Surface((cell, bh), pygame.SRCALPHA)
            hl.fill((255, 255, 255, 26))
            for col in field.secret.values():
                body.blit(hl, (ox + col * cell, 0))
            lines = [field.pretty[n] for n in mc.CHANNEL_NAMES if n in field.pretty]
            if not field.show_real:
                lines = ["BLUE PILL: data columns hidden (press B)"]
            panel(body, font, lines, 16, 16, width=380, alpha=185)
        elif field.show_real and pygame.mouse.get_focused() and 0 <= my < bh and not palette:
            name = field.col_name.get((mx - ox) // cell)
            if name in field.pretty:
                panel(body, font, [field.pretty[name]], mx + 14, my + 14)

        if helping:
            panel(body, pygame.font.SysFont("consolas,couriernew,monospace", 15),
                  HELP_TEXT.strip("\n").splitlines(), 16, 16, alpha=225, color=GREEN)
        elif time.time() - start < 8 and not palette:
            body.blit(font.render("TAB decode | hover a column | / command line | B blue pill | "
                                  "H help | F11 fullscreen", True, DIM), (16, bh - 28))
        if palette:
            hint = ""
            kind, what = launcher.parse(typed, mc.APPS)
            if kind == "builtin":
                hint = "   ->  " + what
            elif kind == "launch":
                found = launcher.quick_label(what)           # app we'd open (from the Start Menu)
                hint = "   ->  " + (found or what)
            bar = pygame.Surface((bw, 44), pygame.SRCALPHA)
            bar.fill((0, 20, 10, 235))
            body.blit(bar, (0, bh - 44))
            body.blit(font.render("> " + typed + ("_" if int(time.time() * 2) % 2 == 0 else " "),
                                  True, WHITE), (16, bh - 34))
            if hint:
                x = 16 + font.size("> " + typed + "_")[0]
                body.blit(font.render(hint, True, DIM), (x, bh - 34))
        elif time.time() < message_until:
            panel(body, font, [message], 16, bh - 52, alpha=220)
        win.present()

    if tray:
        tray.stop()
    sampler.stop()
    pygame.quit()


def show_help():
    path = os.path.join(mc.APP_DIR, "COMMANDS.txt")
    try:
        os.makedirs(mc.APP_DIR, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(HELP_TEXT.strip("\n") + "\n")
        if hasattr(os, "startfile"):
            os.startfile(path)
            return
    except Exception:
        pass
    print(HELP_TEXT)


def log_crash():
    """With the windowless .exe there is no console, so keep errors in a file."""
    try:
        os.makedirs(mc.APP_DIR, exist_ok=True)
        with open(os.path.join(mc.APP_DIR, "error.log"), "a", encoding="utf-8") as f:
            f.write(time.ctime() + "\n" + traceback.format_exc() + "\n")
    except Exception:
        pass


def main():
    ap = argparse.ArgumentParser(prog="matrix", description="Matrix rain system monitor",
                                 add_help=False)
    ap.add_argument("command", nargs="?", default="run",
                    choices=["run", "learn", "config", "open", "help", "admin"])
    ap.add_argument("rest", nargs="*", help="what to open (for `matrix open`)")
    ap.add_argument("--demo", action="store_true", help="fake stats instead of psutil")
    ap.add_argument("--fullscreen", action="store_true", help="start fullscreen")
    ap.add_argument("--no-tray", action="store_true", help="no tray icon")
    ap.add_argument("--cell", type=int, default=0, help="glyph size in px (default from config)")
    ap.add_argument("--passphrase", default=os.environ.get("MATRIX_PASS"))
    ap.add_argument("-h", "--help", action="store_true")
    args = ap.parse_args()
    args.open_text = " ".join(args.rest).strip() if args.command == "open" else ""

    if args.help or args.command == "help":
        show_help()
        return
    if args.command == "config":
        if hasattr(os, "startfile"):
            os.startfile(mc.CONFIG_PATH)
        else:
            print(mc.CONFIG_PATH)
        return
    if args.command == "admin":
        err = launcher.elevate()
        if err:
            print(err)
        return
    if args.command == "open" and not args.open_text:
        print("usage: matrix open <app, file, folder, URL or alias>   e.g. matrix open notes")
        return
    if args.command == "learn":
        import learn
        learn.run(args)
    else:
        run_rain(args)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        log_crash()
        raise
