"""Kontrollér opdateringer og beskyttelse af lokale installationer."""
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest

package = runpy.run_path("custom_components/homemate/install.py")
inspect_module = package["inspect_module"]
install = package["install"]


class Installation(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "homemate"
        self.src = self.root / "pakke/fixmate"
        self.src.mkdir(parents=True)
        self.dest = self.root.parent / "fixmate"
        (self.src / "manifest.json").write_text('{"domain":"fixmate"}')

    def test_existing(self):
        self.dest.mkdir()
        (self.dest / "local").write_text("behold")
        self.assertEqual(inspect_module("fixmate", self.root), "external")
        with self.assertRaises(ValueError):
            install(["fixmate"], {"fixmate":"new"}, self.root)
        self.assertEqual((self.dest / "local").read_text(), "behold")

    def test_upgrade(self):
        install(["fixmate"], {"fixmate":"new"}, self.root)
        self.assertEqual(inspect_module("fixmate", self.root), "current")
        (self.src / "new").write_text("ny")
        self.assertEqual(inspect_module("fixmate", self.root), "update")
        install(["fixmate"], {"fixmate":"update"}, self.root)
        self.assertEqual((self.dest / "new").read_text(), "ny")
        self.assertIn("fixmate", package["restorable"](self.root))
        install([], {"fixmate":"current"}, self.root, ["fixmate"])
        self.assertFalse((self.dest / "new").exists())
        install([], {"fixmate":"update"}, self.root, ["fixmate"])
        self.assertEqual((self.dest / "new").read_text(), "ny")
        (self.dest / "new").write_text("min")
        self.assertEqual(inspect_module("fixmate", self.root), "changed")
        with self.assertRaises(ValueError):
            install(["fixmate"], {"fixmate":"update"}, self.root)

    def test_unknown(self):
        with self.assertRaises(ValueError):
            install(["fixmate", "../other"], {"fixmate":"new"}, self.root)
        self.assertFalse(self.dest.exists())


if __name__ == "__main__":
    unittest.main()
