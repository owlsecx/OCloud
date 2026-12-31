from __future__ import annotations

import os
from pathlib import Path

from .colors import C, color, plain
from .helpers import print_header, section
from .safe_zip import _timeline, timeline_add, timeline_sort

class TimelineBuilder:
    """
    Builds a unified chronological timeline from all
    evidence collected during the session. Times ending in Z are UTC,
    the others show the clock of the device.
    """

    def __init__(self):
        self.unread = 0

    def build(self, extra_path: str = "") -> list:
        if extra_path and os.path.isdir(extra_path):
            self._scan_folder_timestamps(extra_path)
        timeline_sort()
        return list(_timeline)

    def _scan_folder_timestamps(self, folder: str):
        """Add file modification timestamps from a folder."""
        for f in Path(folder).rglob("*"):
            if f.is_file():
                try:
                    timeline_add(f"{f.stat().st_mtime:.0f}", "File System", "File: " + f.name, str(f.parent))
                except (OSError, ValueError, OverflowError):
                    self.unread += 1

    def print_timeline(self, events: list, limit: int = 50):
        print_header("Unified Evidence Timeline")
        if not events:
            print(color("  [!] No timeline events collected yet.", C.YELLOW))
            return
        section("Chronological Events (" + str(len(events)) + " total, showing " +
                str(min(limit, len(events))) + ")")
        print("  " + color("│", C.YELLOW) + "  " +
              color("TIMESTAMP".ljust(22), C.DIM) +
              color("SOURCE".ljust(18), C.DIM) +
              color("EVENT", C.DIM))
        print(color("  " + "─" * 75, C.DIM))
        shown = 0
        for ev in events:
            if shown >= limit:
                break
            ts     = (ev["timestamp"] or "no time")[:20].ljust(22)
            source = str(ev.get("source", ""))[:16].ljust(18)
            event  = plain(ev.get("event", ""))[:60]
            src_str = ev.get("source", "")
            clr    = C.CYAN if ("GPS" in src_str or "Location" in src_str) else C.WHITE
            print("  " + color("│", C.YELLOW) + "  " +
                  color(ts, C.DIM) +
                  color(source, C.YELLOW) +
                  color(event, clr))
            shown += 1
        if len(events) > limit:
            remaining = len(events) - limit
            print(color("  │  ... " + str(remaining) +
                        " more events (export to see all)", C.DIM))
