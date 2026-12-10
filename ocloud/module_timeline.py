from __future__ import annotations

import os

from .colors import C, color
from .helpers import print_header
from .report_export import _timeline_builder

def module_timeline():
    print_header("Unified Evidence Timeline")

    extra = input(color(
        "\n  [»] Optional: scan extra folder for timestamps (Enter to skip): ",
        C.CYAN
    )).strip().strip('"')

    events = _timeline_builder.build(
        extra if extra and os.path.isdir(extra) else ""
    )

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
        "  [?] Export timeline? [J]SON / [C]SV / [N]o: ", C.YELLOW
    )).strip().upper()
    if choice in ("J", "C"):
        _timeline_builder.export_timeline(events, choice)
