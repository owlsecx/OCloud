from __future__ import annotations

import re
import zipfile
from pathlib import Path

LABELS = {
    "google_takeout": "Google Takeout ZIP",
    "google_takeout_dir": "Google Takeout folder",
    "icloud_backup": "iCloud / iTunes backup",
    "dropbox": "Dropbox export ZIP",
    "onedrive": "OneDrive export ZIP",
    "whatsapp_chat": "WhatsApp chat export",
    "zip_unknown": "ZIP archive (unknown layout)",
    "unknown": "Unknown / unsupported",
}

_TAKEOUT = re.compile(r"(^|/)(takeout|my activity|location history( \(timeline\))?)(/|$)", re.I)

def detect_cloud_export(path: str) -> str:
    """Identify Google Takeout / Dropbox / OneDrive / iCloud by the layout."""
    p = Path(path)
    if p.is_file() and zipfile.is_zipfile(path):
        try:
            with zipfile.ZipFile(path, "r") as zf:
                names = zf.namelist()
        except (zipfile.BadZipFile, OSError):
            return "zip_unknown"
        if any(_TAKEOUT.search(n) for n in names):
            return "google_takeout"
        if any(re.search(r"(^|/)_chat\.txt$|(^|/)WhatsApp Chat with ", n) for n in names):
            return "whatsapp_chat"
        # both offer a folder as a ZIP that is named after the service
        folders = {n.split("/")[0].lower() for n in names} | {p.stem.lower()}
        if any(f.startswith("dropbox") or f == "camera uploads" for f in folders):
            return "dropbox"
        if any(f.startswith("onedrive") for f in folders):
            return "onedrive"
        return "zip_unknown"
    if p.is_dir():
        kids = {c.name.lower() for c in p.iterdir()}
        if kids & {"manifest.plist", "manifest.db"} or {"info.plist", "status.plist"} <= kids:
            return "icloud_backup"
        if any(_TAKEOUT.search(n) for n in kids | {p.resolve().name.lower()}):
            return "google_takeout_dir"
    if p.is_file() and p.suffix.lower() == ".txt" and re.match(r"_chat|WhatsApp Chat", p.name, re.I):
        return "whatsapp_chat"
    return "unknown"
