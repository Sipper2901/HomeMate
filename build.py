"""Build the complete manual distribution and the HACS hub-only zip."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
dist = root / "dist"
dist.mkdir(exist_ok=True)
components = sorted(root.glob("modules/*/custom_components/*mate"))
assert len(components) == 7
hub = root / "custom_components/homemate"
with ZipFile(dist / "HomeMate-suite.zip", "w", ZIP_DEFLATED) as suite, ZipFile(
    dist / "homemate.zip", "w", ZIP_DEFLATED
) as hacs:
    for component in [hub, *components]:
        for path in sorted(component.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            suite.write(path, "custom_components/" + str(path.relative_to(component.parent)))
            if component == hub:
                hacs.write(path, path.relative_to(hub))
    for pattern in ("LICENSE", "README.md", "SOURCES", "modules/*/LICENSE", "modules/*/THIRD_PARTY.md"):
        for path in root.glob(pattern):
            suite.write(path, path.relative_to(root))
