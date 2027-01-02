"""Verify unmodified module archives from SOURCES in an isolated HA installation."""
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

root = Path(__file__).resolve().parents[1]
archives = Path(sys.argv[1])
install = runpy.run_path(root / "custom_components/homemate/install.py")
with TemporaryDirectory(prefix="homemate-standalone-") as work:
    directory = Path(work)
    (directory / ".homemate-test").touch()
    components = directory / "custom_components"
    with ZipFile(root / "dist/homemate.zip") as package:
        package.extractall(components / "homemate")
    for line in (root / "SOURCES").read_text().splitlines():
        name, revision = line.split()
        domain = name.lower()
        assert domain in install["MODULES"]
        prefix = f"{name}-{revision}/custom_components/{domain}/"
        folder = components / domain
        with ZipFile(archives / f"{name}.zip") as archive:
            for entry in archive.infolist():
                if entry.filename.startswith(prefix) and not entry.is_dir():
                    dest = folder / entry.filename[len(prefix):]
                    assert dest.resolve().is_relative_to(folder.resolve())
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(archive.read(entry))
        assert install["original"](folder, domain), name
    for phase in ("standalone", "transfer", "undo_transfer", "originals"):
        subprocess.run([sys.executable, root / "tests/smoke.py", phase],
                       cwd=directory, check=True, timeout=100)
