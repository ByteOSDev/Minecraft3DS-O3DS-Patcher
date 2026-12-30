#!/usr/bin/env python3
"""Inspect a user's Minecraft 3DS CIA and identify its region/title revision.

This tool never modifies the CIA and never creates a patch. It can optionally
use ctrtool to extract the executable locally and record its SHA-256.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

BASE_IDS = {
    0x00040000001B8700: ("USA", "base"),
    0x000400000017CA00: ("EUR", "base"),
    0x000400000F4D434F: ("USA", "base"),
}
UPDATE_IDS = {
    0x0004000E001B8700: ("USA", "update"),
    0x0004000E0017CA00: ("EUR", "update"),
    0x0004000E0F4D434F: ("USA", "update"),
}
KNOWN_IDS = {**BASE_IDS, **UPDATE_IDS}


def u32(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(data):
        raise ValueError("CIA metadata is truncated")
    return struct.unpack_from("<I", data, offset)[0]


def u64(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 8 > len(data):
        raise ValueError("CIA metadata is truncated")
    return struct.unpack_from("<Q", data, offset)[0]


def align64(value: int) -> int:
    return (value + 63) & ~63


def signature_size(blob: bytes) -> int:
    if len(blob) < 4:
        raise ValueError("Signed metadata is truncated")
    kind = int.from_bytes(blob[:4], "big")
    sizes = {0x10003: 0x240, 0x10000: 0x240,
             0x10004: 0x140, 0x10001: 0x140,
             0x10005: 0x80, 0x10002: 0x80}
    if kind not in sizes:
        raise ValueError(f"Unsupported signed metadata signature type 0x{kind:08X}")
    return sizes[kind]


def read_cia_metadata(path: Path) -> dict:
    size = path.stat().st_size
    if size < 0x2020 or size > 0x100000000:
        raise ValueError("Input is not a supported-size CIA")
    with path.open("rb") as f:
        header = f.read(0x20)
        if len(header) != 0x20 or u32(header, 0) != 0x2020 or u32(header, 4) != 0:
            raise ValueError("Expected a standard CIA header")
        cert_size, ticket_size, tmd_size = u32(header, 8), u32(header, 0xC), u32(header, 0x10)
        if not (0x180 <= tmd_size <= 4 * 1024 * 1024):
            raise ValueError("Unsupported TMD size")
        cert_offset = align64(u32(header, 0))
        ticket_offset = align64(cert_offset + cert_size)
        tmd_offset = align64(ticket_offset + ticket_size)
        if tmd_offset + tmd_size > size:
            raise ValueError("CIA TMD extends outside the file")
        f.seek(tmd_offset)
        tmd = f.read(tmd_size)
        sig = signature_size(tmd)
        title_id = int.from_bytes(tmd[sig + 0x4C:sig + 0x54], "big")
        version = int.from_bytes(tmd[sig + 0x9C:sig + 0x9E], "big")
        if not (0x180 <= ticket_size <= 4 * 1024 * 1024):
            raise ValueError("Unsupported ticket size")
        if ticket_offset + ticket_size > size:
            raise ValueError("CIA ticket extends outside the file")
        f.seek(ticket_offset)
        ticket = f.read(ticket_size)
        ticket_sig = signature_size(ticket)
        ticket_title_id = int.from_bytes(ticket[ticket_sig + 0x9C:ticket_sig + 0xA4], "big")
        if ticket_title_id != title_id:
            raise ValueError("CIA ticket and TMD title IDs do not match")
        content_offset = align64(tmd_offset + tmd_size)
        content_size = u64(header, 0x18)
        if content_offset > size or content_size > size - content_offset:
            raise ValueError("CIA content section extends outside the file")

    known = KNOWN_IDS.get(title_id)
    if known:
        region, kind = known
        status = "known-title-id"
    else:
        region, kind, status = "unknown", "unknown", "unsupported-title-id"
    return {
        "file": str(path.resolve()),
        "file_size": size,
        "title_id": f"{title_id:016X}",
        "title_version": version,
        "region": region,
        "content_type": kind,
        "recognition": status,
        "compatible_luma_title_id": f"{(title_id & 0xFFFFFFFF) | 0x0004000000000000:016X}" if kind == "update" else f"{title_id:016X}",
        "content_offset": content_offset,
        "content_size": content_size,
    }


def extract_exefs(cia: Path, tools_dir: Path, seeddb: Path | None) -> dict:
    ctrtool = shutil.which("ctrtool")
    candidates = [tools_dir / ("ctrtool.exe" if sys.platform == "win32" else "ctrtool")] if tools_dir else []
    if ctrtool:
        tool = Path(ctrtool)
    else:
        tool = next((p for p in candidates if p.is_file()), None)
    if tool is None:
        raise RuntimeError("ctrtool not found. Put it in --tools-dir or on PATH.")
    with tempfile.TemporaryDirectory(prefix="mc3ds-inspect-") as tmp:
        work = Path(tmp)
        exefs = work / "exefs"
        exefs.mkdir()
        exheader = work / "exheader.bin"
        args = [str(tool), "-v", "-y", "-n", "0", f"--exheader={exheader}",
                f"--exefsdir={exefs}"]
        if seeddb:
            args.append(f"--seeddb={seeddb.resolve()}")
        args.append(str(cia.resolve()))
        result = subprocess.run(args, text=True, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, check=False)
        if result.returncode:
            raise RuntimeError("ctrtool extraction failed. Check the CIA and any seed database.\n" + result.stdout[-3000:])
        code = exefs / "code.bin"
        if not code.is_file():
            raise RuntimeError("ctrtool did not produce ExeFS/code.bin")
        product = re.search(r"Product code:\s*(KTR-[PU]-BD3[A-Z])", result.stdout)
        return {
            "product_code": product.group(1) if product else None,
            "code_bin_size": code.stat().st_size,
            "code_bin_sha256": hashlib.sha256(code.read_bytes()).hexdigest(),
            "exheader_size": exheader.stat().st_size if exheader.exists() else None,
            "exheader_sha256": hashlib.sha256(exheader.read_bytes()).hexdigest() if exheader.exists() else None,
            "ctrtool_output_tail": result.stdout[-1200:],
        }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cia", type=Path, help="your own dumped original CIA")
    parser.add_argument("--extract", action="store_true",
                        help="use ctrtool to extract code.bin temporarily and calculate hashes")
    parser.add_argument("--tools-dir", type=Path, default=None)
    parser.add_argument("--seeddb", type=Path, default=None)
    parser.add_argument("--json", type=Path, default=None, help="also save the report as JSON")
    args = parser.parse_args()
    try:
        report = read_cia_metadata(args.cia)
        if report["recognition"] != "known-title-id":
            raise RuntimeError("Unsupported title ID " + report["title_id"])
        if args.extract:
            report["executable"] = extract_exefs(args.cia, args.tools_dir, args.seeddb)
        else:
            report["executable"] = "not extracted; rerun with --extract to identify the exact executable"
        print(json.dumps(report, indent=2))
        if args.json:
            args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
