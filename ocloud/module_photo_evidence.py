from __future__ import annotations

import os

from .colors import C, color, plain
from .helpers import notes, print_header, row, section
from .report_export import _photo_analyser, export_report, remember

def module_photos():
    print_header("Photo Evidence — EXIF Metadata Extractor")
    path = input(color("\n  [»] Image folder path: ", C.CYAN)).strip().strip('"')
    if not os.path.isdir(path):
        print(color("  [✘] Not a directory: " + path, C.RED))
        return

    print(color(f"  [*] {len(_photo_analyser.images(path))} image(s) to scan...", C.DIM))
    result  = photo_result(path)
    results = result["images"]
    if not results:
        print(color("  [!] No readable image in this folder.", C.YELLOW))
        notes(result["not_covered"])
        return

    gps_photos     = [r for r in results if r.get("gps_lat") is not None]
    stripped_count = sum(1 for r in results if not r["has_exif"])
    cameras: dict  = {}
    for r in results:
        model = r.get("camera_model", "").strip()
        if model:
            cameras[model] = cameras.get(model, 0) + 1

    section("Photo Evidence Summary")
    row("Images Scanned",    str(len(results)))
    row("With GPS Data",     str(len(gps_photos)))
    row("Without Metadata",  str(stripped_count))
    row("Unique Cameras",    str(len(cameras)))

    if cameras:
        section("Camera / Device Models")
        for model, count in sorted(cameras.items(), key=lambda x: -x[1]):
            print("  " + color("│", C.YELLOW) + "  " +
                  color(plain(model)[:45].ljust(45), C.WHITE) +
                  " " + color(str(count) + " photo(s)", C.DIM))

    if gps_photos:
        section("Photos with GPS Coordinates (first 10)")
        print("  " + color("│", C.YELLOW) + "  " +
              color("FILE".ljust(35), C.DIM) +
              color("COORDINATES".ljust(24), C.DIM) +
              color("DATE", C.DIM))
        print(color("  " + "─" * 75, C.DIM))
        for r in gps_photos[:10]:
            fname  = plain(r["file"])[:33].ljust(35)
            coords = r["gps_str"][:22].ljust(24)
            date   = r.get("datetime", "")[:19]
            print("  " + color("│", C.YELLOW) + "  " +
                  color(fname, C.WHITE) +
                  color(coords, C.CYAN) +
                  color(date, C.DIM))

    if stripped_count > 0:
        section("Pictures without Metadata")
        print("  " + color("│", C.YELLOW) + "  " +
              color("[i] " + str(stripped_count) + " image(s) carry no EXIF data.", C.WHITE))
        print("  " + color("│", C.YELLOW) + "  " +
              color("    Usual for screenshots and pictures sent by messengers; it may", C.DIM))
        print("  " + color("│", C.YELLOW) + "  " +
              color("    also have been removed. The report names them.", C.DIM))
    notes(result["not_covered"])
    remember(result)

    print()
    choice = input(color("  [?] Export photo data? [J]SON / [C]SV / [H]TML / [N]o: ",
                         C.YELLOW)).strip().upper()
    if choice == "C":
        export_report(results, "C", "photos")
    elif choice in ("J", "H"):
        export_report(result, choice, "photos")

def photo_result(path: str) -> dict:
    images = _photo_analyser.analyse_folder(path)
    return {"type": "Photo Evidence", "path": path, "images": images, "not_covered": list(_photo_analyser.problems), "summary": {
        "images": len(images), "with_gps": sum(r["gps_lat"] is not None for r in images),
        "without_metadata": sum(not r["has_exif"] for r in images)}}
