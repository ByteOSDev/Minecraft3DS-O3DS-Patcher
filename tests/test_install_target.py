import importlib.util
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "install_target", Path(__file__).parents[1] / "install_target.py"
)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


class IsolatedInstallTargetTests(unittest.TestCase):
    def test_target_is_distinct_from_retail_title(self):
        self.assertEqual(mod.OLD_3DS_TITLE_ID, "000400000F4D434F")
        self.assertNotEqual(mod.OLD_3DS_TITLE_ID, "00040000001B8700")
        self.assertEqual(mod.OLD_3DS_TITLE_NAME, "Minecraft: Old 3DS Edition")

    def test_accepts_only_expected_usa_inputs(self):
        mod.validate_source_title_ids("00040000001B8700", "0004000E001B8700")
        with self.assertRaises(ValueError):
            mod.validate_source_title_ids("000400000F4D434F", "0004000E001B8700")
        with self.assertRaises(ValueError):
            mod.validate_source_title_ids("000400000017CA00", "0004000E001B8700")

    def test_output_is_in_dedicated_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = mod.output_cia_path(Path(tmp))
            self.assertTrue(path.as_posix().endswith(
                "build/old-3ds-edition/Minecraft-Old-3DS-Edition.cia"
            ))


    def test_retarget_base_exheader_identity(self):
        import struct
        header = bytearray(0x800)
        struct.pack_into("<Q", header, 0x200, mod.SOURCE_BASE_TITLE_ID)
        struct.pack_into("<Q", header, 0x1C8, mod.SOURCE_BASE_TITLE_ID)
        result = mod.retarget_exheader(bytes(header))
        self.assertEqual(struct.unpack_from("<Q", result, 0x200)[0], mod.TARGET_BASE_TITLE_ID)
        self.assertEqual(struct.unpack_from("<Q", result, 0x1C8)[0], mod.TARGET_BASE_TITLE_ID)
        self.assertEqual(struct.unpack_from("<Q", result, 0x230)[0], mod.TARGET_UNIQUE_ID)
        self.assertEqual(struct.unpack_from("<Q", header, 0x200)[0], mod.SOURCE_BASE_TITLE_ID)

    def test_retarget_update_exheader_identity(self):
        import struct
        header = bytearray(0x800)
        struct.pack_into("<Q", header, 0x200, mod.SOURCE_BASE_TITLE_ID)
        struct.pack_into("<Q", header, 0x1C8, mod.SOURCE_UPDATE_TITLE_ID)
        result = mod.retarget_exheader(bytes(header), update=True)
        self.assertEqual(struct.unpack_from("<Q", result, 0x200)[0], mod.TARGET_BASE_TITLE_ID)
        self.assertEqual(struct.unpack_from("<Q", result, 0x1C8)[0], mod.TARGET_UPDATE_TITLE_ID)
        self.assertEqual(struct.unpack_from("<Q", result, 0x230)[0], mod.TARGET_UNIQUE_ID)

    def test_retarget_rejects_wrong_source_identity(self):
        with self.assertRaisesRegex(ValueError, "Unexpected source ExHeader"):
            mod.retarget_exheader(bytes(0x800))
        with self.assertRaisesRegex(ValueError, "0x800-byte"):
            mod.retarget_exheader(bytes(0x7FF))


if __name__ == "__main__":
    unittest.main()
