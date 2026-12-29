#!/usr/bin/env python3
"""Install the official Project_CTR ctrtool release into this checkout's tools folder."""
from __future__ import annotations

import hashlib
import io
import os
import platform
import struct
import urllib.request
import zipfile
from pathlib import Path

VERSION = "1.3.0"
RELEASE = "https://github.com/3DSGuy/Project_CTR/releases/download/ctrtool-v1.3.0"
ASSETS = {
    ("Darwin", "arm64"): (
        "ctrtool-v1.3.0-macos_arm64.zip",
        "d141ebe7e6b0f7b30b09f1903bc40beb91d3ceb79b4398c180f86c6831ed431a",
        "ctrtool",
    ),
    ("Darwin", "x86_64"): (
        "ctrtool-v1.3.0-macos_x86_64.zip",
        "f6d6d4558b0f4660c3a0994c19d52b4ca19ef8cd847f52eb4ab6feb86070857f",
        "ctrtool",
    ),
    ("Linux", "x86_64"): (
        "ctrtool-v1.3.0-ubuntu_x86_64.zip",
        "f553194b0ab2b539457160231cf5651c554e148f17ec960fae63424e82582aa8",
        "ctrtool",
    ),
    ("Windows", "AMD64"): (
        "ctrtool-v1.3.0-win_x64.zip",
        "8031dff3be72d0adb250fae1f969f27627e12a89ebc6dd074a15a75f87ddc949",
        "ctrtool.exe",
    ),
    ("Windows", "x86"): (
        "ctrtool-v1.3.0-win_x86.zip",
        "1c1a3c520de8c9924bed4bd2165aa64f5752e36b4a1fcdfa85af062fa17bce75",
        "ctrtool.exe",
    ),
}


def install_ctrtool(tools_dir: Path) -> Path:
    system = platform.system()
    machine = platform.machine()
    if system == "Windows" and struct.calcsize("P") == 8:
        machine = "AMD64"
    elif system == "Windows":
        machine = "x86"
    asset = ASSETS.get((system, machine))
    if asset is None:
        raise RuntimeError(
            f"No official ctrtool v{VERSION} binary is published for {system}/{machine}. "
            "Install ctrtool manually for this platform."
        )

    filename, expected_sha256, executable_name = asset
    url = f"{RELEASE}/{filename}"
    request = urllib.request.Request(url, headers={"User-Agent": "MC3DS-O3DS-Patcher"})
    with urllib.request.urlopen(request, timeout=45) as response:
        archive_data = response.read(30 * 1024 * 1024 + 1)
    if len(archive_data) > 30 * 1024 * 1024:
        raise RuntimeError("Downloaded ctrtool archive is unexpectedly large.")
    actual_sha256 = hashlib.sha256(archive_data).hexdigest()
    if actual_sha256 != expected_sha256:
        raise RuntimeError(
            "Downloaded ctrtool archive failed its SHA-256 integrity check. "
            "Nothing was installed."
        )

    with zipfile.ZipFile(io.BytesIO(archive_data)) as archive:
        matches = [
            item for item in archive.infolist()
            if not item.is_dir() and Path(item.filename).name.lower() == executable_name.lower()
        ]
        if len(matches) != 1:
            raise RuntimeError("Official archive did not contain exactly one ctrtool executable.")
        info = matches[0]
        if info.file_size > 20 * 1024 * 1024:
            raise RuntimeError("ctrtool executable is unexpectedly large.")
        binary = archive.read(info)

    tools_dir.mkdir(parents=True, exist_ok=True)
    destination = tools_dir / executable_name
    temporary = destination.with_name(destination.name + ".download")
    try:
        temporary.write_bytes(binary)
        if os.name != "nt":
            temporary.chmod(0o755)
        os.replace(temporary, destination)
    finally:
        if temporary.exists():
            temporary.unlink()

    return destination
