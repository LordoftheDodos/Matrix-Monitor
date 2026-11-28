"""launcher.py - turns what you type into 'open this' (pure stdlib, no pygame).

Used by the / palette in the rain and by `matrix open <thing>`.

Name lookup order for something like "roblox":
  1. an alias from config.json "apps"      2. a URL, or a file/folder that exists
  3. a program on PATH (notepad, code...)  4. a Start Menu shortcut by name (any installed app)
  5. a Store/UWP app by name (Get-StartApps)
If nothing matches you get a message instead of a Windows error sound.
"""
import json
import os
import shutil
import subprocess
import sys
import threading

IS_WIN = sys.platform == "win32"
BUILTINS = {"learn", "config", "help", "blue", "red", "fullscreen", "hide", "quit", "exit",
            "admin"}
NO_WINDOW = 0x08000000

_index = None            # {lowercase name: path} of Start Menu shortcuts
_uwp = None              # {lowercase name: AppUserModelID}
_lock = threading.Lock()


def parse(text, apps):
    """-> ("none", "") | ("builtin", name) | ("launch", command line)

    * a built-in word:               learn, config, help, blue, red, fullscreen, hide, quit
    * an alias from config "apps":   notes, files, code ...   (extra words are appended)
    * anything else is launched as typed: an app name, program, file, folder or URL
    * a leading ">" runs it in a terminal window that stays open:  > ipconfig /all
    """
    t = (text or "").strip()
    if not t:
        return "none", ""
    word, _, rest = t.partition(" ")
    if word.lower() in BUILTINS and not rest:
        return "builtin", word.lower()
    if t.startswith(">"):
        return "launch", ">" + t[1:].strip()
    if word.lower() in apps:
        return "launch", (apps[word.lower()] + " " + rest).strip()
    return "launch", t


# ---- finding installed apps ------------------------------------------------
def start_menu_dirs():
    dirs = []
    for env in ("APPDATA", "ProgramData"):
        base = os.environ.get(env)
        if base:
            dirs.append(os.path.join(base, "Microsoft", "Windows", "Start Menu", "Programs"))
    return dirs


def build_index():
    """Scan the Start Menu for shortcuts. Cheap (a few hundred files), done once."""
    global _index
    found = {}
    for root in start_menu_dirs():
        for d, _, files in os.walk(root):
            for f in files:
                stem, ext = os.path.splitext(f)
                if ext.lower() in (".lnk", ".url", ".appref-ms"):
                    found.setdefault(stem.lower(), os.path.join(d, f))
    with _lock:
        _index = found
    return found


def get_index():
    with _lock:
        have = _index
    return have if have is not None else build_index()


def build_uwp():
    """Store apps don't have shortcuts; ask PowerShell for them (takes a second or two)."""
    global _uwp
    found = {}
    if IS_WIN:
        try:
            out = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "Get-StartApps | ConvertTo-Json -Compress"],
                capture_output=True, text=True, timeout=15, creationflags=NO_WINDOW).stdout
            data = json.loads(out or "[]")
            for a in ([data] if isinstance(data, dict) else data):
                found.setdefault(str(a["Name"]).lower(), str(a["AppID"]))
        except Exception:
            pass
    with _lock:
        _uwp = found
    return found


def warm():
    """Build the lookup tables in the background so the first launch is instant."""
    def work():
        build_index()
        build_uwp()
    threading.Thread(target=work, daemon=True).start()


def best_match(name, table):
    """Exact name > starts with > contains. Among equals the shortest name wins."""
    n = name.lower().strip()
    for ok in (lambda k: k == n, lambda k: k.startswith(n), lambda k: n in k):
        hits = sorted((k for k in table if ok(k)), key=lambda k: (len(k), k))
        if hits:
            return hits[0]
    return None


def resolve(cmdline):
    """-> (kind, target, label) or (None, error message, "").

    kind: "file"  open with the shell (shortcut, document, folder, URL)
          "shell" run as a command
    """
    c = (cmdline or "").strip()
    if c.startswith(">"):
        inner = c[1:].strip()
        return ("shell", f'start "" cmd /k {inner}' if IS_WIN else inner, "terminal: " + inner)
    low = c.lower()
    if "://" in c or low.startswith(("www.", "mailto:")):
        return "file", ("https://" + c if low.startswith("www.") else c), c
    p = os.path.expandvars(os.path.expanduser(c.strip('"')))
    if os.path.exists(p):
        return "file", p, os.path.basename(p) or p
    first = c.split(" ", 1)[0].strip('"')
    if shutil.which(first):
        return "shell", (f'start "" {c}' if IS_WIN else c), first
    idx = get_index()
    hit = best_match(c, idx)
    if hit:
        return "file", idx[hit], os.path.splitext(os.path.basename(idx[hit]))[0]
    with _lock:
        uwp = _uwp
    if uwp is None:
        uwp = build_uwp()
    hit = best_match(c, uwp)
    if hit:
        return "shell", f'explorer "shell:AppsFolder\\{uwp[hit]}"', hit
    return None, f"couldn't find an app called '{c}'  (try its exact name, a full path, or add " \
                 f"it under \"apps\" in config.json)", ""


def quick_label(cmdline):
    """For the live hint while typing: the app we would open, or "" (never blocks)."""
    with _lock:
        idx, uwp = _index, _uwp
    c = (cmdline or "").strip()
    if not c or c.startswith(">"):
        return ""
    for table in (idx or {}, uwp or {}):
        hit = best_match(c, table)
        if hit:
            return hit
    return ""


def run_resolved(kind, target):
    """Start it detached from this window. Returns None on success or an error string."""
    try:
        if kind == "file":
            if hasattr(os, "startfile"):
                os.startfile(target)
            else:
                opener = shutil.which("xdg-open") or shutil.which("open")
                if not opener:
                    return "no way to open " + target
                subprocess.Popen([opener, target], stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
            return None
        kw = dict(shell=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                  stderr=subprocess.DEVNULL)
        if IS_WIN:
            kw["creationflags"] = NO_WINDOW             # hides the helper cmd, not the app
        else:
            kw["start_new_session"] = True
        subprocess.Popen(target, **kw)
        return None
    except Exception as e:
        return str(e)


def launch(cmdline):
    """resolve + run in one step. None on success, or an error string."""
    kind, target, _ = resolve(cmdline)
    return run_resolved(kind, target) if kind else target


def self_command(*args):
    """Command line that re-runs this app (works from source and from the .exe)."""
    if getattr(sys, "frozen", False):
        return [sys.executable, *args]
    return [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                         "matrix_monitor.py"), *args]


def is_admin():
    try:
        if IS_WIN:
            import ctypes
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        return os.geteuid() == 0
    except Exception:
        return False


def elevate(*args):
    """Re-open the app as administrator (Windows shows its UAC prompt). None = launched."""
    if not IS_WIN:
        return "elevation is Windows-only"
    try:
        import ctypes
        cmd = self_command(*args)
        params = " ".join(f'"{a}"' for a in cmd[1:])
        r = ctypes.windll.shell32.ShellExecuteW(None, "runas", cmd[0], params, None, 1)
        return None if r > 32 else "elevation was cancelled"
    except Exception as e:
        return str(e)


def spawn_self(*args):
    """Open another copy of the app (e.g. the practice drills)."""
    try:
        kw = {"creationflags": 0x00000008} if IS_WIN else {"start_new_session": True}
        subprocess.Popen(self_command(*args), stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)
        return None
    except Exception as e:
        return str(e)
