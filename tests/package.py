"""Check both local distribution formats, including HA discovery metadata."""
import json
import re
from zipfile import ZipFile

domains = {"menumate", "barmate", "fixmate", "postmate", "printmate", "roommate", "wattmate"}
prefix = "custom_components/homemate/"
with ZipFile("dist/homemate.zip") as hacs, ZipFile("dist/HomeMate-suite.zip") as suite:
    files = set(hacs.namelist())
    assert len(files) == len(hacs.namelist()) == len(suite.namelist())
    assert {prefix + name for name in files} == set(suite.namelist())
    for name in files:
        assert "__pycache__" not in name and ".." not in name.split("/")
        assert hacs.read(name) == suite.read(prefix + name), name
        if name.endswith((".py",".js",".json",".yaml")):
            assert not re.search(rb"github\.com/Sipper2901/(?:Bar|Fix|Menu|Post|Print|Room|Watt)Mate\b",
                                 hacs.read(name),re.I), name
    assert {name.split("/")[1] for name in files if name.startswith("pakke/")} == domains
    assert "pakke/postmate/THIRD_PARTY.md" in files
    assert not any("/tests/" in name or "/node_modules/" in name for name in files)
    hub = json.loads(hacs.read("manifest.json"))
    assert f'URL = "/homemate-assets/{hub["version"]}"' in hacs.read("__init__.py").decode()
    for domain in domains:
        adapter = f"pakke/{domain}/"
        code = f"bundled/{domain}/"
        assert hacs.read(adapter + ".homemate-adapter").decode().strip() == domain
        manifest = json.loads(hacs.read(adapter + "manifest.json"))
        assert manifest["domain"] == domain
        assert not manifest.get("requirements"), domain
        assert manifest["documentation"] == hub["documentation"]
        assert manifest["issue_tracker"] == hub["issue_tracker"]
        assert any(name.startswith(code) and name.endswith(".js") for name in files), domain
        assert not any(name.startswith(adapter) and name.endswith(".js") for name in files)
        for name in files:
            if name.startswith(code) and name.endswith(".py") and "/" not in name[len(code):]:
                stub = hacs.read(adapter + name[len(code):])
                assert f"from custom_components.homemate.bundled.{domain}".encode() in stub
                compile(stub, name, "exec")
print("Begge pakker har samme indhold og syv indbyggede moduler OK")
