from __future__ import annotations

import os
from pathlib import Path

from .colors import C, color, plain
from .helpers import count, notes, print_header, row, section
from .module_device_profiler import _print_device_profile
from .report_export import _device_profiler, _google_analyser, ask_export, remember

def module_google():
    print_header("Google Takeout Analyser")
    path = input(color("\n  [»] Takeout ZIP path: ", C.CYAN)).strip().strip('"')
    if not os.path.isfile(path):
        print(color("  [✘] File not found: " + path, C.RED))
        return

    print(color("  [*] Analysing " + Path(path).name + "...", C.DIM))
    result = _google_analyser.analyse(path)

    if "error" in result:
        print(color("  [✘] " + result["error"], C.RED))
        return

    remember(result)

    section("Archive Information")
    row("File",   Path(path).name)
    row("Size",   str(result["size_mb"]) + " MB")
    sha = result.get("sha256", "")
    row("SHA256", sha)

    if result.get("account_email"):
        section("Account")
        row("Email", result["account_email"])

    dr = result.get("date_range", {})
    if dr.get("earliest"):
        section("Date Range")
        row("Earliest", dr["earliest"])
        row("Latest",   dr["latest"])

    section("Evidence Summary")
    for k, v in result["summary"].items():
        count(k, v)

    if result["location_points"]:
        section("Location Samples (first 5)")
        for loc in result["location_points"][:5]:
            maps_url = ("https://maps.google.com/?q=" +
                        str(loc["lat"]) + "," + str(loc["lon"]))
            print("  " + color("│", C.YELLOW) + "  " +
                  color(str(loc["lat"]) + ", " + str(loc["lon"]), C.WHITE) +
                  "  " + color(maps_url, C.DIM))

    if result["search_history"]:
        section("Searches (first 8)")
        for s in result["search_history"][:8]:
            print("  " + color("│", C.YELLOW) + "  " +
                  color(plain(s["query"])[:90], C.WHITE))

    print()
    print(color("  [*] Running device profiler on archive...", C.DIM))
    devices = _device_profiler.scan_zip(path)
    _print_device_profile(devices)
    result["devices"] = {k: v for k, v in devices.items() if v}
    result["not_covered"] += [p for p in _device_profiler.problems if p not in result["not_covered"]]
    notes(result["not_covered"])

    print()
    ask_export(result)
