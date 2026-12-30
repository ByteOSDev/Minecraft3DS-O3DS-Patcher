import importlib.util
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "ips_audit", Path(__file__).parents[1] / "tools" / "ips_audit.py"
)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


def ips_record(offset: int, payload: bytes) -> bytes:
    return offset.to_bytes(3, "big") + len(payload).to_bytes(2, "big") + payload


class IpsAuditTests(unittest.TestCase):
    def parse(self, data: bytes):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.ips"
            path.write_bytes(data)
            return mod.parse_ips(path)

    def test_data_record(self):
        report = self.parse(b"PATCH" + ips_record(0x1234, b"abcd") + b"EOF")
        self.assertEqual(len(report["records"]), 1)
        self.assertEqual(report["records"][0]["offset"], 0x1234)
        self.assertEqual(report["records"][0]["length"], 4)
        self.assertEqual(report["records"][0]["kind"], "data")

    def test_rle_record(self):
        record = (0x20).to_bytes(3, "big") + b"\0\0" + (5).to_bytes(2, "big") + b"Z"
        report = self.parse(b"PATCH" + record + b"EOF")
        self.assertEqual(report["records"][0]["kind"], "rle")
        self.assertEqual(report["records"][0]["length"], 5)

    def test_optional_truncation(self):
        report = self.parse(b"PATCHEOF" + (0x1000).to_bytes(3, "big"))
        self.assertEqual(report["truncation"], 0x1000)

    def test_reject_truncated_payload(self):
        with self.assertRaisesRegex(ValueError, "truncated payload"):
            self.parse(b"PATCH" + (0).to_bytes(3, "big") + (4).to_bytes(2, "big") + b"x")

    def test_reject_zero_length_rle(self):
        record = (0).to_bytes(3, "big") + b"\0\0" + b"\0\0" + b"Z"
        with self.assertRaisesRegex(ValueError, "zero-length RLE"):
            self.parse(b"PATCH" + record + b"EOF")

    def test_overlap_boundaries(self):
        a = {"records": [{"offset": 10, "end": 20}]}
        touching = {"records": [{"offset": 20, "end": 25}]}
        overlapping = {"records": [{"offset": 19, "end": 25}]}
        self.assertEqual(mod.overlaps(a, touching), [])
        self.assertEqual(len(mod.overlaps(a, overlapping)), 1)


if __name__ == "__main__":
    unittest.main()
