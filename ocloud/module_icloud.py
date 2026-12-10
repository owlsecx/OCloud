from __future__ import annotations

import os

from .colors import C, color
from .helpers import print_header, row, section
from .report_export import _icloud_analyser, _session, export_report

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

    _session.append(result)

    dev = result.get("backup_info", {})
    if dev:
        section("Device Information")
        for k, v in dev.items():
            if v:
                row(k.replace("_", " ").title(), str(v)[:60])

    section("Evidence Summary")
    for k, v in result["summary"].items():
        label = k.replace("_", " ").title()
        clr   = C.RED if v == 0 else C.GREEN
        print("  " + color("│", C.YELLOW) + "  " +
              color(label.ljust(22), C.CYAN) + " " +
              color(str(v), clr))

    contacts = result.get("contacts", [])
    if contacts:
        section("Contacts (first 10)")
        for c in contacts[:10]:
            print("  " + color("│", C.YELLOW) + "  " +
                  color(c.get("name", "")[:35].ljust(35), C.WHITE) +
                  " " + color(c.get("phone", ""), C.DIM))

    calls = result.get("call_log", [])
    if calls:
        section("Call Log (first 10)")
        print("  " + color("│", C.YELLOW) + "  " +
              color("NUMBER".ljust(20), C.DIM) +
              color("DURATION".ljust(12), C.DIM) +
              color("TIME", C.DIM))
        for c in calls[:10]:
            print("  " + color("│", C.YELLOW) + "  " +
                  color(str(c.get("number", ""))[:18].ljust(20), C.WHITE) +
                  color(str(c.get("duration", ""))[:10].ljust(12), C.DIM) +
                  color(str(c.get("time", ""))[:19], C.DIM))

    safari = result.get("safari_urls", [])
    if safari:
        section("Safari History (first 5)")
        for s in safari[:5]:
            print("  " + color("│", C.YELLOW) + "  " +
                  color(s.get("url", "")[:75], C.WHITE))

    print()
    choice = input(color("  [?] Export report? [J]SON / [T]XT / [N]o: ",
                         C.YELLOW)).strip().upper()
    if choice in ("J", "T"):
        export_report(result, choice)
