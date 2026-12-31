from __future__ import annotations

import json
import zipfile
import zlib
from pathlib import PurePosixPath

from .when import to_iso

ZIP_MAX_MEMBER = 300 * 1024 * 1024  # most that is unpacked of one member

ZIP_MAX_FILES  = 2_000_000

class Unreadable(Exception):
    """A member that is not read, with the reason."""

def safe_zip_read(zf: zipfile.ZipFile, name: str, maxsize: int = ZIP_MAX_MEMBER) -> bytes:
    """Content of a member, never unpacked to disk and never more than maxsize."""
    try:
        info = zf.getinfo(name)
        if info.flag_bits & 1:
            raise Unreadable(f"{name}: encrypted")
        # the size in the directory may be a lie, so the limit counts while reading
        with zf.open(info) as fh:
            data = fh.read(maxsize + 1)
    except (KeyError, OSError, zipfile.BadZipFile, zlib.error, RuntimeError, NotImplementedError, EOFError, ValueError) as e:
        raise Unreadable(f"{name}: {e}") from e
    if len(data) > maxsize:
        raise Unreadable(f"{name}: larger than {maxsize // 1048576} MB")
    return data

def zip_json(zf: zipfile.ZipFile, name: str):
    data = safe_zip_read(zf, name)
    try:
        return json.loads(data.decode("utf-8-sig"))
    except (ValueError, RecursionError) as e:
        raise Unreadable(f"{name}: not valid JSON ({e})") from e

def safe_zip_namelist(zf: zipfile.ZipFile) -> list:
    """Names of the files; a name that leads out of the archive is only a name here."""
    infos = zf.infolist()
    if len(infos) > ZIP_MAX_FILES:
        raise ValueError("Archive has too many members")
    return [i.filename for i in infos if not i.is_dir()]

def suffix(name: str) -> str:
    return PurePosixPath(name).suffix.lower()

_timeline: list = []

_known: set = set()

def timeline_add(ts, source, event, detail=""):
    """Add an event to the global timeline, once however often the evidence
    is read. All times get the same form, or they could not be sorted."""
    entry = (to_iso(ts), str(source), str(event), str(detail))
    if entry in _known:
        return
    _known.add(entry)
    _timeline.append(dict(zip(("timestamp", "source", "event", "detail"), entry)))

def timeline_sort():
    """Chronological; events without a time come last."""
    _timeline.sort(key=lambda x: (not x["timestamp"], x["timestamp"]))
