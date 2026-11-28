# Matrix Rain

A Windows desktop application that brings the iconic digital rain effect to your screen, with a twist: the falling characters represent real-time system information.

Matrix Rain combines a classic Matrix-inspired aesthetic with system monitoring, application launching, interactive decoding, and alphabet-learning features.

## Features

- **Live System Monitoring** – View CPU, RAM, disk, network, battery, and process information through falling columns.
- **Matrix-Style Interface** – A Mac-inspired desktop window with fullscreen support.
- **Interactive Decoding** – Decode the rain to reveal the underlying system information.
- **Application Launcher** – Launch installed applications, open URLs, and execute terminal commands.
- **Practice Mode** – Learn and practise the custom Matrix alphabet.
- **Customisation** – Configure alphabet layouts, passphrases, application aliases, and channels.
- **System Tray Integration** – Minimise Matrix Rain to the Windows system tray.
- **Blue Pill / Red Pill** – Switch between real system data and completely simulated Matrix rain.

## Installation

1. Download or clone the repository.
2. Run `install_command.bat`.
3. Once installation is complete, open a terminal.
4. Run:

```bash
matrix
```

Matrix Rain should now launch.

## Command Reference

All commands can be executed from a terminal after installation.

| Command | Description |
|---|---|
| `matrix` | Launch Matrix Rain in a Mac-style window. |
| `matrix --fullscreen` | Launch in fullscreen mode. |
| `matrix --demo` | Launch with simulated statistics. |
| `matrix --no-tray` | Launch without the system tray icon. |
| `matrix open <thing>` | Perform a Matrix dive before opening an application, URL, or command. |
| `matrix learn` | Open alphabet-learning practice mode. |
| `matrix config` | Open `config.json` for configuration. |
| `matrix help` | Display the command reference. |
| `matrix admin` | Restart with administrator privileges (UAC prompt). |

### Opening Applications and Commands

The `matrix open` command allows you to launch applications, websites, and terminal commands.

Examples:

```bash
matrix open notes
matrix open code .
matrix open roblox
matrix open https://example.com
matrix open "> ipconfig /all"
```

Application aliases can be configured in `config.json`.

You can also open applications by their installed name, even if they do not have a predefined alias.

Commands beginning with `>` are executed in a terminal window that remains open.

## In-App Controls

The following controls are available while Matrix Rain is running.

| Key / Action | Function |
|---|---|
| `TAB` | Decode the rain, highlighting real data columns and displaying a plain-text readout. |
| Hover | Inspect a real data column. |
| `/` | Open the command line. |
| `B` | Toggle between the blue pill (decoy rain) and red pill (real data columns). |
| `F1` | Display the alphabet reference chart. |
| `H` | Display the help menu. |
| `G` | Toggle the glow effect. |
| `F11` | Toggle fullscreen. |
| `ESC` | Exit fullscreen or quit. |
| Yellow button | Minimise the window. |
| Red button | Quit Matrix Rain. |
| Mouse drag | Move the window using its title bar. |
| Window edge | Resize the window. |

### Command Line

Press `/` to open the in-app command line.

You can enter application names, configured aliases, or commands.

Examples:

```text
notes
files
code
learn
config
blue
red
admin
quit
roblox
spotify
steam
> ipconfig
```

As you type, Matrix Rain displays the application or command it has matched. If an application cannot be found, it displays a message instead of performing the dive.

## System Tray

When the system tray integration is enabled, Matrix Rain can run in the background.

**Left-click:** Show or hide the application window.

**Right-click:** Access the following options:

- Fullscreen
- Blue / Red Pill
- Practice
- Settings
- Quit

The tray icon is located in the bottom-right corner of the Windows taskbar and may be hidden under the `^` arrow.

## Practice Mode

Matrix Rain includes an interactive mode for learning its custom alphabet.

Launch it using:

```bash
matrix learn
```

| Key | Function |
|---|---|
| `F2` | Practise individual glyphs. |
| `F3` | Practise whole words and view live statistics. |
| `TAB` | Display the alphabet map. |
| `F4` | Reveal the answer during a word drill. |
| `ESC` | Exit practice mode. |

## Understanding the Data

Matrix Rain translates real system statistics into its custom alphabet.

The following are examples of the underlying data identifiers:

| Identifier | Meaning |
|---|---|
| `CPU042` | CPU utilisation: 42% |
| `RAM063` | RAM utilisation: 63% |
| `DSK074` | Disk usage: 74% |
| `DN0512` | Download speed: 512 KB/s |
| `UP0088` | Upload speed: 88 KB/s |
| `BAT081` | Battery level: 81% |
| `PRC0301` | Number of running processes |
| `TOPCHROME` | Busiest application |
| `MEMCHROME` | Application consuming the most memory |
| `SWP` | Swap utilisation percentage |
| `UPT` | System uptime in hours |
| `DR / DW` | Disk read / write speeds in KB/s |
| `CON` | Number of open connections |

**New processes:** A red stream beginning with `NEW...` indicates that a new program has started.

## Configuration

Matrix Rain stores its settings and learning progress in:

```text
%APPDATA%\MatrixRain\
```

Important files:

| File | Purpose |
|---|---|
| `config.json` | Alphabet layout, passphrase, application aliases, and channels. |
| `progress.json` | Stores practice progress. |
| `error.log` | Records application errors. |

To open the configuration file, run:

```bash
matrix config
```

## Troubleshooting

If something goes wrong, Matrix Rain automatically writes error information to:

```text
%APPDATA%\MatrixRain\error.log
```

Check this file when investigating crashes, unexpected behaviour, or other application issues.

For administrator-level system monitoring, run:

```bash
matrix admin
```

This restarts Matrix Rain with elevated privileges through a Windows UAC prompt, allowing it to access information about additional system processes.

---

**Matrix Rain**  
*Wake up. Look at the columns. Read the system.*
