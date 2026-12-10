from __future__ import annotations

import zipfile
from pathlib import Path

ZIP_MAX_MEMBER = 50 * 1024 * 1024   # 50 MB


ZIP_MAX_TOTAL  = 400 * 1024 * 1024  # 400 MB


ZIP_MAX_RATIO  = 100


ZIP_MAX_FILES  = 40_000


def _zip_member_ok(info: zipfile.ZipInfo) -> bool:
    name = info.filename
    if name.startswith("/") or name.startswith("\\") or ".." in Path(name).parts:
        return False
    if info.file_size > ZIP_MAX_MEMBER:
        return False
    if info.compress_size > 0 and (info.file_size / max(info.compress_size, 1)) > ZIP_MAX_RATIO:
        return False
    return True


def safe_zip_read(zf: zipfile.ZipFile, name: str, maxsize: int = ZIP_MAX_MEMBER) -> bytes:
    """Read a zip member with ZipSlip + size guards."""
    try:
        info = zf.getinfo(name)
    except KeyError:
        return b""
    if not _zip_member_ok(info):
        return b""
    with zf.open(name) as fh:
        return fh.read(maxsize)


def safe_zip_namelist(zf: zipfile.ZipFile) -> list:
    infos = zf.infolist()
    if len(infos) > ZIP_MAX_FILES:
        raise ValueError("Archive has too many members")
    total = 0
    names = []
    for info in infos:
        if not _zip_member_ok(info):
            continue
        total += info.file_size
        if total > ZIP_MAX_TOTAL:
            raise ValueError("Archive uncompressed size exceeds limit")
        names.append(info.filename)
    return names


_timeline: list = []


def timeline_add(ts, source, event, detail=""):
    """Add an event to the global timeline."""
    _timeline.append({
        "timestamp": str(ts) if ts else "",
        "source":    str(source),
        "event":     str(event),
        "detail":    str(detail),
    })


def timeline_sort():
    _timeline.sort(key=lambda x: x.get("timestamp") or "")
