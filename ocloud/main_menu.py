from __future__ import annotations

import sys

from .banner import banner
from .colors import C, color
from .help import show_help
from .helpers import clear, pause
from .module_device_profiler import module_devices
from .module_google_takeout import module_google
from .module_icloud import module_icloud
from .module_photo_evidence import module_photos
from .module_timeline import module_timeline
from .module_whatsapp_kml_autodetect import module_autodetect, module_kml_export, module_whatsapp
from .report_export import _session, export_report
from .safe_zip import _timeline

def main_menu():
    while True:
        clear()
        banner()

        items = [
            ("1", "Google Takeout    ", "Analyse Google export ZIP archive",     C.GREEN),
            ("2", "iCloud Backup     ", "Analyse iCloud / iTunes backup folder", C.GREEN),
            ("3", "Photo Evidence    ", "Extract EXIF, GPS from image folder",   C.GREEN),
            ("4", "Timeline Builder  ", "Build unified evidence timeline",        C.GREEN),
            ("5", "Device Profiler   ", "Extract device IDs from evidence",       C.GREEN),
            ("6", "WhatsApp Chat     ", "Parse WhatsApp exported chat .txt",     C.ORANGE),
            ("7", "Export KML        ", "GPS points → Google Earth KML",         C.ORANGE),
            ("8", "Auto-Detect       ", "Identify Takeout/Dropbox/OneDrive/iCloud", C.CYAN),
        ]
        for num, name, desc, clr in items:
            print("  " + color("[" + num + "]", clr) + "  " +
                  color(name, C.WHITE) + " " +
                  color("─ " + desc, C.DIM))
        print()
        print(color("  [H]", C.YELLOW) + color("  Help             ", C.WHITE) +
              color("─ Usage & module reference", C.DIM))
        print(color("  [E]", C.YELLOW) + color("  Export Session   ", C.WHITE) +
              color("─ " + str(len(_session)) + " result(s) / " +
                    str(len(_timeline)) + " timeline event(s)", C.DIM))
        print(color("  [0]", C.RED) + color("  Exit", C.WHITE))
        print()
        print(color("─" * 62, C.CYAN))

        choice = input(color("\n  [»] Select option: ", C.CYAN)).strip().upper()

        if choice == "0":
            print(color("\n  [✔] Goodbye! — owlsec.org\n", C.GREEN))
            sys.exit(0)
        elif choice == "H":
            clear(); banner(); show_help(); pause()
        elif choice == "1":
            clear(); banner(); module_google();   pause()
        elif choice == "2":
            clear(); banner(); module_icloud();   pause()
        elif choice == "3":
            clear(); banner(); module_photos();   pause()
        elif choice == "4":
            clear(); banner(); module_timeline(); pause()
        elif choice == "5":
            clear(); banner(); module_devices();  pause()
        elif choice == "6":
            clear(); banner(); module_whatsapp(); pause()
        elif choice == "7":
            clear(); banner(); module_kml_export(); pause()
        elif choice == "8":
            clear(); banner(); module_autodetect(); pause()
        elif choice == "E":
            if _session:
                ch = input(color("  [?] Export? [J]SON / [T]XT: ",
                                 C.YELLOW)).strip().upper()
                export_report({"type": "OCloud Session", "results": _session}, ch)
            else:
                print(color("  [!] No results in session yet.", C.YELLOW))
            pause()
        else:
            print(color("  [✘] Invalid option. Type H for help.", C.RED))
            pause()
