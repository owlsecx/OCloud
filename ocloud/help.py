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
            "[6]  WhatsApp Chat    — Read an exported chat",
            "[7]  Export KML       — Places found, for Google Earth",
            "[8]  Auto-Detect      — Tell what kind of export it is",
            "[E]  Export Session   — All results and the timeline",
            "[H]  Help             — This help page",
            "[0]  Exit             — Quit OCloud",
        ]),
        ("GOOGLE TAKEOUT", [
            "Accepts .zip files exported from takeout.google.com",
            "Extracts: location history, searches, YouTube, Chrome",
            "history, Drive file list, account address. Only what",
            "Takeout wrote as JSON is read; HTML parts are named.",
        ]),
        ("ICLOUD BACKUP", [
            "Accepts unencrypted iTunes/Finder backups and folders",
            "from OMOBILESCAN. Extracts: device, contacts, calls,",
            "Safari history, app list, number of messages.",
            "Databases are read from a copy, never in place.",
        ]),
        ("PHOTO EVIDENCE", [
            "Scans a folder for images and extracts EXIF metadata:",
            "GPS coordinates (lat/lon), camera model, date/time,",
            "software used; names pictures without metadata.",
        ]),
        ("TIMELINE BUILDER", [
            "Aggregates all timestamps from extracted data into",
            "a unified chronological timeline sorted by date.",
            "Z = UTC; without Z = the clock of the device.",
            "Exports to JSON, CSV or HTML.",
        ]),
        ("COMMAND LINE", [
            "OCloud --google ZIP | --icloud DIR | --photos DIR",
            "       --whatsapp TXT | --devices ZIP_OR_DIR",
            "       --detect PATH   -o FILE.json   --html FILE",
            "Exit code: 0 done, 2 not readable or not saved.",
        ]),
        ("NOTES", [
            "Use only on data you own or are authorized to access.",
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
