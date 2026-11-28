"""launcher.py - turns what you type into 'open this' (pure stdlib, no pygame).

Used by the / palette in the rain and by `matrix open <thing>`.
"""
import os
import subprocess
import sys

IS_WIN = sys.platform == "win32"
BUILTINS = {"learn", "config", "help", "blue", "red", "fullscreen", "hide", "quit", "exit",
            "admin"}


def parse(text, apps):
    """-> ("none", "") | ("builtin", name) | ("launch", command line)

    * a built-in word:               learn, config, help, blue, red, fullscreen, hide, quit
    * an alias from config "apps":   notes, files, code ...   (extra words are appended)
    * anything else is launched as typed: a program, file, folder or URL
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


def command_for_shell(cmdline):
    """The exact shell command we run (separate so it can be tested)."""
    if cmdline.startswith(">"):
        inner = cmdline[1:].strip()
        return f'start "" cmd /k {inner}' if IS_WIN else inner
    return f'start "" {cmdline}' if IS_WIN else cmdline


def launch(cmdline):
    """Start it detached from this window. Returns None on success or an error string."""
    try:
        kw = dict(shell=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                  stderr=subprocess.DEVNULL)
        if IS_WIN:
            kw["creationflags"] = 0x08000000            # CREATE_NO_WINDOW (for the helper cmd)
        else:
            kw["start_new_session"] = True
        subprocess.Popen(command_for_shell(cmdline), **kw)
        return None
    except Exception as e:
        return str(e)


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
