"""Kontrollér opdateringer og beskyttelse af lokale installationer."""
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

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

    def test_missing_folder_with_existing_entry(self):
        (self.src / ".homemate-adapter").write_text("fixmate")
        self.assertEqual(package["prepare"](["fixmate"], self.root, {"fixmate"}), [])
        self.assertFalse(self.dest.exists())

    def test_hacs_conflicts(self):
        import json
        self.make_adapter()
        # Mirror config/custom_components/homemate inside this temporary directory.
        root = self.root.parent / "custom_components/homemate"
        root.parent.mkdir()
        self.root.rename(root)
        storage = root.parent.parent / ".storage"
        storage.mkdir()
        for key in ("hacs.repositories", "hacs.data"):
            path = storage / key
            rows = [{"domain":"homemate","installed":True},{"domain":"fixmate","installed":True},
                    {"domain":"roommate"},{"full_name":"example/BarMate","installed":True}]
            data = dict(enumerate(rows)) if key == "hacs.repositories" else {"repositories":{"integration":rows}}
            content = json.dumps({"version":"6","data":data})
            path.write_text(content)
            self.assertEqual(package["hacs_conflicts"](root), {"fixmate","barmate"})
            self.assertEqual(package["prepare"](["fixmate"], root), [])
            with self.assertRaises(ValueError):
                install(["fixmate"], {"fixmate":"new"}, root)
            self.assertEqual(path.read_text(), content)
            path.write_text("{")
            self.assertIsNone(package["hacs_conflicts"](root))
            self.assertFalse((root.parent / "fixmate").exists())
            path.unlink()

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

    def make_adapter(self):
        bundled = self.root / "bundled/fixmate"
        bundled.mkdir(parents=True)
        (bundled / "__init__.py").write_text("version = 1")
        (bundled / "manifest.json").write_text('{"domain":"fixmate"}')
        (self.src / ".homemate-adapter").write_text("fixmate")
        (self.src / "__init__.py").write_text("from custom_components.homemate.bundled.fixmate import *")
        return bundled

    def test_prepare_and_refresh(self):
        prepare = package["prepare"]
        bundled = self.make_adapter()
        self.assertEqual(prepare(["fixmate"], self.root), ["fixmate"])
        (bundled / "__init__.py").write_text("version = 2")
        self.assertEqual(prepare(["fixmate"], self.root), [])
        (self.src / "services.yaml").write_text("update")
        self.assertEqual(prepare(["fixmate"], self.root), ["fixmate"])
        self.assertEqual((self.dest / "services.yaml").read_text(), "update")
        (self.dest / "services.yaml").write_text("local")
        self.assertEqual(prepare(["fixmate"], self.root), [])
        self.assertEqual((self.dest / "services.yaml").read_text(), "local")

    def test_explicit_transfer_and_restore(self):
        self.make_adapter()
        self.dest.mkdir()
        (self.dest / "manifest.json").write_text('{"domain":"fixmate","version":"1"}')
        original = self.dest / "__init__.py"
        original.write_text("original")
        digest = package["fingerprint"](self.dest, portable=True)
        expected = {"fixmate": "external"}
        with patch.dict(package["ORIGINALS"], fixmate=digest):
            self.assertEqual(package["prepare"](["fixmate"], self.root), [])
            self.assertEqual(package["transferable"](self.root), [{"value":"fixmate","label":"FixMate 1"}])
            with self.assertRaises(ValueError):
                install(["fixmate"], expected, self.root)
            original.write_text("local")
            self.assertEqual(package["transferable"](self.root), [])
            with self.assertRaises(ValueError):
                install([], expected, self.root, transfer=["fixmate"])
            self.assertEqual(original.read_text(), "local")
            original.write_text("original")
            install([], expected, self.root, transfer=["fixmate"])
            self.assertEqual(inspect_module("fixmate", self.root), "current")
            backup = package["backup_path"](self.root, "fixmate") / original.name
            backup.write_text("changed")
            self.assertEqual(package["restorable"](self.root), [])
            backup.write_text("original")
            install([], {"fixmate":"current"}, self.root, ["fixmate"])
            self.assertEqual(inspect_module("fixmate", self.root), "external")
            self.assertEqual(original.read_text(), "original")
            self.assertFalse((self.dest / package["MARKER"]).exists())

    def test_legacy_requires_consent_and_remains_restorable(self):
        prepare = package["prepare"]
        (self.src / "__init__.py").write_text("legacy")
        install(["fixmate"], {"fixmate":"new"}, self.root)
        self.make_adapter()
        self.assertEqual(prepare(["fixmate"], self.root), [])
        self.assertEqual((self.dest / "__init__.py").read_text(), "legacy")
        install(["fixmate"], {"fixmate":"update"}, self.root)
        (self.src / "services.yaml").write_text("new metadata")
        self.assertEqual(prepare(["fixmate"], self.root), ["fixmate"])
        install([], {"fixmate":"current"}, self.root, ["fixmate"])
        self.assertEqual((self.dest / "__init__.py").read_text(), "legacy")
        self.assertEqual(prepare(["fixmate"], self.root), [])

    def test_missing_implementation(self):
        (self.src / ".homemate-adapter").write_text("fixmate")
        with self.assertRaises(ValueError):
            install(["fixmate"], {"fixmate":"new"}, self.root)
        self.assertFalse(self.dest.exists())

    def test_failure_after_backup_rotation(self):
        names = ["fixmate", "barmate"]
        for version in ("first", "second", "third"):
            for name in names:
                src = self.root / "pakke" / name
                src.mkdir(exist_ok=True)
                (src / "manifest.json").write_text('{"domain":"' + name + '"}')
                (src / "version").write_text(version)
            states = {name: inspect_module(name, self.root) for name in names}
            if version != "third":
                install(names, states, self.root)

        rename = Path.rename
        def fail_second_module(path, target):
            if path.name == "barmate" and target == self.root.parent / "barmate":
                raise OSError("simuleret skrivefejl")
            return rename(path, target)

        with patch.object(Path, "rename", fail_second_module), self.assertRaises(OSError):
            install(names, states, self.root)
        for name in names:
            self.assertEqual((self.root.parent / name / "version").read_text(), "second")
            backup = package["backup_path"](self.root, name)
            self.assertEqual((backup / "version").read_text(), "first")
        self.assertCountEqual(package["restorable"](self.root), names)

    def test_external_skipped_by_prepare(self):
        self.make_adapter()
        self.dest.mkdir()
        (self.dest / "mine.py").write_text("mine")
        self.assertEqual(package["prepare"](["fixmate"], self.root), [])
        self.assertEqual([p.name for p in self.dest.iterdir()], ["mine.py"])

    def test_unknown(self):
        with self.assertRaises(ValueError):
            install(["fixmate", "../other"], {"fixmate":"new"}, self.root)
        self.assertFalse(self.dest.exists())


if __name__ == "__main__":
    unittest.main()
