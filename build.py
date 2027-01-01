"""Byg den samlede HACS-pakke og en tilsvarende manuel installation."""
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
    def add(path, name):
        suite.write(path, "custom_components/homemate/" + name)
        hacs.write(path, name)

    for component in [hub, *components]:
        prefix = "" if component == hub else f"pakke/{component.name}/"
        for path in sorted(component.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                add(path, prefix + path.relative_to(component).as_posix())
        if component != hub:
            for name in ("LICENSE", "THIRD_PARTY.md"):
                path = component.parent.parent / name
                if path.exists():
                    add(path, prefix + name)
    for name in ("LICENSE", "README.md", "SOURCES"):
        add(root / name, name)

from demo_build import build_demo

build_demo(hub / "frontend", dist / "HomeMate-demo.html")
