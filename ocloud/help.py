from __future__ import annotations

from .colors import C, color

def show_help():
    print()
    print(color("╔" + "═" * 60 + "╗", C.CYAN))
    print(color("║", C.CYAN) +
          color("              OCloud — Help & Usage                   ", C.BOLD + C.WHITE) +
          color("║", C.CYAN))
    print(color("╠" + "═" * 60 + "╣", C.CYAN))
    help_sections = [
        ("DESCRIPTION", [
            "OCloud collects and analyses digital evidence from",
            "cloud export archives. Extracts GPS locations,",
            "device fingerprints, account activity, and builds",
            "a timeline of events from exported data.",
        ]),
        ("MENU OPTIONS", [
            "[1]  Google Takeout   — Analyse Google export ZIP",
            "[2]  iCloud Backup    — Analyse iCloud backup folder",
            "[3]  Photo Evidence   — Extract EXIF from images",
            "[4]  Timeline Builder — Build event timeline from files",
            "[5]  Device Profiler  — Extract device identifiers",
            "[H]  Help             — This help page",
            "[0]  Exit             — Quit OCloud",
        ]),
        ("GOOGLE TAKEOUT", [
            "Accepts .zip files exported from takeout.google.com",
            "Extracts: location history, search history, YouTube",
            "activity, Gmail metadata, Drive file list, Maps,",
            "Chrome history, Google Meet, Google Pay records.",
        ]),
        ("ICLOUD BACKUP", [
            "Accepts iCloud backup folders from OMOBILESCAN or",
            "iTunes/Finder backups. Extracts: contacts, messages,",
            "call history, locations, app data, Safari history.",
        ]),
        ("PHOTO EVIDENCE", [
            "Scans a folder for images and extracts EXIF metadata:",
            "GPS coordinates (lat/lon), camera model, date/time,",
            "software used, and detects stripped metadata.",
        ]),
        ("TIMELINE BUILDER", [
            "Aggregates all timestamps from extracted data into",
            "a unified chronological timeline sorted by date.",
            "Exports to JSON or CSV for further analysis.",
        ]),
        ("NOTES", [
            "Use only on data you own or are authorized to access.",
            "Optional: pip install Pillow exifread",
        ]),
    ]
    for title, lines in help_sections:
        header_line = "  ┌─ " + title
        padding = 60 - len(header_line)
        print(color("║", C.CYAN) +
              color(header_line, C.YELLOW) +
              " " * max(padding, 0) +
              color("║", C.CYAN))
        for line in lines:
            padded = "  │  " + line
            pad = 60 - len(padded)
            print(color("║", C.CYAN) +
                  color(padded, C.WHITE) +
                  " " * max(pad, 0) +
                  color("║", C.CYAN))
        print(color("║", C.CYAN) + " " * 60 + color("║", C.CYAN))
    print(color("╚" + "═" * 60 + "╝", C.CYAN))
    print()
