"""Installér valgte moduler uden at overtage selvstændige installationer."""
from contextlib import ExitStack
from hashlib import sha256
import json
import logging
from pathlib import Path
import shutil
from threading import Lock
from tempfile import TemporaryDirectory

ROOT = Path(__file__).parent
MODULES = ("menumate", "barmate", "fixmate", "postmate", "printmate", "roommate", "wattmate")
MARKER = ".homemate-version"
ADAPTER = ".homemate-adapter"
_LOGGER = logging.getLogger(__name__)

# Exact custom_components/<domain> contents of the revisions recorded in SOURCES.
ORIGINALS = {
    "barmate": "fb5810b1bda4cb6b065507f1c25d56ce9f71e939b85d89b38f5a615884f46d63",
    "fixmate": "c62f3db6ae330cc088ab392ba17f0b752fe5e6d4ab517eef238557e605913f75",
    "menumate": "aaa31077118be9bcb21f0f2a39a53ff3cc6e378ddaccebeea3cc42bb279cf84f",
    "postmate": "4ad417790d1086cbc8c2e7693ba1f6bb1a2306f8c84ed21159c8eee39fd0a613",
    "printmate": "ff10a920a42f6320461a50f324ec848d2fd998469574d01a9ac3fe4496e1efb4",
    "roommate": "87208ae8b66cf42fddd5606955c8f223c0711d195fac6c60dc0e37e97b312fb9",
    "wattmate": "b17039155c44278ba1995589c01ef8f0bde0fae94277cb50f6234cce29e08150",
}


def is_adapter(folder, domain):
    marker = folder / ADAPTER
    return (not folder.is_symlink() and not marker.is_symlink() and marker.is_file()
            and marker.read_text(encoding="utf-8").strip() == domain)


def prepare(domains, root=ROOT, protected=()):
    """Prepare discovery files only. Legacy modules need an explicit migration."""
    changed = []
    blocked = hacs_conflicts(root)
    for name in domains:
        if blocked is None or name in blocked:
            continue
        try:
            with _lock:
                state = inspect_module(name, root)
                if state == "new" and name in protected:
                    continue
                if state not in ("new", "update"):
                    continue
                source = root / "pakke" / name
                if not is_adapter(source, name):
                    continue
                if state == "update" and not is_adapter(root.parent / name, name):
                    continue
                _apply([name], {name: state}, root, (), metadata_only=True)
                changed.append(name)
        except (OSError, ValueError):
            _LOGGER.exception("Kunne ikke klargøre %s. Andre moduler fortsætter.", name)
    return changed


def fingerprint(directory, *, portable=False):
    digest = sha256()
    for path in sorted(directory.rglob("*"), key=Path.as_posix if portable else None):
        if path.is_symlink():
            raise ValueError("Symbolsk link i modul")
        if portable and not path.is_dir():
            if not path.is_file() or ("__pycache__" in path.parts and path.suffix != ".pyc"):
                raise ValueError("Uventet fil i separat modul")
        if path.is_file() and "__pycache__" not in path.parts and path != directory / MARKER:
            digest.update(path.relative_to(directory).as_posix().encode() + b"\0")
            digest.update(sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def original(folder, name):
    marker = folder / MARKER
    return (folder.is_dir() and not folder.is_symlink() and not marker.exists()
            and not marker.is_symlink() and fingerprint(folder, portable=True) == ORIGINALS[name])


def _hacs_domains(domain, full_name):
    return {str(domain).lower(), str(full_name).rsplit("/", 1)[-1].lower()}.intersection(MODULES)


def live_conflicts(hass):
    """Read HACS only on the HA event loop. Never change its repository objects."""
    hacs = hass.data.get("hacs")
    if hacs is None:
        return set()
    try:
        blocked = set()
        for repo in hacs.repositories.list_downloaded:
            blocked.update(_hacs_domains(repo.data.domain, repo.data.full_name))
        return blocked
    except (AttributeError, TypeError, KeyError, RuntimeError):
        return None


async def registration_conflicts(hass):
    stored = await hass.async_add_executor_job(hacs_conflicts)
    active = live_conflicts(hass)
    if stored is None or active is None:
        return None
    return stored | active


def hacs_conflicts(root=ROOT):
    """Read HACS 2.0.5 snapshots only. Absence is never proof of independence."""
    storage = root.parent.parent / ".storage"
    blocked = set()
    for key in ("hacs.repositories", "hacs.data"):
        path = storage / key
        try:
            if storage.is_symlink() or path.is_symlink():
                return None
            if not path.exists():
                continue
            snapshot = json.loads(path.read_bytes())
            if str(snapshot["version"]) != "6":
                return None
            data = snapshot["data"]
            if key == "hacs.data":
                groups = data["repositories"].values()
                rows = (row for group in groups for row in group)
            else:
                rows = data.values()
            for row in rows:
                if row.get("installed"):
                    blocked.update(_hacs_domains(row.get("domain"), row.get("full_name")))
        except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
            return None
    return blocked


def transferable(root=ROOT):
    result = []
    for name in MODULES:
        try:
            if (is_adapter(root / "pakke" / name, name)
                    and original(root.parent / name, name)):
                version = json.loads((root.parent / name / "manifest.json").read_text())["version"]
                result.append({"value": name, "label": name[:-4].capitalize() + "Mate " + version})
        except (OSError, ValueError, KeyError):
            continue
    return result


def valid_backup(folder, name):
    if original(folder, name):
        return True
    marker = folder / MARKER
    return marker.is_file() and not marker.is_symlink() and marker.read_text() == fingerprint(folder)


def inspect_module(domain, root=ROOT):
    if domain not in MODULES:
        raise ValueError("Ukendt modul")
    source = root / "pakke" / domain
    target = root.parent / domain
    if target.is_symlink():
        return "external"
    if not (source / "manifest.json").is_file():
        return "unavailable"
    if not target.exists():
        return "new"
    marker = target / MARKER
    if not marker.is_file() or marker.is_symlink():
        return "external"
    current = marker.read_text()
    if fingerprint(target) != current:
        return "changed"
    return "current" if fingerprint(source) == current else "update"


def choices():
    states = {}
    for name in MODULES:
        try:
            states[name] = inspect_module(name)
        except (OSError, ValueError):
            states[name] = "changed"
    return states


_lock = Lock()


def backup_path(root, name):
    return root.parent / ".homemate-backup" / name


def restorable(root=ROOT):
    result = []
    for name in MODULES:
        folder = backup_path(root, name)
        try:
            if folder.parent.is_symlink() or folder.is_symlink() or not folder.is_dir():
                continue
            if not valid_backup(folder, name):
                continue
            if inspect_module(name, root) in ("update", "current"):
                if fingerprint(folder) != fingerprint(root.parent / name):
                    result.append(name)
        except (OSError, ValueError):
            continue
    return result


def install(selected, expected, root=ROOT, restore=(), *, transfer=()):
    with _lock:
        if transfer:
            if selected or restore or not set(transfer).issubset(MODULES):
                raise ValueError("Flyt separate moduler i et trin for sig")
            return _apply(transfer, expected, root, (), transfer=True)
        if set(restore) & set(selected) or not set(restore).issubset(restorable(root)):
            raise ValueError("Ugyldigt valg af sikkerhedskopi")
        _apply(selected, expected, root, restore)


def _apply(selected, expected, root, restore, *, metadata_only=False, transfer=False):
    """Forbered og kontrollér alle mapper før første omdøbning."""
    blocked = set() if metadata_only else hacs_conflicts(root)
    if blocked is None or blocked.intersection([*selected, *restore]):
        raise ValueError("Kontrollér separat installation i HACS")
    with TemporaryDirectory(dir=root.parent, prefix=".homemate-") as work:
        staged = []
        for name in dict.fromkeys([*selected, *restore]):
            state = inspect_module(name, root)
            allowed = ("current", "update") if name in restore else ("new", "update")
            if transfer:
                allowed = ("external",)
                if not original(root.parent / name, name) or not is_adapter(root / "pakke" / name, name):
                    raise ValueError("Ukendt separat installation")
            if state != expected.get(name) or state not in allowed:
                raise ValueError("Modulstatus er ændret")
            source = backup_path(root, name) if name in restore else root / "pakke" / name
            if source.is_symlink() or source.parent.is_symlink():
                raise ValueError("Ugyldig pakkemappe")
            if is_adapter(source, name):
                implementation = root / "bundled" / name
                if (implementation.parent.is_symlink() or implementation.is_symlink()
                        or not (implementation / "__init__.py").is_file()
                        or json.loads((implementation / "manifest.json").read_text()).get("domain") != name):
                    raise ValueError("Indbygget modul mangler")
            if json.loads((source / "manifest.json").read_text()).get("domain") != name:
                raise ValueError("Forkert modul")
            checksum = fingerprint(source)
            temp = Path(work) / name
            shutil.copytree(source, temp, ignore=shutil.ignore_patterns("__pycache__"))
            if name not in restore or not original(source, name):
                (temp / MARKER).write_text(checksum)
            if fingerprint(temp) != checksum:
                raise ValueError("Ufuldstændig kopi")
            staged.append((name, temp, state))
        with ExitStack() as rollback:
            def move(source, destination):
                source.rename(destination)
                rollback.callback(destination.rename, source)

            for name, temp, state in staged:
                if inspect_module(name, root) != state:
                    raise ValueError("Modulstatus er ændret")
                target = root.parent / name
                old = Path(work) / ("old-" + name)
                if state != "new" and not metadata_only:
                    backup = backup_path(root, name)
                    if backup.parent.is_symlink() or backup.is_symlink():
                        raise ValueError("Ugyldig sikkerhedskopimappe")
                    backup.parent.mkdir(exist_ok=True, mode=0o700)
                    fresh = Path(work) / ("backup-" + name)
                    shutil.copytree(target, fresh, ignore=shutil.ignore_patterns("__pycache__"))
                    if not valid_backup(fresh, name) or (transfer and not original(fresh, name)):
                        raise ValueError("Kopi kunne ikke bekræftes")
                    if backup.exists():
                        if not backup.is_dir() or not valid_backup(backup, name):
                            raise ValueError("Sikkerhedskopien er ændret")
                        move(backup, Path(work) / ("previous-" + name))
                    move(fresh, backup)
                if state != "new":
                    move(target, old)
                    if transfer and not original(old, name):
                        raise ValueError("Modulfiler er ændret")
                move(temp, target)
            rollback.pop_all()
