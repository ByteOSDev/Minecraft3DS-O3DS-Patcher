#!/usr/bin/env python3
"""Safe, fast-forward-only startup updater for the public GitHub repository."""
from __future__ import annotations

import subprocess
from pathlib import Path

REPOSITORY = "ByteOSDev/Minecraft3DS-O3DS-Patcher"
BRANCH = "main"
EXPECTED_REMOTE = f"https://github.com/{REPOSITORY}.git"


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=20,
        check=False,
    )


def check_for_updates(root: Path) -> tuple[str, bool]:
    """Return (status message, whether files were updated). Never block startup."""
    try:
        inside = _git(root, "rev-parse", "--is-inside-work-tree")
        if inside.returncode or inside.stdout.strip() != "true":
            return "Auto-update skipped: this folder is not a Git checkout.", False

        remote = _git(root, "remote", "get-url", "origin")
        if remote.returncode or remote.stdout.strip().rstrip("/").removesuffix(".git").lower() != EXPECTED_REMOTE.removesuffix(".git").lower():
            return "Auto-update skipped: origin is not the official patcher repository.", False

        branch = _git(root, "branch", "--show-current")
        if branch.returncode or branch.stdout.strip() != BRANCH:
            return f"Auto-update skipped: checkout is not on the {BRANCH} branch.", False

        fetch = _git(root, "fetch", "--quiet", "origin", BRANCH)
        if fetch.returncode:
            return "GitHub update check failed; continuing with the installed version. " + fetch.stdout.strip(), False

        local = _git(root, "rev-parse", "HEAD")
        remote_head = _git(root, "rev-parse", f"origin/{BRANCH}")
        if local.returncode or remote_head.returncode:
            return "Could not compare local and GitHub commits; continuing without updating.", False
        if local.stdout.strip() == remote_head.stdout.strip():
            return "GitHub check: already up to date.", False

        status = _git(root, "status", "--porcelain")
        if status.returncode or status.stdout.strip():
            return "GitHub has a newer commit, but local changes were detected. Skipped pull to protect your work.", False

        ancestor = _git(root, "merge-base", "--is-ancestor", "HEAD", f"origin/{BRANCH}")
        if ancestor.returncode:
            return "GitHub/local history has diverged; skipped automatic pull to avoid overwriting changes.", False

        pull = _git(root, "pull", "--ff-only", "origin", BRANCH)
        if pull.returncode:
            return "Automatic git pull failed; continuing with the installed version. " + pull.stdout.strip(), False

        new_head = _git(root, "rev-parse", "HEAD")
        if new_head.returncode or new_head.stdout.strip() == local.stdout.strip():
            return "GitHub check: already up to date.", False
        return f"Updated from GitHub ({local.stdout.strip()[:7]} → {new_head.stdout.strip()[:7]}). Restarting with the new version…", True
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"GitHub update check unavailable ({exc}); continuing with the installed version.", False
