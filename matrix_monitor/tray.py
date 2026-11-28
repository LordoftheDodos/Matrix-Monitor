"""tray.py - system-tray icon (needs: pip install pystray pillow).

Menu clicks are not handled here: they are queued as short names and the main
loop picks them up with drain(), so all window work stays on the main thread.
"""
import queue


class Tray:
    def __init__(self, icon_path):
        self.icon_path = icon_path
        self.q = queue.SimpleQueue()
        self.icon = None

    def start(self):
        """True if the tray icon is up, False if pystray/pillow aren't installed."""
        try:
            import pystray
            from PIL import Image
            image = Image.open(self.icon_path).convert("RGBA")
        except Exception:
            return False

        def put(name):
            return lambda icon, item: self.q.put(name)

        menu = pystray.Menu(
            pystray.MenuItem("Show / hide", put("toggle"), default=True),
            pystray.MenuItem("Fullscreen", put("fullscreen")),
            pystray.MenuItem("Blue pill / red pill", put("pill")),
            pystray.MenuItem("Practice alphabet", put("learn")),
            pystray.MenuItem("Open settings", put("config")),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit", put("quit")),
        )
        self.icon = pystray.Icon("matrixrain", image, "Matrix Rain", menu)
        try:
            self.icon.run_detached()
        except Exception:
            self.icon = None
            return False
        return True

    def drain(self):
        out = []
        while not self.q.empty():
            out.append(self.q.get_nowait())
        return out

    def stop(self):
        if self.icon:
            try:
                self.icon.stop()
            except Exception:
                pass
