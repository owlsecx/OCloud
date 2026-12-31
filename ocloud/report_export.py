from __future__ import annotations

import csv
import datetime
import json
import os
import sys

from .colors import C, color
from .device_profiler import DeviceProfiler
from .google_takeout_analyser import GoogleTakeoutAnalyser
from .icloud_backup_analyser import ICloudAnalyser
from .page import report_page
from .photo_exif_analyser import PhotoAnalyser
from .timeline_builder import TimelineBuilder

def free_name(kind: str, ext: str) -> str:
    """ocloud_<kind>_<time><ext>, never one that exists."""
    base = f"ocloud_{kind}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
    name, n = base, 1
    while os.path.exists(name + ext):
        n += 1
        name = f"{base}_{n}"
    return name + ext

def _lines(data, indent: str = "") -> list:
    """The whole result as text."""
    out = []
    for k, v in (data.items() if isinstance(data, dict) else enumerate(data, 1)):
        if isinstance(v, (dict, list)):
            out.append(f"{indent}{k} ({len(v)})" if isinstance(v, list) else f"{indent}{k}")
            out += _lines(v, indent + "    ")
        else:
            out.append(f"{indent}{k} : {v}")
    return out

def write_report(data, path: str, mode: str) -> bool:
    """mode J, T, C (rows of a table) or H. Says what went wrong."""
    try:
        with open(path, "w", encoding="utf-8", errors="replace", newline="" if mode == "C" else None) as f:
            if mode == "J":
                json.dump(data, f, indent=2, ensure_ascii=False, default=str)
            elif mode == "H":
                f.write(report_page(data))
            elif mode == "C":
                w = csv.DictWriter(f, fieldnames=list(data[0]))
                w.writeheader()
                w.writerows(data)
            else:
                f.write("OCloud Report — " + datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S") + "\n")
                f.write("Author  : khaled.s.haddad  |  Website : owlsec.org\n")
                f.write("=" * 62 + "\n\n")
                f.write("\n".join(_lines(data)) + "\n")
    except OSError as e:
        print(color(f"  [✘] Not saved: {e}", C.RED), file=sys.stderr)
        return False
    print(color("  [✔] Saved: " + path, C.GREEN), file=sys.stderr)
    return True

def export_report(data, mode: str = "J", kind: str = "report") -> bool:
    ext = {"J": ".json", "T": ".txt", "H": ".html", "C": ".csv"}.get(mode)
    if ext is None:
        print(color("  [i] Not exported.", C.DIM))
        return False
    return write_report(data, free_name(kind, ext), mode)

def ask_export(data, kind: str = "report") -> None:
    choice = input(color("  [?] Export report? [J]SON / [T]XT / [H]TML / [N]o: ", C.YELLOW)).strip().upper()
    if choice in ("J", "T", "H"):
        export_report(data, choice, kind)

def remember(result: dict) -> None:
    """Keep the result for the session report; the same evidence only once."""
    _session[:] = [r for r in _session if (r["type"], r.get("path")) != (result["type"], result.get("path"))] + [result]

_session: list = []

_google_analyser  = GoogleTakeoutAnalyser()

_icloud_analyser  = ICloudAnalyser()

_photo_analyser   = PhotoAnalyser()

_timeline_builder = TimelineBuilder()

_device_profiler  = DeviceProfiler()
