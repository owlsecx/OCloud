from __future__ import annotations

import os
import struct
from pathlib import Path
from typing import Dict, List, Optional

from .safe_zip import timeline_add

_SIZES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 6: 1, 7: 1, 8: 2, 9: 4, 10: 8, 11: 4, 12: 8}

class _Tiff:
    """The tags of a TIFF structure, which is what EXIF data is."""

    def __init__(self, data: bytes):
        order = {b"II*\0": "<", b"MM\0*": ">"}.get(data[:4])
        if order is None:
            raise ValueError("no EXIF header")
        self.data, self.order = data, order

    def num(self, kind: str, at: int) -> int:
        return struct.unpack_from(self.order + kind, self.data, at)[0]

    def tags(self, at: int) -> Dict[int, object]:
        found: Dict[int, object] = {}
        if not at or at + 2 > len(self.data):
            return found
        for i in range(self.num("H", at)):
            entry = at + 2 + i * 12
            if entry + 12 > len(self.data):
                break
            tag, kind, count = self.num("H", entry), self.num("H", entry + 2), self.num("I", entry + 4)
            size  = _SIZES.get(kind, 0) * count
            where = entry + 8 if size <= 4 else self.num("I", entry + 8)
            if not size or count > 100000 or where + size > len(self.data):
                continue
            if kind == 2:
                found[tag] = self.data[where:where + size].split(b"\0")[0].decode("utf-8", "replace").strip()
            elif kind in (5, 10):
                whole = struct.unpack_from(f"{self.order}{count * 2}{'I' if kind == 5 else 'i'}", self.data, where)
                found[tag] = [a / b if b else 0.0 for a, b in zip(whole[::2], whole[1::2])]
            elif kind in (3, 4):
                found[tag] = self.num("H" if kind == 3 else "I", where)
            elif kind == 1:
                found[tag] = self.data[where]
        return found

def _exif_block(path: str) -> bytes:
    """The EXIF data of a picture; b"" if it has none. ValueError if the file
    is not the picture its name says."""
    with open(path, "rb") as f:
        head = f.read(16)
        if head[:4] in (b"II*\0", b"MM\0*"):
            f.seek(0)
            return f.read(64 << 20)
        if head[:3] == b"\xff\xd8\xff":
            f.seek(2)
            while True:
                marker = f.read(4)
                if len(marker) < 4 or marker[0] != 0xFF or marker[1] in (0xDA, 0xD9):
                    return b""
                size = struct.unpack(">H", marker[2:])[0] - 2
                body = f.read(max(size, 0))
                if marker[1] == 0xE1 and body[:4] == b"Exif":
                    return body[6:]
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            f.seek(8)
            while True:
                chunk = f.read(8)
                if len(chunk) < 8 or chunk[4:] in (b"IEND",):
                    return b""
                size = struct.unpack(">I", chunk[:4])[0]
                if chunk[4:] == b"eXIf":
                    return f.read(min(size, 64 << 20))
                f.seek(size + 4, 1)
        if head[4:8] == b"ftyp":                # HEIC: the block lies anywhere in the file
            f.seek(0)
            data = f.read(64 << 20)
            at = data.find(b"Exif\0\0")
            while at >= 0:
                if data[at + 6:at + 10] in (b"II*\0", b"MM\0*"):
                    return data[at + 6:at + 6 + (1 << 20)]
                at = data.find(b"Exif\0\0", at + 1)
            return b""
    raise ValueError("not a picture of a known format")

class PhotoAnalyser:
    """
    Extracts EXIF metadata from image files: GPS coordinates, camera
    model, software, timestamps. Reads JPEG, TIFF, PNG and HEIC itself.
    """

    SUPPORTED = {".jpg", ".jpeg", ".tiff", ".tif", ".heic", ".heif", ".png"}

    def __init__(self):
        self.problems: List[str] = []           # of the last folder

    def images(self, path: str) -> List[Path]:
        return sorted(f for f in Path(path).rglob("*") if f.suffix.lower() in self.SUPPORTED and f.is_file())

    def analyse_folder(self, path: str) -> list:
        self.problems = []
        results = []
        for img in self.images(path):
            try:
                results.append(self.analyse_file(str(img)))
            except (OSError, ValueError, struct.error, IndexError) as e:
                self.problems.append(f"{img}: {getattr(e, 'strerror', None) or e}")
        return results

    def analyse_file(self, path: str) -> dict:
        result = {
            "file":         Path(path).name,
            "path":         path,
            "size_kb":      round(os.path.getsize(path) / 1024, 1),
            "datetime":     "",
            "camera_make":  "",
            "camera_model": "",
            "software":     "",
            "gps_lat":      None,
            "gps_lon":      None,
            "gps_alt":      None,
            "gps_str":      "",
            "has_exif":     False,
        }
        block = _exif_block(path)
        if not block:
            return result
        tiff  = _Tiff(block)
        main  = tiff.tags(tiff.num("I", 4))
        shot  = tiff.tags(main.get(0x8769, 0))
        place = tiff.tags(main.get(0x8825, 0))
        result["camera_make"]  = str(main.get(0x010F, ""))
        result["camera_model"] = str(main.get(0x0110, ""))
        result["software"]     = str(main.get(0x0131, ""))
        result["datetime"]     = str(shot.get(0x9003) or main.get(0x0132) or "")
        lat, lon = self._degrees(place, 2, 1, "S", 90), self._degrees(place, 4, 3, "W", 180)
        # a TIFF always has tags; only these are what is looked for here
        result["has_exif"] = bool(shot or place or result["camera_make"] or result["camera_model"] or result["datetime"] or result["software"])
        name = Path(path).name
        if lat is not None and lon is not None:
            result["gps_lat"], result["gps_lon"] = lat, lon
            result["gps_str"] = f"{lat}, {lon}"
            height = place.get(6)
            if height:
                result["gps_alt"] = round(-height[0] if place.get(5) == 1 else height[0], 1)
            timeline_add(result["datetime"], "Photo GPS", "Photo at " + result["gps_str"], name)
        if result["datetime"]:
            timeline_add(result["datetime"], "Photo", "Photo taken — " + result["camera_model"], name)
        return result

    @staticmethod
    def _degrees(place: dict, tag: int, ref: int, negative: str, limit: int) -> Optional[float]:
        parts = place.get(tag)
        if not isinstance(parts, list) or len(parts) != 3:
            return None
        value = parts[0] + parts[1] / 60 + parts[2] / 3600
        if value > limit:
            return None
        return round(-value if str(place.get(ref, "")).upper() == negative else value, 6)
