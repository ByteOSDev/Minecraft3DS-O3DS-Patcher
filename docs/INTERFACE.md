# Patcher interface

Run from the repository root:

```bash
python3 run.py
```

The interface is a terminal-inspired Tkinter workbench. Browse buttons open the
native file picker for the USA base CIA and official USA update CIA.

## Current behavior

The Start button performs local preflight:
- validates each CIA's metadata and expected USA title ID;
- invokes local `ctrtool` to extract ExeFS into a temporary directory;
- records executable SHA-256 fingerprints;
- saves JSON reports under `build/reports/`.

It does **not** generate an IPS or CIA yet. The USA Old-3DS executable profiles
and the community 1.10 compatibility patch still need to be implemented and
tested. The UI deliberately says there is nothing to install rather than
suggesting an incomplete patch is safe.

Requirements: Python 3.10+, Tkinter, and `ctrtool` available on PATH or in
`tools/`. For encrypted CIAs, the inspector's seed database support will need
to be wired into the GUI in a later iteration.
