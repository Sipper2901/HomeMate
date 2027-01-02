"""Exercise HACS 2.0.5 locally. Pass extracted HACS and the previous HomeMate ZIP."""
import asyncio
from io import BytesIO
import json
from pathlib import Path
import runpy
import shutil
import sys
import tempfile
from unittest.mock import AsyncMock, patch
from zipfile import ZipFile

from aiohttp import ClientSession
from homeassistant import bootstrap, loader
from homeassistant.core import HomeAssistant

root = Path(__file__).resolve().parents[1]
install = runpy.run_path(root / "custom_components/homemate/install.py")
source = Path(sys.argv[1]).resolve()
assert source.name == "hacs" and json.loads((source / "manifest.json").read_text())["version"] == "2.0.5"

previous = Path(sys.argv[2]).read_bytes()
current = (root / "dist/homemate.zip").read_bytes()
manifest = json.loads((root / "hacs.json").read_text())


async def exercise(hass, config):
    from custom_components.hacs.base import HacsBase
    from custom_components.hacs.enums import HacsCategory
    from custom_components.hacs.exceptions import HacsException
    from custom_components.hacs.repositories.base import HacsManifest
    from custom_components.hacs.utils.data import HacsData

    def registry():
        instance = HacsBase()
        instance.hass = hass
        instance.core.config_path = str(config)
        instance.data = HacsData(instance)
        instance.common.categories.add(HacsCategory.INTEGRATION)
        return instance

    hacs = registry()
    for ident, name in (("100", "HomeMate"), ("101", "FixMate")):
        await hacs.async_register_repository("Sipper2901/" + name, HacsCategory.INTEGRATION,
                                             check=False, repository_id=ident)
        repo = hacs.repositories.get_by_id(ident)
        repo.data.domain = name.lower()
        repo.content.path.local = repo.localpath
        assert Path(repo.localpath) == config / "custom_components" / name.lower()

    home = hacs.repositories.get_by_id("100")
    home.repository_manifest = HacsManifest.from_dict(manifest)
    folder = Path(home.localpath)
    with ZipFile(BytesIO(current)) as candidate:
        release = "v" + json.loads(candidate.read("manifest.json"))["version"]
    with patch.object(home, "update_repository", AsyncMock()), patch.object(
            hacs, "async_download_file", AsyncMock()) as download:
        for content in (previous, b"broken zip", current):
            if content == b"broken zip":
                download.return_value = content
                try:
                    await home.async_install_repository(version=release)
                except HacsException:
                    pass
                else:
                    raise AssertionError("Corrupt ZIP accepted")
                assert home.data.installed_version == "v0.9.4"
                assert install["fingerprint"](folder) == before
                continue
            with ZipFile(BytesIO(content)) as package:
                version = "v" + json.loads(package.read("manifest.json"))["version"]
                download.return_value = content
                await home.async_install_repository(version=version)
                assert download.call_args.args[0].endswith("/" + version + "/homemate.zip")
                assert home.data.installed_version == version
                assert all((folder / f).read_bytes() == package.read(f) for f in package.namelist()
                           if not f.endswith("/"))
            before = install["fingerprint"](folder)
    print("HACS · 0.9.4, beskadiget ZIP, tilbageførsel og opdatering OK")

    fix = hacs.repositories.get_by_id("101")
    fix.data.installed = True
    hass.data["hacs"] = hacs
    assert install["live_conflicts"](hass) == {"fixmate"}
    assert not install["hacs_conflicts"](folder)
    target = Path(fix.localpath)
    target.mkdir()
    (target / "fixture.txt").write_text("Kun test")
    await hacs.data.async_force_write()
    assert install["hacs_conflicts"](folder) == {"fixmate"}
    assert not install["prepare"](["fixmate"], folder)
    restored = registry()
    assert await restored.data.restore()
    assert {repo.data.domain for repo in restored.repositories.list_downloaded} == {"homemate","fixmate"}
    fix = restored.repositories.get_by_id("101")
    assert Path(fix.content.path.local).resolve() == target.resolve()
    hass.data["hacs"] = restored
    await fix.uninstall()
    assert not install["live_conflicts"](hass)
    assert install["hacs_conflicts"](folder) == {"fixmate"}
    await restored.data.async_force_write()
    assert not target.exists() and not install["hacs_conflicts"](folder)
    assert install["fingerprint"](folder) == before
    print("HACS · registrering, genindlæsning, beskyttelse og afinstallation OK")


async def main(config):
    hass = HomeAssistant(str(config))
    loader.async_setup(hass)
    hass.config.skip_pip = True
    await bootstrap.async_from_config_dict({
        "homeassistant":{"latitude":55,"longitude":12,"time_zone":"Europe/Copenhagen","elevation":1,"unit_system":"metric"},
        "http":{"server_host":"127.0.0.1","server_port":8124},
    }, hass)
    try:
        with patch.object(ClientSession, "_request", side_effect=AssertionError("HTTP")) as http:
            await exercise(hass, config)
            http.assert_not_called()
    finally:
        await hass.async_stop(force=True)


with tempfile.TemporaryDirectory(prefix="homemate-hacs-") as work:
    # HACS derives a shared backup path from gettempdir() at import time.
    tempfile.tempdir = work
    config = Path(work) / "config"
    config.mkdir()
    shutil.copytree(source, config / 'custom_components/hacs')
    sys.path.insert(0, str(config))
    asyncio.run(main(config))
