import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
SPEC = importlib.util.spec_from_file_location("merge_ips", ROOT / "tools" / "merge_ips.py")
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


def ips_record(offset, data):
    return b"PATCH" + offset.to_bytes(3, "big") + len(data).to_bytes(2, "big") + data + b"EOF"


class MergeIpsTests(unittest.TestCase):
    def test_parse_normal_record(self):
        self.assertEqual(mod.parse_ips(ips_record(0x20, b"abc")),
                         {0x20: ord("a"), 0x21: ord("b"), 0x22: ord("c")})

    def test_parse_rle_record(self):
        patch = b"PATCH" + (0x30).to_bytes(3, "big") + b"\0\0" + b"\0\x04Z" + b"EOF"
        self.assertEqual(mod.parse_ips(patch), {0x30: ord("Z"), 0x31: ord("Z"),
                                               0x32: ord("Z"), 0x33: ord("Z")})

    def test_merge_disjoint_patches(self):
        merged = mod.merge_ips([
            ("one", ips_record(0x10, b"ab")),
            ("two", ips_record(0x20, b"cd")),
        ])
        self.assertEqual(merged, {0x10: 97, 0x11: 98, 0x20: 99, 0x21: 100})

    def test_identical_overlap_is_allowed(self):
        merged = mod.merge_ips([
            ("one", ips_record(0x10, b"abc")),
            ("two", ips_record(0x11, b"b")),
        ])
        self.assertEqual(merged[0x11], ord("b"))

    def test_conflicting_overlap_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Patch conflict"):
            mod.merge_ips([
                ("one", ips_record(0x10, b"abc")),
                ("two", ips_record(0x11, b"X")),
            ])

    def test_encode_round_trip(self):
        writes = {0x10: 0xAA, 0x11: 0xBB, 0x20: 0xCC}
        self.assertEqual(mod.parse_ips(mod.encode_ips(writes)), writes)

    def test_empty_patch_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "contains no byte writes"):
            mod.merge_ips([("empty", b"PATCHEOF")])

    def test_apply_rejects_out_of_bounds(self):
        with self.assertRaisesRegex(ValueError, "outside code.bin"):
            mod.apply_ips(b"1234", {4: 0xAA})

    def test_rejects_trailing_data(self):
        with self.assertRaisesRegex(ValueError, "trailing data"):
            mod.parse_ips(ips_record(0x10, b"x") + b"extra")


if __name__ == "__main__":
    unittest.main()
