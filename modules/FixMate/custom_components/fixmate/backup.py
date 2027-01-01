"""Hele servicebogen som én zip-fil: fixmate.json og alle kvitteringer og manualer."""

from __future__ import annotations

import json
import shutil
import zipfile
import zlib
from datetime import date, datetime
from pathlib import Path
from typing import Any

from .book import Book, BookError, used_files

NAME = "fixmate.json"
VERSION = 1
MAX_JSON = 50 * 1024 * 1024
MAX_FILE = 10 * 1024 * 1024
MAX_BACKUP = 2 * 1024 * 1024 * 1024


def write(target: Path, data: dict[str, Any], folder: Path, made: datetime) -> None:
    """Filer, der ikke er sat på en ting endnu, kommer ikke med."""
    data = {**data, "loose": {}}
    head = {"app": "fixmate", "version": VERSION, "made": made.isoformat(), "data": data}
    names = sorted(used_files(data))
    # Billeder og PDF er pakket i forvejen, så de bliver bare lagt ned
    with zipfile.ZipFile(target, "w", zipfile.ZIP_STORED, strict_timestamps=False) as box:
        box.writestr(NAME, json.dumps(head, ensure_ascii=False), zipfile.ZIP_DEFLATED)
        for name in names:
            if (folder / name).is_file():
                box.write(folder / name, f"files/{name}")


def look(source: Path, home: str, today: date) -> tuple[Book, dict[str, Any]]:
    """Læs og tjek en backup uden at ændre noget."""
    try:
        with zipfile.ZipFile(source) as box:
            if box.getinfo(NAME).file_size > MAX_JSON:
                raise BookError("backup")
            head = json.loads(box.read(NAME))
            there = set(box.namelist())
        if head["app"] != "fixmate":
            raise BookError("backup")
        if int(head["version"]) > VERSION:
            raise BookError("newer")
        made = datetime.fromisoformat(head["made"]).isoformat()
    except (zipfile.BadZipFile, zlib.error, KeyError, TypeError, ValueError, RuntimeError) as err:
        if isinstance(err, BookError):
            raise
        raise BookError("backup") from err
    book = Book.restore(head["data"], home, today)
    ids = book.files()
    return book, {
        "made": made,
        "things": len(book.things),
        "tasks": len(book.tasks),
        "files": len(ids),
        "missing": sum(f"files/{i}" not in there for i in ids),
    }


def unpack(source: Path, folder: Path, wanted: set[str], file_type: Any) -> set[str]:
    """Læg de ønskede filer i mappen. Svarer med dem, der er skrevet.

    Filens navn i mappen kommer fra bogen og aldrig fra zip-filen."""
    folder.mkdir(parents=True, exist_ok=True)
    done: set[str] = set()
    try:
        with zipfile.ZipFile(source) as box:
            infos = {i.filename: i for i in box.infolist()}
            for name in sorted(wanted):
                info = infos.get(f"files/{name}")
                if info is None or info.file_size > MAX_FILE or (folder / name).exists():
                    continue
                with box.open(info) as data:
                    raw = data.read(MAX_FILE + 1)
                if len(raw) <= MAX_FILE and file_type(raw):
                    done.add(name)
                    (folder / name).write_bytes(raw)
    except (OSError, zipfile.BadZipFile, zlib.error, RuntimeError) as err:
        for name in done:
            (folder / name).unlink(missing_ok=True)
        raise BookError("disk" if isinstance(err, OSError) else "backup") from err
    return done


def clean(path: Path) -> None:
    shutil.rmtree(path, ignore_errors=True)
