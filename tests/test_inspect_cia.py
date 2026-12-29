import importlib.util
import struct
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("inspect_cia", Path(__file__).parents[1] / "tools" / "inspect_cia.py")
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


class InspectHelpers(unittest.TestCase):
    def test_alignment(self):
        self.assertEqual(mod.align64(0x20), 0x40)
        self.assertEqual(mod.align64(0x40), 0x40)
        self.assertEqual(mod.align64(0x41), 0x80)

    def test_signature_sizes(self):
        self.assertEqual(mod.signature_size((0x00010004).to_bytes(4, "big") + bytes(300)), 0x140)
        with self.assertRaises(ValueError):
            mod.signature_size(b"bad!")

    def test_title_id_classification(self):
        self.assertEqual(mod.KNOWN_IDS[0x00040000001B8700], ("USA", "base"))
        self.assertEqual(mod.KNOWN_IDS[0x0004000E001B8700], ("USA", "update"))
        self.assertEqual(mod.KNOWN_IDS[0x000400000017CA00], ("EUR", "base"))
        self.assertEqual(mod.KNOWN_IDS[0x0004000E0017CA00], ("EUR", "update"))


if __name__ == "__main__":
    unittest.main()
