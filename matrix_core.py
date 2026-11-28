"""matrix_core.py - rain simulation + system sampler + config.

Pure Python (psutil only for live stats), no pygame, so it can be tested anywhere.

HOW THE DISGUISE WORKS
  * Every column is just a falling stream of your glyphs.
  * A few secret columns (positions derived from the passphrase) carry real data,
    written in YOUR alphabet (see layout_rows in config.json). Everyone else sees
    random rain.
  * Real columns fall a touch slower and steadier than decoys (REAL_SPEED vs
    DECOY_SPEED): a tell only you know to look for.
"""
import collections
import json
import math
import os
import random
import threading
import time

APP_DIR = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "MatrixRain")
CONFIG_PATH = os.path.join(APP_DIR, "config.json")
SAFE = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")

# ----------------------------------------------------------------------------
# YOUR ALPHABET: one string per ROW of your glyph sheet (10, 10, 10, 10, 10, 3).
# Row 1 is 0-9. The rest is my best GUESS: press F1 in the app to see each glyph
# next to the character it is mapped to, then fix layout_rows in config.json
# (run "matrix config") until every glyph matches your design.
# ----------------------------------------------------------------------------
DEFAULT_ROWS = ["0123456789", "=-'.|+>:*<", "ABCDEFGHIJ", "KLMNOPQRST",
                "UVWXYZ%/_#", "@&!"]
ALL_CHANNEL_NAMES = ["CPU", "RAM", "DISK", "DOWN", "UP", "BATT", "PROCS", "TOP",
                     "SWAP", "UPTIME", "DREAD", "DWRITE", "CONNS", "TOPMEM"]
DEFAULT_CONFIG = {
    "note": "layout_rows: one string per row of your glyph sheet, left to right "
            "(53 different characters in total, must include A-Z and 0-9). "
            "passphrase decides which columns are real. channels: which readouts to "
            "hide in the rain. apps: shortcut names for the / palette and 'matrix open'. "
            "Restart the app after editing.",
    "passphrase": "change me",
    "cell": 26,
    "tray": True,
    "zoom_seconds": 2.6,
    "layout_rows": DEFAULT_ROWS,
    "channels": ALL_CHANNEL_NAMES,
    "apps": {"notes": "notepad", "files": "explorer", "terminal": "cmd",
             "code": "code", "browser": "https://www.google.com"},
}
CONFIG_ERROR = ""


def load_config():
    """Read %APPDATA%\\MatrixRain\\config.json (created on first run)."""
    global CONFIG_ERROR
    cfg = dict(DEFAULT_CONFIG)
    try:
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, encoding="utf-8") as f:
                cfg.update(json.load(f))
        else:
            os.makedirs(APP_DIR, exist_ok=True)
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(DEFAULT_CONFIG, f, indent=2)
    except Exception as e:
        CONFIG_ERROR = f"config.json problem: {e}"
    rows = cfg.get("layout_rows")
    layout = "".join(rows) if isinstance(rows, list) and all(isinstance(r, str) for r in rows) else ""
    if len(layout) != 53 or len(set(layout)) != 53 or not SAFE <= set(layout):
        CONFIG_ERROR = CONFIG_ERROR or (
            f"layout_rows needs 53 different characters incl. A-Z and 0-9 "
            f"(found {len(layout)}); using the default layout")
        layout = "".join(DEFAULT_ROWS)
    return cfg, layout


CONFIG, LAYOUT = load_config()
GLYPH_COUNT = len(LAYOUT)
CHAR_TO_GLYPH = {c: i for i, c in enumerate(LAYOUT)}

PASSPHRASE = str(CONFIG.get("passphrase", "change me"))   # decides which columns are real
CELL_DEFAULT = int(CONFIG.get("cell", 26))
TRAY_ENABLED = bool(CONFIG.get("tray", True))
ZOOM_SECONDS = float(CONFIG.get("zoom_seconds", 2.6))
APPS = {str(k).lower(): str(v) for k, v in (CONFIG.get("apps") or {}).items()}

REAL_SPEED = (9.0, 12.0)          # rows/sec for data columns
DECOY_SPEED = (7.0, 22.0)         # rows/sec for everything else
LEVELS = 12                       # brightness steps (index LEVELS = bright head)
HUES = 8                          # green -> amber -> red steps (CPU load)
HUE_STOPS = [(25, 255, 110), (255, 200, 30), (255, 45, 40)]

# new processes that are too common to be worth an alert
NOISY = {"conhost.exe", "backgroundtaskhost.exe", "searchprotocolhost.exe",
         "searchfilterhost.exe", "smartscreen.exe", "audiodg.exe", "wmiprvse.exe",
         "taskhostw.exe", "runtimebroker.exe", "dllhost.exe", "sppsvc.exe"}


# ----------------------------------------------------------------------------
# colour helpers (shared by the pygame front end and the test renderer)
# ----------------------------------------------------------------------------
def base_rgb(hue):
    t = hue / (HUES - 1)
    a, b, u = ((HUE_STOPS[0], HUE_STOPS[1], t * 2) if t < 0.5
               else (HUE_STOPS[1], HUE_STOPS[2], (t - 0.5) * 2))
    return tuple(a[i] + (b[i] - a[i]) * u for i in range(3))


def tint_rgb(hue, level):
    base = base_rgb(hue)
    if level >= LEVELS:                                   # bright head
        return tuple(int(0.8 * w + 0.2 * c) for w, c in zip((235, 255, 240), base))
    f = 0.10 + 0.90 * (level / (LEVELS - 1)) ** 1.5
    return tuple(int(c * f) for c in base)


# ----------------------------------------------------------------------------
# encoding stats into your alphabet
# ----------------------------------------------------------------------------
def clean(s, n):
    s = (s or "").upper().removesuffix(".EXE")
    return "".join(ch for ch in s if ch in SAFE)[:n]


def _p(x):
    return int(max(0, min(999, round(x))))


def _k(x):
    return int(max(0, min(9999, round(x))))


# (name, encoded text or None, plain-text readout)
ALL_CHANNELS = [
    ("CPU",    lambda s: f"CPU{_p(s['cpu']):03d}",   lambda s: f"CPU     {s['cpu']:.0f}%"),
    ("RAM",    lambda s: f"RAM{_p(s['ram']):03d}",   lambda s: f"RAM     {s['ram']:.0f}%"),
    ("DISK",   lambda s: f"DSK{_p(s['disk']):03d}",  lambda s: f"DISK    {s['disk']:.0f}% used"),
    ("DOWN",   lambda s: f"DN{_k(s['down']):04d}",   lambda s: f"DOWN    {s['down']:.0f} KB/s"),
    ("UP",     lambda s: f"UP{_k(s['up']):04d}",     lambda s: f"UP      {s['up']:.0f} KB/s"),
    ("BATT",   lambda s: None if s["bat"] is None else f"BAT{_p(s['bat']):03d}",
               lambda s: f"BATT    {s['bat']:.0f}%"),
    ("PROCS",  lambda s: f"PRC{_k(s['procs']):04d}", lambda s: f"PROCS   {s['procs']}"),
    ("TOP",    lambda s: ("TOP" + clean(s["top"], 9)) if clean(s["top"], 9) else None,
               lambda s: f"TOP     {s['top']} ({s['top_cpu']:.0f}% cpu)"),
    ("SWAP",   lambda s: f"SWP{_p(s.get('swap', 0)):03d}",
               lambda s: f"SWAP    {s.get('swap', 0):.0f}%"),
    ("UPTIME", lambda s: f"UPT{_k(s.get('uptime', 0)):04d}",
               lambda s: f"UPTIME  {s.get('uptime', 0):.1f} hours"),
    ("DREAD",  lambda s: f"DR{_k(s.get('dr', 0)):04d}",
               lambda s: f"DISK RD {s.get('dr', 0):.0f} KB/s"),
    ("DWRITE", lambda s: f"DW{_k(s.get('dw', 0)):04d}",
               lambda s: f"DISK WR {s.get('dw', 0):.0f} KB/s"),
    ("CONNS",  lambda s: f"CON{_k(s.get('conns', 0)):04d}",
               lambda s: f"CONNS   {s.get('conns', 0)} open"),
    ("TOPMEM", lambda s: ("MEM" + clean(s.get("topmem", ""), 9)) if clean(s.get("topmem", ""), 9) else None,
               lambda s: f"TOPMEM  {s.get('topmem', '')} ({s.get('topmem_mb', 0):.0f} MB)"),
]


def _enabled_channels():
    want = CONFIG.get("channels")
    names = [n for n in ALL_CHANNEL_NAMES if isinstance(want, list) and n in want]
    return names or list(ALL_CHANNEL_NAMES)


# order is fixed (ALL_CHANNEL_NAMES) so existing column positions never move
CHANNELS = [c for c in ALL_CHANNELS if c[0] in _enabled_channels()]
CHANNEL_NAMES = [c[0] for c in CHANNELS]


def encode(snap):
    texts, pretty = {}, {}
    for name, enc, pre in CHANNELS:
        t = enc(snap)
        if t:
            texts[name] = t
            pretty[name] = pre(snap)
    return texts, pretty


def secret_columns(ncols, names, passphrase):
    """Same passphrase -> same (proportional) column positions every run."""
    rng = random.Random(passphrase)
    cols, used = {}, set()
    roomy = ncols >= 3 * len(names) + 1
    for name in names:
        c = int(rng.random() * ncols)
        while c in used or (roomy and ((c - 1) in used or (c + 1) in used)):
            c = (c + 1) % ncols
        used.add(c)
        cols[name] = c
    return cols


# ----------------------------------------------------------------------------
# system sampler (background thread)
# ----------------------------------------------------------------------------
def blank_snapshot():
    return dict(cpu=0.0, ram=0.0, disk=0.0, down=0.0, up=0.0, bat=None, procs=0,
                top="", top_cpu=0.0, swap=0.0, uptime=0.0, dr=0.0, dw=0.0,
                conns=0, topmem="", topmem_mb=0.0)


class Sampler:
    def __init__(self, demo=False):
        self.demo = demo
        self.snap = blank_snapshot()
        self.new_procs = collections.deque(maxlen=20)
        self._stop = False
        self._thread = threading.Thread(target=self._demo if demo else self._run,
                                        daemon=True)

    def start(self):
        self._thread.start()
        return self

    def stop(self):
        self._stop = True

    def _demo(self):
        t0 = time.time()
        names = ["chrome.exe", "code.exe", "python.exe", "spotify.exe", "notepad.exe"]
        while not self._stop:
            t = time.time() - t0
            cpu = max(0.0, min(100.0, 40 + 35 * math.sin(t / 7) + random.uniform(-4, 4)))
            self.snap = dict(cpu=cpu, ram=62 + 5 * math.sin(t / 20), disk=73.0,
                             down=abs(900 * math.sin(t / 5)) + random.uniform(0, 80),
                             up=120 * abs(math.sin(t / 9)), bat=84.0, procs=312,
                             top="chrome.exe", top_cpu=cpu / 3, swap=18.0, uptime=7.5 + t / 3600,
                             dr=abs(300 * math.sin(t / 4)), dw=abs(150 * math.sin(t / 6)),
                             conns=148, topmem="chrome.exe", topmem_mb=1450.0)
            if random.random() < 0.06:
                self.new_procs.append(random.choice(names))
            time.sleep(0.5)

    def _run(self):
        import psutil
        ncpu = psutil.cpu_count() or 1
        root = os.path.abspath(os.sep)                 # C:\ on Windows
        net, last = psutil.net_io_counters(), time.time()
        try:
            dio = psutil.disk_io_counters()
        except Exception:
            dio = None
        known = set(psutil.pids())
        conns, tick = 0, 0
        psutil.cpu_percent(None)
        while not self._stop:
            time.sleep(1.0)
            tick += 1
            try:
                now = time.time()
                dt = max(1e-3, now - last)
                n2 = psutil.net_io_counters()
                down = (n2.bytes_recv - net.bytes_recv) / dt / 1024
                up = (n2.bytes_sent - net.bytes_sent) / dt / 1024
                net, last = n2, now

                dr = dw = 0.0
                try:
                    d2 = psutil.disk_io_counters()
                    if dio and d2:
                        dr = (d2.read_bytes - dio.read_bytes) / dt / 1024
                        dw = (d2.write_bytes - dio.write_bytes) / dt / 1024
                    dio = d2
                except Exception:
                    pass

                top, top_cpu, topmem, topmem_mb, pids = "", 0.0, "", 0.0, set()
                for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info"]):
                    info = p.info
                    name = info["name"] or ""
                    pids.add(info["pid"])
                    if info["pid"] not in known and name and name.lower() not in NOISY:
                        self.new_procs.append(name)
                    if info["pid"] == 0 or "idle" in name.lower():
                        continue
                    c = (info["cpu_percent"] or 0.0) / ncpu
                    if c > top_cpu:
                        top, top_cpu = name, c
                    mi = info.get("memory_info")
                    mb = (mi.rss / 1048576) if mi else 0.0
                    if mb > topmem_mb:
                        topmem, topmem_mb = name, mb
                known = pids

                if tick % 5 == 1:                      # connection count is slower: every 5s
                    try:
                        conns = len(psutil.net_connections(kind="inet"))
                    except Exception:
                        pass
                try:
                    b = psutil.sensors_battery()
                    bat = b.percent if b else None
                except Exception:
                    bat = None
                self.snap = dict(cpu=psutil.cpu_percent(None),
                                 ram=psutil.virtual_memory().percent,
                                 disk=psutil.disk_usage(root).percent,
                                 down=down, up=up, bat=bat, procs=len(pids),
                                 top=top, top_cpu=top_cpu,
                                 swap=psutil.swap_memory().percent,
                                 uptime=(time.time() - psutil.boot_time()) / 3600,
                                 dr=dr, dw=dw, conns=conns,
                                 topmem=topmem, topmem_mb=topmem_mb)
            except Exception:
                pass                                   # keep the last good snapshot


# ----------------------------------------------------------------------------
# the rain
# ----------------------------------------------------------------------------
class Stream:
    __slots__ = ("cells", "head", "speed", "fixed", "hue", "delay")


class RainField:
    def __init__(self, ncols, nrows, passphrase=PASSPHRASE, seed=None):
        self.rng = random.Random(seed)
        self.passphrase = passphrase
        self.show_real = True
        self.texts, self.pretty = {}, {}
        self.hue_f, self.hue = 0.0, 0
        self.speed_mult, self.density = 1.0, 1.0
        self.resize(ncols, nrows)

    def resize(self, ncols, nrows):
        self.ncols, self.nrows = ncols, nrows
        self.secret = secret_columns(ncols, CHANNEL_NAMES, self.passphrase)
        self.col_name = {c: n for n, c in self.secret.items()}
        self.streams = [self._spawn(c, initial=True) for c in range(ncols)]

    def set_real(self, on):
        """Red pill (True) = data columns on. Blue pill (False) = pure decoy rain."""
        self.show_real = on
        for c in self.col_name:
            self.streams[c] = self._spawn(c, initial=True)

    def _rnd(self):
        return self.rng.randrange(GLYPH_COUNT)

    def _spawn(self, col, initial=False, delay=0.0):
        r = self.rng
        s = Stream()
        s.hue, s.fixed, s.delay = None, (0, 0), delay
        name = self.col_name.get(col)
        text = self.texts.get(name) if (name and self.show_real) else None
        if text:
            msg = [CHAR_TO_GLYPH[c] for c in text]
            pad = r.randint(1, 8)
            s.cells = [self._rnd() for _ in range(pad)] + msg + [self._rnd()]
            s.fixed = (pad, pad + len(msg))
            s.speed = r.uniform(*REAL_SPEED)
        else:
            s.cells = [self._rnd() for _ in range(r.randint(8, 26))]
            s.speed = r.uniform(*DECOY_SPEED)
        s.head = (r.uniform(-0.3 * self.nrows, self.nrows) if initial
                  else -r.uniform(0, 3))
        return s

    def alert(self, proc_name):
        """'Agent Smith': a red stream announcing a new process (in your alphabet)."""
        free = [c for c in range(self.ncols)
                if c not in self.col_name and self.streams[c].hue is None]
        if not free:
            return
        msg = [CHAR_TO_GLYPH[c] for c in "NEW" + clean(proc_name, 12)]
        s = Stream()
        s.cells = [self._rnd(), self._rnd()] + msg + [self._rnd()]
        s.fixed, s.speed, s.head = (2, 2 + len(msg)), 14.0, -1.0
        s.hue, s.delay = HUES - 1, 0.0
        self.streams[self.rng.choice(free)] = s

    def step(self, dt, snap):
        r = self.rng
        cpu = snap.get("cpu", 0.0)
        self.texts, self.pretty = encode(snap)
        self.speed_mult = 0.8 + 1.2 * min(cpu, 100) / 100       # busier = faster
        self.density = 0.5 + 0.5 * min(cpu, 60) / 60            # busier = denser
        target = max(0.0, min(1.0, (cpu - 45) / 50)) * (HUES - 1)
        self.hue_f += (target - self.hue_f) * min(1.0, dt * 1.5)
        self.hue = int(round(self.hue_f))

        for col, s in enumerate(self.streams):
            if s.delay > 0:
                s.delay -= dt
                continue
            s.head += s.speed * self.speed_mult * dt
            cells, n = s.cells, len(s.cells)
            if r.random() < 14 * dt:                            # flickering head
                cells[-1] = self._rnd()
            if r.random() < n * 0.25 * dt:                      # slow mutation
                i = r.randrange(n)
                if not (s.fixed[0] <= i < s.fixed[1]):
                    cells[i] = self._rnd()
            if s.head - n > self.nrows:
                self.streams[col] = self._spawn(
                    col, delay=r.random() * 1.5 / self.density)

    def cells(self):
        """-> [(col, row, glyph, level, hue)] for everything currently on screen."""
        out, n = [], self.nrows
        for col, s in enumerate(self.streams):
            if s.delay > 0:
                continue
            head, L = math.floor(s.head), len(s.cells)
            hue = self.hue if s.hue is None else s.hue
            for k in range(L):
                row = head - (L - 1 - k)
                if 0 <= row < n:
                    lvl = LEVELS if k == L - 1 else int(1 + (LEVELS - 2) * ((k + 1) / L) ** 1.4)
                    out.append((col, row, s.cells[k], lvl, hue))
        return out
