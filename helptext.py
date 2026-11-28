"""helptext.py - the command list (shown by `matrix help` and shipped as COMMANDS.txt)."""

TEXT = r"""MATRIX RAIN - COMMANDS
======================

FROM A TERMINAL (after running install_command.bat)
  matrix                      the rain, in a Mac-style window
  matrix --fullscreen         start fullscreen
  matrix --demo               fake stats, handy for trying things out
  matrix --no-tray            run without the tray icon
  matrix open <thing>         play the dive through the code, then open <thing>
                                matrix open notes        (an alias from config.json "apps")
                                matrix open code .       (VS Code on the current folder)
                                matrix open roblox       (any installed app, found by name)
                                matrix open https://example.com
                                matrix open "> ipconfig /all"   (runs in a terminal that stays open)
  matrix learn                practice drills for your alphabet
  matrix config               open config.json (alphabet layout, passphrase, apps, channels)
  matrix help                 open this list
  matrix admin                restart elevated (UAC prompt) so it can see every process

IN THE RAIN
  Hold TAB    decode: shades the real columns and shows a plain-text readout
  Hover       point at a real column to see what it says
  /           command line: type a command or app name, Enter to dive into it
                (try: notes, files, code, learn, config, blue, red, admin, quit)
                  roblox, spotify, steam ...   any installed app, found by name
                  > ipconfig     runs it in a terminal window that stays open
              While you type, the app it matched is shown after the arrow.
              Not found? You get a message instead of a dive - try its exact name.
  B           blue pill / red pill: pure decoy rain <-> data columns (boss key)
  F1          alphabet chart: check each glyph against your layout
  H           this list on screen
  G           glow on/off
  F11         fullscreen (also the green button)       ESC  leave fullscreen / quit
  Yellow      minimise (to the tray when the tray icon is running)
  Red         quit
  Mouse       drag the title bar to move, drag the right/bottom edge to resize

IN THE TRAY (bottom-right of the taskbar; may be under the ^ arrow)
  Click       show / hide the window
  Right-click Fullscreen, blue/red pill, practice, settings, quit

IN PRACTICE MODE (matrix learn)
  F2  one glyph at a time        F3  whole words (then your live stats)
  TAB alphabet map               F4  show the answer in a word drill        ESC  quit

WHAT THE COLUMNS SAY (in your alphabet)
  CPU042 = CPU 42%        RAM063 = RAM 63%        DSK074 = disk 74% used
  DN0512 = download KB/s  UP0088 = upload KB/s    BAT081 = battery 81%
  PRC0301 = processes     TOPCHROME = busiest app MEMCHROME = hungriest app
  SWP = swap %  UPT = hours up  DR / DW = disk read / write KB/s  CON = open connections
  Red stream "NEW..." = a new program just started

IF SOMETHING BREAKS
  Errors are written to %APPDATA%\MatrixRain\error.log
  Settings and progress live in %APPDATA%\MatrixRain\ (config.json, progress.json)
"""
