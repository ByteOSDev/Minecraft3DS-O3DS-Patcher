# Install and run

These instructions are for macOS, Linux, and Windows with Git and Python installed.

## 1. Install prerequisites

- Git
- Python 3.10 or newer
- Tkinter (usually included with Python; Linux may require the `python3-tk` system package)
- `ctrtool` for CIA executable extraction during preflight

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

The patcher window should open.

## 4. Select your CIA files

1. Click **BROWSE** beside **BASE GAME CIA** and select your own dumped North American Minecraft base-game CIA.
2. Click **BROWSE** beside **OFFICIAL UPDATE CIA** and select your own dumped North American official update CIA.
3. Click **START PREFLIGHT**.

The file picker lets you navigate to wherever your CIA files are stored. The patcher checks the CIA title IDs and, if `ctrtool` is available, extracts the executable temporarily to calculate its fingerprint.

## 5. Find the reports

Reports are saved in:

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
- **`ctrtool not found`:** install/build the Project_CTR `ctrtool` utility and put its executable on PATH or in the repository's `tools/` directory.
- **Window does not open on Linux:** make sure you're running a graphical desktop session with access to a display.
- **CIA rejected:** verify that you selected the correct USA base title and USA official update, not a European release or another file.

Use only game files dumped from your own console. Do not share or upload the CIA files.
