from __future__ import annotations

import os

from .cloud_export_auto_detect import detect_cloud_export
from .colors import C, color
from .helpers import print_header, row, section
from .kml_gps_export import export_kml
from .report_export import _session, export_report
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
    _session.append(result)
    section("Chat Summary")
    for k, v in result["summary"].items():
        row(k.replace("_", " ").title(), str(v))
    if result["participants"]:
        section("Participants")
        for p in result["participants"][:20]:
            print("  " + color("│", C.YELLOW) + "  " + color(p, C.WHITE))
    if result["messages"]:
        section("Recent Messages (first 10)")
        for m in result["messages"][:10]:
            print("  " + color("│", C.YELLOW) + "  " +
                  color(m["sender"][:20].ljust(20), C.CYAN) +
                  color(m["body"][:50], C.WHITE))
    print()
    choice = input(color("  [?] Export report? [J]SON / [T]XT / [N]o: ",
                         C.YELLOW)).strip().upper()
    if choice in ("J", "T"):
        # participants is list now
        export_report({k: (list(v) if isinstance(v, set) else v)
                       for k, v in result.items()}, choice)


def module_kml_export():
    print_header("KML GPS Export")
    pts = []
    for r in _session:
        pts.extend(r.get("location_points", []))
    # Also pull from timeline GPS-looking details
    if not pts:
        print(color("  [!] No location points in session. Run Google Takeout or Photos first.",
                    C.YELLOW))
        return
    out = export_kml(pts)
    print(color("  [✔] KML saved: " + out + f"  ({len(pts)} points)", C.GREEN))


def module_autodetect():
    print_header("Cloud Export Auto-Detect")
    path = input(color("\n  [»] Path to ZIP or folder: ", C.CYAN)).strip().strip('"')
    if not os.path.exists(path):
        print(color("  [✘] Path not found: " + path, C.RED)); return
    kind = detect_cloud_export(path)
    labels = {
        "google_takeout": "Google Takeout ZIP",
        "google_takeout_dir": "Google Takeout folder",
        "icloud_backup": "iCloud / iTunes backup",
        "dropbox": "Dropbox export ZIP",
        "onedrive": "OneDrive export ZIP",
        "zip_unknown": "ZIP archive (unknown layout)",
        "unknown": "Unknown / unsupported",
    }
    section("Detection Result")
    row("Path", path)
    row("Detected", labels.get(kind, kind))
    if kind == "google_takeout":
        print(color("\n  [*] Tip: use menu [1] Google Takeout analyser", C.DIM))
    elif kind == "icloud_backup":
        print(color("\n  [*] Tip: use menu [2] iCloud Backup analyser", C.DIM))
    elif kind in ("dropbox", "onedrive"):
        print(color("\n  [*] Tip: use Device Profiler [5] or Photo Evidence [3] on extracted files", C.DIM))
