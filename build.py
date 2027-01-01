"""Byg den samlede HACS-pakke og en tilsvarende manuel installation."""
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
dist = root / "dist"
dist.mkdir(exist_ok=True)
components = sorted(root.glob("modules/*/custom_components/*mate"))
assert len(components) == 7
hub = root / "custom_components/homemate"
embedded = {"barmate", "fixmate", "menumate", "postmate", "printmate", "roommate", "wattmate"}
assert {path.name for path in components} == embedded


def adapter(path, domain):
    """Keep HA discovery at the original domain; import the bundled implementation."""
    if path.suffix == ".py" and len(path.parts) == 1:
        target = f"custom_components.homemate.bundled.{domain}"
        if path.stem != "__init__":
            target += "." + path.stem
        return f'"""HomeMate compatibility module for {domain}."""\nfrom {target} import *\n'
    return None


with ZipFile(dist / "HomeMate-suite.zip", "w", ZIP_DEFLATED) as suite, ZipFile(
    dist / "homemate.zip", "w", ZIP_DEFLATED
) as hacs:
    def add(path, name):
        suite.write(path, "custom_components/homemate/" + name)
        hacs.write(path, name)

    def generated(name, content):
        suite.writestr("custom_components/homemate/" + name, content)
        hacs.writestr(name, content)

    generated("bundled/__init__.py", '"""Bundled HomeMate integrations."""\n')
    for component in [hub, *components]:
        domain = component.name
        prefix = "" if component == hub else f"pakke/{domain}/"
        if domain in embedded:
            generated(prefix + ".homemate-adapter", domain + "\n")
        for path in sorted(component.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                relative = path.relative_to(component)
                name = relative.as_posix()
                if component == hub:
                    add(path, prefix + name)
                    continue
                add(path, f"bundled/{domain}/{name}")
                code = adapter(relative, domain)
                if code:
                    generated(prefix + name, code)
                elif name == "manifest.json":
                    manifest = json.loads(path.read_text(encoding="utf-8"))
                    manifest["documentation"] = "https://github.com/Sipper2901/HomeMate"
                    manifest["issue_tracker"] = manifest["documentation"] + "/issues"
                    generated(prefix + name, json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
                elif relative.parts[0] in ("translations", "brand") or name in (
                    "icons.json", "strings.json", "services.yaml"
                ):
                    add(path, prefix + name)
        if component != hub:
            for name in ("LICENSE", "THIRD_PARTY.md"):
                path = component.parent.parent / name
                if path.exists():
                    add(path, prefix + name)
    for name in ("LICENSE", "README.md", "SOURCES"):
        add(root / name, name)

from demo_build import build_demo

build_demo(hub / "frontend", dist / "HomeMate-demo.html")
