from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .cloud_export_auto_detect import detect_cloud_export
from .main_menu import main_menu
from .module_whatsapp_kml_autodetect import _wa_parser
from .report_export import _google_analyser, _icloud_analyser, _photo_analyser, export_report

def main():
    p = argparse.ArgumentParser(
        prog="OCloud",
        description="OCloud — Cloud Evidence Collector v2.0 — owlsec.org"
    )
    p.add_argument("-g", "--google", help="Analyse Google Takeout ZIP")
    p.add_argument("-i", "--icloud", help="Analyse iCloud backup folder")
    p.add_argument("-p", "--photos", help="Extract EXIF from image folder")
    p.add_argument("-w", "--whatsapp", help="Parse WhatsApp chat export .txt")
    p.add_argument("--detect", help="Auto-detect cloud export type for path")
    p.add_argument("-o", "--output", help="Save JSON report to file")
    p.add_argument("--version", action="version", version=f"OCloud {__version__}")
    args = p.parse_args()

    if args.detect:
        print(detect_cloud_export(args.detect))
        return
    if getattr(args, "whatsapp", None):
        result = _wa_parser.parse_file(args.whatsapp)
        result["participants"] = list(result.get("participants", []))
        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
        if args.output:
            export_report(result, "J")
        return
    if args.google:
        result = _google_analyser.analyse(args.google)
        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
        if args.output:
            export_report(result, "J")
    elif args.icloud:
        result = _icloud_analyser.analyse(args.icloud)
        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
        if args.output:
            export_report(result, "J")
    elif args.photos:
        results = _photo_analyser.analyse_folder(args.photos)
        print(json.dumps(results, indent=2, ensure_ascii=False, default=str))
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2, ensure_ascii=False, default=str)
    else:
        try:
            main_menu()
        except (EOFError, KeyboardInterrupt):
            # Ctrl-D / closed input / Ctrl-C: leave cleanly, no traceback
            print("\n\n  [✔] Goodbye! — owlsec.org\n")
            sys.exit(0)
