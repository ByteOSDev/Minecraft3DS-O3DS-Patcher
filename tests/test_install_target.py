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


if __name__ == "__main__":
    unittest.main()
