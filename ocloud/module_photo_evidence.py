from __future__ import annotations

import csv
import datetime
import json
import os

from .colors import C, color
from .helpers import print_header, row, section
from .report_export import _photo_analyser, _session

def module_photos():
    print_header("Photo Evidence — EXIF Metadata Extractor")
    path = input(color("\n  [»] Image folder path: ", C.CYAN)).strip().strip('"')
    if not os.path.isdir(path):
        print(color("  [✘] Not a directory: " + path, C.RED))
        return

    results = _photo_analyser.analyse_folder(path)

    if not results:
        print(color("  [!] No EXIF data found in images.", C.YELLOW))
        return

    gps_photos     = [r for r in results if r.get("gps_lat") is not None]
    stripped_count = sum(1 for r in results if r.get("stripped"))
    cameras: dict  = {}
    for r in results:
        model = r.get("camera_model", "").strip()
        if model:
            cameras[model] = cameras.get(model, 0) + 1

    section("Photo Evidence Summary")
    row("Images Scanned",    str(len(results)))
    row("With GPS Data",     str(len(gps_photos)))
    row("Stripped Metadata", str(stripped_count))
    row("Unique Cameras",    str(len(cameras)))

    if cameras:
        section("Camera / Device Models")
        for model, count in sorted(cameras.items(), key=lambda x: -x[1]):
            print("  " + color("│", C.YELLOW) + "  " +
                  color(model[:45].ljust(45), C.WHITE) +
                  " " + color(str(count) + " photo(s)", C.DIM))

    if gps_photos:
        section("Photos with GPS Coordinates (first 10)")
        print("  " + color("│", C.YELLOW) + "  " +
              color("FILE".ljust(35), C.DIM) +
              color("COORDINATES".ljust(24), C.DIM) +
              color("DATE", C.DIM))
        print(color("  " + "─" * 75, C.DIM))
        for r in gps_photos[:10]:
            fname  = r["file"][:33].ljust(35)
            coords = r["gps_str"][:22].ljust(24)
            date   = r.get("datetime", "")[:19]
            print("  " + color("│", C.YELLOW) + "  " +
                  color(fname, C.WHITE) +
                  color(coords, C.CYAN) +
                  color(date, C.DIM))

    if stripped_count > 0:
        section("Stripped Metadata Warning")
        print("  " + color("│", C.YELLOW) + "  " +
              color("[!] " + str(stripped_count) +
                    " image(s) have had EXIF metadata removed.", C.YELLOW))
        print("  " + color("│", C.YELLOW) + "  " +
              color("    This may indicate deliberate evidence tampering.", C.DIM))

    _session.extend([{"type": "Photo Evidence", "summary": {
        "total": len(results), "gps": len(gps_photos),
        "stripped": stripped_count, "cameras": cameras
    }}])

    print()
    choice = input(color("  [?] Export GPS data? [J]SON / [C]SV / [N]o: ",
                         C.YELLOW)).strip().upper()
    if choice in ("J", "C"):
        ts_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        if choice == "J":
            out = "ocloud_photos_" + ts_str + ".json"
            with open(out, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2, ensure_ascii=False, default=str)
        else:
            out = "ocloud_photos_" + ts_str + ".csv"
            fieldnames = [
                "file", "datetime", "camera_make", "camera_model",
                "gps_lat", "gps_lon", "gps_str", "size_kb", "stripped"
            ]
            with open(out, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=fieldnames)
                w.writeheader()
                for r in results:
                    w.writerow({k: r.get(k, "") for k in fieldnames})
        print(color("  [✔] Saved: " + out, C.GREEN))
