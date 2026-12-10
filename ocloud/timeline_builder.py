from __future__ import annotations

import csv
import datetime
import json
import os
from pathlib import Path

from .colors import C, color
from .helpers import print_header, section
from .safe_zip import _timeline, timeline_add, timeline_sort

class TimelineBuilder:
    """
    Builds a unified chronological timeline from all
    evidence collected during the session.
    """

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
                    mtime = datetime.datetime.fromtimestamp(f.stat().st_mtime)
                    ts    = mtime.strftime("%Y-%m-%dT%H:%M:%S")
                    timeline_add(ts, "File System", "File: " + f.name, str(f.parent))
                except Exception:
                    pass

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
            ts     = str(ev.get("timestamp", ""))[:19].ljust(22)
            source = str(ev.get("source", ""))[:16].ljust(18)
            event  = str(ev.get("event", ""))[:45]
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

    def export_timeline(self, events: list, mode: str):
        ts_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        if mode == "J":
            path = "ocloud_timeline_" + ts_str + ".json"
            with open(path, "w", encoding="utf-8") as f:
                json.dump(events, f, indent=2, ensure_ascii=False, default=str)
            print(color("  [✔] Timeline saved: " + path, C.GREEN))
        elif mode == "C":
            path = "ocloud_timeline_" + ts_str + ".csv"
            with open(path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f,
                    fieldnames=["timestamp", "source", "event", "detail"])
                w.writeheader()
                w.writerows(events)
            print(color("  [✔] Timeline saved: " + path, C.GREEN))
