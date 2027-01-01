"""Installér valgte moduler uden at overtage selvstændige installationer."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
from threading import Lock
from tempfile import TemporaryDirectory

ROOT = Path(__file__).parent
MODULES = ("menumate", "barmate", "fixmate", "postmate", "printmate", "roommate", "wattmate")
MARKER = ".homemate-version"


def fingerprint(directory):
    digest = sha256()
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise ValueError("Symbolsk link i modul")
        if path.is_file() and "__pycache__" not in path.parts and path != directory / MARKER:
            digest.update(path.relative_to(directory).as_posix().encode() + b"\0")
            digest.update(sha256(path.read_bytes()).digest())
    return digest.hexdigest()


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
            if (folder / MARKER).read_text() != fingerprint(folder):
                continue
            if inspect_module(name, root) in ("update", "current"):
                if fingerprint(folder) != fingerprint(root.parent / name):
                    result.append(name)
        except (OSError, ValueError):
            continue
    return result


def install(selected, expected, root=ROOT, restore=()):
    with _lock:
        if set(restore) & set(selected) or not set(restore).issubset(restorable(root)):
            raise ValueError("Ugyldigt valg af sikkerhedskopi")
        _apply(selected, expected, root, restore)


def _apply(selected, expected, root, restore):
    """Forbered og kontrollér alle mapper før første omdøbning."""
    with TemporaryDirectory(dir=root.parent, prefix=".homemate-") as work:
        staged = []
        for name in dict.fromkeys([*selected, *restore]):
            state = inspect_module(name, root)
            allowed = ("current", "update") if name in restore else ("new", "update")
            if state != expected.get(name) or state not in allowed:
                raise ValueError("Modulstatus er ændret")
            source = backup_path(root, name) if name in restore else root / "pakke" / name
            if json.loads((source / "manifest.json").read_text())["domain"] != name:
                raise ValueError("Forkert modul")
            checksum = fingerprint(source)
            temp = Path(work) / name
            shutil.copytree(source, temp, ignore=shutil.ignore_patterns("__pycache__"))
            (temp / MARKER).write_text(checksum)
            if fingerprint(temp) != checksum:
                raise ValueError("Ufuldstændig kopi")
            staged.append((name, temp, state))
        done = []
        try:
            for name, temp, state in staged:
                if inspect_module(name, root) != state:
                    raise ValueError("Modulstatus er ændret")
                target = root.parent / name
                old = Path(work) / ("old-" + name)
                if state != "new":
                    backup = backup_path(root, name)
                    if backup.parent.is_symlink() or backup.is_symlink():
                        raise ValueError("Ugyldig sikkerhedskopimappe")
                    backup.parent.mkdir(exist_ok=True, mode=0o700)
                    fresh = Path(work) / ("backup-" + name)
                    shutil.copytree(target, fresh, ignore=shutil.ignore_patterns("__pycache__"))
                    if fingerprint(fresh) != (fresh / MARKER).read_text():
                        raise ValueError("Kopi kunne ikke bekræftes")
                    if backup.exists():
                        if not backup.is_dir() or (backup / MARKER).read_text() != fingerprint(backup):
                            raise ValueError("Sikkerhedskopien er ændret")
                        backup.rename(Path(work) / ("previous-" + name))
                    fresh.rename(backup)
                    target.rename(old)
                done.append((target, old, temp))
                temp.rename(target)
        except Exception:
            for target, old, temp in reversed(done):
                if not temp.exists():
                    target.rename(temp)
                if old.exists():
                    old.rename(target)
            raise
