from __future__ import annotations

import os

from .colors import C, color
from .helpers import print_header
from .report_export import _timeline_builder, export_report

def module_timeline():
    print_header("Unified Evidence Timeline")

    extra = input(color(
        "\n  [»] Optional: scan extra folder for timestamps (Enter to skip): ",
        C.CYAN
    )).strip().strip('"')

    if extra and not os.path.isdir(extra):
        print(color("  [✘] Not a directory: " + extra, C.RED))
        return
    _timeline_builder.unread = 0
    events = _timeline_builder.build(extra)
    if _timeline_builder.unread:
        print(color(f"  [!] {_timeline_builder.unread} file(s) could not be looked at.", C.YELLOW))

    if not events:
        print(color("  [!] No events collected yet. Run other modules first.",
                    C.YELLOW))
        return

    limit_raw = input(color(
        "  [»] Max events to display (Enter = 50): ", C.CYAN
    )).strip()
    limit = int(limit_raw) if limit_raw.isdigit() and int(limit_raw) > 0 else 50

    _timeline_builder.print_timeline(events, limit)

    print()
    choice = input(color(
        "  [?] Export timeline? [J]SON / [C]SV / [H]TML / [N]o: ", C.YELLOW
    )).strip().upper()
    if choice in ("J", "C", "H"):
        export_report(events, choice, "timeline")
