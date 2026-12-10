from __future__ import annotations

def _try(mod):
    try:
        return __import__(mod)
    except ImportError:
        return None


PIL_mod   = _try("PIL")


exif_mod  = _try("exifread")


plist_mod = _try("plistlib")

