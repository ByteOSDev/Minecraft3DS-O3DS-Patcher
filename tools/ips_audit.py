#!/usr/bin/env python3
"""Read-only IPS patch inspector. Does not merge or apply patches."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

def parse_ips(path: Path):
    data = path.read_bytes()
    if not data.startswith(b"PATCH"):
        raise ValueError("missing PATCH header")
    pos = 5
    records = []
    while True:
        if pos + 3 > len(data):
            raise ValueError("truncated record offset")
        if data[pos:pos+3] == b"EOF":
            pos += 3
            break
        offset = int.from_bytes(data[pos:pos+3], "big")
        pos += 3
        if pos + 2 > len(data):
            raise ValueError("truncated record length")
        size = int.from_bytes(data[pos:pos+2], "big")
        pos += 2
        if size:
            if pos + size > len(data):
                raise ValueError(f"truncated payload at 0x{offset:06X}")
            payload_len = size
            pos += size
            kind = "data"
        else:
            if pos + 3 > len(data):
                raise ValueError(f"truncated RLE record at 0x{offset:06X}")
            payload_len = int.from_bytes(data[pos:pos+2], "big")
            pos += 2
            if payload_len == 0:
                raise ValueError(f"zero-length RLE record at 0x{offset:06X}")
            pos += 1
            kind = "rle"
        records.append({"offset": offset, "length": payload_len, "end": offset + payload_len, "kind": kind})
    trailing = data[pos:]
    if trailing and len(trailing) != 3:
        raise ValueError(f"unexpected {len(trailing)} trailing byte(s) after EOF")
    truncate_to = int.from_bytes(trailing, "big") if len(trailing) == 3 else None
    return {"path": str(path), "size": len(data), "records": records, "truncation": truncate_to}

def overlaps(a, b):
    hits = []
    for x in a["records"]:
        for y in b["records"]:
            if x["offset"] < y["end"] and y["offset"] < x["end"]:
                hits.append({"a": [x["offset"], x["end"]], "b": [y["offset"], y["end"]]})
    return hits

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ips", nargs="+", type=Path)
    ap.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = ap.parse_args()
    try:
        reports = [parse_ips(p) for p in args.ips]
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    comparisons = []
    for i, a in enumerate(reports):
        for b in reports[i+1:]:
            hits = overlaps(a, b)
            comparisons.append({"a": a["path"], "b": b["path"], "overlap_count": len(hits), "overlaps": hits})
    result = {"patches": reports, "comparisons": comparisons,
              "warning": "No overlap does not establish compatibility. This tool never merges or applies patches."}
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for r in reports:
            ranges = r["records"]
            lo = min((x["offset"] for x in ranges), default=None)
            hi = max((x["end"] for x in ranges), default=None)
            span = "none" if lo is None else f"0x{lo:06X}-0x{hi:06X}"
            print(f'{r["path"]}: {r["size"]} bytes, {len(ranges)} records, range {span}, truncate={r["truncation"]}')
        for c in comparisons:
            print(f'overlap {c["a"]} <-> {c["b"]}: {c["overlap_count"]}')
        print(result["warning"])
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
