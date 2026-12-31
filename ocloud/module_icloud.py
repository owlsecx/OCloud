from __future__ import annotations

import os

from .colors import C, color, plain
from .helpers import count, notes, print_header, row, section
from .report_export import _icloud_analyser, ask_export, remember

def module_icloud():
    print_header("iCloud Backup Analyser")
    path = input(color("\n  [»] Backup folder path: ", C.CYAN)).strip().strip('"')
    if not os.path.exists(path):
        print(color("  [✘] Path not found: " + path, C.RED))
        return

    print(color("  [*] Analysing backup...", C.DIM))
    result = _icloud_analyser.analyse(path)

    if "error" in result:
        print(color("  [✘] " + result["error"], C.RED))
        return

    remember(result)

    dev = result.get("backup_info", {})
    if dev:
        section("Device Information")
        for k, v in dev.items():
            if v:
                row(k.replace("_", " ").title(), str(v))

    section("Evidence Summary")
    for k, v in result["summary"].items():
        count(k, v)

    contacts = result.get("contacts", [])
    if contacts:
        section("Contacts (first 10)")
        for c in contacts[:10]:
            print("  " + color("│", C.YELLOW) + "  " +
                  color(plain(c.get("name", ""))[:35].ljust(35), C.WHITE) +
                  " " + color(plain(c.get("phone", "")), C.DIM))

    calls = result.get("call_log", [])
    if calls:
        section("Call Log (first 10)")
        print("  " + color("│", C.YELLOW) + "  " +
              color("NUMBER".ljust(20), C.DIM) +
              color("DURATION".ljust(12), C.DIM) +
              color("TIME", C.DIM))
        for c in calls[:10]:
            print("  " + color("│", C.YELLOW) + "  " +
                  color(plain(c.get("number", ""))[:18].ljust(20), C.WHITE) +
                  color(str(c.get("duration", ""))[:10].ljust(12), C.DIM) +
                  color(str(c.get("time", ""))[:20], C.DIM))

    safari = result.get("safari_urls", [])
    if safari:
        section("Safari History (first 5)")
        for s in safari[:5]:
            print("  " + color("│", C.YELLOW) + "  " +
                  color(plain(s.get("url", ""))[:110], C.WHITE))

    notes(result["not_covered"])
    print()
    ask_export(result)
