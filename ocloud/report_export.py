from __future__ import annotations

import datetime
import json

from .colors import C, color
from .device_profiler import DeviceProfiler
from .google_takeout_analyser import GoogleTakeoutAnalyser
from .icloud_backup_analyser import ICloudAnalyser
from .photo_exif_analyser import PhotoAnalyser
from .timeline_builder import TimelineBuilder

def export_report(data: dict, mode: str = "J"):
    ts_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    base   = "ocloud_report_" + ts_str
    if mode == "J":
        path = base + ".json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)
        print(color("  [✔] Report saved: " + path, C.GREEN))
    elif mode == "T":
        path = base + ".txt"
        with open(path, "w", encoding="utf-8") as f:
            f.write("OCloud Report — " + ts_str + "\n")
            f.write("Author  : khaled.s.haddad  |  Website : owlsec.org\n")
            f.write("=" * 62 + "\n\n")
            f.write("Type : " + str(data.get("type", "")) + "\n")
            f.write("Path : " + str(data.get("path", "")) + "\n\n")
            summary = data.get("summary", {})
            for k, v in summary.items():
                f.write(k + " : " + str(v) + "\n")
        print(color("  [✔] Report saved: " + path, C.GREEN))


_session: list = []


_google_analyser  = GoogleTakeoutAnalyser()


_icloud_analyser  = ICloudAnalyser()


_photo_analyser   = PhotoAnalyser()


_timeline_builder = TimelineBuilder()


_device_profiler  = DeviceProfiler()
