from __future__ import annotations

import zipfile
from pathlib import Path

def detect_cloud_export(path: str) -> str:
    """Heuristic: identify Google Takeout / Dropbox / OneDrive / iCloud layout."""
    p = Path(path)
    if p.is_file() and zipfile.is_zipfile(path):
        try:
            with zipfile.ZipFile(path, "r") as zf:
                names = [n.lower() for n in zf.namelist()[:200]]
            joined = " ".join(names)
            if "takeout" in joined or "my activity" in joined or "location history" in joined:
                return "google_takeout"
            if "dropbox" in joined or any("camera uploads" in n for n in names):
                return "dropbox"
            if "onedrive" in joined or any("documents/" in n for n in names):
                return "onedrive"
        except Exception:
            pass
        return "zip_unknown"
    if p.is_dir():
        kids = {c.name.lower() for c in p.iterdir()}
        if "manifest.plist" in kids or "info.plist" in kids:
            return "icloud_backup"
        if "takeout" in kids or any("my activity" in c.name.lower() for c in p.iterdir()):
            return "google_takeout_dir"
        if any(c.suffix.lower() == ".json" and "drive" in c.name.lower() for c in p.rglob("*.json")):
            return "google_takeout_dir"
    return "unknown"
