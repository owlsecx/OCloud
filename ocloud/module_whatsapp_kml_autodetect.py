from __future__ import annotations

import os

from .cloud_export_auto_detect import LABELS, detect_cloud_export
from .colors import C, color, plain
from .helpers import notes, print_header, row, section
from .kml_gps_export import export_kml
from .report_export import _session, ask_export, remember
from .whatsapp_chat_export_parser import WhatsAppParser

_wa_parser = WhatsAppParser()


def module_whatsapp():
    print_header("WhatsApp Chat Export Parser")
    path = input(color("\n  [»] WhatsApp .txt export path: ", C.CYAN)).strip().strip('"')
    if not os.path.isfile(path):
        print(color("  [✘] File not found: " + path, C.RED)); return
    print(color("  [*] Parsing chat log...", C.DIM))
    result = _wa_parser.parse_file(path)
    if "error" in result:
        print(color("  [✘] " + result["error"], C.RED)); return
    remember(result)
    section("Chat Summary")
    for k, v in result["summary"].items():
        row(k.replace("_", " ").title(), str(v))
    if result["participants"]:
        section("Participants")
        for p in result["participants"][:20]:
            print("  " + color("│", C.YELLOW) + "  " + color(plain(p), C.WHITE))
    if result["messages"]:
        section("Messages (first 10)")
        for m in result["messages"][:10]:
            print("  " + color("│", C.YELLOW) + "  " +
                  color(plain(m["sender"])[:20].ljust(21), C.CYAN) +
                  color(plain(m["body"])[:70], C.WHITE))
    notes(result["not_covered"])
    print()
    ask_export(result)

def module_kml_export():
    print_header("KML GPS Export")
    pts = []
    for r in _session:
        pts.extend(r.get("location_points", []))
        pts.extend({"lat": i["gps_lat"], "lon": i["gps_lon"], "time": i["datetime"], "name": i["file"]}
                   for i in r.get("images", []) if i["gps_lat"] is not None)
    if not pts:
        print(color("  [!] No location points in session. Run Google Takeout or Photos first.",
                    C.YELLOW))
        return
    try:
        out = export_kml(pts)
    except OSError as e:
        print(color(f"  [✘] Not saved: {e}", C.RED)); return
    print(color("  [✔] KML saved: " + out + f"  ({len(pts)} points)", C.GREEN))


def module_autodetect():
    print_header("Cloud Export Auto-Detect")
    path = input(color("\n  [»] Path to ZIP or folder: ", C.CYAN)).strip().strip('"')
    if not os.path.exists(path):
        print(color("  [✘] Path not found: " + path, C.RED)); return
    kind = detect_cloud_export(path)
    section("Detection Result")
    row("Path", path)
    row("Detected", LABELS[kind])
    if kind == "google_takeout":
        print(color("\n  [*] Tip: use menu [1] Google Takeout analyser", C.DIM))
    elif kind == "icloud_backup":
        print(color("\n  [*] Tip: use menu [2] iCloud Backup analyser", C.DIM))
    elif kind == "whatsapp_chat":
        print(color("\n  [*] Tip: use menu [6] WhatsApp Chat on the .txt file", C.DIM))
    elif kind in ("dropbox", "onedrive"):
        print(color("\n  [*] Tip: use Device Profiler [5] or Photo Evidence [3] on extracted files", C.DIM))
