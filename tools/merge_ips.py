#!/usr/bin/env python3
"""Safely merge IPS patches that were each built against the same original code.bin."""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

IPS_LIMIT = 0x1000000
EOF_OFFSET = 0x454F46


def parse_ips(data: bytes) -> dict[int, int]:
    if not data.startswith(b"PATCH"):
        raise ValueError("IPS file is missing the PATCH header")
    position = 5
    writes: dict[int, int] = {}
    ended = False
    while position < len(data):
        if data[position:position + 3] == b"EOF":
            position += 3
            ended = True
            break
        if position + 5 > len(data):
            raise ValueError("Truncated IPS record header")
        offset = int.from_bytes(data[position:position + 3], "big")
        length = int.from_bytes(data[position + 3:position + 5], "big")
        position += 5
        if length:
            if position + length > len(data):
                raise ValueError("Truncated IPS record data")
            payload = data[position:position + length]
            position += length
        else:
            if position + 3 > len(data):
                raise ValueError("Truncated IPS RLE record")
            run_length = int.from_bytes(data[position:position + 2], "big")
            value = data[position + 2]
            position += 3
            if not run_length:
                raise ValueError("IPS RLE record has zero length")
            payload = bytes((value,)) * run_length
        if offset + len(payload) > IPS_LIMIT:
            raise ValueError("IPS record exceeds the 24-bit address space")
        for index, value in enumerate(payload):
            address = offset + index
            previous = writes.get(address)
            if previous is not None and previous != value:
                raise ValueError(f"IPS file contains conflicting writes at 0x{address:X}")
            writes[address] = value
    if not ended:
        raise ValueError("IPS file has no EOF marker")
    if position != len(data):
        raise ValueError("IPS truncation extensions or trailing data are not supported")
    return writes


def merge_ips(patches: list[tuple[str, bytes]]) -> dict[int, int]:
    merged: dict[int, int] = {}
    for name, data in patches:
        patch_writes = parse_ips(data)
        if not patch_writes:
            raise ValueError(f"IPS patch contains no byte writes: {name}")
        for address, value in patch_writes.items():
            previous = merged.get(address)
            if previous is not None and previous != value:
                raise ValueError(
                    f"Patch conflict at code+0x{address:X}: different bytes from {name}"
                )
            merged[address] = value
    if not merged:
        raise ValueError("No IPS writes were supplied")
    return merged


def encode_ips(writes: dict[int, int]) -> bytes:
    if not writes:
        raise ValueError("Cannot write an empty IPS patch")
    output = bytearray(b"PATCH")
    addresses = sorted(writes)
    start = addresses[0]
    data = bytearray((writes[start],))
    previous = start
    for address in addresses[1:]:
        if address == previous + 1 and len(data) < 0xFFFF:
            data.append(writes[address])
        else:
            if start == EOF_OFFSET:
                raise ValueError("IPS cannot encode a record starting at the reserved EOF offset")
            output.extend(start.to_bytes(3, "big"))
            output.extend(len(data).to_bytes(2, "big"))
            output.extend(data)
            start = address
            data = bytearray((writes[address],))
        previous = address
    if start == EOF_OFFSET:
        raise ValueError("IPS cannot encode a record starting at the reserved EOF offset")
    output.extend(start.to_bytes(3, "big"))
    output.extend(len(data).to_bytes(2, "big"))
    output.extend(data)
    output.extend(b"EOF")
    return bytes(output)


def apply_ips(base: bytes, writes: dict[int, int]) -> bytes:
    result = bytearray(base)
    for address, value in writes.items():
        if address >= len(result):
            raise ValueError(
                f"Patch address 0x{address:X} is outside code.bin ({len(result)} bytes)"
            )
        result[address] = value
    return bytes(result)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-code", type=Path, required=True,
                        help="original code.bin used as the common patch base")
    parser.add_argument("--patch", type=Path, action="append", required=True,
                        help="IPS patch; repeat for each compatible patch")
    parser.add_argument("--output", type=Path, required=True, help="merged code.ips output")
    parser.add_argument("--patched-code", type=Path,
                        help="optional fully patched code.bin for auditing")
    args = parser.parse_args()
    try:
        if not args.base_code.is_file():
            raise FileNotFoundError(f"Base executable not found: {args.base_code}")
        if args.output.exists():
            raise FileExistsError(f"Refusing to overwrite: {args.output}")
        if args.patched_code and args.patched_code.exists():
            raise FileExistsError(f"Refusing to overwrite: {args.patched_code}")
        if args.output.resolve() == args.base_code.resolve() or (
            args.patched_code and args.patched_code.resolve() == args.base_code.resolve()
        ):
            raise ValueError("Output paths must not replace the original code.bin")
        patches = []
        for path in args.patch:
            if not path.is_file():
                raise FileNotFoundError(f"IPS patch not found: {path}")
            patches.append((str(path), path.read_bytes()))
        writes = merge_ips(patches)
        base = args.base_code.read_bytes()
        patched = apply_ips(base, writes)
        encoded = encode_ips(writes)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(encoded)
        if args.patched_code:
            args.patched_code.parent.mkdir(parents=True, exist_ok=True)
            args.patched_code.write_bytes(patched)
        print(f"Merged {len(patches)} IPS patches: {len(writes)} byte writes")
        print(f"IPS SHA-256: {hashlib.sha256(encoded).hexdigest()}")
        print(f"Patched code.bin SHA-256: {hashlib.sha256(patched).hexdigest()}")
        print(f"Output: {args.output}")
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
