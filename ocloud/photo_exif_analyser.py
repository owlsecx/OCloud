from __future__ import annotations

import os
import struct
from pathlib import Path
from typing import Optional

from .colors import C, color
from .optional_imports import exif_mod
from .safe_zip import timeline_add

class PhotoAnalyser:
    """
    Extracts EXIF metadata from image files.
    GPS coordinates, camera model, software, timestamps.
    No PIL required — uses raw EXIF parsing.
    """

    SUPPORTED = {".jpg", ".jpeg", ".tiff", ".tif", ".heic", ".heif", ".png"}

    def analyse_folder(self, path: str) -> list:
        folder  = Path(path)
        results = []
        images  = [f for f in folder.rglob("*")
                   if f.suffix.lower() in self.SUPPORTED]
        total   = len(images)
        print(color("  [*] Found " + str(total) + " image(s) to scan...", C.DIM))
        for i, img in enumerate(images[:500], 1):
            if i % 50 == 0:
                print(color("  [*] Processed " + str(i) + "/" + str(total) + "...", C.DIM))
            r = self.analyse_file(str(img))
            if r:
                results.append(r)
        return results

    def analyse_file(self, path: str) -> Optional[dict]:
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
            "stripped":     False,
        }

        # Try exifread first
        if exif_mod:
            try:
                with open(path, "rb") as f:
                    tags = exif_mod.process_file(f, stop_tag="GPS GPSLongitude",
                                                 details=False)
                if tags:
                    result["has_exif"]     = True
                    result["datetime"]     = str(tags.get("EXIF DateTimeOriginal",
                                                           tags.get("Image DateTime", "")))
                    result["camera_make"]  = str(tags.get("Image Make", ""))
                    result["camera_model"] = str(tags.get("Image Model", ""))
                    result["software"]     = str(tags.get("Image Software", ""))
                    lat = self._exifread_gps(tags, "GPS GPSLatitude",  "GPS GPSLatitudeRef")
                    lon = self._exifread_gps(tags, "GPS GPSLongitude", "GPS GPSLongitudeRef")
                    if lat is not None and lon is not None:
                        result["gps_lat"] = round(lat, 6)
                        result["gps_lon"] = round(lon, 6)
                        result["gps_str"] = (str(round(lat, 6)) + ", " +
                                             str(round(lon, 6)))
                        timeline_add(
                            result["datetime"], "Photo GPS",
                            "Photo at " + result["gps_str"],
                            Path(path).name
                        )
            except Exception:
                pass

        # Fallback: raw JPEG EXIF parsing
        if not result["has_exif"]:
            raw = self._raw_exif(path)
            if raw:
                result["has_exif"]     = True
                result["datetime"]     = raw.get("datetime", "")
                result["camera_make"]  = raw.get("make", "")
                result["camera_model"] = raw.get("model", "")

        # Detect stripped metadata
        ext = Path(path).suffix.lower()
        if ext in (".jpg", ".jpeg") and not result["has_exif"]:
            result["stripped"] = True

        if result["datetime"]:
            timeline_add(
                result["datetime"], "Photo",
                "Photo taken — " + result["camera_model"],
                Path(path).name
            )

        if result["has_exif"] or result["stripped"]:
            return result
        return None

    def _exifread_gps(self, tags: dict, coord_tag: str, ref_tag: str) -> Optional[float]:
        try:
            coord = tags.get(coord_tag)
            ref   = tags.get(ref_tag)
            if not coord:
                return None
            vals = coord.values
            deg  = float(vals[0].num) / float(vals[0].den)
            mn   = float(vals[1].num) / float(vals[1].den)
            sec  = float(vals[2].num) / float(vals[2].den)
            val  = deg + mn / 60 + sec / 3600
            if ref and str(ref).upper() in ("S", "W"):
                val = -val
            return val
        except Exception:
            return None

    def _raw_exif(self, path: str) -> dict:
        """Minimal raw JPEG EXIF reader — no dependencies."""
        result = {}
        try:
            with open(path, "rb") as f:
                data = f.read(65536)
            idx = data.find(b"\xff\xe1")
            if idx < 0:
                return result
            # Validate APP1 / Exif header
            if data[idx + 4:idx + 8] != b"Exif":
                return result
            exif_start = idx + 10
            tiff = data[exif_start:]
            if len(tiff) < 8:
                return result
            byte_order = tiff[:2]
            big_endian = byte_order == b"MM"
            fmt = ">" if big_endian else "<"

            def read_uint16(offset):
                if offset + 2 > len(tiff):
                    raise ValueError("Out of bounds")
                return struct.unpack_from(fmt + "H", tiff, offset)[0]

            def read_uint32(offset):
                if offset + 4 > len(tiff):
                    raise ValueError("Out of bounds")
                return struct.unpack_from(fmt + "I", tiff, offset)[0]

            ifd_offset  = read_uint32(4)
            num_entries = read_uint16(ifd_offset)

            for i in range(num_entries):
                entry_offset = ifd_offset + 2 + i * 12
                if entry_offset + 12 > len(tiff):
                    break
                tag_id = read_uint16(entry_offset)
                fmt_id = read_uint16(entry_offset + 2)
                # fmt_id 2 = ASCII string
                if fmt_id == 2:
                    count      = read_uint32(entry_offset + 4)
                    val_offset = read_uint32(entry_offset + 8)
                    if count <= 4:
                        raw_val = tiff[entry_offset + 8: entry_offset + 8 + count]
                    else:
                        if val_offset + count > len(tiff):
                            continue
                        raw_val = tiff[val_offset: val_offset + count]
                    val = raw_val.rstrip(b"\x00").decode("ascii", "ignore").strip()
                    if tag_id == 0x010F:
                        result["make"] = val
                    elif tag_id == 0x0110:
                        result["model"] = val
                    elif tag_id in (0x0132, 0x9003):
                        result["datetime"] = val
        except Exception:
            pass
        return result
