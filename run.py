#!/usr/bin/env python3
"""Update the checkout from GitHub, then launch the Minecraft 3DS patcher."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from updater import check_for_updates

ROOT = Path(__file__).resolve().parent


def main() -> None:
    if os.environ.pop("MC3DS_UPDATED_RESTART", None):
        startup_message = "Updated from GitHub; running the latest downloaded version."
    else:
        startup_message, updated = check_for_updates(ROOT)
        if updated:
            environment = os.environ.copy()
            environment["MC3DS_UPDATED_RESTART"] = "1"
            os.execve(sys.executable, [sys.executable, *sys.argv], environment)

    # Import only after the update check so a pulled patcher_gui.py is loaded.
    from patcher_gui import main as launch_gui
    launch_gui(startup_message=startup_message)


if __name__ == "__main__":
    main()
