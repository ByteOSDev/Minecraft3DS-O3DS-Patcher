# Install and run

These instructions are for macOS, Linux, and Windows with Git and Python installed.

## 1. Install prerequisites

- Git (used for cloning and automatic startup updates)
- Python 3.10 or newer
- Tkinter (usually included with Python; Linux may require the `python3-tk` system package)
- `ctrtool` for CIA executable extraction during preflight (optional initially; the GUI can install it on supported platforms)

Check Python and Git:

```bash
python3 --version
git --version
```

On Windows, use `py` in place of `python3` if that is how Python is installed.

## 2. Clone the repository into your home directory

Open Terminal (macOS/Linux) or PowerShell (Windows), then run:

```bash
cd ~
git clone https://github.com/ByteOSDev/Minecraft3DS-O3DS-Patcher.git
cd ~/Minecraft3DS-O3DS-Patcher
```

This places the project in your home folder (for example, `/Users/yourname/Minecraft3DS-O3DS-Patcher` on macOS or `/home/yourname/Minecraft3DS-O3DS-Patcher` on Linux).

## 3. Start the interface

macOS/Linux:

```bash
python3 run.py
```

Windows:

```powershell
py run.py
```

The launcher checks GitHub's `main` branch first. If a newer commit exists and your checkout has no local edits, it runs `git pull --ff-only` and automatically restarts into the updated code. If you have local changes, the histories diverged, or GitHub cannot be reached, it skips the update and opens the installed version. Keep using `python3 run.py` (or `py run.py` on Windows) so the update check runs.

## 4. Select your CIA files

1. Click **BROWSE** beside **BASE GAME CIA** and select your own dumped North American Minecraft base-game CIA.
2. Click **BROWSE** beside **OFFICIAL UPDATE CIA** and select your own dumped North American official update CIA.
3. If your CIA requires a seed database, select it in **SEED DATABASE (OPTIONAL)**. The file remains on your computer and is passed to the local extraction tool.
4. Click **START PREFLIGHT**.

The file picker lets you navigate to wherever your CIA files are stored. The patcher checks the CIA title IDs and uses `ctrtool` to extract the executable temporarily to calculate its fingerprint. If `ctrtool` is missing, the log displays a **FIX CTRTOOL** button. Click it to download the official Project_CTR v1.3.0 binary; the installer verifies the archive's SHA-256 checksum and places the executable in this project's `tools/` folder. No administrator password is required.

## 5. Find the reports

Use **OPEN REPORTS** in the window to open the report folder. Reports are saved in:

```text
build/reports/
```

The current preflight build creates:
- `base-report.json`
- `update-report.json`
- `preflight-summary.json`

These reports contain metadata and executable hashes, not copies of your CIA files.

## Current limitation

**This development build does not generate patches yet.** The Start button currently performs input validation and executable fingerprinting only. It does not create an IPS, CIA, or SD-card installation package. Do not install anything based on a preflight-only run.

The USA Old-3DS patch profiles and community 1.10 compatibility work must be completed and tested before an installation guide can be generated safely.

## Troubleshooting

- **`No module named tkinter` on Linux:** install your distribution's Tkinter package (often named `python3-tk`), then run the command again.
- **`ctrtool not found`:** click **FIX CTRTOOL** when it appears in the patcher. It installs the official binary into `tools/`. If your platform is not supported by the automatic installer, add a compatible `ctrtool` executable to PATH or `tools/` manually.
- **Auto-update skipped:** confirm Git is installed, the computer is online, and the checkout is on the `main` branch. The updater deliberately skips dirty or diverged checkouts rather than overwriting local work.
- **Window does not open on Linux:** make sure you're running a graphical desktop session with access to a display.
- **CIA rejected:** verify that you selected the correct USA base title and USA official update, not a European release or another file.

Use only game files dumped from your own console. Do not share or upload the CIA files.
